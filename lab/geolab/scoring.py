"""Probability forecast scoring, implemented from first principles so results can be checked
independently of Version 2's own code.

References: Brier (1950) for the Brier score; Murphy (1973) for the reliability-resolution-
uncertainty decomposition (exact only when forecasts within a bin are identical, so the
binned version reported here is an approximation).
"""

from __future__ import annotations

import numpy as np
import pandas as pd

EPS = 1e-15


def _arrays(p, y):
    p = np.asarray(p, dtype=float)
    y = np.asarray(y, dtype=float)
    if p.shape != y.shape:
        raise ValueError("probabilities and outcomes differ in length")
    if np.isnan(p).any() or np.isnan(y).any():
        raise ValueError("missing values: remove unresolved forecasts before scoring")
    if ((p < 0) | (p > 1)).any():
        raise ValueError("probabilities outside [0, 1]")
    if not np.isin(y, (0, 1)).all():
        raise ValueError("outcomes must be 0 or 1")
    return p, y


def brier(p, y) -> float:
    p, y = _arrays(p, y)
    return float(np.mean((p - y) ** 2))


def log_loss(p, y) -> float:
    p, y = _arrays(p, y)
    p = np.clip(p, EPS, 1 - EPS)
    return float(-np.mean(y * np.log(p) + (1 - y) * np.log(1 - p)))


def brier_skill(p, y, reference_p) -> float:
    """1 - BS/BS_ref. Positive = better than the reference."""
    ref = brier(reference_p, y)
    return float("nan") if ref == 0 else 1 - brier(p, y) / ref


def roc_auc(p, y) -> float:
    """Mann-Whitney formulation with average ranks for ties."""
    p, y = _arrays(p, y)
    n1, n0 = int(y.sum()), int(len(y) - y.sum())
    if n1 == 0 or n0 == 0:
        return float("nan")
    ranks = pd.Series(p).rank(method="average").to_numpy()
    return float((ranks[y == 1].sum() - n1 * (n1 + 1) / 2) / (n1 * n0))


def reliability_table(p, y, bins: int = 10) -> pd.DataFrame:
    p, y = _arrays(p, y)
    edges = np.linspace(0, 1, bins + 1)
    idx = np.clip(np.digitize(p, edges[1:-1], right=True), 0, bins - 1)
    df = pd.DataFrame({"bin": idx, "p": p, "y": y})
    out = df.groupby("bin").agg(n=("y", "size"), mean_forecast=("p", "mean"), observed_rate=("y", "mean")).reset_index()
    out["bin_lower"] = edges[out["bin"]]
    out["bin_upper"] = edges[out["bin"] + 1]
    return out[["bin_lower", "bin_upper", "n", "mean_forecast", "observed_rate"]]


def murphy_decomposition(p, y, bins: int = 10) -> dict:
    p, y = _arrays(p, y)
    table = reliability_table(p, y, bins)
    n, base = len(y), y.mean()
    rel = float((table["n"] * (table["mean_forecast"] - table["observed_rate"]) ** 2).sum() / n)
    res = float((table["n"] * (table["observed_rate"] - base) ** 2).sum() / n)
    unc = float(base * (1 - base))
    return {"reliability": rel, "resolution": res, "uncertainty": unc,
            "brier_from_decomposition": rel - res + unc, "brier": brier(p, y)}


def score_all(p, y, reference_p=None) -> dict:
    p, y = _arrays(p, y)
    out = {"n": int(len(y)), "positives": int(y.sum()), "base_rate": float(y.mean()),
           "brier": brier(p, y), "log_loss": log_loss(p, y), "roc_auc": roc_auc(p, y)}
    out.update({f"murphy_{k}": v for k, v in murphy_decomposition(p, y).items() if k != "brier"})
    if reference_p is not None:
        out["brier_skill_vs_reference"] = brier_skill(p, y, reference_p)
    return out
