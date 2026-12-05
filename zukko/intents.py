"""Rule-based Uzbek command understanding. 100% offline, no AI model needed.

``parse("YouTube'da Sherali Jo'rayev qo'shiqlarini qo'y")``
-> Intent("youtube", {"query": "sherali jorayev qoshiqlarini"})

Rules are tried top to bottom; the first match wins. Input is normalized by
``text.normalize`` (lowercase Latin, no apostrophes), so patterns below are
written without apostrophes: "o'chir" is "ochir", "qo'y" is "qoy".
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from .text import normalize, parse_number, strip_suffix


@dataclass
class Intent:
    name: str
    args: dict = field(default_factory=dict)


def _has(pattern: str, text: str) -> bool:
    return re.search(pattern, text) is not None


def _remove(patterns, text: str) -> str:
    for p in patterns:
        text = re.sub(p, " ", text)
    return re.sub(r"\s+", " ", text).strip()


# Websites. Keys are spoken forms (normalized), values are URLs.
SITES = {
    "youtube": "https://www.youtube.com", "yutub": "https://www.youtube.com",
    "yutyub": "https://www.youtube.com",
    "google": "https://www.google.com", "gugl": "https://www.google.com",
    "instagram": "https://www.instagram.com", "insta": "https://www.instagram.com",
    "instagramm": "https://www.instagram.com",
    "facebook": "https://www.facebook.com", "feysbuk": "https://www.facebook.com",
    "github": "https://github.com", "gitxab": "https://github.com",
    "gmail": "https://mail.google.com", "pochta": "https://mail.google.com",
    "vikipediya": "https://uz.wikipedia.org", "wikipedia": "https://uz.wikipedia.org",
    "tiktok": "https://www.tiktok.com", "tiktak": "https://www.tiktok.com",
    "kunuz": "https://kun.uz", "daryo": "https://daryo.uz",
    "xarita": "https://www.google.com/maps", "karta": "https://www.google.com/maps",
}

# Desktop apps. Values are app keys understood by skills.open_app.
APPS = {
    "kalkulyator": "calculator", "kalkulator": "calculator", "hisoblagich": "calculator",
    "bloknot": "notepad", "notepad": "notepad", "daftar": "notepad",
    "brauzer": "browser", "browser": "browser", "internet": "browser",
    "papka": "files", "fayllar": "files", "fayl": "files", "provodnik": "files",
    "explorer": "files", "terminal": "terminal", "konsol": "terminal",
    "sozlamalar": "settings", "nastroyka": "settings", "sozlama": "settings",
    "dispetcher": "taskmgr", "paint": "paint", "telegram": "telegram",
    "telegramm": "telegram",
}

CITIES = {
    "toshkent": "Tashkent", "samarqand": "Samarkand", "buxoro": "Bukhara",
    "xiva": "Khiva", "urganch": "Urgench", "nukus": "Nukus",
    "namangan": "Namangan", "andijon": "Andijan", "fargona": "Fergana",
    "qoqon": "Kokand", "qarshi": "Karshi", "termiz": "Termez",
    "jizzax": "Jizzakh", "guliston": "Gulistan", "navoiy": "Navoiy",
    "nurafshon": "Nurafshon", "margilon": "Margilan", "chirchiq": "Chirchiq",
    "angren": "Angren", "shahrisabz": "Shahrisabz", "olmaliq": "Almalyk",
    "moskva": "Moscow", "london": "London", "istanbul": "Istanbul",
    "seul": "Seoul", "dubay": "Dubai",
}

_OPEN = r"\b(och|ochib|ochgin|ochin|ochvor|ochib ber|ishga tushir|kir)\w*"
_SEARCH = r"\b(qidir|izla|izlab|qidirib)\w*"


def _find_target(words):
    for w in words:
        for cand in (w, strip_suffix(w), re.sub(r"(ni|ga|da|dan)$", "", w)):
            if cand in SITES:
                return "site", SITES[cand]
            if cand in APPS:
                return "app", APPS[cand]
    return None, None


def _calc(text: str):
    ops = [
        (r"\b(qoshuv|qoshish|plyus|plus)\b|\+", "+"),
        (r"\b(ayiruv|ayir|ayirish|minus)\b|\s-\s", "-"),
        (r"\b(karra|kopaytirish|kopaytiruv|marta)\b|\*|\bx\b", "*"),
        (r"\b(bolinsa|bolish|taqsim|bolingan)\b|/", "/"),
    ]
    for pat, op in ops:
        m = re.search(pat, text)
        if m:
            a = parse_number(text[: m.start()])
            b = parse_number(text[m.end():])
            if a is not None and b is not None:
                return a, op, b
    return None


def parse(raw: str) -> Intent:
    t = normalize(raw)
    if not t:
        return Intent("empty")
    words = t.split()

    # --- Small talk -------------------------------------------------------
    if _has(r"\b(xayr|hayr|korishguncha|chiqish|dasturni yop)\b", t):
        return Intent("exit")
    if _has(r"\b(jim bol|toxta|bas)\b", t) and len(words) <= 3:
        return Intent("stop")
    if _has(r"\b(uxla|dam ol)\b", t) and not _has(r"\bkomp", t):
        return Intent("sleep_assistant")
    if _has(r"\b(rahmat|raxmat|tashakkur|sagbol|sag bol|katta rahmat)\b", t):
        return Intent("thanks")
    if _has(r"\b(sen kimsan|kimsan|isming nima|ismin nima|ozing haqingda|seni kim)\b", t):
        return Intent("who")
    if _has(r"\b(nima qila olasan|nimalar qila olasan|yordam|buyruqlar|imkoniyat)\w*", t):
        return Intent("help")
    if _has(r"\b(qalaysan|yaxshimisan|ishlar qalay|nima gap|qandaysan)\b", t):
        return Intent("how_are_you")
    if _has(r"\b(salom|assalomu alaykum|assalom|xayrli tong|hayrli tong|xayrli kech|hayrli kech|xayrli kun)\b", t):
        return Intent("greet")

    # --- Fun --------------------------------------------------------------
    if _has(r"\b(latifa|hazil|anekdot|kuldir)\w*", t):
        return Intent("joke")
    if _has(r"\btanga\b", t):
        return Intent("coin")
    if _has(r"\b(zar|kubik)\b", t):
        return Intent("dice")

    # --- Notes ------------------------------------------------------------
    if _has(r"\b(eslatma|qayd)\w* (ochir|tozala)", t):
        return Intent("notes_clear")
    if _has(r"\b(eslatmalarim|qaydlarim|eslatmalarni oqi|eslatmalarni ayt|nima yozgan edim)\w*", t):
        return Intent("notes_read")
    note_trig = r"\b(eslatma yoz|eslab qol|yozib qoy|yozib ol|qayd et|yodda tut)\w*"
    if _has(note_trig, t):
        body = _remove([note_trig, r"\bni\b$"], t)
        return Intent("note_add", {"text": body})

    # --- Timer (before time: "1 soatga taymer") ----------------------------
    if _has(r"\b(taymer|budilnik)\w*", t) or _has(r"\b\w+ (soniya|sekund|daqiqa|minut|soat)\w* (dan|dan keyin|keyin)\b", t):
        n = parse_number(t)
        if n is None:
            return Intent("timer", {"seconds": None})
        mult = 60
        if _has(r"\b(soniya|sekund)\w*", t):
            mult = 1
        elif _has(r"\bsoat\w*", t):
            mult = 3600
        return Intent("timer", {"seconds": n * mult})

    # --- Time & date ------------------------------------------------------
    if _has(r"\b(soat necha|soat nechchi|soat nechi|hozir soat|vaqt necha|vaqtni ayt|soat qancha)\b", t) or t in ("vaqt", "soat"):
        return Intent("time")
    if _has(r"\b(bugun nechanchi|bugun necha|qaysi kun|sana|bugungi kun|hafta kuni|bugun nima kun)\w*", t):
        return Intent("date")

    calc = _calc(t)
    if calc and _has(r"\b(necha|nechchi|qancha|boladi|hisobla)\w*", t):
        a, op, b = calc
        return Intent("calc", {"a": a, "op": op, "b": b})

    # --- PC control -------------------------------------------------------
    if _has(r"\b(skrinshot|screenshot|skrin|ekran rasm|ekranni suratga|ekranni rasmga)\w*", t):
        return Intent("screenshot")
    if _has(r"\b(ovoz|tovush|gromkost|zvuk)\w*", t):
        if _has(r"\b(kotar|oshir|baland|kuchaytir|kopaytir|qosh)\w*", t):
            return Intent("volume", {"action": "up"})
        if _has(r"\b(pasaytir|kamaytir|past|sekin|tushir)\w*", t):
            return Intent("volume", {"action": "down"})
        if _has(r"\b(ochir|jim)\w*", t):
            return Intent("volume", {"action": "mute"})
        if _has(r"\b(yoq|qaytar)\w*", t):
            return Intent("volume", {"action": "unmute"})
    if _has(r"\b(qulfla|blokla|bloklash|qulflab)\w*", t):
        return Intent("lock")
    if _has(r"\bkomp\w*", t) or _has(r"\btizim\w*", t):
        if _has(r"\b(qayta yukla|qayta yoq|perezagruz|restart|qayta ishga)\w*", t):
            return Intent("restart", {"needs_confirm": True})
        if _has(r"\buxlat\w*", t):
            return Intent("pc_sleep")
        if _has(r"\bochir\w*", t):
            return Intent("shutdown", {"needs_confirm": True})

    # --- Weather ----------------------------------------------------------
    if _has(r"\b(ob havo|obhavo|havo qanday|havo qalay|harorat|necha gradus|issiqmi|sovuqmi)\b", t):
        city = None
        for w in words:
            base = strip_suffix(w)
            if base in CITIES:
                city = CITIES[base]
                break
        return Intent("weather", {"city": city})

    # --- YouTube play -----------------------------------------------------
    if _has(r"\b(youtube|yutub|yutyub)\w*", t) and _has(r"\b(qoy|qoyib|top|qidir|ijro|eshittir|korsat|izla)\w*", t):
        q = _remove([r"\b(youtube|yutub|yutyub)\w*", r"\b(qoy|qoyib|qoyib ber|top|topib|qidir|ijro et|ijro|eshittir|korsat|izla|ber|ochib)\w*"], t)
        return Intent("youtube", {"query": q})

    # --- Open site / app ----------------------------------------------------
    if _has(_OPEN, t):
        kind, target = _find_target(words)
        if kind == "site":
            return Intent("open_url", {"url": target})
        if kind == "app":
            return Intent("open_app", {"app": target})
        m = re.search(r"\b([a-z0-9-]+)\s?(uz|com|org|ru|net)\b", t)
        if m:
            return Intent("open_url", {"url": "https://%s.%s" % (m.group(1), m.group(2))})
        name = _remove([_OPEN, r"\bni\b"], t)
        return Intent("open_unknown", {"name": name})

    # --- Search -----------------------------------------------------------
    if _has(_SEARCH, t) or _has(r"\b(googleda|gugldan|googledan|internetdan)\b", t):
        q = _remove([_SEARCH, r"\b(googleda|googledan|gugldan|internetdan|internetda|google|ber|menga)\b"], t)
        q = re.sub(r"\s+ni$", "", q).strip()
        return Intent("search", {"query": q})

    # Bare site/app name: "YouTube" -> open it.
    if len(words) <= 2:
        kind, target = _find_target(words)
        if kind == "site":
            return Intent("open_url", {"url": target})
        if kind == "app":
            return Intent("open_app", {"app": target})

    return Intent("unknown", {"text": raw})


YES = r"^(ha|xa|albatta|mayli|roziman|tasdiqlayman|ok|xop|hop|bopti|ha ha)\b"


def is_yes(raw: str) -> bool:
    return re.search(YES, normalize(raw)) is not None
