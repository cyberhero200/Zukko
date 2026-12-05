"""Settings stored in ~/.zukko/config.json (created on first run)."""

from __future__ import annotations

import json
import os
from pathlib import Path

DATA_DIR = Path(os.environ.get("ZUKKO_HOME", Path.home() / ".zukko"))
CONFIG_FILE = DATA_DIR / "config.json"
NOTES_FILE = DATA_DIR / "eslatmalar.txt"
MODELS_DIR = DATA_DIR / "models"

# Small offline Uzbek speech model from alphacephei.com (49 MB, ~300 MB RAM).
MODEL_NAME = "vosk-model-small-uz-0.22"
MODEL_URL = "https://alphacephei.com/vosk/models/%s.zip" % MODEL_NAME

DEFAULTS = {
    "name": "Zukko",
    # Spellings the speech model may produce when you say "Zukko".
    "wake_words": ["zukko", "zuko", "zukka", "sukko", "zuqqo", "zuqo", "zukku"],
    "wake_word_enabled": True,
    "city": "Tashkent",
    "speak": True,
    "voice_speed": 150,      # espeak-ng words per minute
    "voice_pitch": 45,       # 0..99
    "voice_variant": "m3",   # espeak-ng variant: m1..m7 (male), f1..f5 (female)
    "espeak_path": "",       # leave empty to auto-detect
    "model_path": "",        # leave empty to use ~/.zukko/models/<MODEL_NAME>
    "llm": {
        # Optional free chat through a local Ollama model. Off by default
        # because it needs a stronger PC (4+ GB RAM).
        "enabled": False,
        "url": "http://localhost:11434",
        "model": "qwen2.5:1.5b",
    },
}


def _merge(base: dict, extra: dict) -> dict:
    out = dict(base)
    for k, v in extra.items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = _merge(out[k], v)
        else:
            out[k] = v
    return out


def load() -> dict:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    cfg = dict(DEFAULTS)
    if CONFIG_FILE.exists():
        try:
            cfg = _merge(DEFAULTS, json.loads(CONFIG_FILE.read_text(encoding="utf-8")))
        except (ValueError, OSError):
            pass
    else:
        save(cfg)
    return cfg


def save(cfg: dict) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    CONFIG_FILE.write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")


def model_dir(cfg: dict) -> Path:
    return Path(cfg.get("model_path") or (MODELS_DIR / MODEL_NAME))
