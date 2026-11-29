"""Load generated data into Postgres and set up the demo state.

Run:  python -m data_gen.seed          (full: load flows, train diagnosis, embed RAG, impact sim)
      python -m data_gen.seed --reset  (fast: only reset Rahul's demo state)
"""
from __future__ import annotations

import argparse
import io
import json
import time
from datetime import timedelta

import numpy as np
import pandas as pd

from app import config, db

GEN = config.DATA / "generated"
D = config.DEMO_TODAY


def load_tables():
    db.ex("TRUNCATE merchants, daily_flows")
    m = pd.read_csv(GEN / "merchants.csv")
    with db.conn() as c:
        with c.cursor() as cur:
            cur.executemany("INSERT INTO merchants VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                            [tuple(None if (isinstance(v, float) and np.isnan(v)) else v for v in r)
                             for r in m[["merchant_id", "shop_name", "owner", "area", "city", "category", "lang", "label",
                                         "is_demo", "vintage_months", "has_loan", "paymix"]].itertuples(index=False)])
    cols = ["merchant_id", "date", "paytm_amt", "paytm_cnt", "other_upi_amt", "other_upi_cnt", "cash_amt", "card_amt",
            "total_amt", "txn_cnt", "device_online", "edi_failed"]
    with db.conn() as c:
        with c.cursor() as cur:
            with cur.copy(f"COPY daily_flows ({','.join(cols)}) FROM STDIN WITH CSV HEADER") as cp:
                with open(GEN / "daily_flows.csv", "rb") as f:
                    while chunk := f.read(1 << 20):
                        cp.write(chunk)
    print("loaded", len(m), "merchants")


def products():
    db.ex("DELETE FROM products")
    for p in json.loads((config.DATA / "lending" / "products.json").read_text(encoding="utf-8")):
        db.ex("INSERT INTO products VALUES(%s,%s)", (p["id"], db.jdump(p)))


def reset_demo():
    """Rahul's state as of Sat 28 Nov 2026, 9 am: before activating Munimji."""
    mid = config.DEMO_MERCHANT
    db.ex("CREATE TABLE IF NOT EXISTS live_txns(id serial PRIMARY KEY, merchant_id text, ts timestamptz DEFAULT now(), "
          "direction text, amount real, channel text, kind text, payer text, app text, note text, ref text)")
    db.init_schema()   # new tables (WhatsApp, calls) on an existing database
    for t in ("payables", "udhaar", "cash_ledger", "payment_links", "actions", "events", "documents", "cases", "live_txns",
              "calls", "call_turns"):
        db.ex(f"DELETE FROM {t}")
    db.ex("DELETE FROM loans WHERE loan_id NOT LIKE 'L_M1%%'")   # keep the portfolio loan book (data_gen.enrich)
    db.ex("DELETE FROM state")
    for r in db.q("SELECT merchant_id, lang FROM merchants WHERE is_demo=1"):
        db.ex("INSERT INTO state(merchant_id, lang, bank_balance, cash_in_hand, consents) VALUES(%s,%s,%s,%s,%s)",
              (r["merchant_id"], r["lang"], 9800 if r["merchant_id"] == mid else 40000, 4200 if r["merchant_id"] == mid else 6000,
               db.jdump({})))
        db.ex("INSERT INTO loans VALUES(%s,%s,%s,%s,%s,%s,%s,'active','existing')",
              (f"L_{r['merchant_id']}", r["merchant_id"], "Western India Bank", 150000, 96000, 950,
               D - timedelta(days=120)))
    db.kv_set(f"daily_expense:{mid}", 8600)
    pay = [("Shop rent: Mr. Kulkarni", "rent", 18000, D + timedelta(days=3), False),
           ("Om Sai Dairy & Farm Products", "supplier", 8990, D + timedelta(days=4), True),
           ("Helper salary: Santosh", "salary", 9000, D + timedelta(days=9), False),
           ("Adani Electricity bill", "utility", 3450, D + timedelta(days=11), False)]
    for p in pay:
        db.ex("INSERT INTO payables(merchant_id,payee,kind,amount,due_date,flexible,source) VALUES(%s,%s,%s,%s,%s,%s,'known')",
              (mid, *p))
    # Rajesh (genuine decline) -> pending lender case
    from app.services import diagnosis
    db.ex("INSERT INTO cases(merchant_id,title,status,evidence) VALUES(%s,%s,'pending',%s)",
          ("M_RAJESH", "Repayment plan request: sales down, repayments slipping",
           db.jdump(diagnosis.evidence_pack("M_RAJESH"))))
    db.kv_set("demo_flags", {"bill_scanned": False, "khata_scanned": False})
    db.kv_set(f"dialog:{mid}", None)
    db.kv_set(f"dialog_offered:{mid}", 0)
    db.ex("DELETE FROM kv WHERE k=%s", (f"shop_hours:{mid}",))
    from app import whatsapp
    whatsapp.seed()
    print("demo state reset")


def rag():
    from app.services import rag as ragsvc
    n = ragsvc.build_index()
    print("rag chunks", n)


def impact_sim(seed=42):
    """Simulated A/B: merchants facing a cash gap, with vs without Munimji.
    Assumptions are explicit and shown in the console."""
    rng = np.random.default_rng(seed)
    n = 1000
    gap = rng.lognormal(np.log(9000), 0.6, n)
    udhaar = rng.lognormal(np.log(12000), 0.5, n) * (rng.random(n) < 0.8)
    a = {"udhaar_collect_rate": 0.55, "supplier_defer_accept": 0.65, "supplier_defer_share": 0.3,
         "credit_eligible": 0.7, "control_self_fix": 0.35, "miss_if_unfixed": 0.8}
    ctrl_fixed = rng.random(n) < a["control_self_fix"]
    ctrl_missed = (~ctrl_fixed) & (rng.random(n) < a["miss_if_unfixed"])
    collected = udhaar * a["udhaar_collect_rate"] * rng.uniform(0.6, 1.2, n)
    defer = np.where(rng.random(n) < a["supplier_defer_accept"], gap * a["supplier_defer_share"], 0)
    remaining = np.maximum(gap - collected - defer, 0)
    closed_without_credit = remaining <= 0
    credit = (~closed_without_credit) & (rng.random(n) < a["credit_eligible"])
    treat_missed = (~closed_without_credit) & (~credit) & (rng.random(n) < a["miss_if_unfixed"] * 0.6)
    res = {
        "n_per_arm": n, "assumptions": a,
        "control_missed_repayment_pct": round(float(ctrl_missed.mean() * 100), 1),
        "munimji_missed_repayment_pct": round(float(treat_missed.mean() * 100), 1),
        "gaps_closed_without_new_loan_pct": round(float(closed_without_credit.mean() * 100), 1),
        "gaps_closed_with_small_loan_pct": round(float(credit.mean() * 100), 1),
        "udhaar_recovered_inr_per_merchant": round(float(np.minimum(collected, udhaar).mean())),
        "label": "Simulation with stated assumptions, not Paytm data",
    }
    db.kv_set("impact_sim", res)
    print("impact", res)


def main(full: bool):
    t = time.time()
    db.init_schema()
    if full:
        load_tables(); products()
        from data_gen import enrich; print("enrich", enrich.run())
        from app.services import diagnosis
        print("diagnosis", {k: v for k, v in diagnosis.train_and_diagnose().items() if k != "tree_rules"})
        rag(); impact_sim()
        from app.services import forecast
        bt = forecast.backtest(); db.kv_set("forecast_backtest", bt); print("backtest", bt["mean"])
    reset_demo()
    print(f"done in {time.time()-t:.1f}s")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--reset", action="store_true")
    main(full=not ap.parse_args().reset)
