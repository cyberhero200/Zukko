import time

from zukko.assistant import Assistant


def make():
    a = Assistant({"name": "Zukko", "language": "uz", "speak": False}, lambda kind, text: None)
    handled = []
    a.handle = handled.append
    return a, handled


def test_own_voice_tail_is_ignored_after_speaking():
    a, handled = make()
    a.last_utterance = "zukko xizmatingizda bugun havo issiq"
    a.echo_until = time.time() + 1.5
    a.awake_until = time.time() + 8
    a.on_heard("zuko xizmatingizda bugun havo")   # garbled echo, even with the name in it
    assert handled == []
    a.on_heard("soat nechi")                      # the user, right after
    assert handled == ["soat nechi"]


def test_echo_while_speaking_does_not_wake():
    a, handled = make()
    a.speaking = True
    a.current_utterance = "salom men zukko sizga qanday yordam beray"
    a.on_heard("men zukko sizga yordam")
    assert handled == []


def test_pick_alternative_prefers_actionable_guess():
    a, _ = make()
    a.awake_until = time.time() + 8
    assert a.pick_alternative(["qovun pishdi", "youtube och"]) == "youtube och"


def test_pick_alternative_prefers_wake_word_when_asleep():
    a, _ = make()
    assert a.pick_alternative(["juda", "zukko"]) == "zukko"


def test_partial_captions_hide_own_voice():
    got = []
    a = Assistant({"name": "Zukko", "language": "uz", "speak": False}, lambda kind, text: got.append((kind, text)))
    a.speaking = True
    a.current_utterance = "bugun havo issiq"
    a._on_partial("bugun havo")
    assert got == []
    a.speaking = False
    a.echo_until = 0
    a._on_partial("youtube och")
    assert got == [("partial", "youtube och")]
