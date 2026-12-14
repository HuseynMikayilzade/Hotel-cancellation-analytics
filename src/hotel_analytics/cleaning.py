"""Data cleaning.

Every step is a small pure function ``step(df) -> (df, record)``. The record documents
what was done, why, and how many rows / cells were affected; :func:`clean` collects the
records into ``reports/cleaning_log.json``.
"""

from __future__ import annotations

from typing import Callable

import pandas as pd

from . import config
from .features import build_features

StepResult = tuple[pd.DataFrame, dict]


def _record(step: str, reason: str, before: pd.DataFrame, after: pd.DataFrame,
            cells: int = 0, action: str = "", **details) -> dict:
    return {
        "step": step,
        "action": action,
        "reason": reason,
        "rows_before": int(len(before)),
        "rows_after": int(len(after)),
        "rows_removed": int(len(before) - len(after)),
        "cells_affected": int(cells),
        **({"details": details} if details else {}),
    }


# --------------------------------------------------------------------------- diagnostics
def missing_value_report(df: pd.DataFrame) -> list[dict]:
    """Count and share of missing values per column (only columns with at least one)."""
    counts = df.isna().sum()
    counts = counts[counts > 0].sort_values(ascending=False)
    return [
        {"column": col, "missing": int(n), "missing_pct": float(n / len(df))}
        for col, n in counts.items()
    ]


# --------------------------------------------------------------------------- missing values
def flag_company(df: pd.DataFrame) -> StepResult:
    """Missing ``company`` means no company paid for the booking -> binary flag, drop the ID."""
    out = df.copy()
    n_missing = int(out["company"].isna().sum())
    out["has_company"] = out["company"].notna().astype("int64")
    out = out.drop(columns="company")
    return out, _record(
        "company -> has_company", action="flag + drop ID",
        reason="Missing means 'no company booked it'; a fake ID would invent information.",
        before=df, after=out, cells=n_missing,
        share_with_company=float(out["has_company"].mean()))


def flag_agent(df: pd.DataFrame) -> StepResult:
    """Missing ``agent`` means no travel agent. Keep a flag plus the ID as a string category;
    the model encoder keeps only the most frequent IDs (learned on the training set)."""
    out = df.copy()
    n_missing = int(out["agent"].isna().sum())
    out["has_agent"] = out["agent"].notna().astype("int64")
    out["agent_id"] = out["agent"].map(lambda a: "none" if pd.isna(a) else str(int(a))).astype("string")
    out = out.drop(columns="agent")
    return out, _record(
        "agent -> has_agent + agent_id", action="flag + category 'none'",
        reason=("Missing means 'no travel agent'. The ID has 300+ values, so the model keeps "
                f"only the top {config.TOP_AGENTS} (fitted on train) and groups the rest."),
        before=df, after=out, cells=n_missing, n_agent_ids=int(df["agent"].nunique()))


def fill_country_unknown(df: pd.DataFrame) -> StepResult:
    out = df.copy()
    n_missing = int(out["country"].isna().sum())
    out["country"] = out["country"].fillna("Unknown")
    return out, _record(
        "country: fill 'Unknown'", action="impute category",
        reason="Few hundred rows; an explicit category keeps them without guessing a nationality.",
        before=df, after=out, cells=n_missing)


def fill_children_zero(df: pd.DataFrame) -> StepResult:
    out = df.copy()
    n_missing = int(out["children"].isna().sum())
    out["children"] = out["children"].fillna(0).astype("int64")
    return out, _record(
        "children: fill 0", action="impute 0",
        reason="Only 4 rows; 0 is the mode (over 90% of bookings have no children).",
        before=df, after=out, cells=n_missing)


# --------------------------------------------------------------------------- hidden missing values
def merge_meal_undefined(df: pd.DataFrame) -> StepResult:
    """Dataset documentation: 'Undefined' and 'SC' both mean no meal package."""
    out = df.copy()
    mask = out["meal"] == "Undefined"
    out.loc[mask, "meal"] = "SC"
    return out, _record(
        "meal: Undefined -> SC", action="recode",
        reason="Per the dataset documentation 'Undefined' and 'SC' both mean no meal package.",
        before=df, after=out, cells=int(mask.sum()))


def drop_undefined_channel(df: pd.DataFrame) -> StepResult:
    mask = (df["market_segment"] == "Undefined") | (df["distribution_channel"] == "Undefined")
    out = df.loc[~mask].copy()
    return out, _record(
        "market_segment / distribution_channel: drop 'Undefined'", action="drop rows",
        reason="A handful of rows with an unknown sales channel; no meaningful category to map to.",
        before=df, after=out)


# --------------------------------------------------------------------------- invalid records
def drop_zero_guests(df: pd.DataFrame) -> StepResult:
    guests = df["adults"] + df["children"].fillna(0) + df["babies"]
    out = df.loc[guests > 0].copy()
    return out, _record(
        "drop bookings with 0 guests", action="drop rows",
        reason="A booking with 0 adults, 0 children and 0 babies cannot be a real stay.",
        before=df, after=out)


def drop_negative_adr(df: pd.DataFrame) -> StepResult:
    out = df.loc[df["adr"] >= 0].copy()
    return out, _record(
        "drop negative ADR", action="drop rows",
        reason="A room price cannot be negative.", before=df, after=out)


def drop_adr_outliers(df: pd.DataFrame, threshold: float = config.ADR_OUTLIER_THRESHOLD) -> StepResult:
    mask = df["adr"] > threshold
    removed_values = sorted(df.loc[mask, "adr"].tolist())
    out = df.loc[~mask].copy()
    below = df.loc[~mask, "adr"]
    return out, _record(
        f"drop ADR > {threshold:g}", action="drop rows",
        reason="A single absurd value (about 10x the next highest), a data-entry error.",
        before=df, after=out, threshold=threshold, removed_values=removed_values,
        next_highest=float(below.max()) if len(below) else None)


def drop_implausible_children(df: pd.DataFrame, limit: int = config.MAX_CHILDREN_OR_BABIES) -> StepResult:
    mask = (df["children"].fillna(0) > limit) | (df["babies"] > limit)
    out = df.loc[~mask].copy()
    return out, _record(
        f"drop children or babies > {limit}", action="drop rows",
        reason="9-10 children or babies with 1-2 adults in one room is a data-entry error.",
        before=df, after=out, limit=limit)


def review_zero_night_stays(df: pd.DataFrame) -> StepResult:
    """Kept: 0-night bookings are day-use / complimentary (ADR is 0), revenue contribution is 0."""
    nights = df["stays_in_weekend_nights"] + df["stays_in_week_nights"]
    mask = nights == 0
    return df.copy(), _record(
        "0-night bookings: keep", action="keep",
        reason=("Day-use or complimentary bookings (ADR is 0 for all of them). They are real "
                "bookings, and their revenue is 0, so they do not distort the revenue figures."),
        before=df, after=df, n_rows=int(mask.sum()),
        max_adr=float(df.loc[mask, "adr"].max()) if mask.any() else None,
        cancel_rate=float(df.loc[mask, config.TARGET].mean()) if mask.any() else None)


def review_duplicates(df: pd.DataFrame) -> StepResult:
    """Kept: there is no booking ID, so identical rows are typically separate rooms of one group."""
    dup_mask = df.duplicated(keep="first")
    any_dup = df.duplicated(keep=False)
    nonrefund = df["deposit_type"] == "Non Refund"
    return df.copy(), _record(
        "duplicate rows: keep", action="keep",
        reason=("No booking ID exists, so identical rows are most likely separate rooms booked "
                "together (group blocks). Dropping them would understate cancellations and revenue."),
        before=df, after=df, n_duplicates=int(dup_mask.sum()),
        duplicate_share=float(dup_mask.mean()),
        cancel_rate_duplicated_rows=float(df.loc[any_dup, config.TARGET].mean()),
        cancel_rate_unique_rows=float(df.loc[~any_dup, config.TARGET].mean()),
        nonrefund_share_duplicated=float(any_dup[nonrefund].mean()) if nonrefund.any() else None,
        group_or_agency_share_of_duplicated=float(
            df.loc[any_dup, "market_segment"].isin(["Groups", "Offline TA/TO"]).mean()) if any_dup.any() else None)


# --------------------------------------------------------------------------- types, features, leakage
def add_derived_columns(df: pd.DataFrame) -> StepResult:
    out = build_features(df)
    new_cols = [c for c in out.columns if c not in df.columns]
    return out, _record(
        "derived columns", action="add",
        reason="arrival_date from year/month/day; total_nights, total_guests, room_type_changed, "
               "booking_revenue = ADR x nights.",
        before=df, after=out, new_columns=new_cols)


def drop_leakage_columns(df: pd.DataFrame) -> StepResult:
    cols = [c for c in config.LEAKAGE_COLUMNS if c in df.columns]
    out = df.drop(columns=cols)
    return out, _record(
        "drop leakage columns", action="drop columns",
        reason=("reservation_status ('Canceled' / 'Check-Out') is the target itself and "
                "reservation_status_date is the date of that outcome. Kept they would give the "
                "model the answer."),
        before=df, after=out, dropped=cols,
        excluded_from_model=config.POST_BOOKING_COLUMNS)


STEPS: list[Callable[[pd.DataFrame], StepResult]] = [
    flag_company,
    flag_agent,
    fill_country_unknown,
    fill_children_zero,
    merge_meal_undefined,
    drop_undefined_channel,
    drop_zero_guests,
    drop_negative_adr,
    drop_adr_outliers,
    drop_implausible_children,
    review_zero_night_stays,
    review_duplicates,
    add_derived_columns,
    drop_leakage_columns,
]


def clean(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Run every cleaning step in order and return the cleaned frame plus the full log."""
    log: dict = {
        "rows_before": int(len(df)),
        "columns_before": int(df.shape[1]),
        "missing_before": missing_value_report(df),
        "steps": [],
    }
    for step in STEPS:
        df, record = step(df)
        log["steps"].append(record)
    df = df.reset_index(drop=True)
    log["rows_after"] = int(len(df))
    log["columns_after"] = int(df.shape[1])
    log["rows_removed"] = log["rows_before"] - log["rows_after"]
    log["rows_removed_pct"] = log["rows_removed"] / log["rows_before"]
    log["missing_after"] = missing_value_report(df)
    return df, log
