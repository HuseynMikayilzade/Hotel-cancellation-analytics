"""Shared matplotlib style that matches the deck: paper background, ink text, restrained palette."""

from __future__ import annotations

import os
import warnings
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import font_manager  # noqa: E402

from . import config  # noqa: E402

P = config.PALETTE
FONT_DIR = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts"

# Slide-box sizes in inches (width, height). build_deck.py places each image at exactly this size.
DECK_SIZES = {
    "missing": (5.55, 4.25),
    "lead_time": (3.75, 3.55),
    "deposit": (3.75, 3.55),
    "seasonality": (3.75, 3.55),
    "roc": (6.0, 4.45),
    "importance": (5.75, 4.3),
    "capture": (5.75, 4.3),
    "confusion": (4.3, 4.0),
}
README_SIZE = (8.0, 4.8)

_registered = False


def register_fonts() -> None:
    """Register the Windows system fonts with matplotlib (idempotent)."""
    global _registered
    if _registered:
        return
    for files in config.FONT_FILES.values():
        for fname in files:
            path = FONT_DIR / fname
            if path.exists():
                font_manager.fontManager.addfont(str(path))
    _registered = True


def apply_style() -> None:
    register_fonts()
    plt.rcParams.update({
        "figure.facecolor": P["paper"],
        "axes.facecolor": P["paper"],
        "savefig.facecolor": P["paper"],
        "font.family": [config.FONT_SANS],
        "font.size": 11,
        "text.color": P["ink"],
        "axes.labelcolor": P["ink"],
        "axes.edgecolor": P["stone"],
        "axes.linewidth": 0.8,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": False,
        "axes.titlesize": 13,
        "axes.titleweight": "normal",
        "axes.titlelocation": "left",
        "axes.labelsize": 11,
        "axes.prop_cycle": plt.cycler(color=[P["lost"], P["kept"], P["brass"], P["stone"]]),
        "xtick.color": P["stone"],
        "ytick.color": P["stone"],
        "xtick.labelcolor": P["ink"],
        "ytick.labelcolor": P["ink"],
        "xtick.labelsize": 10.5,
        "ytick.labelsize": 10.5,
        "grid.color": P["sand"],
        "grid.linewidth": 0.6,
        "legend.frameon": False,
        "svg.fonttype": "none",
    })


def new_figure(size: tuple[float, float], **subplot_kw):
    apply_style()
    fig, ax = plt.subplots(figsize=size, layout="constrained", **subplot_kw)
    return fig, ax


def add_title(fig, ax, title: str | None) -> None:
    """Finding-style title in the serif face (README / notebook variants only)."""
    if title:
        fig.suptitle(title, x=0.01, ha="left", fontfamily=config.FONT_SERIF, fontsize=15,
                     color=P["ink"], wrap=True)


def data_label(ax, x, y, text, **kw):
    params = dict(fontfamily=config.FONT_MONO, fontsize=10.5, color=P["ink"], va="center")
    params.update(kw)
    return ax.text(x, y, text, **params)


def ygrid(ax):
    ax.yaxis.grid(True)
    ax.set_axisbelow(True)


def xgrid(ax):
    ax.xaxis.grid(True)
    ax.set_axisbelow(True)


def save_figure(fig, path: Path, dpi: int = config.FIG_DPI) -> Path:
    """Save as PNG at 300 dpi and fail loudly if any glyph fell back to a missing-glyph box."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        fig.savefig(path, dpi=dpi, facecolor=fig.get_facecolor())
    plt.close(fig)
    glyph_issues = [str(w.message) for w in caught if "missing from" in str(w.message)]
    if glyph_issues:
        raise RuntimeError(f"Missing glyphs in {path.name}: {glyph_issues[:3]}")
    return path
