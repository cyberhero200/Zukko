"""Turns what you said into an answer (and an action)."""

from __future__ import annotations

from dataclasses import dataclass

from . import NAME, intents
from .i18n import t
from .llm import AI
from .skills import Skills


@dataclass
class Reply:
    text: str
    exit: bool = False      # close the app
    sleep: bool = False     # stop listening until the wake word / button
    silent: bool = False    # do not speak (e.g. "stop")
    update: bool = False    # UI should check for updates


# Intents whose skill takes no arguments.
_SIMPLE = {"time", "date", "joke", "coin", "dice", "screenshot", "lock", "pc_sleep",
           "notes_read", "notes_clear", "battery", "recent_files"}


class Brain:
    def __init__(self, cfg: dict, notify=None):
        self.cfg = cfg
        self.skills = Skills(cfg, notify)
        self.ai = AI(cfg)
        self.pending = None  # intent waiting for "yes"

    @property
    def name(self) -> str:
        return self.cfg.get("name", NAME)

    def handle(self, text: str) -> Reply:
        if self.pending is not None:
            intent, self.pending = self.pending, None
            if intents.is_yes(text):
                return Reply(getattr(self.skills, intent.name)())
            return Reply(t("cancelled"))

        it = intents.parse(text)
        s, n, a = self.skills, it.name, it.args

        if n in ("empty", "stop"):
            return Reply("", silent=True)
        if n in ("shutdown", "restart"):
            self.pending = it
            return Reply(t("confirm_" + n))
        if n == "exit":
            return Reply(t("bye"), exit=True)
        if n == "sleep_assistant":
            return Reply(t("sleep", name=self.name), sleep=True)
        if n in ("greet", "how_are_you", "who", "thanks", "help"):
            return Reply(t(n, name=self.name))
        if n in _SIMPLE:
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
        if n == "open_folder":
            return Reply(s.open_folder(a["folder"]))
        if n == "check_update":
            return Reply("", update=True)
        if n == "find_file":
            return Reply(s.find_file(a.get("query", "")))

        # Not a known command: ask the optional AI brain (local or cloud).
        if self.ai.enabled:
            answer = self.ai.ask(text)
            if answer:
                return Reply(answer)
        if n == "open_unknown":
            return Reply(t("open_unknown", name=a.get("name") or "?"))
        return Reply(t("unknown"))
