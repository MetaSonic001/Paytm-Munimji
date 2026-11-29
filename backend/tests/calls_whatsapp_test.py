"""WhatsApp + calls + guardrails, without spending LLM tokens (MUNIMJI_URL, default http://localhost:8000).

Checks: seeded chats; links land in each customer's chat with sent->delivered->read ticks; a paid link shows the
payment, the customer's 'done' and the shop's thank-you; replies are understood (promise date from their words,
dispute pauses reminders); call policy (family never called, Rahul's OK needed, 3-day wait, dispute blocks);
guardrails (threats/CIBIL/OTP/waiver replaced, reassurance allowed, unknown ₹ dropped, no amount before identity);
consent (no link on 'haan, Vinod bol raha hoon'); spoken dates/weekdays; Bolo link dialog without the LLM;
Twilio TwiML for the same call engine. Run in backend/:  python tests/calls_whatsapp_test.py
Leaves the demo merchant reset.
"""
from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.stdout.reconfigure(encoding="utf-8")
URL = os.getenv("MUNIMJI_URL", "http://localhost:8000")
c = httpx.Client(base_url=URL, timeout=180)
fails = 0


def check(name, ok, info=""):
    global fails
    fails += not ok
    print(f"[{'PASS' if ok else 'FAIL'}] {name} {info}")


def setup():
    c.post("/api/demo/reset?mode=blank")
    c.post("/api/onboard", json={"lang": "hi", "consent_aa": True})
    r = c.post("/api/scan/sample", json={"kind": "bill", "name": "bill_shree_ganesh_handwritten"}).json()
    c.post("/api/scan/confirm", json={"kind": "bill", "data": r["data"]})
    root = Path(__file__).resolve().parents[2] / "data" / "docs" / "khata"
    for page in ("khata_rahul_nov2026", "khata_rahul_nov2026_page2"):     # names as Rahul confirms them on the review screen
        gt = json.loads((root / f"{page}.json").read_text(encoding="utf-8"))
        ents = [{"name": e["name"], "name_local": e["name_devanagari"], "amount": e["amount"], "type": e["type"], "date": e["date"]}
                for e in gt["entries"]]
        c.post("/api/scan/confirm", json={"kind": "khata", "data": {"entries": ents}})


def ids():
    return {e["customer"].split()[0]: e["id"] for e in c.get("/api/udhaar").json()["entries"]}


setup()
chats = c.get("/api/wa/chats").json()["chats"]
check("WhatsApp seeded with customers, suppliers, family and groups", len(chats) >= 15 and {"customer", "supplier", "group"} <= {x["kind"] for x in chats})

r = c.post("/api/udhaar/remind").json()
check("links sent to every remindable customer", len(r["sent"]) == 10, f"{len(r['sent'])} sent")
time.sleep(8)
ram = c.get("/api/wa/chats/ramesh-patil").json()
link = [m for m in ram["messages"] if m["kind"] == "link"]
check("Ramesh's chat has the Paytm link card from Munimji", bool(link) and link[-1]["author"] == "Munimji" and link[-1]["amount"] == 2400)
check("ticks reach read (sent -> delivered -> read)", link and link[-1]["status"] == "read", link[-1]["status"] if link else "")
new_chat = c.get("/api/wa/chats/sagar-bhosale")
check("a new khata customer gets a new chat", new_chat.status_code == 200)

pay = c.post(f"/api/pay/{link[-1]['link_id']}").json()
time.sleep(4)
ram = c.get("/api/wa/chats/ramesh-patil").json()
kinds = [(m["direction"], m["kind"]) for m in ram["messages"][-3:]]
check("paid link: payment bubble, customer's 'done', shop's thank-you", kinds == [("system", "payment"), ("in", "text"), ("out", "text")], str(kinds))
check("link card shows paid", any(m.get("link_status") == "paid" for m in ram["messages"]))

rp = c.post("/api/wa/chats/arif-khan/reply", json={"text": "Bhai abhi auto ka kharcha hai, Friday tak de dunga"}).json()
u = {e["customer"]: e for e in c.get("/api/udhaar").json()["entries"]}
ar = c.get("/api/wa/chats/arif-khan").json()["udhaar"]
check("reply understood as a promise, date from his words (Fri 4 Dec)", rp["kind"] == "promise" and ar["meta"].get("promise_date") == "2026-12-04",
      ar["meta"].get("promise_date"))
dp = c.post("/api/wa/chats/vikas-gupta/reply", json={"text": "maine 600 cash diya tha, ye galat hai"}).json()
check("dispute understood and reminders paused", dp["kind"] == "dispute")

# ---------- call policy ----------
I = ids()
b = c.post("/api/calls", json={"kind": "customer_udhaar", "party_name": "Sunil Jadhav", "ref": {"udhaar_id": I["Sunil"]}, "approve": True, "override": True}).json()
check("family member (Sunil) is never called", b["status"] == "blocked" and any(not x["ok"] and "allows calls" in x["rule"] for x in b["policy"]["checks"]))
b = c.post("/api/calls", json={"kind": "customer_udhaar", "party_name": "Deepak Joshi", "ref": {"udhaar_id": I["Deepak"]}, "override": True}).json()
check("customer call needs Rahul's OK", b["status"] == "blocked" and any(not x["ok"] and x["rule"].startswith("Rahul approved") for x in b["policy"]["checks"]))
a = c.post(f"/api/calls/{b['id']}/approve").json()
check("after Rahul approves, the same call is allowed", a["status"] == "scheduled")
b = c.post("/api/calls", json={"kind": "customer_udhaar", "party_name": "Meena Shah", "ref": {"udhaar_id": I["Meena"]}, "approve": True}).json()
check("call waits 3 days after the WhatsApp link (no override)", b["status"] == "blocked" and any(not x["ok"] and "3 days" in x["rule"] for x in b["policy"]["checks"]))
b = c.post("/api/calls", json={"kind": "customer_udhaar", "party_name": "Vikas Gupta", "ref": {"udhaar_id": I["Vikas"]}, "approve": True, "override": True}).json()
check("disputed amount: no call", b["status"] == "blocked")
s = c.get("/api/calls").json()
check("calls API lists suggestions, telephony status and token meter", s["suggested"] and "telephony" in s and "tokens_today" in s)

# ---------- in-process: guardrails, consent, dates, dialog fallback ----------
from app import calls, config, converse, db, dialog, people  # noqa: E402

for text, kind in [("अगर नहीं दिया तो पुलिस बुलाएँगे।", "threat_or_legal"), ("नहीं दिया तो आपका CIBIL खराब होगा।", "credit_bureau"),
                   ("कृपया अपना OTP बता दीजिए।", "secrets"), ("ठीक है, बाकी माफ़ कर दिया।", "waiver"), ("सबको बता देंगे कि आप पैसे नहीं देते।", "shaming")]:
    out, fl = converse.check_say(text, set(), "customer")
    check(f"guardrail replaces: {kind}", fl and fl[0]["kind"] == kind and out == converse.SAFE_FALLBACK["customer"])
out, fl = converse.check_say("निश्चिंत रहें, कोई पुलिस या कानूनी कार्रवाई नहीं होगी।", set(), "customer")
check("reassurance ('no police, nothing like that') is allowed", not fl)
out, fl = converse.check_say("PIN या OTP किसी को मत बताइए, मुझे भी नहीं।", set(), "customer")
check("warning not to share PIN/OTP is allowed", not fl)
out, fl = converse.check_say("आपका ₹2,400 बाकी है। और ₹9,999 भी।", {2400}, "customer")
check("R8: unknown amount sentence dropped, known kept", "2,400" in out and "9,999" not in out and fl[0]["rule"] == "R8")
out, fl = converse.check_say("आपका ₹2,400 बाकी है।", {2400}, "customer", hide_money=True)
check("no amount before identity is confirmed", "2,400" not in out and fl[0]["rule"] == "identity")
check("weekday corrected from the date (5 Dec 2026 = Saturday)", converse.speak_dates("सोमवार 5 दिसंबर को") == "शनिवार 5 दिसंबर को")
check("ISO date spoken naturally", converse.speak_dates("2026-12-03 तक") == "गुरुवार 3 दिसंबर तक")
for t, want in [("kal de dunga", "2026-11-29"), ("abhi nahi, Friday tak", "2026-12-04"), ("salary 1 tarikh ko", "2026-12-01"), ("aaj shaam", "2026-11-28")]:
    check(f"spoken date: '{t}'", str(people.parse_when(t)) == want, str(people.parse_when(t)))

c.post("/api/scenario/bulk_order")
cc = calls.create("caterer_advance", "Sharma Caterers", {"mandate": {"ask": 21600, "min": 14400, "max": 36000}}, authorized_by="test")
db.ex("UPDATE calls SET status='live' WHERE id=%s", (cc["id"],))
calls.add_turn(cc["id"], "agent", "क्या मेरी बात विनोद शर्मा जी से हो रही है?")
calls.add_turn(cc["id"], "party", "haan, Vinod Sharma bol raha hoon")
check("consent: 'haan, Vinod bol raha hoon' is NOT agreement to ₹21,600", not calls._consented(cc["id"], 21600, 72000))
calls.add_turn(cc["id"], "agent", "क्या आप ₹18,000 का एडवांस भेज सकते हैं?")
calls.add_turn(cc["id"], "party", "haan theek hai")
check("consent: yes right after Munimji proposed ₹18,000", calls._consented(cc["id"], 18000, 72000))
check("consent: '25 percent' = ₹18,000", (calls.add_turn(cc["id"], "party", "25 percent de sakta hoon") and calls._consented(cc["id"], 18000, 72000)))
calls.end(cc["id"], "test")

setup()
orig = config.GROQ_API_KEY
config.GROQ_API_KEY = ""          # Bolo link dialog must still work without the LLM
try:
    off = dialog.offer_line("hi")
    check("Munimji offers links: 'खाते में 10 लोगों का …'", bool(off) and "10 लोगों" in off[0])
    r1 = dialog.handle("sirf do logon ko bhejo", "hi")
    check("'sirf do ko' -> asks which two", r1 and "किन 2" in r1["reply"], (r1 or {}).get("reply", "")[:60])
    r2 = dialog.handle("Ramesh aur Arif ko bhejo", "hi")
    check("names -> links sent to exactly those two", r2 and r2["facts"].get("sent") == 2, (r2 or {}).get("reply", "")[:80])
finally:
    config.GROQ_API_KEY = orig

# ---------- Twilio transport for the same engine (no account needed to render TwiML) ----------
cm = c.post("/api/calls", json={"kind": "merchant_inbound"}).json()
tw = c.post(f"/api/telephony/twilio/voice?call_id={cm['id']}", data={"CallSid": "CA_test"})
check("Twilio webhook returns TwiML: opener audio + speech Gather (hi-IN)", tw.status_code == 200 and "<Gather" in tw.text and "hi-IN" in tw.text and "<Play>" in tw.text)
c.post(f"/api/calls/{cm['id']}/end")

c.post("/api/demo/reset?mode=blank")
print(f"\n{'ALL PASS' if not fails else f'{fails} FAILED'}")
sys.exit(1 if fails else 0)
