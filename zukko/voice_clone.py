"""Speak in YOUR voice (optional, online): ElevenLabs voice cloning + speech.

1. Settings → Voice → "My voice": paste an ElevenLabs API key.
2. Press "Record my voice": read the text on screen for ~1 minute.
3. Zukko uploads that one recording to ElevenLabs (Instant Voice Cloning), gets a voice id,
   and from then on answers in your voice. Eleven's newer models speak Uzbek.

Privacy: the recording and the reply texts go to ElevenLabs (their terms apply); the key is
stored only in ~/.zukko/config.json. Instant cloning needs a paid ElevenLabs plan.
"""

from __future__ import annotations

import io
import json
import time
import urllib.error
import urllib.request
import uuid
import wave

from .net import urlopen

API = "https://api.elevenlabs.io/v1"
MODELS = ("eleven_v3", "eleven_multilingual_v2")

SCRIPT_UZ = ("Assalomu alaykum! Men hozir o'z ovozimni yozib olyapman, toki Zukko men bilan mening ovozimda "
             "gaplashsin. Bugun havo juda yaxshi, quyosh charaqlab turibdi. Ertalab choy ichib, kitob o'qidim, "
             "keyin do'stlarim bilan uchrashdim. Toshkent, Samarqand, Buxoro va Xiva — O'zbekistonning eng go'zal "
             "shaharlari. Bir, ikki, uch, to'rt, besh, olti, yetti, sakkiz, to'qqiz, o'n. Soat to'qqizda dars "
             "boshlanadi, o'n ikkida tushlik qilamiz. Kompyuterim tez ishlaydi, internet ham yaxshi. Rahmat, "
             "ko'rishguncha! Yana bir bor: bu mening ovozim, uni faqat o'zim uchun ishlataman.")
SCRIPT_EN = ("Hello! I'm recording my voice so that Zukko can talk to me in my own voice. The weather is lovely "
             "today and the sun is shining. This morning I had tea, read a book, and met my friends. One, two, "
             "three, four, five, six, seven, eight, nine, ten. Class starts at nine and lunch is at twelve. "
             "My computer is fast and the internet works well. Thank you, see you soon! Once again: this is my "
             "voice, and I only use it for myself.")


class CloneError(Exception):
    pass


def record(seconds: int = 60, progress=None, stop=None, rate: int = 44100) -> bytes:
    """Record from the microphone; returns WAV bytes. progress(seconds_left, level 0..1)."""
    import array
    import sounddevice as sd
    frames = []
    level = {"v": 0.0}

    def cb(indata, n, t, status):
        data = bytes(indata)
        frames.append(data)
        s = array.array("h", data)
        if s:
            level["v"] = min(1.0, max(max(s), -min(s)) / 20000.0)

    start = time.time()
    with sd.RawInputStream(samplerate=rate, channels=1, dtype="int16", blocksize=2048, callback=cb):
        while time.time() - start < seconds:
            if stop and stop():
                break
            if progress:
                progress(max(0, int(seconds - (time.time() - start))), level["v"])
            time.sleep(0.1)
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(b"".join(frames))
    return buf.getvalue()


def _request(url, key, data=None, headers=None, timeout=60):
    h = {"xi-api-key": key, "User-Agent": "zukko"}
    h.update(headers or {})
    req = urllib.request.Request(url, data=data, headers=h, method="POST" if data is not None else "GET")
    try:
        with urlopen(req, timeout=timeout) as r:
            return r.read()
    except urllib.error.HTTPError as e:
        try:
            detail = json.loads(e.read().decode("utf-8")).get("detail")
            msg = detail.get("message") if isinstance(detail, dict) else str(detail)
        except Exception:
            msg = str(e)
        raise CloneError("%s (%s)" % (msg or "error", e.code))


def check_key(key: str) -> bool:
    try:
        _request(API + "/user", key, timeout=15)
        return True
    except Exception:
        return False


def clone(key: str, name: str, wav: bytes) -> str:
    """Upload one recording, return the new voice id."""
    boundary = "----zukko" + uuid.uuid4().hex
    parts = []

    def field(n, v):
        parts.append(("--%s\r\nContent-Disposition: form-data; name=\"%s\"\r\n\r\n%s\r\n" % (boundary, n, v)).encode("utf-8"))

    field("name", name)
    field("remove_background_noise", "true")
    field("description", "Zukko voice")
    parts.append(("--%s\r\nContent-Disposition: form-data; name=\"files\"; filename=\"voice.wav\"\r\n"
                  "Content-Type: audio/wav\r\n\r\n" % boundary).encode("utf-8") + wav + b"\r\n")
    parts.append(("--%s--\r\n" % boundary).encode("utf-8"))
    body = b"".join(parts)
    raw = _request(API + "/voices/add", key, body, {"Content-Type": "multipart/form-data; boundary=" + boundary}, 120)
    vid = json.loads(raw.decode("utf-8")).get("voice_id")
    if not vid:
        raise CloneError("no voice id")
    return vid


def speak_mp3(key: str, voice_id: str, text: str, lang: str = "uz", model: str = "") -> bytes:
    """Text → mp3 in the cloned voice. Tries the newest model first."""
    last = None
    for m in ([model] if model else []) + [x for x in MODELS if x != model]:
        for with_lang in (True, False):
            body = {"text": text, "model_id": m}
            if with_lang:
                body["language_code"] = lang
            try:
                return _request("%s/text-to-speech/%s?output_format=mp3_44100_128" % (API, voice_id), key,
                                json.dumps(body).encode("utf-8"), {"Content-Type": "application/json",
                                                                   "Accept": "audio/mpeg"}, 30)
            except CloneError as e:
                last = e
                if "(401)" in str(e) or "(402)" in str(e) or "quota" in str(e).lower():
                    raise
    raise last or CloneError("tts failed")
