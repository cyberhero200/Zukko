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


NEURAL_VOICES = {
    "uz": {"male": "uz-UZ-SardorNeural", "female": "uz-UZ-MadinaNeural"},
    "en": {"male": "en-US-GuyNeural", "female": "en-US-JennyNeural"},
}


def _player():
    """A built-in way to play an mp3 on this computer (no extra packages)."""
    if sys.platform == "darwin":
        return "afplay"
    if os.name == "nt":
        return "mci"
    for p in ("mpg123", "ffplay", "mpv", "cvlc"):
        if shutil.which(p):
            return p
    return None


class Speaker:
    """Speaks replies.

    voice_engine (config):
      "auto"    natural neural voice when online, espeak-ng offline (default)
      "neural"  natural voice only (needs internet; falls back to espeak if it fails)
      "espeak"  always offline espeak-ng (lightest, robotic)
    Only the reply text goes online for the neural voice, never your microphone.
    """

    def __init__(self, cfg: dict):
        self.cfg = cfg
        self.exe, self.data = find_espeak(cfg)
        self._proc = None
        self._stopped = False
        self._lock = threading.Lock()
        self._neural_ok = True  # turned off after a failure for this session

    @property
    def available(self) -> bool:
        return self.exe is not None or self._neural_possible()

    def _neural_possible(self) -> bool:
        if self.cfg.get("voice_engine", "auto") == "espeak" or not self._neural_ok or not _player():
            return False
        try:
            import edge_tts  # noqa: F401
            return True
        except Exception:
            return False

    def speak(self, text: str) -> None:
        """Blocking: returns when speech is finished (or stopped)."""
        if not (self.cfg.get("speak", True) and text):
            return
        self._stopped = False
        if self._neural_possible() and self._speak_neural(text):
            return
        if self._stopped:
            return
        self._speak_espeak(text)

    # --- natural voice -----------------------------------------------------------
    def _speak_neural(self, text: str) -> bool:
        import asyncio
        import tempfile
        lang = "en" if self.cfg.get("language") == "en" else "uz"
        voice = self.cfg.get("neural_voice") or NEURAL_VOICES[lang][self.cfg.get("voice_gender", "male")]
        clean = prepare(text, english=(lang == "en"))
        out = os.path.join(tempfile.gettempdir(), "zukko_say.mp3")

        async def synth():
            import edge_tts
            rate = self.cfg.get("neural_rate", "+0%")
            await edge_tts.Communicate(clean, voice, rate=rate).save(out)

        try:
            loop = asyncio.new_event_loop()
            try:
                loop.run_until_complete(asyncio.wait_for(synth(), timeout=8))
            finally:
                loop.close()
        except Exception:
            self._neural_ok = False  # offline or blocked: use espeak for the rest of the session
            return False
        if self._stopped:
            return True
        return self._play(out)

    def _play(self, path: str) -> bool:
        player = _player()
        try:
            if player == "mci":
                import ctypes
                mci = ctypes.windll.winmm.mciSendStringW
                mci('close zukko', None, 0, None)
                if mci('open "%s" type mpegvideo alias zukko' % path, None, 0, None) != 0:
                    return False
                mci('play zukko wait', None, 0, None)
                mci('close zukko', None, 0, None)
                return True
            cmd = {"afplay": ["afplay", path], "mpg123": ["mpg123", "-q", path],
                   "ffplay": ["ffplay", "-nodisp", "-autoexit", "-loglevel", "quiet", path],
                   "mpv": ["mpv", "--really-quiet", "--no-video", path],
                   "cvlc": ["cvlc", "--play-and-exit", "--quiet", path]}[player]
            with self._lock:
                self._proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            self._proc.wait()
            return True
        except Exception:
            return False
        finally:
            self._proc = None

    # --- offline voice -------------------------------------------------------------
    def _speak_espeak(self, text: str) -> None:
        if not self.exe:
            return
        cmd = [self.exe]
        if self.data:
            cmd.append("--path=" + self.data)
        cmd += [
            "-v", ("en-us" if self.cfg.get("language") == "en" else "uz") + "+" + str(self.cfg.get("voice_variant", "m3")),
            "-s", str(self.cfg.get("voice_speed", 145)),
            "-p", str(self.cfg.get("voice_pitch", 45)),
            "-g", "3",  # small pause between words: clearer Uzbek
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
        self._stopped = True
        with self._lock:
            if self._proc and self._proc.poll() is None:
                self._proc.terminate()
        if os.name == "nt":
            try:
                import ctypes
                ctypes.windll.winmm.mciSendStringW('close zukko', None, 0, None)
            except Exception:
                pass
