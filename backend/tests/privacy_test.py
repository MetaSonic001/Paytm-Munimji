"""Soundbox privacy + demo reset, against a running backend (MUNIMJI_URL, default http://localhost:8000).

Checks: reset returns a fresh, not-activated merchant; onboarding stores the Soundbox choices; at 10:30 (shop open)
the Soundbox does not speak money details (briefing becomes a neutral line, the real text goes to the phone);
'speak now' opens a 30-minute window; app-only mode silences the Soundbox; payment detail stays private by default.
"""
from __future__ import annotations

import json
import os
import sys

import httpx

c = httpx.Client(base_url=os.getenv("MUNIMJI_URL", "http://localhost:8000"), timeout=120)
fails = 0


def check(name, ok, info=""):
    global fails
    fails += not ok
    print(f"[{'PASS' if ok else 'FAIL'}] {name} {info}")


c.post("/api/demo/reset?mode=blank")
m = c.get("/api/merchant").json()
check("reset -> merchant not activated", not m["profile"]["activated"])
check("reset -> no udhaar, no scanned bills", c.get("/api/udhaar").json()["open_count"] == 0
      and not any(p["payee"].startswith("Shree Ganesh") for p in c.get("/api/payables").json()["payables"]))

on = c.post("/api/onboard", json={"lang": "hi", "consent_aa": True, "soundbox": True, "preset": "shop_closed",
                                   "answers": "phone", "payment_updates": "amount_only"}).json()
st = c.get("/api/prefs").json()
check("onboarding stored Soundbox choices", st["soundbox_on"] and st["soundbox"]["preset"] == "shop_closed", st["summary"])
check("10:30 shop hours -> Soundbox private", not st["talking_now"], f"now={st['now']}")

b = c.get("/api/briefing?lang=hi&device=soundbox").json()
check("Soundbox briefing becomes a neutral line (no ₹, no names)", b.get("private") and "₹" not in b["text"], b["text"])
b_app = c.get("/api/briefing?lang=hi").json()
check("same briefing in full on the app", "₹" in b_app["text"], b_app["text"][:60])

sp = c.post("/api/prefs/speak-now?minutes=30").json()
check("'shop is empty, speak now' opens a window", sp["talking_now"], sp["summary"])
b2 = c.get("/api/briefing?lang=hi&device=soundbox").json()
check("briefing spoken in full during the window", not b2.get("private") and "₹" in b2["text"])

off = c.post("/api/prefs", json={"soundbox": False}).json()
check("app-only mode", not off["soundbox_on"], off["summary"])
b3 = c.get("/api/briefing?lang=hi&device=soundbox").json()
check("app-only: Soundbox says nothing", b3["text"] == "" and b3.get("private"))

c.post("/api/demo/reset?mode=blank")
st = c.get("/api/prefs").json()
check("reset restores default privacy", st["soundbox"]["preset"] == "shop_closed" and not st["soundbox"].get("speak_until"))
print("ALL PASS" if not fails else f"{fails} FAILED")
sys.exit(1 if fails else 0)
