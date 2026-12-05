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

ASSETS = Path(__file__).resolve().parent / "assets"

C = {
    "bg": "#0B1A2E", "panel": "#10284A", "user": "#0099B5", "bot": "#173A63",
    "text": "#EAF6F6", "muted": "#8FB3C4", "accent": "#3FE0D0", "gold": "#F2B632",
}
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
        self.root.protocol("WM_DELETE_WINDOW", self.close)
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
        self.wake_var = tk.BooleanVar(value=self.cfg.get("wake_word_enabled", True))
        self.wake_check = self._check(foot, self.wake_var, self.on_wake_toggle)
        self.wake_check.pack(side="left")
        self.voice_var = tk.BooleanVar(value=self.cfg.get("speak", True))
        self.voice_check = self._check(foot, self.voice_var, self.on_voice_toggle)
        self.voice_check.pack(side="right")

        bar = tk.Frame(self.root, bg=C["panel"], padx=10, pady=10)
        bar.pack(side="bottom", fill="x")
        self.partial.pack(side="bottom", fill="x")
        body.pack(fill="both", expand=True)
        self.mic = tk.Button(bar, font=FONT_B, bg=C["accent"], fg="#062028", activebackground=C["gold"],
                             bd=0, padx=12, pady=6, cursor="hand2", command=self.on_mic)
        self.mic.pack(side="left")
        self.entry = tk.Entry(bar, font=FONT, bg=C["bg"], fg=C["text"], insertbackground=C["text"],
                              bd=0, highlightthickness=1, highlightcolor=C["accent"], highlightbackground=C["bot"])
        self.entry.pack(side="left", fill="x", expand=True, padx=8, ipady=6)
        self.entry.bind("<Return>", lambda e: self.on_send())
        self.entry.bind("<Up>", self._history_prev)
        tk.Button(bar, text="→", font=FONT_B, bg=C["bot"], fg=C["text"], activebackground=C["user"], bd=0,
                  padx=10, pady=6, cursor="hand2", command=self.on_send).pack(side="left")

        self.root.bind("<Control-space>", lambda e: self.on_mic())
        self.entry.focus_set()
        self._sent = []

    def _retranslate(self):
        self.root.title(t("ui_title", name=self.name))
        self.mic.configure(text=t("ui_talk"))
        self.wake_check.configure(text=t("ui_wake", name=self.name))
        self.voice_check.configure(text=t("ui_voice"))
        self.status.configure(text=self.assistant.idle_status())

    # --- Chat -------------------------------------------------------------------
    def add(self, who: str, text: str):
        if not text:
            return
        self.chat.configure(state="normal")
        label = t("ui_you") if who == "user" else self.name
        self.chat.insert("end", label + "\n", "who_" + who)
        self.chat.insert("end", " %s " % text, who)
        self.chat.insert("end", "\n", "gap_" + who)
        self.chat.configure(state="disabled")
        self.chat.see("end")

    def _pump(self):
        try:
            while True:
                kind, text = self.events.get_nowait()
                if kind in ("user", "bot"):
                    self.add(kind, text)
                elif kind == "partial":
                    self.partial.configure(text=("… " + text) if text else "")
                elif kind == "status":
                    self.status.configure(text=text)
                elif kind == "exit":
                    self.root.after(400, self.close)
        except queue.Empty:
            pass
        self.root.after(50, self._pump)

    # --- Startup: voice model -----------------------------------------------------
    def _startup(self):
        self.add("bot", t("ui_hello", name=self.name))
        if not self.assistant.speaker.available:
            self.add("bot", t("ui_no_tts"))
        self._prepare_voice()

    def _prepare_voice(self):
        if not deps_ok():
            self.add("bot", t("ui_no_mic"))
            self.mic.configure(state="disabled")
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
        if self.mic["state"] != "disabled":
            self._prepare_voice()

    def on_wake_toggle(self):
        self.cfg["wake_word_enabled"] = self.wake_var.get()
        config.save(self.cfg)
        self.status.configure(text=self.assistant.idle_status())

    def on_voice_toggle(self):
        self.cfg["speak"] = self.voice_var.get()
        config.save(self.cfg)
        if not self.cfg["speak"]:
            self.assistant.speaker.stop()

    def close(self):
        self.assistant.shutdown()
        self.root.destroy()

    def run(self):
        self.root.mainloop()


def main(cfg: dict):
    App(cfg).run()
