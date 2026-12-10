import array
from datetime import date

import pytest

import ozbek
from ozbek.stt import split_points


@pytest.mark.parametrize("cyr,lat", [
    ("Ўзбекистон Республикаси", "O'zbekiston Respublikasi"),
    ("ШАҲАР", "SHAHAR"),
    ("Ер юзи", "Yer yuzi"),
    ("маъно", "ma'no"),
    ("Цирк", "Sirk"),
    ("ацетон", "atseton"),
    ("объект", "ob'yekt"),
    ("Ғайрат", "G'ayrat"),
    ("Шоира", "Shoira"),
    ("Salom 123!", "Salom 123!"),
])
def test_to_latin(cyr, lat):
    assert ozbek.to_latin(cyr) == lat


def test_to_latin_fancy_apostrophes():
    assert ozbek.to_latin("Ўзбек маъно", fancy=True) == "Oʻzbek maʼno"


@pytest.mark.parametrize("lat,cyr", [
    ("G'ayrat shahar markaziga bordi", "Ғайрат шаҳар марказига борди"),
    ("O'zbekiston", "Ўзбекистон"),
    ("oʻzbek tili", "ўзбек тили"),
    ("o`zbek", "ўзбек"),
    ("ma'no", "маъно"),
    ("Is'hoq", "Исҳоқ"),
    ("ekran", "экран"),
    ("Yer", "Ер"),
    ("SHAHAR", "ШАҲАР"),
    ("Choyxona", "Чойхона"),
    ("yoshlar", "ёшлар"),
])
def test_to_cyrillic(lat, cyr):
    assert ozbek.to_cyrillic(lat) == cyr


@pytest.mark.parametrize("word", ["O'zbekiston", "shahar", "G'ayrat", "choyxona", "yoshlar", "Yer"])
def test_round_trip(word):
    assert ozbek.to_latin(ozbek.to_cyrillic(word)) == word


def test_is_cyrillic():
    assert ozbek.is_cyrillic("Салом, дунё") and not ozbek.is_cyrillic("Salom") and not ozbek.is_cyrillic("123")


def test_normalize():
    assert ozbek.normalize("Oʻchir!") == "ochir"
    assert ozbek.normalize("Ютубни оч") == "yutubni och"
    assert ozbek.normalize("Gül gül aç") == "gul gul ach"
    assert ozbek.normalize("O'zbek", keep_apostrophes=True) == "o'zbek"


def test_fix_apostrophes():
    assert ozbek.fix_apostrophes("O'zbekiston ma'no g'isht") == "Oʻzbekiston maʼno gʻisht"


@pytest.mark.parametrize("word,stem", [("kitoblarni", "kitob"), ("Toshkentda", "Toshkent"), ("maktabga", "maktab"),
                                       ("maktabimizning", "maktab"), ("bolalar", "bola"), ("olma", "olma")])
def test_strip_suffix(word, stem):
    assert ozbek.strip_suffix(word) == stem


@pytest.mark.parametrize("n,words", [(0, "nol"), (14, "o'n to'rt"), (100, "yuz"), (1000, "ming"), (1945,
                                     "ming to'qqiz yuz qirq besh"), (2026, "ikki ming yigirma olti"),
                                     (1000000, "bir million"), (-5, "minus besh")])
def test_num_to_words(n, words):
    assert ozbek.num_to_words(n) == words


@pytest.mark.parametrize("n", [0, 7, 15, 99, 100, 101, 999, 1000, 1945, 2026, 12345, 1000000, 7654321])
def test_words_round_trip(n):
    assert ozbek.words_to_number(ozbek.num_to_words(n)) == n


def test_ordinal_and_find():
    assert [ozbek.ordinal(i) for i in (1, 2, 5, 40)] == ["birinchi", "ikkinchi", "beshinchi", "qirqinchi"]
    assert ozbek.find_number("menga yigirma beshta olma") == 25
    assert ozbek.words_to_number("salom") is None
    assert ozbek.words_to_number("Бир минг тўққиз юз қирқ беш") == 1945     # Cyrillic too


def test_date_to_words():
    assert hasattr(ozbek, "date_to_words")
    assert ozbek.date_to_words(date(2026, 12, 15)) == "o'n beshinchi dekabr, seshanba"
    assert ozbek.date_to_words(date(2024, 1, 1)) == "birinchi yanvar, dushanba"
    assert ozbek.date_to_words(date(2024, 2, 29)) == "yigirma to'qqizinchi fevral, payshanba"


def test_spell_numbers():
    assert ozbek.spell_numbers("Soat 17:30 da, 3-qavatda") == "Soat o'n yetti o'ttiz da, uchinchi qavatda"
    assert ozbek.spell_numbers("-5 daraja, 2,5 kg") == "minus besh daraja, ikki butun besh kg"


def test_split_points_cut_in_silence():
    rate = 16000
    loud = array.array("h", [8000, -8000] * (rate // 2))
    quiet = array.array("h", [0] * (rate // 2))
    cuts = split_points((loud * 22 + quiet + loud * 20).tobytes(), chunk_s=25, rate=rate)
    assert len(cuts) == 1 and 22.0 <= cuts[0] / 2 / rate <= 22.5


def test_read_wav_resamples_and_mixes(tmp_path):
    np = pytest.importorskip("numpy")
    import wave
    from ozbek.stt import read_wav
    p = tmp_path / "s.wav"
    with wave.open(str(p), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(44100)
        w.writeframes(np.zeros(44100 * 2, dtype=np.int16).tobytes())     # 1 s stereo
    assert abs(len(read_wav(p)) - 32000) <= 2


def test_cli(capsys):
    from ozbek.__main__ import main
    main(["son", "2026"])
    main(["lat", "Салом"])
    assert capsys.readouterr().out.split("\n")[:2] == ["ikki ming yigirma olti", "Salom"]
