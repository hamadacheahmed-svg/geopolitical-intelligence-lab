"""Statistical tests for forecast evaluation (Phase 4).

Forecast comparisons on a country-month panel must respect dependence: errors for the same
country are correlated over time. All tests here therefore cluster by country.

* paired_score_test: difference in mean loss between two forecasts on identical rows
  (a Diebold-Mariano-type test with country-clustered standard errors) plus a country
  block-bootstrap confidence interval.
* calibration: logistic recalibration intercept and slope (Cox 1958), expected calibration
  error, and Spiegelhalter's (1986) Z test of calibration.
"""

from __future__ import annotations

import math

import numpy as np
import pandas as pd

EPS = 1e-6


def _norm_sf(z: float) -> float:
    return 0.5 * math.erfc(z / math.sqrt(2))


def clustered_mean_se(x: np.ndarray, clusters: np.ndarray) -> tuple[float, float]:
    """Mean of x and its cluster-robust standard error (CR1 correction)."""
    x = np.asarray(x, float)
    n, mean = len(x), float(np.mean(x))
    sums = pd.Series(x - mean).groupby(np.asarray(clusters)).sum().to_numpy()
    g = len(sums)
    if g < 2:
        return mean, float("nan")
    var = (g / (g - 1)) * np.sum(sums ** 2) / n ** 2
    return mean, float(math.sqrt(var))


def paired_score_test(p_a, p_b, y, clusters, loss: str = "brier", n_boot: int = 2000, seed: int = 20261215) -> dict:
    """H0: equal expected loss. Negative mean difference = forecast A is better."""
    p_a, p_b, y = (np.asarray(v, float) for v in (p_a, p_b, y))
    if loss == "brier":
        d = (p_a - y) ** 2 - (p_b - y) ** 2
    elif loss == "log":
        pa, pb = np.clip(p_a, 1e-15, 1 - 1e-15), np.clip(p_b, 1e-15, 1 - 1e-15)
        d = -(y * np.log(pa) + (1 - y) * np.log(1 - pa)) + (y * np.log(pb) + (1 - y) * np.log(1 - pb))
    else:
        raise ValueError(loss)
    mean, se = clustered_mean_se(d, clusters)
    z = mean / se if se and se > 0 else float("nan")
    p = 2 * _norm_sf(abs(z)) if np.isfinite(z) else float("nan")
    # Country block bootstrap: resample whole countries.
    rng = np.random.default_rng(seed)
    frame = pd.DataFrame({"d": d, "c": np.asarray(clusters)})
    by_c = frame.groupby("c")["d"].agg(["sum", "size"])
    sums, sizes = by_c["sum"].to_numpy(), by_c["size"].to_numpy()
    idx = rng.integers(0, len(sums), size=(n_boot, len(sums)))
    boot = sums[idx].sum(1) / sizes[idx].sum(1)
    lo, hi = np.percentile(boot, [2.5, 97.5])
    return {"loss": loss, "mean_difference": mean, "clustered_se": se, "z": z, "p_value": p,
            "ci95_bootstrap": [float(lo), float(hi)], "n": int(len(d)), "clusters": int(len(sums)),
            "a_better_significant": bool(hi < 0), "b_better_significant": bool(lo > 0)}


def calibration(p, y, bins: int = 10) -> dict:
    """Recalibration intercept/slope, expected calibration error, Spiegelhalter Z."""
    import statsmodels.api as sm

    p, y = np.asarray(p, float), np.asarray(y, float)
    pc = np.clip(p, EPS, 1 - EPS)
    lp = np.log(pc / (1 - pc))
    out: dict = {}
    try:
        fit = sm.GLM(y, sm.add_constant(lp), family=sm.families.Binomial()).fit()
        out["calibration_intercept"], out["calibration_slope"] = (float(v) for v in fit.params)
        out["slope_ci95"] = [float(v) for v in fit.conf_int()[1]]
        # Calibration-in-the-large: intercept with slope fixed at 1 (offset).
        fit_l = sm.GLM(y, np.ones_like(lp), family=sm.families.Binomial(), offset=lp).fit()
        out["calibration_in_the_large"] = float(fit_l.params[0])
    except Exception as exc:  # noqa: BLE001 - perfect separation etc.
        out["calibration_error"] = str(exc)
    edges = np.linspace(0, 1, bins + 1)
    idx = np.clip(np.digitize(p, edges[1:-1], right=True), 0, bins - 1)
    df = pd.DataFrame({"b": idx, "p": p, "y": y}).groupby("b").agg(n=("y", "size"), p=("p", "mean"), y=("y", "mean"))
    out["ece"] = float((df["n"] * (df["p"] - df["y"]).abs()).sum() / len(p))
    out["max_bin_gap"] = float((df["p"] - df["y"]).abs().max())
    num = np.sum((y - p) * (1 - 2 * p))
    den = math.sqrt(np.sum(((1 - 2 * p) ** 2) * p * (1 - p)))
    z = float(num / den) if den > 0 else float("nan")
    out["spiegelhalter_z"] = z
    out["spiegelhalter_p"] = 2 * _norm_sf(abs(z)) if np.isfinite(z) else float("nan")
    return out


def reliability_plot(sets: dict[str, tuple], path, title: str, bins: int = 10) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(5.5, 5.5), dpi=150)
    ax.plot([0, 1], [0, 1], linestyle="--", color="#888888", linewidth=1, label="Perfect calibration")
    edges = np.linspace(0, 1, bins + 1)
    for name, (p, y) in sets.items():
        p, y = np.asarray(p, float), np.asarray(y, float)
        idx = np.clip(np.digitize(p, edges[1:-1], right=True), 0, bins - 1)
        df = pd.DataFrame({"b": idx, "p": p, "y": y}).groupby("b").agg(p=("p", "mean"), y=("y", "mean"), n=("y", "size"))
        ax.plot(df["p"], df["y"], marker="o", linewidth=1.5, label=name)
    ax.set_xlabel("Forecast probability (bin mean)")
    ax.set_ylabel("Observed frequency")
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.set_title(title, fontsize=10)
    ax.legend(fontsize=8, loc="upper left", frameon=False)
    ax.grid(alpha=0.2)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)
