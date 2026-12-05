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


def download(update: Update, progress=None) -> Path:
    folder = Path(tempfile.mkdtemp(prefix="zukko-update-"))
    target = folder / update.asset
    req = urllib.request.Request(update.url, headers={"User-Agent": "zukko-updater"})
    with urlopen(req, timeout=60) as r, open(target, "wb") as f:
        total = int(r.headers.get("Content-Length") or update.size or 0)
        done = 0
        while True:
            chunk = r.read(256 * 1024)
            if not chunk:
                break
            f.write(chunk)
            done += len(chunk)
            if progress and total:
                progress(min(100, done * 100 // total))
    return target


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
        app = _app_bundle()
        if not app:
            return False
        script = Path(tempfile.mkdtemp()) / "zukko_update.sh"
        script.write_text("""#!/bin/bash
while kill -0 {pid} 2>/dev/null; do sleep 0.5; done
MNT=$(mktemp -d)
hdiutil attach "{dmg}" -nobrowse -quiet -mountpoint "$MNT" || exit 1
NEW=$(ls -d "$MNT"/*.app | head -1)
rm -rf "{app}.old" && mv "{app}" "{app}.old" && cp -R "$NEW" "{app}" && rm -rf "{app}.old" || mv "{app}.old" "{app}"
xattr -dr com.apple.quarantine "{app}" 2>/dev/null
hdiutil detach "$MNT" -quiet
open "{app}"
""".format(pid=pid, dmg=path, app=app))
        script.chmod(0o755)
        subprocess.Popen(["/bin/bash", str(script)], start_new_session=True,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return True
    if system == "Windows":
        exe = Path(sys.executable)
        bat = Path(tempfile.mkdtemp()) / "zukko_update.bat"
        bat.write_text('@echo off\r\n'
                       ':wait\r\ntasklist /FI "PID eq {pid}" | find "{pid}" >nul && (timeout /t 1 >nul & goto wait)\r\n'
                       'start /wait "" "{setup}" /SILENT /SUPPRESSMSGBOXES /NORESTART /CLOSEAPPLICATIONS\r\n'
                       'start "" "{exe}"\r\n'.format(pid=pid, setup=path, exe=exe), encoding="utf-8")
        subprocess.Popen(["cmd", "/c", str(bat)], creationflags=0x08000000 | 0x00000008)  # no window, detached
        return True
    if system == "Linux" and os.environ.get("APPIMAGE"):
        current = Path(os.environ["APPIMAGE"])
        script = Path(tempfile.mkdtemp()) / "zukko_update.sh"
        script.write_text("""#!/bin/bash
while kill -0 {pid} 2>/dev/null; do sleep 0.5; done
cp "{new}" "{cur}.new" && chmod +x "{cur}.new" && mv "{cur}.new" "{cur}"
"{cur}" &
""".format(pid=pid, new=path, cur=current))
        script.chmod(0o755)
        subprocess.Popen(["/bin/bash", str(script)], start_new_session=True,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return True
    return False
