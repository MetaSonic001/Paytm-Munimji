"""Live demo day against a running backend (MUNIMJI_URL, default http://localhost:8000).

Every event must go through the same path as real life: ledger -> balance -> forecast -> app. Checks: morning sales
seeded on reset; a customer QR payment raises today's sales and money and shrinks the gap; Munimji sees other UPI
only after bank consent; a surprise expense and a rain alert make the gap bigger (worst day, not the first short day);
a wedding order needs a loan and the planner picks a product that fits; udhaar links can be sent with no gap and a
link payment lands in today's ledger. Leaves the demo merchant reset.
"""
from __future__ import annotations

import os
import sys
import time

import httpx

c = httpx.Client(base_url=os.getenv("MUNIMJI_URL", "http://localhost:8000"), timeout=180)
fails = 0


def check(name, ok, info=""):
    global fails
    fails += not ok
    print(f"[{'PASS' if ok else 'FAIL'}] {name} {info}")


def gap():
    sf = c.get("/api/forecast").json().get("shortfall")
    return sf["gap_p50"] if sf else 0, sf


def setup(bill=True, khata=True):
    c.post("/api/demo/reset?mode=blank")
    c.post("/api/onboard", json={"lang": "hi", "consent_aa": True})
    for kind, name, on in [("bill", "bill_shree_ganesh_handwritten", bill), ("khata", "khata_rahul_nov2026", khata)]:
        if on:
            r = c.post("/api/scan/sample", json={"kind": kind, "name": name}).json()
            c.post("/api/scan/confirm", json={"kind": kind, "data": r["data"]})


c.post("/api/demo/reset?mode=blank")
t0 = c.get("/api/live/today").json()
check("reset seeds this morning's sales (Paytm QR visible before activation)", t0["count"] > 0 and t0["by_channel"]["other"] is None,
      f"₹{t0['sales']} from {t0['count']} payments")
r = c.post("/api/live/qr-pay", json={"amount": 120, "app": "BHIM"}).json()
t1 = c.get("/api/live/today").json()
check("QR payment before activation still counts on Paytm's side", t1["sales"] == t0["sales"] + 120 and "gap_before" not in r)

setup()
t = c.get("/api/live/today").json()
check("after bank consent Munimji sees other UPI too", t["by_channel"]["other"] is not None)
check("live payments carry the shop clock (10:30 onwards)", all(x["time"] >= "08:00" and x["time"] <= "23:59" for x in t["txns"]))
g0, sf = gap()
m0 = c.get("/api/forecast").json()["opening_balance"]
r = c.post("/api/live/qr-pay", json={"amount": 500, "app": "PhonePe"}).json()
g1, _ = gap()
m1 = c.get("/api/forecast").json()["opening_balance"]
check("customer QR ₹500: money +500, Thursday gap shrinks", m1 == m0 + 500 and g1 < g0, f"gap {g0} -> {g1}")
check("txn reports the gap before/after", r["gap_before"] == g0 and r["gap_after"] == g1)

r = c.post("/api/scenario/expense").json()
check("surprise ₹6,500 expense raises the gap", r["gap_after"] > r["gap_before"], f"{r['gap_before']} -> {r['gap_after']}")
g_exp, _ = gap()
c.post("/api/scenario/rain")
g_rain, sf_rain = gap()
check("rain alert: headline is the worst day, so the gap only grows", g_rain >= g_exp, f"{g_exp} -> {g_rain} on {sf_rain['weekday']}")
f = c.get("/api/forecast").json()
check("rain alert shows on the forecast days", any(d.get("alert") for d in f["days"]))

setup()
c.post("/api/scenario/bulk_order")
g_bulk, sf_b = gap()
p = c.post("/api/plan").json()["plan"]
credit = [o for o in p["options"] if o["kind"] == "credit"]
check("wedding order creates a big gap that needs a loan", g_bulk > 30000 and credit, f"gap {g_bulk} {sf_b['weekday']}")
check("planner picks a loan product that fits the amount (not the 7-day one)", credit and "Stock-up" in credit[0]["title"],
      credit[0]["title"] if credit else "")
f = c.get("/api/forecast").json()
check("known order payment appears on its day", any(i["amount"] == 72000 for d in f["days"] for i in d.get("inflow_items", [])))

setup(bill=False)
g, _ = gap()
r = c.post("/api/udhaar/remind").json()
check("udhaar links can be sent with no shortfall", g == 0 and len(r["sent"]) == 5, f"sent {len(r['sent'])}")
r2 = c.post("/api/udhaar/remind").json()
check("second reminder the same day is held (3-day rule)", len(r2["sent"]) == 0)
pay = c.post("/api/scenario/pay_udhaar").json()
t = c.get("/api/live/today").json()
check("udhaar link payment lands in today's ledger", t["collected_udhaar"] == pay["amount"], pay.get("customer", ""))

c.post("/api/scenario/rush")
time.sleep(23)
t2 = c.get("/api/live/today").json()
check("morning rush: 8 more Paytm QR payments", t2["count"] == t["count"] + 8)
c.post("/api/demo/reset?mode=blank")
print("ALL PASS" if not fails else f"{fails} FAILED")
sys.exit(1 if fails else 0)
