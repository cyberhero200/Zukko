"""Zukko's mouth: speaks Uzbek offline with espeak-ng (about 2 MB, any old PC).

espeak-ng is found in this order: config "espeak_path", an ``espeak-ng``
folder next to the app (bundled builds), the system PATH, the default
Windows install folder.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import threading
from pathlib import Path

from .text import numbers_to_speech

_PATH_RE = re.compile(r"([A-Za-z]:\\\S+|/[\w./-]+)")


def _app_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(getattr(sys, "_MEIPASS", Path(sys.executable).parent))
    return Path(__file__).resolve().parent.parent


def find_espeak(cfg: dict):
    """Return (exe, data_dir_or_None) or (None, None)."""
    custom = cfg.get("espeak_path")
    if custom and Path(custom).exists():
        return str(custom), None
    exe_name = "espeak-ng.exe" if os.name == "nt" else "espeak-ng"
    exe_dir = Path(sys.executable).parent
    for base in (_app_dir(), exe_dir, exe_dir.parent / "Resources"):
        bundled = base / "espeak-ng" / exe_name
        if bundled.exists():
            return str(bundled), str(bundled.parent)
    for name in ("espeak-ng", "espeak"):
        found = shutil.which(name)
        if found:
            return found, None
    if os.name == "nt":
        for base in (os.environ.get("ProgramFiles", r"C:\Program Files"),
                     os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")):
            p = Path(base) / "eSpeak NG" / "espeak-ng.exe"
            if p.exists():
                return str(p), None
    return None, None


def prepare(text: str, english: bool = False) -> str:
    """Make text nice to hear: no file paths, numbers as Uzbek words."""
    text = _PATH_RE.sub("", text)
    text = text.replace("ʻ", "'").replace("’", "'").replace("ʼ", "'")
    if english:
        return text.strip(" :")
    text = text.replace("YouTube", "Yutub").replace("Google", "Gugl")
    return numbers_to_speech(text).strip(" :")


class Speaker:
    def __init__(self, cfg: dict):
        self.cfg = cfg
        self.exe, self.data = find_espeak(cfg)
        self._proc = None
        self._lock = threading.Lock()

    @property
    def available(self) -> bool:
        return self.exe is not None

    def speak(self, text: str) -> None:
        """Blocking: returns when speech is finished (or stopped)."""
        if not (self.available and self.cfg.get("speak", True) and text):
            return
        cmd = [self.exe]
        if self.data:
            cmd.append("--path=" + self.data)
        cmd += [
            "-v", ("en-us" if self.cfg.get("language") == "en" else "uz") + "+" + str(self.cfg.get("voice_variant", "m3")),
            "-s", str(self.cfg.get("voice_speed", 150)),
            "-p", str(self.cfg.get("voice_pitch", 45)),
            prepare(text, english=self.cfg.get("language") == "en"),
        ]
        flags = 0x08000000 if os.name == "nt" else 0
        try:
            with self._lock:
                self._proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL,
                                              stderr=subprocess.DEVNULL, creationflags=flags)
            self._proc.wait()
        except OSError:
            self.exe = None
        finally:
            self._proc = None

    def stop(self) -> None:
        with self._lock:
            if self._proc and self._proc.poll() is None:
                self._proc.terminate()
