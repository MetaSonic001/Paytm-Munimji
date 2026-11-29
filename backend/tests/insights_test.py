"""Hisaab + Salah (/api/insights) against a running backend (MUNIMJI_URL, default http://localhost:8000).

Checks that every number shown in the app's insights equals its source: forecast gap, udhaar total, payables,
sales series sums; that hidden channels stay hidden before consent; and that suggestions carry a valid action.
Leaves the demo merchant reset.
"""
from __future__ import annotations

import os
import sys

import httpx

c = httpx.Client(base_url=os.getenv("MUNIMJI_URL", "http://localhost:8000"), timeout=180)
fails = 0


def check(name, ok, info=""):
    global fails
    fails += not ok
    print(f"[{'PASS' if ok else 'FAIL'}] {name} {info}")


ROUTES = {"/munimji", "/hisaab", "/bolo", "/udhaar"}
c.post("/api/demo/reset?mode=blank")
i = c.get("/api/insights").json()
check("before consent: only Paytm QR visible", all(d["other"] is None and d["cash"] is None for d in i["series"]))
check("before consent: totals = Paytm", all(d["total"] == d["paytm"] for d in i["series"]))
# Before activation Munimji has no right to bank / cash / payables: everything Munimji-only is locked
f0 = c.get("/api/forecast").json()
check("before activation: forecast locked, no bank or cash numbers", f0.get("locked") and f0["bank_balance"] is None and f0["days"] == [])
check("before activation: no tips, no payables", i["suggestions"] == [] and i["upcoming"] == [] and i["daily_edi"] == 0)
check("before activation: plan refused", c.post("/api/plan").status_code == 409)
a = c.post("/api/ask", json={"text": "guruvaar ko kitna kam padega?", "lang": "hi"}).json()
check("before activation: voice says switch Munimji on", a.get("intent") == "inactive" and "₹" not in a["reply"], a["reply"][:50])
sb = c.get("/api/briefing?lang=hi&device=soundbox").json()
check("before activation: Soundbox stays silent", sb["text"] == "")
ex = c.get("/api/explain?screen=udhaar&lang=hi").json()
check("before activation: Suniye on Munimji screens asks to activate", "चालू" in ex["text"] and "₹" not in ex["text"])
exh = c.get("/api/explain?screen=hisaab&lang=en").json()
check("before activation: Suniye on Hisaab reads Paytm QR sales only", "Paytm QR" in exh["text"] and "to pay" not in exh["text"], exh["text"][:60])

c.post("/api/onboard", json={"lang": "hi", "consent_aa": True})
for kind, name in [("bill", "bill_shree_ganesh_handwritten"), ("khata", "khata_rahul_nov2026")]:
    r = c.post("/api/scan/sample", json={"kind": kind, "name": name}).json()
    c.post("/api/scan/confirm", json={"kind": kind, "data": r["data"]})
i = c.get("/api/insights").json()
f = c.get("/api/forecast").json()
u = c.get("/api/udhaar").json()
check("after consent: other UPI + card visible", all(d["other"] is not None for d in i["series"]))
check("week KPI = sum of last 7 days", i["kpis"]["week"] == round(sum(d["total"] for d in i["series"][-7:])))
check("weekday chart has 7 days", len(i["weekday_avg"]) == 7)
s = {x["id"]: x for x in i["suggestions"]}
check("gap tip matches forecast", "gap" in s and f"{f['shortfall']['gap_p50']:,}" in s["gap"]["title"], s.get("gap", {}).get("title"))
check("udhaar tip matches open total", "udhaar" in s and f"{u['open_total']:,}" in s["udhaar"]["title"], s.get("udhaar", {}).get("title"))
check("payables due within 14 days", all(p["due_date"] <= "2026-12-12" for p in i["upcoming"])
      and i["upcoming_total"] == sum(p["amount"] for p in i["upcoming"]))
check("every tip has a valid action", all(x["cta"]["route"] in ROUTES for x in i["suggestions"]), [x["id"] for x in i["suggestions"]])
check("bill scan shows in payments due", any(p["source"] == "bill_scan" for p in i["upcoming"]))
check("every tip has Hindi and Marathi text", all(x["title_l"]["hi"] and x["body_l"]["mr"] for x in i["suggestions"]))

# "Suniye": each screen read aloud, in each language, using the same numbers the screen shows
gap, owed = f"{f['shortfall']['gap_p50']:,}", f"{u['open_total']:,}"
for lang in ("hi", "mr", "en"):
    h = c.get(f"/api/explain?screen=home&lang={lang}").json()
    check(f"Suniye home ({lang}) speaks the gap and udhaar", gap in h["text"] and owed in h["text"] and h["audio_url"].startswith("/api/tts/stream"), h["text"][:70])
    d = c.get(f"/api/explain?screen=day&lang={lang}&day={f['shortfall']['date']}").json()
    check(f"Suniye day ({lang}) names the big payment", "28,214" in d["text"], d["text"][:70])
    for sc in ("munimji", "hisaab", "udhaar", "salah"):
        r = c.get(f"/api/explain?screen={sc}&lang={lang}").json()
        check(f"Suniye {sc} ({lang})", len(r["text"]) > 40 and "₹" in r["text"])
check("English line never carries the Devanagari name", "राहुल" not in c.get("/api/explain?screen=home&lang=hi").json()["text_en"])
check("language choice is saved", c.post("/api/prefs/lang?lang=mr").json()["lang"] == "mr"
      and c.get("/api/merchant").json()["profile"]["lang"] == "mr")
check("bad language refused", c.post("/api/prefs/lang?lang=xx").status_code == 400)
c.post("/api/demo/reset?mode=blank")
check("reset restores Hindi", c.get("/api/merchant").json()["profile"]["lang"] == "hi")
print("ALL PASS" if not fails else f"{fails} FAILED")
sys.exit(1 if fails else 0)
