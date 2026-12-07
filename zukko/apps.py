"""Find and open ANY installed app from how people actually say it.

"Spotifyni och", "vatsapni och", "telegramni och", "shu fotoshopni ishga tushir",
"otkroy zoom" → the real app on this computer, matched fuzzily against the installed list.
"""

from __future__ import annotations

import difflib
import os
import platform
import re
import subprocess
import time

OS = platform.system()

# How Uzbek/Russian speakers say (and Vosk spells) app names → the real name
SPOKEN = {
    "vatsap": "whatsapp", "vatsapp": "whatsapp", "watsap": "whatsapp", "uatsap": "whatsapp",
    "spotifay": "spotify", "spotifi": "spotify", "spotfay": "spotify",
    "xrom": "google chrome", "xrome": "google chrome", "krom": "google chrome", "chrome": "google chrome",
    "gugl xrom": "google chrome", "zum": "zoom", "zoom": "zoom.us" if OS == "Darwin" else "zoom",
    "skayp": "skype", "fotoshop": "photoshop", "vord": "word", "word": "microsoft word",
    "eksel": "excel", "excel": "microsoft excel", "pauerpoint": "powerpoint", "pover point": "powerpoint",
    "powerpoint": "microsoft powerpoint", "outluk": "outlook", "tims": "teams", "teams": "microsoft teams",
    "vs kod": "visual studio code", "vskod": "visual studio code", "vs code": "visual studio code",
    "kod": "visual studio code", "kursor": "cursor", "notion": "notion", "noushn": "notion",
    "fayl menejer": "finder" if OS == "Darwin" else "explorer", "provodnik": "explorer",
    "kalkulyator": "calculator", "kalendar": "calendar", "kamera": "photo booth" if OS == "Darwin" else "camera",
    "musiqa": "music", "rasmlar": "photos", "xabarlar": "messages", "pochta": "mail", "eslatmalar": "notes",
    "sozlamalar": "system settings" if OS == "Darwin" else "settings", "terminal": "terminal",
    "safari": "safari", "steam": "steam", "discord": "discord", "diskord": "discord",
    "obs": "obs", "vlc": "vlc", "figma": "figma", "kapkat": "capcut", "capcut": "capcut",
    "telegram": "telegram", "tg": "telegram", "instagram": "instagram", "insta": "instagram",
    "anydesk": "anydesk", "eni desk": "anydesk", "claude": "claude", "klod": "claude", "chatgpt": "chatgpt",
}

FILLER = r"\b(shu|bu|ushbu|mana|anavi|iltimos|menga|dastur\w*|ilova\w*|programm\w*|prilo[jz]h?eni\w*|app\w*|" \
         r"ni|ham|bir|qani|kani|zapusti|otkroy|otkroi|open|launch|start|run|the)\b"


def _phonetic(s: str) -> str:
    s = s.lower()
    for a, b in (("ph", "f"), ("w", "v"), ("c", "k"), ("q", "k"), ("x", "ks"), ("y", "i"), ("ee", "i"),
                 ("oo", "u"), ("ou", "u"), (".app", ""), (".exe", ""), (".lnk", ""), ("-", " "), ("_", " ")):
        s = s.replace(a, b)
    s = re.sub(r"(.)\1+", r"\1", s)          # double letters
    return re.sub(r"[^a-z0-9 ]", "", s).strip()


_cache = {"at": 0.0, "apps": {}}


def installed() -> dict:
    """{display name lower: launch target}, cached for 60 s."""
    if time.time() - _cache["at"] < 60 and _cache["apps"]:
        return _cache["apps"]
    apps = {}
    try:
        if OS == "Darwin":
            roots = ["/Applications", "/Applications/Utilities", "/System/Applications",
                     "/System/Applications/Utilities", os.path.expanduser("~/Applications")]
            for root in roots:
                try:
                    for f in os.listdir(root):
                        if f.endswith(".app"):
                            apps[f[:-4].lower()] = os.path.join(root, f)
                except OSError:
                    pass
        elif OS == "Windows":
            for root in (os.path.join(os.environ.get("ProgramData", ""), r"Microsoft\Windows\Start Menu\Programs"),
                         os.path.join(os.environ.get("APPDATA", ""), r"Microsoft\Windows\Start Menu\Programs")):
                for d, _sub, files in os.walk(root):
                    for f in files:
                        if f.lower().endswith(".lnk") and "uninstall" not in f.lower():
                            apps.setdefault(f[:-4].lower(), os.path.join(d, f))
        else:
            for root in ("/usr/share/applications", os.path.expanduser("~/.local/share/applications"),
                         "/var/lib/flatpak/exports/share/applications"):
                try:
                    for f in os.listdir(root):
                        if f.endswith(".desktop"):
                            name = f[:-8]
                            try:
                                with open(os.path.join(root, f), encoding="utf-8", errors="ignore") as fh:
                                    m = re.search(r"^Name=(.+)$", fh.read(), re.M)
                                    if m:
                                        name = m.group(1)
                            except OSError:
                                pass
                            apps.setdefault(name.lower(), os.path.join(root, f))
                except OSError:
                    pass
    except Exception:
        pass
    _cache.update(at=time.time(), apps=apps)
    return apps


def clean_name(spoken: str) -> str:
    from .text import strip_suffix
    s = re.sub(FILLER, " ", (spoken or "").lower().replace("'", "").replace("ʻ", ""))
    words = [strip_suffix(w) for w in s.split()]
    return " ".join(w for w in words if w)


def resolve(spoken: str, apps: dict = None):
    """Best installed app for a spoken name, or None. Returns (display name, target)."""
    name = clean_name(spoken)
    if not name or len(name) < 2:
        return None
    apps = installed() if apps is None else apps
    if not apps:
        return None
    wanted = [name, SPOKEN.get(name, "")]
    for w in list(wanted):
        if w and w in apps:
            return w, apps[w]
    # contains / prefix ("chrome" → "google chrome", "word" → "microsoft word")
    for w in filter(None, wanted):
        hits = [a for a in apps if re.search(r"\b%s\b" % re.escape(w), a)]
        if hits:
            best = min(hits, key=len)
            return best, apps[best]
    # fuzzy, also on a phonetic key ("spotifay" ≈ "spotify", "vatsap" ≈ "whatsapp")
    keys = {_phonetic(a): a for a in apps}
    for w in filter(None, wanted):
        m = difflib.get_close_matches(w, list(apps), n=1, cutoff=0.78)
        if m:
            return m[0], apps[m[0]]
        m = difflib.get_close_matches(_phonetic(w), list(keys), n=1, cutoff=0.75)
        if m:
            return keys[m[0]], apps[keys[m[0]]]
    return None


def launch(target: str) -> bool:
    try:
        if OS == "Darwin":
            return subprocess.call(["open", target], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) == 0
        if OS == "Windows":
            os.startfile(target)  # type: ignore[attr-defined]
            return True
        if target.endswith(".desktop"):
            for cmd in (["gtk-launch", os.path.basename(target)[:-8]], ["xdg-open", target]):
                try:
                    subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                    return True
                except OSError:
                    continue
        subprocess.Popen([target], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return True
    except Exception:
        return False


def open_target(text: str):
    """'<name> och' / 'open <name>' → the spoken name, else None (pure text, no disk access)."""
    from .text import normalize
    t = normalize(text)
    m = re.match(r"^(?:iltimos |menga |shu )*(.+?)\s*(?:ni|ni ham)?\s+(och|ochib ber|ochgin|ochib qoy|ochvor|ishga tushir\w*|"
                 r"otkroy|zapusti)\w*$", t)
    if m:
        return m.group(1)
    m = re.match(r"^(?:otkroy|zapusti|open|launch|start|run)\s+(.+)$", t)
    return m.group(1) if m else None


def quit_app(spoken: str) -> str:
    """Close an app the polite way (it can still ask to save your work)."""
    from .i18n import t
    hit = resolve(spoken)
    name = hit[0] if hit else clean_name(spoken)
    if not name:
        return t("app_failed", name=spoken)
    try:
        if OS == "Darwin":
            app = os.path.basename(hit[1])[:-4] if hit and hit[1].endswith(".app") else name
            ok = subprocess.call(["osascript", "-e", 'tell application "%s" to quit' % app.replace('"', "")],
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=8) == 0
        elif OS == "Windows":
            import psutil
            want = name.lower().split()[0]
            exes = {p.info["name"] for p in psutil.process_iter(["name"]) if p.info["name"] and want in p.info["name"].lower()}
            ok = bool(exes) and all(subprocess.call(["taskkill", "/IM", e], creationflags=0x08000000,
                                                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) == 0 for e in exes)
        else:
            ok = subprocess.call(["pkill", "-f", name.split()[0]]) == 0
    except Exception:
        ok = False
    return t("app_closed", name=name.title()) if ok else t("app_not_running", name=name.title())


def close_target(text: str):
    """'<name>ni yop' / 'quit <name>' / 'zakroy <name>' → spoken name or None."""
    from .text import normalize
    tt = normalize(text)
    m = re.match(r"^(?:shu )?(.+?)\s*(?:ni)?\s+(yop|yopib qoy|yopib ber|yopgin|ochir|zakroy)$", tt)
    if m and not re.search(r"\b(kompyuter|komp|noutbuk|ovoz|oyna|window|tab|ekran|kamera|korish)\w*", m.group(1)):
        return m.group(1)
    m = re.match(r"^(?:quit|close|zakroy)\s+(.+)$", tt)
    if m and not re.search(r"\b(this|the)?\s*(window|tab)\b", m.group(1)):
        return m.group(1)
    return None
