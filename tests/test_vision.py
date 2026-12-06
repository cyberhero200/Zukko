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
