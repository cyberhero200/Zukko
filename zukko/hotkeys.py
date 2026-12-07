"""Global keyboard shortcuts that work in any app (via pynput).

Format is pynput's: "<ctrl>+<alt>+z", "<cmd>+<shift>+space", "<f8>".
macOS asks once for "Input Monitoring" (or Accessibility) permission.
If pynput is missing or not allowed, the shortcuts still work inside Zukko's
own windows.
"""

from __future__ import annotations

import platform

OS = platform.system()

_NAMES = {
    "ctrl": "Ctrl", "alt": "Alt" if OS != "Darwin" else "⌥", "shift": "Shift" if OS != "Darwin" else "⇧",
    "cmd": "Cmd" if OS == "Darwin" else "Win", "space": "Space", "enter": "Enter", "tab": "Tab",
}


def pretty_hotkey(spec: str) -> str:
    """"<ctrl>+<alt>+z" -> "Ctrl+Alt+Z" (or "Ctrl+⌥+Z" on Mac)."""
    out = []
    for part in (spec or "").split("+"):
        p = part.strip().strip("<>")
        if not p:
            continue
        out.append(_NAMES.get(p, p.upper() if len(p) == 1 else p.title()))
    return "+".join(out)


# Tk keysym -> pynput key name, for the shortcut recorder in Settings.
_TK_TO_PYNPUT = {
    "Control_L": "ctrl", "Control_R": "ctrl", "Alt_L": "alt", "Alt_R": "alt", "Option_L": "alt", "Option_R": "alt",
    "Shift_L": "shift", "Shift_R": "shift", "Meta_L": "cmd", "Meta_R": "cmd", "Super_L": "cmd", "Super_R": "cmd",
    "Command_L": "cmd", "Command_R": "cmd", "Win_L": "cmd", "Win_R": "cmd",
}
MODIFIERS = ("ctrl", "alt", "shift", "cmd")


def from_tk_event(event, held: set):
    """Build a pynput spec from a Tk KeyPress plus the modifiers being held. None while only modifiers."""
    sym = event.keysym
    if sym in _TK_TO_PYNPUT:
        held.add(_TK_TO_PYNPUT[sym])
        return None
    key = sym.lower()
    if key == "space" or (len(key) == 1 and key.isalnum()) or (key.startswith("f") and key[1:].isdigit()):
        mods = [m for m in MODIFIERS if m in held]
        if not mods and not key.startswith("f"):
            return None  # a plain letter is not a good global shortcut
        return "+".join(["<%s>" % m for m in mods] + ["<%s>" % key if len(key) > 1 else key])
    return None


# macOS virtual key codes for keys that aren't plain characters.
_MAC_KEYCODES = {"space": 49, "f1": 122, "f2": 120, "f3": 99, "f4": 118, "f5": 96, "f6": 97, "f7": 98,
                 "f8": 100, "f9": 101, "f10": 109, "f11": 103, "f12": 111}
_MAC_FLAGS = {"shift": 1 << 17, "ctrl": 1 << 18, "alt": 1 << 19, "cmd": 1 << 20}


def _parse(spec: str):
    parts = [p.strip().strip("<>").lower() for p in (spec or "").split("+") if p.strip()]
    mods = {p for p in parts if p in _MAC_FLAGS}
    keys = [p for p in parts if p not in _MAC_FLAGS]
    return mods, (keys[0] if keys else "")


class MacHotkeys:
    """Global shortcuts on macOS with NSEvent monitors on the main thread.

    pynput's background-thread keyboard listener can crash apps on new macOS
    versions, so on Mac we use AppKit directly. Needs Accessibility permission for
    shortcuts while another app is in front; inside Zukko they always work.
    """

    def __init__(self, mapping):
        self.mapping = [(_parse(spec), cb) for spec, cb in mapping.items()]
        self.monitors = []

    def start(self):
        from AppKit import NSEvent
        mask = 1 << 10  # NSEventMaskKeyDown
        relevant = sum(_MAC_FLAGS.values())

        def match(event):
            try:
                flags = int(event.modifierFlags()) & relevant
                code = int(event.keyCode())
                chars = (event.charactersIgnoringModifiers() or "").lower()
            except Exception:
                return False
            hit = False
            for (mods, key), cb in self.mapping:
                want = sum(_MAC_FLAGS[m] for m in mods)
                if flags != want:
                    continue
                if (key in _MAC_KEYCODES and code == _MAC_KEYCODES[key]) or (len(key) == 1 and chars == key):
                    cb()
                    hit = True
            return hit

        def global_handler(event):
            match(event)

        def local_handler(event):
            return None if match(event) else event

        # No permission prompt here: macOS would ask on every launch. Without
        # Accessibility the shortcuts still work while Zukko is in front; the
        # user can grant it once from Settings → Shortcuts.
        self.monitors.append(NSEvent.addGlobalMonitorForEventsMatchingMask_handler_(mask, global_handler))
        self.monitors.append(NSEvent.addLocalMonitorForEventsMatchingMask_handler_(mask, local_handler))

    def stop(self):
        try:
            from AppKit import NSEvent
            for m in self.monitors:
                if m is not None:
                    NSEvent.removeMonitor_(m)
        except Exception:
            pass
        self.monitors = []


def mac_trusted() -> bool:
    """Is Zukko allowed (Accessibility) to see shortcuts while other apps are in front?"""
    try:
        from ApplicationServices import AXIsProcessTrusted
        return bool(AXIsProcessTrusted())
    except Exception:
        return False


def mac_request_access() -> None:
    """Show macOS's Accessibility prompt once, only when the user presses the button.

    macOS remembers the permission for one exact app signature. After an update the old
    "Zukko" switch can stay ON but belong to the previous build, so Zukko still isn't trusted.
    Resetting Zukko's own entry first makes macOS add *this* build fresh: one toggle and done."""
    if not mac_trusted():
        import subprocess
        try:
            subprocess.call(["tccutil", "reset", "Accessibility", "uz.zukko.app"],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=5)
        except Exception:
            pass
    try:
        from ApplicationServices import AXIsProcessTrustedWithOptions
        AXIsProcessTrustedWithOptions({"AXTrustedCheckOptionPrompt": True})
    except Exception:
        import subprocess
        subprocess.Popen(["open", "x-apple.systempreferences:com.apple.preference.security?Privacy_Accessibility"])


class Hotkeys:
    def __init__(self, cfg: dict, on_voice, on_type, on_dictate=None, on_screen=None):
        self.cfg = cfg
        self.on_voice = on_voice
        self.on_type = on_type
        self.on_dictate = on_dictate
        self.on_screen = on_screen
        self.listener = None
        self.error = None

    def start(self) -> bool:
        self.stop()
        if not self.cfg.get("hotkeys_enabled", True) or self.cfg.get("_safe_mode"):
            return False
        if OS == "Darwin":
            mapping = {}
            for key, cb in self._bindings():
                spec = (self.cfg.get(key) or "").strip()
                if spec and _parse(spec)[1]:
                    mapping[spec] = cb
            try:
                self.listener = MacHotkeys(mapping)
                self.listener.start()
                return True
            except Exception as e:
                self.error = str(e)
                self.listener = None
                return False
        try:
            from pynput import keyboard
        except Exception as e:
            self.error = "pynput: %s" % e
            return False
        mapping = {}
        for key, cb in self._bindings():
            spec = (self.cfg.get(key) or "").strip()
            if spec:
                try:
                    keyboard.HotKey.parse(spec)
                    mapping[spec] = cb
                except Exception:
                    pass
        if not mapping:
            return False
        try:
            self.listener = keyboard.GlobalHotKeys(mapping)
            self.listener.daemon = True
            self.listener.start()
            return True
        except Exception as e:
            self.error = str(e)
            self.listener = None
            return False

    def _bindings(self):
        out = [("hotkey_voice", self.on_voice), ("hotkey_type", self.on_type)]
        if self.on_dictate:
            out.append(("hotkey_dictate", self.on_dictate))
        if self.on_screen:
            out.append(("hotkey_screen", self.on_screen))
        return out

    def stop(self) -> None:
        if self.listener:
            try:
                self.listener.stop()
            except Exception:
                pass
            self.listener = None
