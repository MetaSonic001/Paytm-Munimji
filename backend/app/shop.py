"""The shop's own facts the merchant sets in the app: opening and closing time.

Used for: the Soundbox 'Munimji time' windows (before opening, after closing: customers aren't there),
when Munimji may phone Rahul (not during business rush, not late at night), and the agenda wording.
"""
from __future__ import annotations

from datetime import datetime, timedelta

from . import config, db

M = config.DEMO_MERCHANT
DEFAULT = {"open": "08:00", "close": "22:00"}


def _ok(hhmm: str) -> bool:
    try:
        h, m = map(int, hhmm.split(":"))
        return 0 <= h < 24 and 0 <= m < 60
    except Exception:
        return False


def hours(mid: str = M) -> dict:
    h = db.kv_get(f"shop_hours:{mid}") or {}
    return {"open": h.get("open") or DEFAULT["open"], "close": h.get("close") or DEFAULT["close"]}


def _shift(hhmm: str, minutes: int) -> str:
    t = datetime(2000, 1, 1, *map(int, hhmm.split(":"))) + timedelta(minutes=minutes)
    return f"{t:%H:%M}" if t.day == 1 else "23:59"


def talk_windows(h: dict) -> list[list[str]]:
    """'Munimji time' on the Soundbox: the hour before opening and 90 minutes after closing."""
    return [[_shift(h["open"], -60), h["open"]], [h["close"], _shift(h["close"], 90)]]


def set_hours(open_: str, close: str, mid: str = M) -> dict:
    if not (_ok(open_) and _ok(close)) or open_ >= close:
        raise ValueError("opening time must be before closing time (HH:MM)")
    db.kv_set(f"shop_hours:{mid}", {"open": open_, "close": close})
    return hours(mid)


def is_open(t: datetime, mid: str = M) -> bool:
    h = hours(mid)
    return h["open"] <= f"{t:%H:%M}" < h["close"]
