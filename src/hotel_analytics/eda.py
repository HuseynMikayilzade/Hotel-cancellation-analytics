"""Exploratory analysis: summary statistics (for metrics.json) and one function per figure.

Every plot function takes ``size`` (inches) and an optional ``title``. The deck variant is drawn
at the exact size of its slide box without a title (the finding is set as slide text); the
README / notebook variant is drawn with the finding as its title.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from . import config
from . import labels_az as L
from .features import LEAD_TIME_LABELS
from .formatting import fmt_float, fmt_int, fmt_pct
from .plotting_style import P, add_title, data_label, new_figure, xgrid, ygrid

T = config.TARGET


# --------------------------------------------------------------------------- statistics
def rate_table(df: pd.DataFrame, by: str) -> pd.DataFrame:
    out = df.groupby(by, observed=True)[T].agg(rate="mean", n="size", canceled="sum")
    out["share"] = out["n"] / out["n"].sum()
    return out


def monthly_average(df: pd.DataFrame) -> pd.DataFrame:
    """Average bookings / cancellations per calendar month (each year counted once)."""
    per = (df.groupby(["arrival_date_year", "arrival_month_num"])[T]
             .agg(n="size", canceled="sum").reset_index())
    avg = per.groupby("arrival_month_num")[["n", "canceled"]].mean()
    avg["rate"] = avg["canceled"] / avg["n"]
    avg["years"] = per.groupby("arrival_month_num").size()
    return avg


def nonrefund_profile(df: pd.DataFrame) -> dict:
    """Why do 'Non Refund' bookings cancel almost always? Look at who books them."""
    nr = df[df["deposit_type"] == "Non Refund"]
    rest = df[df["deposit_type"] != "Non Refund"]
    top_agent = nr["agent_id"].value_counts(normalize=True)
    return {
        "n": int(len(nr)),
        "share_of_bookings": float(len(nr) / len(df)),
        "cancel_rate": float(nr[T].mean()),
        "share_portugal": float((nr["country"] == "PRT").mean()),
        "share_portugal_rest": float((rest["country"] == "PRT").mean()),
        "share_groups": float((nr["market_segment"] == "Groups").mean()),
        "share_offline_ta": float((nr["market_segment"] == "Offline TA/TO").mean()),
        "share_duplicated_rows": float(nr.duplicated(keep=False).mean()),
        "share_city_hotel": float((nr["hotel"] == "City Hotel").mean()),
        "median_lead_time": float(nr["lead_time"].median()),
        "median_lead_time_rest": float(rest["lead_time"].median()),
        "top_agent": str(top_agent.index[0]),
        "top_agent_share": float(top_agent.iloc[0]),
        "share_of_all_cancellations": float(nr[T].sum() / df[T].sum()),
    }


def eda_summary(df: pd.DataFrame) -> dict:
    lead = rate_table(df, "lead_time_bucket")
    hotel = rate_table(df, "hotel")
    deposit = rate_table(df, "deposit_type")
    segment = rate_table(df, "market_segment")
    month = monthly_average(df)
    req = rate_table(df.assign(r=df["total_of_special_requests"].clip(upper=3)), "r")
    prev = rate_table(df.assign(p=df["previous_cancellations"].clip(upper=2)), "p")
    return {
        "n_bookings": int(len(df)),
        "n_canceled": int(df[T].sum()),
        "cancel_rate": float(df[T].mean()),
        "cancel_rate_by_hotel": hotel["rate"].to_dict(),
        "bookings_by_hotel": {k: int(v) for k, v in hotel["n"].items()},
        "cancel_rate_by_lead_time": {str(k): float(v) for k, v in lead["rate"].items()},
        "bookings_by_lead_time": {str(k): int(v) for k, v in lead["n"].items()},
        "cancel_rate_by_deposit": deposit["rate"].to_dict(),
        "bookings_by_deposit": {k: int(v) for k, v in deposit["n"].items()},
        "nonrefund": nonrefund_profile(df),
        "cancel_rate_by_segment": segment["rate"].to_dict(),
        "cancel_rate_by_month": {int(k): float(v) for k, v in month["rate"].items()},
        "peak_cancel_month": int(month["rate"].idxmax()),
        "peak_cancel_month_rate": float(month["rate"].max()),
        "low_cancel_month": int(month["rate"].idxmin()),
        "low_cancel_month_rate": float(month["rate"].min()),
        "cancel_rate_by_special_requests": {int(k): float(v) for k, v in req["rate"].items()},
        "cancel_rate_by_previous_cancellations": {int(k): float(v) for k, v in prev["rate"].items()},
        "room_type_changed_cancel_rate": rate_table(df, "room_type_changed")["rate"].to_dict(),
        "parking_cancel_rate": rate_table(
            df.assign(pk=(df["required_car_parking_spaces"] > 0).astype(int)), "pk")["rate"].to_dict(),
    }


# --------------------------------------------------------------------------- figures
def _pct_axis(ax, axis="y", maxval=1.0):
    ticks = np.linspace(0, maxval, 5)
    labels = [fmt_pct(t, 0) for t in ticks]
    if axis == "y":
        ax.set_yticks(ticks, labels)
        ax.set_ylim(0, maxval * 1.08)
    else:
        ax.set_xticks(ticks, labels)
        ax.set_xlim(0, maxval * 1.08)
        ax.spines["bottom"].set_bounds(0, maxval)


def plot_missing_values(missing: list[dict], size, title=None):
    """Share of missing values per column, with the chosen treatment written next to each bar."""
    fig, ax = new_figure(size)
    rows = [m for m in missing if m["column"] in L.MISSING_COLUMNS][::-1]
    names = [L.MISSING_COLUMNS[m["column"]][0] for m in rows]
    shares = [m["missing_pct"] for m in rows]
    y = np.arange(len(rows))
    ax.barh(y, shares, height=0.5, color=P["brass"])
    for yi, m in zip(y, rows):
        label = f"{fmt_pct(m['missing_pct'], 1 if m['missing_pct'] >= 0.001 else 3)}  ·  {fmt_int(m['missing'])} {L.LEGEND['rows']}"
        data_label(ax, max(m["missing_pct"], 0) + 0.015, yi + 0.06, label, fontsize=10.5)
        ax.text(0.005, yi - 0.38,
                "→ " + L.MISSING_COLUMNS[m["column"]][1], fontsize=10, color=P["stone"], va="center",
                style="italic")
    ax.set_yticks(y, names, fontsize=12)
    ax.tick_params(axis="y", length=0)
    _pct_axis(ax, "x", 1.0)
    ax.set_xlim(0, 1.32)
    ax.spines["left"].set_visible(False)
    ax.set_xlabel(L.AXIS["missing_share"])
    ax.set_ylim(-0.75, len(rows) - 0.4)
    add_title(fig, ax, title)
    return fig


def plot_lead_time(df: pd.DataFrame, size, title=None):
    fig, ax = new_figure(size)
    tab = rate_table(df, "lead_time_bucket").reindex(LEAD_TIME_LABELS)
    x = np.arange(len(tab))
    colors = [P["lost"] if r >= df[T].mean() else P["sand"] for r in tab["rate"]]
    ax.bar(x, tab["rate"], width=0.68, color=colors)
    for xi, r in zip(x, tab["rate"]):
        data_label(ax, xi, r + 0.035, fmt_pct(r, 0), ha="center", fontsize=10)
    avg = df[T].mean()
    ax.axhline(avg, color=P["ink"], lw=0.8, ls=(0, (3, 3)))
    ax.text(-0.45, avg + 0.03, f"{L.LEGEND['average']} {fmt_pct(avg, 0)}", fontsize=9.5, color=P["ink"])
    ax.set_xticks(x, tab.index, fontsize=9.5)
    ax.set_xlabel(L.AXIS["lead_time_days"], fontsize=10)
    _pct_axis(ax, "y", 0.8)
    ax.spines["left"].set_visible(False)
    ax.tick_params(axis="y", length=0)
    ygrid(ax)
    add_title(fig, ax, title)
    return fig


def plot_deposit(df: pd.DataFrame, size, title=None):
    fig, ax = new_figure(size)
    tab = rate_table(df, "deposit_type").reindex(["No Deposit", "Refundable", "Non Refund"])
    y = np.arange(len(tab))
    colors = [P["lost"] if k == "Non Refund" else P["sand"] for k in tab.index]
    ax.barh(y, tab["rate"], height=0.55, color=colors)
    for yi, (k, r) in zip(y, tab.iterrows()):
        data_label(ax, r["rate"] + 0.03, yi, fmt_pct(r["rate"], 0),
                   fontsize=12 if k == "Non Refund" else 10.5,
                   fontweight="bold" if k == "Non Refund" else "normal")
        ax.text(0.01, yi - 0.42, f"{fmt_int(r['n'])} {L.LEGEND['bookings']}", fontsize=9,
                color=P["stone"], va="center")
    ax.set_yticks(y, [L.DEPOSIT[k] for k in tab.index], fontsize=10.5)
    ax.tick_params(axis="y", length=0)
    _pct_axis(ax, "x", 1.0)
    ax.set_xlim(0, 1.25)
    ax.set_ylim(-0.8, len(tab) - 0.45)
    ax.spines["left"].set_visible(False)
    ax.set_xlabel(L.AXIS["cancel_rate"], fontsize=10)
    add_title(fig, ax, title)
    return fig


def plot_seasonality(df: pd.DataFrame, size, title=None):
    """Average bookings per calendar month split into arrived / canceled, rate on top."""
    fig, ax = new_figure(size)
    avg = monthly_average(df)
    x = np.arange(1, 13)
    kept = avg["n"] - avg["canceled"]
    ax.bar(x, kept, width=0.72, color=P["kept"], label=L.LEGEND["arrived"])
    ax.bar(x, avg["canceled"], bottom=kept, width=0.72, color=P["lost"], label=L.LEGEND["canceled"])
    peak, low = avg["rate"].idxmax(), avg["rate"].idxmin()
    for m in (peak, low):
        data_label(ax, m, avg.loc[m, "n"] + 180, fmt_pct(avg.loc[m, "rate"], 0), ha="center",
                   fontsize=9.5, color=P["lost"] if m == peak else P["stone"])
    ax.set_xticks(x, L.MONTH_ABBR_AZ, fontsize=8.5)
    ax.tick_params(axis="x", length=0)
    ymax = avg["n"].max() * 1.18
    ax.set_ylim(0, ymax)
    ax.yaxis.set_major_formatter(lambda v, _: fmt_int(v))
    ax.tick_params(axis="y", labelsize=9)
    ax.spines["left"].set_visible(False)
    ax.tick_params(axis="y", length=0)
    ax.set_ylabel(L.AXIS["bookings_per_month"], fontsize=9.5)
    ygrid(ax)
    ax.legend(loc="upper left", fontsize=8.5, ncols=2, handlelength=0.9, borderaxespad=0.1)
    add_title(fig, ax, title)
    return fig


def plot_segment(df: pd.DataFrame, size, title=None):
    fig, ax = new_figure(size)
    tab = rate_table(df, "market_segment").sort_values("rate")
    y = np.arange(len(tab))
    colors = [P["lost"] if r >= df[T].mean() else P["kept"] for r in tab["rate"]]
    ax.barh(y, tab["rate"], height=0.6, color=colors)
    for yi, (k, r) in zip(y, tab.iterrows()):
        data_label(ax, r["rate"] + 0.012, yi, f"{fmt_pct(r['rate'], 0)}   ({fmt_int(r['n'])})", fontsize=10)
    ax.axvline(df[T].mean(), color=P["ink"], lw=0.8, ls=(0, (3, 3)))
    ax.set_yticks(y, [L.SEGMENT[k] for k in tab.index])
    ax.tick_params(axis="y", length=0)
    _pct_axis(ax, "x", 0.8)
    ax.spines["left"].set_visible(False)
    ax.set_xlabel(L.AXIS["cancel_rate"])
    add_title(fig, ax, title)
    return fig


def plot_requests_history(df: pd.DataFrame, size, title=None):
    fig, (a1, a2) = new_figure(size, ncols=2)
    req = rate_table(df.assign(r=df["total_of_special_requests"].clip(upper=3)), "r")
    prev = rate_table(df.assign(p=df["previous_cancellations"].clip(upper=2)), "p")
    for ax, tab, labels, xlabel in (
        (a1, req, ["0", "1", "2", "3+"], L.AXIS["special_requests"]),
        (a2, prev, ["0", "1", "2+"], L.AXIS["previous_cancellations"]),
    ):
        x = np.arange(len(tab))
        colors = [P["lost"] if r >= df[T].mean() else P["kept"] for r in tab["rate"]]
        ax.bar(x, tab["rate"], width=0.6, color=colors)
        for xi, r in zip(x, tab["rate"]):
            data_label(ax, xi, r + 0.04, fmt_pct(r, 0), ha="center")
        ax.set_xticks(x, labels)
        ax.set_xlabel(xlabel)
        _pct_axis(ax, "y", 1.0)
        ax.spines["left"].set_visible(False)
        ax.tick_params(axis="y", length=0)
        ygrid(ax)
    add_title(fig, a1, title)
    return fig


def plot_lost_revenue(df: pd.DataFrame, size, title=None):
    fig, ax = new_figure(size)
    lost = (df[df[T] == 1].groupby(df["arrival_date"].dt.to_period("M"))["booking_revenue"].sum() / 1e6)
    x = np.arange(len(lost))
    ax.bar(x, lost.values, width=0.75, color=P["lost"])
    labels = [f"{L.MONTH_ABBR_AZ[p.month - 1]}\n{p.year}" if p.month in (1, 7) or i == 0 else
              L.MONTH_ABBR_AZ[p.month - 1] if p.month % 3 == 1 else "" for i, p in enumerate(lost.index)]
    ax.set_xticks(x, labels, fontsize=9)
    ax.yaxis.set_major_formatter(lambda v, _: fmt_float(v, 1))
    ax.set_ylabel(L.AXIS["lost_revenue_month"])
    ax.spines["left"].set_visible(False)
    ax.tick_params(axis="y", length=0)
    ygrid(ax)
    add_title(fig, ax, title)
    return fig


FIGURES = {
    # name: (function, uses_missing_report)
    "missing": plot_missing_values,
    "lead_time": plot_lead_time,
    "seasonality": plot_seasonality,
    "deposit": plot_deposit,
    "segment": plot_segment,
    "requests_history": plot_requests_history,
    "lost_revenue": plot_lost_revenue,
}
