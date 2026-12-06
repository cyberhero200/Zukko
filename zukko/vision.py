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
    if ext["index"] and ext["middle"] and not ext["ring"] and not ext["pinky"]:
        return "victory"
    if ext["index"] and not ext["middle"] and not ext["ring"] and not ext["pinky"]:
        return "point"
    if fingers == 0 and not thumb_out:
        return "fist"
    return ""


class GestureGate:
    """Fires a gesture once after it is held steadily, then waits for a cooldown."""

    HOLD = {"palm": 0.7, "victory": 0.5, "thumbs_up": 0.6, "thumbs_down": 0.6, "pinch": 0.0}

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
class AirMouse:
    """Index fingertip → screen cursor (smoothed); pinch → click.

    macOS: moving uses CGWarpMouseCursorPosition (works without extra permission);
    clicking needs Accessibility (Settings → Shortcuts → Grant access).
    Windows: SetCursorPos / mouse_event. Linux: pynput."""

    def __init__(self, screen_w, screen_h):
        self.sw, self.sh = screen_w, screen_h
        self.pos = None
        self.backend = None
        self.needs_permission = False
        self.error = ""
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
                from pynput.mouse import Button, Controller
                self.mouse, self.button = Controller(), Button.left
                self.backend = "pynput"
        except Exception as e:
            self.error = str(e) or type(e).__name__
            try:
                from pynput.mouse import Button, Controller
                self.mouse, self.button = Controller(), Button.left
                self.backend = "pynput"
            except Exception:
                self.backend = None

    def target(self, x, y):
        # use the middle 70% of the picture so the corners are reachable
        nx = min(1.0, max(0.0, (x - 0.15) / 0.7))
        ny = min(1.0, max(0.0, (y - 0.15) / 0.7))
        return nx * (self.sw - 1), ny * (self.sh - 1)

    def refresh_permission(self):
        """Pick up a permission the user just granted (no restart needed)."""
        if self.backend == "mac" and self.needs_permission:
            now = time.time()
            if now - getattr(self, "_checked", 0) > 2:
                self._checked = now
                from .hotkeys import mac_trusted
                self.needs_permission = not mac_trusted()

    def move(self, x, y):
        if not self.backend:
            return
        tx, ty = self.target(x, y)
        if self.pos is None:
            self.pos = (tx, ty)
        # faster when far, steady when close: no jitter, no lag
        dist = abs(tx - self.pos[0]) + abs(ty - self.pos[1])
        k = 0.25 if dist < 40 else 0.5
        self.pos = (self.pos[0] + (tx - self.pos[0]) * k, self.pos[1] + (ty - self.pos[1]) * k)
        px, py = int(self.pos[0]), int(self.pos[1])
        try:
            if self.backend == "mac":
                Q = self.Q
                if not self.needs_permission:
                    ev = Q.CGEventCreateMouseEvent(None, Q.kCGEventMouseMoved, (px, py), Q.kCGMouseButtonLeft)
                    Q.CGEventPost(Q.kCGHIDEventTap, ev)
                else:
                    Q.CGWarpMouseCursorPosition((px, py))
                    Q.CGAssociateMouseAndMouseCursorPosition(True)
            elif self.backend == "win":
                self.u32.SetCursorPos(px, py)
            else:
                self.mouse.position = (px, py)
        except Exception as e:
            self.error = str(e)[:80]

    def click(self):
        if not self.backend or self.pos is None:
            return False
        px, py = int(self.pos[0]), int(self.pos[1])
        try:
            if self.backend == "mac":
                if self.needs_permission:
                    from .hotkeys import mac_trusted
                    self.needs_permission = not mac_trusted()
                    if self.needs_permission:
                        return False
                Q = self.Q
                for kind in (Q.kCGEventLeftMouseDown, Q.kCGEventLeftMouseUp):
                    Q.CGEventPost(Q.kCGHIDEventTap, Q.CGEventCreateMouseEvent(None, kind, (px, py), Q.kCGMouseButtonLeft))
            elif self.backend == "win":
                self.u32.mouse_event(0x0002, 0, 0, 0, 0)
                self.u32.mouse_event(0x0004, 0, 0, 0, 0)
            else:
                self.mouse.click(self.button)
            return True
        except Exception as e:
            self.error = str(e)[:80]
            return False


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
        elif g == "thumbs_down":
            if a.brain.pending is not None:
                a.handle("yo'q")
            self.flash = ("NO", time.time())
        elif g == "pinch":
            if self.mouse.click():
                self.flash = (t("vis_click"), time.time())
            elif self.mouse.needs_permission:
                self.flash = (t("vis_need_access"), time.time())
                if not getattr(self, "_asked_access", False):
                    self._asked_access = True
                    from .hotkeys import mac_request_access
                    mac_request_access()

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
                if gesture == "point" and self.app.cfg.get("air_mouse", True):  # frozen while pinching = precise clicks
                    self.mouse.move(*hand[8])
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
        names = {"victory": "✌  LISTEN", "palm": "✋  STOP", "thumbs_up": "YES", "thumbs_down": "NO",
                 "point": "☝  CURSOR", "pinch": "CLICK", "fist": "✊"}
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
