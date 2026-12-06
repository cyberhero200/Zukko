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


_UZ_WORDS = [
    (r"\bYouTube\b", "Yutub"), (r"\bGoogle\b", "Gugl"), (r"\bWi-?Fi\b", "vay fay"), (r"\bAI\b", "sun'iy intellekt"),
    (r"\bIP\b", "ay pi"), (r"\bPDF\b", "pi di ef"), (r"\bCPU\b", "protsessor"), (r"\bRAM\b", "operativ xotira"),
    (r"\bUSD\b", "dollar"), (r"\bEUR\b", "yevro"), (r"\bRUB\b", "rubl"), (r"\bUZS\b", "so'm"),
    (r"\bGB\b", "gigabayt"), (r"\bMB\b", "megabayt"), (r"\bkm\b", "kilometr"), (r"\bkg\b", "kilogramm"),
    (r"°C|°", " daraja"), (r"%", " foiz"), (r"\bGitHub\b", "Githab"), (r"\bOllama\b", "Olama"),
    (r"\bChatGPT\b", "Chat Ji Pi Ti"), (r"\bTelegram\b", "Telegram"), (r"&", " va "), (r"\+", " qo'shuv "), (r"=", " teng "),
]
_UZ_MONTHS = ["yanvar", "fevral", "mart", "aprel", "may", "iyun", "iyul", "avgust", "sentabr", "oktabr", "noyabr", "dekabr"]
_EMOJI_RE = re.compile("[\U0001F000-\U0001FAFF\u2600-\u27BF\uFE0F\u200d]")
_URL_RE = re.compile(r"https?://\S+|www\.\S+")


def prepare(text: str, english: bool = False) -> str:
    """Make text nice to hear: no paths, links, emoji or markdown; numbers, dates, units as words."""
    text = _URL_RE.sub(" link " if english else " havola ", text or "")
    text = _PATH_RE.sub("", text)
    text = _EMOJI_RE.sub("", text)
    text = re.sub(r"[*_`#>]+", "", text)                       # markdown
    text = re.sub(r"(?m)^\s*[-•]\s+", "", text)               # bullet points
    text = re.sub(r"\s*[—–]\s*", ", ", text)                   # dashes become a short pause
    text = text.replace("ʻ", "'").replace("’", "'").replace("ʼ", "'")
    text = re.sub(r"(?<=\d) (?=\d{3}\b)", "", text)            # 1 285 050 -> 1285050
    if english:
        return re.sub(r"\s+", " ", text).strip(" :,")
    # 06.12.2026 -> 6-dekabr 2026-yil
    text = re.sub(r"\b(\d{1,2})\.(\d{1,2})\.(\d{4})\b",
                  lambda m: "%d-%s %s-yil" % (int(m.group(1)), _UZ_MONTHS[int(m.group(2)) - 1], m.group(3))
                  if 1 <= int(m.group(2)) <= 12 else m.group(0), text)
    for pat, rep in _UZ_WORDS:
        text = re.sub(pat, rep, text)
    text = numbers_to_speech(text)
    return re.sub(r"\s+", " ", text).strip(" :,")


NEURAL_VOICES = {
    "uz": {"male": "uz-UZ-SardorNeural", "female": "uz-UZ-MadinaNeural"},
    "en": {"male": "en-US-GuyNeural", "female": "en-US-JennyNeural"},
}


def split_sentences(text: str, first_max: int = 90, max_len: int = 220):
    """Short first piece (starts speaking sooner), then whole sentences."""
    import re
    parts = [p.strip() for p in re.split(r"(?<=[.!?…:;])\s+|\n+", text or "") if p.strip()]
    out = []
    for p in parts:
        limit = first_max if not out else max_len
        while len(p) > limit:
            cut = p.rfind(",", 0, limit)
            cut = cut if cut > 20 else p.rfind(" ", 0, limit)
            cut = cut if cut > 20 else limit
            out.append(p[:cut + 1].strip())
            p = p[cut + 1:].strip()
            limit = max_len
        if p:
            if out and len(out) > 1 and len(out[-1]) + len(p) < max_len:
                out[-1] += " " + p
            else:
                out.append(p)
    return out


def _cache_dir() -> str:
    from . import config
    d = os.path.join(str(config.DATA_DIR), "voice_cache")
    os.makedirs(d, exist_ok=True)
    return d


def _trim_cache(d: str, keep: int = 300) -> None:
    try:
        files = [os.path.join(d, f) for f in os.listdir(d) if f.endswith(".mp3")]
        if len(files) > keep:
            files.sort(key=os.path.getmtime)
            for f in files[:len(files) - keep]:
                os.remove(f)
    except OSError:
        pass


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
        self._neural_ok = True  # turned off after repeated failures for this session
        self._fails = 0
        self._own_ok = True

    @property
    def available(self) -> bool:
        return self.exe is not None or self._neural_possible()

    def _own_voice(self) -> bool:
        return (self.cfg.get("voice_engine") == "own" and self.cfg.get("eleven_key") and self.cfg.get("eleven_voice_id")
                and self._own_ok and bool(_player()))

    def _neural_possible(self) -> bool:
        if self._own_voice():
            return True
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
    # Fast start: the reply is cut into sentences; the first one is synthesised and starts
    # playing while the rest is still being made. Phrases said before come from a disk cache
    # (instant). If the voice service is slow (>3.5 s for the first sentence), espeak speaks
    # instead so the user never waits.
    def _speak_neural(self, text: str) -> bool:
        import queue
        lang = "en" if self.cfg.get("language") == "en" else "uz"
        voice = self.cfg.get("neural_voice") or NEURAL_VOICES[lang][self.cfg.get("voice_gender", "male")]
        rate = self.cfg.get("neural_rate", "+0%")
        if self._own_voice():
            voice, rate = "eleven:" + self.cfg["eleven_voice_id"], lang
        chunks = split_sentences(prepare(text, english=(lang == "en")))
        if not chunks:
            return True
        ready = queue.Queue()

        def make_all():
            for i, chunk in enumerate(chunks):
                if self._stopped:
                    break
                ready.put(self._synth(chunk, voice, rate, i))
            ready.put(None)

        threading.Thread(target=make_all, daemon=True).start()
        first = True
        while True:
            try:
                path = ready.get(timeout=3.5 if first else 10)
            except queue.Empty:
                path = False
            if self._stopped:
                return True
            if path is None:
                return True
            if not path:
                self._fails += 1
                if self._fails >= 2:
                    self._neural_ok = False  # offline or blocked: espeak for the rest of the session
                return not first  # half-spoken: stop; nothing spoken yet: espeak takes over
            self._fails = 0
            first = False
            if not self._play(path):
                return False

    def _synth(self, chunk: str, voice: str, rate: str, i: int):
        """mp3 path for one sentence (cached), or False."""
        import asyncio
        import hashlib
        key = hashlib.sha1(("%s|%s|%s" % (voice, rate, chunk)).encode("utf-8")).hexdigest()
        cache = _cache_dir()
        cached = os.path.join(cache, key + ".mp3")
        if os.path.isfile(cached) and os.path.getsize(cached) > 0:
            return cached
        tmp = cached + ".part%d" % i
        if voice.startswith("eleven:"):
            try:
                from .voice_clone import speak_mp3
                audio = speak_mp3(self.cfg["eleven_key"], voice.split(":", 1)[1], chunk, lang=rate,
                                  model=self.cfg.get("eleven_model", ""))
                with open(tmp, "wb") as f:
                    f.write(audio)
                os.replace(tmp, cached)
                _trim_cache(cache)
                return cached
            except Exception as e:
                try:
                    from .safety import log
                    log("own voice failed: %s" % e)
                except Exception:
                    pass
                self._own_ok = False   # quota/key problem: Sardor/Madina take over this session
                return self._synth(chunk, NEURAL_VOICES["en" if rate == "en" else "uz"][self.cfg.get("voice_gender", "male")],
                                   self.cfg.get("neural_rate", "+0%"), i)

        async def synth():
            import edge_tts
            await edge_tts.Communicate(chunk, voice, rate=rate).save(tmp)

        try:
            loop = asyncio.new_event_loop()
            try:
                loop.run_until_complete(asyncio.wait_for(synth(), timeout=10))
            finally:
                loop.close()
            os.replace(tmp, cached)
            _trim_cache(cache)
            return cached
        except Exception:
            try:
                os.remove(tmp)
            except OSError:
                pass
            return False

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

    def chime(self) -> None:
        """A short "I'm listening" sound (non-blocking), like Siri's."""
        try:
            if sys.platform == "darwin":
                snd = "/System/Library/Sounds/Tink.aiff"
                if os.path.exists(snd):
                    subprocess.Popen(["afplay", "-v", "0.6", snd], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            elif os.name == "nt":
                import winsound
                winsound.MessageBeep(0x40)
            else:
                for snd in ("/usr/share/sounds/freedesktop/stereo/message.oga",
                            "/usr/share/sounds/freedesktop/stereo/bell.oga"):
                    if os.path.exists(snd) and shutil.which("paplay"):
                        subprocess.Popen(["paplay", snd], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                        break
        except Exception:
            pass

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
