import pytest

from zukko.intents import parse, is_yes
from zukko.text import normalize, parse_number, num_to_words, numbers_to_speech


@pytest.mark.parametrize("raw,expected", [
    ("Oʻchir!", "ochir"),
    ("Ютубни оч", "yutubni och"),
    ("Ёмғир ёғяпти", "yomgir yogyapti"),
    ("Салом Зукко", "salom zukko"),
    ("  Soat   NECHA?? ", "soat necha"),
])
def test_normalize(raw, expected):
    assert normalize(raw) == expected


@pytest.mark.parametrize("raw,n", [
    ("besh daqiqa", 5), ("yigirma besh", 25), ("o'n besh soniya", 15),
    ("10 daqiqa", 10), ("beshta", 5), ("ikki yuz", 200), ("hech narsa", None),
])
def test_parse_number(raw, n):
    assert parse_number(normalize(raw)) == n


def test_words():
    assert num_to_words(14) == "o'n to'rt"
    assert num_to_words(2026) == "ikki ming yigirma olti"
    assert numbers_to_speech("Bugun 5-dekabr") == "Bugun beshinchi dekabr"
    assert numbers_to_speech("soat 14:30") == "soat o'n to'rt o'ttiz"


@pytest.mark.parametrize("raw,name,args", [
    ("Salom", "greet", {}),
    ("Assalomu alaykum Zukko", "greet", {}),
    ("Soat necha?", "time", {}),
    ("Сoat nechi bo'ldi", "time", {}),
    ("Bugun nechanchi sana?", "date", {}),
    ("YouTube'ni och", "open_url", {"url": "https://www.youtube.com"}),
    ("Ютубни очиб бер", "open_url", {"url": "https://www.youtube.com"}),
    ("telegramni och", "open_app", {"app": "telegram"}),
    ("kalkulyatorni ochib ber", "open_app", {"app": "calculator"}),
    ("kun.uz ni och", "open_url", {"url": "https://kun.uz"}),
    ("YouTube'da Sherali Jo'rayev qo'shiqlarini qo'y", "youtube", {"query": "sherali jorayev qoshiqlarini", "play": True}),
    ("Navoiy haqida qidir", "search", {"query": "navoiy"}),
    ("jarvis deb qidir", "search", {"query": "jarvis"}),
    ("pitsa retseptini qidirib ber", "search", {"query": "pitsa retseptini"}),
    ("besh daqiqaga taymer qo'y", "timer", {"seconds": 300}),
    ("30 soniyaga taymer", "timer", {"seconds": 30}),
    ("bir soatga budilnik qo'y", "timer", {"seconds": 3600}),
    ("non olishni eslab qol", "note_add", {"text": "non olishni"}),
    ("eslatmalarimni o'qi", "notes_read", {}),
    ("eslatmalarni o'chir", "notes_clear", {}),
    ("ovozni ko'tar", "volume", {"action": "up"}),
    ("ovozni pasaytir", "volume", {"action": "down"}),
    ("ovozni o'chir", "volume", {"action": "mute"}),
    ("skrinshot ol", "screenshot", {}),
    ("kompyuterni qulfla", "lock", {}),
    ("kompyuterni o'chir", "shutdown", {"needs_confirm": True}),
    ("kompyuterni qayta yukla", "restart", {"needs_confirm": True}),
    ("Samarqandda ob-havo qanday", "weather", {"city": "Samarkand"}),
    ("ob havo", "weather", {"city": None}),
    ("besh karra uch necha bo'ladi", "calc", {"a": 5, "op": "*", "b": 3}),
    ("12 qo'shuv 30 qancha", "calc", {"a": 12, "op": "+", "b": 30}),
    ("latifa aytib ber", "joke", {}),
    ("sen kimsan", "who", {}),
    ("rahmat", "thanks", {}),
    ("xayr", "exit", {}),
    ("nima qila olasan", "help", {}),
    ("tanga tashla", "coin", {}),
    ("YouTube", "open_url", {"url": "https://www.youtube.com"}),
    ("kosmos qancha uzoq", "unknown", None),
])
def test_parse(raw, name, args):
    it = parse(raw)
    assert it.name == name, (raw, it)
    if args is not None:
        assert it.args == args, (raw, it)


def test_yes():
    assert is_yes("ha")
    assert is_yes("Albatta!")
    assert not is_yes("yo'q")


@pytest.mark.parametrize("raw,name", [
    ("brauzerni otkroy", "open_app"),
    ("Ютубни открой", "open_url"),
    ("skolko vremeni", "time"),
    ("pogoda qanaqa", "weather"),
    ("gromche", "volume"),
    ("spasibo", "thanks"),
    ("privet zukko", "greet"),
    ("musiqa qo'y", "youtube"),
    ("Shahzoda musiqasini qo'yib ber", "youtube"),
    ("kulgili narsa ayt", "joke"),
])
def test_everyday_and_russian_mixed(raw, name):
    assert parse(raw).name == name, parse(raw)
