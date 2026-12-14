"""Economic interpretation: revenue lost to cancellations and a targeting (policy) simulation.

We never claim money "saved". The capture curve shows how much of the *revenue at risk*
(risk altında olan gəlir) a hotel could target if it acted only on the riskiest bookings.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from . import config
from . import labels_az as L
from .formatting import fmt_pct
from .plotting_style import P, add_title, new_figure, ygrid

T = config.TARGET

ASSUMPTIONS = [
    "Booking revenue = ADR x (weekend + week nights); taxes, extras (meals, parking) and "
    "cancellation fees are ignored.",
    "Currency is EUR as stated in the dataset; values are nominal 2015-2017 prices.",
    "A canceled booking's revenue is counted as 'at risk', not as 'lost for sure': part of "
    "the room may have been resold or a Non Refund deposit may have been kept.",
    "Duplicate rows are treated as separate rooms (no booking ID exists).",
    "The policy simulation ranks bookings of the test period (May-August 2017) by predicted "
    "probability; it measures what share of cancellations a measure could target, not the "
    "effect of the measure itself.",
]


def lost_revenue(df: pd.DataFrame) -> dict:
    canceled = df[df[T] == 1]
    total = float(df["booking_revenue"].sum())
    lost = float(canceled["booking_revenue"].sum())
    by_hotel = canceled.groupby("hotel")["booking_revenue"].sum()
    total_by_hotel = df.groupby("hotel")["booking_revenue"].sum()
    by_year = canceled.groupby("arrival_date_year")["booking_revenue"].sum()
    monthly = canceled.groupby(canceled["arrival_date"].dt.to_period("M"))["booking_revenue"].sum()
    return {
        "total_booked_revenue": total,
        "lost_revenue": lost,
        "lost_share": lost / total,
        "lost_by_hotel": {k: float(v) for k, v in by_hotel.items()},
        "lost_share_by_hotel": {k: float(by_hotel[k] / total_by_hotel[k]) for k in by_hotel.index},
        "lost_by_year": {int(k): float(v) for k, v in by_year.items()},
        "months_in_year": {int(k): int(v) for k, v in
                           df.groupby("arrival_date_year")["arrival_month_num"].nunique().items()},
        "avg_lost_per_month": float(monthly.mean()),
        "max_lost_month": str(monthly.idxmax()),
        "max_lost_month_value": float(monthly.max()),
        "avg_revenue_per_canceled_booking": float(canceled["booking_revenue"].mean()),
    }


def capture_curve(y_true: np.ndarray, proba: np.ndarray, revenue: np.ndarray,
                  grid: np.ndarray | None = None) -> pd.DataFrame:
    """Share of cancellations / revenue at risk captured when the top-X% riskiest are targeted."""
    grid = np.linspace(0, 1, 101) if grid is None else grid
    order = np.argsort(-proba, kind="stable")
    y = np.asarray(y_true)[order]
    rev_at_risk = (np.asarray(revenue) * np.asarray(y_true))[order]
    cum_c = np.concatenate([[0], np.cumsum(y)]) / y.sum()
    cum_r = np.concatenate([[0], np.cumsum(rev_at_risk)]) / rev_at_risk.sum()
    cum_n = np.concatenate([[0], np.cumsum(np.ones_like(y))])
    idx = np.round(grid * len(y)).astype(int)
    with np.errstate(invalid="ignore", divide="ignore"):
        precision = np.where(cum_n[idx] > 0, (cum_c[idx] * y.sum()) / cum_n[idx], np.nan)
    return pd.DataFrame({"targeted": grid, "cancellations": cum_c[idx],
                         "revenue_at_risk": cum_r[idx], "precision": precision})


def policy_simulation(test: pd.DataFrame, proba: np.ndarray,
                      share: float = config.POLICY_TARGET_SHARE) -> tuple[dict, pd.DataFrame]:
    curve = capture_curve(test[T].values, proba, test["booking_revenue"].values)
    row = curve.iloc[(curve["targeted"] - share).abs().argmin()]
    rev_at_risk_total = float((test["booking_revenue"] * test[T]).sum())
    result = {
        "target_share": share,
        "n_test_bookings": int(len(test)),
        "n_targeted": int(round(share * len(test))),
        "cancellations_captured": float(row["cancellations"]),
        "revenue_at_risk_captured": float(row["revenue_at_risk"]),
        "precision_at_target": float(row["precision"]),
        "lift": float(row["cancellations"] / share),
        "test_revenue_at_risk": rev_at_risk_total,
        "test_revenue_at_risk_targeted": rev_at_risk_total * float(row["revenue_at_risk"]),
        "test_cancellations": int(test[T].sum()),
        "curve_points": {f"{int(round(t * 100))}": {"cancellations": float(c), "revenue_at_risk": float(r)}
                         for t, c, r in curve[["targeted", "cancellations", "revenue_at_risk"]]
                         .iloc[::10].itertuples(index=False)},
    }
    return result, curve


def plot_capture(curve: pd.DataFrame, op: dict, size, title=None):
    fig, ax = new_figure(size)
    ax.plot([0, 1], [0, 1], color=P["sand"], lw=1, ls=(0, (3, 3)))
    ax.plot(curve["targeted"], curve["revenue_at_risk"], color=P["brass"], lw=1.6)
    ax.plot(curve["targeted"], curve["cancellations"], color=P["lost"], lw=2.6)
    x0, y0 = op["target_share"], op["cancellations_captured"]
    ax.plot([x0, x0], [0, y0], color=P["ink"], lw=0.8, ls=(0, (2, 2)))
    ax.plot([0, x0], [y0, y0], color=P["ink"], lw=0.8, ls=(0, (2, 2)))
    ax.scatter([x0], [y0], s=46, color=P["lost"], zorder=5, edgecolor=P["paper"], linewidth=1.2)
    ax.text(x0 + 0.03, y0 - 0.06, f"{fmt_pct(x0, 0)} → {fmt_pct(y0, 0)}", fontsize=12.5,
            fontfamily="Consolas", fontweight="bold", color=P["ink"], va="top")
    # direct labels in the empty area under the diagonal instead of a legend
    for k, (key, color, lw) in enumerate((("cancellations", P["lost"], 2.6),
                                          ("revenue_at_risk", P["brass"], 1.6))):
        yk = 0.17 - 0.08 * k
        ax.plot([0.56, 0.62], [yk, yk], color=color, lw=lw)
        ax.text(0.645, yk, L.LEGEND[key], color=color, fontsize=10.5, va="center")
    ax.text(0.80, 0.70, L.LEGEND["random"], color=P["stone"], fontsize=9.5, rotation=35,
            ha="center", va="center")
    ticks = [0, 0.25, 0.5, 0.75, 1]
    ax.set_xticks(ticks, [fmt_pct(t, 0) for t in ticks])
    ax.set_yticks(ticks, [fmt_pct(t, 0) for t in ticks])
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1.02)
    ax.set_xlabel(L.AXIS["targeted_share"], fontsize=10)
    ax.set_ylabel(L.AXIS["captured_share"], fontsize=10)
    ygrid(ax)
    add_title(fig, ax, title)
    return fig
