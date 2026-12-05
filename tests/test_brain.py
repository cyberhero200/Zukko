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
    b = Brain({"name": "Zukko", "ai": {"brain": "chatgpt", "providers": {"chatgpt": {"api_key": "k"}}}})
    monkeypatch.setattr(b.ai, "ask", lambda text, system_override=None: '{"intent": "calc", "args": {"a": 7, "op": "*", "b": 6}}')
    assert b.handle("yetti marotaba olti qancha chiqadi").text == "Javob: 42."


def test_ai_router_shutdown_still_confirms(monkeypatch):
    b = Brain({"name": "Zukko", "ai": {"brain": "chatgpt", "providers": {"chatgpt": {"api_key": "k"}}}})
    monkeypatch.setattr(b.ai, "ask", lambda text, system_override=None: '{"intent": "shutdown", "args": {}}')
    assert "Rostdan" in b.handle("kompni tinchit").text


def test_ai_router_answer(monkeypatch):
    b = Brain({"name": "Zukko", "ai": {"brain": "chatgpt", "providers": {"chatgpt": {"api_key": "k"}}}})
    monkeypatch.setattr(b.ai, "ask", lambda text, system_override=None: '{"answer": "Amir Temur buyuk sarkarda."}')
    assert b.handle("Amir Temur kim").text == "Amir Temur buyuk sarkarda."


def test_delegate_runs_in_background_and_notifies(monkeypatch):
    import time
    got = []
    b = Brain({"name": "Zukko", "ai": {"providers": {"claude": {"api_key": "k"}}}}, notify=got.append)
    monkeypatch.setattr(b.ai, "run_task", lambda name, task: "Reja: 1) Kirish 2) Asosiy qism")
    r = b.handle("Claude'dan so'ra: referat rejasini yozib ber")
    assert "Claude" in r.text
    for _ in range(50):
        if got:
            break
        time.sleep(0.02)
    assert got and got[0].startswith("Claude javob berdi:") and "Kirish" in got[0]


def test_delegate_not_connected():
    b = Brain({"name": "Zukko"})
    assert "ulanmagan" in b.handle("ChatGPT'dan so'ra salom").text


def test_old_ai_config_is_migrated():
    from zukko.llm import AI
    cfg = {"ai": {"provider": "anthropic", "api_key": "sk", "model": "m"}}
    ai = AI(cfg)
    assert ai.brain == "claude" and cfg["ai"]["providers"]["claude"]["api_key"] == "sk" and ai.enabled


def test_memory_name_facts_forget(tmp_path, monkeypatch):
    from zukko import memory
    monkeypatch.setattr(memory, "FILE", tmp_path / "memory.json")
    import zukko.config as cfgmod
    monkeypatch.setattr(cfgmod, "CONFIG_FILE", tmp_path / "config.json")
    b = make()
    assert "Behruz" in b.handle("Ismim Behruz").text
    assert "Behruz" in b.handle("salom").text
    assert "Behruz" in b.handle("ismim nima").text
    assert b.handle("Men Samarqandda yashayman").text == "Eslab qoldim!"
    assert b.cfg.get("city") == "Samarkand"
    assert "Samarqandda" in b.handle("men haqimda nima bilasan").text
    assert b.handle("Samarqandni unut").text == "Unutdim."
    # memory survives a restart
    b2 = make()
    assert b2.memory.name == "Behruz"


def test_permissions_dry_run_and_audit(tmp_path, monkeypatch):
    from zukko import tools
    monkeypatch.setattr(tools, "AUDIT", tmp_path / "audit.log")
    b = Brain({"name": "Zukko", "permissions": {"system": False}})
    assert "ruxsat" in b.handle("ovozni ko'tar").text.lower()
    assert "ruxsat" in b.handle("kompyuterni o'chir").text.lower()
    b2 = Brain({"name": "Zukko", "permissions": {"dry_run": True}})
    assert "Sinov" in b2.handle("YouTube'ni och").text
    assert b2.handle("soat necha").text.startswith("Hozir soat")   # read tools still run
    log = tools.recent_audit()
    assert [e["outcome"] for e in log][-3:] == ["blocked", "dry-run", "ok"]


def test_plan_runs_steps_and_needs_approval_when_risky(monkeypatch):
    b = Brain({"name": "Zukko", "ai": {"brain": "chatgpt", "providers": {"chatgpt": {"api_key": "k"}}}})
    monkeypatch.setattr(b.ai, "route", lambda text: ("plan", [
        {"intent": "time", "args": {}, "why": "vaqt"}, {"intent": "date", "args": {}, "why": "sana"}]))
    monkeypatch.setattr(b.ai, "explain_results", lambda req, res: "Tayyor: " + " | ".join(r for _, r in res))
    r = b.handle("menga ikki xil malumot kerak")
    assert "Bajarildi" in r.text and "Hozir soat" in r.text
    monkeypatch.setattr(b.ai, "route", lambda text: ("plan", [{"intent": "shutdown", "args": {}, "why": "o'chirish"}]))
    assert "Bajaraymi" in b.handle("hammasini yop va o'chir").text
    assert "Bekor" in b.handle("yo'q").text


def test_untrusted_plan_args_are_validated():
    from zukko import tools
    assert tools.validate(tools.TOOLS["volume"], {"action": "rm -rf /"}) == {}
    assert tools.validate(tools.TOOLS["largest_files"], {"folder": "downloads", "count": "5", "evil": 1}) == {"folder": "downloads", "count": 5}
