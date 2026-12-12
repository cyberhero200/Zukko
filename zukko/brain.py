"""Turns what you said into an answer (and an action)."""

from __future__ import annotations

import re
import time

from dataclasses import dataclass

from . import NAME, intents
from .i18n import t
from .llm import AI
from .memory import Memory
from .skills import Skills, notify_os


@dataclass
class Reply:
    text: str
    exit: bool = False      # close the app
    sleep: bool = False     # stop listening until the wake word / button
    silent: bool = False    # do not speak (e.g. "stop")
    update: bool = False    # UI should check for updates
    settings: bool = False  # UI should open the settings window
    vision: str = ""        # "on" / "off": Zukko Vision camera mode
    dictate: bool = False   # start dictation into the focused app
    feedback: bool = False  # open a prefilled GitHub issue
    point: tuple = ()       # (fx, fy, label): ring this spot on the screen
    path: str = ""          # a file Zukko just made: the notch shows an "Open" button
    quiet: bool = False     # show the answer but don't speak it (meetings)


# Intents whose skill takes no arguments.
_SIMPLE = {"time", "date", "joke", "coin", "dice", "screenshot", "lock", "pc_sleep",
           "notes_read", "notes_clear", "battery", "recent_files"}


def _routine_label(r):
    if r.get("kind") == "interval":
        every = r["every"] // 60
        return t("rt_every", m=every, ask=r["ask"])
    return t("rt_" + r.get("kind", "daily"), at=r.get("at", ""), ask=r["ask"])


class Brain:
    def __init__(self, cfg: dict, notify=None):
        self.cfg = cfg
        self.skills = Skills(cfg, notify)
        self.memory = Memory()
        self.ai = AI(cfg, memory=self.memory)
        self.skills.ai = self.ai
        self.cancelled = False
        self.on_progress = None   # UI callback(step, total, label)
        self.pending = None  # intent waiting for "yes"
        from .context import Context
        self.ctx = Context()  # what Zukko just showed: "ikkinchisini och", "Google'da shuni och"
        self.on_file = None   # UI callback(path) when Studio saved a document
        self.on_meeting = None  # assistant callback(action) → Reply for Meeting Copilot

    @property
    def name(self) -> str:
        return self.cfg.get("name", NAME)

    def handle(self, text: str) -> Reply:
        if not getattr(self, "_depth", 0):
            self._current_text = text
        self._depth = getattr(self, "_depth", 0) + 1
        try:
            reply = self._handle_inner(text)
            if self._depth == 1 and reply.text == t("unknown") and not self.ai.enabled and not getattr(reply, "_repeat", False):
                guess = self._did_you_mean(text)
                if guess:
                    self.pending = ("intent", intents.parse(guess))
                    reply = Reply(t("did_you_mean", p=guess))
            if self._depth == 1 and reply.text and not reply.silent:
                self.last_answer = reply.text
            if self._depth == 1 and intents.parse(text).name == "unknown":
                # a question for the AI: that's now "what we're talking about" ("Google'da shuni och")
                topic = re.sub(r"\b(nima|kim|qanday|qachon|qayerda|haqida|ayt\w*|tushuntir\w*|what|who|how|is|about|tell me)\b",
                               " ", intents.normalize(text))
                self.ctx.set_topic(" ".join(topic.split())[:80])
            return reply
        finally:
            self._depth -= 1

    def _handle_inner(self, text: str) -> Reply:
        self.cancelled = False
        if self.pending is not None:
            pending, self.pending = self.pending, None
            if intents.is_yes(text):
                if isinstance(pending, tuple) and pending[0] == "agent":
                    return self._agent_result(self._agent().run(pending[1], approved_step=pending[2]))
                if isinstance(pending, tuple) and pending[0] == "plan":
                    return self._run_plan(pending[1], pending[2], approved=True)
                if isinstance(pending, tuple) and pending[0] == "intent":
                    return self._run(pending[1])
                if isinstance(pending, tuple) and pending[0] == "plan_reminder":
                    return self._plan_reminder(pending[1])
                if isinstance(pending, tuple) and pending[0] == "tg_send":
                    return self._tg_send_now(*pending[1:])
                return self._tool(pending.name, lambda: getattr(self.skills, pending.name)(), confirmed=True)
            if len(intents.normalize(text).split()) > 2 and not re.search(
                    r"^(yo'q|yoq|kerak emas|bekor|no|nope|don't|cancel)\b", intents.normalize(text)):
                pass    # a new command instead of an answer: drop the question and do the new thing
            else:
                return Reply(t("cancelled"))

        from . import meeting as _meeting
        mt = _meeting.parse(text)
        if mt and self.on_meeting:
            return self.on_meeting(mt)
        from .context import parse_followup
        self._sync_files()
        follow = parse_followup(text)
        if follow and (self.ctx.items or self.skills.last_files):
            return self._open_item(follow[1] if follow[0] == "open" else 0)
        power_reply = self._power(text)
        if power_reply:
            return power_reply
        made = self._planner(text) or self._telegram(text) or self._studio(text)
        if made:
            return made
        multi = self._multi(text)
        if multi:
            return multi
        it = intents.parse(text)
        opened = self._open_installed(text, it)
        if opened:
            return opened
        wants_agent = it.name in ("unknown", "open_unknown", "web_search")
        if wants_agent and self.ai.enabled and self.cfg.get("ai", {}).get("agent", True):
            try:
                return self._agent_result(self._agent().start(text))
            except Exception as e:  # never crash on a bad model reply
                from . import tools
                tools.audit("agent", "error", type(e).__name__)
        if it.name in ("unknown", "open_unknown") and self.ai.enabled:
            routed = self.ai.route(text)
            if routed and routed[0] == "intent":
                args = dict(routed[2])
                if routed[1] in ("shutdown", "restart"):
                    args["needs_confirm"] = True
                it = intents.Intent(routed[1], args)
                if routed[1] not in ("shutdown", "restart"):
                    self._learn_plan([{"intent": routed[1], "args": args}])
            elif routed and routed[0] == "plan":
                return self._run_plan(routed[1], text)
            elif routed and routed[0] == "answer":
                return Reply(routed[1])
        return self._run(it)

    # --- Studio: plans, essays, tests, letters, homework check ---------------------------------
    def _studio(self, text):
        from . import studio
        req = studio.parse(text)
        if not req:
            return None
        kind = req["kind"]
        ai_on = self.ai.enabled
        if kind == "explain":
            if not ai_on:
                return None          # the normal flow answers what it can
            try:
                answer = self.ai.complete(self.ai.brain, [{"role": "user", "content": studio.user_prompt(req)}],
                                          studio.system_prompt(req["en"]), max_tokens=900, timeout=90)
                return Reply(re.sub(r"^#+\s*", "", answer, flags=re.M).replace("**", ""))
            except Exception as e:
                return Reply(t("ai_failed", p=self.ai.brain, e=str(e)[:100]))
        extra = ""
        if kind == "check":
            extra = self._work_to_check()
            if not extra.strip():
                return Reply(t("studio_check_how"))
        if not ai_on and kind != "plan":
            return Reply(t("studio_need_ai"))
        label = t("studio_k_" + kind)
        if not ai_on:   # offline study plan skeleton
            return self._studio_finish(req, studio.offline_plan(req), label)

        def work():
            try:
                md = self.ai.complete(self.ai.brain, [{"role": "user", "content": studio.user_prompt(req, extra)}],
                                      studio.system_prompt(req["en"]), max_tokens=3500 if kind == "plan" else 2200,
                                      timeout=240)
                if not md or len(md) < 40:
                    raise ValueError("empty answer")
                reply = self._studio_finish(req, md, label)
            except Exception as e:
                if kind == "plan":
                    reply = self._studio_finish(req, studio.offline_plan(req), label)
                else:
                    reply = Reply(t("ai_failed", p=self.ai.brain, e=str(e)[:100]))
            if reply.path and self.on_file:
                self.on_file(reply.path)
            self.skills.notify(reply.text)

        import threading
        threading.Thread(target=work, daemon=True).start()
        return Reply(t("studio_started", what=label))

    def _studio_finish(self, req, md, label) -> Reply:
        from . import studio
        path, title = studio.save(md, req.get("topic") or label)
        self.skills.last_files = [str(path)]
        self.ctx.remember("files", [(title, str(path))], title)
        studio.open_path(path)
        text = t("studio_done", what=label, title=title)
        if req["kind"] == "plan" and studio.track_plan(title, md, path):
            self.pending = ("plan_reminder", self.cfg.get("plan_reminder_at", "09:00"))
            text += " " + t("studio_plan_remind", at=self.cfg.get("plan_reminder_at", "09:00"))
        return Reply(text, path=str(path))

    def _work_to_check(self) -> str:
        """The homework to check: files selected in Finder, else the clipboard."""
        from . import docs, power, studio
        for f in power.selected_files()[:1]:
            try:
                return docs.extract(f)
            except Exception:
                continue
        return studio.read_clipboard()[:12000]

    def _plan_reminder(self, at) -> Reply:
        from . import config, routines
        rs = self.cfg.setdefault("routines", [])
        if not any(r.get("ask") == t("plan_today_cmd") for r in rs):
            rs.append(routines.new_routine({"kind": "daily", "at": at, "ask": t("plan_today_cmd")}))
            try:
                config.save(self.cfg)
            except Exception:
                pass
        return Reply(t("studio_remind_set", at=at))

    # --- Telegram ---------------------------------------------------------------------------------
    def _telegram(self, text):
        from . import telegram as tgm
        p = tgm.parse(text)
        if not p:
            return None
        tg = tgm.Telegram.get(self.cfg)
        if not tg.configured() or not tg.authorized():
            if p[0] == "send":
                tgm.open_app_with_clipboard(p[2])
                return Reply(t("tg_fallback", who=p[1]))
            return Reply(t("tg_setup"))
        try:
            if p[0] == "unread":
                items = tg.unread()
                if not items:
                    return Reply(t("tg_no_unread"))
                total = sum(n for _, n, _ in items)
                lines = ["%s (%d): %s" % (name, n, (last[:70] + "…") if len(last) > 70 else last) for name, n, last in items[:6]]
                self.ctx.remember("chats", [(name, name) for name, _, _ in items[:6]], "telegram")
                return Reply(t("tg_unread", n=total, chats=len(items)) + "\n" + "\n".join(lines))
            hits = tg.find(p[1])
            if not hits:
                return Reply(t("tg_not_found", who=p[1]))
            _score, did, name = hits[0]
            if p[0] == "read":
                msgs = tg.recent(did, 5)
                if not msgs:
                    return Reply(t("tg_empty", who=name))
                return Reply(t("tg_last", who=name) + "\n" + "\n".join("%s: %s" % m for m in msgs))
            self.pending = ("tg_send", did, name, p[2])
            other = [h[2] for h in hits[1:3] if h[0] >= hits[0][0] - 0.03 and h[2] != name]
            extra = (" " + t("tg_also", names=", ".join(other))) if other else ""
            return Reply(t("tg_confirm", who=name, text=p[2]) + extra)
        except tgm.NeedSetup:
            return Reply(t("tg_setup"))
        except Exception as e:
            return Reply(t("tg_error", e=str(e)[:120] or type(e).__name__))

    def _tg_send_now(self, did, name, text) -> Reply:
        from . import telegram as tgm
        try:
            tgm.Telegram.get(self.cfg).send(did, text)
            return Reply(t("tg_sent", who=name))
        except Exception as e:
            return Reply(t("tg_error", e=str(e)[:120] or type(e).__name__))

    # --- tasks & calendar ------------------------------------------------------------------------
    def _plan_line(self):
        from . import studio
        plan = studio.active_plan()
        if not plan:
            return ""
        day = studio.today_of(plan)
        if not day:
            return t("plan_day_rest", title=plan["title"])
        items = "; ".join(day["items"][:5])
        return t("plan_day", n=day["n"], total=len(plan["days"]), focus=day["focus"], items=items)

    @staticmethod
    def _when(item):
        import datetime as _dt
        if not item.get("date"):
            return ""
        d = _dt.date.fromisoformat(item["date"])
        delta = (d - _dt.date.today()).days
        day = t("pl_today") if delta == 0 else t("pl_tomorrow") if delta == 1 else d.strftime("%d.%m")
        return (day + " " + item["time"]) if item.get("time") else day

    def _planner(self, text):
        import datetime as _dt
        from . import planner, studio
        norm = planner._low(text)
        if re.search(r"^(bugungi (dars\w*|o'qish\w*)|bugun nima o'qishim kerak|today'?s (lesson|study)|"
                     r"what (do i|should i) study today|plan_today)\b", norm) or norm == planner._low(t("plan_today_cmd")):
            return Reply(self._plan_line() or t("plan_none"))
        if re.search(r"\b(bugungi (dars\w*|reja\w*|o'qish\w*)ni|darsni|darsimni)\s+(tugatdim|bajardim|qildim)|"
                     r"^(done for today|i finished today'?s (lesson|plan|study)|finished today'?s lesson)", norm):
            plan, day = studio.mark_today_done()
            if not plan:
                return Reply(t("plan_none"))
            if not day:
                return Reply(t("plan_day_rest", title=plan["title"]))
            return Reply(t("plan_marked", n=day["n"], done=len(plan.get("done", [])), total=len(plan["days"])))
        p = planner.parse(text)
        if not p:
            return None
        action, a = p
        if action == "add_event":
            item = planner.add(a["text"], "event", a["day"], a["hm"])
            if item.get("time") and self.cfg.get("calendar_app", True):
                import threading
                threading.Thread(target=planner.to_mac_calendar, args=(item,), daemon=True).start()
            return Reply(t("pl_event_added", what=item["text"], when=self._when(item) or t("pl_no_date")))
        if action == "add_task":
            item = planner.add(a["text"], "task", a["day"], a["hm"])
            when = self._when(item)
            return Reply(t("pl_task_added", what=item["text"]) + ((" (%s)" % when) if when else ""))
        if action in ("today", "day"):
            day = _dt.date.today() + _dt.timedelta(days=a.get("offset", 0))
            items = planner.for_day(day)
            parts = ["%s%s" % ((i["time"] + " — ") if i.get("time") else "", i["text"]) for i in items[:8]]
            head = t("pl_today_head") if not a.get("offset") else t("pl_tomorrow_head")
            out = head + (("\n• " + "\n• ".join(parts)) if parts else " " + t("pl_free"))
            if not a.get("offset"):
                line = self._plan_line()
                if line:
                    out += "\n" + line
            return Reply(out)
        if action == "tasks":
            items = planner.open_tasks()
            if not items:
                return Reply(t("pl_no_tasks"))
            lines = ["%d. %s%s" % (n, i["text"], (" (%s)" % self._when(i)) if i.get("date") else "")
                     for n, i in enumerate(items[:9], 1)]
            return Reply(t("pl_tasks_head", n=len(items)) + "\n" + "\n".join(lines))
        if action == "done":
            hit = planner.mark_done(a["ref"])
            return Reply(t("pl_done", what=hit["text"]) if hit else t("pl_done_none"))
        if action == "clear":
            return Reply(t("pl_cleared", n=planner.clear_done()))
        return None

    def _did_you_mean(self, text):
        """Closest command from the catalog for a sentence Zukko didn't get (offline, no AI)."""
        import difflib
        from .commands_catalog import CATALOG
        from .i18n import lang
        norm = intents.normalize(text)
        words = set(norm.split())
        if len(words) == 0:
            return None
        best, score = None, 0.0
        for _c, uz, en, *_ in CATALOG:
            phrase = uz if lang() == "uz" else en
            p = intents.normalize(phrase)
            pw = set(p.split())
            overlap = sum(1 for w in words if difflib.get_close_matches(w, list(pw), n=1, cutoff=0.75)) / max(len(words), len(pw))
            ratio = difflib.SequenceMatcher(None, norm, p).ratio()
            sc = max(overlap, ratio)
            if sc > score and intents.parse(phrase).name not in ("unknown", "open_unknown"):
                best, score = phrase.rstrip("?"), sc
        return best if score >= 0.55 else None

    # --- follow-ups: what Zukko just showed you ----------------------------------------------
    def _sync_files(self):
        """Folder lists, file searches etc. fill skills.last_files: make them the current list."""
        import os
        files = list(self.skills.last_files or [])
        if files and files != getattr(self, "_seen_files", None):
            self._seen_files = files
            self.ctx.remember("files", [(os.path.basename(p), p) for p in files])

    def _open_item(self, index):
        self._sync_files()
        hit = self.ctx.pick(index)
        if not hit:
            return Reply(t("ctx_nothing"))
        title, target, kind = hit
        if kind == "youtube":
            import webbrowser
            webbrowser.open("https://www.youtube.com/watch?v=%s&autoplay=1" % target)
            self.ctx.set_topic(title)
            return Reply(t("yt_playing", q=title))
        if kind == "web":
            return self._tool("open_url", lambda: self.skills.open_url(target))
        from .skills import open_path
        return self._tool("find_file", lambda: (open_path(target), t("opening", what=title))[1])

    def _listing(self, items, limit=3):
        return "; ".join("%d) %s" % (i + 1, (title if len(title) < 60 else title[:57] + "…"))
                         for i, (title, _x) in enumerate(items[:limit]))

    def _youtube(self, query, play):
        """Play the first video (play=True) or show results — either way remember the list."""
        from .skills import youtube_results
        import urllib.parse
        import webbrowser
        results = youtube_results(query, 6)
        self.ctx.remember("youtube", results, query)
        if play and results:
            self.ctx.pos = 1
            webbrowser.open("https://www.youtube.com/watch?v=%s&autoplay=1" % results[0][1])
            return t("yt_playing_title", q=results[0][0])
        webbrowser.open("https://www.youtube.com/results?search_query=" + urllib.parse.quote(query))
        if not results:
            return t("searching", q=query)
        return t("yt_results", q=query, items=self._listing(results))

    def _web(self, query, lucky):
        """Google results page (or the best result directly) — and remember the links."""
        from . import web
        import urllib.parse
        import webbrowser
        if not query:
            return t("search_ask")
        try:
            hits = web.search(query, 6)
        except Exception:
            hits = []
        items = [(h["title"] or h["url"], h["url"]) for h in hits]
        self.ctx.remember("web", items, query)
        if lucky and items:
            self.ctx.pos = 1
            webbrowser.open(items[0][1])
            return t("web_opened", what=items[0][0])
        webbrowser.open("https://www.google.com/search?q=" + urllib.parse.quote(query))
        if not items:
            return t("searching", q=query)
        return t("web_results", q=query, items=self._listing(items))

    # --- Atticus-style power features --------------------------------------------------------
    def _power(self, text):
        from . import apps, config, power, routines
        from .text import normalize
        norm = normalize(text)
        cfg = self.cfg
        # a region of the screen was circled: this sentence is the question about it
        if re.match(r"^(qayta ayt|takrorla|yana bir marta ayt|nima deding|nima dedingiz|eshitmadim|tushunmadim qayta|"
                    r"repeat|say (it|that) again|what did you say)\b", norm):
            r = Reply(getattr(self, "last_answer", "") or t("nothing_to_repeat"))
            r._repeat = True
            return r
        image = getattr(self, "pending_image", None)
        if image:
            self.pending_image = None
            if not self.ai.enabled:
                return Reply(t("screen_need_ai"))
            return self._tool("screen_look", lambda: self.ai.look(image, text))
        # saved voice shortcuts: "focus mode" → its steps
        shortcuts = cfg.get("shortcuts") or {}
        if norm in shortcuts:
            r = self.handle(shortcuts[norm])
            return Reply(r.text or t("done"))
        sc = routines.parse_shortcut(text)
        if sc:
            trigger, action = sc
            shortcuts[trigger] = action
            cfg["shortcuts"] = shortcuts
            config.save(cfg)
            return Reply(t("shortcut_saved", trigger=trigger, action=action))
        m = re.match(r"^(.{2,40}?)\s*(?:ni|degan buyruqni)?\s+(?:unut|ochir|o'chir)$|^forget (?:the )?shortcut\s+(.+)$", norm)
        if m:
            key = (m.group(1) or m.group(2) or "").strip()
            if key in shortcuts:
                shortcuts.pop(key)
                config.save(cfg)
                return Reply(t("shortcut_removed", trigger=key))
        # routines
        if re.search(r"\b(rutin\w*|rejalashtirilgan\w*|jadval\w*|routines?|scheduled)\b", norm):
            rs = cfg.get("routines") or []
            if re.search(r"\b(ochir|tozala|bekor|remove|delete|clear|cancel)\w*", norm):
                cfg["routines"] = []
                config.save(cfg)
                return Reply(t("routines_cleared", n=len(rs)))
            if not rs:
                return Reply(t("routines_none"))
            return Reply(t("routines_list", items="; ".join(_routine_label(r) for r in rs)))
        rt = routines.parse_routine(text)
        if rt:
            r = routines.new_routine(rt)
            cfg.setdefault("routines", []).append(r)
            config.save(cfg)
            return Reply(t("routine_saved", what=_routine_label(r)))
        # "where is X on my screen?" → the AI finds it, Zukko rings it on screen
        m = re.match(r"^(?:ekranda |ekrandagi )?(.+?)\s+(?:tugmasi |tugma |belgisi )?(?:qayerda|qani|qaysi joyda)(?: turibdi| joylashgan)?$", norm) \
            or re.match(r"^(?:where(?: is|s)|show me where|point (?:at|to))\s+(?:the\s+)?(.+?)(?:\s+(?:is|button))?(?:\s+on (?:the|my) screen)?$", norm)
        if m and (re.search(r"\b(ekran|tugma|belgi|menyu|screen|button|icon|menu)\w*", norm) or norm.startswith(("where", "show me", "point"))):
            target = re.sub(r"\b(ekran\w*|tugma\w*|belgi\w*)\b", " ", m.group(1)).strip() or m.group(1)
            if not self.ai.enabled:
                return Reply(t("screen_need_ai"))

            def find():
                hit = self.skills.locate_on_screen(target)
                if not hit:
                    return t("point_none", what=target)
                self.point_at = hit
                return t("point_here", what=hit[2])
            r = self._tool("screen_look", find)
            hit = getattr(self, "point_at", None)
            self.point_at = None
            if hit:
                r.point = hit
            return r
        # windows
        pairs = power.parse_arrange(text)
        if pairs:
            return self._tool("arrange_windows", lambda: power.arrange(pairs))
        name = apps.close_target(text)
        if name and apps.resolve(name):
            return self._tool("quit_app", lambda: apps.quit_app(name))
        # files
        if re.search(r"\b(rasm\w*|foto\w*|surat\w*|photos?|images?|pictures?)\b", norm) and re.search(r"\bpdf\b", norm):
            return self._tool("images_to_pdf", lambda: self._file_result(power.images_to_pdf()))
        if re.search(r"\bpdf\w*\b", norm) and re.search(r"\b(birlashtir\w*|bitta qil\w*|qosh\w*|merge|combine)\b", norm):
            return self._tool("merge_pdfs", lambda: self._file_result(power.merge_pdfs()))
        m = re.match(r"^(?:mening |menga )?(.+?)\s+(?:haqidagi|haqida yozilgan|togrisidagi|tog'risidagi|bor)\s+"
                     r"(?:fayl\w*|hujjat\w*|eslatma\w*|matn\w*|notes?)\s*(?:ni|larni)?\s*(?:top\w*|qidir\w*|izla\w*|och\w*)$", norm) \
            or re.match(r"^(?:find|search)(?: for)? (?:my )?(?:notes?|files?|documents?|docs?) (?:about|on|with|mentioning) (.+)$", norm) \
            or re.match(r"^ichida\s+(.+?)\s+(?:bor|yozilgan)\s+(?:fayl\w*|hujjat\w*)\s*(?:ni|larni)?\s*(?:top\w*|qidir\w*)$", norm)
        if m:
            q = m.group(1)
            return self._tool("find_content", lambda: self._found(q, power.find_by_content(q)))
        # dictation / feedback
        if re.match(r"^(diktovka|diktant|yozib ber|men aytaman sen yoz|dictate|dictation)\b", norm):
            return Reply(t("dictate_hint", key=(cfg.get("hotkey_dictate") or "").replace("<", "").replace(">", "")), dictate=True)
        if re.search(r"\b(xato haqida xabar|xatoni xabar|bug report|report (a )?bug|report feedback|fikr bildir)\w*", norm):
            return Reply(t("feedback_opened"), feedback=True)
        # learned: an ask the AI worked out before → replay instantly
        steps = routines.recall(text)
        if steps:
            out = []
            for st in steps:
                r = self._run(intents.Intent(st["intent"], dict(st.get("args") or {})), from_plan=True)
                if r.text:
                    out.append(r.text)
            return Reply(" ".join(out) or t("done"))
        return None

    def _file_result(self, res):
        path, text = res
        if path:
            self.skills.last_files = [path]
            try:
                self.skills.open_path(path)
            except Exception:
                pass
        return text

    def _found(self, query, hits):
        if not hits:
            return t("content_none", q=query)
        self.skills.last_files = [p for _s, p in hits]
        import os
        names = ", ".join(os.path.basename(p) for _s, p in hits)
        try:
            self.skills.open_path(hits[0][1])
        except Exception:
            pass
        return t("content_found", n=len(hits), names=names)

    # --- any installed app, several steps in one sentence -------------------------------------
    _OPEN_SAFE = {"open_url", "open_app", "open_folder", "vision", "open_settings", "youtube", "search",
                  "wikipedia", "maps", "translate", "delegate"}

    def _open_installed(self, text, it):
        """'Spotifyni och', 'vatsapni och', 'otkroy zoom' → the real installed app (fuzzy)."""
        from . import apps
        if it.name in self._OPEN_SAFE:
            return None
        name = apps.open_target(text) or (it.args.get("name") if it.name == "open_unknown" else None)
        if not name:
            return None
        hit = apps.resolve(name)
        if not hit:
            return None
        display, target = hit
        self.memory.used("app:" + display)
        return self._tool("open_any_app", lambda: t("opening", what=display.title()) if apps.launch(target)
                          else t("app_failed", name=display))

    _SPLIT = re.compile(r"\s*(?:,|\bva\s+keyin\b|\bkeyin\b|\bso'?ng\b|\bundan keyin\b|\bva\b|\bthen\b|\band then\b|\band\b)\s+")

    def _multi(self, text):
        """'Spotifyni och va keyingi qo'shiqni qo'y' → two commands, run in order (no AI needed)."""
        from . import apps
        from .text import normalize
        norm = normalize(text)
        if not re.search(r"\b(va|keyin|song|then|and)\b|,", norm):
            return None
        parts = [p for p in self._SPLIT.split(norm) if p.strip()]
        if len(parts) < 2 or len(parts) > 4:
            return None
        steps = []
        for p in parts:
            it = intents.parse(p)
            if it.name in ("unknown", "empty", "smalltalk") and not apps.open_target(p) \
                    and not (apps.close_target(p) and apps.resolve(apps.close_target(p))):
                return None           # one part is not a command (e.g. "olma va nok"): not a sequence
            if it.name == "open_unknown" and not apps.resolve(it.args.get("name", "")):
                return None
            steps.append(p)
        replies = []
        for i, p in enumerate(steps):
            if self.cancelled:
                break
            r = self.handle(p)
            if r.text:
                replies.append(r.text)
            if i < len(steps) - 1 and re.search(r"\b(och|ochib|ishga tushir|open|launch)\b", p):
                time.sleep(1.5)     # let the app start before the next step talks to it
        return Reply(" ".join(replies) or t("done"))

    # --- the agent: step-by-step tool use like a local AI -------------------------------------
    def _agent(self):
        from .agent import Agent
        return Agent(self)

    def _agent_result(self, result) -> Reply:
        if result[0] == "confirm":
            self.pending = ("agent", result[2], result[3])
            return Reply(result[1])
        return Reply(result[1] or t("unknown"))

    def cancel(self) -> None:
        """Emergency stop: stop the running plan after the current step."""
        self.cancelled = True
        self.pending = None

    # --- tools: permission, dry-run, audit -------------------------------------------------
    def _tool(self, name: str, fn, confirmed: bool = False) -> Reply:
        from . import tools
        tool = tools.TOOLS.get(name)
        if tool is None:
            return Reply(fn())
        if not tools.allowed(self.cfg, tool):
            tools.audit(name, "blocked", "permission")
            return Reply(t("perm_blocked", what=t("perm_" + tool.permission)))
        if self.cfg.get("permissions", {}).get("dry_run") and tool.risk != "read":
            tools.audit(name, "dry-run")
            return Reply(t("dry_run", what=name))
        timer = tools.Timer()
        try:
            text = fn()
            tools.audit(name, "ok", ms=timer.ms)
            return Reply(text)
        except Exception as e:
            tools.audit(name, "error", type(e).__name__, ms=timer.ms)
            return Reply(t("error", e=str(e)[:100]))

    # --- multi-step plans (observe → plan → act → verify) ------------------------------------
    def _learn_plan(self, steps):
        from . import routines
        text = getattr(self, "_current_text", "")
        safe = [st for st in steps if st.get("intent") not in ("unknown", "answer", "web_search", "read_webpage",
                                                                    "screen_look", "shutdown", "restart")]
        if text and safe and len(safe) == len(steps):
            routines.learn(text, safe)

    def _run_plan(self, steps, request: str, approved: bool = False) -> Reply:
        from . import tools
        clean = []
        for st in steps[:6]:
            name = st.get("intent")
            tool = tools.TOOLS.get(name)
            if not tool:
                continue
            clean.append({"intent": name, "args": tools.validate(tool, st.get("args") or {}), "why": str(st.get("why", ""))[:80]})
        if not clean:
            return Reply(t("unknown"))
        plan_text = "; ".join("%d) %s" % (i + 1, st["why"] or st["intent"]) for i, st in enumerate(clean))
        risky = any(tools.TOOLS[st["intent"]].risk == "confirm" for st in clean)
        if (risky or len(clean) > 3) and not approved:
            self.pending = ("plan", clean, request)
            return Reply(t("plan_confirm", plan=plan_text))
        results = []
        for i, st in enumerate(clean):
            if self.cancelled:
                tools.audit("plan", "cancelled", "step %d" % (i + 1))
                results.append((st["intent"], t("plan_stopped")))
                break
            if self.on_progress:
                self.on_progress(i + 1, len(clean), st["why"] or st["intent"])
            reply = self._run(intents.Intent(st["intent"], dict(st["args"])), from_plan=True)
            results.append((st["intent"], reply.text))
        if not self.cancelled:
            self._learn_plan([{"intent": st["intent"], "args": st["args"]} for st in clean])
        try:
            final = self.ai.explain_results(request, results)
        except Exception:
            final = " ".join(r for _, r in results)
        return Reply(t("plan_done", plan=plan_text) + "\n" + final)

    def _learn_city(self, fact: str) -> None:
        """"Men Samarqandda yashayman" -> weather defaults to Samarkand."""
        from .text import normalize, strip_suffix
        from .intents import CITIES
        from . import config as _config
        for w in normalize(fact).split():
            base = strip_suffix(w)
            if base in CITIES:
                self.cfg["city"] = CITIES[base]
                _config.save(self.cfg)
                return

    def _delegate(self, name: str, task: str) -> Reply:
        """Send a task to ChatGPT / Claude / Gemini / Ollama in the background; announce when done."""
        import threading
        from .llm import display_name
        title = display_name(name)
        if not self.ai.configured(name):
            return Reply(t("ai_not_set", p=title))
        if not task:
            return Reply(t("ai_ask_what", p=title))

        def work():
            try:
                answer = self.ai.run_task(name, task)
                msg = t("ai_done", p=title) + "\n" + answer
            except Exception as e:
                msg = t("ai_failed", p=title, e=str(e)[:120])
            notify_os(self.name, t("ai_done", p=title) if "\n" in msg else msg)
            self.skills.notify(msg)

        threading.Thread(target=work, daemon=True).start()
        return Reply(t("ai_started", p=title))

    def _run(self, it, from_plan: bool = False) -> Reply:
        s, n, a = self.skills, it.name, it.args
        if n in ("system_status", "list_folder", "largest_files", "read_document", "screen_look"):
            fn = {
                "system_status": lambda: s.system_status(),
                "list_folder": lambda: s.list_folder(a.get("folder", "downloads")),
                "largest_files": lambda: s.largest_files(a.get("folder", "downloads"), a.get("count", 3)),
                "read_document": lambda: s.read_document(a.get("query", "")),
                "screen_look": lambda: s.screen_look(a.get("question", "")),
            }[n]
            return self._tool(n, fn)
        if n == "open_last":
            return self._open_item(a.get("index", 1))

        if n == "stop":
            self.cancel()
            return Reply("", silent=True)
        if n == "empty":
            return Reply("", silent=True)
        if n in ("shutdown", "restart"):
            from . import tools as _tools
            if not _tools.allowed(self.cfg, _tools.TOOLS[n]):
                return Reply(t("perm_blocked", what=t("perm_system")))
            self.pending = it
            return Reply(t("confirm_" + n))
        if n == "exit":
            return Reply(t("bye"), exit=True)
        if n == "sleep_assistant":
            return Reply(t("sleep", name=self.name), sleep=True)
        if n == "greet" and self.memory.name:
            return Reply(t("greet_name", user=self.memory.name))
        if n in ("greet", "how_are_you", "who", "thanks", "help"):
            return Reply(t(n, name=self.name))
        if n == "remember_name":
            self.memory.set_name(a.get("name", ""))
            return Reply(t("mem_name_saved", user=self.memory.name))
        if n == "recall_name":
            return Reply(t("mem_name", user=self.memory.name) if self.memory.name else t("mem_no_name"))
        if n == "remember_fact":
            fact = a.get("fact", "")
            self.memory.add_fact(fact)
            self._learn_city(fact)
            return Reply(t("mem_saved"))
        if n == "recall_all":
            items = ([t("mem_name", user=self.memory.name)] if self.memory.name else []) + self.memory.data["facts"][-8:]
            return Reply(t("mem_list", items="; ".join(items)) if items else t("mem_empty"))
        if n == "forget":
            k = self.memory.forget(a.get("what", ""))
            return Reply(t("mem_forgot") if k else t("mem_not_found"))
        if n in _SIMPLE:
            return self._tool(n, lambda: getattr(s, n)())
        if n == "timer":
            try:
                secs = int(a.get("seconds") or 0) or None
            except (TypeError, ValueError):
                secs = None
            return self._tool("timer", lambda: s.timer(secs, a.get("label")))
        if n == "note_add":
            return self._tool("note_add", lambda: s.note_add(a.get("text", "")))
        if n == "calc":
            try:
                x = float(a["a"]) if "." in str(a["a"]) else int(a["a"])
                y = float(a["b"]) if "." in str(a["b"]) else int(a["b"])
            except (KeyError, TypeError, ValueError):
                return Reply(t("unknown"))
            return self._tool("calc", lambda: s.calc(x, a["op"], y))
        if n == "volume":
            return self._tool("volume", lambda: s.volume(a["action"]))
        if n == "weather":
            return self._tool("weather", lambda: s.weather(a.get("city")))
        if n == "youtube":
            q = self.ctx.resolve(a.get("query", ""))
            if not q:
                return self._tool("youtube", lambda: s.youtube(""))
            return self._tool("youtube", lambda: self._youtube(q, bool(a.get("play"))))
        if n == "download_media":
            # Downloading songs/videos from YouTube breaks YouTube's rules and usually copyright,
            # so Zukko offers the legal way instead: play it now (one "ha").
            q = a.get("query") or ""
            if not q:
                return Reply(t("dl_refuse_empty"))
            self.pending = ("intent", intents.Intent("youtube", {"query": q, "play": True}))
            return Reply(t("dl_refuse", q=q))
        if n == "search":
            q = self.ctx.resolve(a.get("query", ""))
            return self._tool("search", lambda: self._web(q, bool(a.get("lucky"))))
        if n == "open_url":
            self.memory.used("site:" + a["url"].split("//")[-1].replace("www.", "").split("/")[0])
            return self._tool("open_url", lambda: s.open_url(a["url"]))
        if n == "open_app":
            self.memory.used("app:" + a["app"])
            return self._tool("open_app", lambda: s.open_app(a["app"]))
        if n == "open_folder":
            return self._tool("open_folder", lambda: s.open_folder(a["folder"]))
        if n == "check_update":
            return Reply("", update=True)
        if n == "open_settings":
            return Reply("", settings=True)
        if n == "vision":
            on = a.get("on", True)
            return Reply(t("vis_on") if on else t("vis_off"), vision="on" if on else "off")
        if n == "delegate":
            return self._delegate(a.get("provider", ""), a.get("task", ""))
        if n == "find_file":
            return self._tool("find_file", lambda: s.find_file(a.get("query", "")))
        agent_tools = {
            "web_search": lambda: s.web_search(a.get("query", "")),
            "read_webpage": lambda: s.read_webpage(a.get("url", "")),
            "save_text": lambda: s.save_text(a.get("filename", "zukko"), a.get("content", "")),
            "copy_text": lambda: s.copy_text(a.get("text", "")),
            "open_any_app": lambda: s.open_any_app(a.get("name", "")),
            "remind_at": lambda: s.remind_at(a.get("at", ""), a.get("text", ""), a.get("date", "")),
            "calc_expr": lambda: s.calc_expr(a.get("expression", "")),
        }
        agent_tools.update({
            "media": lambda: s.media(a.get("action", "play")),
            "brightness": lambda: s.brightness(a.get("action", "up")),
            "set_volume": lambda: s.set_volume(a.get("percent", 50)),
            "show_desktop": lambda: s.show_desktop(),
            "close_window": lambda: s.close_window(),
            "quit_app": lambda: __import__("zukko.apps", fromlist=["quit_app"]).quit_app(a.get("name", "")),
            "create_folder": lambda: s.create_folder(a.get("name", ""), a.get("where", "desktop")),
            "ip_address": lambda: s.ip_address(),
            "currency": lambda: s.currency(a.get("code", "usd"), a.get("amount")),
            "prayer_times": lambda: s.prayer_times(a.get("city")),
            "uptime": lambda: s.uptime(),
            "top_apps": lambda: s.top_apps(),
            "disk_space": lambda: s.disk_space(),
            "random_number": lambda: s.random_number(a.get("low", 1), a.get("high", 100)),
            "password": lambda: s.password(a.get("length", 16)),
            "translate": lambda: s.translate(a.get("text", ""), a.get("to", "")),
            "wikipedia": lambda: s.wikipedia(a.get("query", "")),
            "maps": lambda: s.maps(a.get("query", "")),
            "briefing": lambda: s.briefing(),
        })
        if n == "briefing":
            s.memory_name = self.memory.name or ""
        if n in agent_tools:
            if n == "open_any_app":
                self.memory.used("app:" + a.get("name", ""))
            return self._tool(n, agent_tools[n])

        if n == "open_unknown":
            name = a.get("name") or ""
            if name and s.app_exists(name):
                return self._tool("open_any_app", lambda: s.open_any_app(name))
            return Reply(t("open_unknown", name=name or "?"))
        return Reply(t("unknown"))
