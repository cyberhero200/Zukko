"""Zukko's ears: offline Uzbek speech recognition with Vosk.

Uses the small Uzbek model (49 MB download, ~300 MB RAM, runs fine on
old dual-core laptops). Nothing ever leaves the computer.
"""

from __future__ import annotations

import json
import queue
import shutil
import threading
import urllib.request
import zipfile

from . import config
from .net import urlopen

SAMPLE_RATE = 16000


def deps_ok() -> bool:
    try:
        import sounddevice  # noqa: F401
        import vosk  # noqa: F401
        return True
    except Exception:
        return False


def model_ready(cfg: dict) -> bool:
    return (config.model_dir(cfg) / "am").exists() or (config.model_dir(cfg) / "conf").exists()


def download_model(progress=None, cfg=None) -> None:
    """Download and unpack the speech model for the chosen language into ~/.zukko/models."""
    cfg = cfg or {"language": "uz"}
    config.MODELS_DIR.mkdir(parents=True, exist_ok=True)
    zpath = config.MODELS_DIR / (config.model_name(cfg) + ".zip")
    tmp = zpath.with_suffix(".part")
    with urlopen(config.model_url(cfg), timeout=30) as r, open(tmp, "wb") as f:
        total = int(r.headers.get("Content-Length") or 0)
        done = 0
        while True:
            chunk = r.read(64 * 1024)
            if not chunk:
                break
            f.write(chunk)
            done += len(chunk)
            if progress and total:
                progress(done * 100 // total)
    tmp.replace(zpath)
    with zipfile.ZipFile(zpath) as z:
        z.extractall(config.MODELS_DIR)
    zpath.unlink()


class Listener:
    """Background thread that turns microphone audio into text."""

    def __init__(self, cfg: dict, on_text, on_partial=None, on_error=None, gate=None, pick=None):
        self.cfg = cfg
        self.pick = pick                # choose among recognition alternatives
        self.flush_requested = False    # drop buffered audio (e.g. the tail of Zukko's own voice)
        self.on_text = on_text
        self.on_partial = on_partial or (lambda t: None)
        self.on_error = on_error or (lambda e: None)
        self.paused = False     # True while Zukko is talking (so it won't hear itself)
        self.level = 0.0        # 0..1 microphone loudness, for the orb animation
        self.gate = gate or (lambda: True)  # False = drop audio (shortcut-only mode while not awake)
        self._stop = threading.Event()
        self._thread = None

    def start(self) -> None:
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()

    def flush(self) -> None:
        self.flush_requested = True

    def _run(self) -> None:
        try:
            import sounddevice as sd
            import vosk
            vosk.SetLogLevel(-1)
            model = vosk.Model(str(config.model_dir(self.cfg)))
            rec = vosk.KaldiRecognizer(model, SAMPLE_RATE)
            if self.pick:
                try:
                    rec.SetMaxAlternatives(4)   # several guesses; Zukko keeps the one that makes sense
                except Exception:
                    pass
        except Exception as e:  # missing libs, broken model...
            self.on_error("Speech recognition failed / Nutqni tanish ishga tushmadi: %s" % e)
            return

        audio = queue.Queue(maxsize=50)

        agc = {"gain": 1.0}

        def callback(indata, frames, time, status):
            data = bytes(indata)
            try:
                import array as _array
                samples = _array.array("h", data)
                peak = max(max(samples), -min(samples)) if samples else 0
                self.level = min(1.0, peak / 12000.0)
                # Gentle auto-gain: quiet laptop mics / far speakers get lifted (max x4),
                # so Vosk hears words instead of mush. Noise (peak < 600) is left alone.
                if peak > 600:
                    target = max(1.0, min(4.0, 9000.0 / peak))
                    agc["gain"] += (target - agc["gain"]) * 0.2
                g = agc["gain"]
                if g > 1.05:
                    samples = _array.array("h", (max(-32768, min(32767, int(v * g))) for v in samples))
                    data = samples.tobytes()
            except Exception:
                pass
            if not self.paused and self.gate():
                try:
                    audio.put_nowait(data)
                except queue.Full:
                    pass

        try:
            with sd.RawInputStream(samplerate=SAMPLE_RATE, blocksize=1600, dtype="int16",
                                   channels=1, callback=callback):
                was_paused = False
                while not self._stop.is_set():
                    if self.paused or not self.gate():
                        was_paused = True
                        self._stop.wait(0.1)
                        continue
                    if self.flush_requested:
                        self.flush_requested = False
                        was_paused = True
                    if was_paused:  # forget what was heard while we were talking
                        rec.Reset()
                        while not audio.empty():
                            audio.get_nowait()
                        was_paused = False
                    try:
                        data = audio.get(timeout=0.3)
                    except queue.Empty:
                        continue
                    if rec.AcceptWaveform(data):
                        text = _best(json.loads(rec.Result()), self.pick)
                        self.on_partial("")
                        if text:
                            self.on_text(text)
                    else:
                        self.on_partial(json.loads(rec.PartialResult()).get("partial", ""))
        except Exception as e:
            self.on_error("Microphone not found / Mikrofon topilmadi: %s" % e)


def _best(result: dict, pick=None) -> str:
    """Vosk result -> text. With alternatives, let `pick` choose the one that makes sense."""
    alts = [a.get("text", "").strip() for a in result.get("alternatives", []) if a.get("text", "").strip()]
    if not alts:
        return result.get("text", "").strip()
    if pick:
        try:
            return pick(alts) or alts[0]
        except Exception:
            return alts[0]
    return alts[0]


def remove_model(cfg=None) -> None:
    shutil.rmtree(config.model_dir(cfg or {"language": "uz"}), ignore_errors=True)


def import_from_downloads(cfg=None) -> bool:
    """Install a model the user downloaded with the browser (zip or folder in Downloads/Desktop)."""
    import os
    from pathlib import Path
    cfg = cfg or {"language": "uz"}
    name = config.model_name(cfg)
    home = Path.home()
    for folder in (home / "Downloads", home / "Desktop", home / "Yuklamalar"):
        z, d = folder / (name + ".zip"), folder / name
        try:
            config.MODELS_DIR.mkdir(parents=True, exist_ok=True)
            if d.is_dir() and ((d / "am").exists() or (d / "conf").exists()):
                shutil.copytree(str(d), str(config.MODELS_DIR / name), dirs_exist_ok=True)
                return True
            if z.is_file():
                with zipfile.ZipFile(str(z)) as zf:
                    zf.extractall(str(config.MODELS_DIR))
                return model_ready(cfg)
        except Exception:
            continue
    return False
