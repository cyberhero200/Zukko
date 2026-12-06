from zukko import apps
from zukko.brain import Brain
from zukko.intents import parse

FAKE = {"spotify": "/A/Spotify.app", "whatsapp": "/A/WhatsApp.app", "zoom.us": "/A/zoom.us.app",
        "google chrome": "/A/Google Chrome.app", "microsoft word": "/A/Microsoft Word.app"}


def test_resolve_spoken_names():
    for spoken, want in (("spotify", "spotify"), ("vatsap", "whatsapp"), ("zoom", "zoom.us"),
                         ("xrom", "google chrome"), ("vord", "microsoft word")):
        assert apps.resolve(spoken, FAKE)[0] == want
    assert apps.resolve("hujjatlar papkasi", FAKE) is None


def _brain(monkeypatch):
    b = Brain({"name": "Zukko"})
    launched = []
    monkeypatch.setattr(apps, "installed", lambda: FAKE)
    monkeypatch.setattr(apps, "launch", lambda target: launched.append(target) or True)
    return b, launched


def test_open_any_installed_app(monkeypatch):
    b, launched = _brain(monkeypatch)
    assert "ochilmoqda" in b.handle("Spotifyni och").text
    b.handle("Zoomni och")                      # used to be mistaken for "mute"
    assert launched == ["/A/Spotify.app", "/A/zoom.us.app"]


def test_two_commands_in_one_sentence(monkeypatch):
    b, launched = _brain(monkeypatch)
    import zukko.brain as zb
    monkeypatch.setattr(zb.time, "sleep", lambda s: None)
    monkeypatch.setattr(b.skills, "media", lambda action: "next:" + action)
    r = b.handle("Spotifyni och va keyingi qo'shiqni qo'y")
    assert launched == ["/A/Spotify.app"] and "next:next" in r.text


def test_download_is_offered_as_play(monkeypatch):
    b = Brain({"name": "Zukko"})
    played = []
    monkeypatch.setattr(b.skills, "youtube", lambda q, play=False: played.append((q, play)) or "ok")
    r = b.handle("YouTube'dan Yulduz Usmonova qo'shig'ini yuklab ol")
    assert "qo'yaymi" in r.text and not played
    b.handle("ha")
    assert played == [("yulduz usmonova qoshigini", True)]


def test_youtube_play_intent():
    it = parse("YouTubega kirib Yulduz Usmonova qo'shig'ini qo'y")
    assert it.name == "youtube" and it.args["play"] and it.args["query"] == "yulduz usmonova qoshigini"


def test_owner_voice_matching():
    from zukko import speaker_id
    me = speaker_id.average([[1.0, 0.1, 0.0], [0.9, 0.2, 0.1]])
    assert speaker_id.matches(me, [1.0, 0.15, 0.05], 200)[0]
    assert not speaker_id.matches(me, [-0.2, 1.0, 0.3], 200)[0]
    assert speaker_id.matches(me, [-0.2, 1.0, 0.3], 30)[0]      # too short to judge: let it through
    assert speaker_id.matches(None, [1, 2, 3], 200)[0]           # not enrolled
