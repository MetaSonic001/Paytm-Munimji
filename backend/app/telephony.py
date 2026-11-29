"""Phone-line transport for Munimji calls.

Today: calls run on the laptop (browser mic + speaker) through /api/calls/{id}/turn.
Production: Twilio Programmable Voice with the SAME call engine. Twilio's speech <Gather> sends what the person
said to /gather, we call calls.turn(), and answer with <Play> of our own TTS audio. Set in .env:
  TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN, TWILIO_FROM (a Twilio number), PUBLIC_BASE_URL (https URL of this backend)
Inbound: point the Twilio number's Voice webhook to  {PUBLIC_BASE_URL}/api/telephony/twilio/incoming
India production: a DLT-registered 1600-series (service) number via an Indian carrier (e.g. Exotel), same webhooks.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import os
import re
from xml.sax.saxutils import escape

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import Response

from . import config, db, people

router = APIRouter(prefix="/api/telephony", tags=["telephony"])
SID = os.getenv("TWILIO_ACCOUNT_SID", "").strip()
TOKEN = os.getenv("TWILIO_AUTH_TOKEN", "").strip()
FROM = os.getenv("TWILIO_FROM", "").strip()


def ready() -> bool:
    return bool(SID and TOKEN and FROM and config.PUBLIC_BASE_URL.startswith("https://"))


def status() -> dict:
    return {"active": "twilio" if ready() else "laptop",
            "laptop": "Browser mic + speaker on this laptop (localhost), same agent as a phone line",
            "twilio_ready": ready(),
            "twilio_needs": [k for k, v in {"TWILIO_ACCOUNT_SID": SID, "TWILIO_AUTH_TOKEN": TOKEN, "TWILIO_FROM": FROM,
                                            "PUBLIC_BASE_URL (https)": config.PUBLIC_BASE_URL.startswith("https://")}.items() if not v]}


def _abs(u: str) -> str:
    return u if u.startswith("http") else config.public_base_url().rstrip("/") + u


def _twiml(play: str | None, call_id: int, end: bool = False) -> Response:
    parts = ['<?xml version="1.0" encoding="UTF-8"?><Response>']
    if end:
        if play:
            parts.append(f"<Play>{escape(_abs(play))}</Play>")
        parts.append("<Hangup/>")
    else:
        parts.append(f'<Gather input="speech" language="hi-IN" speechTimeout="auto" actionOnEmptyResult="true" '
                     f'action="{escape(_abs(f"/api/telephony/twilio/gather?call_id={call_id}"))}" method="POST">')
        if play:
            parts.append(f"<Play>{escape(_abs(play))}</Play>")
        parts.append("</Gather>")
    parts.append("</Response>")
    return Response("".join(parts), media_type="application/xml")


async def _verified_form(request: Request) -> dict:
    form = dict((await request.form()).items())
    if TOKEN:   # X-Twilio-Signature: HMAC-SHA1 of the full URL + sorted POST params
        url = str(request.url)
        data = url + "".join(k + form[k] for k in sorted(form))
        sig = base64.b64encode(hmac.new(TOKEN.encode(), data.encode(), hashlib.sha1).digest()).decode()
        if not hmac.compare_digest(sig, request.headers.get("X-Twilio-Signature", "")):
            raise HTTPException(403, "bad Twilio signature")
    return form


def place_call(c: dict) -> dict:
    """Dial the person for a scheduled call (only when Twilio is configured)."""
    if not ready():
        return {"placed": False, "why": "Twilio not configured; use the laptop channel"}
    p = people.find(c["party_name"]) or (people.merchant() if c["party_type"] == "merchant" else {})
    to = p.get("phone")
    if not to:
        return {"placed": False, "why": "no phone number"}
    import httpx
    r = httpx.post(f"https://api.twilio.com/2010-04-01/Accounts/{SID}/Calls.json", auth=(SID, TOKEN), timeout=15,
                   data={"To": re.sub(r"[^\d+]", "", to), "From": FROM,
                         "Url": _abs(f"/api/telephony/twilio/voice?call_id={c['id']}"),
                         "StatusCallback": _abs(f"/api/telephony/twilio/status?call_id={c['id']}"),
                         "StatusCallbackEvent": "completed"})
    ok = r.status_code < 300
    db.ex("UPDATE calls SET channel='twilio', state = state || %s WHERE id=%s",
          (db.jdump({"twilio_sid": r.json().get("sid") if ok else None}), c["id"]))
    return {"placed": ok, "status": r.status_code}


@router.post("/twilio/voice")
async def twilio_voice(request: Request, call_id: int):
    await _verified_form(request)
    from . import calls
    v = calls.start(call_id)
    first = next((t for t in v["turns"] if t["role"] == "agent"), None)
    return _twiml(first["audio_url"] if first else None, call_id)


@router.post("/twilio/gather")
async def twilio_gather(request: Request, call_id: int):
    form = await _verified_form(request)
    from fastapi.concurrency import run_in_threadpool
    from . import calls
    said = (form.get("SpeechResult") or "").strip()
    if not said:
        return _twiml("/api/tts/stream?lang=hi&text=" + "जी%2C%20आवाज़%20नहीं%20आई%2C%20फिर%20से%20बोलिए%3F", call_id)
    res = await run_in_threadpool(calls.turn, call_id, said, {"input": "twilio", "confidence": form.get("Confidence")})
    return _twiml(res.get("audio_url"), call_id, end=res.get("end", False))


@router.post("/twilio/incoming")
async def twilio_incoming(request: Request):
    """Someone dials the Munimji number: Rahul (any phone) or a customer calling back."""
    form = await _verified_form(request)
    from . import calls
    frm = re.sub(r"\D", "", form.get("From", ""))[-10:]
    mer = re.sub(r"\D", "", people.merchant()["phone"])[-10:]
    if frm and frm == mer:
        c = calls.create("merchant_inbound", "Rahul Sharma", channel="twilio")
    else:
        cust = next((p for p in people.everyone() if p.get("phone") and re.sub(r"\D", "", p["phone"])[-10:] == frm), None)
        name = cust["name"] if cust else "Unknown caller"
        u = people.match(name, people.open_udhaar()) if cust else []
        c = calls.create("customer_inbound", name, {"udhaar_id": u[0]["id"]} if u else {}, authorized_by="incoming call", channel="twilio")
    v = calls.start(c["id"])
    first = next((t for t in v["turns"] if t["role"] == "agent"), None)
    return _twiml(first["audio_url"] if first else None, c["id"])


@router.post("/twilio/status")
async def twilio_status(request: Request, call_id: int):
    form = await _verified_form(request)
    from . import calls
    st = form.get("CallStatus", "")
    c = db.q1("SELECT status FROM calls WHERE id=%s", (call_id,))
    if c and st in ("no-answer", "busy", "failed", "canceled") and c["status"] != "ended":
        calls.decline(call_id)
    elif c and c["status"] == "live":
        calls.end(call_id, "hung up")
    return {"ok": True}
