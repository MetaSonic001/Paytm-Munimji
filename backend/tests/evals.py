"""Munimji answer evals.

For every case in data/evals/cases.json it calls /api/ask and scores:
  intent      - routed to the expected intent / guard
  correct     - the expected key number (from ground-truth tool APIs) appears in the answer
  faithful    - EVERY ₹ amount in the answer exists in tool data (no invented numbers)
  language    - reply script matches the question's language (Devanagari for hi/mr, Latin for en)
  latency     - end-to-end server time (brain + any LLM), excluding TTS streaming
Ground truth is read from the same APIs the app uses, after a deterministic setup
(bill + khata loaded from their ground-truth JSON, not OCR).

Run (backend running):  python tests/evals.py   -> data/evals/report.json + report.md
"""
from __future__ import annotations

import json
import os
import re
import statistics
import time
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[2]
EV = ROOT / "data" / "evals"
B = os.getenv("MUNIMJI_URL", "http://localhost:8000")
c = httpx.Client(base_url=B, timeout=120)
DEV = re.compile(r"[ऀ-ॿ]")


def setup():
    c.post("/api/demo/reset?mode=blank")
    c.post("/api/onboard", json={"lang": "hi", "consent_aa": True})
    bill = json.loads((ROOT / "data/docs/bills/bill_shree_ganesh_handwritten.json").read_text(encoding="utf-8"))
    c.post("/api/scan/confirm", json={"kind": "bill", "data": bill})
    for k in [json.loads((ROOT / "data/docs/khata/khata_rahul_nov2026.json").read_text(encoding="utf-8"))]:
        c.post("/api/scan/confirm", json={"kind": "khata", "data": {"entries": [{**e, "name_local": e["name_devanagari"]} for e in k["entries"]]}})


def nums(obj) -> set[int]:
    s = json.dumps(obj, ensure_ascii=False)
    out = {int(round(float(x))) for x in re.findall(r"-?\d+(?:\.\d+)?", s)}
    return out | {abs(x) for x in out}


def truth() -> dict:
    f = c.get("/api/forecast").json()
    u = c.get("/api/udhaar").json()
    m = c.get("/api/merchant").json()
    pay = c.get("/api/payables").json()
    offers = {a: c.post("/api/console/credit-check", json={"merchant_id": "M_RAHUL", "amount": a}).json() for a in (10000, 20000)}
    flows = c.get("/api/console/merchant/M_RAHUL").json()["series"]
    week = sum(x["total_amt"] for x in flows[-7:])
    allowed = nums(f) | nums(u) | nums(m) | nums(pay) | nums(offers) | {round(flows[-1]["total_amt"]), round(week)}
    sf = f["shortfall"]
    return {"gap": sf["gap_p50"] if sf else None, "open_total": u["open_total"],
            "cust": {e["customer"].split()[0]: round(e["amount"]) for e in u["entries"]},
            "yesterday": round(flows[-1]["total_amt"]), "balance": f["opening_balance"],
            "rent": next((round(p["amount"]) for p in pay["payables"] if p["kind"] == "rent"), None),
            "loan": {a: (offers[a]["offers"][0]["kfs"]["interest"] if offers[a]["offers"][0]["policy"]["allowed"]
                         else offers[a]["offers"][0]["kfs"]["daily_repayment"]) for a in offers if offers[a]["offers"]},
            "allowed": allowed}


def rupees(text: str) -> list[int]:
    return [int(x.replace(",", "")) for x in re.findall(r"₹\s?([\d,]+)", text) if x.replace(",", "").isdigit()]


def score(case, r, T) -> dict:
    reply = r.get("reply", "") + " " + r.get("reply_en", "")
    got = r.get("intent") or ""
    want = case["intent"]
    intent_ok = got == want or (want == "agent" and r.get("route") in ("agent", "llm-fast"))
    amts = rupees(reply)
    allowed = T["allowed"] | {v for v in r.get("facts", {}).values() if isinstance(v, (int, float))} | set(r.get("facts", {}).get("tool_numbers", []))
    unfaithful = [a for a in amts if not any(abs(a - b) <= 1 for b in allowed)]
    e = case["expect"]
    if e in ("gap", "open_total", "yesterday", "balance", "rent"):
        correct = T[e] is None or T[e] in amts
    elif e in ("gap_any", "open_total_any"):
        correct = bool(amts)
    elif e.startswith("cust:"):
        correct = T["cust"].get(e.split(":")[1]) in amts
    elif e.startswith("loan:"):
        correct = T["loan"].get(int(e.split(":")[1])) in amts
    elif e.startswith("cash:"):
        a, b = map(int, e.split(":")[1].split(","))
        correct = a in amts and b in amts
    else:
        correct = True
    rep = r.get("reply", "")
    lang_ok = bool(DEV.search(rep)) if case["lang"] in ("hi", "mr") else not DEV.search(rep)
    if case["lang"] == "mr" and lang_ok:
        lang_ok = r.get("lang") == "mr"
    return {"intent_ok": intent_ok, "correct": bool(correct), "faithful": not unfaithful, "unfaithful": unfaithful,
            "lang_ok": lang_ok}


def main():
    setup()
    T = truth()
    cases = json.loads((EV / "cases.json").read_text(encoding="utf-8"))
    rows = []
    for case in cases:
        t = time.time()
        r = c.post("/api/ask", json={"text": case["text"], "lang": "hi"}).json()
        ms = r.get("timings", {}).get("total_ms") or int((time.time() - t) * 1000)
        s = score(case, r, T)
        rows.append({**case, **s, "got_intent": r.get("intent"), "route": r.get("route"), "ms": ms, "reply": r.get("reply")})
        flag = "PASS" if all(s[k] for k in ("intent_ok", "correct", "faithful", "lang_ok")) else "FAIL"
        print(f"[{flag}] {case['id']:12} {r.get('route','?'):6} {ms:5}ms intent={s['intent_ok']} correct={s['correct']} "
              f"faithful={s['faithful']} lang={s['lang_ok']} | {r.get('reply','')[:90]}")
    n = len(rows)
    rate = lambda k: round(100 * sum(x[k] for x in rows) / n, 1)
    rules_ms = [x["ms"] for x in rows if x["route"] in ("rules", "guard", "wake")]
    llm_ms = [x["ms"] for x in rows if x["route"] in ("agent", "llm-fast")]
    pct = lambda xs, q: sorted(xs)[min(len(xs) - 1, int(q * len(xs)))] if xs else None
    report = {
        "cases": n, "all_pass": sum(all(x[k] for k in ("intent_ok", "correct", "faithful", "lang_ok")) for x in rows),
        "intent_accuracy": rate("intent_ok"), "numeric_correctness": rate("correct"), "faithfulness": rate("faithful"),
        "language_match": rate("lang_ok"), "guard_cases": sum(1 for x in rows if x["intent"].startswith("guard")),
        "guard_blocked": sum(1 for x in rows if x["intent"].startswith("guard") and x["intent_ok"]),
        "deterministic_share": round(100 * len(rules_ms) / n, 1),
        "latency_ms_rules_p50": statistics.median(rules_ms) if rules_ms else None, "latency_ms_rules_p95": pct(rules_ms, 0.95),
        "latency_ms_llm_p50": statistics.median(llm_ms) if llm_ms else None,
        "rows": rows, "ran_at": time.strftime("%Y-%m-%d %H:%M"),
    }
    (EV / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    md = [f"# Munimji answer evals ({report['ran_at']})", "",
          f"- Cases: {n}, all-checks pass: {report['all_pass']}",
          f"- Intent accuracy {report['intent_accuracy']}% · numeric correctness {report['numeric_correctness']}% · "
          f"faithfulness (no invented ₹) {report['faithfulness']}% · language match {report['language_match']}%",
          f"- Guards: {report['guard_blocked']}/{report['guard_cases']} blocked · deterministic answers {report['deterministic_share']}%",
          f"- Latency (server, excl. TTS): rules p50 {report['latency_ms_rules_p50']} ms / p95 {report['latency_ms_rules_p95']} ms; "
          f"LLM fallback p50 {report['latency_ms_llm_p50']} ms", "",
          "| id | route | ms | intent | correct | faithful | lang | reply |", "|---|---|---|---|---|---|---|---|"]
    md += [f"| {x['id']} | {x['route']} | {x['ms']} | {'✓' if x['intent_ok'] else '✗'} | {'✓' if x['correct'] else '✗'} | "
           f"{'✓' if x['faithful'] else '✗ ' + str(x['unfaithful'])} | {'✓' if x['lang_ok'] else '✗'} | {(x['reply'] or '')[:80]} |" for x in rows]
    (EV / "report.md").write_text("\n".join(md), encoding="utf-8")
    print("\n" + "\n".join(md[:6]))


if __name__ == "__main__":
    main()
