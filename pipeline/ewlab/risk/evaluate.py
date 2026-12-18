"""Rolling-origin validation shared by all Phase 3 targets (rules: docs/gil/phase3/VALIDATION_PROTOCOL.md)."""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from .frameworks import TargetSpec

MODELS = ("climatology", "rule", "history", "logit", "xgb", "xgb_cal")
BOOTSTRAP = 1000


def _logit():
    return make_pipeline(SimpleImputer(strategy="median", keep_empty_features=True), StandardScaler(),
                         LogisticRegression(max_iter=3000))


def fit_predict(name: str, train: pd.DataFrame, test: pd.DataFrame, spec: TargetSpec, ycol: str,
                seed: int = 0) -> np.ndarray:
    y = train[ycol].astype(int).values
    if name == "climatology" or y.min() == y.max():
        return np.full(len(test), y.mean())
    if name == "rule":
        if spec.rule is None:
            return np.full(len(test), y.mean())
        col, op, val = spec.rule

        def flag(df):
            x = df[col].astype(float)
            return (x > val) if op == ">" else (x <= val)

        f_tr, f_te = flag(train).values, flag(test).values
        r1 = y[f_tr].mean() if f_tr.any() else y.mean()
        r0 = y[~f_tr].mean() if (~f_tr).any() else y.mean()
        return np.where(f_te, r1, r0)
    if name == "history":
        m = _logit().fit(train[list(spec.history_features)], y)
        return m.predict_proba(test[list(spec.history_features)])[:, 1]
    X, Xt = train[list(spec.features)], test[list(spec.features)]
    if name == "logit":
        return _logit().fit(X, y).predict_proba(Xt)[:, 1]
    if name in ("xgb", "xgb_cal"):
        from xgboost import XGBClassifier

        def xgb():
            return XGBClassifier(max_depth=3, n_estimators=300, learning_rate=0.05, subsample=0.8,
                                 colsample_bytree=0.8, eval_metric="logloss", random_state=seed, n_jobs=2)

        p = xgb().fit(X.astype(float), y).predict_proba(Xt.astype(float))[:, 1]
        if name == "xgb":
            return p
        # Platt scaling (protocol v1.1): trees fitted on the earliest 80% of training periods, a logistic
        # recalibration fitted on the latest 20%, then applied to the full-data trees' forecasts.
        order = np.argsort(train["period"].astype(str).values, kind="stable")
        cut = int(len(order) * 0.8)
        a, b = order[:cut], order[cut:]
        if y[a].min() == y[a].max() or y[b].min() == y[b].max():
            return p
        pa = xgb().fit(X.iloc[a].astype(float), y[a]).predict_proba(X.iloc[b].astype(float))[:, 1]
        lg = lambda q: np.log(np.clip(q, 1e-6, 1 - 1e-6) / (1 - np.clip(q, 1e-6, 1 - 1e-6)))  # noqa: E731
        cal = LogisticRegression(max_iter=1000).fit(lg(pa).reshape(-1, 1), y[b])
        return cal.predict_proba(lg(p).reshape(-1, 1))[:, 1]
    raise ValueError(name)


def basic(y: np.ndarray, p: np.ndarray, threshold: float) -> dict:
    out = {"n": int(len(y)), "events": int(y.sum()), "base_rate": float(y.mean()) if len(y) else None,
           "mean_forecast": float(p.mean()) if len(y) else None,
           "brier": float(np.mean((p - y) ** 2)) if len(y) else None}
    out["auc"] = float(roc_auc_score(y, p)) if 0 < y.sum() < len(y) else None
    a = p >= threshold
    out.update(threshold=threshold, alerts=int(a.sum()), hits=int((a & (y == 1)).sum()),
               false_alarms=int((a & (y == 0)).sum()), missed=int((~a & (y == 1)).sum()))
    out["precision"] = out["hits"] / out["alerts"] if out["alerts"] else None
    out["recall"] = out["hits"] / out["events"] if out["events"] else None
    if len(y):  # alert on the riskiest 10% of cases
        t10 = p >= np.quantile(p, 0.9)
        out["top10"] = {"alerts": int(t10.sum()), "hits": int((t10 & (y == 1)).sum()),
                        "false_alarms": int((t10 & (y == 0)).sum()), "missed": int((~t10 & (y == 1)).sum())}
    return out


def calibration(y, p, bins: int = 10) -> list[dict]:
    edges = np.linspace(0, 1, bins + 1)
    idx = np.clip(np.digitize(p, edges[1:-1]), 0, bins - 1)
    return [{"bin": f"{edges[b]:.1f}-{edges[b + 1]:.1f}", "n": int((idx == b).sum()),
             "mean_forecast": float(p[idx == b].mean()), "observed": float(y[idx == b].mean())}
            for b in range(bins) if (idx == b).any()]


def skill_ci(y, p, clim, groups, seed: int = 0) -> tuple[float, float, float]:
    """Brier skill against climatology with a 95% interval from a country (cluster) bootstrap."""
    g = pd.Series(groups).astype("category").cat.codes.values
    k = g.max() + 1
    se_m = np.bincount(g, (p - y) ** 2, minlength=k)
    se_c = np.bincount(g, (clim - y) ** 2, minlength=k)
    point = 1 - se_m.sum() / se_c.sum()
    rng = np.random.default_rng(seed)
    w = rng.multinomial(k, np.full(k, 1 / k), size=BOOTSTRAP)
    num, den = w @ se_m, w @ se_c
    s = 1 - num[den > 0] / den[den > 0]
    return float(point), float(np.quantile(s, 0.025)), float(np.quantile(s, 0.975))


def validate(panel: pd.DataFrame, spec: TargetSpec, folds, ycol: str = "y") -> tuple[dict, pd.DataFrame]:
    """folds: list of (test_year, train_mask, test_mask). Returns (report, out-of-sample predictions)."""
    parts = []
    per_year = []
    for Y, tr, te in folds:
        train, test = panel[tr], panel[te]
        if not len(test) or train[ycol].nunique() < 2:
            continue
        d = pd.DataFrame({"iso3": test["iso3"].values, "period": test["period"].astype(str).values,
                          "test_year": Y, "y": test[ycol].astype(int).values,
                          "onset": (test[spec.onset_feature].fillna(0).values == 0)})
        for m in MODELS:
            d[f"p_{m}"] = fit_predict(m, train, test, spec, ycol)
        parts.append(d)
        per_year.append({"test_year": int(Y), "n": len(d), "events": int(d["y"].sum()),
                         **{m: round(float(np.mean((d[f"p_{m}"] - d["y"]) ** 2)), 5) for m in MODELS}})
        print(f"  {spec.id} {Y}: n={len(d)} events={int(d['y'].sum())} " +
              " ".join(f"{m}={per_year[-1][m]:.4f}" for m in MODELS), flush=True)
    if not parts:
        return {"target": spec.id, "definition": spec.definition, "unit": spec.unit, "status": "not run",
                "reason": "no fold had both outcomes in training (outcome data missing)", "passed": False,
                "checks": {}, "best_model": None, "relative_calibration_error": None}, pd.DataFrame()
    oos = pd.concat(parts, ignore_index=True)
    y = oos["y"].values
    rep = {"target": spec.id, "definition": spec.definition, "unit": spec.unit, "status": "run",
           "test_years": [r["test_year"] for r in per_year], "per_year": per_year, "pooled": {}, "onset": {}}
    for m in MODELS:
        p = oos[f"p_{m}"].values
        rep["pooled"][m] = basic(y, p, spec.threshold)
        pt, lo, hi = skill_ci(y, p, oos["p_climatology"].values, oos["iso3"].values)
        rep["pooled"][m]["skill_vs_climatology"] = {"point": pt, "low": lo, "high": hi}
        o = oos["onset"].values
        rep["onset"][m] = basic(y[o], p[o], spec.threshold)
    cands = ("logit", "xgb") if spec.protocol == "1.0" else ("logit", "xgb", "xgb_cal")
    best = min(cands, key=lambda m: rep["pooled"][m]["brier"])
    b = rep["pooled"][best]
    rel_cal = abs(b["mean_forecast"] - b["base_rate"]) / b["base_rate"] if b["base_rate"] else None
    checks = {
        "skill_above_zero": b["skill_vs_climatology"]["low"] > 0,
        "beats_history": b["brier"] < rep["pooled"]["history"]["brier"],
        "calibrated_in_large": rel_cal is not None and rel_cal <= 0.25,
    }
    if spec.protocol != "1.0":  # v1.1: skill must hold in both halves of the test period
        yrs = sorted(oos["test_year"].unique())
        mid = yrs[len(yrs) // 2]
        halves = {}
        for name, m in (("early", oos["test_year"] < mid), ("late", oos["test_year"] >= mid)):
            yy, pp, cc = y[m.values], oos.loc[m, f"p_{best}"].values, oos.loc[m, "p_climatology"].values
            den = np.sum((cc - yy) ** 2)
            halves[name] = float(1 - np.sum((pp - yy) ** 2) / den) if den else None
        rep["split_half_skill"] = halves
        checks["stable_in_both_halves"] = all(v is not None and v > 0 for v in halves.values())
        checks["beats_rule"] = b["brier"] < rep["pooled"]["rule"]["brier"]
    # Early-warning grade (v1.1, reported for every target): does the model help where the outcome is
    # new (onset subset), beyond persistence and the simple rule?
    on = rep["onset"]
    ew = {"beats_persistence_on_onsets": on[best]["brier"] is not None and on[best]["brier"] < on["history"]["brier"],
          "beats_rule_on_onsets": on[best]["brier"] is not None and on[best]["brier"] < on["rule"]["brier"],
          "onset_auc_at_least_0.70": (on[best]["auc"] or 0) >= 0.70}
    rep.update(best_model=best, calibration=calibration(y, oos[f"p_{best}"].values),
               relative_calibration_error=rel_cal, checks=checks, passed=all(checks.values()),
               early_warning=ew, early_warning_value=all(ew.values()))
    return rep, oos


def lead_times(oos: pd.DataFrame, onsets: pd.DataFrame, model: str, threshold: float, window: int = 6) -> dict:
    """Monthly targets. onsets: iso3, period (YYYY-MM) of the first event after 12 event-free months.
    A warning is a forecast at or above the threshold issued 1..window months before the onset month.
    Lead time = onset month minus the month of the earliest such warning."""
    p = oos.set_index(["iso3", "period"])[f"p_{model}"]
    rows = []
    for r in onsets.itertuples(index=False):
        m0 = pd.Period(r.period, "M")
        lead = None
        for k in range(window, 0, -1):
            v = p.get((r.iso3, str(m0 - k)))
            if v is not None and v >= threshold:
                lead = k
                break
        covered = any((r.iso3, str(m0 - k)) in p.index for k in range(1, window + 1))
        if covered:
            rows.append(lead)
    n = len(rows)
    warned = [x for x in rows if x is not None]
    return {"onsets": n, "warned_1_3_months": sum(1 for x in warned if x <= 3),
            "warned_4_6_months": sum(1 for x in warned if x > 3), "not_warned": n - len(warned),
            "median_lead_months": float(np.median(warned)) if warned else None, "window_months": window,
            "threshold": threshold}


def annual_folds(panel: pd.DataFrame, first: int, ycol: str = "y"):
    """Row year y forecasts outcome year y+1. Test outcome year T uses training rows whose outcome
    year is at most T-1 (row year <= T-2)."""
    lab = panel[ycol].notna()
    last = int(panel.loc[lab, "year"].max()) + 1
    return [(T, lab & (panel["year"] <= T - 2), lab & (panel["year"] == T - 1)) for T in range(first, last + 1)]


def monthly_folds(panel: pd.DataFrame, first: int, h: int, ycol: str = "y"):
    lab = panel[ycol].notna()
    years = sorted(panel.loc[lab, "month"].dt.year.unique())
    out = []
    for Y in years:
        if Y < first:
            continue
        origin = pd.Period(f"{Y - 1}-12", "M")
        out.append((int(Y), lab & (panel["month"] <= origin - h), lab & (panel["month"].dt.year == Y)))
    return out


def fit_current(panel: pd.DataFrame, spec: TargetSpec, model: str, current: pd.DataFrame,
                ycol: str = "y") -> np.ndarray:
    train = panel[panel[ycol].notna()]
    return fit_predict(model, train, current, spec, ycol)
