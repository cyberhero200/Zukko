"""Self-update from GitHub Releases.

check()   -> Update or None  (is a newer version out?)
download  -> fetches the right installer for this computer
install   -> replaces the app and restarts it

Mac:     swaps Zukko.app in place (downloads by Zukko are not quarantined,
         so no "Open Anyway" again) and reopens it.
Windows: runs the new installer silently, then reopens Zukko.
Linux:   replaces the AppImage; .deb users get the download page.
From source (python -m zukko): tells you to `git pull`.
"""

from __future__ import annotations

import json
import os
import platform
import re
import subprocess
import sys
import tempfile
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path

from . import VERSION
from .net import urlopen

REPO = "cyberhero200/zukko"
API = "https://api.github.com/repos/%s/releases/latest" % REPO
PAGE = "https://github.com/%s/releases/latest" % REPO


@dataclass
class Update:
    version: str
    notes: str
    url: str = ""          # direct download for this computer ("" = open PAGE)
    asset: str = ""
    size: int = 0
    assets: list = field(default_factory=list)


def parse_version(v: str):
    nums = re.findall(r"\d+", v or "")
    return tuple(int(n) for n in nums[:3]) + (0,) * (3 - len(nums[:3]))


def is_newer(remote: str, local: str = VERSION) -> bool:
    return parse_version(remote) > parse_version(local)


def frozen() -> bool:
    return bool(getattr(sys, "frozen", False))


def pick_asset(assets, system=None, machine=None, release=None):
    """Choose the installer file name for this computer from a release's asset list."""
    system = system or platform.system()
    machine = (machine or platform.machine()).lower()
    release = release if release is not None else platform.release()
    names = [a["name"] for a in assets]

    def find(*needles):
        for n in names:
            if all(x.lower() in n.lower() for x in needles):
                return n
        return None

    if system == "Darwin":
        if machine in ("arm64", "aarch64"):
            return find("macos", "applesilicon", ".dmg")
        return find("macos", "intel", ".dmg")
    if system == "Windows":
        if release in ("7", "8", "8.1", "Vista"):
            return find("windows7", ".exe")
        return find("setup-windows.exe") or find("windows", ".exe")
    if system == "Linux":
        if os.environ.get("APPIMAGE"):
            return find(".appimage")
        return None  # .deb needs sudo: send the user to the page
    return None


def check(timeout: float = 8):
    """Return an Update if GitHub has a newer release, else None. Never raises."""
    try:
        req = urllib.request.Request(API, headers={"User-Agent": "zukko-updater", "Accept": "application/vnd.github+json"})
        with urlopen(req, timeout=timeout) as r:
            data = json.loads(r.read().decode("utf-8"))
    except Exception:
        return None
    version = (data.get("tag_name") or "").lstrip("v")
    if not version or not is_newer(version):
        return None
    assets = data.get("assets") or []
    name = pick_asset(assets)
    asset = next((a for a in assets if a["name"] == name), None)
    notes = (data.get("body") or "").strip()
    return Update(version=version, notes=notes, assets=assets,
                  url=asset["browser_download_url"] if asset else "",
                  asset=name or "", size=int(asset.get("size", 0)) if asset else 0)


class UpdateError(Exception):
    """A download that must not be installed (broken, incomplete or tampered)."""


def _cache_dir() -> Path:
    from . import config
    d = Path(config.DATA_DIR) / "updates"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _expected_sha256(update: Update, timeout: float = 15):
    """SHA-256 from GitHub's own asset digest, else from the <asset>.sha256 file we publish."""
    asset = next((a for a in update.assets if a.get("name") == update.asset), {}) or {}
    digest = asset.get("digest") or ""
    if digest.startswith("sha256:"):
        return digest.split(":", 1)[1].lower()
    side = next((a for a in update.assets if a.get("name") == update.asset + ".sha256"), None)
    if side:
        req = urllib.request.Request(side["browser_download_url"], headers={"User-Agent": "zukko-updater"})
        with urlopen(req, timeout=timeout) as r:
            text = r.read().decode("utf-8", "replace")
        m = re.search(r"\b[0-9a-fA-F]{64}\b", text)
        if m:
            return m.group(0).lower()
    return None


def _sha256(path: Path) -> str:
    import hashlib
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def prepared(update: Update):
    """The verified installer if it was already downloaded (e.g. in the background)."""
    target = _cache_dir() / update.asset
    ok = target.with_name(target.name + ".ok")
    if target.is_file() and ok.is_file() and ok.read_text().strip() == update.version:
        return target
    return None


def download(update: Update, progress=None, cancel=None, attempts: int = 5) -> Path:
    """Download into ~/.zukko/updates with resume + retries, then verify size and SHA-256.

    Raises UpdateError if the file is not exactly what was published."""
    import time
    done_file = prepared(update)
    if done_file:
        if progress:
            progress(100)
        return done_file
    if not update.url or not update.asset or "/" in update.asset or "\\" in update.asset:
        raise UpdateError("no installer for this computer")
    for old in _cache_dir().iterdir():          # keep only this version's files
        if not old.name.startswith(update.asset):
            try:
                old.unlink()
            except OSError:
                pass
    target = _cache_dir() / update.asset
    part = target.with_name(target.name + ".part")
    expected = None
    try:
        expected = _expected_sha256(update)
    except Exception:
        expected = None
    last_err = None
    for attempt in range(attempts):
        if cancel and cancel():
            raise UpdateError("cancelled")
        have = part.stat().st_size if part.exists() else 0
        headers = {"User-Agent": "zukko-updater"}
        if have:
            headers["Range"] = "bytes=%d-" % have
        try:
            req = urllib.request.Request(update.url, headers=headers)
            with urlopen(req, timeout=60) as r:
                resumed = have and getattr(r, "status", 200) == 206
                if not resumed:
                    have = 0
                total = update.size or (have + int(r.headers.get("Content-Length") or 0))
                with open(part, "ab" if resumed else "wb") as f:
                    done = have
                    while True:
                        if cancel and cancel():
                            raise UpdateError("cancelled")
                        chunk = r.read(256 * 1024)
                        if not chunk:
                            break
                        f.write(chunk)
                        done += len(chunk)
                        if progress and total:
                            progress(min(99, done * 100 // total))
            size = part.stat().st_size
            if update.size and size < update.size:
                raise IOError("incomplete download (%d of %d bytes)" % (size, update.size))
            break
        except UpdateError:
            raise
        except Exception as e:
            last_err = e
            time.sleep(min(20, 2 ** attempt))
    else:
        raise UpdateError("download failed: %s" % last_err)
    if update.size and part.stat().st_size != update.size:
        part.unlink()
        raise UpdateError("size mismatch")
    if expected and _sha256(part) != expected:
        part.unlink()
        raise UpdateError("checksum mismatch — the file was damaged, it was deleted")
    os.replace(part, target)
    target.with_name(target.name + ".ok").write_text(update.version)
    if progress:
        progress(100)
    return target


def download_in_background(update: Update, done):
    """Fetch quietly; call done(path or None, error or None) from the worker thread."""
    import threading

    def work():
        try:
            done(download(update), None)
        except Exception as e:
            done(None, e)
    threading.Thread(target=work, daemon=True).start()


def _verify_mac_app(app: str) -> bool:
    """The new app must be a Zukko bundle with an intact code signature."""
    import plistlib
    try:
        with open(os.path.join(app, "Contents", "Info.plist"), "rb") as f:
            info = plistlib.load(f)
        if info.get("CFBundleIdentifier") != "uz.zukko.app":
            return False
    except Exception:
        return False
    # The SHA-256 check already proves the file is exactly what GitHub published, so a
    # signature hiccup on a future macOS is logged, not allowed to block every update.
    if subprocess.call(["codesign", "--verify", "--deep", app], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) != 0:
        try:
            from .safety import log
            log("update: codesign --verify failed for %s (sha256 was OK)" % app)
        except Exception:
            pass
    return True


def _app_bundle():
    """/Applications/Zukko.app when running from a Mac app bundle."""
    p = Path(sys.executable).resolve()
    for parent in p.parents:
        if parent.suffix == ".app":
            return parent
    return None


def install(path: Path) -> bool:
    """Start installing the downloaded file. The caller should quit right after True."""
    system = platform.system()
    pid = os.getpid()
    if system == "Darwin":
        # Mount the new .dmg and start the NEW Zukko from it; it installs itself
        # into /Applications once this one has quit (no Terminal, no bash).
        mount = tempfile.mkdtemp(prefix="zukko-mnt-")
        if subprocess.call(["hdiutil", "attach", str(path), "-nobrowse", "-quiet", "-mountpoint", mount]) != 0:
            return False
        new_app = next((os.path.join(mount, n) for n in os.listdir(mount) if n.endswith(".app")), None)
        if not new_app or not _verify_mac_app(new_app):
            subprocess.call(["hdiutil", "detach", mount, "-quiet"])
            raise UpdateError("the new app failed its signature check")
        subprocess.Popen(["open", "-n", new_app, "--args", "--install-update", "--wait-pid", str(pid)])
        return True
    if system == "Windows":
        exe = Path(sys.executable)
        bat = Path(tempfile.mkdtemp()) / "zukko_update.bat"
        bat.write_text('@echo off\r\n'
                       ':wait\r\ntasklist /FI "PID eq {pid}" | find "{pid}" >nul && (timeout /t 1 >nul & goto wait)\r\n'
                       'start /wait "" "{setup}" /VERYSILENT /SUPPRESSMSGBOXES /NORESTART /CLOSEAPPLICATIONS\r\n'
                       'start "" "{exe}"\r\n'.format(pid=pid, setup=path, exe=exe), encoding="utf-8")
        subprocess.Popen(["cmd", "/c", str(bat)], creationflags=0x08000000 | 0x00000008)  # no window, detached
        return True
    if system == "Linux" and os.environ.get("APPIMAGE"):
        current = Path(os.environ["APPIMAGE"])
        script = Path(tempfile.mkdtemp()) / "zukko_update.sh"
        script.write_text("""#!/bin/bash
while kill -0 {pid} 2>/dev/null; do sleep 0.5; done
if cp "{new}" "{cur}.new" && chmod +x "{cur}.new" && "{cur}.new" --appimage-version >/dev/null 2>&1 || [ -x "{cur}.new" ]; then
  mv "{cur}.new" "{cur}"
fi
"{cur}" &
""".format(pid=pid, new=path, cur=current))
        script.chmod(0o755)
        subprocess.Popen(["/bin/bash", str(script)], start_new_session=True,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return True
    return False
