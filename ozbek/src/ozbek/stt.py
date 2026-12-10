"""Offline Uzbek speech recognition.

    from ozbek.stt import Transcriber
    stt = Transcriber()                 # downloads the model once (~210 MB), then works offline
    print(stt.transcribe_file("ovoz.wav"))

The model is OvozifyLabs/whisper-small-uz-v1 (Apache-2.0), converted to CTranslate2 int8. It runs on
the CPU with only numpy + ctranslate2 + tokenizers — no PyTorch, no ffmpeg — so it fits old computers.
Install the extra dependencies with:  pip install "ozbek[stt]"
"""

from __future__ import annotations

import array
import hashlib
import os
import re
import shutil
import threading
import urllib.request
import wave
import zipfile
from pathlib import Path

__all__ = ["Transcriber", "download_model", "model_path", "read_wav", "split_points", "MODEL_URL"]

MODEL_URL = "https://github.com/cyberhero200/zukko/releases/download/models-stt-1/zukko-stt-uz-small-int8.zip"
SAMPLE_RATE = 16000
N_FFT, HOP, N_MELS, CHUNK = 400, 160, 80, 30
JUNK = {"", "rahmat.", "rahmat", "thank you.", "thanks for watching!", "продолжение следует...", "..."}


def model_path() -> Path:
    base = os.environ.get("OZBEK_HOME") or os.path.join(os.path.expanduser("~"), ".cache", "ozbek")
    return Path(base) / "whisper-uz-small-int8"


def _ready(path: Path) -> bool:
    return (path / "model.bin").is_file() and (path / "tokenizer.json").is_file()


def download_model(path=None, progress=None, url: str = MODEL_URL) -> Path:
    """Download, verify (SHA-256 published next to the file) and unpack the model. progress(percent)."""
    target = Path(path) if path else model_path()
    if _ready(target):
        return target
    target.parent.mkdir(parents=True, exist_ok=True)
    expected = None
    try:
        with urllib.request.urlopen(url + ".sha256", timeout=20) as r:
            m = re.search(r"\b[0-9a-f]{64}\b", r.read().decode())
            expected = m.group(0) if m else None
    except Exception:
        expected = None
    part = target.parent / (target.name + ".zip.part")
    h = hashlib.sha256()
    with urllib.request.urlopen(url, timeout=60) as r, open(part, "wb") as f:
        total = int(r.headers.get("Content-Length") or 0)
        done = 0
        while True:
            chunk = r.read(1 << 18)
            if not chunk:
                break
            f.write(chunk)
            h.update(chunk)
            done += len(chunk)
            if progress and total:
                progress(min(99, done * 100 // total))
    if expected and h.hexdigest() != expected:
        part.unlink()
        raise IOError("model checksum mismatch")
    tmp = target.with_name(target.name + ".tmp")
    shutil.rmtree(str(tmp), ignore_errors=True)
    root = os.path.normpath(str(tmp.resolve()))
    with zipfile.ZipFile(part) as z:
        for name in z.namelist():                       # refuse "../" tricks
            if not os.path.normpath(os.path.join(root, name)).startswith(root):
                raise ValueError("unsafe path in model archive: %s" % name)
        z.extractall(str(tmp))
    part.unlink()
    shutil.rmtree(str(target), ignore_errors=True)
    os.replace(str(tmp), str(target))
    if progress:
        progress(100)
    return target


# --- audio -----------------------------------------------------------------------------------------
def read_wav(path) -> bytes:
    """16 kHz mono 16-bit PCM from a .wav file (stereo is mixed down, other rates are resampled)."""
    import numpy as np
    with wave.open(str(path), "rb") as w:
        rate, channels, width = w.getframerate(), w.getnchannels(), w.getsampwidth()
        raw = w.readframes(w.getnframes())
    if width == 1:
        audio = (np.frombuffer(raw, dtype=np.uint8).astype(np.float32) - 128) / 128.0
    elif width == 2:
        audio = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    elif width == 4:
        audio = np.frombuffer(raw, dtype=np.int32).astype(np.float32) / 2147483648.0
    else:
        raise ValueError("unsupported sample width: %d bytes" % width)
    if channels > 1:
        audio = audio.reshape(-1, channels).mean(axis=1)
    if rate != SAMPLE_RATE and len(audio):
        n = int(round(len(audio) * SAMPLE_RATE / float(rate)))
        audio = np.interp(np.linspace(0, len(audio) - 1, n), np.arange(len(audio)), audio)
    return (np.clip(audio, -1, 1) * 32767).astype(np.int16).tobytes()


def split_points(pcm16: bytes, chunk_s: int = 25, rate: int = SAMPLE_RATE):
    """Byte offsets that cut long audio into ≤chunk_s pieces at the quietest moment of each piece's last 5 s."""
    total = len(pcm16) // 2
    step, win = int(chunk_s * rate), int(0.1 * rate)
    samples = array.array("h", pcm16[:total * 2])
    cuts, pos = [], 0
    while total - pos > step:
        lo, hi = pos + step - 5 * rate, pos + step
        best, best_e = hi, None
        for start in range(lo, hi - win, win):
            e = sum(abs(v) for v in samples[start:start + win:8])
            if best_e is None or e < best_e:
                best, best_e = start + win // 2, e
        cuts.append(best * 2)
        pos = best
    return cuts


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
    """Whisper's 80-band log-mel spectrogram of up to 30 s of audio (numpy port, same numbers)."""
    import numpy as np
    audio = np.frombuffer(pcm16, dtype=np.int16).astype(np.float32) / 32768.0
    n = SAMPLE_RATE * CHUNK
    audio = np.pad(audio[:n], (0, max(0, n - len(audio[:n]))))
    window = (0.5 - 0.5 * np.cos(2 * np.pi * np.arange(N_FFT) / N_FFT)).astype(np.float32)
    padded = np.pad(audio, (N_FFT // 2, N_FFT // 2), mode="reflect")
    frames = 1 + (len(padded) - N_FFT) // HOP
    idx = np.arange(N_FFT)[None, :] + HOP * np.arange(frames)[:, None]
    power = (np.abs(np.fft.rfft(padded[idx] * window, axis=1)) ** 2).T[:, :-1]
    log_spec = np.log10(np.maximum(_mel_filters(np) @ power, 1e-10))
    log_spec = np.maximum(log_spec, log_spec.max() - 8.0)
    return ((log_spec + 4.0) / 4.0).astype(np.float32)


# --- the model -------------------------------------------------------------------------------------
class Transcriber:
    """Thread-safe; load once and reuse. `threads` defaults to CPU cores − 1 (max 6)."""

    def __init__(self, path=None, threads=None, download: bool = True, progress=None):
        import ctranslate2
        import tokenizers
        p = Path(path) if path else model_path()
        if not _ready(p):
            if not download:
                raise FileNotFoundError("model not found in %s (call download_model())" % p)
            p = download_model(p, progress)
        threads = threads or max(1, min(6, (os.cpu_count() or 2) - 1))
        self.model = ctranslate2.models.Whisper(str(p), device="cpu", compute_type="int8", intra_threads=threads)
        self.tok = tokenizers.Tokenizer.from_file(str(p / "tokenizer.json"))
        self._lock = threading.Lock()

    def _id(self, token):
        i = self.tok.token_to_id(token)
        if i is None:
            raise KeyError(token)
        return i

    def transcribe(self, pcm16: bytes, language: str = "uz", hotwords=None, beam_size: int = 3) -> str:
        """Up to 30 s of 16 kHz mono PCM16 → text. language: "uz", "en", "ru" or "auto".
        hotwords: names to spell right ("Zukko", "Toshkent")."""
        import ctranslate2
        import numpy as np
        if len(pcm16) < SAMPLE_RATE * 2 * 0.3:
            return ""
        feats = ctranslate2.StorageView.from_array(np.ascontiguousarray(log_mel(pcm16)[None]))
        lang = language
        with self._lock:
            if language == "auto":
                probs = dict(self.model.detect_language(feats)[0])
                lang = max(("uz", "en", "ru"), key=lambda k: probs.get("<|%s|>" % k, 0.0))
            prompt = []
            if hotwords:
                prev = self.tok.encode(" " + ", ".join(hotwords)[:200], add_special_tokens=False).ids[-60:]
                prompt += [self._id("<|startofprev|>")] + prev
            prompt += [self._id("<|startoftranscript|>"), self._id("<|%s|>" % lang), self._id("<|transcribe|>"),
                       self._id("<|notimestamps|>")]
            res = self.model.generate(feats, [prompt], beam_size=beam_size, max_length=200, suppress_blank=True,
                                      no_repeat_ngram_size=3, repetition_penalty=1.1)[0]
        eot = self._id("<|endoftext|>")
        text = self.tok.decode([i for i in res.sequences_ids[0] if i < eot]).strip()
        return "" if text.lower() in JUNK else text

    def transcribe_long(self, pcm16: bytes, language: str = "uz", hotwords=None, progress=None):
        """Any length: cut at pauses into ≤25 s pieces. Returns [(start seconds, text)]."""
        bounds = [0] + split_points(pcm16) + [len(pcm16)]
        out = []
        for i in range(len(bounds) - 1):
            text = self.transcribe(pcm16[bounds[i]:bounds[i + 1]], language, hotwords)
            if text:
                out.append((bounds[i] / 2.0 / SAMPLE_RATE, text))
            if progress:
                progress(i + 1, len(bounds) - 1)
        return out

    def transcribe_file(self, path, language: str = "uz", hotwords=None) -> str:
        return " ".join(text for _, text in self.transcribe_long(read_wav(path), language, hotwords))
