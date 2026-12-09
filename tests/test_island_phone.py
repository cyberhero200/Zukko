import json
import urllib.request

from zukko import notch, phone


def test_siri_gradient_wraps():
    assert notch.siri_color(0) == notch.siri_color(1.0)
    assert notch.siri_color(0.5).startswith("#") and len(notch.siri_color(0.37)) == 7


def test_outline_skips_top_edge_in_notch_mode():
    pts = notch.outline(0, 0, 200, 80, 20, open_top=True)
    assert pts[0] == (0, 0) and pts[-1] == (200, 0)
    assert all(y > 0 for x, y in pts[1:-1] if 5 < x < 195)
    closed = notch.outline(0, 0, 200, 80, 20, open_top=False)
    assert closed[0] == closed[-1]


class FakeFont:
    def measure(self, s):
        return len(s) * 8


def test_wrap_truncates_with_ellipsis():
    lines, cut = notch.wrap("so'z " * 200, FakeFont(), 160, 3)
    assert len(lines) == 3 and cut and lines[-1].endswith("…")
    lines, cut = notch.wrap("bir\nikki", FakeFont(), 160, 5)
    assert lines == ["bir", "ikki"] and not cut


def test_guard_locks_after_wrong_pins():
    g = phone.Guard(limit=3, lock_s=60)
    for _ in range(3):
        assert not g.check("192.168.1.5", "000000", "123456", now=100)
    assert g.locked("192.168.1.5", now=101)
    assert not g.check("192.168.1.5", "123456", "123456", now=101)   # even the right PIN waits
    assert g.check("192.168.1.5", "123456", "123456", now=200)
    assert not g.check("192.168.1.6", "", "", now=200)               # no PIN set → never open


def test_only_lan_clients():
    assert phone.allowed_client("192.168.0.10") and phone.allowed_client("10.0.0.2") and phone.allowed_client("127.0.0.1")
    assert not phone.allowed_client("8.8.8.8") and not phone.allowed_client("nonsense")


class FakeAssistant:
    def __init__(self):
        self.got = []

    def ask_remote(self, text):
        self.got.append(text)
        return "javob: " + text


def _post(url, body, origin=None):
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    if origin:
        req.add_header("Origin", origin)
    try:
        with urllib.request.urlopen(req, timeout=5) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())


def test_phone_server_roundtrip(monkeypatch):
    monkeypatch.delenv("HTTPS_PROXY", raising=False)
    monkeypatch.delenv("HTTP_PROXY", raising=False)
    monkeypatch.delenv("https_proxy", raising=False)
    monkeypatch.delenv("http_proxy", raising=False)
    monkeypatch.setenv("NO_PROXY", "*")
    fa = FakeAssistant()
    link = phone.PhoneLink({"phone_pin": "246810", "phone_port": 0}, fa)
    link.start()
    try:
        base = "http://127.0.0.1:%d" % link.server.server_address[1]
        with urllib.request.urlopen(base + "/", timeout=5) as r:
            assert b"Zukko" in r.read()
        assert _post(base + "/api/cmd", {"pin": "111111", "text": "salom"})[0] == 401
        code, data = _post(base + "/api/cmd", {"pin": "246810", "text": "bugungi rejam"})
        assert code == 200 and data["reply"] == "javob: bugungi rejam"
        assert _post(base + "/api/cmd", {"pin": "246810", "text": "x"}, origin="http://evil.example")[0] == 403
        assert fa.got == ["bugungi rejam"]
    finally:
        link.stop()


def test_clip_keeps_short_and_cuts_long():
    f = FakeFont()
    assert notch.clip("salom", f, 100) == "salom"
    out = notch.clip("juda uzun sarlavha matni", f, 80)
    assert out.endswith("…") and f.measure(out) <= 80


def test_keep_awake_toggles_without_crashing(monkeypatch):
    from zukko import sysctl
    monkeypatch.setattr(sysctl.shutil, "which", lambda name: None)    # no caffeinate here: still flips state
    k = sysctl.KeepAwake()
    assert k.toggle() is True and k.toggle() is False


def test_notch_buttons_defaults_custom_and_limit():
    assert notch.buttons_of({})[:3] == ["vision", "remind", "task"] and notch.buttons_of({})[-1] == "+"
    cfg = {"notch_buttons": ["vision", {"label": "Spotify", "cmd": "Spotifyni och"}, "nonsense", {"label": "x"}]}
    assert notch.buttons_of(cfg) == ["vision", {"label": "Spotify", "cmd": "Spotifyni och"}, "+"]
    full = {"notch_buttons": ["vision"] * 12}
    assert len(notch.buttons_of(full)) == notch.MAX_BUTTONS and "+" not in notch.buttons_of(full)


def test_button_templates_parse_to_real_commands():
    from zukko import intents
    from zukko.i18n import t
    assert intents.parse(t("nb_remind_cmd").replace("{}", "soat 18:30 da dorini")).name == "remind_at"
    assert intents.parse(t("nb_note_cmd").replace("{}", "non olish")).args["text"] == "non olish"
    timer = intents.parse(t("nb_remind_cmd").replace("{}", "10 daqiqadan keyin choy ichishni"))
    assert timer.args == {"seconds": 600, "label": "choy ichish"}
