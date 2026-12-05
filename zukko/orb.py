"""Zukko Orb — a small floating glass assistant, like a Dynamic Island for the desktop.

States (taken from Assistant.state()):
  idle       a glass orb with the Zukko mark that slowly "breathes"
  listening  stretches into a capsule; bars move with your voice
  thinking   a gold arc circles the orb
  speaking   capsule bars pulse while Zukko talks
After an answer a compact glass card slides out with the reply and a small
input. The expand button opens the full chat window.

Everything is drawn as vectors (crisp on Retina, visible on transparent macOS
windows). On macOS, real frosted glass (NSVisualEffectView) is added behind the
shapes when available.
"""

from __future__ import annotations

import math
import platform
import random
import time
import tkinter as tk
import tkinter.font as tkfont

from . import NAME, config
from .i18n import t
from .widgets import C, RoundEntry, draw_mark, round_rect

OS = platform.system()
KEY = "#010203"  # Windows transparent colour
MARKER = "ZukkoOrbWindow"

ORB = 62           # orb diameter
CAP_W, CAP_H = 240, 58
CARD_W = 360
PAD = 14
GAP = 18
BARS = 11

GLASS = "#11243C"       # body
SHEEN = "#1B3656"       # top highlight
RIM = "#4C6F98"         # hairline


def _hex(c):
    c = c.lstrip("#")
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))


def _mix(a, b, k):
    ra, rb = _hex(a), _hex(b)
    return "#%02x%02x%02x" % tuple(int(ra[i] + (rb[i] - ra[i]) * k) for i in range(3))


class Orb:
    def __init__(self, app):
        self.app = app
        self.cfg = app.cfg
        self.assistant = app.assistant
        self.win = tk.Toplevel(app.root)
        self.win.title(MARKER)
        self.win.overrideredirect(True)
        self.win.wm_attributes("-topmost", True)
        self.transparent = None
        if OS == "Darwin":
            try:
                self.win.wm_attributes("-transparent", True)
                self.win.configure(bg="systemTransparent")
                self.transparent = "systemTransparent"
            except tk.TclError:
                pass
        elif OS == "Windows":
            try:
                self.win.configure(bg=KEY)
                self.win.wm_attributes("-transparentcolor", KEY)
                self.transparent = KEY
            except tk.TclError:
                pass
        self.bg = self.transparent or C["bg"]
        self.canvas = tk.Canvas(self.win, bg=self.bg, highlightthickness=0, bd=0)
        self.canvas.pack(fill="both", expand=True)
        fam = tkfont.nametofont("TkDefaultFont").actual("family")
        self.font = (fam, 13)
        self.font_small = (fam, 11)
        self.font_bold = (fam, 12, "bold")

        self.native = None  # macOS frosted glass
        if OS == "Darwin" and self.transparent and self.cfg.get("native_glass", False) and not self.cfg.get("_safe_mode"):
            try:
                from .mac_glass import MacGlass
                self.native = MacGlass(self.win, MARKER)
            except Exception:
                self.native = None

        self.state = None
        self.levels = [0.0] * BARS
        self.smooth = 0.0
        self.angle = 0
        self.card = None
        self.card_until = 0
        self.partial = ""
        self.hover = False
        self.entry_box = None
        self._drag = None
        self.animate = self.cfg.get("animations", True)
        self.head = (0, 0, ORB, ORB)

        cv = self.canvas
        cv.bind("<Button-1>", self._press)
        cv.bind("<B1-Motion>", self._motion)
        cv.bind("<ButtonRelease-1>", self._release)
        cv.bind("<Double-Button-1>", lambda e: self.app.show_window())
        cv.bind("<Button-3>", self._menu)
        cv.bind("<Button-2>", self._menu)
        cv.bind("<Control-Button-1>", self._menu)
        self.win.bind("<Enter>", lambda e: setattr(self, "hover", True))
        self.win.bind("<Leave>", lambda e: setattr(self, "hover", False))
        self._layout(force=True)
        self._tick()

    # --- Public -----------------------------------------------------------------
    def on_message(self, who: str, text: str):
        if not text:
            return
        if who == "user":
            self.card = {"user": text, "bot": ""}
        else:
            self.card = self.card or {"user": "", "bot": ""}
            self.card["bot"] = text
        self.card_until = time.time() + 12 + len(text) / 25.0
        self._layout(force=True)

    def on_partial(self, text: str):
        if text != self.partial:
            self.partial = text
            if self.state == "listening":
                self._layout(force=True)

    def show(self):
        self.win.deiconify()
        self.win.lift()

    def hide(self):
        self.win.withdraw()

    def open_card(self):
        self.card = self.card or {"user": "", "bot": ""}
        self.card_until = time.time() + 30
        self._layout(force=True)
        if self.entry_box:
            self.entry_box.entry.focus_force()

    # --- Drawing helpers ----------------------------------------------------------
    def _glass(self, x0, y0, x1, y1, r, tag):
        """A glass-style rounded shape: body, top sheen, hairline and turquoise rim."""
        cv = self.canvas
        if not self.native:
            round_rect(cv, x0, y0, x1, y1, r, fill=GLASS, tags=tag)
            sheen_h = (y1 - y0) * 0.5
            round_rect(cv, x0 + 2, y0 + 2, x1 - 2, y0 + sheen_h, max(2, r - 2), fill=SHEEN, tags=tag)
        round_rect(cv, x0, y0, x1, y1, r, fill="", outline=RIM, width=1, tags=tag)
        round_rect(cv, x0 - 1.5, y0 - 1.5, x1 + 1.5, y1 + 1.5, r + 1.5, fill="", outline=_mix(C["accent"], GLASS, 0.45), width=1.5, tags=tag)

    # --- Geometry -----------------------------------------------------------------
    def _position(self):
        return self.cfg.get("orb_position", "top")

    def _layout(self, force=False):
        state = self.assistant.state()
        if not force and state == self.state:
            return
        self.state = state
        cv = self.canvas
        refocus, typed = False, ""
        if self.entry_box is not None:
            try:
                refocus = self.entry_box.focus_get() == self.entry_box.entry
                typed = self.entry_box.get()
            except (tk.TclError, KeyError):
                pass
            self.entry_box.destroy()
            self.entry_box = None
        cv.delete("all")
        card_open = self.card is not None
        wide = state in ("listening", "speaking")
        head_w = CAP_W if wide else ORB
        head_h = CAP_H if wide else ORB
        partial_h = 26 if state == "listening" and self.partial else 0
        card_h = self._card_height() if card_open else 0
        W = max(head_w, CARD_W if card_open else 0) + PAD * 2
        H = head_h + PAD * 2 + partial_h + (card_h + GAP if card_open else 0)
        top = self._position() == "top"
        sw, sh = self.win.winfo_screenwidth(), self.win.winfo_screenheight()
        ox = self.cfg.get("orb_x")
        x = int(ox - W / 2) if isinstance(ox, (int, float)) else (sw - W) // 2
        y = (40 if OS == "Darwin" else 8) if top else sh - H - (86 if OS == "Darwin" else 56)
        self.win.geometry("%dx%d+%d+%d" % (W, H, max(0, x), max(0, y)))
        cv.configure(width=W, height=H)
        cx = W // 2
        head_cy = PAD + head_h // 2 if top else H - PAD - head_h // 2
        self.head = (cx, head_cy, head_w, head_h)
        shapes = [(cx - head_w // 2, head_cy - head_h // 2, head_w, head_h, head_h // 2)]
        self._draw_head(cx, head_cy, head_w, head_h, wide)
        if partial_h:
            py = head_cy + head_h // 2 + 14 if top else head_cy - head_h // 2 - 14
            cv.create_text(cx, py, text="“%s”" % self.partial[-46:], fill=C["text"], font=self.font_small)
        if card_open:
            card_y = PAD + head_h + partial_h + GAP if top else PAD
            self._draw_card(cx, card_y, card_h, typed)
            shapes.append((cx - CARD_W // 2, card_y, CARD_W, card_h, 24))
            if refocus and self.entry_box:
                self.entry_box.entry.focus_force()
        if self.native:
            try:
                self.native.set_shapes(shapes)
            except Exception:
                self.native = None
                self._layout(force=True)

    def _draw_head(self, cx, cy, w, h, wide):
        cv = self.canvas
        self._glass(cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2, h / 2, "head")
        self.ring = cv.create_oval(0, 0, 0, 0, outline=C["accent"], width=2, state="hidden")
        self.segments = [cv.create_arc(0, 0, 0, 0, start=0, extent=18, style="arc", width=2,
                                       outline=C["accent"] if i % 3 else "#F5A524", state="hidden")
                         for i in range(12)] if not wide else []
        self.arc = cv.create_arc(0, 0, 0, 0, start=0, extent=110, style="arc", outline=C["gold"], width=3, state="hidden")
        self.bar_items = []
        if wide:
            mx = cx - w / 2 + h / 2 + 2
            draw_mark(cv, mx, cy + 2, 30)
            x0 = mx + 30
            usable = (cx + w / 2 - 24) - x0
            gap = usable / BARS
            for i in range(BARS):
                bx = x0 + i * gap + gap / 2
                self.bar_items.append((cv.create_line(bx, cy, bx, cy, fill=C["accent"], width=4, capstyle="round"), bx))
        else:
            draw_mark(cv, cx, cy + 2, 40)

    def _card_text(self):
        return (self.card or {}).get("bot") or t("orb_hint")

    def _card_height(self):
        tmp = self.canvas.create_text(0, 0, text=self._card_text(), width=CARD_W - 44, font=self.font, anchor="nw")
        bbox = self.canvas.bbox(tmp)
        self.canvas.delete(tmp)
        text_h = (bbox[3] - bbox[1]) if bbox else 20
        user_h = 24 if self.card and self.card.get("user") else 0
        return 18 + 26 + 10 + user_h + text_h + 16 + 40 + 16

    def _draw_card(self, cx, y, h, typed=""):
        cv = self.canvas
        x0, x1 = cx - CARD_W / 2, cx + CARD_W / 2
        self._glass(x0, y, x1, y + h, 24, "card")
        left, right = x0 + 22, x1 - 22
        hy = y + 18 + 13
        # header: mark + name, expand + close
        draw_mark(cv, left + 11, hy + 1, 22, star=True)
        cv.create_text(left + 30, hy, text=self.cfg.get("name", NAME), fill=C["text"], font=self.font_bold, anchor="w")
        ex = right - 34
        for tag, x in (("expand", ex), ("close", right - 6)):
            cv.create_oval(x - 13, hy - 13, x + 13, hy + 13, fill="" if self.native else SHEEN, outline=RIM, tags=tag)
        cv.create_line(ex - 4, hy + 4, ex + 4, hy - 4, fill=C["text"], width=2, capstyle="round", tags="expand")
        cv.create_line(ex, hy - 4, ex + 4, hy - 4, ex + 4, hy, fill=C["text"], width=2, capstyle="round", tags="expand")
        cv.create_line(ex - 4, hy, ex - 4, hy + 4, ex, hy + 4, fill=C["text"], width=2, capstyle="round", tags="expand")
        qx = right - 6
        cv.create_line(qx - 4, hy - 4, qx + 4, hy + 4, fill=C["text"], width=2, capstyle="round", tags="close")
        cv.create_line(qx - 4, hy + 4, qx + 4, hy - 4, fill=C["text"], width=2, capstyle="round", tags="close")
        cv.tag_bind("expand", "<Button-1>", lambda e: (self.app.show_window(), "break")[1])
        cv.tag_bind("close", "<Button-1>", lambda e: (self._close_card(), "break")[1])
        ty = y + 18 + 26 + 10
        if self.card.get("user"):
            cv.create_text(left, ty, text="“%s”" % self.card["user"][:70], fill=C["accent"], font=self.font_small, anchor="nw")
            ty += 24
        cv.create_text(left, ty, text=self._card_text(), width=CARD_W - 44, fill=C["text"], font=self.font, anchor="nw")
        box = RoundEntry(self.win, width=CARD_W - 44, height=40, fill="#0C1B2E", font=self.font,
                         placeholder=t("orb_hint"), bg=self.bg if self.native else GLASS)
        if typed:
            box.entry.insert(0, typed)
        box.entry.bind("<Return>", self._send)
        box.entry.bind("<Escape>", lambda e: self._close_card())
        box.entry.bind("<FocusIn>", lambda e: setattr(self, "card_until", time.time() + 60), add="+")
        box.entry.bind("<Button-1>", lambda e: box.entry.focus_force(), add="+")
        cv.create_window(cx, y + h - 16 - 20, window=box)
        self.entry_box = box

    # --- Interaction ----------------------------------------------------------------
    def _send(self, _e=None):
        text = self.entry_box.get().strip() if self.entry_box else ""
        if text:
            self.entry_box.delete_text()
            self.assistant.handle(text)

    def _close_card(self):
        self.card = None
        self._layout(force=True)

    def _in_head(self, x, y):
        cx, cy, w, h = self.head
        return abs(x - cx) <= w / 2 and abs(y - cy) <= h / 2

    def _press(self, e):
        self._drag = (e.x_root, e.y_root, self.win.winfo_x(), False) if self._in_head(e.x, e.y) else None

    def _motion(self, e):
        if not self._drag:
            return
        x0, y0, wx, moved = self._drag
        dx = e.x_root - x0
        if abs(dx) > 4 or moved:
            self._drag = (x0, y0, wx, True)
            self.win.geometry("+%d+%d" % (wx + dx, self.win.winfo_y()))

    def _release(self, e):
        if not self._drag:
            return
        moved = self._drag[3]
        self._drag = None
        if moved:
            self.cfg["orb_x"] = self.win.winfo_x() + self.win.winfo_width() // 2
            config.save(self.cfg)
            return
        if self.assistant.listener:
            self.assistant.wake()
            self._layout(force=True)
        else:
            self.open_card()

    def _menu(self, e):
        m = tk.Menu(self.win, tearoff=0)
        m.add_command(label=t("orb_open"), command=self.app.show_window)
        m.add_command(label=t("orb_type"), command=self.open_card)
        m.add_command(label=t("orb_settings"), command=self.app.open_settings)
        m.add_separator()
        pos = self._position()
        m.add_command(label=("✓ " if pos == "top" else "   ") + t("orb_top"), command=lambda: self._set_pos("top"))
        m.add_command(label=("✓ " if pos == "bottom" else "   ") + t("orb_bottom"), command=lambda: self._set_pos("bottom"))
        m.add_command(label=t("orb_center"), command=self._center)
        m.add_separator()
        m.add_command(label=t("orb_quit", name=self.cfg.get("name", NAME)), command=self.app.close)
        try:
            m.tk_popup(e.x_root, e.y_root)
        finally:
            m.grab_release()

    def _set_pos(self, pos):
        self.cfg["orb_position"] = pos
        config.save(self.cfg)
        self._layout(force=True)

    def _center(self):
        self.cfg.pop("orb_x", None)
        config.save(self.cfg)
        self._layout(force=True)

    # --- Animation ------------------------------------------------------------------
    def _tick(self):
        try:
            self._frame()
        except tk.TclError:
            return
        delay = 40 if self.state in ("listening", "speaking", "thinking") else 70
        self.win.after(delay if self.animate else 250, self._tick)

    def _frame(self):
        now = time.time()
        if self.card and now > self.card_until and not self.hover and not (self.entry_box and self.entry_box.get()):
            self.card = None
            self._layout(force=True)
        self._layout()
        cv = self.canvas
        cx, cy, w, h = self.head
        state = self.state
        if state == "idle":
            # arc-reactor: a segmented ring slowly turning + a breathing inner glow
            self.angle = (self.angle + (1.5 if self.animate else 0)) % 360
            r = ORB / 2 + 8
            for i, seg in enumerate(self.segments):
                cv.coords(seg, cx - r, cy - r, cx + r, cy + r)
                cv.itemconfigure(seg, start=self.angle + i * 30, state="normal")
            shade = 0.5 + 0.5 * math.sin(now * 1.6)
            r2 = ORB / 2 + 3
            cv.coords(self.ring, cx - r2, cy - r2, cx + r2, cy + r2)
            cv.itemconfigure(self.ring, state="normal", outline=_mix(C["line"], C["accent"], shade), width=1)
        elif state == "thinking":
            r = ORB / 2 + 7
            self.angle = (self.angle + 12) % 360
            cv.coords(self.arc, cx - r, cy - r, cx + r, cy + r)
            cv.itemconfigure(self.arc, state="normal", start=self.angle)
        elif state in ("listening", "speaking"):
            if state == "listening":
                target = self.assistant.level
            else:
                target = 0.35 + 0.35 * abs(math.sin(now * 7)) + random.random() * 0.2
            self.smooth += (target - self.smooth) * 0.35
            max_h = h - 24
            for i, (item, bx) in enumerate(self.bar_items):
                wave = 0.55 + 0.45 * math.sin(now * 9 + i * 0.75)
                lvl = max(0.08, min(1.0, self.smooth * wave * 1.4 + 0.05))
                self.levels[i] += (lvl - self.levels[i]) * 0.5
                half = max(2, self.levels[i] * max_h / 2)
                cv.coords(item, bx, cy - half, bx, cy + half)
                color = C["gold"] if state == "speaking" and i % 3 == 1 else C["accent"]
                cv.itemconfigure(item, fill=color)
