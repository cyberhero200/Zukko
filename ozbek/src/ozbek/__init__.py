"""ozbek — Python tools for the Uzbek language.

    import ozbek
    ozbek.to_latin("Ўзбекистон")            # "O'zbekiston"
    ozbek.to_cyrillic("G'ayrat")            # "Ғайрат"
    ozbek.normalize("Oʻchir!")              # "ochir"
    ozbek.num_to_words(2026)                # "ikki ming yigirma olti"
    ozbek.words_to_number("qirq besh")      # 45

Offline speech recognition lives in ozbek.stt (pip install "ozbek[stt]").
"""

from .dates import date_to_words
from .numbers import find_number, num_to_words, ordinal, spell_numbers, words_to_number
from .text import fix_apostrophes, normalize, strip_suffix
from .translit import is_cyrillic, to_cyrillic, to_latin, unify_apostrophes

__version__ = "0.1.0"
__all__ = ["to_latin", "to_cyrillic", "is_cyrillic", "unify_apostrophes", "normalize", "fix_apostrophes",
           "strip_suffix", "num_to_words", "ordinal", "words_to_number", "find_number", "spell_numbers",
           "date_to_words"]
