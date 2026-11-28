"""Console API for Paytm's merchant-risk / lending-ops team.

Jobs it serves (one view each):
  overview  - how is the book doing, how much loan exposure is at risk, and is it getting better or worse
  worklist  - which merchants need a human today, in priority order, and what action
  merchant  - a 360 view of one merchant: sales by channel, loan, diagnosis with reasons, what Munimji did
"""
from __future__ import annotations

from datetime import timedelta

from fastapi import APIRouter, HTTPException

from . import config, db
from .services import diagnosis

router = APIRouter(prefix="/api/console")

# action -> (queue label, owner team, priority for a merchant with / without a live loan)
QUEUES = {
    "lender_case": ("Lender review", "Lending partner", "P1", "P2"),
    "merchant_plan": ("Cash-flow plan", "Merchant success", "P1", "P2"),
    "device_ticket": ("Device service", "Field service", "P2", "P2"),
    "nudge": ("QR re-engagement", "Sales", "P3", "P3"),
    "growth_offer": ("Credit offer", "Lending", "P3", "P3"),
}
AT_RISK = ("genuine_decline", "temporary_disruption")


def _lender(name):
    return name.split(" (")[0] if name else name   # partner names carry a "(demo)" tag in product data


def _today():
    return config.DEMO_TODAY


@router.get("/overview")
def overview():
    t = _today()
    d30, d60 = t - timedelta(days=30), t - timedelta(days=60)
    g = db.q1("SELECT sum(CASE WHEN date > %s THEN total_amt END) AS cur, "
              "sum(CASE WHEN date > %s AND date <= %s THEN total_amt END) AS prev, "
              "sum(CASE WHEN date > %s THEN paytm_amt END) AS paytm_cur, "
              "count(DISTINCT CASE WHEN date > %s AND edi_failed=1 AND merchant_id IN (SELECT merchant_id FROM loans) "
              "THEN merchant_id END) AS missed_merchants "
              "FROM daily_flows WHERE date > %s", (d30, d60, d30, d30, d30, d60))
    book = db.q1("SELECT count(*) AS n, coalesce(sum(outstanding),0) AS outstanding FROM loans")
    risk = db.q1("SELECT count(*) AS n, coalesce(sum(l.outstanding),0) AS outstanding FROM loans l "
                 "JOIN diagnoses d USING(merchant_id) WHERE d.diagnosis = ANY(%s) OR l.status='overdue'", (list(AT_RISK),))
    counts = db.q("SELECT d.diagnosis, count(*) AS n, coalesce(sum(l.outstanding),0) AS exposure "
                  "FROM diagnoses d LEFT JOIN loans l USING(merchant_id) GROUP BY d.diagnosis ORDER BY n DESC")
    for c in counts:
        c["action_title"], c["action"] = diagnosis.ACTIONS[c["diagnosis"]]
    total = db.q1("SELECT count(*) AS n FROM merchants")["n"]
    series = db.q("SELECT date, sum(total_amt) AS total, sum(paytm_amt) AS paytm, sum(other_upi_amt + card_amt) AS other_digital, "
                  "sum(cash_amt) AS cash, sum(CASE WHEN merchant_id IN (SELECT merchant_id FROM loans) THEN edi_failed ELSE 0 END) AS missed_edi, "
                  "sum(1 - device_online) AS devices_offline "
                  "FROM daily_flows WHERE date > %s GROUP BY date ORDER BY date", (t - timedelta(days=120),))
    acted = db.q1("SELECT count(*) AS n FROM diagnoses WHERE action <> 'none'")["n"]
    return {
        "as_of": str(t - timedelta(days=1)), "merchants": total,
        "gmv_30d": round(g["cur"] or 0), "gmv_30d_prev": round(g["prev"] or 0),
        "paytm_share_30d": round((g["paytm_cur"] or 0) / max(g["cur"] or 1, 1), 3),
        "missed_repayment_merchants_30d": g["missed_merchants"],
        "loan_book": {"loans": book["n"], "outstanding": round(book["outstanding"])},
        "at_risk": {"loans": risk["n"], "outstanding": round(risk["outstanding"])},
        "need_action": acted, "auto_cleared": total - acted,
        "diagnoses": counts,
        "series": [{**s, "date": str(s["date"])} for s in series],
    }


@router.get("/worklist")
def worklist():
    t = _today()
    rows = db.q("SELECT d.merchant_id, m.shop_name, m.owner, m.area, m.category, m.is_demo, d.diagnosis, d.confidence, d.action, "
                "d.reasons, d.features, l.outstanding, l.daily_edi, l.lender, l.status AS loan_status "
                "FROM diagnoses d JOIN merchants m USING(merchant_id) LEFT JOIN loans l USING(merchant_id) "
                "WHERE d.action <> 'none'")
    ids = [r["merchant_id"] for r in rows]
    sp = db.q("SELECT merchant_id, date, total_amt, edi_failed FROM daily_flows WHERE merchant_id = ANY(%s) AND date > %s "
              "ORDER BY date", (ids, t - timedelta(days=29)))
    spark: dict[str, list] = {}
    missed: dict[str, int] = {}
    for s in sp:
        spark.setdefault(s["merchant_id"], []).append(round(s["total_amt"]))
        missed[s["merchant_id"]] = missed.get(s["merchant_id"], 0) + int(s["edi_failed"] or 0)
    out = []
    for r in rows:
        q = QUEUES[r["action"]]
        has_loan = r["outstanding"] is not None
        f = r["features"] or {}
        out.append({
            "merchant_id": r["merchant_id"], "shop_name": r["shop_name"], "owner": r["owner"], "area": r["area"],
            "category": r["category"], "diagnosis": r["diagnosis"], "confidence": r["confidence"],
            "action": r["action"], "action_title": diagnosis.ACTIONS[r["diagnosis"]][0],
            "queue": q[0], "team": q[1], "priority": q[2] if has_loan else q[3],
            "top_reason": (r["reasons"] or [{}])[0].get("label"),
            "sales_change_28d": f.get("chg_total_28"), "missed_edi_28d": missed.get(r["merchant_id"], 0) if has_loan else 0,
            "outstanding": round(r["outstanding"]) if has_loan else None, "daily_edi": r["daily_edi"],
            "lender": _lender(r["lender"]), "loan_status": r["loan_status"], "spark": spark.get(r["merchant_id"], []),
        })
    out.sort(key=lambda x: (x["priority"], -(x["outstanding"] or 0), -x["missed_edi_28d"]))
    return {"as_of": str(t - timedelta(days=1)), "rows": out}


@router.get("/merchant/{mid}")
def merchant(mid: str):
    d = diagnosis.get(mid)
    if not d:
        raise HTTPException(404)
    t = _today()
    prof = db.q1("SELECT merchant_id, shop_name, owner, area, city, category, vintage_months, is_demo FROM merchants WHERE merchant_id=%s", (mid,))
    loan = db.q1("SELECT lender, principal, outstanding, daily_edi, start_date, status FROM loans WHERE merchant_id=%s", (mid,))
    if loan:
        loan["start_date"] = str(loan["start_date"])
        loan["lender"] = _lender(loan["lender"])
    s = db.q("SELECT date, total_amt, paytm_amt, other_upi_amt+card_amt AS other_digital, cash_amt, device_online, edi_failed "
             "FROM daily_flows WHERE merchant_id=%s AND date > %s ORDER BY date", (mid, t - timedelta(days=91)))
    acts = db.q("SELECT kind, title, amount, status, created_at, executed_at FROM actions WHERE merchant_id=%s ORDER BY id DESC LIMIT 20", (mid,))
    links = db.q("SELECT customer, amount, status, created_at, paid_at FROM payment_links WHERE merchant_id=%s ORDER BY created_at DESC", (mid,))
    q = QUEUES.get(d["action"])
    return {
        "profile": prof, "loan": loan, "diagnosis": d,
        "queue": {"name": q[0], "team": q[1], "priority": q[2] if loan else q[3]} if q else None,
        "series": [{**x, "date": str(x["date"])} for x in s],
        "missed_edi_30d": sum(int(x["edi_failed"] or 0) for x in s[-30:]) if loan else 0,
        "actions": [{**a, "created_at": str(a["created_at"]), "executed_at": str(a["executed_at"]) if a["executed_at"] else None} for a in acts],
        "payment_links": [{**l, "created_at": str(l["created_at"]), "paid_at": str(l["paid_at"]) if l["paid_at"] else None} for l in links],
    }
