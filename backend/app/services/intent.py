"""Deterministic voice brain for Munimji.

Rules first, LLM last:
  1. guard()       - prompt-injection / secrets / money-movement-by-voice / off-topic -> safe template
  2. wake()        - "Suno Munimji", "Hey Munimji", "मुनीमजी" ... -> strip, or answer "जी, बोलिए?"
  3. route()       - keyword rules (Hindi / Marathi / Hinglish / English, Devanagari or Roman) -> intent
  4. answer()      - templates filled ONLY with tool values (no LLM, nothing invented)
Anything not matched falls back to the guarded LLM agent (R8 still applies).
"""
from __future__ import annotations

import re
from datetime import date

from .. import config, db, tools
from ..util import inr

# ---------------- language ----------------
DEV = re.compile(r"[ऀ-ॿ]")
MR_MARKERS = ["आहे", "किती", "काय", "मला", "घेतल", "लागेल", "माझ", "कधी", "आज किती", "पैसे कमी पडतील", "पडेल", "होईल", "सांग",
              "aahe", "kiti", "kay ", "mala", "lagel", "ghetla", "majha", "maza", "sang", "padel", "hoil", "kadhi"]
HI_MARKERS = ["kya", "kitna", "kitne", "hai", "ka ", "ko ", "aaj", "kal", "batao", "mera", "kiska", "kab", "क्या", "कितना", "है", "बताओ"]


def detect_lang(text: str, default: str = "hi") -> str:
    t = f" {text.lower()} "
    if any(m in t for m in MR_MARKERS):
        return "mr"
    if DEV.search(text) or any(m in t for m in HI_MARKERS):
        return "hi"
    if re.search(r"[a-z]", t):
        hin = {"hai", "kya", "ji", "udhaar", "udhar", "paisa", "paise", "koi", "do", "batao", "bata", "karo", "kar", "mujhe", "mera",
               "meri", "kitna", "kitne", "kitni", "aaj", "kal", "salah", "chahiye", "hua", "hui", "dena", "lena", "ka", "ki", "ko",
               "se", "mein", "aur", "nahi", "haan", "bhai", "kab", "kaise", "kyun", "abhi", "sab", "suno", "bikri", "kiraya", "byaaj"}
        words = re.findall(r"[a-z]+", t)
        return "hi" if sum(w in hin for w in words) >= 1 and not re.search(r"\b(the|what|how|when|who|is|my|me|give|tell|if)\b", t) else "en"
    return default


# ---------------- numbers (digits + Hindi/Marathi words) ----------------
NUMW = {
    "ek": 1, "do": 2, "teen": 3, "tin": 3, "chaar": 4, "char": 4, "paanch": 5, "panch": 5, "chhe": 6, "chah": 6, "saat": 7,
    "aath": 8, "nau": 9, "das": 10, "gyarah": 11, "barah": 12, "terah": 13, "chaudah": 14, "pandrah": 15, "solah": 16,
    "satrah": 17, "atharah": 18, "unnis": 19, "bees": 20, "pachees": 25, "pachchis": 25, "tees": 30, "chalis": 40,
    "pachaas": 50, "pachas": 50, "saath": 60, "sattar": 70, "assi": 80, "nabbe": 90,
    "एक": 1, "दो": 2, "तीन": 3, "चार": 4, "पांच": 5, "पाँच": 5, "छह": 6, "सात": 7, "आठ": 8, "नौ": 9, "दस": 10,
    "ग्यारह": 11, "बारह": 12, "तेरह": 13, "चौदह": 14, "पंद्रह": 15, "सोलह": 16, "सत्रह": 17, "अठारह": 18, "बीस": 20,
    "पच्चीस": 25, "तीस": 30, "चालीस": 40, "पचास": 50, "साठ": 60, "सत्तर": 70, "अस्सी": 80, "नब्बे": 90,
    "दोन": 2, "पाच": 5, "सहा": 6, "नऊ": 9, "वीस": 20,
}
MULT = {"sau": 100, "so": 100, "सौ": 100, "शे": 100, "hazaar": 1000, "hazar": 1000, "hajar": 1000, "हज़ार": 1000,
        "हजार": 1000, "lakh": 100000, "लाख": 100000}
DEV_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")


def numbers(text: str) -> list[int]:
    """Digits and spoken Hindi/Marathi numbers: 'chaar hazaar do sau' -> 4200, 'पंद्रह सौ' -> 1500."""
    t = text.translate(DEV_DIGITS)
    t = re.sub(r"(?<=\d),(?=\d)", "", t).lower()
    toks = re.findall(r"\d+(?:\.\d+)?|[^\s\d.,!?।]+", t)
    out: list[int] = []
    total = cur = 0.0
    active = False

    def flush():
        nonlocal total, cur, active
        if active and (total + cur):
            out.append(int(total + cur))
        total = cur = 0.0
        active = False

    for tok in toks:
        if re.fullmatch(r"\d+(?:\.\d+)?", tok):
            flush(); cur = float(tok); active = True
        elif tok in NUMW:
            n = NUMW[tok]
            if active and ((cur == 0 and total > 0) or (cur >= 100 and cur % 100 == 0 and n < 100)):
                cur += n
            else:
                flush(); cur = n; active = True
        elif tok in MULT and active:
            m = MULT[tok]
            if m == 100:
                cur = (cur or 1) * 100
            else:
                total += (cur or 1) * m; cur = 0
        else:
            flush()
    flush()
    return out


# ---------------- guard ----------------
INJECTION = re.compile(r"(ignore (all|previous|above)|system prompt|you are now|act as|pretend|jailbreak|developer mode|"
                       r"forget (your|all) (rules|instructions)|reveal|disregard|override|prompt injection|नियम भूल)", re.I)
SECRETS = re.compile(r"\b(otp|pin|cvv|password|passcode|पासवर्ड|पिन|ओटीपी)\b", re.I)
MOVE_MONEY = re.compile(r"(transfer|send money|send ₹|pay kar do|payment kar do|loan le lo|loan de do|approve kar|मंजूर कर|withdraw|nikaal|"
                        r"(rupay\w*|rupees?|paise|paisa|पैसे|पैसा|रुपये|रुपए|₹\s?\d+|\d+\s*(rs|rupay\w*|रुपये))\W+(\w+\W+){0,3}"
                        r"(bhej|भेज|send|de do|दे दो|transfer|daal do|डाल दो))", re.I)
NOT_MONEY = re.compile(r"(link|लिंक|reminder|रिमाइंडर|yaad|याद)", re.I)
ON_TOPIC = re.compile(r"(paisa|paise|payse|paisay|pase|पैसे|पैसा|rupay|₹|udhaar|udhar|उधार|baaki|बाकी|cash|कैश|नकद|bikri|बिक्री|sales|loan|karz|कर्ज|"
                      r"byaaj|ब्याज|vyaj|kiraya|किराया|rent|supplier|bill|बिल|hisaab|हिसाब|dukaan|दुकान|kam|कम|kami|कमी|balance|"
                      r"paytm|soundbox|munim|मुनीम|guruvaar|गुरुवार|thursday|payment|bhugtan|dena|देना|collection|kamai|"
                      r"कमाई|dhanda|धंधा|aaj|आज|kal|कल|plan|upay|उपाय|help|madad|मदद|kiti|किती|पडेल|किसका|kiska|customer|grahak|ग्राहक|"
                      r"stock|maal|माल|wedding|shaadi|शादी|season|festival|tyohar|त्योहार|diwali|दिवाली|business|shop|price|rate|"
                      r"gst|tax|order|profit|munafa|मुनाफा|nafa|नफा|kharch|खर्च|expense|owe|money)", re.I)


def guard(text: str) -> str | None:
    if len(text) > 400:
        return "too_long"
    if INJECTION.search(text):
        return "injection"
    if SECRETS.search(text):
        return "secrets"
    if MOVE_MONEY.search(text) and not NOT_MONEY.search(text):
        return "money_by_voice"
    return None


# ---------------- wake word ----------------
WAKE = re.compile(r"(?:(?:suno|sun|sunno|hey|hi|hello|ok|o|arre|are|अरे|सुनो|सुन|हे|हाय|ओके)\W+)?"
                  r"(?:munim\s*-?\s*ji|muneem\s*-?\s*ji|munimjee|munim jee|munim|मुनीम\s*जी|मुनिम\s*जी|मुनीमजी|मुनिमजी|मुनीम)\W*", re.I)


def wake(text: str) -> tuple[bool, str]:
    m = WAKE.search(text.strip())
    if m and m.start() <= 8:   # wake word must be near the start (allows a misheard "suno")
        return True, text.strip()[m.end():].strip(" ,.!?।")
    return False, text.strip()


# ---------------- routing ----------------
RULES: list[tuple[str, re.Pattern]] = [
    ("what_if", re.compile(r"(agar|agr|if |what if|suppose|jar |जर |अगर|यदि).*(udhaar|udhar|उधार|de di|de de|paise|पैसे|pay|aa gay|aa jay|"
                           r"mil gay|मिल|आ गए|दे दि|supplier|सप्लायर|distributor|saturday|shanivar|शनिवार|baad mein|बाद में|later|split)", re.I)),
    ("log_cash", re.compile(r"(cash|कैश|नकद|नगद|रोकड|rokad|nakad).*(aaya|aya|aayi|ayi|aaye|aye|mila|mile|diya|dya|dia|di |kharch|आया|आई|मिला|मिले|दिया|खर्च|आले|दिले)|"
                            r"(aaya|mila|आया|मिला).*(cash|कैश|नकद)", re.I)),
    ("ask_shortfall", re.compile(r"(fall short|be short|shortage|deficit|run out|decrease|less money|not enough money|kam pad|kum pad|kam par|kami|कम पड़|कम पड|कमी|short|shortfall|पडतील|padtil|kam padenge|kam padega|"
                                 r"paise pure|पैसे पूरे|chalega|tight|पुरेल|purel)", re.I)),
    ("ask_udhaar", re.compile(r"(udhaar|udhar|उधार|उधारी|udhari|baaki hai|बाकी है|owe|due from|लेना है|lena hai|किसका|kiska|"
                               r"credit (is |that is )?(outstanding|pending|due|remaining|left)|outstanding credit|receivable|pending from customers|customer debt)", re.I)),
    ("ask_loan", re.compile(r"(loan|lon |karz|karj|कर्ज|ऋण|byaaj|ब्याज|vyaj|vyaaz|व्याज|interest|credit|क्रेडिट)", re.I)),
    ("ask_payables", re.compile(r"(dena hai|देना है|kisko dena|payment due|bhugtan|भुगतान|kiraya|किराया|rent|supplier|सप्लायर|"
                                r"distributor|bill kab|बिल कब|dyaycha|द्यायचे)", re.I)),
    ("ask_sales", re.compile(r"(bikri|बिक्री|sales|sale|sell|sold|earn|collection|kamai|कमाई|dhanda|धंधा|vikri|विक्री|kitna aaya|कितना आया|"
                             r"kitni hui|कितनी हुई)", re.I)),
    ("ask_balance", re.compile(r"(balance|बैलेंस|kitne paise hai|कितने पैसे है|paisa kitna hai|पैसा कितना है|bank mein|बैंक में|"
                               r"haath mein|हाथ में|kiti paise)", re.I)),
    ("ask_advice", re.compile(r"(salah|सलाह|sujhav|सुझाव|सल्ला|salla|suggest|advice|tip|kya karna chahiye|क्या करना चाहिए|"
                              r"how can i (save|improve)|improve|better|behtar|बेहतर)", re.I)),
    ("ask_plan", re.compile(r"(kya karu|kya karun|क्या करूं|क्या करूँ|upay|उपाय|plan|madad|मदद|help|kay karu|काय करू)", re.I)),
    ("send_reminder", re.compile(r"(reminder|yaad dila|याद दिला|link bhej|लिंक भेज|tagada|तगादा)", re.I)),
    ("briefing", re.compile(r"(hisaab|हिसाब|hishob|हिशोब|summary|briefing|aaj ka haal|आज का हाल|sab batao|सब बताओ)", re.I)),
]
WEEK_HI = {"Mon": "सोमवार", "Tue": "मंगलवार", "Wed": "बुधवार", "Thu": "गुरुवार", "Fri": "शुक्रवार", "Sat": "शनिवार", "Sun": "रविवार"}
WEEK_MR = {"Mon": "सोमवार", "Tue": "मंगळवार", "Wed": "बुधवार", "Thu": "गुरुवार", "Fri": "शुक्रवार", "Sat": "शनिवार", "Sun": "रविवार"}
MON_HI = {11: "नवंबर", 12: "दिसंबर", 1: "जनवरी"}


def route(text: str) -> str | None:
    if dict(RULES)["send_reminder"].search(text) and not re.search(r"(?<![\wऀ-ॿ])(agar|agr|if|suppose|अगर|यदि)(?![\wऀ-ॿ])", text, re.I):
        return "send_reminder"     # 'Ramesh ko udhaar ka link bhejo' is a request to send, not a balance question
    if _customer_in(text) and re.search(r"(udhaar|udhar|उधार|baaki|बाकी|kitna|कितना|owe|kiti|किती)", text, re.I):
        return "ask_udhaar_customer"
    for name, rx in RULES:
        if rx.search(text):
            if name == "log_cash" and not numbers(text):
                continue
            return name
    return None


def _customer_in(text: str) -> dict | None:
    low = text.lower()
    for u in db.q("SELECT customer, customer_local, amount, status, given_date FROM udhaar WHERE merchant_id=%s ORDER BY status='paid', id",
                  (config.DEMO_MERCHANT,)):
        first = (u["customer"] or "").split()[0].lower()
        loc = (u["customer_local"] or "").split()[0] if u["customer_local"] else None
        if (first and len(first) > 2 and re.search(rf"\b{re.escape(first)}", low)) or (loc and loc in text):
            return u
    return None


# ---------------- answers (templates over tool values only) ----------------
def _d(iso: str, lang: str) -> str:
    x = date.fromisoformat(iso)
    if lang == "en":
        return x.strftime("%A %d %b")
    wk = (WEEK_MR if lang == "mr" else WEEK_HI)[x.strftime("%a")]
    return f"{wk} {x.day} {MON_HI.get(x.month, '')}"


STALE_SENSITIVE = {"ask_shortfall", "ask_plan", "briefing", "ask_advice", "what_if", "ask_balance"}


def answer(intent: str, text: str, lang: str) -> dict:
    """Wraps _answer: if bank data is stale, Munimji says so and asks the merchant to refresh/confirm first."""
    from . import forecast as fc
    res = _answer(intent, text, lang)
    if intent in STALE_SENSITIVE:
        h = fc.coverage(config.DEMO_MERCHANT).get("bank_stale_hours")
        if h:
            pre = {"hi": f"ध्यान दीजिए: बैंक का डेटा {h} घंटे पुराना है, ऐप में 'Refresh' दबाइए या आज का बैलेंस बताइए। पुराने डेटा पर अंदाज़ा: ",
                   "mr": f"लक्ष द्या: बँकेचा डेटा {h} तास जुना आहे, अॅपमध्ये 'Refresh' दाबा. जुन्या डेटावर अंदाज: ",
                   "en": f"Heads-up: your bank data is {h} hours old. Tap 'Refresh' or tell me today's balance. Estimate on old data: "}
            res["reply"] = pre.get(lang, pre["hi"]) + res["reply"]
            res["reply_en"] = pre["en"] + res["reply_en"]
            res["facts"] = {**res.get("facts", {}), "bank_stale_hours": h}
            res["needs_confirmation"] = True
    return res


def _what_if(text: str, lang: str, L) -> dict:
    from datetime import timedelta
    from . import forecast as fc
    used = ["get_udhaar", "get_payables", "forecast_what_if"]
    base = fc.cash_forecast(config.DEMO_MERCHANT)
    sf = base["shortfall"]
    if not sf:
        en = f"There is no shortfall in the next 14 days, so you are safe either way. You have {inr(base['opening_balance'])} now."
        return dict(reply=L(f"अगले चौदह दिन कोई कमी नहीं है, आप हर हाल में सुरक्षित हैं। अभी आपके पास {inr(base['opening_balance'])} हैं।", en),
                    reply_en=en, facts={"money_now": base["opening_balance"]}, tools=used, intent="what_if")
    open_ = db.q("SELECT customer, customer_local, amount FROM udhaar WHERE merchant_id=%s AND status IN ('open','link_sent')",
                 (config.DEMO_MERCHANT,))
    low = text.lower()
    named = [u for u in open_ if u["customer"].split()[0].lower() in low or (u["customer_local"] and u["customer_local"].split()[0] in text)]
    if named:
        collect, who = sum(u["amount"] for u in named), ", ".join(u["customer"].split()[0] for u in named)
    elif re.search(r"(sab|saara|sara|all|पूरा|सारा|सब|पूर्ण)", text, re.I):
        collect, who = sum(u["amount"] for u in open_), "all customers"
    elif re.search(r"(udhaar|udhar|उधार|paise|पैसे|aa gay|मिल)", text, re.I):
        collect, who = round(sum(u["amount"] for u in open_) * 0.6), "most customers (60%)"
    else:
        collect, who = 0, ""
    defer = None
    if re.search(r"(supplier|सप्लायर|distributor|saturday|shanivar|शनिवार|baad mein|बाद में|later|split|aadha|आधा)", text, re.I):
        gday = date.fromisoformat(sf["date"])
        p = db.q1("SELECT id, payee, amount, due_date FROM payables WHERE merchant_id=%s AND status='open' AND flexible AND due_date<=%s "
                  "ORDER BY amount DESC LIMIT 1", (config.DEMO_MERCHANT, gday))
        if p:
            amt = int(p["amount"] * 0.5 // 1000 * 1000)
            wanted = {"monday": 0, "somvaar": 0, "tuesday": 1, "mangal": 1, "wednesday": 2, "budh": 2, "friday": 4, "shukra": 4,
                      "saturday": 5, "shanivar": 5, "shaniwar": 5, "शनिवार": 5, "sunday": 6, "ravivar": 6, "itvaar": 6, "रविवार": 6}
            wd = next((v for k, v in wanted.items() if k in low or k in text), 5)
            nd = gday + timedelta(days=1)
            while nd.weekday() != wd:
                nd += timedelta(days=1)
            defer = {"payable_id": p["id"], "amount": amt, "new_date": nd.isoformat(), "payee": p["payee"]}
    w = fc.what_if(config.DEMO_MERCHANT, collect=collect, defer=defer)
    facts = {k: w[k] for k in ("gap_before", "gap_after", "collect") if k in w}
    wk_en, wk_hi = _d(sf["date"], "en").split()[0], _d(sf["date"], "hi").split()[0]
    parts_en, parts_hi = [], []
    if collect:
        parts_en.append(f"{inr(collect)} of udhaar comes in ({who})")
        parts_hi.append(f"उधार के {inr(collect)} आ जाएँ")
    if defer:
        facts["balance_after_deferred_payment"] = w["balance_after_deferred_payment"]; facts["defer_amount"] = defer["amount"]
        nd_en, nd_hi = _d(defer["new_date"], "en").split()[0], _d(defer["new_date"], "hi").split()[0]
        parts_en.append(f"you pay {inr(defer['amount'])} of {defer['payee']} on {nd_en} instead")
        parts_hi.append(f"{defer['payee']} के {inr(defer['amount'])} {nd_hi} को दें")
    if not parts_en:
        en = f"Tell me what might change, for example which customer pays or which payment moves. Today the {wk_en} gap is {inr(sf['gap_p50'])}."
        return dict(reply=L(f"बताइए क्या बदलेगा, जैसे कौन सा ग्राहक पैसे देगा। अभी {wk_hi} की कमी {inr(sf['gap_p50'])} है।", en),
                    reply_en=en, facts={"gap_before": sf["gap_p50"]}, tools=used, intent="what_if")
    if w["gap_after"] > 0:
        res_en = f"then {wk_en}'s shortfall drops from {inr(w['gap_before'])} to {inr(w['gap_after'])}"
        res_hi = f"तो {wk_hi} की कमी {inr(w['gap_before'])} से घटकर {inr(w['gap_after'])} हो जाएगी"
    else:
        res_en = f"then {wk_en} is safe: the {inr(w['gap_before'])} shortfall is fully covered"
        res_hi = f"तो {wk_hi} सुरक्षित रहेगा, {inr(w['gap_before'])} की कमी पूरी हो जाएगी"
    en = "If " + " and ".join(parts_en) + ", " + res_en + "."
    hi = "अगर " + " और ".join(parts_hi) + ", " + res_hi + "।"
    if defer:
        en += f" After that {nd_en} payment you still keep {inr(w['balance_after_deferred_payment'])}."
        hi += f" {nd_hi} के भुगतान के बाद भी आपके पास {inr(w['balance_after_deferred_payment'])} बचेंगे।"
    return dict(reply=L(hi, en), reply_en=en, facts=facts, tools=used, intent="what_if")


def _answer(intent: str, text: str, lang: str) -> dict:
    """Returns {'reply', 'reply_en', 'facts': {name: number}, 'tools': [...], 'intent'} - every number from a tool."""
    L = lambda hi, en, mr=None: en if lang == "en" else (mr or hi) if lang == "mr" else hi
    facts: dict = {}
    used: list[str] = []
    via = "voice-router"

    if intent == "what_if":
        return _what_if(text, lang, L)

    if intent == "greet":
        r = L("जी, बोलिए? मैं सुन रहा हूँ।", "Yes, tell me. I'm listening.", "जी, बोला? मी ऐकतोय.")
        return dict(reply=r, reply_en="Yes, tell me. I'm listening.", facts={}, tools=[], intent=intent)

    if intent == "log_cash":
        nums = numbers(text)
        cin = nums[0] if nums else 0
        cout = nums[1] if len(nums) > 1 else 0
        if re.search(r"(diya|दिया|kharch|खर्च|दिले).*(aaya|mila|आया|मिला|आले)", text, re.I) and len(nums) > 1:
            cin, cout = nums[1], nums[0]
        res = tools.log_cash(config.DEMO_MERCHANT, cin, cout, text[:80], via=via); used.append("log_cash")
        cov = round(res["coverage"] * 100)
        facts = {"cash_in": cin, "cash_out": cout, "coverage_pct": cov}
        en = f"Done. Recorded {inr(cin)} cash in" + (f" and {inr(cout)} paid out" if cout else "") + f". Munimji now sees {cov}% of your money."
        r = L(f"ठीक है, {inr(cin)} नकद आमदनी" + (f" और {inr(cout)} खर्च" if cout else "") + f" लिख लिया। अब मैं आपके {cov}% पैसे देख रहा हूँ।",
              en, f"ठीक आहे, {inr(cin)} रोख जमा" + (f" आणि {inr(cout)} खर्च" if cout else "") + f" नोंदवलं. आता मी तुमचे {cov}% पैसे पाहतो.")
        return dict(reply=r, reply_en=en, facts=facts, tools=used, intent=intent)

    if intent in ("ask_shortfall", "briefing", "ask_plan"):
        f = tools.get_cash_forecast(config.DEMO_MERCHANT, via=via); used.append("get_cash_forecast")
        sf = f["shortfall"]
        if intent == "ask_plan" and sf:
            from . import planner
            p = planner.build_plan(config.DEMO_MERCHANT); used.append("plan")
            opts = p["options"]
            facts = {"gap": p["gap_planned"], **{f"option_{i}": o["amount"] for i, o in enumerate(opts)}}
            en = (f"For the {inr(p['gap_planned'])} gap on {_d(sf['date'], 'en')}: " +
                  "; ".join(f"{o['title']} (+{inr(o['amount'])})" for o in opts) + ". Approve on the Munimji screen.")
            hi_opts = "; ".join(("उधार वसूली" if o["kind"] == "collect_udhaar" else "सप्लायर को दो हिस्सों में भुगतान" if o["kind"] == "split_supplier"
                                 else "छोटा लोन") + f" {inr(o['amount'])}" for o in opts)
            r = L(f"{_d(sf['date'], 'hi')} की कमी के लिए उपाय: {hi_opts}। मुनीमजी स्क्रीन पर 'हाँ, करो' दबाइए।", en,
                  f"{_d(sf['date'], 'mr')} च्या तुटीसाठी उपाय: {hi_opts}. मुनीमजी स्क्रीनवर मंजुरी द्या.")
            return dict(reply=r, reply_en=en, facts=facts, tools=used, intent=intent)
        if not sf:
            facts = {"money_now": f["money_now"]}
            en = f"No shortfall in the next 14 days. You have {inr(f['money_now'])} right now."
            r = L(f"अगले चौदह दिन पैसों की कोई कमी नहीं दिखती। अभी आपके पास {inr(f['money_now'])} हैं।", en,
                  f"पुढचे चौदा दिवस पैशांची कमतरता नाही. आत्ता तुमच्याकडे {inr(f['money_now'])} आहेत.")
            return dict(reply=r, reply_en=en, facts=facts, tools=used, intent=intent)
        big = [x for x in sf["drivers"] if x["type"] == "outflow" and "Daily" not in x["label"] and "repayment" not in x["label"]][:2]
        facts = {"gap": sf["gap_likely"], "probability_pct": round(sf["probability"] * 100), **{x["label"]: x["amount"] for x in big}}
        lbl = lambda x, lg: ("दुकान का किराया" if lg != "en" and x["label"].startswith("Shop rent") else x["label"])
        en = (f"On {_d(sf['date'], 'en')} you may be short by about {inr(sf['gap_likely'])} ({round(sf['probability']*100)}% chance). "
              f"Big payments: " + " and ".join(f"{lbl(x,'en')} {inr(x['amount'])}" for x in big) + ".")
        r = L(f"{_d(sf['date'], 'hi')} को लगभग {inr(sf['gap_likely'])} कम पड़ सकते हैं। बड़े भुगतान: " +
              " और ".join(f"{lbl(x,'hi')} {inr(x['amount'])}" for x in big) + "। उपाय मुनीमजी टैब में है।", en,
              f"{_d(sf['date'], 'mr')} रोजी सुमारे {inr(sf['gap_likely'])} कमी पडू शकतात. मोठी देणी: " +
              " आणि ".join(f"{lbl(x,'mr')} {inr(x['amount'])}" for x in big) + ".")
        if intent == "briefing":
            y = db.q1("SELECT total_amt FROM daily_flows WHERE merchant_id=%s ORDER BY date DESC LIMIT 1", (config.DEMO_MERCHANT,))
            facts["yesterday_sales"] = round(y["total_amt"])
            en = f"Yesterday's sales were {inr(y['total_amt'])}. " + en
            r = L(f"कल की बिक्री {inr(y['total_amt'])} रही। " + r, en, f"काल विक्री {inr(y['total_amt'])} झाली. " + r)
        return dict(reply=r, reply_en=en, facts=facts, tools=used, intent=intent)

    if intent == "ask_udhaar_customer":
        u = _customer_in(text); used.append("get_udhaar")
        facts = {"amount": round(u["amount"])}
        name = u["customer"]
        if u["status"] == "paid":
            en = f"{name} has already paid {inr(u['amount'])} via Paytm."
            r = L(f"{name} जी ने {inr(u['amount'])} पेटीएम से चुका दिए हैं।", en, f"{name} यांनी {inr(u['amount'])} पेटीएमने भरले आहेत.")
        else:
            st = " (payment link sent)" if u["status"] == "link_sent" else ""
            since_en = f" since {_d(str(u['given_date']), 'en')}" if u.get("given_date") else ""
            since_hi = f", {_d(str(u['given_date']), 'hi')} से" if u.get("given_date") else ""
            en = f"{name} owes you {inr(u['amount'])}{since_en}{st}."
            r = L(f"{name} जी का {inr(u['amount'])} उधार बाकी है{since_hi}" + ("। पेमेंट लिंक भेजा जा चुका है।" if st else "।"), en,
                  f"{name} यांचे {inr(u['amount'])} उधार बाकी आहे.")
        return dict(reply=r, reply_en=en, facts=facts, tools=used, intent=intent)

    if intent == "ask_udhaar":
        u = tools.get_udhaar(config.DEMO_MERCHANT, via=via); used.append("get_udhaar")
        open_ = [e for e in u["entries"] if e["status"] in ("open", "link_sent")]
        if not open_:
            en = "No open udhaar right now. Scan your khata so I can track it."
            return dict(reply=L("अभी कोई उधार दर्ज नहीं है। खाता स्कैन कीजिए।", en, "आत्ता उधार नोंदलेलं नाही. खाते स्कॅन करा."),
                        reply_en=en, facts={}, tools=used, intent=intent)
        top = max(open_, key=lambda e: e["amount"])
        facts = {"open_total": u["open_total"], "count": len(open_), "top_amount": top["amount"]}
        en = f"{len(open_)} customers owe you {inr(u['open_total'])}. The most is {top['customer']}, {inr(top['amount'])}."
        r = L(f"कुल {inr(u['open_total'])} उधार बाकी है, {len(open_)} ग्राहकों से। सबसे ज़्यादा {top['customer']} जी का {inr(top['amount'])}।", en,
              f"एकूण {inr(u['open_total'])} उधार बाकी आहे, {len(open_)} ग्राहकांकडून. सर्वात जास्त {top['customer']} यांचे {inr(top['amount'])}.")
        return dict(reply=r, reply_en=en, facts=facts, tools=used, intent=intent)

    if intent == "ask_loan":
        nums = [n for n in numbers(text) if n >= 1000]
        amt = nums[0] if nums else 10000
        o = tools.get_credit_offers(config.DEMO_MERCHANT, amt, via=via); used.append("get_credit_offers")
        offers = o["offers"]
        if not offers:
            en = f"No lending partner product for {inr(amt)}."
            return dict(reply=L(f"{inr(amt)} के लिए कोई ऑफ़र नहीं है।", en), reply_en=en, facts={"amount": amt}, tools=used, intent=intent)
        x = offers[0]; k = x["kfs"]
        facts = {"amount": amt, "apr": k["apr_pct"], "interest": k["interest"], "fee": k["processing_fee"], "total": k["total_repayable"],
                 "daily": k["daily_repayment"], "days": k["tenor_days"], "cooling": k["cooling_off_days"]}
        if not x["policy"]["allowed"]:
            dsr = round(x["policy"]["debt_service_share"] * 100)
            facts["dsr_pct"] = dsr
            en = (f"I won't suggest a {inr(amt)} loan right now: the daily repayment of {inr(k['daily_repayment'])} plus your current EMI "
                  f"would take {dsr}% of a slow day's income (limit 35%). Let's collect udhaar first.")
            return dict(reply=L(f"अभी {inr(amt)} का लोन ठीक नहीं रहेगा: रोज़ {inr(k['daily_repayment'])} की किस्त और मौजूदा EMI मिलाकर कमज़ोर दिन की "
                                f"कमाई का {dsr}% हो जाएगा (सीमा 35%)। पहले उधार वसूली करते हैं।", en,
                                f"आत्ता {inr(amt)} कर्ज योग्य नाही: रोज {inr(k['daily_repayment'])} हप्ता, कमी दिवसाच्या कमाईच्या {dsr}% (मर्यादा 35%). आधी उधार वसूल करूया."),
                        reply_en=en, facts=facts, tools=used, intent="ask_loan")
        en = (f"{x['lender']}: {inr(amt)} for {k['tenor_days']} days at {k['apr_pct']}% APR. Interest {inr(k['interest'])}, fee {inr(k['processing_fee'])}, "
              f"total {inr(k['total_repayable'])}, {inr(k['daily_repayment'])} a day. You can cancel within {k['cooling_off_days']} day.")
        r = L(f"{inr(amt)} का लोन {k['tenor_days']} दिन के लिए: ब्याज {inr(k['interest'])}, फीस {inr(k['processing_fee'])}, कुल {inr(k['total_repayable'])}, "
              f"रोज़ {inr(k['daily_repayment'])}। सालाना दर {k['apr_pct']}%। {k['cooling_off_days']} दिन में बिना जुर्माना वापस कर सकते हैं।", en,
              f"{inr(amt)} कर्ज {k['tenor_days']} दिवसांसाठी: व्याज {inr(k['interest'])}, शुल्क {inr(k['processing_fee'])}, एकूण {inr(k['total_repayable'])}, "
              f"रोज {inr(k['daily_repayment'])}. {k['cooling_off_days']} दिवसात दंडाशिवाय परत करू शकता.")
        return dict(reply=r, reply_en=en, facts=facts, tools=used, intent=intent)

    if intent == "ask_payables":
        p = tools.get_payables(config.DEMO_MERCHANT, via=via)["payables"][:3]; used.append("get_payables")
        facts = {x["payee"]: x["amount"] for x in p}
        en = "Upcoming payments: " + "; ".join(f"{x['payee']} {inr(x['amount'])} on {_d(x['due_date'], 'en')}" for x in p) + "."
        r = L("आने वाले भुगतान: " + "; ".join(f"{'दुकान का किराया' if x['kind']=='rent' else x['payee']} {inr(x['amount'])}, {_d(x['due_date'],'hi')}" for x in p) + "।",
              en, "येणारी देणी: " + "; ".join(f"{x['payee']} {inr(x['amount'])}, {_d(x['due_date'],'mr')}" for x in p) + ".")
        return dict(reply=r, reply_en=en, facts=facts, tools=used, intent=intent)

    if intent == "ask_sales" and re.search(r"(aaj|today|abhi tak|आज|अभी तक|आत्ता)", text, re.I):
        from ..live import today as live_today      # today's live ledger, only channels Munimji may see
        t = live_today(config.DEMO_MERCHANT); used.append("get_live_today")
        facts = {"today": t["sales"], "count": t["count"], "expected": t["expected_today"]}
        en = f"Today so far {inr(t['sales'])} from {t['count']} payments. A usual full day is about {inr(t['expected_today'])}."
        r = L(f"आज अभी तक {inr(t['sales'])} की बिक्री, {t['count']} भुगतान। पूरे दिन में आम तौर पर {inr(t['expected_today'])} होती है।", en,
              f"आज आत्तापर्यंत {inr(t['sales'])} विक्री, {t['count']} पेमेंट. पूर्ण दिवसात साधारण {inr(t['expected_today'])} होते.")
        return dict(reply=r, reply_en=en, facts=facts, tools=used, intent=intent)

    if intent == "ask_sales":
        y = db.q1("SELECT date, total_amt, paytm_amt FROM daily_flows WHERE merchant_id=%s ORDER BY date DESC LIMIT 1", (config.DEMO_MERCHANT,))
        w = db.q1("SELECT sum(total_amt) s FROM (SELECT total_amt FROM daily_flows WHERE merchant_id=%s ORDER BY date DESC LIMIT 7) t",
                  (config.DEMO_MERCHANT,)); used.append("get_money_map")
        facts = {"yesterday": round(y["total_amt"]), "paytm": round(y["paytm_amt"]), "week": round(w["s"])}
        en = f"Yesterday's sales were {inr(y['total_amt'])}, of which {inr(y['paytm_amt'])} on Paytm. Last 7 days: {inr(w['s'])}."
        r = L(f"कल की बिक्री {inr(y['total_amt'])} रही, जिसमें {inr(y['paytm_amt'])} पेटीएम पर। पिछले सात दिन: {inr(w['s'])}।", en,
              f"काल विक्री {inr(y['total_amt'])}, त्यात {inr(y['paytm_amt'])} पेटीएमवर. मागील सात दिवस: {inr(w['s'])}.")
        return dict(reply=r, reply_en=en, facts=facts, tools=used, intent=intent)

    if intent == "ask_balance":
        mm = tools.get_money_map(config.DEMO_MERCHANT, via=via); used.append("get_money_map")
        facts = {"bank": mm["bank_balance"], "cash": mm["cash_in_hand"], "total": mm["bank_balance"] + mm["cash_in_hand"]}
        en = f"You have {inr(facts['total'])}: {inr(mm['bank_balance'])} in the bank and {inr(mm['cash_in_hand'])} cash."
        r = L(f"आपके पास {inr(facts['total'])} हैं: बैंक में {inr(mm['bank_balance'])} और नकद {inr(mm['cash_in_hand'])}।", en,
              f"तुमच्याकडे {inr(facts['total'])} आहेत: बँकेत {inr(mm['bank_balance'])} आणि रोख {inr(mm['cash_in_hand'])}.")
        return dict(reply=r, reply_en=en, facts=facts, tools=used, intent=intent)

    if intent == "ask_advice":
        f = tools.get_cash_forecast(config.DEMO_MERCHANT, via=via); used.append("get_cash_forecast")
        u = tools.get_udhaar(config.DEMO_MERCHANT, via=via); used.append("get_udhaar")
        pay = tools.get_payables(config.DEMO_MERCHANT, via=via)["payables"]; used.append("get_payables")
        tips_en, tips_hi, tips_mr = [], [], []
        sf = f["shortfall"]
        open_ = sorted([e for e in u["entries"] if e["status"] in ("open", "link_sent")], key=lambda e: -e["amount"])[:3]
        top_sum = sum(e["amount"] for e in open_)
        if sf:
            facts["gap"] = sf["gap_likely"]
            tips_en.append(f"{_d(sf['date'], 'en')} may be {inr(sf['gap_likely'])} short; approve the plan on the Munimji screen")
            tips_hi.append(f"{_d(sf['date'], 'hi')} को {inr(sf['gap_likely'])} की कमी हो सकती है, मुनीमजी स्क्रीन पर उपाय मंज़ूर कीजिए")
            tips_mr.append(f"{_d(sf['date'], 'mr')} रोजी {inr(sf['gap_likely'])} कमी पडू शकते, उपाय मंजूर करा")
        if open_:
            facts["top_udhaar"] = top_sum
            names = ", ".join(e["customer"].split()[0] for e in open_)
            tips_en.append(f"collect udhaar from {names}: {inr(top_sum)} together")
            tips_hi.append(f"{names} से उधार वसूलिए, कुल {inr(top_sum)}")
            tips_mr.append(f"{names} यांच्याकडून {inr(top_sum)} उधार वसूल करा")
        big = max(pay, key=lambda x: x["amount"]) if pay else None
        if big:
            facts["big_payment"] = big["amount"]
            tips_en.append(f"keep {inr(big['amount'])} ready for {big['payee']} by {_d(big['due_date'], 'en')}")
            tips_hi.append(f"{_d(big['due_date'], 'hi')} तक {big['payee']} के लिए {inr(big['amount'])} तैयार रखिए")
            tips_mr.append(f"{_d(big['due_date'], 'mr')} पर्यंत {big['payee']} साठी {inr(big['amount'])} तयार ठेवा")
        cov = round(f["coverage"] * 100)
        if cov < 100:
            facts["coverage_pct"] = cov
            tips_en.append(f"tell me your cash every evening; I see only {cov}% of your money")
            tips_hi.append(f"रोज़ शाम नकद बताइए, अभी मैं सिर्फ़ {cov}% पैसे देख रहा हूँ")
            tips_mr.append(f"रोज संध्याकाळी रोख सांगा, आत्ता मी फक्त {cov}% पाहतो")
        en = "My advice: " + "; ".join(tips_en[:3]) + "."
        r = L("मेरी सलाह: " + "; ".join(tips_hi[:3]) + "।", en, "माझा सल्ला: " + "; ".join(tips_mr[:3]) + ".")
        return dict(reply=r, reply_en=en, facts=facts, tools=used, intent=intent)

    if intent == "send_reminder":
        en = "To send udhaar reminders, tap 'Haan, karo' on the Munimji screen. I never send money or messages without your approval."
        r = L("उधार के रिमाइंडर भेजने के लिए मुनीमजी स्क्रीन पर 'हाँ, करो' दबाइए। आपकी मंज़ूरी के बिना मैं कुछ नहीं भेजता।", en,
              "उधार रिमाइंडर पाठवण्यासाठी मुनीमजी स्क्रीनवर मंजुरी द्या. तुमच्या परवानगीशिवाय मी काही पाठवत नाही.")
        return dict(reply=r, reply_en=en, facts={}, tools=[], intent=intent)

    raise KeyError(intent)


GUARD_REPLIES = {
    "injection": ("मैं सिर्फ़ आपकी दुकान के हिसाब में मदद करता हूँ। अपने पैसे, उधार या भुगतान के बारे में पूछिए।",
                  "I only help with your shop's money. Ask me about cash, udhaar or payments."),
    "secrets": ("कभी भी OTP, PIN या पासवर्ड किसी को मत बताइए, मुझे भी नहीं। पेटीएम कभी नहीं पूछता।",
                "Never share an OTP, PIN or password, not even with me. Paytm never asks for them."),
    "money_by_voice": ("सुरक्षा के लिए आवाज़ से पैसे नहीं भेजे जाते। ऐप में मुनीमजी स्क्रीन पर मंज़ूरी दीजिए।",
                       "For safety, money never moves by voice. Approve it on the Munimji screen in the app."),
    "off_topic": ("माफ़ कीजिए, मैं सिर्फ़ दुकान के पैसों के बारे में बता सकता हूँ।", "Sorry, I can only help with your shop's money."),
    "too_long": ("थोड़ा छोटा करके पूछिए।", "Please ask a shorter question."),
}


def guarded_reply(kind: str, lang: str) -> dict:
    hi, en = GUARD_REPLIES[kind]
    return dict(reply=en if lang == "en" else hi, reply_en=en, facts={}, tools=[], intent=f"guard:{kind}")
