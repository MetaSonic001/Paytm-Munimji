"""Soundbox privacy: Munimji must never reveal the shop's money in front of customers.

The merchant chooses at onboarding (and can change in settings):
  channels.soundbox     - Munimji on the Soundbox at all, or app only
  soundbox.talk_times   - "Munimji time": windows when the Soundbox may speak money details (e.g. before opening, after closing)
  soundbox.answers      - when he asks "Suno Munimji" outside those windows: "aloud" or "phone" (answer goes to the app)
  soundbox.payment_updates - after a customer pays udhaar: also speak the cash-gap update ("detail") or just the normal
                             Paytm "₹X received" ("amount_only"; customer names and debts are never spoken outside Munimji time)
  soundbox.speak_until  - temporary override ("customers have left, you can speak for 30 min")

Every Soundbox utterance passes through decide(): "speak" | "discreet" | "off". Discreet = a neutral line with no numbers or
names ("Munimji ka sandesh aapke phone par hai") while the full message goes to the app.
The standard Paytm payment announcement ("₹500 received") is not Munimji's and is unchanged.
"""
from __future__ import annotations

import os
from datetime import datetime, timedelta

from .. import db

PRESETS = {
    "shop_closed": [["07:30", "09:30"], ["21:00", "22:30"]],   # before opening, after closing (default)
    "anytime": [["00:00", "23:59"]],                           # merchant is usually alone at the counter
    "never": [],                                               # Soundbox never speaks money; chime + phone only
}
DEFAULT = {"channels": {"app": True, "soundbox": True},
           "soundbox": {"preset": "shop_closed", "talk_times": PRESETS["shop_closed"], "answers": "phone",
                        "payment_updates": "amount_only", "speak_until": None}}

DISCREET = {"hi": "मुनीमजी का एक संदेश आपके फ़ोन पर है।", "mr": "मुनीमजींचा एक संदेश तुमच्या फोनवर आहे.",
            "en": "Munimji has sent a message to your phone."}
ANSWER_SENT = {"hi": "जी, जवाब आपके फ़ोन पर भेज दिया है।", "mr": "जी, उत्तर तुमच्या फोनवर पाठवलं आहे.",
               "en": "Sure, I've sent the answer to your phone."}


def now() -> datetime:
    """Shop clock. DEMO_TIME (HH:MM) pins the time of day for a stage demo."""
    n = datetime.now()
    hhmm = os.getenv("DEMO_TIME", "").strip()
    if hhmm:
        h, m = map(int, hhmm.split(":"))
        n = n.replace(hour=h, minute=m)
    return n


def get(mid: str) -> dict:
    r = db.q1("SELECT prefs FROM state WHERE merchant_id=%s", (mid,))
    p = (r or {}).get("prefs") or {}
    out = {"channels": {**DEFAULT["channels"], **p.get("channels", {})}, "soundbox": {**DEFAULT["soundbox"], **p.get("soundbox", {})}}
    return out


def save(mid: str, prefs: dict) -> dict:
    cur = get(mid)
    cur["channels"].update(prefs.get("channels") or {})
    sb = prefs.get("soundbox") or {}
    if sb.get("preset") in PRESETS and "talk_times" not in sb:
        sb["talk_times"] = PRESETS[sb["preset"]]
    cur["soundbox"].update(sb)
    db.ex("UPDATE state SET prefs=%s WHERE merchant_id=%s", (db.jdump(cur), mid))
    return status(mid)


def speak_now(mid: str, minutes: int = 30) -> dict:
    return save(mid, {"soundbox": {"speak_until": (now() + timedelta(minutes=minutes)).isoformat(timespec="minutes")}})


def in_talk_time(p: dict, t: datetime | None = None) -> bool:
    t = t or now()
    su = p["soundbox"].get("speak_until")
    if su:
        try:
            if t <= datetime.fromisoformat(su):
                return True
        except ValueError:
            pass
    hm = t.strftime("%H:%M")
    return any(a <= hm <= b for a, b in p["soundbox"].get("talk_times") or [])


def decide(mid: str, kind: str) -> str:
    """kind: 'proactive' (briefing, alerts) | 'answer' (merchant asked by wake word) | 'payment_detail' (gap update after udhaar paid)."""
    p = get(mid)
    if not p["channels"].get("soundbox"):
        return "off"
    if in_talk_time(p):
        return "speak"
    if kind == "answer" and p["soundbox"].get("answers") == "aloud":
        return "speak"
    if kind == "payment_detail":
        return "speak" if p["soundbox"].get("payment_updates") == "detail" else "off"
    return "discreet"


def status(mid: str) -> dict:
    p = get(mid)
    on = bool(p["channels"].get("soundbox"))
    talk = on and in_talk_time(p)
    windows = ", ".join(f"{a}–{b}" for a, b in p["soundbox"].get("talk_times") or []) or "never"
    return {**p, "soundbox_on": on, "talking_now": talk, "now": now().strftime("%H:%M"),
            "summary": ("App only" if not on else
                        f"Soundbox speaks money details {'anytime' if windows == '00:00–23:59' else windows}" +
                        (" · speaking now" if talk else " · silent now (customers may be around)"))}
