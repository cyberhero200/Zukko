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
    assert "tushunmadim" in make().handle("kvant fizikasi").text or "o'rganmadim" in make().handle("kvant fizikasi").text


def test_calc_and_divide_by_zero():
    b = make()
    assert b.handle("yigirma besh qo'shuv besh necha").text == "Javob: 30."
    assert "Nolga" in b.handle("besh bo'linsa nol necha").text
