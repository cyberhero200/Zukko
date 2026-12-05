"""Small tkinter helpers that look the same on Windows, macOS and Linux.

macOS ignores background colours on tk.Button, so buttons here are Labels.
"""

from __future__ import annotations

import tkinter as tk

C = {
    "bg": "#0B1A2E", "panel": "#10284A", "user": "#0099B5", "bot": "#173A63",
    "text": "#EAF6F6", "muted": "#8FB3C4", "accent": "#3FE0D0", "gold": "#F2B632",
    "dark": "#062028", "line": "#1E4370",
}


class FlatButton(tk.Label):
    def __init__(self, parent, text, command, kind="primary", font=("Segoe UI", 11, "bold"), **kw):
        colors = {
            "primary": (C["accent"], C["dark"], C["gold"]),
            "secondary": (C["bot"], C["text"], C["user"]),
            "ghost": (parent["bg"], C["muted"], parent["bg"]),
        }[kind]
        self._bg, self._fg, self._hover = colors
        super().__init__(parent, text=text, bg=self._bg, fg=self._fg, font=font, cursor="hand2",
                         padx=kw.pop("padx", 16), pady=kw.pop("pady", 8), **kw)
        self._command = command
        self._enabled = True
        self.bind("<Button-1>", lambda e: self._enabled and self._command and self._command())
        self.bind("<Enter>", lambda e: self._enabled and self.configure(bg=self._hover, fg=C["dark"] if kind != "ghost" else C["text"]))
        self.bind("<Leave>", lambda e: self.configure(bg=self._bg, fg=self._fg if self._enabled else C["muted"]))

    def set_enabled(self, on: bool) -> None:
        self._enabled = on
        self.configure(fg=self._fg if on else C["muted"], cursor="hand2" if on else "arrow")


def draw_icon(canvas: tk.Canvas, kind: str, cx: int, cy: int, r: int = 46) -> None:
    """Simple vector icons in a turquoise circle (no emoji: old Windows can't draw them)."""
    canvas.create_oval(cx - r, cy - r, cx + r, cy + r, fill=C["panel"], outline=C["accent"], width=3)
    a, w = C["accent"], 5
    if kind == "mic":
        canvas.create_oval(cx - 11, cy - 26, cx + 11, cy - 4, fill=a, outline=a)
        canvas.create_rectangle(cx - 11, cy - 15, cx + 11, cy + 4, fill=a, outline=a)
        canvas.create_oval(cx - 11, cy - 7, cx + 11, cy + 15, fill=a, outline=a)
        canvas.create_arc(cx - 20, cy - 14, cx + 20, cy + 22, start=180, extent=180, style="arc", outline=a, width=w)
        canvas.create_line(cx, cy + 22, cx, cy + 30, fill=a, width=w)
        canvas.create_line(cx - 10, cy + 30, cx + 10, cy + 30, fill=a, width=w, capstyle="round")
    elif kind == "download":
        canvas.create_line(cx, cy - 24, cx, cy + 8, fill=a, width=w + 1, capstyle="round")
        canvas.create_line(cx - 14, cy - 6, cx, cy + 8, cx + 14, cy - 6, fill=a, width=w + 1, capstyle="round", joinstyle="round")
        canvas.create_line(cx - 22, cy + 22, cx + 22, cy + 22, fill=C["gold"], width=w + 1, capstyle="round")
    elif kind == "speaker":
        canvas.create_polygon(cx - 24, cy - 9, cx - 12, cy - 9, cx + 2, cy - 22, cx + 2, cy + 22, cx - 12, cy + 9, cx - 24, cy + 9, fill=a, outline=a)
        canvas.create_arc(cx - 6, cy - 14, cx + 18, cy + 14, start=-60, extent=120, style="arc", outline=a, width=w - 1)
        canvas.create_arc(cx - 10, cy - 24, cx + 28, cy + 24, start=-60, extent=120, style="arc", outline=C["gold"], width=w - 1)
    elif kind == "chat":
        canvas.create_rectangle(cx - 24, cy - 20, cx + 24, cy + 12, fill=a, outline=a)
        canvas.create_polygon(cx - 12, cy + 12, cx - 2, cy + 12, cx - 14, cy + 24, fill=a, outline=a)
        for dx in (-12, 0, 12):
            canvas.create_oval(cx + dx - 4, cy - 8, cx + dx + 4, cy, fill=C["dark"], outline=C["dark"])
    elif kind == "check":
        canvas.create_line(cx - 20, cy + 2, cx - 6, cy + 16, cx + 22, cy - 14, fill=C["gold"], width=w + 3,
                           capstyle="round", joinstyle="round")


def progress_bar(parent, width=320, height=10):
    cv = tk.Canvas(parent, width=width, height=height, bg=parent["bg"], highlightthickness=0)
    cv.create_rectangle(0, 0, width, height, fill=C["line"], outline="")
    bar = cv.create_rectangle(0, 0, 0, height, fill=C["accent"], outline="")

    def set_value(fraction: float) -> None:
        cv.coords(bar, 0, 0, max(0, min(1, fraction)) * width, height)

    cv.set_value = set_value  # type: ignore[attr-defined]
    return cv
