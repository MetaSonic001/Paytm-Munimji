"""14-day cash forecast.

Inflows: Chronos-2 (zero-shot, CPU) on daily total sales with known-future
covariates (festival proximity, post-festival dip, salary week, weekday, real
rain). Fallback: seasonal-naive. Outflows: deterministic schedule (payables,
daily loan EDI, daily restock). Monte Carlo over inflow quantiles -> balance
paths -> P(shortfall) per day. The LLM never touches these numbers.
"""
from __future__ import annotations

import threading
import time
from datetime import date, timedelta

import numpy as np
import pandas as pd

from .. import config, db
from data_gen.calendar import calendar_features

QL = [0.1, 0.2, 0.5, 0.8, 0.9]
HORIZON = 14
_pipe = None
_pipe_lock = threading.Lock()
_cache: dict[str, tuple[float, pd.DataFrame, str]] = {}


def pipeline():
    global _pipe
    with _pipe_lock:
        if _pipe is None:
            from chronos import Chronos2Pipeline
            _pipe = Chronos2Pipeline.from_pretrained("amazon/chronos-2", device_map="cpu")
    return _pipe


def _cov(dates) -> pd.DataFrame:
    rows = []
    for d in dates:
        f = calendar_features(d)
        rows.append({k: f[k] for k in ("festival_pre", "festival_post", "salary_week", "weekday", "rain_mm")})
    return pd.DataFrame(rows)


def history(mid: str) -> pd.DataFrame:
    rows = db.q("SELECT date, total_amt, paytm_amt, other_upi_amt, cash_amt, card_amt FROM daily_flows "
                "WHERE merchant_id=%s ORDER BY date", (mid,))
    if not rows:
        raise RuntimeError(f"No sales history for {mid}: the database is not seeded. "
                           "Run `python -m data_gen.seed` in backend/ (takes ~1.5 min), then restart the API.")
    return pd.DataFrame(rows)


def inflow_quantiles(mid: str) -> tuple[pd.DataFrame, str]:
    """Return per-day quantiles for the next 14 days (from DEMO_TODAY)."""
    key = f"{mid}:{config.DEMO_TODAY}"
    if key in _cache:
        return _cache[key][1], _cache[key][2]
    h = history(mid)
    start = config.DEMO_TODAY
    fut_dates = [start + timedelta(days=i) for i in range(HORIZON)]
    try:
        p = pipeline()
        ctx = pd.concat([pd.DataFrame({"id": mid, "timestamp": pd.to_datetime(h["date"]),
                                       "target": h["total_amt"].astype(float)}), _cov(h["date"])], axis=1)
        fdf = pd.concat([pd.DataFrame({"id": mid, "timestamp": pd.to_datetime(fut_dates)}), _cov(fut_dates)], axis=1)
        pr = p.predict_df(ctx, future_df=fdf, prediction_length=HORIZON, quantile_levels=QL,
                          id_column="id", timestamp_column="timestamp", target="target")
        out = pd.DataFrame({"date": fut_dates, **{f"q{int(q*100)}": np.maximum(pr[str(q)].values, 0) for q in QL}})
        model = "Chronos-2 (covariates: festival, salary week, weekday, rain)"
    except Exception as e:  # fallback: seasonal naive with empirical spread
        last = h["total_amt"].astype(float).values
        base = np.tile(last[-7:], 3)[:HORIZON]
        sd = np.std(last[-56:]) if len(last) > 56 else base.mean() * 0.2
        out = pd.DataFrame({"date": fut_dates, "q10": base - 1.28 * sd, "q20": base - 0.84 * sd, "q50": base,
                            "q80": base + 0.84 * sd, "q90": base + 1.28 * sd})
        model = f"seasonal-naive fallback ({type(e).__name__})"
    _cache[key] = (time.time(), out, model)
    return out, model


def outflow_schedule(mid: str, start: date, days: int = HORIZON) -> dict[date, list[dict]]:
    sched: dict[date, list[dict]] = {start + timedelta(days=i): [] for i in range(days)}
    st = db.q1("SELECT * FROM state WHERE merchant_id=%s", (mid,)) or {}
    daily_exp = float(db.kv_get(f"daily_expense:{mid}", 0) or 0)
    for d in sched:
        if daily_exp:
            sched[d].append({"label": "Daily restock & shop expenses", "kind": "daily_expense", "amount": daily_exp})
    for ln in db.q("SELECT * FROM loans WHERE merchant_id=%s AND status='active'", (mid,)):
        for d in sched:
            if d >= ln["start_date"]:
                sched[d].append({"label": f"Paytm loan repayment ({ln['lender']})", "kind": "edi",
                                 "amount": float(ln["daily_edi"])})
    for p in db.q("SELECT * FROM payables WHERE merchant_id=%s AND status='open'", (mid,)):
        if p["due_date"] in sched:
            sched[p["due_date"]].append({"label": p["payee"], "kind": p["kind"], "amount": float(p["amount"]),
                                         "payable_id": p["id"], "flexible": p["flexible"]})
    return sched


def coverage(mid: str) -> dict:
    st = db.q1("SELECT * FROM state WHERE merchant_id=%s", (mid,)) or {}
    consents = st.get("consents") or {}
    h = history(mid).tail(56)
    tot = float(h["total_amt"].sum()) or 1.0
    shares = {
        "paytm": float(h["paytm_amt"].sum()) / tot,
        "other_upi_card": float((h["other_upi_amt"] + h["card_amt"]).sum()) / tot,
        "cash": float(h["cash_amt"].sum()) / tot,
    }
    seen = shares["paytm"]
    stale_h = None
    if consents.get("aa_bank"):
        seen += shares["other_upi_card"]
        ls = consents.get("last_sync")
        if ls:
            from datetime import datetime
            age = (datetime.now() - datetime.fromisoformat(ls)).total_seconds() / 3600
            stale_h = round(age) if age > 24 else None
    if (st.get("cash_logged_days") or 0) > 0:
        seen += shares["cash"]
    return {"score": round(min(seen, 1.0), 3), "shares": {k: round(v, 3) for k, v in shares.items()}, "bank_stale_hours": stale_h,
            "sources": {"paytm": True, "aa_bank": bool(consents.get("aa_bank")),
                        "cash_voice": (st.get("cash_logged_days") or 0) > 0}}


def _sample(qrow: np.ndarray, u: np.ndarray) -> np.ndarray:
    xs = np.array([0.0] + QL + [1.0])
    lo = max(0.0, qrow[0] - (qrow[1] - qrow[0]) * 1.5)
    hi = qrow[-1] + (qrow[-1] - qrow[-2]) * 1.5
    ys = np.concatenate([[lo], qrow, [hi]])
    return np.interp(u, xs, ys)


def live_adjust(mid: str, qdf: pd.DataFrame) -> pd.DataFrame:
    """Apply what happened / is known today on top of the model's quantiles.

    - day_elapsed: share of today's expected sales already received (the live ledger holds those, already in the balance),
      so only the rest of today is still expected.
    - sales_shock: live alerts that move expected sales (e.g. an IMD heavy-rain alert) {iso_date: {factor, label, rain_mm}}.
    """
    q = qdf.copy()
    cols = ["q10", "q20", "q50", "q80", "q90"]
    f = float(db.kv_get(f"day_elapsed:{mid}", 0) or 0)
    if f:
        q.loc[0, cols] = q.loc[0, cols] * max(0.0, 1.0 - f)
    shocks = db.kv_get(f"sales_shock:{mid}", {}) or {}
    for i, d in enumerate(q["date"]):
        sh = shocks.get(d.isoformat())
        if sh:
            q.loc[i, cols] = q.loc[i, cols] * float(sh.get("factor", 1.0))
    return q


def cash_forecast(mid: str = config.DEMO_MERCHANT, extra_inflows: dict[date, float] | None = None,
                  n_paths: int = 2000, seed: int = 7) -> dict:
    t0 = time.time()
    qdf, model = inflow_quantiles(mid)
    qdf = live_adjust(mid, qdf)
    cov = coverage(mid)
    st = db.q1("SELECT * FROM state WHERE merchant_id=%s", (mid,)) or {}
    shocks = db.kv_get(f"sales_shock:{mid}", {}) or {}
    known_in = db.kv_get(f"expected_inflows:{mid}", []) or []   # e.g. a confirmed bulk order paying on delivery
    opening = float(st.get("bank_balance") or 0) + float(st.get("cash_in_hand") or 0)
    sched = outflow_schedule(mid, config.DEMO_TODAY)
    widen = 1.0 + 0.8 * (1.0 - cov["score"]) + (0.5 if cov.get("bank_stale_hours") else 0.0)  # less/stale data -> wider band
    rng = np.random.default_rng(seed)
    zp = rng.standard_normal((n_paths, 1))
    zd = rng.standard_normal((n_paths, HORIZON))
    from scipy.stats import norm
    u = norm.cdf(0.5 * zp + np.sqrt(1 - 0.25) * zd)
    inflow = np.zeros((n_paths, HORIZON))
    days = []
    for i, r in enumerate(qdf.itertuples()):
        qrow = np.array([r.q10, r.q20, r.q50, r.q80, r.q90])
        med = r.q50
        qrow = med + (qrow - med) * widen
        inflow[:, i] = np.maximum(_sample(qrow, u[:, i]), 0)
    extra = np.zeros(HORIZON)
    for i, d in enumerate(qdf["date"]):
        extra[i] = (extra_inflows or {}).get(d, 0.0) + sum(float(k["amount"]) for k in known_in if k["date"] == d.isoformat())
    out = np.array([sum(x["amount"] for x in sched[d]) for d in qdf["date"]])
    bal = opening + np.cumsum(inflow + extra - out, axis=1)
    p_short = (bal < 0).mean(axis=0)
    for i, d in enumerate(qdf["date"]):
        f = calendar_features(d)
        days.append({
            "date": d.isoformat(), "weekday": d.strftime("%a"),
            "inflow_p10": round(float(np.percentile(inflow[:, i], 10))), "inflow_p50": round(float(np.percentile(inflow[:, i], 50))),
            "inflow_p90": round(float(np.percentile(inflow[:, i], 90))), "extra_inflow": round(float(extra[i])),
            "outflow": round(float(out[i])), "outflow_items": [{**x, "amount": round(x["amount"])} for x in sched[d]],
            "balance_p10": round(float(np.percentile(bal[:, i], 10))), "balance_p50": round(float(np.percentile(bal[:, i], 50))),
            "balance_p90": round(float(np.percentile(bal[:, i], 90))), "p_short": round(float(p_short[i]), 3),
            "festival": f["festival_name"], "salary_week": bool(f["salary_week"]),
            "rain_mm": float((shocks.get(d.isoformat()) or {}).get("rain_mm", f["rain_mm"])),
            "alert": (shocks.get(d.isoformat()) or {}).get("label"),
            "inflow_items": [{"label": k["label"], "amount": round(float(k["amount"]))} for k in known_in if k["date"] == d.isoformat()],
        })
    first = next((dd for dd in days if dd["p_short"] >= 0.6), None)
    shortfall = None
    if first:
        # Report the WORST day of this short stretch (not just its first day): a rain alert that makes Wednesday a little
        # short must not hide that Thursday is far worse.
        idx = j = days.index(first)
        while j + 1 < len(days) and days[j + 1]["p_short"] >= 0.5:
            j += 1
            if days[j]["balance_p50"] < days[idx]["balance_p50"]:
                idx = j
        first = days[idx]
        p20_bal = float(np.percentile(bal[:, idx], 20))
        shortfall = {"date": first["date"], "weekday": first["weekday"], "probability": first["p_short"],
                     "gap_p50": max(0, -first["balance_p50"]), "gap_p80": max(0, round(-p20_bal)),
                     "days_away": idx, "drivers": drivers(mid, qdf, sched, idx, opening)}
    return {"merchant_id": mid, "today": config.DEMO_TODAY.isoformat(), "opening_balance": round(opening),
            "bank_balance": round(float(st.get("bank_balance") or 0)), "cash_in_hand": round(float(st.get("cash_in_hand") or 0)),
            "model": model, "coverage": cov, "days": days, "shortfall": shortfall,
            "compute_ms": int((time.time() - t0) * 1000), "simulated_data": True}


def drivers(mid, qdf, sched, idx, opening) -> list[dict]:
    """Explain the gap up to the shortfall day with computed numbers only."""
    h = history(mid)
    normal = float(h["total_amt"].tail(120).median())
    upto = list(qdf["date"])[: idx + 1]
    exp_in = float(qdf["q50"].iloc[: idx + 1].sum())
    normal_in = normal * len(upto)
    groups: dict[str, float] = {}
    for d in upto:
        for x in sched[d]:
            k = x["label"] if x["kind"] not in ("daily_expense", "edi") else x["label"]
            groups[k] = groups.get(k, 0) + x["amount"]
    out = [{"label": k, "amount": round(v), "type": "outflow"} for k, v in sorted(groups.items(), key=lambda t: -t[1])]
    dip = normal_in - exp_in
    if dip > 500:
        fest = next((calendar_features(d)["festival_name"] for d in upto if calendar_features(d)["festival_post"] > 0), "")
        out.append({"label": "Slower sales than usual" + (" (post-festival dip)" if True else ""), "amount": round(dip),
                    "type": "inflow_dip"})
    out.append({"label": "Money you have today", "amount": round(opening), "type": "opening"})
    out.append({"label": f"Expected sales till {upto[-1].strftime('%a %d %b')}", "amount": round(exp_in), "type": "inflow"})
    return out


def backtest(mids=("M_RAHUL", "M_GANESH", "M_LAKSHMI"), cutoffs=("2026-09-10", "2026-10-25", "2026-11-13")) -> dict:
    """MAPE of Chronos-2 with covariates vs without vs seasonal-naive."""
    p = pipeline()
    res = []
    for mid in mids:
        h = history(mid)
        h["date"] = pd.to_datetime(h["date"]).dt.date
        for c in cutoffs:
            cd = date.fromisoformat(c)
            hist = h[h["date"] < cd].reset_index(drop=True)
            fut = h[h["date"] >= cd].head(HORIZON).reset_index(drop=True)
            ctx = pd.concat([pd.DataFrame({"id": mid, "timestamp": pd.to_datetime(hist["date"]),
                                           "target": hist["total_amt"].astype(float)}), _cov(hist["date"])], axis=1)
            fdf = pd.concat([pd.DataFrame({"id": mid, "timestamp": pd.to_datetime(fut["date"])}), _cov(fut["date"])], axis=1)
            y = fut["total_amt"].astype(float).values
            a = p.predict_df(ctx, future_df=fdf, prediction_length=len(fut), quantile_levels=[0.1, 0.5, 0.9],
                             id_column="id", timestamp_column="timestamp", target="target")
            b = p.predict_df(ctx[["id", "timestamp", "target"]], prediction_length=len(fut), quantile_levels=[0.5],
                             id_column="id", timestamp_column="timestamp", target="target")
            sn = np.tile(hist["total_amt"].astype(float).values[-7:], 3)[: len(fut)]
            m = lambda f: float(np.mean(np.abs(f - y) / np.maximum(y, 1)) * 100)
            res.append({"merchant": mid, "cutoff": c, "chronos2_covariates": round(m(a["0.5"].values), 1),
                        "chronos2_no_covariates": round(m(b["0.5"].values), 1), "seasonal_naive": round(m(sn), 1),
                        "p10_p90_coverage": round(float(np.mean((y >= a["0.1"].values) & (y <= a["0.9"].values)) * 100))})
    df = pd.DataFrame(res)
    return {"rows": res, "mean": {k: round(float(df[k].mean()), 1) for k in
                                  ("chronos2_covariates", "chronos2_no_covariates", "seasonal_naive", "p10_p90_coverage")}}


def what_if(mid: str = config.DEMO_MERCHANT, collect: float = 0.0, defer: dict | None = None) -> dict:
    """Deterministic scenario: 'if ₹X of udhaar comes in by tomorrow' and/or 'if ₹Y of a payable moves to new_date'.
    Returns the gap on the original shortfall day before/after, and the balance on the deferred payment day."""
    base = cash_forecast(mid)
    sf = base["shortfall"]
    if not sf:
        return {"has_shortfall": False, "money_now": base["opening_balance"]}
    gday = date.fromisoformat(sf["date"])
    extra: dict[date, float] = {}
    if collect:
        d1 = config.DEMO_TODAY + timedelta(days=1)
        extra[d1] = extra.get(d1, 0) + float(collect)
    if defer:
        p = db.q1("SELECT due_date FROM payables WHERE id=%s", (defer["payable_id"],))
        nd = date.fromisoformat(defer["new_date"])
        extra[p["due_date"]] = extra.get(p["due_date"], 0) + float(defer["amount"])
        extra[nd] = extra.get(nd, 0) - float(defer["amount"])
    f2 = cash_forecast(mid, extra_inflows=extra)
    day = next(d for d in f2["days"] if d["date"] == sf["date"])
    out = {"has_shortfall": True, "date": sf["date"], "weekday": sf["weekday"], "gap_before": sf["gap_p50"],
           "gap_after": max(0, -day["balance_p50"]), "balance_on_gap_day_after": day["balance_p50"],
           "collect": round(collect), "still_short_later": f2["shortfall"]}
    if defer:
        nd = next(d for d in f2["days"] if d["date"] == defer["new_date"])
        out.update({"defer_amount": round(defer["amount"]), "new_date": defer["new_date"], "new_weekday": nd["weekday"],
                    "balance_after_deferred_payment": nd["balance_p50"]})
    return out
