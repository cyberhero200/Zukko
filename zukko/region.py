"""Circle it, ask about it: a see-through layer over the screen where you drag a box
(or scribble around something); that part of the screen goes to the AI with your question."""

from __future__ import annotations

import tkinter as tk

from .i18n import t
from .widgets import C


class RegionPicker:
    def __init__(self, root, on_done):
        self.on_done = on_done
        w = self.win = tk.Toplevel(root)
        w.overrideredirect(True)
        sw, sh = w.winfo_screenwidth(), w.winfo_screenheight()
        w.geometry("%dx%d+0+0" % (sw, sh))
        try:
            w.attributes("-alpha", 0.28)
            w.attributes("-topmost", True)
        except tk.TclError:
            pass
        self.cv = tk.Canvas(w, bg="black", highlightthickness=0, cursor="crosshair")
        self.cv.pack(fill="both", expand=True)
        self.cv.create_text(sw / 2, 60, text=t("region_hint"), fill="white", font=("Helvetica", 20, "bold"))
        self.points = []
        self.cv.bind("<ButtonPress-1>", self._down)
        self.cv.bind("<B1-Motion>", self._move)
        self.cv.bind("<ButtonRelease-1>", self._up)
        w.bind("<Escape>", lambda e: self.cancel())
        w.after(50, lambda: (w.lift(), w.focus_force()))

    def _down(self, e):
        self.points = [(e.x_root, e.y_root)]
        self.cv.delete("mark")

    def _move(self, e):
        if not self.points:
            return
        x0, y0 = self.points[-1]
        self.points.append((e.x_root, e.y_root))
        self.cv.create_line(x0, y0, e.x_root, e.y_root, fill=C["accent"], width=4, capstyle="round", tags="mark")
        xs, ys = [p[0] for p in self.points], [p[1] for p in self.points]
        self.cv.delete("box")
        self.cv.create_rectangle(min(xs), min(ys), max(xs), max(ys), outline=C["gold"], width=2, dash=(6, 4), tags=("mark", "box"))

    def _up(self, e):
        if len(self.points) < 2:
            return
        xs, ys = [p[0] for p in self.points], [p[1] for p in self.points]
        box = (min(xs) - 6, min(ys) - 6, max(xs) + 6, max(ys) + 6)
        self.win.destroy()
        # wait a moment so the overlay is gone from the screenshot
        self.win.master.after(180, lambda: self.on_done(box))

    def cancel(self):
        try:
            self.win.destroy()
        except tk.TclError:
            pass


class PointAt:
    """A glowing ring + label over one spot of the screen for a few seconds ("it's here")."""

    SIZE = 220

    def __init__(self, root, x, y, label="", seconds=4.0):
        import platform
        s = self.SIZE
        w = self.win = tk.Toplevel(root)
        w.overrideredirect(True)
        bg = "#010203"
        try:
            if platform.system() == "Darwin":
                w.wm_attributes("-transparent", True)
                bg = "systemTransparent"
            elif platform.system() == "Windows":
                w.wm_attributes("-transparentcolor", bg)
            else:
                w.wm_attributes("-alpha", 0.85)
            w.wm_attributes("-topmost", True)
        except tk.TclError:
            pass
        w.configure(bg=bg)
        w.geometry("%dx%d+%d+%d" % (s, s, int(x - s / 2), int(y - s / 2)))
        self.cv = tk.Canvas(w, width=s, height=s, bg=bg, highlightthickness=0)
        self.cv.pack()
        self.label = label
        self.frame = 0
        self.frames = int(seconds * 25)
        self._tick()

    def _tick(self):
        if self.frame >= self.frames:
            try:
                self.win.destroy()
            except tk.TclError:
                pass
            return
        cv, s = self.cv, self.SIZE
        c = s / 2
        cv.delete("all")
        phase = (self.frame % 25) / 25.0
        for k in range(2):
            r = 14 + ((phase + k * 0.5) % 1.0) * 60
            cv.create_oval(c - r, c - r, c + r, c + r, outline=C["accent"], width=3)
        cv.create_oval(c - 9, c - 9, c + 9, c + 9, outline=C["gold"], width=4)
        if self.label:
            cv.create_text(c + 1, c + 92, text=self.label[:28], fill="#000000", font=("Helvetica", 14, "bold"))
            cv.create_text(c, c + 91, text=self.label[:28], fill="#FFFFFF", font=("Helvetica", 14, "bold"))
        self.frame += 1
        self.win.after(40, self._tick)
