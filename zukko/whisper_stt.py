"""Accurate offline speech recognition: Uzbek-tuned Whisper (OvozifyLabs/whisper-small-uz-v1,
Apache-2.0) running through CTranslate2 int8 — ~250 MB once, no internet afterwards.

Vosk stays the always-on ear (wake word, live captions: tiny and cheap). After "Zukko", the
phrase you said is re-read by this model, which understands Uzbek much better and also
English/Russian words in the same sentence ("jarvis deb qidir", "Spotifyni och").

Light on purpose: only numpy + ctranslate2 + tokenizers (no torch, no ffmpeg). The model is
loaded on first use and unloaded after 10 idle minutes, so it costs RAM only while you talk.
"""

from __future__ import annotations

import os
import threading
import time

from . import config

MODEL_TAG = "models-stt-1"
ASSET = "zukko-stt-uz-small-int8.zip"
URL = "https://github.com/cyberhero200/zukko/releases/download/%s/%s" % (MODEL_TAG, ASSET)
SAMPLE_RATE = 16000
N_FFT, HOP, N_MELS, CHUNK = 400, 160, 80, 30


def model_dir():
    return config.MODELS_DIR / "whisper-uz-small-int8"


def ready() -> bool:
    d = model_dir()
    return (d / "model.bin").is_file() and (d / "tokenizer.json").is_file()


def deps_ok() -> bool:
    try:
        import ctranslate2  # noqa: F401
        import numpy  # noqa: F401
        import tokenizers  # noqa: F401
        return True
    except Exception:
        return False


def recommended() -> bool:
    """Download it automatically on computers with enough memory (it is optional otherwise)."""
    try:
        import psutil
        return psutil.virtual_memory().total >= 6 * 1024 ** 3
    except Exception:
        return False


def download(progress=None) -> None:
    """Fetch + verify (SHA-256) + unpack the model. progress(percent)."""
    import hashlib
    import re
    import zipfile
    from .net import urlopen
    config.MODELS_DIR.mkdir(parents=True, exist_ok=True)
    expected = None
    try:
        with urlopen(URL + ".sha256", timeout=20) as r:
            m = re.search(r"\b[0-9a-f]{64}\b", r.read().decode())
            expected = m.group(0) if m else None
    except Exception:
        expected = None
    part = config.MODELS_DIR / (ASSET + ".part")
    h = hashlib.sha256()
    with urlopen(URL, timeout=60) as r, open(part, "wb") as f:
        total = int(r.headers.get("Content-Length") or 0)
        done = 0
        while True:
            chunk = r.read(1024 * 256)
            if not chunk:
                break
            f.write(chunk)
            h.update(chunk)
            done += len(chunk)
            if progress and total:
                progress(min(99, done * 100 // total))
    if expected and h.hexdigest() != expected:
        part.unlink()
        raise IOError("checksum mismatch")
    target = model_dir()
    tmp = target.with_name(target.name + ".tmp")
    if tmp.exists():
        import shutil
        shutil.rmtree(str(tmp), ignore_errors=True)
    root = str(tmp.resolve()) if tmp.exists() else str(tmp)
    with zipfile.ZipFile(part) as z:
        for name in z.namelist():
            dest = os.path.normpath(os.path.join(root, name))
            if not dest.startswith(os.path.normpath(root)):
                raise ValueError("bad zip entry")
        z.extractall(str(tmp))
    part.unlink()
    if target.exists():
        import shutil
        shutil.rmtree(str(target), ignore_errors=True)
    os.replace(str(tmp), str(target))
    if progress:
        progress(100)


# --- features (Whisper's log-mel spectrogram, numpy port) ---------------------------------------
_MEL = None


def _mel_filters(np):
    global _MEL
    if _MEL is not None:
        return _MEL
    fftfreqs = np.fft.rfftfreq(n=N_FFT, d=1.0 / SAMPLE_RATE)
    mels = np.linspace(0.0, 45.245640471924965, N_MELS + 2)
    f_sp = 200.0 / 3
    freqs = f_sp * mels
    min_log_hz = 1000.0
    min_log_mel = min_log_hz / f_sp
    logstep = np.log(6.4) / 27.0
    log_t = mels >= min_log_mel
    freqs[log_t] = min_log_hz * np.exp(logstep * (mels[log_t] - min_log_mel))
    fdiff = np.diff(freqs)
    ramps = np.subtract.outer(freqs, fftfreqs)
    lower = -ramps[:-2] / fdiff[:-1][:, None]
    upper = ramps[2:] / fdiff[1:][:, None]
    weights = np.maximum(0, np.minimum(lower, upper))
    weights *= (2.0 / (freqs[2:N_MELS + 2] - freqs[:N_MELS]))[:, None]
    _MEL = weights.astype(np.float32)
    return _MEL


def log_mel(pcm16: bytes):
    import numpy as np
    audio = np.frombuffer(pcm16, dtype=np.int16).astype(np.float32) / 32768.0
    n = SAMPLE_RATE * CHUNK
    audio = audio[:n]
    audio = np.pad(audio, (0, n - len(audio)))
    window = (0.5 - 0.5 * np.cos(2 * np.pi * np.arange(N_FFT) / N_FFT)).astype(np.float32)   # periodic Hann
    padded = np.pad(audio, (N_FFT // 2, N_FFT // 2), mode="reflect")
    frames = 1 + (len(padded) - N_FFT) // HOP
    idx = np.arange(N_FFT)[None, :] + HOP * np.arange(frames)[:, None]
    stft = np.fft.rfft(padded[idx] * window, axis=1)
    power = (np.abs(stft) ** 2).T[:, :-1]                 # (201, 3000)
    mel = _mel_filters(np) @ power
    log_spec = np.log10(np.maximum(mel, 1e-10))
    log_spec = np.maximum(log_spec, log_spec.max() - 8.0)
    return ((log_spec + 4.0) / 4.0).astype(np.float32)    # (80, 3000)


# --- the model ---------------------------------------------------------------------------------
class Whisper:
    _lock = threading.Lock()
    _inst = None

    def __init__(self):
        import ctranslate2
        import tokenizers
        threads = max(1, min(6, (os.cpu_count() or 2) - 1))
        self.model = ctranslate2.models.Whisper(str(model_dir()), device="cpu", compute_type="int8",
                                                intra_threads=threads)
        self.tok = tokenizers.Tokenizer.from_file(str(model_dir() / "tokenizer.json"))
        self.used = time.time()

    @classmethod
    def get(cls):
        with cls._lock:
            if cls._inst is None:
                cls._inst = Whisper()
                threading.Thread(target=cls._reaper, daemon=True).start()
            cls._inst.used = time.time()
            return cls._inst

    @classmethod
    def _reaper(cls):
        while True:
            time.sleep(60)
            with cls._lock:
                if cls._inst is not None and time.time() - cls._inst.used > 600:
                    cls._inst = None          # free ~300 MB when you're not talking
                    return

    def _id(self, token):
        i = self.tok.token_to_id(token)
        if i is None:
            raise KeyError(token)
        return i

    def transcribe(self, pcm16: bytes, lang_hint: str = "uz", hotwords=None) -> str:
        import ctranslate2
        import numpy as np
        feats = ctranslate2.StorageView.from_array(np.ascontiguousarray(log_mel(pcm16)[None]))
        lang = lang_hint
        try:   # this model knows Uzbek, English and Russian: pick among those three
            probs = dict(self.model.detect_language(feats)[0])
            cand = {k: probs.get("<|%s|>" % k, 0.0) for k in ("uz", "en", "ru")}
            best = max(cand, key=cand.get)
            if cand[best] > 0.6 or best == lang_hint:
                lang = best
        except Exception:
            pass
        prompt = []
        if hotwords:   # names it should spell right: Zukko, your apps…
            prev = self.tok.encode(" " + ", ".join(hotwords)[:200], add_special_tokens=False).ids[-60:]
            prompt += [self._id("<|startofprev|>")] + prev
        prompt += [self._id("<|startoftranscript|>"), self._id("<|%s|>" % lang), self._id("<|transcribe|>"),
                   self._id("<|notimestamps|>")]
        try:
            res = self.model.generate(feats, [prompt], beam_size=3, max_length=128, suppress_blank=True,
                                      no_repeat_ngram_size=3, repetition_penalty=1.1, return_scores=True,
                                      return_no_speech_prob=True)[0]
        except TypeError:          # older CTranslate2 without these options
            res = self.model.generate(feats, [prompt], beam_size=3, max_length=128, suppress_blank=True,
                                      no_repeat_ngram_size=3, repetition_penalty=1.1)[0]
        eot = self._id("<|endoftext|>")
        ids = [i for i in res.sequences_ids[0] if i < eot]
        scores = getattr(res, "scores", None) or []
        self.last_logprob = float(scores[0]) if scores else 0.0          # average log-probability per token
        self.last_no_speech = float(getattr(res, "no_speech_prob", 0.0) or 0.0)
        return self.tok.decode(ids).strip()


def clean_audio(pcm16: bytes) -> bytes:
    """Make a phrase easier to read: drop the hum under 80 Hz, cut the silence before and after the words
    (keeping a little margin), and bring the voice to a steady level. Silence and hum are what make
    Whisper invent words."""
    import numpy as np
    x = np.frombuffer(pcm16, dtype=np.int16).astype(np.float32)
    if len(x) < SAMPLE_RATE // 4:
        return pcm16
    spec = np.fft.rfft(x)                                   # high-pass: zero everything under 80 Hz
    spec[: int(80 * len(x) / SAMPLE_RATE) + 1] = 0
    x = np.fft.irfft(spec, n=len(x))
    frame = SAMPLE_RATE // 50                               # 20 ms frames
    n = len(x) // frame
    if n >= 5:
        energy = np.sqrt((x[: n * frame].reshape(n, frame) ** 2).mean(axis=1))
        floor = np.percentile(energy, 15)
        # speech rises and falls (measured 25–35× between loud and quiet frames); steady noise, a fan or the
        # TV hiss barely changes (~1×). No real change in loudness → no words to read.
        if np.percentile(energy, 90) < max(floor, 1.0) * 3.0:
            return b""
        loud = np.nonzero(energy > max(floor * 3.0, energy.max() * 0.06, 60.0))[0]
        if len(loud):
            start = max(0, (loud[0] - 12) * frame)          # 240 ms before the first word
            end = min(len(x), (loud[-1] + 18) * frame)      # 360 ms after the last
            x = x[start:end]
    peak = float(np.abs(x).max()) if len(x) else 0.0
    if peak > 0:
        x = x * min(4.0, 0.9 * 32767 / peak)
    return np.clip(x, -32768, 32767).astype(np.int16).tobytes()


last_confidence = 1.0      # of the latest transcription: 0 (a guess) … 1 (sure)


def transcribe(pcm16: bytes, lang_hint: str = "uz", hotwords=None):
    """Text or None. Ignores very short / silent audio and what is probably not speech."""
    global last_confidence
    if len(pcm16) < SAMPLE_RATE * 2 * 0.4 or not ready() or not deps_ok():
        return None
    try:
        pcm16 = clean_audio(pcm16)
        if len(pcm16) < SAMPLE_RATE * 2 * 0.3:
            return None
        model = Whisper.get()
        text = model.transcribe(pcm16, lang_hint, hotwords)
    except Exception:
        return None
    logprob = getattr(model, "last_logprob", 0.0)
    no_speech = getattr(model, "last_no_speech", 0.0)
    if (no_speech > 0.6 and logprob < -0.7) or logprob < -1.6:
        return None                     # noise, a cough, the TV: not words
    import math
    last_confidence = max(0.0, min(1.0, math.exp(logprob))) if logprob else 1.0
    # Whisper sometimes "hears" a stock phrase in silence: drop the usual ones
    junk = {"", "rahmat.", "rahmat", "thank you.", "thanks for watching!", "продолжение следует...", "..."}
    return None if text.lower() in junk else text
