"""Calendar + weather multipliers shared by the simulator and the forecaster.

These encode *known* effects (festivals, post-festival dip, salary week, rain).
The simulator uses them to generate history; the forecaster passes the same
signals to Chronos-2 as known-future covariates.
"""
from __future__ import annotations

from datetime import date, timedelta
from functools import lru_cache
from pathlib import Path

import pandas as pd

DATA = Path(__file__).resolve().parents[2] / "data"

CATEGORY_FESTIVAL_BOOST = {  # multiplier at peak festival intensity 3
    "kirana": 0.45, "food": 0.25, "mobile": 0.9, "tailor": 0.7,
    "hardware": 0.35, "bakery": 0.8, "pharmacy": 0.1, "salon": 0.5, "apparel": 1.0,
}
CATEGORY_POST_DIP = {  # dip after big festivals (intensity 3)
    "kirana": 0.18, "food": 0.08, "mobile": 0.30, "tailor": 0.35,
    "hardware": 0.15, "bakery": 0.25, "pharmacy": 0.02, "salon": 0.15, "apparel": 0.35,
}
CATEGORY_RAIN_SENS = {"kirana": 0.15, "food": 0.45, "mobile": 0.25, "tailor": 0.2,
                      "hardware": 0.3, "bakery": 0.2, "pharmacy": 0.05, "salon": 0.35, "apparel": 0.3}
WEEKDAY = {"kirana": [0.92, 0.95, 0.95, 0.97, 1.02, 1.08, 1.12],
           "food": [0.95, 0.95, 0.97, 0.98, 1.03, 1.06, 1.06]}


@lru_cache
def festivals() -> pd.DataFrame:
    df = pd.read_csv(DATA / "calendar" / "festivals.csv", parse_dates=["date"])
    df["date"] = df["date"].dt.date
    return df


@lru_cache
def weather() -> dict[date, float]:
    df = pd.read_csv(DATA / "weather" / "mumbai_borivali_daily.csv", parse_dates=["date"])
    return {d.date(): float(p) for d, p in zip(df["date"], df["precip_mm"])}


@lru_cache(maxsize=4096)
def calendar_features(d: date) -> dict:
    """Festival proximity features for a day (used as covariates)."""
    pre = post = 0.0
    name = ""
    for r in festivals().itertuples():
        if r.type == "wedding_season":
            continue
        delta = (d - r.date).days
        if -r.days_before_effect <= delta <= 0:
            w = r.intensity * (1 - abs(delta) / (r.days_before_effect + 1))
            if w > pre:
                pre, name = w, r.name
        if 0 < delta <= max(r.days_after_effect, 14 if r.intensity == 3 else r.days_after_effect):
            span = 14 if r.intensity == 3 else max(r.days_after_effect, 1)
            w = r.intensity * (1 - delta / (span + 1))
            post = max(post, w)
    return {
        "festival_pre": round(pre, 3),
        "festival_post": round(post, 3),
        "salary_week": 1.0 if d.day <= 7 else 0.0,
        "weekday": d.weekday(),
        "rain_mm": weather().get(d, 0.0),
        "festival_name": name,
    }


@lru_cache(maxsize=65536)
def multiplier(d: date, category: str) -> float:
    f = calendar_features(d)
    boost = CATEGORY_FESTIVAL_BOOST.get(category, 0.4) * f["festival_pre"] / 3
    dip = CATEGORY_POST_DIP.get(category, 0.15) * f["festival_post"] / 3
    sal = 0.12 * f["salary_week"]
    rain = f["rain_mm"]
    rs = CATEGORY_RAIN_SENS.get(category, 0.2)
    rain_m = 1.0 - (rs if rain > 50 else rs * 0.5 if rain > 20 else 0.0) - (rs * 0.4 if rain > 100 else 0.0)
    wd = WEEKDAY.get(category, WEEKDAY["kirana"])[d.weekday()]
    return max(0.2, (1 + boost - dip + sal) * rain_m * wd)


def daterange(start: date, end: date):
    d = start
    while d <= end:
        yield d
        d += timedelta(days=1)
