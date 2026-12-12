"""What Zukko can actually do on the PC. No extra libraries: stdlib only.

Works on Windows (7+), macOS and Linux. Every action fails softly: if a
tool is missing, Zukko says so instead of crashing.
"""

from __future__ import annotations

import datetime as _dt
import json
import os
import platform
import random
import re
import shutil
import subprocess
import threading
import time
import urllib.parse
import urllib.request
import webbrowser
from pathlib import Path

from . import config
from .net import urlopen
from .i18n import raw, t
from .text import normalize
from .more_skills import MoreSkills

OS = platform.system()  # "Windows", "Darwin", "Linux"

_WEATHER = {113: "w_clear", 116: "w_partly", 119: "w_cloudy", 122: "w_cloudy",
            143: "w_fog", 248: "w_fog", 260: "w_fog", 200: "w_storm", 386: "w_storm", 389: "w_storm"}
for _c in (176, 263, 266, 293, 296, 299, 302, 305, 308, 353, 356, 359, 281, 284, 311, 314):
    _WEATHER[_c] = "w_rain"
for _c in (179, 182, 185, 227, 230, 317, 320, 323, 326, 329, 332, 335, 338, 350, 362, 365, 368, 371, 374, 377, 392, 395):
    _WEATHER[_c] = "w_snow"

# Folder key -> candidate folder names (English names are what Windows/macOS use on disk).
_FOLDERS = {
    "documents": ["Documents", "Hujjatlar", "Документы"],
    "downloads": ["Downloads", "Yuklamalar", "Загрузки"],
    "pictures": ["Pictures", "Rasmlar", "Изображения"],
    "music": ["Music", "Musiqa", "Музыка"],
    "videos": ["Videos", "Movies", "Videolar", "Видео"],
    "desktop": ["Desktop", "Ish stoli", "Рабочий стол"],
}
_XDG = {"documents": "DOCUMENTS", "downloads": "DOWNLOAD", "pictures": "PICTURES",
        "music": "MUSIC", "videos": "VIDEOS", "desktop": "DESKTOP"}
_SKIP_DIRS = {"node_modules", "AppData", "Library", "__pycache__", "venv", ".venv", "site-packages",
              "Windows", "Program Files", "Program Files (x86)", "$Recycle.Bin", "snap"}


def _run(cmd, shell=False) -> bool:
    try:
        flags = 0x08000000 if OS == "Windows" else 0  # CREATE_NO_WINDOW
        subprocess.Popen(cmd, shell=shell, stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL, creationflags=flags)
        return True
    except (OSError, ValueError):
        return False


def _first(*names):
    for n in names:
        if shutil.which(n):
            return n
    return None


def open_path(path) -> bool:
    """Open a file or folder with its default program."""
    path = str(path)
    try:
        if OS == "Windows":
            os.startfile(path)  # type: ignore[attr-defined]
            return True
        return _run(["open" if OS == "Darwin" else "xdg-open", path])
    except OSError:
        return False


def folder_path(key: str):
    home = Path.home()
    if key == "home":
        return home
    if OS == "Linux" and shutil.which("xdg-user-dir"):
        try:
            p = subprocess.check_output(["xdg-user-dir", _XDG[key]], text=True).strip()
            if p and Path(p).exists() and Path(p) != home:
                return Path(p)
        except (OSError, subprocess.CalledProcessError):
            pass
    for base in (home, home / "OneDrive"):
        for name in _FOLDERS.get(key, []):
            if (base / name).is_dir():
                return base / name
    return None


def find_files(query: str, roots=None, limit_seconds: float = 6.0, max_results: int = 20):
    """Search file names under the user's folders. Returns best matches first."""
    words = [w for w in normalize(query).split() if len(w) > 1]
    if not words:
        return []
    roots = roots or [p for p in (folder_path(k) for k in ("desktop", "documents", "downloads", "pictures", "music", "videos")) if p] + [Path.home()]
    seen, found = set(), []
    deadline = time.time() + limit_seconds
    for root in roots:
        for dirpath, dirnames, filenames in os.walk(str(root)):
            if time.time() > deadline:
                break
            dirnames[:] = [d for d in dirnames if not d.startswith(".") and d not in _SKIP_DIRS]
            for fn in filenames:
                full = os.path.join(dirpath, fn)
                if full in seen:
                    continue
                seen.add(full)
                name = normalize(os.path.splitext(fn)[0])
                if all(w in name for w in words):
                    score = 3 if name == " ".join(words) else 2 if name.startswith(words[0]) else 1
                    try:
                        mtime = os.path.getmtime(full)
                    except OSError:
                        mtime = 0
                    found.append((score, mtime, full))
    found.sort(key=lambda x: (x[0], x[1]), reverse=True)
    return [f[2] for f in found[:max_results]]


def youtube_results(query: str, n: int = 6):
    """[(title, video_id)] of YouTube's own results for a query (no API key)."""
    import json as _json
    try:
        url = "https://www.youtube.com/results?search_query=" + urllib.parse.quote(query)
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0", "Accept-Language": "uz,en;q=0.8"})
        with urlopen(req, timeout=7) as r:
            html = r.read(1500000).decode("utf-8", "ignore")
    except Exception:
        return []
    out, seen = [], set()
    for m in re.finditer(r'"videoRenderer":\{"videoId":"([\w-]{11})".{0,1500}?"title":\{"runs":\[\{"text":"((?:[^"\\]|\\.)*)"', html, re.S):
        vid = m.group(1)
        if vid in seen:
            continue
        seen.add(vid)
        try:
            title = _json.loads('"%s"' % m.group(2))
        except ValueError:
            title = m.group(2)
        out.append((title, vid))
        if len(out) >= n:
            break
    return out


def _first_video(query: str):
    """Id of the first YouTube result (so "qo'y" really plays it, not just shows a list)."""
    hits = youtube_results(query, 1)
    if hits:
        return hits[0][1]
    try:
        url = "https://www.youtube.com/results?search_query=" + urllib.parse.quote(query)
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0", "Accept-Language": "uz,en;q=0.8"})
        with urlopen(req, timeout=6) as r:
            html = r.read(800000).decode("utf-8", "ignore")
        m = re.search(r'"videoRenderer":\{"videoId":"([\w-]{11})"', html) or re.search(r'"videoId":"([\w-]{11})"', html)
        return m.group(1) if m else None
    except Exception:
        return None


def _find_start_menu(name: str):
    low = (name or "").lower()
    for root in (os.path.join(os.environ.get("ProgramData", ""), r"Microsoft\Windows\Start Menu\Programs"),
                 os.path.join(os.environ.get("APPDATA", ""), r"Microsoft\Windows\Start Menu\Programs")):
        for d, _sub, files in os.walk(root):
            for f in files:
                if f.lower().startswith(low) and f.lower().endswith(".lnk"):
                    return os.path.join(d, f)
    return None


def notify_os(title: str, body: str) -> None:
    """A system notification (macOS / Linux). Never raises."""
    body = (body or "")[:180]
    try:
        if OS == "Darwin":
            script = 'display notification "%s" with title "%s"' % (body.replace('"', "'"), title.replace('"', "'"))
            subprocess.Popen(["osascript", "-e", script], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        elif OS == "Linux" and shutil.which("notify-send"):
            subprocess.Popen(["notify-send", title, body], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception:
        pass


def _human_size(n: int) -> str:
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if n < 1024 or unit == "TB":
            return ("%d %s" % (n, unit)) if unit == "B" else ("%.1f %s" % (n, unit))
        n /= 1024.0
    return str(n)


class Skills(MoreSkills):
    def __init__(self, cfg: dict, notify=None):
        self.cfg = cfg
        self.notify = notify or (lambda text: None)
        self.ai = None          # set by Brain (for summaries and screen analysis)
        self.last_files = []    # short-term memory: "open the second one"

    # --- Agent tools: web research, files, clipboard, apps, reminders, math ----------------
    def web_search(self, query: str) -> str:
        from . import web
        if not query:
            return t("search_ask")
        try:
            results = web.search(query)
        except Exception as e:
            return t("web_fail", e=str(e)[:80])
        if not results:
            return t("web_none", q=query)
        return "\n".join("%d. %s — %s (%s)" % (i + 1, r["title"], r["snippet"][:180], r["url"]) for i, r in enumerate(results))

    def read_webpage(self, url: str) -> str:
        from . import web
        try:
            return web.read(url)
        except Exception as e:
            return t("web_fail", e=str(e)[:80])

    def save_text(self, filename: str, content: str) -> str:
        """Write a text/markdown file into Documents/Zukko (never anywhere else, never overwrites)."""
        base = Path(folder_path("documents") or config.DATA_DIR) / "Zukko"
        base.mkdir(parents=True, exist_ok=True)
        name = re.sub(r"[^\w\- .]", "", os.path.basename(filename or "zukko")).strip(" .") or "zukko"
        if not os.path.splitext(name)[1]:
            name += ".md"
        if os.path.splitext(name)[1].lower() not in (".md", ".txt", ".csv", ".html", ".json"):
            name += ".txt"
        target = base / name
        n = 2
        while target.exists():
            stem, ext = os.path.splitext(name)
            target = base / ("%s (%d)%s" % (stem, n, ext))
            n += 1
        target.write_text(content or "", encoding="utf-8")
        self.last_files = [str(target)]
        return t("saved_file", path=str(target))

    def copy_text(self, text: str) -> str:
        data = (text or "").encode("utf-8")
        try:
            if OS == "Darwin":
                subprocess.run(["pbcopy"], input=data, check=True)
            elif OS == "Windows":
                subprocess.run(["clip"], input=(text or "").encode("utf-16le"), check=True, creationflags=0x08000000)
            elif shutil.which("xclip"):
                subprocess.run(["xclip", "-selection", "clipboard"], input=data, check=True)
            elif shutil.which("wl-copy"):
                subprocess.run(["wl-copy"], input=data, check=True)
            else:
                return t("clip_fail")
        except Exception:
            return t("clip_fail")
        return t("copied")

    @staticmethod
    def app_exists(name: str) -> bool:
        """Cheap check that an app with this name is installed (no shell)."""
        name = (name or "").strip()
        if not name or any(c in name for c in ";&|`$<>/\\"):
            return False
        low = name.lower()
        if OS == "Darwin":
            for root in ("/Applications", "/System/Applications", os.path.expanduser("~/Applications")):
                try:
                    if any(f.lower() == low + ".app" for f in os.listdir(root)):
                        return True
                except OSError:
                    pass
            return False
        if OS == "Windows":
            if shutil.which(low):
                return True
            for root in (os.path.join(os.environ.get("ProgramData", ""), r"Microsoft\Windows\Start Menu\Programs"),
                         os.path.join(os.environ.get("APPDATA", ""), r"Microsoft\Windows\Start Menu\Programs")):
                for _dir, _sub, files in os.walk(root):
                    if any(f.lower().startswith(low) and f.lower().endswith(".lnk") for f in files):
                        return True
            return False
        return bool(shutil.which(low) or shutil.which(low.replace(" ", "-")))

    def open_any_app(self, name: str) -> str:
        name = (name or "").strip()
        if not name or any(c in name for c in ";&|`$<>"):
            return t("app_missing", app=name or "?")
        ok = False
        if OS == "Darwin":
            ok = subprocess.call(["open", "-a", name], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) == 0
        elif OS == "Windows":
            lnk = _find_start_menu(name)
            if lnk:
                try:
                    os.startfile(lnk)  # type: ignore[attr-defined]
                    ok = True
                except OSError:
                    ok = False
            else:
                ok = _run('start "" "%s"' % name, shell=True)
        else:
            exe = shutil.which(name.lower()) or shutil.which(name.lower().replace(" ", "-"))
            ok = bool(exe) and _run([exe])
        return t("opening", what=name) if ok else t("app_missing", app=name)

    def remind_at(self, at: str, text: str, date: str = "") -> str:
        """A reminder at a clock time (and optional date). Saved to disk, so it survives restarts and
        updates; the scheduler announces it on time."""
        from . import planner
        m = re.match(r"^\s*(\d{1,2})[:.](\d{2})\s*$", at or "")
        if not m:
            return t("remind_bad")
        now = _dt.datetime.now()
        hm = (int(m.group(1)) % 24, int(m.group(2)) % 60)
        if date:
            try:
                day = _dt.date.fromisoformat(date)
            except ValueError:
                day = now.date()
            target = _dt.datetime(day.year, day.month, day.day, hm[0], hm[1])
        else:
            target = now.replace(hour=hm[0], minute=hm[1], second=0, microsecond=0)
            if target <= now:
                target += _dt.timedelta(days=1)
        planner.add(text or t("timer_done"), "reminder", target.date(), hm)
        when = target.strftime("%H:%M") if target.date() == now.date() else target.strftime("%d.%m %H:%M")
        return t("remind_set", time=when, text=text or "")

    def calc_expr(self, expression: str) -> str:
        import ast
        import math as _m
        allowed = {"sqrt": _m.sqrt, "sin": _m.sin, "cos": _m.cos, "tan": _m.tan, "log": _m.log, "log10": _m.log10,
                   "pi": _m.pi, "e": _m.e, "abs": abs, "round": round}
        ops = (ast.Expression, ast.BinOp, ast.UnaryOp, ast.Constant, ast.Add, ast.Sub, ast.Mult, ast.Div,
               ast.Pow, ast.Mod, ast.FloorDiv, ast.USub, ast.UAdd, ast.Call, ast.Name, ast.Load)
        expr = (expression or "").replace("^", "**").replace("×", "*").replace("÷", "/").replace(",", ".")
        try:
            tree = ast.parse(expr, mode="eval")
            for node in ast.walk(tree):
                if not isinstance(node, ops) or (isinstance(node, ast.Name) and node.id not in allowed):
                    raise ValueError("not allowed")
                if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Pow):
                    if not isinstance(node.right, ast.Constant) or abs(node.right.value) > 100:
                        raise ValueError("exponent too large")
            value = eval(compile(tree, "<calc>", "eval"), {"__builtins__": {}}, allowed)
        except Exception:
            return t("calc_bad")
        if isinstance(value, float):
            value = int(value) if value.is_integer() else round(value, 6)
        return t("calc", r=value)

    # --- System status ------------------------------------------------------------
    def system_status(self) -> str:
        try:
            import psutil
            cpu = psutil.cpu_percent(interval=0.3)
            mem = psutil.virtual_memory().percent
            disk = psutil.disk_usage(str(Path.home()))
            free = _human_size(disk.free)
            msg = t("sys_status", cpu=int(cpu), mem=int(mem), free=free)
        except Exception:
            total, used, free_b = shutil.disk_usage(str(Path.home()))
            msg = t("sys_status_basic", free=_human_size(free_b))
        bat = self.battery()
        if bat != t("battery_none"):
            msg += " " + bat
        return msg

    # --- Folders & files (read-only) ----------------------------------------------------
    def list_folder(self, folder: str) -> str:
        p = folder_path(folder)
        name = raw("folders").get(folder, folder)
        if not p:
            return t("folder_missing", folder=name)
        try:
            entries = sorted((e for e in os.scandir(str(p)) if not e.name.startswith(".")),
                             key=lambda e: e.stat().st_mtime, reverse=True)
        except OSError:
            return t("folder_missing", folder=name)
        files = [e.name for e in entries if e.is_file()]
        dirs = [e.name for e in entries if e.is_dir()]
        self.last_files = [os.path.join(str(p), f) for f in files[:10]]
        if not files and not dirs:
            return t("folder_empty", folder=name)
        return t("folder_list", folder=name, n=len(files), d=len(dirs), items=", ".join(files[:6]) or "—")

    def largest_files(self, folder: str = "downloads", count: int = 3) -> str:
        p = folder_path(folder)
        name = raw("folders").get(folder, folder)
        if not p:
            return t("folder_missing", folder=name)
        count = max(1, min(int(count or 3), 10))
        found = []
        deadline = time.time() + 8
        for dirpath, dirnames, filenames in os.walk(str(p)):
            if time.time() > deadline:
                break
            dirnames[:] = [d for d in dirnames if not d.startswith(".") and d not in _SKIP_DIRS]
            for fn in filenames:
                full = os.path.join(dirpath, fn)
                try:
                    found.append((os.path.getsize(full), full))
                except OSError:
                    pass
        if not found:
            return t("folder_empty", folder=name)
        found.sort(reverse=True)
        top = found[:count]
        self.last_files = [f for _, f in top]
        items = "; ".join("%s (%s)" % (os.path.basename(f), _human_size(sz)) for sz, f in top)
        return t("largest", n=len(top), folder=name, items=items)

    def read_document(self, query: str) -> str:
        from .docs import DOC_EXT, extract, local_summary
        if not query:
            return t("file_ask")
        files = [f for f in find_files(query) if os.path.splitext(f)[1].lower() in DOC_EXT]
        if not files:
            return t("file_none", q=query)
        path = files[0]
        try:
            text = extract(path)
        except Exception as e:
            return t("doc_fail", file=os.path.basename(path), e=str(e)[:60])
        if not text.strip():
            return t("doc_empty", file=os.path.basename(path))
        name = os.path.basename(path)
        if self.ai is not None and self.ai.enabled:
            try:
                summary = self.ai.summarize(text)
                return t("doc_summary", file=name, s=summary)
            except Exception:
                pass
        return t("doc_summary_local", file=name, s=local_summary(text), w=len(text.split()))

    def capture_screen(self):
        """PNG bytes of the main screen (≤1600 px), or None. Never kept on disk."""
        import tempfile
        path = os.path.join(tempfile.gettempdir(), "zukko_screen.png")
        ok = False
        try:
            from PIL import ImageGrab
            img = ImageGrab.grab()
            img.thumbnail((1600, 1600))
            img.save(path)
            ok = True
        except Exception:
            if OS == "Darwin":
                ok = subprocess.call(["screencapture", "-x", path]) == 0
        if not ok:
            return None
        try:
            with open(path, "rb") as f:
                return f.read()
        finally:
            try:
                os.remove(path)
            except OSError:
                pass

    def locate_on_screen(self, target: str):
        """Ask the vision AI where something is → (fx, fy, label) as 0..1 fractions, or None."""
        import json
        png = self.capture_screen()
        if not png:
            return None
        q = ('Find "%s" on this screenshot. Reply ONLY with JSON: {"x": <0..1 from left>, "y": <0..1 from top>, '
             '"label": "<2-4 words>"} for the centre of that element, or {"x": null} if it is not visible.' % target)
        raw = self.ai.look(png, q)
        m = re.search(r"\{.*\}", raw or "", re.S)
        if not m:
            return None
        try:
            d = json.loads(m.group(0))
            x, y = d.get("x"), d.get("y")
            if x is None or y is None:
                return None
            x, y = float(x), float(y)
            if x > 1.5 or y > 1.5:      # some models answer in pixels of the 1600-px image
                from PIL import Image
                import io
                w, h = Image.open(io.BytesIO(png)).size
                x, y = x / w, y / h
            if 0 <= x <= 1 and 0 <= y <= 1:
                return x, y, str(d.get("label") or target)[:40]
        except Exception:
            return None
        return None

    def screen_look(self, question: str = "") -> str:
        if self.ai is None or not self.ai.vision_ready():
            return t("screen_need_ai")
        import tempfile
        path = os.path.join(tempfile.gettempdir(), "zukko_screen.png")
        ok = False
        try:
            from PIL import ImageGrab
            img = ImageGrab.grab()
            img.thumbnail((1600, 1600))
            img.save(path)
            ok = True
        except Exception:
            if OS == "Darwin":
                ok = subprocess.call(["screencapture", "-x", path]) == 0
        if not ok:
            return t("screenshot_fail")
        try:
            with open(path, "rb") as f:
                data = f.read()
            os.remove(path)  # not kept on disk
            return self.ai.look(data, question)
        except Exception as e:
            return t("ai_failed", p="AI", e=str(e)[:80])

    # --- Time ---------------------------------------------------------------
    def time(self) -> str:
        now = _dt.datetime.now()
        return t("time", h=now.hour, m=now.minute)

    def date(self) -> str:
        d = _dt.date.today()
        return t("date", d=d.day, month=raw("months")[d.month - 1], weekday=raw("weekdays")[d.weekday()])

    def timer(self, seconds, label=None) -> str:
        if not seconds:
            return t("timer_ask")
        done = t("timer_done_label", what=label) if label else t("timer_done")
        th = threading.Timer(seconds, lambda: self.notify(done))
        th.daemon = True
        th.start()
        return t("timer_set", dur=_duration(seconds))

    # --- Notes --------------------------------------------------------------
    def note_add(self, text: str) -> str:
        if not text:
            return t("note_ask")
        config.DATA_DIR.mkdir(parents=True, exist_ok=True)
        stamp = _dt.datetime.now().strftime("%d.%m %H:%M")
        with open(config.NOTES_FILE, "a", encoding="utf-8") as f:
            f.write("[%s] %s\n" % (stamp, text))
        return t("note_saved", text=text)

    def notes_read(self) -> str:
        if not config.NOTES_FILE.exists():
            return t("notes_none")
        lines = [l.split("] ", 1)[-1].strip() for l in config.NOTES_FILE.read_text(encoding="utf-8").splitlines() if l.strip()]
        if not lines:
            return t("notes_none")
        return t("notes_list", items="; ".join(lines[-5:]))

    def notes_clear(self) -> str:
        if config.NOTES_FILE.exists():
            config.NOTES_FILE.unlink()
        return t("notes_cleared")

    # --- Web ------------------------------------------------------------------
    def open_url(self, url: str) -> str:
        webbrowser.open(url)
        host = urllib.parse.urlparse(url).netloc.replace("www.", "")
        return t("opening", what=host)

    def search(self, query: str) -> str:
        if not query:
            return t("search_ask")
        webbrowser.open("https://www.google.com/search?q=" + urllib.parse.quote(query))
        return t("searching", q=query)

    def youtube(self, query: str, play: bool = False) -> str:
        if not query:
            return self.open_url("https://www.youtube.com")
        if play:
            vid = _first_video(query)
            if vid:
                webbrowser.open("https://www.youtube.com/watch?v=%s&autoplay=1" % vid)
                return t("yt_playing", q=query)
        webbrowser.open("https://www.youtube.com/results?search_query=" + urllib.parse.quote(query))
        return t("youtube", q=query)

    def weather(self, city=None) -> str:
        city = city or self.cfg.get("city", "Tashkent")
        try:
            url = "https://wttr.in/%s?format=j1" % urllib.parse.quote(city)
            req = urllib.request.Request(url, headers={"User-Agent": "zukko"})
            with urlopen(req, timeout=7) as r:
                data = json.loads(r.read().decode("utf-8"))
            cur = data["current_condition"][0]
            temp, feels = int(cur["temp_C"]), int(cur["FeelsLikeC"])
            msg = t("weather", city=city, temp=temp)
            key = _WEATHER.get(int(cur.get("weatherCode", 0)))
            if key:
                msg += ", " + t(key)
            if feels != temp:
                msg += t("feels", feels=feels)
            if temp <= 0:
                msg += t("cold")
            elif temp >= 35:
                msg += t("hot")
            return msg + "."
        except Exception:
            return t("weather_offline")

    # --- Files & folders -------------------------------------------------------
    def open_folder(self, key: str) -> str:
        name = raw("folders").get(key, key)
        p = folder_path(key)
        if p and open_path(p):
            return t("opening", what=name)
        return t("folder_missing", folder=name)

    def find_file(self, query: str) -> str:
        if not query:
            return t("file_ask")
        files = find_files(query)
        if not files:
            return t("file_none", q=query)
        open_path(files[0])
        name = os.path.basename(files[0])
        if len(files) == 1:
            return t("file_opened", file=name)
        return t("file_many", n=len(files), file=name)

    def recent_files(self) -> str:
        found = []
        for key in ("desktop", "documents", "downloads"):
            p = folder_path(key)
            if not p:
                continue
            try:
                for e in os.scandir(str(p)):
                    if e.is_file() and not e.name.startswith("."):
                        found.append((e.stat().st_mtime, e.name))
            except OSError:
                pass
        if not found:
            return t("recent_none")
        found.sort(reverse=True)
        return t("recent", items=", ".join(n for _, n in found[:5]))

    # --- Apps -----------------------------------------------------------------
    def open_app(self, app: str) -> str:
        names = raw("apps")
        if app == "browser":
            return self.open_url("https://www.google.com")
        if app == "telegram":
            if OS == "Windows":
                try:
                    os.startfile("tg://")  # type: ignore[attr-defined]
                    return t("opening", what="Telegram")
                except OSError:
                    pass
            elif OS == "Darwin" and subprocess.call(["open", "-a", "Telegram"], stderr=subprocess.DEVNULL) == 0:
                return t("opening", what="Telegram")
            elif _first("telegram-desktop", "Telegram") and _run([_first("telegram-desktop", "Telegram")]):
                return t("opening", what="Telegram")
            return self.open_url("https://web.telegram.org")
        if app == "files":
            return self.open_folder("home")

        ok = False
        if OS == "Windows":
            cmd = {"calculator": "calc", "notepad": "notepad", "terminal": "start cmd",
                   "settings": "start ms-settings:", "taskmgr": "taskmgr", "paint": "mspaint"}.get(app)
            ok = bool(cmd) and _run(cmd, shell=True)
        elif OS == "Darwin":
            name = {"calculator": "Calculator", "notepad": "TextEdit", "terminal": "Terminal",
                    "settings": "System Settings", "taskmgr": "Activity Monitor", "paint": "Preview"}.get(app)
            ok = bool(name) and subprocess.call(["open", "-a", name], stderr=subprocess.DEVNULL) == 0
            if not ok and app == "settings":
                ok = subprocess.call(["open", "-a", "System Preferences"], stderr=subprocess.DEVNULL) == 0
        else:
            options = {
                "calculator": ("gnome-calculator", "kcalc", "galculator", "mate-calc", "xcalc"),
                "notepad": ("gedit", "gnome-text-editor", "mousepad", "xed", "kate", "pluma", "leafpad"),
                "terminal": ("x-terminal-emulator", "gnome-terminal", "xfce4-terminal", "konsole", "xterm"),
                "settings": ("gnome-control-center", "xfce4-settings-manager", "systemsettings"),
                "taskmgr": ("gnome-system-monitor", "xfce4-taskmanager", "ksysguard"),
                "paint": ("pinta", "kolourpaint", "mtpaint"),
            }
            exe = _first(*options.get(app, ()))
            ok = bool(exe) and _run([exe])
        if ok:
            return t("opening", what=names.get(app, app))
        return t("app_missing", app=names.get(app, app))

    # --- System ---------------------------------------------------------------
    def screenshot(self) -> str:
        folder = folder_path("pictures") or config.DATA_DIR
        folder = folder / "Zukko"
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / _dt.datetime.now().strftime("skrinshot_%Y-%m-%d_%H-%M-%S.png")
        try:
            from PIL import ImageGrab  # optional dependency
            ImageGrab.grab().save(path)
            return t("screenshot", path=path)
        except Exception:
            pass
        if OS == "Darwin" and subprocess.call(["screencapture", "-x", str(path)]) == 0:
            return t("screenshot", path=path)
        for cmd in (["gnome-screenshot", "-f", str(path)], ["scrot", str(path)], ["import", "-window", "root", str(path)]):
            if shutil.which(cmd[0]) and subprocess.call(cmd) == 0:
                return t("screenshot", path=path)
        return t("screenshot_fail")

    def volume(self, action: str) -> str:
        try:
            if OS == "Windows":
                import ctypes
                key = {"up": 0xAF, "down": 0xAE, "mute": 0xAD, "unmute": 0xAD}[action]
                for _ in range(5 if action in ("up", "down") else 1):
                    ctypes.windll.user32.keybd_event(key, 0, 0, 0)
                    ctypes.windll.user32.keybd_event(key, 0, 2, 0)
            elif OS == "Darwin":
                script = {
                    "up": "set volume output volume ((output volume of (get volume settings)) + 10)",
                    "down": "set volume output volume ((output volume of (get volume settings)) - 10)",
                    "mute": "set volume with output muted",
                    "unmute": "set volume without output muted",
                }[action]
                subprocess.call(["osascript", "-e", script])
            elif shutil.which("pactl"):
                arg = {"up": ["set-sink-volume", "@DEFAULT_SINK@", "+10%"],
                       "down": ["set-sink-volume", "@DEFAULT_SINK@", "-10%"],
                       "mute": ["set-sink-mute", "@DEFAULT_SINK@", "1"],
                       "unmute": ["set-sink-mute", "@DEFAULT_SINK@", "0"]}[action]
                subprocess.call(["pactl"] + arg)
            elif shutil.which("amixer"):
                arg = {"up": "10%+", "down": "10%-", "mute": "mute", "unmute": "unmute"}[action]
                subprocess.call(["amixer", "-q", "set", "Master", arg])
            else:
                return t("vol_fail")
        except Exception:
            return t("vol_fail")
        return t("vol_" + action)

    def battery(self) -> str:
        try:
            if OS == "Windows":
                import ctypes

                class SPS(ctypes.Structure):
                    _fields_ = [("ACLineStatus", ctypes.c_byte), ("BatteryFlag", ctypes.c_byte),
                                ("BatteryLifePercent", ctypes.c_byte), ("Reserved1", ctypes.c_byte),
                                ("BatteryLifeTime", ctypes.c_ulong), ("BatteryFullLifeTime", ctypes.c_ulong)]
                s = SPS()
                ctypes.windll.kernel32.GetSystemPowerStatus(ctypes.byref(s))
                if 0 <= s.BatteryLifePercent <= 100:
                    return t("battery", p=s.BatteryLifePercent, plug=t("battery_plug") if s.ACLineStatus == 1 else "")
            elif OS == "Darwin":
                out = subprocess.check_output(["pmset", "-g", "batt"], text=True)
                m = re.search(r"(\d+)%", out)
                if m:
                    return t("battery", p=int(m.group(1)), plug=t("battery_plug") if "charging" in out and "discharging" not in out else "")
            else:
                for bat in sorted(Path("/sys/class/power_supply").glob("BAT*")):
                    p = int((bat / "capacity").read_text().strip())
                    status = (bat / "status").read_text().strip()
                    return t("battery", p=p, plug=t("battery_plug") if status == "Charging" else "")
        except Exception:
            pass
        return t("battery_none")

    def lock(self) -> str:
        if OS == "Windows":
            import ctypes
            ctypes.windll.user32.LockWorkStation()
        elif OS == "Darwin":
            _run(["pmset", "displaysleepnow"])
        else:
            _run(["loginctl", "lock-session"]) or _run(["xdg-screensaver", "lock"])
        return t("locked")

    def pc_sleep(self) -> str:
        if OS == "Windows":
            _run("rundll32.exe powrprof.dll,SetSuspendState 0,1,0", shell=True)
        elif OS == "Darwin":
            _run(["pmset", "sleepnow"])
        else:
            _run(["systemctl", "suspend"])
        return t("pc_sleep")

    def shutdown(self) -> str:
        if OS == "Windows":
            _run("shutdown /s /t 10", shell=True)
        elif OS == "Darwin":
            _run(["osascript", "-e", 'tell app "System Events" to shut down'])
        else:
            _run(["systemctl", "poweroff"])
        return t("shutdown")

    def restart(self) -> str:
        if OS == "Windows":
            _run("shutdown /r /t 10", shell=True)
        elif OS == "Darwin":
            _run(["osascript", "-e", 'tell app "System Events" to restart'])
        else:
            _run(["systemctl", "reboot"])
        return t("restart")

    # --- Fun ------------------------------------------------------------------
    def joke(self) -> str:
        return t("jokes")

    def coin(self) -> str:
        return t("coin")

    def dice(self) -> str:
        return t("dice", n=random.randint(1, 6))

    def calc(self, a, op, b) -> str:
        if op == "/" and b == 0:
            return t("div_zero")
        res = {"+": a + b, "-": a - b, "*": a * b, "/": a / b if b else 0}[op]
        if isinstance(res, float):
            res = int(res) if res.is_integer() else round(res, 2)
        return t("calc", r=res)


def _duration(seconds: int) -> str:
    if seconds % 3600 == 0:
        return t("hours", n=seconds // 3600)
    if seconds % 60 == 0:
        return t("minutes", n=seconds // 60)
    return t("seconds", n=seconds)
