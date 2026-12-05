"""One type system for the whole app, using each platform's own UI font.

  macOS    SF Pro (the system font) + SF Mono / Menlo
  Windows  Segoe UI (Windows 7+) + Consolas
  Linux    Inter / Noto Sans / Ubuntu / DejaVu Sans + DejaVu Sans Mono

A modular scale (ratio ~1.2) keeps sizes consistent:
  caption · small · body · lead · title · display · hero
Call init(root) once after the Tk root exists; F() works anywhere after that.
"""

from __future__ import annotations

import platform
import tkinter.font as tkfont

OS = platform.system()
_state = {"ui": None, "display": None, "mono": None}

# Base body size in points per platform (Tk points look larger on Windows/Linux).
_BASE = {"Darwin": 13, "Windows": 10, "Linux": 10}
_STEPS = {"caption": -3, "small": -2, "body": 0, "lead": 2, "title": 5, "display": 9, "hero": 14}


def init(root) -> None:
    fams = set(tkfont.families(root))

    def first(*names, fallback=None):
        for n in names:
            if n in fams:
                return n
        return fallback

    system = tkfont.nametofont("TkDefaultFont", root=root).actual("family")
    if OS == "Darwin":
        ui = first("SF Pro Text", ".AppleSystemUIFont", "Helvetica Neue", fallback=system)
        display = first("SF Pro Display", "SF Pro", ".AppleSystemUIFont", fallback=ui)
        mono = first("SF Mono", "Menlo", "Monaco", fallback="Courier")
    elif OS == "Windows":
        ui = first("Segoe UI Variable Text", "Segoe UI", "Tahoma", fallback=system)
        display = first("Segoe UI Variable Display", "Segoe UI Semibold", "Segoe UI", fallback=ui)
        mono = first("Cascadia Mono", "Consolas", "Lucida Console", fallback="Courier New")
    else:
        ui = first("Inter", "Noto Sans", "Ubuntu", "Cantarell", "DejaVu Sans", fallback=system)
        display = first("Inter Display", "Inter", "Noto Sans", "Ubuntu", fallback=ui)
        mono = first("JetBrains Mono", "DejaVu Sans Mono", "Noto Sans Mono", "Liberation Mono", fallback="Courier")
    _state.update(ui=ui, display=display, mono=mono)
    # Make plain Tk widgets (menus, entries, dialogs) use the same family.
    for name in ("TkDefaultFont", "TkTextFont", "TkMenuFont"):
        try:
            tkfont.nametofont(name, root=root).configure(family=ui, size=size("body"))
        except Exception:
            pass


def size(role: str) -> int:
    return _BASE.get(OS, 10) + _STEPS.get(role, 0)


def F(role: str = "body", weight: str = None):
    """Font tuple for a role: F("title", "bold")."""
    fam = _state["display"] if role in ("title", "display", "hero") else _state["ui"]
    fam = fam or ("Helvetica" if OS == "Darwin" else "Segoe UI" if OS == "Windows" else "DejaVu Sans")
    return (fam, size(role), weight) if weight else (fam, size(role))


def M(role: str = "small", weight: str = None):
    """Monospace font tuple (HUD, logs)."""
    fam = _state["mono"] or "Courier"
    return (fam, size(role), weight) if weight else (fam, size(role))
