"""Hearing: cleaning audio for Whisper, rejecting noise, choosing between two hearings, joining a
sentence that paused in the middle."""

import time

import pytest

np = pytest.importorskip("numpy")

from zukko import whisper_stt  # noqa: E402

RATE = 16000


def _pcm(x):
    return np.clip(x, -32768, 32767).astype(np.int16).tobytes()


def _speechlike(seconds=1.0, seed=0):
    """Syllable-like bursts: loud, quiet, loud… like a voice (not a real voice, but the same envelope)."""
    rng = np.random.default_rng(seed)
    n = int(seconds * RATE)
    t = np.arange(n) / RATE
    envelope = (np.sin(2 * np.pi * 4 * t) > 0.1).astype(np.float32)          # ~4 syllables a second
    return (rng.normal(0, 1, n) * 5000 + 4000 * np.sin(2 * np.pi * 220 * t)) * envelope


def test_clean_audio_trims_silence_and_keeps_the_words():
    words = _speechlike(1.0)
    padded = np.concatenate([np.zeros(RATE * 2), words, np.zeros(RATE * 2)])
    out = np.frombuffer(whisper_stt.clean_audio(_pcm(padded)), dtype=np.int16)
    assert 0.9 * RATE < len(out) < 1.9 * RATE          # 5 s in, ~1 s of words + small margins out


def test_clean_audio_rejects_steady_noise():
    rng = np.random.default_rng(1)
    assert whisper_stt.clean_audio(_pcm(rng.normal(0, 400, RATE * 3))) == b""
    fan = 600 * np.sin(2 * np.pi * 120 * np.arange(RATE * 3) / RATE) + rng.normal(0, 200, RATE * 3)
    assert whisper_stt.clean_audio(_pcm(fan)) == b""


def test_clean_audio_removes_mains_hum():
    hum = 3000 * np.sin(2 * np.pi * 50 * np.arange(RATE) / RATE)
    out = np.frombuffer(whisper_stt.clean_audio(_pcm(_speechlike(1.0) + hum)), dtype=np.int16).astype(np.float32)
    spec = np.abs(np.fft.rfft(out))
    freqs = np.fft.rfftfreq(len(out), 1 / RATE)
    assert spec[(freqs > 45) & (freqs < 55)].max() < spec[(freqs > 200) & (freqs < 240)].max() * 0.05


@pytest.fixture
def assistant(tmp_path, monkeypatch):
    from zukko.assistant import Assistant
    return Assistant({"name": "Zukko"}, lambda kind, text: None)


def test_choose_hearing_prefers_the_version_that_makes_sense(assistant):
    pick = assistant.choose_hearing
    assert pick("bugungi rejam", "bu pulga kamgulay", 0.9) == "bugungi rejam"        # Whisper heard nonsense
    assert pick("soat nichi", "soat nechi", 0.9) == "soat nechi"                       # Whisper fixed it
    assert pick("ovozni balandlat", "ovozni pasaytir", 0.2) == "ovozni balandlat"      # Whisper unsure
    assert pick("", "salom", 0.5) == "salom" and pick("salom", "", 0.5) == "salom"


def test_incomplete_fragments_wait_for_the_rest(assistant):
    assistant.awake_until = time.time() + 10
    assert assistant._incomplete("zukko spotifyni")           # half a command
    assert assistant._incomplete("ertaga soat")
    assert not assistant._incomplete("zukko")                 # just the wake word: act now
    assert not assistant._incomplete("spotifyni och")         # complete
    assert not assistant._incomplete("bugungi rejam")
    assistant.awake_until = 0
    assert not assistant._incomplete("nimadir gapirdi")       # not talking to Zukko
