"""Normalizing Uzbek text for matching, search and speech commands.

    >>> normalize("Oʻchir!")      # Latin, fancy apostrophe
    'ochir'
    >>> normalize("Ютубни оч")    # Cyrillic
    'yutubni och'
    >>> fix_apostrophes("O'zbekiston ma'no")
    'Oʻzbekiston maʼno'
"""

from __future__ import annotations

import re

from .translit import OKINA, TUTUQ, to_latin, unify_apostrophes

__all__ = ["normalize", "fix_apostrophes", "strip_suffix", "SUFFIXES"]

# what speech engines and Turkish keyboards often produce for Uzbek letters
_FOREIGN = (("ç", "ch"), ("ş", "sh"), ("ğ", "g"), ("ü", "u"), ("ö", "o"), ("ı", "i"), ("ə", "a"),
            ("â", "a"), ("î", "i"), ("û", "u"), ("é", "e"), ("è", "e"), ("à", "a"))


def normalize(text: str, keep_apostrophes: bool = False) -> str:
    """Lower-case Latin with no punctuation, whatever the input: Cyrillic, fancy apostrophes,
    Turkish letters. Good for comparing what someone said with a list of commands."""
    s = to_latin(text or "").lower()
    s = unify_apostrophes(s)
    if not keep_apostrophes:
        s = s.replace("'", "")
    for a, b in _FOREIGN:
        s = s.replace(a, b)
    s = re.sub(r"[^\w\s']" if keep_apostrophes else r"[^\w\s]", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def fix_apostrophes(text: str) -> str:
    """Use the correct marks: oʻ / gʻ get the turned comma (ʻ, U+02BB); every other apostrophe in a
    word is the tutuq belgisi (ʼ, U+02BC)."""
    s = unify_apostrophes(text)
    s = re.sub(r"([oOgG])'", lambda m: m.group(1) + OKINA, s)
    return re.sub(r"(?<=\w)'(?=\w)", TUTUQ, s)


# longest first, so "larning" wins over "ning"
SUFFIXES = ("larimizning", "laringizning", "larining", "larning", "lardagi", "laridan", "lardan", "larga",
            "larda", "larni", "imizning", "ingizning", "ning", "dagi", "gacha", "dan", "ga", "ka", "qa", "da",
            "ni", "lar", "im", "ing", "imiz", "ingiz")


def strip_suffix(word: str, min_stem: int = 3) -> str:
    """Remove one common ending: kitoblarni → kitob, Toshkentda → Toshkent, maktabimizning → maktab."""
    w = word
    low = word.lower()
    for suf in SUFFIXES:
        if low.endswith(suf) and len(low) - len(suf) >= min_stem:
            w = word[: -len(suf)]
            low = w.lower()
            if suf.startswith("lar") or suf in ("imizning", "ingizning", "larning"):
                break
            # a plural before the case ending: kitob|lar|ni
            if low.endswith("lar") and len(low) - 3 >= min_stem:
                w = w[:-3]
            break
    return w
