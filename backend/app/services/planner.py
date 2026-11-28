"""Turn a shortfall into ranked, approvable options. Non-credit first (R4)."""
from __future__ import annotations

import math
from datetime import date, timedelta

from .. import config, db
from ..util import inr

HI_DAY = {"Mon": "सोमवार", "Tue": "मंगलवार", "Wed": "बुधवार", "Thu": "गुरुवार", "Fri": "शुक्रवार", "Sat": "शनिवार", "Sun": "रविवार"}
from . import forecast, policy

UDHAAR_EXPECTED_RATE = 0.6   # assumption: share of open udhaar collected via links before the gap day


def _round_up(x, step=1000):
    return int(math.ceil(max(x, 0) / step) * step)


def build_plan(mid: str = config.DEMO_MERCHANT) -> dict:
    f = forecast.cash_forecast(mid)
    sf = f["shortfall"]
    db.ex("DELETE FROM actions WHERE merchant_id=%s AND status='proposed'", (mid,))
    if not sf:
        return {"shortfall": None, "options": [], "summary": "No shortfall in the next 14 days.", "forecast": f}
    gap = sf["gap_p80"]  # plan for the bad case (P20 balance)
    gap_day = date.fromisoformat(sf["date"])
    options, remaining = [], gap

    # 1) udhaar collection
    ud = db.q("SELECT id, customer, amount FROM udhaar WHERE merchant_id=%s AND status='open'", (mid,))
    total_ud = sum(u["amount"] for u in ud)
    if total_ud:
        exp = round(total_ud * UDHAAR_EXPECTED_RATE)
        options.append({"kind": "collect_udhaar", "title": f"Collect udhaar from {len(ud)} customers",
                        "subtitle": f"Send polite Paytm payment links for {inr(total_ud)}. Expect ~{inr(exp)} by {gap_day:%a}.",
                        "amount": exp, "credit": False, "detail": {"customers": len(ud), "open_total": round(total_ud),
                                                                  "expected_rate": UDHAAR_EXPECTED_RATE}})
        remaining -= exp

    # 2) split a flexible supplier payment due on/before the gap day
    flex = db.q("SELECT * FROM payables WHERE merchant_id=%s AND status='open' AND flexible AND due_date<=%s "
                "ORDER BY amount DESC LIMIT 1", (mid, gap_day))
    if flex and remaining > 0:
        p = flex[0]
        defer = min(_round_up(remaining + 2000), int(p["amount"] * 0.5 // 1000 * 1000))
        new_day = gap_day + timedelta(days=2)   # Saturday after a Thursday gap
        options.append({"kind": "split_supplier", "title": f"Pay {p['payee']} in two parts",
                        "subtitle": f"{inr(p['amount'] - defer)} on {p['due_date']:%a %d %b}, {inr(defer)} on {new_day:%a %d %b} "
                                    f"(after salary-week sales).",
                        "amount": defer, "credit": False,
                        "detail": {"payable_id": p["id"], "defer_amount": defer, "new_date": new_day.isoformat()}})
        remaining -= defer

    # 3) credit only if still needed and allowed
    noncredit = gap - max(remaining, 0)
    credit_note = None
    if remaining > 0:
        amt = max(5000, _round_up(remaining))
        from .. import tools
        offers = tools.get_credit_offers(mid, amt)["offers"]
        # the shortest product that fits the amount AND passes the affordability checks (R3, R4, R6)
        ok = sorted([x for x in offers if x["policy"]["allowed"]], key=lambda x: x["kfs"]["tenor_days"])
        o = ok[0] if ok else (offers[0] if offers else None)
        if o and o["policy"]["allowed"]:
            options.append({"kind": "credit", "title": f"{o['product'].split(':')[0]} {inr(amt)} for {o['kfs']['tenor_days']} days",
                            "subtitle": f"{o['lender']} · APR {o['kfs']['apr_pct']}% · repay {inr(o['kfs']['daily_repayment'])}/day "
                                        f"· total {inr(o['kfs']['total_repayable'])} · 1-day cooling-off",
                            "amount": amt, "credit": True, "detail": {"product_id": o["product_id"], "offer": o}})
        else:
            credit_note = "Loan not offered: " + "; ".join(o["policy"]["reasons"] if o else ["no product"])
    else:
        credit_note = "No loan needed: udhaar + supplier split close the gap (rule R4: non-loan steps first)."

    # what-if narrative (cumulative), every number from forecast.what_if
    collect_exp = next((o["amount"] for o in options if o["kind"] == "collect_udhaar"), 0)
    split = next((o for o in options if o["kind"] == "split_supplier"), None)
    w1 = forecast.what_if(mid, collect=collect_exp) if collect_exp else None
    w2 = (forecast.what_if(mid, collect=collect_exp, defer={"payable_id": split["detail"]["payable_id"],
                                                             "amount": split["detail"]["defer_amount"],
                                                             "new_date": split["detail"]["new_date"]}) if split else None)
    for o in options:
        if o["kind"] == "collect_udhaar" and w1:
            o["what_if"] = w1
            o["impact"] = f"{sf['weekday']} gap {inr(w1['gap_before'])} → {inr(w1['gap_after'])}"
        if o["kind"] == "split_supplier" and w2:
            o["what_if"] = w2
            o["impact"] = (f"with udhaar: {sf['weekday']} gap → {inr(w2['gap_after'])}; after paying the rest on "
                           f"{w2['new_weekday']} you still keep {inr(w2['balance_after_deferred_payment'])}")
    narrative = None
    if w1:
        narrative = {"en": f"If ~{inr(w1['collect'])} of udhaar comes in, {sf['weekday']}'s shortfall drops from {inr(w1['gap_before'])} to {inr(w1['gap_after'])}.",
                     "hi": f"उधार के लगभग {inr(w1['collect'])} आ गए तो {HI_DAY[sf['weekday']]} की कमी {inr(w1['gap_before'])} से घटकर {inr(w1['gap_after'])} हो जाएगी।"}
        if w2:
            narrative["en"] += (f" Paying {split['detail']['defer_amount'] and inr(split['detail']['defer_amount'])} of the supplier bill on {w2['new_weekday']} instead, "
                                f"{sf['weekday']} becomes {'safe' if w2['gap_after'] == 0 else 'short by ' + inr(w2['gap_after'])}, and after that payment you still keep {inr(w2['balance_after_deferred_payment'])}.")
            narrative["hi"] += (f" सप्लायर के {inr(split['detail']['defer_amount'])} {HI_DAY[w2['new_weekday']]} को देने पर {HI_DAY[sf['weekday']]} "
                                f"{'सुरक्षित रहेगा' if w2['gap_after'] == 0 else 'की कमी ' + inr(w2['gap_after']) + ' रहेगी'}, और उस भुगतान के बाद भी आपके पास {inr(w2['balance_after_deferred_payment'])} बचेंगे।")

    for o in options:
        r = db.q1("INSERT INTO actions(merchant_id,kind,title,amount,status,detail) VALUES(%s,%s,%s,%s,'proposed',%s) RETURNING id",
                  (mid, o["kind"], o["title"], o["amount"], db.jdump(o["detail"])))
        o["action_id"] = r["id"]
    covered = min(gap, sum(o["amount"] for o in options))
    return {"shortfall": sf, "gap_planned": gap, "options": options, "covered": covered,
            "credit_note": credit_note, "narrative": narrative, "noncredit_share": round(noncredit / gap, 2) if gap else 1.0,
            "policy_rules": policy.RULES, "forecast": f}
