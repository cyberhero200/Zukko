import array

import pytest

from zukko import meeting, telegram
from zukko.brain import Brain, Reply


@pytest.mark.parametrize("text,want", [
    ("Aliga yoz: ertaga kelaman", ("send", "Ali", "Ertaga kelaman")),
    ("Telegramda onamga yoz men yo'ldaman", ("send", "onam", "Men yo'ldaman")),
    ("Akbar akaga telegramdan xabar yubor salom qalaysiz", ("send", "Akbar aka", "Salom qalaysiz")),
    ("send a message to John saying I will be late", ("send", "John", "I will be late")),
    ("tell Sarah on telegram that the meeting moved", ("send", "Sarah", "The meeting moved")),
    ("yangi xabarlar bormi", ("unread",)),
    ("any new messages", ("unread",)),
    ("onam nima yozdi", ("read", "onam")),
    ("read messages from Ali", ("read", "ali")),
])
def test_parse(text, want):
    assert telegram.parse(text) == want


@pytest.mark.parametrize("text", ["eslatmaga yoz non olish", "faylga yoz salom", "Aliga ayt", "ekologiya haqida insho yoz",
                                  "spotifyni och"])
def test_parse_ignores(text):
    assert telegram.parse(text) is None


def test_cyrillic_contact_names_match():
    assert telegram.latin("Али Валиев") == "ali valiev"
    assert telegram.name_score("ali", "Али Валиев") > 0.9
    assert telegram.name_score("onam", "Онам") == 1.0
    assert telegram.name_score("ali", "Bobur") < 0.62


class FakeTG:
    sent = []

    def configured(self):
        return True

    def authorized(self):
        return True

    def find(self, q):
        return [(0.95, 42, "Ali Valiev")] if "ali" in q.lower() else []

    def send(self, did, text):
        self.sent.append((did, text))

    def unread(self):
        return [("Onam", 2, "Qachon kelasan?"), ("Guruh", 5, "salom")]

    def recent(self, did, n=5):
        return [("Ali", "Salom"), ("siz", "Va alaykum")]


@pytest.fixture
def fake_tg(monkeypatch):
    fake = FakeTG()
    FakeTG.sent = []
    monkeypatch.setattr(telegram.Telegram, "get", classmethod(lambda cls, cfg: fake))
    return fake


def test_send_asks_first_then_sends(fake_tg):
    b = Brain({"name": "Zukko"})
    r = b.handle("Aliga yoz: ertaga kelaman")
    assert "Ali Valiev" in r.text and "Ertaga kelaman" in r.text and not fake_tg.sent
    assert "Ali Valiev" in b.handle("ha").text
    assert fake_tg.sent == [(42, "Ertaga kelaman")]


def test_send_cancelled_by_no(fake_tg):
    b = Brain({"name": "Zukko"})
    b.handle("Aliga yoz: ertaga kelaman")
    b.handle("yo'q")
    assert not fake_tg.sent


def test_new_command_drops_the_question(fake_tg):
    b = Brain({"name": "Zukko"})
    b.handle("Aliga yoz: ertaga kelaman")
    r = b.handle("vazifa qo'sh: non olish")
    assert "non olish" in r.text and not fake_tg.sent


def test_unread_and_read(fake_tg):
    b = Brain({"name": "Zukko"})
    r = b.handle("yangi xabarlar bormi")
    assert "7" in r.text and "Onam (2): Qachon kelasan?" in r.text
    assert "Va alaykum" in b.handle("Ali nima yozdi").text
    assert "topmadim" in b.handle("Bobur nima yozdi").text


def test_not_connected_falls_back_to_clipboard(monkeypatch):
    got = []
    monkeypatch.setattr(telegram, "open_app_with_clipboard", got.append)
    r = Brain({"name": "Zukko"}).handle("Aliga yoz: ertaga kelaman")
    assert got == ["Ertaga kelaman"] and "Cmd/Ctrl+V" in r.text


@pytest.mark.parametrize("text,action", [
    ("uchrashuvni yozib ol", "start"), ("start meeting mode", "start"), ("zoom uchrashuvni yozib ol", "start"),
    ("uchrashuvni tugat", "stop"), ("stop meeting", "stop"),
    ("nima deb javob beray", "suggest"), ("what should I say", "suggest"),
    ("darsni tugatdim", None), ("bugungi rejam", None),
])
def test_meeting_parse(text, action):
    assert meeting.parse(text) == action


def test_brain_hands_meeting_commands_to_the_assistant():
    b = Brain({"name": "Zukko"})
    b.on_meeting = lambda action: Reply("mt:" + action)
    assert b.handle("uchrashuvni yozib ol").text == "mt:start"


def test_split_points_cut_in_silence():
    rate = 16000
    loud = array.array("h", [8000, -8000] * (rate // 2))      # 1 s of noise
    quiet = array.array("h", [0] * (rate // 2))               # 0.5 s of silence
    pcm = (loud * 22 + quiet + loud * 20).tobytes()           # silence at 22 s, total 42.5 s
    cuts = meeting.split_points(pcm, chunk_s=25, rate=rate)
    assert len(cuts) == 1 and 22.0 <= cuts[0] / 2 / rate <= 22.5


def test_meeting_transcript_and_action_items(tmp_path):
    m = meeting.Meeting(record_audio=True)
    m.add_audio(b"\x00\x00" * 1600)
    m.add_text("salom hammaga")
    assert m.transcript().endswith("salom hammaga") and m.transcript().startswith("[00:00]")
    wav = m.stop()
    assert wav and wav.exists()
    md = "# X\n## Qarorlar\n- yo'q\n## Vazifalar\n- [ ] Ali — slaydlar — juma\n- [ ] **Hisobot** yozish\n## Keyingi xabar\nRahmat"
    assert meeting.action_items(md) == ["Ali — slaydlar — juma", "Hisobot yozish"]
    assert "salom" in meeting.offline_notes(m.transcript(), "", 1, False)
