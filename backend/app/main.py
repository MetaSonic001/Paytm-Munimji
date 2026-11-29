"""Munimji backend: one FastAPI process serving the app API, realtime events,
cached audio, and the MCP server (/mcp/)."""
from __future__ import annotations

import asyncio
import contextlib
import csv
import json
import shutil
import threading
import time
import uuid
from datetime import date, timedelta

from fastapi import FastAPI, File, Form, HTTPException, UploadFile, WebSocket, WebSocketDisconnect
from fastapi.concurrency import run_in_threadpool
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from . import agent, config, db, events, tools
from .mcp_server import TokenAuth, mcp
from .services import diagnosis, forecast, intent, llm, ocr, privacy, voice
from .util import inr

HI_DAYS = {"Mon": "सोमवार", "Tue": "मंगलवार", "Wed": "बुधवार", "Thu": "गुरुवार", "Fri": "शुक्रवार", "Sat": "शनिवार", "Sun": "रविवार"}
HI_MONTHS = {11: "नवंबर", 12: "दिसंबर", 1: "जनवरी"}
M = config.DEMO_MERCHANT


def _warm():
    """Pre-load models/caches, then print one checklist so you know at a glance if the demo is safe."""
    checks: list[tuple[str, bool, str]] = [("Groq key", bool(config.GROQ_API_KEY), "found" if config.GROQ_API_KEY else "set GROQ_API_KEY in .env")]

    def step(name, fn, ok_text=lambda r: ""):
        t = time.time()
        try:
            r = fn()
            checks.append((name, True, f"{time.time() - t:4.1f} s   {ok_text(r)}".rstrip()))
        except Exception as e:
            checks.append((name, False, f"{type(e).__name__}: {str(e)[:80]}"))

    step("Database + forecast", lambda: forecast.cash_forecast(M),
         lambda f: f"Rahul's gap {inr(f['shortfall']['gap_p50'])}" if f.get("shortfall")
         else "fresh demo (gap appears after the bill scan)")
    step("Knowledge search", lambda: __import__("app.services.rag", fromlist=["x"]).search("loan"))
    step("Bill/khata reader", lambda: ocr._ocria(str(config.DATA / "docs" / "bills" / "bill_shree_ganesh_handwritten.jpg")))

    def _voice():
        for lg, txt in GREET.items():   # instant "जी, बोलिए?" on wake
            voice.tts(txt, lg)
        for hi, en in intent.GUARD_REPLIES.values():
            voice.tts(hi, "hi")
    step("Voice (Edge TTS)", _voice)

    bad = [c for c in checks if not c[1]]
    ip = config.lan_ip()
    out = ["", "  Startup checks"]
    out += [f"    {'OK  ' if ok else 'FAIL'}  {name:<21}{note}" for name, ok, note in checks]
    out += ["", "  READY: safe to demo" if not bad else f"  NOT READY: {len(bad)} check(s) failed, see above", "",
            "  On this laptop",
            "    Soundbox   http://localhost:3000/soundbox",
            "    Console    http://localhost:3000/console",
            "    API docs   http://localhost:8000/docs",
            "  On phones (same Wi-Fi or hotspot as this laptop)",
            f"    Soundbox   http://{ip}:3000/soundbox",
            f"    App        Expo Go, scan the QR in the Expo window (talks to http://{ip}:8000)",
            ""]
    print("\n".join(out), flush=True)


@contextlib.asynccontextmanager
async def lifespan(app: FastAPI):
    db.init_schema()
    try:
        from . import whatsapp
        whatsapp.ensure_seeded()
    except Exception as e:
        print("WhatsApp seed skipped:", e)
    if not db.q1("SELECT 1 AS x FROM daily_flows WHERE merchant_id=%s LIMIT 1", (M,)):
        print(f"\n*** WARNING: database has no data for {M}. Run `python -m data_gen.seed` in backend/ first. ***\n", flush=True)
    events.set_loop(asyncio.get_running_loop())
    threading.Thread(target=_warm, daemon=True).start()
    async with mcp.session_manager.run():
        yield


app = FastAPI(title="Munimji API", lifespan=lifespan)
from .console import router as console_router  # noqa: E402
app.include_router(console_router)
from .insights import router as insights_router  # noqa: E402
app.include_router(insights_router)
from .explain import router as explain_router  # noqa: E402
app.include_router(explain_router)
from .live import router as live_router  # noqa: E402
app.include_router(live_router)
from .whatsapp import router as wa_router  # noqa: E402
app.include_router(wa_router)
from .calls import router as calls_router  # noqa: E402
app.include_router(calls_router)
from .telephony import router as telephony_router  # noqa: E402
app.include_router(telephony_router)
from . import dialog  # noqa: E402
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])
app.mount("/static", StaticFiles(directory=str(config.STATIC)), name="static")


# ---------------- helpers ----------------
def hi_date(d: str) -> str:
    x = date.fromisoformat(d)
    return f"{HI_DAYS[x.strftime('%a')]} {x.day} {HI_MONTHS.get(x.month, '')}"


def briefing_text(f: dict, lang: str = "hi") -> str:
    y = db.q1("SELECT total_amt FROM daily_flows WHERE merchant_id=%s ORDER BY date DESC LIMIT 1", (M,))
    sf = f["shortfall"]
    if lang == "en":
        s = f"Good morning Rahul ji. Yesterday's sales were {inr(y['total_amt'])}. "
        s += (f"On {sf['weekday']} {sf['date'][8:]} you may be short by about {inr(sf['gap_p50'])}. Munimji has a plan ready."
              if sf else "No cash shortfall in the next 14 days.")
        return s
    s = f"नमस्ते राहुल जी। कल आपकी दुकान में {inr(y['total_amt'])} की बिक्री हुई। "
    s += (f"{hi_date(sf['date'])} को लगभग {inr(sf['gap_p50'])} की कमी हो सकती है। मुनीमजी ऐप में उपाय तैयार हैं।"
          if sf else "अगले चौदह दिन पैसों की कोई कमी नहीं दिख रही।")
    return s


def _facts():
    with open(config.DATA / "research" / "facts.csv", encoding="utf-8") as f:
        return list(csv.DictReader(f))


# ---------------- health / merchant ----------------
@app.get("/api/health")
def health():
    return {"ok": True, "groq": config.has_groq(), "ocr_engine": config.OCR_ENGINE, "today": str(config.DEMO_TODAY),
            "forecast_model_loaded": forecast._pipe is not None, "llm_model": config.GROQ_MODEL}


@app.get("/api/merchant")
def merchant():
    p = tools.get_merchant_profile(M)
    mm = tools.get_money_map(M)
    loan = tools.get_loan(M)["loans"]
    return {"profile": p, "money_map": mm, "loans": loan}


class Onboard(BaseModel):
    lang: str = "hi"
    consent_aa: bool = True
    soundbox: bool = True                 # Munimji on the Soundbox too, or app only
    preset: str = "shop_closed"           # when the Soundbox may speak money details: shop_closed | anytime | never
    answers: str = "phone"                # wake-word questions outside those times: phone | aloud
    payment_updates: str = "amount_only"  # after udhaar is paid: amount_only | detail
    open_time: str = "08:00"              # shop opening time (HH:MM), set by the merchant at onboarding
    close_time: str = "22:00"             # shop closing time


class Prefs(BaseModel):
    soundbox: bool | None = None
    preset: str | None = None
    answers: str | None = None
    payment_updates: str | None = None


@app.post("/api/onboard")
def onboard(b: Onboard):
    before = forecast.coverage(M)["score"]
    from datetime import datetime
    cons = {"paytm": True, "aa_bank": b.consent_aa, "purpose": "Cash-flow forecast & offers", "valid_days": 180,
            "granted_at": time.strftime("%Y-%m-%d %H:%M"), "last_sync": datetime.now().isoformat(timespec="seconds")}
    from . import shop
    try:
        hrs = shop.set_hours(b.open_time, b.close_time)
    except ValueError as e:
        raise HTTPException(422, str(e))
    db.ex("UPDATE state SET activated=true, lang=%s, consents=%s WHERE merchant_id=%s", (b.lang, db.jdump(cons), M))
    sbp = {"preset": b.preset, "answers": b.answers, "payment_updates": b.payment_updates, "speak_until": None}
    if b.preset == "shop_closed":
        sbp["talk_times"] = shop.talk_windows(hrs)     # Munimji time = before opening / after closing, from his own hours
    pv = privacy.save(M, {"channels": {"app": True, "soundbox": b.soundbox}, "soundbox": sbp})
    events.emit("prefs_updated", pv, M)
    after = forecast.coverage(M)
    events.trace("consent: Account Aggregator (bank)", {"purpose": cons["purpose"], "valid_days": 180}, via="aa")
    events.emit("activated", {"coverage_before": before, "coverage_after": after["score"]}, M)
    return {"coverage_before": before, "coverage_after": after, "consent": cons, "privacy": pv}


@app.get("/api/prefs")
def get_prefs():
    from . import shop
    return {**privacy.status(M), "shop_hours": shop.hours(M)}


class Hours(BaseModel):
    open_time: str
    close_time: str


@app.post("/api/prefs/hours")
def set_hours(b: Hours):
    """Shop opening / closing time (settings). Moves the Soundbox 'Munimji time' windows with it."""
    from . import shop
    try:
        hrs = shop.set_hours(b.open_time, b.close_time)
    except ValueError as e:
        raise HTTPException(422, str(e))
    pv = privacy.get(M)
    if pv["soundbox"].get("preset") == "shop_closed":
        privacy.save(M, {"soundbox": {"talk_times": shop.talk_windows(hrs)}})
    events.emit("prefs_updated", privacy.status(M), M)
    return {**privacy.status(M), "shop_hours": hrs}


@app.post("/api/prefs")
def set_prefs(b: Prefs):
    upd = {"channels": {}, "soundbox": {}}
    if b.soundbox is not None:
        upd["channels"]["soundbox"] = b.soundbox
    for k in ("preset", "answers", "payment_updates"):
        if getattr(b, k) is not None:
            upd["soundbox"][k] = getattr(b, k)
    if b.preset:
        from . import shop
        upd["soundbox"]["talk_times"] = (shop.talk_windows(shop.hours(M)) if b.preset == "shop_closed"
                                         else privacy.PRESETS.get(b.preset, privacy.PRESETS["shop_closed"]))
    st = privacy.save(M, upd)
    events.emit("prefs_updated", st, M)
    return st


@app.post("/api/prefs/lang")
def set_lang(lang: str):
    """The merchant's language for the app, Munimji's voice and the Soundbox (hi | mr | en)."""
    if lang not in ("hi", "mr", "en"):
        raise HTTPException(400, "lang must be hi, mr or en")
    db.ex("UPDATE state SET lang=%s WHERE merchant_id=%s", (lang, M))
    events.emit("prefs_updated", {"lang": lang})
    return {"lang": lang}


@app.post("/api/prefs/speak-now")
def prefs_speak_now(minutes: int = 30):
    """'Customers have left': let the Soundbox speak money details for the next N minutes."""
    st = privacy.speak_now(M, minutes)
    events.emit("prefs_updated", st, M)
    return st


@app.get("/api/forecast")
def get_forecast():
    if not tools.is_active(M):
        # Before activation + consent Munimji has no right to the merchant's bank or cash numbers: send only what Paytm sees.
        return {"merchant_id": M, "today": config.DEMO_TODAY.isoformat(), "locked": True, "opening_balance": None,
                "bank_balance": None, "cash_in_hand": None, "model": "", "coverage": forecast.coverage(M),
                "days": [], "shortfall": None, "compute_ms": 0}
    return forecast.cash_forecast(M)


@app.get("/api/briefing")
async def briefing(lang: str = "hi", device: str = "app"):
    if not tools.is_active(M):
        if device == "soundbox":
            return {"text": "", "audio_url": None, "shortfall": None, "private": True, "inactive": True}
        text = tools.INACTIVE.get(lang, tools.INACTIVE["hi"])
        return {"text": text, "audio_url": stream_url(text, lang), "shortfall": None, "inactive": True}
    f = await run_in_threadpool(forecast.cash_forecast, M)
    text = briefing_text(f, lang)
    if device == "soundbox":
        d = privacy.decide(M, "proactive")
        if d != "speak":
            events.emit("munimji_note", {"text": text, "why": "Briefing sent to your phone (outside Munimji time)"}, M)
            if d == "off":
                return {"text": "", "audio_url": None, "shortfall": None, "private": True}
            text = privacy.DISCREET.get(lang, privacy.DISCREET["hi"])
            return {"text": text, "audio_url": await voice.tts_async(text, lang), "shortfall": None, "private": True}
    url = None
    with contextlib.suppress(Exception):
        url = await voice.tts_async(text, lang)
    return {"text": text, "audio_url": url, "shortfall": f["shortfall"]}


@app.get("/api/udhaar")
def udhaar():
    return tools.get_udhaar(M)


@app.get("/api/payables")
def payables():
    return tools.get_payables(M)


class NewUdhaar(BaseModel):
    customer: str
    amount: float
    given_date: str | None = None
    customer_local: str | None = None


@app.post("/api/udhaar/add")
def add_udhaar(b: NewUdhaar):
    """Len-Den: write one udhaar entry by hand (same as a khata line)."""
    if not tools.is_active(M):
        raise HTTPException(409, "Activate Munimji first")
    if b.amount <= 0 or not b.customer.strip():
        raise HTTPException(422, "name and amount needed")
    from . import people
    p = people.find(b.customer.strip()) or {}
    name = p.get("name") if p.get("type") == "customer" else b.customer.strip().title()
    db.ex("INSERT INTO udhaar(merchant_id,customer,customer_local,phone,amount,given_date,source) VALUES(%s,%s,%s,%s,%s,%s,'manual')",
          (M, name, b.customer_local or p.get("name_local"), p.get("phone"), b.amount, b.given_date or str(config.DEMO_TODAY)))
    events.emit("forecast_updated", {"reason": f"udhaar added: {name}"}, M)
    return {"ok": True, "customer": name, "udhaar": tools.get_udhaar(M)}


class NewBill(BaseModel):
    payee: str
    amount: float
    due_date: str
    kind: str = "supplier"
    flexible: bool | None = None          # default: supplier bills can be split, rent/salary/utility can't


@app.post("/api/payables/add")
def add_bill(b: NewBill):
    """Len-Den: a supplier bill / rent / any payment due, typed by hand (same as scanning a bill)."""
    if not tools.is_active(M):
        raise HTTPException(409, "Activate Munimji first")
    if b.amount <= 0 or not b.payee.strip():
        raise HTTPException(422, "payee and amount needed")
    try:
        date.fromisoformat(b.due_date)
    except ValueError:
        raise HTTPException(422, "due_date must be YYYY-MM-DD")
    db.ex("INSERT INTO payables(merchant_id,payee,kind,amount,due_date,flexible,source) VALUES(%s,%s,%s,%s,%s,%s,'manual')",
          (M, b.payee.strip(), b.kind, b.amount, b.due_date, b.kind == "supplier" if b.flexible is None else b.flexible))
    forecast._cache.clear()
    events.emit("forecast_updated", {"reason": f"bill added: {b.payee}"}, M)
    return {"ok": True, "payables": tools.get_payables(M), "forecast": forecast.cash_forecast(M)}


# ---------------- plan (LangGraph loop) ----------------
@app.post("/api/plan")
def plan():
    if not tools.is_active(M):
        raise HTTPException(409, "Activate Munimji first")
    return agent.start_loop(M)


class Approve(BaseModel):
    thread_id: str
    action_ids: list[int]


@app.post("/api/plan/approve")
def approve(b: Approve):
    return agent.resume_loop(b.thread_id, b.action_ids)


# ---------------- documents ----------------
def _save_doc(kind, path, res):
    r = db.q1("INSERT INTO documents(merchant_id,kind,path,ocr_text,extracted,engine,ms) VALUES(%s,%s,%s,%s,%s,%s,%s) RETURNING id",
              (M, kind, path, res["ocr_text"], db.jdump(res["data"]), res["engine"], res["ocr_ms"] + res["structure_ms"]))
    return r["id"]


@app.post("/api/scan")
async def scan(kind: str = Form(...), file: UploadFile = File(...)):
    if kind not in ("khata", "bill"):
        raise HTTPException(400, "kind must be khata or bill")
    dst = config.STATIC / "uploads" / f"{uuid.uuid4().hex[:10]}_{file.filename or 'img.jpg'}"
    with open(dst, "wb") as f:
        shutil.copyfileobj(file.file, f)
    res = await run_in_threadpool(ocr.extract, str(dst), kind)
    res["document_id"] = _save_doc(kind, str(dst), res)
    events.trace(f"ocr: {kind}", {"engine": res["engine"], "method": res["method"], "ms": res["ocr_ms"]}, via="ocr")
    return res


@app.get("/api/scan/samples")
def samples():
    out = []
    for kind, folder in (("khata", "khata"), ("bill", "bills")):
        for f in sorted((config.DATA / "docs" / folder).glob("*.jpg")):
            out.append({"kind": kind, "name": f.stem, "url": f"/api/docs/{folder}/{f.name}"})
    return {"samples": out}


@app.get("/api/docs/{folder}/{name}")
def doc_file(folder: str, name: str):
    from fastapi.responses import FileResponse
    p = config.DATA / "docs" / folder / name
    if folder not in ("khata", "bills") or not p.exists():
        raise HTTPException(404)
    return FileResponse(p)


class SampleScan(BaseModel):
    kind: str
    name: str


@app.post("/api/scan/sample")
async def scan_sample(b: SampleScan):
    folder = "khata" if b.kind == "khata" else "bills"
    p = config.DATA / "docs" / folder / f"{b.name}.jpg"
    if not p.exists():
        raise HTTPException(404)
    res = await run_in_threadpool(ocr.extract, str(p), b.kind)
    res["document_id"] = _save_doc(b.kind, str(p), res)
    res["image_url"] = f"/api/docs/{folder}/{p.name}"
    events.trace(f"ocr: {b.kind}", {"engine": res["engine"], "method": res["method"], "ms": res["ocr_ms"]}, via="ocr")
    return res


class Confirm(BaseModel):
    kind: str
    data: dict


@app.post("/api/scan/confirm")
def confirm(b: Confirm):
    n = 0
    if b.kind == "khata":
        for e in b.data.get("entries", []):
            if e.get("type", "given") != "given":
                continue
            exists = db.q1("SELECT id FROM udhaar WHERE merchant_id=%s AND customer=%s AND amount=%s", (M, e["name"], e["amount"]))
            if exists:
                continue
            db.ex("INSERT INTO udhaar(merchant_id,customer,customer_local,phone,amount,given_date,source) "
                  "VALUES(%s,%s,%s,%s,%s,%s,'khata_scan')",
                  (M, e["name"], e.get("name_local"), "98XXXXXX" + str(10 + n), e["amount"], e.get("date") or str(config.DEMO_TODAY)))
            n += 1
    else:
        d = b.data
        exists = db.q1("SELECT id FROM payables WHERE merchant_id=%s AND lower(payee)=lower(%s) AND amount=%s", (M, d["supplier"], d["amount"]))
        if not exists:
            db.ex("INSERT INTO payables(merchant_id,payee,kind,amount,due_date,flexible,source,meta) "
                  "VALUES(%s,%s,'supplier',%s,%s,true,'bill_scan',%s)",
                  (M, d["supplier"], d["amount"], d.get("due_date") or str(config.DEMO_TODAY + timedelta(days=5)),
                   db.jdump({"invoice_no": d.get("invoice_no"), "items": d.get("items"),
                             "due_date_assumed": d.get("due_date_assumed", not d.get("due_date"))})))
            n = 1
    events.emit("forecast_updated", {"reason": f"{b.kind} confirmed ({n} items)"}, M)
    return {"added": n, "already_known": n == 0 and b.kind == "bill", "forecast": forecast.cash_forecast(M)}


# ---------------- voice / ask ----------------
def fast_answer(ti: dict, lang: str) -> dict | None:
    """Deterministic answers for the most common intents: instant, exact numbers, no LLM reasoning."""
    intent = ti.get("intent")
    amts = [a for a in (ti.get("amounts") or []) if isinstance(a, (int, float))]
    en = hi = None
    tools_used = []
    if intent == "log_cash" and amts:
        cin = float(amts[0]); cout = float(amts[1]) if len(amts) > 1 else 0.0
        r = tools.log_cash(M, cin, cout, ti.get("english", "")[:80], via="voice")
        tools_used = ["log_cash"]
        cov = round(r["coverage"] * 100)
        en = f"Done. Recorded {inr(cin)} cash in" + (f" and {inr(cout)} paid out" if cout else "") + f". Munimji now sees {cov}% of your money."
        hi = f"ठीक है, {inr(cin)} नकद आमदनी" + (f" और {inr(cout)} खर्च" if cout else "") + f" दर्ज कर लिया। अब मुनीमजी आपके {cov}% पैसे देख रहे हैं।"
    elif False and intent == "ask_forecast":
        f = forecast.cash_forecast(M); tools_used = ["get_cash_forecast"]
        sf = f["shortfall"]
        if sf:
            big = [d for d in sf["drivers"] if d["type"] == "outflow" and "Daily" not in d["label"] and "repayment" not in d["label"]][:2]
            bl = " and ".join(f"{d['label']} {inr(d['amount'])}" for d in big)
            en = (f"On {sf['weekday']} {int(sf['date'][8:])} Dec you may be short by about {inr(sf['gap_p50'])} "
                  f"({round(sf['probability']*100)}% chance). Biggest payments: {bl}. Open the Munimji tab for a plan.")
            hl = " और ".join(("दुकान का किराया" if d["label"].startswith("Shop rent") else d["label"]) + f" {inr(d['amount'])}" for d in big)
            hi = (f"{hi_date(sf['date'])} को लगभग {inr(sf['gap_p50'])} कम पड़ सकते हैं। "
                  f"बड़े भुगतान: {hl}। उपाय मुनीमजी टैब में है।")
        else:
            en = "No shortfall in the next 14 days. Your money looks safe."
            hi = "अगले चौदह दिन पैसों की कोई कमी नहीं दिख रही। सब ठीक है।"
    elif False and intent == "ask_udhaar":
        u = tools.get_udhaar(M, via="voice"); tools_used = ["get_udhaar"]
        open_ = [e for e in u["entries"] if e["status"] in ("open", "link_sent")]
        if open_:
            top = max(open_, key=lambda e: e["amount"])
            en = f"{len(open_)} customers owe you {inr(u['open_total'])} in total. The most is {top['customer']} with {inr(top['amount'])}."
            hi = f"कुल {inr(u['open_total'])} उधार बाकी है, {len(open_)} ग्राहकों से। सबसे ज़्यादा {top['customer']} जी का {inr(top['amount'])} है।"
        else:
            en = "No open udhaar right now. Scan your khata so I can track it."
            hi = "अभी कोई उधार दर्ज नहीं है। अपनी उधार खाता का फोटो स्कैन कीजिए।"
    if en is None:
        return None
    return {"reply_en": en, "local": hi if lang == "hi" else (en if lang == "en" else None), "tools": tools_used}


async def _answer(english: str, lang: str, timings: dict, ti: dict | None = None) -> dict:
    t = time.time()
    fa = await run_in_threadpool(fast_answer, ti or {}, lang) if ti else None
    if fa:
        timings["fast_path_ms"] = int((time.time() - t) * 1000)
        local = fa["local"] or llm.clean(await run_in_threadpool(llm.translate_out, fa["reply_en"], lang))
        events.trace("voice: fast path", {"intent": ti.get("intent"), "tools": fa["tools"]}, via="agent")
        return {"reply_en": fa["reply_en"], "reply": local, "tools": fa["tools"], "route": "llm-fast", "intent": ti.get("intent"),
                "facts": {}}
    a = await agent.ask(english, M)
    timings["agent_ms"] = a["ms"]
    reply_en, dropped = llm.enforce_r8(llm.clean(a["answer"]), a["tool_text"])
    if dropped:
        events.trace("policy R8: removed unsupported numbers", {"amounts": dropped}, via="policy")
    t = time.time()
    local = llm.clean(await run_in_threadpool(llm.translate_out, reply_en, lang)) if lang != "en" else reply_en
    if lang != "en" and not llm.numbers_safe(reply_en + "\n" + a["tool_text"], local):
        local = await run_in_threadpool(llm.translate_out, reply_en, lang)   # R8: regenerate once
    timings["translate_out_ms"] = int((time.time() - t) * 1000)
    return {"reply_en": reply_en, "reply": local, "tools": a["tools"], "route": "agent", "intent": "agent",
            "facts": {"tool_numbers": sorted(llm.numbers_in(a["tool_text"]))[:200]}}


WAKE_WINDOW: dict[str, float] = {}
OFFER_AFTER = {"ask_udhaar", "ask_shortfall", "ask_plan", "briefing", "ask_advice", "what_if"}
GREET = {"hi": "जी, बोलिए? मैं सुन रहा हूँ।", "mr": "जी, बोला? मी ऐकतोय.", "en": "Yes, tell me. I'm listening."}


def stream_url(text: str, lang: str, voice_name: str | None = None) -> str:
    from urllib.parse import quote
    return f"/api/tts/stream?lang={lang}&text={quote(text)}" + (f"&voice_name={voice_name}" if voice_name else "")


async def respond(text: str, lang_hint: str, timings: dict, device: str | None = None, wake_mode: bool = False,
                  heard_lang: str | None = None) -> dict:
    """Deterministic first: wake -> guard -> rules -> (LLM pivot + agent fallback). Every reply is streamed as audio."""
    t = time.time()
    woke, rest = intent.wake(text)
    if wake_mode:
        now = time.time()
        if not woke and WAKE_WINDOW.get(device or "-", 0) < now:
            return {"ignored": True, "transcript": text}
        WAKE_WINDOW[device or "-"] = now + 12
    q = rest if woke else text
    lang = intent.detect_lang(q or text, lang_hint)
    if heard_lang in ("gu", "ta", "te", "bn", "kn", "ml", "pa", "ur"):
        lang = heard_lang          # Whisper heard another Indian language: answer in it
    lang = lang if lang in voice.VOICES else lang_hint
    if woke and not q:
        res = {"reply": GREET.get(lang, GREET["hi"]), "reply_en": GREET["en"], "facts": {}, "tools": [], "intent": "greet", "route": "wake"}
    elif not tools.is_active(M):
        res = {"reply": tools.INACTIVE.get(lang, tools.INACTIVE["hi"]), "reply_en": tools.INACTIVE["en"], "facts": {}, "tools": [],
               "intent": "inactive", "route": "inactive"}
    elif (g := intent.guard(q)):
        res = {**intent.guarded_reply(g, lang), "route": "guard"}
        events.trace("guard: blocked", {"kind": g, "text": q[:60]}, via="policy")
    elif dialog.active() and dialog.wants(q) and (dl := await run_in_threadpool(dialog.handle, q, lang)):
        res = {**dl, "route": "dialog"}        # multi-turn: 'sirf Ramesh aur Arif ko', 'Arif kaun hai?', 'kis kis ko?'
    elif intent.route(q) == "send_reminder" and (dl := await run_in_threadpool(dialog.start_from_request, q, lang)):
        res = {**dl, "route": "dialog"}
    elif (it := intent.route(q)):
        res = {**(await run_in_threadpool(intent.answer, it, q, lang)), "route": "rules"}
        if it in OFFER_AFTER and (off := await run_in_threadpool(dialog.offer_line, lang, it == "ask_udhaar")):
            res["reply"] = f"{res['reply']} {off[0]}"
            res["reply_en"] = f"{res.get('reply_en', '')} {off[1]}"
            res["offer"] = "udhaar_links"
    elif (dl := await run_in_threadpool(dialog.about, q, lang)):
        res = {**dl, "route": "dialog"}        # 'Arif kaun hai, kahan rehta hai?' — answered from the khata + profiles
    elif not config.has_groq():
        res = {**intent.guarded_reply("off_topic", lang), "route": "guard"}
    else:
        # LLM only NORMALISES messy speech into English; deterministic rules then answer if they can.
        ti = await run_in_threadpool(llm.translate_in, q, lang)
        timings["translate_in_ms"] = ti.get("ms")
        lang = ti.get("lang") if ti.get("lang") in voice.VOICES else lang
        en_q = ti.get("english") or q
        it2 = intent.route(en_q)
        if (g2 := intent.guard(en_q)):
            res = {**intent.guarded_reply(g2, lang), "route": "guard"}
        elif it2 == "send_reminder":
            res = {**(await run_in_threadpool(dialog.start_from_request, q, lang) or
                      await run_in_threadpool(intent.answer, it2, en_q, lang)), "route": "dialog"}
        elif it2:
            res = {**(await run_in_threadpool(intent.answer, it2, en_q, lang)), "route": "rules+norm"}
            if it2 in OFFER_AFTER and (off := await run_in_threadpool(dialog.offer_line, lang, it2 == "ask_udhaar")):
                res["reply"] = f"{res['reply']} {off[0]}"
                res["reply_en"] = f"{res.get('reply_en', '')} {off[1]}"
                res["offer"] = "udhaar_links"
        elif not (intent.ON_TOPIC.search(q) or intent.ON_TOPIC.search(en_q)):
            res = {**intent.guarded_reply("off_topic", lang), "route": "guard"}
        else:
            res = await _answer(en_q, lang, timings, ti)
        res["english"] = en_q
    if lang not in ("hi", "mr", "en") and res.get("reply_en") and res.get("route") in ("rules", "rules+norm", "guard", "wake"):
        # numbers came from rules; only the wording is translated, and R8 checks every ₹ survived unchanged
        loc = llm.clean(await run_in_threadpool(llm.translate_out, res["reply_en"], lang))
        res["reply"] = loc if llm.numbers_safe(res["reply_en"], loc) else res["reply_en"]
    timings["brain_ms"] = int((time.time() - t) * 1000)
    res["lang"] = lang
    res["audio_url"] = stream_url(res["reply"], lang)
    events.trace(f"voice: {res['route']}", {"intent": res.get("intent"), "lang": lang, "ms": timings["brain_ms"], "q": q[:60]}, via="voice")
    return res


@app.post("/api/voice")
async def voice_route(file: UploadFile = File(...), lang: str = Form("hi")):
    if not config.has_groq():
        raise HTTPException(503, "Voice needs GROQ_API_KEY in .env")
    t0 = time.time(); timings = {}
    st = db.q1("SELECT lang FROM state WHERE merchant_id=%s", (M,)) or {}
    mlang = st.get("lang") or lang
    s = await run_in_threadpool(voice.stt, await file.read(), file.filename or "audio.m4a", mlang)
    timings["stt_ms"] = s["ms"]
    if not s["text"]:
        raise HTTPException(422, "Could not hear anything, please try again")
    res = await respond(s["text"], lang, timings, heard_lang=s["lang"])
    timings["total_ms"] = int((time.time() - t0) * 1000)
    return {"transcript": s["text"], **res, "timings": timings}


@app.post("/api/voice/wake")
async def voice_wake(file: UploadFile = File(...), device: str = Form("soundbox"), lang: str = Form("hi")):
    """Hands-free: every speech segment from the Soundbox mic. Ignored unless it contains the wake word
    ("Suno / Hey Munimji") or arrives within 12 s of the last wake."""
    if not config.has_groq():
        raise HTTPException(503, "Voice needs GROQ_API_KEY in .env")
    t0 = time.time(); timings = {}
    s = await run_in_threadpool(voice.stt, await file.read(), file.filename or "seg.webm", None)
    timings["stt_ms"] = s["ms"]
    if not s["text"]:
        return {"ignored": True, "transcript": ""}
    if device == "soundbox" and privacy.decide(M, "answer") == "off":
        return {"ignored": True, "transcript": s["text"], "why": "Munimji is set to app only"}
    res = await respond(s["text"], lang, timings, device=device, wake_mode=True, heard_lang=s["lang"])
    if device == "soundbox" and not res.get("ignored") and res.get("intent") != "greet" and privacy.decide(M, "answer") == "discreet":
        events.emit("munimji_note", {"text": res["reply"], "heard": s["text"], "why": "Answer sent to your phone (outside Munimji time)"}, M)
        line = privacy.ANSWER_SENT.get(res.get("lang", lang), privacy.ANSWER_SENT["hi"])
        res = {**res, "reply": line, "audio_url": stream_url(line, res.get("lang", lang)), "private": True}
    timings["total_ms"] = int((time.time() - t0) * 1000)
    if not res.get("ignored"):
        events.emit("munimji_said", {"heard": s["text"], "reply": res["reply"], "route": res["route"], "ms": timings["total_ms"]})
    return {"transcript": s["text"], **res, "timings": timings}


class Ask(BaseModel):
    text: str
    lang: str = "hi"


@app.post("/api/ask")
async def ask_route(b: Ask):
    t0 = time.time(); timings = {}
    res = await respond(b.text, b.lang, timings)
    timings["total_ms"] = int((time.time() - t0) * 1000)
    return {"transcript": b.text, **res, "timings": timings}


@app.get("/api/tts/stream")
async def tts_stream(text: str, lang: str = "hi", voice_name: str | None = None):
    """Streams Edge TTS audio as it is generated (first bytes in ~0.3 s); cached for repeats."""
    import hashlib
    import edge_tts
    from fastapi.responses import FileResponse, StreamingResponse
    v = voice_name or voice.VOICES.get(lang, voice.VOICES["hi"])
    h = hashlib.sha1(f"{v}|{text}".encode()).hexdigest()[:16]
    path = config.STATIC / "tts" / f"{h}.mp3"
    if path.exists():
        return FileResponse(path, media_type="audio/mpeg")

    async def gen():
        buf = bytearray()
        async for ch in edge_tts.Communicate(text, v, rate="+5%").stream():
            if ch["type"] == "audio":
                buf.extend(ch["data"]); yield ch["data"]
        path.write_bytes(bytes(buf))
    return StreamingResponse(gen(), media_type="audio/mpeg")


class Cash(BaseModel):
    cash_in: float = 0
    cash_out: float = 0
    note: str = ""


@app.post("/api/cash")
def cash(b: Cash):
    return tools.log_cash(M, b.cash_in, b.cash_out, b.note)


@app.get("/api/tts")
async def tts(text: str, lang: str = "hi", voice_name: str | None = None):
    return {"audio_url": await voice.tts_async(text, lang, voice_name)}


# ---------------- pay page ----------------
@app.get("/api/pay/{link_id}")
def pay_get(link_id: str):
    l = db.q1("SELECT * FROM payment_links WHERE id=%s", (link_id,))
    if not l:
        raise HTTPException(404, "Link not found")
    return {**tools._link_view(l), "status": l["status"]}


@app.post("/api/pay/{link_id}")
async def pay_post(link_id: str):
    try:
        r = await run_in_threadpool(tools.pay_link, link_id)
    except KeyError:
        raise HTTPException(404, "Link not found")
    if r.get("already_paid"):
        return r
    asyncio.create_task(_announce(r))
    return r


async def _announce(r: dict):
    amt = inr(r["amount"])
    ann = f"पेटीएम पर {amt} प्राप्त हुए।"
    first = r["customer"].split()[0]
    if r.get("day"):
        wk = hi_date(r["day"]).split()[0]
        if r["gap_after"] > 0:
            munim = f"{first} जी का उधार जमा हुआ। {wk} की कमी {inr(r['gap_before'])} से घटकर {inr(r['gap_after'])} रह गई।"
        else:
            munim = f"{first} जी का उधार जमा हुआ। {wk} की कमी {inr(r['gap_before'])} थी, अब पूरी हो गई।"
    else:
        munim = f"{first} जी का उधार जमा हुआ। अगले चौदह दिन कोई कमी नहीं।"
    u1 = await voice.tts_async(ann, "hi", voice.SOUNDBOX_VOICE)
    say_detail = privacy.decide(M, "payment_detail") == "speak"
    events.emit("soundbox", {"kind": "payment", "amount": r["amount"], "customer": r["customer"], "text": ann,
                             "munimji_text": munim if say_detail else None,
                             "audio": [u1, stream_url(munim, "hi")] if say_detail else [u1],
                             "private": not say_detail, "gap_before": r.get("gap_before") if say_detail else None,
                             "gap_after": r.get("gap_after") if say_detail else None, "weekday": r.get("weekday") if say_detail else None}, M)
    if not say_detail:   # names and debts never spoken in front of customers: the update goes to the phone only
        events.emit("munimji_note", {"text": munim, "why": "Soundbox kept it private (customers may be around)"}, M)
    events.emit("forecast_updated", {"reason": f"{r['customer']} paid {amt}"}, M)


@app.post("/api/soundbox/test")
async def soundbox_test(amount: int = 100):
    """A walk-in customer pays on the Paytm QR: recorded in today's ledger like any real payment."""
    from .live import record
    return await run_in_threadpool(record, amount, "paytm", "sale", "in", "Customer", "Google Pay")


# ---------------- console (Paytm / lender) ----------------
@app.get("/api/console/portfolio")
def portfolio():
    counts = db.q("SELECT diagnosis, count(*) AS n FROM diagnoses GROUP BY diagnosis ORDER BY n DESC")
    demo = db.q("SELECT d.merchant_id, m.shop_name, m.owner, m.area, m.category, d.diagnosis, d.confidence, d.action, d.reasons, d.rule "
                "FROM diagnoses d JOIN merchants m USING(merchant_id) WHERE m.is_demo=1 ORDER BY m.merchant_id='M_RAHUL' DESC, d.diagnosis")
    sample = db.q("SELECT d.merchant_id, m.shop_name, m.area, m.category, d.diagnosis, d.confidence, d.action, d.reasons, d.rule "
                  "FROM diagnoses d JOIN merchants m USING(merchant_id) WHERE m.is_demo=0 AND d.diagnosis<>'healthy' "
                  "ORDER BY d.confidence DESC LIMIT 30")
    for r in demo + sample:
        r["action_title"] = diagnosis.ACTIONS[r["diagnosis"]][0]
    total = sum(c["n"] for c in counts)
    return {"total": total, "counts": counts, "demo": demo, "flagged_sample": sample,
            "no_action_share": round(sum(c["n"] for c in counts if c["diagnosis"] in ("healthy", "seasonal")) / max(total, 1), 3)}


@app.get("/api/console/cases")
def cases():
    return {"cases": [{**c, "created_at": str(c["created_at"]), "decided_at": str(c["decided_at"]) if c["decided_at"] else None}
                      for c in db.q("SELECT * FROM cases ORDER BY id DESC")]}


class Decision(BaseModel):
    decision: str
    note: str = ""


@app.post("/api/console/cases/{cid}/decision")
def decide(cid: int, b: Decision):
    db.ex("UPDATE cases SET status=%s, decision=%s, decided_at=now() WHERE id=%s",
          ("approved" if b.decision == "approve" else "rejected", b.note or b.decision, cid))
    events.trace("lender: human decision", {"case": cid, "decision": b.decision}, via="lender")
    events.emit("case_decided", {"id": cid, "decision": b.decision})
    return {"ok": True}


class CreditCheck(BaseModel):
    merchant_id: str = "M_RAJESH"
    amount: float = 100000


@app.post("/api/console/credit-check")
def credit_check(b: CreditCheck):
    return tools.get_credit_offers(b.merchant_id, b.amount)


@app.get("/api/console/impact")
def impact():
    return {"impact_sim": db.kv_get("impact_sim"), "forecast_backtest": db.kv_get("forecast_backtest"),
            "diagnosis_metrics": {k: v for k, v in (db.kv_get("diagnosis_metrics") or {}).items() if k != "tree_rules"},
            "facts": _facts()}


@app.get("/api/console/evals")
def evals():
    f = config.DATA / "evals" / "report.json"
    if not f.exists():
        return {"report": None}
    r = json.loads(f.read_text(encoding="utf-8"))
    return {"report": {k: v for k, v in r.items() if k != "rows"},
            "rows": [{k: x[k] for k in ("id", "text", "route", "ms", "intent_ok", "correct", "faithful", "lang_ok", "reply")} for x in r["rows"]]}


@app.get("/api/console/trace")
def trace(limit: int = 60):
    rows = db.q("SELECT type, payload, created_at FROM events ORDER BY id DESC LIMIT %s", (limit,))
    return {"events": [{**r, "created_at": str(r["created_at"])} for r in rows]}


@app.get("/api/facts")
def facts():
    return {"facts": _facts()}


def _set_sync(hours_ago: int) -> dict:
    from datetime import datetime, timedelta
    st = db.q1("SELECT consents FROM state WHERE merchant_id=%s", (M,))
    c = st["consents"] or {}
    if not c.get("aa_bank"):
        raise HTTPException(400, "Activate Munimji with bank consent first")
    c["last_sync"] = (datetime.now() - timedelta(hours=hours_ago)).isoformat(timespec="seconds")
    db.ex("UPDATE state SET consents=%s WHERE merchant_id=%s", (db.jdump(c), M))
    return c


@app.post("/api/aa/refresh")
def aa_refresh():
    """Re-fetch the bank statement via Account Aggregator (mock: marks data fresh)."""
    c = _set_sync(0)
    events.trace("get_aa_bank_statement: refreshed", {"last_sync": c["last_sync"]}, via="aa")
    events.emit("forecast_updated", {"reason": "bank data refreshed"}, M)
    return {"ok": True, "coverage": forecast.coverage(M)}


@app.post("/api/demo/stale-bank")
def demo_stale(hours: int = 50):
    """Failure-mode demo: pretend the last Account Aggregator sync was `hours` ago."""
    _set_sync(hours)
    events.trace("data check: bank statement is stale", {"hours": hours}, via="policy")
    events.emit("forecast_updated", {"reason": f"bank data {hours}h old"}, M)
    return {"ok": True, "coverage": forecast.coverage(M)}


@app.post("/api/demo/reset")
def reset(mode: str = "story"):
    """mode=story (default): the ready demo story (bill + khata page 1 + Arif's unpaid link, Munimji not yet on).
    mode=blank: a brand-new merchant with nothing recorded (tests, or a from-scratch demo)."""
    from data_gen.seed import reset_demo
    from .live import seed_morning
    reset_demo()
    forecast._cache.clear()
    seed_morning()          # sales already received this morning (8:00-10:30), a realistic live ledger
    story = None
    if mode != "blank":
        from . import story as story_mod
        story = story_mod.load()
        forecast._cache.clear()
    events.emit("demo_reset", {"mode": mode})
    return {"ok": True, "mode": mode, "story": story}


# ---------------- realtime ----------------
@app.websocket("/ws")
async def ws(websocket: WebSocket):
    await events.connect(websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        events.disconnect(websocket)


app.mount("/mcp", TokenAuth(mcp.streamable_http_app()))
