"""Zukko Island: Zukko lives in the notch.

Move the pointer to the notch (or the top centre of a screen without one) and a black panel drops
out of it: volume and brightness sliders, the mic, what's playing with its controls, four quick
tiles (sound, keep awake, timer, today) and a field to type to Zukko.

On a MacBook with a notch the black island grows out of the notch itself (its top edge hides behind
the bezel). Elsewhere it is a black pill under the top edge of the screen.

  listening a capsule under the notch with what you are saying, Siri glow running along its edge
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
TEXT = "#FFFFFF"
SOFT = "#B4B4BA"
BLUE = "#0A84FF"
# Siri glow: blue → violet → pink → orange → cyan
# Zukko's own glow: turquoise → cyan → blue → violet → gold (the colours of the mark)
SIRI = ("#45E3D3", "#1FB5C8", "#2F7CF6", "#8C5CF6", "#F5BE3D")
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


RIM_N = 48


def outline_n(x0, y0, x1, y1, r, open_top, n=RIM_N):
    """The outline resampled to exactly n+1 evenly spaced points (so the rim items can just be moved)."""
    pts = outline(x0, y0, x1, y1, r, open_top, step=3.0)
    if len(pts) < 2:
        return [pts[0]] * (n + 1) if pts else [(x0, y0)] * (n + 1)
    dist = [0.0]
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        dist.append(dist[-1] + math.hypot(bx - ax, by - ay))
    total = dist[-1] or 1.0
    out, j = [], 0
    for k in range(n + 1):
        want = total * k / n
        while j < len(dist) - 2 and dist[j + 1] < want:
            j += 1
        seg = (dist[j + 1] - dist[j]) or 1.0
        f = min(1.0, max(0.0, (want - dist[j]) / seg))
        (ax, ay), (bx, by) = pts[j], pts[j + 1]
        out.append((ax + (bx - ax) * f, ay + (by - ay) * f))
    return out


def island_polygon(x0, y0, x1, y1, r, open_top):
    pts = outline(x0, y0, x1, y1, r, open_top, step=4.0)
    if open_top:
        pts = [(x0, y0)] + pts + [(x1, y0)]
    return [c for p in pts for c in p]


LINE = "#48484C"            # the panel's hairline edge
TILE = "#1C1C1E"
CARD = "#121214"
ORANGE = "#FF9F0A"
RED = "#FF453A"
HUB_W = 640
ACCENT = "#45E3D3"         # Zukko turquoise
ON_ACCENT = "#06201D"
GOLD = "#F5BE3D"


# --- icons, drawn so they look the same on every computer -------------------------------------------
def icon(cv, name, cx, cy, s, col, tags=()):
    k = dict(fill=col, outline="", tags=tags)
    ln = dict(fill=col, width=max(1.6, s * 0.09), capstyle="round", joinstyle="round", tags=tags)
    if name in ("speaker", "muted", "mixer"):
        cv.create_polygon(cx - s * .45, cy - s * .16, cx - s * .22, cy - s * .16, cx + s * .04, cy - s * .4,
                          cx + s * .04, cy + s * .4, cx - s * .22, cy + s * .16, cx - s * .45, cy + s * .16, **k)
        if name == "muted":
            cv.create_line(cx + s * .18, cy - s * .16, cx + s * .46, cy + s * .16, **ln)
            cv.create_line(cx + s * .18, cy + s * .16, cx + s * .46, cy - s * .16, **ln)
        else:
            for r in (s * .22, s * .4):
                cv.create_arc(cx + s * .04 - r, cy - r, cx + s * .04 + r, cy + r, start=-50, extent=100, style="arc",
                              outline=col, width=ln["width"], tags=tags)
    elif name == "sun":
        r = s * .2
        cv.create_oval(cx - r, cy - r, cx + r, cy + r, **k)
        for i in range(8):
            a = math.pi / 4 * i
            cv.create_line(cx + math.cos(a) * r * 1.6, cy + math.sin(a) * r * 1.6, cx + math.cos(a) * r * 2.3,
                           cy + math.sin(a) * r * 2.3, **ln)
    elif name == "mic":
        w = s * .26
        cv.create_line(cx, cy - s * .32, cx, cy - s * .02, fill=col, width=w, capstyle="round", tags=tags)
        cv.create_arc(cx - s * .3, cy - s * .38, cx + s * .3, cy + s * .2, start=200, extent=140, style="arc",
                      outline=col, width=ln["width"], tags=tags)
        cv.create_line(cx, cy + s * .2, cx, cy + s * .38, **ln)
    elif name == "play":
        cv.create_polygon(cx - s * .3, cy - s * .4, cx + s * .4, cy, cx - s * .3, cy + s * .4, **k)
    elif name == "pause":
        for dx in (-s * .17, s * .17):
            cv.create_line(cx + dx, cy - s * .34, cx + dx, cy + s * .34, fill=col, width=s * .2, capstyle="round", tags=tags)
    elif name in ("next", "prev"):
        d = 1 if name == "next" else -1
        for ox in (-s * .22, s * .22):
            x = cx + ox * d
            cv.create_polygon(x - d * s * .24, cy - s * .3, x + d * s * .24, cy, x - d * s * .24, cy + s * .3, **k)
    elif name == "note":
        cv.create_oval(cx - s * .32, cy + s * .08, cx - s * .02, cy + s * .34, **k)
        cv.create_line(cx - s * .04, cy + s * .2, cx - s * .04, cy - s * .36, **ln)
        cv.create_line(cx - s * .04, cy - s * .36, cx + s * .26, cy - s * .22, **ln)
    elif name == "cup":
        cv.create_arc(cx - s * .32, cy - s * .38, cx + s * .32, cy + s * .26, start=180, extent=180, style="chord", **k)
        cv.create_line(cx - s * .32, cy - s * .06, cx + s * .32, cy - s * .06, **ln)
        cv.create_arc(cx + s * .2, cy - s * .12, cx + s * .48, cy + s * .12, start=-90, extent=180, style="arc",
                      outline=col, width=ln["width"], tags=tags)
        cv.create_line(cx - s * .42, cy + s * .34, cx + s * .42, cy + s * .34, **ln)
    elif name == "timer":
        r = s * .36
        cv.create_oval(cx - r, cy - r + s * .06, cx + r, cy + r + s * .06, outline=col, width=ln["width"], tags=tags)
        cv.create_line(cx, cy + s * .06, cx + s * .16, cy - s * .12, **ln)
        cv.create_line(cx - s * .1, cy - s * .44, cx + s * .1, cy - s * .44, **ln)
    elif name == "calendar":
        x0, y0, x1, y1 = cx - s * .38, cy - s * .34, cx + s * .38, cy + s * .36
        cv.create_rectangle(x0, y0, x1, y1, outline=col, width=ln["width"], tags=tags)
        cv.create_rectangle(x0, y0, x1, y0 + s * .16, **k)
        for i in range(3):
            for j in range(4):
                px, py = x0 + s * .14 + j * s * .16, y0 + s * .3 + i * s * .13
                cv.create_oval(px - 1.3, py - 1.3, px + 1.3, py + 1.3, **k)
    elif name == "book":
        cv.create_polygon(cx, cy - s * .26, cx - s * .42, cy - s * .36, cx - s * .42, cy + s * .3, cx, cy + s * .4,
                          outline=col, fill="", width=ln["width"], tags=tags)
        cv.create_polygon(cx, cy - s * .26, cx + s * .42, cy - s * .36, cx + s * .42, cy + s * .3, cx, cy + s * .4,
                          outline=col, fill="", width=ln["width"], tags=tags)
    elif name == "rec":
        r = s * .38
        cv.create_oval(cx - r, cy - r, cx + r, cy + r, outline=col, width=ln["width"], tags=tags)
        r2 = s * .2
        cv.create_oval(cx - r2, cy - r2, cx + r2, cy + r2, **k)
    elif name == "scan":
        e, c = s * .38, s * .16
        for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            x, y = cx + sx * e, cy + sy * e
            cv.create_line(x, y, x - sx * c, y, **ln)
            cv.create_line(x, y, x, y - sy * c, **ln)
        cv.create_line(cx - s * .2, cy, cx + s * .2, cy, **ln)
    elif name == "camera":
        cv.create_rectangle(cx - s * .4, cy - s * .22, cx + s * .4, cy + s * .3, outline=col, width=ln["width"], tags=tags)
        cv.create_line(cx - s * .14, cy - s * .22, cx - s * .08, cy - s * .34, cx + s * .08, cy - s * .34,
                       cx + s * .14, cy - s * .22, **ln)
        r = s * .15
        cv.create_oval(cx - r, cy + s * .04 - r, cx + r, cy + s * .04 + r, outline=col, width=ln["width"], tags=tags)
    elif name == "bell":
        cv.create_arc(cx - s * .3, cy - s * .38, cx + s * .3, cy + s * .3, start=0, extent=180, style="arc",
                      outline=col, width=ln["width"], tags=tags)
        cv.create_line(cx - s * .3, cy - s * .04, cx - s * .3, cy + s * .2, cx - s * .4, cy + s * .26, cx + s * .4,
                       cy + s * .26, cx + s * .3, cy + s * .2, cx + s * .3, cy - s * .04, **ln)
        cv.create_oval(cx - s * .08, cy + s * .3, cx + s * .08, cy + s * .44, **k)
    elif name == "check":
        r = s * .38
        cv.create_oval(cx - r, cy - r, cx + r, cy + r, outline=col, width=ln["width"], tags=tags)
        cv.create_line(cx - s * .18, cy, cx - s * .04, cy + s * .14, cx + s * .2, cy - s * .14, **ln)
    elif name == "search":
        r = s * .24
        cv.create_oval(cx - s * .1 - r, cy - s * .1 - r, cx - s * .1 + r, cy - s * .1 + r, outline=col,
                       width=ln["width"], tags=tags)
        cv.create_line(cx + s * .08, cy + s * .08, cx + s * .36, cy + s * .36, **ln)
    elif name == "pen":
        cv.create_line(cx - s * .3, cy + s * .3, cx + s * .26, cy - s * .26, fill=col, width=s * .16, capstyle="round",
                       tags=tags)
        cv.create_line(cx - s * .36, cy + s * .38, cx - s * .1, cy + s * .38, **ln)
    elif name == "plane":
        cv.create_polygon(cx - s * .4, cy - s * .02, cx + s * .4, cy - s * .34, cx + s * .2, cy + s * .36,
                          cx - s * .02, cy + s * .1, outline=col, fill="", width=ln["width"], tags=tags)
        cv.create_line(cx - s * .02, cy + s * .1, cx + s * .4, cy - s * .34, **ln)
    elif name == "pin":
        cv.create_rectangle(cx - s * .3, cy - s * .36, cx + s * .3, cy + s * .36, outline=col, width=ln["width"], tags=tags)
        for dy in (-s * .14, 0, s * .14):
            cv.create_line(cx - s * .16, cy + dy, cx + s * .16, cy + dy, **ln)
    elif name == "lock":
        cv.create_rectangle(cx - s * .3, cy - s * .04, cx + s * .3, cy + s * .36, **k)
        cv.create_arc(cx - s * .2, cy - s * .38, cx + s * .2, cy + s * .14, start=0, extent=180, style="arc",
                      outline=col, width=ln["width"], tags=tags)
    elif name == "plus":
        cv.create_line(cx - s * .3, cy, cx + s * .3, cy, **ln)
        cv.create_line(cx, cy - s * .3, cx, cy + s * .3, **ln)
    elif name == "gear":
        r = s * .3
        for i in range(8):
            a = math.pi / 4 * i
            cv.create_line(cx + math.cos(a) * r, cy + math.sin(a) * r, cx + math.cos(a) * r * 1.38,
                           cy + math.sin(a) * r * 1.38, fill=col, width=s * .14, capstyle="butt", tags=tags)
        cv.create_oval(cx - r, cy - r, cx + r, cy + r, outline=col, width=s * .12, tags=tags)
        cv.create_oval(cx - r * .35, cy - r * .35, cx + r * .35, cy + r * .35, outline=col, width=ln["width"], tags=tags)


SIDE = 70                  # room beside the panel for the round shortcut buttons
BUBBLE = 22                # their radius
MAX_BUTTONS = 8
# built-in shortcut buttons: id → (icon, label key, kind, payload)
#   fn: an app/assistant method · cmd: a command · ask: ask a question first, then run the template with the answer
BUTTONS = {
    "vision": ("camera", "nb_vision", "fn", "toggle_vision"),
    "remind": ("bell", "nb_remind", "ask", ("nb_remind_q", "nb_remind_cmd")),
    "task": ("check", "nb_task", "ask", ("nb_task_q", "nb_task_cmd")),
    "search": ("search", "nb_search", "ask", ("nb_search_q", "nb_search_cmd")),
    "dictate": ("pen", "nb_dictate", "fn", "start_dictation"),
    "telegram": ("plane", "nb_tg", "ask", ("nb_tg_q", "nb_tg_cmd")),
    "note": ("pin", "nb_note", "ask", ("nb_note_q", "nb_note_cmd")),
    "lock": ("lock", "nb_lock", "cmd", "nb_lock_cmd"),
    "weather": ("sun", "nb_weather", "cmd", "nb_weather_cmd"),
    "write": ("book", "nb_write", "ask", ("nb_write_q", "{}")),
}
DEFAULT_BUTTONS = ["vision", "remind", "task", "search", "dictate", "telegram", "note"]


def buttons_of(cfg):
    """The user's buttons: built-in ids and {"label", "cmd"} customs, plus "+" while there is room."""
    raw = cfg.get("notch_buttons")
    items = [b for b in (raw if isinstance(raw, list) else DEFAULT_BUTTONS)
             if (isinstance(b, str) and b in BUTTONS) or (isinstance(b, dict) and b.get("cmd"))][:MAX_BUTTONS]
    if len(items) < MAX_BUTTONS:
        items.append("+")
    return items


def today_info(now=None):
    """What the panel's Today card shows: the next event, open tasks, the study plan's progress."""
    import datetime as _dt
    from . import planner, studio
    now = now or _dt.datetime.now()
    info = {"next": None, "tasks": 0, "plan": None}
    try:
        items = planner.for_day(now.date())
        hm = now.strftime("%H:%M")
        timed = [i for i in items if i.get("time")]
        upcoming = [i for i in timed if i["time"] >= hm] or []
        if upcoming:
            info["next"] = (upcoming[0]["time"], upcoming[0]["text"])
        info["tasks"] = len([i for i in planner.open_tasks() if i.get("kind") == "task"])
        plan = studio.active_plan()
        if plan:
            info["plan"] = (plan["title"], len(plan.get("done", [])), len(plan["days"]))
    except Exception:
        pass
    return info


HALO = "#050506"


def halo_icon(cv, name, cx, cy, s, col, tags=()):
    """An icon with a dark outline drawn under it (readable on light and dark wallpapers alike; the outline
    is also what catches the click, since fully transparent pixels let clicks through on macOS)."""
    mark = "_halo_tmp"
    icon(cv, name, cx, cy, s, HALO, tags=tuple(tags) + (mark,))
    for item in cv.find_withtag(mark):
        kind = cv.type(item)
        try:
            if kind == "line":
                cv.itemconfigure(item, width=float(cv.itemcget(item, "width")) + 5)
            else:
                w = float(cv.itemcget(item, "width") or 1)
                cv.itemconfigure(item, outline=HALO, width=w + 5)
        except (tk.TclError, ValueError):
            pass
        cv.dtag(item, mark)
    icon(cv, name, cx, cy, s, col, tags=tags)


def clip(text, font, width):
    """One line, cut with … to fit `width` pixels."""
    if font.measure(text) <= width:
        return text
    while text and font.measure(text + "…") > width:
        text = text[:-1]
    return text.rstrip() + "…"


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
        self.f_text = tkfont.Font(root=self.win, family=fam, size=15)
        self.f_bold = tkfont.Font(root=self.win, family=fam, size=15, weight="bold")
        self.f_title = tkfont.Font(root=self.win, family=fam, size=17, weight="bold")
        self.f_small = tkfont.Font(root=self.win, family=fam, size=13)
        self.f_label = tkfont.Font(root=self.win, family=fam, size=13, weight="bold")
        from .sysctl import KeepAwake
        self.keep = KeepAwake()
        self.ns_window = None
        self.mode = "hidden"   # hidden | listening | thinking | short | card | rec | hub | closing
        self.text = ""
        self.partial_text = ""
        self.lines, self.truncated = [], False
        self.action = None            # (label, callback)
        self.until = 0.0
        self.shown_at = 0.0
        self.hover = False
        self.hot_since = 0.0          # pointer resting on the notch
        self.away_since = 0.0         # pointer left the open panel
        self.cur = list(self._collapsed())   # animated size [w, h]
        self.target = list(self.cur)
        self.vel = [0.0, 0.0]
        self.box = (0, 0)             # window size
        self.glow_items = []          # [(line item, position along the edge)]
        self.body = None
        self.native = None            # macOS Liquid Glass behind the panel and the answers
        self._glass_tried = False
        self._glass_on = False
        self._keep = set()
        self._content = False
        self._rim_strength = -1.0
        self.phase = 0.0
        self.animate = self.cfg.get("animations", True)
        # panel state
        self.vol, self.muted = None, False
        self.bright = 70
        self.np = None
        self.today = {}
        self.hub_answer = ""
        self.timer_pick = False
        self.ask_tpl = None            # a shortcut button asked a question: run this template with the answer
        self.bubbles = []              # glass shapes of the round buttons
        self.entry = None
        self._np_busy = False
        self._np_at = 0.0
        self._drag = None
        self._drawn_mode = None
        cv = self.cv
        cv.bind("<Button-1>", self._click)
        cv.bind("<Button-3>", lambda e: self.hide())
        cv.bind("<Button-2>", lambda e: self.hide())
        for tag, fn in (("b_lesson", lambda: self._ask(t("plan_today_cmd"))), ("b_meet", self._meet),
                        ("b_screen", self._screen), ("b_mute", self._mute), ("b_mic", self._mic), ("b_prev", lambda: self._media("prev")),
                        ("b_play", lambda: self._media("play")), ("b_next", lambda: self._media("next")),
                        ("b_mixer", self._mixer), ("b_awake", self._awake), ("b_timer", self._timer),
                        ("b_today", self._today), ("b_gear", self._gear), ("b_window", self._window)):
            cv.tag_bind(tag, "<Button-1>", lambda e, f=fn: (f(), "break")[1])
        for i, n in enumerate((1, 5, 10, 25)):
            cv.tag_bind("t_%d" % n, "<Button-1>", lambda e, m=n: (self._set_timer(m), "break")[1])
        cv.tag_bind("b_clear", "<Button-1>", lambda e: (setattr(self, "hub_answer", ""), setattr(self, "ask_tpl", None),
                                                         setattr(self, "_drawn_mode", None), "break")[3])
        cv.tag_bind("t_x", "<Button-1>", lambda e: (self._timer(), "break")[1])
        for name in ("vol", "bright"):
            cv.tag_bind("s_" + name, "<Button-1>", lambda e, n=name: self._slide(n, e.x, False))
            cv.tag_bind("s_" + name, "<B1-Motion>", lambda e, n=name: self._slide(n, e.x, False))
            cv.tag_bind("s_" + name, "<ButtonRelease-1>", lambda e, n=name: self._slide(n, e.x, True))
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
        if mode == "listening":
            w = self.f_bold.measure(self.partial_text or t("hub_listening")) + 80
            w = min(max(w, nw + 140, 260), 560)
            return (w, nh + 44) if self.notch else (w, 46)
        if mode == "short":
            w = self.f_text.measure(self.text) + 56
            return (max(w, nw + 110), nh + 40) if self.notch else (max(w, 180), 44)
        if mode == "card":
            body = len(self.lines) * self.f_text.metrics("linespace")
            extra = 44 if (self.action or self.truncated) else 0
            return (CARD_W, self.top_h + 46 + body + extra + 18)
        if mode == "hub":
            head = self.top_h if self.notch else 48
            return (HUB_W, head + 14 + 118 + 16 + 80 + 12 + 40 + 18)
        return (nw, nh)

    def _grow(self):
        """During an animation the window only ever grows (with room for the bounce): resizing a window on
        every frame is what made it slow."""
        w = max(self.cur[0], self.target[0]) * 1.12
        h = max(self.cur[1], self.target[1]) * 1.12
        W, H = int(w + GLOW * 2 + 2 * self._side()), int(h + GLOW * (1 if self.notch else 2))
        if W > self.box[0] or H > self.box[1]:
            self._place(max(w, self.box[0] - GLOW * 2 - 2 * self._side()),
                        max(h, self.box[1] - GLOW * (1 if self.notch else 2)))

    def _side(self):
        return SIDE if self.mode == "hub" else 0

    def _place(self, w, h):
        """Window big enough for the island + glow, centred at the top of the screen."""
        W, H = int(w + GLOW * 2 + 2 * self._side()), int(h + GLOW * (1 if self.notch else 2))
        if (W, H) == self.box:
            return
        self.box = (W, H)
        sw = self.win.winfo_screenwidth()
        x = (sw - W) // 2
        y = 0 if self.notch else (32 if OS == "Darwin" else 6)
        self.win.geometry("%dx%d+%d+%d" % (W, H, x, y))
        self.cv.configure(width=W, height=H)
        self._ensure_glass()
        if self.notch:
            self._pin_to_top(x, W, H)

    def _ensure_glass(self):
        if self._glass_tried or OS != "Darwin" or self.bg != "systemTransparent" or self.cfg.get("_safe_mode") \
                or not self.cfg.get("native_glass", self.cfg.get("glass", True)):
            return
        self._glass_tried = True
        try:
            from .mac_glass import MacGlass
            self.native = MacGlass(self.win, MARKER)
            try:
                from AppKit import NSColor
                self.native.tint = NSColor.colorWithCalibratedWhite_alpha_(0.0, 0.55)   # dark, readable glass
            except Exception:
                pass
        except Exception:
            self.native = None

    def _wants_glass(self):
        return self.native is not None and self.mode in ("listening", "short", "card", "hub")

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
            if self.ns_window:
                top = NSScreen.mainScreen().frame().size.height
                self.ns_window.setFrameTopLeftPoint_((x, top))
        except Exception:
            self.ns_window = False

    def _hot(self):
        """Is the pointer resting on the notch / the top centre of the screen?"""
        try:
            px, py = self.app.root.winfo_pointerxy()
            sw = self.win.winfo_screenwidth()
        except tk.TclError:
            return False
        nw, nh = self._collapsed()
        half = nw / 2 + 12
        top = (nh + 2) if self.notch else (40 if OS == "Darwin" else 6)
        return abs(px - sw / 2) <= half and 0 <= py <= top

    def _inside(self, margin=24):
        try:
            px, py = self.app.root.winfo_pointerxy()
            x, y = self.win.winfo_rootx(), self.win.winfo_rooty()
        except tk.TclError:
            return False
        W, H = self.box
        return x - margin <= px <= x + W + margin and y - margin <= py <= y + H + margin

    # --- public ----------------------------------------------------------------------------------
    def show(self, text, action=None):
        text = " ".join((text or "").replace("\r", "").split(" ")).strip()
        if not text:
            return
        if self.mode == "hub":          # typed in the panel: answer inside it
            self.hub_answer = text
            self.action = action
            self._open()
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

    def partial(self, text):
        """Live words while you speak."""
        self.partial_text = (text or "").strip()[-70:]
        if self.mode in ("hidden", "listening", "thinking", "closing", "rec"):
            self.mode = "listening"
            self.until = time.time() + 8
            self._open()

    def thinking(self):
        if self.mode in ("hidden", "thinking", "listening", "closing"):
            self.mode = "thinking"
            self.until = time.time() + 60
            self._open()

    def recording(self):
        """Meeting Copilot is listening: a red dot and the running time beside the notch (also a consent cue)."""
        self.mode = "rec"
        self.until = time.time() + 10 ** 6
        self._open()

    def open_hub(self):
        self.mode = "hub"
        self.hub_answer = ""
        self.ask_tpl = None
        self.timer_pick = False
        self.away_since = 0.0
        self.until = time.time() + 10 ** 6
        self._refresh_system()
        self._open()

    def hide(self):
        if self.mode != "hidden":
            if self.mode == "hub" and self.entry is not None:
                try:
                    self.app.root.focus_set()
                except tk.TclError:
                    pass
            self.mode = "closing"
            self.target = list(self._collapsed())
            self.action = None
            self.ask_tpl = None
            self._drop_entry()

    def _open(self):
        self._drawn_mode = None
        self.target = list(self._size_for(self.mode))
        if not self.win.winfo_viewable():
            self.cur = list(self._collapsed())
            self.vel = [0.0, 0.0]
            self.win.deiconify()
            self.win.lift()
        self._place(max(self.cur[0], self.target[0]), max(self.cur[1], self.target[1]))

    # --- panel actions -------------------------------------------------------------------------------
    def _bg(self, fn, *a):
        import threading
        threading.Thread(target=fn, args=a, daemon=True).start()

    def _refresh_system(self):
        from . import sysctl

        def work():
            v, m = sysctl.get_volume()
            if v is not None:
                self.vol = v
            if m is not None:
                self.muted = m
            self.np = sysctl.now_playing()
            self._np_at = time.time()
            self.today = today_info()
            self._drawn_mode = None
        self._bg(work)

    def _poll_np(self):
        if self._np_busy or time.time() - self._np_at < 2.5:
            return
        self._np_busy = True
        from . import sysctl

        def work():
            try:
                old = self.np
                self.np = sysctl.now_playing()
                self._np_at = time.time()
                if old != self.np:
                    self._drawn_mode = None
            finally:
                self._np_busy = False
        self._bg(work)

    def _mute(self):
        from . import sysctl
        self.muted = not self.muted
        self._drawn_mode = None
        self._bg(sysctl.toggle_mute)

    def _mic(self):
        if self.assistant.listener:
            self.assistant.wake()
            self.hide()
        else:
            self.app.events.put(("restart_voice", ""))

    def _media(self, action):
        if self.np:
            self.np["playing"] = not self.np["playing"] if action == "play" else self.np["playing"]
        self._drawn_mode = None
        self._bg(self.assistant.brain.skills.media, action)
        self._np_at = time.time() - 1.8       # look again shortly

    def _mixer(self):
        from . import sysctl
        sysctl.open_sound_settings()
        self.hide()

    def _awake(self):
        self.keep.toggle()
        self._drawn_mode = None

    def _timer(self):
        self.timer_pick = not self.timer_pick
        self._drawn_mode = None

    def _set_timer(self, minutes):
        self.timer_pick = False
        self.assistant.handle(t("hub_timer_cmd", n=minutes))

    def _today(self):
        self._ask(t("hub_today_cmd"))

    def _ask(self, text):
        self.hub_answer = "…"
        self._drawn_mode = None
        self.assistant.handle(text)

    def _meet(self):
        on = getattr(self.assistant, "meeting", None) is not None
        self._ask(t("hub_meet_stop_cmd") if on else t("hub_meet_start_cmd"))

    def _screen(self):
        self.hide()
        self.app.root.after(350, self.app.pick_region)

    def _gear(self):
        self.hide()
        self.app.open_settings()

    def _window(self):
        self.hide()
        self.app.show_window()

    def _slide(self, name, x, done):
        track = getattr(self, "_track_" + name, None)
        if not track:
            return
        x0, x1 = track[0], track[1]
        v = int(round(max(0, min(1, (x - x0) / float(x1 - x0))) * 100))
        if name == "vol":
            self.vol, self.muted = v, False
        else:
            prev = self._drag if self._drag is not None else self.bright
            if self._drag is None:
                self._drag = self.bright
            self.bright = v
            if done:
                from . import sysctl
                self._bg(sysctl.set_brightness, v, prev)
                self._drag = None
        if done and name == "vol":
            from . import sysctl
            self._bg(sysctl.set_volume, v)
        self._draw_sliders()

    def _send(self, _e=None):
        if self.entry is None:
            return "break"
        text = self.entry.get().strip()
        if text:
            self.entry.delete_text()
            tpl, self.ask_tpl = self.ask_tpl, None
            if tpl == "__add__":
                self._add_button(text)
                return "break"
            self.hub_answer = "…"
            self._drawn_mode = None
            self.assistant.handle(tpl.replace("{}", text) if tpl else text)
        return "break"

    # --- shortcut buttons ------------------------------------------------------------------------------
    def _press(self, item):
        if item == "+":
            self._question(t("nb_add_q"), "__add__")
            return
        if isinstance(item, dict):
            cmd = item["cmd"]
            if "{}" in cmd:
                self._question(item.get("ask") or t("nb_custom_q", label=item.get("label", "")), cmd)
            else:
                self._ask(cmd)
            return
        _icon, _label, kind, payload = BUTTONS[item]
        if kind == "fn":
            target = self.app if hasattr(self.app, payload) else self.assistant
            self.hide()
            try:
                getattr(target, payload)()
            except Exception:
                pass
        elif kind == "cmd":
            self._ask(t(payload))
        else:
            question, tpl = payload
            self._question(t(question), t(tpl) if tpl != "{}" else "{}")

    def _question(self, text, tpl):
        """Ask in the panel; the answer typed in the field completes the command."""
        self.hub_answer = text
        self.ask_tpl = tpl
        self._asked_at = time.time()
        self.timer_pick = False
        self._drawn_mode = None
        self.app.root.after(120, self._focus_entry)

    def _focus_entry(self):
        if self.entry is not None:
            try:
                self.win.focus_force()
                self.entry.entry.focus_force()
            except tk.TclError:
                pass

    def _save_buttons(self, items):
        self.cfg["notch_buttons"] = [b for b in items if b != "+"]
        try:
            from . import config
            config.save(self.cfg)
        except Exception:
            pass
        self._drawn_mode = None

    def _add_button(self, text):
        text = " ".join(text.split())[:80]
        items = buttons_of(self.cfg)
        items.insert(len(items) - 1 if items and items[-1] == "+" else len(items), {"label": text[:20], "cmd": text})
        self._save_buttons(items)
        self.hub_answer = t("nb_added", label=text[:20])

    def _remove_button(self, index):
        items = buttons_of(self.cfg)
        if 0 <= index < len(items) and items[index] != "+":
            gone = items.pop(index)
            self._save_buttons(items)
            name = gone["label"] if isinstance(gone, dict) else t(BUTTONS[gone][1])
            self.hub_answer = t("nb_removed", label=name)

    def _draw_bubbles(self, x0, y0, x1, y1):
        """Round shortcut buttons beside the panel: half on the left, half on the right."""
        cv = self.cv
        items = buttons_of(self.cfg)
        head = self.top_h if self.notch else 48
        left = items[:(len(items) + 1) // 2]
        right = items[(len(items) + 1) // 2:]
        self.bubbles = []
        idx = 0
        for col, x in ((left, x0 - 14 - BUBBLE), (right, x1 + 14 + BUBBLE)):
            y = y0 + head + 14 + BUBBLE
            for item in col:
                tag = "nb_%d" % idx
                # no circle and no background: just the symbol, with a thin dark halo so it reads on any wallpaper
                if item == "+":
                    halo_icon(cv, "plus", x, y, 26, TEXT, tags=(tag,))
                    label = t("nb_add")
                elif isinstance(item, dict):
                    letter = (item.get("label") or "?")[:1].upper()
                    for dx, dy in ((-2, 0), (2, 0), (0, -2), (0, 2), (-1, -1), (1, 1), (-1, 1), (1, -1)):
                        cv.create_text(x + dx, y + dy, text=letter, fill=HALO, font=self.f_title, tags=(tag,))
                    cv.create_text(x, y, text=letter, fill=ACCENT, font=self.f_title, tags=(tag,))
                    label = item.get("label", "")
                else:
                    on = item == "vision" and bool(getattr(self.app, "vision", None))
                    halo_icon(cv, BUTTONS[item][0], x, y, 26, ACCENT if on else TEXT, tags=(tag,))
                    label = t(BUTTONS[item][1])
                cv.tag_bind(tag, "<Button-1>", lambda e, it=item: (self._press(it), "break")[1])
                for seq in ("<Button-3>", "<Button-2>", "<Control-Button-1>"):
                    cv.tag_bind(tag, seq, lambda e, i=idx: (self._remove_button(i), "break")[1])
                cv.tag_bind(tag, "<Enter>", lambda e, lx=x, ly=y, lb=label: self._tip(lx, ly, lb))
                cv.tag_bind(tag, "<Leave>", lambda e: self.cv.delete("tip"))
                y += BUBBLE * 2 + 12
                idx += 1
        if self.native is not None and self._glass_on:
            try:
                x0_, y0_, x1_, y1_, r = self.shape
                lift = r if self.notch else 0
                self.native.set_shapes([(x0_, y0_ - lift, x1_ - x0_, (y1_ - y0_) + lift, r)])
            except Exception:
                pass

    def _tip(self, x, y, label):
        cv = self.cv
        cv.delete("tip")
        tw = self.f_small.measure(label) + 18
        ty = y + BUBBLE + 6
        x = min(max(x, tw / 2 + 4), self.box[0] - tw / 2 - 4)     # keep the label inside the window
        cv.create_polygon(island_polygon(x - tw / 2, ty, x + tw / 2, ty + 24, 12, False), fill=TILE, outline=LINE,
                          tags=("tip",))
        cv.create_text(x, ty + 12, text=label, fill=TEXT, font=self.f_small, tags=("tip",))

    def _drop_entry(self):
        if self.entry is not None:
            try:
                self.entry.destroy()
            except tk.TclError:
                pass
            self.entry = None

    # --- interaction --------------------------------------------------------------------------------
    def _click(self, e):
        if self.mode == "hub":
            return
        if self.mode == "rec":
            self.open_hub()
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
    def _geom(self):
        W, H = self.box
        w, h = self.cur
        x0 = (W - w) / 2
        y0 = 0 if self.notch else GLOW
        return x0, y0, x0 + w, y0 + h

    def _radius(self, w, h):
        big = self.mode in ("card", "hub", "closing") and h > 60
        r = min(h / 2, 30 if self.mode == "hub" else 22) if big else h / 2
        if self.notch:
            r = min(r, max(8, h - self.top_h + 8), 30 if self.mode == "hub" else 22)
        return r

    def _draw_shape(self):
        """Create the island once, afterwards only move it."""
        cv = self.cv
        x0, y0, x1, y1 = self._geom()
        r = self._radius(x1 - x0, y1 - y0)
        self.shape = (x0, y0, x1, y1, r)
        pts = outline_n(x0, y0, x1, y1, r, bool(self.notch))
        poly = island_polygon(x0, y0, x1, y1, r, bool(self.notch))
        if self.mode != "closing":
            self._glass_on = self._wants_glass()
        if self.native is not None:
            try:
                # in the notch the top corners stay square: the rounded rect starts above the window
                lift = r if self.notch else 0
                self.native.set_shapes([(x0, y0 - lift, x1 - x0, (y1 - y0) + lift, r)] if self._glass_on else [])
            except Exception:
                self.native, self._glass_on = None, False
        if self.body is None:
            self.glow_items = []
            for i in range(RIM_N):
                (ax, ay), (bx, by) = pts[i], pts[i + 1]
                item = cv.create_line(ax, ay, bx, by, width=2.5, capstyle="round", fill=LINE)
                self.glow_items.append((item, i / float(RIM_N)))
            self.body = cv.create_polygon(poly, fill=BODY, outline="")
            self._keep = {i for i, _ in self.glow_items} | {self.body}
        else:
            for i, (item, _pos) in enumerate(self.glow_items):
                (ax, ay), (bx, by) = pts[i], pts[i + 1]
                cv.coords(item, ax, ay, bx, by)
            cv.coords(self.body, *poly)
        cv.itemconfigure(self.body, fill="" if self._glass_on else BODY)

    def _clear_content(self):
        if not self._content and self.entry is None:
            return
        for item in self.cv.find_all():
            if item not in self._keep:
                self.cv.delete(item)
        self.btn_box = None
        self._content = False

    def _draw(self):
        cv = self.cv
        self._draw_shape()
        self._clear_content()
        self._content = True
        x0, y0, x1, y1, r = self.shape
        w, h = x1 - x0, y1 - y0
        self._rim_strength = -1.0
        self._recolor()
        top = y0 + self.top_h
        settled = abs(self.cur[0] - self.target[0]) < 2 and abs(self.cur[1] - self.target[1]) < 2
        if self.mode != "hub":
            self._drop_entry()
        if self.mode == "thinking":
            nw = self.notch[0] if self.notch else 0
            cy = y0 + h / 2
            lx, rx = (x0 + 22, x1 - 22) if self.notch else (x0 + 24, x1 - 40)
            self.dot = cv.create_oval(lx - 7, cy - 7, lx + 7, cy + 7, fill=SIRI[0], outline="")
            self.wave = [cv.create_line(rx - 14 + k * 7, cy - 4, rx - 14 + k * 7, cy + 4, width=3, capstyle="round",
                                        fill=TEXT) for k in range(5 if not nw else 4)]
        elif self.mode == "rec":
            cy = y0 + h / 2
            lx = x0 + 22
            self.dot = cv.create_oval(lx - 5, cy - 5, lx + 5, cy + 5, fill=RED, outline="")
            self.rec_text = cv.create_text(x1 - 18, cy, text="00:00", fill=TEXT, font=self.f_small, anchor="e")
        elif self.mode == "listening" and settled:
            cy = top + (h - self.top_h) / 2
            icon(cv, "mic", x0 + 30, cy, 22, ORANGE)
            cv.create_text(x0 + 52, cy, text=clip(self.partial_text or t("hub_listening"), self.f_bold, w - 76),
                           fill=TEXT if self.partial_text else SOFT, font=self.f_bold, anchor="w")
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
        elif self.mode == "hub" and settled:
            self._draw_hub(x0, y0, x1, y1)

    def _draw_hub(self, x0, y0, x1, y1):
        """Zukko's control centre: today, music, Zukko actions, ask."""
        cv = self.cv
        head = self.top_h if self.notch else 48
        cy = y0 + head / 2 + (0 if self.notch else 4)
        mid = (x0 + x1) / 2
        gap = (self.notch[0] / 2 + 18) if self.notch else 14
        # left ear: the Zukko mark and the time; right ear: brightness and the mic
        from .widgets import draw_mark
        draw_mark(cv, x0 + 36, cy, 24, star=True)
        clock_text = time.strftime("%H:%M")
        cv.create_text(x0 + 58, cy, text=clock_text, fill=TEXT, font=self.f_label, anchor="w")
        dx = x0 + 58 + self.f_label.measure(clock_text) + 10
        room = (mid - gap) - dx
        label = self._date_label()
        if self.f_small.measure(label) > room:
            label = label.split(", ")[-1]          # just "9-dek" beside a notch
            label = label[:label.index("-") + 4] if "-" in label else label[:6]
        cv.create_text(dx, cy, text=clip(label, self.f_small, max(10, room)), fill=SOFT, font=self.f_small, anchor="w")
        icon(cv, "sun", mid + gap + 10, cy, 16, SOFT)
        self._track_bright = (mid + gap + 28, x1 - 80, cy)
        on = bool(self.assistant.listener)
        cv.create_polygon(island_polygon(x1 - 68, cy - 14, x1 - 20, cy + 14, 14, False),
                          fill=ACCENT if on else TILE, outline="", tags=("b_mic",))
        icon(cv, "mic", x1 - 44, cy, 19, ON_ACCENT if on else TEXT, tags=("b_mic",))

        top = y0 + head + 14
        cx0, cx1 = x0 + 20, x1 - 20
        ch = 118
        if self.hub_answer:
            self._track_vol = None
            cv.create_polygon(island_polygon(cx0, top, cx1, top + ch, 22, False), fill=CARD, outline=LINE, width=1,
                              tags=("b_clear",))
            draw_mark(cv, cx0 + 30, top + 30, 26, star=True)
            if self.ask_tpl:
                cv.create_text(cx0 + 56, top + ch - 22, text=clip(t("nb_type_hint"), self.f_small, cx1 - cx0 - 76), fill=ACCENT, font=self.f_small,
                               anchor="w", tags=("b_clear",))
            lines, _cut = wrap(self.hub_answer, self.f_text, cx1 - cx0 - 84, 4)
            lh = self.f_text.metrics("linespace")
            yy = top + 18
            for line in lines:
                cv.create_text(cx0 + 56, yy, text=line, fill=TEXT, font=self.f_text, anchor="nw")
                yy += lh
            if self.action:
                label, cb = self.action
                bw = self.f_bold.measure(label) + 28
                cv.create_polygon(island_polygon(cx1 - 14 - bw, top + ch - 40, cx1 - 14, top + ch - 12, 14, False),
                                  fill=ACCENT, outline="", tags=("b_file",))
                cv.create_text(cx1 - 14 - bw / 2, top + ch - 26, text=label, fill=ON_ACCENT, font=self.f_bold,
                               tags=("b_file",))
                cv.tag_bind("b_file", "<Button-1>", lambda e, f=cb: (f(), "break")[1])
        else:
            self._draw_today(cx0, top, mid - 7, top + ch)
            self._draw_music(mid + 7, top, cx1, top + ch)
        self._draw_sliders()

        # Zukko actions
        ty = top + ch + 16
        if self.timer_pick:
            unit = " min" if self.cfg.get("language") == "en" else " daq"
            px = x0 + 34
            for n in (1, 5, 10, 25):
                text = "%d%s" % (n, unit)
                bw = self.f_label.measure(text) + 34
                cv.create_polygon(island_polygon(px, ty + 12, px + bw, ty + 48, 18, False), fill=TILE, outline="",
                                  tags=("t_%d" % n,))
                cv.create_text(px + bw / 2, ty + 30, text=text, fill=TEXT, font=self.f_label, tags=("t_%d" % n,))
                px += bw + 12
            cv.create_oval(x1 - 72, ty + 12, x1 - 36, ty + 48, fill=TILE, outline="", tags=("t_x",))
            cv.create_text(x1 - 54, ty + 29, text="✕", fill=SOFT, font=self.f_label, tags=("t_x",))
        else:
            meeting = getattr(self.assistant, "meeting", None) is not None
            tiles = [("book", t("hub_lesson"), "b_lesson", False, ACCENT),
                     ("timer", t("hub_timer"), "b_timer", False, ACCENT),
                     ("rec", t("hub_meet_on") if meeting else t("hub_meet"), "b_meet", meeting, RED),
                     ("scan", t("hub_screen"), "b_screen", False, ACCENT),
                     ("cup", t("hub_awake"), "b_awake", self.keep.on, GOLD)]
            span = (x1 - x0 - 40) / len(tiles)
            for i, (ic, label, tag, active, col) in enumerate(tiles):
                cx = x0 + 20 + span * (i + 0.5)
                cv.create_oval(cx - 25, ty, cx + 25, ty + 50, fill=col if active else TILE, outline="", tags=(tag,))
                icon(cv, ic, cx, ty + 25, 25, ON_ACCENT if active else TEXT, tags=(tag,))
                cv.create_text(cx, ty + 66, text=label, fill=TEXT if not active else col, font=self.f_small, tags=(tag,))

        # ask Zukko
        ey = ty + 80 + 12
        if self.entry is None:
            from .widgets import RoundEntry
            self.entry = RoundEntry(self.win, width=int(x1 - x0 - 40 - 92), height=40, fill=TILE, font=self.f_text,
                                    placeholder=t("hub_ask"), bg=BODY)
            self.entry.entry.bind("<Return>", self._send)
            self.entry.entry.bind("<Escape>", lambda e: self.hide())
            self.entry.entry.bind("<Button-1>", lambda e: (self.win.focus_force(), self.entry.entry.focus_force()), add="+")
        cv.create_window(x0 + 20, ey + 20, window=self.entry, anchor="w")
        for tag, cx in (("b_gear", x1 - 40), ("b_window", x1 - 84)):
            cv.create_oval(cx - 18, ey + 2, cx + 18, ey + 38, fill=TILE, outline="", tags=(tag,))
        icon(cv, "gear", x1 - 40, ey + 20, 22, SOFT, tags=("b_gear",))
        self._draw_bubbles(x0, y0, x1, y1)
        bx = x1 - 84         # the chat window: a speech bubble
        cv.create_polygon(island_polygon(bx - 10, ey + 12, bx + 10, ey + 26, 6, False), fill=SOFT, outline="", tags=("b_window",))
        cv.create_polygon(bx - 6, ey + 25, bx - 8, ey + 31, bx, ey + 25, fill=SOFT, outline="", tags=("b_window",))

    def _date_label(self):
        import datetime as _dt
        d = _dt.date.today()
        if self.cfg.get("language") == "en":
            return d.strftime("%a, %d %b")
        days = ("Dushanba", "Seshanba", "Chorshanba", "Payshanba", "Juma", "Shanba", "Yakshanba")
        months = ("yanvar", "fevral", "mart", "aprel", "may", "iyun", "iyul", "avgust", "sentabr", "oktabr", "noyabr", "dekabr")
        return "%s, %d-%s" % (days[d.weekday()], d.day, months[d.month - 1])

    def _draw_today(self, a, top, b, bottom):
        cv = self.cv
        tags = ("b_today",)
        cv.create_polygon(island_polygon(a, top, b, bottom, 22, False), fill=CARD, outline=LINE, width=1, tags=tags)
        info = self.today or {}
        icon(cv, "calendar", a + 26, top + 22, 16, ACCENT, tags=tags)
        cv.create_text(a + 42, top + 22, text=t("hub_today"), fill=SOFT, font=self.f_small, anchor="w", tags=tags)
        width = b - a - 36
        nxt = info.get("next")
        if nxt:
            tm, what = nxt
            cv.create_text(a + 18, top + 52, text=tm, fill=ACCENT, font=self.f_title, anchor="w", tags=tags)
            off = self.f_title.measure(tm) + 10
            cv.create_text(a + 18 + off, top + 52, text=clip(what, self.f_bold, width - off), fill=TEXT,
                           font=self.f_bold, anchor="w", tags=tags)
        else:
            cv.create_text(a + 18, top + 52, text=clip(t("hub_free"), self.f_bold, width), fill=TEXT, font=self.f_bold,
                           anchor="w", tags=tags)
        n = info.get("tasks", 0)
        cv.create_text(a + 18, top + 74, text=t("hub_tasks", n=n) if n else t("hub_no_tasks"), fill=SOFT,
                       font=self.f_small, anchor="w", tags=tags)
        plan = info.get("plan")
        if plan:
            title, done, total = plan
            label = clip("%s · %d/%d" % (title, done, total), self.f_small, width)
            cv.create_text(a + 18, top + 94, text=label, fill=SOFT, font=self.f_small, anchor="w", tags=tags)
            bx0, bx1, by = a + 18, b - 18, top + 106
            cv.create_line(bx0, by, bx1, by, width=5, capstyle="round", fill=LINE, tags=tags)
            if done:
                cv.create_line(bx0, by, bx0 + (bx1 - bx0) * done / float(max(total, 1)), by, width=5, capstyle="round",
                               fill=GOLD, tags=tags)
        else:
            cv.create_text(a + 18, top + 98, text=clip(t("hub_plan_hint"), self.f_small, width), fill=SOFT, font=self.f_small, anchor="w", tags=tags)

    def _draw_music(self, a, top, b, bottom):
        cv = self.cv
        cv.create_polygon(island_polygon(a, top, b, bottom, 22, False), fill=CARD, outline=LINE, width=1)
        np = self.np
        icon(cv, "note", a + 26, top + 22, 18, GOLD if np else SOFT)
        width = b - a - 56
        cv.create_text(a + 42, top + 22, text=clip(np["title"] if np else t("hub_nothing"), self.f_bold, width),
                       fill=TEXT if np else SOFT, font=self.f_bold, anchor="w")
        if np and np.get("artist"):
            cv.create_text(a + 42, top + 42, text=clip(np["artist"], self.f_small, width), fill=SOFT,
                           font=self.f_small, anchor="w")
        mx = (a + b) / 2
        playing = bool(np and np.get("playing"))
        for name, tag, dx in (("prev", "b_prev", -46), ("pause" if playing else "play", "b_play", 0), ("next", "b_next", 46)):
            r = 19 if tag == "b_play" else 16
            cv.create_oval(mx + dx - r, top + 68 - r, mx + dx + r, top + 68 + r, fill=TILE if tag == "b_play" else CARD,
                           outline="", tags=(tag,))
            icon(cv, name, mx + dx, top + 68, 20 if tag == "b_play" else 18, TEXT, tags=(tag,))
        vy = top + 100
        icon(cv, "muted" if self.muted else "speaker", a + 26, vy, 16, RED if self.muted else SOFT, tags=("b_mute",))
        cv.create_rectangle(a + 14, vy - 12, a + 38, vy + 12, outline="", fill="", tags=("b_mute",))
        self._track_vol = (a + 48, b - 22, vy)

    def _draw_sliders(self):
        cv = self.cv
        cv.delete("slider")
        for name, value in (("vol", 0 if self.muted else (self.vol if self.vol is not None else 50)), ("bright", self.bright)):
            track = getattr(self, "_track_" + name, None)
            if not track or track[1] - track[0] < 30:
                continue
            a, b, cy = track
            tags = ("slider", "s_" + name)
            cv.create_line(a, cy, b, cy, width=8, capstyle="round", fill=LINE, tags=tags)
            fx = a + (b - a) * value / 100.0
            if value > 0:
                cv.create_line(a, cy, max(a + 1, fx), cy, width=8, capstyle="round",
                               fill=ACCENT if name == "vol" else "#F5F5F7", tags=tags)
            cv.create_rectangle(a - 6, cy - 12, b + 6, cy + 12, outline="", fill="", tags=tags)

    def _recolor(self):
        """Zukko colours run along the edge while listening/thinking/speaking; otherwise a crisp hairline."""
        now = time.time()
        working = self.mode in ("thinking", "listening") or (
            self.mode in ("short", "card") and self.assistant.state() == "speaking")
        if self.mode in ("closing", "rec", "hub"):
            strength = 0.0
        elif working:
            strength = 1.0
        else:   # after an answer: one bright sweep that settles into the hairline
            strength = max(0.0, 1.0 - (now - self.shown_at) / 1.2)
        if strength == 0.0 and self._rim_strength == 0.0:
            return                     # nothing changes: don't touch the items
        self._rim_strength = strength
        cv = self.cv
        for item, pos in self.glow_items:
            col = siri_color(pos + self.phase) if strength else LINE
            cv.itemconfigure(item, fill=_mix(LINE, col, strength) if strength else LINE)

    # --- animation --------------------------------------------------------------------------------
    def _tick(self):
        delay = 150
        try:
            delay = self._frame()
        except tk.TclError:
            return
        except Exception:
            delay = 250       # never let a drawing error kill the island
        self.win.after(max(10, int(delay)), self._tick)

    def _frame(self):
        state = self.assistant.state()
        now = time.time()
        enabled = self.cfg.get("notch", True)
        # the panel opens when the pointer rests on the notch, closes when it has left for a moment
        if enabled and self.cfg.get("notch_hub", True) and self.mode != "hub":
            if self._hot():
                self.hot_since = self.hot_since or now
                if now - self.hot_since > 0.08:
                    self.hot_since = 0.0
                    self.open_hub()
            else:
                self.hot_since = 0.0
        if self.mode == "hub":
            typing = self.entry is not None and self.entry.get().strip()
            asking = self.ask_tpl and now - getattr(self, "_asked_at", 0) < 25
            if self._inside() or typing or self.hub_answer == "…" or asking:
                self.away_since = 0.0
            else:
                self.away_since = self.away_since or now
                if now - self.away_since > 0.6:
                    self.hide()
            self._poll_np()
        if self.mode == "hidden":
            if getattr(self.assistant, "meeting", None) is not None:
                self.recording()
            elif not enabled:
                return 200
            elif state == "listening" and self.app.island_primary():
                self.partial("")
            elif state == "thinking" and (self.app.island_primary() or not self.app.root.winfo_viewable()):
                self.thinking()
            else:
                return 50              # cheap: just the pointer and the state
        if self.mode == "rec" and getattr(self.assistant, "meeting", None) is None:
            self.hide()
        if self.mode == "listening":
            if state == "thinking":
                self.mode = "thinking"
                self._open()
            elif state == "idle" and now > self.until - 6:
                self.hide()
        if self.mode == "thinking" and state != "thinking" and now > self.until - 58:
            if state == "idle":
                self.hide()
        if self.mode in ("short", "card") and now > self.until and not self.hover and state != "speaking":
            self.hide()
        # spring towards the target size: a little bounce when it opens, a calm ease when it closes
        moving = False
        for i in (0, 1):
            d = self.target[i] - self.cur[i]
            if not self.animate:
                self.cur[i], self.vel[i] = self.target[i], 0.0
                continue
            if self.mode == "closing":
                self.vel[i] = d * 0.3
            else:
                self.vel[i] = self.vel[i] * 0.36 + d * 0.40
            if abs(d) > 0.5 or abs(self.vel[i]) > 0.5:
                self.cur[i] += self.vel[i]
                moving = True
            else:
                self.cur[i], self.vel[i] = self.target[i], 0.0
        if moving:
            self._grow()
            if self._content or self.entry is not None:
                self._drop_entry()
                self._clear_content()
            self._draw_shape()
            self.phase = (self.phase + 0.02) % 1.0
            self._recolor()
            return 16                  # 60 fps while it moves: only coordinates change
        if self.mode == "closing":
            self.mode = "hidden"
            if self.native is not None:
                try:
                    self.native.set_shapes([])
                except Exception:
                    pass
            self.win.withdraw()
            self._clear_content()
            return 50
        if self.body is None or self._drawn_mode != self.mode or not self._content:
            self._place(*self.target)  # one exact fit once it has settled
            self._draw()
            self._drawn_mode = self.mode
        self.phase = (self.phase + (0.015 if self.animate else 0)) % 1.0
        self._recolor()
        if self.mode == "thinking":
            self._animate_thinking(now)
            return 33
        if self.mode == "listening":
            return 33
        if self.mode == "rec":
            self._animate_rec(now)
            return 250
        if self.mode == "hub":
            return 90
        if self._rim_strength > 0:
            return 33
        return 120

    def _animate_rec(self, now):
        m = getattr(self.assistant, "meeting", None)
        try:
            if m is not None:
                from .meeting import clock
                self.cv.itemconfigure(self.rec_text, text=clock(m.seconds))
            self.cv.itemconfigure(self.dot, fill=RED if int(now * 2) % 2 == 0 else "#B3261E")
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
