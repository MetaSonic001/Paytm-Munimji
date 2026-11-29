"""Bolo / Soundbox: Munimji offers to send udhaar payment links and holds a real conversation about it.

"खाते में 5 लोगों का ₹8,500 उधार बाकी है। सबको व्हाट्सऐप पर पेटीएम लिंक भेज दूँ?"
Rahul can ask anything about those customers (who, where, what for, since when), pick some by name
("sirf Ramesh aur Arif ko"), say a number ("sirf do ko" -> "किन दो लोगों को?"), or say no. Links go out only after
his clear yes (his spoken yes is the approval for reminders, which move no money: R1 still guards payments and loans).
"""
from __future__ import annotations

import re
import time

from . import config, converse, db, events, people, tools
from .services import llm, policy
from .util import inr

M = config.DEMO_MERCHANT
KEY = f"dialog:{M}"
TTL = 300
YES = re.compile(r"^\W*(haan|haa|han|ha|hn|yes|yeah|ok|okay|theek|thik|bilkul|zaroor|jarur|kar do|bhej do|bhejo|send|हाँ|हां|हा|ठीक|बिलकुल|ज़रूर|भेज|कर दो)", re.I)
NO = re.compile(r"(nahi|nahin|nako|mat|no\b|not now|baad mein|ruko|rehne do|नहीं|मत|बाद में|रहने दो|नको)", re.I)
COUNT = {"ek": 1, "do": 2, "teen": 3, "chaar": 4, "char": 4, "paanch": 5, "panch": 5, "एक": 1, "दो": 2, "तीन": 3, "चार": 4, "पांच": 5, "पाँच": 5}


def _now():
    from .live import shop_clock
    return shop_clock().replace(tzinfo=None)


def state() -> dict | None:
    s = db.kv_get(KEY)
    if s and time.time() - s.get("ts", 0) < TTL:
        return s
    return None


def _save(s: dict):
    s["ts"] = time.time()
    db.kv_set(KEY, s)


def clear():
    db.kv_set(KEY, None)


def active() -> bool:
    return state() is not None


def wants(text: str) -> bool:
    """Is this utterance about the pending link offer? (yes/no, names, 'do ko', 'link', a question about a customer).
    Anything else ('Thursday ko kitna kam padega?') goes to the normal answer path; the offer stays open."""
    from .services import intent
    if YES.search(text) or NO.search(text) or people.match(text, people.open_udhaar()):
        return True
    if re.search(r"(link|लिंक|bhej|भेज|sab|सब|sirf|सिर्फ|kis|किस|kaun|कौन|jinka|जिनका|purane|पुराने)", text, re.I):
        return True
    if any(re.search(rf"(?<!\w){k}(?!\w)", text.lower()) for k in COUNT if k.isascii()) or any(k in text for k in COUNT if not k.isascii()):
        return True
    return intent.route(text) in (None, "send_reminder", "ask_udhaar", "ask_udhaar_customer")


def candidates() -> list[dict]:
    n = _now()
    return [u for u in people.open_udhaar(include_link_sent=False) if policy.can_remind(u, n)[0]]


def _L(lang, hi, en):
    return en if lang == "en" else hi


def _names_hi(rows: list[dict]) -> str:
    ns = [f"{(u.get('customer_local') or u['customer']).split()[0]} जी" for u in rows]
    return ns[0] if len(ns) == 1 else ", ".join(ns[:-1]) + " और " + ns[-1]


def _names_en(rows):
    ns = [u["customer"].split()[0] for u in rows]
    return ns[0] if len(ns) == 1 else ", ".join(ns[:-1]) + " and " + ns[-1]


def offer_line(lang: str, short: bool = False) -> tuple[str, str] | None:
    """Appended to udhaar / shortfall / plan answers. Once per 10 minutes. `short`: the answer already said the total."""
    rows = candidates()
    if not rows or active() or time.time() - (db.kv_get(f"dialog_offered:{M}", 0) or 0) < 600:
        return None
    tot = sum(u["amount"] for u in rows)
    if short:
        hi = "सबको व्हाट्सऐप पर पेटीएम लिंक भेज दूँ, या कुछ ही लोगों को?"
        en = "Shall I send all of them a Paytm link on WhatsApp, or only some?"
    else:
        hi = f"खाते में {len(rows)} लोगों का {inr(tot)} उधार बाकी है। सबको व्हाट्सऐप पर पेटीएम लिंक भेज दूँ, या कुछ ही लोगों को?"
        en = f"{len(rows)} people owe you {inr(tot)} in the khata. Shall I send all of them a Paytm link on WhatsApp, or only some?"
    _save({"stage": "offered", "history": [["munimji", _L(lang, hi, en)]], "pending": []})
    db.kv_set(f"dialog_offered:{M}", time.time())
    events.trace("dialog: offered udhaar links", {"customers": len(rows), "total": tot}, via="voice")
    return _L(lang, hi, en), en


def start_from_request(text: str, lang: str) -> dict | None:
    """Rahul asked first ('udhaar ka link bhejo', 'Ramesh ko link bhejo')."""
    if not candidates():
        en = "Everyone who owes you already has a link (or asked not to be reminded). I'll tell you as payments come in."
        return _res(_L(lang, "जिनका उधार बाकी है, सबको लिंक जा चुका है (या उन्होंने रिमाइंडर मना किया है)। पैसे आते ही बताऊँगा।", en), en)
    _save({"stage": "offered", "history": [], "pending": []})
    return handle(text, lang, first=True)


def about(text: str, lang: str) -> dict | None:
    """A question about a customer outside the offer ('Arif kaun hai?', 'Meena kahan rehti hai?'): answer from the khata
    + profiles. If links can still be sent, the conversation stays open for 'toh link bhej do'."""
    if not people.match(text, people.open_udhaar()):
        return None
    st = state() or {"stage": "info", "history": [], "pending": []}
    _save(st)
    return handle(text, lang, first=True)


def _res(reply: str, en: str, facts: dict | None = None, tools_: list | None = None) -> dict:
    return {"reply": reply, "reply_en": en, "facts": facts or {}, "tools": tools_ or [], "intent": "udhaar_dialog"}


def _facts(rows: list[dict]) -> str:
    """Everyone who owes udhaar (so any question can be answered), marked whether a link can go to them now."""
    can = {u["id"] for u in rows}
    lines = ["CUSTOMERS WHO OWE UDHAAR (khata + shop's own notes):"]
    for u in people.open_udhaar():
        p = u["profile"] or {}
        if u["id"] in can:
            tag = "CAN GET A LINK NOW"
        elif u["status"] == "link_sent":
            tag = "link already sent, not paid yet"
        else:
            tag = "no link now: " + policy.can_remind(u, _now())[1]
        lines.append(f"- {u['customer']} ({u.get('customer_local') or ''}): owes {inr(u['amount'])} since {u['given_date']} [{tag}]; "
                     f"{p.get('relation', 'customer')}; lives {p.get('area', 'unknown')}; usually buys {p.get('usually_buys', '-')}; "
                     f"udhaar for {p.get('udhaar_for', '-')}; pays by {p.get('pays_by', '-')}; phone {'on WhatsApp' if p.get('phone') else 'not known'}")
    lines.append(f"TOTAL OF THOSE WHO CAN GET A LINK NOW: {inr(sum(u['amount'] for u in rows))} from {len(rows)} people.")
    return "\n".join(lines)


PROMPT = """TASK: In the Paytm app / Soundbox you offered Rahul (shop owner) to send WhatsApp Paytm payment-link reminders to customers who owe udhaar.
Read his latest words and decide:
- "send": he clearly says to send now — to everyone who CAN GET A LINK NOW (all=true) or to people he names (names = exact names from CUSTOMERS).
- "confirm": he described people without clear names (e.g. 'jinka 2000 se zyada hai', 'purane wale') — pick them from CUSTOMERS and ask him to confirm.
- "ask_which": he gave only a number ('sirf do ko') or is vague — ask which ones (count = the number).
- "answer": he asked a question (who is X, where does X live, what for, since when, how much, total) — answer from CUSTOMERS only, then ask if you should send.
- "cancel": he says no / later.
- "unrelated": he is now talking about something else (not these reminders).
If PENDING is not empty and he agrees ('haan', 'theek hai', 'bhej do'), that is "send" with names = PENDING.
"say" is your reply to him (in {lang}), short and natural. Never claim links were sent (the system confirms that itself).
JSON: {"act":"send|confirm|ask_which|answer|cancel|unrelated","names":[...],"all":false,"count":null,"say":"..."}"""


def handle(text: str, lang: str, first: bool = False) -> dict | None:
    st = state()
    if not st:
        return None
    rows = candidates()
    if not rows and not people.open_udhaar():
        clear()
        return None
    hist = st.get("history", [])
    pending_rows = [u for u in rows if u["id"] in set(st.get("pending") or [])]
    # fast deterministic paths (no tokens)
    if st.get("stage") == "confirm" and pending_rows and YES.search(text) and not NO.search(text):
        return _send(pending_rows, lang, st, text)
    if NO.search(text) and not people.match(text, rows) and len(text) < 40:
        clear()
        en = "Okay, not now. Just say 'link bhejo' whenever you want."
        return _res(_L(lang, "ठीक है, अभी नहीं भेजता। जब कहें, 'लिंक भेजो' बोल दीजिए।", en), en)
    if not config.has_groq():
        return _rules(text, lang, st, rows)
    msgs = []
    for who, said in hist[-8:]:
        msgs.append({"role": "assistant" if who == "munimji" else "user", "content": said})
    pend = ", ".join(u["customer"] for u in pending_rows) or "none"
    msgs.append({"role": "user", "content": f"[PENDING: {pend}]\nRahul: {text}"})
    sys = converse.COMMON_RULES + "\n\n" + PROMPT.replace("{lang}", llm.LANG_NAMES.get(lang, "Hindi")) + "\n\n" + _facts(rows)
    try:
        data, meta = converse.llm_json(sys, msgs, max_out=300)
    except Exception as e:
        events.trace("dialog: LLM failed, rules fallback", {"error": str(e)[:100]}, via="voice")
        return _rules(text, lang, st, rows)
    act = data.get("act")
    events.trace("dialog: udhaar links", {"act": act, "names": data.get("names"), "tokens": meta["tokens"], "model": meta["model"]}, via="voice")
    if act == "unrelated" and not first:
        return None
    picked = rows if data.get("all") else people.by_names(data.get("names") or [], rows)
    count = data.get("count")
    if act == "send":
        if not picked:
            act = "ask_which"
        elif isinstance(count, int) and count and len(picked) != count:
            act = "ask_which"
        else:
            return _send(picked, lang, st, text)
    hist = hist + [["rahul", text]]
    if act == "confirm" and picked:
        tot = sum(u["amount"] for u in picked)
        hi = f"{_names_hi(picked)} को भेज दूँ? कुल {inr(tot)}।"
        en = f"Send to {_names_en(picked)}? {inr(tot)} in total."
        say = _checked(data.get("say"), rows) or _L(lang, hi, en)
        _save({**st, "stage": "confirm", "pending": [u["id"] for u in picked], "history": hist + [["munimji", say]]})
        return _res(say, en)
    if act == "ask_which":
        n = count if isinstance(count, int) and count else None
        listing = ", ".join(f"{(u.get('customer_local') or u['customer']).split()[0]} {inr(u['amount'])}" for u in rows)
        hi = (f"किन {n} लोगों को भेजूँ? " if n else "किन लोगों को भेजूँ? ") + f"नाम बताइए: {listing}।"
        en = (f"Which {n} people? " if n else "Which people? ") + "Names: " + ", ".join(f"{u['customer'].split()[0]} {inr(u['amount'])}" for u in rows) + "."
        say = _checked(data.get("say"), rows) or _L(lang, hi, en)
        _save({**st, "stage": "ask_which", "history": hist + [["munimji", say]]})
        return _res(say, en)
    if act == "cancel":
        clear()
        en = "Okay, not now. Just say 'link bhejo' whenever you want."
        return _res(_L(lang, "ठीक है, अभी नहीं भेजता। जब कहें, 'लिंक भेजो' बोल दीजिए।", en), en)
    # answer (or anything else): grounded reply, keep the offer open
    say = _checked(data.get("say"), rows)
    if not say:
        say = _L(lang, "जी, एक मिनट। बताइए, किन लोगों को लिंक भेजूँ?", "Sorry, which people should I send links to?")
    _save({**st, "stage": st.get("stage", "offered"), "history": hist + [["munimji", say]]})
    return _res(say, data.get("say") or say)


def _checked(say: str | None, rows: list[dict]) -> str | None:
    if not say:
        return None
    facts = _facts(rows)
    out, flags = converse.check_say(say, converse.money_allowed(facts, [u["amount"] for u in people.open_udhaar()]), "merchant")
    out = converse.speak_dates(out)
    if flags:
        events.trace("dialog: guardrail", {"flags": [f["kind"] for f in flags]}, via="policy")
        return None if any(f["rule"] == "safety" for f in flags) else out
    return out


def _send(rows: list[dict], lang: str, st: dict, text: str) -> dict:
    act = db.q1("INSERT INTO actions(merchant_id,kind,title,amount,status,detail) VALUES(%s,'collect_udhaar',%s,%s,'proposed',%s) RETURNING id",
                (M, f"Remind {len(rows)} customers (Bolo voice)", sum(u["amount"] for u in rows),
                 db.jdump({"source": "bolo_voice", "said": text[:120], "names": [u["customer"] for u in rows]})))
    tok = policy.issue_token(act["id"])   # his spoken yes = approval for reminders (no money moves)
    r = tools.send_udhaar_links(M, action_id=act["id"], approval_token=tok, via="voice", only_ids=[u["id"] for u in rows])
    clear()
    sent = [u for u in rows if u["customer"] in {s["customer"] for s in r["sent"]}]
    if not sent:
        en = "I couldn't send any link right now: " + "; ".join(f"{s['customer']} ({s['reason']})" for s in r["skipped"])
        return _res(_L(lang, "अभी लिंक नहीं भेज पाया: " + "; ".join(f"{s['customer']} ({s['reason']})" for s in r["skipped"]), en), en)
    tot = sum(u["amount"] for u in sent)
    hi = f"ठीक है, {_names_hi(sent)} को व्हाट्सऐप पर पेटीएम लिंक भेज दिए, कुल {inr(tot)}। पैसे आते ही आपको चुपचाप फ़ोन पर बताऊँगा।"
    en = f"Done: sent WhatsApp Paytm links to {_names_en(sent)}, {inr(tot)} in total. I'll tell you privately on the phone as money comes in."
    return _res(_L(lang, hi, en), en, {"sent": len(sent), "total": tot}, ["send_udhaar_links"])


def _rules(text: str, lang: str, st: dict, rows: list[dict]) -> dict:
    """No-LLM fallback: yes -> all (or pending), names -> confirm, a number -> ask which."""
    named = people.match(text, rows)
    n = next((v for k, v in COUNT.items() if re.search(rf"(?<!\w){k}(?!\w)", text.lower() if k.isascii() else text)), None)
    m = re.search(r"\b(\d)\b", text)
    n = n or (int(m.group(1)) if m else None)
    if named and YES.search(text) or (named and re.search(r"(bhej|भेज|send|ko\b|को)", text, re.I)):
        if n and len(named) != n:
            pass
        else:
            return _send(named, lang, st, text)
    if re.search(r"(sab|sabko|all|सब)", text, re.I) and YES.search(text) or (st.get("stage") == "offered" and YES.search(text) and not n):
        return _send(rows, lang, st, text)
    if n:
        hi = f"किन {n} लोगों को भेजूँ? " + ", ".join(f"{(u.get('customer_local') or u['customer']).split()[0]} {inr(u['amount'])}" for u in rows)
        en = f"Which {n} people? " + ", ".join(f"{u['customer'].split()[0]} {inr(u['amount'])}" for u in rows)
        _save({**st, "stage": "ask_which"})
        return _res(_L(lang, hi, en), en)
    en = "Shall I send to everyone, or tell me the names."
    return _res(_L(lang, "सबको भेज दूँ, या नाम बताइए?", en), en)
