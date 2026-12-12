"""Tasks and calendar: "ertaga soat 3 da Ali bilan uchrashuv qo'sh", "bugungi rejam", "vazifalarim".

Everything is stored locally in ~/.zukko/tasks.json (no account, works offline). On macOS
an event can also be copied into the Calendar app (optional, AppleScript).
"""

from __future__ import annotations

import datetime as _dt
import json
import platform
import re
import subprocess
import uuid
from .config import DATA_DIR

OS = platform.system()
STORE = DATA_DIR / "tasks.json"

WEEKDAYS = {
    "dushanba": 0, "seshanba": 1, "chorshanba": 2, "payshanba": 3, "juma": 4, "shanba": 5, "yakshanba": 6,
    "monday": 0, "tuesday": 1, "wednesday": 2, "thursday": 3, "friday": 4, "saturday": 5, "sunday": 6,
}
_WD = r"(dushanba|seshanba|chorshanba|payshanba|juma|shanba|yakshanba|monday|tuesday|wednesday|thursday|friday|saturday|sunday)"
_UZ_NUM = {"bir": 1, "ikki": 2, "uch": 3, "to'rt": 4, "tort": 4, "besh": 5, "olti": 6, "yetti": 7, "sakkiz": 8,
           "to'qqiz": 9, "toqqiz": 9, "o'n": 10, "on": 10, "o'n bir": 11, "o'n ikki": 12}


def _low(text: str) -> str:
    s = (text or "").strip().lower()
    for a in ("ʻ", "’", "‘", "ʼ", "`"):
        s = s.replace(a, "'")
    return " ".join(s.split())


# --- when? ------------------------------------------------------------------------------------
def parse_when(text: str, now=None):
    """(date or None, (h, m) or None, text without the date/time words)."""
    now = now or _dt.datetime.now()
    s = " " + _low(text) + " "
    day = None
    m = re.search(r"\b(\d{1,2}) (kun|kundan|days?)( keyin| so'ng| later)?\b|\bin (\d{1,2}) days?\b", s)
    if m:
        n = int(m.group(1) or m.group(4))
        day = now.date() + _dt.timedelta(days=n)
        s = s[:m.start()] + " " + s[m.end():]
    for pat, add in ((r"\b(indin\w*|day after tomorrow|послезавтра)\b", 2), (r"\b(ertaga\w*|ertangi|tomorrow|завтра)\b", 1),
                     (r"\b(bugun\w*|today|tonight|сегодня)\b", 0)):
        m = re.search(pat, s)
        if m and day is None:
            day = now.date() + _dt.timedelta(days=add)
            s = s[:m.start()] + " " + s[m.end():]
    m = re.search(r"\b(next |on |keyingi )?" + _WD + r"(ga|da|ni)?( kuni)?\b", s)
    if m and day is None:
        wd = WEEKDAYS[m.group(2)]
        ahead = (wd - now.weekday()) % 7 or 7
        day = now.date() + _dt.timedelta(days=ahead)
        s = s[:m.start()] + " " + s[m.end():]

    hm = None
    pm = bool(re.search(r"\b(kechqurun|kechki|kechasi|tushdan keyin|kunduzi|pm|evening|afternoon|tonight)\b", s))
    am = bool(re.search(r"\b(ertalab|tongda|erta tongda|am|morning)\b", s))
    m = re.search(r"\b(\d{1,2})[:.](\d{2})\b", s)
    if m:
        hm = (int(m.group(1)), int(m.group(2)))
        s = s[:m.start()] + " " + s[m.end():]
    else:
        m = re.search(r"\b(soat|at)\s+(\d{1,2})(\s*(da|ga|pm|am|lar(da)?))?\b|\b(\d{1,2})\s*(pm|am)\b", s)
        if m:
            h = int(m.group(2) or m.group(6))
            pm = pm or "pm" in (m.group(0) or "")
            am = am or "am" in (m.group(0) or "")
            hm = (h, 0)
            s = s[:m.start()] + " " + s[m.end():]
        else:
            m = re.search(r"\bsoat\s+(o'n ikki|o'n bir|o'n|bir|ikki|uch|to'rt|tort|besh|olti|yetti|sakkiz|to'qqiz|toqqiz)\b", s)
            if m:
                hm = (_UZ_NUM[m.group(1)], 0)
                s = s[:m.start()] + " " + s[m.end():]
    if hm:
        h, mi = hm
        if pm and h < 12:
            h += 12
        elif am and h == 12:
            h = 0
        elif not am and not pm and 1 <= h <= 6:
            h += 12          # "soat 3 da uchrashuv" means 15:00, not 3 at night
        hm = (h % 24, mi % 60)
        if day is None:
            day = now.date() if (h, mi) > (now.hour, now.minute) else now.date() + _dt.timedelta(days=1)
    s = re.sub(r"\b(kechqurun|kechki|kechasi|tushdan keyin|kunduzi|ertalab|tongda|erta|pm|am|evening|afternoon|morning|"
               r"tonight|soat|da|ga|at|on|in|for)\b", " ", s)
    return day, hm, " ".join(s.split())


# --- storage ----------------------------------------------------------------------------------
def load():
    try:
        data = json.loads(STORE.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except Exception:
        return []


def save(items):
    STORE.parent.mkdir(parents=True, exist_ok=True)
    tmp = STORE.with_suffix(".tmp")
    tmp.write_text(json.dumps(items, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(STORE)


def add(text, kind="task", day=None, hm=None):
    item = {"id": uuid.uuid4().hex[:6], "text": text.strip(), "kind": kind, "done": False,
            "date": day.isoformat() if day else None, "time": "%02d:%02d" % hm if hm else None,
            "created": _dt.datetime.now().isoformat(timespec="seconds")}
    items = load()
    items.append(item)
    save(items)
    return item


def for_day(day, items=None):
    """Events and tasks of a day (+ overdue open tasks when it is today), sorted by time."""
    items = load() if items is None else items
    iso = day.isoformat()
    today = _dt.date.today().isoformat()
    out = [i for i in items if not i.get("done") and (i.get("date") == iso or
           (iso == today and i.get("kind") == "task" and i.get("date") and i["date"] < today))]
    return sorted(out, key=lambda i: (i.get("time") or "99:99", i.get("text", "")))


def open_tasks(items=None):
    items = load() if items is None else items
    return [i for i in items if not i.get("done") and i.get("kind") != "reminder"]


def mark_done(ref: str):
    """'birinchi', '2', or words of the task. Returns the item or None."""
    items = load()
    todo = [i for i in items if not i.get("done") and i.get("kind") != "reminder"]
    if not todo:
        return None
    from .context import ordinal
    n = ordinal(ref)
    hit = None
    if n:
        hit = todo[n - 1] if n <= len(todo) else None
    else:
        import difflib
        words = set(_low(ref).split()) - {"ni", "vazifa", "vazifani", "task", "the", "bajardim", "tugatdim", "done"}
        best = 0.0
        for i in todo:
            tw = set(_low(i["text"]).split())
            score = len(words & tw) + difflib.SequenceMatcher(None, " ".join(sorted(words)), " ".join(sorted(tw))).ratio()
            if score > best:
                best, hit = score, i
        if best < 0.6:
            hit = None
    if hit:
        hit["done"] = True
        save(items)
    return hit


def clear_done():
    items = load()
    keep = [i for i in items if not i.get("done")]
    save(keep)
    return len(items) - len(keep)


def due_events(now=None, before_min=10):
    """Events starting within `before_min` minutes, and reminders that are due now, not announced yet
    (marks them; a reminder is done once announced)."""
    now = now or _dt.datetime.now()
    items = load()
    hits = []
    for i in items:
        if i.get("done") or i.get("announced") or not (i.get("date") and i.get("time")):
            continue
        try:
            at = _dt.datetime.fromisoformat("%sT%s" % (i["date"], i["time"]))
        except ValueError:
            continue
        mins = (at - now).total_seconds() / 60
        reminder = i.get("kind") == "reminder"
        if (-30 <= mins <= 0.34) if reminder else (-5 <= mins <= before_min):
            i["announced"] = True
            if reminder:
                i["done"] = True
            hits.append((i, max(0, int(round(mins)))))
    if hits:
        save(items)
    return hits


def to_mac_calendar(item) -> bool:
    """Copy an event into Calendar.app (first calendar). Silently False if anything fails."""
    if OS != "Darwin" or not (item.get("date") and item.get("time")):
        return False
    y, mo, d = [int(x) for x in item["date"].split("-")]
    h, mi = [int(x) for x in item["time"].split(":")]
    title = item["text"].replace('"', "'")
    script = ('set d to current date\nset year of d to %d\nset month of d to %d\nset day of d to %d\n'
              'set hours of d to %d\nset minutes of d to %d\nset seconds of d to 0\n'
              'tell application "Calendar"\n tell (first calendar whose writable is true)\n'
              '  make new event with properties {summary:"%s", start date:d, end date:(d + 3600)}\n end tell\nend tell'
              % (y, mo, d, h, mi, title))
    try:
        r = subprocess.run(["osascript", "-e", script], capture_output=True, timeout=15)
        return r.returncode == 0
    except Exception:
        return False


# --- what did the user ask? ---------------------------------------------------------------------
_EVENT = r"(uchrashuv\w*|meeting|majlis\w*|yig'ilish\w*|appointment|event|qo'ng'iroq|call with|zoom|vstrecha|встреча)"
_ADD = r"(qo'sh\w*|qosh\w*|belgila\w*|yozib qo'y\w*|yoz\b|add|schedule|set up|put|kalendar\w*|calendar|bor\b)"


def parse(text: str):
    """(action, args) or None. Actions: add_event, add_task, today, day, tasks, done, clear."""
    s = _low(text)
    s2 = re.sub(r"[?!.,]", " ", s)
    s2 = " ".join(s2.split())
    if re.search(r"^(bugun(gi)? (reja\w*|ishlar\w*|vazifa\w*|nima (ishlar\w*|qilishim kerak|bor|rejam))|bugun nima qilaman|"
                 r"kun tartib\w*|today'?s (plan|schedule|agenda|tasks)|what'?s on (my )?(schedule|agenda|calendar)( today)?|"
                 r"what do i have today|my (plan|schedule|agenda) (for )?today|reja\w* bugun)", s2):
        return ("today", {})
    if re.search(r"^(ertangi (reja\w*|ishlar\w*)|ertaga nima (bor|ishlar\w*|qilishim kerak)|tomorrow'?s (plan|schedule|agenda)|"
                 r"what'?s on tomorrow|what do i have tomorrow)", s2):
        return ("day", {"offset": 1})
    if re.search(r"^(vazifalar\w*|vazifa ro'yxati|ishlar ro'yxati|ro'yxatim|my (tasks|to-?dos?|to-?do list)|"
                 r"(show|list) (my )?(tasks|to-?dos?)|to-?do list|tasks)$", s2):
        return ("tasks", {})
    if re.search(r"^(bajarilganlarni (tozala|o'chir)|clear (completed|done) tasks)", s2):
        return ("clear", {})
    m = re.search(r"^(.*?)\s*(ni|vazifa\w*ni)?\s*(bajardim|tugatdim|qilib bo'ldim|qildim|tayyor bo'ldi)$|^(done|finished|completed|mark) (.+?)( as done)?$", s2)
    if m and not re.search(r"\b(dars\w*|reja\w*|lesson|study)\b", s2):
        ref = (m.group(1) or m.group(5) or "").strip()
        if ref:
            return ("done", {"ref": ref})
    if re.search(_EVENT, s2) and (re.search(_ADD, s2) or re.search(r"\d{1,2}[:.]\d{2}|\bsoat\b|\bat \d", s2)) \
            and not re.search(r"\b(boshla|start|join|qo'shil|eslat|remind)\w*\b", s2):
        day, hm, rest = parse_when(s)
        rest = re.sub(r"\b" + _ADD + r"|\b(menga|iltimos|please|ga|kalendarga|kalendarimga|to my|my|calendar|a|an|the)\b",
                      " ", rest)
        rest = " ".join(re.sub(r"[?!.,]", " ", rest).split())
        return ("add_event", {"text": rest or "uchrashuv", "day": day, "hm": hm})
    m = re.search(r"^(vazifa\w*|task|to-?do)\s*(ga|lar\w*ga)?\s*(qo'sh\w*|qosh\w*|add)?\s*:?\s*(.+)$|"
                  r"^(.+?)\s*(ni|ni ham)?\s*(vazifa\w*ga|ro'yxat\w*ga|to-?do\w*)\s*(qo'sh\w*|qosh\w*|yoz\w*)$|"
                  r"^add (a )?(task|to-?do)\s*:?\s*(.+)$|^add (.+) to (my )?(tasks|to-?do list|list)$", s2)
    if m:
        body = (m.group(4) or m.group(5) or m.group(11) or m.group(12) or "").strip()
        body = re.sub(r"^(qo'sh\w*|qosh\w*|add)\s+", "", body)
        if body and not re.match(r"^(lar\w*|lar ro'yxati)$", body):
            day, hm, rest = parse_when(body)
            return ("add_task", {"text": rest or body, "day": day, "hm": hm})
    return None
