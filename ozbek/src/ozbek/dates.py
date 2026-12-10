"""Calendar dates in Uzbek words."""

from datetime import date

from .numbers import ordinal

__all__ = ["date_to_words"]

_MONTHS = (
    "yanvar", "fevral", "mart", "aprel", "may", "iyun",
    "iyul", "avgust", "sentabr", "oktabr", "noyabr", "dekabr",
)
_WEEKDAYS = (
    "dushanba", "seshanba", "chorshanba", "payshanba", "juma", "shanba", "yakshanba",
)


def date_to_words(value: date) -> str:
    """Write the ordinal day, month, and weekday of a date in Uzbek."""
    day = ordinal(value.day)
    month = _MONTHS[value.month - 1]
    weekday = _WEEKDAYS[value.weekday()]
    return f"{day} {month}, {weekday}"
