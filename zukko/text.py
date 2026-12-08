"""Uzbek text helpers: normalization, Cyrillic -> Latin, number words.

Everything Zukko hears or reads goes through ``normalize`` first, so commands
work the same whether the text is Latin ("o'chir"), Cyrillic ("ўчир"),
uses fancy apostrophes ("oʻchir") or none at all ("ochir").
"""

from __future__ import annotations

import re

# Uzbek Cyrillic -> Latin (official 1995 alphabet, lowercase input).
_CYR = {
    "а": "a", "б": "b", "в": "v", "г": "g", "ғ": "g'", "д": "d", "е": "e",
    "ё": "yo", "ж": "j", "з": "z", "и": "i", "й": "y", "к": "k", "қ": "q",
    "л": "l", "м": "m", "н": "n", "о": "o", "п": "p", "р": "r", "с": "s",
    "т": "t", "у": "u", "ў": "o'", "ф": "f", "х": "x", "ҳ": "h", "ц": "ts",
    "ч": "ch", "ш": "sh", "щ": "sh", "ъ": "'", "ь": "", "ы": "i", "э": "e",
    "ю": "yu", "я": "ya",
}
_VOWELS = set("аеёиоуўэюяы")

_APOSTROPHES = "ʻʼ‘’`´ʹ′"


def cyr_to_lat(text: str) -> str:
    """Transliterate Uzbek Cyrillic to Latin. Latin text passes through."""
    out = []
    prev = ""
    for ch in text.lower():
        if ch == "е" and (prev == "" or not prev.isalpha() or prev in _VOWELS):
            out.append("ye")  # е at word start / after a vowel is "ye"
        else:
            out.append(_CYR.get(ch, ch))
        prev = ch
    return "".join(out)


def normalize(text: str) -> str:
    """Lowercase, transliterate, drop apostrophes and punctuation.

    "Oʻchir!" -> "ochir", "Ютубни оч" -> "yutubni och".
    """
    text = cyr_to_lat(text or "")
    for a in _APOSTROPHES:
        text = text.replace(a, "'")
    text = text.replace("'", "")
    # Turkish/Azerbaijani letters (speech engines and keyboards often produce them for Uzbek)
    for a, b in (("ç", "ch"), ("ş", "sh"), ("ğ", "g"), ("ü", "u"), ("ö", "o"), ("ı", "i"), ("ə", "a"),
                 ("â", "a"), ("î", "i"), ("û", "u"), ("é", "e"), ("è", "e"), ("à", "a")):
        text = text.replace(a, b)
    text = re.sub(r"[^\w\s]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


# --- Number words -----------------------------------------------------------
# Keys are already normalized (no apostrophes): "to'rt" -> "tort".
_UNITS = {
    "nol": 0, "bir": 1, "ikki": 2, "uch": 3, "tort": 4, "besh": 5, "olti": 6,
    "yetti": 7, "sakkiz": 8, "toqqiz": 9,
}
_TENS = {
    "on": 10, "yigirma": 20, "ottiz": 30, "qirq": 40, "ellik": 50,
    "oltmish": 60, "yetmish": 70, "sakson": 80, "toqson": 90,
}
_EN = {
    "zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7,
    "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14,
    "fifteen": 15, "sixteen": 16, "seventeen": 17, "eighteen": 18, "nineteen": 19, "twenty": 20,
    "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90,
}
_SUFFIXES = ("ta", "tasi", "inchi", "nchi")


def _word_value(word: str):
    if word.isdigit():
        return int(word)
    for suf in _SUFFIXES:
        if word.endswith(suf) and len(word) > len(suf) + 1:
            base = word[: -len(suf)]
            if base.isdigit():
                return int(base)
            if base in _UNITS or base in _TENS:
                word = base
                break
    if word in _UNITS:
        return _UNITS[word]
    if word in _TENS:
        return _TENS[word]
    if word in _EN:
        return _EN[word]
    if word in ("yuz", "hundred"):
        return 100
    return None


def parse_number(text: str):
    """Find the first number in normalized text. "yigirma besh" -> 25."""
    total = None
    for word in text.split():
        val = _word_value(word)
        if val is None:
            if total is not None:
                break
            continue
        if total is None:
            total = val
        elif val == 100:
            total *= 100
        else:
            total += val
    return total


_W_UNITS = ["", "bir", "ikki", "uch", "to'rt", "besh", "olti", "yetti", "sakkiz", "to'qqiz"]
_W_TENS = ["", "o'n", "yigirma", "o'ttiz", "qirq", "ellik", "oltmish", "yetmish", "sakson", "to'qson"]


def num_to_words(n: int) -> str:
    """14 -> "o'n to'rt", 2026 -> "ikki ming yigirma olti"."""
    if n == 0:
        return "nol"
    if n < 0:
        return "minus " + num_to_words(-n)
    parts = []
    if n >= 1000000:
        parts.append(num_to_words(n // 1000000) + " million")
        n %= 1000000
    if n >= 1000:
        th = n // 1000
        parts.append(("" if th == 1 else num_to_words(th) + " ") + "ming")
        n %= 1000
    if n >= 100:
        h = n // 100
        parts.append(("" if h == 1 else _W_UNITS[h] + " ") + "yuz")
        n %= 100
    if n >= 10:
        parts.append(_W_TENS[n // 10])
        n %= 10
    if n:
        parts.append(_W_UNITS[n])
    return " ".join(parts)


def ordinal_words(n: int) -> str:
    """5 -> "beshinchi", 2 -> "ikkinchi"."""
    w = num_to_words(n)
    return w + ("nchi" if w[-1] in "aeiou" else "inchi")


def numbers_to_speech(text: str) -> str:
    """Spell digits as Uzbek words so the voice engine reads them right."""
    text = re.sub(r"(\d{1,2}):(\d{2})",
                  lambda m: "%s %s" % (num_to_words(int(m.group(1))), num_to_words(int(m.group(2))))
                  if int(m.group(2)) else num_to_words(int(m.group(1))), text)
    text = re.sub(r"(\d+)-", lambda m: ordinal_words(int(m.group(1))) + " ", text)
    text = re.sub(r"-(\d+)", lambda m: " minus " + num_to_words(int(m.group(1))), text)
    text = re.sub(r"(\d+)[.,](\d+)", lambda m: "%s butun %s" % (num_to_words(int(m.group(1))), num_to_words(int(m.group(2)))), text)
    return re.sub(r"\d+", lambda m: num_to_words(int(m.group(0))), text)


def strip_suffix(word: str) -> str:
    """Remove common Uzbek case endings: youtubeni -> youtube, toshkentda -> toshkent."""
    for suf in ("ning", "dagi", "dan", "ga", "ka", "qa", "da", "ni"):
        if word.endswith(suf) and len(word) > len(suf) + 2:
            return word[: -len(suf)]
    return word
