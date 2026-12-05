"""Optional AI brain for anything the built-in commands don't cover.

Off by default — Zukko works fully without it. Pick one in
~/.zukko/config.json -> "ai":

  "provider": "ollama"     local and free, needs a stronger PC (4+ GB RAM)
                           install https://ollama.com, run: ollama pull qwen2.5:3b
  "provider": "openai"     any OpenAI-compatible cloud API (OpenAI, Groq,
                           OpenRouter, ...): set "url", "model", "api_key"
  "provider": "anthropic"  Claude: set "model" and "api_key"

Only plain stdlib HTTP is used, no extra packages.
"""

from __future__ import annotations

import json
import urllib.request

from .i18n import lang
from .net import urlopen

SYSTEM = {
    "uz": ("Sen {name} — kompyuter yordamchisisan. Har doim o'zbek tilida, lotin yozuvida javob ber. "
           "Javoblaring qisqa (1-3 gap), aniq, do'stona va biroz hazil aralash bo'lsin. "
           "Markdown, ro'yxat yoki emoji ishlatma: javobing ovoz chiqarib o'qiladi."),
    "en": ("You are {name}, a friendly computer assistant. Answer in English in 1-3 short, clear sentences "
           "with a touch of humour. No markdown, lists or emoji: your answer is read aloud."),
}


ROUTER = """You turn a user's request (Uzbek, English or Russian, maybe misheard by speech recognition)
into ONE command for a desktop assistant, or answer it.
Reply with JSON only, no other text:
  {"intent": "<name>", "args": {...}}   when it is one of these commands
  {"answer": "<short reply in %s>"}     otherwise
Commands (args in brackets):
  time, date, joke, screenshot, lock, battery, recent_files, notes_read, help,
  timer {"seconds": int}, note_add {"text": str}, volume {"action": "up|down|mute|unmute"},
  weather {"city": str|null}, youtube {"query": str}, search {"query": str},
  open_url {"url": str}, open_app {"app": "calculator|notepad|browser|files|terminal|settings|taskmgr|paint|telegram"},
  open_folder {"folder": "documents|downloads|pictures|music|videos|desktop|home"},
  find_file {"query": str}, calc {"a": number, "op": "+|-|*|/", "b": number},
  shutdown, restart (the app asks the user to confirm)."""

ALLOWED = {"time", "date", "joke", "screenshot", "lock", "battery", "recent_files", "notes_read", "help",
           "timer", "note_add", "volume", "weather", "youtube", "search", "open_url", "open_app",
           "open_folder", "find_file", "calc", "shutdown", "restart"}


class AI:
    def __init__(self, cfg: dict):
        self.cfg = cfg
        self.history = []

    @property
    def conf(self) -> dict:
        return self.cfg.get("ai") or {}

    @property
    def enabled(self) -> bool:
        return self.conf.get("provider", "none") not in ("", "none", None)

    def _post(self, url: str, body: dict, headers: dict) -> dict:
        headers = dict(headers, **{"Content-Type": "application/json"})
        req = urllib.request.Request(url, data=json.dumps(body).encode("utf-8"), headers=headers)
        with urlopen(req, timeout=int(self.conf.get("timeout", 60))) as r:
            return json.loads(r.read().decode("utf-8"))

    def route(self, text: str):
        """Ask the AI to map a request to a command. Returns ("intent", name, args) or ("answer", text) or None."""
        language = "Uzbek (Latin script)" if lang() == "uz" else "English"
        saved = self.history
        self.history = []
        try:
            raw = self.ask(text, system_override=ROUTER % language)
        finally:
            self.history = saved
        if not raw:
            return None
        try:
            start, end = raw.index("{"), raw.rindex("}") + 1
            data = json.loads(raw[start:end])
        except (ValueError, TypeError):
            return ("answer", raw)
        if data.get("intent") in ALLOWED:
            return ("intent", data["intent"], data.get("args") or {})
        if data.get("answer"):
            return ("answer", str(data["answer"]))
        return None

    def ask(self, text: str, system_override=None):
        c = self.conf
        provider = c.get("provider")
        system = system_override or SYSTEM[lang()].format(name=self.cfg.get("name", "Zukko"))
        self.history = (self.history + [{"role": "user", "content": text}])[-10:]
        try:
            if provider == "ollama":
                data = self._post(c.get("url", "http://localhost:11434").rstrip("/") + "/api/chat",
                                  {"model": c.get("model", "qwen2.5:3b"), "stream": False,
                                   "messages": [{"role": "system", "content": system}] + self.history}, {})
                answer = data["message"]["content"]
            elif provider == "openai":
                data = self._post(c.get("url", "https://api.openai.com/v1").rstrip("/") + "/chat/completions",
                                  {"model": c.get("model", "gpt-4o-mini"),
                                   "messages": [{"role": "system", "content": system}] + self.history},
                                  {"Authorization": "Bearer " + c.get("api_key", "")})
                answer = data["choices"][0]["message"]["content"]
            elif provider == "anthropic":
                data = self._post(c.get("url", "https://api.anthropic.com/v1").rstrip("/") + "/messages",
                                  {"model": c.get("model", "claude-haiku-5-5"), "max_tokens": 300,
                                   "system": system, "messages": self.history},
                                  {"x-api-key": c.get("api_key", ""), "anthropic-version": "2023-06-01"})
                answer = "".join(b.get("text", "") for b in data.get("content", []))
            else:
                return None
        except Exception:
            self.history.pop()
            return None
        answer = (answer or "").strip()
        if answer:
            self.history.append({"role": "assistant", "content": answer})
        return answer or None
