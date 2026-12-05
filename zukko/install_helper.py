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


def move_to_applications_if_needed(ask) -> bool:
    """macOS: if running from the disk image, offer to install. Returns True if the app should quit."""
    app = _bundle()
    if OS != "Darwin" or not app or not str(app).startswith("/Volumes/"):
        return False
    if not ask():
        return False
    dest = Path("/Applications/Zukko.app")
    script = Path(tempfile.mkdtemp()) / "zukko_install.sh"
    script.write_text("""#!/bin/bash
while kill -0 {pid} 2>/dev/null; do sleep 0.3; done
rm -rf "{dest}"
ditto "{app}" "{dest}" || exit 1
xattr -dr com.apple.quarantine "{dest}" 2>/dev/null
open "{dest}"
""".format(pid=os.getpid(), app=app, dest=dest))
    script.chmod(0o755)
    subprocess.Popen(["/bin/bash", str(script)], start_new_session=True,
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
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
