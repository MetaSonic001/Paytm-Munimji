"""Synthetic but calibrated merchant simulator.

Behaviour first: customers arrive (Poisson), each pays by Paytm QR / other UPI /
cash / card in the persona's mix; calendar + real Mumbai rain move footfall.
Every assumption is listed in data/calibration/params.csv.

Run:  python -m data_gen.generate --merchants 1200 --seed 42
Writes CSVs to data/generated/.
"""
from __future__ import annotations

import argparse
import json
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

from .calendar import DATA, daterange, multiplier

START = date(2025, 6, 1)
TODAY = date(2026, 11, 28)          # demo "today" (Saturday)
END = TODAY - timedelta(days=1)     # history ends yesterday
OUT = DATA / "generated"

TICKET = {"kirana": 260, "food": 90, "mobile": 650, "tailor": 450, "hardware": 520,
          "bakery": 160, "pharmacy": 310, "salon": 280, "apparel": 700}
CATEGORY_MIX = {"kirana": .35, "food": .2, "apparel": .06, "tailor": .04, "pharmacy": .08,
                "mobile": .07, "hardware": .05, "salon": .05, "bakery": .05, "other": 0}
AREAS = ["Borivali", "Kandivali", "Malad", "Goregaon", "Andheri", "Dadar", "Kurla", "Ghatkopar",
         "Thane", "Mulund", "Bandra", "Vashi", "Mira Road", "Chembur", "Bhandup", "Virar"]
LABELS = ["healthy", "seasonal", "device_issue", "qr_diversion", "temporary_disruption",
          "genuine_decline", "growth"]
LABEL_P = [0.52, 0.14, 0.06, 0.08, 0.06, 0.07, 0.07]

DEMO = [
    # id, name, owner, area, category, base_customers, paymix(paytm, other_upi, cash, card), scenario, lang
    ("M_RAHUL", "Rahul General Stores", "Rahul Sharma", "Borivali West", "kirana", 44, (.36, .30, .29, .05), "healthy", "hi"),
    ("M_GANESH", "Ganesh Vada Pav Centre", "Ganesh Pawar", "Dadar", "food", 210, (.30, .25, .45, 0), "healthy", "mr"),
    ("M_IMRAN", "Imran Mobile Accessories", "Imran Shaikh", "Andheri East", "mobile", 22, (.50, .20, .25, .05), "qr_diversion", "hi"),
    ("M_LAKSHMI", "Lakshmi Tailors", "Lakshmi Iyer", "Ghatkopar", "tailor", 16, (.40, .30, .30, 0), "seasonal", "hi"),
    ("M_RAJESH", "Rajesh Hardware & Paints", "Rajesh Mehta", "Thane West", "hardware", 30, (.45, .25, .20, .10), "genuine_decline", "hi"),
    ("M_FATIMA", "Fatima Bakery", "Fatima Ansari", "Bandra West", "bakery", 70, (.40, .30, .25, .05), "device_issue", "hi"),
]


def scenario_effect(label: str, days_ago: int, rng) -> dict:
    """Return modifiers for the last 28 days given the hidden scenario."""
    m = {"demand": 1.0, "paytm_share": 1.0, "device_online": True, "edi_fail_p": 0.01, "seasonal_extra": 0.0}
    if days_ago > 28:
        return m
    if label == "seasonal":
        m["seasonal_extra"] = 1.0          # deeper post-festival dip, handled by caller (both years)
    elif label == "device_issue" and days_ago <= 3:
        m["device_online"] = False
    elif label == "qr_diversion":
        m["paytm_share"] = max(0.35, 1 - 0.03 * (28 - days_ago))   # Paytm share slides, total steady
    elif label == "temporary_disruption" and days_ago <= 9:
        m["demand"] = 0.35
        m["edi_fail_p"] = 0.25
    elif label == "genuine_decline":
        m["demand"] = 1 - 0.022 * (28 - days_ago) - 0.05
        m["edi_fail_p"] = 0.05 + 0.02 * (28 - days_ago)
    elif label == "growth":
        m["demand"] = 1 + 0.012 * (28 - days_ago)
    return m


def simulate_merchant(mid, cat, base_cust, mix, label, rng, seasonal_flag=False):
    rows = []
    ticket = TICKET.get(cat, 300) * rng.uniform(0.85, 1.15)
    trend_per_day = rng.normal(0.0002, 0.0003)
    for i, d in enumerate(daterange(START, END)):
        days_ago = (END - d).days + 1
        eff = scenario_effect(label, days_ago, rng)
        mult = multiplier(d, cat)
        if seasonal_flag or label == "seasonal":
            # tailor/apparel style: much deeper post-festival trough every year
            from .calendar import calendar_features
            mult *= 1 - 0.35 * calendar_features(d)["festival_post"] / 3
        lam = base_cust * mult * eff["demand"] * (1 + trend_per_day * i)
        n = rng.poisson(max(lam, 0.5))
        if n == 0:
            amounts = np.array([])
        else:
            amounts = rng.lognormal(np.log(ticket) - 0.18, 0.6, n).round()
        p_paytm, p_upi, p_cash, p_card = mix
        p_paytm *= eff["paytm_share"]
        if not eff["device_online"]:
            pass  # payments still happen on the QR; Soundbox just silent
        tot = p_paytm + p_upi + p_cash + p_card
        probs = np.array([p_paytm, p_upi + (mix[0] - p_paytm), p_cash, p_card]) / tot
        modes = rng.choice(4, size=n, p=probs / probs.sum()) if n else np.array([], dtype=int)
        by = [float(amounts[modes == k].sum()) for k in range(4)]
        cnt = [int((modes == k).sum()) for k in range(4)]
        rows.append({
            "merchant_id": mid, "date": d.isoformat(),
            "paytm_amt": by[0], "paytm_cnt": cnt[0], "other_upi_amt": by[1], "other_upi_cnt": cnt[1],
            "cash_amt": by[2], "card_amt": by[3], "total_amt": float(amounts.sum()), "txn_cnt": n,
            "device_online": int(eff["device_online"]), "edi_failed": int(rng.random() < eff["edi_fail_p"]),
        })
    return rows


def main(n_bg: int, seed: int):
    rng = np.random.default_rng(seed)
    OUT.mkdir(parents=True, exist_ok=True)
    merchants, daily = [], []

    for mid, name, owner, area, cat, cust, mix, label, lang in DEMO:
        merchants.append({"merchant_id": mid, "shop_name": name, "owner": owner, "area": area, "city": "Mumbai",
                          "category": cat, "lang": lang, "label": label, "is_demo": 1,
                          "vintage_months": int(rng.integers(30, 96)), "has_loan": 1,
                          "paymix": json.dumps(mix)})
        daily += simulate_merchant(mid, cat, cust, mix, label, rng)

    cats = [c for c, p in CATEGORY_MIX.items() if p > 0]
    cp = np.array([CATEGORY_MIX[c] for c in cats]); cp /= cp.sum()
    for k in range(n_bg):
        mid = f"M{100000 + k}"
        cat = rng.choice(cats, p=cp)
        label = rng.choice(LABELS, p=LABEL_P)
        paytm = rng.uniform(0.25, 0.55); cash = rng.uniform(0.2, 0.45); card = rng.uniform(0, 0.08)
        upi = max(0.05, 1 - paytm - cash - card)
        mix = (paytm, upi, cash, card)
        base = {"kirana": 40, "food": 160, "pharmacy": 45, "mobile": 20, "hardware": 25, "salon": 25,
                "bakery": 60, "tailor": 14, "apparel": 18}[cat] * rng.uniform(0.5, 1.8)
        merchants.append({"merchant_id": mid, "shop_name": f"{cat.title()} Shop {k}", "owner": "",
                          "area": rng.choice(AREAS), "city": "Mumbai", "category": cat, "lang": "hi",
                          "label": label, "is_demo": 0, "vintage_months": int(rng.integers(6, 120)),
                          "has_loan": int(rng.random() < 0.35), "paymix": json.dumps([round(x, 3) for x in mix])})
        daily += simulate_merchant(mid, cat, base, mix, label, rng)

    pd.DataFrame(merchants).to_csv(OUT / "merchants.csv", index=False)
    pd.DataFrame(daily).to_csv(OUT / "daily_flows.csv", index=False)
    print(f"merchants={len(merchants)} daily_rows={len(daily)} -> {OUT}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--merchants", type=int, default=1200)
    ap.add_argument("--seed", type=int, default=42)
    a = ap.parse_args()
    main(a.merchants, a.seed)
