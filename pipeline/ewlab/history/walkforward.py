"""Walk-forward (rolling-origin) validation for annual unit-year panels.

The rules that keep a backtest honest live here, in one place, so every historical model is
scored the same way:

* **Origin T.** A forecast "issued at the end of year T" may use only rows whose features are
  dated T or earlier *after* publication lags have been applied (see :func:`lag_features`).
* **Training rows.** A row dated t with horizon h is labelled with events in years t+1 .. t+h.
  It may be used for training at origin T only if that whole window is already observed,
  i.e. t + h <= T. Rows whose outcome was still unknown at T are never used.
* **Test rows.** The rows dated exactly T: each unit's forecast for years T+1 .. T+h.
* **Units that did not exist** (a state before independence or after it merged) are not rows at
  all, so they are never scored as "no event".

Metrics: Brier, Brier skill against climatology with a country (cluster) bootstrap interval,
paired bootstrap of the Brier difference against the best baseline, AUC, log loss, alerts,
false alarms, missed events, precision and recall at fixed thresholds, calibration, lead time
before onsets, and breakdowns by region and by period. None of this proves causation: a feature
that helps predict an event can be a symptom, not a cause.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable

import numpy as np
import pandas as pd
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

EPS = 1e-6
THRESHOLDS = (0.1, 0.3, 0.5)


# ------------------------------------------------------------------------------ data rules
def lag_features(df: pd.DataFrame, cols: list[str], lag_years: int, unit: str = "unit",
                 time: str = "t") -> pd.DataFrame:
    """Shift `cols` forward by `lag_years` within each unit.

    A value describing year t that is published in year t + lag can only be used for forecasts
    issued at the end of year t + lag or later. Example: V-Dem values for 2025 appear in March
    2026, so for an end-of-year origin the lag is 1.
    """
    if lag_years < 0:
        raise ValueError("lag must be >= 0")
    out = df.sort_values([unit, time]).copy()
    if lag_years:
        shifted = out.groupby(unit)[cols].shift(lag_years)
        # only shift across consecutive years; a gap in a unit's rows must not pull older values
        prev_t = out.groupby(unit)[time].shift(lag_years)
        ok = (out[time] - prev_t) == lag_years
        out[cols] = shifted.where(ok, np.nan)
    return out


def future_target(df: pd.DataFrame, event_col: str, h: int, unit: str = "unit",
                  time: str = "t") -> pd.Series:
    """1 if `event_col` is 1 in any of the years t+1 .. t+h for the same unit, 0 if all those
    years are observed without an event, NaN if any year of the window is missing (unit
    ceased to exist, or the data end)."""
    lookup = {k: v for k, v in zip(zip(df[unit], df[time]), df[event_col].astype(float))}
    out = []
    for u, t in zip(df[unit], df[time]):
        vals = [lookup.get((u, t + k)) for k in range(1, h + 1)]
        seen = [v for v in vals if v is not None and not np.isnan(v)]
        if any(v == 1 for v in seen):
            out.append(1.0)
        elif len(seen) == h:
            out.append(0.0)
        else:
            out.append(np.nan)
    return pd.Series(out, index=df.index)


def folds(df: pd.DataFrame, h: int, first_origin: int, last_origin: int | None = None,
          time: str = "t", min_train: int = 50):
    """Yield (origin, train_index, test_index). Training uses only rows with t + h <= origin."""
    last = int(df[time].max()) if last_origin is None else last_origin
    for T in range(first_origin, last + 1):
        tr = df.index[(df[time] + h <= T) & df["y"].notna()]
        te = df.index[(df[time] == T) & df["y"].notna()]
        if len(tr) >= min_train and len(te):
            yield T, tr, te


# ---------------------------------------------------------------------------------- models
def _logit(**kw):
    return make_pipeline(SimpleImputer(strategy="median", keep_empty_features=True), StandardScaler(),
                         LogisticRegression(max_iter=3000, **kw))


@dataclass
class ModelSpec:
    """A forecasting model or baseline. `kind` is climatology, logit or xgb."""
    name: str
    kind: str
    features: tuple[str, ...] = ()
    baseline: bool = False
    params: dict = field(default_factory=dict)

    def fit_predict(self, train: pd.DataFrame, test: pd.DataFrame, seed: int = 0) -> np.ndarray:
        y = train["y"].astype(int).to_numpy()
        if self.kind == "climatology" or y.min() == y.max():
            return np.full(len(test), y.mean())
        X, Xt = train[list(self.features)].astype(float), test[list(self.features)].astype(float)
        if self.kind == "logit":
            return _logit(**self.params).fit(X, y).predict_proba(Xt)[:, 1]
        if self.kind == "xgb":
            from xgboost import XGBClassifier
            p = dict(max_depth=3, n_estimators=300, learning_rate=0.05, subsample=0.8,
                     colsample_bytree=0.8, eval_metric="logloss", random_state=seed, n_jobs=2)
            p.update(self.params)
            return XGBClassifier(**p).fit(X, y).predict_proba(Xt)[:, 1]
        raise ValueError(self.kind)


def run(df: pd.DataFrame, specs: list[ModelSpec], h: int, first_origin: int,
        last_origin: int | None = None, seed: int = 0,
        progress: Callable[[str], None] | None = None) -> pd.DataFrame:
    """Out-of-sample predictions: one row per (unit, origin) with a column per model."""
    parts = []
    for T, tr, te in folds(df, h, first_origin, last_origin):
        train, test = df.loc[tr], df.loc[te]
        out = test[[c for c in ("unit", "t", "y", "region", "onset_case") if c in test]].copy()
        for s in specs:
            out[s.name] = np.clip(s.fit_predict(train, test, seed=seed), EPS, 1 - EPS)
        parts.append(out)
        if progress:
            progress(f"origin {T}: train {len(tr)}, test {len(te)}, events {int(test['y'].sum())}")
    if not parts:
        raise ValueError("no folds: not enough history before the first origin")
    return pd.concat(parts, ignore_index=True)


# --------------------------------------------------------------------------------- metrics
def threshold_table(y: np.ndarray, p: np.ndarray, thresholds=THRESHOLDS) -> list[dict]:
    rows = []
    for th in thresholds:
        a = p >= th
        hits = int((a & (y == 1)).sum())
        fa = int((a & (y == 0)).sum())
        miss = int((~a & (y == 1)).sum())
        rows.append({"threshold": th, "alerts": int(a.sum()), "hits": hits, "false_alarms": fa,
                     "missed": miss, "precision": hits / a.sum() if a.sum() else None,
                     "recall": hits / (hits + miss) if hits + miss else None})
    return rows


def calibration(y: np.ndarray, p: np.ndarray, bins: int = 10) -> list[dict]:
    edges = np.linspace(0, 1, bins + 1)
    idx = np.clip(np.digitize(p, edges[1:-1]), 0, bins - 1)
    out = []
    for b in range(bins):
        m = idx == b
        if m.any():
            n, k = int(m.sum()), float(y[m].sum())
            out.append({"bin": f"{edges[b]:.1f}-{edges[b + 1]:.1f}", "n": n,
                        "mean_forecast": float(p[m].mean()), "observed": k / n})
    return out


def scores(y: np.ndarray, p: np.ndarray) -> dict:
    y = y.astype(float)
    return {"n": int(len(y)), "events": int(y.sum()), "base_rate": float(y.mean()),
            "mean_forecast": float(p.mean()), "brier": float(np.mean((p - y) ** 2)),
            "log_loss": float(-np.mean(y * np.log(p) + (1 - y) * np.log(1 - p))),
            "auc": float(roc_auc_score(y, p)) if 0 < y.sum() < len(y) else None}


def _cluster_boot(groups, n_boot: int, seed: int):
    g = pd.Series(groups).astype("category").cat.codes.to_numpy().astype(np.int64)
    k = int(g.max()) + 1
    w = np.random.default_rng(seed).multinomial(k, np.full(k, 1 / k), size=n_boot)
    return g, k, w


def skill_vs(y, p, ref, groups, n_boot: int = 1000, seed: int = 0) -> dict:
    """Brier skill of p against reference forecasts `ref` (1 - BS_p / BS_ref), with a
    country-cluster bootstrap 95% interval. Positive = p better than ref."""
    g, k, w = _cluster_boot(groups, n_boot, seed)
    a = np.bincount(g, (p - y) ** 2, minlength=k)
    b = np.bincount(g, (ref - y) ** 2, minlength=k)
    point = 1 - a.sum() / b.sum() if b.sum() else float("nan")
    num, den = w @ a, w @ b
    s = 1 - num[den > 0] / den[den > 0]
    return {"skill": float(point), "lo": float(np.quantile(s, 0.025)), "hi": float(np.quantile(s, 0.975))}


def lead_times(pred: pd.DataFrame, model: str, events: pd.DataFrame, h: int,
               threshold: float) -> dict:
    """Warning before onsets. `events` has unit, year for each onset year E. A forecast issued
    at origin T covers E when T < E <= T + h. Lead time = E - T for the earliest covering origin
    whose forecast reached the threshold. Onsets with no covering forecast are not counted."""
    p = pred.set_index(["unit", "t"])[model]
    found, leads, covered = 0, [], 0
    for r in events.itertuples(index=False):
        origins = [r.year - k for k in range(h, 0, -1)]
        vals = [p.get((r.unit, T)) for T in origins]
        if all(v is None for v in vals):
            continue
        covered += 1
        hit = [T for T, v in zip(origins, vals) if v is not None and v >= threshold]
        if hit:
            found += 1
            leads.append(r.year - min(hit))
    return {"threshold": threshold, "onsets_covered": covered, "onsets_warned": found,
            "share_warned": found / covered if covered else None,
            "median_lead_years": float(np.median(leads)) if leads else None}


def evaluate(pred: pd.DataFrame, specs: list[ModelSpec], n_boot: int = 1000, seed: int = 0,
             period_years: int = 10) -> dict:
    """Full report for every model on all cases, onset cases, regions and periods."""
    y = pred["y"].to_numpy(dtype=float)
    groups = pred["unit"].to_numpy()
    clim = pred["climatology"].to_numpy() if "climatology" in pred else np.full(len(y), y.mean())
    baselines = [s.name for s in specs if s.baseline]
    best_base = min(baselines, key=lambda b: np.mean((pred[b] - y) ** 2)) if baselines else None

    def block(mask: np.ndarray) -> dict:
        res = {}
        if mask.sum() == 0:
            return res
        yy, gg, cc = y[mask], groups[mask], clim[mask]
        bb = pred[best_base].to_numpy()[mask] if best_base else None
        for s in specs:
            pp = pred[s.name].to_numpy()[mask]
            r = scores(yy, pp)
            if 0 < yy.sum():
                r["skill_vs_climatology"] = skill_vs(yy, pp, cc, gg, n_boot, seed)
                if bb is not None and s.name != best_base:
                    r["skill_vs_best_baseline"] = skill_vs(yy, pp, bb, gg, n_boot, seed)
            r["thresholds"] = threshold_table(yy, pp)
            res[s.name] = r
        return res

    allm = np.ones(len(y), bool)
    rep = {"best_baseline": best_base, "all": block(allm)}
    if "onset_case" in pred:
        rep["onsets_only"] = block(pred["onset_case"].to_numpy(dtype=bool))
    rep["calibration"] = {s.name: calibration(y, pred[s.name].to_numpy()) for s in specs}
    if "region" in pred:
        rep["by_region"] = {str(r): {s.name: scores(y[m], pred[s.name].to_numpy()[m]) for s in specs}
                            for r, m in ((r, (pred["region"] == r).to_numpy()) for r in sorted(pred["region"].dropna().unique()))
                            if m.sum() and 0 < y[m].sum()}
    per = (pred["t"] // period_years * period_years).to_numpy()
    rep["by_period"] = {f"{int(a)}-{int(a) + period_years - 1}": {s.name: scores(y[per == a], pred[s.name].to_numpy()[per == a]) for s in specs}
                        for a in sorted(set(per)) if 0 < y[per == a].sum() < (per == a).sum()}
    return rep


def gate(report: dict, model: str, max_rel_calibration_error: float = 0.25) -> dict:
    """The publication gate. A model passes only if, on all out-of-sample cases:
    1. its Brier skill against climatology has a 95% interval entirely above 0;
    2. its Brier skill against the best baseline has a 95% interval entirely above 0;
    3. its mean forecast is within 25% (relative) of the observed event rate.
    Anything else: probabilities are not published."""
    r = report["all"][model]
    reasons = []
    c = r.get("skill_vs_climatology")
    if not c or c["lo"] <= 0:
        reasons.append("skill against climatology not clearly above zero")
    b = r.get("skill_vs_best_baseline")
    if b is None:
        reasons.append(f"no comparison with a baseline ({model} is the best baseline itself)")
    elif b["lo"] <= 0:
        reasons.append("not clearly better than the best baseline")
    if r["base_rate"] > 0 and abs(r["mean_forecast"] - r["base_rate"]) / r["base_rate"] > max_rel_calibration_error:
        reasons.append("mean forecast more than 25% away from the observed rate")
    return {"model": model, "passed": not reasons, "reasons": reasons}


# ------------------------------------------------------------ dependence-robust intervals
def _brier_sums(y, p, ref, codes, k):
    return (np.bincount(codes, (p - y) ** 2, minlength=k), np.bincount(codes, (ref - y) ** 2, minlength=k))


def block_skill(y, p, ref, blocks, n_boot: int = 1000, seed: int = 0) -> dict:
    """Brier skill of p against ref with a bootstrap over time blocks (e.g. 5-year groups of
    origins): every forecast issued in a block is kept or dropped together, so shocks common to
    all countries in the same years (end of the Cold War, the 2011 uprisings) are resampled as
    one unit. Few blocks make this interval crude; it is reported next to the country one."""
    return skill_vs(y, p, ref, blocks, n_boot, seed)


def twoway_skill(y, p, ref, units, blocks, n_boot: int = 1000, seed: int = 0) -> dict:
    """Two-way ("pigeonhole") bootstrap: countries and time blocks are resampled independently
    and each (country, block) cell gets the product of the two draw counts. It allows for
    dependence within a country over time *and* across countries within the same years."""
    u = pd.Series(units).astype("category").cat.codes.to_numpy().astype(np.int64)
    b = pd.Series(blocks).astype("category").cat.codes.to_numpy().astype(np.int64)
    ku, kb = int(u.max()) + 1, int(b.max()) + 1
    cell = u * kb + b
    a, r = _brier_sums(y, p, ref, cell, ku * kb)
    a, r = a.reshape(ku, kb), r.reshape(ku, kb)
    rng = np.random.default_rng(seed)
    wu = rng.multinomial(ku, np.full(ku, 1 / ku), size=n_boot)
    wb = rng.multinomial(kb, np.full(kb, 1 / kb), size=n_boot)
    num = np.einsum("iu,ub,ib->i", wu, a, wb)
    den = np.einsum("iu,ub,ib->i", wu, r, wb)
    s = 1 - num[den > 0] / den[den > 0]
    point = 1 - a.sum() / r.sum() if r.sum() else float("nan")
    return {"skill": float(point), "lo": float(np.quantile(s, 0.025)), "hi": float(np.quantile(s, 0.975))}


def leave_one_group_out(y, p, ref, groups, units, n_boot: int = 1000, seed: int = 0) -> dict:
    """Skill of p against ref with each group (e.g. region) removed in turn, so a gain that
    lives in one region only shows up as a large drop."""
    groups = np.asarray(groups, dtype=object)
    out = {}
    for g in sorted({x for x in groups if x is not None and x == x}):
        m = groups != g
        if m.sum() and y[m].sum():
            out[str(g)] = skill_vs(y[m], p[m], ref[m], np.asarray(units)[m], n_boot, seed)
    return out


def matched_recall_false_alarms(y, p, ref, ref_threshold: float = 0.1) -> dict:
    """False alarms of p at the highest threshold whose recall is at least the recall of ref at
    `ref_threshold`, compared with ref's false alarms at that threshold."""
    y = y.astype(int)
    ev = y.sum()
    ra = ref >= ref_threshold
    target_recall = (ra & (y == 1)).sum() / ev if ev else float("nan")
    ref_fa = int((ra & (y == 0)).sum())
    cand = np.unique(np.round(p, 6))[::-1]
    th_ok = None
    for th in cand:  # descending: first threshold reaching the recall is the highest one
        if ((p >= th) & (y == 1)).sum() / ev >= target_recall:
            th_ok = float(th)
            break
    fa = int(((p >= th_ok) & (y == 0)).sum()) if th_ok is not None else None
    return {"ref_threshold": ref_threshold, "recall": float(target_recall), "ref_false_alarms": ref_fa,
            "threshold": th_ok, "false_alarms": fa,
            "reduction": (1 - fa / ref_fa) if fa is not None and ref_fa else None}


# ------------------------------------------------------------------------ recalibration
def _logit_z(p: np.ndarray) -> np.ndarray:
    p = np.clip(p, EPS, 1 - EPS)
    return np.log(p / (1 - p))


def _recal_design(p: np.ndarray, onset: np.ndarray) -> np.ndarray:
    z = _logit_z(p)
    o = onset.astype(float)
    return np.column_stack([z, o, o * z])


def run_recalibrated(df: pd.DataFrame, specs: list[ModelSpec], h: int, first_origin: int,
                     last_origin: int | None = None, seed: int = 0, window: int = 10,
                     n_folds: int = 5, min_events: int = 10, onset_col: str = "onset_case") -> pd.DataFrame:
    """Walk-forward forecasts plus a recalibrated copy (column `<name>_rc`) of every non-
    climatology model. At origin T, using only resolved rows (t + h <= T):
    1. out-of-fold predictions for every resolved row from a country-grouped K-fold fit;
    2. a logistic recalibration on the rows of the last `window` resolved years,
       y ~ logit(p) + onset + onset * logit(p) (separate intercept and slope for onset cases);
    3. the model refitted on all resolved rows, its forecasts for the rows dated T passed
       through that recalibration. Fewer than `min_events` events in the window -> no change.
    `onset_col` is the onset flag given to the recalibration. It is a model input, so it must
    respect the publication lags; `onset_case` (true status in year t) does not."""
    from sklearn.model_selection import GroupKFold

    parts = []
    for T, tr, te in folds(df, h, first_origin, last_origin):
        train, test = df.loc[tr], df.loc[te]
        out = test[[c for c in ("unit", "t", "y", "region", "onset_case") if c in test]].copy()
        win = (train["t"] > T - h - window).to_numpy()
        n_groups = train["unit"].nunique()
        for s in specs:
            p_test = np.clip(s.fit_predict(train, test, seed=seed), EPS, 1 - EPS)
            out[s.name] = p_test
            if s.kind == "climatology":
                continue
            yw = train["y"].to_numpy(float)[win]
            if yw.sum() < min_events or (len(yw) - yw.sum()) < min_events or n_groups < n_folds:
                out[s.name + "_rc"] = p_test
                continue
            oof = np.empty(len(train))
            for a, b in GroupKFold(n_splits=n_folds).split(train, groups=train["unit"]):
                oof[b] = s.fit_predict(train.iloc[a], train.iloc[b], seed=seed)
            cal = LogisticRegression(C=1e6, max_iter=2000)
            cal.fit(_recal_design(oof[win], train[onset_col].to_numpy()[win]), yw.astype(int))
            out[s.name + "_rc"] = np.clip(cal.predict_proba(_recal_design(p_test, test[onset_col].to_numpy()))[:, 1], EPS, 1 - EPS)
        parts.append(out)
    if not parts:
        raise ValueError("no folds: not enough history before the first origin")
    return pd.concat(parts, ignore_index=True)
