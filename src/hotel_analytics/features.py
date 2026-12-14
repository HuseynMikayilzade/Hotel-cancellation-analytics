"""Derived columns. Every function returns a new DataFrame and leaves the input untouched."""

from __future__ import annotations

import pandas as pd

MONTHS_EN = [
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
]
MONTH_NUMBER = {m: i for i, m in enumerate(MONTHS_EN, start=1)}

LEAD_TIME_BINS = [-1, 7, 30, 90, 180, 365, 10_000]
LEAD_TIME_LABELS = ["0-7", "8-30", "31-90", "91-180", "181-365", "365+"]


def add_arrival_date(df: pd.DataFrame) -> pd.DataFrame:
    """Combine the year / month-name / day columns into one datetime column."""
    out = df.copy()
    out["arrival_month_num"] = out["arrival_date_month"].map(MONTH_NUMBER).astype("int64")
    out["arrival_date"] = pd.to_datetime(dict(
        year=out["arrival_date_year"],
        month=out["arrival_month_num"],
        day=out["arrival_date_day_of_month"],
    ))
    return out


def add_total_nights(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    out["total_nights"] = out["stays_in_weekend_nights"] + out["stays_in_week_nights"]
    return out


def add_total_guests(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    out["total_guests"] = out["adults"] + out["children"] + out["babies"]
    return out


def add_room_type_changed(df: pd.DataFrame) -> pd.DataFrame:
    """1 if the assigned room differs from the reserved one (known only at check-in: EDA only)."""
    out = df.copy()
    out["room_type_changed"] = (out["reserved_room_type"] != out["assigned_room_type"]).astype("int64")
    return out


def add_booking_revenue(df: pd.DataFrame) -> pd.DataFrame:
    """Expected room revenue of the booking: ADR x number of nights (EUR)."""
    out = df.copy()
    out["booking_revenue"] = out["adr"] * out["total_nights"]
    return out


def add_lead_time_bucket(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    out["lead_time_bucket"] = pd.cut(out["lead_time"], bins=LEAD_TIME_BINS, labels=LEAD_TIME_LABELS)
    return out


def build_features(df: pd.DataFrame) -> pd.DataFrame:
    """Apply every derived column in a fixed order."""
    for step in (add_arrival_date, add_total_nights, add_total_guests,
                 add_room_type_changed, add_booking_revenue, add_lead_time_bucket):
        df = step(df)
    return df
