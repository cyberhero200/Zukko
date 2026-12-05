"""Zukko Orb — a small floating glass assistant, like a Dynamic Island for the desktop.

States (taken from Assistant.state()):
  idle       a glass orb with the Zukko mark that slowly "breathes"
  listening  stretches into a capsule; bars move with your voice
  thinking   a gold arc circles the orb
  speaking   capsule bars pulse while Zukko talks
After an answer a compact glass card slides out with the reply and a
small input. The expand button opens the full chat window.

Pure tkinter + Pillow (for the glass). Works on Windows, macOS and Linux;
true transparency on macOS and Windows, a dark rounded window on Linux.
"""

from __future__ import annotations

import math
import platform
import random
import time
import tkinter as tk
import tkinter.font as tkfont
from pathlib import Path

from . import NAME, config
from .i18n import t
from .widgets import C

ASSETS = Path(__file__).resolve().parent / "assets"
OS = platform.system()
KEY = "#010203"  # Windows transparent colour

try:
    from PIL import Image, ImageDraw, ImageFilter, ImageTk
    HAVE_PIL = True
except Exception:  # Pillow missing: draw flat shapes instead
    HAVE_PIL = False

ORB = 60          # orb diameter
CAP_W, CAP_H = 236, 56
CARD_W = 340
PAD = 18          # room for the soft shadow
BARS = 11
GAP = 20          # space between orb and card (room for the breathing ring)


def _hex(c):
    c = c.lstrip("#")
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))


class Glass:
    """Renders Liquid-Glass-style shapes (gradient body, top sheen, hairline rim, soft shadow)."""

    def __init__(self, flatten_to=None):
        self.flatten_to = flatten_to  # None = keep alpha (macOS); colour = flatten (Windows/Linux)
        self.cache = {}

    def shape(self, w, h, radius):
        key = (w, h, radius)
        if key in self.cache:
            return self.cache[key]
        img = self._render(w, h, radius)
        photo = ImageTk.PhotoImage(img)
        self.cache[key] = photo
        return photo

    def _render(self, w, h, r):
        W, H = w + PAD * 2, h + PAD * 2
        img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        box = (PAD, PAD, PAD + w - 1, PAD + h - 1)
        # soft shadow
        sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(sh).rounded_rectangle((PAD, PAD + 5, PAD + w - 1, PAD + h + 3), r, fill=(0, 0, 0, 120))
        img = Image.alpha_composite(img, sh.filter(ImageFilter.GaussianBlur(9)))
        # body: vertical gradient, slightly translucent
        top, bottom = (34, 62, 96), (9, 20, 37)
        grad = Image.new("RGBA", (W, H))
        gd = ImageDraw.Draw(grad)
        for y in range(H):
            k = min(1, max(0, (y - PAD) / max(1, h)))
            col = tuple(int(top[i] + (bottom[i] - top[i]) * k) for i in range(3))
            gd.line([(0, y), (W, y)], fill=col + (232,))
        mask = Image.new("L", (W, H), 0)
        ImageDraw.Draw(mask).rounded_rectangle(box, r, fill=255)
        img.paste(grad, (0, 0), mask)
        # top sheen (the "glass" highlight)
        sheen = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        sd = ImageDraw.Draw(sheen)
        sh_h = max(6, int(h * 0.48))
        for y in range(sh_h):
            a = int(52 * (1 - y / sh_h) ** 1.6)
            sd.line([(PAD, PAD + y), (PAD + w, PAD + y)], fill=(255, 255, 255, a))
        smask = Image.new("L", (W, H), 0)
        ImageDraw.Draw(smask).rounded_rectangle((PAD + 1, PAD + 1, PAD + w - 2, PAD + h - 2), max(1, r - 1), fill=255)
        img = Image.alpha_composite(img, Image.composite(sheen, Image.new("RGBA", (W, H), (0, 0, 0, 0)), smask))
        # hairline rims: white inner, turquoise outer glow
        rim = ImageDraw.Draw(img)
        rim.rounded_rectangle(box, r, outline=(255, 255, 255, 70), width=1)
        glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(glow).rounded_rectangle(box, r, outline=_hex(C["accent"]) + (110,), width=2)
        img = Image.alpha_composite(img, glow.filter(ImageFilter.GaussianBlur(1.2)))
        if self.flatten_to:
            bg = Image.new("RGBA", (W, H), _hex(self.flatten_to) + (255,))
            alpha = img.split()[3]
            if self.flatten_to == KEY:  # hard edge for Windows colour-key transparency
                solid = alpha.point(lambda a: 255 if a > 150 else 0)
                body = Image.alpha_composite(Image.new("RGBA", (W, H), _hex(C["bg"]) + (255,)), img)
                bg.paste(body, (0, 0), solid)
                img = bg
            else:
                img = Image.alpha_composite(bg, img)
        return img


class Orb:
    def __init__(self, app):
        self.app = app
        self.cfg = app.cfg
        self.assistant = app.assistant
        root = app.root
        self.win = tk.Toplevel(root)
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
        bg = self.transparent or C["bg"]
        self.canvas = tk.Canvas(self.win, bg=bg, highlightthickness=0, bd=0)
        self.canvas.pack(fill="both", expand=True)
        self.glass = Glass(None if OS == "Darwin" and self.transparent else (KEY if self.transparent == KEY else C["bg"])) if HAVE_PIL else None
        fam = tkfont.nametofont("TkDefaultFont").actual("family")
        self.font = (fam, 12)
        self.font_small = (fam, 10)
        self.font_bold = (fam, 12, "bold")
        try:
            self.mark = tk.PhotoImage(file=str(ASSETS / "mark-48.png"))
            self.mark_small = tk.PhotoImage(file=str(ASSETS / "mark-32.png"))
        except tk.TclError:
            self.mark = self.mark_small = None

        self.state = None
        self.levels = [0.0] * BARS
        self.smooth = 0.0
        self.angle = 0
        self.card = None          # dict with user/bot text while the card is open
        self.card_until = 0
        self.partial = ""
        self.hover = False
        self.entry = None
        self._drag = None
        self.animate = self.cfg.get("animations", True)

        self.canvas.bind("<Button-1>", self._press)
        self.canvas.bind("<B1-Motion>", self._motion)
        self.canvas.bind("<ButtonRelease-1>", self._release)
        self.canvas.bind("<Double-Button-1>", lambda e: self.app.show_window())
        self.canvas.bind("<Button-3>", self._menu)
        self.canvas.bind("<Button-2>", self._menu)  # macOS right-click on some mice
        self.canvas.bind("<Control-Button-1>", self._menu)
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
        self.card = self.card or {"user": "", "bot": t("orb_hint")}
        self.card_until = time.time() + 30
        self._layout(force=True)
        if self.entry:
            self.entry.focus_force()

    # --- Geometry -----------------------------------------------------------------
    def _position(self):
        return self.cfg.get("orb_position", "top")

    def _layout(self, force=False):
        state = self.assistant.state()
        card_open = self.card is not None
        if not force and state == self.state:
            return
        self.state = state
        cv = self.canvas
        cv.delete("all")
        refocus = False
        if self.entry is not None:
            try:
                refocus = self.entry.focus_get() == self.entry
            except (tk.TclError, KeyError):
                refocus = False
            self.entry.destroy()
            self.entry = None
        wide = state in ("listening", "speaking")
        head_w = CAP_W if wide else ORB
        head_h = CAP_H if wide else ORB
        partial_h = 26 if state == "listening" and self.partial else 0
        card_h = self._card_height() if card_open else 0
        W = max(head_w, CARD_W if card_open else 0) + PAD * 2
        H = head_h + PAD * 2 + partial_h + (card_h + GAP if card_open else 0)
        top = self._position() == "top"
        sw, sh = self.win.winfo_screenwidth(), self.win.winfo_screenheight()
        x = self.cfg.get("orb_x")
        x = int(x - W / 2) if isinstance(x, (int, float)) else (sw - W) // 2
        if top:
            y = 38 if OS == "Darwin" else 8
        else:
            y = sh - H - (84 if OS == "Darwin" else 56)
        self.win.geometry("%dx%d+%d+%d" % (W, H, max(0, x), max(0, y)))
        cx = W // 2
        head_cy = PAD + head_h // 2 if top else H - PAD - head_h // 2
        self.head = (cx, head_cy, head_w, head_h)
        self._draw_head(cx, head_cy, head_w, head_h, wide)
        if partial_h:
            py = head_cy + head_h // 2 + 14 if top else head_cy - head_h // 2 - 14
            cv.create_text(cx, py, text="… " + self.partial[-48:], fill=C["text"], font=self.font_small)
        if card_open:
            if top:
                card_y = PAD + head_h + partial_h + GAP
            else:
                card_y = PAD
            self._draw_card(cx, card_y, card_h)
            if refocus and self.entry:
                self.entry.focus_force()

    def _rounded(self, cx, cy, w, h, r, tag):
        if self.glass:
            img = self.glass.shape(w, h, r)
            self.canvas.create_image(cx, cy, image=img, tags=tag)
        else:
            x0, y0, x1, y1 = cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2
            self.canvas.create_rectangle(x0, y0, x1, y1, fill=C["panel"], outline=C["accent"], tags=tag)

    def _draw_head(self, cx, cy, w, h, wide):
        cv = self.canvas
        self._rounded(cx, cy, w, h, h // 2, "head")
        self.ring = cv.create_oval(0, 0, 0, 0, outline=C["accent"], width=2, state="hidden")
        self.arc = cv.create_arc(0, 0, 0, 0, start=0, extent=100, style="arc", outline=C["gold"], width=3, state="hidden")
        self.bar_items = []
        if wide:
            mx = cx - w // 2 + h // 2
            if self.mark_small:
                cv.create_image(mx, cy, image=self.mark_small)
            x0 = mx + 30
            gap = (w - (x0 - (cx - w // 2)) - 26) / BARS
            for i in range(BARS):
                bx = x0 + i * gap + gap / 2
                self.bar_items.append((cv.create_line(bx, cy, bx, cy, fill=C["accent"], width=4, capstyle="round"), bx))
        else:
            if self.mark:
                cv.create_image(cx, cy, image=self.mark)
            else:
                cv.create_text(cx, cy, text="Z", fill=C["accent"], font=(self.font[0], 22, "bold"))

    def _card_height(self):
        tmp = self.canvas.create_text(0, 0, text=self._card_text(), width=CARD_W - 40, font=self.font, anchor="nw")
        bbox = self.canvas.bbox(tmp)
        self.canvas.delete(tmp)
        text_h = (bbox[3] - bbox[1]) if bbox else 20
        user_h = 20 if self.card and self.card.get("user") else 0
        return 16 + user_h + text_h + 14 + 36 + 14

    def _card_text(self):
        return (self.card or {}).get("bot") or "…"

    def _draw_card(self, cx, y, h):
        cv = self.canvas
        self._rounded(cx, y + h / 2, CARD_W, h, 22, "card")
        left, right = cx - CARD_W / 2 + 20, cx + CARD_W / 2 - 20
        ty = y + 16
        if self.card.get("user"):
            cv.create_text(right - 44, ty, text=self.card["user"][:60], fill=C["accent"], font=self.font_small, anchor="ne")
            ty += 20
        cv.create_text(left, ty, text=self._card_text(), width=CARD_W - 40, fill=C["text"], font=self.font, anchor="nw")
        # expand + close icons (drawn, no emoji)
        ex, ey = right - 22, y + 18
        cv.create_line(ex - 5, ey + 5, ex + 5, ey - 5, fill=C["muted"], width=2, tags="expand")
        cv.create_line(ex + 1, ey - 5, ex + 5, ey - 5, ex + 5, ey - 1, fill=C["muted"], width=2, tags="expand")
        cv.create_line(ex - 5, ey + 1, ex - 5, ey + 5, ex - 1, ey + 5, fill=C["muted"], width=2, tags="expand")
        cv.create_rectangle(ex - 9, ey - 9, ex + 9, ey + 9, outline="", fill="", tags="expand")
        qx = right - 2
        cv.create_line(qx - 5, ey - 5, qx + 5, ey + 5, fill=C["muted"], width=2, tags="close")
        cv.create_line(qx - 5, ey + 5, qx + 5, ey - 5, fill=C["muted"], width=2, tags="close")
        cv.create_rectangle(qx - 9, ey - 9, qx + 9, ey + 9, outline="", fill="", tags="close")
        cv.tag_bind("expand", "<Button-1>", lambda e: (self.app.show_window(), "break")[1])
        cv.tag_bind("close", "<Button-1>", lambda e: (self._close_card(), "break")[1])
        # small input
        self.entry = tk.Entry(self.win, font=self.font, bg="#0E2238", fg=C["text"], insertbackground=C["accent"],
                              bd=0, highlightthickness=1, highlightbackground="#2A4B6E", highlightcolor=C["accent"],
                              relief="flat")
        self.entry.bind("<Return>", self._send)
        self.entry.bind("<Escape>", lambda e: self._close_card())
        self.entry.bind("<FocusIn>", lambda e: setattr(self, "card_until", time.time() + 60))
        self.entry.bind("<Button-1>", lambda e: self.entry.focus_force())
        cv.create_window(cx, y + h - 14 - 18, window=self.entry, width=CARD_W - 40, height=34)

    # --- Interaction ----------------------------------------------------------------
    def _send(self, _e=None):
        text = self.entry.get().strip() if self.entry else ""
        if text:
            self.entry.delete(0, "end")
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
        if self.card and now > self.card_until and not self.hover and not (self.entry and self.entry.get()):
            self.card = None
            self._layout(force=True)
        self._layout()
        cv = self.canvas
        cx, cy, w, h = self.head
        state = self.state
        if state == "idle":
            r = ORB / 2 + 5 + (math.sin(now * 1.6) * 2.5 if self.animate else 0)
            cv.coords(self.ring, cx - r, cy - r, cx + r, cy + r)
            shade = 0.5 + 0.5 * math.sin(now * 1.6)
            cv.itemconfigure(self.ring, state="normal", outline=_mix(C["user"], C["accent"], shade), width=2)
        elif state == "thinking":
            r = ORB / 2 + 6
            self.angle = (self.angle + 12) % 360
            cv.coords(self.arc, cx - r, cy - r, cx + r, cy + r)
            cv.itemconfigure(self.arc, state="normal", start=self.angle)
        elif state in ("listening", "speaking"):
            if state == "listening":
                target = self.assistant.level
            else:
                target = 0.35 + 0.35 * abs(math.sin(now * 7)) + random.random() * 0.2
            self.smooth += (target - self.smooth) * 0.35
            max_h = h - 22
            for i, (item, bx) in enumerate(self.bar_items):
                wave = 0.55 + 0.45 * math.sin(now * 9 + i * 0.75)
                lvl = max(0.08, min(1.0, self.smooth * wave * 1.4 + 0.05))
                self.levels[i] += (lvl - self.levels[i]) * 0.5
                half = max(2, self.levels[i] * max_h / 2)
                cv.coords(item, bx, cy - half, bx, cy + half)
                color = C["gold"] if state == "speaking" and i % 3 == 1 else C["accent"]
                cv.itemconfigure(item, fill=color)


def _mix(a, b, k):
    ra, rb = _hex(a), _hex(b)
    return "#%02x%02x%02x" % tuple(int(ra[i] + (rb[i] - ra[i]) * k) for i in range(3))
