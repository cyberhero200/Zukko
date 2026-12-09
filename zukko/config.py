"""Settings stored in ~/.zukko/config.json (created on first run)."""

from __future__ import annotations

import copy
import json
import os
import platform
from pathlib import Path

DATA_DIR = Path(os.environ.get("ZUKKO_HOME", Path.home() / ".zukko"))
CONFIG_FILE = DATA_DIR / "config.json"
NOTES_FILE = DATA_DIR / "eslatmalar.txt"
MODELS_DIR = DATA_DIR / "models"

# Small offline speech models from alphacephei.com (~300 MB RAM each).
MODELS = {
    "uz": ("vosk-model-small-uz-0.22", "49 MB"),
    "en": ("vosk-model-small-en-us-0.15", "40 MB"),
}
MODEL_NAME = MODELS["uz"][0]  # Uzbek is the main language
MODEL_URL = "https://alphacephei.com/vosk/models/%s.zip" % MODEL_NAME


def model_name(cfg: dict) -> str:
    return MODELS.get(cfg.get("language", "uz"), MODELS["uz"])[0]


def model_size(cfg: dict) -> str:
    return MODELS.get(cfg.get("language", "uz"), MODELS["uz"])[1]


def model_url(cfg: dict) -> str:
    return "https://alphacephei.com/vosk/models/%s.zip" % model_name(cfg)

DEFAULTS = {
    "name": "Zukko",
    "language": "uz",        # "uz" (main) or "en"
    "onboarded": False,      # first-run welcome guide shown?
    "ui_mode": "notch",      # "notch" (Zukko lives in the notch), "orb" (floating glass orb) or "window" (chat window)
    "notch_hub": True,       # pointer on the notch opens the panel (volume, music, timer, ask Zukko)
    "orb_position": "top",   # "top" (under the notch) or "bottom"
    "animations": True,
    "glass": True,             # macOS: Liquid Glass (macOS 26) / frosted glass window backgrounds
    "air_mouse": True,
    "air_mouse_speed": 1.0,    # 0.75 slow · 1.0 normal · 1.4 fast         # Vision mode: index finger moves the cursor, pinch clicks
    "wake_word": True,         # "Zukko" opens the mic in every mode, like "Hey Siri"
    "wake_chime": True,        # short sound when it starts listening
    "bilingual": True,         # also understand English (second small model, ~40 MB)
    "stt_engine": "auto",      # auto: offline Uzbek Whisper when downloaded, else Vosk · "vosk" · "whisper"
    "stt_cloud": False,        # ElevenLabs Scribe re-checks commands (needs the ElevenLabs key)
    "owner_only": False,       # ignore voices that aren't the enrolled owner's
    "owner_level": "normal",   # soft | normal | strict
    "owner_voice": None,       # 128-number voice print (stays local)
    "shortcuts": {},           # "focus mode" -> "slackni yop va eslatmalarni och"
    "routines": [],            # [{"id","kind":"daily|weekdays|interval","at":"HH:MM","every":sec,"ask":"..."}]
    "captions": True,          # big outlined subtitles of what you say, under the orb
    "notch": True,             # answers come out of the top of the screen (MacBook notch / Dynamic-Island pill)
    "plan_reminder_at": "09:00",   # daily study-plan reminder time
    "calendar_app": True,      # macOS: copy meetings into Calendar.app as well
    "phone_link": False,       # control Zukko from a phone browser on the same Wi-Fi (off until you switch it on)
    "phone_port": 8765,
    "phone_pin": "",           # generated when the phone link is switched on
    "telegram": {"api_id": "", "api_hash": "", "phone": ""},   # your own app keys from my.telegram.org
    "meeting_keep_audio": False,   # Meeting Copilot: delete the .wav once the transcript is written
    "caption_style": "auto",   # auto (follows dark/light mode) | dark | light
    "hud": platform.system() != "Linux",  # JARVIS-style HUD in the screen corners (needs transparency)      # turn off for very old PCs / reduced motion
    "auto_update": True,     # check GitHub for a new version on start (asks before installing)
    "skip_version": "",      # a version the user chose to skip
    # Spellings the speech model may produce when you say "Zukko".
    "wake_words": ["zukko", "zuko", "zukka", "sukko", "zuqqo", "zuqo", "zukku", "zucco", "zooko"],
    "listen_mode": "wake",   # "wake" = only after you say "Zukko" | "hotkey" = only after the shortcut
    "hotkeys_enabled": True,
    "hotkey_voice": "<ctrl>+<alt>+z",   # start talking (works in any app)
    "hotkey_type": "<ctrl>+<alt>+x",
    "hotkey_dictate": "<ctrl>+<alt>+d",   # dictate into any app
    "hotkey_screen": "<ctrl>+<alt>+s",    # circle part of the screen and ask    # open the quick type box
    "city": "Tashkent",
    "speak": True,
    "voice_engine": "auto",  # "auto" natural voice online + espeak offline | "neural" | "espeak"
    "voice_gender": "male",  # natural voice: "male" (Sardor) or "female" (Madina)
    "voice_speed": 145,      # espeak-ng words per minute
    "voice_pitch": 45,       # 0..99
    "voice_variant": "m3",   # espeak-ng variant: m1..m7 (male), f1..f5 (female)
    "espeak_path": "",       # leave empty to auto-detect
    "model_path": "",        # leave empty to use ~/.zukko/models/<model for language>
    "ai": {
        # Optional AI connections (Settings → AI). "brain" helps understand requests;
        # any connected provider can take tasks: "Claude'dan so'ra: ..."
        "brain": "none",     # none | chatgpt | claude | gemini | ollama | custom
        "providers": {},     # filled with defaults on first run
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
    cfg = copy.deepcopy(DEFAULTS)
    if CONFIG_FILE.exists():
        try:
            cfg = _merge(copy.deepcopy(DEFAULTS), json.loads(CONFIG_FILE.read_text(encoding="utf-8")))
        except (ValueError, OSError):
            pass
    else:
        save(cfg)
    if cfg.get("ui_mode") == "orb" and not cfg.get("ui_v27"):   # 2.7: the notch replaces the top orb, once
        cfg["ui_mode"], cfg["ui_v27"] = "notch", True
        save(cfg)
    if cfg.pop("wake_word_enabled", None) is False:  # old setting from 0.1-0.4
        cfg["listen_mode"] = "hotkey"
    from .i18n import set_lang
    set_lang(cfg.get("language", "uz"))
    return cfg


def save(cfg: dict) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    clean = {k: v for k, v in cfg.items() if not str(k).startswith("_")}  # "_..." = this run only
    CONFIG_FILE.write_text(json.dumps(clean, ensure_ascii=False, indent=2), encoding="utf-8")


def model_dir(cfg: dict) -> Path:
    if cfg.get("model_path") and cfg.get("language", "uz") == "uz":
        return Path(cfg["model_path"])
    return MODELS_DIR / model_name(cfg)
