"""Telegram: "Aliga yoz: ertaga kelaman", "yangi xabarlar bormi", "onam nima yozdi".

Uses your own Telegram account through Telethon (the official MTProto API), so Zukko can find any chat
by name and send as you. One-time setup in Settings → Automation → Telegram: api_id + api_hash from
my.telegram.org (Telegram asks every app for its own), your phone number, then the login code Telegram
sends you. The session is stored only on this computer (~/.zukko/telegram.session, owner-only).

Zukko always reads a message back and waits for "ha" before sending. Without the setup, it copies the
text and opens Telegram so you can paste it.
"""

from __future__ import annotations

import asyncio
import difflib
import os
import re
import threading

from .config import DATA_DIR

SESSION = DATA_DIR / "telegram"          # Telethon adds ".session"
TIMEOUT = 25

_CYR = dict(zip("абвгдеёжзийклмнопрстуфхцчшщъыьэюяўқғҳ",
                ["a", "b", "v", "g", "d", "e", "yo", "j", "z", "i", "y", "k", "l", "m", "n", "o", "p", "r", "s", "t",
                 "u", "f", "x", "ts", "ch", "sh", "sh", "", "i", "", "e", "yu", "ya", "o'", "q", "g'", "h"]))


def deps_ok() -> bool:
    try:
        import telethon  # noqa: F401
        return True
    except Exception:
        return False


def latin(name: str) -> str:
    """Contact names are often Cyrillic ("Али", "Онам"): compare them in Latin."""
    s = (name or "").lower()
    s = "".join(_CYR.get(ch, ch) for ch in s)
    s = re.sub(r"[^\w\s']", " ", s, flags=re.UNICODE).replace("'", "")
    return " ".join(s.split())


def name_score(query: str, name: str) -> float:
    q, n = latin(query), latin(name)
    if not q or not n:
        return 0.0
    if q == n:
        return 1.0
    words = n.split()
    if q in words or any(w.startswith(q) and len(q) >= 3 for w in words):
        return 0.92
    best = max([difflib.SequenceMatcher(None, q, w).ratio() for w in words] + [difflib.SequenceMatcher(None, q, n).ratio()])
    return best * 0.9


def strip_case(name: str) -> str:
    """'Aliga' → 'Ali', 'onamga' → 'onam', 'Akbar akaga' → 'Akbar aka'."""
    n = name.strip()
    n = re.sub(r"(ga|ka|qa|ge)$", "", n)
    return n.strip()


# --- what did the user ask? ----------------------------------------------------------------------
_NOT_A_NAME = {"eslatma", "eslatmalar", "fayl", "faylga", "papka", "google", "youtube", "hujjat", "word", "notes", "matn",
               "ekran", "kalendar", "vazifa", "vazifalar", "kompyuter", "chat", "sen", "menga", "o'zimga", "ozimga", "bu",
               "shu", "reja", "insho", "test", "post"}


def _low(text):
    s = (text or "").strip()
    for a in ("ʻ", "’", "‘", "ʼ", "`"):
        s = s.replace(a, "'")
    return " ".join(s.split())


def parse(text: str):
    """("send", name, message) / ("unread",) / ("read", name) or None."""
    raw = _low(text)
    s = raw.lower()
    tg = bool(re.search(r"\btelegram\w*|\btg\b|\bteligram\w*", s))
    if re.search(r"(yangi|o'qilmagan|oqilmagan) (telegram )?xabar\w*|telegram\w*\s*(da|ga)? (nima gap|yangi nima|xabar\w* bormi)|"
                 r"^xabarlar\w* (bormi|bor mi)|unread (telegram )?messages|any new (telegram )?messages|"
                 r"new (telegram )?messages|check (my )?telegram", s):
        return ("unread",)
    m = re.search(r"^(?:telegram\w*\s*(?:da|dan)?\s+)?(.+?)(?:ning)?\s+(?:nima (?:yozdi|deb yozdi|dedi)|xabar\w*ni o'qi|"
                  r"yozganini o'qi)\??$|^(?:read|show) (?:my )?(?:telegram )?messages from (.+)$|"
                  r"^what did (.+?) (?:write|say|send)(?: on telegram)?\??$", s)
    if m:
        who = (m.group(1) or m.group(2) or m.group(3) or "").strip()
        who = re.sub(r"\btelegram\w*\s*(da|dan)?\b", "", who).strip()
        if who and who not in _NOT_A_NAME and len(who.split()) <= 3:
            return ("read", who)
    # Uzbek: "[Telegramda] Aliga [telegramdan] (xabar) yoz/yubor: matn"
    m = re.search(r"^(?:telegram\w*\s*(?:da|dan|orqali)?\s+)?(.+?)(?:ga|ka|qa)\s+(?:telegram\w*\s*(?:da|dan|orqali)?\s+)?"
                  r"(xabar\s+)?(yoz|yubor|jo'nat|ayt)\w*\s*[:,-]?\s*(.+)$", raw, flags=re.I)
    if m:
        who = m.group(1).strip()
        msg = m.group(4).strip().strip('"“”')
        explicit = tg or m.group(2) or m.group(3).lower() in ("yubor", "jo'nat") or \
            bool(re.search(r"(yoz|yubor|jo'nat|ayt)\w*\s*:", raw, flags=re.I))
        short = len(who.split()) <= 3 and who.lower() not in _NOT_A_NAME
        if who and msg and short and (explicit or len(msg.split()) >= 2):
            msg = re.sub(r"\s+(deb|degin|deb yoz|deb yubor)$", "", msg)
            return ("send", who, msg[:1].upper() + msg[1:])
    # English
    m = re.search(r"^(?:send|write)\s+(?:a\s+)?(?:telegram\s+)?(?:message\s+)?to\s+(.+?)(?:\s+on telegram)?\s*[:,-]?\s+"
                  r"(?:saying\s+|that\s+)?(.+)$|^(?:tell|message|text)\s+(.+?)(?:\s+on telegram)\s*[:,-]?\s+(?:that\s+)?(.+)$|"
                  r"^telegram\s+(.+?)\s*[:,-]\s*(.+)$", raw, flags=re.I)
    if m:
        who = (m.group(1) or m.group(3) or m.group(5) or "").strip()
        msg = (m.group(2) or m.group(4) or m.group(6) or "").strip()
        if who and msg and len(who.split()) <= 3:
            return ("send", who, msg[:1].upper() + msg[1:])
    return None


# --- the client ------------------------------------------------------------------------------------
class NeedSetup(Exception):
    pass


class NeedPassword(Exception):
    pass


class Telegram:
    """Telethon on its own asyncio loop in a daemon thread; every method is a blocking call."""

    _inst = None

    def __init__(self, cfg):
        self.cfg = cfg
        self.loop = None
        self.client = None
        self.phone_hash = None
        self._lock = threading.Lock()

    @classmethod
    def get(cls, cfg):
        if cls._inst is None:
            cls._inst = cls(cfg)
        cls._inst.cfg = cfg
        return cls._inst

    def _conf(self):
        tg = self.cfg.get("telegram") or {}
        try:
            api_id = int(str(tg.get("api_id", "")).strip())
        except ValueError:
            api_id = 0
        return api_id, str(tg.get("api_hash", "")).strip(), str(tg.get("phone", "")).strip()

    def configured(self) -> bool:
        api_id, api_hash, _ = self._conf()
        return bool(api_id and api_hash) and deps_ok()

    def _run(self, coro):
        with self._lock:
            if self.loop is None:
                self.loop = asyncio.new_event_loop()
                threading.Thread(target=self.loop.run_forever, daemon=True).start()
        return asyncio.run_coroutine_threadsafe(coro, self.loop).result(TIMEOUT)

    async def _client(self):
        if self.client is None:
            from telethon import TelegramClient
            api_id, api_hash, _ = self._conf()
            if not (api_id and api_hash):
                raise NeedSetup()
            SESSION.parent.mkdir(parents=True, exist_ok=True)
            self.client = TelegramClient(str(SESSION), api_id, api_hash, device_model="Zukko", app_version="Zukko")
        if not self.client.is_connected():
            await self.client.connect()
            try:
                os.chmod(str(SESSION) + ".session", 0o600)
            except OSError:
                pass
        return self.client

    # login -------------------------------------------------------------------------------------------
    def authorized(self) -> bool:
        async def go():
            c = await self._client()
            return await c.is_user_authorized()
        try:
            return self._run(go())
        except Exception:
            return False

    def me(self) -> str:
        async def go():
            c = await self._client()
            u = await c.get_me()
            return ("@" + u.username) if getattr(u, "username", None) else (u.first_name or "")
        return self._run(go())

    def send_code(self, phone=None):
        async def go():
            c = await self._client()
            res = await c.send_code_request(phone or self._conf()[2])
            self.phone_hash = res.phone_code_hash
        self._run(go())

    def sign_in(self, code: str = "", password: str = ""):
        async def go():
            from telethon.errors import SessionPasswordNeededError
            c = await self._client()
            if password:
                await c.sign_in(password=password)
                return
            try:
                await c.sign_in(self._conf()[2], code.strip(), phone_code_hash=self.phone_hash)
            except SessionPasswordNeededError:
                raise NeedPassword()
        self._run(go())

    def logout(self):
        async def go():
            c = await self._client()
            await c.log_out()
        try:
            self._run(go())
        except Exception:
            pass
        self.client = None
        for suffix in (".session", ".session-journal"):
            try:
                os.remove(str(SESSION) + suffix)
            except OSError:
                pass

    # chats -----------------------------------------------------------------------------------------------
    def find(self, query: str, limit=300):
        """[(score, dialog_id, name)] best first."""
        async def go():
            c = await self._client()
            if not await c.is_user_authorized():
                raise NeedSetup()
            out = []
            async for d in c.iter_dialogs(limit=limit):
                names = [d.name or ""]
                ent = d.entity
                for attr in ("username", "first_name"):
                    v = getattr(ent, attr, None)
                    if v:
                        names.append(v)
                score = max(name_score(query, n) for n in names)
                if d.is_user:
                    score += 0.03             # people before channels with similar names
                if score >= 0.62:
                    out.append((round(score, 3), d.id, d.name or names[-1]))
            out.sort(key=lambda x: -x[0])
            return out[:5]
        return self._run(go())

    def send(self, dialog_id, text: str):
        async def go():
            c = await self._client()
            await c.send_message(dialog_id, text)
        self._run(go())

    def unread(self, limit=100):
        """[(name, count, last text)] for people and groups with unread messages (channels skipped)."""
        async def go():
            c = await self._client()
            if not await c.is_user_authorized():
                raise NeedSetup()
            out = []
            async for d in c.iter_dialogs(limit=limit):
                if d.unread_count and (d.is_user or d.is_group):
                    msg = d.message
                    out.append((d.name, d.unread_count, (getattr(msg, "message", "") or "").strip()))
            return out
        return self._run(go())

    def recent(self, dialog_id, n=5, mark_read=True):
        """[(sender, text)] oldest first."""
        async def go():
            c = await self._client()
            msgs = await c.get_messages(dialog_id, limit=n)
            out = []
            for m in reversed(msgs):
                if m.out:
                    who = "siz"
                else:
                    sender = await m.get_sender()
                    who = getattr(sender, "first_name", None) or getattr(sender, "title", None) or "?"
                body = m.message or ("[rasm]" if m.photo else "[ovozli xabar]" if m.voice else "[fayl]" if m.file else "")
                out.append((who, body))
            if mark_read:
                await c.send_read_acknowledge(dialog_id)
            return out
        return self._run(go())


def open_app_with_clipboard(text: str) -> None:
    """Fallback without the API: copy the message and bring Telegram forward."""
    from .power import _clipboard_set
    from . import apps
    try:
        _clipboard_set(text)
    except Exception:
        pass
    try:
        hit = apps.resolve("telegram")
        if hit:
            apps.launch(hit[1])
        else:
            import webbrowser
            webbrowser.open("https://web.telegram.org")
    except Exception:
        pass
