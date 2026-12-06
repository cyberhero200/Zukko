"""Optional cloud speech recognition (ElevenLabs Scribe) for much better Uzbek.

Only used when Settings → Voice → "Accurate recognition" is on and an ElevenLabs key is set,
and only for the phrase after the wake word (never for idle room audio). Falls back to the
offline Vosk text on any error or after a few seconds.
"""

from __future__ import annotations

import io
import json
import uuid
import wave

URL = "https://api.elevenlabs.io/v1/speech-to-text"


def _wav(pcm: bytes, rate: int = 16000) -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(pcm)
    return buf.getvalue()


def transcribe(key: str, pcm: bytes, lang: str = "uz", timeout: float = 6.0):
    import urllib.request
    from .net import urlopen
    boundary = "----zukko" + uuid.uuid4().hex
    fields = {"model_id": "scribe_v1", "language_code": "uzb" if lang == "uz" else "eng", "tag_audio_events": "false"}
    body = b""
    for k, v in fields.items():
        body += ("--%s\r\nContent-Disposition: form-data; name=\"%s\"\r\n\r\n%s\r\n" % (boundary, k, v)).encode()
    body += ("--%s\r\nContent-Disposition: form-data; name=\"file\"; filename=\"phrase.wav\"\r\n"
             "Content-Type: audio/wav\r\n\r\n" % boundary).encode() + _wav(pcm) + b"\r\n"
    body += ("--%s--\r\n" % boundary).encode()
    req = urllib.request.Request(URL, data=body, method="POST", headers={
        "xi-api-key": key, "User-Agent": "zukko", "Content-Type": "multipart/form-data; boundary=" + boundary})
    try:
        with urlopen(req, timeout=timeout) as r:
            text = (json.loads(r.read().decode("utf-8")).get("text") or "").strip()
        return text or None
    except Exception:
        return None
