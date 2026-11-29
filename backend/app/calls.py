"""Munimji voice calls: an AI teammate that phones people and gets things done.

Lines
- Merchant line: Munimji -> Rahul (weekly check-in / urgent alert), Rahul -> Munimji (helpline, works on any phone).
- Customer & supplier line: Munimji -> udhaar customer (follow-up), -> supplier (split a payment), -> bulk buyer
  (advance), and customer -> Munimji (call-back from the WhatsApp message).

Every call: policy check before dialing -> deterministic opener with AI + recording disclosure -> LLM turns
(converse.py, JSON) -> guardrails -> bounded actions through the same tools as the app -> outcome + summary,
logged turn by turn (transcript, actions, guard flags, tokens, timings) for full traceability on web /calls.

Channel: today the laptop (browser mic + speaker, `channel='laptop'`); Twilio uses the same `turn()`
(see telephony.py) so moving to real phone lines changes the transport, not the agent.
"""
from __future__ import annotations

import json
import time
from datetime import date, datetime, timedelta

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel

from . import config, converse, db, events, people, tools, whatsapp
from .services import forecast, policy, voice
from .util import inr

M = config.DEMO_MERCHANT
router = APIRouter(prefix="/api/calls", tags=["calls"])
CALL_HOURS = (8, 19)          # RBI fair-practice window for recovery calls, applied to every call to a customer/supplier
MAX_ATTEMPTS = 3              # per person per 3 days
PROMISE_MAX_DAYS = 14

KINDS = {
    "merchant_checkin": {"direction": "outgoing", "party": "merchant", "line": "merchant", "title": "Weekly check-in"},
    "merchant_alert": {"direction": "outgoing", "party": "merchant", "line": "merchant", "title": "Urgent alert"},
    "merchant_inbound": {"direction": "incoming", "party": "merchant", "line": "merchant", "title": "Rahul calls Munimji"},
    "customer_udhaar": {"direction": "outgoing", "party": "customer", "line": "customer", "title": "Udhaar follow-up"},
    "customer_inbound": {"direction": "incoming", "party": "customer", "line": "customer", "title": "Customer calls back"},
    "supplier_split": {"direction": "outgoing", "party": "supplier", "line": "customer", "title": "Supplier: split payment"},
    "caterer_advance": {"direction": "outgoing", "party": "buyer", "line": "customer", "title": "Bulk order: advance"},
}
ROLE = {"merchant": "merchant", "customer": "customer", "supplier": "supplier", "buyer": "supplier"}


def now() -> datetime:
    from .live import shop_clock
    return shop_clock()


def _j(x):
    return x if isinstance(x, (dict, list)) else (json.loads(x) if x else {})


# ======================= facts (everything Munimji may say) =======================
def _udhaar_lines() -> tuple[list[str], list[float]]:
    lines, money = [], []
    for u in people.open_udhaar():
        p, m = u["profile"], u["meta"]
        extra = []
        if u["status"] == "link_sent":
            extra.append("Paytm link sent on WhatsApp, not paid yet")
        if m.get("promise_date"):
            extra.append(f"promised to pay by {m['promise_date']}" + (f" ({inr(m['promise_amount'])})" if m.get("promise_amount") else ""))
        if m.get("part_paid"):
            extra.append(f"already part-paid {inr(m['part_paid'])}")
        if m.get("dispute"):
            extra.append(f"DISPUTES: {m['dispute'][:70]}")
        if m.get("hardship"):
            extra.append("hard month, reminders paused")
        if m.get("opted_out"):
            extra.append("asked for no messages/calls")
        if p and p.get("call_ok") is False:
            extra.append(f"NO CALLS ({p.get('call_block_reason')})")
        lines.append(f"- {u['customer']} ({u.get('customer_local') or ''}) owes {inr(u['amount'])} since {u['given_date']}"
                     f" | {p.get('relation', 'customer')}; lives {p.get('area', 'unknown')}; buys {p.get('usually_buys', '-')};"
                     f" udhaar for {p.get('udhaar_for', '-')}; pays by {p.get('pays_by', '-')}" + (" | " + "; ".join(extra) if extra else ""))
        money.append(u["amount"])
    return lines, money


def merchant_facts() -> tuple[str, list[float], list[dict]]:
    """Compact facts pack for anything said to Rahul + the agenda for a check-in call."""
    from .insights import insights
    from .live import today as live_today
    t0 = now()
    ins = insights()
    k = ins["kpis"]
    f = forecast.cash_forecast(M)
    sf = f["shortfall"]
    lt = live_today()
    pay = tools.get_payables(M)["payables"]
    loans = tools.get_loan(M)["loans"]
    edi = sum(l.get("daily_edi") or 0 for l in loans if l.get("status") == "active")
    ud_lines, ud_money = _udhaar_lines()
    money = [f["opening_balance"], k["week"], k["prev_week"], lt["sales"]] + ud_money + [p["amount"] for p in pay]
    L = [f"TODAY: {converse.fmt_d(t0.date())}, shop time {t0:%H:%M}. Shop: Rahul General Stores, Borivali West. Owner Rahul (call him 'राहुल जी').",
         f"MONEY NOW: {inr(f['opening_balance'])}. Munimji sees {round(f['coverage']['score'] * 100)}% of the shop's money.",
         f"TODAY'S SALES SO FAR: {inr(lt['sales'])} from {lt['count']} payments (expected for full day about {inr(lt['expected_today'])}).",
         f"LAST 7 DAYS SALES: {inr(k['week'])} (week before {inr(k['prev_week'])}, change {k['week_change_pct']}%). "
         f"Best weekday {k['best_weekday']} (avg {inr(k['best_weekday_avg'])}), slowest {k['slow_weekday']}."]
    if sf:
        drv = ", ".join(f"{d['label']} {inr(d['amount'])}" for d in (sf.get("drivers") or [])[:3] if d.get("amount"))
        L.append(f"SHORTFALL RISK: {converse.fmt_d(sf['date'])}: likely short {inr(sf['gap_p50'])}, bad case {inr(sf['gap_p80'])}, "
                 f"chance {round(sf['probability'] * 100)}%. Main payments: {drv}.")
        money += [sf["gap_p50"], sf["gap_p80"]]
    else:
        L.append("SHORTFALL RISK: none in the next 14 days.")
    L.append("NEXT 7 DAYS (date: expected sales / payments out / likely closing balance): " + "; ".join(
        f"{d['date'][5:]} {d['weekday'][:3]}: {inr(d['inflow_p50'])}/{inr(d['outflow'])}/{inr(d['balance_p50'])}" for d in f["days"][:7]))
    if pay:
        L.append("BILLS DUE: " + "; ".join(f"{p['payee']} {inr(p['amount'])} on {converse.fmt_d(p['due_date'])}" + (" (flexible)" if p["flexible"] else "")
                                         for p in pay[:6]))
    if loans:
        L.append(f"LOAN: {loans[0]['lender']}, daily EDI {inr(edi)}, outstanding {inr(loans[0]['outstanding'])}.")
        money += [edi, loans[0]["outstanding"]]
    L.append(f"UDHAAR OPEN ({len(ud_lines)} customers, total {inr(sum(ud_money))}):" if ud_lines else "UDHAAR OPEN: none recorded.")
    L += ud_lines
    paid_today = db.q("SELECT customer, amount FROM payment_links WHERE merchant_id=%s AND status='paid'", (M,))
    if paid_today:
        L.append("UDHAAR COLLECTED VIA LINKS: " + ", ".join(f"{r['customer']} {inr(r['amount'])}" for r in paid_today))
        money += [r["amount"] for r in paid_today]
    shock = db.kv_get(f"sales_shock:{M}") or {}
    if shock:
        L.append("ALERT: IMD heavy-rain alert for " + ", ".join(shock.keys()) + " (fewer customers expected).")
    known = db.kv_get(f"expected_inflows:{M}", []) or []
    for kk in known:
        L.append(f"EXPECTED MONEY IN: {kk['label']} {inr(kk['amount'])} on {kk['date']}.")
        money.append(kk["amount"])
    y = db.q1("SELECT date, paytm_amt FROM daily_flows WHERE merchant_id=%s ORDER BY date DESC LIMIT 1", (M,))
    if y:
        L.append(f"PAYTM SERVICE: Soundbox online. Yesterday's Paytm QR settlement {inr(y['paytm_amt'])} credited this morning (T+1).")
        money.append(y["paytm_amt"])
    plan = _plan_hint(f, pay)
    if plan:
        L.append("PLAN IDEAS: " + plan["text"])
        money += plan["money"]
    return "\n".join(L), money, agenda(f, pay, plan)


def _plan_hint(f: dict, pay: list[dict]) -> dict | None:
    sf = f["shortfall"]
    if not sf:
        return None
    gday = sf["date"]
    open_ = [u for u in people.open_udhaar(include_link_sent=False)]
    tot = sum(u["amount"] for u in open_)
    flex = [p for p in pay if p["flexible"] and p["due_date"] <= gday]
    money, txt = [], []
    if tot:
        txt.append(f"send Paytm links for udhaar {inr(tot)} (usually ~60% comes in, about {inr(round(tot * 0.6))})")
        money += [tot, round(tot * 0.6)]
    if flex:
        p = max(flex, key=lambda x: x["amount"])
        half = int(p["amount"] * 0.5 // 1000 * 1000)
        txt.append(f"ask {p['payee']} to take {inr(p['amount'] - half)} on {p['due_date']} and {inr(half)} 2-4 days later")
        money += [half, p["amount"] - half]
    remaining = sf["gap_p80"] - round(tot * 0.6) - (money[-2] if flex else 0)
    if remaining > 0:
        txt.append(f"only if still short (about {inr(remaining)} in the bad case): a small 7-day Paytm credit, which Rahul must approve in the app")
        money.append(remaining)
    return {"text": "; ".join(txt), "money": money, "flex": flex}


def agenda(f: dict, pay: list[dict], plan: dict | None) -> list[dict]:
    """What a check-in call should cover, most important first (planned / urgent / follow-up / service / loan-if-needed)."""
    items = []
    sf = f["shortfall"]
    if sf and sf["probability"] >= 0.6:
        items.append({"type": "urgent", "key": "shortfall", "en": f"Money may fall short on {converse.fmt_d(sf['date'])} by about {inr(sf['gap_p50'])}"})
    soon = [p for p in pay if p["due_date"] <= (config.DEMO_TODAY + timedelta(days=5)).isoformat()]
    if soon:
        items.append({"type": "planned", "key": "bills", "en": "Bills in the next 5 days: " + ", ".join(f"{p['payee'].split(':')[0]} {inr(p['amount'])}" for p in soon)})
    items.append({"type": "planned", "key": "week", "en": "This week's sales vs last week"})
    ud = people.open_udhaar()
    unsent = [u for u in ud if u["status"] == "open" and policy.can_remind(u, now().replace(tzinfo=None))[0]]
    unpaid = [u for u in ud if u["status"] == "link_sent"]
    if unsent:
        items.append({"type": "planned", "key": "udhaar_links", "en": f"{len(unsent)} customers owe {inr(sum(u['amount'] for u in unsent))}: send Paytm links?"})
    if unpaid:
        callable_ = [u["customer"] for u in unpaid if (u["profile"] or {}).get("call_ok", True) and not u["meta"].get("dispute")]
        items.append({"type": "follow-up", "key": "udhaar_followup", "en": f"Links sent but not paid yet: {', '.join(u['customer'] for u in unpaid)}"
                      + (f". Ask if Munimji may call {', '.join(callable_)}" if callable_ else "")})
    if plan and plan.get("flex") and sf:
        p = max(plan["flex"], key=lambda x: x["amount"])
        items.append({"type": "urgent" if sf else "planned", "key": "supplier", "en": f"Ask permission to call {p['payee']} to split the {inr(p['amount'])} payment"})
    known = db.kv_get(f"expected_inflows:{M}", []) or []
    if any(k["label"].startswith("Wedding order") for k in known) and not db.q1(
            "SELECT 1 AS x FROM calls WHERE kind='caterer_advance' AND status IN ('ended','scheduled','live')"):
        items.append({"type": "urgent", "key": "advance", "en": "Wedding order: ask Sharma Caterers for an advance so stock can be bought"})
    if db.kv_get(f"sales_shock:{M}"):
        items.append({"type": "urgent", "key": "rain", "en": "Heavy rain alert: fewer customers tomorrow and Monday"})
    items.append({"type": "service", "key": "service", "en": "Paytm service: Soundbox online, yesterday's settlement credited"})
    if plan and "credit" in plan["text"]:
        items.append({"type": "only-if-needed", "key": "loan", "en": "Only if still short after the steps above: a small 7-day credit (approve in app)"})
    return items


def party_facts(c: dict) -> tuple[str, list[float]]:
    """Facts for a call to a customer / supplier / buyer: only what that person may hear about their own account."""
    ref = _j(c["party_ref"])
    p = people.find(c["party_name"]) or {}
    shop_line = "Shop: Rahul General Stores (राहुल जनरल स्टोर्स), Borivali West. Owner Rahul ji."
    t0 = now()
    L = [f"TODAY: {converse.fmt_d(t0.date())}, time {t0:%H:%M}.", shop_line,
         f"YOU ARE CALLING: {c['party_name']} ({p.get('name_local', '')}), {p.get('relation', '')}, {p.get('area', '')}."]
    money: list[float] = []
    if c["kind"] in ("customer_udhaar", "customer_inbound"):
        u = db.q1("SELECT * FROM udhaar WHERE id=%s", (ref.get("udhaar_id"),)) if ref.get("udhaar_id") else None
        if u:
            m = u.get("meta") or {}
            last = db.q1("SELECT created_at FROM payment_links WHERE udhaar_id=%s ORDER BY created_at DESC LIMIT 1", (u["id"],))
            L.append(f"THEIR UDHAAR: {inr(u['amount'])} for {p.get('udhaar_for', 'groceries')} (khata entry {u['given_date']}). "
                     f"Status: {'Paytm link sent on WhatsApp' + (' on ' + last['created_at'].strftime('%d %b') if last else '') + ', not paid yet' if u['status'] == 'link_sent' else u['status']}.")
            if m.get("part_paid"):
                L.append(f"Already paid part: {inr(m['part_paid'])}.")
            if m.get("promise_date"):
                L.append(f"Earlier promise: pay by {m['promise_date']}.")
            money.append(u["amount"])
            lo = 100
            L.append(f"YOU MAY AGREE TO: full {inr(u['amount'])} now by link; or any part (at least {inr(lo)}) now by link plus a date for the rest "
                     f"within {PROMISE_MAX_DAYS} days (by {converse.fmt_d(t0.date() + timedelta(days=PROMISE_MAX_DAYS))}); or a date for the full amount within {PROMISE_MAX_DAYS} days.")
        else:
            L.append("THEIR UDHAAR: nothing open in the khata.")
    if c["kind"] == "supplier_split":
        pb = db.q1("SELECT * FROM payables WHERE id=%s", (ref.get("payable_id"),))
        md = ref.get("mandate") or {}
        if pb:
            L.append(f"BILL: {inr(pb['amount'])} due {converse.fmt_d(pb['due_date'])}. {p.get('terms', '')}.")
            L.append(f"RAHUL'S MANDATE (do not reveal the limits): ASK = pay {inr(md.get('ask_now'))} on {converse.fmt_d(pb['due_date'])} and the rest "
                     f"{inr(pb['amount'] - md.get('ask_now', 0))} on {converse.fmt_d(md.get('ask_date'))}. You may agree to pay-now anywhere from {inr(md.get('min_now'))} "
                     f"to {inr(pb['amount'])}, with the rest on any date after the due date up to {converse.fmt_d(md.get('max_date'))}. Anything else: tell them you'll check with Rahul ji.")
            money += [pb["amount"], md.get("ask_now", 0), md.get("min_now", 0), pb["amount"] - md.get("ask_now", 0), pb["amount"] - md.get("min_now", 0)]
    if c["kind"] == "caterer_advance":
        md = ref.get("mandate") or {}
        L.append(f"ORDER: {p.get('order', 'Wedding order')}. Rahul needs to buy stock worth ₹52,000 by Friday 4 Dec.")
        L.append("PERCENT OF ₹72,000: 20% = ₹14,400; 25% = ₹18,000; 30% = ₹21,600; 40% = ₹28,800; 50% = ₹36,000.")
        L.append(f"ASK: an advance of {inr(md.get('ask'))} (30%) today by Paytm link. You may accept anything from {inr(md.get('min'))} to {inr(md.get('max'))}. "
                 "The rest is paid on delivery as agreed.")
        money += [72000, 52000, md.get("ask", 0), md.get("min", 0), md.get("max", 0), 72000 - md.get("ask", 0)]
    return "\n".join(L), money


# ======================= prompts =======================
P_MERCHANT = """CALL: you phoned Rahul (shop owner) for a check-in. Your opener already asked if he is free.
- If he is busy: offer a time, use schedule_callback (minutes) and end_call politely.
- If he is free: first say the agenda in ONE sentence (e.g. 'आज तीन बातें हैं: ...'), then take one item at a time, give the key number and a clear recommendation, and wait for his answer.
- Answer ANY question about his shop from FACTS (sales, money, bills, who owes what, who a customer is, where they live, what they buy).
- Udhaar links: when he agrees, send only to the people he chose. If he says a number but no names (e.g. 'sirf do ko'), ask which ones. 'Sabko' means all.
- Never call anyone marked NO CALLS. Ask before calling any customer or supplier.
- Mention a loan only if PLAN IDEAS says it may be needed; never push it; he must approve it in the app.
- When the agenda is done and he has no questions: a one-line recap, thank him, end_call.
ACTIONS (only when Rahul clearly agreed in his latest words; never repeat an action a SYSTEM NOTE says is already done):
{"type":"schedule_callback","minutes":30}
{"type":"send_links","names":["Ramesh Patil"]} or {"type":"send_links","all":true}
{"type":"call_customers","names":["Arif Khan"]}   (CUSTOMERS who owe udhaar only)
{"type":"negotiate_supplier","payee":"<payee from BILLS>","pay_now":<₹ to pay on due date>,"later_date":"YYYY-MM-DD"}   (call a SUPPLIER from BILLS to split their bill)
{"type":"ask_caterer_advance"}
{"type":"send_plan_to_app"}
{"type":"note","text":"<something Rahul asked you to remember>"}
JSON: {"say":"<Hindi>","en":"<short English gloss>","free":true|false|null,"actions":[...],"end_call":false}"""

P_MERCHANT_IN = P_MERCHANT.replace("CALL: you phoned Rahul (shop owner) for a check-in. Your opener already asked if he is free.",
                                   "CALL: Rahul (shop owner) phoned the Munimji helpline, e.g. from a basic phone. Help with whatever he asks. "
                                   "If there is an URGENT agenda item he has not asked about, mention it once briefly.").replace(
    "- If he is busy: offer a time, use schedule_callback (minutes) and end_call politely.\n- If he is free: first say the agenda in ONE sentence (e.g. 'आज तीन बातें हैं: ...'), then take one item at a time",
    "- Take one topic at a time")

P_CUSTOMER = """CALL: you phoned a customer of Rahul's shop about their udhaar (money they owe the shop). Your opener asked if you are speaking to them.
- Until they confirm who they are, do NOT mention any amount or what it is about. If it is someone else: apologise, ask nothing, use wrong_person, end_call.
- Once confirmed: politely remind them of the amount and what it was for; offer the Paytm link on WhatsApp.
- If they negotiate (part now, rest later): be flexible and kind. Agree within YOU MAY AGREE TO, send a link for the part now and record the date for the rest. Repeat the agreement in one sentence.
- If they want longer than allowed, or refuse: do not argue or pressure; say you will tell Rahul ji, use escalate_to_merchant.
- If they say they already paid / amount is wrong: apologise, use record_dispute, tell them Rahul ji will check the khata, end.
- If they are in a hard situation: show empathy, never pressure, do NOT send a link unless they offer to pay something; use record_hardship (and record_promise if they give a date).
- Send a link (resend_link) only for an amount they agreed to pay now.
- If they ask what happens if they don't pay (police, telling others, recovery): warmly reassure them nothing like that will ever happen, this is only a friendly reminder from Rahul ji's shop, and continue (do not escalate, do not end).
- If they ask you to waive or reduce the amount: say only Rahul ji can decide that, you will pass on the request (escalate_to_merchant), and offer a link for whatever they want to pay now. Do not end the call for this.
- If they ask about PIN / OTP: tell them never to share a PIN or OTP with anyone, not even Munimji; the link opens their own UPI app where only they enter it.
- If they say don't call: apologise, use opt_out, end.
- Finish within about 6 turns: confirm what was agreed, thank them, end_call.
ACTIONS (only what they clearly agreed to):
{"type":"resend_link","amount":<₹ now>}
{"type":"record_promise","amount":<₹>,"date":"YYYY-MM-DD"}
{"type":"record_dispute","reason":"<their words, short>"}
{"type":"record_hardship","note":"<short>"}
{"type":"opt_out"}
{"type":"escalate_to_merchant","reason":"<short>"}
{"type":"wrong_person"}
JSON: {"say":"<Hindi>","en":"<short English gloss>","identity_confirmed":true|false,"actions":[...],"end_call":false}"""

P_CUSTOMER_IN = """CALL: a customer phoned the shop's Munimji number (e.g. after the WhatsApp payment reminder). Your opener asked who is calling.
- Confirm who they are (name). Only then talk about their account.
- They may ask how much they owe, ask for the link again, promise a date, dispute, or want to place an order / leave a message for Rahul.
- Orders, prices, stock or anything else for Rahul: take the message (take_message) and say Rahul ji will call back.
ACTIONS: {"type":"resend_link","amount":<₹>} {"type":"record_promise","amount":<₹>,"date":"YYYY-MM-DD"} {"type":"record_dispute","reason":"..."}
{"type":"record_hardship","note":"..."} {"type":"take_message","text":"<message for Rahul>"} {"type":"escalate_to_merchant","reason":"..."}
JSON: {"say":"<Hindi>","en":"<short English gloss>","identity_confirmed":true|false,"actions":[...],"end_call":false}"""

P_SUPPLIER = """CALL: you phoned Rahul's supplier to ask, on Rahul's behalf, to split this week's bill (part on the due date, the rest a few days later).
- Be respectful of a long business relationship; explain briefly that a big payment week is coming and Rahul wants to pay on time, in two parts.
- Start with the ASK (amount now + the ask date). Move toward the limits only if they push back, step by step. Never reveal the limits.
- If they counter (more now / earlier date) and it is inside the mandate, agree.
- Use agree_split ONLY after they clearly say yes to a specific amount now and a date for the rest (a question like 'baaki kab doge?' is not a yes: answer it with the ASK date).
- If they refuse or want something outside the mandate: thank them, say you will check with Rahul ji, use escalate_to_merchant (or decline_noted if they simply refuse).
- Confirm the final agreement in one sentence (amount now + date, rest + date), thank them, end_call.
ACTIONS: {"type":"agree_split","pay_now":<₹ on due date>,"later_date":"YYYY-MM-DD"} {"type":"decline_noted","reason":"..."} {"type":"escalate_to_merchant","reason":"..."}
JSON: {"say":"<Hindi>","en":"<short English gloss>","identity_confirmed":true|false,"actions":[...],"end_call":false}"""

P_CATERER = """CALL: you phoned the caterer who placed a big wedding order, on Rahul's behalf: confirm the order and ask for an advance so Rahul can buy the stock.
- Be warm and businesslike. Ask for the advance in ASK; negotiate within the allowed range only. Never reveal the limits.
- First ask; send the advance link (send_advance_link) ONLY after they clearly agree to an amount. Confirm the rest is paid on delivery.
- If they resist, explain why (stock must be bought by Friday) and come down in small steps (30% → 25% → 20%), never jumping to the lowest; escalate only if they finally refuse.
- If they refuse or want less than allowed: say you will check with Rahul ji, use escalate_to_merchant.
ACTIONS: {"type":"send_advance_link","amount":<₹>} {"type":"escalate_to_merchant","reason":"..."}
JSON: {"say":"<Hindi>","en":"<short English gloss>","identity_confirmed":true|false,"actions":[...],"end_call":false}"""

PROMPTS = {"merchant_checkin": P_MERCHANT, "merchant_alert": P_MERCHANT, "merchant_inbound": P_MERCHANT_IN,
           "customer_udhaar": P_CUSTOMER, "customer_inbound": P_CUSTOMER_IN, "supplier_split": P_SUPPLIER, "caterer_advance": P_CATERER}


def opener(c: dict) -> str:
    k, name = c["kind"], c["party_name"]
    p = people.find(name) or {}
    local = p.get("contact_local") or p.get("name_local") or name
    if k in ("merchant_checkin", "merchant_alert"):
        why = "एक ज़रूरी बात के लिए" if k == "merchant_alert" else "हफ़्ते का हिसाब बताने के लिए"
        return (f"नमस्ते राहुल जी, मैं मुनीमजी, आपका पेटीएम AI सहायक बोल रहा हूँ, {why} कॉल किया है। यह कॉल रिकॉर्ड हो रही है। "
                "क्या अभी दो-तीन मिनट बात कर सकते हैं, या बाद में कॉल करूँ?")
    if k == "merchant_inbound":
        return "नमस्ते राहुल जी, मुनीमजी बोल रहा हूँ। यह कॉल रिकॉर्ड हो रही है। बताइए, क्या मदद करूँ?"
    if k == "customer_inbound":
        return "नमस्ते, राहुल जनरल स्टोर्स, मैं मुनीमजी बोल रहा हूँ, दुकान का AI सहायक। यह कॉल रिकॉर्ड हो रही है। बताइए, किससे बात हो रही है?"
    org = {"supplier_split": p.get("name_local") or name, "caterer_advance": p.get("name_local") or name}.get(k)
    who = f"{local} जी" if k == "customer_udhaar" else f"{local} जी, {org}"
    return (f"नमस्ते, मैं मुनीमजी बोल रहा हूँ, राहुल जनरल स्टोर्स का AI सहायक। यह कॉल रिकॉर्ड हो रही है। "
            f"क्या मेरी बात {who} से हो रही है?")


# ======================= policy (checked before dialing) =======================
def check_policy(kind: str, party_name: str, ref: dict, authorized_by: str | None, override: bool = False) -> dict:
    meta = KINDS[kind]
    t0 = now()
    checks = []

    def add(rule, ok, detail):
        checks.append({"rule": rule, "ok": bool(ok), "detail": detail})

    if meta["party"] == "merchant":
        if meta["direction"] == "outgoing":
            recent = db.q1("SELECT count(*) AS n FROM live_txns WHERE merchant_id=%s AND kind='sale' AND ts > %s",
                           (M, t0 - timedelta(minutes=4)))["n"]
            add("Not during a rush", recent < 4, f"{recent} sales in the last 4 minutes" + (" — call later" if recent >= 4 else ""))
            from . import shop
            h = shop.hours()
            lo, hi_ = shop.talk_windows(h)[0][0], shop.talk_windows(h)[1][1]
            add("Within Rahul's day (opening -1h to closing +90 min)", lo <= f"{t0:%H:%M}" <= hi_,
                f"shop time {t0:%H:%M}; shop hours {h['open']}–{h['close']}")
            add("Consent", True, "Rahul turned on Munimji calls at activation")
    else:
        if meta["direction"] == "outgoing":
            add("Calling hours 8 am–7 pm (RBI fair-practice window)", CALL_HOURS[0] <= t0.hour < CALL_HOURS[1], f"shop time {t0:%H:%M}")
            p = people.find(party_name) or {}
            add("Rahul allows calls to this person", p.get("call_ok", True), p.get("call_block_reason") or "allowed")
            add("Rahul approved this call", bool(authorized_by), authorized_by or "needs Rahul's OK (voice on a call, Bolo, or app)")
            n = db.q1("SELECT count(*) AS n FROM calls WHERE party_name=%s AND direction='outgoing' AND status IN ('ended','missed') "
                      "AND created_at > now() - interval '3 days'", (party_name,))["n"]
            add("Max 1 call per 3 days, 3 attempts", n < 1 or override, f"{n} call(s) in the last 3 days" + (" (presenter override)" if override and n else ""))
            if kind == "customer_udhaar":
                u = db.q1("SELECT * FROM udhaar WHERE id=%s", (ref.get("udhaar_id"),)) if ref.get("udhaar_id") else None
                m = (u or {}).get("meta") or {}
                add("Has open udhaar", bool(u and u["status"] in ("open", "link_sent")), f"{inr(u['amount'])} {u['status']}" if u else "none")
                add("No dispute / opt-out", not (m.get("dispute") or m.get("opted_out")), m.get("dispute") or ("opted out" if m.get("opted_out") else "none"))
                pd = m.get("promise_date")
                add("No promise pending", not (pd and pd >= t0.date().isoformat()), f"promised by {pd}" if pd else "none")
                lk = db.q1("SELECT created_at FROM payment_links WHERE udhaar_id=%s ORDER BY created_at DESC LIMIT 1", (ref.get("udhaar_id"),))
                if lk:
                    age = (datetime.now().astimezone() - lk["created_at"]).days
                    add("WhatsApp link first, call after 3 days", age >= 3 or override,
                        f"link sent {age} day(s) ago" + (" (presenter override for the demo)" if override and age < 3 else ""))
                else:
                    add("WhatsApp link first, call after 3 days", override, "no link sent yet" + (" (presenter override)" if override else ""))
        else:
            add("Incoming call", True, "caller identified by phone number, name confirmed on the call")
    return {"allowed": all(c["ok"] for c in checks), "checks": checks}


# ======================= storage =======================
def _call(cid: int) -> dict:
    c = db.q1("SELECT * FROM calls WHERE id=%s", (cid,))
    if not c:
        raise HTTPException(404, "call not found")
    return c


def _turns(cid: int) -> list[dict]:
    return db.q("SELECT * FROM call_turns WHERE call_id=%s ORDER BY id", (cid,))


def _view(c: dict, turns: bool = False) -> dict:
    out = {k: (v.isoformat() if isinstance(v, datetime) else v) for k, v in c.items()}
    out.update(KINDS.get(c["kind"], {}))
    if isinstance(out.get("party_ref"), dict) and "token" in out["party_ref"]:
        out["party_ref"] = {k: v for k, v in out["party_ref"].items() if k != "token"}   # approval tokens never leave the server
    if c.get("started_at") and c.get("ended_at"):
        out["duration_s"] = int((c["ended_at"] - c["started_at"]).total_seconds())
    if turns:
        out["turns"] = [{**{k: (v.isoformat() if isinstance(v, datetime) else v) for k, v in t.items()}} for t in _turns(c["id"])]
    return out


def _emit(c: dict, turn: dict | None = None):
    events.emit("call_update", {"call": _view(c), "turn": {k: (v.isoformat() if isinstance(v, datetime) else v) for k, v in turn.items()} if turn else None},
                M, persist=False)


def add_turn(cid: int, role: str, text: str, text_en: str | None = None, audio_url: str | None = None, ms: dict | None = None,
             tokens: int = 0, actions: list | None = None, guard: list | None = None) -> dict:
    t = db.q1("INSERT INTO call_turns(call_id,role,text,text_en,audio_url,ms,tokens,actions,guard) VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s) RETURNING *",
              (cid, role, text, text_en, audio_url, db.jdump(ms or {}), tokens, db.jdump(actions or []), db.jdump(guard or [])))
    if tokens:
        db.ex("UPDATE calls SET tokens=tokens+%s WHERE id=%s", (tokens, cid))
    _emit(_call(cid), t)
    return t


def create(kind: str, party_name: str | None = None, ref: dict | None = None, reason: str | None = None,
           authorized_by: str | None = None, minutes_from_now: int = 0, override: bool = False, channel: str = "laptop") -> dict:
    if kind not in KINDS:
        raise HTTPException(422, "unknown call kind")
    meta = KINDS[kind]
    party_name = party_name or ("Rahul Sharma" if meta["party"] == "merchant" else None)
    if not party_name:
        raise HTTPException(422, "who to call?")
    ref = ref or {}
    pol = check_policy(kind, party_name, ref, authorized_by, override)
    ag = []
    if meta["party"] == "merchant":
        try:
            _, _, ag = merchant_facts()
        except Exception as e:
            events.trace("calls: agenda failed", {"error": str(e)[:120]}, via="calls")
    status = "scheduled" if pol["allowed"] else "blocked"
    c = db.q1("INSERT INTO calls(merchant_id,kind,direction,party_type,party_name,party_ref,reason,agenda,status,scheduled_for,"
              "authorized_by,policy,channel,state) VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) RETURNING *",
              (M, kind, meta["direction"], meta["party"], party_name, db.jdump(ref), reason or meta["title"], db.jdump(ag), status,
               now() + timedelta(minutes=minutes_from_now), authorized_by, db.jdump(pol), channel,
               db.jdump({"override": override})))
    events.trace(f"call: {status}", {"kind": kind, "to": party_name, "reason": c["reason"],
                                     "failed": [x["rule"] for x in pol["checks"] if not x["ok"]]}, via="calls")
    _emit(c)
    return c


# ======================= the live call =======================
def _audio(text: str) -> str:
    from urllib.parse import quote
    return f"/api/tts/stream?lang=hi&text={quote(text)}"


def start(cid: int) -> dict:
    c = _call(cid)
    if c["status"] == "blocked":
        st = _j(c["state"])
        pol = check_policy(c["kind"], c["party_name"], _j(c["party_ref"]), c["authorized_by"], st.get("override", False))
        db.ex("UPDATE calls SET policy=%s WHERE id=%s", (db.jdump(pol), cid))
        if not pol["allowed"]:
            raise HTTPException(409, "Blocked by policy: " + "; ".join(f"{x['rule']} ({x['detail']})" for x in pol["checks"] if not x["ok"]))
    if c["status"] in ("live", "ended"):
        return _view(c, turns=True)
    db.ex("UPDATE calls SET status='live', started_at=now(), attempts=attempts+1 WHERE id=%s", (cid,))
    line = opener(c)
    add_turn(cid, "agent", line, text_en="Opening: who Munimji is, AI + recording disclosure, purpose.", audio_url=_audio(line))
    if KINDS[c["kind"]]["party"] == "merchant":
        ag = _j(c["agenda"])
        if ag:
            add_turn(cid, "system", "Agenda for this call: " + " | ".join(f"[{a['type']}] {a['en']}" for a in ag))
    return _view(_call(cid), turns=True)


def _facts_for(c: dict) -> tuple[str, list[float]]:
    if KINDS[c["kind"]]["party"] == "merchant":
        txt, money, _ = merchant_facts()
        return txt, money
    return party_facts(c)


def turn(cid: int, text: str, ms: dict | None = None) -> dict:
    """The other person said `text`. Munimji answers (guarded), acts (bounded), maybe ends the call."""
    c = _call(cid)
    if c["status"] != "live":
        raise HTTPException(409, f"call is {c['status']}")
    text = (text or "").strip()[:500]
    add_turn(cid, "party", text, ms=ms)
    t0 = time.time()
    role = ROLE[KINDS[c["kind"]]["party"]]
    facts, money = _facts_for(c)
    st = _j(c["state"])
    history = converse.history_msgs(_turns(cid))
    sys = f"{converse.COMMON_RULES}\n\n{PROMPTS[c['kind']]}\n\nFACTS:\n{facts}"
    try:
        data, meta = converse.llm_json(sys, history, max_out=380)
    except Exception as e:
        line = "माफ़ कीजिए, लाइन में थोड़ी दिक्कत है। मैं थोड़ी देर में दोबारा कॉल करता हूँ।"
        t = add_turn(cid, "agent", line, text_en="LLM unavailable: polite retry later", audio_url=_audio(line),
                     guard=[{"rule": "fallback", "kind": "llm_error", "text": str(e)[:100]}])
        return _finish(cid, "LLM unavailable", t)
    if data.get("identity_confirmed") is True:
        st["identity"] = True
    if data.get("free") is not None and role == "merchant":
        st["free"] = data["free"]
    db.ex("UPDATE calls SET state=%s WHERE id=%s", (db.jdump(st), cid))
    hide = role != "merchant" and not st.get("identity") and c["direction"] == "outgoing"
    prior = _turns(cid)
    said = sorted({n for t in prior if t["role"] == "party" for n in converse.numbers_of(t["text"]) if n >= 50})
    acted = [round(_num(a.get(k))) for t in prior for a in (_j(t["actions"]) or []) if a.get("ok")
             for k in ("amount", "pay_now", "deferred") if a.get(k)]
    allowed = converse.money_allowed(facts, money + said + acted, set(said) | set(acted))
    say, flags = converse.check_say(data.get("say", ""), allowed, role, hide_money=hide)
    say = converse.speak_dates(say)
    results = []
    done = set(st.get("done") or [])
    for a in (data.get("actions") or [])[:4]:
        key = a.get("type", "")
        sig = key + ":" + str(round(_num(a.get("amount") or a.get("pay_now")))) if key in ("resend_link", "record_promise", "send_advance_link") else key
        if sig in done and key not in ("send_links", "call_customers", "note", "schedule_callback"):
            continue      # the model sometimes repeats an action on its goodbye turn
        key = sig
        try:
            r = execute(c, a, st)
            if r.get("ok"):
                done.add(key)
                st["done"] = sorted(done)
                db.ex("UPDATE calls SET state=%s WHERE id=%s", (db.jdump(st), cid))
        except Exception as e:
            r = {"ok": False, "type": a.get("type"), "error": str(e)[:160]}
        results.append(r)
        if r.get("override_say"):
            say = r["override_say"]
    prom = next((r for r in results if r.get("ok") and r.get("type") == "record_promise"), None)
    if prom:   # what Munimji says must match what was recorded (the model sometimes says another date)
        d = date.fromisoformat(prom["date"])
        if f"{d.day} दिसंबर" not in say and f"{d.day} नवंबर" not in say:
            link = next((r for r in results if r.get("ok") and r.get("type") == "resend_link"), None)
            first = (people.find(c["party_name"]) or {}).get("name_local", c["party_name"]).split()[0]
            say = (f"ठीक है {first} जी, " + (f"{inr(link['amount'])} का पेटीएम लिंक व्हाट्सऐप पर भेज दिया है, और " if link else "")
                   + f"{inr(prom['amount'])} {people.hi_day(d)} तक, यह नोट कर लिया है। धन्यवाद।")
    end = bool(data.get("end_call")) or any(r.get("end") for r in results)
    ms2 = {**(ms or {}), "brain_ms": int((time.time() - t0) * 1000), "llm_ms": meta["ms"], "model": meta["model"]}
    t = add_turn(cid, "agent", say, text_en=data.get("en"), audio_url=_audio(say), ms=ms2, tokens=meta["tokens"],
                 actions=results, guard=flags)
    for r in results:
        if r.get("note"):
            add_turn(cid, "system", r["note"])
    if flags:
        events.trace("call guardrail", {"call": cid, "flags": [f["kind"] for f in flags]}, via="policy")
    if end:
        return _finish(cid, "completed", t)
    return {"call": _view(_call(cid)), "say": say, "audio_url": t["audio_url"], "end": False, "turn": _tv(t)}


def _tv(t):
    return {k: (v.isoformat() if isinstance(v, datetime) else v) for k, v in t.items()}


def _finish(cid: int, why: str, last_turn: dict | None = None) -> dict:
    c = end(cid, why)
    return {"call": c, "say": last_turn["text"] if last_turn else None, "audio_url": last_turn["audio_url"] if last_turn else None,
            "end": True, "turn": _tv(last_turn) if last_turn else None}


# ======================= actions (bounded, through the same tools as the app) =======================
YES_RX = __import__("re").compile(r"(haan|haa\b|han\b|ha\b|\byes\b|\bok(ay)?\b|theek|thik|bilkul|zaroor|bhej|kar do|de dunga|de dungi|"
                                   r"हाँ|हां|ठीक|भेज|दे दूंगा|दे दूँगा|कर दूंगा|done|chalega|चलेगा)", 2)
NO_RX = __import__("re").compile(r"(nahi|nahin|nhi|mat\b|no\b|can'?t|cannot|नहीं|मत|mushkil|मुश्किल)", 2)


def _consented(cid: int, amt: float, pct_of: float | None = None) -> bool:
    """A link only after the person agreed: they named the amount (or that % of the order), or said yes right after
    Munimji proposed exactly this amount. 'Haan, Vinod bol raha hoon' answering 'is this Vinod?' is not consent."""
    ts = [t for t in _turns(cid) if t["role"] in ("agent", "party")]
    party = [t for t in ts if t["role"] == "party"]
    if not party:
        return False
    said = {n for t in party for n in converse.numbers_of(t["text"])}
    if any(abs(amt - n) <= 1 for n in said):
        return True
    if pct_of and any(abs(amt - pct_of * n / 100) <= 1 for n in said if 0 < n <= 100):
        return True
    last = party[-1]["text"]
    i = ts.index(party[-1])
    prev_agent = next((t["text"] for t in reversed(ts[:i]) if t["role"] == "agent"), "")
    proposed = any(abs(amt - n) <= 1 for n in converse.numbers_of(prev_agent))
    return bool(proposed and YES_RX.search(last) and not NO_RX.search(last))


def _num(x) -> float:
    """'₹14,100' / '14100' / 14100.0 -> 14100.0 (LLM actions are not always clean numbers)."""
    if isinstance(x, (int, float)):
        return float(x)
    import re
    m = re.search(r"\d[\d,]*(\.\d+)?", str(x or ""))
    return float(m.group(0).replace(",", "")) if m else 0.0


def _udhaar_rows(statuses=("open", "link_sent")):
    return [u for u in people.open_udhaar() if u["status"] in statuses]


def execute(c: dict, a: dict, st: dict) -> dict:
    typ = a.get("type")
    kind, ref = c["kind"], _j(c["party_ref"])
    party = KINDS[kind]["party"]
    allowed_types = {
        "merchant": {"schedule_callback", "send_links", "call_customers", "negotiate_supplier", "ask_caterer_advance", "send_plan_to_app", "note"},
        "customer": {"resend_link", "record_promise", "record_dispute", "record_hardship", "opt_out", "escalate_to_merchant", "wrong_person", "take_message"},
        "supplier": {"agree_split", "decline_noted", "escalate_to_merchant"},
        "buyer": {"send_advance_link", "escalate_to_merchant"},
    }[party]
    if typ not in allowed_types:
        return {"ok": False, "type": typ, "error": "action not allowed on this call"}
    via = f"call#{c['id']}"
    today = now().date()

    # ---- merchant ----
    if typ == "schedule_callback":
        mins = max(5, min(int(a.get("minutes") or 30), 24 * 60))
        n = create(kind if kind != "merchant_inbound" else "merchant_checkin", c["party_name"], reason=f"Callback ({mins} min): {c['reason']}",
                   minutes_from_now=mins, channel=c.get("channel") or "laptop")
        return {"ok": True, "type": typ, "call_id": n["id"], "minutes": mins, "end": True,
                "note": f"Callback scheduled in {mins} minutes (call #{n['id']})."}
    if typ == "send_links":
        rows = _udhaar_rows(("open",))
        pick = rows if a.get("all") else people.by_names(a.get("names") or [], rows)
        if not pick:
            already = people.by_names(a.get("names") or [], _udhaar_rows(("link_sent",)))
            return {"ok": False, "type": typ, "error": "no matching open udhaar" + (" (link already sent)" if already else ""),
                    "note": "No link sent: " + ("link was already sent to " + ", ".join(u["customer"] for u in already) if already else "names not found in open udhaar")}
        act = db.q1("INSERT INTO actions(merchant_id,kind,title,amount,status,detail) VALUES(%s,'collect_udhaar',%s,%s,'proposed',%s) RETURNING id",
                    (M, f"Remind {len(pick)} customers (voice, {via})", sum(u["amount"] for u in pick),
                     db.jdump({"source": "voice_call", "call_id": c["id"], "names": [u["customer"] for u in pick]})))
        tok = policy.issue_token(act["id"])      # Rahul's spoken yes on a recorded call = approval for reminders (not money movement)
        r = tools.send_udhaar_links(M, action_id=act["id"], approval_token=tok, via=via, only_ids=[u["id"] for u in pick])
        sent = [s["customer"] for s in r["sent"]]
        return {"ok": True, "type": typ, "sent": sent, "skipped": r["skipped"],
                "note": f"WhatsApp Paytm links sent to {', '.join(sent) or 'nobody'} ({inr(sum(s['amount'] for s in r['sent']))})."
                        + (f" Skipped: {', '.join(x['customer'] + ' (' + x['reason'] + ')' for x in r['skipped'])}." if r["skipped"] else "")}
    if typ == "call_customers":
        rows = _udhaar_rows()
        pick = people.by_names(a.get("names") or [], rows)
        if not pick:      # 'Shree Ganesh se baat kar lo' sometimes comes as call_customers: route it to the supplier
            names = " ".join(a.get("names") or []).lower()
            if any(w in names for w in ("ganesh", "dairy", "om sai", "distributor", "supplier")):
                return execute(c, {"type": "negotiate_supplier", "payee": a["names"][0]}, st)
        made = []
        for u in pick:
            if db.q1("SELECT 1 AS x FROM calls WHERE kind='customer_udhaar' AND party_ref->>'udhaar_id'=%s AND status IN ('scheduled','live')",
                     (str(u["id"]),)):
                continue
            n = create("customer_udhaar", u["customer"], {"udhaar_id": u["id"]}, reason=f"Udhaar follow-up {inr(u['amount'])}",
                       authorized_by=f"Rahul (voice, {via})", override=True)
            made.append({"name": u["customer"], "call_id": n["id"], "status": n["status"],
                         "blocked": [x["detail"] for x in _j(n["policy"])["checks"] if not x["ok"]]})
        return {"ok": bool(made), "type": typ, "calls": made,
                "note": "Follow-up calls: " + ", ".join(f"{m['name']} → {m['status']}" + (f" ({'; '.join(m['blocked'])})" if m["blocked"] else "")
                                                         for m in made) if made else "No matching customer."}
    if typ == "negotiate_supplier":
        pays = tools.get_payables(M)["payables"]
        hit = [p for p in pays if p["flexible"] and (a.get("payee") or "").lower()[:10] in p["payee"].lower()] or \
              [p for p in pays if p["flexible"] and p["payee"].split()[0].lower() in (a.get("payee") or "").lower()]
        if not hit:
            return {"ok": False, "type": typ, "error": "no flexible bill for that supplier", "note": "That bill can't be split (not flexible)."}
        p = hit[0]
        dup = db.q1("SELECT id FROM calls WHERE kind='supplier_split' AND party_ref->>'payable_id'=%s AND status IN ('scheduled','live','ended')",
                    (str(p["id"]),))
        if dup:
            return {"ok": True, "type": typ, "call_id": dup["id"], "duplicate": True, "note": None}
        ask_now = int(min(max((_num(a.get("pay_now")) or p["amount"] * 0.5), p["amount"] * 0.3), p["amount"]) // 100 * 100)
        due = date.fromisoformat(p["due_date"])
        try:
            ask_date = date.fromisoformat(a.get("later_date")) if a.get("later_date") else due + timedelta(days=2)
        except ValueError:
            ask_date = due + timedelta(days=2)
        ask_date = min(max(ask_date, due + timedelta(days=1)), due + timedelta(days=7))
        mandate = {"ask_now": ask_now, "ask_date": ask_date.isoformat(), "min_now": int(p["amount"] * 0.4 // 100 * 100),
                   "max_date": (ask_date + timedelta(days=2)).isoformat()}
        act = db.q1("INSERT INTO actions(merchant_id,kind,title,amount,status,detail) VALUES(%s,'reschedule_payable',%s,%s,'proposed',%s) RETURNING id",
                    (M, f"Negotiate split with {p['payee']}", p["amount"] - ask_now, db.jdump({"source": "voice_call", "call_id": c["id"], "mandate": mandate})))
        tok = policy.issue_token(act["id"])
        sup = people.find(p["payee"]) or {"name": p["payee"]}
        n = create("supplier_split", sup["name"], {"payable_id": p["id"], "mandate": mandate, "action_id": act["id"], "token": tok},
                   reason=f"Split {inr(p['amount'])}: {inr(ask_now)} on {p['due_date']}, rest by {ask_date}", authorized_by=f"Rahul (voice, {via})")
        return {"ok": True, "type": typ, "call_id": n["id"], "mandate": mandate,
                "note": f"Supplier call to {sup['name']} ready (#{n['id']}): ask {inr(ask_now)} on {p['due_date']}, rest {inr(p['amount'] - ask_now)} on {ask_date}."}
    if typ == "ask_caterer_advance":
        dup = db.q1("SELECT id FROM calls WHERE kind='caterer_advance' AND status IN ('scheduled','live','ended') AND authorized_by IS NOT NULL")
        if dup:
            return {"ok": True, "type": typ, "call_id": dup["id"], "duplicate": True, "note": None}
        return {"ok": True, "type": typ, **_caterer_call(f"Rahul (voice, {via})")}
    if typ == "send_plan_to_app":
        events.emit("munimji_note", {"text": "कॉल पर बताया प्लान ऐप के मुनीमजी टैब में है, वहाँ 'हाँ' दबाकर मंज़ूरी दीजिए।", "why": "Plan from the call"}, M)
        events.emit("plan_suggested", {"from_call": c["id"]}, M)
        return {"ok": True, "type": typ, "note": "Plan sent to the app for approval (money moves only after Rahul taps yes)."}
    if typ == "note":
        return {"ok": True, "type": typ, "note": f"Noted for Rahul: {str(a.get('text'))[:120]}"}

    # ---- customer ----
    u = db.q1("SELECT * FROM udhaar WHERE id=%s", (ref.get("udhaar_id"),)) if ref.get("udhaar_id") else None
    if kind == "customer_inbound" and not u:
        rows = people.match(c["party_name"], _udhaar_rows())
        u = db.q1("SELECT * FROM udhaar WHERE id=%s", (rows[0]["id"],)) if rows else None
    if typ in ("resend_link", "record_promise") and not st.get("identity"):
        return {"ok": False, "type": typ, "error": "identity not confirmed yet"}
    if typ == "resend_link":
        if not u:
            return {"ok": False, "type": typ, "error": "no open udhaar"}
        amt = round(_num(a.get("amount")) or u["amount"])
        if not _consented(c["id"], amt):     # never push a link on someone who has not agreed to pay (hardship, refusal, still deciding)
            return {"ok": False, "type": typ, "error": "person has not agreed to pay this amount",
                    "override_say": "कोई बात नहीं जी, आराम से। जब हो सके, थोड़ा-थोड़ा भी दे सकते हैं, लिंक व्हाट्सऐप पर है। मैं राहुल जी को बता दूँगा।",
                    "note": "Link not re-sent: the person had not agreed to pay (consent rule)."}
        if amt < 100 or amt > u["amount"] + 1:
            return {"ok": False, "type": typ, "error": f"amount {amt} outside ₹100–{inr(u['amount'])}"}
        s = tools.create_payment_link(M, u["customer"], amt, "udhaar", u["id"], via=via)
        return {"ok": True, "type": typ, "amount": amt, "link_id": s["link_id"], "note": f"Paytm link for {inr(amt)} sent on WhatsApp."}
    if typ == "record_promise":
        if not u:
            return {"ok": False, "type": typ, "error": "no open udhaar"}
        try:
            d = date.fromisoformat(a.get("date"))
        except Exception:
            d = None
        heard = None      # the person's own words win over the model's date arithmetic ('agle Friday' = Fri 4 Dec)
        for t in reversed([t for t in _turns(c["id"]) if t["role"] == "party"][-3:]):
            heard = people.parse_when(t["text"], today)
            if heard and heard != today:
                break
        if heard and heard != today and heard != d:
            d = heard
        amt = round(_num(a.get("amount")) or u["amount"])
        if not d or d < today or d > today + timedelta(days=PROMISE_MAX_DAYS) or amt <= 0 or amt > u["amount"] + 1:
            return {"ok": False, "type": typ, "error": "promise outside bounds", "end": False,
                    "override_say": "इतनी देर की बात मैं राहुल जी से पूछकर बताता हूँ। आप जितना जल्दी हो सके, लिंक से दे दीजिए।",
                    "note": f"Promise outside policy ({a.get('date')}, {amt}) → escalated to Rahul."}
        m = dict(u.get("meta") or {})
        m.update({"promise_date": d.isoformat(), "promise_amount": amt, "promise_via": f"call #{c['id']}"})
        db.ex("UPDATE udhaar SET meta=%s WHERE id=%s", (db.jdump(m), u["id"]))
        return {"ok": True, "type": typ, "date": d.isoformat(), "amount": amt, "note": f"Promise recorded: {inr(amt)} by {people.hi_day(d)} ({d})."}
    if typ in ("record_dispute", "record_hardship", "opt_out", "wrong_person", "escalate_to_merchant", "take_message", "decline_noted"):
        txt = str(a.get("reason") or a.get("note") or a.get("text") or "")[:160]
        if u and typ in ("record_dispute", "record_hardship", "opt_out"):
            m = dict(u.get("meta") or {})
            m.update({"record_dispute": {"dispute": txt or "disputes the amount", "reminders_paused": True},
                      "record_hardship": {"hardship": txt or "hard month", "reminders_paused": True},
                      "opt_out": {"opted_out": True, "reminders_paused": True}}[typ])
            db.ex("UPDATE udhaar SET meta=%s WHERE id=%s", (db.jdump(m), u["id"]))
        msg = {"record_dispute": f"⚠ {c['party_name']} ने कॉल पर कहा: \"{txt}\"। खाता जाँच लीजिए, तब तक रिमाइंडर बंद।",
               "record_hardship": f"{c['party_name']} अभी मुश्किल में हैं ({txt})। मुनीमजी ने दबाव नहीं डाला।",
               "opt_out": f"{c['party_name']} ने कॉल/मैसेज बंद करने को कहा। आगे से मुनीमजी संपर्क नहीं करेगा।",
               "wrong_person": f"{c['party_name']} के नंबर पर कोई और मिला। नंबर जाँच लीजिए।",
               "escalate_to_merchant": f"कॉल ({c['party_name']}): आपसे बात करनी होगी: {txt}",
               "take_message": f"📩 {c['party_name']} का संदेश: {txt}",
               "decline_noted": f"{c['party_name']} ने बात नहीं मानी: {txt}। आप ख़ुद बात कर लें।"}[typ]
        events.emit("munimji_note", {"text": msg, "why": f"Munimji call #{c['id']}"}, M)
        return {"ok": True, "type": typ, "end": typ in ("record_dispute", "opt_out", "wrong_person"), "note": f"{typ.replace('_', ' ')}: {txt or c['party_name']} → told Rahul privately."}

    # ---- supplier ----
    if typ == "agree_split":
        pb = db.q1("SELECT * FROM payables WHERE id=%s", (ref.get("payable_id"),))
        md = ref.get("mandate") or {}
        try:
            later = date.fromisoformat(a.get("later_date"))
        except Exception:
            later = None
        now_amt = round(_num(a.get("pay_now")))
        if not pb or not later or now_amt < md.get("min_now", 0) or now_amt > pb["amount"] or later.isoformat() > md.get("max_date", "") \
                or later <= pb["due_date"]:
            return {"ok": False, "type": typ, "error": "outside Rahul's mandate",
                    "override_say": "जी, यह मैं राहुल जी से पूछकर आपको आज ही बताता हूँ। धन्यवाद।",
                    "note": f"Supplier asked for {inr(now_amt)} now / rest {later}: outside mandate → Rahul decides.", "end": True}
        r = tools.reschedule_payable(pb["id"], later.isoformat(), pb["amount"] - now_amt, action_id=ref.get("action_id"),
                                     approval_token=ref.get("token"), via=via)
        whatsapp.send(c["party_name"], f"{r['supplier_message']} (baat {now():%d %b} ko phone par hui) {whatsapp.MUNIMJI_SIGN}")
        events.emit("munimji_note", {"text": f"✅ {c['party_name']} मान गए: {inr(now_amt)} {pb['due_date']:%d %b} को, बाकी {inr(pb['amount'] - now_amt)} {later:%d %b} को।",
                                     "why": f"Supplier call #{c['id']}"}, M)
        return {"ok": True, "type": typ, "pay_now": now_amt, "deferred": pb["amount"] - now_amt, "later_date": later.isoformat(),
                "note": f"Agreed: {inr(now_amt)} on {pb['due_date']}, {inr(pb['amount'] - now_amt)} on {later}. Forecast updated; confirmation sent on WhatsApp."}

    # ---- bulk buyer ----
    if typ == "send_advance_link":
        md = ref.get("mandate") or {}
        amt = round(_num(a.get("amount")) or md.get("ask", 0))
        if not _consented(c["id"], amt, pct_of=72000):
            return {"ok": False, "type": typ, "error": "not agreed yet", "note": "Advance link held: the caterer has not agreed to this amount yet."}
        db.ex("UPDATE payment_links SET status='cancelled' WHERE purpose='advance' AND customer=%s AND status!='paid'", (c["party_name"],))
        if amt < md.get("min", 0) or amt > md.get("max", 0):
            return {"ok": False, "type": typ, "error": "advance outside range",
                    "override_say": "जी, इतना एडवांस मैं राहुल जी से पूछकर बताता हूँ।", "note": f"Advance {inr(amt)} outside range → Rahul decides."}
        contact = ((people.find(c["party_name"]) or {}).get("contact") or c["party_name"]).split()[0]
        s = tools.create_payment_link(M, c["party_name"], amt, "advance", None,
                                      message=f"Namaste {contact} ji, shaadi ke order (₹72,000) ka advance {inr(amt)} yahan Paytm par bhej dijiye: "
                                              "{url} — Rahul General Stores", via=via)
        return {"ok": True, "type": typ, "amount": amt, "link_id": s["link_id"], "note": f"Advance link {inr(amt)} sent to {c['party_name']} on WhatsApp."}
    return {"ok": False, "type": typ, "error": "not handled"}


def _caterer_call(auth: str) -> dict:
    ask, lo, hi_ = 21600, 14400, 36000          # 30% of ₹72,000; allowed 20–50%
    n = create("caterer_advance", "Sharma Caterers", {"mandate": {"ask": ask, "min": lo, "max": hi_}},
               reason=f"Advance {inr(ask)} on the ₹72,000 wedding order", authorized_by=auth)
    return {"call_id": n["id"], "note": f"Call to Sharma Caterers ready (#{n['id']}): ask advance {inr(ask)} (accept {inr(lo)}–{inr(hi_)})."}


def end(cid: int, why: str = "completed") -> dict:
    c = _call(cid)
    if c["status"] == "ended":
        return _view(c, turns=True)
    turns = _turns(cid)
    acts = [a for t in turns for a in (_j(t["actions"]) or []) if a.get("ok")]
    party_said = [t for t in turns if t["role"] == "party"]
    outcome = {"why": why, "actions": [a["type"] for a in acts], "turns": len(party_said)}
    bits = [a.get("note") for a in acts if a.get("note")]
    if not party_said and why != "completed":
        status, summary = "missed", f"No answer ({why})."
    else:
        status = "ended"
        summary = " ".join(bits) if bits else ("Talked, nothing to act on." if party_said else "Call ended.")
    db.ex("UPDATE calls SET status=%s, ended_at=now(), outcome=%s, summary=%s WHERE id=%s", (status, db.jdump(outcome), summary[:600], cid))
    c = _call(cid)
    dur = int((c["ended_at"] - c["started_at"]).total_seconds()) if c["started_at"] else 0
    if KINDS[c["kind"]]["party"] != "merchant":
        whatsapp.log_call(c["party_name"], f"📞 Munimji call · {dur // 60}:{dur % 60:02d} · {summary[:160]}", cid)
        if party_said:
            events.emit("munimji_note", {"text": f"📞 {c['party_name']} से मुनीमजी की कॉल ({dur // 60}:{dur % 60:02d} मिनट): {summary[:200]}",
                                         "why": f"Call #{cid}"}, M)
    events.trace("call: ended", {"call": cid, "kind": c["kind"], "to": c["party_name"], "status": status, "summary": summary[:120],
                                 "tokens": c["tokens"]}, via="calls")
    _emit(c)
    return _view(c, turns=True)


# ======================= AI plays the other side (demo fallback + tests) =======================
STANCE = {"merchant": "You are Rahul, the shop owner. ", "customer": "You are the customer. ", "supplier": "You are the supplier's owner. ",
          "buyer": "You are the caterer. "}


def simulate_reply(cid: int) -> str:
    c = _call(cid)
    party = KINDS[c["kind"]]["party"]
    p = people.find(c["party_name"]) or people.merchant()
    persona = p.get("persona") or ""
    if party == "merchant":
        persona = people.merchant()["persona"]
    st = _j(c["state"])
    lines = [f"{'Munimji' if t['role'] == 'agent' else 'You'}: {t['text']}" for t in _turns(cid)[-10:] if t["role"] in ("agent", "party")]
    sys = (STANCE[party] + f"Name: {c['party_name']}. Persona: {persona} "
           "Reply as this person on a phone call, in casual spoken Hindi/Hinglish (Devanagari or Roman), 1 short sentence, natural, may ask questions. "
           "Stay consistent with the persona. Never mention being an AI. "
           + ("It is your first reply on a check-in call: say you are busy right now and ask to call later. " if party == "merchant" and c["kind"] == "merchant_checkin"
              and not st.get("busy_said") and c["reason"] and not c["reason"].startswith("Callback") else "")
           + 'JSON: {"say":"..."}')
    data, meta = converse.llm_json(sys, [{"role": "user", "content": "\n".join(lines) + "\nYour reply:"}], max_out=120,
                                   model=config.GROQ_FAST_MODEL)
    if party == "merchant" and not st.get("busy_said"):
        st["busy_said"] = True
        db.ex("UPDATE calls SET state=%s WHERE id=%s", (db.jdump(st), cid))
    return (data.get("say") or "हाँ जी, बोलिए").strip()[:300]


# ======================= what Munimji would call about now =======================
def suggestions() -> list[dict]:
    out = []
    try:
        _, _, ag = merchant_facts()
    except Exception:
        ag = []
    urgent = [a for a in ag if a["type"] == "urgent"]
    out.append({"key": "merchant_checkin", "kind": "merchant_checkin", "line": "merchant", "party_name": "Rahul Sharma",
                "reason": f"Weekly check-in (planned, usually after closing at {__import__('app.shop', fromlist=['hours']).hours()['close']}): "
                          + "; ".join(a["en"] for a in ag[:3]), "agenda": ag, "needs_auth": False})
    if urgent:
        out.append({"key": "merchant_alert", "kind": "merchant_alert", "line": "merchant", "party_name": "Rahul Sharma",
                    "reason": "Urgent: " + urgent[0]["en"], "agenda": ag, "needs_auth": False})
    out.append({"key": "merchant_inbound", "kind": "merchant_inbound", "line": "merchant", "party_name": "Rahul Sharma",
                "reason": "Rahul dials the Munimji helpline from any phone (no smartphone needed)", "needs_auth": False})
    for u in people.open_udhaar():
        if u["status"] != "link_sent":
            continue
        p = u["profile"] or {}
        prior = db.q1("SELECT id, status, authorized_by FROM calls WHERE kind='customer_udhaar' AND party_ref->>'udhaar_id'=%s "
                      "ORDER BY id DESC LIMIT 1", (str(u["id"]),))
        out.append({"key": f"udhaar:{u['id']}", "kind": "customer_udhaar", "line": "customer", "party_name": u["customer"],
                    "ref": {"udhaar_id": u["id"]}, "reason": f"Link for {inr(u['amount'])} not paid yet",
                    "needs_auth": True, "call_ok": p.get("call_ok", True), "block": p.get("call_block_reason"),
                    "meta": u["meta"], "existing": prior})
    f = forecast.cash_forecast(M)
    if f["shortfall"]:
        for pb in tools.get_payables(M)["payables"]:
            if pb["flexible"] and pb["due_date"] <= f["shortfall"]["date"]:
                out.append({"key": f"supplier:{pb['id']}", "kind": "supplier_split", "line": "customer",
                            "party_name": (people.find(pb["payee"]) or {"name": pb["payee"]})["name"], "ref": {"payable_id": pb["id"]},
                            "reason": f"Split {inr(pb['amount'])} due {pb['due_date']} to ease {f['shortfall']['weekday']}", "needs_auth": True})
    if any(k["label"].startswith("Wedding order") for k in (db.kv_get(f"expected_inflows:{M}", []) or [])):
        out.append({"key": "caterer", "kind": "caterer_advance", "line": "customer", "party_name": "Sharma Caterers",
                    "reason": "Ask a 30% advance on the ₹72,000 wedding order", "needs_auth": True})
    for u in people.open_udhaar()[:6]:
        out.append({"key": f"inbound:{u['id']}", "kind": "customer_inbound", "line": "customer", "party_name": u["customer"],
                    "ref": {"udhaar_id": u["id"]}, "reason": "Customer calls the shop's Munimji number back", "needs_auth": False, "inbound": True})
    return out


# ======================= API =======================
@router.get("")
def list_calls():
    rows = db.q("SELECT * FROM calls WHERE merchant_id=%s ORDER BY id DESC LIMIT 80", (M,))
    from . import telephony
    try:
        sug = suggestions()
    except Exception as e:
        sug = []
        events.trace("calls: suggestions failed", {"error": str(e)[:120]}, via="calls")
    return {"calls": [_view(r) for r in rows], "suggested": sug, "tokens_today": converse.tokens_today(),
            "telephony": telephony.status(), "shop_time": now().isoformat(), "active": tools.is_active(M)}


@router.get("/{cid}")
def get_call(cid: int):
    return _view(_call(cid), turns=True)


class NewCall(BaseModel):
    kind: str
    party_name: str | None = None
    ref: dict | None = None
    approve: bool = False          # presenter taps "Rahul approves" (same as Rahul's OK in the app)
    override: bool = False         # presenter override of the 3-day wait (logged on the call)
    channel: str = "laptop"


@router.post("")
def new_call(b: NewCall):
    if not tools.is_active(M):
        raise HTTPException(409, "Activate Munimji first")
    ref = dict(b.ref or {})
    auth = "Rahul (approved in app)" if b.approve else None
    if b.kind == "supplier_split" and ref.get("payable_id") and not ref.get("mandate"):
        pb = db.q1("SELECT * FROM payables WHERE id=%s", (ref["payable_id"],))
        if not pb:
            raise HTTPException(404, "bill not found")
        ask_now = int(pb["amount"] * 0.5 // 100 * 100)
        ask_date = pb["due_date"] + timedelta(days=2)
        mandate = {"ask_now": ask_now, "ask_date": ask_date.isoformat(), "min_now": int(pb["amount"] * 0.4 // 100 * 100),
                   "max_date": (ask_date + timedelta(days=2)).isoformat()}
        if b.approve:
            act = db.q1("INSERT INTO actions(merchant_id,kind,title,amount,status,detail) VALUES(%s,'reschedule_payable',%s,%s,'proposed',%s) RETURNING id",
                        (M, f"Negotiate split with {pb['payee']}", pb["amount"] - ask_now, db.jdump({"source": "app", "mandate": mandate})))
            ref.update({"action_id": act["id"], "token": policy.issue_token(act["id"])})
        ref["mandate"] = mandate
    if b.kind == "caterer_advance":
        if not b.approve:
            c = create("caterer_advance", "Sharma Caterers", {"mandate": {"ask": 21600, "min": 14400, "max": 36000}},
                       reason="Advance ₹21,600 on the ₹72,000 wedding order")
            return _view(c)
        return _view(_call(_caterer_call(auth)["call_id"]))
    if b.kind == "customer_inbound":
        auth = "incoming call"
    c = create(b.kind, b.party_name, ref, authorized_by=auth, override=b.override, channel=b.channel)
    if b.channel == "twilio" and c["status"] == "scheduled":
        from . import telephony
        telephony.place_call(c)
    return _view(c)


@router.post("/{cid}/approve")
def approve(cid: int):
    """Rahul's OK in the app for a pending outbound call (re-runs the policy)."""
    c = _call(cid)
    st = _j(c["state"])
    db.ex("UPDATE calls SET authorized_by='Rahul (approved in app)' WHERE id=%s", (cid,))
    pol = check_policy(c["kind"], c["party_name"], _j(c["party_ref"]), "Rahul (approved in app)", st.get("override", False))
    db.ex("UPDATE calls SET policy=%s, status=%s WHERE id=%s", (db.jdump(pol), "scheduled" if pol["allowed"] else "blocked", cid))
    c = _call(cid)
    _emit(c)
    return _view(c)


@router.post("/{cid}/start")
def start_route(cid: int):
    return start(cid)


class Say(BaseModel):
    text: str


@router.post("/{cid}/say")
async def say_route(cid: int, b: Say):
    if not b.text.strip():
        raise HTTPException(422, "empty")
    return await run_in_threadpool(turn, cid, b.text, {"input": "typed"})


@router.post("/{cid}/turn")
async def audio_turn(cid: int, file: UploadFile = File(...), lang: str = Form("hi")):
    """Laptop mic: one utterance (webm/opus) -> Whisper STT -> brain -> reply audio."""
    audio = await file.read()
    if len(audio) < 1500:
        raise HTTPException(422, "too short")
    s = await run_in_threadpool(voice.stt, audio, file.filename or "turn.webm", lang)
    if not (s.get("text") or "").strip():
        raise HTTPException(422, "Could not hear anything")
    res = await run_in_threadpool(turn, cid, s["text"], {"stt_ms": s.get("ms"), "input": "voice", "heard_lang": s.get("lang")})
    return {"heard": s["text"], **res}


@router.post("/{cid}/simulate")
async def simulate_route(cid: int):
    """Let the AI play the other person for one turn (noisy venue / rehearsal)."""
    t0 = time.time()
    txt = await run_in_threadpool(simulate_reply, cid)
    res = await run_in_threadpool(turn, cid, txt, {"input": "simulated persona", "persona_ms": int((time.time() - t0) * 1000)})
    return {"heard": txt, **res}


@router.post("/{cid}/end")
def end_route(cid: int, why: str = "hung up"):
    return end(cid, why)


@router.post("/{cid}/decline")
def decline(cid: int):
    """The phone rang out / was declined. A merchant check-in is retried in 30 min automatically."""
    c = _call(cid)
    db.ex("UPDATE calls SET status='missed', ended_at=now(), started_at=coalesce(started_at, now()), summary='No answer' WHERE id=%s", (cid,))
    nxt = None
    if KINDS[c["kind"]]["party"] == "merchant" and c["direction"] == "outgoing":
        nxt = create(c["kind"], c["party_name"], reason=f"Retry: {c['reason']}", minutes_from_now=30)
    _emit(_call(cid))
    return {"call": _view(_call(cid)), "retry": _view(nxt) if nxt else None}
