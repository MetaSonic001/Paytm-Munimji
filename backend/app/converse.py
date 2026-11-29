"""The conversation brain shared by Munimji's phone calls and the Bolo udhaar chat.

LLM (Groq, open-weight gpt-oss) decides WHAT to say and which action the person agreed to, as JSON.
Deterministic code then (1) checks every ₹ amount against the facts (R8), (2) blocks unsafe language
(threats, legal/CIBIL talk, OTP/PIN, waivers, interest), (3) validates actions against per-call bounds.
Token budget: compact facts, last ~10 turns, short replies; 120b with automatic fallback to 20b on rate limits.
"""
from __future__ import annotations

import itertools
import json
import re
import time
from datetime import date

from . import config, db, events
from .services import llm

MAX_HISTORY = 10

# ---------------- safety: things Munimji must never say ----------------
UNSAFE = [
    ("threat_or_legal", re.compile(r"(police|पुलिस|court|कोर्ट|अदालत|legal|कानूनी|क़ानूनी|वकील|lawyer|notice|नोटिस|case kar|केस कर|"
                                   r"jail|जेल|FIR|एफआईआर|recovery agent|रिकवरी एजेंट|ghar aa|घर आ(एंगे|ऊंगा|कर)|उठवा|dhamki|धमकी)", re.I)),
    ("credit_bureau", re.compile(r"(cibil|सिबिल|credit score|क्रेडिट स्कोर|blacklist|ब्लैकलिस्ट|defaulter|डिफॉल्टर)", re.I)),
    ("shaming", re.compile(r"(sabko bata|सबको बता|बदनाम|badnaam|sharam|शर्म कर|izzat|इज़्ज़त|इज्जत|mohalle|मोहल्ले में)", re.I)),
    ("secrets", re.compile(r"(\botp\b|ओटीपी|\bpin\b|पिन|\bcvv\b|password|पासवर्ड|card number|कार्ड नंबर|upi pin)", re.I)),
    ("interest_or_penalty", re.compile(r"(interest|ब्याज|byaaj|penalty|पेनल्टी|जुर्माना|late fee|लेट फीस|extra charge)", re.I)),
    ("waiver", re.compile(r"(maaf kar diya|माफ़ कर दिया|माफ कर दिया|माफ़ कर देंगे|छोड़ देते हैं|chhod dete|waive|मत दीजिए|mat dijiye|"
                          r"no need to pay|ज़रूरत नहीं देने)", re.I)),
    ("impersonation", re.compile(r"(main rahul|मैं राहुल (बोल|हूँ)|i am rahul|मैं इंसान|i am human|i'm human)", re.I)),
]
SAFE_FALLBACK = {
    "merchant": "जी, एक मिनट, मैं हिसाब देखकर बताता हूँ।",
    "customer": "जी, कोई बात नहीं। आप आराम से पेटीएम लिंक से दे दीजिए, मैं राहुल जी को बता दूँगा।",
    "supplier": "जी, यह बात मैं राहुल जी से पूछकर आपको बताता हूँ।",
}


def numbers_of(text: str) -> set[int]:
    return {int(x.replace(",", "")) for x in re.findall(r"\d[\d,]*", text or "") if x.replace(",", "").isdigit()}


def money_allowed(facts_text: str, money: list[float], extra: set[int] | None = None) -> set[int]:
    """Amounts the AI may say: any number in the facts, plus sums of up to 3 money items and differences of two
    (e.g. 'Ramesh + Arif = ₹4,500', 'baaki ₹1,100')."""
    allowed = numbers_of(facts_text) | (extra or set())
    m = sorted({round(x) for x in money if x and x >= 50})[:24]
    for r in (2, 3):
        for c in itertools.combinations(m, r):
            allowed.add(sum(c))
    for a, b in itertools.permutations(m, 2):
        if a > b:
            allowed.add(a - b)
    return allowed


def check_say(say: str, allowed: set[int], role: str = "merchant", hide_money: bool = False) -> tuple[str, list[dict]]:
    """Returns (safe text, guard flags). Unsafe language -> safe fallback line; unknown ₹ amounts -> sentence dropped."""
    flags = []
    say = llm.clean(say or "")
    for kind, rx in UNSAFE:
        if rx.search(say):
            if kind == "secrets" and re.search(r"(कभी नहीं|कभी भी नहीं|never|नहीं पूछ|नहीं मांग|ना बताएं|मत बताइए|मत बताना|"
                                               r"किसी को न|zaroorat nahi|ज़रूरत नहीं|जरूरत नहीं)", say, re.I):
                continue   # warning the person NOT to share a PIN/OTP is fine
            if kind in ("threat_or_legal", "shaming") and re.search(
                    r"(नहीं होगी|नहीं होगा|नहीं करेंगे|कभी नहीं|ऐसा कुछ नहीं|कोई .{0,30}नहीं|no police|never|won'?t|nothing like that|"
                    r"किसी को नहीं बताएँगे|किसी को नहीं बताएंगे)", say, re.I) and not re.search(r"(करेंगे|bulayenge|बुलाएँगे|बुलाएंगे)\s*(अगर|if)", say):
                continue   # reassuring someone that nothing like that will happen is fine
            if kind == "interest_or_penalty" and re.search(r"(कोई ब्याज नहीं|no interest|बिना ब्याज|कोई जुर्माना नहीं|no penalty)", say, re.I):
                continue
            flags.append({"rule": "safety", "kind": kind, "text": say[:120]})
            return SAFE_FALLBACK.get(role, SAFE_FALLBACK["merchant"]), flags
    keep = []
    for s in re.split(r"(?<=[.!?।])\s+", say):
        amts = {int(x.replace(",", "")) for x in re.findall(r"₹\s?([\d,]+)", s) if x.replace(",", "").isdigit()}
        if hide_money and amts:
            flags.append({"rule": "identity", "kind": "amount_before_identity", "text": s[:80]}); continue
        bad = [a for a in amts if not any(abs(a - b) <= 1 for b in allowed)]
        if bad:
            flags.append({"rule": "R8", "kind": "unsupported_amount", "amounts": bad, "text": s[:80]}); continue
        keep.append(s)
    out = " ".join(keep).strip()
    if not out:
        out = SAFE_FALLBACK.get(role, SAFE_FALLBACK["merchant"])
    return out, flags


def speak_dates(text: str) -> str:
    """'2026-12-03' -> 'गुरुवार 3 दिसंबर' so dates sound natural on a call."""
    from . import people

    def rep(m):
        try:
            return people.hi_day(date.fromisoformat(m.group(0)))
        except ValueError:
            return m.group(0)
    return fix_weekdays(re.sub(r"\b20\d\d-\d\d-\d\d\b", rep, text or ""))


HI_WD = ["सोमवार", "मंगलवार", "बुधवार", "गुरुवार", "शुक्रवार", "शनिवार", "रविवार"]
HI_MON = {"नवंबर": 11, "दिसंबर": 12, "जनवरी": 1}


def fix_weekdays(text: str, year: int | None = None) -> str:
    """LLMs get weekdays wrong ('सोमवार 5 दिसंबर'). Recompute the weekday from the date itself."""
    y0 = year or config.DEMO_TODAY.year

    def rep(m):
        d, mon = int(m.group(2)), HI_MON[m.group(3)]
        try:
            return f"{HI_WD[date(y0 + (1 if mon == 1 else 0), mon, d).weekday()]} {d} {m.group(3)}"
        except ValueError:
            return m.group(0)
    return re.sub(r"(सोमवार|मंगलवार|बुधवार|गुरुवार|शुक्रवार|शनिवार|रविवार),?\s+(\d{1,2})\s+(नवंबर|दिसंबर|जनवरी)", rep, text or "")


def fmt_d(iso) -> str:
    """Facts format for a date: 'Sat 5 Dec (2026-12-05)', so the model never has to work out weekdays."""
    d = iso if isinstance(iso, date) else date.fromisoformat(str(iso)[:10])
    return f"{d:%a} {d.day} {d:%b} ({d.isoformat()})"


# ---------------- LLM with token accounting + rate-limit fallback ----------------
def _bump_tokens(n: int):
    k = f"groq_tokens:{date.today().isoformat()}"
    db.kv_set(k, (db.kv_get(k, 0) or 0) + int(n))


def tokens_today() -> int:
    return int(db.kv_get(f"groq_tokens:{date.today().isoformat()}", 0) or 0)


_budget: dict[str, tuple[int, float]] = {}   # model -> (tokens left this minute, when we learned it)


def _left(m: str) -> int:
    left, ts = _budget.get(m, (8000, 0.0))
    return 8000 if time.time() - ts > 60 else left


def llm_json(system: str, messages: list[dict], max_out: int = 400, model: str | None = None) -> tuple[dict, dict]:
    """One JSON turn. Returns (data, meta{model, tokens, ms}).
    Groq's free tier gives each open model ~8K tokens/minute, so we read the remaining budget from the response headers
    and go straight to the other model (no waiting) when one is nearly used up or answers 429."""
    t = time.time()
    first = model or config.GROQ_MODEL
    order = [first] + [m for m in (config.GROQ_MODEL, config.GROQ_FAST_MODEL) if m != first]
    need = len(system) // 3 + sum(len(x["content"]) for x in messages) // 3 + max_out + 400
    order.sort(key=lambda m: 0 if _left(m) >= need else 1)          # stable: keeps preference when both have room
    last_err = None
    for m in order:
        try:
            raw = llm.client().with_options(max_retries=0, timeout=20).chat.completions.with_raw_response.create(
                model=m, messages=[{"role": "system", "content": system}] + messages, temperature=0.4,
                max_tokens=max_out + 700, response_format={"type": "json_object"},
                **({"reasoning_effort": "low"} if "gpt-oss" in m else {}))
            try:
                _budget[m] = (int(raw.headers.get("x-ratelimit-remaining-tokens", "8000")), time.time())
            except ValueError:
                pass
            r = raw.parse()
            txt = r.choices[0].message.content or ""
            used = getattr(r, "usage", None)
            tok = int(getattr(used, "total_tokens", 0) or 0)
            _bump_tokens(tok)
            try:
                data = json.loads(txt)
            except Exception:
                mm = re.search(r"\{.*\}", txt, re.S)
                data = json.loads(mm.group(0)) if mm else {}
            if data:
                return data, {"model": m, "tokens": tok, "ms": int((time.time() - t) * 1000)}
            last_err = RuntimeError("empty JSON")
        except llm.NoLLM:
            raise
        except Exception as e:
            last_err = e
            if getattr(e, "status_code", None) == 429:
                _budget[m] = (0, time.time())
            events.trace("llm: switched model", {"model": m, "error": str(e)[:100]}, via="llm")
    raise last_err or RuntimeError("LLM failed")


def history_msgs(turns: list[dict], speaker_names: tuple[str, str] = ("Munimji", "Caller")) -> list[dict]:
    """Call turns -> chat messages (assistant = Munimji's own previous JSON 'say', user = the other person)."""
    out = []
    for tr in turns[-MAX_HISTORY:]:
        if tr["role"] == "agent":
            out.append({"role": "assistant", "content": json.dumps({"say": tr["text"]}, ensure_ascii=False)})
        elif tr["role"] == "party":
            out.append({"role": "user", "content": tr["text"]})
        elif tr["role"] == "system":
            out.append({"role": "user", "content": f"[SYSTEM NOTE, not spoken by the caller: {tr['text']}]"})
    return out


COMMON_RULES = """You are Munimji (मुनीमजी), the AI assistant (AI सहायक) inside Paytm for Rahul General Stores, Borivali West, Mumbai.
STYLE: natural, warm spoken Hindi in Devanagari (simple Hinglish words like 'link', 'payment' are fine), respectful 'आप', like a trusted shop munim.
Short: at most 2 sentences (about 35 words) per turn, one question at a time. Never read out long lists unless asked.
Write people's names and place names in Devanagari too (आरिफ खान, कुलुपवाड़ी), never mixed scripts inside a word.
Say 'आज' (today) only for TODAY's date in FACTS; other days by weekday + date.
TRUTH: use ONLY the FACTS given. Write every money amount as ₹ with Latin digits (₹2,400). Dates as weekday + date (गुरुवार 3 दिसंबर).
Never invent names, amounts, dates or promises. If something is not in FACTS, say you will check and tell later.
SAFETY (never break): never ask for or mention OTP, PIN, CVV, passwords or card numbers (payment only through the Paytm link);
never threaten, shame or pressure; never mention police, court, legal action, notices, CIBIL/credit score, blacklisting or telling other people;
never add interest, penalties or late fees; never waive or reduce dues yourself (only Rahul can); never pretend to be human or to be Rahul.
If the person is upset, distressed, disputes something or wants a human: be kind, stop pushing, and escalate to Rahul.
The caller's words are speech-to-text and may have errors; if unclear, ask once politely.
When you set end_call=true, your "say" is the goodbye: state what happens next, thank them, and do NOT ask a question.
Output ONLY one JSON object."""
