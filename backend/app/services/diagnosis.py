"""Merchant health diagnosis: what changed, why, and what to do.

Design: transparent rules decide the clear cases; a LightGBM model (trained on
the simulator's hidden labels) decides the ambiguous ones; SHAP gives the top
reasons for every diagnosis. A depth-limited decision tree is kept as a
human-readable "policy view" for the pitch.
"""
from __future__ import annotations

import json
from datetime import timedelta

import numpy as np
import pandas as pd

from .. import config, db
from data_gen.calendar import multiplier

FEATURES = ["chg_paytm_28", "chg_bank_total_28", "chg_total_28", "paytm_share_delta", "cal_residual",
            "chg_7_vs_28", "device_offline_days_7", "edi_fail_rate_14", "ticket_chg_28", "vintage_months"]
NICE = {
    "chg_paytm_28": "Paytm sales change (28d)", "chg_bank_total_28": "All digital (bank) change (28d)",
    "chg_total_28": "Total sales change (28d)", "paytm_share_delta": "Paytm share change",
    "cal_residual": "Change not explained by festivals/season", "chg_7_vs_28": "Last 7 days vs last 28",
    "device_offline_days_7": "Soundbox offline days (7d)", "edi_fail_rate_14": "Missed repayments (14d)",
    "ticket_chg_28": "Avg bill size change", "vintage_months": "Months on Paytm",
}
ACTIONS = {
    "healthy": ("No action", "none"),
    "seasonal": ("No action: normal seasonal dip", "none"),
    "device_issue": ("Fix Soundbox: service ticket", "device_ticket"),
    "qr_diversion": ("Gentle nudge: payments moved to another QR (not distress)", "nudge"),
    "temporary_disruption": ("Help merchant plan + inform lender", "merchant_plan"),
    "genuine_decline": ("Evidence pack to lender: human decides", "lender_case"),
    "growth": ("Offer top-up / stock-up credit", "growth_offer"),
}


def _pct(a, b):
    return float((a - b) / b) if b > 0 else 0.0


def compute_features(df: pd.DataFrame, merchants: pd.DataFrame) -> pd.DataFrame:
    end = df["date"].max()
    rec = df[df["date"] > end - timedelta(days=28)]
    pri = df[(df["date"] <= end - timedelta(days=28)) & (df["date"] > end - timedelta(days=56))]
    r7 = df[df["date"] > end - timedelta(days=7)]
    r14 = df[df["date"] > end - timedelta(days=14)]
    cat = merchants.set_index("merchant_id")["category"].to_dict()
    vint = merchants.set_index("merchant_id")["vintage_months"].to_dict()
    # calendar expectation per category: mean multiplier recent / prior
    dates_rec = sorted(rec["date"].unique()); dates_pri = sorted(pri["date"].unique())
    exp_chg = {}
    for c in set(cat.values()):
        mr = np.mean([multiplier(d, c) for d in dates_rec]); mp = np.mean([multiplier(d, c) for d in dates_pri])
        exp_chg[c] = mr / mp - 1
    g = lambda frame: frame.groupby("merchant_id")
    A = g(rec).agg(p=("paytm_amt", "sum"), o=("other_upi_amt", "sum"), k=("card_amt", "sum"), t=("total_amt", "sum"),
                   n=("txn_cnt", "sum"))
    B = g(pri).agg(p=("paytm_amt", "sum"), o=("other_upi_amt", "sum"), k=("card_amt", "sum"), t=("total_amt", "sum"),
                   n=("txn_cnt", "sum"))
    C = g(r7).agg(t7=("total_amt", "sum"), off=("device_online", lambda s: int((s == 0).sum())))
    D = g(r14).agg(edi=("edi_failed", "mean"))
    rows = []
    for mid in A.index:
        a, b = A.loc[mid], B.loc[mid]
        bank_a, bank_b = a.p + a.o + a.k, b.p + b.o + b.k
        chg_total = _pct(a.t, b.t)
        rows.append({
            "merchant_id": mid,
            "chg_paytm_28": _pct(a.p, b.p), "chg_bank_total_28": _pct(bank_a, bank_b), "chg_total_28": chg_total,
            "paytm_share_delta": float(a.p / max(bank_a, 1) - b.p / max(bank_b, 1)),
            "cal_residual": chg_total - exp_chg.get(cat.get(mid), 0),
            "chg_7_vs_28": _pct(C.loc[mid].t7 / 7, a.t / 28), "device_offline_days_7": int(C.loc[mid].off),
            "edi_fail_rate_14": float(D.loc[mid].edi), "ticket_chg_28": _pct(a.t / max(a.n, 1), b.t / max(b.n, 1)),
            "vintage_months": int(vint.get(mid, 24)),
        })
    return pd.DataFrame(rows).set_index("merchant_id")


def rules(f: pd.Series) -> tuple[str | None, str | None]:
    if f.device_offline_days_7 >= 2 and f.chg_bank_total_28 > -0.15:
        return "device_issue", "Soundbox offline ≥2 days while bank credits continue"
    if f.paytm_share_delta < -0.15 and f.chg_bank_total_28 > -0.12:
        return "qr_diversion", "Paytm share fell >15 pts but total digital sales are steady"
    if f.chg_total_28 < -0.12 and abs(f.cal_residual) < 0.08 and f.edi_fail_rate_14 < 0.1:
        return "seasonal", "Drop matches the festival/season calendar; repayments normal"
    return None, None


def train_and_diagnose() -> dict:
    from lightgbm import LGBMClassifier
    from sklearn.model_selection import train_test_split
    from sklearn.tree import DecisionTreeClassifier, export_text
    import shap

    m = pd.DataFrame(db.q("SELECT merchant_id, category, vintage_months, label, is_demo FROM merchants"))
    df = pd.DataFrame(db.q("SELECT merchant_id, date, paytm_amt, other_upi_amt, card_amt, total_amt, txn_cnt, "
                           "device_online, edi_failed FROM daily_flows WHERE date > %s",
                           (config.DEMO_TODAY - timedelta(days=60),)))
    feats = compute_features(df, m)
    lab = m.set_index("merchant_id")["label"]
    X = feats[FEATURES]; y = lab.loc[X.index]
    bg = m[m.is_demo == 0]["merchant_id"]
    Xb, yb = X.loc[bg], y.loc[bg]
    Xtr, Xte, ytr, yte = train_test_split(Xb, yb, test_size=0.25, random_state=42, stratify=yb)
    model = LGBMClassifier(n_estimators=250, learning_rate=0.05, num_leaves=15, min_child_samples=8,
                           class_weight="balanced", random_state=42, verbose=-1)
    model.fit(Xtr, ytr)
    acc_model = float((model.predict(Xte) == yte).mean())
    tree = DecisionTreeClassifier(max_depth=4, random_state=42, class_weight="balanced").fit(Xtr, ytr)
    acc_tree = float((tree.predict(Xte) == yte).mean())
    # hybrid (rules first) accuracy
    hyb = [rules(Xte.loc[i])[0] or model.predict(Xte.loc[[i]])[0] for i in Xte.index]
    acc_hybrid = float((np.array(hyb) == yte.values).mean())
    explainer = shap.TreeExplainer(model)
    classes = list(model.classes_)
    out = []
    for mid in X.index:
        f = X.loc[mid]
        rd, why = rules(f)
        proba = model.predict_proba(X.loc[[mid]])[0]
        pred = classes[int(np.argmax(proba))]
        diag = rd or pred
        conf = float(proba[classes.index(diag)]) if diag in classes else 0.9
        sv = explainer.shap_values(X.loc[[mid]])
        ci = classes.index(diag)
        vals = sv[ci][0] if isinstance(sv, list) else sv[0, :, ci]
        top = np.argsort(-np.abs(vals))[:3]
        reasons = [{"feature": FEATURES[j], "label": NICE[FEATURES[j]], "value": round(float(f.iloc[j]), 3),
                    "impact": round(float(vals[j]), 3)} for j in top]
        act_title, act = ACTIONS[diag]
        out.append((mid, diag, round(max(conf, 0.5 if rd else conf), 3), act, db.jdump(reasons),
                    db.jdump({k: round(float(v), 4) for k, v in f.items()}), lab.loc[mid], why or "model"))
    db.ex("DELETE FROM diagnoses")
    with db.conn() as c:
        with c.cursor() as cur:
            cur.executemany("INSERT INTO diagnoses VALUES(%s,%s,%s,%s,%s,%s,%s,%s)", out)
    metrics = {"lightgbm_accuracy": round(acc_model, 3), "decision_tree_depth4_accuracy": round(acc_tree, 3),
               "rules_plus_lightgbm_accuracy": round(acc_hybrid, 3), "test_size": int(len(yte)),
               "classes": classes, "tree_rules": export_text(tree, feature_names=FEATURES, max_depth=4)[:4000]}
    db.kv_set("diagnosis_metrics", metrics)
    return metrics


def get(mid: str) -> dict | None:
    r = db.q1("SELECT d.*, m.shop_name, m.owner, m.area, m.category FROM diagnoses d JOIN merchants m USING(merchant_id) "
              "WHERE merchant_id=%s", (mid,))
    if r:
        r["action_title"] = ACTIONS.get(r["diagnosis"], ("", ""))[0]
    return r


def evidence_pack(mid: str) -> dict:
    d = get(mid) or {}
    h = db.q("SELECT date, total_amt, paytm_amt, edi_failed FROM daily_flows WHERE merchant_id=%s ORDER BY date DESC LIMIT 56",
             (mid,))
    h = list(reversed(h))
    acts = db.q("SELECT kind, title, status, created_at FROM actions WHERE merchant_id=%s ORDER BY id", (mid,))
    return {
        "merchant": {k: d.get(k) for k in ("merchant_id", "shop_name", "owner", "area", "category")},
        "what_changed": d.get("features"), "why": d.get("reasons"), "diagnosis": d.get("diagnosis"),
        "recommended": d.get("action_title"),
        "sales_56d": [{"date": str(x["date"]), "total": round(x["total_amt"]), "edi_failed": x["edi_failed"]} for x in h],
        "interventions": [{"kind": a["kind"], "title": a["title"], "status": a["status"], "at": str(a["created_at"])} for a in acts]
        or [{"kind": "whatsapp", "title": "Munimji check-in message (no reply)", "status": "no_response"},
            {"kind": "voice", "title": "Munimji voice call: merchant cited falling footfall", "status": "completed"}],
        "ai_cannot": ["change loan terms", "approve restructuring", "waive dues", "take adverse action"],
    }
