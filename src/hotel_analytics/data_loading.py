"""Loading the raw Hotel Booking Demand CSV and the cleaned parquet."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from . import config

RAW_DTYPES = {
    "hotel": "string",
    "arrival_date_month": "string",
    "meal": "string",
    "country": "string",
    "market_segment": "string",
    "distribution_channel": "string",
    "reserved_room_type": "string",
    "assigned_room_type": "string",
    "deposit_type": "string",
    "customer_type": "string",
    "reservation_status": "string",
    "reservation_status_date": "string",
}


def load_raw(path: Path = config.RAW_CSV) -> pd.DataFrame:
    """Read the original CSV without any modification."""
    return pd.read_csv(path, dtype=RAW_DTYPES)


def dataset_overview(df: pd.DataFrame) -> dict:
    """Facts about the raw file that are quoted in the README and on slide 3."""
    months = {m: i for i, m in enumerate(
        ["January", "February", "March", "April", "May", "June", "July",
         "August", "September", "October", "November", "December"], start=1)}
    dates = pd.to_datetime(dict(
        year=df["arrival_date_year"],
        month=df["arrival_date_month"].map(months),
        day=df["arrival_date_day_of_month"],
    ))
    return {
        "rows": int(len(df)),
        "columns": int(df.shape[1]),
        "hotels": {k: int(v) for k, v in df["hotel"].value_counts().items()},
        "n_hotels": int(df["hotel"].nunique()),
        "n_countries": int(df["country"].nunique()),
        "arrival_start": dates.min().strftime("%Y-%m-%d"),
        "arrival_end": dates.max().strftime("%Y-%m-%d"),
        "year_start": int(dates.min().year),
        "year_end": int(dates.max().year),
        "n_months": int(dates.dt.to_period("M").nunique()),
    }


def save_clean(df: pd.DataFrame, path: Path = config.CLEAN_PARQUET) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(path, index=False)


def load_clean(path: Path = config.CLEAN_PARQUET) -> pd.DataFrame:
    return pd.read_parquet(path)
