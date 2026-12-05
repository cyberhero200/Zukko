from zukko.brain import Brain


def make():
    return Brain({"name": "Zukko", "llm": {"enabled": False}})


def test_shutdown_needs_confirmation(monkeypatch):
    b = make()
    called = []
    monkeypatch.setattr(b.skills, "shutdown", lambda: called.append(1) or "ok")
    assert "Rostdan" in b.handle("kompyuterni o'chir").text
    assert "Bekor" in b.handle("yo'q").text
    assert not called
    b.handle("kompyuterni o'chir")
    assert b.handle("ha").text == "ok"
    assert called


def test_exit_and_sleep():
    b = make()
    assert b.handle("xayr").exit
    assert b.handle("uxla").sleep


def test_unknown_is_honest():
    text = make().handle("kvant fizikasi").text
    assert "tushunmadim" in text or "o'rganmadim" in text


def test_calc_and_divide_by_zero():
    b = make()
    assert b.handle("yigirma besh qo'shuv besh necha").text == "Javob: 30."
    assert "Nolga" in b.handle("besh bo'linsa nol necha").text


def test_ai_router_maps_misheard_request(monkeypatch):
    b = Brain({"name": "Zukko", "ai": {"provider": "openai"}})
    monkeypatch.setattr(b.ai, "ask", lambda text, system_override=None: '{"intent": "calc", "args": {"a": 7, "op": "*", "b": 6}}')
    assert b.handle("yetti marotaba olti qancha chiqadi").text == "Javob: 42."


def test_ai_router_shutdown_still_confirms(monkeypatch):
    b = Brain({"name": "Zukko", "ai": {"provider": "openai"}})
    monkeypatch.setattr(b.ai, "ask", lambda text, system_override=None: '{"intent": "shutdown", "args": {}}')
    assert "Rostdan" in b.handle("kompni tinchit").text


def test_ai_router_answer(monkeypatch):
    b = Brain({"name": "Zukko", "ai": {"provider": "openai"}})
    monkeypatch.setattr(b.ai, "ask", lambda text, system_override=None: '{"answer": "Amir Temur buyuk sarkarda."}')
    assert b.handle("Amir Temur kim").text == "Amir Temur buyuk sarkarda."
