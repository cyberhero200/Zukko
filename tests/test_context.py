from zukko.brain import Brain
from zukko.intents import parse


def _b(monkeypatch):
    b = Brain({"name": "Zukko"})
    opened = []
    import webbrowser
    monkeypatch.setattr(webbrowser, "open", lambda url, *a, **k: opened.append(url) or True)
    return b, opened


def test_youtube_results_then_open_the_second(monkeypatch):
    b, opened = _b(monkeypatch)
    import zukko.skills as sk
    monkeypatch.setattr(sk, "youtube_results", lambda q, n=6: [("Yulduz - Qo'shiq 1", "aaaaaaaaaaa"), ("Yulduz - Qo'shiq 2", "bbbbbbbbbbb")])
    r = b.handle("YouTube'da Yulduz Usmonova qidir")
    assert "1) Yulduz - Qo'shiq 1" in r.text
    r = b.handle("ikkinchisini och")
    assert opened[-1].endswith("watch?v=bbbbbbbbbbb&autoplay=1") and "Qo'shiq 2" in r.text
    b.handle("boshqasini qo'y")               # next after the 2nd wraps to the 1st
    assert "aaaaaaaaaaa" in opened[-1]


def test_youtube_och_plays_the_first_video(monkeypatch):
    b, opened = _b(monkeypatch)
    import zukko.skills as sk
    monkeypatch.setattr(sk, "youtube_results", lambda q, n=6: [("Top hit", "ccccccccccc")])
    b.handle("YouTubeda yulduz usmonova och")
    assert "ccccccccccc" in opened[-1]


def test_google_shuni_uses_the_topic(monkeypatch):
    b, opened = _b(monkeypatch)
    from zukko import web
    seen = []
    monkeypatch.setattr(web, "search", lambda q, n=5: seen.append(q) or [{"title": "Amir Temur — Vikipediya", "url": "https://uz.wikipedia.org/wiki/Amir_Temur", "snippet": ""}])
    b.ctx.set_topic("amir temur")
    r = b.handle("Google'da shuni och")
    assert seen == ["amir temur"] and opened[-1] == "https://uz.wikipedia.org/wiki/Amir_Temur" and "Vikipediya" in r.text


def test_files_then_first_one(monkeypatch, tmp_path):
    b, _ = _b(monkeypatch)
    f = tmp_path / "referat.docx"
    f.write_text("x")
    b.skills.last_files = [str(f)]
    import zukko.skills as sk
    got = []
    monkeypatch.setattr(sk, "open_path", lambda p: got.append(p))
    r = b.handle("birinchisini och")
    assert got == [str(f)] and "referat.docx" in r.text


def test_misheard_names():
    assert parse("gül gül aç").name == "open_url"
    assert parse("yu tub och").args["url"] == "https://www.youtube.com"
    assert parse("gugul'da Navoiy universitetini aç").args == {"query": "navoiy universitetini", "lucky": True}


def test_did_you_mean_and_repeat():
    b = Brain({"name": "Zukko"})
    r = b.handle("dollar kurs qancha ekan bugun")
    assert r.text
    b.last_answer = "Salom!"
    assert b.handle("qayta ayt").text == "Salom!"
