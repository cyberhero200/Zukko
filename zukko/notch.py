"""Zukko Island: answers come out of the top of the screen, like Siri on macOS Tahoe.

On a MacBook with a notch the black island grows out of the notch itself (its top edge hides behind
the bezel). Elsewhere it is a black pill under the top edge of the screen.

  thinking  the island widens into two "ears" around the notch: a breathing dot and a small wave,
            with a soft Siri-coloured glow running along its edge
  short     a capsule with the answer in one line
  long      it keeps growing into a card: the answer wrapped, an Open button for a file Zukko made,
            "see the rest" when it does not fit

Pure Tkinter canvas drawing; animates only while visible (polls the assistant state every 150 ms
otherwise), so it costs nothing on old computers.
"""

from __future__ import annotations

import math
import platform
import time
try:
    import tkinter as tk
    import tkinter.font as tkfont
except ImportError:   # headless test machines: the pure helpers below still work
    tk = tkfont = None

from .i18n import t

OS = platform.system()
KEY = "#010203"            # Windows transparent colour
MARKER = "ZukkoIslandWindow"
BODY = "#000000"           # the island is black like the notch itself
TEXT = "#F5F5F7"
SOFT = "#98989D"
BLUE = "#0A84FF"
# Siri glow: blue → violet → pink → orange → cyan
SIRI = ("#2F7CF6", "#8C5CF6", "#F0509C", "#FF8A3D", "#3CC8F0")
GLOW = 9                   # room around the island for the glow
SHORT_MAX = 64             # characters that still fit the capsule
CARD_W = 440
MAX_LINES = 9


def _hex(c):
    c = c.lstrip("#")
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))


def _mix(a, b, k):
    ra, rb = _hex(a), _hex(b)
    return "#%02x%02x%02x" % tuple(int(ra[i] + (rb[i] - ra[i]) * k) for i in range(3))


def siri_color(pos: float) -> str:
    """Colour on the Siri gradient at pos ∈ [0, 1) (wraps)."""
    pos = pos % 1.0
    n = len(SIRI)
    x = pos * n
    i = int(x)
    return _mix(SIRI[i % n], SIRI[(i + 1) % n], x - i)


def notch_size():
    """(width, height) of the MacBook notch in points, or None (no notch / not macOS)."""
    if OS != "Darwin":
        return None
    try:
        from AppKit import NSScreen
        s = NSScreen.mainScreen()
        top = s.safeAreaInsets().top
        if top <= 0:
            return None
        w = s.frame().size.width - s.auxiliaryTopLeftArea().size.width - s.auxiliaryTopRightArea().size.width
        return (int(w), int(top)) if 80 < w < 400 else None
    except Exception:
        return None


def wrap(text, font, width, max_lines):
    """Word-wrap to pixel width. Returns (lines, truncated)."""
    lines = []
    for para in text.split("\n"):
        words, line = para.split(), ""
        if not words:
            if lines and lines[-1]:
                lines.append("")
            continue
        for w in words:
            test = (line + " " + w).strip()
            if font.measure(test) <= width or not line:
                line = test
            else:
                lines.append(line)
                line = w
        lines.append(line)
    while lines and not lines[-1]:
        lines.pop()
    if len(lines) > max_lines:
        cut = lines[:max_lines]
        last = cut[-1]
        while last and font.measure(last + " …") > width:
            last = last[:-1]
        cut[-1] = last.rstrip() + " …"
        return cut, True
    return lines, False


def outline(x0, y0, x1, y1, r, open_top, step=9.0):
    """Points along a rounded rectangle; with open_top the top edge is skipped (hidden in the notch)."""
    r = max(1.0, min(r, (x1 - x0) / 2, (y1 - y0) / 2))
    pts = []

    def line(ax, ay, bx, by):
        n = max(1, int(math.hypot(bx - ax, by - ay) / step))
        for k in range(n):
            pts.append((ax + (bx - ax) * k / n, ay + (by - ay) * k / n))

    def arc(cx, cy, a0, a1):
        n = max(2, int(abs(a1 - a0) * r / step))
        for k in range(n):
            a = math.radians(a0 + (a1 - a0) * k / n)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))

    if open_top:
        line(x0, y0, x0, y1 - r)
        arc(x0 + r, y1 - r, 180, 90)
        line(x0 + r, y1, x1 - r, y1)
        arc(x1 - r, y1 - r, 90, 0)
        line(x1, y1 - r, x1, y0)
        pts.append((x1, y0))
    else:
        line(x0 + r, y0, x1 - r, y0)
        arc(x1 - r, y0 + r, -90, 0)
        line(x1, y0 + r, x1, y1 - r)
        arc(x1 - r, y1 - r, 0, 90)
        line(x1 - r, y1, x0 + r, y1)
        arc(x0 + r, y1 - r, 90, 180)
        line(x0, y1 - r, x0, y0 + r)
        arc(x0 + r, y0 + r, 180, 270)
        pts.append(pts[0])
    return pts


def island_polygon(x0, y0, x1, y1, r, open_top):
    pts = outline(x0, y0, x1, y1, r, open_top, step=4.0)
    if open_top:
        pts = [(x0, y0)] + pts + [(x1, y0)]
    return [c for p in pts for c in p]


class Island:
    def __init__(self, app):
        self.app = app
        self.cfg = app.cfg
        self.assistant = app.assistant
        self.notch = notch_size()
        self.win = tk.Toplevel(app.root)
        self.win.withdraw()
        self.win.title(MARKER)
        self.win.overrideredirect(True)
        self.win.wm_attributes("-topmost", True)
        self.bg = "#000000"
        if OS == "Darwin":
            try:
                self.win.wm_attributes("-transparent", True)
                self.win.configure(bg="systemTransparent")
                self.bg = "systemTransparent"
            except tk.TclError:
                pass
        elif OS == "Windows":
            try:
                self.win.configure(bg=KEY)
                self.win.wm_attributes("-transparentcolor", KEY)
                self.bg = KEY
            except tk.TclError:
                pass
        self.cv = tk.Canvas(self.win, bg=self.bg, highlightthickness=0, bd=0)
        self.cv.pack(fill="both", expand=True)
        from .typography import F
        fam = F("body")[0]
        self.f_text = tkfont.Font(root=self.win, family=fam, size=14)
        self.f_bold = tkfont.Font(root=self.win, family=fam, size=14, weight="bold")
        self.f_small = tkfont.Font(root=self.win, family=fam, size=12)
        self.ns_window = None
        self.mode = "hidden"          # hidden | thinking | short | card
        self.text = ""
        self.lines, self.truncated = [], False
        self.action = None            # (label, callback)
        self.until = 0.0
        self.shown_at = 0.0
        self.hover = False
        self.cur = list(self._collapsed())   # animated size [w, h]
        self.target = list(self.cur)
        self.box = (0, 0)             # window size
        self.glow_items = []
        self.phase = 0.0
        self.animate = self.cfg.get("animations", True)
        cv = self.cv
        cv.bind("<Button-1>", self._click)
        cv.bind("<Button-3>", lambda e: self.hide())
        cv.bind("<Button-2>", lambda e: self.hide())
        self.win.bind("<Enter>", lambda e: setattr(self, "hover", True))
        self.win.bind("<Leave>", lambda e: setattr(self, "hover", False))
        self._tick()

    # --- geometry ------------------------------------------------------------------------
    @property
    def top_h(self):
        """Height hidden by the notch (content goes below it)."""
        return self.notch[1] if self.notch else 0

    def _collapsed(self):
        return (self.notch[0], self.notch[1]) if self.notch else (120.0, 34.0)

    def _size_for(self, mode):
        nw, nh = self._collapsed()
        if mode == "thinking":
            return (nw + 96, nh) if self.notch else (150, 36)
        if mode == "rec":
            return (nw + 150, nh) if self.notch else (170, 36)
        if mode == "short":
            w = self.f_text.measure(self.text) + 56
            return (max(w, nw + 110), nh + 40) if self.notch else (max(w, 180), 44)
        if mode == "card":
            body = len(self.lines) * self.f_text.metrics("linespace")
            extra = 44 if (self.action or self.truncated) else 0
            return (CARD_W, self.top_h + 46 + body + extra + 18)
        return (nw, nh)

    def _place(self, w, h):
        """Window big enough for the island + glow, centred at the top of the screen."""
        W, H = int(w + GLOW * 2), int(h + GLOW * (1 if self.notch else 2))
        if (W, H) == self.box:
            return
        self.box = (W, H)
        sw = self.win.winfo_screenwidth()
        x = (sw - W) // 2
        y = 0 if self.notch else (32 if OS == "Darwin" else 6)
        self.win.geometry("%dx%d+%d+%d" % (W, H, x, y))
        self.cv.configure(width=W, height=H)
        if self.notch:
            self._pin_to_top(x, W, H)

    def _pin_to_top(self, x, W, H):
        """macOS keeps windows under the menu bar; lift this one above it, flush with the notch."""
        try:
            from AppKit import NSApp, NSScreen
            if self.ns_window is None:
                self.win.update_idletasks()
                for w in NSApp.windows():
                    if str(w.title()) == MARKER:
                        self.ns_window = w
                        w.setLevel_(27)                     # above the menu bar (status window level + 2)
                        w.setCollectionBehavior_(1 | 16 | 256)  # all Spaces, stationary, over full-screen apps
                        w.setHasShadow_(False)
                        break
            if self.ns_window is not None:
                top = NSScreen.mainScreen().frame().size.height
                self.ns_window.setFrameTopLeftPoint_((x, top))
        except Exception:
            self.ns_window = False

    # --- public ----------------------------------------------------------------------------------
    def show(self, text, action=None):
        text = " ".join((text or "").replace("\r", "").split(" ")).strip()
        if not text:
            return
        self.text = text
        self.action = action
        single = "\n" not in text and len(text) <= SHORT_MAX and self.f_text.measure(text) < 520
        if single and not action:
            self.mode = "short"
            self.lines, self.truncated = [text], False
        else:
            self.mode = "card"
            self.lines, self.truncated = wrap(text, self.f_text, CARD_W - 44, MAX_LINES)
        read = len(text) / (16.0 if self.mode == "card" else 18.0)
        self.until = time.time() + min(28, (6 if self.mode == "card" else 3.5) + read)
        self.shown_at = time.time()
        self._open()

    def thinking(self):
        if self.mode in ("hidden", "thinking"):
            self.mode = "thinking"
            self.until = time.time() + 60
            self._open()

    def recording(self):
        """Meeting Copilot is listening: a red dot and the running time beside the notch (also a consent cue)."""
        self.mode = "rec"
        self.until = time.time() + 10 ** 6
        self._open()

    def hide(self):
        if self.mode != "hidden":
            self.mode = "closing"
            self.target = list(self._collapsed())
            self.action = None

    def _open(self):
        self._drawn_mode = None
        self.target = list(self._size_for(self.mode))
        if not self.win.winfo_viewable():
            self.cur = list(self._collapsed())
            self.win.deiconify()
            self.win.lift()
        self._place(max(self.cur[0], self.target[0]), max(self.cur[1], self.target[1]))

    # --- interaction --------------------------------------------------------------------------------
    def _click(self, e):
        if self.mode == "rec":
            self.app.show_window()
            return
        btn = getattr(self, "btn_box", None)
        if btn and btn[0] <= e.x <= btn[2] and btn[1] <= e.y <= btn[3]:
            label, cb = self.action if self.action else (None, None)
            if self.truncated and not self.action:
                self.app.show_window()
            elif cb:
                try:
                    cb()
                except Exception:
                    pass
            self.hide()
            return
        if self.truncated:
            self.app.show_window()
        self.hide()

    # --- drawing ------------------------------------------------------------------------------------
    def _draw(self):
        cv = self.cv
        cv.delete("all")
        self.btn_box = None
        W, H = self.box
        w, h = self.cur
        x0 = (W - w) / 2
        y0 = 0 if self.notch else GLOW
        x1, y1 = x0 + w, y0 + h
        r = min(h / 2, 22) if self.mode in ("card", "closing") and h > 60 else h / 2
        if self.notch:
            r = min(r, max(8, h - self.top_h + 8), 22)
        self.shape = (x0, y0, x1, y1, r)
        # glow: a soft wide line + a crisp thin one, coloured along the edge
        pts = outline(x0, y0, x1, y1, r, bool(self.notch))
        self.glow_items = []
        n = max(1, len(pts) - 1)
        for i in range(n):
            (ax, ay), (bx, by) = pts[i], pts[i + 1]
            soft = cv.create_line(ax, ay, bx, by, width=7, capstyle="round", fill=BODY)
            sharp = cv.create_line(ax, ay, bx, by, width=2, capstyle="round", fill=BODY)
            self.glow_items.append((soft, sharp, i / n))
        cv.create_polygon(island_polygon(x0, y0, x1, y1, r, bool(self.notch)), fill=BODY, outline="", smooth=False)
        self._recolor()
        top = y0 + self.top_h
        settled = abs(self.cur[0] - self.target[0]) < 2 and abs(self.cur[1] - self.target[1]) < 2
        if self.mode == "thinking":
            nw = self.notch[0] if self.notch else 0
            cy = y0 + h / 2
            if self.notch:
                lx, rx = x0 + 22, x1 - 22
            else:
                lx, rx = x0 + 24, x1 - 40
            self.dot = cv.create_oval(lx - 7, cy - 7, lx + 7, cy + 7, fill=SIRI[0], outline="")
            self.wave = [cv.create_line(rx - 14 + k * 7, cy - 4, rx - 14 + k * 7, cy + 4, width=3, capstyle="round",
                                        fill=TEXT) for k in range(5 if not nw else 4)]
        elif self.mode == "rec":
            cy = y0 + h / 2
            lx = x0 + 22
            self.dot = cv.create_oval(lx - 5, cy - 5, lx + 5, cy + 5, fill="#FF453A", outline="")
            self.rec_text = cv.create_text(x1 - 18, cy, text="00:00", fill=TEXT, font=self.f_small, anchor="e")
        elif self.mode == "short" and settled:
            cv.create_text((x0 + x1) / 2, top + (h - self.top_h) / 2, text=self.lines[0], fill=TEXT, font=self.f_text)
        elif self.mode == "card" and settled:
            cv.create_text(x0 + 22, top + 20, text="Zukko", fill=SOFT, font=self.f_small, anchor="w")
            lh = self.f_text.metrics("linespace")
            y = top + 38
            for line in self.lines:
                cv.create_text(x0 + 22, y, text=line, fill=TEXT, font=self.f_text, anchor="nw")
                y += lh
            label = self.action[0] if self.action else (t("notch_more") if self.truncated else None)
            if label:
                bw = self.f_bold.measure(label) + 32
                bx0, by0 = x1 - 22 - bw, y + 10
                self.btn_box = (bx0, by0, bx0 + bw, by0 + 30)
                cv.create_polygon(island_polygon(bx0, by0, bx0 + bw, by0 + 30, 15, False), fill=BLUE, outline="")
                cv.create_text(bx0 + bw / 2, by0 + 15, text=label, fill="#FFFFFF", font=self.f_bold)

    def _recolor(self):
        """Move the Siri colours along the edge; strong while working, a quiet rim while reading."""
        now = time.time()
        working = self.mode == "thinking" or self.assistant.state() in ("thinking", "speaking")
        if self.mode in ("closing", "rec"):
            strength = 0.0
        elif working:
            strength = 1.0
        else:   # after an answer: a bright sweep that settles into a faint rim
            age = now - self.shown_at
            strength = max(0.18, 1.0 - age / 1.6)
        cv = self.cv
        for soft, sharp, pos in self.glow_items:
            col = siri_color(pos + self.phase)
            cv.itemconfigure(soft, fill=_mix(BODY, col, 0.38 * strength))
            cv.itemconfigure(sharp, fill=_mix(BODY, col, 0.95 * strength))

    # --- animation --------------------------------------------------------------------------------
    def _tick(self):
        delay = 150
        try:
            delay = self._frame()
        except tk.TclError:
            return
        except Exception:
            delay = 250       # never let a drawing error kill the island
        self.win.after(delay, self._tick)

    def _frame(self):
        state = self.assistant.state()
        now = time.time()
        if self.mode == "hidden":
            if getattr(self.assistant, "meeting", None) is not None:
                self.recording()
            elif state == "thinking" and self.cfg.get("notch", True) and not self.app.root.winfo_viewable():
                self.thinking()
            else:
                return 150
        if self.mode == "rec" and getattr(self.assistant, "meeting", None) is None:
            self.hide()
        if self.mode == "thinking" and state != "thinking" and now > self.until - 58:
            if state == "idle":
                self.hide()
        if self.mode in ("short", "card") and now > self.until and not self.hover and state != "speaking":
            self.hide()
        # spring towards the target size
        k = 0.32 if self.animate else 1.0
        moving = False
        for i in (0, 1):
            d = self.target[i] - self.cur[i]
            if abs(d) > 0.5:
                self.cur[i] += d * k
                moving = True
            else:
                self.cur[i] = self.target[i]
        if moving:
            self._place(max(self.cur[0], self.target[0]), max(self.cur[1], self.target[1]))
            self._draw()
        elif self.mode == "closing":
            self.mode = "hidden"
            self.win.withdraw()
            self.box = (0, 0)
            return 150
        else:
            if not self.glow_items or getattr(self, "_drawn_mode", None) != self.mode:
                self._place(*self.target)
                self._draw()
                self._drawn_mode = self.mode
            self.phase = (self.phase + (0.012 if self.animate else 0)) % 1.0
            self._recolor()
            if self.mode == "thinking":
                self._animate_thinking(now)
            elif self.mode == "rec":
                self._animate_rec(now)
                return 250
            elif state not in ("thinking", "speaking") and now - self.shown_at > 1.8:
                return 90 if self.animate else 200   # reading: the rim drifts slowly
        return 33 if self.animate else 120

    def _animate_rec(self, now):
        m = getattr(self.assistant, "meeting", None)
        try:
            if m is not None:
                from .meeting import clock
                self.cv.itemconfigure(self.rec_text, text=clock(m.seconds))
            self.cv.itemconfigure(self.dot, fill="#FF453A" if int(now * 2) % 2 == 0 else "#B3261E")
        except (tk.TclError, AttributeError):
            pass

    def _animate_thinking(self, now):
        cv = self.cv
        try:
            pulse = 0.5 + 0.5 * math.sin(now * 3.2)
            cv.itemconfigure(self.dot, fill=siri_color(self.phase * 2))
            x0, y0, x1, y1 = cv.coords(self.dot)
            cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
            r = 5 + 2.5 * pulse
            cv.coords(self.dot, cx - r, cy - r, cx + r, cy + r)
            for k, item in enumerate(self.wave):
                ax, ay, bx, by = cv.coords(item)
                mid = (ay + by) / 2
                half = 2 + 6 * abs(math.sin(now * 6 + k * 0.9))
                cv.coords(item, ax, mid - half, bx, mid + half)
        except (tk.TclError, AttributeError, ValueError):
            pass
