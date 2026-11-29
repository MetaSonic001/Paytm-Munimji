"""The exact stage demo, scripted: plan what-ifs, udhaar-only approval, payments shrinking the gap live,
voice what-ifs, and the stale-bank failure mode. Run with the backend up."""
import json
import os
import sys
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[2]
c = httpx.Client(base_url=os.getenv("MUNIMJI_URL", "http://localhost:8000"), timeout=120)
ok = True


def check(name, cond, info=""):
    global ok
    ok &= bool(cond)
    print(f"[{'PASS' if cond else 'FAIL'}] {name} {info}")


def ask(q):
    r = c.post("/api/ask", json={"text": q, "lang": "hi"}).json()
    print(f"   Q: {q}\n   A ({r['route']}/{r['intent']}, {r['timings']['total_ms']} ms): {r['reply']}")
    return r


c.post("/api/demo/reset?mode=blank")
c.post("/api/onboard", json={"lang": "hi", "consent_aa": True})
bill = json.loads((ROOT / "data/docs/bills/bill_shree_ganesh_handwritten.json").read_text(encoding="utf-8"))
c.post("/api/scan/confirm", json={"kind": "bill", "data": bill})
k = json.loads((ROOT / "data/docs/khata/khata_rahul_nov2026.json").read_text(encoding="utf-8"))
c.post("/api/scan/confirm", json={"kind": "khata", "data": {"entries": [{**e, "name_local": e["name_devanagari"]} for e in k["entries"]]}})

f = c.get("/api/forecast").json()
gap0 = f["shortfall"]["gap_p50"]
check("shortfall before plan", gap0 > 0, f"{f['shortfall']['weekday']} gap ₹{gap0}")

p = c.post("/api/plan").json()
plan = p["plan"]
for o in plan["options"]:
    print("   option:", o["kind"], "|", o.get("impact"))
print("   narrative:", plan["narrative"]["hi"])
check("plan has what-if numbers", all("impact" in o for o in plan["options"] if not o["credit"]))
ud = [o["action_id"] for o in plan["options"] if o["kind"] == "collect_udhaar"]
r = c.post("/api/plan/approve", json={"thread_id": p["thread_id"], "action_ids": ud}).json()
after = r["verify"]["shortfall_after"]
check("udhaar-only approval keeps the gap (money not in yet)", after and after["gap_likely"] == gap0, f"gap still ₹{after and after['gap_likely']}")

sent = [e for e in c.get("/api/console/trace?limit=200").json()["events"] if e["type"] == "links_sent"][0]["payload"]["sent"]
last = gap0
for s in sent[:3]:
    pr = c.post(f"/api/pay/{s['link_id']}").json()
    check(f"payment {s['customer']} ₹{s['amount']} shrinks gap", pr["gap_after"] < last or pr["gap_after"] == 0,
          f"₹{pr['gap_before']} → ₹{pr['gap_after']}")
    last = pr["gap_after"]

print("\n-- voice what-ifs --")
a = ask("Agar Arif aur Priya ne paise de diye to Thursday kaisa rahega?")
check("what-if by names", a["intent"] == "what_if" and "gap_after" in a["facts"])
a = ask("Aur agar supplier ko aadha Saturday ko dun to?")
check("what-if with supplier deferral", a["intent"] == "what_if" and "balance_after_deferred_payment" in a["facts"])
a = ask("What if all my udhaar comes in?")
check("what-if english", a["intent"] == "what_if")

print("\n-- failure mode: stale bank data --")
c.post("/api/demo/stale-bank?hours=50")
a = ask("guruvaar ko kitna kam padega?")
check("stale data -> asks to refresh/confirm", a.get("needs_confirmation") and "50" in a["reply"])
o = c.post("/api/console/credit-check", json={"merchant_id": "M_RAHUL", "amount": 10000}).json()
check("stale data -> no loan offered", all(not x["policy"]["allowed"] for x in o["offers"]), o["offers"][0]["policy"]["reasons"][0])
c.post("/api/aa/refresh")
a = ask("guruvaar ko kitna kam padega?")
check("after refresh -> normal answer", not a.get("needs_confirmation"))

print("\nALL PASS" if ok else "\nSOME FAILED")
sys.exit(0 if ok else 1)
