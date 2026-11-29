"""Who's who for the shop: customer / supplier / buyer profiles (sandbox data), name matching and
'kal / Friday / 1 tarikh' date parsing. Shared by the Bolo udhaar dialog, simulated WhatsApp and the call agent."""
from __future__ import annotations

import json
import re
from datetime import date, timedelta
from functools import lru_cache

from . import config, db

M = config.DEMO_MERCHANT


@lru_cache(maxsize=1)
def _data() -> dict:
    return json.loads((config.DATA / "customers" / "profiles.json").read_text(encoding="utf-8"))


def merchant() -> dict:
    return _data()["merchant"]


def everyone() -> list[dict]:
    d = _data()
    return ([{**c, "type": "customer"} for c in d["customers"]] + [{**s, "type": "supplier"} for s in d["suppliers"]]
            + [{**b, "type": "buyer"} for b in d["buyers"]])


def find(name: str | None) -> dict | None:
    """Profile by full name, first name, Devanagari name or contact name."""
    if not name:
        return None
    low = name.lower().strip()
    for p in everyone():
        names = [p["name"], p.get("name_local") or "", p.get("contact") or "", p.get("contact_local") or ""]
        if any(n and (n.lower() == low) for n in names):
            return p
    for p in everyone():
        if low.startswith(p["name"].lower().split()[0]) or p["name"].lower().startswith(low):
            return p
    return None


def open_udhaar(include_link_sent: bool = True) -> list[dict]:
    st = ("open", "link_sent") if include_link_sent else ("open",)
    rows = db.q("SELECT id, customer, customer_local, phone, amount, given_date, status, last_reminder, meta FROM udhaar "
                "WHERE merchant_id=%s AND status = ANY(%s) ORDER BY given_date, id", (M, list(st)))
    out = []
    for r in rows:
        p = find(r["customer"]) or {}
        out.append({**r, "amount": round(r["amount"]), "meta": r.get("meta") or {}, "profile": p})
    return out


# ---------- name matching (Latin, Devanagari, first names, common STT spellings) ----------
_ALIASES = {"ramesh": ["रमेश", "ramesh", "rames"], "sunil": ["सुनील", "सुनिल", "sunil"], "meena": ["मीना", "meena", "mina"],
            "arif": ["आरिफ", "आरिफ़", "arif", "aarif"], "priya": ["प्रिया", "priya", "pria"], "vikas": ["विकास", "vikas", "vikaas"],
            "kavita": ["कविता", "kavita", "kavitha"], "deepak": ["दीपक", "deepak", "dipak"], "anita": ["अनिता", "अनीता", "anita"],
            "sagar": ["सागर", "sagar"]}


def name_keys(name: str, local: str | None = None) -> list[str]:
    first = name.split()[0].lower()
    keys = {first, name.lower()} | set(_ALIASES.get(first, []))
    if local:
        keys |= {local, local.split()[0]}
    last = name.split()[-1].lower() if len(name.split()) > 1 else None
    if last:
        keys.add(f"{first} {last}")
    return [k for k in keys if k]


def match(text: str, rows: list[dict], name_field: str = "customer", local_field: str = "customer_local") -> list[dict]:
    """Rows whose person is mentioned in `text` (first name is enough; full name disambiguates)."""
    low = (text or "").lower()
    hits = []
    for r in rows:
        keys = name_keys(r[name_field], r.get(local_field))
        if any(re.search(rf"(?<![\wऀ-ॿ]){re.escape(k)}", low if k.isascii() else text) for k in keys):
            hits.append(r)
    return hits


def by_names(names: list[str], rows: list[dict]) -> list[dict]:
    return match(" , ".join(names or []), rows)


# ---------- spoken dates ----------
WEEKDAYS = {0: ["monday", "somvar", "somvaar", "सोमवार", "mon"], 1: ["tuesday", "mangalvar", "mangalvaar", "मंगलवार", "मंगळवार"],
            2: ["wednesday", "budhvar", "budhvaar", "बुधवार"], 3: ["thursday", "guruvar", "guruvaar", "गुरुवार", "brihaspativar"],
            4: ["friday", "shukravar", "shukravaar", "शुक्रवार"], 5: ["saturday", "shanivar", "shaniwar", "शनिवार"],
            6: ["sunday", "ravivar", "itvaar", "रविवार", "इतवार"]}


def parse_when(text: str, today: date | None = None) -> date | None:
    """'aaj shaam' -> today, 'kal' -> +1, 'parso' -> +2, 'Friday' -> next Friday, '1 tarikh' / '1 December' -> that date,
    'agle hafte' -> +7, 'salary' -> 1st of next month."""
    t = (text or "").lower()
    d0 = today or config.DEMO_TODAY
    m = re.search(r"(\d{1,2})\s*(tarikh|तारीख|dec|december|दिसंबर|nov|november|नवंबर)", t)
    if m:   # most specific first: '5 tarikh', '1 December'
        day = int(m.group(1))
        month = 11 if re.search(r"(nov|नवंबर)", m.group(2)) else 12
        try:
            dd = date(d0.year, month, day)
            return dd if dd >= d0 else date(d0.year + (month == 12), (month % 12) + 1, day)
        except ValueError:
            return None
    for wd, keys in WEEKDAYS.items():
        if any(re.search(rf"(?<![a-z]){re.escape(k)}", t) for k in keys):
            n = (wd - d0.weekday()) % 7 or 7
            return d0 + timedelta(days=n)
    if re.search(r"(parso|परसों|day after)", t):
        return d0 + timedelta(days=2)
    if re.search(r"(\bkal\b|कल|tomorrow)", t):
        return d0 + timedelta(days=1)
    if re.search(r"(agle hafte|next week|अगले हफ्ते|अगले हफ़्ते)", t):
        return d0 + timedelta(days=7)
    if re.search(r"(salary|तनख्वाह|pagaar|पगार|mahine ki pehli)", t):
        return date(d0.year + (d0.month == 12), d0.month % 12 + 1, 1)
    if re.search(r"(aaj|today|tonight|shaam|abhi|आज|शाम|अभी|right now)", t):
        return d0
    return None


def hi_day(d: date) -> str:
    wk = {0: "सोमवार", 1: "मंगलवार", 2: "बुधवार", 3: "गुरुवार", 4: "शुक्रवार", 5: "शनिवार", 6: "रविवार"}[d.weekday()]
    mon = {11: "नवंबर", 12: "दिसंबर", 1: "जनवरी"}.get(d.month, "")
    return f"{wk} {d.day} {mon}"
