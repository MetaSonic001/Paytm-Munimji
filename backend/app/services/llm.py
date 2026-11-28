"""Groq (open-weight models) helpers: JSON extraction, English pivot translation.
Everything degrades gracefully when GROQ_API_KEY is missing."""
from __future__ import annotations

import json
import re
import time

from .. import config

LANG_NAMES = {"hi": "Hindi", "mr": "Marathi", "en": "English", "gu": "Gujarati", "bn": "Bengali", "ta": "Tamil",
              "te": "Telugu", "kn": "Kannada", "ml": "Malayalam", "pa": "Punjabi", "ur": "Urdu"}
_client = None


class NoLLM(RuntimeError):
    pass


def client():
    global _client
    if not config.has_groq():
        raise NoLLM("GROQ_API_KEY not set")
    if _client is None:
        from groq import Groq
        _client = Groq(api_key=config.GROQ_API_KEY)
    return _client


def chat(messages: list[dict], model: str | None = None, json_mode: bool = False, temperature: float = 0.2,
         max_tokens: int = 1200) -> str:
    kw = {"response_format": {"type": "json_object"}} if json_mode else {}
    models = [model or config.GROQ_MODEL]
    if models[0] != config.GROQ_MODEL:
        models.append(config.GROQ_MODEL)
    last = None
    for m in models:
        try:
            extra = {"reasoning_effort": "low"} if "gpt-oss" in m else {}
            r = client().chat.completions.create(model=m, messages=messages, temperature=temperature,
                                                 max_tokens=max_tokens + 1500, **kw, **extra)
            out = r.choices[0].message.content or ""
            if out.strip():
                return out
            last = RuntimeError("empty completion")
        except NoLLM:
            raise
        except Exception as e:  # model id not available -> try main model
            last = e
    raise last  # type: ignore[misc]


def chat_json(system: str, user: str, model: str | None = None) -> dict:
    txt = chat([{"role": "system", "content": system + "\nReturn only valid JSON."},
                {"role": "user", "content": user}], model=model, json_mode=True)
    try:
        return json.loads(txt)
    except Exception:
        m = re.search(r"\{.*\}", txt, re.S)
        return json.loads(m.group(0)) if m else {}


def translate_in(text: str, hint_lang: str | None = None) -> dict:
    """Merchant utterance (any language/script) -> clean English + entities. Numbers never altered."""
    t = time.time()
    sys = ("You translate a small Indian shopkeeper's spoken message into clear English for an assistant. "
           "The text may be speech-to-text output in Devanagari or romanised Hindi/Marathi with spelling errors. "
           "Keep every number and person/shop name exactly; convert spoken numbers to digits (e.g. 'chaar hazaar do sau' -> 4200). "
           "Glossary: udhaar/udhar/उधार = money CUSTOMERS OWE THE SHOP (receivables), not a bank loan; "
           "karz/karja/loan/कर्ज = a loan; kam padega/kami = will fall short (cash shortfall); hisaab = accounts; "
           "byaaj/vyaaj = interest; doodhwala = milk supplier; kiraya = rent; maal = stock. "
           "Weekdays: somvaar=Monday, mangalvaar=Tuesday, budhvaar=Wednesday, guruvaar/guruvar/brihaspativaar=Thursday, "
           "shukravaar=Friday, shanivaar=Saturday, ravivaar/itvaar=Sunday. "
           "Detect the language (ISO code: hi, mr, en, gu, ...). Marathi cues: 'aahe', 'kiti', 'ghetla', 'lagel', 'kay', 'mala', 'tar'. "
           'JSON: {"english": str, "lang": str, "intent": one of [ask_forecast, log_cash, ask_udhaar, ask_loan, '
           'approve_plan, general], "amounts": [numbers], "names": [str]}')
    out = chat_json(sys, f"Language hint: {hint_lang or 'unknown'}\nMessage: {text}", model=config.GROQ_FAST_MODEL)
    out["ms"] = int((time.time() - t) * 1000)
    return out


def translate_out(english: str, lang: str) -> str:
    if lang == "en" or not english:
        return english
    name = LANG_NAMES.get(lang, "Hindi")
    sys = (f"Translate the assistant's English reply into simple, warm, spoken {name} as a respectful shop helper "
           f"('aap'). Use {'Devanagari' if lang in ('hi', 'mr') else 'native'} script. Keep all ₹ amounts as digits with ₹ "
           "(e.g. ₹8,400) and keep names. Keep weekdays and dates exactly as in the English (Thursday = गुरुवार). Keep it short for speech. Output only the translation.")
    try:
        out = chat([{"role": "system", "content": sys}, {"role": "user", "content": english}],
                   model=config.GROQ_FAST_MODEL, temperature=0.3, max_tokens=500).strip()
        return out or english
    except Exception:
        return english


def clean(text: str) -> str:
    """Strip markdown so text reads and speaks naturally."""
    text = re.sub(r"[*_`#]+", "", text)
    text = text.replace("‑", "-").replace("–", "-")
    return re.sub(r"[ \t]+", " ", text).strip()


def amounts_in(text: str) -> set[int]:
    return {int(x.replace(",", "")) for x in re.findall(r"₹\s?([\d,]{3,})", text) if x.replace(",", "").isdigit()}


def numbers_in(text: str) -> set[int]:
    return {int(x.replace(",", "")) for x in re.findall(r"\d[\d,]*", text) if x.replace(",", "").isdigit()}


def numbers_safe(source: str, translated: str) -> bool:
    """Policy R8: every ₹ amount in the output must exist in the source."""
    return amounts_in(translated) <= (amounts_in(source) | numbers_in(source) | {0})


def enforce_r8(reply: str, tool_text: str) -> tuple[str, list[int]]:
    """Drop any sentence whose ₹ amount did not come from a tool result (with ±1 rounding)."""
    allowed = numbers_in(tool_text)
    allowed |= {round(float(x)) for x in re.findall(r"\d+\.\d+", tool_text)}
    ok_sent, bad = [], []
    for s in re.split(r"(?<=[.!?।])\s+", reply):
        amts = amounts_in(s)
        missing = [a for a in amts if not any(abs(a - b) <= 1 for b in allowed)]
        if missing:
            bad += missing
        else:
            ok_sent.append(s)
    return (" ".join(ok_sent) if ok_sent else reply), bad
