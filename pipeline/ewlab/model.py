"""Models, rolling-origin validation and live forecasts."""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (average_precision_score, brier_score_loss, log_loss,
                             precision_score, recall_score, roc_auc_score)
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from . import config
from .panel import FEATURES

EPS = 1e-6
MODEL_LABELS = {
    "climatology": "Baseline: training-period base rate",
    "history": "Baseline: base rate by recent-violence history",
    "logit": "Logistic regression",
    "xgb": "XGBoost gradient-boosted trees",
}


# ------------------------------------------------------------------ models
class Climatology:
    def fit(self, X, y):
        self.p = float(np.mean(y))
        return self

    def predict_proba(self, X):
        p = np.full(len(X), self.p)
        return np.column_stack([1 - p, p])


class HistoryRate:
    """Empirical frequency of the outcome given (any event last month, any in
    last 12 months). A transparent 'persistence' baseline."""

    cols = ["sb_any_1", "sb_any_12"]

    def fit(self, X, y):
        d = X[self.cols].assign(y=np.asarray(y))
        self.table = d.groupby(self.cols)["y"].mean().to_dict()
        self.p = float(np.mean(y))
        return self

    def predict_proba(self, X):
        keys = list(zip(*(X[c] for c in self.cols)))
        p = np.array([self.table.get(k, self.p) for k in keys])
        return np.column_stack([1 - p, p])


def make(name: str, seed: int = 0):
    if name == "climatology":
        return Climatology()
    if name == "history":
        return HistoryRate()
    if name == "logit":
        return make_pipeline(SimpleImputer(strategy="median", add_indicator=True, keep_empty_features=True), StandardScaler(),
                             LogisticRegression(max_iter=3000))
    if name == "xgb":
        from xgboost import XGBClassifier
        return XGBClassifier(n_estimators=300, max_depth=4, learning_rate=0.05, subsample=0.8,
                             colsample_bytree=0.8, min_child_weight=5, eval_metric="logloss",
                             n_jobs=4, random_state=seed, tree_method="hist")
    raise ValueError(name)


def fit_predict(name: str, train: pd.DataFrame, test: pd.DataFrame, ycol: str, seed: int = 0) -> np.ndarray:
    m = make(name, seed).fit(train[FEATURES], train[ycol].astype(int))
    return np.clip(m.predict_proba(test[FEATURES])[:, 1], EPS, 1 - EPS)


# ----------------------------------------------------------------- metrics
def metrics(y: np.ndarray, p: np.ndarray, threshold: float = 0.5) -> dict:
    y = np.asarray(y).astype(int)
    p = np.clip(np.asarray(p, dtype=float), EPS, 1 - EPS)
    both = len(np.unique(y)) == 2
    pred = (p >= threshold).astype(int)
    return {
        "n": int(len(y)), "positives": int(y.sum()), "base_rate": float(y.mean()) if len(y) else None,
        "brier": float(brier_score_loss(y, p)),
        "log_loss": float(log_loss(y, p, labels=[0, 1])),
        "precision": float(precision_score(y, pred, zero_division=0)),
        "recall": float(recall_score(y, pred, zero_division=0)),
        "pr_auc": float(average_precision_score(y, p)) if both else None,
        "roc_auc": float(roc_auc_score(y, p)) if both else None,
        "threshold": threshold,
    }


def calibration(y, p, bins: int = 10) -> list[dict]:
    y, p = np.asarray(y).astype(int), np.asarray(p, dtype=float)
    edges = np.linspace(0, 1, bins + 1)
    idx = np.clip(np.digitize(p, edges[1:-1]), 0, bins - 1)
    out = []
    for b in range(bins):
        m = idx == b
        if m.any():
            out.append({"bin_low": float(edges[b]), "bin_high": float(edges[b + 1]), "n": int(m.sum()),
                        "mean_predicted": float(p[m].mean()), "observed_rate": float(y[m].mean())})
    return out


# -------------------------------------------------------------- validation
def folds(panel: pd.DataFrame, days: int) -> list[tuple[int, pd.Series, pd.Series]]:
    """Rolling origin, one fold per test year Y.

    Train: months t whose outcome window ended by December of Y-1
           (t <= Dec(Y-1) - H), i.e. outcomes known at the forecast origin.
    Test:  months t in year Y whose outcome is observed.
    """
    h = config.HORIZONS[days]
    ycol = f"y_{days}"
    lab = panel[ycol].notna()
    years = sorted(panel.loc[lab, "month"].dt.year.unique())
    out = []
    for Y in years:
        if Y < config.VALIDATION_FIRST_TEST_YEAR:
            continue
        origin = pd.Period(f"{Y - 1}-12", "M")
        train = lab & (panel["month"] <= origin - h)
        test = lab & (panel["month"].dt.year == Y)
        if test.sum() and train.sum():
            out.append((Y, train, test))
    return out


def validate(panel: pd.DataFrame, days: int, models=("climatology", "history", "logit", "xgb"),
             rows_out: list | None = None) -> dict:
    """Rolling-origin validation. If `rows_out` is a list, one DataFrame per test year with every
    out-of-sample prediction (country, month, outcome, each model's probability) is appended to it."""
    ycol = f"y_{days}"
    preds = {m: [] for m in models}
    ys, quiet, fold_rows = [], [], []
    for Y, tr, te in folds(panel, days):
        train, test = panel[tr], panel[te]
        y = test[ycol].astype(int).values
        ys.append(y)
        quiet.append(test["sb_any_12"].values == 0)
        row = {"test_year": int(Y), "train_rows": int(tr.sum()), "train_end": str(panel.loc[tr, "month"].max()),
               "test_rows": int(te.sum()), "models": {}}
        for m in models:
            p = fit_predict(m, train, test, ycol)
            preds[m].append(p)
            row["models"][m] = metrics(y, p)
        fold_rows.append(row)
        if rows_out is not None:
            rows_out.append(pd.DataFrame({
                "iso3": test["iso3"].values, "month": test["month"].astype(str).values, "test_year": int(Y),
                "horizon_days": days, "onset_subset": test["sb_any_12"].values == 0,
                "sb_events_last_12m": np.expm1(test["sb_events_12"].values).round().astype(int),
                "outcome": y, **{f"p_{m}": np.round(preds[m][-1], 5) for m in models}}))
        print(f"  h={days}d test {Y}: " + ", ".join(f"{m} {row['models'][m]['brier']:.4f}" for m in models))
    y_all = np.concatenate(ys)
    pooled = {m: metrics(y_all, np.concatenate(preds[m])) for m in models}
    clim = pooled["climatology"]["brier"]
    for m in models:
        pooled[m]["brier_skill_vs_climatology"] = 1 - pooled[m]["brier"] / clim if clim else None
    # Onset subset: country-months with no state-based event in the previous 12 months. This is
    # where early warning is hardest and most useful; persistence explains most of the rest.
    q = np.concatenate(quiet)
    pooled_onset = {m: metrics(y_all[q], np.concatenate(preds[m])[q]) for m in models}
    pooled_ongoing = {m: metrics(y_all[~q], np.concatenate(preds[m])[~q]) for m in models}
    for sub in (pooled_onset, pooled_ongoing):
        c = sub["climatology"]["brier"]
        for m in models:
            sub[m]["brier_skill_vs_climatology"] = 1 - sub[m]["brier"] / c if c else None
    cal = {m: calibration(y_all, np.concatenate(preds[m])) for m in models}
    candidates = [m for m in ("logit", "xgb") if m in models]
    selected = min(candidates, key=lambda m: pooled[m]["brier"])
    return {"horizon_days": days, "horizon_months": config.HORIZONS[days], "folds": fold_rows,
            "pooled": pooled, "pooled_onset": pooled_onset, "pooled_ongoing": pooled_ongoing, "calibration": cal, "selected_model": selected,
            "test_years": [r["test_year"] for r in fold_rows]}


# ------------------------------------------------------------------ forecast
def forecast(panel: pd.DataFrame, days: int, model: str, cutoff: pd.Timestamp,
             members: int = config.BOOTSTRAP_MEMBERS) -> pd.DataFrame:
    """Fit on every labelled month and forecast from the cutoff month.

    Uncertainty: a country-cluster bootstrap of the training data (resampling
    whole countries) gives `members` refits; we report the 10th-90th percentile
    of their probabilities. It reflects estimation uncertainty only, not
    data revisions or structural change.
    """
    ycol = f"y_{days}"
    cm = pd.Period(cutoff, "M")
    train = panel[panel[ycol].notna()]
    now = panel[panel["month"] == cm]
    p = fit_predict(model, train, now, ycol)
    rng = np.random.default_rng(42)
    isos = train["iso3"].unique()
    groups = {i: g for i, g in train.groupby("iso3")}
    boot = []
    for b in range(members):
        pick = rng.choice(isos, size=len(isos), replace=True)
        bt = pd.concat([groups[i] for i in pick], ignore_index=True)
        if bt[ycol].nunique() < 2:
            continue
        boot.append(fit_predict(model, bt, now, ycol, seed=b))
    boot = np.array(boot)
    out = now[["iso3", "month"]].copy()
    out["horizon_days"] = days
    out["probability"] = p
    out["p10"] = np.percentile(boot, 10, axis=0) if len(boot) else np.nan
    out["p90"] = np.percentile(boot, 90, axis=0) if len(boot) else np.nan
    out["bootstrap_members"] = len(boot)
    out["model"] = model
    out["train_rows"] = len(train)
    out["train_end"] = str(train["month"].max())
    return out.reset_index(drop=True)


def importance(panel: pd.DataFrame, days: int) -> list[dict]:
    """Standardised logistic-regression coefficients: a transparent view of
    which indicators push the baseline model up or down."""
    ycol = f"y_{days}"
    train = panel[panel[ycol].notna()]
    m = make("logit").fit(train[FEATURES], train[ycol].astype(int))
    coefs = m[-1].coef_[0][: len(FEATURES)]
    return sorted(({"feature": f, "coefficient": float(c)} for f, c in zip(FEATURES, coefs)),
                  key=lambda r: -abs(r["coefficient"]))
