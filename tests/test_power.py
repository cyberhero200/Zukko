import time

from zukko import apps, power, routines
from zukko.brain import Brain

FAKE = {"spotify": "/A/Spotify.app", "google chrome": "/A/Google Chrome.app", "slack": "/A/Slack.app",
        "notes": "/S/Notes.app", "telegram": "/A/Telegram.app"}


def _brain(monkeypatch):
    monkeypatch.setattr(apps, "installed", lambda: FAKE)
    return Brain({"name": "Zukko", "shortcuts": {}, "routines": []})


def test_arrange_windows(monkeypatch):
    b = _brain(monkeypatch)
    placed = []
    monkeypatch.setattr(power, "place_window", lambda name, target, pos: placed.append((name, pos)) or True)
    r = b.handle("Spotify chapda, Chrome o'ngda")
    assert placed == [("spotify", "left"), ("google chrome", "right")] and "Joylashtirdim" in r.text


def test_quit_app(monkeypatch):
    b = _brain(monkeypatch)
    monkeypatch.setattr(apps, "quit_app", lambda name: "closed:" + name)
    assert b.handle("Slackni yop").text == "closed:slack"


def test_voice_shortcut_is_saved_and_replayed(monkeypatch):
    b = _brain(monkeypatch)
    monkeypatch.setattr(apps, "quit_app", lambda name: "closed " + name)
    monkeypatch.setattr(apps, "launch", lambda target: True)
    r = b.handle("fokus rejimi desam, Slackni yop va eslatmalarni och")
    assert "Saqladim" in r.text and b.cfg["shortcuts"]["fokus rejimi"]
    r = b.handle("Fokus rejimi")
    assert "closed slack" in r.text


def test_routines(monkeypatch):
    b = _brain(monkeypatch)
    r = b.handle("Har kuni soat 8 da ob-havoni ayt")
    assert "Rejalashtirdim" in r.text and b.cfg["routines"][0]["at"] == "08:00"
    assert "08:00" in b.handle("Rejalashtirilgan ishlarni ko'rsat").text
    import datetime as dt
    rt = dict(b.cfg["routines"][0], last=0)
    assert routines.due(rt, dt.datetime(2026, 12, 7, 8, 3))
    assert not routines.due(rt, dt.datetime(2026, 12, 7, 8, 30))      # missed by > 10 min: skipped
    wk = {"kind": "weekdays", "at": "09:00", "ask": "x", "last": 0}
    assert not routines.due(wk, dt.datetime(2026, 12, 6, 9, 1))         # Sunday
    iv = {"kind": "interval", "every": 1800, "ask": "x", "last": time.time() - 100}
    assert not routines.due(iv)


def test_learned_task_replays_without_ai(monkeypatch):
    b = _brain(monkeypatch)
    routines.learn("kompyuterni tinchlantir", [{"intent": "set_volume", "args": {"percent": 10}}])
    monkeypatch.setattr(b.skills, "set_volume", lambda p: "vol %s" % p)
    assert b.handle("kompyuterni tinchlantir").text == "vol 10"
    assert not routines.learn("shuni yop", [{"intent": "time", "args": {}}])   # "this/that" is never learned


def test_find_by_content(tmp_path, monkeypatch):
    (tmp_path / "trip.txt").write_text("Tokio safari: Shibuya, Asakusa, ramen")
    (tmp_path / "other.txt").write_text("nothing here")
    monkeypatch.setattr(power, "_roots", lambda: [str(tmp_path)])
    hits = power.find_by_content("tokio safari")
    assert hits and hits[0][1].endswith("trip.txt")


def test_images_to_pdf(tmp_path, monkeypatch):
    import pytest
    Image = pytest.importorskip("PIL.Image")
    paths = []
    for i in range(3):
        p = tmp_path / ("p%d.png" % i)
        Image.new("RGB", (40, 30), (i * 80, 0, 0)).save(p)
        paths.append(str(p))
    import zukko.skills as sk
    monkeypatch.setattr(sk, "folder_path", lambda key: str(tmp_path))
    out, text = power.images_to_pdf(paths)
    assert out.endswith(".pdf") and open(out, "rb").read(4) == b"%PDF"


def test_dictation_cleanup():
    assert power.clean_dictation("salom vergul qalaysan soroq belgisi yaxshi nuqta") == "Salom, qalaysan? Yaxshi."
    assert power.clean_dictation("hello comma how are you question mark") == "Hello, how are you?"
