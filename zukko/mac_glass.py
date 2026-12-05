"""Real macOS frosted glass (NSVisualEffectView) behind Zukko's orb and card.

Tk can't blur what's behind a window, but macOS can. We find the orb's NSWindow
and put rounded visual-effect views behind Tk's (transparent) drawing.
Everything is optional: if PyObjC/AppKit is missing or anything fails, the orb
simply draws its own glass-style shapes instead.
"""

from __future__ import annotations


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

    def set_shapes(self, shapes):
        """shapes: [(x, y, w, h, radius)] in Tk window coordinates (top-left origin)."""
        from AppKit import NSAppearance, NSMakeRect, NSVisualEffectView
        content = self.win.contentView()
        frame_view = content.superview() or content
        height = content.frame().size.height
        while len(self.views) < len(shapes):
            v = NSVisualEffectView.alloc().initWithFrame_(NSMakeRect(0, 0, 10, 10))
            v.setMaterial_(13)        # NSVisualEffectMaterialHUDWindow
            v.setBlendingMode_(0)     # behind window
            v.setState_(1)            # always active
            try:
                v.setAppearance_(NSAppearance.appearanceNamed_("NSAppearanceNameVibrantDark"))
            except Exception:
                pass
            v.setWantsLayer_(True)
            frame_view.addSubview_positioned_relativeTo_(v, -1, content)  # NSWindowBelow Tk's view
            self.views.append(v)
        for i, v in enumerate(self.views):
            if i < len(shapes):
                x, y, w, h, r = shapes[i]
                v.setFrame_(NSMakeRect(x, height - y - h, w, h))
                v.layer().setCornerRadius_(r)
                v.layer().setMasksToBounds_(True)
                v.setHidden_(False)
            else:
                v.setHidden_(True)
        self.win.invalidateShadow()
