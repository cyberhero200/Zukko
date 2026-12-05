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
import shutil
import subprocess
import threading
import urllib.parse
import urllib.request
import webbrowser
from pathlib import Path

from . import config
from .text import num_to_words

OS = platform.system()  # "Windows", "Darwin", "Linux"

WEEKDAYS = ["dushanba", "seshanba", "chorshanba", "payshanba", "juma", "shanba", "yakshanba"]
MONTHS = ["yanvar", "fevral", "mart", "aprel", "may", "iyun", "iyul", "avgust",
          "sentabr", "oktabr", "noyabr", "dekabr"]

JOKES = [
    "Afandidan so'rashibdi: Internet nima? Afandi aytibdi: Hamma narsani biladigan, lekin hech narsani eslab qolmaydigan qo'shni.",
    "Afandi kalkulyator sotib olibdi. Nega olding deyishsa: Xotinim bilan bahslashganda kim haq ekanini hisoblab beradi, debdi. Hali ham hisoblayapti.",
    "Mehmon Wi-Fi parolini so'rabdi. Afandi aytibdi: Avval choy iching, keyin parol. O'zbekchilik!",
    "Men oflayn ishlayman. Internet o'chsa ham xafa bo'lmayman. Siz ham shunday bo'ling!",
    "Kompyuterim: Sizga dam kerak, dedi. Men: Sen-chi? dedim. U: Menda yuzta yangilanish kutib turibdi, dedi.",
    "Sichqonchamni yo'qotib qo'ydim. Mushugim esa juda mamnun ko'rinadi.",
    "Dasturchi do'kondan non olib kel deyishsa, nonni topa olmay, xato xabarini qaytaribdi.",
]

_WEATHER = {
    113: "ochiq, quyoshli", 116: "qisman bulutli", 119: "bulutli", 122: "qovoq soldi",
    143: "tumanli", 248: "tumanli", 260: "qalin tuman",
    200: "momaqaldiroq", 386: "momaqaldiroq va yomg'ir", 389: "kuchli momaqaldiroq",
}
for _c in (176, 263, 266, 293, 296, 299, 302, 305, 308, 353, 356, 359, 281, 284, 311, 314):
    _WEATHER[_c] = "yomg'ir"
for _c in (179, 182, 185, 227, 230, 317, 320, 323, 326, 329, 332, 335, 338, 350, 362, 365, 368, 371, 374, 377, 392, 395):
    _WEATHER[_c] = "qor"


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


class Skills:
    def __init__(self, cfg: dict, notify=None):
        self.cfg = cfg
        self.notify = notify or (lambda text: None)

    # --- Time ---------------------------------------------------------------
    def time(self) -> str:
        now = _dt.datetime.now()
        return "Hozir soat %d:%02d." % (now.hour, now.minute)

    def date(self) -> str:
        d = _dt.date.today()
        return "Bugun %d-%s, %s." % (d.day, MONTHS[d.month - 1], WEEKDAYS[d.weekday()])

    def timer(self, seconds) -> str:
        if not seconds:
            return "Necha daqiqaga qo'yay? Masalan: besh daqiqaga taymer qo'y."
        t = threading.Timer(seconds, lambda: self.notify("Diqqat! Taymer vaqti tugadi."))
        t.daemon = True
        t.start()
        return "Taymer qo'yildi: %s." % _duration(seconds)

    # --- Notes --------------------------------------------------------------
    def note_add(self, text: str) -> str:
        if not text:
            return "Nimani yozib qo'yay?"
        config.DATA_DIR.mkdir(parents=True, exist_ok=True)
        stamp = _dt.datetime.now().strftime("%d.%m %H:%M")
        with open(config.NOTES_FILE, "a", encoding="utf-8") as f:
            f.write("[%s] %s\n" % (stamp, text))
        return "Yozib qo'ydim: %s." % text

    def notes_read(self) -> str:
        if not config.NOTES_FILE.exists():
            return "Hozircha eslatmalar yo'q."
        lines = [l.split("] ", 1)[-1].strip() for l in config.NOTES_FILE.read_text(encoding="utf-8").splitlines() if l.strip()]
        if not lines:
            return "Hozircha eslatmalar yo'q."
        last = lines[-5:]
        return "Eslatmalaringiz: " + "; ".join(last) + "."

    def notes_clear(self) -> str:
        if config.NOTES_FILE.exists():
            config.NOTES_FILE.unlink()
        return "Barcha eslatmalar o'chirildi. Toza varaq!"

    # --- Web ------------------------------------------------------------------
    def open_url(self, url: str) -> str:
        webbrowser.open(url)
        host = urllib.parse.urlparse(url).netloc.replace("www.", "")
        return "%s ochilmoqda." % host

    def search(self, query: str) -> str:
        if not query:
            return "Nimani qidiray?"
        webbrowser.open("https://www.google.com/search?q=" + urllib.parse.quote(query))
        return "Qidiryapman: %s." % query

    def youtube(self, query: str) -> str:
        if not query:
            return self.open_url("https://www.youtube.com")
        webbrowser.open("https://www.youtube.com/results?search_query=" + urllib.parse.quote(query))
        return "YouTube'da qidiryapman: %s." % query

    def weather(self, city=None) -> str:
        city = city or self.cfg.get("city", "Tashkent")
        try:
            url = "https://wttr.in/%s?format=j1" % urllib.parse.quote(city)
            req = urllib.request.Request(url, headers={"User-Agent": "zukko"})
            with urllib.request.urlopen(req, timeout=7) as r:
                data = json.loads(r.read().decode("utf-8"))
            cur = data["current_condition"][0]
            desc = _WEATHER.get(int(cur.get("weatherCode", 0)), "")
            temp = int(cur["temp_C"])
            feels = int(cur["FeelsLikeC"])
            msg = "%s: %d daraja" % (city, temp)
            if desc:
                msg += ", " + desc
            if feels != temp:
                msg += ". His qilinishi %d daraja" % feels
            if temp <= 0:
                msg += ". Issiq kiyining, sovuq!"
            elif temp >= 35:
                msg += ". Ko'proq suv iching!"
            return msg + "."
        except Exception:
            return "Ob-havoni bilish uchun internet kerak. Hozir ulanib bo'lmadi."

    # --- Apps -----------------------------------------------------------------
    def open_app(self, app: str) -> str:
        if app == "browser":
            return self.open_url("https://www.google.com")
        if app == "telegram":
            if OS == "Windows":
                try:
                    os.startfile("tg://")  # type: ignore[attr-defined]
                    return "Telegram ochilmoqda."
                except OSError:
                    pass
            elif OS == "Darwin" and _run(["open", "-a", "Telegram"]):
                return "Telegram ochilmoqda."
            elif _first("telegram-desktop", "Telegram") and _run([_first("telegram-desktop", "Telegram")]):
                return "Telegram ochilmoqda."
            return self.open_url("https://web.telegram.org")

        ok = False
        if OS == "Windows":
            cmd = {
                "calculator": "calc", "notepad": "notepad", "files": "explorer",
                "terminal": "start cmd", "settings": "start ms-settings:",
                "taskmgr": "taskmgr", "paint": "mspaint",
            }.get(app)
            ok = bool(cmd) and _run(cmd, shell=True)
        elif OS == "Darwin":
            name = {
                "calculator": "Calculator", "notepad": "TextEdit", "files": "Finder",
                "terminal": "Terminal", "settings": "System Settings",
                "taskmgr": "Activity Monitor", "paint": "Preview",
            }.get(app)
            ok = bool(name) and subprocess.call(["open", "-a", name]) == 0
            if not ok and app == "settings":
                ok = subprocess.call(["open", "-a", "System Preferences"]) == 0
        else:
            options = {
                "calculator": ("gnome-calculator", "kcalc", "galculator", "mate-calc", "xcalc"),
                "notepad": ("gedit", "gnome-text-editor", "mousepad", "xed", "kate", "pluma", "leafpad"),
                "terminal": ("x-terminal-emulator", "gnome-terminal", "xfce4-terminal", "konsole", "xterm"),
                "settings": ("gnome-control-center", "xfce4-settings-manager", "systemsettings"),
                "taskmgr": ("gnome-system-monitor", "xfce4-taskmanager", "ksysguard"),
                "paint": ("pinta", "kolourpaint", "mtpaint"),
            }
            if app == "files":
                ok = _run(["xdg-open", str(Path.home())])
            else:
                exe = _first(*options.get(app, ()))
                ok = bool(exe) and _run([exe])
        names = {
            "calculator": "Kalkulyator", "notepad": "Bloknot", "files": "Fayllar",
            "terminal": "Terminal", "settings": "Sozlamalar", "taskmgr": "Vazifalar dispetcheri",
            "paint": "Rasm chizish dasturi",
        }
        if ok:
            return "%s ochilmoqda." % names.get(app, app)
        return "Kechirasiz, %s dasturini topa olmadim." % names.get(app, app)

    # --- System ---------------------------------------------------------------
    def screenshot(self) -> str:
        folder = Path.home() / "Pictures"
        folder = (folder if folder.exists() else config.DATA_DIR) / "Zukko"
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / _dt.datetime.now().strftime("skrinshot_%Y-%m-%d_%H-%M-%S.png")
        try:
            from PIL import ImageGrab  # optional dependency
            ImageGrab.grab().save(path)
            return "Skrinshot saqlandi: %s" % path
        except Exception:
            pass
        if OS == "Darwin" and subprocess.call(["screencapture", "-x", str(path)]) == 0:
            return "Skrinshot saqlandi: %s" % path
        for cmd in (["gnome-screenshot", "-f", str(path)], ["scrot", str(path)], ["import", "-window", "root", str(path)]):
            if shutil.which(cmd[0]) and subprocess.call(cmd) == 0:
                return "Skrinshot saqlandi: %s" % path
        return "Skrinshot olib bo'lmadi. Pillow kutubxonasini o'rnating."

    def volume(self, action: str) -> str:
        text = {"up": "Ovoz balandlatildi.", "down": "Ovoz pasaytirildi.",
                "mute": "Ovoz o'chirildi.", "unmute": "Ovoz yoqildi."}[action]
        try:
            if OS == "Windows":
                import ctypes
                key = {"up": 0xAF, "down": 0xAE, "mute": 0xAD, "unmute": 0xAD}[action]
                times = 5 if action in ("up", "down") else 1
                for _ in range(times):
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
                return "Ovozni boshqarib bo'lmadi."
        except Exception:
            return "Ovozni boshqarib bo'lmadi."
        return text

    def lock(self) -> str:
        if OS == "Windows":
            import ctypes
            ctypes.windll.user32.LockWorkStation()
        elif OS == "Darwin":
            _run(["pmset", "displaysleepnow"])
        else:
            _run(["loginctl", "lock-session"]) or _run(["xdg-screensaver", "lock"])
        return "Kompyuter qulflandi."

    def pc_sleep(self) -> str:
        if OS == "Windows":
            _run("rundll32.exe powrprof.dll,SetSuspendState 0,1,0", shell=True)
        elif OS == "Darwin":
            _run(["pmset", "sleepnow"])
        else:
            _run(["systemctl", "suspend"])
        return "Kompyuter uyqu rejimiga o'tmoqda. Xayrli tun!"

    def shutdown(self) -> str:
        if OS == "Windows":
            _run("shutdown /s /t 10", shell=True)
        elif OS == "Darwin":
            _run(["osascript", "-e", 'tell app "System Events" to shut down'])
        else:
            _run(["systemctl", "poweroff"])
        return "Kompyuter 10 soniyada o'chadi. Xayr!"

    def restart(self) -> str:
        if OS == "Windows":
            _run("shutdown /r /t 10", shell=True)
        elif OS == "Darwin":
            _run(["osascript", "-e", 'tell app "System Events" to restart'])
        else:
            _run(["systemctl", "reboot"])
        return "Kompyuter qayta yuklanmoqda."

    # --- Fun ------------------------------------------------------------------
    def joke(self) -> str:
        return random.choice(JOKES)

    def coin(self) -> str:
        return random.choice(["Gerb tushdi!", "Raqam tushdi!"])

    def dice(self) -> str:
        return "Zar tashladim: %d." % random.randint(1, 6)

    def calc(self, a, op, b) -> str:
        if op == "/" and b == 0:
            return "Nolga bo'lib bo'lmaydi. Hatto men ham qila olmayman!"
        res = {"+": a + b, "-": a - b, "*": a * b, "/": a / b if b else 0}[op]
        if isinstance(res, float):
            res = int(res) if res.is_integer() else round(res, 2)
        return "Javob: %s." % res


def _duration(seconds: int) -> str:
    if seconds % 3600 == 0:
        return "%d soat" % (seconds // 3600)
    if seconds % 60 == 0:
        return "%d daqiqa" % (seconds // 60)
    return "%d soniya" % seconds
