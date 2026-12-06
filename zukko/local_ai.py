"""One-click AI on this computer, through Ollama (free, offline, no key).

Zukko never bundles a model (that would make the app 2 GB and too heavy for old PCs);
it only finds Ollama, starts it, and downloads one small model that fits the RAM.
"""

from __future__ import annotations

import json
import os
import platform
import shutil
import subprocess
import time
import urllib.request

OS = platform.system()
URL = "http://localhost:11434"
DOWNLOAD = "https://ollama.com/download"


def pick_model() -> str:
    """A model that fits: ~1 GB for small machines, ~2 GB otherwise."""
    try:
        import psutil
        gb = psutil.virtual_memory().total / 1024 ** 3
    except Exception:
        gb = 8
    return "qwen2.5:1.5b" if gb < 7 else "qwen2.5:3b"


def _get(path: str, timeout: float = 2.0):
    with urllib.request.urlopen(URL + path, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def running() -> bool:
    try:
        _get("/api/tags")
        return True
    except Exception:
        return False


def models() -> list:
    try:
        return [m.get("name", "") for m in _get("/api/tags").get("models", [])]
    except Exception:
        return []


def installed() -> bool:
    if shutil.which("ollama"):
        return True
    if OS == "Darwin":
        return os.path.isdir("/Applications/Ollama.app") or os.path.isdir(os.path.expanduser("~/Applications/Ollama.app"))
    if OS == "Windows":
        return os.path.isfile(os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs", "Ollama", "ollama app.exe"))
    return False


def start() -> None:
    flags = {"stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL}
    if OS == "Darwin":
        subprocess.Popen(["open", "-g", "-a", "Ollama"], **flags)
    elif OS == "Windows":
        app = os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs", "Ollama", "ollama app.exe")
        if os.path.isfile(app):
            os.startfile(app)  # type: ignore[attr-defined]
        else:
            subprocess.Popen(["ollama", "serve"], creationflags=0x08000000, **flags)
    else:
        subprocess.Popen(["ollama", "serve"], start_new_session=True, **flags)


def pull(model: str, progress=None) -> None:
    """Download a model, calling progress(percent) while it streams."""
    req = urllib.request.Request(URL + "/api/pull", data=json.dumps({"name": model}).encode("utf-8"),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=3600) as r:
        for line in r:
            try:
                data = json.loads(line.decode("utf-8"))
            except ValueError:
                continue
            if data.get("error"):
                raise RuntimeError(data["error"])
            total, done = data.get("total"), data.get("completed")
            if progress and total and done:
                progress(int(done * 100 / total))


def setup(progress) -> str:
    """Make local AI ready. progress(key, **kw) gets i18n keys. Returns the model name.

    Raises LookupError when Ollama is not installed (caller opens the download page)."""
    if not running():
        if not installed():
            raise LookupError("ollama")
        progress("ollama_starting")
        start()
        for _ in range(40):
            time.sleep(0.5)
            if running():
                break
        else:
            raise RuntimeError("Ollama did not start")
    have = models()
    # Reuse a model that is already there (no download) when it is one we know works.
    for name in have:
        if name.split(":")[0] in ("qwen2.5", "qwen3", "llama3.2", "gemma3", "phi4-mini"):
            return name
    model = pick_model()
    progress("ollama_pulling", pct=0)
    pull(model, lambda p: progress("ollama_pulling", pct=p))
    return model
