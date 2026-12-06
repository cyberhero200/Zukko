import os
import tempfile

# Keep tests away from the real ~/.zukko (memory, config, notes).
os.environ.setdefault("ZUKKO_HOME", tempfile.mkdtemp(prefix="zukko-test-"))


import pytest as _pytest


@_pytest.fixture(autouse=True)
def _no_real_ai_calls(monkeypatch):
    """Tests never reach real AI services; a test that needs a model patches complete() itself."""
    def offline(*a, **kw):
        raise OSError("offline in tests")
    monkeypatch.setattr("zukko.llm.AI.complete", offline)
