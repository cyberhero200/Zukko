"""Uzbek Latin ⇄ Cyrillic transliteration that keeps capital letters.

    >>> to_latin("Ўзбекистон Республикаси")
    "O'zbekiston Respublikasi"
    >>> to_cyrillic("G'ayrat shahar markaziga bordi")
    'Ғайрат шаҳар марказига борди'

Rules follow the official 1995 Latin alphabet: е is "ye" at the start of a word and after a
vowel, ц is "s" at the start / after a consonant and "ts" after a vowel, ъ becomes an
apostrophe, ў/ғ become oʻ/gʻ.
"""

from __future__ import annotations

__all__ = ["to_latin", "to_cyrillic", "is_cyrillic", "unify_apostrophes", "OKINA", "TUTUQ"]

OKINA = "ʻ"   # ʻ  the letter mark in oʻ, gʻ
TUTUQ = "ʼ"   # ʼ  the glottal stop (tutuq belgisi): maʼno
_APOSTROPHES = "'ʻʼ‘’`´ʹ′"

_CYR_LAT = {
    "а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "ё": "yo", "ж": "j", "з": "z", "и": "i", "й": "y",
    "к": "k", "л": "l", "м": "m", "н": "n", "о": "o", "п": "p", "р": "r", "с": "s", "т": "t", "у": "u",
    "ф": "f", "х": "x", "ч": "ch", "ш": "sh", "щ": "sh", "ы": "i", "э": "e", "ю": "yu", "я": "ya",
    "ў": "o'", "қ": "q", "ғ": "g'", "ҳ": "h", "ь": "", "ъ": "'",
}
_CYR_VOWELS = set("аеёиоуўэюяы")
_LAT_VOWELS = set("aeiou")


def unify_apostrophes(text: str, char: str = "'") -> str:
    """Every apostrophe look-alike (ʻ ʼ ‘ ’ ` ´) becomes `char`."""
    for a in _APOSTROPHES:
        text = text.replace(a, char)
    return text


def is_cyrillic(text: str) -> bool:
    letters = [c for c in text if c.isalpha()]
    return bool(letters) and sum("Ѐ" <= c <= "ӿ" for c in letters) * 2 > len(letters)


def _case(src: str, nxt: str, out: str) -> str:
    """Apply the case of the source letter: 'Ш' → 'Sh' (or 'SH' inside an upper-case word)."""
    if not out or not src.isupper():
        return out
    if len(out) > 1 and (nxt.isupper() and nxt.isalpha()):
        return out.upper()
    return out[0].upper() + out[1:]


def to_latin(text: str, fancy: bool = False) -> str:
    """Cyrillic → Latin. With fancy=True uses the typographic ʻ (oʻ, gʻ) and ʼ (maʼno)."""
    out = []
    n = len(text)
    for i, ch in enumerate(text):
        low = ch.lower()
        prev = text[i - 1].lower() if i else ""
        nxt = text[i + 1] if i + 1 < n else ""
        if low == "е":
            lat = "ye" if (not prev.isalpha() or prev in _CYR_VOWELS or prev in "ъь") else "e"
        elif low == "ц":
            lat = "ts" if prev in _CYR_VOWELS else "s"
        elif low in _CYR_LAT:
            lat = _CYR_LAT[low]
        else:
            out.append(ch)
            continue
        if fancy:
            lat = lat.replace("o'", "o" + OKINA).replace("g'", "g" + OKINA)
            if low == "ъ":
                lat = TUTUQ
        out.append(_case(ch, nxt, lat))
    return "".join(out)


_LAT_CYR = {
    "a": "а", "b": "б", "d": "д", "f": "ф", "g": "г", "h": "ҳ", "i": "и", "j": "ж", "k": "к", "l": "л",
    "m": "м", "n": "н", "o": "о", "p": "п", "q": "қ", "r": "р", "s": "с", "t": "т", "u": "у", "v": "в",
    "x": "х", "y": "й", "z": "з", "c": "к", "w": "в",
}
_DIGRAPHS = (("o'", "ў"), ("g'", "ғ"), ("sh", "ш"), ("ch", "ч"), ("yo", "ё"), ("yu", "ю"), ("ya", "я"), ("ye", "е"))


def to_cyrillic(text: str) -> str:
    """Latin → Cyrillic ("o'zbek", "oʻzbek" and "o`zbek" all work)."""
    src = unify_apostrophes(text)
    low = src.lower()
    out = []
    i, n = 0, len(src)
    while i < n:
        ch, lc = src[i], low[i]
        prev = low[i - 1] if i else ""
        if low.startswith("s'h", i):                    # Is'hoq → Исҳоқ (not ш)
            out.append("Сҳ" if ch.isupper() else "сҳ")
            i += 3
            continue
        two = low[i:i + 2]
        hit = next((cyr for lat, cyr in _DIGRAPHS if two == lat), None)
        if hit:
            out.append(hit.upper() if ch.isupper() else hit)
            i += 2
            continue
        if lc == "'":
            # an apostrophe between letters (not after o/g) is the tutuq: ma'no → маъно
            if prev.isalpha() and i + 1 < n and low[i + 1].isalpha():
                out.append("ъ")
            else:
                out.append(ch)
            i += 1
            continue
        if lc == "e":
            cyr = "э" if not prev.isalpha() else "е"
        elif lc in _LAT_CYR:
            cyr = _LAT_CYR[lc]
        else:
            out.append(ch)
            i += 1
            continue
        out.append(cyr.upper() if ch.isupper() else cyr)
        i += 1
    return "".join(out)
