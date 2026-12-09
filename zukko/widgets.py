"""Small tkinter helpers that look the same on Windows, macOS and Linux.

macOS ignores background colours on tk.Button, so buttons here are Labels.
"""

from __future__ import annotations

import tkinter as tk
import tkinter.font as tkfont

from .typography import F

C = {
    # Neutral macOS-style dark (graphite), system blue for controls, Zukko turquoise as the brand
    # colour (orb, logo, highlights), gold for warnings. Text contrast ≥ 7:1 on bg and cards.
    "bg": "#1E1E1E", "panel": "#2A2A2A", "side": "#252525", "user": "#0A84FF", "bot": "#333336",
    "text": "#F5F5F7", "muted": "#A1A1A6", "accent": "#45E3D3", "gold": "#F5BE3D",
    "blue": "#0A84FF", "blue_hi": "#3395FF", "pill": "#3A3A3C", "pill_hi": "#48484A",
    "dark": "#151515", "line": "#3A3A3C", "sel": "#3A3A3C",
}


def round_rect_points(x0, y0, x1, y1, r):
    """Points for canvas.create_polygon(..., smooth=True) that draw a rounded rectangle."""
    r = max(0, min(r, (x1 - x0) / 2, (y1 - y0) / 2))
    return [x0 + r, y0, x0 + r, y0, x1 - r, y0, x1 - r, y0, x1, y0, x1, y0 + r, x1, y0 + r,
            x1, y1 - r, x1, y1 - r, x1, y1, x1 - r, y1, x1 - r, y1, x0 + r, y1, x0 + r, y1,
            x0, y1, x0, y1 - r, x0, y1 - r, x0, y0 + r, x0, y0 + r, x0, y0]


def round_rect(canvas, x0, y0, x1, y1, r, **kw):
    kw.setdefault("outline", "")
    return canvas.create_polygon(round_rect_points(x0, y0, x1, y1, r), smooth=True, splinesteps=16, **kw)


def _shade(color, k):
    c = color.lstrip("#")
    r, g, b = (int(c[i:i + 2], 16) for i in (0, 2, 4))
    return "#%02x%02x%02x" % (int(r * k), int(g * k), int(b * k))


def _parent_bg(parent):
    try:
        return parent["bg"]
    except (tk.TclError, KeyError):
        return C["bg"]


class FlatButton(tk.Canvas):
    """A rounded (pill) button drawn on a canvas: same look on Windows, macOS and Linux."""

    STYLES = {
        "primary": (C["blue"], "#FFFFFF", C["blue_hi"], "#FFFFFF"),
        "secondary": (C["pill"], C["text"], C["pill_hi"], "#FFFFFF"),
        "ghost": (None, C["muted"], None, C["text"]),
        "danger": ("#D9434B", "#FFFFFF", "#F0565E", "#FFFFFF"),
    }

    def __init__(self, parent, text, command, kind="primary", font=None, **kw):
        font = font or F("body", "bold")
        self._padx = kw.pop("padx", 16)
        self._pady = kw.pop("pady", 8)
        self._radius = kw.pop("radius", None)
        bg = _parent_bg(parent)
        super().__init__(parent, bg=bg, highlightthickness=0, bd=0, cursor="hand2", **kw)
        fill, fg, hover, hover_fg = self.STYLES[kind]
        self._fill, self._fg, self._hover, self._hover_fg = fill, fg, hover, hover_fg
        self._font = tkfont.Font(font=font)
        self._text = text
        self._command = command
        self._enabled = True
        self._hovering = False
        self._pressed = False
        self.bind("<ButtonPress-1>", lambda e: self._press(True))
        self.bind("<ButtonRelease-1>", self._release)
        self.bind("<Enter>", lambda e: self._set_hover(True))
        self.bind("<Leave>", lambda e: (setattr(self, "_pressed", False), self._set_hover(False)))
        self._draw()

    def _press(self, on):
        self._pressed = on and self._enabled
        self._draw()

    def _release(self, e):
        was = self._pressed
        self._press(False)
        inside = 0 <= e.x <= self.winfo_width() and 0 <= e.y <= self.winfo_height()
        if was and inside and self._command:
            self._command()

    def _draw(self):
        self.delete("all")
        w = self._font.measure(self._text) + self._padx * 2
        h = self._font.metrics("linespace") + self._pady * 2
        super().configure(width=w, height=h)
        fill = self._hover if (self._hovering and self._enabled and self._hover) else self._fill
        if self._pressed and fill:
            fill = _shade(fill, 0.82)
        fg = self._hover_fg if (self._hovering and self._enabled) else (self._fg if self._enabled else C["muted"])
        if fill:
            r = self._radius if self._radius is not None else h / 2
            round_rect(self, 0, 0, w, h, r, fill=fill)
        self.create_text(w / 2, h / 2, text=self._text, fill=fg, font=self._font)

    def _set_hover(self, on):
        self._hovering = on
        self._draw()

    def configure(self, cnf=None, **kw):
        if "text" in kw:
            self._text = kw.pop("text")
            self._draw()
        if kw or cnf:
            return super().configure(cnf, **kw)

    config = configure

    def set_enabled(self, on: bool) -> None:
        self._enabled = on
        super().configure(cursor="hand2" if on else "arrow")
        self._draw()


class RoundEntry(tk.Canvas):
    """A pill-shaped text field. Access the real Entry as .entry."""

    def __init__(self, parent, width=280, height=38, fill=None, font=None, placeholder="", bg=None, **entry_kw):
        font = font or F("body")
        bg = bg or _parent_bg(parent)
        super().__init__(parent, width=width, height=height, bg=bg, highlightthickness=0, bd=0)
        self.fill = fill or C["panel"]
        self.ring = None
        self.placeholder = placeholder
        self.entry = tk.Entry(self, font=font, bg=self.fill, fg=C["text"], insertbackground=C["accent"],
                              bd=0, highlightthickness=0, relief="flat", **entry_kw)
        self._win = None
        self._ph = None
        self._ph_on = False
        self._var = "textvariable" in entry_kw
        self.bind("<Configure>", lambda e: self._draw(e.width, e.height))
        self.entry.bind("<FocusIn>", lambda e: self._focus(True), add="+")
        self.entry.bind("<FocusOut>", lambda e: self._focus(False), add="+")
        self.entry.bind("<KeyRelease>", lambda e: self._placeholder(), add="+")
        self.bind("<Button-1>", lambda e: self.entry.focus_force())
        self._draw(width, height)

    def _draw(self, w, h):
        self.delete("shape")
        round_rect(self, 1, 1, w - 1, h - 1, (h - 2) / 2, fill=self.fill, outline=C["line"], width=1, tags="shape")
        self.ring = self.find_withtag("shape")[0]
        pad = max(12, h // 2)
        if self._win is None:
            self._win = self.create_window(pad, h / 2, window=self.entry, anchor="w", width=w - pad * 2, height=h - 12)
        else:
            self.coords(self._win, pad, h / 2)
            self.itemconfigure(self._win, width=w - pad * 2, height=h - 12)
        self.tag_lower("shape")
        self.after_idle(self._placeholder)

    def _focus(self, on):
        if self.ring:
            self.itemconfigure(self.ring, outline=C["accent"] if on else C["line"])
        self._placeholder()

    def _placeholder(self):
        """Grey hint text inside the empty field (drawn in the Entry itself: canvas text would sit under it)."""
        if not self.placeholder or self._var:
            return
        try:
            focused = self.focus_get() == self.entry
        except (KeyError, tk.TclError):
            focused = False
        if self._ph_on and focused:
            self.entry.delete(0, "end")
            self.entry.configure(fg=C["text"])
            self._ph_on = False
        elif not self._ph_on and not focused and not self.entry.get():
            self.entry.insert(0, self.placeholder)
            self.entry.configure(fg=C["muted"])
            self._ph_on = True

    # convenience pass-throughs
    def get(self):
        return "" if self._ph_on else self.entry.get()

    def delete_text(self):
        if not self._ph_on:
            self.entry.delete(0, "end")
        self._placeholder()

def draw_mark(canvas, cx, cy, size, tags=None, star=True):
    """The Zukko mark (Z made of a voice wave + gold star) as crisp vector lines."""
    s = size / 100.0
    a, g = C["accent"], C["gold"]
    kw = {"capstyle": "round", "tags": tags}
    canvas.create_line(cx - 34 * s, cy - 32 * s, cx + 26 * s, cy - 32 * s, fill=a, width=max(2, 11 * s), **kw)
    canvas.create_line(cx - 26 * s, cy + 32 * s, cx + 34 * s, cy + 32 * s, fill="#1FB5C8", width=max(2, 11 * s), **kw)
    xs = [22, 14, 6, -2, -10, -18, -26]
    hs = [5, 16, 28, 40, 28, 16, 5]
    for x, hh in zip(xs, hs):
        ycent = -(x) * 0.96  # along the diagonal
        canvas.create_line(cx + x * s, cy + (ycent - hh / 2) * s, cx + x * s, cy + (ycent + hh / 2) * s,
                           fill=a, width=max(2, 5.5 * s), **kw)
    if star:
        sx, sy, r = cx + 38 * s, cy - 46 * s, 9 * s
        canvas.create_polygon(sx - r, sy - r, sx + r, sy - r, sx + r, sy + r, sx - r, sy + r, fill=g, outline="", tags=tags)
        d = r * 1.41
        canvas.create_polygon(sx, sy - d, sx + d, sy, sx, sy + d, sx - d, sy, fill=g, outline="", tags=tags)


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
    cv = tk.Canvas(parent, width=width, height=height, bg=_parent_bg(parent), highlightthickness=0)
    r = height / 2
    cv.create_line(r, r, width - r, r, fill=C["line"], width=height, capstyle="round")
    bar = cv.create_line(r, r, r, r, fill=C["blue"], width=height, capstyle="round", state="hidden")

    def set_value(fraction: float) -> None:
        f = max(0, min(1, fraction))
        cv.coords(bar, r, r, r + (width - 2 * r) * f, r)
        cv.itemconfigure(bar, state="normal" if f > 0 else "hidden")

    cv.set_value = set_value  # type: ignore[attr-defined]
    return cv


class IconButton(tk.Canvas):
    """A round icon button (mic, send, gear, minimize) drawn as vectors."""

    def __init__(self, parent, icon, command, size=42, kind="primary"):
        bg = _parent_bg(parent)
        super().__init__(parent, width=size, height=size, bg=bg, highlightthickness=0, bd=0, cursor="hand2")
        self.icon, self.size, self.kind, self.command = icon, size, kind, command
        self.enabled, self.hovering, self.active = True, False, False
        self.bind("<Button-1>", lambda e: self.enabled and self.command and self.command())
        self.bind("<Enter>", lambda e: self._hover(True))
        self.bind("<Leave>", lambda e: self._hover(False))
        self._draw()

    def _hover(self, on):
        self.hovering = on
        self._draw()

    def set_active(self, on):
        self.active = on
        self._draw()

    def set_enabled(self, on):
        self.enabled = on
        self.configure(cursor="hand2" if on else "arrow")
        self._draw()

    def _draw(self):
        self.delete("all")
        s = self.size
        if self.kind == "primary":
            fill = C["gold"] if (self.hovering or self.active) else C["accent"]
            fg = C["dark"]
        elif self.kind == "secondary":
            fill = C["user"] if self.hovering else C["bot"]
            fg = C["text"]
        else:
            fill = C["bot"] if self.hovering else ""
            fg = C["text"] if self.hovering else C["muted"]
        if not self.enabled:
            fill, fg = C["line"], C["muted"]
        if fill:
            self.create_oval(1, 1, s - 1, s - 1, fill=fill, outline="")
        c, k = s / 2, s / 42.0
        w = max(2, 2.4 * k)
        if self.icon == "mic":
            self.create_line(c, c - 8 * k, c, c + 1 * k, fill=fg, width=8 * k, capstyle="round")
            self.create_arc(c - 9 * k, c - 8 * k, c + 9 * k, c + 8 * k, start=200, extent=140, style="arc", outline=fg, width=w)
            self.create_line(c, c + 8 * k, c, c + 12 * k, fill=fg, width=w, capstyle="round")
        elif self.icon == "send":
            self.create_line(c, c + 9 * k, c, c - 8 * k, fill=fg, width=w + 0.6, capstyle="round")
            self.create_line(c - 7 * k, c - 1 * k, c, c - 8 * k, c + 7 * k, c - 1 * k, fill=fg, width=w + 0.6,
                             capstyle="round", joinstyle="round")
        elif self.icon == "gear":
            import math as _m
            r1, r2 = 9 * k, 6 * k
            for i in range(8):
                a = i * _m.pi / 4
                self.create_line(c + _m.cos(a) * r2, c + _m.sin(a) * r2, c + _m.cos(a) * (r1 + 2 * k),
                                 c + _m.sin(a) * (r1 + 2 * k), fill=fg, width=w + 0.8, capstyle="round")
            self.create_oval(c - r1 + 1, c - r1 + 1, c + r1 - 1, c + r1 - 1, outline=fg, width=w)
            self.create_oval(c - 3 * k, c - 3 * k, c + 3 * k, c + 3 * k, outline=fg, width=w)
        elif self.icon == "panel":
            for dx, dy in ((-5, -5), (2, -5), (-5, 2), (2, 2)):
                round_rect(self, c + dx * k, c + dy * k, c + (dx + 4) * k, c + (dy + 4) * k, 1.2 * k, fill=fg)
        elif self.icon == "orb":
            self.create_oval(c - 7 * k, c - 7 * k, c + 7 * k, c + 7 * k, outline=fg, width=w)
            self.create_oval(c - 2.5 * k, c - 2.5 * k, c + 2.5 * k, c + 2.5 * k, fill=fg, outline="")


class ChatView(tk.Canvas):
    """iMessage-style rounded chat bubbles on a canvas (scroll with the wheel / trackpad)."""

    def __init__(self, parent, font, small_font, you_label, bot_label, bg=None):
        super().__init__(parent, bg=bg or C["bg"], highlightthickness=0, bd=0)
        self.font, self.small = font, small_font
        self.you_label, self.bot_label = you_label, bot_label
        self.items = []
        self.y = 16
        self._width = 0
        self.bind("<Configure>", self._resize)
        for seq in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
            self.bind_all(seq, self._wheel, add="+")

    def _wheel(self, e):
        if self.winfo_containing(e.x_root, e.y_root) is not self:
            return
        if getattr(e, "num", None) == 4:
            delta = -1
        elif getattr(e, "num", None) == 5:
            delta = 1
        else:
            d = e.delta
            delta = -1 if d > 0 else 1
            if abs(d) >= 120:
                delta *= max(1, abs(d) // 120)
        self.yview_scroll(int(delta), "units")

    def _resize(self, e):
        if abs(e.width - self._width) > 2:
            self._width = e.width
            self.redraw()

    def redraw(self):
        self.delete("all")
        self.y = 16
        for who, text in self.items:
            self._draw(who, text)
        self._finish()

    def add(self, who, text):
        self.items.append((who, text))
        self.items = self.items[-200:]
        self._draw(who, text)
        self._finish()

    def _finish(self):
        self.configure(scrollregion=(0, 0, self._width or self.winfo_width(), self.y + 10))
        self.yview_moveto(1.0)

    def _draw(self, who, text):
        W = self._width or self.winfo_width() or 440
        max_w = min(440, int(W * 0.74))
        pad_x, pad_y = 14, 9
        user = who == "user"
        fill = C["user"] if user else C["bot"]
        fg = "#FFFFFF" if user else C["text"]
        tid = self.create_text(0, 0, text=text, width=max_w - pad_x * 2, font=self.font, fill=fg, anchor="nw")
        x0, y0, x1, y1 = self.bbox(tid)
        tw, th = x1 - x0, y1 - y0
        bw, bh = tw + pad_x * 2, th + pad_y * 2
        if user:
            bx1 = W - 16
            bx0 = bx1 - bw
        else:
            bx0 = 16 + 30
            bx1 = bx0 + bw
            draw_mark(self, 16 + 12, self.y + bh - 12, 20)
        by0, by1 = self.y, self.y + bh
        round_rect(self, bx0, by0, bx1, by1, min(18, bh / 2), fill=fill)
        self.coords(tid, bx0 + pad_x, by0 + pad_y)
        self.tag_raise(tid)
        self.y = by1 + 10


class Toggle(tk.Canvas):
    """An iOS-style switch."""

    def __init__(self, parent, value: bool, command=None, width=52, height=30):
        super().__init__(parent, width=width, height=height, bg=_parent_bg(parent), highlightthickness=0, bd=0, cursor="hand2")
        self.value, self.command, self.w, self.h = bool(value), command, width, height
        self.bind("<Button-1>", lambda e: self.set(not self.value, notify=True))
        self._draw()

    def set(self, value: bool, notify: bool = False):
        self.value = bool(value)
        self._draw()
        if notify and self.command:
            self.command(self.value)

    def _draw(self):
        self.delete("all")
        w, h = self.w, self.h
        round_rect(self, 1, 1, w - 1, h - 1, (h - 2) / 2, fill=C["blue"] if self.value else C["pill"])
        x = w - h / 2 - 1 if self.value else h / 2 + 1
        r = h / 2 - 3
        self.create_oval(x - r, h / 2 - r, x + r, h / 2 + r, fill="#FFFFFF", outline="")


class RoundCard(tk.Canvas):
    """A rounded card (like a macOS settings group). Put widgets into .inner; it grows with them."""

    def __init__(self, parent, fill=None, radius=14, pad=7, **kw):
        bg = _parent_bg(parent)
        super().__init__(parent, bg=bg, highlightthickness=0, bd=0, height=10, **kw)
        self.fill, self.radius = fill or C["panel"], radius
        self.inner = tk.Frame(self, bg=self.fill)
        self._win = self.create_window(pad, pad, window=self.inner, anchor="nw")
        self.pad = pad
        self.inner.bind("<Configure>", self._sync)
        self.bind("<Configure>", self._sync)

    def _sync(self, _e=None):
        w = max(self.winfo_width(), 50)
        self.itemconfigure(self._win, width=w - 2 * self.pad)
        h = self.inner.winfo_reqheight() + 2 * self.pad
        if int(float(self.cget("height"))) != h:
            self.configure(height=h)
        self.delete("card")
        round_rect(self, 0, 0, w, h, self.radius, fill=self.fill, tags="card")
        self.tag_lower("card")


def icon_tile(parent, glyph, color, size=36):
    """A coloured rounded-square icon with a white symbol (BMP characters only: safe in Tk)."""
    cv = tk.Canvas(parent, width=size, height=size, bg=_parent_bg(parent), highlightthickness=0, bd=0)
    round_rect(cv, 0, 0, size, size, size * 0.26, fill=color)
    cv.create_text(size / 2, size / 2 + 1, text=glyph, fill="#FFFFFF", font=("Helvetica", int(size * 0.46), "bold"))
    return cv
