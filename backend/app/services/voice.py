"""Voice: Groq Whisper STT + Edge TTS (cached MP3)."""
from __future__ import annotations

import asyncio
import hashlib
import time

from .. import config
from .llm import client

VOICES = {"hi": "hi-IN-SwaraNeural", "mr": "mr-IN-AarohiNeural", "en": "en-IN-NeerjaNeural",
          "gu": "gu-IN-DhwaniNeural", "bn": "bn-IN-TanishaaNeural", "ta": "ta-IN-PallaviNeural",
          "te": "te-IN-ShrutiNeural", "kn": "kn-IN-SapnaNeural", "ml": "ml-IN-SobhanaNeural", "ur": "ur-IN-GulNeural"}
SOUNDBOX_VOICE = "hi-IN-MadhurNeural"
DOMAIN_PROMPT = ("Kirana dukaan. Munimji, udhaar, hazaar, sau, rupaye, supplier, distributor, Paytm, Soundbox, "
                 "kiraya, dudh, cash, khata, loan, EMI, Ramesh, Sunil, Arif, Borivali.")


def stt(audio: bytes, filename: str, lang_hint: str | None = None) -> dict:
    t = time.time()
    # Hindi/Hinglish merchants: let Whisper auto-detect (code-mixing). Other languages: force the merchant's
    # onboarding language and drop the Hindi domain prompt, which otherwise biases decoding towards Hindi words.
    forced = lang_hint if lang_hint in ("mr", "gu", "ta", "te", "bn", "kn", "ml", "pa", "ur") else None
    kw = {"language": forced} if forced else {"prompt": DOMAIN_PROMPT}
    r = client().audio.transcriptions.create(file=(filename, audio), model=config.GROQ_STT_MODEL,
                                             response_format="verbose_json", **kw)
    text = getattr(r, "text", "") or (r.get("text") if isinstance(r, dict) else "")
    lang = getattr(r, "language", None) or (r.get("language") if isinstance(r, dict) else None)
    names = {"hindi": "hi", "marathi": "mr", "english": "en", "gujarati": "gu", "tamil": "ta", "telugu": "te", "bengali": "bn",
             "kannada": "kn", "malayalam": "ml", "punjabi": "pa", "urdu": "ur"}
    l = (lang or "").lower()
    code = l if len(l) == 2 else names.get(l, lang_hint or "hi")
    return {"text": text.strip(), "lang": code, "ms": int((time.time() - t) * 1000)}


async def tts_async(text: str, lang: str = "hi", voice: str | None = None) -> str:
    import edge_tts
    v = voice or VOICES.get(lang, VOICES["hi"])
    h = hashlib.sha1(f"{v}|{text}".encode()).hexdigest()[:16]
    path = config.STATIC / "tts" / f"{h}.mp3"
    if not path.exists():
        await edge_tts.Communicate(text, v, rate="+5%").save(str(path))
    return f"/static/tts/{h}.mp3"


def tts(text: str, lang: str = "hi", voice: str | None = None) -> str:
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(tts_async(text, lang, voice))
    raise RuntimeError("use tts_async inside the event loop")


def rupees_hi(n: float) -> str:
    return f"₹{int(round(n)):,}".replace(",", ",")
