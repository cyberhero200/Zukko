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
    def __init__(self, app):
        self.app = app
        self.cfg = app.cfg
        migrate(self.cfg)
        # Work on a copy; write back on Save.
        import copy
        self.draft = copy.deepcopy(self.cfg)
        w = self.win = tk.Toplevel(app.root)
        w.title(t("set_title"))
        w.configure(bg=C["bg"])
        w.geometry("600x780")
        w.minsize(480, 520)
        from .gui import _float_window
        _float_window(w, app.root)
        try:
            if w.tk.call("tk", "windowingsystem") != "aqua":
                w.iconphoto(True, app._icon)
        except (AttributeError, tk.TclError):
            pass
        self.font = F("body")
        self.small = F("small")
        self.tab = "general"
        self._recording = None
        tk.Label(w, text=t("set_title"), font=F("display", "bold"), fg=C["text"], bg=C["bg"]).pack(anchor="w", padx=24, pady=(20, 8))
        self.tabs = tk.Frame(w, bg=C["bg"])
        self.tabs.pack(fill="x", padx=20)
        self.body = tk.Frame(w, bg=C["bg"])
        self.body.pack(fill="both", expand=True, padx=24, pady=10)
        bottom = tk.Frame(w, bg=C["bg"])
        bottom.pack(fill="x", side="bottom", padx=24, pady=18)
        FlatButton(bottom, t("set_save"), self.save).pack(side="right")
        FlatButton(bottom, t("set_cancel"), w.destroy, kind="ghost").pack(side="right", padx=8)
        w.bind("<KeyPress>", self._key)
        w.bind("<Escape>", lambda e: self._recording is None and w.destroy())
        self.render()

    # --- building blocks ------------------------------------------------------------
    def render(self):
        for f in (self.tabs, self.body):
            for c in f.winfo_children():
                c.destroy()
        for key in ("general", "voice", "keys", "ai"):
            kind = "primary" if key == self.tab else "secondary"
            FlatButton(self.tabs, t("set_tab_" + key), lambda k=key: self._switch(k), kind=kind,
                       font=F("small", "bold"), padx=14, pady=6).pack(side="left", padx=4)
        getattr(self, "_tab_" + self.tab)()

    def _switch(self, key):
        self._recording = None
        self.tab = key
        self.render()

    def _label(self, text, hint=None):
        tk.Label(self.body, text=text, font=F("small", "bold"), fg=C["muted"], bg=C["bg"]).pack(anchor="w", pady=(12, 4))
        if hint:
            tk.Label(self.body, text=hint, font=self.small, fg=C["muted"], bg=C["bg"], wraplength=500, justify="left").pack(anchor="w")

    def _choice(self, label, path, options, hint=None, on_change=None):
        """Segmented buttons. path = ("key",) or ("ai","brain"); options = [(value, text)]."""
        self._label(label)
        row = tk.Frame(self.body, bg=C["bg"])
        row.pack(anchor="w")
        current = self._get(path)
        for value, text in options:
            kind = "primary" if value == current else "secondary"
            FlatButton(row, text, lambda v=value: self._set_and_render(path, v, on_change), kind=kind,
                       font=F("small", "bold"), padx=12, pady=5).pack(side="left", padx=(0, 6))
        if hint:
            tk.Label(self.body, text=hint, font=self.small, fg=C["muted"], bg=C["bg"], wraplength=500, justify="left").pack(anchor="w", pady=(4, 0))

    def _toggle(self, label, key):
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
        self.render()

    # --- tabs ---------------------------------------------------------------------------
    def _tab_general(self):
        self._choice(t("set_language"), ("language",), list(LANGS.items()))
        self._choice(t("set_look"), ("ui_mode",), [("orb", t("set_look_orb")), ("window", t("set_look_window"))])
        self._choice(t("set_orb_pos"), ("orb_position",), [("top", t("set_top")), ("bottom", t("set_bottom"))])
        self._toggle(t("set_hud"), "hud")
        self._toggle(t("set_captions"), "captions")
        self._choice(t("set_caption_style"), ("caption_style",),
                     [("auto", t("set_cap_auto")), ("dark", t("set_cap_dark")), ("light", t("set_cap_light"))])
        self._toggle(t("set_anim"), "animations")
        self._toggle(t("set_updates"), "auto_update")
        self._label(t("set_city"))
        self._entry(self.body, ("city",), width=24).pack(anchor="w")

    def _tab_voice(self):
        name = self.draft.get("name", "Zukko")
        self._choice(t("set_listen"), ("listen_mode",),
                     [("wake", t("set_listen_wake").replace("Zukko", name)), ("hotkey", t("set_listen_hotkey"))],
                     hint=t("set_listen_hint"))
        self._toggle(t("set_speak"), "speak")
        self._choice(t("set_engine"), ("voice_engine",), [("auto", t("set_engine_auto")), ("espeak", t("set_engine_espeak"))])
        self._choice(t("set_gender"), ("voice_gender",), [("male", t("set_male")), ("female", t("set_female"))])
        speed = next((k for k, v in SPEEDS.items() if v[1] == self.draft.get("voice_speed", 145)), "normal")
        self._label(t("set_speed"))
        row = tk.Frame(self.body, bg=C["bg"])
        row.pack(anchor="w")
        for key in ("slow", "normal", "fast"):
            FlatButton(row, t("set_" + key), lambda k=key: self._set_speed(k), kind="primary" if key == speed else "secondary",
                       font=F("small", "bold"), padx=12, pady=5).pack(side="left", padx=(0, 6))
        FlatButton(self.body, t("set_test_voice"), self._test_voice, kind="secondary",
                   font=F("small", "bold")).pack(anchor="w", pady=(18, 0))

    def _set_speed(self, key):
        rate, wpm = SPEEDS[key]
        self.draft["neural_rate"], self.draft["voice_speed"] = rate, wpm
        self.render()

    def _test_voice(self):
        from .speaker import Speaker
        sp = Speaker(self.draft)
        threading.Thread(target=lambda: sp.speak(t("ob_voice_line")), daemon=True).start()

    def _tab_keys(self):
        self._toggle(t("set_hotkeys"), "hotkeys_enabled")
        for key, label in (("hotkey_voice", t("set_hk_voice")), ("hotkey_type", t("set_hk_type"))):
            self._label(label)
            text = t("set_hk_record") if self._recording == key else pretty_hotkey(self.draft.get(key, "")) or "—"
            FlatButton(self.body, "  %s  " % text, lambda k=key: self._record(k),
                       kind="primary" if self._recording == key else "secondary", font=F("body", "bold")).pack(anchor="w")
        tk.Label(self.body, text=t("set_hk_hint"), font=self.small, fg=C["muted"], bg=C["bg"]).pack(anchor="w", pady=(14, 0))
        if OS == "Darwin":
            from .hotkeys import mac_request_access, mac_trusted
            if mac_trusted():
                tk.Label(self.body, text="✓ " + t("set_hk_ok_mac"), font=self.small, fg=C["accent"], bg=C["bg"]).pack(anchor="w", pady=(6, 0))
            else:
                tk.Label(self.body, text=t("set_hk_hint_mac"), font=self.small, fg=C["gold"], bg=C["bg"], wraplength=500,
                         justify="left").pack(anchor="w", pady=(6, 4))
                FlatButton(self.body, t("set_hk_grant"), mac_request_access, kind="secondary",
                           font=F("small", "bold")).pack(anchor="w")
        FlatButton(self.body, t("set_hk_reset"), self._reset_keys, kind="ghost", font=F("small", "bold")).pack(anchor="w", pady=(12, 0))

    def _record(self, key):
        self._recording = key
        self._held = set()
        self.render()
        self.win.focus_force()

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
        self._choice(t("set_brain"), ("ai", "brain"), names, hint=t("set_ai_hint"))
        self._local_ai_card()
        canvas = tk.Canvas(self.body, bg=C["bg"], highlightthickness=0, height=250)
        frame = tk.Frame(canvas, bg=C["bg"])
        sb = tk.Scrollbar(self.body, command=canvas.yview)
        canvas.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y", pady=(10, 0))
        canvas.pack(fill="both", expand=True, pady=(10, 0))
        canvas.create_window(0, 0, window=frame, anchor="nw")
        frame.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        for name, (title, kind, _, _) in PROVIDERS.items():
            box = tk.Frame(frame, bg=C["panel"], padx=12, pady=10)
            box.pack(fill="x", pady=5)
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
        box = tk.Frame(self.body, bg=C["panel"], padx=12, pady=10)
        box.pack(fill="x", pady=(12, 0))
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

    # --- save ---------------------------------------------------------------------------
    def save(self):
        old = dict(self.cfg)
        self.cfg.clear()
        self.cfg.update(self.draft)
        config.save(self.cfg)
        if self.cfg.get("language") != old.get("language"):
            set_lang(self.cfg.get("language", "uz"))
        self.win.destroy()
        self.app.apply_settings(old)
