"""Munimji tools: the single source of truth for data + actions.

Exposed to agents via the MCP server (app/mcp_server.py) and called directly by
the app's routes. In production each function maps 1:1 to a Paytm / partner API
(settlements, Account Aggregator FIU, lender APIs, Soundbox push).
Money-moving tools require an approval_token issued by the merchant's app (R1).
"""
from __future__ import annotations

import math
import secrets
import time
from datetime import date, datetime, timedelta

from . import config, db, events
from .services import diagnosis, forecast, policy, rag
from .util import inr

M = config.DEMO_MERCHANT


def _t(name, t0, via="app", **detail):
    events.trace(name, detail, via=via, ms=int((time.time() - t0) * 1000))


# ---------------- read tools ----------------
def is_active(merchant_id: str = M) -> bool:
    """Munimji is on only after the merchant activates it in the app (onboarding + consent)."""
    return bool((db.q1("SELECT activated FROM state WHERE merchant_id=%s", (merchant_id,)) or {}).get("activated"))


INACTIVE = {
    "hi": "मुनीमजी अभी चालू नहीं है। पेटीएम फॉर बिज़नेस ऐप में 'मुनीमजी चालू करें' दबाइए।",
    "mr": "मुनीमजी अजून सुरू नाही. पेटीएम फॉर बिझनेस ॲपमध्ये 'मुनीमजी सुरू करा' दाबा.",
    "en": "Munimji is not switched on yet. Tap 'Activate Munimji' in the Paytm for Business app.",
}


def get_merchant_profile(merchant_id: str = M, via="app") -> dict:
    t = time.time()
    m = db.q1("SELECT merchant_id, shop_name, owner, area, city, category, lang, vintage_months FROM merchants "
              "WHERE merchant_id=%s", (merchant_id,))
    st = db.q1("SELECT activated, lang, consents FROM state WHERE merchant_id=%s", (merchant_id,)) or {}
    _t("get_merchant_profile", t, via)
    return {**(m or {}), **st}


def get_money_map(merchant_id: str = M, via="app") -> dict:
    t = time.time()
    cov = forecast.coverage(merchant_id)
    st = db.q1("SELECT bank_balance, cash_in_hand, consents, cash_logged_days FROM state WHERE merchant_id=%s",
               (merchant_id,)) or {}
    y = db.q1("SELECT * FROM daily_flows WHERE merchant_id=%s ORDER BY date DESC LIMIT 1", (merchant_id,)) or {}
    out = {"coverage": cov, "bank_balance": round(st.get("bank_balance") or 0), "cash_in_hand": round(st.get("cash_in_hand") or 0),
           "yesterday": {"date": str(y.get("date")), "paytm": round(y.get("paytm_amt") or 0),
                         "other_upi": round(y.get("other_upi_amt") or 0) if cov["sources"]["aa_bank"] else None,
                         "cash": round(y.get("cash_amt") or 0) if cov["sources"]["cash_voice"] else None,
                         "card": round(y.get("card_amt") or 0) if cov["sources"]["aa_bank"] else None,
                         "paytm_txns": y.get("paytm_cnt")}}
    _t("get_money_map", t, via, coverage=cov["score"])
    return out


def get_cash_forecast(merchant_id: str = M, via="app", full: bool = False) -> dict:
    t = time.time()
    f = forecast.cash_forecast(merchant_id)
    _t("get_cash_forecast", t, via, model=f["model"].split(" (")[0], shortfall=bool(f["shortfall"]))
    if full:
        return f
    sf = f["shortfall"]
    return {"today": f["today"], "money_now": f["opening_balance"], "coverage": f["coverage"]["score"], "model": f["model"],
            "shortfall": ({"date": sf["date"], "weekday": sf["weekday"], "gap_likely": sf["gap_p50"],
                           "gap_bad_case": sf["gap_p80"], "probability": sf["probability"], "drivers": sf["drivers"]}
                          if sf else None),
            "next_7_days": [{"date": d["date"], "expected_sales": d["inflow_p50"], "payments_out": d["outflow"],
                             "likely_balance": d["balance_p50"], "chance_of_shortfall": d["p_short"]} for d in f["days"][:7]]}


def get_udhaar(merchant_id: str = M, via="app") -> dict:
    t = time.time()
    rows = db.q("SELECT id, customer, customer_local, amount, given_date, status, last_reminder, paid_at FROM udhaar "
                "WHERE merchant_id=%s ORDER BY status, given_date", (merchant_id,))
    open_ = [r for r in rows if r["status"] in ("open", "link_sent")]
    _t("get_udhaar", t, via, open=len(open_))
    return {"open_total": round(sum(r["amount"] for r in open_)), "open_count": len(open_),
            "entries": [{**r, "amount": round(r["amount"]), "given_date": str(r["given_date"]),
                         "last_reminder": str(r["last_reminder"]) if r["last_reminder"] else None,
                         "paid_at": str(r["paid_at"]) if r["paid_at"] else None} for r in rows]}


def get_payables(merchant_id: str = M, via="app") -> dict:
    t = time.time()
    rows = db.q("SELECT id, payee, kind, amount, due_date, flexible, status, source FROM payables WHERE merchant_id=%s "
                "AND status='open' ORDER BY due_date", (merchant_id,))
    _t("get_payables", t, via, count=len(rows))
    return {"payables": [{**r, "amount": round(r["amount"]), "due_date": str(r["due_date"])} for r in rows]}


def get_loan(merchant_id: str = M, via="app") -> dict:
    t = time.time()
    rows = db.q("SELECT loan_id, lender, principal, outstanding, daily_edi, status, kind FROM loans WHERE merchant_id=%s",
                (merchant_id,))
    _t("get_loan", t, via)
    return {"loans": rows}


def get_aa_bank_statement(merchant_id: str = M, days: int = 7, via="app") -> dict:
    """ReBIT-style DEPOSIT statement (summary). Requires AA consent (R7)."""
    t = time.time()
    st = db.q1("SELECT consents FROM state WHERE merchant_id=%s", (merchant_id,)) or {}
    if not (st.get("consents") or {}).get("aa_bank"):
        _t("get_aa_bank_statement", t, via, refused="R7 no consent")
        return {"error": "R7: no active Account Aggregator consent"}
    rows = db.q("SELECT date, paytm_amt, other_upi_amt, card_amt FROM daily_flows WHERE merchant_id=%s ORDER BY date DESC "
                "LIMIT %s", (merchant_id, days))
    txns = []
    for r in rows:
        for mode, amt, narr in (("UPI", r["paytm_amt"], "UPI/CR/PAYTM SETTLEMENT"), ("UPI", r["other_upi_amt"], "UPI/CR/PHONEPE-GPAY QR"),
                                ("CARD", r["card_amt"], "POS/CR/CARD SETTLEMENT")):
            if amt:
                txns.append({"type": "CREDIT", "mode": mode, "amount": round(amt), "valueDate": str(r["date"]), "narration": narr})
    _t("get_aa_bank_statement", t, via, txns=len(txns))
    return {"Account": {"type": "deposit", "maskedAccNumber": "XXXXXX4821", "linkedAccRef": "aa-demo",
                        "Transactions": {"Transaction": txns}}, "schema": "ReBIT FI DEPOSIT (summarised)"}


def search_knowledge(query: str, via="app") -> dict:
    t = time.time()
    r = rag.search(query, k=3)
    _t("search_knowledge", t, via, query=query[:60], top=r["results"][0]["heading"] if r["results"] else None)
    return r


def get_diagnosis(merchant_id: str = M, via="app") -> dict:
    t = time.time()
    d = diagnosis.get(merchant_id) or {}
    _t("get_diagnosis", t, via, diagnosis=d.get("diagnosis"))
    return d


def get_credit_offers(merchant_id: str = M, amount: float = 10000, via="app") -> dict:
    """Offers + KFS + policy check. Never applies (that needs approval)."""
    t = time.time()
    f = forecast.cash_forecast(merchant_id)
    p20 = sorted(d["inflow_p10"] for d in f["days"][:7])[3] if f["days"] else 0
    edi = sum(float(l["daily_edi"]) for l in db.q("SELECT daily_edi FROM loans WHERE merchant_id=%s AND status='active'",
                                                    (merchant_id,)))
    offers = []
    for p in db.q("SELECT data FROM products ORDER BY id"):
        d = p["data"]
        if not (d["min_amount"] <= amount <= d["max_amount"]):
            continue
        interest = amount * d["apr_pct"] / 100 * d["tenor_days"] / 365
        fee = amount * d["processing_fee_pct"] / 100
        total = amount + interest + fee
        daily = total / d["tenor_days"]
        chk = policy.credit_check(f["coverage"]["score"], p20, edi, daily, 0.0)
        stale = f["coverage"].get("bank_stale_hours")
        if stale:
            chk = {**chk, "allowed": False, "reasons": [f"R7: bank data is {stale} hours old; refresh it before any loan"]
                   + [r for r in chk["reasons"] if not r.startswith("All checks")]}
        offers.append({"product_id": d["id"], "lender": d["lender"], "product": d["product"], "amount": round(amount),
                       "kfs": {"apr_pct": d["apr_pct"], "processing_fee": round(fee), "interest": round(interest),
                               "total_repayable": round(total), "daily_repayment": round(daily), "tenor_days": d["tenor_days"],
                               "cooling_off_days": d["cooling_off_days"], "prepayment": d["prepayment"]},
                       "policy": chk})
    _t("get_credit_offers", t, via, amount=amount, offers=len(offers))
    return {"amount": round(amount), "offers": offers}


# ---------------- write tools ----------------
def log_cash(merchant_id: str = M, cash_in: float = 0, cash_out: float = 0, note: str = "", via="app") -> dict:
    t = time.time()
    d = config.DEMO_TODAY
    if cash_in:
        db.ex("INSERT INTO cash_ledger(merchant_id,date,direction,amount,note) VALUES(%s,%s,'in',%s,%s)", (merchant_id, d, cash_in, note))
    if cash_out:
        db.ex("INSERT INTO cash_ledger(merchant_id,date,direction,amount,note) VALUES(%s,%s,'out',%s,%s)", (merchant_id, d, cash_out, note))
    db.ex("UPDATE state SET cash_logged_days=GREATEST(cash_logged_days,1), cash_in_hand=cash_in_hand+%s-%s WHERE merchant_id=%s",
          (cash_in, cash_out, merchant_id))
    _t("log_cash", t, via, cash_in=cash_in, cash_out=cash_out)
    events.emit("forecast_updated", {"reason": "cash logged"}, merchant_id)
    return {"ok": True, "cash_in": cash_in, "cash_out": cash_out, "coverage": forecast.coverage(merchant_id)["score"]}


def _require(action_id: int | None, token: str | None, name: str, via: str):
    if not action_id or not policy.verify_token(action_id, token):
        events.trace(name, {"refused": "R1 approval token missing/invalid"}, via=via)
        raise PermissionError("R1: this action needs the merchant's approval in the app")


def send_udhaar_links(merchant_id: str = M, action_id: int | None = None, approval_token: str | None = None,
                      via="app", only_ids: list[int] | None = None) -> dict:
    """Paytm payment links to customers who owe udhaar, delivered on WhatsApp. `only_ids`: just these customers."""
    t = time.time()
    _require(action_id, approval_token, "send_udhaar_links", via)
    now = _demo_now()
    sent, skipped = [], []
    shop = db.q1("SELECT shop_name FROM merchants WHERE merchant_id=%s", (merchant_id,))["shop_name"]
    rows = db.q("SELECT * FROM udhaar WHERE merchant_id=%s AND status='open' ORDER BY given_date, id", (merchant_id,))
    if only_ids is not None:
        rows = [u for u in rows if u["id"] in set(only_ids)]
    for u in rows:
        ok, why = policy.can_remind(u, now)
        if not ok:
            skipped.append({"customer": u["customer"], "reason": why}); continue
        lid = secrets.token_urlsafe(5).replace("-", "x").replace("_", "y")
        db.ex("INSERT INTO payment_links(id,merchant_id,udhaar_id,customer,amount) VALUES(%s,%s,%s,%s,%s)",
              (lid, merchant_id, u["id"], u["customer"], u["amount"]))
        db.ex("UPDATE udhaar SET status='link_sent', last_reminder=%s WHERE id=%s", (now, u["id"]))
        url = f"{config.web_base_url()}/pay/{lid}"
        msg = (f"Namaste {u['customer'].split()[0]} ji, {shop} mein aapka {inr(u['amount'])} baaki hai. "
               f"Aaram se yahan Paytm par chuka sakte hain: {url} — {shop}")
        sent.append({"customer": u["customer"], "amount": round(u["amount"]), "link_id": lid, "url": url, "message": msg})
        events.trace("create_payment_link", {"customer": u["customer"], "amount": round(u["amount"]), "link": lid}, via=via)
    db.ex("UPDATE actions SET status='done', executed_at=now(), detail=detail || %s WHERE id=%s",
          (db.jdump({"sent": len(sent), "skipped": skipped}), action_id))
    _t("send_udhaar_links", t, via, sent=len(sent), skipped=len(skipped))
    events.emit("links_sent", {"sent": sent, "skipped": skipped}, merchant_id)
    try:
        from . import whatsapp
        whatsapp.deliver_links(sent)
    except Exception as e:   # the link still exists; delivery is best-effort in the sandbox
        events.trace("whatsapp: delivery failed", {"error": str(e)[:120]}, via=via)

    def _prewarm(amounts):  # pre-generate Soundbox "₹X received" clips so payments announce instantly
        from .services import voice
        for a in amounts:
            try:
                voice.tts(f"पेटीएम पर {inr(a)} प्राप्त हुए।", "hi", voice.SOUNDBOX_VOICE)
            except Exception:
                pass
    import threading
    threading.Thread(target=_prewarm, args=([s["amount"] for s in sent],), daemon=True).start()
    return {"sent": sent, "skipped": skipped}


def reschedule_payable(payable_id: int, new_date: str, defer_amount: float, action_id: int | None = None,
                       approval_token: str | None = None, via="app") -> dict:
    t = time.time()
    _require(action_id, approval_token, "reschedule_payable", via)
    p = db.q1("SELECT * FROM payables WHERE id=%s", (payable_id,))
    defer = min(float(defer_amount), float(p["amount"]))
    db.ex("UPDATE payables SET amount=amount-%s WHERE id=%s", (defer, payable_id))
    db.ex("INSERT INTO payables(merchant_id,payee,kind,amount,due_date,flexible,source,meta) VALUES(%s,%s,%s,%s,%s,false,'split',%s)",
          (p["merchant_id"], p["payee"] + " (balance)", p["kind"], defer, new_date, db.jdump({"split_from": payable_id})))
    db.ex("UPDATE actions SET status='done', executed_at=now() WHERE id=%s", (action_id,))
    _t("reschedule_payable", t, via, payee=p["payee"], deferred=defer, to=new_date)
    events.emit("forecast_updated", {"reason": f"{p['payee']}: {inr(defer)} moved to {new_date}"}, p["merchant_id"])
    return {"ok": True, "payee": p["payee"], "paid_on_due": round(p["amount"] - defer), "deferred": round(defer), "new_date": new_date,
            "supplier_message": f"{p['payee']} ji, {inr(p['amount'] - defer)} {p['due_date']:%d %b} ko aur {inr(defer)} "
                                f"{date.fromisoformat(new_date):%d %b} ko bhejenge. — Rahul General Stores"}


def apply_credit(merchant_id: str, product_id: str, amount: float, action_id: int | None = None,
                 approval_token: str | None = None, via="app") -> dict:
    t = time.time()
    _require(action_id, approval_token, "apply_credit", via)
    offer = next((o for o in get_credit_offers(merchant_id, amount, via)["offers"] if o["product_id"] == product_id), None)
    if not offer or not offer["policy"]["allowed"]:
        raise PermissionError("R3: offer not allowed: " + "; ".join(offer["policy"]["reasons"] if offer else ["no offer"]))
    db.ex("INSERT INTO loans VALUES(%s,%s,%s,%s,%s,%s,%s,'active','new')",
          (f"L_NEW_{secrets.token_hex(3)}", merchant_id, offer["lender"], amount, offer["kfs"]["total_repayable"],
           offer["kfs"]["daily_repayment"], config.DEMO_TODAY + timedelta(days=1)))
    db.ex("UPDATE state SET bank_balance=bank_balance+%s WHERE merchant_id=%s", (amount, merchant_id))
    db.ex("UPDATE actions SET status='done', executed_at=now() WHERE id=%s", (action_id,))
    _t("apply_credit", t, via, lender=offer["lender"], amount=amount)
    events.emit("forecast_updated", {"reason": f"credit {inr(amount)} disbursed (cooling-off 1 day)"}, merchant_id)
    return {"ok": True, "offer": offer, "note": "Lender approved. Cooling-off: you can return it within 1 day, no penalty."}


def create_lender_case(merchant_id: str, title: str, via="app") -> dict:
    t = time.time()
    ev = diagnosis.evidence_pack(merchant_id)
    r = db.q1("INSERT INTO cases(merchant_id,title,evidence) VALUES(%s,%s,%s) RETURNING id", (merchant_id, title, db.jdump(ev)))
    _t("create_lender_case", t, via, case=r["id"])
    events.emit("case_created", {"id": r["id"], "merchant_id": merchant_id, "title": title}, merchant_id)
    return {"case_id": r["id"]}


def soundbox_announce(merchant_id: str, text: str, kind: str = "info", via="app") -> dict:
    """Speaks on the shop's Soundbox only inside the merchant's Munimji time; otherwise a neutral line + the text to the phone."""
    from .services import privacy
    d = privacy.decide(merchant_id, "proactive")
    if d != "speak":
        events.emit("munimji_note", {"text": text, "why": "Kept off the Soundbox (customers may be around)"}, merchant_id)
    if d == "speak":
        events.emit("soundbox", {"text": text, "kind": kind}, merchant_id)
    elif d == "discreet":
        events.emit("soundbox", {"text": privacy.DISCREET["hi"], "kind": "discreet"}, merchant_id)
    events.trace("soundbox_announce", {"text": text[:60], "privacy": d}, via=via)
    return {"ok": True, "privacy": d}


def create_payment_link(merchant_id: str, customer: str, amount: float, purpose: str = "udhaar", udhaar_id: int | None = None,
                        message: str | None = None, meta: dict | None = None, via="call") -> dict:
    """One Paytm link for a specific amount: a part-payment agreed on a call, or a bulk-order advance. Delivered on WhatsApp."""
    lid = secrets.token_urlsafe(5).replace("-", "x").replace("_", "y")
    db.ex("INSERT INTO payment_links(id,merchant_id,udhaar_id,customer,amount,purpose,meta) VALUES(%s,%s,%s,%s,%s,%s,%s)",
          (lid, merchant_id, udhaar_id, customer, amount, purpose, db.jdump(meta or {})))
    url = f"{config.web_base_url()}/pay/{lid}"
    shop = db.q1("SELECT shop_name FROM merchants WHERE merchant_id=%s", (merchant_id,))["shop_name"]
    msg = message.replace("{url}", url) if message else (
        f"Namaste {customer.split()[0]} ji, jaisa baat hui: {inr(amount)} yahan Paytm par bhej dijiye: {url} — {shop}")
    if udhaar_id:
        db.ex("UPDATE udhaar SET status='link_sent', last_reminder=%s WHERE id=%s", (_demo_now(), udhaar_id))
    events.trace("create_payment_link", {"customer": customer, "amount": round(amount), "purpose": purpose, "link": lid}, via=via)
    s = {"customer": customer, "amount": round(amount), "link_id": lid, "url": url, "message": msg, "purpose": purpose}
    try:
        from . import whatsapp
        whatsapp.deliver_links([s])
    except Exception:
        pass
    return s


def pay_link(link_id: str) -> dict:
    """Customer paid a link (mock UPI). Updates balance, udhaar, Soundbox, forecast."""
    l = db.q1("SELECT * FROM payment_links WHERE id=%s", (link_id,))
    if not l:
        raise KeyError("link not found")
    if l["status"] == "paid":
        return {"ok": True, "already_paid": True, **_link_view(l)}
    if l["status"] == "cancelled":
        raise KeyError("link replaced by a newer one")
    mid = l["merchant_id"]
    sf0 = forecast.cash_forecast(mid)["shortfall"]
    gap_before = sf0["gap_p50"] if sf0 else 0
    t0 = time.time()
    events.trace("verify_payment: UPI credit confirmed", {"customer": l["customer"], "amount": round(l["amount"]), "link": link_id}, via="paytm")
    db.ex("UPDATE payment_links SET status='paid', paid_at=now() WHERE id=%s", (link_id,))
    purpose = l.get("purpose") or "udhaar"
    if l["udhaar_id"]:
        u = db.q1("SELECT amount FROM udhaar WHERE id=%s", (l["udhaar_id"],))
        if u and l["amount"] < u["amount"] - 0.5:     # part-payment agreed on a call: the rest stays open
            db.ex("UPDATE udhaar SET amount=amount-%s, status='open', meta = coalesce(meta,'{}'::jsonb) || %s WHERE id=%s",
                  (l["amount"], db.jdump({"part_paid": round(l["amount"])}), l["udhaar_id"]))
        else:
            db.ex("UPDATE udhaar SET status='paid', paid_at=now() WHERE id=%s", (l["udhaar_id"],))
    if purpose == "advance":       # bulk-order advance: less to come on delivery day
        known = db.kv_get(f"expected_inflows:{mid}", []) or []
        for k in known:
            if k["label"].startswith("Wedding order"):
                k["amount"] = max(0, k["amount"] - l["amount"]); k["label"] = "Wedding order: Sharma Caterers (balance on delivery)"
        db.kv_set(f"expected_inflows:{mid}", known)
        forecast._cache.clear()
    db.ex("UPDATE state SET bank_balance=bank_balance+%s WHERE merchant_id=%s", (l["amount"], mid))
    # also in today's live ledger (balance already updated above)
    db.ex("INSERT INTO live_txns(merchant_id,direction,amount,channel,kind,payer,app,note,ref) "
          "VALUES(%s,'in',%s,'paytm','udhaar_repay',%s,'Paytm link',%s,%s)", (mid, l["amount"], l["customer"], "Udhaar payment link", link_id))
    events.trace("update_ledger: udhaar marked paid, balance +" + inr(l["amount"]), {"customer": l["customer"]}, via="app",
                 ms=int((time.time() - t0) * 1000))
    t1 = time.time()
    f = forecast.cash_forecast(mid)
    day_before = sf0["date"] if sf0 else None
    after_day = next((d for d in f["days"] if d["date"] == day_before), None) if day_before else None
    gap_after = max(0, -after_day["balance_p50"]) if after_day else 0
    events.trace("forecast_shortfall: recomputed", {"day": day_before, "gap_before": gap_before, "gap_after": gap_after},
                 via="forecast", ms=int((time.time() - t1) * 1000))
    payload = {"amount": round(l["amount"]), "customer": l["customer"], "link_id": link_id, "gap_before": gap_before,
               "gap_after": gap_after, "day": day_before, "weekday": sf0["weekday"] if sf0 else None,
               "remaining_gap": gap_after, "shortfall": f["shortfall"]}
    events.emit("payment_received", payload, mid)
    try:
        from . import whatsapp
        whatsapp.on_paid({**l, "purpose": purpose})
    except Exception:
        pass
    return {"ok": True, **_link_view(l), **{k: payload[k] for k in ("gap_before", "gap_after", "day", "weekday", "remaining_gap")}}


def _link_view(l):
    shop = db.q1("SELECT shop_name, area FROM merchants WHERE merchant_id=%s", (l["merchant_id"],))
    partial = False
    if l.get("udhaar_id"):
        u = db.q1("SELECT amount FROM udhaar WHERE id=%s", (l["udhaar_id"],))
        partial = bool(u and l["amount"] < u["amount"] - 0.5 and l.get("status") != "paid")
    return {"id": l["id"], "customer": l["customer"], "amount": round(l["amount"]), "shop": shop["shop_name"], "area": shop["area"],
            "purpose": l.get("purpose") or "udhaar", "partial": partial}


def _demo_now() -> datetime:
    """Shop time (demo clock starts 10:30 on reset), so reminder rules match what the app shows. DEMO_TIME=HH:MM overrides."""
    hhmm = __import__("os").getenv("DEMO_TIME", "").strip()
    try:
        from .live import shop_clock
        now = shop_clock().replace(tzinfo=None)
    except Exception:
        now = datetime.now()
    if hhmm:
        h, m = map(int, hhmm.split(":"))
        now = now.replace(hour=h, minute=m)
    return now
