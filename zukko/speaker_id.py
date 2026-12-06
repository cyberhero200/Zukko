"""Only the owner's voice: offline speaker verification with Vosk's x-vector model (~13 MB).

Enroll once (Settings → Voice → "Recognise my voice": read 5 short phrases). Afterwards every
phrase gets a voice fingerprint; phrases from other people, the TV or a video are ignored.
Everything stays on this computer.
"""

from __future__ import annotations

import json
import math
import zipfile

from . import config

SPK_NAME = "vosk-model-spk-0.4"
SPK_URL = "https://alphacephei.com/vosk/models/%s.zip" % SPK_NAME
RATE = 16000
LEVELS = {"soft": 0.30, "normal": 0.42, "strict": 0.55}

PHRASES_UZ = ["Zukko, bugun havo qanday?", "Menga Toshkentdagi yangiliklarni ayt.",
              "Spotifyni och va musiqa qo'y.", "Ertaga soat sakkizda uyg'otib qo'y.",
              "Bu mening ovozim, faqat meni eshit."]
PHRASES_EN = ["Zukko, what's the weather today?", "Tell me the latest news.",
              "Open Spotify and play some music.", "Wake me up at eight tomorrow.",
              "This is my voice, only listen to me."]


def spk_dir():
    return config.MODELS_DIR / SPK_NAME


def ready() -> bool:
    return (spk_dir() / "final.ext.raw").exists() or (spk_dir() / "mfcc.conf").exists()


def download(progress=None) -> None:
    from .net import urlopen
    config.MODELS_DIR.mkdir(parents=True, exist_ok=True)
    zpath = config.MODELS_DIR / (SPK_NAME + ".zip")
    with urlopen(SPK_URL, timeout=60) as r, open(zpath, "wb") as f:
        total = int(r.headers.get("Content-Length") or 0)
        done = 0
        while True:
            chunk = r.read(65536)
            if not chunk:
                break
            f.write(chunk)
            done += len(chunk)
            if progress and total:
                progress(done * 100 // total)
    with zipfile.ZipFile(zpath) as z:
        import os
        root = str(config.MODELS_DIR.resolve())
        for m in z.namelist():   # refuse paths that escape the models folder
            if os.path.commonpath([root, str((config.MODELS_DIR / m).resolve())]) != root:
                raise ValueError("bad zip entry")
        z.extractall(config.MODELS_DIR)
    zpath.unlink()


def cosine(a, b) -> float:
    if not a or not b or len(a) != len(b):
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    return dot / (na * nb) if na and nb else 0.0


def _normalize(v):
    n = math.sqrt(sum(x * x for x in v)) or 1.0
    return [x / n for x in v]


def average(vectors):
    vs = [_normalize(v) for v in vectors if v]
    if not vs:
        return None
    return _normalize([sum(col) / len(vs) for col in zip(*vs)])


def record_pcm(seconds: float = 4.0, progress=None) -> bytes:
    import time
    import sounddevice as sd
    frames = []
    with sd.RawInputStream(samplerate=RATE, channels=1, dtype="int16", blocksize=1600,
                           callback=lambda d, n, t, s: frames.append(bytes(d))):
        start = time.time()
        while time.time() - start < seconds:
            if progress:
                progress(max(0.0, seconds - (time.time() - start)))
            time.sleep(0.1)
    return b"".join(frames)


def vector(pcm: bytes, cfg: dict):
    """x-vector of one recording, or None."""
    import vosk
    vosk.SetLogLevel(-1)
    model = vosk.Model(str(config.model_dir(cfg)))
    rec = vosk.KaldiRecognizer(model, RATE)
    rec.SetSpkModel(vosk.SpkModel(str(spk_dir())))
    for i in range(0, len(pcm), 3200):
        rec.AcceptWaveform(pcm[i:i + 3200])
    return json.loads(rec.FinalResult()).get("spk")


def matches(owner, spk, frames: int, level: str = "normal"):
    """(accepted, similarity). Very short phrases are let through: too little audio to judge."""
    if not owner or not spk:
        return True, 1.0
    sim = cosine(owner, spk)
    if frames and frames < 60:
        return True, sim
    return sim >= LEVELS.get(level, LEVELS["normal"]), sim
