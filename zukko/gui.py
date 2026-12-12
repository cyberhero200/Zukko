"""Zukko window. Plain tkinter (ships with Python) — light enough for old PCs."""

from __future__ import annotations

import queue
import threading
import time
import tkinter as tk
import tkinter.font as tkfont
from pathlib import Path
from tkinter import messagebox

from . import NAME, VERSION, config
from .typography import F, M
from .assistant import Assistant
from .i18n import LANGS, set_lang, t
from .listener import deps_ok, download_model, model_ready
from . import updater
from .widgets import C, ChatView, FlatButton, IconButton, RoundEntry, progress_bar

ASSETS = Path(__file__).resolve().parent / "assets"
OS = __import__("platform").system()


class App:
    def __init__(self, cfg: dict):
        self.cfg = cfg
        self.events = queue.Queue()
        self.root = tk.Tk()
        from .typography import init as _init_type
        _init_type(self.root)
        self.root.geometry("1060x720")
        self.root.minsize(400, 520)
        self.root.configure(bg=C["bg"])
        self._set_icon()
        from .safety import tk_errors
        tk_errors(self.root)
        self.glass = self._setup_glass()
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
            if self.root.tk.call("tk", "windowingsystem") != "aqua":
                self.root.iconphoto(True, self._icon)
            ico = ASSETS / "zukko.ico"
            if ico.exists() and self.root.tk.call("tk", "windowingsystem") == "win32":
                self.root.iconbitmap(default=str(ico))
        except tk.TclError:
            pass

    def _check(self, parent, var, command):
        return tk.Checkbutton(parent, variable=var, command=command, font=F("small"), fg=C["muted"], bg=C["bg"],
                              selectcolor=C["panel"], activebackground=C["bg"], activeforeground=C["text"], bd=0)

    def _setup_glass(self):
        """macOS: Liquid Glass (macOS 26) / frosted glass behind the window. False elsewhere."""
        if OS != "Darwin" or not self.cfg.get("glass", True) or self.cfg.get("_safe_mode"):
            return False
        try:
            from .mac_glass import WindowGlass
            self._glass = WindowGlass(self.root)
            return True
        except Exception:
            try:
                self.root.wm_attributes("-transparent", False)
                self.root.configure(bg=C["bg"])
            except tk.TclError:
                pass
            return False

    def gbg(self, solid):
        """Background for a container: see-through glass on macOS, the solid colour elsewhere."""
        return "systemTransparent" if self.glass else solid

    def _build(self):
        hb = self.gbg(C["panel"])
        head = tk.Frame(self.root, bg=hb, padx=16, pady=12)
        head.pack(fill="x")
        try:
            self._logo = tk.PhotoImage(file=str(ASSETS / "icon-40.png"))
            tk.Label(head, image=self._logo, bg=hb).pack(side="left")
        except tk.TclError:
            pass
        titles = tk.Frame(head, bg=hb)
        titles.pack(side="left", padx=12)
        tk.Label(titles, text=self.name, font=F("title", "bold"), fg=C["text"], bg=hb).pack(anchor="w")
        self.status = tk.Label(titles, text="", font=F("small"), fg=C["accent"], bg=hb)
        self.status.pack(anchor="w")
        right = tk.Frame(head, bg=hb)
        right.pack(side="right")
        self.settings_btn = IconButton(right, "gear", lambda: self.open_settings(), size=36, kind="ghost")
        self.settings_btn.pack(side="right", padx=(6, 0))
        self.panel_btn = IconButton(right, "panel", lambda: self.toggle_dashboard(), size=36, kind="ghost")
        self.panel_btn.pack(side="right", padx=(6, 0))
        self.orb_btn = IconButton(right, "orb", lambda: self.to_orb(), size=36, kind="ghost")
        self.orb_btn.pack(side="right")
        self.lang_var = tk.StringVar(value=LANGS.get(self.cfg.get("language", "uz"), LANGS["uz"]))
        self.wake_var = tk.BooleanVar(value=self.cfg.get("listen_mode", "wake") == "wake")
        self.voice_var = tk.BooleanVar(value=self.cfg.get("speak", True))

        gb = self.gbg(C["bg"])
        body = tk.Frame(self.root, bg=gb)
        self.dash_holder = tk.Frame(body, bg=C["bg"], padx=12, pady=12)
        self.chat = ChatView(body, F("lead") if F("body")[1] < 12 else F("body"), F("small"), t("ui_you"), self.name,
                             bg=gb)
        self.chat.pack(side="left", fill="both", expand=True)
        self.dashboard = None

        self.partial = tk.Label(self.root, text="", font=F("body", "italic"), fg=C["muted"], bg=gb, anchor="w", padx=18)
        bar = tk.Frame(self.root, bg=gb, padx=14, pady=14)
        bar.pack(side="bottom", fill="x")
        self.partial.pack(side="bottom", fill="x")
        body.pack(fill="both", expand=True)
        self.mic = IconButton(bar, "mic", self.on_mic, size=44)
        self.mic_enabled = True
        self.mic.pack(side="left")
        self.entry_box = RoundEntry(bar, width=300, height=44, font=F("lead") if F("body")[1] < 12 else F("body"), placeholder="")
        self.entry_box.pack(side="left", fill="x", expand=True, padx=10)
        self.entry = self.entry_box.entry
        self.entry.bind("<Return>", lambda e: self.on_send())
        self.entry.bind("<Up>", self._history_prev)
        IconButton(bar, "send", self.on_send, size=44, kind="secondary").pack(side="left")

        self.root.bind("<Control-space>", lambda e: self.on_mic())
        self.entry.focus_set()
        self._sent = []
        self._pending_update = None
        self.orb = None
        self.island = None

    def _retranslate(self):
        self.root.title(t("ui_title", name=self.name))
        if self.entry_box._ph_on:
            self.entry.delete(0, "end")
            self.entry_box._ph_on = False
        self.entry_box.placeholder = t("orb_hint")
        self.entry_box._placeholder()
        self.chat.you_label = t("ui_you")
        self.status.configure(text=self.assistant.idle_status())

    # --- Chat -------------------------------------------------------------------
    def add(self, who: str, text: str):
        if text:
            self.chat.add(who, _bmp(text))

    def _pump(self):
        try:
            while True:
                kind, text = self.events.get_nowait()
                if kind == "file":
                    self._pending_file = text
                    continue
                if kind == "bot" and self.island is not None and self.cfg.get("notch", True) \
                        and (not self.root.winfo_viewable() or self.island.mode == "hub"):
                    path, self._pending_file = getattr(self, "_pending_file", None), None
                    action = None
                    if path:
                        from .studio import open_path
                        action = (t("notch_open"), lambda p=path: open_path(p))
                    try:
                        self.island.show(text, action)
                    except Exception:
                        pass
                if kind in ("user", "bot"):
                    self.add(kind, text)
                    if kind == "bot" and self.dashboard is not None:
                        self.dashboard.refresh_memory()
                    if self.orb:
                        self.orb.on_message(kind, text)
                elif kind == "partial":
                    self.partial.configure(text=("… " + text) if text else "")
                    if self.orb:
                        self.orb.on_partial(text)
                    elif self.island_primary() and text:
                        self.island.partial(text)
                elif kind == "status":
                    self.status.configure(text=text)
                elif kind == "open_settings":
                    self.open_settings()
                elif kind == "hotkey_dictate":
                    self.assistant.start_dictation()
                elif kind == "hotkey_screen":
                    self.pick_region()
                elif kind == "feedback":
                    self.open_feedback()
                elif kind == "point":
                    from .region import PointAt
                    fx, fy, label = text.split("|", 2)
                    PointAt(self.root, float(fx) * self.root.winfo_screenwidth(),
                            float(fy) * self.root.winfo_screenheight(), label)
                elif kind == "routine":
                    import re as _re
                    from .intents import parse as _parse
                    if _re.search(r"\beslat\w*", text.lower()) and _parse(text).name in ("unknown", "open_unknown"):
                        what = _re.sub(r"\s*\beslat\w*", "", text).strip() or text
                        self.assistant._notify_async(t("remind_now", text=what))
                    else:
                        self.assistant.handle(text)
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
                elif kind == "vision":
                    self.toggle_vision(text == "on")
                elif kind == "wake":
                    if self.orb:
                        self.orb._layout(force=True)
                elif kind == "restart_voice":
                    if self.assistant.listener and not self.assistant.speaking:
                        self.assistant.stop_listening()
                        self.root.after(600, self._start_voice)
                elif kind == "vision_ready":
                    if text:
                        self.toggle_vision(True)
                    else:
                        self.assistant._notify_async(t("vis_unavailable"))
                elif kind == "update_found":
                    if not getattr(self, "_update_dialog_open", False):
                        self._show_update(self._pending_update, ready=(text == "ready"))
                elif kind == "exit":
                    self.root.after(400, self.close)
        except queue.Empty:
            pass
        self.root.after(50, self._pump)

    # --- Startup: voice model -----------------------------------------------------
    def _startup(self):
        self.add("bot", t("ui_hello", name=self.name))
        if self.cfg.get("_safe_mode"):
            self.add("bot", t("safe_mode"))
        self.start_island()
        mode = self.cfg.get("ui_mode", "notch")
        if mode == "orb" or (mode == "notch" and self.island is None):
            self.start_orb()
        elif mode == "notch":
            self.root.withdraw()
            self.root.after(900, lambda: self.island and self.island.show(t("orb_ready")))
        self.hud = None
        self.vision = None
        if self.cfg.get("hud", True):
            self.start_hud()
        if not self.assistant.speaker.available:
            self.add("bot", t("ui_no_tts"))
        self._prepare_voice()
        self.start_routines()
        self.start_phone()
        if self.cfg.get("auto_update", True):
            self.root.after(4000, self.check_updates)
            self.root.after(6 * 3600 * 1000, self._periodic_update_check)
        if self.cfg.get("last_version") and self.cfg.get("last_version") != VERSION:
            self.root.after(1500, lambda: self.assistant._notify_async(t("up_done", v=VERSION)))
        if self.cfg.get("last_version") != VERSION:
            self.cfg["last_version"] = VERSION
            config.save(self.cfg)
        self.start_hotkeys()
        self.start_monitor()
        self.root.after(2500, self.greet_once_a_day)
        if self.cfg.get("dashboard", True) and self.root.winfo_screenwidth() >= 1100:
            self.toggle_dashboard(True)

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

    # --- Zukko OS panel, STOP, proactive alerts ------------------------------------
    def toggle_dashboard(self, show=None):
        visible = self.dashboard is not None and self.dash_holder.winfo_ismapped()
        show = (not visible) if show is None else show
        if show:
            if self.dashboard is None:
                from .dashboard import Dashboard
                try:
                    self.dashboard = Dashboard(self.dash_holder, self)
                    self.dashboard.pack(fill="y", expand=True)
                except Exception as e:
                    from .safety import log
                    log("dashboard failed: %s" % e)
                    self.dashboard = None
                    return
            self.dash_holder.pack(side="right", fill="y", before=self.chat)
        elif visible:
            self.dash_holder.pack_forget()
        self.cfg["dashboard"] = bool(show)

    def start_hud(self):
        if getattr(self, "hud", None):
            return
        try:
            from .hud import HUD
            self.hud = HUD(self)
        except Exception as e:
            from .safety import log
            log("HUD failed: %s" % e)
            self.hud = None

    def stop_hud(self):
        if getattr(self, "hud", None):
            self.hud.destroy()
            self.hud = None

    def pick_region(self):
        """Circle part of the screen, then ask about it (needs an AI brain that can see)."""
        from . import power
        from .region import RegionPicker
        if not self.assistant.brain.ai.enabled:
            self.assistant._notify_async(t("screen_need_ai"))
            return

        def done(box):
            png = power.grab(box)
            if not png:
                self.assistant._notify_async(t("screenshot_fail"))
                return
            self.assistant.ask_about_region(png)
            if self.orb:
                self.orb.open_card()
        RegionPicker(self.root, done)

    def open_feedback(self):
        """A prefilled GitHub issue (nothing is sent until the user submits it)."""
        import platform
        import urllib.parse
        import webbrowser
        body = ("**What happened?**\n\n\n**What did you expect?**\n\n\n---\nZukko %s · %s %s · Python %s"
                % (VERSION, platform.system(), platform.release(), platform.python_version()))
        webbrowser.open("https://github.com/cyberhero200/zukko/issues/new?" +
                        urllib.parse.urlencode({"title": "[Feedback] ", "body": body}))

    def start_routines(self):
        from .routines import Scheduler
        self.scheduler = Scheduler(self.cfg, lambda ask: self.events.put(("routine", ask)),
                                   announce=lambda item, mins: self.assistant._notify_async(
                                       t("remind_now", text=item["text"]) if item.get("kind") == "reminder" else
                                       t("pl_event_soon", what=item["text"], m=mins) if mins else
                                       t("pl_event_now", what=item["text"])))
        self.scheduler.start()

    def toggle_vision(self, on=None):
        """Zukko Vision: camera mode with face + hand gestures (loaded only when switched on)."""
        from . import vision
        if on is None:
            on = self.vision is None
        if not on:
            if self.vision:
                self.vision.close()
            return
        if self.vision:
            self.vision.win.lift()
            return
        if not vision.deps_ok():
            self.assistant._notify_async(t("vis_unavailable"))
            return

        def prepare():
            try:
                ok = vision.ensure_models(lambda name: self.events.put(("status", t("vis_loading"))))
            except Exception:
                ok = False
            self.events.put(("vision_ready", "1" if ok else ""))
        if vision.model_path("hand_landmarker.task") and vision.model_path("face_landmarker.task"):
            self.vision = vision.VisionWindow(self)
            self.assistant._notify_async(t("vis_on"))
        else:
            threading.Thread(target=prepare, daemon=True).start()

    def emergency_stop(self):
        self.assistant.stop_all()
        self.add("bot", t("stopped"))
        if self.orb:
            self.orb.on_message("bot", t("stopped"))

    def start_monitor(self):
        """Proactive but polite: low battery / low disk alerts, at most once per hour each."""
        self._alerted = {}

        def check():
            try:
                import psutil
                now = time.time()
                b = psutil.sensors_battery() if hasattr(psutil, "sensors_battery") else None
                if b and not b.power_plugged and b.percent <= 15 and now - self._alerted.get("bat", 0) > 3600:
                    self._alerted["bat"] = now
                    self.assistant._notify_async(t("alert_battery", p=int(b.percent)))
                du = psutil.disk_usage(str(Path.home()))
                if du.free < 3 * 1024 ** 3 and now - self._alerted.get("disk", 0) > 3600 * 6:
                    self._alerted["disk"] = now
                    from .skills import _human_size
                    self.assistant._notify_async(t("alert_disk", free=_human_size(du.free)))
            except Exception:
                pass
            self.root.after(120000, check)

        self.root.after(30000, check)

    def greet_once_a_day(self):
        import datetime as _dt
        today = _dt.date.today().isoformat()
        if self.cfg.get("last_greet") == today or self.cfg.get("_safe_mode"):
            return
        self.cfg["last_greet"] = today
        config.save(self.cfg)
        name = self.assistant.brain.memory.name
        hour = _dt.datetime.now().hour
        key = "good_morning" if hour < 12 else ("good_evening" if hour >= 18 else None)
        if key:
            from .skills import Skills
            date = Skills(self.cfg).date().replace("Bugun ", "").rstrip(".")
            self.assistant._notify_async(t(key, user=(", " + name) if name else "", date=date))

    # --- Shortcuts & settings -------------------------------------------------------
    def start_hotkeys(self):
        from .hotkeys import Hotkeys
        if getattr(self, "hotkeys", None):
            self.hotkeys.stop()
        self.hotkeys = Hotkeys(self.cfg, lambda: self.events.put(("hotkey_voice", "")),
                               lambda: self.events.put(("hotkey_type", "")),
                               lambda: self.events.put(("hotkey_dictate", "")),
                               lambda: self.events.put(("hotkey_screen", "")))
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
        elif cfg.get("ui_mode") in ("window", "notch") and self.orb:
            self.orb.win.destroy()
            self.orb = None
            if cfg.get("ui_mode") == "window":
                self.show_window()
        if self.orb:
            self.orb.animate = cfg.get("animations", True)
            self.orb._layout(force=True)
        if self.island is not None:
            self.island.animate = cfg.get("animations", True)
        if (cfg.get("phone_link"), cfg.get("phone_pin")) != (old.get("phone_link"), old.get("phone_pin")):
            self.stop_phone()
            self.start_phone()
        if cfg.get("hud", True):
            self.start_hud()
        else:
            self.stop_hud()
        self.add("bot", t("set_saved"))
        if self.orb:
            self.orb.on_message("bot", t("set_saved"))

    # --- Island (answers from the notch) and phone link ----------------------------
    def start_island(self):
        if self.island is not None or self.cfg.get("_safe_mode"):
            return
        try:
            from .notch import Island
            self.island = Island(self)
        except Exception as e:  # the app works without it
            self.island = None
            self.add("bot", "Notch: %s" % e)

    def island_primary(self) -> bool:
        """Zukko lives in the notch (no orb): the island shows listening, thinking and answers."""
        return self.island is not None and self.orb is None and self.cfg.get("notch", True) \
            and self.cfg.get("ui_mode", "notch") == "notch"

    def start_phone(self):
        if not self.cfg.get("phone_link"):
            return
        try:
            from . import phone
            self.phone = phone.PhoneLink(self.cfg, self.assistant)
            url = self.phone.start()
            self.add("bot", t("phone_started", url=url, pin=self.cfg.get("phone_pin", "")))
        except Exception as e:
            self.phone = None
            self.add("bot", t("phone_failed", e=e))

    def stop_phone(self):
        if getattr(self, "phone", None):
            self.phone.stop()
            self.phone = None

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
        if getattr(self, "hud", None):
            for c in self.hud.corners:
                try:
                    c.win.lower(self.root)
                except tk.TclError:
                    pass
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
        """Automatic mode: the new version downloads quietly (verified), then one button installs it."""
        def worker():
            up = updater.check()
            if up and (manual or up.version != self.cfg.get("skip_version")):
                self._pending_update = up
                quiet = (not manual and self.cfg.get("auto_update", True) and updater.frozen() and up.url)
                if quiet:
                    def done(path, err):
                        if path:
                            self.events.put(("update_found", "ready"))
                        else:   # quiet download failed: just offer it, the dialog retries
                            self.events.put(("update_found", ""))
                    updater.download_in_background(up, done)
                    return
                if manual:
                    self.events.put(("bot", t("up_found", v=up.version)))
                self.events.put(("update_found", ""))
            elif manual:
                self.events.put(("bot", t("up_latest", v=VERSION) if up is None and self._online() else t("up_offline")))
        threading.Thread(target=worker, daemon=True).start()

    def _periodic_update_check(self):
        if self.cfg.get("auto_update", True) and not getattr(self, "_update_dialog_open", False):
            self.check_updates()
        self.root.after(6 * 3600 * 1000, self._periodic_update_check)

    @staticmethod
    def _online() -> bool:
        try:
            import socket
            socket.create_connection(("api.github.com", 443), timeout=4).close()
            return True
        except OSError:
            return False

    def _show_update(self, up, ready=False):
        self._update_dialog_open = True
        UpdateDialog(self, up, ready=ready)

    def _start_voice(self):
        if self.assistant.start_listening():
            self.status.configure(text=self.assistant.idle_status())
            self._fetch_second_language()
            self.root.after(20000, self._fetch_whisper)

    def _fetch_whisper(self):
        """Accurate Uzbek recognition: download once in the background on computers with ≥ 6 GB RAM."""
        from . import whisper_stt
        if (self.cfg.get("stt_engine", "auto") != "auto" or whisper_stt.ready() or not whisper_stt.deps_ok()
                or not whisper_stt.recommended() or getattr(self, "_fetching_whisper", False)):
            return
        self._fetching_whisper = True

        def work():
            try:
                whisper_stt.download()
                self.events.put(("status", t("stt_ready")))
            except Exception:
                pass
            finally:
                self._fetching_whisper = False
        threading.Thread(target=work, daemon=True).start()

    def _fetch_second_language(self):
        """Bilingual hearing: quietly download the other language's small model (~40-50 MB) once."""
        if not self.cfg.get("bilingual", True) or getattr(self, "_fetching_other", False):
            return
        other = {"language": "en" if self.cfg.get("language", "uz") == "uz" else "uz"}
        if model_ready(other):
            return
        self._fetching_other = True

        def work():
            try:
                download_model(None, other)
            except Exception:
                return
            finally:
                self._fetching_other = False
            if model_ready(other):
                self.events.put(("restart_voice", ""))
        threading.Thread(target=work, daemon=True).start()

    # --- Controls ---------------------------------------------------------------
    def on_send(self):
        text = self.entry_box.get().strip()
        if text:
            self._sent.append(text)
            self.entry_box.delete_text()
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
        if getattr(self, "vision", None):
            self.vision.close()
        self.stop_hud()
        if self.orb:
            try:
                self.orb.win.destroy()
            except tk.TclError:
                pass
        self.assistant.shutdown()
        self.root.destroy()

    def run(self):
        self.root.mainloop()


def _float_window(w, root):
    """Show a dialog even while the main window is hidden behind the orb."""
    try:
        if root.winfo_viewable():
            w.transient(root)
        else:
            w.wm_attributes("-topmost", True)
            w.after(1500, lambda: w.winfo_exists() and w.wm_attributes("-topmost", False))
    except tk.TclError:
        pass
    w.lift()


def _bmp(text: str) -> str:
    """Older Tk versions crash on emoji outside the Basic Multilingual Plane."""
    import re
    return re.sub("[^\u0000-\uffff]", "", text or "").replace("  ", " ")


class UpdateDialog:
    """macOS-style update window: app icon on the left; on the right the headline, short notes,
    then a progress bar with "27,3 MB / 37,4 MB" and Cancel while downloading."""

    W = 520

    def __init__(self, app: "App", up, ready=False):
        self.app, self.up, self.ready = app, up, ready
        self.cancelled = False
        w = self.win = tk.Toplevel(app.root)
        w.protocol("WM_DELETE_WINDOW", self.later)
        w.title(t("up_win_title"))
        w.configure(bg=C["panel"])
        w.resizable(False, False)
        _float_window(w, app.root)
        pb = C["panel"]
        if getattr(app, "glass", False):
            try:
                from .mac_glass import WindowGlass
                self._glass = WindowGlass(w, "zukko-glass-update")
                pb = "systemTransparent"
            except Exception:
                pass
        body = tk.Frame(w, bg=pb)
        body.pack(fill="both", expand=True, padx=24, pady=22)
        try:
            self._img = tk.PhotoImage(file=str(ASSETS / "icon-128.png")).subsample(2, 2)
            tk.Label(body, image=self._img, bg=pb).pack(side="left", anchor="n", padx=(0, 20))
        except tk.TclError:
            pass
        col = self.col = tk.Frame(body, bg=pb)
        col.pack(side="left", fill="both", expand=True)
        self.head = tk.Label(col, text=t("up_ready_title") if ready else t("up_head", v=up.version),
                             font=F("title", "bold"), fg=C["text"], bg=pb, anchor="w", justify="left")
        self.head.pack(anchor="w")
        self.sub = tk.Label(col, text=t("up_ready_text", new=up.version) if ready else t("up_text", new=up.version, old=VERSION),
                            font=F("small"), fg=C["muted"], bg=pb, justify="left", wraplength=360, anchor="w")
        self.sub.pack(anchor="w", pady=(4, 0))
        notes = [l.strip(" -*").replace("**", "").replace("`", "") for l in up.notes.splitlines()
                 if l.strip().startswith(("-", "*"))][:4]
        notes = [_bmp(n) for n in notes if n]
        self.notes = None
        if notes and not ready:
            text = "\n".join("•  " + (n if len(n) < 110 else n[:107] + "…") for n in notes)
            self.notes = tk.Label(col, text=text, font=F("small"), fg=C["text"], bg=pb, justify="left",
                                  wraplength=360, anchor="w")
            self.notes.pack(anchor="w", pady=(10, 0))
        self.bar = progress_bar(col, width=360, height=8)
        self.prog = tk.Frame(col, bg=pb)
        self.status = tk.Label(self.prog, text="", font=F("body"), fg=C["text"], bg=pb, anchor="w")
        self.buttons = tk.Frame(col, bg=pb)
        self.buttons.pack(fill="x", pady=(16, 0))
        can_auto = bool(up.url) and updater.frozen()
        if can_auto:
            FlatButton(self.buttons, t("up_restart") if ready else t("up_yes"), self.go,
                       font=F("body", "bold"), padx=16, pady=7).pack(side="right")
        else:
            FlatButton(self.buttons, t("up_page"), self.open_page, font=F("body", "bold"), padx=16, pady=7).pack(side="right")
        FlatButton(self.buttons, t("up_later"), self.later, kind="secondary", font=F("body"), padx=14, pady=7).pack(side="right", padx=8)
        FlatButton(self.buttons, t("up_skip"), self.skip, kind="ghost", font=F("small")).pack(side="left")
        self.safe = tk.Label(w, text=t("up_safe"), font=F("caption"), fg=C["muted"],
                             bg=pb, wraplength=self.W - 48, justify="left")
        self.safe.pack(anchor="w", padx=24, pady=(0, 14))
        if not can_auto:
            self.sub.configure(text=t("up_source") if not updater.frozen() else t("up_manual"))
        w.update_idletasks()
        x = (w.winfo_screenwidth() - max(self.W, w.winfo_width())) // 2
        w.geometry("+%d+%d" % (max(0, x), 140))
        w.lift()
        w.focus_force()

    def _closed(self):
        self.app._update_dialog_open = False
        try:
            self.win.destroy()
        except tk.TclError:
            pass

    def later(self):
        self.cancelled = True
        self._closed()

    def open_page(self):
        import webbrowser
        webbrowser.open(updater.PAGE)
        self._closed()

    def skip(self):
        self.app.cfg["skip_version"] = self.up.version
        config.save(self.app.cfg)
        self._closed()

    def _downloading_layout(self):
        self.win.title(t("up_updating_title"))
        self.head.configure(text=t("up_downloading_head"))
        for wdg in (self.sub, self.notes):
            if wdg is not None:
                wdg.pack_forget()
        for child in self.buttons.winfo_children():
            child.destroy()
        self.buttons.pack_forget()
        self.bar.pack(anchor="w", pady=(14, 10))
        self.prog.pack(fill="x")
        self.status.pack(side="left")
        self.cancel_btn = FlatButton(self.prog, t("up_cancel"), self.cancel, kind="secondary",
                                     font=F("body"), padx=18, pady=7)
        self.cancel_btn.pack(side="right")

    def cancel(self):
        self.cancelled = True
        self._closed()

    def go(self):
        self.cancelled = False
        self._downloading_layout()
        self.state = {"p": 0, "path": None, "err": None}

        def worker():
            try:
                self.state["path"] = updater.download(self.up, lambda p: self.state.__setitem__("p", p),
                                                      cancel=lambda: self.cancelled)
            except Exception as e:
                self.state["err"] = str(e)
        threading.Thread(target=worker, daemon=True).start()
        self._poll()

    @staticmethod
    def _mb(n):
        return ("%.1f" % (n / 1048576.0)).replace(".", ",")

    def _poll(self):
        if self.cancelled:
            return
        st = self.state
        try:
            self.bar.set_value(st["p"] / 100.0)
            total = self.up.size or 0
            if total:
                self.status.configure(text=t("up_mb", done=self._mb(total * st["p"] / 100.0), total=self._mb(total)))
            else:
                self.status.configure(text=t("up_downloading", p=st["p"]))
        except tk.TclError:
            return
        if st["err"]:
            self._failed(st["err"])
            return
        if not st["path"]:
            self.win.after(150, self._poll)
            return
        self.head.configure(text=t("up_installing_head"))
        self.status.configure(text=t("up_installing"))
        self.cancel_btn.destroy()
        self.win.update_idletasks()
        try:
            ok = updater.install(st["path"])
        except Exception as e:
            ok, st["err"] = False, str(e)
        if ok:
            self.win.after(1200, self.app.close)
        else:
            self._failed(st["err"] or "?")

    def _failed(self, err):
        """Nothing was changed on failure; offer a retry (downloads resume) and the page as a backup."""
        if self.cancelled:
            return
        self.head.configure(text=t("up_failed_head"))
        self.status.configure(text=t("up_failed", e=str(err))[:200], fg=C["gold"], wraplength=360, justify="left")
        try:
            self.cancel_btn.destroy()
        except Exception:
            pass
        self.buttons.pack(fill="x", pady=(14, 0))
        for child in self.buttons.winfo_children():
            child.destroy()
        FlatButton(self.buttons, t("up_retry"), self.go, font=F("body", "bold"), padx=16, pady=7).pack(side="right")
        FlatButton(self.buttons, t("up_page"), self.open_page, kind="secondary", font=F("body"), padx=14, pady=7).pack(side="right", padx=8)
        FlatButton(self.buttons, t("up_later"), self.later, kind="ghost", font=F("small")).pack(side="left")


def main(cfg: dict):
    App(cfg).run()
