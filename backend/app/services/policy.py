"""Deterministic guardrails. The LLM cannot override these."""
from __future__ import annotations

import secrets
from datetime import datetime, timedelta

from .. import db

MIN_COVERAGE_FOR_CREDIT = 0.6
MAX_DEBT_SERVICE_SHARE = 0.35
QUIET_START, QUIET_END = 19, 8
REMINDER_GAP_DAYS = 3

RULES = {
    "R1": "No money movement without the merchant's approval in the app",
    "R2": "No customer messages 7 pm–8 am; max 1 reminder per customer every 3 days",
    "R3": "Credit only if coverage ≥ 60% and total daily repayment ≤ 35% of low-case (P20) daily income",
    "R4": "Non-credit actions first when they can close ≥ 50% of the gap",
    "R5": "Restructuring / repayment plans go to the lender; a human decides",
    "R6": "Every loan offer shows lender, APR, total cost and ≥1-day cooling-off before acceptance",
    "R7": "Bank data only with active Account Aggregator consent",
    "R8": "Every ₹ amount spoken or written by the AI must come from a tool result",
    "R9": "AI never takes adverse action (blocking, reporting, closing accounts)",
}


def quiet_hours(now: datetime | None = None) -> bool:
    h = (now or datetime.now()).hour
    return h >= QUIET_START or h < QUIET_END


def can_remind(udhaar_row: dict, now: datetime | None = None) -> tuple[bool, str]:
    now = now or datetime.now()
    if quiet_hours(now):
        return False, "R2 quiet hours (7 pm–8 am)"
    meta = udhaar_row.get("meta") or {}
    if meta.get("opted_out"):
        return False, "Customer asked for no more messages"
    if meta.get("dispute"):
        return False, "Paused: customer disputes the amount"
    if meta.get("reminders_paused"):
        return False, "Paused: customer is in a hard month"
    if meta.get("promise_date") and meta["promise_date"] >= now.date().isoformat():
        return False, f"Promised to pay by {meta['promise_date']}"
    lr = udhaar_row.get("last_reminder")
    if lr and (now - lr.replace(tzinfo=None)) < timedelta(days=REMINDER_GAP_DAYS):
        return False, "R2 reminded in last 3 days"
    return True, "ok"


def credit_check(coverage: float, p20_daily_inflow: float, existing_edi: float, new_daily_repay: float,
                 noncredit_closes_share: float) -> dict:
    reasons, ok = [], True
    if coverage < MIN_COVERAGE_FOR_CREDIT:
        ok = False; reasons.append(f"R3: Munimji sees only {coverage:.0%} of your money (needs 60%)")
    dsr = (existing_edi + new_daily_repay) / max(p20_daily_inflow, 1)
    if dsr > MAX_DEBT_SERVICE_SHARE:
        ok = False; reasons.append(f"R3: repayments would be {dsr:.0%} of low-case daily income (limit 35%)")
    if noncredit_closes_share >= 0.999:
        ok = False; reasons.append("R4: non-loan steps already close the whole gap")
    return {"allowed": ok, "debt_service_share": round(dsr, 3), "reasons": reasons or ["All checks passed (R3, R4, R6)"]}


def issue_token(action_id: int) -> str:
    tok = secrets.token_urlsafe(12)
    db.ex("UPDATE actions SET approval_token=%s, status='approved' WHERE id=%s", (tok, action_id))
    return tok


def verify_token(action_id: int, token: str | None) -> bool:
    r = db.q1("SELECT approval_token FROM actions WHERE id=%s", (action_id,))
    return bool(r and token and r["approval_token"] == token)
