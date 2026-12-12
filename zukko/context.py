"""Conversation context: Zukko remembers what it just showed you, so follow-ups work.

  "YouTube'da Yulduz Usmonova qidir"  → shows 5 videos      → "ikkinchisini och"
  "Yuklamalarda nima bor?"            → lists files          → "birinchisini och"
  "Navoiy haqida qidir"               → shows web results    → "uchinchisini och"
  "Google'da shuni och"               → "shuni" = what we were just talking about
  "boshqasini qo'y" / "keyingisi"     → the next item from the same list
"""

from __future__ import annotations

import re
import time

from .text import normalize

ORDINALS = {"birinchi": 1, "ikkinchi": 2, "uchinchi": 3, "tortinchi": 4, "beshinchi": 5, "oltinchi": 6,
            "oxirgi": -1, "songgi": -1, "first": 1, "second": 2, "third": 3, "fourth": 4, "fifth": 5,
            "sixth": 6, "last": -1, "1": 1, "2": 2, "3": 3, "4": 4, "5": 5, "6": 6,
            "pervyy": 1, "pervuyu": 1, "vtoroy": 2, "vtoruyu": 2, "tretiy": 3, "tretyu": 3}
_DEICTIC = r"\b(shuni|buni|uni|shu|bu|unga|shunga|o'sha|osha|oshani|it|that|this|eto|eta)\b"


class Context:
    def __init__(self):
        self.kind = None          # "files" | "youtube" | "web"
        self.items = []           # [(title, target)]  target = path | video id | url
        self.query = ""
        self.pos = 0              # last opened index (1-based)
        self.topic = ""           # what we were last talking about
        self.at = 0.0

    def remember(self, kind, items, query=""):
        self.kind, self.items, self.query, self.pos, self.at = kind, list(items), query, 0, time.time()
        if query:
            self.topic = query

    def set_topic(self, text):
        if text:
            self.topic = text

    def fresh(self, seconds=900):
        return self.items and time.time() - self.at < seconds

    def pick(self, index):
        """1-based, -1 = last, 0 = next. Returns (title, target, kind) or None."""
        if not self.items:
            return None
        if index == 0:
            index = self.pos + 1 if self.pos < len(self.items) else 1
        try:
            item = self.items[index - 1] if index > 0 else self.items[-1]
        except IndexError:
            return None
        self.pos = index if index > 0 else len(self.items)
        return item[0], item[1], self.kind

    def resolve(self, query):
        """Replace "shuni/buni/it" in a query with the current topic."""
        q = normalize(query or "")
        if self.topic and (not q or re.fullmatch(r"(%s\s*)+" % _DEICTIC[2:-2], q) or re.search(_DEICTIC, q)):
            rest = re.sub(_DEICTIC, " ", q).strip()
            return (self.topic + " " + rest).strip() if rest and rest not in self.topic else self.topic
        return query


def ordinal(text):
    """'birinchi', 'ikkinchisini', '2', 'second' → 1-based number (−1 = last) or None."""
    words = normalize(text or "").split()
    if len(words) > 3:
        return None
    for w in words:
        for key, n in ORDINALS.items():
            if w == key or (len(key) > 2 and w.startswith(key)):
                return n
    return None


def parse_followup(text):
    """→ ("open", index) / ("next",) / None.  index: 1-based, -1 last."""
    t = normalize(text)
    if re.search(r"\b(fayllar|videolar|natijalar|qoshiqlar|linklar)\w*", t):
        return None          # "oxirgi fayllarni ko'rsat" wants a list
    t = re.sub(r"\b(youtube|yutub|google|gugl|internet)\w*\b", " ", t)
    t = " ".join(t.split())
    m = re.match(r"^(?:iltimos |menga )?(birinchi|ikkinchi|uchinchi|tortinchi|beshinchi|oltinchi|oxirgi|songgi|"
                 r"[1-6])\w*(?:\s*-?\s*(?:si|sini|ni|chi|chisini|raqamli|raqam))?\s*(?:video\w*|fayl\w*|natija\w*|qoshiq\w*|link\w*|sayt\w*)?"
                 r"\s*(?:ni)?\s*(och\w*|qoy\w*|kor\w*|ijro\w*|eshittir\w*|bos\w*|kir\w*)?$", t)
    if m:
        return ("open", ORDINALS.get(m.group(1), 1))
    m = re.match(r"^(?:open|play|show)?\s*(?:the )?(first|second|third|fourth|fifth|sixth|last)(?: one| video| result| file| link)?$", t)
    if m:
        return ("open", ORDINALS[m.group(1)])
    m = re.match(r"^(?:otkroy |vklyuchi )?(pervyy|pervuyu|vtoroy|vtoruyu|tretiy|tretyu)$", t)
    if m:
        return ("open", ORDINALS[m.group(1)])
    if re.match(r"^(boshqa\w*|keyingi\w*|yana bittasi\w*|yana boshqa\w*|next( one)?|another( one)?|sleduyushchiy)"
                r"(\s+(video\w*|qoshiq\w*|natija\w*|fayl\w*))?(\s+(qoy|och|kor|play|open)\w*)?$", t):
        return ("next",)
    return None
