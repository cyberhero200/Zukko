"""Turns what you said into an answer (and an action)."""

from __future__ import annotations

import random
from dataclasses import dataclass

from . import NAME, intents
from .llm import LocalLLM
from .skills import Skills


@dataclass
class Reply:
    text: str
    exit: bool = False      # close the app
    sleep: bool = False     # stop listening until the wake word / button
    silent: bool = False    # do not speak (e.g. "stop")


HELP = (
    "Men oflayn ishlayman va mana bularni qila olaman: vaqt va sanani aytaman, "
    "saytlar va dasturlarni ochaman, Google va YouTube'da qidiraman, taymer qo'yaman, "
    "eslatma yozaman, ovozni boshqaraman, skrinshot olaman, kompyuterni qulflayman yoki o'chiraman, "
    "ob-havoni aytaman, hisoblayman va latifa aytib beraman."
)


class Brain:
    def __init__(self, cfg: dict, notify=None):
        self.cfg = cfg
        self.skills = Skills(cfg, notify)
        self.llm = LocalLLM(cfg)
        self.pending = None  # intent waiting for "ha"

    @property
    def name(self) -> str:
        return self.cfg.get("name", NAME)

    def handle(self, text: str) -> Reply:
        if self.pending is not None:
            intent, self.pending = self.pending, None
            if intents.is_yes(text):
                return Reply(getattr(self.skills, intent.name)())
            return Reply("Bekor qilindi. Kompyuter joyida qoladi.")

        it = intents.parse(text)
        s = self.skills
        n = it.name
        a = it.args

        if n == "empty":
            return Reply("", silent=True)
        if n in ("shutdown", "restart"):
            self.pending = it
            what = "o'chiraymi" if n == "shutdown" else "qayta yuklaymi"
            return Reply("Rostdan ham kompyuterni %s? Ha yoki yo'q deng." % what)
        if n == "exit":
            return Reply(random.choice(["Xayr! Kerak bo'lsam, chaqiring.", "Ko'rishguncha!"]), exit=True)
        if n == "stop":
            return Reply("", silent=True)
        if n == "sleep_assistant":
            return Reply("Mayli, dam olaman. Kerak bo'lsam, %s deb chaqiring." % self.name, sleep=True)
        if n == "greet":
            return Reply(random.choice([
                "Assalomu alaykum! Xizmatingizga tayyorman.",
                "Va alaykum assalom! Nima yordam kerak?",
                "Salom! %s shu yerda." % self.name,
            ]))
        if n == "how_are_you":
            return Reply(random.choice([
                "Zo'r! Protsessor salqin, kayfiyat a'lo. O'zingiz-chi?",
                "Yaxshi, rahmat! Internetsiz ham baxtliman.",
            ]))
        if n == "who":
            return Reply("Men %s, o'zbek tilida gapiradigan kompyuter yordamchisiman. "
                         "Internetsiz ishlayman va eski kompyuterlarda ham uchib yuraman." % self.name)
        if n == "thanks":
            return Reply(random.choice(["Arziydi!", "Doim xizmatingizdaman.", "Hech gap emas!"]))
        if n == "help":
            return Reply(HELP)
        if n in ("time", "date", "joke", "coin", "dice", "screenshot", "lock",
                 "pc_sleep", "notes_read", "notes_clear"):
            return Reply(getattr(s, n)())
        if n == "timer":
            return Reply(s.timer(a.get("seconds")))
        if n == "note_add":
            return Reply(s.note_add(a.get("text", "")))
        if n == "calc":
            return Reply(s.calc(a["a"], a["op"], a["b"]))
        if n == "volume":
            return Reply(s.volume(a["action"]))
        if n == "weather":
            return Reply(s.weather(a.get("city")))
        if n == "youtube":
            return Reply(s.youtube(a.get("query", "")))
        if n == "search":
            return Reply(s.search(a.get("query", "")))
        if n == "open_url":
            return Reply(s.open_url(a["url"]))
        if n == "open_app":
            return Reply(s.open_app(a["app"]))
        if n == "open_unknown":
            return Reply("%s degan narsani topa olmadim. Boshqacha aytib ko'ring." % (a.get("name") or "Bu"))

        # Unknown: try the optional local AI, otherwise be honest.
        if self.llm.enabled:
            answer = self.llm.ask(text)
            if answer:
                return Reply(answer)
        return Reply(random.choice([
            "Kechirasiz, tushunmadim. Yordam deng, nima qila olishimni aytaman.",
            "Hmm, buni hali o'rganmadim. Yordam deb so'rang.",
        ]))
