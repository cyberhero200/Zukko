"""Glue between ears, brain and mouth. Shared by the window and the console.

Events sent to the UI through ``emit(kind, text)``:
  "user"    - what the person said/typed
  "bot"     - Zukko's answer
  "partial" - words being heard right now
  "status"  - short status line
  "exit"    - close the app
"""

from __future__ import annotations

import difflib
import threading
import time

from .brain import Brain, Reply
from .i18n import t
from .listener import Listener, deps_ok, model_ready
from .speaker import Speaker
from .text import normalize

AWAKE_SECONDS = 8  # after the wake word / an answer, listen without it for a bit


class Assistant:
    def __init__(self, cfg: dict, emit):
        self.cfg = cfg
        self.emit = emit
        self.brain = Brain(cfg, notify=self._notify)
        self.speaker = Speaker(cfg)
        self.listener = None
        self.awake_until = 0.0
        self.thinking = False   # for the orb: brain is working
        self.speaking = False   # for the orb: voice is playing
        self._busy = threading.Lock()

    # --- Voice --------------------------------------------------------------
    @property
    def voice_possible(self) -> bool:
        return deps_ok() and model_ready(self.cfg)

    def start_listening(self) -> bool:
        if self.listener or not self.voice_possible:
            return False
        self.listener = Listener(self.cfg, self.on_heard,
                                 on_partial=lambda t: self.emit("partial", t),
                                 on_error=lambda e: self.emit("status", e))
        self.listener.start()
        return True

    def stop_listening(self) -> None:
        if self.listener:
            self.listener.stop()
            self.listener = None

    def wake(self) -> None:
        """Push-to-talk: the next phrase is a command, no wake word needed."""
        self.speaker.stop()
        self.awake_until = time.time() + AWAKE_SECONDS
        self.emit("status", t("st_hearing"))

    def _find_wake(self, words):
        wakes = [normalize(w) for w in self.cfg.get("wake_words", [])] + [normalize(self.cfg.get("name", "zukko"))]
        for i, w in enumerate(words):
            for wk in wakes:
                if w == wk or difflib.SequenceMatcher(None, w, wk).ratio() >= 0.75:
                    return i
        return -1

    def on_heard(self, text: str) -> None:
        words = normalize(text).split()
        awake = time.time() < self.awake_until or not self.cfg.get("wake_word_enabled", True)
        idx = self._find_wake(words)
        if idx >= 0:
            command = " ".join(words[:idx] + words[idx + 1:])
            if not command:
                self.awake_until = time.time() + AWAKE_SECONDS
                self._answer(Reply(t("wake")), show_user=None)
                return
            self.handle(command)
        elif awake:
            self.handle(text)

    # --- Core ---------------------------------------------------------------
    def handle(self, text: str) -> None:
        """Process a command (typed or spoken) in a worker thread."""
        threading.Thread(target=self._handle, args=(text,), daemon=True).start()

    def _handle(self, text: str) -> None:
        with self._busy:
            self.emit("user", text)
            self.thinking = True
            try:
                reply = self.brain.handle(text)
            except Exception as e:  # never crash on a command
                reply = Reply(t("error", e=e))
            finally:
                self.thinking = False
            self._answer(reply)

    def _answer(self, reply: Reply, show_user=None) -> None:
        if reply.update:
            self.emit("check_update", "")
            return
        if reply.silent:
            self.speaker.stop()
            return
        self.emit("bot", reply.text)
        self._say(reply.text)
        if reply.exit:
            self.emit("exit", "")
        elif reply.sleep:
            self.awake_until = 0
        else:
            self.awake_until = time.time() + AWAKE_SECONDS
        self.emit("status", self.idle_status())

    def _say(self, text: str) -> None:
        if self.listener:
            self.listener.paused = True
        self.speaking = bool(text) and self.speaker.available and self.cfg.get("speak", True)
        try:
            self.speaker.speak(text)
        finally:
            self.speaking = False
            if self.listener:
                time.sleep(0.2)
                self.listener.paused = False

    def _notify(self, text: str) -> None:
        self.emit("bot", text)
        self._say(text)

    def state(self) -> str:
        """idle | listening | thinking | speaking  (for the orb)."""
        if self.speaking:
            return "speaking"
        if self.thinking:
            return "thinking"
        if self.listener and time.time() < self.awake_until:
            return "listening"
        return "idle"

    @property
    def level(self) -> float:
        return self.listener.level if self.listener else 0.0

    def idle_status(self) -> str:
        if not self.listener:
            return t("st_type")
        if self.cfg.get("wake_word_enabled", True):
            return t("st_wake", name=self.cfg.get("name", "Zukko"))
        return t("st_listening")

    def shutdown(self) -> None:
        self.speaker.stop()
        if self.listener:
            self.listener.stop()
