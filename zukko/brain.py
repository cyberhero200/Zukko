"""Turns what you said into an answer (and an action)."""

from __future__ import annotations

from dataclasses import dataclass

from . import NAME, intents
from .i18n import t
from .llm import AI
from .memory import Memory
from .skills import Skills, notify_os


@dataclass
class Reply:
    text: str
    exit: bool = False      # close the app
    sleep: bool = False     # stop listening until the wake word / button
    silent: bool = False    # do not speak (e.g. "stop")
    update: bool = False    # UI should check for updates
    settings: bool = False  # UI should open the settings window


# Intents whose skill takes no arguments.
_SIMPLE = {"time", "date", "joke", "coin", "dice", "screenshot", "lock", "pc_sleep",
           "notes_read", "notes_clear", "battery", "recent_files"}


class Brain:
    def __init__(self, cfg: dict, notify=None):
        self.cfg = cfg
        self.skills = Skills(cfg, notify)
        self.memory = Memory()
        self.ai = AI(cfg, memory=self.memory)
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
        if it.name in ("unknown", "open_unknown") and self.ai.enabled:
            routed = self.ai.route(text)
            if routed and routed[0] == "intent":
                args = dict(routed[2])
                if routed[1] in ("shutdown", "restart"):
                    args["needs_confirm"] = True
                it = intents.Intent(routed[1], args)
            elif routed and routed[0] == "answer":
                return Reply(routed[1])
        return self._run(it)

    def _learn_city(self, fact: str) -> None:
        """"Men Samarqandda yashayman" -> weather defaults to Samarkand."""
        from .text import normalize, strip_suffix
        from .intents import CITIES
        from . import config as _config
        for w in normalize(fact).split():
            base = strip_suffix(w)
            if base in CITIES:
                self.cfg["city"] = CITIES[base]
                _config.save(self.cfg)
                return

    def _delegate(self, name: str, task: str) -> Reply:
        """Send a task to ChatGPT / Claude / Gemini / Ollama in the background; announce when done."""
        import threading
        from .llm import display_name
        title = display_name(name)
        if not self.ai.configured(name):
            return Reply(t("ai_not_set", p=title))
        if not task:
            return Reply(t("ai_ask_what", p=title))

        def work():
            try:
                answer = self.ai.run_task(name, task)
                msg = t("ai_done", p=title) + "\n" + answer
            except Exception as e:
                msg = t("ai_failed", p=title, e=str(e)[:120])
            notify_os(self.name, t("ai_done", p=title) if "\n" in msg else msg)
            self.skills.notify(msg)

        threading.Thread(target=work, daemon=True).start()
        return Reply(t("ai_started", p=title))

    def _run(self, it) -> Reply:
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
        if n == "greet" and self.memory.name:
            return Reply(t("greet_name", user=self.memory.name))
        if n in ("greet", "how_are_you", "who", "thanks", "help"):
            return Reply(t(n, name=self.name))
        if n == "remember_name":
            self.memory.set_name(a.get("name", ""))
            return Reply(t("mem_name_saved", user=self.memory.name))
        if n == "recall_name":
            return Reply(t("mem_name", user=self.memory.name) if self.memory.name else t("mem_no_name"))
        if n == "remember_fact":
            fact = a.get("fact", "")
            self.memory.add_fact(fact)
            self._learn_city(fact)
            return Reply(t("mem_saved"))
        if n == "recall_all":
            items = ([t("mem_name", user=self.memory.name)] if self.memory.name else []) + self.memory.data["facts"][-8:]
            return Reply(t("mem_list", items="; ".join(items)) if items else t("mem_empty"))
        if n == "forget":
            k = self.memory.forget(a.get("what", ""))
            return Reply(t("mem_forgot") if k else t("mem_not_found"))
        if n in _SIMPLE:
            return Reply(getattr(s, n)())
        if n == "timer":
            try:
                return Reply(s.timer(int(a.get("seconds") or 0) or None))
            except (TypeError, ValueError):
                return Reply(s.timer(None))
        if n == "note_add":
            return Reply(s.note_add(a.get("text", "")))
        if n == "calc":
            try:
                return Reply(s.calc(float(a["a"]) if "." in str(a["a"]) else int(a["a"]), a["op"],
                                    float(a["b"]) if "." in str(a["b"]) else int(a["b"])))
            except (KeyError, TypeError, ValueError):
                return Reply(t("unknown"))
        if n == "volume":
            return Reply(s.volume(a["action"]))
        if n == "weather":
            return Reply(s.weather(a.get("city")))
        if n == "youtube":
            return Reply(s.youtube(a.get("query", "")))
        if n == "search":
            return Reply(s.search(a.get("query", "")))
        if n == "open_url":
            self.memory.used("site:" + a["url"].split("//")[-1].replace("www.", "").split("/")[0])
            return Reply(s.open_url(a["url"]))
        if n == "open_app":
            self.memory.used("app:" + a["app"])
            return Reply(s.open_app(a["app"]))
        if n == "open_folder":
            return Reply(s.open_folder(a["folder"]))
        if n == "check_update":
            return Reply("", update=True)
        if n == "open_settings":
            return Reply("", settings=True)
        if n == "delegate":
            return self._delegate(a.get("provider", ""), a.get("task", ""))
        if n == "find_file":
            return Reply(s.find_file(a.get("query", "")))

        if n == "open_unknown":
            return Reply(t("open_unknown", name=a.get("name") or "?"))
        return Reply(t("unknown"))
