import pytest

from zukko.brain import Brain


def test_log_mel_matches_whisper_shape_and_range():
    np = pytest.importorskip("numpy")
    from zukko.whisper_stt import log_mel
    t = np.arange(16000 * 2) / 16000
    pcm = (0.3 * np.sin(2 * np.pi * 300 * t) * 32767).astype(np.int16).tobytes()
    m = log_mel(pcm)
    assert m.shape == (80, 3000) and m.dtype == np.float32
    assert -2.0 <= float(m.min()) and float(m.max()) <= 3.0


def test_short_or_missing_model_returns_none():
    from zukko import whisper_stt
    assert whisper_stt.transcribe(b"\0" * 1000) is None


def test_better_text_prefers_accurate_recogniser(monkeypatch):
    from zukko import whisper_stt
    from zukko.assistant import Assistant
    a = Assistant({"name": "Zukko", "speak": False}, lambda k, t: None)

    class L:
        last_audio = b"\1\0" * 16000
    a.listener = L()
    monkeypatch.setattr(whisper_stt, "ready", lambda: True)
    monkeypatch.setattr(whisper_stt, "transcribe", lambda pcm, lang, hot: "jarvis deb qidir")
    assert a.better_text("jared step deb qidir") == "jarvis deb qidir"
    a.cfg["stt_engine"] = "vosk"
    assert a.better_text("jared step") == "jared step"


def test_point_at_something_on_screen(monkeypatch):
    b = Brain({"name": "Zukko", "ai": {"brain": "chatgpt", "providers": {"chatgpt": {"api_key": "k"}}}})
    monkeypatch.setattr(b.skills, "locate_on_screen", lambda target: (0.25, 0.75, "Save button"))
    r = b.handle("ekranda saqlash tugmasi qayerda")
    assert r.point == (0.25, 0.75, "Save button") and "Save button" in r.text
