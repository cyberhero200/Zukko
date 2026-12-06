import json

from zukko.agent import parse_reply
from zukko.brain import Brain
from zukko.intents import parse
from zukko.skills import Skills


def ai_brain():
    return Brain({"name": "Zukko", "ai": {"brain": "ollama", "providers": {}}})


def script(b, monkeypatch, replies):
    """The fake model answers with these replies in order and records what it saw."""
    seen = []
    it = iter(replies)

    def fake(name, messages, system, **kw):
        seen.append([dict(m) for m in messages])
        return next(it)
    monkeypatch.setattr(b.ai, "complete", fake)
    return seen


def test_parse_reply_tolerates_chatter():
    assert parse_reply('Sure! {"tool": "time", "args": {}} done') == {"tool": "time", "args": {}}
    assert parse_reply("Just text") == {"final": "Just text"}


def test_agent_uses_tools_then_answers(monkeypatch):
    b = ai_brain()
    seen = script(b, monkeypatch, [
        json.dumps({"thought": "hisoblayman", "tool": "calc_expr", "args": {"expression": "(2+3)*4"}}),
        json.dumps({"final": "Natija 20."}),
    ])
    steps = []
    b.on_progress = lambda n, total, what: steps.append(what)
    assert b.handle("beshni to'rtga ko'paytirib, keyin tushuntir").text == "Natija 20."
    assert "RESULT calc_expr: Javob: 20." in seen[1][-1]["content"]
    assert steps == ["hisoblayman"]


def test_agent_rejects_unknown_tools_and_repeats(monkeypatch):
    b = ai_brain()
    call = json.dumps({"tool": "calc_expr", "args": {"expression": "1+1*2"}})
    seen = script(b, monkeypatch, [
        json.dumps({"tool": "rm_rf", "args": {}}), call, call, json.dumps({"final": "3"})])
    assert b.handle("bir narsa qil").text == "3"
    assert "Unknown tool" in seen[1][-1]["content"]
    assert "already did" in seen[3][-1]["content"]


def test_agent_confirms_risky_tools(monkeypatch):
    b = ai_brain()
    called = []
    monkeypatch.setattr(b.skills, "shutdown", lambda: called.append(1) or "ok")
    script(b, monkeypatch, [json.dumps({"thought": "kompyuterni o'chiraman", "tool": "shutdown", "args": {}}),
                            json.dumps({"final": "O'chirilmoqda."})])
    r = b.handle("kvant fizikasini tugatdim endi dam olaman")
    assert "Davom etaymi" in r.text and not called
    assert b.handle("ha").text == "O'chirilmoqda."
    assert called == [1]


def test_agent_declined_risky_tool(monkeypatch):
    b = ai_brain()
    called = []
    monkeypatch.setattr(b.skills, "shutdown", lambda: called.append(1) or "ok")
    script(b, monkeypatch, [json.dumps({"tool": "shutdown", "args": {}})])
    b.handle("ishim tugadi")
    assert "Bekor" in b.handle("yo'q").text and not called


def test_agent_stops_at_step_limit(monkeypatch):
    b = ai_brain()
    replies = [json.dumps({"tool": "calc_expr", "args": {"expression": "%d+1" % i}}) for i in range(20)]
    script(b, monkeypatch, replies)
    assert "qadamlar tugadi" in b.handle("cheksiz vazifa").text


def test_agent_falls_back_to_router_when_model_is_down(monkeypatch):
    b = ai_brain()

    def boom(*a, **kw):
        raise OSError("connection refused")
    monkeypatch.setattr(b.ai, "complete", boom)
    monkeypatch.setattr(b.ai, "ask", lambda text, system_override=None: '{"answer": "Salom!"}')
    assert b.handle("kvant fizikasi nima").text == "Salom!"


def test_new_intents():
    assert parse("Soat 17:30 da suv ichishni eslat").args == {"at": "17:30", "text": "suv ichishni"}
    assert parse("hisobla (12.5*4)^2/3").name == "calc_expr"
    assert parse("internetdan Toshkent aholisi haqida ma'lumot top").args["query"] == "toshkent aholisi"
    assert parse("soat nechi").name == "time"


def test_calc_expr_is_safe():
    s = Skills({})
    assert s.calc_expr("sqrt(81)+2") == "Javob: 11."
    assert s.calc_expr("__import__('os')") == s.calc_expr("9**9**9")


def test_save_text_never_overwrites(tmp_path, monkeypatch):
    import zukko.skills as sk
    monkeypatch.setattr(sk, "folder_path", lambda key: str(tmp_path))
    s = Skills({})
    s.save_text("reja", "bir")
    s.save_text("reja", "ikki")
    files = sorted(p.name for p in tmp_path.rglob("*.md"))
    assert len(files) == 2
