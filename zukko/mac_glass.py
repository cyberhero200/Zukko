"""Real macOS frosted glass (NSVisualEffectView) behind Zukko's orb and card.

Tk can't blur what's behind a window, but macOS can. We find the orb's NSWindow
and put rounded visual-effect views behind Tk's (transparent) drawing.
Everything is optional: if PyObjC/AppKit is missing or anything fails, the orb
simply draws its own glass-style shapes instead.
"""

from __future__ import annotations


CLEAR = "systemTransparent"     # Tk colour that lets the glass show through (macOS only)


def glass_class():
    """macOS 26+ Liquid Glass (NSGlassEffectView), else None."""
    try:
        import objc
        return objc.lookUpClass("NSGlassEffectView")
    except Exception:
        return None


def make_view(frame, radius=0.0, material=13):
    """A Liquid Glass view on macOS 26+, otherwise classic frosted glass (NSVisualEffectView)."""
    from AppKit import NSAppearance, NSVisualEffectView
    cls = glass_class()
    if cls is not None:
        v = cls.alloc().initWithFrame_(frame)
        for sel, arg in (("setCornerRadius_", float(radius)),):
            try:
                getattr(v, sel)(arg)
            except Exception:
                pass
    else:
        v = NSVisualEffectView.alloc().initWithFrame_(frame)
        v.setMaterial_(material)   # 13 HUD window, 7 sidebar
        v.setBlendingMode_(0)      # blur what is behind the window
        v.setState_(1)             # always active
        v.setWantsLayer_(True)
        if radius:
            v.layer().setCornerRadius_(radius)
            v.layer().setMasksToBounds_(True)
    try:
        v.setAppearance_(NSAppearance.appearanceNamed_("NSAppearanceNameDarkAqua"))
    except Exception:
        pass
    return v


def _find_window(toplevel, marker):
    from AppKit import NSApp
    old = toplevel.title()
    toplevel.title(marker)
    toplevel.update_idletasks()
    toplevel.update()
    found = None
    for w in NSApp.windows():
        try:
            if str(w.title()) == marker:
                found = w
                break
        except Exception:
            continue
    toplevel.title(old)
    return found


class WindowGlass:
    """Liquid Glass behind a whole Tk window. Widgets whose background is CLEAR show it;
    everything else stays solid. Raises if anything is unavailable (callers fall back)."""

    def __init__(self, toplevel, marker="zukko-glass-window"):
        from AppKit import NSAppearance, NSColor
        toplevel.wm_attributes("-transparent", True)
        toplevel.configure(bg=CLEAR)
        self.win = _find_window(toplevel, marker)
        if self.win is None:
            raise RuntimeError("window not found")
        self.win.setOpaque_(False)
        self.win.setBackgroundColor_(NSColor.clearColor())
        try:
            self.win.setAppearance_(NSAppearance.appearanceNamed_("NSAppearanceNameDarkAqua"))
        except Exception:
            pass
        content = self.win.contentView()
        frame_view = content.superview() or content
        self.view = make_view(content.frame(), 0, material=7)
        self.view.setAutoresizingMask_(18)        # width + height sizable
        frame_view.addSubview_positioned_relativeTo_(self.view, -1, content)   # below Tk's drawing
        self.win.invalidateShadow()


class MacGlass:
    def __init__(self, toplevel, marker: str):
        from AppKit import NSApp, NSColor  # noqa: F401  (raises if PyObjC is missing)
        toplevel.update_idletasks()
        toplevel.update()
        self.win = None
        for w in NSApp.windows():
            try:
                if str(w.title()) == marker:
                    self.win = w
                    break
            except Exception:
                continue
        if self.win is None:
            raise RuntimeError("orb window not found")
        self.win.setOpaque_(False)
        self.win.setBackgroundColor_(NSColor.clearColor())
        self.win.setHasShadow_(True)
        self.views = []
        self.tint = None      # optional NSColor laid over Liquid Glass (darker glass = more readable text)

    def set_shapes(self, shapes):
        """shapes: [(x, y, w, h, radius)] in Tk window coordinates (top-left origin)."""
        from AppKit import NSMakeRect
        content = self.win.contentView()
        frame_view = content.superview() or content
        height = content.frame().size.height
        while len(self.views) < len(shapes):
            v = make_view(NSMakeRect(0, 0, 10, 10), 12)
            v.setWantsLayer_(True)
            if self.tint is not None:
                try:
                    v.setTintColor_(self.tint)
                except Exception:
                    pass
            frame_view.addSubview_positioned_relativeTo_(v, -1, content)  # NSWindowBelow Tk's view
            self.views.append(v)
        for i, v in enumerate(self.views):
            if i < len(shapes):
                x, y, w, h, r = shapes[i]
                v.setFrame_(NSMakeRect(x, height - y - h, w, h))
                try:
                    v.setCornerRadius_(float(r))          # Liquid Glass view
                except Exception:
                    v.layer().setCornerRadius_(r)
                    v.layer().setMasksToBounds_(True)
                v.setHidden_(False)
            else:
                v.setHidden_(True)
        self.win.invalidateShadow()
