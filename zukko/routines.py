"""Voice shortcuts, learned tasks and routines (ideas from Atticus, MIT).

* Shortcuts: "focus mode desam, Slackni yop va eslatmalarni och" → saying "focus mode" runs both.
* Learned: an ask the AI had to work out once (a plan of known commands) replays instantly
  next time, with no AI. Saved in ~/.zukko/learned.json; unused for 30 days → forgotten.
* Routines: "har kuni soat 8 da ob-havoni ayt", "ish kunlari 9 da ...", "har 30 daqiqada ...".
  Checked every 20 s inside Zukko; costs nothing while waiting.
"""

from __future__ import annotations

import datetime as _dt
import json
import os
import re
import threading
import time
import uuid

from . import config
from .text import normalize

LEARNED_FILE = config.DATA_DIR / "learned.json"


# --- parsing ---------------------------------------------------------------------------
def parse_shortcut(text: str):
    """'X desam, Y' / 'when I say X, Y' → (X, Y) or None."""
    t = normalize(text)
    m = re.match(r"^(?:qachonki |agar )?(.{2,40}?)\s+(?:desam|deganimda|desam ham|deb aytsam)\s*,?\s+(.+)$", t)
    if not m:
        raw = (text or "").strip().lower()
        m = re.match(r"^when i say\s+[\"']?(.{2,40}?)[\"']?\s*,\s*(.+)$", raw)
        if m:
            return normalize(m.group(1)), normalize(m.group(2))
    if not m:
        return None
    trigger = m.group(1).strip(" ,\"'")
    action = re.sub(r"\s*\b(qil|bajar|qilib ber)\s*$", "", m.group(2).strip(" ,"))
    return (trigger, action) if trigger and action else None


_DAYS = r"(har kuni|kunda|every day|daily)"
_WEEKDAYS = r"(ish kunlari|har ish kuni|dushanbadan jumagacha|weekdays|every weekday)"


def parse_routine(text: str):
    """→ dict(kind, at|every, ask) or None."""
    t = normalize(text)
    m = re.search(r"\b(?:har|every)\s+(\d+)\s*(daqiqa|minut|min|minutes?|soat|hours?)\w*\s*(?:da|dan|,)?\s*(.+)$", t)
    if m:
        n = int(m.group(1))
        sec = n * (3600 if m.group(2).startswith(("soat", "hour")) else 60)
        if sec >= 300:
            return {"kind": "interval", "every": sec, "ask": _clean_ask(m.group(3))}
    kind = "weekdays" if re.search(_WEEKDAYS, t) else ("daily" if re.search(_DAYS, t) else None)
    if not kind:
        return None
    tm = re.search(r"(\d{1,2})[:.](\d{2})", text) or re.search(r"\bsoat\s+(\d{1,2})\b|\bat\s+(\d{1,2})\b|\b(\d{1,2})\s*(?:da|ga)\b", t)
    if not tm:
        return None
    groups = [g for g in tm.groups() if g is not None]
    hh = int(groups[0])
    mm = int(groups[1]) if len(groups) > 1 and tm.re.pattern.startswith("(\\d") else 0
    if not (0 <= hh < 24):
        return None
    rest = t
    rest = re.sub(_WEEKDAYS + "|" + _DAYS, " ", rest)
    rest = re.sub(r"\b(ertalab|kechqurun|soat|at)\b|\d{1,2}[:.]\d{2}|\b\d{1,2}\s*(da|ga)?\b", " ", rest)
    ask = _clean_ask(rest)
    return {"kind": kind, "at": "%02d:%02d" % (hh, mm), "ask": ask} if ask else None


def _clean_ask(s):
    s = re.sub(r"^\s*(da|dan|ga|,)\s+", "", s.strip())
    s = re.sub(r"\s*\b(eslatib tur|qilib tur)\b", "", s)
    return " ".join(s.split()).strip(" ,")


# --- learned tasks -----------------------------------------------------------------------
def _key(text):
    words = [w for w in normalize(text).split() if w not in ("iltimos", "menga", "please", "zukko", "hozir", "bir")]
    return " ".join(words)


def load_learned():
    try:
        with open(LEARNED_FILE, encoding="utf-8") as f:
            data = json.load(f)
        now = time.time()
        return {k: v for k, v in data.items() if now - v.get("used", now) < 30 * 86400}
    except Exception:
        return {}


def save_learned(data):
    try:
        LEARNED_FILE.parent.mkdir(parents=True, exist_ok=True)
        tmp = str(LEARNED_FILE) + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
        os.replace(tmp, LEARNED_FILE)
    except OSError:
        pass


_DEICTIC = re.compile(r"\b(shu\w*|bu|buni|bunga|ana\w*|mana|this|that|these|those|it|here)\b")


def learn(text, steps):
    """Remember a plan of intents [{"intent","args"}] that worked. Never learns 'this/that' asks."""
    if not steps or _DEICTIC.search(normalize(text)):
        return False
    data = load_learned()
    data[_key(text)] = {"steps": steps, "used": time.time(), "n": 1, "said": text}
    save_learned(data)
    return True


def recall(text):
    data = load_learned()
    k = _key(text)
    hit = data.get(k)
    if not hit:
        return None
    hit["used"] = time.time()
    hit["n"] = hit.get("n", 0) + 1
    save_learned(data)
    return hit["steps"]


def forget_learned(text=None):
    data = load_learned()
    if text is None:
        data = {}
    else:
        data.pop(_key(text), None)
    save_learned(data)


# --- routines scheduler --------------------------------------------------------------------
def new_routine(spec):
    spec = dict(spec)
    spec["id"] = uuid.uuid4().hex[:6]
    spec["last"] = 0
    return spec


def due(routine, now=None):
    now = now or _dt.datetime.now()
    last = routine.get("last", 0)
    if routine["kind"] == "interval":
        return time.mktime(now.timetuple()) - last >= routine["every"]
    if routine["kind"] == "weekdays" and now.weekday() >= 5:
        return False
    hh, mm = [int(x) for x in routine["at"].split(":")]
    slot = now.replace(hour=hh, minute=mm, second=0, microsecond=0)
    if now < slot or (now - slot).total_seconds() > 600:
        return False                         # missed by more than 10 min (computer asleep): skip
    return last < time.mktime(slot.timetuple())


class Scheduler:
    def __init__(self, cfg, run, announce=None):
        self.cfg, self.run, self.announce = cfg, run, announce
        self._stop = threading.Event()

    def start(self):
        threading.Thread(target=self._loop, daemon=True).start()

    def stop(self):
        self._stop.set()

    def _loop(self):
        while not self._stop.wait(20):
            if self.announce:
                try:
                    from . import planner
                    for item, mins in planner.due_events():
                        self.announce(item, mins)
                except Exception:
                    pass
            changed = False
            for r in list(self.cfg.get("routines", [])):
                try:
                    if due(r):
                        r["last"] = time.time()
                        changed = True
                        self.run(r["ask"])
                except Exception:
                    continue
            if changed:
                try:
                    config.save(self.cfg)
                except Exception:
                    pass
