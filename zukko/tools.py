"""Tool registry, permissions and audit log.

Every action Zukko can take on the computer is a Tool with a declared risk
level and permission. The agent (and the AI) can only call tools from this
registry, arguments are validated, risky tools ask for approval, and every run
is written to ~/.zukko/audit.log (without personal content).

Risk levels
  read     looks at things (time, battery, file names)          -> automatic
  open     opens something visible (app, website, folder)        -> automatic
  change   changes something reversible (volume, notes, lock)    -> automatic, logged
  confirm  hard to undo or external (shutdown, restart)          -> always asks "Ha/Yo'q"
Permission switches (Settings → Permissions / Zukko OS panel) can block whole groups.
"""

from __future__ import annotations

import datetime as _dt
import json
import threading
import time
from dataclasses import dataclass, field

from . import config

AUDIT = config.DATA_DIR / "audit.log"
_audit_lock = threading.Lock()
_listeners = []   # UI callbacks: fn(entry_dict)


@dataclass
class Tool:
    name: str
    purpose: str
    args: dict = field(default_factory=dict)   # {"arg": "type: description"}
    risk: str = "read"                          # read | open | change | confirm
    permission: str = "basic"                   # basic | files | screen | system
    timeout: int = 30


# The registry. Intent names double as tool names.
TOOLS = {t.name: t for t in [
    Tool("time", "Tell the current time"),
    Tool("date", "Tell today's date"),
    Tool("battery", "Battery level"),
    Tool("system_status", "CPU, memory, disk and battery usage"),
    Tool("weather", "Weather for a city (needs internet)", {"city": "str|null"}),
    Tool("calc", "Arithmetic", {"a": "number", "op": "+|-|*|/", "b": "number"}),
    Tool("joke", "Tell a joke"),
    Tool("notes_read", "Read saved notes"),
    Tool("recent_files", "List recently changed files in Desktop/Documents/Downloads", permission="files"),
    Tool("list_folder", "List files in a user folder", {"folder": "documents|downloads|pictures|music|videos|desktop|home"}, permission="files"),
    Tool("largest_files", "Find the biggest files in a user folder (read-only)",
         {"folder": "documents|downloads|pictures|music|videos|desktop|home", "count": "int"}, permission="files"),
    Tool("find_file", "Find a file by name and open it", {"query": "str"}, risk="open", permission="files"),
    Tool("read_document", "Read a document the user names (txt, md, pdf, docx) and summarise it", {"query": "str"},
         permission="files"),
    Tool("screen_look", "Take a screenshot and describe it with the AI (only when the user asks)", {"question": "str"},
         permission="screen", timeout=90),
    Tool("open_url", "Open a website", {"url": "str"}, risk="open"),
    Tool("open_app", "Open an app", {"app": "calculator|notepad|browser|files|terminal|settings|taskmgr|paint|telegram"}, risk="open"),
    Tool("open_folder", "Open a folder", {"folder": "documents|downloads|pictures|music|videos|desktop|home"}, risk="open", permission="files"),
    Tool("search", "Search Google in the browser", {"query": "str"}, risk="open"),
    Tool("youtube", "Search YouTube in the browser", {"query": "str"}, risk="open"),
    Tool("timer", "Set a timer", {"seconds": "int"}, risk="change"),
    Tool("note_add", "Save a note", {"text": "str"}, risk="change"),
    Tool("volume", "Change the volume", {"action": "up|down|mute|unmute"}, risk="change", permission="system"),
    Tool("screenshot", "Save a screenshot to Pictures", risk="change", permission="screen"),
    Tool("lock", "Lock the computer", risk="change", permission="system"),
    Tool("web_search", "Search the web and get titles, snippets and links", {"query": "str"}, permission="internet", timeout=20),
    Tool("read_webpage", "Read the text of a web page (from web_search results)", {"url": "str"}, permission="internet", timeout=20),
    Tool("save_text", "Save text (an essay, list, notes, a plan) as a file in Documents/Zukko", {"filename": "str", "content": "str"},
         risk="change", permission="files"),
    Tool("copy_text", "Copy text to the clipboard", {"text": "str"}, risk="change"),
    Tool("open_any_app", "Open any installed app by its name (e.g. Spotify, Word, Photoshop)", {"name": "str"}, risk="open"),
    Tool("remind_at", "Remind the user at a clock time today/tomorrow", {"at": "str: HH:MM", "text": "str"}, risk="change"),
    Tool("calc_expr", "Evaluate a math expression, e.g. (12.5*4)^2/3 or sqrt(81)", {"expression": "str"}),
    Tool("media", "Music: play/pause, next or previous track", {"action": "play|pause|next|prev"}, risk="change"),
    Tool("brightness", "Screen brightness up or down", {"action": "up|down"}, risk="change", permission="system"),
    Tool("set_volume", "Set the volume to an exact percent", {"percent": "int"}, risk="change", permission="system"),
    Tool("show_desktop", "Show the desktop (hide windows)", risk="change"),
    Tool("close_window", "Close the front window", risk="change"),
    Tool("create_folder", "Create a new folder", {"name": "str", "where": "desktop|documents|downloads"}, risk="change", permission="files"),
    Tool("ip_address", "Local and public IP address", permission="internet"),
    Tool("currency", "Exchange rate in UZS from the Central Bank of Uzbekistan, optional conversion",
         {"code": "str: USD|EUR|RUB|...", "amount": "number|null"}, permission="internet"),
    Tool("prayer_times", "Today's prayer times for an Uzbek city", {"city": "str|null"}, permission="internet"),
    Tool("uptime", "How long the computer has been on"),
    Tool("top_apps", "Apps using the most memory"),
    Tool("disk_space", "Free disk space"),
    Tool("random_number", "Random number in a range", {"low": "int", "high": "int"}),
    Tool("password", "Generate a strong password and copy it", {"length": "int"}, risk="change"),
    Tool("translate", "Open Google Translate for a text", {"text": "str", "to": "en|uz|ru"}, risk="open"),
    Tool("wikipedia", "Open Wikipedia search", {"query": "str"}, risk="open"),
    Tool("maps", "Open a place on Google Maps", {"query": "str"}, risk="open"),
    Tool("briefing", "Morning briefing: date, time, weather, battery"),
    Tool("shutdown", "Shut down the computer", risk="confirm", permission="system"),
    Tool("restart", "Restart the computer", risk="confirm", permission="system"),
]}

PERMISSIONS = ("files", "screen", "system", "internet")


def allowed(cfg: dict, tool: Tool) -> bool:
    perms = cfg.get("permissions", {})
    if perms.get("stop_all"):
        return False
    if tool.permission == "basic":
        return True
    return bool(perms.get(tool.permission, True))


def validate(tool: Tool, args: dict) -> dict:
    """Keep only declared arguments, coerce simple types. Model output is untrusted."""
    clean = {}
    for name, spec in tool.args.items():
        if name not in args or args[name] is None:
            continue
        v = args[name]
        kind = spec.split(":")[0].split("|")[0].strip()
        try:
            if kind == "int":
                v = int(float(v))
            elif kind == "number":
                v = float(v) if "." in str(v) else int(v)
            elif kind == "str":
                v = str(v)[:20000 if name in ("content", "text") else 500]
            else:  # enumerations like "up|down|mute"
                options = spec.split(":")[0].split("|")
                v = str(v).lower()
                if v not in options:
                    continue
        except (TypeError, ValueError):
            continue
        clean[name] = v
    return clean


def audit(tool: str, outcome: str, detail: str = "", ms: int = 0) -> None:
    """One line per action. Never logs note text, file contents or keys."""
    entry = {"time": _dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S"), "tool": tool, "outcome": outcome,
             "detail": detail[:80], "ms": ms}
    with _audit_lock:
        try:
            config.DATA_DIR.mkdir(parents=True, exist_ok=True)
            if AUDIT.exists() and AUDIT.stat().st_size > 500_000:
                AUDIT.replace(AUDIT.with_suffix(".old.log"))
            with open(AUDIT, "a", encoding="utf-8") as f:
                f.write(json.dumps(entry, ensure_ascii=False) + "\n")
        except OSError:
            pass
    for fn in list(_listeners):
        try:
            fn(entry)
        except Exception:
            pass


def recent_audit(n: int = 50):
    try:
        lines = AUDIT.read_text(encoding="utf-8").splitlines()[-n:]
        return [json.loads(l) for l in lines if l.strip()]
    except (OSError, ValueError):
        return []


def clear_audit() -> None:
    try:
        AUDIT.unlink()
    except OSError:
        pass


def on_audit(fn) -> None:
    _listeners.append(fn)


class Timer:
    def __init__(self):
        self.t = time.time()

    @property
    def ms(self) -> int:
        return int((time.time() - self.t) * 1000)


def describe_for_ai() -> str:
    lines = []
    for t in TOOLS.values():
        args = ", ".join("%s: %s" % kv for kv in t.args.items())
        lines.append("  %s(%s) — %s [%s]" % (t.name, args, t.purpose, t.risk))
    return "\n".join(lines)
