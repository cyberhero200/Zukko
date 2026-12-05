from types import SimpleNamespace

from zukko.hotkeys import from_tk_event, pretty_hotkey


def test_pretty():
    assert pretty_hotkey("<ctrl>+<alt>+z").lower().startswith("ctrl+")
    assert pretty_hotkey("<ctrl>+<alt>+z").endswith("+Z")
    assert pretty_hotkey("") == ""


def test_recorder_builds_spec():
    held = set()
    assert from_tk_event(SimpleNamespace(keysym="Control_L"), held) is None
    assert from_tk_event(SimpleNamespace(keysym="Shift_L"), held) is None
    assert from_tk_event(SimpleNamespace(keysym="space"), held) == "<ctrl>+<shift>+<space>"
    assert from_tk_event(SimpleNamespace(keysym="k"), set()) is None   # plain letter rejected
    assert from_tk_event(SimpleNamespace(keysym="F8"), set()) == "<f8>"


def test_shortcut_only_mode_drops_speech_unless_awake():
    import time
    from zukko.assistant import Assistant
    cfg = {"name": "Zukko", "listen_mode": "hotkey", "wake_words": ["zukko"], "speak": False}
    handled = []
    a = Assistant(cfg, lambda k, t: None)
    a.handle = handled.append
    a.on_heard("zukko soat necha")     # not awake: ignored even with the wake word
    assert handled == [] and not a._gate()
    a.awake_until = time.time() + 5     # shortcut pressed
    assert a._gate()
    a.on_heard("soat necha")
    assert handled == ["soat necha"]


def test_wake_mode_needs_zukko():
    from zukko.assistant import Assistant
    cfg = {"name": "Zukko", "listen_mode": "wake", "wake_words": ["zukko"], "speak": False}
    handled = []
    a = Assistant(cfg, lambda k, t: None)
    a.handle = handled.append
    a.on_heard("soat necha")
    assert handled == []
    a.on_heard("zukko soat necha")
    assert handled == ["soat necha"]
