"""Model training and evaluation.

* Main evaluation: time-based split (train on arrivals before ``TEST_START_DATE``, test on the
  most recent months), because a hotel scores future bookings with a model fitted on the past.
* Comparison: stratified random split (optimistic: identical rows land on both sides).
* All preprocessing sits inside an sklearn Pipeline, so nothing is learned from the test set.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (average_precision_score, confusion_matrix, f1_score,
                             precision_score, recall_score, roc_auc_score, roc_curve)
from sklearn.model_selection import RandomizedSearchCV, TimeSeriesSplit, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from xgboost import XGBClassifier

from . import config
from . import labels_az as L
from .formatting import fmt_float, fmt_pct
from .plotting_style import P, add_title, data_label, new_figure, xgrid

SEED = config.RANDOM_SEED
FEATURES = config.NUMERIC_FEATURES + config.CATEGORICAL_FEATURES
MODEL_NAMES = ["logreg", "random_forest", "xgboost"]
THRESHOLD = 0.5

XGB_PARAM_GRID = {
    "clf__n_estimators": [300, 500, 700],
    "clf__max_depth": [4, 6, 8],
    "clf__learning_rate": [0.03, 0.05, 0.1],
    "clf__subsample": [0.8, 1.0],
    "clf__colsample_bytree": [0.6, 0.8, 1.0],
    "clf__min_child_weight": [1, 5],
}
XGB_SEARCH_ITER = 12


# --------------------------------------------------------------------------- data
def model_frame(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.Series]:
    """Model inputs only: leakage and post-booking columns are not in FEATURES."""
    forbidden = set(config.LEAKAGE_COLUMNS) | set(config.POST_BOOKING_COLUMNS)
    assert not forbidden & set(FEATURES), "leakage column in feature list"
    X = df[FEATURES].copy()
    for c in config.CATEGORICAL_FEATURES:
        X[c] = X[c].astype(str)
    return X, df[config.TARGET].astype(int)


def time_split(df: pd.DataFrame, start: str = config.TEST_START_DATE):
    df = df.sort_values("arrival_date", kind="stable").reset_index(drop=True)
    is_test = df["arrival_date"] >= pd.Timestamp(start)
    return df.loc[~is_test].reset_index(drop=True), df.loc[is_test].reset_index(drop=True)


def random_split(df: pd.DataFrame):
    train, test = train_test_split(df, test_size=config.RANDOM_TEST_SIZE, random_state=SEED,
                                   stratify=df[config.TARGET])
    return train.reset_index(drop=True), test.reset_index(drop=True)


# --------------------------------------------------------------------------- pipelines
def make_preprocessor(scale_numeric: bool) -> ColumnTransformer:
    small_cats = [c for c in config.CATEGORICAL_FEATURES if c not in ("agent_id", "country")]
    return ColumnTransformer([
        ("num", StandardScaler() if scale_numeric else "passthrough", config.NUMERIC_FEATURES),
        ("cat", OneHotEncoder(handle_unknown="ignore"), small_cats),
        # high-cardinality IDs: keep the most frequent categories seen in *train*, group the rest
        ("agent", OneHotEncoder(max_categories=config.TOP_AGENTS + 1,
                                handle_unknown="infrequent_if_exist"), ["agent_id"]),
        ("country", OneHotEncoder(max_categories=config.TOP_COUNTRIES + 1,
                                  handle_unknown="infrequent_if_exist"), ["country"]),
    ])


def make_pipeline(name: str, **params) -> Pipeline:
    if name == "logreg":
        clf = LogisticRegression(max_iter=3000, C=1.0, random_state=SEED)
        return Pipeline([("prep", make_preprocessor(True)), ("clf", clf)])
    if name == "random_forest":
        clf = RandomForestClassifier(n_estimators=300, min_samples_leaf=2, max_features="sqrt",
                                     n_jobs=-1, random_state=SEED)
        return Pipeline([("prep", make_preprocessor(False)), ("clf", clf)])
    if name == "xgboost":
        clf = XGBClassifier(tree_method="hist", eval_metric="logloss", n_jobs=-1,
                            random_state=SEED, n_estimators=500, max_depth=6, learning_rate=0.05)
        pipe = Pipeline([("prep", make_preprocessor(False)), ("clf", clf)])
        if params:
            pipe.set_params(**params)
        return pipe
    raise ValueError(name)


def tune_xgboost(X_train: pd.DataFrame, y_train: pd.Series) -> tuple[dict, float]:
    """Small randomized search; CV folds respect time order (train must be sorted by date)."""
    search = RandomizedSearchCV(
        make_pipeline("xgboost"), XGB_PARAM_GRID, n_iter=XGB_SEARCH_ITER, scoring="roc_auc",
        cv=TimeSeriesSplit(n_splits=3), random_state=SEED, n_jobs=1, refit=False)
    search.fit(X_train, y_train)
    return search.best_params_, float(search.best_score_)


# --------------------------------------------------------------------------- evaluation
def evaluate(y_true: pd.Series, proba: np.ndarray, threshold: float = THRESHOLD) -> dict:
    pred = (proba >= threshold).astype(int)
    tn, fp, fn, tp = confusion_matrix(y_true, pred, labels=[0, 1]).ravel()
    return {
        "roc_auc": float(roc_auc_score(y_true, proba)),
        "pr_auc": float(average_precision_score(y_true, proba)),
        "precision": float(precision_score(y_true, pred, zero_division=0)),
        "recall": float(recall_score(y_true, pred)),
        "f1": float(f1_score(y_true, pred)),
        "accuracy": float((pred == y_true).mean()),
        "confusion": {"tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp)},
        "threshold": threshold,
    }


@dataclass
class SplitResult:
    name: str
    n_train: int
    n_test: int
    test_cancel_rate: float
    metrics: dict = field(default_factory=dict)        # model -> metric dict
    proba: dict = field(default_factory=dict)          # model -> np.ndarray
    pipelines: dict = field(default_factory=dict)
    test: pd.DataFrame | None = None


def fit_and_evaluate(train: pd.DataFrame, test: pd.DataFrame, split_name: str,
                     xgb_params: dict, models=MODEL_NAMES) -> SplitResult:
    X_tr, y_tr = model_frame(train)
    X_te, y_te = model_frame(test)
    res = SplitResult(split_name, len(train), len(test), float(y_te.mean()), test=test)
    for name in models:
        pipe = make_pipeline(name, **(xgb_params if name == "xgboost" else {}))
        pipe.fit(X_tr, y_tr)
        proba = pipe.predict_proba(X_te)[:, 1]
        res.metrics[name] = evaluate(y_te, proba)
        res.proba[name] = proba
        res.pipelines[name] = pipe
    return res


def importance(pipe: Pipeline, test: pd.DataFrame, n_rows: int = 10_000, n_repeats: int = 5) -> pd.DataFrame:
    """Permutation importance on the test set (drop in ROC-AUC when a column is shuffled)."""
    X, y = model_frame(test)
    if len(X) > n_rows:
        X = X.sample(n_rows, random_state=SEED)
        y = y.loc[X.index]
    r = permutation_importance(pipe, X, y, scoring="roc_auc", n_repeats=n_repeats,
                               random_state=SEED, n_jobs=1)
    out = pd.DataFrame({"feature": X.columns, "importance": r.importances_mean,
                        "std": r.importances_std}).sort_values("importance", ascending=False)
    out["label_az"] = out["feature"].map(L.FEATURE)
    return out.reset_index(drop=True)


def run_modeling(df: pd.DataFrame) -> dict:
    """Train all models on both splits, plus a duplicate-sensitivity check. Returns a dict with
    JSON-ready metrics under 'metrics' and in-memory artefacts under the other keys."""
    train_t, test_t = time_split(df)
    X_tr, y_tr = model_frame(train_t)
    xgb_params, cv_auc = tune_xgboost(X_tr, y_tr)

    time_res = fit_and_evaluate(train_t, test_t, "time", xgb_params)
    rand_res = fit_and_evaluate(*random_split(df), "random", xgb_params)
    best = max(MODEL_NAMES, key=lambda m: time_res.metrics[m]["roc_auc"])

    # Sensitivity: the same best model when exact duplicate rows are removed.
    dedup = df.drop_duplicates().reset_index(drop=True)
    dd_time = fit_and_evaluate(*time_split(dedup), "time_dedup", xgb_params, models=[best])
    dd_rand = fit_and_evaluate(*random_split(dedup), "random_dedup", xgb_params, models=[best])

    imp = importance(time_res.pipelines[best], test_t)

    def split_summary(r: SplitResult) -> dict:
        return {"n_train": r.n_train, "n_test": r.n_test, "test_cancel_rate": r.test_cancel_rate,
                "models": r.metrics}

    metrics = {
        "features": {"numeric": config.NUMERIC_FEATURES, "categorical": config.CATEGORICAL_FEATURES,
                     "n_features": len(FEATURES),
                     "excluded_leakage": config.LEAKAGE_COLUMNS,
                     "excluded_post_booking": config.POST_BOOKING_COLUMNS},
        "test_start_date": config.TEST_START_DATE,
        "train_period": [str(train_t["arrival_date"].min().date()), str(train_t["arrival_date"].max().date())],
        "test_period": [str(test_t["arrival_date"].min().date()), str(test_t["arrival_date"].max().date())],
        "test_share": len(test_t) / len(df),
        "xgb_best_params": {k.replace("clf__", ""): v for k, v in xgb_params.items()},
        "xgb_cv_roc_auc": cv_auc,
        "time_split": split_summary(time_res),
        "random_split": split_summary(rand_res),
        "best_model": best,
        "majority_class_accuracy": float(1 - time_res.test_cancel_rate),
        "dedup_sensitivity": {
            "n_rows": int(len(dedup)), "n_removed": int(len(df) - len(dedup)),
            "cancel_rate": float(dedup[config.TARGET].mean()),
            "time_split": dd_time.metrics[best], "random_split": dd_rand.metrics[best],
        },
        "permutation_importance": imp.head(10).to_dict(orient="records"),
    }
    return {"metrics": metrics, "time": time_res, "random": rand_res, "best": best, "importance": imp}


# --------------------------------------------------------------------------- figures
def plot_roc(time_res: SplitResult, best: str, size, title=None):
    fig, ax = new_figure(size)
    y = time_res.test[config.TARGET].values
    styles = {"logreg": (P["stone"], 1.4), "random_forest": (P["brass"], 1.6), "xgboost": (P["lost"], 2.4)}
    ax.plot([0, 1], [0, 1], color=P["sand"], lw=1, ls=(0, (3, 3)))
    ax.text(0.62, 0.55, f"{L.LEGEND['random']} (0,5)", fontsize=9.5, color=P["stone"], rotation=33)
    order = sorted(MODEL_NAMES, key=lambda m: m == best)  # best drawn last (on top)
    label_y = {m: 0.30 - 0.09 * i for i, m in enumerate(sorted(
        MODEL_NAMES, key=lambda m: -time_res.metrics[m]["roc_auc"]))}
    for m in order:
        fpr, tpr, _ = roc_curve(y, time_res.proba[m])
        color, lw = styles[m]
        ax.plot(fpr, tpr, color=color, lw=lw if m != best else 2.6)
        auc = time_res.metrics[m]["roc_auc"]
        ax.text(0.98, label_y[m], f"{L.MODEL[m]}  {fmt_float(auc, 3)}", ha="right", va="center",
                fontsize=11 if m == best else 10.5, color=color,
                fontweight="bold" if m == best else "normal", fontfamily="Consolas")
    ax.text(0.98, 0.39, "ROC-AUC", ha="right", fontsize=9.5, color=P["stone"])
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1.01)
    ticks = [0, 0.25, 0.5, 0.75, 1]
    ax.set_xticks(ticks, [fmt_pct(t, 0) for t in ticks])
    ax.set_yticks(ticks, [fmt_pct(t, 0) for t in ticks])
    ax.set_xlabel(L.AXIS["fpr"])
    ax.set_ylabel(L.AXIS["tpr"])
    ax.set_aspect("equal")
    add_title(fig, ax, title)
    return fig


def plot_confusion(cm: dict, size, title=None):
    fig, ax = new_figure(size)
    mat = np.array([[cm["tn"], cm["fp"]], [cm["fn"], cm["tp"]]])
    total = mat.sum()
    colors = np.array([[P["kept"], P["sand"]], [P["sand"], P["lost"]]])
    for i in range(2):
        for j in range(2):
            ax.add_patch(__import__("matplotlib").patches.Rectangle((j, 1 - i), 0.96, 0.96,
                         color=colors[i, j], alpha=1.0 if i == j else 0.9))
            txt_color = P["paper"] if i == j else P["ink"]
            ax.text(j + 0.48, 1 - i + 0.56, f"{mat[i, j]:,}".replace(",", " "), ha="center",
                    va="center", fontsize=15, color=txt_color, fontfamily="Consolas", fontweight="bold")
            ax.text(j + 0.48, 1 - i + 0.33, fmt_pct(mat[i, j] / total, 1), ha="center", va="center",
                    fontsize=10, color=txt_color)
    ax.set_xlim(-0.02, 2)
    ax.set_ylim(-0.02, 2)
    ax.set_xticks([0.48, 1.48], L.CONFUSION_LABELS)
    ax.set_yticks([1.48, 0.48], L.CONFUSION_LABELS)
    ax.set_xlabel(L.AXIS["predicted"])
    ax.set_ylabel(L.AXIS["actual"])
    ax.xaxis.set_label_position("top")
    ax.xaxis.tick_top()
    for s in ax.spines.values():
        s.set_visible(False)
    ax.tick_params(length=0)
    ax.set_aspect("equal")
    add_title(fig, ax, title)
    return fig


def plot_importance(imp: pd.DataFrame, size, title=None, top: int = 8):
    fig, ax = new_figure(size)
    d = imp.head(top).iloc[::-1]
    y = np.arange(len(d))
    colors = [P["lost"] if i >= len(d) - 3 else P["brass"] for i in range(len(d))]
    ax.barh(y, d["importance"], height=0.6, color=colors)
    for yi, v in zip(y, d["importance"]):
        data_label(ax, v + d["importance"].max() * 0.02, yi, fmt_float(v, 3), fontsize=10)
    ax.set_yticks(y, d["label_az"], fontsize=10.5)
    ax.tick_params(axis="y", length=0)
    ax.set_xlim(0, d["importance"].max() * 1.22)
    ax.xaxis.set_major_formatter(lambda v, _: fmt_float(v, 2))
    ax.spines["left"].set_visible(False)
    ax.set_xlabel(L.AXIS["importance"], fontsize=10)
    xgrid(ax)
    add_title(fig, ax, title)
    return fig
