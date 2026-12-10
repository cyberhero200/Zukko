"""Numbers in Uzbek words, both ways.

    >>> num_to_words(2026)
    'ikki ming yigirma olti'
    >>> ordinal(5)
    'beshinchi'
    >>> words_to_number("bir ming to'qqiz yuz qirq besh")
    1945
    >>> spell_numbers("Soat 17:30 da, 3-qavatda")
    "Soat o'n yetti o'ttiz da, uchinchi qavatda"
"""

from __future__ import annotations

import re

from .text import normalize

__all__ = ["num_to_words", "ordinal", "words_to_number", "find_number", "spell_numbers"]

_UNITS = ["", "bir", "ikki", "uch", "to'rt", "besh", "olti", "yetti", "sakkiz", "to'qqiz"]
_TENS = ["", "o'n", "yigirma", "o'ttiz", "qirq", "ellik", "oltmish", "yetmish", "sakson", "to'qson"]
_BIG = ((10 ** 12, "trillion"), (10 ** 9, "milliard"), (10 ** 6, "million"), (1000, "ming"))


def num_to_words(n: int) -> str:
    """14 → "o'n to'rt", 1000 → "ming", 1 000 000 → "bir million"."""
    n = int(n)
    if n == 0:
        return "nol"
    if n < 0:
        return "minus " + num_to_words(-n)
    parts = []
    for size, name in _BIG:
        if n >= size:
            k = n // size
            parts.append(name if (k == 1 and size == 1000) else num_to_words(k) + " " + name)
            n %= size
    if n >= 100:
        h = n // 100
        parts.append("yuz" if h == 1 else _UNITS[h] + " yuz")
        n %= 100
    if n >= 10:
        parts.append(_TENS[n // 10])
        n %= 10
    if n:
        parts.append(_UNITS[n])
    return " ".join(parts)


def ordinal(n: int) -> str:
    """1 → "birinchi", 2 → "ikkinchi", 40 → "qirqinchi"."""
    w = num_to_words(n)
    return w + ("nchi" if w[-1] in "aeiou" else "inchi")


_VAL = {normalize(w): i for i, w in enumerate(_UNITS) if w}
_VAL.update({normalize(w): i * 10 for i, w in enumerate(_TENS) if w})
_VAL["nol"] = 0
_MULT = {"yuz": 100, "ming": 1000, "million": 10 ** 6, "milliard": 10 ** 9, "trillion": 10 ** 12}
_ENDINGS = ("inchi", "nchi", "tasi", "ta", "dan", "ga", "da", "ni")


def _value(word: str):
    if word.isdigit():
        return int(word)
    if word in _VAL or word in _MULT:
        return word
    for end in _ENDINGS:
        if word.endswith(end):
            base = word[: -len(end)]
            if base.isdigit():
                return int(base)
            if base in _VAL or base in _MULT:
                return base
    return None


def _parse(words):
    total, current, seen = 0, 0, False
    for w in words:
        v = _value(w)
        if v is None:
            if seen:
                break
            continue
        seen = True
        if isinstance(v, int):
            current += v
        elif v in _VAL:
            current += _VAL[v]
        elif v == "yuz":
            current = (current or 1) * 100
        else:
            total += (current or 1) * _MULT[v]
            current = 0
    return (total + current) if seen else None


def words_to_number(text: str):
    """The number written in words (or digits) at the start of the text, else None."""
    words = normalize(text).split()
    return _parse(words) if words and _value(words[0]) is not None else None


def find_number(text: str):
    """The first number anywhere in the text: "menga yigirma beshta olma" → 25."""
    return _parse(normalize(text).split())


def spell_numbers(text: str) -> str:
    """Write digits out in Uzbek words (for text-to-speech): times, ordinals, decimals, negatives."""
    s = re.sub(r"\b(\d{1,2}):(\d{2})\b", lambda m: num_to_words(int(m.group(1))) + (
        " " + num_to_words(int(m.group(2))) if int(m.group(2)) else ""), text)
    s = re.sub(r"(\d+)-(?=[^\W\d])", lambda m: ordinal(int(m.group(1))) + " ", s)
    s = re.sub(r"(\d+)[.,](\d+)", lambda m: "%s butun %s" % (num_to_words(int(m.group(1))),
                                                             num_to_words(int(m.group(2)))), s)
    s = re.sub(r"(?<![\w])-(\d+)", lambda m: "minus " + num_to_words(int(m.group(1))), s)
    return re.sub(r"\d+", lambda m: num_to_words(int(m.group(0))), s)
