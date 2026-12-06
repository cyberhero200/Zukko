import math

from zukko.vision import GestureGate, classify


def hand(index=False, middle=False, ring=False, pinky=False, thumb="in"):
    """Synthetic 21-point hand, wrist at the bottom, fingers pointing up (y grows downward)."""
    pts = [(0.0, 0.0)] * 21
    pts[0] = (100, 300)                        # wrist
    bases = {5: 70, 9: 95, 13: 120, 17: 145}   # mcp x positions
    for mcp, x in bases.items():
        name_ext = {5: index, 9: middle, 13: ring, 17: pinky}[mcp]
        pts[mcp] = (x, 200)
        if name_ext:
            pts[mcp + 1], pts[mcp + 2], pts[mcp + 3] = (x, 160), (x, 130), (x, 100)
        else:   # curled back toward the palm
            pts[mcp + 1], pts[mcp + 2], pts[mcp + 3] = (x, 175), (x + 4, 205), (x + 2, 225)
    if thumb == "in":
        pts[1], pts[2], pts[3], pts[4] = (85, 270), (78, 245), (75, 228), (80, 215)
    elif thumb == "out":
        pts[1], pts[2], pts[3], pts[4] = (75, 275), (50, 255), (30, 240), (10, 225)
    elif thumb == "up":
        pts[1], pts[2], pts[3], pts[4] = (80, 270), (70, 220), (65, 170), (62, 120)
    elif thumb == "down":
        pts[0] = (100, 150)
        pts[1], pts[2], pts[3], pts[4] = (80, 180), (70, 230), (65, 280), (62, 330)
    elif thumb == "pinch":
        pts[1], pts[2], pts[3], pts[4] = (80, 270), (70, 230), (68, 125), (70, 102)
    return pts


def test_gestures():
    assert classify(hand(True, True, True, True, "out")) == "palm"
    assert classify(hand(True, True, thumb="in")) == "victory"
    assert classify(hand(True, thumb="in")) == "point"
    assert classify(hand(thumb="in")) == "fist"
    assert classify(hand(thumb="up")) == "thumbs_up"
    assert classify(hand(True, thumb="pinch")) == "pinch"
    assert classify([]) == ""


def test_gesture_gate_needs_hold_and_cooldown():
    g = GestureGate(cooldown=1.5)
    assert g.update("palm", 0.0) is None
    assert g.update("palm", 0.3) is None
    assert g.update("palm", 0.8) == "palm"
    assert g.update("palm", 1.0) is None          # cooldown
    assert g.update("point", 1.1) is None         # point never fires an action
    assert g.update("point", 5.0) is None


# --- air mouse ------------------------------------------------------------------------------
from zukko.vision import Pointer, SwipeDetector


class FakeMouse:
    sw, sh = 1000, 800

    def __init__(self):
        self.pos, self.log, self.needs_permission = None, [], False

    def move_to(self, x, y, dragging=False):
        self.pos = (x, y)
        self.log.append(("drag" if dragging else "move", round(x), round(y)))

    def click(self):
        self.log.append(("click",) + tuple(round(v) for v in self.pos))
        return 1

    def down(self):
        self.log.append(("down",))
        return True

    def up(self):
        self.log.append(("up",))
        return True

    def right_click(self):
        self.log.append(("right",))
        return True

    def scroll(self, dy, dx=0, phase=None):
        if phase == "end":
            self.log.append(("end",))
        elif abs(dx) > abs(dy):
            self.log.append(("hscroll", dx > 0, phase))
        else:
            self.log.append(("scroll", dy > 0))


def nhand(kx=0.5, ky=0.5, pinch=0.9):
    """Normalized hand: knuckle (5) at kx,ky; thumb-index gap = pinch * palm size (0.1)."""
    p = [(kx, ky)] * 21
    p[0] = (kx, ky + 0.1)             # wrist → palm size 0.1 (lm9 ≈ knuckle)
    p[9] = (kx + 0.0, ky)
    p[5] = (kx, ky)
    p[8] = (kx, ky - 0.08)            # index tip
    p[4] = (kx, ky - 0.08 + pinch * 0.1)
    p[12] = (kx + 0.2, ky)            # middle tip far away
    return p


def test_pinch_clicks_where_the_cursor_was_before_the_fingers_moved():
    m = FakeMouse()
    ptr = Pointer(m)
    t = 0.0
    for i in range(20):               # hold the hand still on a small button
        ptr.update(nhand(0.5, 0.45), "point", t)
        t += 0.033
    target = m.pos
    # while pinching, the hand drifts a little (that used to move the cursor off the button)
    for i, (gap, dx) in enumerate(((0.45, 0.004), (0.33, 0.008), (0.2, 0.012), (0.18, 0.012), (0.6, 0.012))):
        ptr.update(nhand(0.5 + dx, 0.45, gap), "", t)
        t += 0.05
    clicks = [e for e in m.log if e[0] == "click"]
    assert len(clicks) == 1
    assert abs(clicks[0][1] - target[0]) <= 3 and abs(clicks[0][2] - target[1]) <= 3


def test_pinch_and_hold_drags():
    m = FakeMouse()
    ptr = Pointer(m)
    t = 0.0
    ptr.update(nhand(0.4, 0.45), "point", t)
    for i in range(20):
        t += 0.05
        ptr.update(nhand(0.4 + i * 0.01, 0.45, 0.15), "pinch", t)
    ptr.update(nhand(0.6, 0.45, 0.8), "point", t + 0.05)
    kinds = [e[0] for e in m.log]
    assert "down" in kinds and "drag" in kinds and kinds[-1] == "up" and "click" not in kinds


def test_three_fingers_scroll_and_hand_lost_releases():
    m = FakeMouse()
    ptr = Pointer(m)
    ptr.update(nhand(0.5, 0.6), "three", 0.0)
    ptr.update(nhand(0.5, 0.5), "three", 0.05)
    assert ("scroll", True) in m.log
    ptr.state = "drag"
    ptr.lost()
    assert ("up",) in m.log and m.log[-1] == ("end",)


def test_swipe():
    sw = SwipeDetector()
    assert sw.update("palm", 0.3, 0.0) is None
    sw.update("palm", 0.42, 0.1)
    assert sw.update("palm", 0.6, 0.2) == "right"
    assert sw.update("palm", 0.2, 0.3) is None      # cooldown


def test_two_finger_sideways_swipe_like_a_trackpad():
    m = FakeMouse()
    ptr = Pointer(m)
    ptr.update(nhand(0.5, 0.5), "victory", 0.0)
    ptr.update(nhand(0.5, 0.5), "victory", 0.05)      # still: no scroll (that's "listen")
    assert not any(e[0].endswith("scroll") for e in m.log)
    ptr.update(nhand(0.45, 0.5), "victory", 0.1)      # move left → swipe left (Telegram reply)
    ptr.update(nhand(0.40, 0.5), "victory", 0.15)
    ptr.update(nhand(0.40, 0.5), "point", 0.2)        # fingers change: gesture ends
    h = [e for e in m.log if e[0] == "hscroll"]
    assert h and h[0][1] is False and h[0][2] == "begin" and ("end",) in m.log
