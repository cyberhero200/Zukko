"""Zukko OS — the JARVIS-style side panel of the main window.

Panels: core status · system · activity log · memory · permissions + STOP.
Updates only while visible and only every few seconds, so it stays light
on old computers.
"""

from __future__ import annotations

import math
import time
import tkinter as tk

from . import config, tools
from .i18n import t
from .widgets import C, FlatButton, Toggle, draw_mark, progress_bar, round_rect


class Panel(tk.Frame):
    def __init__(self, parent, title):
        super().__init__(parent, bg=C["bg"])
        self.cv = tk.Canvas(self, bg=C["bg"], highlightthickness=0, height=10)
        self.inner = tk.Frame(self, bg=C["panel"], padx=14, pady=10)
        tk.Label(self.inner, text=title.upper(), font=("Segoe UI", 9, "bold"), fg=C["accent"], bg=C["panel"]).pack(anchor="w")
        self.inner.pack(fill="both", expand=True, padx=1, pady=1)
        self.configure(highlightthickness=1, highlightbackground=C["line"])


class Dashboard(tk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, bg=C["bg"], width=330)
        self.app = app
        self.cfg = app.cfg
        self.pack_propagate(False)
        self._log_queue = []
        self.t0 = time.time()
        # scrollable column (fits small screens of old laptops)
        self.scroll = tk.Canvas(self, bg=C["bg"], highlightthickness=0, bd=0, width=318)
        self.scroll.pack(fill="both", expand=True)
        body = tk.Frame(self.scroll, bg=C["bg"])
        self._win = self.scroll.create_window(0, 0, window=body, anchor="nw", width=318)
        body.bind("<Configure>", lambda e: self.scroll.configure(scrollregion=self.scroll.bbox("all")))
        for seq in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
            self.scroll.bind_all(seq, self._wheel, add="+")
        self.body = body

        # Core
        core = Panel(body, t("os_core"))
        core.pack(fill="x", pady=(0, 8))
        row = tk.Frame(core.inner, bg=C["panel"])
        row.pack(fill="x", pady=(6, 0))
        self.core = tk.Canvas(row, width=76, height=76, bg=C["panel"], highlightthickness=0)
        self.core.pack(side="left")
        info = tk.Frame(row, bg=C["panel"])
        info.pack(side="left", padx=12)
        self.state_lbl = tk.Label(info, text="", font=("Segoe UI", 15, "bold"), fg=C["text"], bg=C["panel"])
        self.state_lbl.pack(anchor="w")
        self.sub_lbl = tk.Label(info, text="", font=("Segoe UI", 9), fg=C["muted"], bg=C["panel"], justify="left")
        self.sub_lbl.pack(anchor="w")

        # System
        sysp = Panel(body, t("os_system"))
        sysp.pack(fill="x", pady=(0, 8))
        self.bars = {}
        for key in ("cpu", "ram", "disk", "battery"):
            r = tk.Frame(sysp.inner, bg=C["panel"])
            r.pack(fill="x", pady=2)
            tk.Label(r, text=t("os_" + key), width=8, anchor="w", font=("Segoe UI", 9), fg=C["muted"], bg=C["panel"]).pack(side="left")
            bar = progress_bar(r, width=170, height=8)
            bar.pack(side="left", padx=4)
            val = tk.Label(r, text="—", width=6, anchor="e", font=("Segoe UI", 9, "bold"), fg=C["text"], bg=C["panel"])
            val.pack(side="left")
            self.bars[key] = (bar, val)

        # Permissions + STOP
        perm = Panel(body, t("os_permissions"))
        perm.pack(fill="x", pady=(0, 8))
        self.toggles = {}
        perms = self.cfg.setdefault("permissions", {})
        for key in ("files", "screen", "system", "dry_run"):
            r = tk.Frame(perm.inner, bg=C["panel"])
            r.pack(fill="x", pady=2)
            tk.Label(r, text=t("os_perm_" + key), font=("Segoe UI", 10), fg=C["text"], bg=C["panel"]).pack(side="left")
            default = key != "dry_run"
            tg = Toggle(r, perms.get(key, default), command=lambda v, k=key: self._set_perm(k, v))
            tg.pack(side="right")
            self.toggles[key] = tg
        FlatButton(perm.inner, "■  " + t("os_stop"), self.app.emergency_stop, kind="danger",
                   font=("Segoe UI", 11, "bold"), radius=12, padx=86).pack(anchor="w", pady=(10, 2))

        # Memory
        mem = Panel(body, t("os_memory"))
        mem.pack(fill="x", pady=(0, 8))
        self.mem_box = tk.Frame(mem.inner, bg=C["panel"])
        self.mem_box.pack(fill="x", pady=(4, 0))
        btns = tk.Frame(mem.inner, bg=C["panel"])
        btns.pack(fill="x", pady=(6, 0))
        FlatButton(btns, t("os_mem_export"), self._export_memory, kind="secondary", font=("Segoe UI", 9, "bold"),
                   padx=10, pady=4).pack(side="left")
        FlatButton(btns, t("os_mem_clear"), self._clear_memory, kind="ghost", font=("Segoe UI", 9, "bold"),
                   padx=10, pady=4).pack(side="right")

        # Activity log
        logp = Panel(body, t("os_log"))
        logp.pack(fill="x")
        self.log = tk.Text(logp.inner, height=6, bg=C["panel"], fg=C["muted"], font=("Menlo", 9), bd=0,
                           highlightthickness=0, wrap="none", state="disabled")
        self.log.tag_configure("ok", foreground=C["accent"])
        self.log.tag_configure("bad", foreground=C["gold"])
        self.log.pack(fill="both", expand=True, pady=(4, 0))
        for entry in tools.recent_audit(12):
            self._add_log(entry)
        tools.on_audit(lambda e: self._log_queue.append(e))

        self.refresh_memory()
        self._tick()
        self._system()

    def _wheel(self, e):
        w = self.scroll.winfo_containing(e.x_root, e.y_root)
        while w is not None and w is not self:
            w = getattr(w, "master", None)
        if w is None:
            return
        num = getattr(e, "num", None)
        delta = -1 if num == 4 else 1 if num == 5 else (-1 if e.delta > 0 else 1)
        self.scroll.yview_scroll(delta, "units")

    # --- updates -------------------------------------------------------------------------
    def _visible(self) -> bool:
        try:
            return bool(self.winfo_viewable())
        except tk.TclError:
            return False

    def _tick(self):
        try:
            while self._log_queue:
                self._add_log(self._log_queue.pop(0))
            if self._visible():
                self._draw_core()
        except tk.TclError:
            return
        self.after(80, self._tick)

    def _draw_core(self):
        cv, now = self.core, time.time()
        state = self.app.assistant.state()
        cv.delete("all")
        cx = cy = 38
        color = {"idle": C["accent"], "listening": C["accent"], "thinking": C["gold"], "speaking": C["gold"]}[state]
        pulse = (math.sin(now * (6 if state != "idle" else 1.6)) + 1) / 2
        for i, r in enumerate((34, 28)):
            rr = r + (pulse * 2 if i == 0 else 0)
            cv.create_oval(cx - rr, cy - rr, cx + rr, cy + rr, outline=color if i == 0 else C["line"], width=2 if i == 0 else 1)
        if state == "thinking":
            a = (now * 300) % 360
            cv.create_arc(cx - 34, cy - 34, cx + 34, cy + 34, start=a, extent=90, style="arc", outline=C["gold"], width=3)
        cv.create_oval(cx - 22, cy - 22, cx + 22, cy + 22, fill=C["bot"], outline="")
        draw_mark(cv, cx, cy + 1, 26)
        self.state_lbl.configure(text=t("os_state_" + state))
        ai = self.app.assistant.brain.ai
        brain = ai.brain if ai.enabled else t("os_offline_brain")
        mic = t("os_mic_on") if self.app.assistant.listener else t("os_mic_off")
        up = int(now - self.t0)
        self.sub_lbl.configure(text="%s · %s\n%s %02d:%02d" % (mic, brain, t("os_uptime"), up // 3600, (up // 60) % 60))

    def _system(self):
        try:
            if self._visible():
                self._read_system()
        except tk.TclError:
            return
        except Exception:
            pass
        self.after(4000, self._system)

    def _read_system(self):
        try:
            import psutil
        except Exception:
            psutil = None
        vals = {}
        if psutil:
            vals["cpu"] = psutil.cpu_percent(interval=None)
            vals["ram"] = psutil.virtual_memory().percent
            vals["disk"] = psutil.disk_usage(str(config.Path.home())).percent
            b = psutil.sensors_battery() if hasattr(psutil, "sensors_battery") else None
            if b:
                vals["battery"] = b.percent
        for key, (bar, lbl) in self.bars.items():
            v = vals.get(key)
            bar.set_value((v or 0) / 100.0)
            lbl.configure(text=("%d%%" % v) if v is not None else "—")

    def _add_log(self, e):
        line = "%s %s %s\n" % (e.get("time", "")[11:19], e.get("tool", ""), e.get("outcome", ""))
        self.log.configure(state="normal")
        self.log.insert("end", line, "ok" if e.get("outcome") == "ok" else "bad")
        lines = int(self.log.index("end-1c").split(".")[0])
        if lines > 80:
            self.log.delete("1.0", "%d.0" % (lines - 80))
        self.log.configure(state="disabled")
        self.log.see("end")

    # --- memory ------------------------------------------------------------------------------
    def refresh_memory(self):
        for w in self.mem_box.winfo_children():
            w.destroy()
        mem = self.app.assistant.brain.memory
        items = ([("name", t("mem_name", user=mem.name))] if mem.name else []) + [("fact", f) for f in mem.data["facts"][-5:]]
        if not items:
            tk.Label(self.mem_box, text=t("mem_empty"), font=("Segoe UI", 9), fg=C["muted"], bg=C["panel"],
                     wraplength=280, justify="left").pack(anchor="w")
        for kind, text in items:
            r = tk.Frame(self.mem_box, bg=C["panel"])
            r.pack(fill="x", pady=1)
            tk.Label(r, text="• " + text[:44], font=("Segoe UI", 9), fg=C["text"], bg=C["panel"], anchor="w").pack(side="left")
            FlatButton(r, "×", lambda k=kind, x=text: self._forget(k, x), kind="ghost", font=("Segoe UI", 10, "bold"),
                       padx=4, pady=0).pack(side="right")

    def _forget(self, kind, text):
        mem = self.app.assistant.brain.memory
        if kind == "name":
            mem.data["name"] = ""
            mem.save()
        else:
            mem.data["facts"] = [f for f in mem.data["facts"] if f != text]
            mem.save()
        tools.audit("memory", "forget")
        self.refresh_memory()

    def _clear_memory(self):
        self.app.assistant.brain.memory.forget("hammasini")
        tools.audit("memory", "clear")
        self.refresh_memory()

    def _export_memory(self):
        import json
        from pathlib import Path
        target = Path.home() / "Desktop" / "zukko-xotira.json"
        if not target.parent.exists():
            target = config.DATA_DIR / "zukko-xotira.json"
        try:
            target.write_text(json.dumps(self.app.assistant.brain.memory.data, ensure_ascii=False, indent=2), encoding="utf-8")
            self.app.add("bot", t("os_mem_exported", path=str(target)))
        except OSError as e:
            self.app.add("bot", t("error", e=e))

    # --- permissions -----------------------------------------------------------------------------
    def _set_perm(self, key, value):
        self.cfg.setdefault("permissions", {})[key] = bool(value)
        config.save(self.cfg)
        tools.audit("permission", "on" if value else "off", key)
