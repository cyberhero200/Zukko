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
