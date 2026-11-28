"""Live shop day: every payment, sale, expense and udhaar from the moment the demo starts.

Why: so the demo is not a fixed script. A customer scanning the shop QR, cash at the counter, a surprise repair bill,
a rain alert or a big wedding order all go through the same path a real day would:
    record() -> live ledger + balance -> forecast recomputed -> phone, Soundbox (Paytm QR payments only) and console update.

Rules kept:
- Paytm's Soundbox announces only payments on the Paytm QR (any UPI app can pay it); PhonePe-QR or cash sales are silent.
- Munimji only sees other UPI / card after bank consent and cash after the merchant tells it (coverage rules).
- Names and money changes go to the phone privately (privacy.decide), never spoken in front of customers.
- Sandbox only: no real UPI intent is ever created, no money moves.
"""
from __future__ import annotations

import asyncio
import random
from datetime import date, datetime, timedelta

from fastapi import APIRouter, HTTPException
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel

from . import config, db, events, tools
from .services import forecast, policy, privacy, voice
from .util import inr

router = APIRouter(prefix="/api")
M = config.DEMO_MERCHANT


APPS = ["Google Pay", "PhonePe", "Paytm", "BHIM", "Google Pay", "PhonePe"]
PAYERS = ["Customer", "Customer", "Customer"]
MORNING_SHARE = 0.14          # assumption: share of a day's sales done by the 10:30 demo clock (shop opens 8 am)
SOUNDBOX_HI = "पेटीएम पर {a} प्राप्त हुए।"


def shop_clock() -> datetime:
    """Demo shop time: the day starts at 10:30 on reset and runs in real time from there (so live payments read 10:31, 10:32…)."""
    started = db.kv_get(f"live_clock:{M}")
    base = datetime.combine(config.DEMO_TODAY, datetime.min.time()).replace(hour=10, minute=30).astimezone()
    if not started:
        return base
    return base + (datetime.now().astimezone() - datetime.fromisoformat(started))


def _today_rows(mid=M):
    return db.q("SELECT * FROM live_txns WHERE merchant_id=%s ORDER BY ts DESC, id DESC", (mid,))


def _visible(cov) -> set[str]:
    s = cov["sources"]
    return {"paytm"} | ({"other_upi", "card"} if s["aa_bank"] else set()) | ({"cash"} if s["cash_voice"] else set())


def today(mid: str = M) -> dict:
    """Today's collection so far, only what Munimji is allowed to see (Paytm QR always)."""
    cov = forecast.coverage(mid)
    vis = _visible(cov)
    rows = _today_rows(mid)
    sales = [r for r in rows if r["direction"] == "in" and r["kind"] == "sale"]
    seen = [r for r in rows if r["channel"] in vis]
    by = {"paytm": sum(r["amount"] for r in sales if r["channel"] == "paytm"),
          "other": sum(r["amount"] for r in sales if r["channel"] in ("other_upi", "card")) if "other_upi" in vis else None,
          "cash": sum(r["amount"] for r in sales if r["channel"] == "cash") if "cash" in vis else None}
    tot = sum(v for v in by.values() if v)
    q, _ = forecast.inflow_quantiles(mid)
    exp = float(q["q50"].iloc[0]) * (1 if "other_upi" in vis else cov["shares"]["paytm"])
    return {
        "date": config.DEMO_TODAY.isoformat(), "sales": round(tot), "count": sum(1 for r in sales if r["channel"] in vis),
        "by_channel": {k: (round(v) if v is not None else None) for k, v in by.items()},
        "expected_today": round(exp),
        "collected_udhaar": round(sum(r["amount"] for r in rows if r["kind"] == "udhaar_repay")),
        "spent": round(sum(r["amount"] for r in rows if r["direction"] == "out" and r["channel"] in vis)),
        "txns": [{"id": r["id"], "time": r["ts"].astimezone().strftime("%H:%M") if r["ts"] else "", "direction": r["direction"],
                  "amount": round(r["amount"]), "channel": r["channel"], "kind": r["kind"], "payer": r["payer"], "app": r["app"],
                  "note": r["note"], "ref": r["ref"]} for r in seen[:25]],
        "visible_channels": sorted(vis),
    }


def _gap(mid=M):
    f = forecast.cash_forecast(mid)
    sf = f["shortfall"]
    return (sf["gap_p50"] if sf else 0), (sf["weekday"] if sf else None), (sf["date"] if sf else None), f


def _day_hi(iso):
    from .services.intent import _d
    return _d(iso, "hi")


def record(amount: float, channel: str, kind: str, direction: str = "in", payer: str = "Customer", app: str | None = None,
           note: str = "", announce: bool = True, ts: datetime | None = None, quiet: bool = False) -> dict:
    """The one path for live money. Updates ledger + balance, recomputes the forecast, tells everyone who should know."""
    amount = round(float(amount))
    if amount <= 0:
        raise HTTPException(400, "amount must be positive")
    active = tools.is_active(M)
    g0, wk0, d0, _ = _gap() if (active and not quiet) else (0, None, None, None)
    ref = "SBX" + str(random.randint(10**9, 10**10 - 1))
    if ts is None:
        ts = shop_clock()
    db.ex("INSERT INTO live_txns(merchant_id,ts,direction,amount,channel,kind,payer,app,note,ref) "
          "VALUES(%s,COALESCE(%s,now()),%s,%s,%s,%s,%s,%s,%s,%s)", (M, ts, direction, amount, channel, kind, payer, app, note, ref))
    col = "cash_in_hand" if channel == "cash" else "bank_balance"
    sign = 1 if direction == "in" else -1
    db.ex(f"UPDATE state SET {col}={col}+%s WHERE merchant_id=%s", (sign * amount, M))
    if quiet:
        return {"ok": True, "ref": ref}

    if announce and direction == "in" and channel == "paytm":
        # the normal Paytm Soundbox line: amount only, never names
        ann = SOUNDBOX_HI.format(a=inr(amount))
        try:
            url = voice.tts(ann, "hi", voice.SOUNDBOX_VOICE)
        except Exception:
            url = None
        events.emit("soundbox", {"kind": "payment", "amount": amount, "customer": "Walk-in customer", "text": ann,
                                 "audio": [url] if url else []}, M)

    out = {"ok": True, "ref": ref, "amount": amount, "channel": channel, "kind": kind}
    if active:
        g1, wk1, d1, f1 = _gap()
        out.update({"gap_before": g0, "gap_after": g1, "weekday": wk1 or wk0, "date": d1 or d0})
        msg = None
        what = {"sale": "बिक्री", "expense": "खर्च", "udhaar_repay": "उधार वापसी"}.get(kind, "लेन-देन")
        if g0 == 0 and g1 > 0:
            msg = f"⚠️ {inr(amount)} {what} ({note or channel}): अब {_day_hi(d1)} को लगभग {inr(g1)} कम पड़ सकते हैं। उपाय तैयार है।"
            events.emit("alert", {"text": msg, "gap": g1, "date": d1}, M)
        elif g0 > 0 and g1 == 0:
            msg = f"✅ {inr(amount)} {what}: {_day_hi(d0)} अब सुरक्षित है।"
        elif abs(g1 - g0) >= 1000:
            msg = (f"{inr(amount)} {what}: {_day_hi(d1 or d0)} की कमी {inr(g0)} से {'बढ़कर' if g1 > g0 else 'घटकर'} {inr(g1)}।")
        if msg:
            events.emit("munimji_note", {"text": msg, "why": "Live update from today's money"}, M)
    events.emit("txn", {**out, "payer": payer, "app": app, "note": note, "direction": direction}, M)
    events.emit("forecast_updated", {"reason": f"{kind} {inr(amount)}"}, M)
    return out


def seed_morning():
    """Called on demo reset: the shop opened at 8 am, so by 10:30 some sales have already come in (realistic ledger)."""
    db.ex("DELETE FROM live_txns WHERE merchant_id=%s", (M,))
    for k in ("day_elapsed", "sales_shock", "expected_inflows"):
        db.ex("DELETE FROM kv WHERE k=%s", (f"{k}:{M}",))
    q, _ = forecast.inflow_quantiles(M)
    expected = float(q["q50"].iloc[0])
    target = expected * MORNING_SHARE
    cov = forecast.coverage(M)
    shares = cov["shares"]
    rng = random.Random(42)
    start = datetime.combine(config.DEMO_TODAY, datetime.min.time()).replace(hour=8, minute=4).astimezone()
    plan = [("paytm", shares["paytm"], (40, 520)), ("other_upi", shares["other_upi_card"] * 0.9, (60, 600)),
            ("card", shares["other_upi_card"] * 0.1, (400, 900)), ("cash", shares["cash"], (20, 300))]
    txns = []
    for ch, sh, (lo, hi) in plan:
        goal, got = target * sh, 0.0
        while got < goal - lo:
            a = min(rng.randint(lo, hi) // 10 * 10, round(goal - got) // 10 * 10 or lo)
            txns.append((ch, max(a, 10))); got += max(a, 10)
    rng.shuffle(txns)
    total = 0.0
    for i, (ch, a) in enumerate(txns):
        ts = start + timedelta(minutes=int(i * 140 / max(1, len(txns))))
        app = rng.choice(APPS) if ch in ("paytm", "other_upi") else ("Card" if ch == "card" else None)
        record(a, ch, "sale", payer="Customer", app=app, ts=ts, quiet=True)
        total += a
    db.kv_set(f"day_elapsed:{M}", round(total / expected, 4) if expected else 0)
    db.kv_set(f"live_clock:{M}", datetime.now().astimezone().isoformat())


# ---------------- API ----------------
class QrPay(BaseModel):
    amount: float
    app: str = "Google Pay"
    note: str = ""


@router.get("/live/today")
def live_today():
    return today()


@router.get("/live/shop")
def shop():
    p = tools.get_merchant_profile(M)
    return {"shop": p.get("shop_name"), "area": p.get("area"), "qr_url": f"{config.web_base_url()}/q",
            "vpa": "rahulgeneralstores@paytm (sandbox)"}


@router.post("/live/qr-pay")
async def qr_pay(b: QrPay):
    """A customer scanned the shop's Paytm QR with any UPI app (sandbox)."""
    if not (1 <= b.amount <= 100000):
        raise HTTPException(400, "amount must be between ₹1 and ₹1,00,000")
    r = await run_in_threadpool(record, b.amount, "paytm", "sale", "in", "Customer", b.app[:20], b.note[:60])
    return r


class Udhaar(BaseModel):
    customer: str
    amount: float


@router.post("/udhaar/remind")
def remind():
    """'Send payment links to everyone who owes me' — works any day, not only when a shortfall is predicted.
    The merchant's tap in the app (after a confirm dialog) is the approval (R1)."""
    if not tools.is_active(M):
        raise HTTPException(409, "Activate Munimji first")
    open_ = db.q("SELECT id, amount FROM udhaar WHERE merchant_id=%s AND status='open'", (M,))
    if not open_:
        return {"sent": [], "skipped": [], "note": "No open udhaar to remind"}
    a = db.q1("INSERT INTO actions(merchant_id,kind,title,amount,status,detail) VALUES(%s,'collect_udhaar',%s,%s,'proposed',%s) RETURNING id",
              (M, f"Remind {len(open_)} customers", sum(x["amount"] for x in open_), db.jdump({"source": "udhaar_screen"})))
    tok = policy.issue_token(a["id"])
    return tools.send_udhaar_links(M, action_id=a["id"], approval_token=tok, via="app")


# ---------------- presenter scenarios ----------------
SCENARIOS = {
    "rush": "Morning rush: 8 customers pay on the Paytm QR (any UPI app)",
    "other_qr": "A customer pays ₹1,250 on Rahul's PhonePe QR (no Paytm Soundbox line)",
    "cash_sale": "Cash sale ₹800 at the counter",
    "expense": "Surprise bill: fridge compressor repair ₹6,500 paid from the bank",
    "udhaar_given": "Sunil Jadhav takes ₹1,150 of groceries on udhaar",
    "bill": "Supplier bill arrives: Shree Ganesh Distributors ₹28,214 due Thu",
    "bulk_order": "Wedding order: caterer orders ₹72,000 (pays on delivery Mon 7 Dec); Rahul must buy ₹52,000 stock by Fri 4 Dec",
    "rain": "IMD heavy-rain alert for Mumbai tomorrow and Monday: fewer customers",
    "pay_udhaar": "The next customer pays their udhaar link",
}
_rush_running = False


async def _rush(n=8):
    global _rush_running
    _rush_running = True
    rng = random.Random()
    try:
        for _ in range(n):
            amt = rng.choice([40, 60, 80, 120, 150, 180, 240, 320, 450, 90, 110, 260])
            await run_in_threadpool(record, amt, "paytm", "sale", "in", "Customer", rng.choice(APPS))
            await asyncio.sleep(2.4)
    finally:
        _rush_running = False


@router.get("/scenario")
def scenarios():
    return {"scenarios": [{"id": k, "title": v} for k, v in SCENARIOS.items()], "active": tools.is_active(M)}


@router.post("/scenario/{name}")
async def run_scenario(name: str):
    D = config.DEMO_TODAY
    if name == "rush":
        if _rush_running:
            return {"ok": True, "note": "already running"}
        asyncio.create_task(_rush())
        return {"ok": True, "note": "8 payments over ~20 s"}
    if name == "other_qr":
        return await run_in_threadpool(record, 1250, "other_upi", "sale", "in", "Customer", "PhonePe", "PhonePe QR at the counter")
    if name == "cash_sale":
        return await run_in_threadpool(record, 800, "cash", "sale", "in", "Customer", None, "Cash at the counter")
    if name == "expense":
        return await run_in_threadpool(record, 6500, "other_upi", "expense", "out", "Sai Refrigeration", "UPI", "Fridge compressor repair")
    if name == "udhaar_given":
        db.ex("INSERT INTO udhaar(merchant_id,customer,customer_local,amount,given_date,status) VALUES(%s,%s,%s,%s,%s,'open')",
              (M, "Sunil Jadhav", "सुनील जाधव", 1150, D))
        events.emit("forecast_updated", {"reason": "new udhaar"}, M)
        events.emit("munimji_note", {"text": "सुनील जाधव ने ₹1,150 का सामान उधार लिया। उधार खाते में जुड़ गया।", "why": "New udhaar"}, M)
        return {"ok": True}
    if name == "bill":
        if db.q1("SELECT 1 FROM payables WHERE merchant_id=%s AND payee ILIKE 'Shree Ganesh%%' AND status='open'", (M,)):
            return {"ok": True, "note": "bill already added"}
        from .main import Confirm, SampleScan, confirm, scan_sample   # same path as the app's Scan bill
        r = await scan_sample(SampleScan(kind="bill", name="bill_shree_ganesh_handwritten"))
        return await run_in_threadpool(confirm, Confirm(kind="bill", data=r["data"]))
    if name == "bulk_order":
        if db.q1("SELECT 1 FROM payables WHERE merchant_id=%s AND payee LIKE 'Wedding stock%%'", (M,)):
            return {"ok": True, "note": "order already added"}
        db.ex("INSERT INTO payables(merchant_id,payee,kind,amount,due_date,flexible,source) VALUES(%s,%s,'supplier',52000,%s,false,'order')",
              (M, "Wedding stock: Shree Ganesh Distributors (advance)", D + timedelta(days=6)))
        known = [k for k in (db.kv_get(f"expected_inflows:{M}", []) or []) if not k["label"].startswith("Wedding order")]
        known.append({"date": (D + timedelta(days=9)).isoformat(), "label": "Wedding order: Sharma Caterers (on delivery)", "amount": 72000})
        db.kv_set(f"expected_inflows:{M}", known)
        g, wk, d, _ = _gap()
        events.emit("alert", {"text": f"शादी का बड़ा ऑर्डर: ₹52,000 का माल 4 दिसंबर तक चाहिए, ₹72,000 7 दिसंबर को आएँगे। बीच में {inr(g)} की कमी।", "gap": g}, M)
        events.emit("forecast_updated", {"reason": "bulk order"}, M)
        return {"ok": True, "gap": g, "date": d}
    if name == "rain":
        sh = {(D + timedelta(days=1)).isoformat(): {"factor": 0.68, "label": "IMD heavy-rain alert", "rain_mm": 72},
              (D + timedelta(days=2)).isoformat(): {"factor": 0.78, "label": "IMD heavy-rain alert", "rain_mm": 48}}
        db.kv_set(f"sales_shock:{M}", sh)
        g, wk, d, _ = _gap()
        events.emit("munimji_note", {"text": f"🌧 मौसम विभाग: कल और परसों तेज़ बारिश। ग्राहक कम आएँगे, मुनीमजी ने हिसाब में जोड़ लिया।"
                                             + (f" {_day_hi(d)} की कमी अब {inr(g)}।" if g else ""), "why": "Weather alert"}, M)
        events.emit("forecast_updated", {"reason": "rain alert"}, M)
        return {"ok": True, "gap": g}
    if name == "pay_udhaar":
        l = db.q1("SELECT id FROM payment_links WHERE merchant_id=%s AND status!='paid' ORDER BY created_at, id LIMIT 1", (M,))
        if not l:
            raise HTTPException(409, "No unpaid payment link. Send udhaar links first (Udhaar tab or the plan).")
        from .main import pay_post
        return await pay_post(l["id"])
    raise HTTPException(404, "unknown scenario")
