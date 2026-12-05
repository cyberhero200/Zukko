"""Optional free-form chat through a LOCAL Ollama model (no cloud, no keys).

Off by default. Turn on in ~/.zukko/config.json -> "llm": {"enabled": true}
after installing Ollama (https://ollama.com) and running e.g.
``ollama pull qwen2.5:1.5b``.
"""

from __future__ import annotations

import json
import urllib.request

SYSTEM = (
    "Sen {name} — o'zbek tilidagi kompyuter yordamchisisan. "
    "Har doim faqat o'zbek tilida, lotin yozuvida javob ber. "
    "Javoblaring qisqa (1-3 gap), do'stona va biroz hazil aralash bo'lsin. "
    "Markdown, ro'yxat yoki emoji ishlatma: javobing ovoz chiqarib o'qiladi."
)


class LocalLLM:
    def __init__(self, cfg: dict):
        self.cfg = cfg
        self.history = []

    @property
    def enabled(self) -> bool:
        return bool(self.cfg.get("llm", {}).get("enabled"))

    def ask(self, text: str):
        llm = self.cfg.get("llm", {})
        self.history.append({"role": "user", "content": text})
        self.history = self.history[-8:]
        body = {
            "model": llm.get("model", "qwen2.5:1.5b"),
            "stream": False,
            "messages": [{"role": "system", "content": SYSTEM.format(name=self.cfg.get("name", "Zukko"))}] + self.history,
        }
        req = urllib.request.Request(
            llm.get("url", "http://localhost:11434").rstrip("/") + "/api/chat",
            data=json.dumps(body).encode("utf-8"),
            headers={"Content-Type": "application/json"},
        )
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                answer = json.loads(r.read().decode("utf-8"))["message"]["content"].strip()
        except Exception:
            return None
        self.history.append({"role": "assistant", "content": answer})
        return answer
