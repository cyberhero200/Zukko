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


# macOS system colours for the icon tiles
BLUE, PURPLE, ORANGE, GREEN, RED = "#0A84FF", "#BF5AF2", "#FF9F0A", "#30D158", "#FF453A"
PINK, TEAL, INDIGO, GRAY, YELLOW = "#FF375F", "#40C8E0", "#5E5CE6", "#8E8E93", "#E5B800"

NAV = {   # section → (glyph, colour)
    "general": ("⚙", GRAY), "voice": ("♪", PINK), "keys": ("⌘", INDIGO), "ai": ("✦", PURPLE),
    "vision": ("◉", TEAL), "automation": ("⟳", ORANGE), "commands": ("≡", GREEN),
}
ICONS = {  # setting key → (glyph, colour)
    "language": ("A", BLUE), "city": ("⌂", ORANGE), "ui_mode": ("◐", INDIGO), "orb_position": ("↕", TEAL),
    "hud": ("◎", TEAL), "animations": ("✦", PURPLE), "captions": ("T", BLUE), "caption_style": ("◑", GRAY),
    "notch": ("▬", INDIGO), "plan_reminder_at": ("⏰", ORANGE), "calendar_app": ("▦", RED), "phone_link": ("✆", GREEN),
    "auto_update": ("⟳", PURPLE), "listen_mode": ("◉", PINK), "wake_word": ("Z", TEAL), "wake_chime": ("♪", ORANGE),
    "speak": ("♫", PINK), "voice_engine": ("∿", INDIGO), "voice_gender": ("☺", ORANGE), "stt_engine": ("≋", BLUE),
    "bilingual": ("EN", GREEN), "stt_cloud": ("☁", TEAL), "owner_only": ("✓", GREEN), "owner_level": ("≡", GRAY),
    "hotkeys_enabled": ("⌘", INDIGO), "air_mouse": ("☝", TEAL), "air_mouse_speed": ("»", BLUE),
    "brain": ("✦", PURPLE), "voice_speed": ("»", BLUE),
}


class NavItem(tk.Canvas):
    """A sidebar row: coloured icon + label, rounded highlight when selected."""

    def __init__(self, parent, text, glyph, color, selected, command):
        super().__init__(parent, width=190, height=40, bg=parent.cget("bg"), highlightthickness=0, bd=0, cursor="hand2")
        from .widgets import round_rect
        if selected:
            round_rect(self, 2, 2, 188, 38, 9, fill=C["sel"])
        round_rect(self, 12, 9, 34, 31, 6, fill=color)
        self.create_text(23, 20, text=glyph, fill="#FFFFFF", font=("Helvetica", 11, "bold"))
        self.create_text(46, 20, text=text, anchor="w", fill=C["text"], font=F("body", "bold" if selected else "normal"))
        self.bind("<Button-1>", lambda e: command())


class Settings:
    """Settings as a page inside the main window (a separate macOS window could stay blank).
    Look: macOS System Settings — sidebar with icons, big section titles, rounded cards with
    icon rows (title + grey description + control on the right)."""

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
        glass = getattr(app, "glass", False)
        self.side_bg = "systemTransparent" if glass else C["side"]
        w = self.win = tk.Frame(root, bg="systemTransparent" if glass else C["bg"])
        w.place(x=0, y=0, relwidth=1, relheight=1)
        w.lift()
        self.font = F("body")
        self.small = F("small")
        self.tab = "general"
        self._recording = None
        self._query = ""
        self._rows = 0

        # sidebar
        side = tk.Frame(w, bg=self.side_bg, width=214)
        side.pack(side="left", fill="y")
        side.pack_propagate(False)
        tk.Label(side, text=t("set_title"), font=F("title", "bold"), fg=C["text"], bg=self.side_bg).pack(anchor="w", padx=20, pady=(24, 14))
        self.nav = tk.Frame(side, bg=self.side_bg)
        self.nav.pack(fill="x", padx=12)
        tk.Label(side, text="Zukko %s" % __import__("zukko").VERSION, font=self.small, fg=C["muted"],
                 bg=self.side_bg).pack(side="bottom", anchor="w", padx=20, pady=16)
        tk.Frame(w, bg=C["line"], width=1).pack(side="left", fill="y")

        # content: scrollable body, bottom bar
        main = tk.Frame(w, bg=C["bg"])
        main.pack(side="left", fill="both", expand=True)
        bottom = tk.Frame(main, bg=C["bg"])
        bottom.pack(fill="x", side="bottom", padx=32, pady=14)
        FlatButton(bottom, t("set_save"), self.save, font=F("body", "bold"), padx=18, pady=7).pack(side="right")
        FlatButton(bottom, t("set_cancel"), self.close, kind="secondary", font=F("body"), padx=16, pady=7).pack(side="right", padx=8)
        tk.Frame(main, bg=C["line"], height=1).pack(fill="x", side="bottom")
        holder = tk.Frame(main, bg=C["bg"])
        holder.pack(fill="both", expand=True, padx=(32, 6))
        self.canvas = tk.Canvas(holder, bg=C["bg"], highlightthickness=0, bd=0)
        sb = tk.Scrollbar(holder, command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)
        self.content = tk.Frame(self.canvas, bg=C["bg"])
        self._cw = self.canvas.create_window(0, 0, window=self.content, anchor="nw")
        self.content.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfigure(self._cw, width=e.width - 18))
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
            glyph, color = NAV[key]
            NavItem(self.nav, t("set_tab_" + key), glyph, color, key == self.tab,
                    lambda k=key: self._switch(k)).pack(anchor="w", pady=1)
        self.body = self.content
        self._first_header = True
        getattr(self, "_tab_" + self.tab)()
        tk.Frame(self.content, bg=C["bg"], height=24).pack()
        self.canvas.yview_moveto(0)

    def _switch(self, key):
        self._recording = None
        self.tab = key
        self.render()

    def _header(self, title):
        top = 22 if getattr(self, "_first_header", False) else 30
        self._first_header = False
        tk.Label(self.content, text=title, font=F("display", "bold"), fg=C["text"], bg=C["bg"]).pack(anchor="w", pady=(top, 10))

    def _group(self, title=None):
        """A big section title + a rounded card; rows added after this go into the card."""
        from .widgets import RoundCard
        if title:
            self._header(title)
        elif getattr(self, "_first_header", False):
            self._header(t("set_tab_" + self.tab))
        card = RoundCard(self.content, fill=C["panel"], radius=14)
        card.pack(fill="x", pady=(0, 6))
        inner = tk.Frame(card.inner, bg=C["panel"], padx=16, pady=4)
        inner.pack(fill="x")
        self.body = inner
        self._rows = 0
        return inner

    def _row(self, title, desc=None, icon=None):
        """One settings row. Returns (text column, right side) to put controls into."""
        bg = self.body.cget("bg")
        if self._rows:
            tk.Frame(self.body, bg=C["line"], height=1).pack(fill="x", padx=(50 if icon else 0, 0))
        self._rows += 1
        row = tk.Frame(self.body, bg=bg)
        row.pack(fill="x", pady=11)
        if icon:
            from .widgets import icon_tile
            icon_tile(row, icon[0], icon[1], 34).pack(side="left", anchor="n", padx=(0, 16))
        right = tk.Frame(row, bg=bg)
        right.pack(side="right", anchor="center", padx=(12, 0))
        texts = tk.Frame(row, bg=bg)
        texts.pack(side="left", fill="x", expand=True)
        tk.Label(texts, text=title, font=F("body", "bold"), fg=C["text"], bg=bg, anchor="w", justify="left",
                 wraplength=460).pack(anchor="w")
        if desc:
            tk.Label(texts, text=desc, font=self.small, fg=C["muted"], bg=bg, wraplength=470,
                     justify="left", anchor="w").pack(anchor="w", pady=(2, 0))
        return texts, right

    def _label(self, text, hint=None, icon=None):
        texts, _right = self._row(text, hint, icon)
        return texts

    def _choice(self, label, path, options, hint=None, on_change=None, icon=None):
        """A row with segmented pills. path = ("key",) or ("ai","brain"); options = [(value, text)]."""
        icon = icon or ICONS.get(path[-1])
        texts, right = self._row(label, hint, icon)
        current = self._get(path)
        short = sum(len(str(o[1])) for o in options) <= 22
        holder = right if short else texts
        seg = tk.Frame(holder, bg=holder.cget("bg"))
        seg.pack(anchor="e" if short else "w", pady=(0 if short else 8, 0))
        for value, text in options:
            kind = "primary" if value == current else "secondary"
            FlatButton(seg, text, lambda v=value: self._set_and_render(path, v, on_change), kind=kind,
                       font=F("small", "bold"), padx=12, pady=5).pack(side="left", padx=(0, 6))

    def _toggle(self, label, key, hint=None, icon=None):
        """A row: icon, title + description, switch on the right."""
        from .widgets import Toggle
        _texts, right = self._row(label, hint, icon or ICONS.get(key))
        Toggle(right, bool(self.draft.get(key, True)), lambda v, k=key: self._put((k,), bool(v))).pack()

    def _button_row(self, title, desc, button, command, icon=None, kind="secondary"):
        _texts, right = self._row(title, desc, icon)
        b = FlatButton(right, button, command, kind=kind, font=F("small", "bold"), padx=14, pady=7)
        b.pack()
        return b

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
        from zukko import VERSION
        self._group(t("set_g_basic"))
        self._choice(t("set_language"), ("language",), list(LANGS.items()))
        texts = self._label(t("set_city"), t("set_city_hint"), ICONS["city"])
        self._entry(texts, ("city",), width=24).pack(anchor="w", pady=(8, 0))
        self._group(t("set_g_look"))
        self._choice(t("set_look"), ("ui_mode",), [("notch", t("set_look_notch")), ("orb", t("set_look_orb")),
                                                          ("window", t("set_look_window"))])
        self._choice(t("set_orb_pos"), ("orb_position",), [("top", t("set_top")), ("bottom", t("set_bottom"))])
        self._toggle(t("set_hud"), "hud", t("set_hud_hint"))
        if OS == "Darwin":
            self._toggle(t("set_glass"), "glass", t("set_glass_hint"), icon=("◇", TEAL))
        self._toggle(t("set_anim"), "animations")
        self._toggle(t("set_captions"), "captions", t("set_captions_hint"))
        self._choice(t("set_caption_style"), ("caption_style",),
                     [("auto", t("set_cap_auto")), ("dark", t("set_cap_dark")), ("light", t("set_cap_light"))])
        self._toggle(t("set_notch"), "notch", t("set_notch_hint"))
        self._toggle(t("set_notch_hub"), "notch_hub", t("set_notch_hub_hint"), icon=("▭", GRAY))
        self._button_row(t("set_notch_buttons"), t("set_notch_buttons_hint"), t("set_reset"),
                         lambda: (self._put(("notch_buttons",), None), self.app.cfg.pop("notch_buttons", None)), ("◉", GRAY))
        self._group(t("set_g_updates"))
        self._toggle(t("set_updates"), "auto_update", t("set_updates_hint"))
        texts, right = self._row(t("set_version", v=VERSION), t("set_version_hint"), ("i", GRAY))
        status = tk.Label(texts, text="", font=self.small, fg=C["accent"], bg=C["panel"])
        status.pack(anchor="w")
        FlatButton(right, "⟳  " + t("set_check_now"), lambda: self._check_updates(status), kind="secondary",
                   font=F("small", "bold"), padx=14, pady=7).pack()
        self._group(t("set_g_help"))
        self._button_row(t("help_bug"), t("help_bug_hint"), "➤  " + t("help_report"), self.app.open_feedback, ("✱", RED))
        self._button_row(t("help_idea"), t("help_idea_hint"), "↗  " + t("help_suggest"), self._suggest, ("✶", YELLOW))

    def _suggest(self):
        import urllib.parse
        webbrowser.open("https://github.com/cyberhero200/zukko/issues/new?" +
                        urllib.parse.urlencode({"title": "[Idea] ", "labels": "enhancement"}))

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
        texts, right = self._row(t("set_speed"), None, ICONS["voice_speed"])
        for key in ("slow", "normal", "fast"):
            FlatButton(right, t("set_" + key), lambda k=key: self._set_speed(k), kind="primary" if key == speed else "secondary",
                       font=F("small", "bold"), padx=12, pady=5).pack(side="left", padx=(6, 0))
        self._button_row(t("set_test_voice"), None, "▶", self._test_voice, ("▶", GREEN))
        self._own_voice_card()

    def _whisper_row(self):
        """Accurate offline Uzbek recognition (Whisper, ~210 MB once)."""
        from . import whisper_stt
        self._choice(t("set_stt_engine"), ("stt_engine",),
                     [("auto", t("set_stt_auto")), ("vosk", t("set_stt_fast"))], hint=t("set_stt_hint"))
        if whisper_stt.ready():
            self._row(t("stt_ready"), "OvozifyLabs whisper-small-uz-v1 · Apache-2.0", ("✓", GREEN))
            return
        if not whisper_stt.deps_ok():
            self._row(t("stt_not_in_build"), None, ("!", GRAY))
            return
        texts, right = self._row(t("stt_download"), None, ("↓", BLUE))
        status = tk.Label(texts, text="", font=self.small, fg=C["accent"], bg=C["panel"])
        status.pack(anchor="w")
        FlatButton(right, "↓", lambda: self._get_whisper(status), kind="primary",
                   font=F("small", "bold"), padx=14, pady=6).pack()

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
        texts, right = self._row(t("owner_enroll"), None, ("☺", ORANGE))
        status = tk.Label(texts, text=("✓ " + t("owner_enrolled")) if self.draft.get("owner_voice") else "",
                          font=self.small, fg=C["accent"], bg=C["panel"], wraplength=420, justify="left")
        status.pack(anchor="w")
        phrase = tk.Label(texts, text="", font=F("body", "bold"), fg=C["text"], bg=C["bot"], padx=12, pady=10,
                          wraplength=440, justify="left", anchor="w")
        FlatButton(right, "●", lambda: self._enroll_owner(status, phrase), kind="primary",
                   font=F("small", "bold"), padx=14, pady=6).pack()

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
                        phrase_label.pack(fill="x", pady=(8, 0))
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
        self._group(t("set_g_own"))
        bg = C["panel"]
        card, right = self._row(t("set_g_own"), t("own_desc"), ("♫", PINK))
        FlatButton(right, t("set_get_key") + " ↗", lambda: webbrowser.open("https://elevenlabs.io/app/settings/api-keys"),
                   kind="secondary", font=F("small", "bold"), padx=12, pady=6).pack()
        grid = tk.Frame(card, bg=bg)
        grid.pack(fill="x", pady=(8, 0))
        for i, (label, field, secret) in enumerate(((t("set_key"), "eleven_key", True), (t("own_voice_id"), "eleven_voice_id", False))):
            tk.Label(grid, text=label, font=self.small, fg=C["muted"], bg=bg, width=12, anchor="w").grid(row=i, column=0, sticky="w", pady=2)
            self._entry(grid, (field,), secret=secret, width=26).grid(row=i, column=1, sticky="w", pady=2)
        tk.Label(card, text=t("own_read_this"), font=F("small", "bold"), fg=C["gold"], bg=bg).pack(anchor="w", pady=(12, 4))
        tk.Label(card, text=SCRIPT_UZ if lang() == "uz" else SCRIPT_EN, font=self.small, fg=C["text"], bg=C["bot"],
                 wraplength=440, justify="left", anchor="w", padx=12, pady=10).pack(fill="x")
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
        icons = {"hotkey_voice": ("◉", PINK), "hotkey_type": ("⌨", BLUE), "hotkey_dictate": ("✎", ORANGE),
                 "hotkey_screen": ("◌", TEAL)}
        for key, label in (("hotkey_voice", t("set_hk_voice")), ("hotkey_type", t("set_hk_type")),
                           ("hotkey_dictate", t("set_hk_dictate")), ("hotkey_screen", t("set_hk_screen"))):
            text = t("set_hk_record") if self._recording == key else pretty_hotkey(self.draft.get(key, "")) or "—"
            _texts, right = self._row(label, None, icons[key])
            FlatButton(right, "  %s  " % text, lambda k=key: self._record(k),
                       kind="primary" if self._recording == key else "secondary", font=F("body", "bold"),
                       padx=12, pady=6).pack()
        self._button_row(t("set_hk_reset"), t("set_hk_hint"), "↺", self._reset_keys, ("↺", GRAY))
        if OS == "Darwin":
            from .hotkeys import mac_request_access, mac_trusted
            self._group(t("set_g_permissions"))
            if mac_trusted():
                self._row(t("set_hk_ok_mac"), None, ("✓", GREEN))
            else:
                self._button_row(t("set_hk_grant"), t("set_hk_hint_mac"), t("set_hk_grant"), mac_request_access,
                                 ("!", ORANGE), kind="primary")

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
        self._local_ai_card()
        self._group(t("set_g_providers"))
        colors = {"chatgpt": GREEN, "claude": ORANGE, "gemini": BLUE, "ollama": GRAY, "custom": INDIGO}
        glyphs = {"chatgpt": "◎", "claude": "✳", "gemini": "✦", "ollama": "◆", "custom": "⋯"}
        for name, (title, kind, _, _) in PROVIDERS.items():
            label = title if name != "custom" else t("set_other") + " (OpenRouter, Groq, DeepSeek…)"
            texts, right = self._row(label, None, (glyphs.get(name, "•"), colors.get(name, GRAY)))
            FlatButton(right, t("set_get_key") + " ↗", lambda u=KEY_LINKS[name]: webbrowser.open(u), kind="secondary",
                       font=F("small", "bold"), padx=12, pady=6).pack()
            grid = tk.Frame(texts, bg=C["panel"])
            grid.pack(fill="x", pady=(8, 0))
            rows = []
            if kind != "ollama":
                rows.append((t("set_key"), "api_key", True))
            rows.append((t("set_model"), "model", False))
            if kind == "ollama" or name == "custom":
                rows.append((t("set_url"), "url", False))
            for i, (lab, field, secret) in enumerate(rows):
                tk.Label(grid, text=lab, font=self.small, fg=C["muted"], bg=C["panel"], width=9, anchor="w").grid(row=i, column=0, sticky="w", pady=2)
                e = self._entry(grid, ("ai", "providers", name, field), secret=secret, width=28)
                e.grid(row=i, column=1, sticky="w", pady=2)
                if secret:
                    FlatButton(grid, t("set_show"), lambda en=e.entry: en.configure(show="" if en.cget("show") else "•"),
                               kind="ghost", font=F("small"), padx=6, pady=0).grid(row=i, column=2)

    def _local_ai_card(self):
        """One click: find Ollama, start it, download a small model, switch Zukko to it."""
        self._group(t("set_g_local"))
        texts, right = self._row(t("ollama_title"), t("ollama_desc"), ("◆", GRAY))
        status = tk.Label(texts, text="", font=self.small, fg=C["accent"], bg=C["panel"], wraplength=420, justify="left")
        status.pack(anchor="w", pady=(4, 0))
        FlatButton(right, t("ollama_setup"), lambda: self._setup_local_ai(status), kind="primary",
                   font=F("small", "bold"), padx=14, pady=7).pack()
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
        on = getattr(self.app, "vision", None) is not None
        self._button_row(t("set_tab_vision"), t("set_vis_desc"), t("set_vis_stop") if on else t("set_vis_start"),
                         lambda: (self.app.toggle_vision(not on), self.render()), ("◉", TEAL), kind="primary")
        self._toggle(t("set_air_mouse"), "air_mouse", hint=t("set_air_mouse_hint"))
        self._choice(t("set_air_speed"), ("air_mouse_speed",),
                     [(0.75, t("set_slow")), (1.0, t("set_normal")), (1.4, t("set_fast"))])
        self._group(t("set_g_gestures"))
        for sym, key, color in (("✌", "vis_g_v", PINK), ("✋", "vis_g_palm", RED), ("+", "vis_g_up", GREEN),
                                ("−", "vis_g_down", ORANGE), ("☝", "vis_g_point", BLUE), ("●", "vis_g_pinch", INDIGO),
                                ("◎", "vis_g_drag", PURPLE), ("◐", "vis_g_right", GRAY), ("≡", "vis_g_three", TEAL),
                                ("⇆", "vis_g_swipe", YELLOW), ("✊", "vis_g_fist", PINK)):
            text = t(key)
            title, _, desc = text.partition(" — ")
            self._row(title, (desc[:1].upper() + desc[1:]) if desc else None, (sym, color))

    def _tab_automation(self):
        """Voice shortcuts, routines and learned tasks — see and remove them."""
        from . import routines
        from .brain import _routine_label
        self._header(t("set_tab_automation"))
        tk.Label(self.content, text=t("set_auto_hint"), font=self.small, fg=C["muted"], bg=C["bg"], wraplength=560,
                 justify="left").pack(anchor="w")

        def rows(title, items, remove, empty, icon):
            self._group(title)
            if not items:
                self._row(empty, None, (icon[0], GRAY))
                return
            for key, label in items:
                _texts, right = self._row(label, None, icon)
                FlatButton(right, "×", lambda k=key: (remove(k), self.render()), kind="secondary",
                           font=F("body", "bold"), padx=10, pady=2).pack()

        sc = self.draft.setdefault("shortcuts", {})
        rows(t("set_g_shortcuts"), [(k, "“%s” → %s" % (k, v)) for k, v in sc.items()],
             lambda k: sc.pop(k, None), t("set_shortcuts_empty"), ("⚡", ORANGE))
        rs = self.draft.setdefault("routines", [])
        rows(t("set_g_routines"), [(r["id"], _routine_label(r)) for r in rs],
             lambda rid: self.draft.__setitem__("routines", [r for r in rs if r["id"] != rid]), t("set_routines_empty"),
             ("⏱", BLUE))
        self._studio_rows()
        self._telegram_rows()
        self._phone_rows()
        learned = routines.load_learned()
        rows(t("set_g_learned"), [(k, "“%s” — %d×" % (v.get("said", k), v.get("n", 1))) for k, v in learned.items()],
             lambda k: (learned.pop(k, None), routines.save_learned(learned)), t("set_learned_empty"), ("✦", PURPLE))

    def _studio_rows(self):
        from . import studio
        self._group(t("set_g_studio"))
        self._button_row(t("set_studio_folder"), t("set_studio_folder_hint"), t("set_open"),
                         lambda: studio.open_path(studio.out_dir()), ("▤", BLUE))
        self._choice(t("set_plan_time"), ("plan_reminder_at",),
                     [(h, h) for h in ("07:00", "08:00", "09:00", "16:00", "19:00", "21:00")], t("set_plan_time_hint"))
        if OS == "Darwin":
            self._toggle(t("set_calendar_app"), "calendar_app", t("set_calendar_app_hint"))
        self._toggle(t("set_meeting_audio"), "meeting_keep_audio", t("set_meeting_audio_hint"))

    def _telegram_rows(self):
        from . import telegram as tgm
        self._group(t("set_g_telegram"))
        tg = tgm.Telegram.get(self.app.cfg)
        if tg.configured() and not getattr(self, "_tg_checked", False):
            self._tg_checked = True

            def check():      # network: never on the UI thread
                if tg.authorized():
                    try:
                        self._tg_me = tg.me()
                        self.win.after(0, self.render)
                    except Exception:
                        pass
            threading.Thread(target=check, daemon=True).start()
        on = tg.configured() and getattr(self, "_tg_ok", None) is not False and getattr(self, "_tg_me", None)
        texts, right = self._row(t("set_tg_status_on", me=self._tg_me) if on else t("set_tg_status_off"),
                                 None if on else t("set_tg_help"), ("✈", BLUE))
        if on:
            FlatButton(right, t("set_tg_logout"), self._tg_logout, kind="secondary", font=F("small", "bold"),
                       padx=14, pady=7).pack()
            return
        FlatButton(right, t("set_tg_get"), lambda: webbrowser.open("https://my.telegram.org/apps"), kind="secondary",
                   font=F("small", "bold"), padx=14, pady=7).pack()
        grid = tk.Frame(texts, bg=C["panel"])
        grid.pack(anchor="w", pady=(8, 0))
        fields = [("api_id", False), ("api_hash", True), ("phone", False)]
        for i, (field, secret) in enumerate(fields):
            tk.Label(grid, text=field, font=self.small, fg=C["muted"], bg=C["panel"]).grid(row=i, column=0, sticky="w", padx=(0, 10))
            self._entry(grid, ("telegram", field), secret=secret, width=24).grid(row=i, column=1, sticky="w", pady=2)
        self._tg_code = tk.StringVar()
        self._tg_pw = tk.StringVar()
        from .widgets import RoundEntry
        tk.Label(grid, text=t("set_tg_code"), font=self.small, fg=C["muted"], bg=C["panel"]).grid(row=3, column=0, sticky="w")
        RoundEntry(grid, width=12 * 9, height=34, font=self.font, fill=C["bot"], textvariable=self._tg_code).grid(
            row=3, column=1, sticky="w", pady=2)
        tk.Label(grid, text=t("set_tg_password"), font=self.small, fg=C["muted"], bg=C["panel"]).grid(row=4, column=0, sticky="w")
        RoundEntry(grid, width=24 * 9, height=34, font=self.font, fill=C["bot"], textvariable=self._tg_pw, show="•").grid(
            row=4, column=1, sticky="w", pady=2)
        status = tk.Label(texts, text="", font=self.small, fg=C["accent"], bg=C["panel"], wraplength=420, justify="left")
        status.pack(anchor="w", pady=(6, 0))
        bar = tk.Frame(texts, bg=C["panel"])
        bar.pack(anchor="w", pady=(6, 0))
        FlatButton(bar, t("set_tg_send_code"), lambda: self._tg_step("code", status), kind="secondary",
                   font=F("small", "bold"), padx=14, pady=7).pack(side="left")
        FlatButton(bar, t("set_tg_login"), lambda: self._tg_step("login", status), kind="primary",
                   font=F("small", "bold"), padx=14, pady=7).pack(side="left", padx=(8, 0))

    def _tg_step(self, step, status):
        from . import config
        from . import telegram as tgm
        conf = self.draft.get("telegram") or {}
        if not (conf.get("api_id") and conf.get("api_hash") and conf.get("phone")):
            status.configure(text=t("set_tg_save_first"))
            return
        self.app.cfg["telegram"] = dict(conf)      # the keys are needed right away, Save keeps the rest
        try:
            config.save(self.app.cfg)
        except Exception:
            pass
        tg = tgm.Telegram.get(self.app.cfg)
        code, pw = self._tg_code.get().strip(), self._tg_pw.get()

        def say(key, **kw):
            try:
                self.win.after(0, lambda: status.winfo_exists() and status.configure(text=t(key, **kw)))
            except (tk.TclError, RuntimeError):
                pass

        def work():
            try:
                if step == "code":
                    tg.send_code(conf.get("phone"))
                    say("set_tg_code_sent")
                    return
                if getattr(self, "_tg_need_pw", False) and pw:
                    tg.sign_in(password=pw)
                else:
                    tg.sign_in(code=code)
                self._tg_me = tg.me()
                self._tg_ok = True
                say("set_tg_done")
                self.win.after(0, self.render)
            except tgm.NeedPassword:
                self._tg_need_pw = True
                say("set_tg_need_pw")
            except Exception as e:
                say("set_tg_failed", e=str(e)[:120] or type(e).__name__)

        threading.Thread(target=work, daemon=True).start()

    def _tg_logout(self):
        from . import telegram as tgm
        threading.Thread(target=tgm.Telegram.get(self.app.cfg).logout, daemon=True).start()
        self._tg_me, self._tg_ok = None, False
        self.render()

    def _phone_rows(self):
        from . import phone
        from .widgets import Toggle
        self._group(t("set_g_phone"))
        on = bool(self.draft.get("phone_link", False))

        def flip(v):
            self._put(("phone_link",), bool(v))
            if v and not str(self.draft.get("phone_pin") or "").isdigit():
                self._put(("phone_pin",), phone.new_pin())
            self.render()

        _texts, right = self._row(t("set_phone"), t("set_phone_hint"), ICONS["phone_link"])
        Toggle(right, on, flip).pack()
        if on:
            url = "http://%s:%d" % (phone.lan_ip(), int(self.draft.get("phone_port", 8765)))
            texts, right = self._row(t("set_phone_addr", url=url, pin=self.draft.get("phone_pin", "")), None, ("#", GRAY))
            FlatButton(right, t("set_phone_new_pin"), lambda: (self._put(("phone_pin",), phone.new_pin()), self.render()),
                       kind="secondary", font=F("small", "bold"), padx=14, pady=7).pack()

    def _tab_commands(self):
        from .commands_catalog import CATALOG, CATEGORIES
        from .i18n import lang
        uz = lang() == "uz"
        self._header(t("set_tab_commands"))
        top = tk.Frame(self.content, bg=C["bg"])
        top.pack(fill="x")
        tk.Label(top, text=t("set_cmd_hint"), font=self.small, fg=C["muted"], bg=C["bg"], wraplength=560,
                 justify="left").pack(anchor="w", pady=(0, 10))
        var = tk.StringVar(value=self._query)
        search = RoundEntry(top, width=320, height=36, font=self.font, fill=C["panel"], textvariable=var,
                            placeholder=t("set_cmd_search"))
        search.pack(anchor="w")
        listing = tk.Frame(self.content, bg=C["bg"])
        listing.pack(fill="x")

        cat_icons = {"basic": ("☀", ORANGE), "money": ("$", GREEN), "apps": ("▣", BLUE), "media": ("♫", PINK),
                     "files": ("▤", TEAL), "pc": ("⌘", GRAY), "fun": ("☺", YELLOW), "smart": ("✦", PURPLE),
                     "auto": ("⟳", INDIGO), "study": ("✎", ORANGE), "plan": ("▦", RED),
                     "tg": ("✈", BLUE), "meet": ("●", RED)}

        def fill(*_):
            from .widgets import RoundCard
            self._query = var.get().strip().lower()
            for c in listing.winfo_children():
                c.destroy()
            q = self._query
            for cat, (cuz, cen) in CATEGORIES.items():
                rows = [r for r in CATALOG if r[0] == cat and (not q or q in (r[1] + r[2] + r[3] + r[4]).lower())]
                if not rows:
                    continue
                tk.Label(listing, text=cuz if uz else cen, font=F("title", "bold"), fg=C["text"],
                         bg=C["bg"]).pack(anchor="w", pady=(22, 8))
                card = RoundCard(listing, fill=C["panel"], radius=14)
                card.pack(fill="x")
                inner = tk.Frame(card.inner, bg=C["panel"], padx=16, pady=4)
                inner.pack(fill="x")
                self.body, self._rows = inner, 0
                for _cat, puz, pen, duz, den, safe in rows:
                    phrase = puz if uz else pen
                    _texts, right = self._row("“%s”" % phrase, duz if uz else den, cat_icons.get(cat, ("•", GRAY)))
                    FlatButton(right, "▶", lambda p=phrase: self._try(p), kind="secondary",
                               font=F("small", "bold"), padx=10, pady=3).pack()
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
