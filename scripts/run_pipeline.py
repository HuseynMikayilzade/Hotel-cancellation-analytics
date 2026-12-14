"""Single entry point: raw CSV -> cleaned data -> figures -> models -> metrics.json -> .pptx

Usage (from the repository root, with the venv active):
    python scripts/run_pipeline.py            # everything
    python scripts/run_pipeline.py --no-deck  # analysis only
"""

from __future__ import annotations

import argparse
import json
import random
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from hotel_analytics import cleaning, config, data_loading, economics, eda, modeling  # noqa: E402
from hotel_analytics import labels_az as L  # noqa: E402
from hotel_analytics.plotting_style import DECK_SIZES, README_SIZE, save_figure  # noqa: E402
from check_fonts import check_fonts  # noqa: E402


def _json_default(o):
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating,)):
        return float(o)
    if isinstance(o, np.ndarray):
        return o.tolist()
    return str(o)


def write_json(obj, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2, default=_json_default), encoding="utf-8")


def save_both(name: str, fn, arg, **kw) -> None:
    """README/notebook variant (titled, 8x4.8 in) and, if used on a slide, the deck variant."""
    save_figure(fn(arg, README_SIZE, title=L.TITLES[name], **kw), config.FIGURES / f"{name}.png")
    if name in DECK_SIZES:
        save_figure(fn(arg, DECK_SIZES[name], **kw), config.DECK_FIGURES / f"{name}.png")


def log(msg: str, t0: float) -> None:
    print(f"[{time.perf_counter() - t0:6.1f}s] {msg}", flush=True)


def main(build_deck: bool = True) -> dict:
    t0 = time.perf_counter()
    random.seed(config.RANDOM_SEED)
    np.random.seed(config.RANDOM_SEED)

    # 1. data + cleaning
    raw = data_loading.load_raw()
    overview = data_loading.dataset_overview(raw)
    df, clog = cleaning.clean(raw)
    data_loading.save_clean(df)
    write_json(clog, config.CLEANING_LOG_JSON)
    log(f"cleaned: {clog['rows_before']} -> {clog['rows_after']} rows", t0)

    # 2. EDA
    summary = eda.eda_summary(df)
    for name, fn in eda.FIGURES.items():
        save_both(name, fn, clog["missing_before"] if name == "missing" else df)
    log("EDA figures written", t0)

    # 3. modelling
    res = modeling.run_modeling(df)
    best = res["best"]
    time_res = res["time"]
    save_both("roc", lambda r, size, title=None: modeling.plot_roc(r, best, size, title), time_res)
    save_both("confusion", modeling.plot_confusion, time_res.metrics[best]["confusion"])
    save_both("importance", modeling.plot_importance, res["importance"])
    log(f"models trained; best = {best} "
        f"(time-split ROC-AUC {time_res.metrics[best]['roc_auc']:.3f})", t0)

    # 4. economics
    revenue = economics.lost_revenue(df)
    policy, curve = economics.policy_simulation(time_res.test, time_res.proba[best])
    save_both("capture", lambda c, size, title=None: economics.plot_capture(c, policy, size, title), curve)
    log("economics done", t0)

    metrics = {
        "dataset": overview,
        "cleaning": {
            "rows_before": clog["rows_before"], "rows_after": clog["rows_after"],
            "rows_removed": clog["rows_removed"], "rows_removed_pct": clog["rows_removed_pct"],
            "missing_before": clog["missing_before"],
            "steps": {s["step"]: {k: v for k, v in s.items() if k != "step"} for s in clog["steps"]},
        },
        "eda": summary,
        "model": res["metrics"],
        "economics": {"revenue": revenue, "policy": policy, "assumptions": economics.ASSUMPTIONS},
        "font_check": check_fonts(),
        "config": {"random_seed": config.RANDOM_SEED, "repo_url": config.REPO_URL,
                   "adr_outlier_threshold": config.ADR_OUTLIER_THRESHOLD,
                   "top_agents": config.TOP_AGENTS, "top_countries": config.TOP_COUNTRIES,
                   "max_children_or_babies": config.MAX_CHILDREN_OR_BABIES},
    }
    write_json(metrics, config.METRICS_JSON)
    log(f"metrics written to {config.METRICS_JSON.relative_to(ROOT)}", t0)

    # 5. deck (consumes only metrics.json + figures)
    if build_deck:
        sys.path.insert(0, str(ROOT / "presentation"))
        import build_deck  # noqa: E402
        path = build_deck.build()
        log(f"deck written to {path.relative_to(ROOT)}", t0)
    return metrics


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")  # Azerbaijani letters on a cp1252 console
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--no-deck", action="store_true", help="skip building the .pptx")
    args = parser.parse_args()
    main(build_deck=not args.no_deck)
