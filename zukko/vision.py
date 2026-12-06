"""Zukko Vision — a JARVIS-style camera mode with face and hand tracking.

Turn it on ("ko'rish rejimini yoq", orb menu) and until you turn it off Zukko watches
the camera and reacts to gestures:

  ✌️  two fingers (V)      → Zukko starts listening (no wake word)
  ✋  open palm (hold)     → stop: silence + cancel the running task
  👍  thumbs up            → "ha" (confirms a question Zukko asked)
  👎  thumbs down          → "yo'q"
  ☝️  index finger         → air mouse: the cursor follows your finger
  🤏  pinch (thumb+index)  → click
  🙂  your face comes back → Zukko greets you

Privacy & weight: everything runs on this computer (MediaPipe, ~11 MB models), nothing is
recorded or sent anywhere, and nothing is loaded until the mode is switched on. It detects
*a* face and hands — it does not identify who you are.
"""

from __future__ import annotations

import math
import os
import platform
import queue
import threading
import time
from pathlib import Path

from . import config

OS = platform.system()
MODEL_URLS = {
    "hand_landmarker.task": "https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/latest/hand_landmarker.task",
    "face_landmarker.task": "https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/latest/face_landmarker.task",
}

HAND_EDGES = [(0, 1), (1, 2), (2, 3), (3, 4), (0, 5), (5, 6), (6, 7), (7, 8), (5, 9), (9, 10), (10, 11),
              (11, 12), (9, 13), (13, 14), (14, 15), (15, 16), (13, 17), (17, 18), (18, 19), (19, 20), (0, 17)]
FACE_OVAL = [10, 338, 297, 332, 284, 251, 389, 356, 454, 323, 361, 288, 397, 365, 379, 378, 400, 377, 152, 148,
             176, 149, 150, 136, 172, 58, 132, 93, 234, 127, 162, 21, 54, 103, 67, 109, 10]
LEFT_EYE = [33, 7, 163, 144, 145, 153, 154, 155, 133, 173, 157, 158, 159, 160, 161, 246, 33]
RIGHT_EYE = [263, 249, 390, 373, 374, 380, 381, 382, 362, 398, 384, 385, 386, 387, 388, 466, 263]
LIPS = [61, 146, 91, 181, 84, 17, 314, 405, 321, 375, 291, 409, 270, 269, 267, 0, 37, 39, 40, 185, 61]


# --- availability & models -----------------------------------------------------------------
def deps_ok() -> bool:
    try:
        import cv2  # noqa: F401
        import mediapipe  # noqa: F401
        return True
    except Exception:
        return False


def _model_dirs():
    from .speaker import _app_dir
    return [_app_dir() / "zukko" / "assets" / "vision", Path(__file__).parent / "assets" / "vision",
            config.DATA_DIR / "vision"]


def model_path(name: str):
    for d in _model_dirs():
        p = d / name
        if p.is_file() and p.stat().st_size > 100000:
            return p
    return None


def ensure_models(progress=None) -> bool:
    """Models ship inside the app; download them only if missing (e.g. running from source)."""
    from .net import urlopen
    target = config.DATA_DIR / "vision"
    for name, url in MODEL_URLS.items():
        if model_path(name):
            continue
        target.mkdir(parents=True, exist_ok=True)
        if progress:
            progress(name)
        tmp = target / (name + ".part")
        with urlopen(url, timeout=60) as r, open(tmp, "wb") as f:
            while True:
                chunk = r.read(65536)
                if not chunk:
                    break
                f.write(chunk)
        os.replace(tmp, target / name)
    return all(model_path(n) for n in MODEL_URLS)


# --- gestures (pure, testable) -------------------------------------------------------------
def _d(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


def classify(lm) -> str:
    """lm: 21 (x, y) points in image coords (y down). Returns a gesture name or ""."""
    if not lm or len(lm) < 21:
        return ""
    wrist = lm[0]
    size = _d(wrist, lm[9]) or 1e-6   # palm length: scale-free thresholds
    ext = {}
    for name, tip, pip in (("index", 8, 6), ("middle", 12, 10), ("ring", 16, 14), ("pinky", 20, 18)):
        ext[name] = _d(lm[tip], wrist) > _d(lm[pip], wrist) * 1.15
    thumb_out = _d(lm[4], lm[5]) > size * 0.55 and _d(lm[4], wrist) > _d(lm[3], wrist)
    fingers = sum(ext.values())
    if _d(lm[4], lm[8]) < size * 0.28 and _d(lm[8], wrist) > size * 1.1 and not ext["middle"] and not ext["ring"]:
        return "pinch"
    if fingers == 0 and thumb_out:
        if lm[4][1] < wrist[1] - size * 0.5 and lm[4][1] < lm[5][1]:
            return "thumbs_up"
        if lm[4][1] > wrist[1] + size * 0.3:
            return "thumbs_down"
    if fingers == 4 and thumb_out:
        return "palm"
    if ext["index"] and ext["middle"] and ext["ring"] and not ext["pinky"]:
        return "three"
    if ext["index"] and ext["middle"] and not ext["ring"] and not ext["pinky"]:
        return "victory"
    if ext["index"] and not ext["middle"] and not ext["ring"] and not ext["pinky"]:
        return "point"
    if fingers == 0 and not thumb_out:
        return "fist"
    return ""


class GestureGate:
    """Fires a gesture once after it is held steadily, then waits for a cooldown."""

    HOLD = {"palm": 0.7, "victory": 0.9, "thumbs_up": 0.6, "thumbs_down": 0.6, "fist": 0.8}

    def __init__(self, cooldown: float = 1.5):
        self.cooldown = cooldown
        self.current, self.since, self.last_fire = "", 0.0, {}

    def update(self, gesture: str, now: float):
        if gesture != self.current:
            self.current, self.since = gesture, now
            return None
        hold = self.HOLD.get(gesture)
        if hold is None or now - self.since < hold:
            return None
        if now - self.last_fire.get(gesture, -1e9) < self.cooldown:
            return None
        self.last_fire[gesture] = now
        return gesture


# --- camera + models worker ----------------------------------------------------------------
class Tracker:
    """Background thread: camera → MediaPipe → latest result in a 1-slot queue."""

    def __init__(self, width=640, height=360, camera=0):
        self.size = (width, height)
        self.camera = camera
        self.out = queue.Queue(maxsize=1)
        self.error = None
        self._stop = threading.Event()
        self.view = (960, 540)   # the UI tells us how big to render the picture

    def start(self):
        threading.Thread(target=self._run, daemon=True).start()

    def stop(self):
        self._stop.set()

    def _run(self):
        try:
            import cv2
            import mediapipe as mp
            V = mp.tasks.vision
            base = mp.tasks.BaseOptions
            hands = V.HandLandmarker.create_from_options(V.HandLandmarkerOptions(
                base_options=base(model_asset_path=str(model_path("hand_landmarker.task"))),
                running_mode=V.RunningMode.VIDEO, num_hands=2))
            faces = V.FaceLandmarker.create_from_options(V.FaceLandmarkerOptions(
                base_options=base(model_asset_path=str(model_path("face_landmarker.task"))),
                running_mode=V.RunningMode.VIDEO, num_faces=1))
            backend = cv2.CAP_AVFOUNDATION if OS == "Darwin" else (cv2.CAP_DSHOW if OS == "Windows" else cv2.CAP_ANY)
            cap = None
            for _ in range(30):   # the first time macOS shows the camera permission dialog: wait for it
                cap = cv2.VideoCapture(self.camera, backend)
                if cap.isOpened() or self._stop.is_set():
                    break
                cap.release()
                time.sleep(0.5)
            if not cap or not cap.isOpened():
                raise RuntimeError("camera")
            cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.size[0])
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.size[1])
        except Exception as e:
            self.error = str(e) or type(e).__name__
            return
        t0, n, face_res = time.time(), 0, None
        try:
            while not self._stop.is_set():
                ok, frame = cap.read()
                if not ok:
                    time.sleep(0.05)
                    continue
                frame = cv2.flip(frame, 1)   # mirror: move right → goes right
                small = cv2.resize(frame, self.size)
                rgb = cv2.cvtColor(small, cv2.COLOR_BGR2RGB)
                ts = int((time.time() - t0) * 1000)
                image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
                hand_res = hands.detect_for_video(image, ts)
                if n % 2 == 0:               # face every other frame: half the CPU
                    face_res = faces.detect_for_video(image, ts)
                n += 1
                # JARVIS look: dark, cool-toned grayscale picture
                vw, vh = self.view
                gray = cv2.cvtColor(cv2.resize(frame, (vw, vh)), cv2.COLOR_BGR2GRAY)
                gray = cv2.convertScaleAbs(gray, alpha=0.62, beta=8)
                tinted = cv2.merge([gray, (gray * 0.92).astype(gray.dtype), (gray * 0.8).astype(gray.dtype)])
                pic = cv2.cvtColor(tinted, cv2.COLOR_BGR2RGB)
                hands_px = [[(p.x, p.y) for p in h] for h in (hand_res.hand_landmarks or [])]
                faces_px = [[(p.x, p.y) for p in f] for f in ((face_res.face_landmarks or []) if face_res else [])]
                item = (pic, faces_px, hands_px)
                try:
                    self.out.get_nowait()
                except queue.Empty:
                    pass
                self.out.put(item)
        finally:
            cap.release()
            hands.close()
            faces.close()


# --- actions -------------------------------------------------------------------------------
class OneEuro:
    """One Euro filter: steady when the hand is still, responsive when it moves fast."""

    def __init__(self, mincutoff=1.0, beta=0.02, dcutoff=1.0):
        self.mincutoff, self.beta, self.dcutoff = mincutoff, beta, dcutoff
        self.x = self.dx = self.t = None

    @staticmethod
    def _alpha(cutoff, dt):
        tau = 1.0 / (2 * math.pi * cutoff)
        return 1.0 / (1.0 + tau / dt)

    def __call__(self, x, t):
        if self.t is None:
            self.x, self.dx, self.t = x, 0.0, t
            return x
        dt = max(1e-3, t - self.t)
        self.t = t
        dx = (x - self.x) / dt
        a_d = self._alpha(self.dcutoff, dt)
        self.dx = a_d * dx + (1 - a_d) * self.dx
        cutoff = self.mincutoff + self.beta * abs(self.dx)
        a = self._alpha(cutoff, dt)
        self.x = a * x + (1 - a) * self.x
        return self.x

    def reset(self):
        self.x = self.dx = self.t = None


class AirMouse:
    """OS mouse/keyboard: move, click, double click, right click, drag, scroll, arrow keys.

    macOS: Quartz events (moving works without permission via warp; clicks need Accessibility).
    Windows: user32. Linux: pynput."""

    def __init__(self, screen_w, screen_h):
        self.sw, self.sh = screen_w, screen_h
        self.pos = None
        self.backend = None
        self.needs_permission = False
        self.error = ""
        self.last_click = (0.0, None)
        try:
            if OS == "Darwin":
                import Quartz
                self.Q = Quartz
                b = Quartz.CGDisplayBounds(Quartz.CGMainDisplayID())
                self.sw, self.sh = b.size.width, b.size.height
                self.backend = "mac"
                from .hotkeys import mac_trusted
                self.needs_permission = not mac_trusted()
            elif OS == "Windows":
                import ctypes
                self.u32 = ctypes.windll.user32
                self.sw, self.sh = self.u32.GetSystemMetrics(0), self.u32.GetSystemMetrics(1)
                self.backend = "win"
            else:
                self._pynput()
        except Exception as e:
            self.error = str(e) or type(e).__name__
            try:
                self._pynput()
            except Exception:
                self.backend = None

    def _pynput(self):
        from pynput.keyboard import Controller as K, Key
        from pynput.mouse import Button, Controller
        self.mouse, self.Button, self.kb, self.Key = Controller(), Button, K(), Key
        self.backend = "pynput"

    def refresh_permission(self):
        """Pick up a permission the user just granted (no restart needed)."""
        if self.backend == "mac" and self.needs_permission:
            now = time.time()
            if now - getattr(self, "_checked", 0) > 2:
                self._checked = now
                from .hotkeys import mac_trusted
                self.needs_permission = not mac_trusted()

    def _ok_events(self):
        if self.backend == "mac" and self.needs_permission:
            self.refresh_permission()
            return not self.needs_permission
        return self.backend is not None

    def _mac(self, kind, button=None, clicks=1):
        Q = self.Q
        ev = Q.CGEventCreateMouseEvent(None, kind, (int(self.pos[0]), int(self.pos[1])),
                                       button if button is not None else Q.kCGMouseButtonLeft)
        if clicks > 1:
            Q.CGEventSetIntegerValueField(ev, Q.kCGMouseEventClickState, clicks)
        Q.CGEventPost(Q.kCGHIDEventTap, ev)

    def move_to(self, px, py, dragging=False):
        if not self.backend:
            return
        px = min(self.sw - 1, max(0, px))
        py = min(self.sh - 1, max(0, py))
        self.pos = (px, py)
        try:
            if self.backend == "mac":
                Q = self.Q
                if dragging and not self.needs_permission:
                    self._mac(Q.kCGEventLeftMouseDragged)
                elif not self.needs_permission:
                    self._mac(Q.kCGEventMouseMoved)
                else:
                    Q.CGWarpMouseCursorPosition((int(px), int(py)))
                    Q.CGAssociateMouseAndMouseCursorPosition(True)
            elif self.backend == "win":
                self.u32.SetCursorPos(int(px), int(py))
            else:
                self.mouse.position = (int(px), int(py))
        except Exception as e:
            self.error = str(e)[:80]

    def down(self):
        if self.pos is None or not self._ok_events():
            return False
        try:
            if self.backend == "mac":
                self._mac(self.Q.kCGEventLeftMouseDown)
            elif self.backend == "win":
                self.u32.mouse_event(0x0002, 0, 0, 0, 0)
            else:
                self.mouse.press(self.Button.left)
            return True
        except Exception as e:
            self.error = str(e)[:80]
            return False

    def up(self):
        if self.pos is None or not self._ok_events():
            return False
        try:
            if self.backend == "mac":
                self._mac(self.Q.kCGEventLeftMouseUp)
            elif self.backend == "win":
                self.u32.mouse_event(0x0004, 0, 0, 0, 0)
            else:
                self.mouse.release(self.Button.left)
            return True
        except Exception as e:
            self.error = str(e)[:80]
            return False

    def click(self):
        """Left click; a second click within 0.45 s on the same spot becomes a double click."""
        if self.pos is None or not self._ok_events():
            return 0
        now = time.time()
        at, where = self.last_click
        count = 2 if (now - at < 0.45 and where and abs(where[0] - self.pos[0]) + abs(where[1] - self.pos[1]) < 25) else 1
        self.last_click = (now, self.pos)
        try:
            if self.backend == "mac":
                Q = self.Q
                self._mac(Q.kCGEventLeftMouseDown, clicks=count)
                self._mac(Q.kCGEventLeftMouseUp, clicks=count)
            elif self.backend == "win":
                self.u32.mouse_event(0x0002, 0, 0, 0, 0)
                self.u32.mouse_event(0x0004, 0, 0, 0, 0)
            else:
                self.mouse.click(self.Button.left)
            return count
        except Exception as e:
            self.error = str(e)[:80]
            return 0

    def right_click(self):
        if self.pos is None or not self._ok_events():
            return False
        try:
            if self.backend == "mac":
                Q = self.Q
                self._mac(Q.kCGEventRightMouseDown, Q.kCGMouseButtonRight)
                self._mac(Q.kCGEventRightMouseUp, Q.kCGMouseButtonRight)
            elif self.backend == "win":
                self.u32.mouse_event(0x0008, 0, 0, 0, 0)
                self.u32.mouse_event(0x0010, 0, 0, 0, 0)
            else:
                self.mouse.click(self.Button.right)
            return True
        except Exception as e:
            self.error = str(e)[:80]
            return False

    def scroll(self, dy, dx=0, phase=None):
        """Trackpad-like scroll. dy > 0 = content up, dx > 0 = content right.

        phase: "begin" | "change" | "end" — sent on macOS like a real two-finger trackpad swipe,
        so apps with swipe actions (e.g. Telegram reply) can react."""
        if not (dy or dx or phase == "end") or not self._ok_events():
            return
        try:
            if self.backend == "mac":
                Q = self.Q
                ev = Q.CGEventCreateScrollWheelEvent(None, Q.kCGScrollEventUnitPixel, 2, int(dy), int(dx))
                if phase:
                    code = {"begin": 1, "change": 2, "end": 4}[phase]
                    try:
                        Q.CGEventSetIntegerValueField(ev, getattr(Q, "kCGScrollWheelEventScrollPhase", 99), code)
                    except Exception:
                        pass
                Q.CGEventPost(Q.kCGHIDEventTap, ev)
            elif self.backend == "win":
                if dy:
                    self.u32.mouse_event(0x0800, 0, 0, int(dy * 4) & 0xFFFFFFFF, 0)
                if dx:
                    self.u32.mouse_event(0x01000, 0, 0, int(dx * 4) & 0xFFFFFFFF, 0)
            else:
                self.mouse.scroll((1 if dx > 0 else -1) if dx else 0, (1 if dy > 0 else -1) if dy else 0)
        except Exception as e:
            self.error = str(e)[:80]

    def current(self):
        """Where the real cursor is now (so hand control starts from there)."""
        try:
            if self.backend == "mac":
                loc = self.Q.CGEventGetLocation(self.Q.CGEventCreate(None))
                return loc.x, loc.y
            if self.backend == "win":
                import ctypes

                class P(ctypes.Structure):
                    _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]
                pt = P()
                self.u32.GetCursorPos(ctypes.byref(pt))
                return float(pt.x), float(pt.y)
            if self.backend == "pynput":
                x, y = self.mouse.position
                return float(x), float(y)
        except Exception:
            pass
        return self.pos or (self.sw / 2, self.sh / 2)

    def scroll_step(self, n=1, lines=4):
        """One flick = one step: n=+1 next (content down: next Short / older chat), n=-1 back."""
        if not self._ok_events():
            return False
        try:
            if self.backend == "mac":
                Q = self.Q
                Q.CGEventPost(Q.kCGHIDEventTap, Q.CGEventCreateScrollWheelEvent(None, Q.kCGScrollEventUnitLine, 1, -lines * n))
            elif self.backend == "win":
                self.u32.mouse_event(0x0800, 0, 0, (-120 * 2 * n) & 0xFFFFFFFF, 0)
            else:
                self.mouse.scroll(0, -3 * n)
            return True
        except Exception as e:
            self.error = str(e)[:80]
            return False

    def swipe(self, direction):
        """A short two-finger trackpad swipe: 'left' (e.g. Telegram reply) or 'right'."""
        if not self._ok_events():
            return False
        sign = -1 if direction == "left" else 1
        try:
            if self.backend == "mac":
                steps = [("begin", 8)] + [("change", 22)] * 7 + [("end", 0)]
                for phase, amount in steps:
                    self.scroll(0, sign * amount, phase)
                    time.sleep(0.008)
            elif self.backend == "win":
                for _ in range(3):
                    self.u32.mouse_event(0x01000, 0, 0, (sign * 120) & 0xFFFFFFFF, 0)
            else:
                self.mouse.scroll(sign * 3, 0)
            return True
        except Exception as e:
            self.error = str(e)[:80]
            return False

    def key(self, name):
        """'left' / 'right' arrow (slides, photos, video seek)."""
        if not self._ok_events():
            return False
        try:
            if self.backend == "mac":
                Q = self.Q
                code = {"left": 123, "right": 124}[name]
                for down in (True, False):
                    Q.CGEventPost(Q.kCGHIDEventTap, Q.CGEventCreateKeyboardEvent(None, code, down))
            elif self.backend == "win":
                vk = {"left": 0x25, "right": 0x27}[name]
                self.u32.keybd_event(vk, 0, 0, 0)
                self.u32.keybd_event(vk, 0, 2, 0)
            else:
                k = getattr(self.Key, name)
                self.kb.press(k)
                self.kb.release(k)
            return True
        except Exception as e:
            self.error = str(e)[:80]
            return False


class Pointer:
    """Hand → cursor, built to feel like a trackpad (pure logic, testable).

    * RELATIVE: when you point, the cursor starts from wherever it already is; moving the hand
      moves it from there. Stop pointing = "lift the finger" (clutch), point again to continue.
      Nothing jumps to a corner just because a hand appeared.
    * pointing pose = index finger out (thumb may be out too); cursor follows the index knuckle
    * One Euro smoothing + pointer acceleration: slow hand = precise, fast hand = far
    * pinch to click: the cursor freezes as the fingers start closing and clicks where it was
      ~0.2 s earlier; pinch twice = double click; pinch and hold = drag
    * clicks only after you have been pointing for a moment (no accidental clicks)
    * thumb + middle finger = right click
    * two or three fingers: one flick up/down = ONE scroll step (one Short, one screen in a
      chat), one flick left/right = one swipe (Telegram reply / back-forward)
    """

    OPEN, CLOSING, PINCH = 0.50, 0.38, 0.26     # thumb-index distance / palm size
    FLICK_Y, FLICK_X, REARM = 0.055, 0.07, 0.025

    def __init__(self, mouse, sensitivity: float = 1.0):
        self.m = mouse
        self.fx, self.fy = OneEuro(1.2, 0.8), OneEuro(1.2, 0.8)
        self.sens = sensitivity
        self.history = []          # [(t, x, y)] recent cursor positions (for the click rewind)
        self.state = "idle"        # idle | point | frozen | pressed | drag
        self.prev = None           # previous filtered hand position
        self.cursor = None         # where we put the cursor
        self.point_frames = 0
        self.pressed_at = 0.0
        self.flick = None          # {"x0","y0","armed","t"} while two/three fingers are up
        self.last_right = 0.0
        self.events = []

    # --- helpers ----------------------------------------------------------------------------
    def _gain(self, speed):
        """Pointer acceleration (screen widths per hand unit): precise when slow, far when fast."""
        g = 1.1 + min(2.6, speed * 5.0)
        return g * max(0.5, min(2.0, self.sens))

    def _position_before(self, t, delay=0.2):
        for (tt, x, y) in reversed(self.history):
            if tt <= t - delay:
                return x, y
        return (self.history[0][1], self.history[0][2]) if self.history else None

    def _emit(self, ev):
        if ev:
            self.events = (self.events + [ev])[-5:]
        return ev

    def _release(self):
        if self.state == "drag":
            self.m.up()
        self.state, self.prev, self.point_frames = "idle", None, 0
        self.fx.reset()
        self.fy.reset()

    # --- main ---------------------------------------------------------------------------------
    def update(self, lm, gesture, now):
        size = _d(lm[0], lm[9]) or 1e-6
        pinch = _d(lm[4], lm[8]) / size
        mid_pinch = _d(lm[4], lm[12]) / size
        kx = lm[5][0] * 0.75 + lm[9][0] * 0.25
        ky = lm[5][1] * 0.75 + lm[9][1] * 0.25

        # two / three fingers: discrete flicks
        if gesture in ("victory", "three") and self.state in ("idle", "point"):
            self._release()
            return self._emit(self._flick(kx, ky, now))
        self.flick = None

        pointing = gesture in ("point", "pinch") or self.state in ("frozen", "pressed", "drag")
        if not pointing:
            # right click: thumb + middle finger while the index stays out of the way
            if mid_pinch < self.PINCH and pinch > self.OPEN and now - self.last_right > 0.8 \
                    and gesture not in ("palm", "fist", "thumbs_up", "thumbs_down"):
                self.last_right = now
                self._release()
                return self._emit("right" if self.m.right_click() else None)
            self._release()                       # clutch: hand lifted, cursor stays put
            return None

        hx, hy = self.fx(kx, now), self.fy(ky, now)
        if self.state == "idle" or self.prev is None:
            self.state = "point"
            self.prev = (hx, hy, now)
            self.cursor = self.m.current()        # start from where the cursor already is
            self.history = [(now, self.cursor[0], self.cursor[1])]
            self.point_frames = 0
            return None

        px, py, pt = self.prev
        dt = max(1e-3, now - pt)
        ddx, ddy = hx - px, hy - py
        speed = math.hypot(ddx, ddy) / dt
        self.prev = (hx, hy, now)
        fired = None

        if self.state == "point":
            self.point_frames += 1
            if pinch < self.CLOSING and self.point_frames >= 4:
                self.state = "frozen"              # fingers closing: hold the cursor right here
                back = self._position_before(now)
                if back:
                    self.cursor = back
                    self.m.move_to(*back)
            else:
                g = self._gain(speed)
                mx, my = ddx * g * self.m.sw, ddy * g * self.m.sw
                if abs(mx) + abs(my) >= 0.6:       # tiny tremor stays still
                    cx = min(self.m.sw - 1, max(0, self.cursor[0] + mx))
                    cy = min(self.m.sh - 1, max(0, self.cursor[1] + my))
                    self.cursor = (cx, cy)
                    self.m.move_to(cx, cy)
                    self.history = (self.history + [(now, cx, cy)])[-30:]
        if self.state == "frozen":
            if pinch < self.PINCH:
                self.state, self.pressed_at = "pressed", now
            elif pinch > self.OPEN:
                self.state = "point"               # changed mind: no click
        elif self.state == "pressed":
            if pinch > self.CLOSING:               # quick pinch → click / double click
                n = self.m.click()
                fired = "double" if n == 2 else ("click" if n else None)
                self.state = "point"
                self.point_frames = 4
            elif now - self.pressed_at > 0.45:      # held → drag
                if self.m.down():
                    self.state, fired = "drag", "drag"
        elif self.state == "drag":
            if pinch > self.CLOSING:
                self.m.up()
                self.state, fired = "point", "drop"
            else:
                g = self._gain(speed)
                cx = min(self.m.sw - 1, max(0, self.cursor[0] + ddx * g * self.m.sw))
                cy = min(self.m.sh - 1, max(0, self.cursor[1] + ddy * g * self.m.sw))
                self.cursor = (cx, cy)
                self.m.move_to(cx, cy, dragging=True)
        return self._emit(fired)

    def _flick(self, kx, ky, now):
        f = self.flick
        if f is None:
            self.flick = {"x0": kx, "y0": ky, "armed": True, "moved": 0.0}
            return None
        dx, dy = kx - f["x0"], ky - f["y0"]
        f["moved"] = max(f["moved"], abs(dx) + abs(dy))
        if not f["armed"]:
            if abs(dx) < self.REARM and abs(dy) < self.REARM:
                f["armed"] = True                  # back near the start: ready for the next flick
            return None
        if abs(dy) > self.FLICK_Y and abs(dy) > abs(dx) * 1.3:
            f["armed"] = False
            n = 1 if dy < 0 else -1                # hand up = next (like flicking a phone)
            return ("scroll_next" if n > 0 else "scroll_back") if self.m.scroll_step(n) else None
        if abs(dx) > self.FLICK_X and abs(dx) > abs(dy) * 1.3:
            f["armed"] = False
            side = "left" if dx < 0 else "right"
            return ("swipe_" + side) if self.m.swipe(side) else None
        return None

    def scrolling(self) -> bool:
        """Two/three fingers moved: it's a flick, not "listen"."""
        return bool(self.flick and self.flick["moved"] > 0.02)

    def lost(self):
        """Hand left the picture: never leave the button held down."""
        self._release()
        self.flick = None


class SwipeDetector:
    """Open palm moving fast sideways → 'left' / 'right' (next slide, photo, track)."""

    def __init__(self):
        self.track = []
        self.until = 0.0

    def update(self, gesture, x, now):
        if gesture != "palm" or now < self.until:
            self.track = []
            return None
        self.track = [(t, xx) for t, xx in self.track if now - t < 0.35] + [(now, x)]
        dx = self.track[-1][1] - self.track[0][1]
        if len(self.track) >= 3 and abs(dx) > 0.22:
            self.track = []
            self.until = now + 0.9
            return "right" if dx > 0 else "left"
        return None


# --- the window ----------------------------------------------------------------------------
class VisionWindow:
    def __init__(self, app):
        import tkinter as tk
        from .i18n import t
        from .typography import F, M
        from .widgets import C
        self.app, self.t, self.C = app, t, C
        self.tk = tk
        self.win = tk.Toplevel(app.root)
        self.win.title("Zukko Vision")
        self.win.configure(bg="black")
        self.win.geometry("960x600")
        self.win.minsize(640, 400)
        self.win.protocol("WM_DELETE_WINDOW", self.close)
        self.win.bind("<Escape>", lambda e: self.close())
        self.cv = tk.Canvas(self.win, bg="black", highlightthickness=0)
        self.cv.pack(fill="both", expand=True)
        self.f_title = F("display", "bold")
        self.f_small = M()
        self.f_big = F("display", "bold")
        self.photo = None
        self.angle = 0
        self.gate = GestureGate()
        self.mouse = AirMouse(self.win.winfo_screenwidth(), self.win.winfo_screenheight())
        self.pointer = Pointer(self.mouse, float(app.cfg.get("air_mouse_speed", 1.0)))
        self.swipe = SwipeDetector()
        self.last_face = time.time()
        self.face_seen = False
        self.last_gesture = ""
        self.flash = ("", 0.0)
        self.tracker = Tracker()
        self.tracker.start()
        self.alive = True
        self._loop()

    def close(self):
        self.alive = False
        self.tracker.stop()
        try:
            self.win.destroy()
        except Exception:
            pass
        if getattr(self.app, "vision", None) is self:
            self.app.vision = None

    # gesture → Zukko
    def _act(self, g):
        a = self.app.assistant
        t = self.t
        if g == "victory":
            a.wake()
            self.flash = (t("vis_listen"), time.time())
        elif g == "palm":
            a.stop_all()
            self.flash = (t("vis_stop"), time.time())
        elif g == "thumbs_up":
            if a.brain.pending is not None:
                a.handle("ha")
                self.flash = ("YES", time.time())
            else:
                a.brain.skills.volume("up")
                self.flash = (t("vis_vol_up"), time.time())
        elif g == "thumbs_down":
            if a.brain.pending is not None:
                a.handle("yo'q")
                self.flash = ("NO", time.time())
            else:
                a.brain.skills.volume("down")
                self.flash = (t("vis_vol_down"), time.time())
        elif g == "fist":
            a.brain.skills.media("pause")
            self.flash = (t("vis_playpause"), time.time())

    def _pointer_event(self, ev):
        t = self.t
        labels = {"click": t("vis_click"), "double": t("vis_double"), "drag": t("vis_drag"),
                  "drop": t("vis_drop"), "right": t("vis_right"), "scroll_next": "↓", "scroll_back": "↑",
                  "swipe_left": "←", "swipe_right": "→"}
        if ev in labels:
            self.flash = (labels[ev], time.time())
        if self.mouse.needs_permission and ev is None:
            pass

    def _loop(self):
        if not self.alive:
            return
        try:
            self._frame()
        except self.tk.TclError:
            return
        self.win.after(33, self._loop)

    def _frame(self):
        tk, C, cv = self.tk, self.C, self.cv
        W, H = max(cv.winfo_width(), 320), max(cv.winfo_height(), 200)
        self.tracker.view = (W, H)
        if self.tracker.error:
            cv.delete("all")
            cv.create_text(W / 2, H / 2, text=self.t("vis_no_camera", e=self.tracker.error[:80]),
                           fill=C["text"], font=self.f_title, width=W - 80, justify="center")
            return
        try:
            pic, faces, hands = self.tracker.out.get_nowait()
        except queue.Empty:
            return
        from PIL import Image, ImageTk
        img = Image.fromarray(pic)
        if img.size != (W, H):
            img = img.resize((W, H))
        self.photo = ImageTk.PhotoImage(img)
        cv.delete("all")
        cv.create_image(0, 0, image=self.photo, anchor="nw")
        now = time.time()
        cyan, gold = "#45E3D3", "#F5BE3D"

        # face mesh
        for face in faces:
            pts = [(x * W, y * H) for x, y in face]
            for contour, width in ((FACE_OVAL, 2), (LEFT_EYE, 1), (RIGHT_EYE, 1), (LIPS, 1)):
                cv.create_line(*[c for i in contour for c in pts[i]], fill=cyan, width=width, smooth=True)
            for x, y in pts[::7]:
                cv.create_oval(x - 1, y - 1, x + 1, y + 1, fill=cyan, outline="")
            xs, ys = [p[0] for p in pts], [p[1] for p in pts]
            x0, y0, x1, y1 = min(xs) - 40, min(ys) - 30, max(xs) + 40, max(ys) + 30
            L = 22
            for (ax, ay, dx, dy) in ((x0, y0, 1, 1), (x1, y0, -1, 1), (x0, y1, 1, -1), (x1, y1, -1, -1)):
                cv.create_line(ax, ay + dy * L, ax, ay, ax + dx * L, ay, fill=cyan, width=3)
            for i in range(10):     # signal bars above the head
                bx = (x0 + x1) / 2 - 60 + i * 12
                cv.create_rectangle(bx, y0 - 18, bx + 7, y0 - 6, fill=cyan if i % 3 else gold, outline="")
            r = 16
            self.angle = (self.angle + 8) % 360
            cv.create_arc(x1 - r, y0 + 20 - r, x1 + r, y0 + 20 + r, start=self.angle, extent=260, style="arc",
                          outline=gold, width=3)
        if faces:
            if not self.face_seen and now - self.last_face > 60:
                user = self.app.assistant.brain.memory.name
                self.app.assistant._notify_async(self.t("vis_welcome", user=(" " + user) if user else ""))
            self.face_seen, self.last_face = True, now
        else:
            self.face_seen = False

        # hands
        gesture = ""
        for k, hand in enumerate(hands):
            pts = [(x * W, y * H) for x, y in hand]
            for a, b in HAND_EDGES:
                cv.create_line(*pts[a], *pts[b], fill=gold, width=2)
            for x, y in pts:
                cv.create_oval(x - 3, y - 3, x + 3, y + 3, fill=gold, outline="")
            tip = pts[8]
            cv.create_oval(tip[0] - 14, tip[1] - 14, tip[0] + 14, tip[1] + 14, outline=gold, width=2, dash=(3, 3))
            if k == 0:
                gesture = classify(pts)
                knuckle = pts[5]
                cv.create_oval(knuckle[0] - 6, knuckle[1] - 6, knuckle[0] + 6, knuckle[1] + 6, outline=cyan, width=2)
                if self.app.cfg.get("air_mouse", True):
                    ev = self.pointer.update(hand, gesture, now)
                    if self.pointer.scrolling():
                        self.gate.current, self.gate.since = gesture, now   # moving ✌ is scrolling, not "listen"
                    if ev:
                        self._pointer_event(ev)
                    elif self.pointer.state in ("frozen", "pressed") and self.mouse.needs_permission:
                        self.flash = (self.t("vis_need_access"), now)
                        if not getattr(self, "_asked_access", False):
                            self._asked_access = True
                            from .hotkeys import mac_request_access
                            mac_request_access()
                side = self.swipe.update(gesture, hand[9][0], now)
                if side:
                    self.gate.last_fire["palm"] = now      # a swipe is not "stop"
                    self.gate.current = ""
                    if self.mouse.key(side):
                        self.flash = ("→" if side == "right" else "←", now)
        if not hands:
            self.pointer.lost()
        fired = self.gate.update(gesture, now)
        if fired:
            self._act(fired)

        # HUD
        f_mono = self.f_small
        cv.create_text(28, 30, text="Z . U . K . K . O .", anchor="w", fill=cyan, font=self.f_title)
        cv.create_line(28, 52, 150, 52, fill=cyan, width=3)
        cv.create_text(28, 72, text="SYSTEM: ONLINE", anchor="w", fill=C["text"], font=f_mono)
        cv.create_text(28, 92, text="MODE: VISION · FACE + HANDS", anchor="w", fill=C["text"], font=f_mono)
        cv.create_text(W - 28, 34, text=time.strftime("%H:%M:%S"), anchor="e", fill=cyan, font=self.f_big)
        cv.create_text(W - 28, 62, text=time.strftime("%d.%m.%Y"), anchor="e", fill=C["muted"], font=f_mono)
        try:
            import psutil
            cpu, mem = psutil.cpu_percent(), psutil.virtual_memory().percent
        except Exception:
            cpu = mem = 0
        bx, by = 24, H - 104
        cv.create_rectangle(bx, by, bx + 200, by + 80, fill="#071423", outline="#22405F")
        cv.create_text(bx + 12, by + 14, text="SYSTEM METRICS", anchor="w", fill=cyan, font=f_mono)
        for i, (label, val, col) in enumerate((("CPU", cpu, cyan), ("MEMORY", mem, "#FF7A45"))):
            yy = by + 36 + i * 22
            cv.create_text(bx + 12, yy, text=label, anchor="w", fill=C["text"], font=f_mono)
            cv.create_text(bx + 188, yy, text="%.1f%%" % val, anchor="e", fill=C["text"], font=f_mono)
            cv.create_line(bx + 12, yy + 9, bx + 12 + 176 * val / 100.0, yy + 9, fill=col, width=3)
        r = 20
        cv.create_arc(W - 60 - r, H - 64 - r, W - 60 + r, H - 64 + r, start=-self.angle, extent=280, style="arc",
                      outline=cyan, width=3)
        cv.create_text(W - 60, H - 30, text="SCANNING", fill=C["text"], font=f_mono)
        if self.pointer.scrolling():
            gesture = "scrolling"
        names = {"scrolling": "✌  SCROLL / SWIPE", "victory": "✌  LISTEN (hold still)", "palm": "✋  STOP / SWIPE", "thumbs_up": "YES / VOL +", "thumbs_down": "NO / VOL -",
                 "point": "☝  CURSOR", "pinch": "CLICK", "fist": "✊  PLAY / PAUSE", "three": "SCROLL"}
        if self.pointer.state == "drag":
            gesture = "drag"
            names["drag"] = "DRAG"
        if gesture:
            cv.create_text(W / 2, H - 48, text=names.get(gesture, ""), fill=gold, font=self.f_title)
        text, at = self.flash
        if text and now - at < 1.2:
            cv.create_text(W / 2, 40, text=text, fill=gold, font=self.f_big)
        cv.create_text(W / 2, H - 8, text=self.t("vis_hint"), fill=C["muted"], font=f_mono, anchor="s")
        self.mouse.refresh_permission()
        if self.mouse.needs_permission and self.app.cfg.get("air_mouse", True):
            cv.create_text(W / 2, 74, text=self.t("vis_need_access"), fill=gold, font=f_mono)
        if not self.mouse.backend:
            cv.create_text(W / 2, 74, text=self.t("vis_no_mouse", e=self.mouse.error), fill=gold, font=f_mono)
