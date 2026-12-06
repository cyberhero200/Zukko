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
    cfg = {"name": "Zukko", "listen_mode": "hotkey", "wake_words": ["zukko"], "speak": False, "wake_word": False}
    handled = []
    a = Assistant(cfg, lambda k, t: None)
    a.handle = handled.append
    a.on_heard("zukko soat necha")     # wake word switched off: ignored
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


def test_barge_in_wake_word_interrupts_but_echo_does_not():
    from zukko.assistant import Assistant
    cfg = {"name": "Zukko", "listen_mode": "wake", "wake_words": ["zukko"], "speak": False}
    handled, stopped = [], []
    a = Assistant(cfg, lambda k, t: None)
    a.handle = handled.append
    a.speaker.stop = lambda: stopped.append(1)
    a.speaking = True
    a.current_utterance = "hozir soat on tort dan ottiz daqiqa otdi"
    a.on_heard("hozir soat on tort")            # its own voice
    assert handled == [] and stopped == []
    a.on_heard("zukko youtubeni och")            # the user interrupts
    assert stopped and handled == ["youtubeni och"]
    a.on_heard("toxta")                          # stop word cancels
    assert a.awake_until == 0


def test_wake_word_works_in_every_mode_like_siri():
    from zukko.assistant import Assistant
    cfg = {"name": "Zukko", "listen_mode": "hotkey", "wake_words": ["zukko"], "speak": False}
    handled, events = [], []
    a = Assistant(cfg, lambda k, t: events.append(k))
    a.handle = handled.append
    a.on_heard("zukko soat necha")
    assert handled == ["soat necha"]
    a.on_wake_word()                   # keyword spotter fired
    assert a._gate() and "wake" in events


def test_own_name_while_speaking_does_not_wake():
    from zukko.assistant import Assistant
    events = []
    a = Assistant({"name": "Zukko", "speak": False}, lambda k, t: events.append(k))
    a.speaking = True
    a.current_utterance = "men zukko sizga yordam beraman"
    a.on_wake_word()
    assert "wake" not in events


def test_keyword_spotter_words():
    from zukko.listener import Listener
    lst = Listener({"name": "Zukko", "wake_words": ["zukko"]}, lambda t: None)
    assert lst._is_wake("[unk] zukko") and lst._is_wake("zuko")
    assert not lst._is_wake("[unk] salom")
