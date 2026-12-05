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
from .hotkeys import pretty_hotkey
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
        self.current_utterance = ""
        self.speaking = False   # for the orb: voice is playing
        self._busy = threading.Lock()

    # --- Voice --------------------------------------------------------------
    @property
    def voice_possible(self) -> bool:
        return deps_ok() and model_ready(self.cfg)

    def start_listening(self) -> bool:
        if self.listener or not self.voice_possible:
            return False
        self.listener = Listener(self.cfg, self.on_heard, gate=self._gate,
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

    def _gate(self) -> bool:
        """Shortcut-only mode: audio is dropped unless the shortcut/orb click opened a window."""
        return self.cfg.get("listen_mode", "wake") == "wake" or time.time() < self.awake_until

    _STOP_WORDS = {"toxta", "toxtat", "jim", "bas", "boldi", "yetarli", "stop", "enough", "cancel", "bekor"}

    def _is_echo(self, words) -> bool:
        """Did the microphone just hear Zukko's own voice?"""
        said = set(self.current_utterance.split())
        if not words or not said:
            return False
        overlap = sum(1 for w in words if w in said)
        return overlap / float(len(words)) >= 0.6

    def stop_all(self) -> None:
        """Emergency stop: silence, cancel the running plan, stop listening for a command."""
        self.speaker.stop()
        self.brain.cancel()
        self.awake_until = 0
        self.emit("status", t("stopped"))

    def on_heard(self, text: str) -> None:
        words = normalize(text).split()
        awake = time.time() < self.awake_until
        if self.speaking:
            # Barge-in: while Zukko talks, only its name or a stop word interrupts it.
            if self._is_echo(words):
                return
            if any(w in self._STOP_WORDS for w in words):
                self.stop_all()
                return
            idx = self._find_wake(words)
            if idx < 0:
                return
            self.speaker.stop()
            command = " ".join(words[:idx] + words[idx + 1:])
            if command:
                self.handle(command)
            else:
                self.wake()
            return
        if self.cfg.get("listen_mode", "wake") == "hotkey":
            if awake:
                self.handle(text)
            return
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
        """Process a command (typed or spoken) in a worker thread. A new command interrupts speech."""
        self.speaker.stop()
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
        if reply.settings:
            self.emit("open_settings", "")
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
        barge_in = self.cfg.get("barge_in", True)
        if self.listener and not barge_in:
            self.listener.paused = True
        self.current_utterance = normalize(text or "")
        self.speaking = bool(text) and self.speaker.available and self.cfg.get("speak", True)
        try:
            self.speaker.speak(text)
        finally:
            self.speaking = False
            self.current_utterance = ""
            if self.listener and not barge_in:
                time.sleep(0.2)
                self.listener.paused = False

    def _notify_async(self, text: str) -> None:
        threading.Thread(target=self._notify, args=(text,), daemon=True).start()

    def _notify(self, text: str) -> None:
        """Something finished in the background (timer, AI task): show it and say it."""
        self.emit("bot", text)
        self._say(self._summary(text))

    @staticmethod
    def _summary(text: str) -> str:
        """Long answers: read only the beginning aloud; the full text is on screen."""
        import re
        if len(text) <= 260:
            return text
        parts = re.split(r"(?<=[.!?])\s+", text.replace("\n", " "))
        out = ""
        for p in parts:
            if len(out) + len(p) > 240:
                break
            out += p + " "
        return (out.strip() or text[:220]) + " " + t("ai_full_in_chat")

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
        if self.cfg.get("listen_mode", "wake") == "wake":
            return t("st_wake", name=self.cfg.get("name", "Zukko"))
        if self.cfg.get("listen_mode") == "hotkey":
            return t("st_hotkey", key=pretty_hotkey(self.cfg.get("hotkey_voice", "")))
        return t("st_listening")

    def shutdown(self) -> None:
        self.speaker.stop()
        if self.listener:
            self.listener.stop()
