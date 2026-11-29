"""Simulated WhatsApp Business for Rahul's shop (sandbox).

Everything Munimji sends to customers goes through `send()`. Today it writes to the simulated chats shown on
web `/chats`; in production the same call becomes a WhatsApp Cloud API template message (see `_cloud_send`).
Customer replies ("kal de dunga", "maine cash diya tha") are understood and recorded as promise / dispute.
"""
from __future__ import annotations

import json
import os
import random
import re
import threading
from datetime import datetime, time as dtime, timedelta

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from . import config, db, events, people
from .util import inr

M = config.DEMO_MERCHANT
router = APIRouter(prefix="/api/wa", tags=["whatsapp"])
SEED = config.DATA / "customers" / "wa_seed.json"
PROVIDER = os.getenv("WHATSAPP_PROVIDER", "sim")          # sim | cloud (WhatsApp Business Cloud API)
MUNIMJI_SIGN = "— Munimji (AI), Rahul General Stores"


def _now() -> datetime:
    from .live import shop_clock
    return shop_clock()


def slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


# ---------------- seed ----------------
def seed() -> int:
    db.ex("DELETE FROM wa_messages")
    db.ex("DELETE FROM wa_chats")
    data = json.loads(SEED.read_text(encoding="utf-8"))
    tz = _now().tzinfo
    for c in data["chats"]:
        p = people.find(c["name"]) or {}
        last, last_dir, last_d = None, None, 99
        for dirn, text, d, hm in c["messages"]:
            h, m = map(int, hm.split(":"))
            ts = datetime.combine(config.DEMO_TODAY - timedelta(days=d), dtime(h, m)).replace(tzinfo=tz)
            db.ex("INSERT INTO wa_messages(chat_id,direction,author,text,status,ts) VALUES(%s,%s,%s,%s,'read',%s)",
                  (c["id"], dirn, "Rahul" if dirn == "out" else c["name"], text, ts))
            last, last_dir, last_d = ts, dirn, d
        unread = 1 if (last_dir == "in" and last_d == 0) else 0
        db.ex("INSERT INTO wa_chats(id,merchant_id,name,kind,phone,unread,last_ts,meta) VALUES(%s,%s,%s,%s,%s,%s,%s,%s)",
              (c["id"], M, c["name"], c["kind"], p.get("phone"), unread, last, db.jdump({"profile": p.get("name")})))
    return len(data["chats"])


def ensure_seeded():
    if not db.q1("SELECT 1 AS x FROM wa_chats LIMIT 1"):
        seed()


def chat_for(name: str, kind: str = "customer") -> str:
    """The chat for a person (creates one for a new customer, e.g. a khata name never messaged before)."""
    ensure_seeded()
    p = people.find(name)
    cid = slug(p["name"] if p else name)
    if cid == "sunil-jadhav" or (p and p["name"] == "Sunil Jadhav"):
        cid = "sunil-jadhav"
    if p and p.get("type") == "supplier":
        cid = {"Shree Ganesh Distributors": "shree-ganesh", "Om Sai Dairy & Farm Products": "om-sai-dairy"}.get(p["name"], cid)
    if not db.q1("SELECT 1 AS x FROM wa_chats WHERE id=%s", (cid,)):
        db.ex("INSERT INTO wa_chats(id,merchant_id,name,kind,phone,unread,last_ts) VALUES(%s,%s,%s,%s,%s,0,%s)",
              (cid, M, p["name"] if p else name, (p or {}).get("type", kind), (p or {}).get("phone"), _now()))
    return cid


# ---------------- messages ----------------
def _row(r: dict) -> dict:
    return {**r, "ts": r["ts"].isoformat() if r.get("ts") else None, "amount": round(r["amount"]) if r.get("amount") else None}


def post(chat_id: str, direction: str, text: str, author: str, kind: str = "text", link_id: str | None = None,
         amount: float | None = None, meta: dict | None = None, ticks: bool = True) -> dict:
    status = "sent" if direction == "out" else "read"
    r = db.q1("INSERT INTO wa_messages(chat_id,direction,author,text,kind,link_id,amount,status,ts,meta) "
              "VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) RETURNING *",
              (chat_id, direction, author, text, kind, link_id, amount, status, _now(), db.jdump(meta or {})))
    db.ex("UPDATE wa_chats SET last_ts=%s, unread = unread + %s WHERE id=%s", (r["ts"], 1 if direction == "in" else 0, chat_id))
    msg = _row(r)
    events.emit("wa_message", {"chat_id": chat_id, "message": msg}, M, persist=False)
    if direction == "out" and ticks:
        _ticks(r["id"], chat_id)
    return msg


def _set_status(mid: int, chat_id: str, status: str):
    db.ex("UPDATE wa_messages SET status=%s WHERE id=%s", (status, mid))
    events.emit("wa_status", {"chat_id": chat_id, "id": mid, "status": status}, M, persist=False)


def _ticks(mid: int, chat_id: str):
    """✓ sent -> ✓✓ delivered -> blue ✓✓ read (simulated; the Cloud API sends the same statuses by webhook)."""
    threading.Timer(1.2, _set_status, (mid, chat_id, "delivered")).start()
    threading.Timer(1.2 + random.uniform(2.5, 5.5), _set_status, (mid, chat_id, "read")).start()


def send(to_name: str, text: str, kind: str = "text", link_id: str | None = None, amount: float | None = None,
         meta: dict | None = None, author: str = "Munimji") -> dict:
    """The one outbound channel. sim: simulated chat. cloud: WhatsApp Cloud API (needs WA_TOKEN, WA_PHONE_ID)."""
    cid = chat_for(to_name)
    msg = post(cid, "out", text, author, kind, link_id, amount, meta)
    if PROVIDER == "cloud":
        _cloud_send(to_name, text, link_id)
    return msg


def _cloud_send(to_name: str, text: str, link_id: str | None):
    """Production path (not used in the sandbox): a Meta-approved 'payment_reminder' utility template."""
    token, phone_id = os.getenv("WA_TOKEN"), os.getenv("WA_PHONE_ID")
    p = people.find(to_name) or {}
    if not (token and phone_id and p.get("phone")):
        return
    import httpx
    body = {"messaging_product": "whatsapp", "to": re.sub(r"\D", "", p["phone"]), "type": "template",
            "template": {"name": "payment_reminder", "language": {"code": "hi"},
                         "components": [{"type": "body", "parameters": [{"type": "text", "text": text[:900]}]}]}}
    try:
        httpx.post(f"https://graph.facebook.com/v21.0/{phone_id}/messages", json=body,
                   headers={"Authorization": f"Bearer {token}"}, timeout=10)
    except Exception:
        pass


# ---------------- hooks from tools ----------------
def deliver_links(sent: list[dict]):
    """Called by tools.send_udhaar_links: one WhatsApp message with a Paytm link card per customer."""
    for s in sent:
        send(s["customer"], s["message"], kind="link", link_id=s["link_id"], amount=s["amount"],
             meta={"purpose": s.get("purpose", "udhaar"), "url": s["url"]})
        p = people.find(s["customer"]) or {}
        ar = p.get("auto_reply")
        if ar:
            threading.Timer(ar["after_s"], _auto_reply, (s["customer"], ar["text"])).start()


def _auto_reply(name: str, text: str):
    try:
        customer_reply(chat_for(name), text)
    except Exception as e:  # never break the demo on a simulated reply
        events.trace("whatsapp: auto-reply failed", {"error": str(e)[:120]}, via="whatsapp")


def on_paid(link: dict):
    """A link was paid: payment bubble in the chat, the customer's own 'done', and a thank-you from the shop."""
    cid = chat_for(link["customer"])
    db.ex("UPDATE wa_messages SET meta = meta || %s WHERE link_id=%s", (db.jdump({"paid": True}), link["id"]))
    events.emit("wa_link_paid", {"chat_id": cid, "link_id": link["id"]}, M, persist=False)
    post(cid, "system", f"Payment received {inr(link['amount'])} · Paytm UPI", "Paytm", kind="payment", link_id=link["id"],
         amount=link["amount"])
    first = link["customer"].split()[0]
    purpose = (link.get("purpose") or "udhaar")

    def later():
        try:
            if purpose == "udhaar":
                post(cid, "in", random.choice(["Bhej diya 🙏", "Done bhaiya ✅", "Kar diya, check karo"]), link["customer"])
            thanks = (f"Dhanyavaad {first} ji 🙏 {inr(link['amount'])} mil gaye. Aapka hisaab saaf hai. {MUNIMJI_SIGN}"
                      if purpose == "udhaar" else f"Dhanyavaad {first} ji 🙏 Advance {inr(link['amount'])} mil gaya. Order pakka. {MUNIMJI_SIGN}")
            send(link["customer"], thanks)
        except Exception:
            pass
    threading.Timer(2.5, later).start()


def log_call(name: str, summary: str, call_id: int):
    """A finished Munimji call shows up in that person's chat (like WhatsApp's call bubbles)."""
    try:
        post(chat_for(name), "system", summary, "Munimji", kind="call", meta={"call_id": call_id}, ticks=False)
    except Exception:
        pass


# ---------------- understanding customer replies ----------------
PROMISE = re.compile(r"(kal|aaj|shaam|tonight|today|tomorrow|parso|monday|tuesday|wednesday|thursday|friday|saturday|sunday|"
                     r"somvar|mangal|budh|guru|shukra|shani|ravi|itvaar|tarikh|salary|week|hafte|de dung|de dungi|kar dung|kar dungi|"
                     r"will pay|pay by|bhej dung|कल|आज|शाम|दे दूंगा|दे दूँगा|कर दूंगा|भेज दूंगा)", re.I)
DISPUTE = re.compile(r"(already paid|paid already|pehle hi|pahle hi|diya tha|de diya tha|cash diya|galat|wrong|mistake|"
                     r"दिया था|दे दिया था|गलत|nahi liya|liya hi nahi)", re.I)
HARDSHIP = re.compile(r"(paise nahi|paisa nahi|nahi hai abhi|mushkil|problem hai|job|naukri|bimar|hospital|"
                      r"पैसे नहीं|मुश्किल|can'?t pay|cannot pay)", re.I)
STOP = re.compile(r"(stop|mat bhejo|message mat|band karo|don'?t message|मत भेजो)", re.I)


def classify(text: str) -> str:
    if STOP.search(text):
        return "stop"
    if DISPUTE.search(text):
        return "dispute"
    if HARDSHIP.search(text):
        return "hardship"
    if PROMISE.search(text):
        return "promise"
    return "other"


def _udhaar_row(name: str) -> dict | None:
    rows = people.open_udhaar()
    hit = people.match(name, rows)
    return hit[0] if hit else None


def customer_reply(chat_id: str, text: str) -> dict:
    """A customer's WhatsApp reply. Munimji records promise / dispute / hardship, answers politely, tells Rahul privately."""
    chat = db.q1("SELECT * FROM wa_chats WHERE id=%s", (chat_id,))
    if not chat:
        raise KeyError(chat_id)
    msg = post(chat_id, "in", text, chat["name"])
    u = _udhaar_row(chat["name"])
    if not u or chat["kind"] != "customer":
        return {"message": msg, "kind": "other"}
    kind = classify(text)
    first = chat["name"].split()[0]
    meta = dict(u.get("meta") or {})
    reply = note = None
    if kind == "promise":
        d = people.parse_when(text) or config.DEMO_TODAY
        meta.update({"promise_date": d.isoformat(), "promise_via": "whatsapp", "promise_text": text[:120]})
        reply = f"Ji {first} ji, dhanyavaad 🙏 {people.hi_day(d) if d != config.DEMO_TODAY else 'Aaj'} tak ka note kar liya. Link upar hai. {MUNIMJI_SIGN}"
        note = f"{chat['name']} ने व्हाट्सऐप पर कहा: \"{text[:60]}\"। वादा दर्ज: {people.hi_day(d)}। तब तक कोई रिमाइंडर नहीं।"
    elif kind == "dispute":
        meta.update({"dispute": text[:160], "reminders_paused": True})
        reply = f"Ji {first} ji, samajh gaye. Rahul ji khata check karke aapse baat karenge. Tab tak koi reminder nahi aayega 🙏 {MUNIMJI_SIGN}"
        note = f"⚠ {chat['name']} कहते हैं: \"{text[:60]}\"। खाता जाँच लीजिए। मुनीमजी ने इनके रिमाइंडर और कॉल रोक दिए हैं।"
    elif kind == "hardship":
        meta.update({"hardship": text[:160], "reminders_paused": True})
        reply = f"Koi baat nahi {first} ji, aaram se. Jab ho sake thoda-thoda bhi de sakte hain 🙏 {MUNIMJI_SIGN}"
        note = f"{chat['name']} अभी मुश्किल में हैं (\"{text[:50]}\")। मुनीमजी ने दबाव नहीं डाला, रिमाइंडर रोके। आप चाहें तो ख़ुद बात कर लें।"
    elif kind == "stop":
        meta.update({"opted_out": True, "reminders_paused": True})
        reply = f"Ji {first} ji, ab Munimji ki taraf se message nahi aayenge. {MUNIMJI_SIGN}"
        note = f"{chat['name']} ने रिमाइंडर बंद करने को कहा। आगे से मुनीमजी उन्हें मैसेज या कॉल नहीं करेगा।"
    if meta != (u.get("meta") or {}):
        db.ex("UPDATE udhaar SET meta=%s WHERE id=%s", (db.jdump(meta), u["id"]))
    if reply:
        threading.Timer(1.5, lambda: send(chat["name"], reply)).start()
    if note:
        events.emit("munimji_note", {"text": note, "why": "WhatsApp reply"}, M)
    events.trace("whatsapp: customer reply", {"customer": chat["name"], "understood_as": kind}, via="whatsapp")
    return {"message": msg, "kind": kind, "udhaar_id": u["id"]}


# ---------------- API ----------------
@router.get("/chats")
def chats():
    ensure_seeded()
    rows = db.q("SELECT * FROM wa_chats WHERE merchant_id=%s ORDER BY last_ts DESC NULLS LAST", (M,))
    out = []
    for c in rows:
        last = db.q1("SELECT * FROM wa_messages WHERE chat_id=%s ORDER BY ts DESC, id DESC LIMIT 1", (c["id"],))
        p = people.find(c["name"]) or {}
        out.append({**c, "last_ts": c["last_ts"].isoformat() if c["last_ts"] else None, "last": _row(last) if last else None,
                    "about": p.get("relation"), "area": p.get("area")})
    return {"chats": out, "shop": people.merchant()["shop"], "now": _now().isoformat(), "provider": PROVIDER}


@router.get("/chats/{chat_id}")
def chat(chat_id: str):
    ensure_seeded()
    c = db.q1("SELECT * FROM wa_chats WHERE id=%s", (chat_id,))
    if not c:
        raise HTTPException(404, "chat not found")
    msgs = [_row(m) for m in db.q("SELECT * FROM wa_messages WHERE chat_id=%s ORDER BY ts, id", (chat_id,))]
    links = {m["link_id"] for m in msgs if m.get("link_id")}
    st = {l["id"]: l["status"] for l in db.q("SELECT id, status FROM payment_links WHERE id = ANY(%s)", (list(links),))} if links else {}
    for m in msgs:
        if m.get("link_id"):
            m["link_status"] = st.get(m["link_id"])
    p = people.find(c["name"]) or {}
    u = _udhaar_row(c["name"]) if c["kind"] == "customer" else None
    return {"chat": {**c, "last_ts": c["last_ts"].isoformat() if c["last_ts"] else None}, "messages": msgs,
            "profile": {k: p.get(k) for k in ("relation", "area", "usually_buys", "udhaar_for", "pays_by")} if p else None,
            "udhaar": {"amount": u["amount"], "status": u["status"], "meta": u["meta"]} if u else None}


@router.post("/chats/{chat_id}/read")
def read(chat_id: str):
    db.ex("UPDATE wa_chats SET unread=0 WHERE id=%s", (chat_id,))
    return {"ok": True}


class Text(BaseModel):
    text: str


@router.post("/chats/{chat_id}/reply")
def reply(chat_id: str, b: Text):
    """Type as the CUSTOMER (presenter/judge simulates the other phone)."""
    if not b.text.strip():
        raise HTTPException(422, "empty")
    try:
        return customer_reply(chat_id, b.text.strip()[:300])
    except KeyError:
        raise HTTPException(404, "chat not found")


@router.post("/chats/{chat_id}/send")
def merchant_send(chat_id: str, b: Text):
    """Rahul types a normal message himself."""
    c = db.q1("SELECT * FROM wa_chats WHERE id=%s", (chat_id,))
    if not c:
        raise HTTPException(404, "chat not found")
    return {"message": post(chat_id, "out", b.text.strip()[:500], "Rahul")}
