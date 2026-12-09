"""Phone link: send commands to Zukko from a phone browser on the same Wi-Fi.

Off by default. When switched on, a tiny HTTP server listens on the local network; the phone opens
http://<computer-ip>:8765, enters the 6-digit PIN once, and can type (or dictate with the keyboard's
microphone) any command — "bugungi rejam", "musiqani to'xtat", "ertaga soat 3 da uchrashuv qo'sh".

Safety: only private/LAN addresses are served, every request needs the PIN (constant-time compare),
5 wrong PINs lock that address for a minute, cross-site requests are refused, and risky commands
still ask "ha / yo'q" like everywhere else. Standard library only.
"""

from __future__ import annotations

import hmac
import ipaddress
import json
import secrets
import socket
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

MAX_TEXT = 500


def new_pin() -> str:
    return "%06d" % secrets.randbelow(1000000)


def lan_ip() -> str:
    """This computer's address on the local network (no packets are sent)."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))
        return s.getsockname()[0]
    except Exception:
        return "127.0.0.1"
    finally:
        s.close()


def allowed_client(addr: str) -> bool:
    try:
        ip = ipaddress.ip_address(addr)
    except ValueError:
        return False
    return ip.is_private or ip.is_loopback or ip.is_link_local


class Guard:
    """Wrong-PIN lockout per client address."""

    def __init__(self, limit=5, lock_s=60):
        self.limit, self.lock_s = limit, lock_s
        self.fails = {}

    def locked(self, addr, now=None):
        now = now or time.time()
        n, until = self.fails.get(addr, (0, 0))
        return until > now

    def check(self, addr, pin, expected, now=None):
        now = now or time.time()
        if self.locked(addr, now):
            return False
        ok = bool(expected) and hmac.compare_digest(str(pin or "").encode(), str(expected).encode())
        if ok:
            self.fails.pop(addr, None)
            return True
        n, _ = self.fails.get(addr, (0, 0))
        n += 1
        self.fails[addr] = (0, now + self.lock_s) if n >= self.limit else (n, 0)
        return False


class PhoneLink:
    def __init__(self, cfg, assistant):
        self.cfg = cfg
        self.assistant = assistant
        self.server = None
        self.guard = Guard()

    def start(self) -> str:
        from . import config
        if not str(self.cfg.get("phone_pin") or "").isdigit():
            self.cfg["phone_pin"] = new_pin()
            config.save(self.cfg)
        port = int(self.cfg.get("phone_port", 8765))
        link = self

        class Handler(BaseHTTPRequestHandler):
            server_version = "Zukko"

            def log_message(self, *a):   # keep the console quiet
                pass

            def _send(self, code, body, ctype="application/json"):
                data = body.encode("utf-8") if isinstance(body, str) else body
                self.send_response(code)
                self.send_header("Content-Type", ctype + "; charset=utf-8")
                self.send_header("Content-Length", str(len(data)))
                self.send_header("Cache-Control", "no-store")
                self.send_header("X-Content-Type-Options", "nosniff")
                self.send_header("X-Frame-Options", "DENY")
                self.send_header("Referrer-Policy", "no-referrer")
                self.end_headers()
                self.wfile.write(data)

            def _client_ok(self):
                if not allowed_client(self.client_address[0]):
                    self._send(403, '{"ok":false}')
                    return False
                return True

            def do_GET(self):
                if not self._client_ok():
                    return
                if self.path in ("/", "/index.html"):
                    self._send(200, PAGE, "text/html")
                else:
                    self._send(404, '{"ok":false}')

            def do_POST(self):
                if not self._client_ok():
                    return
                origin = self.headers.get("Origin")
                host = self.headers.get("Host", "")
                if origin and origin.split("://", 1)[-1] != host:
                    self._send(403, '{"ok":false,"error":"origin"}')
                    return
                try:
                    n = min(int(self.headers.get("Content-Length", "0")), 4096)
                    data = json.loads(self.rfile.read(n).decode("utf-8") or "{}")
                except Exception:
                    self._send(400, '{"ok":false}')
                    return
                addr = self.client_address[0]
                if not link.guard.check(addr, data.get("pin"), link.cfg.get("phone_pin")):
                    self._send(401, json.dumps({"ok": False, "error": "pin",
                                                "locked": link.guard.locked(addr)}))
                    return
                if self.path == "/api/check":
                    self._send(200, json.dumps({"ok": True, "name": link.cfg.get("name", "Zukko")}))
                    return
                if self.path == "/api/cmd":
                    text = " ".join(str(data.get("text", "")).split())[:MAX_TEXT]
                    if not text:
                        self._send(400, '{"ok":false}')
                        return
                    try:
                        reply = link.assistant.ask_remote(text)
                    except Exception as e:
                        reply = str(e)[:200]
                    self._send(200, json.dumps({"ok": True, "reply": reply}, ensure_ascii=False))
                    return
                self._send(404, '{"ok":false}')

        self.server = ThreadingHTTPServer(("0.0.0.0", port), Handler)
        self.server.daemon_threads = True
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        return "http://%s:%d" % (lan_ip(), port)

    def stop(self):
        if self.server:
            try:
                self.server.shutdown()
                self.server.server_close()
            except Exception:
                pass
            self.server = None


PAGE = """<!DOCTYPE html>
<html lang="uz"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="theme-color" content="#000000"><title>Zukko</title>
<style>
:root{--bg:#000;--card:#1c1c1e;--ink:#f5f5f7;--soft:#98989d;--line:#2c2c2e;--blue:#0a84ff}
@media (prefers-color-scheme:light){:root{--bg:#f2f2f7;--card:#fff;--ink:#1d1d1f;--soft:#6e6e73;--line:#e5e5ea}}
*{box-sizing:border-box;-webkit-tap-highlight-color:transparent}
html,body{margin:0;height:100%;background:var(--bg);color:var(--ink);
font:17px/1.4 -apple-system,BlinkMacSystemFont,"SF Pro Text","Segoe UI",Roboto,system-ui,sans-serif}
.app{max-width:560px;margin:0 auto;min-height:100%;display:flex;flex-direction:column;
padding:max(18px,env(safe-area-inset-top)) 16px max(16px,env(safe-area-inset-bottom))}
header{display:flex;align-items:center;gap:12px;padding:6px 4px 14px}
.orb{width:34px;height:34px;border-radius:50%;background:conic-gradient(from 0deg,#2f7cf6,#8c5cf6,#f0509c,#ff8a3d,#3cc8f0,#2f7cf6);
box-shadow:0 0 18px rgba(140,92,246,.45)}
.busy .orb{animation:spin 1.2s linear infinite}@keyframes spin{to{transform:rotate(360deg)}}
h1{font-size:22px;margin:0;font-weight:700;letter-spacing:-.01em}
#status{color:var(--soft);font-size:14px}
#log{flex:1;display:flex;flex-direction:column;gap:10px;overflow-y:auto;padding:4px 2px 12px}
.msg{max-width:84%;padding:10px 14px;border-radius:20px;white-space:pre-wrap;word-wrap:break-word}
.me{align-self:flex-end;background:var(--blue);color:#fff;border-bottom-right-radius:6px}
.bot{align-self:flex-start;background:var(--card);border-bottom-left-radius:6px}
.chips{display:flex;gap:8px;overflow-x:auto;padding:4px 0 12px;scrollbar-width:none}
.chips button{flex:none;border:1px solid var(--line);background:var(--card);color:var(--ink);
border-radius:18px;padding:8px 14px;font:inherit;font-size:15px}
form{display:flex;gap:8px;align-items:center}
input{flex:1;min-width:0;border:1px solid var(--line);background:var(--card);color:var(--ink);
border-radius:22px;padding:12px 16px;font:inherit;outline:none}
input:focus{border-color:var(--blue)}
.send,.mic{flex:none;width:46px;height:46px;border-radius:50%;border:0;background:var(--blue);color:#fff;font-size:20px}
.mic{display:none;background:var(--card);color:var(--ink);border:1px solid var(--line)}
.mic.on{background:#ff375f;color:#fff;border-color:#ff375f}
.hint{color:var(--soft);font-size:13px;text-align:center;margin:10px 0 0}
#login{display:flex;flex-direction:column;gap:14px;margin-top:20vh;text-align:center}
#login input{text-align:center;letter-spacing:.4em;font-size:24px}
#login button{border:0;border-radius:14px;background:var(--blue);color:#fff;padding:14px;font:inherit;font-weight:600}
.hidden{display:none!important}
</style></head><body><div class="app" id="app">
<header><div class="orb"></div><div><h1>Zukko</h1><div id="status">Telefondan boshqarish</div></div></header>
<div id="login"><p>Kompyuterdagi Zukko Sozlamalarida ko'rsatilgan PIN kodni kiriting.</p>
<input id="pin" inputmode="numeric" maxlength="6" autocomplete="one-time-code" placeholder="••••••">
<button id="go">Ulanish</button><p id="err" class="hint"></p></div>
<div id="main" class="hidden" style="display:flex;flex-direction:column;flex:1">
<div id="log"></div>
<div class="chips" id="chips"></div>
<form id="f"><button type="button" class="mic" id="mic" aria-label="Gapirish">●</button>
<input id="t" placeholder="Buyruq yozing yoki ayting…" autocomplete="off" enterkeyhint="send">
<button class="send" aria-label="Yuborish">↑</button></form>
<p class="hint">Gapirish uchun klaviaturadagi mikrofon tugmasidan ham foydalanishingiz mumkin.</p></div>
</div>
<script>
var pin=localStorage.getItem("zukko_pin")||"";
var chips=["Bugungi rejam","Bugungi dars","Vazifalarim","Musiqani to'xtat","Ovozni pasaytir","Soat nechi","Ob-havo","Ekranni qulfla"];
function $(i){return document.getElementById(i)}
function add(text,who){var d=document.createElement("div");d.className="msg "+who;d.textContent=text;$("log").appendChild(d);$("log").scrollTop=1e9}
function post(path,body){body.pin=pin;return fetch(path,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(body)}).then(function(r){return r.json().then(function(j){j._code=r.status;return j})})}
function login(){pin=$("pin").value.trim();post("/api/check",{}).then(function(j){
 if(j.ok){localStorage.setItem("zukko_pin",pin);show(j.name)}else{$("err").textContent=j.locked?"Ko'p xato urinish. Bir daqiqadan keyin qayta urining.":"PIN noto'g'ri."}
}).catch(function(){$("err").textContent="Kompyuterga ulanib bo'lmadi. Bir xil Wi-Fi'damisiz?"})}
function show(name){$("login").classList.add("hidden");$("main").classList.remove("hidden");$("status").textContent="Ulandi"+(name?" — "+name:"");
 if(!$("log").children.length)add("Salom! Buyruq bering — masalan, \\u201cbugungi rejam\\u201d.","bot")}
function send(text){text=(text||"").trim();if(!text)return;add(text,"me");$("t").value="";document.body.classList.add("busy");
 post("/api/cmd",{text:text}).then(function(j){document.body.classList.remove("busy");
  if(j._code==401){localStorage.removeItem("zukko_pin");location.reload();return}
  add(j.reply||"…","bot")}).catch(function(){document.body.classList.remove("busy");add("Ulanish uzildi.","bot")})}
$("go").onclick=login;$("pin").onkeydown=function(e){if(e.key==="Enter")login()};
$("f").onsubmit=function(e){e.preventDefault();send($("t").value)};
chips.forEach(function(c){var b=document.createElement("button");b.type="button";b.textContent=c;b.onclick=function(){send(c)};$("chips").appendChild(b)});
var SR=window.SpeechRecognition||window.webkitSpeechRecognition;
if(SR&&window.isSecureContext){var rec=new SR();rec.lang="uz-UZ";rec.interimResults=false;$("mic").style.display="block";
 rec.onresult=function(e){send(e.results[0][0].transcript)};rec.onend=function(){$("mic").classList.remove("on")};
 $("mic").onclick=function(){$("mic").classList.add("on");try{rec.start()}catch(e){}}}
if(pin){post("/api/check",{}).then(function(j){if(j.ok)show(j.name);else localStorage.removeItem("zukko_pin")}).catch(function(){})}
</script></body></html>
"""
