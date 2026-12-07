"""Settings window: everything the user can make their own.

Tabs: General · Voice · Shortcuts · AI. Changes apply when "Save" is pressed.
"""

from __future__ import annotations

import platform
import threading
import tkinter as tk
import webbrowser

from . import config
from .typography import F, M
from .hotkeys import pretty_hotkey, from_tk_event
from .i18n import LANGS, set_lang, t
from .llm import PROVIDERS, migrate
from .widgets import C, FlatButton, RoundEntry

OS = platform.system()
KEY_LINKS = {
    "chatgpt": "https://platform.openai.com/api-keys",
    "claude": "https://console.anthropic.com/settings/keys",
    "gemini": "https://aistudio.google.com/apikey",
    "ollama": "https://ollama.com/download",
    "custom": "https://openrouter.ai/keys",
}
DEFAULT_KEYS = {"hotkey_voice": "<ctrl>+<alt>+z", "hotkey_type": "<ctrl>+<alt>+x"}
SPEEDS = {"slow": ("-15%", 125), "normal": ("+0%", 145), "fast": ("+15%", 170)}


class Settings:
    """Settings as a page inside the main window (a separate macOS window could stay blank)."""

    SECTIONS = ("general", "voice", "keys", "ai", "vision", "automation", "commands")

    def __init__(self, app):
        self.app = app
        self.cfg = app.cfg
        migrate(self.cfg)
        import copy
        self.draft = copy.deepcopy(self.cfg)
        self.was_hidden = not app.root.winfo_viewable()
        app.show_window()
        root = app.root
        w = self.win = tk.Frame(root, bg=C["bg"])
        w.place(x=0, y=0, relwidth=1, relheight=1)
        w.lift()
        self.font = F("body")
        self.small = F("small")
        self.tab = "general"
        self._recording = None
        self._query = ""

        # sidebar
        side = tk.Frame(w, bg=C["panel"], width=210)
        side.pack(side="left", fill="y")
        side.pack_propagate(False)
        tk.Label(side, text=t("set_title"), font=F("display", "bold"), fg=C["text"], bg=C["panel"]).pack(anchor="w", padx=20, pady=(22, 16))
        self.nav = tk.Frame(side, bg=C["panel"])
        self.nav.pack(fill="x", padx=12)
        tk.Label(side, text="Zukko %s" % __import__("zukko").VERSION, font=self.small, fg=C["muted"],
                 bg=C["panel"]).pack(side="bottom", anchor="w", padx=20, pady=16)

        # content: heading, scrollable body, bottom bar
        main = tk.Frame(w, bg=C["bg"])
        main.pack(side="left", fill="both", expand=True)
        bottom = tk.Frame(main, bg=C["bg"])
        bottom.pack(fill="x", side="bottom", padx=28, pady=16)
        FlatButton(bottom, t("set_save"), self.save).pack(side="right")
        FlatButton(bottom, t("set_cancel"), self.close, kind="ghost").pack(side="right", padx=8)
        self.heading = tk.Label(main, text="", font=F("title", "bold"), fg=C["text"], bg=C["bg"])
        self.heading.pack(anchor="w", padx=28, pady=(24, 4))
        holder = tk.Frame(main, bg=C["bg"])
        holder.pack(fill="both", expand=True, padx=(28, 8))
        self.canvas = tk.Canvas(holder, bg=C["bg"], highlightthickness=0, bd=0)
        sb = tk.Scrollbar(holder, command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)
        self.content = tk.Frame(self.canvas, bg=C["bg"])
        self._cw = self.canvas.create_window(0, 0, window=self.content, anchor="nw")
        self.content.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfigure(self._cw, width=e.width))
        self.body = self.content
        root.bind_all("<MouseWheel>", self._wheel, add="+")
        root.bind_all("<Button-4>", self._wheel, add="+")
        root.bind_all("<Button-5>", self._wheel, add="+")
        root.bind_all("<KeyPress>", self._key, add="+")
        root.bind("<Escape>", lambda e: self._recording is None and self.close())
        self.render()

    # --- frame plumbing ---------------------------------------------------------------
    def _wheel(self, e):
        try:
            if not self.win.winfo_exists():
                return
        except tk.TclError:
            return
        if getattr(e, "num", None) == 4:
            step = -1
        elif getattr(e, "num", None) == 5:
            step = 1
        else:
            d = e.delta
            step = -int(d / 120) if abs(d) >= 120 else (-1 if d > 0 else 1)
        self.canvas.yview_scroll(step, "units")

    def close(self):
        root = self.app.root
        for seq in ("<MouseWheel>", "<Button-4>", "<Button-5>", "<KeyPress>"):
            try:
                root.unbind_all(seq)
            except tk.TclError:
                pass
        try:
            root.unbind("<Escape>")
        except tk.TclError:
            pass
        self.win.destroy()
        if self.was_hidden and getattr(self.app, "orb", None):
            root.withdraw()

    # --- building blocks ------------------------------------------------------------
    def render(self):
        for c in self.nav.winfo_children():
            c.destroy()
        for c in self.content.winfo_children():
            c.destroy()
        for key in self.SECTIONS:
            kind = "primary" if key == self.tab else "ghost"
            b = FlatButton(self.nav, t("set_tab_" + key), lambda k=key: self._switch(k), kind=kind,
                           font=F("body", "bold"), padx=14, pady=8)
            b.pack(fill="x", pady=2, anchor="w")
        self.heading.configure(text=t("set_tab_" + self.tab))
        self.body = self.content
        getattr(self, "_tab_" + self.tab)()
        self.canvas.yview_moveto(0)

    def _switch(self, key):
        self._recording = None
        self.tab = key
        self.render()

    def _group(self, title=None):
        """A rounded-feel card that groups related settings."""
        if title:
            tk.Label(self.content, text=title, font=F("small", "bold"), fg=C["accent"], bg=C["bg"]).pack(anchor="w", pady=(18, 6))
        card = tk.Frame(self.content, bg=C["panel"], padx=18, pady=12)
        card.pack(fill="x", pady=(0, 4), padx=(0, 16))
        self.body = card
        return card

    def _label(self, text, hint=None):
        bg = self.body.cget("bg")
        tk.Label(self.body, text=text, font=F("body", "bold"), fg=C["text"], bg=bg).pack(anchor="w", pady=(8, 4))
        if hint:
            tk.Label(self.body, text=hint, font=self.small, fg=C["muted"], bg=bg, wraplength=520, justify="left").pack(anchor="w")

    def _choice(self, label, path, options, hint=None, on_change=None):
        """Segmented buttons. path = ("key",) or ("ai","brain"); options = [(value, text)]."""
        self._label(label)
        bg = self.body.cget("bg")
        row = tk.Frame(self.body, bg=bg)
        row.pack(anchor="w", pady=(0, 4))
        current = self._get(path)
        for value, text in options:
            kind = "primary" if value == current else "secondary"
            FlatButton(row, text, lambda v=value: self._set_and_render(path, v, on_change), kind=kind,
                       font=F("small", "bold"), padx=12, pady=5).pack(side="left", padx=(0, 6))
        if hint:
            tk.Label(self.body, text=hint, font=self.small, fg=C["muted"], bg=bg, wraplength=520, justify="left").pack(anchor="w", pady=(2, 4))

    def _toggle(self, label, key, hint=None):
        """A row: label on the left, switch on the right."""
        from .widgets import Toggle
        bg = self.body.cget("bg")
        row = tk.Frame(self.body, bg=bg)
        row.pack(fill="x", pady=6)
        texts = tk.Frame(row, bg=bg)
        texts.pack(side="left", fill="x", expand=True)
        tk.Label(texts, text=label, font=self.font, fg=C["text"], bg=bg, anchor="w").pack(anchor="w")
        if hint:
            tk.Label(texts, text=hint, font=self.small, fg=C["muted"], bg=bg, wraplength=440, justify="left").pack(anchor="w")
        try:
            sw = Toggle(row, bool(self.draft.get(key, True)), lambda v, k=key: self._put((k,), bool(v)))
            sw.pack(side="right")
        except Exception:
            self._choice(label, (key,), [(True, t("set_on")), (False, t("set_off"))])

    def _entry(self, parent, path, secret=False, width=34):
        """A rounded field. Returns the RoundEntry box (its .entry is the real Entry)."""
        var = tk.StringVar(value=str(self._get(path) or ""))
        box = RoundEntry(parent, width=width * 9, height=34, font=self.font, fill=C["bot"],
                         textvariable=var, show="•" if secret else "")
        var.trace_add("write", lambda *a: self._put(path, var.get().strip()))
        return box

    def _get(self, path):
        d = self.draft
        for p in path[:-1]:
            d = d.setdefault(p, {})
        return d.get(path[-1])

    def _put(self, path, value):
        d = self.draft
        for p in path[:-1]:
            d = d.setdefault(p, {})
        d[path[-1]] = value

    def _set_and_render(self, path, value, on_change=None):
        self._put(path, value)
        if on_change:
            on_change(value)
        y = self.canvas.yview()[0]
        self.render()
        self.canvas.update_idletasks()
        self.canvas.yview_moveto(y)

    # --- tabs ---------------------------------------------------------------------------
    def _tab_general(self):
        self._group(t("set_g_basic"))
        self._choice(t("set_language"), ("language",), list(LANGS.items()))
        self._label(t("set_city"))
        self._entry(self.body, ("city",), width=24).pack(anchor="w", pady=(0, 6))
        self._group(t("set_g_look"))
        self._choice(t("set_look"), ("ui_mode",), [("orb", t("set_look_orb")), ("window", t("set_look_window"))])
        self._choice(t("set_orb_pos"), ("orb_position",), [("top", t("set_top")), ("bottom", t("set_bottom"))])
        self._toggle(t("set_hud"), "hud")
        self._toggle(t("set_anim"), "animations")
        self._group(t("set_g_captions"))
        self._toggle(t("set_captions"), "captions")
        self._choice(t("set_caption_style"), ("caption_style",),
                     [("auto", t("set_cap_auto")), ("dark", t("set_cap_dark")), ("light", t("set_cap_light"))])
        self._group(t("set_g_app"))
        self._toggle(t("set_updates"), "auto_update")
        row = tk.Frame(self.body, bg=C["panel"])
        row.pack(fill="x", pady=(6, 4))
        status = tk.Label(row, text="Zukko %s" % __import__("zukko").VERSION, font=self.small, fg=C["muted"], bg=C["panel"])
        FlatButton(row, t("set_check_updates"), lambda: self._check_updates(status), kind="secondary",
                   font=F("small", "bold"), padx=12, pady=6).pack(side="left")
        status.pack(side="left", padx=10)

    def _check_updates(self, status):
        """Ask GitHub right now; a newer version opens the update window (download + one click)."""
        from . import updater
        from zukko import VERSION
        status.configure(text=t("up_checking"), fg=C["accent"])

        def work():
            up = None
            try:
                up = updater.check()
            except Exception:
                up = None

            def done():
                try:
                    if not status.winfo_exists():
                        return
                except tk.TclError:
                    return
                if up:
                    status.configure(text=t("up_found", v=up.version), fg=C["gold"])
                    self.app._pending_update = up
                    self.close()
                    self.app._show_update(up)
                else:
                    status.configure(text=t("up_latest", v=VERSION), fg=C["accent"])
            try:
                self.win.after(0, done)
            except (tk.TclError, RuntimeError):
                pass
        threading.Thread(target=work, daemon=True).start()

    def _tab_voice(self):
        name = self.draft.get("name", "Zukko")
        self._group(t("set_g_listen"))
        self._choice(t("set_listen"), ("listen_mode",),
                     [("wake", t("set_listen_wake").replace("Zukko", name)), ("hotkey", t("set_listen_hotkey"))],
                     hint=t("set_listen_hint"))
        self._toggle(t("set_wake_word").replace("Zukko", name), "wake_word", hint=t("set_wake_word_hint"))
        self._toggle(t("set_chime"), "wake_chime")
        self._group(t("set_g_understand"))
        self._whisper_row()
        self._toggle(t("set_bilingual"), "bilingual", hint=t("set_bilingual_hint"))
        if self.draft.get("stt_cloud") is None:
            self.draft["stt_cloud"] = False
        self._toggle(t("set_stt_cloud"), "stt_cloud", hint=t("set_stt_cloud_hint"))
        self._owner_card()
        self._group(t("set_g_speak"))
        self._toggle(t("set_speak"), "speak")
        self._choice(t("set_engine"), ("voice_engine",), [("auto", t("set_engine_auto")), ("own", t("set_engine_own")),
                                                         ("espeak", t("set_engine_espeak"))])
        self._choice(t("set_gender"), ("voice_gender",), [("male", t("set_male")), ("female", t("set_female"))])
        speed = next((k for k, v in SPEEDS.items() if v[1] == self.draft.get("voice_speed", 145)), "normal")
        self._label(t("set_speed"))
        row = tk.Frame(self.body, bg=self.body.cget("bg"))
        row.pack(anchor="w")
        for key in ("slow", "normal", "fast"):
            FlatButton(row, t("set_" + key), lambda k=key: self._set_speed(k), kind="primary" if key == speed else "secondary",
                       font=F("small", "bold"), padx=12, pady=5).pack(side="left", padx=(0, 6))
        FlatButton(self.body, t("set_test_voice"), self._test_voice, kind="secondary",
                   font=F("small", "bold")).pack(anchor="w", pady=(14, 4))
        self._own_voice_card()

    def _whisper_row(self):
        """Accurate offline Uzbek recognition (Whisper, ~210 MB once)."""
        from . import whisper_stt
        card = self.body
        self._choice(t("set_stt_engine"), ("stt_engine",),
                     [("auto", t("set_stt_auto")), ("vosk", t("set_stt_fast"))], hint=t("set_stt_hint"))
        row = tk.Frame(card, bg=C["panel"])
        row.pack(fill="x", pady=(4, 6))
        if whisper_stt.ready():
            tk.Label(row, text="✓ " + t("stt_ready"), font=self.small, fg=C["accent"], bg=C["panel"]).pack(side="left")
            return
        if not whisper_stt.deps_ok():
            tk.Label(row, text=t("stt_not_in_build"), font=self.small, fg=C["muted"], bg=C["panel"], wraplength=480,
                     justify="left").pack(side="left")
            return
        status = tk.Label(row, text="", font=self.small, fg=C["accent"], bg=C["panel"])
        FlatButton(row, t("stt_download"), lambda: self._get_whisper(status), kind="primary",
                   font=F("small", "bold"), padx=12, pady=6).pack(side="left")
        status.pack(side="left", padx=10)

    def _get_whisper(self, status):
        from . import whisper_stt

        def say(text):
            try:
                self.win.after(0, lambda: status.winfo_exists() and status.configure(text=text))
            except (tk.TclError, RuntimeError):
                pass

        def work():
            try:
                whisper_stt.download(lambda p: say(t("stt_downloading", p=p)))
                say("✓ " + t("stt_ready"))
            except Exception as e:
                say(t("own_failed", e=str(e)[:90]))
        threading.Thread(target=work, daemon=True).start()

    def _owner_card(self):
        """Only the owner's voice: enroll 5 short phrases, then others/TV/noise are ignored."""
        from .i18n import lang
        card = self._group(t("set_g_owner"))
        if self.draft.get("owner_only") is None:
            self.draft["owner_only"] = False
        self._toggle(t("set_owner_only"), "owner_only", hint=t("set_owner_hint"))
        self._choice(t("set_owner_level"), ("owner_level",),
                     [("soft", t("set_owner_soft")), ("normal", t("set_owner_normal")), ("strict", t("set_owner_strict"))])
        phrase = tk.Label(card, text="", font=F("body", "bold"), fg=C["text"], bg=C["bot"], padx=12, pady=10,
                          wraplength=500, justify="left", anchor="w")
        row = tk.Frame(card, bg=C["panel"])
        row.pack(fill="x", pady=(10, 2))
        status = tk.Label(row, text=("✓ " + t("owner_enrolled")) if self.draft.get("owner_voice") else "",
                          font=self.small, fg=C["accent"], bg=C["panel"], wraplength=320, justify="left")
        FlatButton(row, t("owner_enroll"), lambda: self._enroll_owner(status, phrase), kind="primary",
                   font=F("small", "bold"), padx=12, pady=6).pack(side="left")
        status.pack(side="left", padx=10)

    def _enroll_owner(self, status, phrase_label):
        from . import speaker_id
        from .i18n import lang
        phrases = speaker_id.PHRASES_UZ if lang() == "uz" else speaker_id.PHRASES_EN

        def ui(fn):
            try:
                self.win.after(0, fn)
            except (tk.TclError, RuntimeError):
                pass

        def say(text, color=None):
            ui(lambda: status.winfo_exists() and status.configure(text=text, fg=color or C["accent"]))

        def show_phrase(text):
            def apply():
                if phrase_label.winfo_exists():
                    phrase_label.configure(text=text)
                    if text:
                        phrase_label.pack(fill="x", pady=(8, 0), before=status.master)
                    else:
                        phrase_label.pack_forget()
            ui(apply)

        def work():
            listener = getattr(self.app.assistant, "listener", None)
            try:
                if not speaker_id.ready():
                    speaker_id.download(lambda p: say(t("owner_dl", p=p)))
                if listener:
                    listener.paused = True
                vectors = []
                for i, text in enumerate(phrases):
                    show_phrase("%d/%d   “%s”" % (i + 1, len(phrases), text))
                    pcm = speaker_id.record_pcm(4.0, lambda left: say(t("owner_rec", s=int(left) + 1)))
                    vectors.append(speaker_id.vector(pcm, self.draft))
                voice = speaker_id.average(vectors)
                if not voice:
                    raise RuntimeError(t("owner_no_voice"))
            except Exception as e:
                show_phrase("")
                say(t("own_failed", e=str(e)[:100]), C["gold"])
                return
            finally:
                if listener:
                    listener.paused = False
            show_phrase("")

            def done():
                self._put(("owner_voice",), voice)
                self._put(("owner_only",), True)
                self.render()
            ui(done)
        threading.Thread(target=work, daemon=True).start()

    def _own_voice_card(self):
        """Speak in the user's own voice (ElevenLabs cloning), set up from here."""
        from .i18n import lang
        from .voice_clone import SCRIPT_EN, SCRIPT_UZ
        card = self._group(t("set_g_own"))
        bg = C["panel"]
        tk.Label(card, text=t("own_desc"), font=self.small, fg=C["muted"], bg=bg, wraplength=520,
                 justify="left").pack(anchor="w", pady=(2, 8))
        grid = tk.Frame(card, bg=bg)
        grid.pack(fill="x")
        for i, (label, field, secret) in enumerate(((t("set_key"), "eleven_key", True), (t("own_voice_id"), "eleven_voice_id", False))):
            tk.Label(grid, text=label, font=self.small, fg=C["muted"], bg=bg, width=12, anchor="w").grid(row=i, column=0, sticky="w", pady=2)
            self._entry(grid, (field,), secret=secret, width=30).grid(row=i, column=1, sticky="w", pady=2)
        FlatButton(grid, t("set_get_key") + " ↗", lambda: webbrowser.open("https://elevenlabs.io/app/settings/api-keys"),
                   kind="ghost", font=F("small", "bold"), padx=4, pady=0).grid(row=0, column=2, padx=6)
        tk.Label(card, text=t("own_read_this"), font=F("small", "bold"), fg=C["gold"], bg=bg).pack(anchor="w", pady=(12, 4))
        tk.Label(card, text=SCRIPT_UZ if lang() == "uz" else SCRIPT_EN, font=self.font, fg=C["text"], bg=C["bot"],
                 wraplength=500, justify="left", anchor="w", padx=12, pady=10).pack(fill="x")
        row = tk.Frame(card, bg=bg)
        row.pack(fill="x", pady=(10, 2))
        status = tk.Label(row, text=("✓ " + t("own_ready")) if self.draft.get("eleven_voice_id") else "",
                          font=self.small, fg=C["accent"], bg=bg, wraplength=320, justify="left")
        FlatButton(row, t("own_record"), lambda: self._record_voice(status), kind="primary",
                   font=F("small", "bold"), padx=12, pady=6).pack(side="left")
        status.pack(side="left", padx=10)

    def _record_voice(self, status):
        from . import voice_clone

        def say(text, color=None):
            def apply():
                try:
                    if status.winfo_exists():
                        status.configure(text=text, fg=color or C["accent"])
                except tk.TclError:
                    pass
            try:
                self.win.after(0, apply)
            except (tk.TclError, RuntimeError):
                pass

        key = (self.draft.get("eleven_key") or "").strip()
        if not key:
            say(t("own_need_key"), C["gold"])
            return

        def work():
            listener = getattr(self.app.assistant, "listener", None)
            if listener:
                listener.paused = True
            try:
                wav = voice_clone.record(60, lambda left, lvl: say(t("own_recording", s=left) + "  " + "▮" * int(lvl * 10)))
            except Exception as e:
                say(t("own_failed", e=str(e)[:90]), C["gold"])
                return
            finally:
                if listener:
                    listener.paused = False
            say(t("own_uploading"))
            try:
                name = "Zukko - %s" % (self.app.assistant.brain.memory.name or "me")
                vid = voice_clone.clone(key, name, wav)
            except Exception as e:
                say(t("own_failed", e=str(e)[:120]), C["gold"])
                return

            def done():
                self._put(("eleven_voice_id",), vid)
                self._put(("voice_engine",), "own")
                self.render()
            self.win.after(0, done)
        threading.Thread(target=work, daemon=True).start()

    def _set_speed(self, key):
        rate, wpm = SPEEDS[key]
        self.draft["neural_rate"], self.draft["voice_speed"] = rate, wpm
        self.render()

    def _test_voice(self):
        from .speaker import Speaker
        sp = Speaker(self.draft)
        threading.Thread(target=lambda: sp.speak(t("ob_voice_line")), daemon=True).start()

    def _tab_keys(self):
        self._group()
        self._toggle(t("set_hotkeys"), "hotkeys_enabled")
        for key, label in (("hotkey_voice", t("set_hk_voice")), ("hotkey_type", t("set_hk_type")),
                           ("hotkey_dictate", t("set_hk_dictate")), ("hotkey_screen", t("set_hk_screen"))):
            self._label(label)
            text = t("set_hk_record") if self._recording == key else pretty_hotkey(self.draft.get(key, "")) or "—"
            FlatButton(self.body, "  %s  " % text, lambda k=key: self._record(k),
                       kind="primary" if self._recording == key else "secondary", font=F("body", "bold")).pack(anchor="w")
        tk.Label(self.body, text=t("set_hk_hint"), font=self.small, fg=C["muted"], bg=self.body.cget("bg")).pack(anchor="w", pady=(14, 0))
        if OS == "Darwin":
            from .hotkeys import mac_request_access, mac_trusted
            if mac_trusted():
                tk.Label(self.body, text="✓ " + t("set_hk_ok_mac"), font=self.small, fg=C["accent"], bg=self.body.cget("bg")).pack(anchor="w", pady=(6, 0))
            else:
                tk.Label(self.body, text=t("set_hk_hint_mac"), font=self.small, fg=C["gold"], bg=self.body.cget("bg"), wraplength=500,
                         justify="left").pack(anchor="w", pady=(6, 4))
                FlatButton(self.body, t("set_hk_grant"), mac_request_access, kind="secondary",
                           font=F("small", "bold")).pack(anchor="w")
        FlatButton(self.body, t("set_hk_reset"), self._reset_keys, kind="ghost", font=F("small", "bold")).pack(anchor="w", pady=(12, 0))

    def _record(self, key):
        self._recording = key
        self._held = set()
        self.render()
        self.win.focus_set()

    def _key(self, event):
        if not self._recording:
            return
        if event.keysym == "Escape":
            self._recording = None
            self.render()
            return
        spec = from_tk_event(event, self._held)
        if spec:
            self.draft[self._recording] = spec
            self._recording = None
            self.render()

    def _reset_keys(self):
        self.draft.update(DEFAULT_KEYS)
        self.render()

    def _tab_ai(self):
        names = [("none", t("set_none"))] + [(k, PROVIDERS[k][0] if k != "custom" else t("set_other")) for k in PROVIDERS]
        self._group()
        self._choice(t("set_brain"), ("ai", "brain"), names, hint=t("set_ai_hint"))
        self.body = self.content
        self._local_ai_card()
        tk.Label(self.content, text=t("set_g_providers"), font=F("small", "bold"), fg=C["accent"], bg=C["bg"]).pack(anchor="w", pady=(18, 6))
        frame = self.content
        for name, (title, kind, _, _) in PROVIDERS.items():
            box = tk.Frame(frame, bg=C["panel"], padx=16, pady=12)
            box.pack(fill="x", pady=5, padx=(0, 16))
            head = tk.Frame(box, bg=C["panel"])
            head.pack(fill="x")
            tk.Label(head, text=title if name != "custom" else t("set_other") + " (OpenRouter, Groq, DeepSeek...)",
                     font=F("body", "bold"), fg=C["text"], bg=C["panel"]).pack(side="left")
            FlatButton(head, t("set_get_key") + " ↗", lambda u=KEY_LINKS[name]: webbrowser.open(u), kind="ghost",
                       font=F("small", "bold"), padx=4, pady=0).pack(side="right")
            grid = tk.Frame(box, bg=C["panel"])
            grid.pack(fill="x", pady=(6, 0))
            rows = []
            if kind != "ollama":
                rows.append((t("set_key"), "api_key", True))
            rows.append((t("set_model"), "model", False))
            if kind == "ollama" or name == "custom":
                rows.append((t("set_url"), "url", False))
            for i, (label, field, secret) in enumerate(rows):
                tk.Label(grid, text=label, font=self.small, fg=C["muted"], bg=C["panel"], width=10, anchor="w").grid(row=i, column=0, sticky="w", pady=2)
                e = self._entry(grid, ("ai", "providers", name, field), secret=secret, width=30)
                e.grid(row=i, column=1, sticky="w", pady=2)
                if secret:
                    FlatButton(grid, t("set_show"), lambda en=e.entry: en.configure(show="" if en.cget("show") else "•"),
                               kind="ghost", font=F("small"), padx=6, pady=0).grid(row=i, column=2)

    def _local_ai_card(self):
        """One click: find Ollama, start it, download a small model, switch Zukko to it."""
        tk.Label(self.content, text=t("set_g_local"), font=F("small", "bold"), fg=C["accent"], bg=C["bg"]).pack(anchor="w", pady=(18, 6))
        box = tk.Frame(self.content, bg=C["panel"], padx=16, pady=12)
        box.pack(fill="x", padx=(0, 16))
        tk.Label(box, text=t("ollama_title"), font=F("body", "bold"), fg=C["text"], bg=C["panel"]).pack(anchor="w")
        tk.Label(box, text=t("ollama_desc"), font=self.small, fg=C["muted"], bg=C["panel"], wraplength=480,
                 justify="left").pack(anchor="w", pady=(2, 8))
        row = tk.Frame(box, bg=C["panel"])
        row.pack(fill="x")
        status = tk.Label(row, text="", font=self.small, fg=C["accent"], bg=C["panel"], wraplength=300, justify="left")
        btn = FlatButton(row, t("ollama_setup"), lambda: self._setup_local_ai(status), kind="primary",
                         font=F("small", "bold"), padx=12, pady=5)
        btn.pack(side="left")
        status.pack(side="left", padx=10)
        if self.draft.get("ai", {}).get("brain") == "ollama":
            status.configure(text="✓ " + str(self._get(("ai", "providers", "ollama", "model")) or "Ollama"))

    def _setup_local_ai(self, status):
        from . import local_ai

        def say(key, **kw):
            try:
                self.win.after(0, lambda: status.winfo_exists() and status.configure(text=t(key, **kw)))
            except (tk.TclError, RuntimeError):
                pass

        def work():
            try:
                model = local_ai.setup(say)
            except LookupError:
                webbrowser.open(local_ai.DOWNLOAD)
                say("ollama_missing")
                return
            except Exception as e:
                say("ollama_failed", e=str(e)[:80])
                return

            def done():
                self._put(("ai", "brain"), "ollama")
                self._put(("ai", "providers", "ollama", "model"), model)
                self._put(("ai", "providers", "ollama", "url"), local_ai.URL)
                self.render()  # the card now shows "✓ <model>"; Save keeps it
            try:
                self.win.after(0, done)
            except (tk.TclError, RuntimeError):
                pass

        threading.Thread(target=work, daemon=True).start()

    def _tab_vision(self):
        self._group()
        tk.Label(self.body, text=t("set_vis_desc"), font=self.small, fg=C["muted"], bg=C["panel"], wraplength=520,
                 justify="left").pack(anchor="w", pady=(4, 8))
        on = getattr(self.app, "vision", None) is not None
        FlatButton(self.body, t("set_vis_stop") if on else t("set_vis_start"),
                   lambda: (self.app.toggle_vision(not on), self.render()), kind="primary",
                   font=F("small", "bold"), padx=14, pady=6).pack(anchor="w", pady=(0, 8))
        self._toggle(t("set_air_mouse"), "air_mouse", hint=t("set_air_mouse_hint"))
        self._choice(t("set_air_speed"), ("air_mouse_speed",),
                     [(0.75, t("set_slow")), (1.0, t("set_normal")), (1.4, t("set_fast"))])
        self._group(t("set_g_gestures"))
        for sym, key in (("✌", "vis_g_v"), ("✋", "vis_g_palm"), ("+", "vis_g_up"), ("-", "vis_g_down"),
                         ("☝", "vis_g_point"), ("●", "vis_g_pinch"), ("◎", "vis_g_drag"), ("◐", "vis_g_right"),
                         ("≡", "vis_g_three"), ("⇆", "vis_g_swipe"), ("✊", "vis_g_fist")):
            row = tk.Frame(self.body, bg=C["panel"])
            row.pack(fill="x", pady=3)
            tk.Label(row, text=sym, font=F("title", "bold"), fg=C["gold"], bg=C["panel"], width=3).pack(side="left")
            tk.Label(row, text=t(key), font=self.font, fg=C["text"], bg=C["panel"]).pack(side="left")

    def _tab_automation(self):
        """Voice shortcuts, routines and learned tasks — see and remove them."""
        from . import routines
        from .brain import _routine_label
        tk.Label(self.content, text=t("set_auto_hint"), font=self.small, fg=C["muted"], bg=C["bg"], wraplength=520,
                 justify="left").pack(anchor="w", pady=(4, 0))

        def rows(title, items, remove, empty):
            card = self._group(title)
            if not items:
                tk.Label(card, text=empty, font=self.small, fg=C["muted"], bg=C["panel"], wraplength=500,
                         justify="left").pack(anchor="w", pady=4)
                return
            for key, label in items:
                row = tk.Frame(card, bg=C["panel"])
                row.pack(fill="x", pady=3)
                FlatButton(row, "×", lambda k=key: (remove(k), self.render()), kind="ghost",
                           font=F("body", "bold"), padx=8, pady=0).pack(side="right")
                tk.Label(row, text=label, font=self.font, fg=C["text"], bg=C["panel"], anchor="w", wraplength=460,
                         justify="left").pack(side="left", fill="x", expand=True)

        sc = self.draft.setdefault("shortcuts", {})
        rows(t("set_g_shortcuts"), [(k, "“%s” → %s" % (k, v)) for k, v in sc.items()],
             lambda k: sc.pop(k, None), t("set_shortcuts_empty"))
        rs = self.draft.setdefault("routines", [])
        rows(t("set_g_routines"), [(r["id"], _routine_label(r)) for r in rs],
             lambda rid: self.draft.__setitem__("routines", [r for r in rs if r["id"] != rid]), t("set_routines_empty"))
        learned = routines.load_learned()
        rows(t("set_g_learned"), [(k, "“%s” — %d×" % (v.get("said", k), v.get("n", 1))) for k, v in learned.items()],
             lambda k: (learned.pop(k, None), routines.save_learned(learned)), t("set_learned_empty"))

    def _tab_commands(self):
        from .commands_catalog import CATALOG, CATEGORIES
        from .i18n import lang
        uz = lang() == "uz"
        top = tk.Frame(self.content, bg=C["bg"])
        top.pack(fill="x", padx=(0, 16), pady=(4, 0))
        tk.Label(top, text=t("set_cmd_hint"), font=self.small, fg=C["muted"], bg=C["bg"], wraplength=520,
                 justify="left").pack(anchor="w", pady=(0, 8))
        var = tk.StringVar(value=self._query)
        search = RoundEntry(top, width=320, height=36, font=self.font, fill=C["panel"], textvariable=var,
                            placeholder=t("set_cmd_search"))
        search.pack(anchor="w")
        listing = tk.Frame(self.content, bg=C["bg"])
        listing.pack(fill="x")

        def fill(*_):
            self._query = var.get().strip().lower()
            for c in listing.winfo_children():
                c.destroy()
            q = self._query
            for cat, (cuz, cen) in CATEGORIES.items():
                rows = [r for r in CATALOG if r[0] == cat and (not q or q in (r[1] + r[2] + r[3] + r[4]).lower())]
                if not rows:
                    continue
                tk.Label(listing, text=cuz if uz else cen, font=F("small", "bold"), fg=C["accent"],
                         bg=C["bg"]).pack(anchor="w", pady=(16, 6))
                card = tk.Frame(listing, bg=C["panel"], padx=14, pady=8)
                card.pack(fill="x", padx=(0, 16))
                for _cat, puz, pen, duz, den, safe in rows:
                    phrase = puz if uz else pen
                    row = tk.Frame(card, bg=C["panel"])
                    row.pack(fill="x", pady=4)
                    FlatButton(row, "▶", lambda p=phrase: self._try(p), kind="secondary",
                               font=F("small", "bold"), padx=8, pady=2).pack(side="right")
                    tk.Label(row, text="“%s”" % phrase, font=F("body", "bold"), fg=C["text"], bg=C["panel"],
                             anchor="w").pack(anchor="w")
                    tk.Label(row, text=duz if uz else den, font=self.small, fg=C["muted"], bg=C["panel"],
                             anchor="w").pack(anchor="w")
        var.trace_add("write", fill)
        fill()

    def _try(self, phrase):
        """Run an example command: close settings and send it like a typed message."""
        self.close()
        self.app.assistant.handle(phrase)

    # --- save ---------------------------------------------------------------------------
    def save(self):
        old = dict(self.cfg)
        self.cfg.clear()
        self.cfg.update(self.draft)
        config.save(self.cfg)
        if self.cfg.get("language") != old.get("language"):
            set_lang(self.cfg.get("language", "uz"))
        self.close()
        self.app.apply_settings(old)
