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

    def __init__(self, start=(300.0, 300.0)):
        self.pos, self.log, self.needs_permission = start, [], False

    def current(self):
        return self.pos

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

    def scroll_step(self, n):
        self.log.append(("step", n))
        return True

    def swipe(self, side):
        self.log.append(("swipe", side))
        return True


def nhand(kx=0.5, ky=0.5, pinch=0.9):
    """Normalized hand: knuckle (5) at kx,ky; thumb-index gap = pinch * palm size (0.1)."""
    p = [(kx, ky)] * 21
    p[0] = (kx, ky + 0.1)
    p[9] = (kx, ky)
    p[5] = (kx, ky)
    p[8] = (kx, ky - 0.08)
    p[4] = (kx, ky - 0.08 + pinch * 0.1)
    p[12] = (kx + 0.2, ky)
    return p


def test_cursor_starts_where_it_is_and_never_jumps():
    m = FakeMouse(start=(300.0, 300.0))
    ptr = Pointer(m)
    ptr.update(nhand(0.9, 0.9), "point", 0.0)       # hand appears far in a corner of the picture
    ptr.update(nhand(0.9, 0.9), "point", 0.033)
    assert m.pos == (300.0, 300.0)                   # cursor did not jump anywhere
    for i in range(1, 6):                            # small move right → small cursor move right
        ptr.update(nhand(0.9 + i * 0.004, 0.9), "point", 0.033 * (i + 1))
    assert 300 < m.pos[0] < 420 and abs(m.pos[1] - 300) < 15


def test_lift_and_point_again_continues_from_the_same_place():
    m = FakeMouse()
    ptr = Pointer(m)
    for i in range(6):
        ptr.update(nhand(0.5 + i * 0.01, 0.5), "point", i * 0.033)
    here = m.pos
    ptr.update(nhand(0.2, 0.2), "palm", 0.3)        # not pointing: clutch
    ptr.update(nhand(0.2, 0.2), "point", 0.4)       # point again somewhere else
    ptr.update(nhand(0.2, 0.2), "point", 0.43)
    assert m.pos == here


def test_pinch_clicks_where_the_cursor_was_before_the_fingers_moved():
    m = FakeMouse()
    ptr = Pointer(m)
    t = 0.0
    for i in range(20):
        ptr.update(nhand(0.5, 0.45), "point", t)
        t += 0.033
    target = m.pos
    for gap, dx in ((0.45, 0.004), (0.33, 0.008), (0.2, 0.012), (0.18, 0.012), (0.6, 0.012)):
        ptr.update(nhand(0.5 + dx, 0.45, gap), "point", t)
        t += 0.05
    clicks = [e for e in m.log if e[0] == "click"]
    assert len(clicks) == 1
    assert abs(clicks[0][1] - target[0]) <= 3 and abs(clicks[0][2] - target[1]) <= 3


def test_no_click_when_a_hand_just_appears_pinched():
    m = FakeMouse()
    ptr = Pointer(m)
    ptr.update(nhand(0.5, 0.5, 0.1), "pinch", 0.0)
    ptr.update(nhand(0.5, 0.5, 0.1), "pinch", 0.05)
    ptr.update(nhand(0.5, 0.5, 0.9), "point", 0.1)
    assert not any(e[0] == "click" for e in m.log)


def test_pinch_and_hold_drags():
    m = FakeMouse()
    ptr = Pointer(m)
    t = 0.0
    for i in range(6):
        ptr.update(nhand(0.4, 0.45), "point", t)
        t += 0.033
    for i in range(20):
        t += 0.05
        ptr.update(nhand(0.4 + i * 0.01, 0.45, 0.15), "pinch", t)
    ptr.update(nhand(0.6, 0.45, 0.8), "point", t + 0.05)
    kinds = [e[0] for e in m.log]
    assert "down" in kinds and "drag" in kinds and "up" in kinds and "click" not in kinds


def test_one_flick_is_one_scroll_step():
    m = FakeMouse()
    ptr = Pointer(m)
    ys = [0.6, 0.58, 0.54, 0.5, 0.48, 0.52, 0.57, 0.6, 0.6]   # up and back once
    for i, y in enumerate(ys):
        ptr.update(nhand(0.5, y), "three", i * 0.04)
    assert [e for e in m.log if e[0] == "step"] == [("step", 1)]
    for i, y in enumerate([0.54, 0.49, 0.6]):                  # second flick → second step
        ptr.update(nhand(0.5, y), "three", 1 + i * 0.04)
    assert [e for e in m.log if e[0] == "step"] == [("step", 1), ("step", 1)]


def test_two_finger_sideways_flick_is_one_swipe():
    m = FakeMouse()
    ptr = Pointer(m)
    for i, x in enumerate([0.5, 0.47, 0.42, 0.40, 0.45, 0.5]):
        ptr.update(nhand(x, 0.5), "victory", i * 0.04)
    assert [e for e in m.log if e[0] == "swipe"] == [("swipe", "left")]
    assert ptr.scrolling()


def test_hand_lost_releases_drag():
    m = FakeMouse()
    ptr = Pointer(m)
    ptr.state = "drag"
    ptr.lost()
    assert m.log[-1] == ("up",)


def test_swipe():
    sw = SwipeDetector()
    assert sw.update("palm", 0.3, 0.0) is None
    sw.update("palm", 0.42, 0.1)
    assert sw.update("palm", 0.6, 0.2) == "right"
    assert sw.update("palm", 0.2, 0.3) is None
