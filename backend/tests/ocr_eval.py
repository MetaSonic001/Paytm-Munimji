"""OCR accuracy on the real photos in data/docs (2 khata pages, 3 bills), scored against their ground-truth JSON.

    python tests/ocr_eval.py            (backend must be running; MUNIMJI_URL to target another port)
Waits between scans: the Groq vision model allows ~1,000 output tokens/min (about 2 scans/min). Cached scans are instant.
"""
from __future__ import annotations

import json
import os
import sys
import time
from difflib import SequenceMatcher
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[2]
B = os.getenv("MUNIMJI_URL", "http://localhost:8000")
c = httpx.Client(base_url=B, timeout=180)
sim = lambda a, b: SequenceMatcher(None, (a or "").lower(), (b or "").lower()).ratio()


def khata(name: str) -> dict:
    gt = json.loads((ROOT / f"data/docs/khata/{name}.json").read_text(encoding="utf-8"))
    r = c.post("/api/scan/sample", json={"kind": "khata", "name": name}).json()
    got = r["data"]["entries"]
    rows = []
    for g in gt["entries"]:
        m = max(got, key=lambda e: (e["amount"] == g["amount"]) * 2 + sim(e["name"], g["name"]), default=None)
        rows.append({"truth": f'{g["name"]} {g["amount"]} {g["type"]}', "read": f'{m["name"]} {m["amount"]} {m["type"]}' if m else "-",
                     "amount_ok": bool(m and m["amount"] == g["amount"]), "type_ok": bool(m and m["type"] == g["type"]),
                     "name_ok": bool(m and m["name"] == g["name"]), "flagged": bool(m and (m.get("needs_review") or not m.get("name_matched")))})
    open_ok = r["data"]["open_total"] == gt["balance_written"]
    return {"doc": name, "method": r["method"], "ms": r["ocr_ms"] + r["structure_ms"], "rows": rows,
            "amounts": f'{sum(x["amount_ok"] for x in rows)}/{len(rows)}', "paid_rows": f'{sum(x["type_ok"] for x in rows)}/{len(rows)}',
            "names": f'{sum(x["name_ok"] for x in rows)}/{len(rows)}',
            "wrong_names_not_flagged": [x["read"] for x in rows if not x["name_ok"] and not x["flagged"]],
            "open_total": f'{r["data"]["open_total"]} vs written {gt["balance_written"]}', "open_total_ok": open_ok,
            "extra_rows": len(got) - len(gt["entries"])}


def bill(name: str) -> dict:
    gt = json.loads((ROOT / f"data/docs/bills/{name}.json").read_text(encoding="utf-8"))
    r = c.post("/api/scan/sample", json={"kind": "bill", "name": name}).json()
    d = r["data"]
    items = d.get("items") or []
    item_ok = sum(any(abs(float(i.get("amount") or 0) - g["amount"]) < 1 for i in items) for g in gt["items"])
    ck = d.get("checks") or {}
    out = {"doc": name, "method": r["method"], "ms": r["ocr_ms"] + r["structure_ms"],
           "supplier": f'{d.get("supplier")} ({sim(d.get("supplier"), gt["supplier"]):.2f})', "supplier_ok": sim(d.get("supplier"), gt["supplier"]) > 0.85,
           "total_ok": d.get("amount") == gt["amount"], "due_ok": d.get("due_date") == gt["due_date"] or (gt["due_date"] is None and d.get("due_date_assumed")),
           "due": f'{d.get("due_date")} assumed={d.get("due_date_assumed")}', "items": f"{item_ok}/{len(gt['items'])}",
           "invoice_no_ok": (d.get("invoice_no") or None) == gt["invoice_no"], "checks": ck}
    if "expected_error" in gt:
        out["error_caught"] = gt["expected_error"]["item"].split()[0].lower() in " ".join(map(str, ck.get("bad_lines") or [])).lower()
    else:
        out["no_false_alarm"] = bool(ck.get("lines_ok") and ck.get("sum_matches_total"))
    return out


if __name__ == "__main__":
    docs = [("bill", "bill_shree_ganesh_handwritten"), ("khata", "khata_rahul_nov2026"), ("bill", "bill_om_sai_dairy"),
            ("khata", "khata_rahul_nov2026_page2"), ("bill", "bill_jai_bhavani_traders")]
    only = sys.argv[1:]
    res = []
    for i, (k, n) in enumerate(docs):
        if only and n not in only:
            continue
        t = time.time()
        res.append(bill(n) if k == "bill" else khata(n))
        print(json.dumps(res[-1], ensure_ascii=False, indent=1))
        if time.time() - t > 2 and i < len(docs) - 1:
            time.sleep(32)          # stay under the vision model's per-minute token limit
    (ROOT / "data/evals/ocr_report.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
