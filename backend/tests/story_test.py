"""Default demo story + shop hours + Len-Den + phone calls (MUNIMJI_URL, default http://localhost:8000).

Checks: reset loads the story (Munimji off, nothing visible yet; bill + khata page 1 + Arif's 4-day-old link recorded);
activation with shop hours sets Soundbox 'Munimji time' from those hours and shows Thursday's gap at once;
Arif's follow-up call is allowed WITHOUT the demo override (the link really is 4 days old); Len-Den adds a bill and an
udhaar entry by hand; 'aaj kitni bikri' uses today's live sales; a call on the phone channel; one real audio turn
(our own TTS speech -> Whisper -> agent -> reply); blank reset is empty. Uses ~1 LLM turn. Leaves the story loaded.
"""
from __future__ import annotations

import os
import sys

import httpx

sys.stdout.reconfigure(encoding="utf-8")
c = httpx.Client(base_url=os.getenv("MUNIMJI_URL", "http://localhost:8000"), timeout=180)
fails = 0


def check(name, ok, info=""):
    global fails
    fails += not ok
    print(f"[{'PASS' if ok else 'FAIL'}] {name} {info}")


r = c.post("/api/demo/reset").json()
check("reset loads the demo story by default", r.get("mode") == "story" and r["story"]["udhaar_customers"] == 5)
m = c.get("/api/merchant").json()
check("story starts with Munimji OFF (the 'why switch it on' moment)", not m["profile"]["activated"])
check("before activation Paytm sees no forecast", c.get("/api/forecast").json().get("shortfall") is None)

o = c.post("/api/onboard", json={"lang": "hi", "consent_aa": True, "open_time": "07:30", "close_time": "21:30"}).json()
tt = o["privacy"]["soundbox"]["talk_times"] if "soundbox" in o["privacy"] else []
check("shop hours set Munimji time: hour before opening, 90 min after closing", tt == [["06:30", "07:30"], ["21:30", "23:00"]], str(tt))
check("prefs return the shop hours", c.get("/api/prefs").json()["shop_hours"] == {"open": "07:30", "close": "21:30"})
bad = c.post("/api/prefs/hours", json={"open_time": "22:00", "close_time": "09:00"})
check("closing before opening is refused", bad.status_code == 422)
sf = c.get("/api/forecast").json()["shortfall"]
check("one tap: Thursday's gap appears at once", sf and sf["weekday"] == "Thu" and 11000 < sf["gap_p50"] < 12000 and sf["probability"] > 0.8,
      f"{sf and (sf['gap_p50'], sf['probability'])}")
u = {e["customer"]: e for e in c.get("/api/udhaar").json()["entries"]}
check("khata page 1 is recorded with corrected names", {"Ramesh Patil", "Sunil Jadhav", "Meena Shah", "Arif Khan", "Priya Nair"} <= set(u))
check("Arif's link (sent by Rahul 4 days ago) is still unpaid", u["Arif Khan"]["status"] == "link_sent")
ar = c.get("/api/wa/chats/arif-khan").json()
check("Arif's WhatsApp shows Rahul's old link and 'kar dunga'", any(x["kind"] == "link" and x["author"] == "Rahul" for x in ar["messages"]))
call = c.post("/api/calls", json={"kind": "customer_udhaar", "party_name": "Arif Khan", "ref": {"udhaar_id": u["Arif Khan"]["id"]}, "approve": True}).json()
check("Arif's follow-up call is allowed without any demo override", call["status"] == "scheduled",
      "; ".join(x["detail"] for x in call["policy"]["checks"] if not x["ok"]))
c.post(f"/api/calls/{call['id']}/end")

b = c.post("/api/payables/add", json={"payee": "Gas agency", "amount": 1100, "due_date": "2026-11-30", "kind": "utility"}).json()
gas = [p for p in b["payables"]["payables"] if p["payee"] == "Gas agency"]
check("Len-Den: a bill typed by hand is added (utility = fixed date)", gas and not gas[0]["flexible"])
a = c.post("/api/udhaar/add", json={"customer": "Kavita", "amount": 400}).json()
check("Len-Den: udhaar typed by hand, name matched to the known customer", a["customer"] == "Kavita More")

t = c.post("/api/ask", json={"text": "aaj kitni bikri hui?", "lang": "hi"}).json()
check("'aaj kitni bikri' answers today's live sales, fast", "आज" in t["reply"] and t["timings"]["total_ms"] < 1500, f"{t['timings']['total_ms']} ms")
s = c.post("/api/ask", json={"text": "koi salah do", "lang": "hi"}).json()
check("'koi salah do' answers from rules (no LLM wait)", s["route"] == "rules" and s["timings"]["total_ms"] < 1500, f"{s['timings']['total_ms']} ms")

pc = c.post("/api/calls", json={"kind": "merchant_checkin", "channel": "phone"}).json()
check("a merchant call can ring Rahul's phone (app channel)", pc["channel"] == "phone" and pc["status"] == "scheduled")
v = c.post(f"/api/calls/{pc['id']}/start").json()
speech = c.get("/api/tts/stream", params={"text": "हाँ बोलिए, अभी फ़्री हूँ", "lang": "hi"}).content
r = c.post(f"/api/calls/{pc['id']}/turn", files={"file": ("turn.mp3", speech, "audio/mpeg")}, data={"lang": "hi"})
ok = r.status_code == 200 and r.json().get("heard") and r.json().get("say")
check("real audio turn: speech -> Whisper -> Munimji reply + audio", ok, (r.json().get("heard", "") + " -> " + (r.json().get("say") or "")[:60]) if r.status_code == 200 else r.text[:120])
c.post(f"/api/calls/{pc['id']}/end")

c.post("/api/demo/reset?mode=blank")
check("blank reset: nothing recorded", c.get("/api/udhaar").json()["open_count"] == 0)
c.post("/api/demo/reset")
print(f"\n{'ALL PASS' if not fails else f'{fails} FAILED'}")
sys.exit(1 if fails else 0)
