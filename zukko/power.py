"""Power actions (ideas from Atticus, MIT): arrange windows, find files by what's inside them,
photos → one PDF, merge PDFs, type dictated text into any app, grab a part of the screen.

Cross-platform where the OS allows; every function returns a short user-facing string.
"""

from __future__ import annotations

import datetime as _dt
import os
import platform
import re
import shutil
import subprocess
import time
from pathlib import Path

from .i18n import t

OS = platform.system()
IMAGE_EXT = {".jpg", ".jpeg", ".png", ".heic", ".webp", ".bmp", ".gif", ".tif", ".tiff"}
TEXT_EXT = {".txt", ".md", ".markdown", ".csv", ".json", ".py", ".html", ".htm", ".rtf", ".docx", ".pdf", ".tex"}


# --- screen geometry -----------------------------------------------------------------------
def work_area():
    """(x, y, w, h) of the main screen's usable area (no menu bar / Dock / taskbar), top-left origin."""
    try:
        if OS == "Darwin":
            from AppKit import NSScreen
            scr = NSScreen.mainScreen()
            full, vf = scr.frame(), scr.visibleFrame()
            top = full.size.height - (vf.origin.y + vf.size.height)
            return int(vf.origin.x), int(top), int(vf.size.width), int(vf.size.height)
        if OS == "Windows":
            import ctypes

            class RECT(ctypes.Structure):
                _fields_ = [("l", ctypes.c_long), ("t", ctypes.c_long), ("r", ctypes.c_long), ("b", ctypes.c_long)]
            r = RECT()
            ctypes.windll.user32.SystemParametersInfoW(0x0030, 0, ctypes.byref(r), 0)
            return r.l, r.t, r.r - r.l, r.b - r.t
    except Exception:
        pass
    try:
        import tkinter as tk
        root = tk._default_root
        if root:
            return 0, 28 if OS == "Darwin" else 0, root.winfo_screenwidth(), root.winfo_screenheight() - 80
    except Exception:
        pass
    return 0, 0, 1440, 860


LAYOUTS = {
    "left": (0, 0, .5, 1), "right": (.5, 0, .5, 1), "top": (0, 0, 1, .5), "bottom": (0, .5, 1, .5),
    "full": (0, 0, 1, 1), "center": (.15, .1, .7, .8),
    "topleft": (0, 0, .5, .5), "topright": (.5, 0, .5, .5), "bottomleft": (0, .5, .5, .5), "bottomright": (.5, .5, .5, .5),
    "leftthird": (0, 0, 1 / 3., 1), "middlethird": (1 / 3., 0, 1 / 3., 1), "rightthird": (2 / 3., 0, 1 / 3., 1),
}


def frame_for(pos, area=None):
    x, y, w, h = area or work_area()
    fx, fy, fw, fh = LAYOUTS[pos]
    return int(x + fx * w), int(y + fy * h), int(fw * w), int(fh * h)


def _osa(script):
    try:
        r = subprocess.run(["osascript", "-e", script], capture_output=True, text=True, timeout=8)
        return r.returncode == 0, (r.stderr or r.stdout).strip()
    except Exception as e:
        return False, str(e)


def place_window(app_name: str, target: str, pos: str) -> bool:
    """Move/size the front window of an app. app_name: display name, target: launch path."""
    x, y, w, h = frame_for(pos)
    if OS == "Darwin":
        proc = os.path.basename(target)[:-4] if target.endswith(".app") else app_name
        subprocess.call(["open", "-a", target], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        script = ('tell application "System Events"\n'
                  '  repeat 20 times\n'
                  '    if exists (window 1 of process "%(p)s") then exit repeat\n'
                  '    delay 0.15\n'
                  '  end repeat\n'
                  '  tell process "%(p)s"\n'
                  '    set frontmost to true\n'
                  '    try\n'
                  '      set value of attribute "AXFullScreen" of window 1 to false\n'
                  '    end try\n'
                  '    set position of window 1 to {%(x)d, %(y)d}\n'
                  '    set size of window 1 to {%(w)d, %(h)d}\n'
                  '  end tell\n'
                  'end tell') % {"p": proc.replace('"', ""), "x": x, "y": y, "w": w, "h": h}
        ok, _ = _osa(script)
        return ok
    if OS == "Windows":
        return _win_place(app_name, target, x, y, w, h)
    if shutil.which("wmctrl"):
        name = app_name.split()[0]
        subprocess.call(["wmctrl", "-r", name, "-b", "remove,maximized_vert,maximized_horz"])
        return subprocess.call(["wmctrl", "-r", name, "-e", "0,%d,%d,%d,%d" % (x, y, w, h)]) == 0
    return False


def _win_place(app_name, target, x, y, w, h) -> bool:
    import ctypes
    from ctypes import wintypes
    u32 = ctypes.windll.user32
    want = app_name.lower().split()[0]
    found = []

    def cb(hwnd, _):
        if not u32.IsWindowVisible(hwnd):
            return True
        n = u32.GetWindowTextLengthW(hwnd)
        if not n:
            return True
        buf = ctypes.create_unicode_buffer(n + 1)
        u32.GetWindowTextW(hwnd, buf, n + 1)
        title = buf.value.lower()
        pid = wintypes.DWORD()
        u32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        exe = ""
        try:
            import psutil
            exe = psutil.Process(pid.value).name().lower()
        except Exception:
            pass
        if want in title or want in exe:
            found.append(hwnd)
            return False
        return True
    proto = ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)
    for attempt in range(2):
        u32.EnumWindows(proto(cb), 0)
        if found:
            break
        try:
            os.startfile(target)  # type: ignore[attr-defined]
        except OSError:
            return False
        time.sleep(2.0)
    if not found:
        return False
    hwnd = found[0]
    u32.ShowWindow(hwnd, 9)          # restore
    u32.MoveWindow(hwnd, x, y, w, h, True)
    u32.SetForegroundWindow(hwnd)
    return True


def arrange(pairs) -> str:
    """pairs: [(spoken app, position)] → 'Spotify on the left, Chrome on the right'."""
    from . import apps
    done, missing = [], []
    for spoken, pos in pairs:
        hit = apps.resolve(spoken)
        if not hit:
            missing.append(spoken)
            continue
        name, target = hit
        if place_window(name, target, pos):
            done.append("%s → %s" % (name.title(), t("pos_" + pos)))
        else:
            missing.append(name)
    if not done:
        return t("arrange_fail", apps=", ".join(missing) or "?")
    text = t("arranged", what="; ".join(done))
    if missing:
        text += " " + t("arrange_some_fail", apps=", ".join(missing))
    return text


# --- find files by what's inside them ----------------------------------------------------
def _roots():
    from .skills import folder_path
    seen, out = set(), []
    for key in ("documents", "desktop", "downloads"):
        p = folder_path(key)
        if p and str(p) not in seen and os.path.isdir(str(p)):
            seen.add(str(p))
            out.append(str(p))
    return out


def find_by_content(query: str, limit: int = 3, budget: float = 6.0):
    """Files whose NAME or TEXT matches the query words. Returns [(score, path)]."""
    from .docs import extract as extract_text
    from .text import normalize
    words = [w for w in normalize(query).split() if len(w) > 2]
    if not words:
        return []
    start = time.time()
    results = []
    scanned = 0
    for root in _roots():
        for d, subs, files in os.walk(root):
            subs[:] = [s for s in subs if not s.startswith(".") and s not in ("node_modules", "Library", "venv", ".git")]
            for f in files:
                if time.time() - start > budget or scanned > 4000:
                    break
                ext = os.path.splitext(f)[1].lower()
                if ext not in TEXT_EXT:
                    continue
                path = os.path.join(d, f)
                scanned += 1
                name = normalize(f)
                score = sum(3 for w in words if w in name)
                try:
                    if os.path.getsize(path) < 25 * 1024 * 1024:
                        text = normalize((extract_text(path) or "")[:60000])
                        score += sum(min(5, text.count(w)) for w in words)
                        if all(w in text for w in words):
                            score += 6
                except Exception:
                    pass
                if score:
                    results.append((score, path))
    results.sort(key=lambda r: (-r[0], -os.path.getmtime(r[1])))
    return results[:limit]


# --- photos → PDF, merge PDFs -----------------------------------------------------------------
def selected_files():
    """Files selected in Finder (macOS) — so 'turn these into a PDF' means what you selected."""
    if OS != "Darwin":
        return []
    try:
        r = subprocess.run(["osascript", "-e", 'tell application "Finder" to set s to selection as alias list\n'
                            'set r to ""\nrepeat with f in s\nset r to r & POSIX path of f & linefeed\nend repeat\nreturn r'],
                           capture_output=True, text=True, timeout=8)
    except Exception:
        return []
    return [l for l in r.stdout.splitlines() if l.strip()]


def recent_files(exts, hours=24, max_n=20):
    out = []
    cutoff = time.time() - hours * 3600
    for root in _roots():
        try:
            for f in os.listdir(root):
                p = os.path.join(root, f)
                if os.path.splitext(f)[1].lower() in exts and os.path.isfile(p) and os.path.getmtime(p) >= cutoff:
                    out.append(p)
        except OSError:
            pass
    out.sort(key=os.path.getmtime)
    return out[-max_n:]


def _out_path(stem: str, ext: str) -> str:
    from .skills import folder_path
    base = Path(folder_path("documents") or Path.home()) / "Zukko"
    base.mkdir(parents=True, exist_ok=True)
    name = "%s %s" % (stem, _dt.datetime.now().strftime("%Y-%m-%d %H.%M"))
    path = base / (name + ext)
    n = 2
    while path.exists():
        path = base / ("%s (%d)%s" % (name, n, ext))
        n += 1
    return str(path)


def images_to_pdf(paths=None):
    """One PDF from photos: the Finder selection, else today's photos in Desktop/Documents/Downloads."""
    paths = [p for p in (paths or selected_files()) if os.path.splitext(p)[1].lower() in IMAGE_EXT] \
        or recent_files(IMAGE_EXT)
    if not paths:
        return None, t("pdf_no_images")
    from PIL import Image
    pages = []
    for p in paths:
        try:
            im = Image.open(p)
            im.load()
            if im.mode != "RGB":
                im = im.convert("RGB")
            pages.append(im)
        except Exception:
            continue
    if not pages:
        return None, t("pdf_no_images")
    out = _out_path(t("pdf_photos_name"), ".pdf")
    pages[0].save(out, "PDF", resolution=150.0, save_all=True, append_images=pages[1:])
    return out, t("pdf_made", n=len(pages), path=out)


def merge_pdfs(paths=None):
    paths = [p for p in (paths or selected_files()) if p.lower().endswith(".pdf")] or recent_files({".pdf"}, max_n=10)
    if len(paths) < 2:
        return None, t("pdf_need_two")
    from pypdf import PdfWriter
    w = PdfWriter()
    for p in paths:
        w.append(p)
    out = _out_path(t("pdf_merged_name"), ".pdf")
    with open(out, "wb") as f:
        w.write(f)
    return out, t("pdf_merged", n=len(paths), path=out)


# --- dictation: put text into whatever app has the cursor -----------------------------------
_PUNCT_UZ = [(r"\s*\b(vergul)\b", ","), (r"\s*\b(nuqta)\b", "."), (r"\s*\b(soroq belgisi|so'roq belgisi|savol belgisi)\b", "?"),
             (r"\s*\b(undov belgisi)\b", "!"), (r"\s*\b(ikki nuqta)\b", ":"), (r"\s*\b(yangi qator)\b\s*", "\n"),
             (r"\s*\b(comma)\b", ","), (r"\s*\b(period|full stop)\b", "."), (r"\s*\b(question mark)\b", "?"),
             (r"\s*\b(new line)\b\s*", "\n"), (r"\b(e+|mm+|aa+|uh+|um+|hmm+)\b\s*", "")]


def clean_dictation(text: str) -> str:
    """Spoken punctuation → symbols, fillers out, sentences capitalised."""
    s = " " + (text or "").strip() + " "
    for pat, rep in _PUNCT_UZ:
        s = re.sub(pat, rep, s, flags=re.I)
    s = re.sub(r"\s+([,.?!:])", r"\1", s)
    s = re.sub(r"[ \t]+", " ", s).strip()
    s = re.sub(r"(^|[.?!]\s+|\n)([a-zа-яʻ'])", lambda m: m.group(1) + m.group(2).upper(), s)
    return s


def _clipboard_get():
    try:
        if OS == "Darwin":
            return subprocess.run(["pbpaste"], capture_output=True, text=True, timeout=3).stdout
        if OS == "Windows":
            return subprocess.run(["powershell", "-NoProfile", "-Command", "Get-Clipboard"], capture_output=True,
                                  text=True, timeout=5, creationflags=0x08000000).stdout.rstrip("\r\n")
        for cmd in (["xclip", "-o", "-selection", "clipboard"], ["wl-paste", "-n"]):
            if shutil.which(cmd[0]):
                return subprocess.run(cmd, capture_output=True, text=True, timeout=3).stdout
    except Exception:
        pass
    return None


def _clipboard_set(text):
    try:
        if OS == "Darwin":
            subprocess.run(["pbcopy"], input=text, text=True, timeout=3)
        elif OS == "Windows":
            subprocess.run(["clip"], input=text.encode("utf-16le"), timeout=3, creationflags=0x08000000)
        else:
            for cmd in (["xclip", "-selection", "clipboard"], ["wl-copy"]):
                if shutil.which(cmd[0]):
                    subprocess.run(cmd, input=text, text=True, timeout=3)
                    break
        return True
    except Exception:
        return False


def type_text(text: str) -> bool:
    """Paste text into the focused field, then give the user's clipboard back."""
    if not text:
        return False
    old = _clipboard_get()
    if not _clipboard_set(text):
        return False
    time.sleep(0.05)
    ok = False
    try:
        if OS == "Darwin":
            import Quartz as Q
            for down in (True, False):
                ev = Q.CGEventCreateKeyboardEvent(None, 9, down)      # 9 = V
                Q.CGEventSetFlags(ev, Q.kCGEventFlagMaskCommand)
                Q.CGEventPost(Q.kCGHIDEventTap, ev)
            ok = True
        elif OS == "Windows":
            import ctypes
            u32 = ctypes.windll.user32
            u32.keybd_event(0x11, 0, 0, 0)
            u32.keybd_event(0x56, 0, 0, 0)
            u32.keybd_event(0x56, 0, 2, 0)
            u32.keybd_event(0x11, 0, 2, 0)
            ok = True
        else:
            from pynput.keyboard import Controller, Key
            kb = Controller()
            with kb.pressed(Key.ctrl):
                kb.press("v")
                kb.release("v")
            ok = True
    except Exception:
        ok = False
    if old is not None:
        time.sleep(0.4)
        _clipboard_set(old)
    return ok


# --- grab a part of the screen ----------------------------------------------------------------
def grab(box):
    """PNG bytes of screen box (x0, y0, x1, y1) in screen points, or None."""
    x0, y0, x1, y1 = [int(v) for v in box]
    if x1 - x0 < 4 or y1 - y0 < 4:
        return None
    try:
        if OS == "Darwin":
            tmp = "/tmp/zukko-region.png"
            subprocess.call(["screencapture", "-x", "-R%d,%d,%d,%d" % (x0, y0, x1 - x0, y1 - y0), tmp])
            with open(tmp, "rb") as f:
                data = f.read()
            os.remove(tmp)
            return data or None
        from io import BytesIO
        from PIL import ImageGrab
        img = ImageGrab.grab(bbox=(x0, y0, x1, y1))
        buf = BytesIO()
        img.save(buf, "PNG")
        return buf.getvalue()
    except Exception:
        return None


# --- "Spotify chapda, Chrome o'ngda" -------------------------------------------------------------
_POS = [
    ("topleft", r"\b(chap tepa\w*|chap yuqori\w*|yuqori chap\w*|tepa chap\w*|top left)\b"),
    ("topright", r"\b(ong tepa\w*|ong yuqori\w*|yuqori ong\w*|tepa ong\w*|top right)\b"),
    ("bottomleft", r"\b(chap past\w*|past chap\w*|bottom left)\b"),
    ("bottomright", r"\b(ong past\w*|past ong\w*|bottom right)\b"),
    ("full", r"\b(toliq ekran\w*|butun ekran\w*|full ?screen|maximi[sz]e|kattalashtir\w*|katta qil\w*)\b"),
    ("center", r"\b(markaz\w*|ortaga|ortada|center|centre|middle)\b"),
    ("left", r"\b(chap\w*|left)\b"),
    ("right", r"\b(ong\w*|right)\b"),
    ("top", r"\b(tepa\w*|yuqori\w*|top)\b"),
    ("bottom", r"\b(past\w*|bottom)\b"),
]
_ARR_FILLER = r"\b(qoy|qoyib|qoyib ber|joyla\w*|surib|sur|tomon\w*|taraf\w*|qil|ochib|on|the|put|move|side|half|of|screen|ekran\w*|yarm\w*|da|ga|ni|to|in|and|va|oynasi\w*|oyna\w*|window)\b"


def parse_arrange(text: str):
    """→ [(spoken app, position)] when every part names an installed app and a place."""
    from . import apps
    from .text import normalize
    t_ = normalize(text)
    if not any(re.search(p, t_) for _, p in _POS):
        return None
    # cut after every place word: "spotify chapga chrome ongga qoy" → ["spotify chapga", "chrome ongga qoy"]
    combined = "|".join("(?:%s)" % p for _, p in _POS)
    parts, start = [], 0
    for m in re.finditer(combined, t_):
        parts.append(t_[start:m.end()])
        start = m.end()
    if parts and t_[start:].strip():
        tail = t_[start:]
        if re.sub(_ARR_FILLER, " ", tail).strip():
            return None
        parts[-1] += tail
    pairs = []
    for part in parts:
        pos = next((k for k, p in _POS if re.search(p, part)), None)
        if not pos:
            return None
        rest = part
        for _, p in _POS:
            rest = re.sub(p, " ", rest)
        rest = re.sub(_ARR_FILLER, " ", rest)
        rest = " ".join(rest.split())
        if not rest and pairs:          # "Chrome chap tepada" split into two place words: merge
            continue
        if not rest or not apps.resolve(rest):
            return None
        pairs.append((rest, pos))
    return pairs or None
