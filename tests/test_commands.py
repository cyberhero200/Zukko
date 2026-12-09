import subprocess
import sys
from pathlib import Path

import pytest

from zukko.brain import Brain
from zukko.commands_catalog import CATALOG
from zukko.intents import parse


POWER = ("Ikkinchisini", "second one", "Boshqasini", "Next one", "shuni", "Search that", "Qayta ayt", "Say that again", "PDF", "haqidagi", "notes about", "Diktovka", "Dictate", "Xato haqida", "Report a bug")


def test_every_catalog_example_is_understood():
    for cat, uz, en, *_ in CATALOG:
        if cat in ("auto", "study", "plan", "tg", "meet") or any(k in uz or k in en for k in POWER):
            continue          # handled by the brain's power layer: see tests/test_power.py
        for phrase in (uz, en):
            assert parse(phrase).name not in ("unknown",), phrase


@pytest.mark.parametrize("phrase,name,args", [
    ("100 dollar necha so'm", "currency", {"code": "dollar", "amount": 100.0}),
    ("Samarqandda namoz vaqtlari", "prayer_times", {"city": "Samarkand"}),
    ("Ovozni 40 foizga qo'y", "set_volume", {"percent": 40}),
    ("Ish stolida Loyiha nomli papka yarat", "create_folder", {"name": "Loyiha", "where": "desktop"}),
    ("hujjatlar papkasini och", "open_folder", {"folder": "documents"}),
    ("Keyingi qo'shiq", "media", {"action": "next"}),
    ("1 dan 50 gacha tasodifiy son", "random_number", {"low": 1, "high": 50}),
])
def test_new_intents(phrase, name, args):
    it = parse(phrase)
    assert it.name == name and it.args == args


def test_offline_commands_answer():
    b = Brain({"name": "Zukko"})
    assert "1 dan 50 gacha" in b.handle("1 dan 50 gacha tasodifiy son").text
    assert "GB" in b.handle("Diskda qancha bo'sh joy bor").text
    try:
        import psutil  # noqa: F401
    except ImportError:
        return
    assert "yoniq" in b.handle("Kompyuter qachondan beri ishlayapti").text


def test_currency_conversion(monkeypatch):
    b = Brain({"name": "Zukko"})
    monkeypatch.setattr(b.skills, "_rates", lambda: {"USD": (12850.5, "06.12.2026")})
    assert b.handle("100 dollar necha so'm").text == "100 USD = 1 285 050 so'm (Markaziy bank kursi, 06.12.2026)."


def test_no_undefined_names():
    """Catches bugs like a widget using a helper it never imported (blank Settings on Mac)."""
    pytest.importorskip("pyflakes")
    root = Path(__file__).resolve().parents[1] / "zukko"
    out = subprocess.run([sys.executable, "-m", "pyflakes", str(root)], capture_output=True, text=True).stdout
    bad = [line for line in out.splitlines() if "undefined name" in line]
    assert not bad, "\n".join(bad)


def test_speech_text_is_cleaned():
    from zukko.speaker import prepare
    out = prepare("100 USD = 1 285 050 so'm (06.12.2026). 🔥 **Tayyor** — https://x.uz. CPU 18%, 25°C, soat 17:30")
    assert "yuz dollar teng bir million ikki yuz sakson besh ming ellik so'm" in out
    assert "dekabr" in out and "havola" in out and "protsessor o'n sakkiz foiz" in out
    assert "yigirma besh daraja" in out and "o'n yetti o'ttiz" in out
    assert "*" not in out and "http" not in out and "🔥" not in out
