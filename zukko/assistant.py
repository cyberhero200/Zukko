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
        self.brain.on_progress = lambda n, total, what: self.emit("status", t("agent_step", n=n, what=what))
        self.brain.on_file = lambda path: self.emit("file", path)
        self.brain.on_meeting = self.meeting_command
        self.meeting = None       # Meeting Copilot: an open meeting.Meeting while recording
        self.speaker = Speaker(cfg)
        self.listener = None
        self.awake_until = 0.0
        self.thinking = False   # for the orb: brain is working
        self.current_utterance = ""
        self.speaking = False   # for the orb: voice is playing
        self.last_utterance = ""  # what Zukko said last (to ignore its own echo)
        self.echo_until = 0.0     # a short window after speaking when the mic still hears the tail
        self._busy = threading.Lock()
        self.woke_at = 0.0        # when the keyword spotter last heard "Zukko"
        self.dictating = False    # next phrase is typed into the focused app

    # --- Voice --------------------------------------------------------------
    @property
    def voice_possible(self) -> bool:
        return deps_ok() and model_ready(self.cfg)

    def start_listening(self) -> bool:
        if self.listener or not self.voice_possible:
            return False
        self.listener = Listener(self.cfg, self.on_heard, gate=self._gate, pick=self.pick_alternative,
                                 on_partial=self._on_partial, on_wake=self.on_wake_word,
                                 choose=self.choose_language,
                                 incomplete=self._incomplete, on_rejected=lambda text, sim: self.emit("status", t("owner_ignored", p=int(sim * 100))),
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
        return self.cfg.get("listen_mode", "wake") == "wake" or time.time() < self.awake_until or self.meeting is not None

    _STOP_WORDS = {"toxta", "toxtat", "jim", "bas", "boldi", "yetarli", "stop", "enough", "cancel", "bekor"}

    def _in_echo_window(self) -> bool:
        return self.speaking or time.time() < self.echo_until

    def _is_echo(self, words) -> bool:
        """Did the microphone just hear Zukko's own voice? (fuzzy: speakers + mic garble words)"""
        said = (self.current_utterance + " " + self.last_utterance).split()
        if not words or not said:
            return False
        said_set = set(said)
        hits = 0
        for w in words:
            if w in said_set or (len(w) > 2 and difflib.get_close_matches(w, said, n=1, cutoff=0.75)):
                hits += 1
        return hits / float(len(words)) >= 0.5

    def _on_partial(self, text: str) -> None:
        """Live captions: never show Zukko's own voice as if the user said it."""
        if text and self._in_echo_window():
            words = normalize(text).split()
            if self._is_echo(words) or self._find_wake(words) < 0:
                return
        self.emit("partial", text)

    def pick_alternative(self, alts):
        """Vosk gives a few guesses; keep the one Zukko can act on."""
        from . import intents
        norm = [normalize(a).split() for a in alts]
        if self._in_echo_window():
            for a, w in zip(alts, norm):  # while talking only "stop" or the name matter
                if any(x in self._STOP_WORDS for x in w) or self._find_wake(w) >= 0:
                    return a
            return alts[0]
        awake = time.time() < self.awake_until
        if not awake and self.cfg.get("listen_mode", "wake") == "wake":
            for a, w in zip(alts, norm):
                if self._find_wake(w) >= 0:
                    return a
        for a in alts:
            if intents.parse(a).name not in ("unknown", "open_unknown", "empty"):
                return a
        return alts[0]

    def stop_all(self) -> None:
        """Emergency stop: silence, cancel the running plan, stop listening for a command."""
        self.speaker.stop()
        self.brain.cancel()
        self.awake_until = 0
        self.emit("status", t("stopped"))

    def on_heard(self, text: str) -> None:
        words = normalize(text).split()
        if self.meeting is not None:      # Meeting Copilot: everything goes to the transcript, "Zukko, …" is a command
            idx = self._find_wake(words)
            command = " ".join(words[:idx] + words[idx + 1:]) if idx >= 0 else ""
            if idx >= 0 and command:
                self.handle(command)
            elif idx < 0:
                self.meeting.add_text(text)
                self.emit("status", t("mt_live", time=self._meeting_clock(), text=text[-60:]))
            return
        awake = time.time() < self.awake_until
        if not self.speaking and time.time() < self.echo_until and self._is_echo(words):
            return  # the tail of Zukko's own sentence, heard after it finished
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
        if self.dictating and awake:
            self.dictating = False
            self.awake_until = 0
            self._dictated(text)
            return
        idx = self._find_wake(words)
        if idx >= 0 and not awake and not self.cfg.get("wake_word", True):
            return                      # wake word switched off: only the shortcut opens the mic
        if idx < 0 and not awake:
            return                      # not for Zukko
        command = " ".join(words[:idx] + words[idx + 1:]) if idx >= 0 else text
        if not command.strip():
            self.awake_until = time.time() + AWAKE_SECONDS
            if time.time() - self.woke_at > 3:   # the spotter missed it: answer in words instead of the chime
                self._answer(Reply(t("wake")), show_user=None)
            return
        self._dispatch_spoken(command)

    def choose_language(self, main: str, other: str, conf: float) -> str:
        """Bilingual hearing: keep the other language's text when it clearly fits better."""
        from . import intents
        if not other or conf < 0.8:
            return main

        def known(text):
            return intents.parse(text).name not in ("unknown", "empty")

        main_ok = known(main)
        if known(other) and not main_ok:
            return other
        if conf >= 0.93 and len(other.split()) >= 2 and not main_ok:
            return other
        return main

    # --- dictation: speak, and the words land in whatever app has the cursor -----------------
    def start_dictation(self) -> None:
        if not self.listener:
            self.emit("status", t("dictate_no_mic"))
            return
        self.dictating = True
        self.speaker.stop()
        self.awake_until = time.time() + 15
        if self.cfg.get("wake_chime", True):
            self.speaker.chime()
        self.emit("status", t("dictate_listening"))
        self.emit("wake", "")

    def _dictated(self, text: str) -> None:
        from . import power

        def work():
            spoken = self.better_text(text)
            clean = power.clean_dictation(spoken)
            ok = power.type_text(clean)
            self.emit("partial", "")
            self.emit("status", t("dictate_done") if ok else t("dictate_failed"))
            if not ok:
                self.emit("bot", clean)
        threading.Thread(target=work, daemon=True).start()

    def ask_about_region(self, png: bytes) -> None:
        """A circled part of the screen: the next sentence (spoken or typed) is the question."""
        self.brain.pending_image = png
        self.awake_until = time.time() + 15
        if self.cfg.get("wake_chime", True):
            self.speaker.chime()
        self.emit("status", t("region_ask"))
        self.emit("wake", "")

    def on_wake_word(self) -> None:
        """The keyword spotter heard "Zukko": open the mic for a command right now, like "Hey Siri"."""
        from .text import normalize as _n
        said = (self.current_utterance + " " + self.last_utterance).split()
        if self._in_echo_window() and any(w.startswith("zuk") or w == _n(self.cfg.get("name", "")) for w in said):
            return                      # Zukko said its own name
        self.woke_at = time.time()
        if self.speaking:
            self.speaker.stop()         # interrupt itself, then listen
        self.awake_until = time.time() + AWAKE_SECONDS
        if self.cfg.get("wake_chime", True):
            self.speaker.chime()
        self.emit("status", t("st_hearing"))
        self.emit("wake", "")

    def better_text(self, fallback: str) -> str:
        """Re-read the last phrase with the best recogniser available:
        ElevenLabs Scribe (if switched on) → offline Uzbek Whisper (if downloaded) → Vosk's text."""
        audio = self.listener.last_audio if self.listener else b""
        if len(audio) < 16000:
            return fallback
        lang = self.cfg.get("language", "uz")
        key = self.cfg.get("eleven_key")
        if self.cfg.get("stt_cloud") and key:
            from . import cloud_stt
            text = cloud_stt.transcribe(key, audio, lang)
            if text:
                return text
        if self.cfg.get("stt_engine", "auto") in ("auto", "whisper"):
            from . import whisper_stt
            if whisper_stt.ready():
                self.emit("status", t("st_understanding"))
                text = whisper_stt.transcribe(audio, lang, self._hotwords())
                if text:
                    return text
        return fallback

    def _hotwords(self):
        """Names Whisper should spell right: Zukko, the user, their most used apps."""
        words = [self.cfg.get("name", "Zukko"), "YouTube", "Telegram", "Google", "Spotify", "Instagram"]
        try:
            for fav in self.brain.memory.favourites(8):
                name = fav[0] if isinstance(fav, (list, tuple)) else str(fav)
                if name.startswith("app:"):
                    words.append(name[4:].title())
            if self.brain.memory.name:
                words.append(self.brain.memory.name)
        except Exception:
            pass
        return list(dict.fromkeys(w for w in words if w))[:14]

    def _incomplete(self, text: str) -> bool:
        """A short fragment that is not a command yet ("spotifyni", "ertaga soat", "zukko youtubeda"):
        the listener waits a moment for the rest instead of acting on half a sentence."""
        words = normalize(text).split()
        if self.meeting is not None or self.dictating or not words:
            return False
        idx = self._find_wake(words)
        rest = words[:idx] + words[idx + 1:] if idx >= 0 else words
        if not rest:
            return False                       # just "Zukko": that's the wake word, handled at once
        if idx < 0 and not (time.time() < self.awake_until):
            return False                       # not talking to Zukko anyway
        if len(rest) > 4 or self._understood(" ".join(rest)):
            return False
        return True

    def _understood(self, text: str) -> bool:
        """Does this text look like something Zukko can do? (used to choose between two hearings)"""
        if not text or not text.strip():
            return False
        from . import intents, planner, studio, telegram
        from . import meeting as _meeting
        try:
            if _meeting.parse(text) or planner.parse(text) or telegram.parse(text) or studio.parse(text):
                return True
            return intents.parse(text).name not in ("unknown", "empty")
        except Exception:
            return False

    def choose_hearing(self, vosk_text: str, accurate: str, confidence: float = 1.0) -> str:
        """Whisper is usually right, but not always: if its version makes no sense (or it was unsure)
        while the fast recogniser's version is a clear command, keep the fast one."""
        if not accurate:
            return vosk_text
        if not vosk_text:
            return accurate
        good_acc, good_vosk = self._understood(accurate), self._understood(vosk_text)
        if good_vosk and (not good_acc or confidence < 0.35):
            return vosk_text
        return accurate

    def _dispatch_spoken(self, command: str) -> None:
        """Re-read the phrase with the accurate recogniser, then handle it."""
        def work():
            better = self.better_text("")
            if better:
                words = normalize(better).split()
                idx = self._find_wake(words)
                if idx >= 0:
                    words = words[:idx] + words[idx + 1:]
                    better = " ".join(words)
                from . import whisper_stt
                better = self.choose_hearing(command, better, whisper_stt.last_confidence)
            self.handle(better or command)
        threading.Thread(target=work, daemon=True).start()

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

    # --- Meeting Copilot --------------------------------------------------------------
    def _meeting_clock(self):
        from .meeting import clock
        return clock(self.meeting.seconds) if self.meeting else "00:00"

    def meeting_command(self, action: str) -> Reply:
        from . import meeting
        if action == "start":
            if self.meeting is not None:
                return Reply(t("mt_already", time=self._meeting_clock()))
            if not self.listener:
                return Reply(t("mt_no_mic"))
            self.meeting = meeting.Meeting(record_audio=True)
            self.listener.accept_all = True
            self.listener.tap = self.meeting.add_audio
            self.emit("meeting", "on")
            return Reply(t("mt_started"))
        if action == "suggest":
            if self.meeting is None:
                return Reply(t("mt_none"))
            if not self.brain.ai.enabled:
                return Reply(t("studio_need_ai"), quiet=True)
            recent = self.meeting.transcript(last_seconds=240)
            if not recent.strip():
                return Reply(t("mt_nothing_yet"), quiet=True)
            try:
                text = self.brain.ai.complete(self.brain.ai.brain, [{"role": "user", "content": meeting.reply_prompt(
                    recent, self.cfg.get("language") == "en")}], "You are a discreet meeting assistant.", max_tokens=300,
                    timeout=40)
                return Reply(text.strip(), quiet=True)
            except Exception as e:
                return Reply(t("ai_failed", p=self.brain.ai.brain, e=str(e)[:80]), quiet=True)
        if action == "stop":
            m, self.meeting = self.meeting, None
            if m is None:
                return Reply(t("mt_none"))
            if self.listener:
                self.listener.tap = None
                self.listener.accept_all = False
            self.emit("meeting", "off")
            wav = m.stop()
            minutes = max(1, int(round(m.seconds / 60)))
            threading.Thread(target=self._write_up, args=(m, wav, minutes), daemon=True).start()
            return Reply(t("mt_stopping", m=minutes))
        return Reply(t("mt_none"))

    def _write_up(self, m, wav, minutes):
        from . import meeting, planner, studio
        en = self.cfg.get("language") == "en"
        try:
            text = meeting.refine(wav, self._hotwords()) or m.transcript()
            if not text.strip():
                self._notify(t("mt_empty"))
                return
            md = None
            if self.brain.ai.enabled:
                try:
                    md = self.brain.ai.complete(self.brain.ai.brain, [{"role": "user", "content": meeting.summary_prompt(
                        text, m.title, minutes, en)}], meeting.summary_system(en), max_tokens=2500, timeout=240)
                    md = (md or "").strip() + "\n\n## %s\n" % ("Transcript" if en else "To'liq matn") + \
                        "\n".join("- " + line for line in text.splitlines())
                except Exception:
                    md = None
            md = md or meeting.offline_notes(text, m.title, minutes, en)
            path, title = studio.save(md, t("mt_title"))
            tasks = meeting.action_items(md)
            for item in tasks:
                planner.add(item, "task")
            studio.open_path(path)
            self.brain.skills.last_files = [str(path)]
            self.emit("file", str(path))
            self._notify(t("mt_done", title=title, n=len(tasks)))
        except Exception as e:
            self._notify(t("error", e=e))
        finally:
            if wav and not self.cfg.get("meeting_keep_audio", False):
                try:
                    import os
                    os.remove(str(wav))
                except OSError:
                    pass

    def ask_remote(self, text: str) -> str:
        """A command from the phone link: run it like a typed one and return the answer text."""
        self.speaker.stop()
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
        return reply.text

    def _answer(self, reply: Reply, show_user=None) -> None:
        if reply.update:
            self.emit("check_update", "")
            return
        if reply.settings:
            self.emit("open_settings", "")
            return
        if reply.feedback:
            self.emit("feedback", "")
        if reply.point:
            self.emit("point", "%f|%f|%s" % reply.point)
        if reply.dictate:
            self.start_dictation()
        if reply.vision:
            self.emit("vision", reply.vision)
            if reply.vision == "on":
                return   # the window greets when the camera is ready
        if reply.silent:
            self.speaker.stop()
            return
        if reply.path:
            self.emit("file", reply.path)
        self.emit("bot", reply.text)
        if reply.quiet or self.meeting is not None:
            return                      # never talk over a meeting: the answer is on screen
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
            self.last_utterance = self.current_utterance
            self.echo_until = time.time() + 1.5
            self.speaking = False
            self.current_utterance = ""
            if self.listener:
                self.listener.flush()  # drop audio buffered while Zukko was talking
            if self.listener and not barge_in:
                time.sleep(0.2)
                self.listener.paused = False

    def _notify_async(self, text: str) -> None:
        threading.Thread(target=self._notify, args=(text,), daemon=True).start()

    def _notify(self, text: str) -> None:
        """Something finished in the background (timer, AI task): show it and say it."""
        self.emit("bot", text)
        if self.meeting is None:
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
