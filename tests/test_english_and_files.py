import os

import pytest

from zukko import i18n
from zukko.brain import Brain
from zukko.intents import parse
from zukko.skills import find_files


@pytest.mark.parametrize("raw,name,args", [
    ("Hello", "greet", {}),
    ("What time is it?", "time", {}),
    ("What's the date today", "date", {}),
    ("Open YouTube", "open_url", {"url": "https://www.youtube.com"}),
    ("open the calculator", "open_app", {"app": "calculator"}),
    ("open task manager", "open_app", {"app": "taskmgr"}),
    ("open my downloads folder", "open_folder", {"folder": "downloads"}),
    ("Play Shoxrux on YouTube", "youtube", {"query": "shoxrux"}),
    ("search for best plov recipe", "search", {"query": "best plov recipe"}),
    ("set a timer for five minutes", "timer", {"seconds": 300}),
    ("set a timer for an hour", "timer", {"seconds": 3600}),
    ("remember to buy bread", "note_add", {"text": "buy bread"}),
    ("read my notes", "notes_read", {}),
    ("volume up", "volume", {"action": "up"}),
    ("mute the sound", "volume", {"action": "mute"}),
    ("take a screenshot", "screenshot", {}),
    ("lock the computer", "lock", {}),
    ("shut down the computer", "shutdown", {"needs_confirm": True}),
    ("what's the weather in samarqand", "weather", {"city": "Samarkand"}),
    ("what is twelve times three", "calc", {"a": 12, "op": "*", "b": 3}),
    ("tell me a joke", "joke", {}),
    ("find my essay file", "find_file", {"query": "essay"}),
    ("how much battery", "battery", {}),
    ("bye", "exit", {}),
])
def test_english(raw, name, args):
    it = parse(raw)
    assert (it.name, it.args) == (name, args), (raw, it)


@pytest.mark.parametrize("raw,name,args", [
    ("hujjatlarni och", "open_folder", {"folder": "documents"}),
    ("yuklamalar papkasini och", "open_folder", {"folder": "downloads"}),
    ("rasmlarimni ochib ber", "open_folder", {"folder": "pictures"}),
    ("referat faylini top", "find_file", {"query": "referat"}),
    ("mening rezyume degan faylni och", "find_file", {"query": "rezyume"}),
    ("oxirgi fayllar", "recent_files", {}),
    ("batareya necha foiz", "battery", {}),
])
def test_uzbek_files(raw, name, args):
    it = parse(raw)
    assert (it.name, it.args) == (name, args), (raw, it)


@pytest.mark.parametrize("raw,name,args", [
    ("kalkulatrni och", "open_app", {"app": "calculator"}),       # typo
    ("telegarmni och", "open_app", {"app": "telegram"}),          # typo
    ("skrinshoot ol", "screenshot", {}),                          # misheard
    ("taymr qo'y besh daqiqa", "timer", {"seconds": 300}),
])
def test_fuzzy(raw, name, args):
    it = parse(raw)
    assert (it.name, it.args) == (name, args), (raw, it)


def test_find_files(tmp_path):
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "Tarix referat.docx").write_text("x")
    (tmp_path / "docs" / "boshqa.txt").write_text("x")
    found = find_files("referat", roots=[tmp_path])
    assert [os.path.basename(f) for f in found] == ["Tarix referat.docx"]


def test_english_replies():
    i18n.set_lang("en")
    try:
        b = Brain({"name": "Zukko", "language": "en"})
        assert b.handle("what is two plus two").text == "The answer is 4."
        assert "really" in b.handle("shut down the pc").text
        assert "Cancelled" in b.handle("no").text
    finally:
        i18n.set_lang("uz")


@pytest.mark.parametrize("raw,name", [
    ("app yordan", "help"),
    ("iltimos soat nechi", "time"),
    ("bro latifa aytchi", "joke"),
    ("sozlamalani och", "open_settings"),
    ("ob xavo qanday", "weather"),
    ("skrinshoot ol", "screenshot"),
    ("yordm", "help"),
    ("eee yutubni och", "open_url"),
])
def test_forgiving_understanding(raw, name):
    assert parse(raw).name == name, parse(raw)
