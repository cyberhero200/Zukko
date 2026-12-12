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

FOLDER_WORDS = [
    ("documents", r"\b(hujjatlar|hujjatlarim|dokument|dokumentlar)\w*"),
    ("downloads", r"\b(yuklamalar|yuklab olinganlar|zagruzk|downloads)\w*"),
    ("pictures", r"\b(rasmlar|rasmlarim|suratlar|fotolar|fotosuratlar)\w*"),
    ("music", r"\b(musiqalar|musiqa papka|qoshiqlar papka)\w*"),
    ("videos", r"\b(videolar|videolarim)\w*"),
    ("desktop", r"\b(ish stoli|rabochiy stol|desktop)\w*"),
]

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


# Everyday phrasings (incl. Russian words common in Uzbek speech) -> words the rules know.
_ALIASES = [
    # how speech engines mishear the common names: "gül gül aç" → "google och"
    (r"\b(gul gul|gugul|gugil|kugul|gugal|gogle|gugle|guggl|gugl|gul gol|google le)\b", "google"),
    (r"\b(yu tub|yu tube|yutup|yutyup|yutube|you tube|yotub|yutib)\b", "youtube"),
    (r"\b(telegirom|telegrom|teligram|telegramma)\b", "telegram"),
    (r"\b(spotifay|spotifi|spatifay|spotfay)\b", "spotify"),
    (r"\b(balantlat|balandlatir|balandlashtir|balanlat)\w*", "balandlat"),
    (r"\b(pasaytr|pastlat|pasaytir)\w*", "pasaytir"),
    (r"\b(ach|ac|oc|ochch|oching|ochgin|ochib qoy|ochvor|ochib yubor)\b", "och"),
    (r"\b(notch|noch|och och)\b", "och"),
    (r"\b(otkroy|otkroi|otkroy|zapusti|zapustit|vklyuchi|vkluchi|ochiber|ochvorchi)\b", "och"),
    (r"\b(nayti|naydi|poishi|poisk|guglla|google qil|gugl qil|googlela)\b", "qidir"),
    (r"\b(skolko vremeni|kotoriy chas|vremya)\b", "soat necha"),
    (r"\b(pogoda|havo qanaqa|havo qanaqangi|bugun havo|ertaga havo)\b", "ob havo"),
    (r"\b(gromche|pogromche)\b", "ovozni kotar"),
    (r"\b(tishe|potishe)\b", "ovozni pasaytir"),
    (r"\b(vyklyuchi zvuk|bez zvuka|ovozsiz qil)\b", "ovozni ochir"),
    (r"\b(spasibo|rahmat senga|katta rahmat)\b", "rahmat"),
    (r"\b(privet|zdravstvuy|salom alaykum|assalom alaykum)\b", "salom"),
    (r"\b(poka|dosvidaniya|korishamiz)\b", "xayr"),
    (r"\b(zablokiruy|blokirovka)\b", "qulfla"),
    (r"\b(anekdot rasskazhi|kulgili narsa ayt|hazillash|kuldir meni)\b", "latifa ayt"),
    (r"\b(sen nimasan|kim bolasan)\b", "sen kimsan"),
    (r"\b(pesnyu|pesnya|pesni|treck)\b", "qoshiq"),
    (r"\b(skachay|skachat|zagruzi)\b", "yuklab ol"),
    (r"\bnechchi boldi\b", "soat necha"),
]


def _aliases(t: str) -> str:
    for pat, rep in _ALIASES:
        t = re.sub(pat, rep, t)
    return t


_AI_NAMES = [
    ("chatgpt", r"chat ?gpt|chatgpt|chatjpt|chat jipiti|gpt|jipiti"),
    ("claude", r"claude|klod|klaud|kloud|clod"),
    ("gemini", r"gemini|jemini|djemini|gemeni"),
    ("ollama", r"ollama|olama"),
]


def _parse_delegate(t: str):
    """'Claude'dan so'ra: ...', 'ChatGPT'ga ayt ...', 'ask Gemini to ...'."""
    for key, names in _AI_NAMES:
        m = re.search(r"\b(" + names + r")(dan|ga|ka|ni|da)?\b", t)
        if not m:
            continue
        verb = r"\b(sora|soragin|sorab ber|sorang|soroq|ayt|aytib ber|yozdir|qildir|ber|topshir|ask|tell|have)\w*"
        if not (_has(verb, t) or _has(r"^(ask|tell)\b", t)):
            continue
        rest = (t[:m.start()] + " " + t[m.end():])
        task = _remove([verb, r"\b(to|please|iltimos|ni|menga|uchun)\b"], rest)
        return Intent("delegate", {"provider": key, "task": task})
    return None


def _parse_memory(t: str):
    m = re.search(r"\b(?:mening ismim|meni ismim|ismim|my name is|call me)\s+([a-z\- ]{2,30}?)(?:\s+(?:dir|bo ?ladi))?$", t) \
        or re.search(r"\bmeni\s+([a-z\-]{2,20})\s+deb\s+(?:chaqir|ata)\w*", t)
    if m and not _has(r"\bnima\b|\bwhat\b", t):
        return Intent("remember_name", {"name": m.group(1).strip()})
    if _has(r"\b(ismim nima|meni ismim nima|mening ismim nima|whats my name|what is my name|meni kim deb)\b", t):
        return Intent("recall_name")
    if _has(r"\b(men haqimda nima bilasan|nimalarni eslab qolding|nima eslab qolding|what do you know about me|xotirangda nima)\b", t):
        return Intent("recall_all")
    if t in ("hammasini unut", "hamma narsani unut", "forget everything"):
        return Intent("forget", {"what": "hammasini"})
    m = re.search(r"^(?:(.+?)(?:ni|\s+ni|\s+haqidagini)\s+unut\w*|unut\w*\s+(.+)|forget\s+(?:about\s+)?(.+))$", t)
    if m:
        return Intent("forget", {"what": (m.group(1) or m.group(2) or m.group(3) or "").strip()})
    if t in ("hammasini unut", "hamma narsani unut", "forget everything"):
        return Intent("forget", {"what": "hammasini"})
    m = re.search(r"\b(men haqimda eslab qol|remember that i|remember i)\s*:?\s*(.+)", t)
    if m:
        fact = m.group(2).strip()
        return Intent("remember_fact", {"fact": ("I " + fact) if m.group(1).startswith("remember") else fact})
    if re.search(r"^men\s+.+\s+(yashayman|oqiyman|ishlayman|yaxshi koraman|yoqtiraman|tugilganman)$", t) \
            or re.search(r"^(tugilgan kunim|sevimli\s+\w+)\s+.+", t) or re.search(r"^i (live|study|work|love|like) .+", t):
        return Intent("remember_fact", {"fact": t})
    return None


_CUR = r"(dollar|usd|yevro|evro|euro|eur|rubl|ruble|rub|funt|pound|gbp|tenge|kzt|lira|yuan|yen|iena|von|won|dirham)"


def _num(t: str):
    m = re.search(r"\d+(?:[.,]\d+)?", t)
    if m:
        return float(m.group(0).replace(",", "."))
    return parse_number(t)


def clean_query(q: str) -> str:
    """'jarvis deb' -> 'jarvis', 'navoiy haqida' -> 'navoiy', 'amir temur degan narsani' -> 'amir temur'."""
    q = re.sub(r"\b(deb|degan|deganini|degani|haqida|haqidagi|tog'risida|togrisida|to'g'risida|narsani|narsa|"
               r"malumot|ma'lumot|malumotni|malumotlar|iltimos|menga|bir)\b", " ", q)
    q = re.sub(r"\s+ni$", "", q.strip())
    return " ".join(q.split())


def _parse_more(t: str):
    """Everyday commands added in 1.1 (Uzbek + English in one place)."""
    if _has(r"\b(yuklab ol|yuklab ber|yukla|skachat|skachay|download)\w*", t) and \
            _has(r"\b(qoshiq|musiqa|muzika|klip|video|youtube|yutub|mp3|pesn|song|music|track|film|kino)\w*", t):
        q = _remove([r"\b(yuklab ol|yuklab ber|yukla|skachat|skachay|download)\w*", r"\b(youtube|yutub)\w*",
                     r"\b(kirib|kir|ga|dan|da|va|keyin|iltimos|menga|mp3)\b"], t)
        return Intent("download_media", {"query": clean_query(q)})
    # money
    m = re.search(_CUR, t)
    if m and _has(r"\b(kurs|necha|qancha|som|rate|how much|convert|to sum|in sum)\w*", t):
        amount = _num(t)
        cur = m.group(1)
        return Intent("currency", {"code": cur, "amount": amount if amount and amount != 1 else None})
    if _has(r"\bvalyuta kurs|\bexchange rate|\bkurslar\b", t):
        return Intent("currency", {"code": "usd"})
    # prayer times
    if _has(r"\b(namoz|nomoz|prayer|azon)\w*", t) and _has(r"\b(vaqt|payt|time|qachon|soat)\w*", t):
        from .intents import CITIES as _C
        city = next((_C[strip_suffix(w)] for w in t.split() if strip_suffix(w) in _C), None)
        return Intent("prayer_times", {"city": city})
    # media
    if _has(r"\b(keyingi|next) (qoshiq|trek|musiqa|song|track)\w*|\bnext song\b|\bskip (song|track)\b", t):
        return Intent("media", {"action": "next"})
    if _has(r"\b(oldingi|previous|avvalgi) (qoshiq|trek|musiqa|song|track)\w*", t):
        return Intent("media", {"action": "prev"})
    if _has(r"\b(musiqa|qoshiq|muzika|music|song)\w* ?(ni )?(toxtat|pauza|pause|stop|davom ettir|resume|qayta qoy)\w*", t) \
            or _has(r"^(pauza|pause|play|resume)$|\b(pause|stop|resume|play) (the )?(music|song|track)\b", t):
        return Intent("media", {"action": "pause" if _has(r"toxtat|pauza|pause|stop", t) else "play"})
    # brightness
    if _has(r"\b(yorqin|yorug|brightness|ravshan)\w*", t) and _has(r"\b(ekran|screen|brightness|yorqin)\w*", t):
        down = _has(r"\b(pasaytir|kamaytir|xira|tushir|down|lower|dim|less)\w*", t)
        return Intent("brightness", {"action": "down" if down else "up"})
    # exact volume
    if _has(r"\b(ovoz|volume|tovush)\w*", t) and _has(r"\d+|\b(foiz|percent|%)\w*", t):
        n = _num(t)
        if n is not None and 0 <= n <= 100:
            return Intent("set_volume", {"percent": int(n)})
    # windows
    if _has(r"\b(ish stoli|rabochiy stol|desktop)\w* ?(ni )?(korsat|och|show)\w*|\bshow (the )?desktop\b|\bhammasini (yig|kichrayt)\w*", t):
        return Intent("show_desktop")
    if _has(r"^(bu )?(oynani|oyna|window|tabni|tab) (yop|close)\w*$|^close (this )?(window|tab)$", t):
        return Intent("close_window")
    # create folder
    if _has(r"\b(papka|jild|folder)\w* ?(yarat|create|make|tuz)\w*|\b(create|make|new) (a )?folder\b|\byangi (papka|jild)\b", t) \
            and not _has(r"\b(papkasini|papkani|jildni|jildini) och\b", t):
        where = "desktop"
        for key, pat in FOLDER_WORDS:
            if key != "desktop" and re.search(pat, t):
                where = key
                break
        name = _remove([r"\b(ish stoli|rabochiy stol|desktop|hujjat|dokument|documents|yuklama|downloads|zagruz)\w*",
                        r"\b(yangi|nomli|degan|called|named|new|a|create|make|qil|yarat|ochib|qoy|och|ber)\w*",
                        r"\b(papka|jild|folder)\w*", r"\b(da|ga|in|on|the)\b"], t)
        name = " ".join(w[:1].upper() + w[1:] for w in name.split())
        return Intent("create_folder", {"name": name or ("Yangi papka" if lang_is_uz(t) else "New folder"), "where": where})
    # computer info
    if _has(r"\bip\b|\bip manzil|\bip address", t):
        return Intent("ip_address")
    if _has(r"\b(qachondan beri|qancha vaqtdan beri|uptime|how long).*(ishla|yoniq|running|on\b|up\b)\w*|\buptime\b", t):
        return Intent("uptime")
    if _has(r"\b(kop|eng kop|kim|qaysi)\b.*\b(xotira|ram|memory)\w*.*\b(ye|ishlat|sarf|use|eat)\w*|\btop (apps|processes)\b|\bwhat.*using.*memory\b", t):
        return Intent("top_apps")
    if _has(r"\b(disk|xotira)\w*.*\b(joy|bosh joy|space|free)\w*|\b(bosh joy|free space|disk space)\b", t):
        return Intent("disk_space")
    # utilities
    if _has(r"\b(tasodifiy|random)\w* (son|raqam|number)\w*|\b(son|raqam) (tanla|top)\w*\b|\bpick a number\b", t):
        nums = [int(x) for x in re.findall(r"\d+", t)]
        lo, hi = (nums + [1, 100])[:2] if len(nums) != 1 else (1, nums[0])
        return Intent("random_number", {"low": lo, "high": hi})
    if _has(r"\b(parol|password)\w* ?(yarat|tuz|ber|top|generate|make|create|qil)\w*|\b(generate|create|make) (a )?(strong )?password\b|\b(yangi|kuchli) parol\b", t):
        n = _num(t)
        return Intent("password", {"length": int(n) if n else 16})
    m = re.match(r"^(tarjima qil\w*|translate|ingliz(chaga| tiliga)|ozbek(chaga| tiliga)|ruschaga)\s*:?\s*(.*)$", t)
    if m and m.group(4).strip():
        to = "en" if "ingliz" in m.group(1) else "uz" if "ozbek" in m.group(1) else "ru" if "rus" in m.group(1) else ""
        return Intent("translate", {"text": m.group(4).strip(), "to": to})
    m = re.search(r"\b(vikipediya|wikipedia|vikipedia)\w*\s+(.+)$", t) or re.match(r"^(.+?)\s+(vikipediya|wikipedia)\w*", t)
    if m:
        q = m.group(2) if m.group(1).startswith(("vik", "wik")) else m.group(1)
        q = _remove([r"\b(dan|da|qidir|top|och|haqida|search|about|on)\b"], q)
        if q:
            return Intent("wikipedia", {"query": q})
    m = re.search(r"\b(xaritada|xaritadan|on (the )?map|map of|google maps)\s+(.+)$", t)
    if m:
        q = _remove([r"\b(qayerda|qani|korsat|top|show|where is|qidir)\w*"], m.group(3))
        if q:
            return Intent("maps", {"query": q})
    if _has(r"^(xayrli tong|good morning|kunlik xulosa|brifing|briefing|kun xulosasi|bugun nima gap)\b", t):
        return Intent("briefing")
    return None


def lang_is_uz(t: str) -> bool:
    return not _has(r"\b(create|make|new|folder|the)\b", t)


def _parse_uz(t: str):
    t = _aliases(t)
    words = t.split()
    d = _parse_delegate(t)
    if d:
        return d
    mem = _parse_memory(t)
    if mem:
        return mem
    extra = _parse_more(t)
    if extra:
        return extra
    if _has(r"\b(korish|kamera|vision|jarvis|yuz va qol|imo ishora)\w* (rejim|mode)\w*|\b(vision|kamera) (mode|rejimi)", t) \
            or _has(r"\b(kamerani|kamera) (yoq|och|ishga tushir)\w*", t):
        off = _has(r"\b(ochir|yop|toxtat|off|disable|turn off)\w*", t)
        return Intent("vision", {"on": not off})
    if _has(r"\b(sozlamalar|sozlamalarni|nastroyk|settings|parametr)\w*", t) and _has(r"\b(och|ochib|open|kor)\w*", t) and not _has(r"\bkompyuter|tizim", t):
        return Intent("open_settings")
    if _has(r"\b(musiqa|qoshiq|muzika)\w* (qoy|qoyib|eshittir|yoq)\w*", t) and not _has(r"\byoutube|yutub", t):
        q = _remove([r"\b(musiqa|qoshiq|muzika)\w*", r"\b(qoy|qoyib|ber|eshittir|yoq)\w*"], t)
        return Intent("youtube", {"query": (q + " qoshiqlari").strip() if q else "ozbek qoshiqlari"})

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
        args = {"seconds": n * mult}
        if _has(r"\beslat\w*", t):     # "10 daqiqadan keyin choy ichishni eslat" → say what, not just "time's up"
            label = re.sub(r"^.*?\b(dan keyin|keyin|dan so'ng|dan song)\s+", "", t)
            label = re.sub(r"\s*\b(ni\s+)?eslat\w*.*$", "", label).strip()
            label = re.sub(r"ni$", "", label).strip()
            if label and label != t and not re.search(r"\d", label):
                args["label"] = label
        return Intent("timer", args)

    # --- Time & date ------------------------------------------------------
    if _has(r"\b(soat necha|soat nechchi|soat nechi|hozir soat|vaqt necha|vaqtni ayt|soat qancha)\b", t) or t in ("vaqt", "soat"):
        return Intent("time")
    if _has(r"\b(bugun nechanchi|bugun necha|qaysi kun|sana|bugungi kun|hafta kuni|bugun nima kun)\w*", t):
        return Intent("date")

    calc = _calc(t)
    if calc and _has(r"\b(necha|nechchi|qancha|boladi|hisobla)\w*", t):
        a, op, b = calc
        return Intent("calc", {"a": a, "op": op, "b": b})

    if _has(r"\b(yangilan|yangila|update|obnovl)\w*", t):
        return Intent("check_update")

    # --- Zukko OS tools: status, folders, documents, screen -----------------------------
    if _has(r"\b(tizim holati|kompyuter holati|kompyuterning holati|protsessor|operativ xotira|xotira qancha|disk qancha|joy qancha qoldi|tizim haqida)\b", t):
        return Intent("system_status")
    m = re.search(r"\b(eng katta|katta)\b.*\bfayl", t) or re.search(r"\bjoy (egallayotgan|olayotgan)\w* fayl", t)
    if m:
        n = parse_number(t) or 3
        folder = "downloads"
        for key, pat in FOLDER_WORDS:
            if _has(pat, t):
                folder = key
                break
        if _has(r"\b(kompyuter|hamma|barcha|shaxsiy)\w*", t):
            folder = "home"
        return Intent("largest_files", {"folder": folder, "count": n})
    if _has(r"\b(ekranda nima|ekranga qara|ekranni tushuntir|ekranimda|ekrandagi)\w*", t):
        return Intent("screen_look", {"question": ""})
    m = re.search(r"^(.+?)\s+(?:fayl|hujjat|pdf|dokument)\w*\s+(?:oqi|oqib|qisqacha|xulosa|mazmun)\w*", t)
    if m:
        return Intent("read_document", {"query": re.sub(r"\b(mening|menga|ning)\b", " ", m.group(1)).strip()})
    for key, pat in FOLDER_WORDS:
        if _has(pat, t) and _has(r"\b(nima bor|nimalar bor|ichida|royxat|korsat)\w*", t):
            return Intent("list_folder", {"folder": key})
    m = re.search(r"\b(birinchi|ikkinchi|uchinchi|tortinchi|beshinchi|oxirgi)\w*\s*(?:sini|ni)?\s*(och|ochib)\w*", t)
    if m:
        idx = {"birinchi": 1, "ikkinchi": 2, "uchinchi": 3, "tortinchi": 4, "beshinchi": 5, "oxirgi": -1}[m.group(1)]
        return Intent("open_last", {"index": idx})

    # --- Files & folders ----------------------------------------------------
    if _has(r"\b(oxirgi|songgi|yaqindagi|yangi) fayl\w*", t):
        return Intent("recent_files")
    m = re.search(r"^(.+?)\s+(?:degan |nomli )?(?:fayl|hujjat)\w*\s+(?:top|och|qidir|izla)\w*", t)
    if m:
        q = re.sub(r"\b(mening|menga|meni|ning)\b", " ", m.group(1)).strip()
        return Intent("find_file", {"query": q})
    for key, pat in FOLDER_WORDS:
        if _has(pat, t) and (_has(_OPEN, t) or _has(r"\bpapka\w*", t) or len(words) <= 2):
            return Intent("open_folder", {"folder": key})
    if _has(r"\b(batareya|batarey|zaryad|akkumulyator)\w*", t):
        return Intent("battery")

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
    # "Google'da X och" → open the best result; "Google'da X qidir" → results page
    m = re.match(r"^(?:google|gugl|guglda|internet)\w*\s+(.+?)\s+(och|ochib ber|kir|top|qidir|izla|korsat)\w*$", t)
    if m and not re.match(r"^(google|gugl)\w*$", m.group(1)):
        q = clean_query(re.sub(r"\b(ni|dan|da|ga)\b", " ", m.group(1)))
        if q:
            return Intent("search", {"query": q, "lucky": m.group(2).startswith(("och", "kir"))})
    m = re.match(r"^(?:youtube|yutub|yutyub)\w*\s+(.+?)\s+(och|ochib ber|kor)\w*$", t)
    if m and not re.match(r"^(birinchi|ikkinchi|uchinchi|oxirgi|keyingi|boshqa)", m.group(1)):
        q = clean_query(re.sub(r"\b(ni|kirib|kir|ga|dan|da)\b", " ", m.group(1)))
        if q:
            return Intent("youtube", {"query": q, "play": True})
    if _has(r"\b(youtube|yutub|yutyub)\w*", t) and _has(r"\b(qoy|qoyib|top|qidir|ijro|eshittir|korsat|izla)\w*", t):
        play = _has(r"\b(qoy|qoyib|ijro|eshittir)\w*", t) and not _has(r"\b(qidir|izla|top)\w*", t)
        q = _remove([r"\b(youtube|yutub|yutyub)\w*", r"\b(qoy|qoyib|qoyib ber|top|topib|qidir|ijro et|ijro|eshittir|korsat|izla|ber|ochib)\w*",
                     r"\b(kirib|kir|ga|dan|da|va|keyin|iltimos|menga)\b"], t)
        q = clean_query(q)
        return Intent("youtube", {"query": q, "play": play} if play else {"query": q})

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
        q = clean_query(q)
        return Intent("search", {"query": q})

    # Bare site/app name: "YouTube" -> open it.
    if len(words) <= 2:
        kind, target = _find_target(words)
        if kind == "site":
            return Intent("open_url", {"url": target})
        if kind == "app":
            return Intent("open_app", {"app": target})

    return None


YES = r"^(ha|xa|albatta|mayli|roziman|tasdiqlayman|ok|okay|xop|hop|bopti|ha ha|yes|yeah|yep|sure|of course|do it)\b"


def is_yes(raw: str) -> bool:
    return re.search(YES, normalize(raw)) is not None


# ---------------------------------------------------------------------------
# English commands (always understood, Uzbek is tried first)
# ---------------------------------------------------------------------------
APPS.update({"calculator": "calculator", "taskmanager": "taskmgr", "settings": "settings",
             "files": "files", "notepad": "notepad", "browser": "browser"})
_EN_FOLDERS = {"documents": "documents", "docs": "documents", "downloads": "downloads",
               "pictures": "pictures", "photos": "pictures", "music": "music",
               "videos": "videos", "movies": "videos", "desktop": "desktop"}


def _parse_en(t: str):
    t = t.replace("task manager", "taskmanager").replace("you tube", "youtube")
    words = t.split()
    if _has(r"\b(zukko|app|assistant) settings\b|\bopen settings\b|\bpreferences\b", t):
        return Intent("open_settings")
    if _has(r"\b(bye|goodbye|good bye|quit|exit|close the app)\b", t):
        return Intent("exit")
    if t in ("stop", "shut up", "be quiet", "silence", "enough"):
        return Intent("stop")
    if _has(r"\b(take a break|stop listening)\b", t):
        return Intent("sleep_assistant")
    if _has(r"\b(thank|thanks|thx)\b", t):
        return Intent("thanks")
    if _has(r"\b(who are you|your name|what are you)\b", t):
        return Intent("who")
    if _has(r"\b(what can you do|help|commands)\b", t):
        return Intent("help")
    if _has(r"\b(how are you|hows it going|whats up|how do you do)\b", t):
        return Intent("how_are_you")
    if _has(r"^(hello|hi|hey|good morning|good afternoon|good evening)\b", t):
        return Intent("greet")
    if _has(r"\b(joke|make me laugh|something funny)\b", t):
        return Intent("joke")
    if _has(r"\b(flip a coin|coin)\b", t):
        return Intent("coin")
    if _has(r"\b(roll a die|roll the dice|dice)\b", t):
        return Intent("dice")

    if _has(r"\b(delete|clear|remove) (all )?(my )?notes\b", t):
        return Intent("notes_clear")
    if _has(r"\b(read|show|what are) (me )?(my )?notes\b", t) or t in ("my notes", "notes"):
        return Intent("notes_read")
    m = re.search(r"\b(remember|write down|take a note|note down|note)( that| to)?\s+(.+)", t)
    if m:
        return Intent("note_add", {"text": m.group(3).strip()})

    if _has(r"\b(timer|alarm|remind me in)\b", t):
        n = 1 if _has(r"\b(a|an) (minute|hour|second)\b", t) else parse_number(t)
        if n is None:
            return Intent("timer", {"seconds": None})
        mult = 1 if _has(r"\bsecond", t) else 3600 if _has(r"\bhour", t) else 60
        args = {"seconds": n * mult}
        m = re.search(r"\b(?:minutes?|hours?|seconds?)\s+(?:to|that|about)\s+(.+)$", t)
        if m:
            args["label"] = m.group(1).strip()
        return Intent("timer", args)
    if _has(r"\b(what time|the time|current time|time is it)\b", t) or t == "time":
        return Intent("time")
    if _has(r"\b(what day|todays date|the date|what date|date today)\b", t):
        return Intent("date")
    m = re.search(r"(.+?)\s+(plus|minus|times|multiplied by|divided by|over)\s+(.+)", t)
    if m and _has(r"\b(what is|whats|how much|calculate|equals)\b", t):
        a, b = parse_number(m.group(1)), parse_number(m.group(3))
        op = {"plus": "+", "minus": "-", "times": "*", "multiplied by": "*", "divided by": "/", "over": "/"}[m.group(2)]
        if a is not None and b is not None:
            return Intent("calc", {"a": a, "op": op, "b": b})

    if _has(r"\b(screenshot|screen shot|capture the screen)\b", t):
        return Intent("screenshot")
    if _has(r"\b(volume|sound)\b", t):
        if _has(r"\b(up|louder|increase|raise)\b", t):
            return Intent("volume", {"action": "up"})
        if _has(r"\b(down|lower|quieter|decrease|reduce)\b", t):
            return Intent("volume", {"action": "down"})
        if _has(r"\bunmute\b", t):
            return Intent("volume", {"action": "unmute"})
        if _has(r"\b(mute|off)\b", t):
            return Intent("volume", {"action": "mute"})
    if _has(r"\b(update|updates|new version)\b", t):
        return Intent("check_update")
    if _has(r"\b(system status|cpu|memory usage|disk space|ram usage)\b", t):
        return Intent("system_status")
    m = re.search(r"\b(largest|biggest) (\w+ )?files?\b", t)
    if m:
        folder = next((v for k, v in _EN_FOLDERS.items() if re.search(r"\b%s\b" % k, t)), "downloads")
        return Intent("largest_files", {"folder": folder, "count": parse_number(t) or 3})
    if _has(r"\b(whats on my screen|what is on my screen|look at my screen|describe my screen|on the screen)\b", t):
        return Intent("screen_look", {"question": ""})
    m = re.search(r"\b(?:read|summari[sz]e)\s+(?:the |my )?(.+?)\s+(?:file|document|pdf)\b", t)
    if m:
        return Intent("read_document", {"query": m.group(1).strip()})
    m = re.search(r"\bwhats in (?:my )?(\w+)", t)
    if m and m.group(1) in _EN_FOLDERS:
        return Intent("list_folder", {"folder": _EN_FOLDERS[m.group(1)]})
    m = re.search(r"\bopen the (first|second|third|fourth|fifth|last) one\b", t)
    if m:
        return Intent("open_last", {"index": {"first": 1, "second": 2, "third": 3, "fourth": 4, "fifth": 5, "last": -1}[m.group(1)]})
    if _has(r"\bbattery\b", t):
        return Intent("battery")
    if _has(r"\block (the |my )?(computer|pc|screen|laptop)\b", t):
        return Intent("lock")
    if _has(r"\b(computer|pc|laptop|system)\b", t):
        if _has(r"\b(restart|reboot)\b", t):
            return Intent("restart", {"needs_confirm": True})
        if _has(r"\bsleep\b", t):
            return Intent("pc_sleep")
        if _has(r"\b(shut down|shutdown|turn off|power off|switch off)\b", t):
            return Intent("shutdown", {"needs_confirm": True})

    if _has(r"\b(weather|temperature|how hot|how cold|forecast)\b", t):
        m = re.search(r"\bin ([a-z ]+?)(?: today| now| tomorrow)?$", t)
        city = None
        if m:
            c = m.group(1).strip()
            city = CITIES.get(c, c.title())
        return Intent("weather", {"city": city})

    if _has(r"\byoutube\b", t) and _has(r"\b(play|search|find|watch|show)\b", t):
        q = _remove([r"\b(on|in) youtube\b", r"\byoutube\b", r"\b(play|search for|search|find|watch|show me|show)\b"], t)
        return Intent("youtube", {"query": q})

    if _has(r"\brecent files\b", t):
        return Intent("recent_files")
    m = re.search(r"\b(?:find|open|search for|look for)\s+(?:the |my )?(?:file )?(.+?)\s+(?:file|document)\b", t) \
        or re.search(r"\b(?:find|search for|look for)\s+(?:the |my )?file\s+(?:called |named )?(.+)", t)
    if m:
        return Intent("find_file", {"query": m.group(1).strip()})

    if _has(r"^(open|launch|start|go to|run|show)\b", t):
        for w in words:
            if w in _EN_FOLDERS:
                return Intent("open_folder", {"folder": _EN_FOLDERS[w]})
        kind, target = _find_target(words)
        if kind == "site":
            return Intent("open_url", {"url": target})
        if kind == "app":
            return Intent("open_app", {"app": target})
        m = re.search(r"\b([a-z0-9-]+)\s?(uz|com|org|ru|net)\b", t)
        if m:
            return Intent("open_url", {"url": "https://%s.%s" % (m.group(1), m.group(2))})
        return Intent("open_unknown", {"name": _remove([r"^(open|launch|start|go to|run|show)\b", r"\bthe\b"], t)})

    m = re.search(r"^(?:search for|search|google|look up)\s+(.+)", t)
    if m:
        return Intent("search", {"query": m.group(1).strip()})
    return None


# ---------------------------------------------------------------------------
# Forgiving understanding: fillers, misheard words, whole-phrase guesses
# ---------------------------------------------------------------------------
_FILLERS = {"app", "ap", "ep", "e", "ee", "eee", "hmm", "mm", "iltimos", "pliz", "please", "bro", "aka", "uka",
            "hey", "xosh", "hosh", "endi", "qani", "ozgina", "zukko", "zuko", "jon", "ukam", "akajon", "okay"}

_VOCAB = sorted(set(list(SITES) + list(APPS) + list(CITIES) + [
    "yordam", "taymer", "eslatma", "eslatmalar", "eslatmalarim", "skrinshot", "kompyuter", "qulfla", "ovozni",
    "ovoz", "qidir", "qidirib", "ochib", "och", "ochgin", "havo", "ob", "latifa", "hazil", "hujjatlar",
    "yuklamalar", "rasmlar", "videolar", "musiqa", "batareya", "budilnik", "salom", "rahmat", "xayr", "soat",
    "necha", "nechchi", "bugun", "sana", "pasaytir", "kotar", "oshir", "kamaytir", "sozlamalar", "sozlamalarni",
    "yangilanish", "kimsan", "qalaysan", "nima", "qila", "olasan", "daqiqa", "soniya", "qoy", "qoyib", "ayt",
    "aytib", "yoz", "yozib", "eslab", "qol", "top", "fayl", "faylini", "papka", "tanga", "zar", "uxla", "toxta",
]))

_PHRASES = {
    "yordam": "yordam", "nima qila olasan": "nima qila olasan", "soat necha": "soat necha",
    "bugun nechanchi sana": "bugun nechanchi sana", "latifa ayt": "latifa ayt", "ob havo qanday": "ob havo",
    "skrinshot ol": "skrinshot ol", "ovozni kotar": "ovozni kotar", "ovozni pasaytir": "ovozni pasaytir",
    "ovozni ochir": "ovozni ochir", "kompyuterni qulfla": "kompyuterni qulfla", "eslatmalarimni oqi": "eslatmalarimni oqi",
    "sen kimsan": "sen kimsan", "rahmat": "rahmat", "salom": "salom", "xayr": "xayr", "youtubeni och": "youtubeni och",
    "telegramni och": "telegramni och", "brauzerni och": "brauzerni och", "kalkulyatorni och": "kalkulyatorni och",
    "sozlamalarni och": "sozlamalarni och", "yangilanish bormi": "yangilanish bormi", "batareya necha foiz": "batareya",
    "musiqa qoy": "musiqa qoy", "hujjatlarni och": "hujjatlarni och", "yuklamalarni och": "yuklamalar papkasini och",
    "tanga tashla": "tanga tashla", "uxla": "uxla", "qalaysan": "qalaysan", "oxirgi fayllar": "oxirgi fayllar",
}


def _strip_fillers(t: str) -> str:
    words = t.split()
    kept = [w for w in words if w not in _FILLERS]
    return " ".join(kept) if kept else t


def _correct(t: str) -> str:
    import difflib
    out = []
    for w in t.split():
        if len(w) < 3 or w in _VOCAB:
            out.append(w)
            continue
        stem = strip_suffix(w)
        suffix = w[len(stem):]
        match = difflib.get_close_matches(stem, _VOCAB, n=1, cutoff=0.78)
        out.append(match[0] + suffix if match else w)
    return " ".join(out)


def _catalog_phrases():
    """Every example on Settings → Commands is also a pattern Zukko can guess from."""
    try:
        from .commands_catalog import CATALOG
    except Exception:
        return
    for _cat, uz, en, *_ in CATALOG:
        for p in (uz, en):
            n = re.sub(r"[?!.,:]", "", normalize(p)).strip()
            if n and not re.search(r"\d", n):
                _PHRASES.setdefault(n, n)


def _phrase_guess(t: str):
    """Whole-phrase guess for garbled speech: 'soat nech bo'ldi' -> 'soat necha'."""
    import difflib
    if not getattr(_phrase_guess, "_ready", False):
        _catalog_phrases()
        _phrase_guess._ready = True
    match = difflib.get_close_matches(t, list(_PHRASES), n=1, cutoff=0.72)
    if match:
        return _PHRASES[match[0]]
    # all words of a known phrase are (roughly) inside a longer sentence
    words = t.split()
    best, best_len = None, 1
    for phrase in _PHRASES:
        pw = phrase.split()
        if len(pw) <= best_len or len(pw) > len(words):
            continue
        if all(difflib.get_close_matches(w, words, n=1, cutoff=0.8) for w in pw):
            best, best_len = phrase, len(pw)
    return _PHRASES[best] if best else None


_MATH = re.compile(r"^[\d\s.,+\-*/^()%]+$|^.*\b(sqrt|sin|cos|tan|log)\s*\(")


def _parse_raw(raw: str):
    """Things that need the punctuation normalize() drops: clock times, math, research."""
    low = raw.strip().lower().replace("ʻ", "'").replace("’", "'").replace("‘", "'").replace("ʼ", "'")
    # "soat 17:30 da ... eslat", "17.30 da suv ichishni eslat", "remind me at 9:15 to call mom"
    if re.search(r"eslat|remind|ogohlantir|напомни", low) and re.search(r"\d{1,2}[:.]\d{2}|\bsoat\s+\S+", low) \
            and not re.search(r"\b(dan|daqiqa\w*|minut\w*|soatdan)\s+(keyin|so'ng)\b", low):
        # "soat 17:30 da ... eslat", "ertaga soat 9 da onamga qo'ng'iroq qilishni eslat", "juma kuni 10:00 da"
        from .planner import parse_when
        day, hm, rest = parse_when(low)
        if hm:
            text = re.sub(r"\b(remind me|remind|to|menga|eslatib qo'?y\w*|eslat\w*|iltimos|please|напомни|kuni)\b", " ", rest)
            text = re.sub(r"\b(\w+?)ni$", r"\1", " ".join(text.split()))
            args = {"at": "%02d:%02d" % hm, "text": text}
            import datetime as _dt
            if day and day != _dt.date.today():
                args["date"] = day.isoformat()
            return Intent("remind_at", args)
    # "remind me at 7pm to call mom", "remind me at 7 to stretch"
    m = re.search(r"\bremind me (?:at|by) (\d{1,2})\s*(am|pm)?\b(?:\s+(?:to|that|about))?\s*(.*)$", low)
    if m:
        h = int(m.group(1)) % 12 + (12 if m.group(2) == "pm" or (not m.group(2) and 1 <= int(m.group(1)) <= 6) else 0)
        return Intent("remind_at", {"at": "%02d:00" % h, "text": m.group(3).strip()})
    # "hisobla (12.5*4)^2/3", "calculate sqrt(81)+2", "(3+4)*5"
    expr = re.sub(r"^(hisobla\w*|calculate|compute|solve|nechchi|qancha)\s*:?\s*", "", low)
    expr = re.sub(r"\s*(ni hisobla\w*|=\s*\??|nechchi|qancha)\s*$", "", expr)
    if any(op in expr for op in "*/^(") and _MATH.match(expr) and re.search(r"\d", expr):
        return Intent("calc_expr", {"expression": expr})
    # "internetdan qidir: ...", "internetdan ... haqida ma'lumot top", "research ..."
    m = re.match(r"^(internetdan|internetda|webdan|research|look up|google qil)\s+(.+)$", low)
    if m:
        q = clean_query(re.sub(r"\b(qidir\w*|top\w*|izla\w*)\b", " ", m.group(2)))
        if q:
            return Intent("web_search", {"query": q})
    return None


def _parse_early(t: str):
    """Phrasings that other rules used to get wrong (found by the understanding audit): checked first."""
    # "telegramni yop", "spotifyni yopib qo'y", "close spotify" — closing must never open the app
    m = re.match(r"^(.+?)(?:ni|ni ham)?\s+(yop|yopib qoy|yopib tashla|ochir|ochirib qoy|ochirib tashla)$|^(?:close|quit|exit) (.+)$", t)
    if m:
        name = (m.group(1) or m.group(3) or "").strip()
        if name and not re.search(r"\b(kompyuter|komp|ekran|ovoz|oyna|tab|chiroq|yorqin|kamera|wifi|bluetooth|notch|"
                                  r"eslatma|qayd|taymer|budilnik|musiqa|qoshiq|window|this|the window|computer|sound|hamma|barcha|va|and)\w*\b", name) \
                and len(name.split()) <= 3:
            return Intent("quit_app", {"name": name})
    # "25 ni 4 ga ko'paytir", "100 ni 4 ga bo'l", "12 plus 30", "what is 15 percent of 200"
    m = re.match(r"^(\d+(?:[.,]\d+)?)\s*(?:ni)?\s+(\d+(?:[.,]\d+)?)\s*(?:ga)?\s+(kopaytir|bol|qosh|ayir)\w*$", t)
    if m:
        a, b = float(m.group(1).replace(",", ".")), float(m.group(2).replace(",", "."))
        op = {"kopaytir": "*", "bol": "/", "qosh": "+", "ayir": "-"}[m.group(3)]
        return Intent("calc", {"a": a, "op": op, "b": b})
    m = re.match(r"^(?:what is |whats |how much is |calculate )?(\d+(?:\.\d+)?) ?(?:percent|foiz|%) (?:of|dan) (\d+(?:\.\d+)?)\??$"
                 r"|^(\d+(?:\.\d+)?) ?(?:ning|dan) (\d+(?:\.\d+)?) ?(?:foizi|foiz)\w*", t)
    if m:
        p_, whole = (m.group(1), m.group(2)) if m.group(1) else (m.group(4), m.group(3))
        return Intent("calc", {"a": float(whole), "op": "*", "b": float(p_) / 100})
    m = re.match(r"^(?:what is |whats |calculate )?(-?\d+(?:\.\d+)?) (plus|minus|times|multiplied by|divided by|over) (-?\d+(?:\.\d+)?)\??$", t)
    if m:
        op = {"plus": "+", "minus": "-", "times": "*", "multiplied by": "*", "divided by": "/", "over": "/"}[m.group(2)]
        return Intent("calc", {"a": float(m.group(1)), "op": op, "b": float(m.group(3))})
    # "salomni inglizchaga tarjima qil", "how do you say thank you in uzbek", "translate hello to russian"
    m = re.match(r"^(.+?)(?:ni)? (inglizcha|ingliz tili|ozbekcha|ozbek tili|ruscha|rus tili)\w* ?(tarjima qil\w*|tarjima\w*|ayt\w*|qanday)?\w*$", t)
    if m and m.group(3) or (m and "tarjima" in t):
        to = "en" if "ingliz" in m.group(2) else "uz" if "ozbek" in m.group(2) else "ru"
        return Intent("translate", {"text": m.group(1).strip(), "to": to})
    m = re.match(r"^how (?:do you|do i|to) say (.+?) in (uzbek|english|russian)\??$|^translate (.+?) (?:to|into) (uzbek|english|russian)$", t)
    if m:
        text, lang = (m.group(1), m.group(2)) if m.group(1) else (m.group(3), m.group(4))
        return Intent("translate", {"text": text.strip(), "to": {"uzbek": "uz", "english": "en", "russian": "ru"}[lang]})
    # rain / snow questions are weather questions
    if re.search(r"\b(yomgir|qor|dol)\w* (yog|yogadi|yogar|yogmoq)\w*|\b(will it|is it going to) (rain|snow)\b|\b(soyabon|umbrella)\b", t):
        return Intent("weather", {"city": None, "when": "tomorrow" if re.search(r"\b(ertaga|tomorrow)\b", t) else None})
    return None


def _parse_late(t: str):
    """Fallbacks for short everyday phrases before giving up."""
    if re.match(r"^(vaqt|soat) (qancha|necha|nechchi)\w*|^(qancha|necha) vaqt boldi$", t):
        return Intent("time")
    if re.match(r"^(sal |biroz |yana )?(balandroq|kattaroq|baland|louder)( qil\w*)?$", t):
        return Intent("volume", {"action": "up"})
    if re.match(r"^(sal |biroz |yana )?(pastroq|sekinroq|pasroq|quieter|softer)( qil\w*)?$", t):
        return Intent("volume", {"action": "down"})
    if re.match(r"^(mute|unmute|ovozsiz|ovozsiz qil\w*)$", t):
        return Intent("volume", {"action": "mute"})
    if re.match(r"^(tinch|tinchlan|jim|ovozingni ochir|bas qil|yetar|shush|quiet)$", t):
        return Intent("stop")
    m = re.match(r"^(bomdod|tong|peshin|asr|shom|xufton|hufton|iftor|saharlik)\w* (qachon|nechida|soat nechida|vaqti)\w*", t)
    if m:
        return Intent("prayer_times", {"city": None})
    if re.match(r"^(ertalabki |kunlik |bugungi )?(brifing|xulosa|svodka)\w*$|^(morning |daily )?briefing$|^kun xulosasi$", t):
        return Intent("briefing")
    if re.search(r"\b(internet|wifi|tarmoq)\w* (tezlig|tezlik|holat)\w*|\bspeed ?test\b|\binternet speed\b", t):
        return Intent("system_status")
    m = re.match(r"^(.{3,60}?) (haqida|togrisida) (malumot|nima bilasan|aytib ber|gapirib ber)?\w*$|^(.{3,60}?) haqida$", t)
    if m:
        q = (m.group(1) or m.group(4) or "").strip()
        if q and len(q.split()) <= 5 and not re.search(r"\b(menga|sen|men|yoz|insho|reja)\b", q):
            return Intent("wikipedia", {"query": q})
    return None


def parse(raw: str) -> Intent:
    t = normalize(raw)
    if not t:
        return Intent("empty")
    special = _parse_raw(raw)
    if special:
        return special
    early = _parse_early(t)
    if early:
        return early
    first = _parse_uz(t) or _parse_en(t)
    if first and first.name == "delegate":
        clean = re.sub(r"(?i)^\s*(ask|tell|have)?\s*[\w ]*?(chat ?gpt|claude|gemini|ollama|klod|jemini)[\w'ʻ’`]*\s*"
                       r"(so[\'ʻ’`]?ra\w*|ayt\w*|to)?\s*[:,\-–]?\s*", "", raw).strip()
        if clean and clean != raw.strip():
            first.args["task"] = clean
        return first
    if first and first.name == "remember_fact" and first.args.get("fact") == t:
        first.args["fact"] = raw.strip()  # keep the user's own spelling
    if first and first.name != "open_unknown":
        return first
    # 1) drop filler words ("app", "iltimos", "bro"...), 2) fix misheard words, 3) guess the whole phrase
    candidates = []
    stripped = _strip_fillers(t)
    candidates.append(stripped)
    candidates.append(_correct(stripped))
    guess = _phrase_guess(_correct(stripped))
    if guess:
        candidates.append(guess)
    for text in candidates:
        if text == t:
            continue
        it = _parse_early(text) or _parse_uz(text) or _parse_en(text)
        if it and it.name != "open_unknown":
            return it
    late = _parse_late(t) or _parse_late(_correct(stripped))
    if late and (not first or first.name == "open_unknown" and late.name != "wikipedia"):
        return late
    return first or Intent("unknown", {"text": raw})
