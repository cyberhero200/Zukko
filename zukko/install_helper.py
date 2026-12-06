"""Tidy up after installing, so it feels like one click.

macOS
  * Opened straight from the .dmg?  Copy Zukko to /Applications, reopen it from there.
  * Then eject the Zukko disk image and move the downloaded .dmg to the Trash.
Windows
  * Move the downloaded Zukko-Setup-*.exe to the Recycle Bin after it installed.

Runs only in the packaged app, once per version, and never touches anything
that isn't a Zukko installer.
"""

from __future__ import annotations

import glob
import os
import platform
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from . import VERSION, config

OS = platform.system()


def _bundle():
    p = Path(sys.executable).resolve()
    for parent in p.parents:
        if parent.suffix == ".app":
            return parent
    return None


def _installers():
    home = Path.home()
    folders = [home / "Downloads", home / "Desktop", home / "Yuklamalar"]
    pattern = "Zukko-macOS*.dmg" if OS == "Darwin" else "Zukko-Setup-*.exe"
    found = []
    for f in folders:
        found += glob.glob(str(f / pattern))
        found += glob.glob(str(f / pattern.replace(".", " (*).")))  # "Zukko-...(1).dmg"
    return sorted(set(found))


def _trash_mac(path: str) -> bool:
    trash = Path.home() / ".Trash"
    try:
        target = trash / os.path.basename(path)
        n = 1
        while target.exists():
            target = trash / ("%s %d%s" % (Path(path).stem, n, Path(path).suffix))
            n += 1
        shutil.move(path, str(target))
        return True
    except Exception:
        script = 'tell application "Finder" to delete POSIX file "%s"' % path.replace('"', '\\"')
        return subprocess.call(["osascript", "-e", script], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) == 0


def _trash_windows(path: str) -> bool:
    ps = ("Add-Type -AssemblyName Microsoft.VisualBasic; "
          "[Microsoft.VisualBasic.FileIO.FileSystem]::DeleteFile('%s','OnlyErrorDialogs','SendToRecycleBin')"
          % path.replace("'", "''"))
    try:
        return subprocess.call(["powershell", "-NoProfile", "-WindowStyle", "Hidden", "-Command", ps],
                               creationflags=0x08000000) == 0
    except OSError:
        return False


def _eject_zukko_volumes():
    for vol in glob.glob("/Volumes/Zukko*"):
        if os.path.isdir(os.path.join(vol, "Zukko.app")):
            subprocess.call(["hdiutil", "detach", vol, "-quiet"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def eject(volume: str) -> None:
    if OS == "Darwin" and (volume.startswith("/Volumes/") or "zukko-mnt-" in volume):
        subprocess.call(["hdiutil", "detach", volume, "-quiet"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def _wait_for(pid: int, seconds: float = 20) -> None:
    import time
    end = time.time() + seconds
    while pid and time.time() < end:
        try:
            os.kill(pid, 0)
        except OSError:
            return
        time.sleep(0.25)


def _t(key):
    try:
        from .i18n import t
        return t(key)
    except Exception:
        return key


def _notify_mac(title, text):
    script = 'display notification "%s" with title "%s"' % (text.replace('"', "'"), title)
    subprocess.call(["osascript", "-e", script], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def _replace_app(app: Path, dest: Path) -> None:
    """Swap in the new bundle; on any failure put the old one back (never leaves you without Zukko)."""
    if not dest.exists():
        shutil.copytree(str(app), str(dest), symlinks=True)
        return
    old = dest.with_name("Zukko.app.old")
    if old.exists():
        shutil.rmtree(str(old), ignore_errors=True)
    dest.rename(old)
    try:
        shutil.copytree(str(app), str(dest), symlinks=True)
    except Exception:
        if dest.exists():
            shutil.rmtree(str(dest), ignore_errors=True)
        old.rename(dest)
        raise
    shutil.rmtree(str(old), ignore_errors=True)


def move_to_applications_if_needed(ask, silent: bool = False, wait_pid: int = 0) -> bool:
    """macOS: running from the disk image -> copy into /Applications ourselves and reopen.

    The copy is done by Zukko itself (no Terminal/bash), so macOS shows at most its own
    "Zukko wants to modify apps" prompt once. Returns True when this copy should quit.
    """
    app = _bundle()
    where = str(app or "")
    from_image = where.startswith("/Volumes/") or "zukko-mnt-" in where
    translocated = "/AppTranslocation/" in where  # opened straight from Downloads
    if OS != "Darwin" or not app or not (from_image or translocated):
        return False
    if not silent and not ask():
        return False
    _wait_for(wait_pid)
    volume = str(app.parent) if from_image else ""
    dest = Path("/Applications/Zukko.app")
    try:
        try:
            _replace_app(app, dest)
        except PermissionError:
            # macOS "App Management" blocked us: open the right Settings pane and retry for a minute.
            import time
            subprocess.Popen(["open", "x-apple.systempreferences:com.apple.settings.PrivacySecurity.extension?Privacy_AppBundles"])
            _notify_mac("Zukko", _t("inst_allow"))
            for _ in range(30):
                time.sleep(2)
                try:
                    _replace_app(app, dest)
                    break
                except PermissionError:
                    continue
            else:
                raise
        subprocess.call(["xattr", "-dr", "com.apple.quarantine", str(dest)],
                        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        args = ["open", "-n", str(dest)] + (["--args", "--cleanup-volume", volume] if volume else [])
        subprocess.Popen(args)
        return True
    except Exception as e:
        # macOS refused (App Management). Fall back to the familiar drag-to-Applications window.
        try:
            from .safety import log
            log("install copy failed: %s" % e)
        except Exception:
            pass
        subprocess.Popen(["open", volume or "/Applications"])
        try:
            import tkinter as tk
            from tkinter import messagebox
            from .i18n import t
            r = tk.Tk()
            r.withdraw()
            messagebox.showinfo("Zukko", t("inst_drag"))
            r.destroy()
        except Exception:
            pass
        return True


def cleanup_after_install(cfg: dict) -> int:
    """Eject the disk image and trash old installers once per version. Returns files trashed."""
    if not getattr(sys, "frozen", False) or cfg.get("cleaned_version") == VERSION:
        return 0
    trashed = 0
    try:
        if OS == "Darwin":
            app = _bundle()
            if app and not str(app).startswith("/Volumes/"):
                _eject_zukko_volumes()
                for f in _installers():
                    trashed += _trash_mac(f)
        elif OS == "Windows":
            for f in _installers():
                trashed += _trash_windows(f)
    finally:
        cfg["cleaned_version"] = VERSION
        config.save(cfg)
    return trashed
