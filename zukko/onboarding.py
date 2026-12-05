"""First-run welcome guide: language, microphone, speech model, voice, how-to.

Shown once (until config "onboarded" is true). Every step can be skipped,
and nothing here is required: Zukko always works in text mode.
"""

from __future__ import annotations

import array
import platform
import threading
import time
import tkinter as tk
from pathlib import Path

from . import NAME, config
from .typography import F, M
from .i18n import LANGS, raw, set_lang, t
from .listener import deps_ok, download_model, import_from_downloads, model_ready
from .speaker import Speaker
from .widgets import C, FlatButton, draw_icon, progress_bar

ASSETS = Path(__file__).resolve().parent / "assets"
OS = platform.system()
STEPS = ["welcome", "mic", "model", "voice", "howto", "done"]


def _os_key() -> str:
    return {"Darwin": "mac", "Windows": "win"}.get(OS, "linux")


class Onboarding:
    def __init__(self, cfg: dict, root=None):
        self.cfg = cfg
        self.root = root or tk.Tk()
        from .typography import init as _init_type
        _init_type(self.root)
        self.root.title(NAME)
        self.root.geometry("560x620")
        self.root.resizable(False, False)
        self.root.configure(bg=C["bg"])
        try:
            self._icon = tk.PhotoImage(file=str(ASSETS / "icon-64.png"))
            if self.root.tk.call("tk", "windowingsystem") != "aqua":
                self.root.iconphoto(True, self._icon)
            self._logo = tk.PhotoImage(file=str(ASSETS / "icon-128.png"))
        except tk.TclError:
            self._logo = None
        self.step = 0
        self.finished = False
        self._mic_level = None
        self._dl = None
        self.root.protocol("WM_DELETE_WINDOW", self.finish)
        self.render()

    # --- Frame ------------------------------------------------------------------
    def render(self):
        for w in self.root.winfo_children():
            w.destroy()
        name = STEPS[self.step]

        dots = tk.Canvas(self.root, width=len(STEPS) * 22, height=12, bg=C["bg"], highlightthickness=0)
        for i in range(len(STEPS)):
            color = C["accent"] if i == self.step else (C["user"] if i < self.step else C["line"])
            w = 16 if i == self.step else 8
            x = i * 22 + (8 - w // 2) + 4
            dots.create_rectangle(x, 2, x + w, 10, fill=color, outline="")
        dots.pack(pady=(22, 0))

        self.body = tk.Frame(self.root, bg=C["bg"])
        self.body.pack(fill="both", expand=True, padx=40)
        getattr(self, "_step_" + name)()

        nav = tk.Frame(self.root, bg=C["bg"])
        nav.pack(fill="x", side="bottom", padx=30, pady=24)
        if 0 < self.step < len(STEPS) - 1:
            FlatButton(nav, t("ob_back"), self.back, kind="ghost").pack(side="left")
        if self.step == 0:
            FlatButton(nav, t("ob_start") + "  →", self.next).pack(side="right")
        elif self.step == len(STEPS) - 1:
            FlatButton(nav, t("ob_finish") + "  →", self.finish).pack(side="right")
        else:
            FlatButton(nav, t("ob_next") + "  →", self.next).pack(side="right")
            if name in ("mic", "model", "voice"):
                FlatButton(nav, t("ob_skip"), self.next, kind="ghost").pack(side="right", padx=8)

    def _header(self, icon: str, title: str, text: str):
        if icon == "logo" and self._logo:
            tk.Label(self.body, image=self._logo, bg=C["bg"]).pack(pady=(26, 10))
        else:
            cv = tk.Canvas(self.body, width=120, height=120, bg=C["bg"], highlightthickness=0)
            draw_icon(cv, "check" if icon == "logo" else icon, 60, 60)
            cv.pack(pady=(26, 10))
        tk.Label(self.body, text=title, font=F("display", "bold"), fg=C["text"], bg=C["bg"]).pack()
        tk.Label(self.body, text=text, font=F("body"), fg=C["muted"], bg=C["bg"],
                 justify="center", wraplength=460).pack(pady=(8, 18))

    def _status(self, text="", color=None):
        lbl = tk.Label(self.body, text=text, font=F("body"), fg=color or C["accent"], bg=C["bg"],
                       wraplength=460, justify="center")
        lbl.pack(pady=(12, 0))
        return lbl

    # --- Steps ------------------------------------------------------------------
    def _step_welcome(self):
        self._header("logo", t("ob_welcome_title"), t("ob_welcome_text"))
        tk.Label(self.body, text=t("ob_lang"), font=F("small"), fg=C["muted"], bg=C["bg"]).pack()
        row = tk.Frame(self.body, bg=C["bg"])
        row.pack(pady=8)
        for code, label in LANGS.items():
            kind = "primary" if self.cfg.get("language", "uz") == code else "secondary"
            FlatButton(row, label, lambda c=code: self.set_language(c), kind=kind, padx=22).pack(side="left", padx=6)

    def _step_mic(self):
        self._header("mic", t("ob_mic_title"), t("ob_mic_text"))
        if not deps_ok():
            self._status(t("ob_mic_missing"), C["gold"])
            return
        self.mic_bar = progress_bar(self.body)
        self.mic_bar.pack(pady=(4, 10))
        self.mic_btn = FlatButton(self.body, t("ob_mic_test"), self.test_mic, kind="secondary")
        self.mic_btn.pack()
        self.mic_status = self._status()
        self.mic_help = tk.Label(self.body, text="", font=F("small"), fg=C["muted"], bg=C["bg"], wraplength=460)
        self.mic_help.pack(pady=(6, 0))

    def _step_model(self):
        self._header("download", t("ob_model_title"), t("ob_model_text", size=config.model_size(self.cfg)))
        if not deps_ok():
            self._status(t("ob_mic_missing"), C["gold"])
            return
        if model_ready(self.cfg):
            self._status(t("ob_model_ready"))
            return
        self.dl_bar = progress_bar(self.body)
        self.dl_bar.pack(pady=(4, 10))
        self.dl_btn = FlatButton(self.body, t("ob_model_dl"), self.download, kind="secondary")
        self.dl_btn.pack()
        self.dl_status = self._status()
        if self._dl is not None:  # download already running from before "Back"
            self.dl_btn.set_enabled(False)

    def _step_voice(self):
        self._header("speaker", t("ob_voice_title"), t("ob_voice_text"))
        self.speaker = Speaker(self.cfg)
        if not self.speaker.available:
            self._status(t("ob_voice_missing"), C["gold"])
            FlatButton(self.body, t("ob_voice_help_" + _os_key()), None, kind="secondary",
                       font=M("small"), padx=14, pady=6).pack(pady=8)
            return
        FlatButton(self.body, t("ob_voice_test"), self.test_voice, kind="secondary").pack()
        self.voice_status = self._status()

    def _step_howto(self):
        self._header("chat", t("ob_howto_title"), t("ob_howto_text"))
        for ex in raw("ob_howto_examples"):
            FlatButton(self.body, "“%s”" % ex, None, kind="secondary", font=F("body", "bold"),
                       padx=14, pady=4).pack(pady=3)

    def _step_done(self):
        self._header("logo", t("ob_done_title"), t("ob_done_text"))

    # --- Actions ------------------------------------------------------------------
    def set_language(self, code: str):
        self.cfg["language"] = code
        set_lang(code)
        config.save(self.cfg)
        self.render()

    def test_mic(self):
        self.mic_btn.set_enabled(False)
        self.mic_status.configure(text=t("ob_mic_say"), fg=C["accent"])
        self.mic_help.configure(text="")
        self._mic_level = 0.0
        self._mic_result = None

        def worker():
            try:
                import sounddevice as sd
                peak = 0
                with sd.RawInputStream(samplerate=16000, channels=1, dtype="int16", blocksize=1600) as stream:
                    end = time.time() + 3
                    while time.time() < end:
                        data, _ = stream.read(1600)
                        samples = array.array("h", bytes(data))
                        level = max(abs(min(samples)), max(samples)) / 32768.0 if samples else 0
                        peak = max(peak, level)
                        self._mic_level = level
                self._mic_result = "ok" if peak > 0.05 else "quiet"
            except Exception:
                self._mic_result = "fail"

        threading.Thread(target=worker, daemon=True).start()
        self._poll_mic()

    def _poll_mic(self):
        if not self.body.winfo_exists() or STEPS[self.step] != "mic":
            return
        self.mic_bar.set_value(min(1.0, (self._mic_level or 0) * 3))
        if self._mic_result is None:
            self.root.after(60, self._poll_mic)
            return
        self.mic_btn.set_enabled(True)
        if self._mic_result == "ok":
            self.mic_status.configure(text=t("ob_mic_ok"), fg=C["accent"])
        else:
            self.mic_status.configure(text=t("ob_mic_quiet" if self._mic_result == "quiet" else "ob_mic_fail"), fg=C["gold"])
            self.mic_help.configure(text=t("ob_mic_help_" + _os_key()))

    def download(self):
        self.dl_btn.set_enabled(False)
        self._dl = {"p": 0, "done": False, "err": None}
        state = self._dl

        def worker():
            try:
                download_model(lambda p: state.__setitem__("p", p), self.cfg)
            except Exception as e:
                state["err"] = str(e)
            state["done"] = True

        threading.Thread(target=worker, daemon=True).start()
        self._poll_dl()

    def _poll_dl(self):
        state = self._dl
        if state is None:
            return
        on_page = self.body.winfo_exists() and STEPS[self.step] == "model" and hasattr(self, "dl_bar") and self.dl_bar.winfo_exists()
        if on_page:
            self.dl_bar.set_value(state["p"] / 100.0)
            self.dl_status.configure(text="%d%%" % state["p"])
        if not state["done"]:
            self.root.after(150, self._poll_dl)
            return
        self._dl = None
        if on_page:
            if state["err"]:
                self.dl_status.configure(text=t("ob_model_fail", e=state["err"])[:160], fg=C["gold"])
                self.dl_btn.set_enabled(True)
                self._manual_options()
            else:
                self.dl_status.configure(text=t("ob_model_ready"), fg=C["accent"])

    def _manual_options(self):
        """Plan B: let the browser download the model, then import it."""
        import webbrowser
        if getattr(self, "_manual_shown", False) and self._manual_row.winfo_exists():
            return
        self._manual_shown = True
        self._manual_row = tk.Frame(self.body, bg=C["bg"])
        self._manual_row.pack(pady=(10, 0))
        FlatButton(self._manual_row, t("ob_model_manual"), lambda: webbrowser.open(config.model_url(self.cfg)),
                   kind="secondary", font=F("small", "bold")).pack(side="left", padx=4)
        FlatButton(self._manual_row, t("ob_model_check"), self._check_manual,
                   font=F("small", "bold")).pack(side="left", padx=4)
        tk.Label(self.body, text=t("ob_model_manual_hint"), font=F("small"), fg=C["muted"],
                 bg=C["bg"], wraplength=460).pack(pady=(6, 0))

    def _check_manual(self):
        if import_from_downloads(self.cfg):
            self.dl_bar.set_value(1)
            self.dl_status.configure(text=t("ob_model_ready"), fg=C["accent"])
        else:
            self.dl_status.configure(text=t("ob_model_notfound"), fg=C["gold"])

    def test_voice(self):
        def worker():
            self.speaker.speak(t("ob_voice_line"))
        threading.Thread(target=worker, daemon=True).start()
        self.voice_status.configure(text=t("ob_voice_ok"))

    def next(self):
        if self.step < len(STEPS) - 1:
            self.step += 1
            self.render()

    def back(self):
        if self.step > 0:
            self.step -= 1
            self.render()

    def finish(self):
        self.cfg["onboarded"] = True
        config.save(self.cfg)
        self.finished = True
        self.root.destroy()

    def run(self):
        self.root.mainloop()
        return self.finished


def run(cfg: dict) -> None:
    Onboarding(cfg).run()
