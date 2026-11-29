"""The default demo story, loaded on every reset (mode='story'): why Rahul should switch Munimji on.

Sat 28 Nov, 10:30. Rahul has NOT activated Munimji. Paytm shows him only his Paytm QR sales: a normal morning.
What he can't see without Munimji:
- Shree Ganesh Distributors sent this week's bill on WhatsApp yesterday: ₹28,214 due Thursday 3 Dec,
  the same week as rent (1 Dec) and the dairy (2 Dec). Thursday will be ~₹11,400 short (86%).
- His paper khata (page 1, already photographed last week, names as he corrected them): 5 customers owe ₹8,500.
- He sent Arif Khan a Paytm link himself 4 days ago. Arif hasn't paid: a real follow-up call for Munimji.
Activating Munimji turns all of this into a forecast, a plan, the WhatsApp links and the calls in one tap.
Khata page 2 (Marathi, with the 9,300 -> 1,300 fix) is left out on purpose, for the live OCR scan.
mode='blank' keeps the old brand-new merchant (tests, or a from-scratch demo).
"""
from __future__ import annotations

import json
import secrets
from datetime import datetime, time as dtime, timedelta

from . import config, db, events, whatsapp

M = config.DEMO_MERCHANT
D = config.DEMO_TODAY


def _bill() -> dict:
    p = config.DATA / "docs" / "bills" / "bill_shree_ganesh_handwritten.json"
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return {}


def load() -> dict:
    # 1) the distributor's bill (came on WhatsApp yesterday)
    b = _bill()
    db.ex("INSERT INTO payables(merchant_id,payee,kind,amount,due_date,flexible,source,meta) VALUES(%s,%s,'supplier',%s,%s,true,'bill_scan',%s)",
          (M, "Shree Ganesh Distributors", 28214, D + timedelta(days=5),
           db.jdump({"invoice_no": b.get("invoice_no"), "items": b.get("items"), "due_date_assumed": False, "story": True})))
    # 2) khata page 1, as Rahul confirmed it last week
    gt = json.loads((config.DATA / "docs" / "khata" / "khata_rahul_nov2026.json").read_text(encoding="utf-8"))
    n = 0
    for e in gt["entries"]:
        if e["type"] != "given":
            continue
        db.ex("INSERT INTO udhaar(merchant_id,customer,customer_local,phone,amount,given_date,source) VALUES(%s,%s,%s,%s,%s,%s,'khata_scan')",
              (M, e["name"], e["name_devanagari"], None, e["amount"], e["date"]))
        n += 1
    # 3) Rahul sent Arif a Paytm link himself 4 days ago (no Munimji yet); still unpaid
    u = db.q1("SELECT id, amount FROM udhaar WHERE merchant_id=%s AND customer='Arif Khan'", (M,))
    if u:
        lid = secrets.token_urlsafe(5).replace("-", "x").replace("_", "y")
        sent_real = datetime.now().astimezone() - timedelta(days=4, hours=2)
        db.ex("INSERT INTO payment_links(id,merchant_id,udhaar_id,customer,amount,purpose,created_at) VALUES(%s,%s,%s,%s,%s,'udhaar',%s)",
              (lid, M, u["id"], "Arif Khan", u["amount"], sent_real))
        shop_ts = datetime.combine(D - timedelta(days=4), dtime(9, 40)).astimezone()
        db.ex("UPDATE udhaar SET status='link_sent', last_reminder=%s WHERE id=%s", (shop_ts.replace(tzinfo=None), u["id"]))
        whatsapp.ensure_seeded()
        url = f"{config.web_base_url()}/pay/{lid}"
        db.ex("INSERT INTO wa_messages(chat_id,direction,author,text,kind,link_id,amount,status,ts,meta) VALUES(%s,'out','Rahul',%s,'link',%s,%s,'read',%s,%s)",
              ("arif-khan", f"Arif bhai, pichhle hafte ka ₹2,100 ka hisaab. Jab ho sake Paytm kar dena: {url}", lid, u["amount"], shop_ts,
               db.jdump({"purpose": "udhaar", "url": url})))
        db.ex("INSERT INTO wa_messages(chat_id,direction,author,text,status,ts) VALUES('arif-khan','in','Arif Khan','Haan bhai, kar dunga 👍','read',%s)",
              (shop_ts + timedelta(minutes=50),))
        db.ex("UPDATE wa_chats SET last_ts=%s WHERE id='arif-khan'", (shop_ts + timedelta(minutes=50),))
    db.kv_set("demo_flags", {"bill_scanned": True, "khata_scanned": True, "story": True})
    events.trace("demo story loaded", {"bill": 28214, "udhaar_customers": n, "arif_link_days": 4}, via="demo")
    return {"bill": 28214, "udhaar_customers": n}
