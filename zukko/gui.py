"""Zukko window. Plain tkinter (ships with Python) — light enough for old PCs."""

from __future__ import annotations

import queue
import threading
import tkinter as tk
from pathlib import Path
from tkinter import messagebox

from . import NAME, VERSION, config
from .assistant import Assistant
from .listener import deps_ok, download_model, model_ready

ASSETS = Path(__file__).resolve().parent / "assets"

C = {
    "bg": "#0B1A2E", "panel": "#10284A", "user": "#0099B5", "bot": "#173A63",
    "text": "#EAF6F6", "muted": "#8FB3C4", "accent": "#3FE0D0", "gold": "#F2B632",
}
FONT = ("Segoe UI", 11)
FONT_B = ("Segoe UI", 11, "bold")


class App:
    def __init__(self, cfg: dict):
        self.cfg = cfg
        self.events = queue.Queue()
        self.root = tk.Tk()
        self.root.title("%s — o'zbek tilidagi yordamchi" % NAME)
        self.root.geometry("440x640")
        self.root.minsize(360, 480)
        self.root.configure(bg=C["bg"])
        self._set_icon()
        self._build()
        self.assistant = Assistant(cfg, lambda kind, text: self.events.put((kind, text)))
        self.root.protocol("WM_DELETE_WINDOW", self.close)
        self.root.after(50, self._pump)
        self.root.after(300, self._startup)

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
        tk.Label(titles, text=NAME, font=("Segoe UI", 16, "bold"), fg=C["text"], bg=C["panel"]).pack(anchor="w")
        self.status = tk.Label(titles, text="Yuklanmoqda...", font=("Segoe UI", 9), fg=C["accent"], bg=C["panel"])
        self.status.pack(anchor="w")
        tk.Label(head, text="v" + VERSION, font=("Segoe UI", 8), fg=C["muted"], bg=C["panel"]).pack(side="right", anchor="n")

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

        bar = tk.Frame(self.root, bg=C["panel"], padx=10, pady=10)
        bar.pack(side="bottom", fill="x")
        self.partial.pack(side="bottom", fill="x")
        body.pack(fill="both", expand=True)
        self.mic = tk.Button(bar, text="● Gapiring", font=FONT_B, bg=C["accent"], fg="#062028",
                             activebackground=C["gold"], bd=0, padx=12, pady=6, cursor="hand2", command=self.on_mic)
        self.mic.pack(side="left")
        self.entry = tk.Entry(bar, font=FONT, bg=C["bg"], fg=C["text"], insertbackground=C["text"],
                              bd=0, highlightthickness=1, highlightcolor=C["accent"], highlightbackground=C["bot"])
        self.entry.pack(side="left", fill="x", expand=True, padx=8, ipady=6)
        self.entry.bind("<Return>", lambda e: self.on_send())
        tk.Button(bar, text="→", font=FONT_B, bg=C["bot"], fg=C["text"], activebackground=C["user"], bd=0,
                  padx=10, pady=6, cursor="hand2", command=self.on_send).pack(side="left")

        self.wake_var = tk.BooleanVar(value=self.cfg.get("wake_word_enabled", True))
        tk.Checkbutton(foot, text="\"%s\" deb chaqirganda uyg'onsin" % self.cfg.get("name", NAME),
                       variable=self.wake_var, command=self.on_wake_toggle, font=("Segoe UI", 9),
                       fg=C["muted"], bg=C["bg"], selectcolor=C["panel"], activebackground=C["bg"],
                       activeforeground=C["text"], bd=0).pack(side="left")
        self.voice_var = tk.BooleanVar(value=self.cfg.get("speak", True))
        tk.Checkbutton(foot, text="Ovozli javob", variable=self.voice_var, command=self.on_voice_toggle,
                       font=("Segoe UI", 9), fg=C["muted"], bg=C["bg"], selectcolor=C["panel"],
                       activebackground=C["bg"], activeforeground=C["text"], bd=0).pack(side="right")

        self.root.bind("<Control-space>", lambda e: self.on_mic())
        self.entry.focus_set()

    # --- Chat -------------------------------------------------------------------
    def add(self, who: str, text: str):
        if not text:
            return
        self.chat.configure(state="normal")
        label = "Siz" if who == "user" else self.cfg.get("name", NAME)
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
        name = self.cfg.get("name", NAME)
        self.add("bot", "Assalomu alaykum! Men %s. Yozing yoki gapiring. "
                        "Nima qila olishimni bilish uchun \"yordam\" deb yozing." % name)
        if not self.assistant.speaker.available:
            self.add("bot", "Ovozli javob uchun espeak-ng kerak (README'ga qarang). Hozircha yozib javob beraman.")
        if not deps_ok():
            self.add("bot", "Mikrofon uchun vosk va sounddevice o'rnatilmagan. Hozircha matn rejimida ishlayman.")
            self.mic.configure(state="disabled")
            self.status.configure(text=self.assistant.idle_status())
            return
        if model_ready(self.cfg):
            self._start_voice()
            return
        ok = messagebox.askyesno(
            name, "O'zbek nutqini tanish modeli kerak (49 MB, bir marta yuklanadi).\n"
                  "Shundan keyin %s internetsiz ishlaydi.\n\nHozir yuklab olaymi?" % name)
        if ok:
            threading.Thread(target=self._download, daemon=True).start()
        else:
            self.status.configure(text=self.assistant.idle_status())

    def _download(self):
        try:
            download_model(lambda p: self.events.put(("status", "Model yuklanmoqda: %d%%" % p)))
            self.events.put(("status", "Model tayyor!"))
            self.root.after(0, self._start_voice)
        except Exception as e:
            self.events.put(("bot", "Modelni yuklab bo'lmadi (%s). Internetni tekshiring yoki README'dagi qo'lda o'rnatish yo'lini ko'ring." % e))
            self.events.put(("status", "Matn rejimi"))

    def _start_voice(self):
        if self.assistant.start_listening():
            self.status.configure(text=self.assistant.idle_status())

    # --- Buttons ----------------------------------------------------------------
    def on_send(self):
        text = self.entry.get().strip()
        if text:
            self.entry.delete(0, "end")
            self.assistant.handle(text)

    def on_mic(self):
        if self.assistant.listener:
            self.assistant.wake()
        else:
            self._startup_voice_hint()

    def _startup_voice_hint(self):
        self.add("bot", "Mikrofon hali tayyor emas. Model yuklanganini tekshiring.")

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
