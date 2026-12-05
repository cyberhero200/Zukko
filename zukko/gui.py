"""Zukko window. Plain tkinter (ships with Python) — light enough for old PCs."""

from __future__ import annotations

import queue
import threading
import tkinter as tk
from pathlib import Path
from tkinter import messagebox

from . import NAME, VERSION, config
from .assistant import Assistant
from .i18n import LANGS, set_lang, t
from .listener import deps_ok, download_model, model_ready
from . import updater
from .widgets import C, FlatButton, progress_bar

ASSETS = Path(__file__).resolve().parent / "assets"
FONT = ("Segoe UI", 11)
FONT_B = ("Segoe UI", 11, "bold")
SMALL = ("Segoe UI", 9)


class App:
    def __init__(self, cfg: dict):
        self.cfg = cfg
        self.events = queue.Queue()
        self.root = tk.Tk()
        self.root.geometry("460x660")
        self.root.minsize(380, 480)
        self.root.configure(bg=C["bg"])
        self._set_icon()
        self._build()
        self.assistant = Assistant(cfg, lambda kind, text: self.events.put((kind, text)))
        self._retranslate()
        self.root.protocol("WM_DELETE_WINDOW", self.on_window_close)
        try:  # macOS: Zukko menu → Settings… (⌘,) and Quit
            self.root.createcommand("tk::mac::ShowPreferences", self.open_settings)
            self.root.createcommand("tk::mac::Quit", self.close)
        except tk.TclError:
            pass
        self.root.after(50, self._pump)
        self.root.after(300, self._startup)

    @property
    def name(self) -> str:
        return self.cfg.get("name", NAME)

    # --- Layout ---------------------------------------------------------------
    def _set_icon(self):
        try:
            self._icon = tk.PhotoImage(file=str(ASSETS / "icon-64.png"))
            self.root.iconphoto(True, self._icon)
            ico = ASSETS / "zukko.ico"
            if ico.exists() and self.root.tk.call("tk", "windowingsystem") == "win32":
                self.root.iconbitmap(default=str(ico))
        except tk.TclError:
            pass

    def _check(self, parent, var, command):
        return tk.Checkbutton(parent, variable=var, command=command, font=SMALL, fg=C["muted"], bg=C["bg"],
                              selectcolor=C["panel"], activebackground=C["bg"], activeforeground=C["text"], bd=0)

    def _build(self):
        head = tk.Frame(self.root, bg=C["panel"], padx=14, pady=10)
        head.pack(fill="x")
        try:
            self._logo = tk.PhotoImage(file=str(ASSETS / "icon-40.png"))
            tk.Label(head, image=self._logo, bg=C["panel"]).pack(side="left")
        except tk.TclError:
            pass
        titles = tk.Frame(head, bg=C["panel"])
        titles.pack(side="left", padx=10)
        tk.Label(titles, text=self.name, font=("Segoe UI", 16, "bold"), fg=C["text"], bg=C["panel"]).pack(anchor="w")
        self.status = tk.Label(titles, text="", font=SMALL, fg=C["accent"], bg=C["panel"])
        self.status.pack(anchor="w")

        right = tk.Frame(head, bg=C["panel"])
        right.pack(side="right", anchor="n")
        tk.Label(right, text="v" + VERSION, font=("Segoe UI", 8), fg=C["muted"], bg=C["panel"]).pack(anchor="e")
        self.lang_var = tk.StringVar(value=LANGS.get(self.cfg.get("language", "uz"), LANGS["uz"]))
        lang_menu = tk.OptionMenu(right, self.lang_var, *LANGS.values(), command=self.on_language)
        lang_menu.configure(font=SMALL, bg=C["bot"], fg=C["text"], activebackground=C["user"],
                            activeforeground="#FFFFFF", bd=0, highlightthickness=0, relief="flat")
        lang_menu["menu"].configure(font=SMALL, bg=C["bot"], fg=C["text"], activebackground=C["user"])
        lang_menu.pack(anchor="e", pady=(4, 0))
        self.orb_btn = FlatButton(right, "", lambda: self.to_orb(), kind="ghost", font=("Segoe UI", 9, "bold"), padx=4, pady=2)
        self.orb_btn.pack(anchor="e", pady=(4, 0))
        self.settings_btn = FlatButton(right, "", lambda: self.open_settings(), kind="ghost", font=("Segoe UI", 9, "bold"), padx=4, pady=2)
        self.settings_btn.pack(anchor="e")

        body = tk.Frame(self.root, bg=C["bg"])
        self.chat = tk.Text(body, bg=C["bg"], fg=C["text"], font=FONT, wrap="word", bd=0,
                            highlightthickness=0, padx=12, pady=10, state="disabled", cursor="arrow")
        scroll = tk.Scrollbar(body, command=self.chat.yview, bg=C["bg"], troughcolor=C["bg"], bd=0)
        self.chat.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        self.chat.pack(side="left", fill="both", expand=True)
        self.chat.tag_configure("user", justify="right", foreground=C["accent"],
                                lmargin1=80, lmargin2=80, rmargin=4, spacing1=4, spacing2=3, spacing3=4, font=FONT)
        self.chat.tag_configure("bot", justify="left", foreground=C["text"], background=C["bot"],
                                lmargin1=4, lmargin2=4, rmargin=80, spacing1=4, spacing2=3, spacing3=4, font=FONT)
        self.chat.tag_configure("gap_user", justify="right")
        self.chat.tag_configure("gap_bot", justify="left")
        self.chat.tag_configure("who_user", justify="right", foreground=C["muted"], font=("Segoe UI", 8), spacing1=8)
        self.chat.tag_configure("who_bot", justify="left", foreground=C["gold"], font=("Segoe UI", 8, "bold"), spacing1=8)

        self.partial = tk.Label(self.root, text="", font=("Segoe UI", 10, "italic"), fg=C["muted"], bg=C["bg"], anchor="w", padx=14)

        foot = tk.Frame(self.root, bg=C["bg"], padx=10, pady=4)
        foot.pack(side="bottom", fill="x")
        self.wake_var = tk.BooleanVar(value=self.cfg.get("listen_mode", "wake") == "wake")
        self.wake_check = self._check(foot, self.wake_var, self.on_wake_toggle)
        self.wake_check.pack(side="left")
        self.voice_var = tk.BooleanVar(value=self.cfg.get("speak", True))
        self.voice_check = self._check(foot, self.voice_var, self.on_voice_toggle)
        self.voice_check.pack(side="right")

        bar = tk.Frame(self.root, bg=C["panel"], padx=10, pady=10)
        bar.pack(side="bottom", fill="x")
        self.partial.pack(side="bottom", fill="x")
        body.pack(fill="both", expand=True)
        self.mic = FlatButton(bar, "", self.on_mic, padx=12, pady=6)
        self.mic_enabled = True
        self.mic.pack(side="left")
        self.entry = tk.Entry(bar, font=FONT, bg=C["bg"], fg=C["text"], insertbackground=C["text"],
                              bd=0, highlightthickness=1, highlightcolor=C["accent"], highlightbackground=C["bot"])
        self.entry.pack(side="left", fill="x", expand=True, padx=8, ipady=6)
        self.entry.bind("<Return>", lambda e: self.on_send())
        self.entry.bind("<Up>", self._history_prev)
        FlatButton(bar, "→", self.on_send, kind="secondary", padx=10, pady=6).pack(side="left")

        self.root.bind("<Control-space>", lambda e: self.on_mic())
        self.entry.focus_set()
        self._sent = []
        self._pending_update = None
        self.orb = None

    def _retranslate(self):
        self.root.title(t("ui_title", name=self.name))
        self.mic.configure(text=t("ui_talk"))
        self.wake_check.configure(text=t("ui_wake", name=self.name))
        self.voice_check.configure(text=t("ui_voice"))
        self.orb_btn.configure(text="◦ " + t("ui_to_orb"))
        self.settings_btn.configure(text="⚙ " + t("orb_settings"))
        self.status.configure(text=self.assistant.idle_status())

    # --- Chat -------------------------------------------------------------------
    def add(self, who: str, text: str):
        if not text:
            return
        self.chat.configure(state="normal")
        label = t("ui_you") if who == "user" else self.name
        self.chat.insert("end", label + "\n", "who_" + who)
        self.chat.insert("end", " %s " % _bmp(text), who)
        self.chat.insert("end", "\n", "gap_" + who)
        self.chat.configure(state="disabled")
        self.chat.see("end")

    def _pump(self):
        try:
            while True:
                kind, text = self.events.get_nowait()
                if kind in ("user", "bot"):
                    self.add(kind, text)
                    if self.orb:
                        self.orb.on_message(kind, text)
                elif kind == "partial":
                    self.partial.configure(text=("… " + text) if text else "")
                    if self.orb:
                        self.orb.on_partial(text)
                elif kind == "status":
                    self.status.configure(text=text)
                elif kind == "open_settings":
                    self.open_settings()
                elif kind == "hotkey_voice":
                    self._activate()
                    if self.assistant.listener:
                        self.assistant.wake()
                        if self.orb:
                            self.orb._layout(force=True)
                    elif self.orb:
                        self.orb.open_card()
                    else:
                        self.show_window()
                elif kind == "hotkey_type":
                    self._activate()
                    if self.orb and not self.root.winfo_viewable():
                        self.orb.open_card()
                    else:
                        self.show_window()
                elif kind == "check_update":
                    self.check_updates(manual=True)
                elif kind == "update_found":
                    self._show_update(self._pending_update)
                elif kind == "exit":
                    self.root.after(400, self.close)
        except queue.Empty:
            pass
        self.root.after(50, self._pump)

    # --- Startup: voice model -----------------------------------------------------
    def _startup(self):
        self.add("bot", t("ui_hello", name=self.name))
        if self.cfg.get("ui_mode", "orb") == "orb":
            self.start_orb()
        if not self.assistant.speaker.available:
            self.add("bot", t("ui_no_tts"))
        self._prepare_voice()
        if self.cfg.get("auto_update", True):
            self.root.after(4000, self.check_updates)
        self.start_hotkeys()

    def _prepare_voice(self):
        if not deps_ok():
            self.add("bot", t("ui_no_mic"))
            self.mic.set_enabled(False)
            self.mic_enabled = False
            self.status.configure(text=self.assistant.idle_status())
            return
        if model_ready(self.cfg):
            self._start_voice()
            return
        if messagebox.askyesno(self.name, t("ui_model_ask", size=config.model_size(self.cfg), name=self.name)):
            threading.Thread(target=self._download, daemon=True).start()
        else:
            self.status.configure(text=self.assistant.idle_status())

    def _download(self):
        try:
            download_model(lambda p: self.events.put(("status", t("ui_model_dl", p=p))), self.cfg)
            self.events.put(("status", t("ui_model_ok")))
            self.root.after(0, self._start_voice)
        except Exception as e:
            self.events.put(("bot", t("ui_model_fail", e=e)))
            self.events.put(("status", t("ui_text_mode")))

    # --- Shortcuts & settings -------------------------------------------------------
    def start_hotkeys(self):
        from .hotkeys import Hotkeys
        if getattr(self, "hotkeys", None):
            self.hotkeys.stop()
        self.hotkeys = Hotkeys(self.cfg, lambda: self.events.put(("hotkey_voice", "")),
                               lambda: self.events.put(("hotkey_type", "")))
        self.hotkeys.start()

    def _activate(self):
        """Bring Zukko to the front so the type box gets the keyboard (macOS needs this)."""
        import platform
        import subprocess
        import sys
        if platform.system() == "Darwin" and getattr(sys, "frozen", False):
            subprocess.Popen(["open", "-b", "uz.zukko.app"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            self.root.focus_force()
        except tk.TclError:
            pass

    def open_settings(self):
        from .settings import Settings
        if getattr(self, "_settings", None) and self._settings.win.winfo_exists():
            self._settings.win.lift()
            return
        self._activate()
        self._settings = Settings(self)

    def apply_settings(self, old: dict):
        cfg = self.cfg
        self._retranslate()
        self.wake_var.set(cfg.get("listen_mode", "wake") == "wake")
        self.voice_var.set(cfg.get("speak", True))
        self.lang_var.set(LANGS.get(cfg.get("language", "uz"), LANGS["uz"]))
        self.start_hotkeys()
        if cfg.get("language") != old.get("language") and self.assistant.listener:
            self.assistant.stop_listening()
            self._prepare_voice()
        if cfg.get("ui_mode") == "orb" and not self.orb:
            self.start_orb()
        elif cfg.get("ui_mode") == "window" and self.orb:
            self.orb.win.destroy()
            self.orb = None
            self.show_window()
        if self.orb:
            self.orb.animate = cfg.get("animations", True)
            self.orb._layout(force=True)
        self.add("bot", t("set_saved"))
        if self.orb:
            self.orb.on_message("bot", t("set_saved"))

    # --- Orb ---------------------------------------------------------------------
    def start_orb(self):
        try:
            from .orb import Orb
            self.orb = Orb(self)
        except Exception as e:  # never lose the app because of the orb
            self.orb = None
            self.add("bot", "Orb: %s" % e)
            return
        self.root.withdraw()
        self.orb.on_message("bot", t("orb_ready"))

    def show_window(self):
        self.root.deiconify()
        self.root.lift()
        self.root.focus_force()
        self.entry.focus_set()
        if self.orb:
            self.orb.card = None
            self.orb._layout(force=True)

    def to_orb(self):
        if not self.orb:
            self.cfg["ui_mode"] = "orb"
            config.save(self.cfg)
            self.start_orb()
        else:
            self.root.withdraw()

    def on_window_close(self):
        if self.orb:
            self.root.withdraw()
        else:
            self.close()

    # --- Updates -----------------------------------------------------------------
    def check_updates(self, manual=False):
        def worker():
            up = updater.check()
            if up and (manual or up.version != self.cfg.get("skip_version")):
                self._pending_update = up
                if manual:
                    self.events.put(("bot", t("up_found", v=up.version)))
                self.events.put(("update_found", ""))
            elif manual:
                self.events.put(("bot", t("up_latest", v=VERSION) if up is None and self._online() else t("up_offline")))
        threading.Thread(target=worker, daemon=True).start()

    @staticmethod
    def _online() -> bool:
        try:
            import socket
            socket.create_connection(("api.github.com", 443), timeout=4).close()
            return True
        except OSError:
            return False

    def _show_update(self, up):
        UpdateDialog(self, up)

    def _start_voice(self):
        if self.assistant.start_listening():
            self.status.configure(text=self.assistant.idle_status())

    # --- Controls ---------------------------------------------------------------
    def on_send(self):
        text = self.entry.get().strip()
        if text:
            self._sent.append(text)
            self.entry.delete(0, "end")
            self.assistant.handle(text)

    def _history_prev(self, _event):
        if self._sent:
            self.entry.delete(0, "end")
            self.entry.insert(0, self._sent[-1])

    def on_mic(self):
        if self.assistant.listener:
            self.assistant.wake()
        else:
            self.add("bot", t("ui_mic_not_ready"))

    def on_language(self, label):
        code = next((k for k, v in LANGS.items() if v == label), "uz")
        if code == self.cfg.get("language", "uz"):
            return
        self.cfg["language"] = code
        config.save(self.cfg)
        set_lang(code)
        self.assistant.stop_listening()
        self._retranslate()
        self.add("bot", t("ui_hello", name=self.name))
        if self.mic_enabled:
            self._prepare_voice()

    def on_wake_toggle(self):
        self.cfg["listen_mode"] = "wake" if self.wake_var.get() else "hotkey"
        config.save(self.cfg)
        self.status.configure(text=self.assistant.idle_status())

    def on_voice_toggle(self):
        self.cfg["speak"] = self.voice_var.get()
        config.save(self.cfg)
        if not self.cfg["speak"]:
            self.assistant.speaker.stop()

    def close(self):
        if getattr(self, "hotkeys", None):
            self.hotkeys.stop()
        if self.orb:
            try:
                self.orb.win.destroy()
            except tk.TclError:
                pass
        self.assistant.shutdown()
        self.root.destroy()

    def run(self):
        self.root.mainloop()


def _bmp(text: str) -> str:
    """Older Tk versions crash on emoji outside the Basic Multilingual Plane."""
    import re
    return re.sub("[^\u0000-\uffff]", "", text or "").replace("  ", " ")


class UpdateDialog:
    """Styled "Update now?" window with release notes and a progress bar."""

    def __init__(self, app: "App", up):
        self.app, self.up = app, up
        w = self.win = tk.Toplevel(app.root)
        w.title(t("up_title"))
        w.configure(bg=C["bg"])
        w.resizable(False, False)
        w.transient(app.root)
        tk.Label(w, text=t("up_title"), font=("Segoe UI", 18, "bold"), fg=C["text"], bg=C["bg"]).pack(padx=30, pady=(24, 6))
        tk.Label(w, text=t("up_text", new=up.version, old=VERSION), font=("Segoe UI", 11), fg=C["muted"],
                 bg=C["bg"], justify="center").pack(padx=30)
        notes = "\n".join(l.strip() for l in up.notes.splitlines() if l.strip().startswith(("-", "*")))[:700]
        notes = _bmp(notes).replace("`", "")
        if notes:
            tk.Label(w, text=t("up_whats_new"), font=("Segoe UI", 10, "bold"), fg=C["gold"], bg=C["bg"]).pack(anchor="w", padx=30, pady=(14, 2))
            tk.Label(w, text=notes.replace("**", ""), font=("Segoe UI", 10), fg=C["text"], bg=C["panel"], justify="left",
                     wraplength=400, padx=12, pady=8, anchor="w").pack(fill="x", padx=30)
        self.bar = progress_bar(w, width=400)
        self.status = tk.Label(w, text="", font=("Segoe UI", 10), fg=C["accent"], bg=C["bg"], wraplength=400)
        self.buttons = tk.Frame(w, bg=C["bg"])
        self.buttons.pack(fill="x", padx=30, pady=20)
        can_auto = bool(up.url) and updater.frozen()
        if can_auto:
            FlatButton(self.buttons, t("up_yes"), self.go).pack(side="right")
        else:
            FlatButton(self.buttons, t("up_page"), self.open_page).pack(side="right")
        FlatButton(self.buttons, t("up_later"), w.destroy, kind="ghost").pack(side="right", padx=6)
        FlatButton(self.buttons, t("up_skip"), self.skip, kind="ghost").pack(side="left")
        if not can_auto:
            self.status.configure(text=t("up_source") if not updater.frozen() else t("up_manual"), fg=C["muted"])
            self.status.pack(before=self.buttons, padx=30)
        w.update_idletasks()
        x = app.root.winfo_rootx() + (app.root.winfo_width() - w.winfo_width()) // 2
        y = app.root.winfo_rooty() + 80
        w.geometry("+%d+%d" % (max(0, x), max(0, y)))
        w.grab_set()

    def open_page(self):
        import webbrowser
        webbrowser.open(updater.PAGE)
        self.win.destroy()

    def skip(self):
        self.app.cfg["skip_version"] = self.up.version
        config.save(self.app.cfg)
        self.win.destroy()

    def go(self):
        for child in self.buttons.winfo_children():
            child.destroy()
        self.bar.pack(before=self.buttons, pady=(16, 6))
        self.status.pack(before=self.buttons, padx=30)
        self.state = {"p": 0, "path": None, "err": None}

        def worker():
            try:
                self.state["path"] = updater.download(self.up, lambda p: self.state.__setitem__("p", p))
            except Exception as e:
                self.state["err"] = str(e)
        threading.Thread(target=worker, daemon=True).start()
        self._poll()

    def _poll(self):
        st = self.state
        self.bar.set_value(st["p"] / 100.0)
        self.status.configure(text=t("up_downloading", p=st["p"]))
        if st["err"]:
            self.status.configure(text=t("up_failed", e=st["err"])[:200], fg=C["gold"])
            FlatButton(self.buttons, t("up_page"), self.open_page).pack(side="right")
            return
        if not st["path"]:
            self.win.after(150, self._poll)
            return
        self.status.configure(text=t("up_installing"))
        try:
            ok = updater.install(st["path"])
        except Exception as e:
            ok, st["err"] = False, str(e)
        if ok:
            self.win.after(1200, self.app.close)
        else:
            self.status.configure(text=t("up_failed", e=st["err"] or "?")[:200], fg=C["gold"])
            FlatButton(self.buttons, t("up_page"), self.open_page).pack(side="right")


def main(cfg: dict):
    App(cfg).run()
