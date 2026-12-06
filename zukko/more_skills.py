"""More everyday commands: media keys, brightness, exact volume, desktop, folders, network,
currency (Central Bank of Uzbekistan), prayer times, uptime, top apps, password, briefing.

Mixed into Skills. Only the standard library (+ pynput/psutil already shipped)."""

from __future__ import annotations

import datetime as _dt
import json
import os
import platform
import random
import re
import shutil
import socket
import string
import subprocess
import urllib.parse
import webbrowser

from .i18n import lang, t
from .net import urlopen

OS = platform.system()

CURRENCIES = {"usd": "USD", "dollar": "USD", "eur": "EUR", "yevro": "EUR", "evro": "EUR", "euro": "EUR",
              "rub": "RUB", "rubl": "RUB", "ruble": "RUB", "gbp": "GBP", "funt": "GBP", "pound": "GBP",
              "kzt": "KZT", "tenge": "KZT", "try": "TRY", "lira": "TRY", "cny": "CNY", "yuan": "CNY",
              "yuan'": "CNY", "jpy": "JPY", "iena": "JPY", "yen": "JPY", "krw": "KRW", "von": "KRW",
              "won": "KRW", "aed": "AED", "dirham": "AED"}

# islomapi.uz region names (Muslim Board of Uzbekistan times)
PRAYER_REGIONS = {"Tashkent": "Toshkent", "Samarkand": "Samarqand", "Bukhara": "Buxoro", "Khiva": "Xiva",
                  "Urgench": "Urganch", "Nukus": "Nukus", "Namangan": "Namangan", "Andijan": "Andijon",
                  "Fergana": "Farg'ona", "Kokand": "Qo'qon", "Karshi": "Qarshi", "Termez": "Termiz",
                  "Jizzakh": "Jizzax", "Gulistan": "Guliston", "Navoiy": "Navoiy", "Margilan": "Marg'ilon",
                  "Chirchiq": "Toshkent", "Angren": "Angren", "Shahrisabz": "Shahrisabz", "Almalyk": "Olmaliq",
                  "Nurafshon": "Toshkent"}


def _keys(*names) -> bool:
    """Press a key combo with pynput (media keys, Cmd/Win shortcuts)."""
    try:
        from pynput.keyboard import Controller, Key
    except Exception:
        return False
    kb = Controller()
    keys = [getattr(Key, n) if hasattr(Key, n) else n for n in names]
    try:
        for k in keys:
            kb.press(k)
        for k in reversed(keys):
            kb.release(k)
        return True
    except Exception:
        return False


def _osa(script: str) -> bool:
    try:
        return subprocess.call(["osascript", "-e", script], stdout=subprocess.DEVNULL,
                               stderr=subprocess.DEVNULL, timeout=5) == 0
    except Exception:
        return False


def _fmt_num(x: float) -> str:
    s = ("%.2f" % x).rstrip("0").rstrip(".")
    whole, _, frac = s.partition(".")
    whole = "{:,}".format(int(whole)).replace(",", " ")
    return whole + ("," + frac if frac else "")


class MoreSkills:
    # --- media ---------------------------------------------------------------------------
    def media(self, action: str) -> str:
        key = {"play": "media_play_pause", "pause": "media_play_pause", "next": "media_next",
               "prev": "media_previous"}.get(action)
        if not key:
            return t("unknown")
        ok = _keys(key)
        if not ok and OS == "Darwin":
            cmd = {"play": "playpause", "pause": "pause", "next": "next track", "prev": "previous track"}[action]
            ok = _osa('if application "Spotify" is running then tell application "Spotify" to %s' % cmd) or \
                _osa('tell application "Music" to %s' % cmd)
        elif not ok and shutil.which("playerctl"):
            ok = subprocess.call(["playerctl", {"play": "play-pause", "pause": "pause", "next": "next",
                                                "prev": "previous"}[action]]) == 0
        return t("media_" + action) if ok else t("media_fail")

    # --- screen brightness -----------------------------------------------------------------
    def brightness(self, action: str) -> str:
        up = action == "up"
        ok = False
        try:
            if OS == "Darwin":
                ok = all(_osa('tell application "System Events" to key code %d' % (144 if up else 145)) for _ in range(3))
            elif OS == "Windows":
                ps = ("$m=Get-WmiObject -Namespace root/WMI -Class WmiMonitorBrightnessMethods;"
                      "$c=(Get-WmiObject -Namespace root/WMI -Class WmiMonitorBrightness).CurrentBrightness;"
                      "$m.WmiSetBrightness(1,[Math]::Max(5,[Math]::Min(100,$c%s20)))" % ("+" if up else "-"))
                ok = subprocess.call(["powershell", "-NoProfile", "-Command", ps], creationflags=0x08000000,
                                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=8) == 0
            elif shutil.which("brightnessctl"):
                ok = subprocess.call(["brightnessctl", "set", "15%+" if up else "15%-"],
                                     stdout=subprocess.DEVNULL) == 0
        except Exception:
            ok = False
        return t("bright_up" if up else "bright_down") if ok else t("bright_fail")

    def set_volume(self, percent) -> str:
        try:
            p = max(0, min(100, int(percent)))
        except (TypeError, ValueError):
            return t("vol_fail")
        try:
            if OS == "Darwin":
                ok = _osa("set volume output volume %d" % p)
            elif OS == "Windows":
                import ctypes
                user32 = ctypes.windll.user32
                for _ in range(50):
                    user32.keybd_event(0xAE, 0, 0, 0)
                    user32.keybd_event(0xAE, 0, 2, 0)
                for _ in range(p // 2):
                    user32.keybd_event(0xAF, 0, 0, 0)
                    user32.keybd_event(0xAF, 0, 2, 0)
                ok = True
            elif shutil.which("pactl"):
                ok = subprocess.call(["pactl", "set-sink-volume", "@DEFAULT_SINK@", "%d%%" % p]) == 0
            else:
                ok = shutil.which("amixer") and subprocess.call(["amixer", "-q", "set", "Master", "%d%%" % p]) == 0
        except Exception:
            ok = False
        return t("vol_set", p=p) if ok else t("vol_fail")

    # --- windows -------------------------------------------------------------------------
    def show_desktop(self) -> str:
        ok = False
        if OS == "Darwin":
            mc = "/System/Applications/Mission Control.app/Contents/MacOS/Mission Control"
            try:
                subprocess.Popen([mc, "1"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                ok = True
            except OSError:
                ok = False
        elif OS == "Windows":
            ok = _keys("cmd", "d")
        else:
            ok = _keys("ctrl", "alt", "d")
        return t("desktop_shown") if ok else t("keys_fail")

    def close_window(self) -> str:
        ok = _keys("cmd", "w") if OS == "Darwin" else _keys("alt", "f4") if OS == "Windows" else _keys("ctrl", "w")
        return t("window_closed") if ok else t("keys_fail")

    # --- files ---------------------------------------------------------------------------
    def create_folder(self, name: str, where: str = "desktop") -> str:
        from .skills import folder_path
        clean = re.sub(r"[^\w\- .]", "", os.path.basename(name or "")).strip(" .")[:60]
        if not clean:
            return t("folder_name_missing")
        base = folder_path(where or "desktop") or folder_path("desktop")
        target = os.path.join(str(base), clean)
        n = 2
        while os.path.exists(target):
            target = os.path.join(str(base), "%s (%d)" % (clean, n))
            n += 1
        os.makedirs(target)
        self.last_files = [target]
        return t("folder_created", name=os.path.basename(target), where=t("fw_" + (where or "desktop")))

    # --- network -------------------------------------------------------------------------
    def ip_address(self) -> str:
        local = "?"
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect(("8.8.8.8", 80))
            local = s.getsockname()[0]
            s.close()
        except OSError:
            pass
        public = None
        try:
            with urlopen("https://api.ipify.org", timeout=5) as r:
                public = r.read().decode().strip()
        except Exception:
            pass
        return t("ip", local=local) + ((" " + t("ip_public", ip=public)) if public else "")

    # --- money: Central Bank of Uzbekistan rates -------------------------------------------
    def _rates(self):
        with urlopen("https://cbu.uz/uz/arkhiv-kursov-valyut/json/", timeout=8) as r:
            data = json.loads(r.read().decode("utf-8"))
        return {d["Ccy"]: (float(d["Rate"]) / float(d.get("Nominal") or 1), d.get("Date", "")) for d in data}

    def currency(self, code: str = "USD", amount=None) -> str:
        code = CURRENCIES.get((code or "usd").lower(), (code or "USD").upper())
        try:
            rates = self._rates()
        except Exception:
            return t("rate_fail")
        if code not in rates:
            return t("rate_unknown", c=code)
        rate, date = rates[code]
        if amount:
            try:
                amt = float(amount)
            except (TypeError, ValueError):
                amt = 1
            return t("rate_convert", a=_fmt_num(amt), c=code, s=_fmt_num(amt * rate), date=date)
        return t("rate", c=code, s=_fmt_num(rate), date=date)

    # --- prayer times (islomapi.uz, Muslim Board of Uzbekistan) -----------------------------
    def prayer_times(self, city=None) -> str:
        city = city or self.cfg.get("city", "Tashkent")
        region = PRAYER_REGIONS.get(city, city)
        try:
            url = "https://islomapi.uz/api/present/day?region=" + urllib.parse.quote(region)
            with urlopen(url, timeout=8) as r:
                d = json.loads(r.read().decode("utf-8"))
            tt = d["times"]
            return t("prayer", city=region, fajr=tt["tong_saharlik"], sun=tt["quyosh"], dhuhr=tt["peshin"],
                     asr=tt["asr"], maghrib=tt["shom_iftor"], isha=tt["hufton"])
        except Exception:
            return t("prayer_fail")

    # --- computer --------------------------------------------------------------------------
    def uptime(self) -> str:
        try:
            import psutil
            secs = int(_dt.datetime.now().timestamp() - psutil.boot_time())
        except Exception:
            return t("error", e="psutil")
        h, m = secs // 3600, (secs % 3600) // 60
        return t("uptime", d=h // 24, h=h % 24, m=m) if h >= 24 else t("uptime_h", h=h, m=m)

    def top_apps(self) -> str:
        try:
            import psutil
            procs = {}
            for p in psutil.process_iter(["name", "memory_info"]):
                try:
                    name = (p.info["name"] or "?").replace(".exe", "")
                    procs[name] = procs.get(name, 0) + p.info["memory_info"].rss
                except Exception:
                    continue
            top = sorted(procs.items(), key=lambda kv: -kv[1])[:3]
            items = ", ".join("%s (%d MB)" % (n, b // 1048576) for n, b in top)
            return t("top_apps", items=items)
        except Exception:
            return t("error", e="psutil")

    def disk_space(self) -> str:
        try:
            u = shutil.disk_usage(os.path.expanduser("~"))
            return t("disk", free=u.free // 1024 ** 3, total=u.total // 1024 ** 3)
        except OSError:
            return t("error", e="disk")

    # --- small utilities ---------------------------------------------------------------------
    def random_number(self, low=1, high=100) -> str:
        try:
            lo, hi = sorted((int(low), int(high)))
        except (TypeError, ValueError):
            lo, hi = 1, 100
        return t("random", n=random.randint(lo, hi), lo=lo, hi=hi)

    def password(self, length=16) -> str:
        try:
            n = max(8, min(64, int(length)))
        except (TypeError, ValueError):
            n = 16
        rnd = random.SystemRandom()
        alphabet = string.ascii_letters + string.digits + "!@#$%&*-_"
        while True:
            pw = "".join(rnd.choice(alphabet) for _ in range(n))
            if any(c.isdigit() for c in pw) and any(c.isupper() for c in pw) and any(not c.isalnum() for c in pw):
                break
        copied = self.copy_text(pw) == t("copied")
        return t("password", pw=pw) + (" " + t("password_copied") if copied else "")

    def translate(self, text: str, to: str = "") -> str:
        to = to or ("en" if lang() == "uz" else "uz")
        webbrowser.open("https://translate.google.com/?sl=auto&tl=%s&text=%s&op=translate"
                        % (to, urllib.parse.quote(text or "")))
        return t("translating")

    def wikipedia(self, query: str) -> str:
        site = "uz" if lang() == "uz" else "en"
        webbrowser.open("https://%s.wikipedia.org/w/index.php?search=%s" % (site, urllib.parse.quote(query or "")))
        return t("searching", q=query)

    def maps(self, query: str) -> str:
        webbrowser.open("https://www.google.com/maps/search/" + urllib.parse.quote(query or ""))
        return t("maps", q=query)

    def briefing(self) -> str:
        """Good-morning summary: greeting, date, weather, battery, notes count."""
        now = _dt.datetime.now()
        part = "morning" if now.hour < 12 else "day" if now.hour < 18 else "evening"
        user = getattr(self, "memory_name", "") or ""
        parts = [t("brief_" + part, user=(" " + user) if user else ""), self.date(), self.time()]
        w = self.weather()
        if w != t("weather_offline"):
            parts.append(w)
        try:
            b = self.battery()
            if b and b != t("battery_none"):
                parts.append(b)
        except Exception:
            pass
        return " ".join(parts)
