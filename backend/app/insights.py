"""Merchant insights ("Hisaab") and Munimji's suggestions ("Salah").

Everything here is computed from the merchant's own data and the forecast; no LLM and no invented numbers.
Channels the merchant has not shared stay hidden (None), exactly like the money map:
Paytm QR is always visible, other UPI + card after Account Aggregator consent, cash after the merchant logs it by voice.
"""
from __future__ import annotations

from datetime import date, timedelta

from fastapi import APIRouter

from . import config, db, tools
from .services import forecast
from .tips import WD, suggestions
from .util import inr
from data_gen.calendar import calendar_features

router = APIRouter(prefix="/api")
M = config.DEMO_MERCHANT


def _visible(r: dict, cov: dict) -> dict:
    src = cov["sources"]
    other = (r["other_upi_amt"] or 0) + (r["card_amt"] or 0)
    v = {"date": str(r["date"]), "paytm": round(r["paytm_amt"] or 0),
         "other": round(other) if src["aa_bank"] else None,
         "cash": round(r["cash_amt"] or 0) if src["cash_voice"] else None,
         "paytm_txns": r["paytm_cnt"] or 0}
    v["total"] = sum(x for x in (v["paytm"], v["other"], v["cash"]) if x is not None)
    return v


def _today_live():
    from .live import today
    try:
        return today()
    except Exception:
        return None


def _pct(a: float, b: float) -> float | None:
    return round((a - b) / b * 100, 1) if b else None


@router.get("/insights")
def insights():
    t = config.DEMO_TODAY
    cov = forecast.coverage(M)
    rows = db.q("SELECT date, paytm_amt, paytm_cnt, other_upi_amt, card_amt, cash_amt FROM daily_flows "
                "WHERE merchant_id=%s AND date < %s AND date >= %s ORDER BY date", (M, t, t - timedelta(days=90)))
    series = [_visible(r, cov) for r in rows]
    last7, prev7 = series[-7:], series[-14:-7]
    w, pw = sum(d["total"] for d in last7), sum(d["total"] for d in prev7)

    # weekday pattern over the last 8 full weeks (visible money only)
    wk = series[-56:]
    by_wd: dict[int, list[float]] = {i: [] for i in range(7)}
    for d in wk:
        by_wd[date.fromisoformat(d["date"]).weekday()].append(d["total"])
    wd_avg = [round(sum(v) / len(v)) if v else 0 for v in by_wd.values()]
    overall = sum(wd_avg) / 7 or 1
    best = max(range(7), key=lambda i: wd_avg[i])
    worst = min(range(7), key=lambda i: wd_avg[i])

    # salary week effect, measured on this shop's own history
    sal = [d["total"] for d in series if calendar_features(date.fromisoformat(d["date"]))["salary_week"]]
    non = [d["total"] for d in series if not calendar_features(date.fromisoformat(d["date"]))["salary_week"]]
    sal_lift = _pct(sum(sal) / len(sal), sum(non) / len(non)) if sal and non else None

    last30 = series[-30:]
    mix = {"paytm": sum(d["paytm"] for d in last30),
           "other": sum(d["other"] for d in last30) if cov["sources"]["aa_bank"] else None,
           "cash": sum(d["cash"] for d in last30) if cov["sources"]["cash_voice"] else None}

    active = tools.is_active(M)   # before activation: Paytm QR sales only, nothing Munimji would need consent for
    f = forecast.cash_forecast(M)
    pay = tools.get_payables(M)["payables"] if active else []
    horizon = str(t + timedelta(days=14))
    upcoming = [p for p in pay if p["due_date"] <= horizon]
    loans = [l for l in tools.get_loan(M)["loans"] if active and (l.get("daily_edi") or 0) > 0 and l.get("status") != "closed"]
    edi = round(sum(l["daily_edi"] for l in loans))
    u = tools.get_udhaar(M)
    open_u = [e for e in u["entries"] if e["status"] in ("open", "link_sent")]
    for e in open_u:
        e["age_days"] = (t - date.fromisoformat(e["given_date"])).days

    return {
        "as_of": str(t - timedelta(days=1)), "coverage": cov, "series": series,
        "kpis": {"week": round(w), "prev_week": round(pw), "week_change_pct": _pct(w, pw),
                 "avg_day": round(w / 7) if last7 else 0, "paytm_txns_week": sum(d["paytm_txns"] for d in last7),
                 "best_weekday": WD[best], "best_weekday_avg": wd_avg[best],
                 "best_weekday_lift_pct": _pct(wd_avg[best], overall), "slow_weekday": WD[worst],
                 "salary_week_lift_pct": sal_lift},
        "weekday_avg": [{"day": WD[i][:3], "avg": wd_avg[i]} for i in range(7)],
        "mix_30d": mix,
        "upcoming": upcoming, "upcoming_total": round(sum(p["amount"] for p in upcoming)),
        "daily_edi": edi, "edi_lender": loans[0]["lender"].split(" (")[0] if loans else None,
        "today": _today_live(),
        "suggestions": suggestions(f, cov, open_u, upcoming, wd_avg, best, sal_lift, mix) if active else [],
    }
