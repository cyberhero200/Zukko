"""JARVIS-style HUD in the corners of the screen.

  top-left      Z . U . K . K . O .   TIZIM: ONLAYN   REJIM: TINGLASH
  top-right     big clock + date
  bottom-left   system metrics card (CPU, memory) with thin bars
  bottom-right  scanning ring that spins while Zukko listens / thinks / speaks

Four tiny transparent windows (macOS and Windows), drawn with vector lines and
a monospace font. On macOS they sit on the desktop layer, behind your apps, like
widgets. Light: the clock/metrics update once a second, the ring animates only
while Zukko is busy.
"""

from __future__ import annotations

import datetime as _dt
import math
import platform
import time
import tkinter as tk
import tkinter.font as tkfont

from .i18n import raw, t

OS = platform.system()
KEY = "#010203"
CYAN = "#45E3D3"
CYAN_DIM = "#1F6F78"
ORANGE = "#F5A524"
WHITE = "#DDF6F4"
PANEL = "#0B1626"


def _mono():
    fams = set(tkfont.families())
    for f in ("Menlo", "SF Mono", "Consolas", "DejaVu Sans Mono", "Courier New"):
        if f in fams:
            return f
    return "TkFixedFont"


class Corner:
    def __init__(self, root, w, h, anchor, margin=(26, 30)):
        self.win = tk.Toplevel(root)
        self.win.title("ZukkoHUD")
        self.win.overrideredirect(True)
        self.anchor, self.w, self.h, self.margin = anchor, w, h, margin
        bg = "#0A1526"
        if OS == "Darwin":
            try:
                self.win.wm_attributes("-transparent", True)
                self.win.configure(bg="systemTransparent")
                bg = "systemTransparent"
            except tk.TclError:
                pass
        elif OS == "Windows":
            try:
                self.win.configure(bg=KEY)
                self.win.wm_attributes("-transparentcolor", KEY)
                bg = KEY
            except tk.TclError:
                pass
        self.cv = tk.Canvas(self.win, width=w, height=h, bg=bg, highlightthickness=0, bd=0)
        self.cv.pack()
        self.place()
        if OS != "Darwin":
            # Windows/Linux: behave like desktop widgets — stay behind normal app windows.
            self.win.after(200, self.win.lower)

    def place(self):
        sw, sh = self.win.winfo_screenwidth(), self.win.winfo_screenheight()
        mx, my = self.margin
        top_inset = 34 if OS == "Darwin" else 10      # menu bar / notch
        bottom_inset = 96 if OS == "Darwin" else 60   # Dock / taskbar
        x = mx if "w" in self.anchor else sw - self.w - mx
        y = top_inset + my if "n" in self.anchor else sh - self.h - bottom_inset
        self.win.geometry("%dx%d+%d+%d" % (self.w, self.h, x, y))


class HUD:
    def __init__(self, app):
        self.app = app
        root = app.root
        from .typography import _state
        self.font = _state.get("mono") or _mono()
        self.tl = Corner(root, 360, 120, "nw")
        self.tr = Corner(root, 300, 90, "ne")
        self.bl = Corner(root, 270, 120, "sw")
        self.br = Corner(root, 150, 120, "se")
        self.corners = [self.tl, self.tr, self.bl, self.br]
        self.angle = 0
        self.metrics = {}
        self._desktop_level()
        self._draw_static()
        self._second()
        self._spin()

    def destroy(self):
        for c in self.corners:
            try:
                c.win.destroy()
            except tk.TclError:
                pass

    # --- macOS: live on the desktop, behind apps, on every Space ------------------------
    def _desktop_level(self):
        if OS != "Darwin":
            return
        try:
            for c in self.corners:
                c.win.update_idletasks()
            from AppKit import NSApp
            import Quartz
            level = Quartz.CGWindowLevelForKey(Quartz.kCGDesktopIconWindowLevelKey) + 1
            for w in NSApp.windows():
                if str(w.title()) == "ZukkoHUD":
                    w.setLevel_(level)
                    w.setCollectionBehavior_((1 << 0) | (1 << 4) | (1 << 6))  # all spaces, stationary, ignores cycle
                    w.setIgnoresMouseEvents_(True)                            # clicks go to the desktop
        except Exception:
            pass

    # --- drawing ----------------------------------------------------------------------
    def _draw_static(self):
        name = " . ".join(self.app.cfg.get("name", "ZUKKO").upper()) + " ."
        cv = self.tl.cv
        cv.delete("all")
        cv.create_text(2, 6, text=name, anchor="nw", fill=CYAN, font=(self.font, 22, "bold"))
        cv.create_line(2, 44, 150, 44, fill=CYAN, width=3)
        self.tl_sys = cv.create_text(2, 62, text="", anchor="nw", fill=WHITE, font=(self.font, 10))
        self.tl_mode = cv.create_text(2, 84, text="", anchor="nw", fill=WHITE, font=(self.font, 10))

        cv = self.tr.cv
        cv.delete("all")
        self.tr_clock = cv.create_text(298, 4, text="", anchor="ne", fill=CYAN, font=(self.font, 26, "bold"))
        self.tr_date = cv.create_text(298, 48, text="", anchor="ne", fill=CYAN_DIM, font=(self.font, 10))
        cv.create_line(160, 70, 298, 70, fill=CYAN_DIM, width=1)
        cv.create_line(270, 70, 298, 70, fill=ORANGE, width=2)

        cv = self.bl.cv
        cv.delete("all")
        cv.create_rectangle(1, 1, 268, 118, outline=CYAN_DIM, fill=PANEL if OS != "Linux" else PANEL)
        for x0, y0, dx, dy in ((1, 1, 14, 0), (1, 1, 0, 14), (268, 118, -14, 0), (268, 118, 0, -14)):
            cv.create_line(x0, y0, x0 + dx, y0 + dy, fill=CYAN, width=2)
        cv.create_text(16, 16, text=t("hud_metrics"), anchor="nw", fill=CYAN, font=(self.font, 9, "bold"))
        cv.create_line(16, 34, 252, 34, fill=CYAN_DIM)
        self.bl_items = {}
        for i, (key, color) in enumerate((("cpu", CYAN), ("ram", ORANGE))):
            y = 46 + i * 34
            cv.create_text(16, y, text=t("hud_" + key), anchor="nw", fill=WHITE, font=(self.font, 9))
            val = cv.create_text(252, y, text="—", anchor="ne", fill=WHITE, font=(self.font, 9))
            cv.create_line(16, y + 20, 252, y + 20, fill="#16304A", width=3)
            bar = cv.create_line(16, y + 20, 16, y + 20, fill=color, width=3)
            self.bl_items[key] = (val, bar)

        cv = self.br.cv
        cv.delete("all")
        self.br_ring = cv.create_arc(40, 14, 110, 84, start=0, extent=270, style="arc", outline=CYAN, width=3)
        self.br_inner = cv.create_oval(56, 30, 94, 68, outline=CYAN_DIM, width=1)
        self.br_label = cv.create_text(75, 104, text="", fill=CYAN, font=(self.font, 9, "bold"))

    def _second(self):
        try:
            now = _dt.datetime.now()
            tr = self.tr.cv
            tr.itemconfigure(self.tr_clock, text=now.strftime("%H:%M:%S"))
            months = raw("months")
            tr.itemconfigure(self.tr_date, text="%02d %s %d" % (now.day, months[now.month - 1].upper(), now.year))
            state = self.app.assistant.state()
            mic = self.app.assistant.listener is not None
            self.tl.cv.itemconfigure(self.tl_sys, text="%s: %s" % (t("hud_system"), t("hud_online")))
            self.tl.cv.itemconfigure(self.tl_mode, text="%s: %s" % (t("hud_mode"), t("hud_mode_" + state) if mic or state != "idle" else t("hud_mode_text")))
            self.br.cv.itemconfigure(self.br_label, text=t("hud_state_" + state))
            self._metrics()
        except tk.TclError:
            return
        except Exception:
            pass
        self.tl.win.after(1000, self._second)

    def _metrics(self):
        try:
            import psutil
            vals = {"cpu": psutil.cpu_percent(interval=None), "ram": psutil.virtual_memory().percent}
        except Exception:
            return
        for key, (val, bar) in self.bl_items.items():
            v = vals.get(key, 0)
            self.bl.cv.itemconfigure(val, text="%.1f%%" % v)
            self.bl.cv.coords(bar, 16, self.bl.cv.coords(bar)[1], 16 + 236 * v / 100.0, self.bl.cv.coords(bar)[1])

    def _spin(self):
        try:
            state = self.app.assistant.state()
            busy = state != "idle"
            self.angle = (self.angle + (14 if busy else 2)) % 360
            color = ORANGE if state in ("thinking", "speaking") else CYAN
            self.br.cv.itemconfigure(self.br_ring, start=self.angle, outline=color,
                                     extent=270 if busy else 300)
            pulse = 19 + (math.sin(time.time() * 6) * 3 if busy else 0)
            self.br.cv.coords(self.br_inner, 75 - pulse, 49 - pulse, 75 + pulse, 49 + pulse)
        except tk.TclError:
            return
        self.br.win.after(60 if busy else 400, self._spin)
