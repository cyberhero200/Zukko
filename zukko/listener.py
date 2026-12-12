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

    def __init__(self, cfg: dict, on_text, on_partial=None, on_error=None, gate=None, pick=None, on_wake=None, choose=None,
                 on_rejected=None, incomplete=None):
        self.cfg = cfg
        self.incomplete = incomplete    # incomplete(text) → True: wait a moment for the rest of the sentence
        self.on_wake = on_wake          # called the instant the wake word is heard (keyword spotter)
        self.choose = choose            # bilingual: choose(main_text, other_text, other_confidence)
        self.on_rejected = on_rejected  # a phrase in someone else's voice was ignored
        self.last_audio = b""           # raw 16 kHz audio of the last phrase (for optional cloud refine)
        self.tap = None                 # callback(bytes) getting all microphone audio (meeting recording)
        self.accept_all = False         # meetings: hear every voice, not only the owner's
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

    def _wake_words(self):
        from .text import normalize
        words = {normalize(w) for w in self.cfg.get("wake_words", []) + [self.cfg.get("name", "zukko")] if w}
        words |= {"zukko", "zuko", "zukka", "suko", "sukko"}
        return {w for w in words if w and " " not in w}

    def _is_wake(self, text: str) -> bool:
        return any(w in self._wake_words() for w in (text or "").split())

    def _owner_check(self, vosk, rec) -> bool:
        """Attach the speaker-fingerprint model when "only my voice" is on and enrolled."""
        if not (self.cfg.get("owner_only") and self.cfg.get("owner_voice")):
            return False
        from . import speaker_id
        if not speaker_id.ready():
            return False
        try:
            rec.SetSpkModel(vosk.SpkModel(str(speaker_id.spk_dir())))
            return True
        except Exception:
            return False

    def _make_other(self, vosk):
        """Second-language recognizer (English for Uzbek users, Uzbek for English users), if downloaded."""
        if not self.cfg.get("bilingual", True) or not self.choose:
            return None
        other_cfg = {"language": "en" if self.cfg.get("language", "uz") == "uz" else "uz"}
        if not model_ready(other_cfg):
            return None
        try:
            rec = vosk.KaldiRecognizer(vosk.Model(str(config.model_dir(other_cfg))), SAMPLE_RATE)
            rec.SetWords(True)
            return rec
        except Exception:
            return None

    def _make_spotter(self, vosk, model):
        """A second, tiny recognizer limited to the wake words: fast and accurate keyword spotting."""
        if not self.on_wake or not self.cfg.get("wake_word", True):
            return None
        try:
            grammar = json.dumps(sorted(self._wake_words()) + ["[unk]"])
            return vosk.KaldiRecognizer(model, SAMPLE_RATE, grammar)
        except Exception:
            return None

    def _run(self) -> None:
        try:
            import sounddevice as sd
            import vosk
            vosk.SetLogLevel(-1)
            model = vosk.Model(str(config.model_dir(self.cfg)))
            rec = vosk.KaldiRecognizer(model, SAMPLE_RATE)
            kws = self._make_spotter(vosk, model)
            other = self._make_other(vosk)
            owner = self._owner_check(vosk, rec)
            # Vosk only reports the voice print in single-best results, so alternatives are used
            # only when "only my voice" is off.
            if self.pick and not owner:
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
            tap = self.tap
            if tap is not None:
                try:
                    tap(data)
                except Exception:
                    pass
            if not self.paused and (self.gate() or kws is not None):
                try:
                    audio.put_nowait(data)
                except queue.Full:
                    pass

        try:
            with sd.RawInputStream(samplerate=SAMPLE_RATE, blocksize=1600, dtype="int16",
                                   channels=1, callback=callback):
                was_paused = False
                ring = []            # last ~1.5 s, so "Zukko, soat necha" said in one breath is not cut
                held = None
                speaking_now = False
                utter = []           # audio of the current phrase
                open_gate = False
                hits, cool_until = 0, 0.0
                while not self._stop.is_set():
                    if self.paused or (kws is None and not self.gate()):
                        was_paused = True
                        self._stop.wait(0.1)
                        continue
                    if self.flush_requested:
                        self.flush_requested = False
                        was_paused = True
                    if was_paused:  # forget what was heard while we were talking
                        rec.Reset()
                        if kws is not None:
                            kws.Reset()
                        if other is not None:
                            other.Reset()
                        while not audio.empty():
                            audio.get_nowait()
                        ring, utter, hits = [], [], 0
                        held, speaking_now = None, False   # Zukko spoke: don't glue old words to new ones
                        was_paused = False
                    if held is not None and _clock() > held[2] and not speaking_now:
                        text_h, audio_h, _d = held      # nothing more came: act on what we have
                        held = None
                        self.last_audio = audio_h
                        self.on_text(text_h)
                    try:
                        data = audio.get(timeout=0.3)
                    except queue.Empty:
                        continue
                    ring = (ring + [data])[-15:]
                    # 1) keyword spotter: hears "Zukko" instantly, in every mode (like "Hey Siri")
                    if kws is not None:
                        if kws.AcceptWaveform(data):
                            heard = json.loads(kws.Result()).get("text", "")
                            hits = 2 if self._is_wake(heard) else 0
                        else:
                            hits = hits + 1 if self._is_wake(json.loads(kws.PartialResult()).get("partial", "")) else 0
                        if hits >= 2 and _clock() > cool_until:
                            hits, cool_until = 0, _clock() + 1.5   # one wake per word
                            kws.Reset()
                            try:
                                self.on_wake()
                            except Exception:
                                pass
                    # 2) full recognizer: only while the gate is open
                    if not self.gate():
                        if open_gate:
                            rec.Reset()
                            if other is not None:
                                other.Reset()
                            utter = []
                        open_gate = False
                        continue
                    if not open_gate:
                        open_gate = True
                        chunks = ring[:-1]
                        for chunk in chunks:      # replay the wake word and what came right after it
                            rec.AcceptWaveform(chunk)
                            if other is not None:
                                other.AcceptWaveform(chunk)
                        utter = list(chunks)
                    utter.append(data)
                    if other is not None:
                        other.AcceptWaveform(data)
                    if rec.AcceptWaveform(data):
                        result = json.loads(rec.Result())
                        text = _best(result, self.pick)
                        if owner and text and not self.accept_all:   # only the owner's voice
                            from .speaker_id import matches
                            ok, sim = matches(self.cfg.get("owner_voice"), result.get("spk"),
                                              result.get("spk_frames", 0), self.cfg.get("owner_level", "normal"))
                            if not ok:
                                if other is not None:
                                    other.Reset()
                                utter = []
                                self.on_partial("")
                                if self.on_rejected:
                                    self.on_rejected(text, sim)
                                continue
                        if other is not None:     # bilingual: did the user just speak the other language?
                            res = json.loads(other.FinalResult())
                            words = res.get("result") or []
                            conf = sum(w.get("conf", 0) for w in words) / len(words) if words else 0.0
                            if self.choose and res.get("text"):
                                try:
                                    text = self.choose(text, res["text"], conf) or text
                                except Exception:
                                    pass
                        phrase_audio = b"".join(utter)
                        utter = []
                        speaking_now = False
                        if held is not None:           # the rest of a sentence that paused in the middle
                            text = (held[0] + " " + text).strip() if text else held[0]
                            phrase_audio = held[1] + phrase_audio
                            held = None
                        elif text and self.incomplete is not None:
                            try:
                                wait = self.incomplete(text)
                            except Exception:
                                wait = False
                            if wait:
                                held = (text, phrase_audio, _clock() + 1.1)
                                self.on_partial(text + " …")
                                continue
                        self.last_audio = phrase_audio
                        self.on_partial("")
                        if text:
                            self.on_text(text)
                    else:
                        partial = json.loads(rec.PartialResult()).get("partial", "")
                        speaking_now = bool(partial)
                        if held is not None and partial:
                            held = (held[0], held[1], max(held[2], _clock() + 0.8))
                            self.on_partial(held[0] + " " + partial)
                        else:
                            self.on_partial(partial)
        except Exception as e:
            self.on_error("Microphone not found / Mikrofon topilmadi: %s" % e)


def _clock() -> float:
    import time as _t
    return _t.time()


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
