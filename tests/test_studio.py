import datetime as dt

import pytest

from zukko import planner, studio
from zukko.brain import Brain


@pytest.mark.parametrize("text,kind,days", [
    ("create me 15 day study plan for GP for English", "plan", 15),
    ("15 kunlik IELTS reja tuz", "plan", 15),
    ("2 haftalik matematika rejasi tuz", "plan", 14),
    ("ekologiya haqida insho yoz", "essay", None),
    ("fizikadan 10 ta test tuz", "quiz", None),
    ("direktorga ariza yozib ber", "letter", None),
    ("uy vazifamni tekshir", "check", None),
    ("Nyuton qonunlarini tushuntir", "explain", None),
    ("write me a cover letter for a barista job", "letter", None),
])
def test_parse_kinds(text, kind, days):
    req = studio.parse(text)
    assert req and req["kind"] == kind
    if days:
        assert req["days"] == days


@pytest.mark.parametrize("text", ["bugungi rejam", "eslatma yoz non olish", "internet tezligini test qil", "spotifyni och",
                                  "Claude'dan so'ra: referat rejasini yozib ber", "beshni to'rtga ko'paytirib, keyin tushuntir"])
def test_parse_leaves_other_commands(text):
    assert studio.parse(text) is None


def test_english_detection():
    assert studio.parse("create me 15 day study plan for GP for English")["en"]
    assert not studio.parse("15 kunlik IELTS reja tuz")["en"]


def test_markdown_page_is_escaped_and_structured():
    md = "# Reja <b>\n\n## Kun 1: Boshlash\n- [ ] 30 min — **so'zlar**\n\n| A | B |\n|---|---|\n| 1 | 2 |"
    page = studio.to_html(md, "Reja")
    assert "<h1>Reja &lt;b&gt;</h1>" in page and 'type="checkbox"' in page
    assert "<strong>so&#x27;zlar</strong>" in page and "<td>1</td>" in page


def test_offline_plan_is_tracked_day_by_day():
    req = studio.parse("3 kunlik IELTS reja tuz")
    md = studio.offline_plan(req)
    days = studio.parse_days(md)
    assert [d[0] for d in days] == [1, 2, 3] and days[0][2]
    start = dt.date(2026, 12, 1)
    plan = studio.track_plan("IELTS", md, "/tmp/x.html", start=start)
    assert studio.today_of(plan, start)["n"] == 1
    p, d = studio.mark_today_done(start)
    assert d["n"] == 1 and p["done"] == [1]
    p, d = studio.mark_today_done(start)          # day 2 isn't due yet on day 1
    assert d is None


def test_brain_offline_plan_saves_and_offers_reminder():
    b = Brain({"name": "Zukko"})
    r = b.handle("5 kunlik ingliz tili reja tuz")
    assert r.path.endswith(".html") and "09:00" in r.text
    assert b.skills.last_files == [r.path]
    r2 = b.handle("ha")
    assert "09:00" in r2.text
    assert any(x["ask"] == "bugungi dars" for x in b.cfg["routines"])
    assert "1/5" in b.handle("bugungi dars").text
    assert "1/5" in b.handle("bugungi darsni tugatdim").text


def test_brain_essay_without_ai_explains():
    assert "AI" in Brain({"name": "Zukko"}).handle("ekologiya haqida insho yoz").text


def test_brain_essay_with_ai_runs_in_background(monkeypatch):
    import time
    got, files = [], []
    b = Brain({"name": "Zukko", "ai": {"brain": "claude", "providers": {"claude": {"api_key": "k"}}, "agent": False}},
              notify=got.append)
    b.on_file = files.append
    monkeypatch.setattr(b.ai, "complete", lambda *a, **k: "# Ekologiya\n\nKirish matni bu yerda yetarlicha uzun.\n\n## Xulosa\n- tamom")
    r = b.handle("ekologiya haqida insho yoz")
    assert "insho" in r.text
    for _ in range(100):
        if got:
            break
        time.sleep(0.02)
    assert got and "Ekologiya" in got[0] and files and files[0].endswith("Ekologiya.html")


@pytest.mark.parametrize("text,action", [
    ("ertaga soat 3 da Ali bilan uchrashuv qo'sh", "add_event"),
    ("add meeting tomorrow at 4pm with John", "add_event"),
    ("juma kuni 10:30 da majlis", "add_event"),
    ("bugungi rejam", "today"), ("what's on my schedule today", "today"), ("ertangi reja", "day"),
    ("vazifalarim", "tasks"), ("vazifa qo'sh: sut sotib olish", "add_task"), ("non olishni vazifalarga qo'sh", "add_task"),
    ("add task buy milk", "add_task"), ("birinchi vazifani bajardim", "done"),
])
def test_planner_parse(text, action):
    assert planner.parse(text)[0] == action


def test_parse_when_hours():
    now = dt.datetime(2026, 12, 9, 10, 0)
    assert planner.parse_when("ertaga soat 3 da uchrashuv", now)[:2] == (dt.date(2026, 12, 10), (15, 0))
    assert planner.parse_when("ertalab soat 8 da", now)[1] == (8, 0)
    assert planner.parse_when("kechqurun soat 8 da", now)[1] == (20, 0)
    assert planner.parse_when("juma kuni 10:30 da", now)[:2] == (dt.date(2026, 12, 11), (10, 30))
    assert planner.parse_when("soat 9 da", now)[:2] == (dt.date(2026, 12, 10), (9, 0))   # 9:00 already passed


def test_tasks_flow_through_brain():
    b = Brain({"name": "Zukko", "calendar_app": False})
    assert "sut sotib olish" in b.handle("vazifa qo'sh: sut sotib olish").text
    b.handle("non olishni vazifalarga qo'sh")
    listing = b.handle("vazifalarim").text
    assert "1. sut sotib olish" in listing and "non olish" in listing
    assert "sut sotib olish" in b.handle("birinchi vazifani bajardim").text
    assert "sut" not in b.handle("vazifalarim").text
    r = b.handle("ertaga soat 3 da Ali bilan uchrashuv qo'sh")
    assert "15:00" in r.text
    assert "Ali bilan uchrashuv" in b.handle("ertangi reja").text.lower().replace("ali", "Ali")


def test_due_events_announce_once():
    now = dt.datetime.now()
    soon = now + dt.timedelta(minutes=8)
    planner.add("dars", "event", soon.date(), (soon.hour, soon.minute))
    hits = planner.due_events(now)
    assert hits and hits[0][0]["text"] == "dars"
    assert not planner.due_events(now)


def test_reminders_are_saved_and_announced_once():
    from zukko.skills import Skills
    s = Skills({}, notify=lambda m: None)
    soon = dt.datetime.now() + dt.timedelta(minutes=2)
    s.remind_at(soon.strftime("%H:%M"), "dori ichish")
    assert any(i["kind"] == "reminder" and i["text"] == "dori ichish" for i in planner.load())
    assert not any(i["text"] == "dori ichish" for i in planner.open_tasks())      # not a task
    assert not planner.due_events(dt.datetime.now())                              # not yet
    later = soon.replace(second=10)
    hits = planner.due_events(later)
    assert [h[0]["text"] for h in hits] == ["dori ichish"] and not planner.due_events(later)


def test_dated_reminder_goes_to_that_day():
    from zukko.skills import Skills
    tomorrow = dt.date.today() + dt.timedelta(days=1)
    msg = Skills({}, notify=lambda m: None).remind_at("09:00", "qo'ng'iroq", tomorrow.isoformat())
    assert tomorrow.strftime("%d.%m") in msg
    assert any(i["date"] == tomorrow.isoformat() and i["time"] == "09:00" for i in planner.load())
