"""Small system controls for the notch panel: volume, mute, brightness, now playing, keep awake.

Everything is best effort and never raises: a control that the OS doesn't allow just does nothing.
"""

from __future__ import annotations

import os
import platform
import shutil
import subprocess

OS = platform.system()
_NOWIN = 0x08000000 if OS == "Windows" else 0


def _osa_out(script: str, timeout=4) -> str:
    try:
        r = subprocess.run(["osascript", "-e", script], capture_output=True, timeout=timeout)
        return r.stdout.decode("utf-8", "replace").strip()
    except Exception:
        return ""


def _press(vk: int, times=1):
    import ctypes
    user32 = ctypes.windll.user32
    for _ in range(times):
        user32.keybd_event(vk, 0, 0, 0)
        user32.keybd_event(vk, 0, 2, 0)


# --- volume --------------------------------------------------------------------------------------
def get_volume():
    """(percent or None, muted or None)."""
    if OS == "Darwin":
        out = _osa_out("set s to get volume settings\nreturn (output volume of s as text) & \"|\" & (output muted of s as text)")
        try:
            v, m = out.split("|")
            return int(float(v)), m.strip() == "true"
        except ValueError:
            return None, None
    if shutil.which("pactl"):
        try:
            out = subprocess.run(["pactl", "get-sink-volume", "@DEFAULT_SINK@"], capture_output=True, timeout=3).stdout.decode()
            mute = subprocess.run(["pactl", "get-sink-mute", "@DEFAULT_SINK@"], capture_output=True, timeout=3).stdout.decode()
            import re
            m = re.search(r"(\d+)%", out)
            return (int(m.group(1)) if m else None), ("yes" in mute)
        except Exception:
            pass
    return None, None


def toggle_mute():
    try:
        if OS == "Darwin":
            _osa_out("set volume output muted (not (output muted of (get volume settings)))")
        elif OS == "Windows":
            _press(0xAD)
        elif shutil.which("pactl"):
            subprocess.call(["pactl", "set-sink-mute", "@DEFAULT_SINK@", "toggle"])
    except Exception:
        pass


def set_volume(percent: int):
    p = max(0, min(100, int(percent)))
    try:
        if OS == "Darwin":
            _osa_out("set volume output volume %d without output muted" % p)
        elif OS == "Windows":
            _press(0xAE, 50)               # to zero, then up in 2 % steps
            _press(0xAF, p // 2)
        elif shutil.which("pactl"):
            subprocess.call(["pactl", "set-sink-volume", "@DEFAULT_SINK@", "%d%%" % p])
    except Exception:
        pass


# --- brightness ----------------------------------------------------------------------------------
def set_brightness(percent: int, previous: int):
    """Absolute on Windows/Linux; on macOS by brightness key presses (16 steps) from the previous value."""
    p = max(5, min(100, int(percent)))
    try:
        if OS == "Darwin":
            steps = int(round((p - previous) / 6.25))
            code = 144 if steps > 0 else 145
            for _ in range(abs(steps)):
                _osa_out('tell application "System Events" to key code %d' % code, timeout=2)
        elif OS == "Windows":
            ps = ("(Get-WmiObject -Namespace root/WMI -Class WmiMonitorBrightnessMethods)"
                  ".WmiSetBrightness(1,%d)" % p)
            subprocess.call(["powershell", "-NoProfile", "-Command", ps], creationflags=_NOWIN,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=8)
        elif shutil.which("brightnessctl"):
            subprocess.call(["brightnessctl", "set", "%d%%" % p], stdout=subprocess.DEVNULL)
    except Exception:
        pass


# --- now playing ---------------------------------------------------------------------------------
_NP_MAC = '''
if application "Spotify" is running then
  tell application "Spotify"
    if player state is not stopped then return (player state as text) & "|" & name of current track & "|" & artist of current track & "|Spotify"
  end tell
end if
if application "Music" is running then
  tell application "Music"
    if player state is not stopped then return (player state as text) & "|" & name of current track & "|" & artist of current track & "|Music"
  end tell
end if
return ""
'''


def now_playing():
    """{"playing": bool, "title", "artist", "app"} or None. macOS: Spotify / Music; Linux: playerctl."""
    if OS == "Darwin":
        out = _osa_out(_NP_MAC)
        parts = out.split("|")
        if len(parts) >= 4 and parts[1]:
            return {"playing": parts[0] == "playing", "title": parts[1], "artist": parts[2], "app": parts[3]}
        return None
    if shutil.which("playerctl"):
        try:
            out = subprocess.run(["playerctl", "metadata", "--format", "{{status}}|{{title}}|{{artist}}|{{playerName}}"],
                                 capture_output=True, timeout=3).stdout.decode().strip()
            parts = out.split("|")
            if len(parts) >= 4 and parts[1]:
                return {"playing": parts[0] == "Playing", "title": parts[1], "artist": parts[2], "app": parts[3]}
        except Exception:
            pass
    return None


# --- keep awake ----------------------------------------------------------------------------------
class KeepAwake:
    """Stop the computer from sleeping while on (caffeinate / SetThreadExecutionState / systemd-inhibit)."""

    def __init__(self):
        self.proc = None
        self.on = False

    def toggle(self) -> bool:
        self.set(not self.on)
        return self.on

    def set(self, on: bool):
        if on == self.on:
            return
        try:
            if OS == "Windows":
                import ctypes
                flags = 0x80000000 | (0x00000001 | 0x00000002 if on else 0)   # ES_CONTINUOUS | SYSTEM | DISPLAY
                ctypes.windll.kernel32.SetThreadExecutionState(flags)
            elif on:
                cmd = ["caffeinate", "-dimsu", "-w", str(os.getpid())] if OS == "Darwin" else \
                    (["systemd-inhibit", "--what=idle:sleep", "--why=Zukko", "sleep", "infinity"]
                     if shutil.which("systemd-inhibit") else None)
                if cmd and shutil.which(cmd[0]):
                    self.proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            elif self.proc:
                self.proc.terminate()
                self.proc = None
            self.on = on
        except Exception:
            self.on = False


def open_sound_settings():
    try:
        if OS == "Darwin":
            subprocess.Popen(["open", "x-apple.systempreferences:com.apple.Sound-Settings.extension"])
        elif OS == "Windows":
            import os
            os.startfile("ms-settings:apps-volume")  # noqa: S606
        elif shutil.which("pavucontrol"):
            subprocess.Popen(["pavucontrol"])
    except Exception:
        pass
