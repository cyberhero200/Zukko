"""Zukko's local memory: what it learns about you stays on this computer.

~/.zukko/memory.json keeps:
  name      what to call you ("Ismim Behruz", "Meni Bek deb chaqir")
  facts     things you told it ("Men Samarqandda yashayman", "Tug'ilgan kunim 5-mart")
  usage     which sites/apps you open most
  history   the last AI conversation turns, so chats continue after a restart
The AI brain (if connected) gets a short summary so its answers fit you.
"""

from __future__ import annotations

import json
import threading

from . import config

FILE = config.DATA_DIR / "memory.json"
_lock = threading.Lock()


class Memory:
    def __init__(self):
        self.data = {"name": "", "facts": [], "usage": {}, "history": []}
        try:
            if FILE.exists():
                self.data.update(json.loads(FILE.read_text(encoding="utf-8")))
        except (ValueError, OSError):
            pass

    def save(self):
        with _lock:
            try:
                config.DATA_DIR.mkdir(parents=True, exist_ok=True)
                FILE.write_text(json.dumps(self.data, ensure_ascii=False, indent=2), encoding="utf-8")
            except OSError:
                pass

    # --- name & facts -------------------------------------------------------------
    @property
    def name(self) -> str:
        return self.data.get("name", "")

    def set_name(self, name: str):
        self.data["name"] = name.strip().title()
        self.save()

    def add_fact(self, fact: str):
        fact = fact.strip().rstrip(".")
        if not fact:
            return
        facts = [f for f in self.data["facts"] if f.lower() != fact.lower()]
        facts.append(fact)
        self.data["facts"] = facts[-50:]
        self.save()

    def forget(self, what: str) -> int:
        from .text import normalize
        w = normalize(what)
        if not w or w in ("hammasini", "hamma narsani", "everything", "all"):
            n = len(self.data["facts"]) + (1 if self.name else 0)
            self.data.update(name="", facts=[], history=[])
            self.save()
            return n
        before = len(self.data["facts"])
        self.data["facts"] = [f for f in self.data["facts"] if w not in normalize(f)]
        removed = before - len(self.data["facts"])
        if self.name and w in normalize(self.name):
            self.data["name"] = ""
            removed += 1
        self.save()
        return removed

    # --- usage ------------------------------------------------------------------------
    def used(self, key: str):
        u = self.data.setdefault("usage", {})
        u[key] = u.get(key, 0) + 1
        self.save()

    def favourites(self, n=3):
        u = self.data.get("usage", {})
        return [k for k, _ in sorted(u.items(), key=lambda kv: -kv[1])[:n]]

    # --- AI context ---------------------------------------------------------------------
    def summary(self, lang: str = "uz") -> str:
        parts = []
        if self.name:
            parts.append(("Foydalanuvchining ismi: %s." if lang == "uz" else "The user's name is %s.") % self.name)
        if self.data["facts"]:
            parts.append(("U haqida ma'lumotlar: " if lang == "uz" else "Facts about the user: ") + "; ".join(self.data["facts"][-15:]) + ".")
        fav = self.favourites()
        if fav:
            parts.append(("Ko'p ochadi: " if lang == "uz" else "Often opens: ") + ", ".join(f.split(":", 1)[-1] for f in fav) + ".")
        return " ".join(parts)

    def history(self):
        return list(self.data.get("history", []))[-20:]

    def set_history(self, turns):
        self.data["history"] = list(turns)[-20:]
        self.save()
