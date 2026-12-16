"""EXP006: does Version 2's predictive skill depend on time since the last state-based violence?

Implements the FROZEN protocol v1.1 (approved for scripting by Med, 2026-12-16 00:47 UTC):
https://claude.ai/artifact/2pFvEBR1eqvLYcGbwiYDw6
Section numbers in comments (e.g. "P3.2") refer to that protocol.

Lab only. Imports Version 2's code read-only; writes only to the output folder given as the first
argument; no secrets; never clamps, corrects or fixes any model. Stops (exit code 1) if any gate or
validation check fails (P5.4). Do not run without Med's separate explicit approval.
"""
from __future__ import annotations

import hashlib
import json
import math
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

OUTDIR = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent / "exp006_results"
sys.argv = [sys.argv[0], str(OUTDIR / "gate_ab")]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_repro as rr  # noqa: E402  (Gate A/B helpers; puts Version 2's pipeline on the path)
from ewlab import model  # noqa: E402
from sklearn.linear_model import LogisticRegression  # noqa: E402
from sklearn.metrics import average_precision_score  # noqa: E402

OUTDIR.mkdir(parents=True, exist_ok=True)
PROTOCOL = {"version": "1.1", "url": "https://claude.ai/artifact/2pFvEBR1eqvLYcGbwiYDw6"}
EPS = model.EPS                      # P2: Version 2's clipping, [1e-6, 1 - 1e-6]
TOL = 0.01                           # P5.2, P5.3
BACKTEST_SHA = "cc47deb0933ec693ec303000200a47161b8efadee1b3ee284fa3169918fd9455"  # P5.1 (LF-normalised)
B, SEED = 2000, 20261216             # P3.6
XGB_SEED, XGB_THREADS = 0, 4         # P1.1, P5.6
JUL26 = pd.Period("2026-07", "M")    # D2
CAND_FROM = pd.Period("2025-10", "M")  # D7: outcome window includes a 2026 month
ANNUAL = ["wb_log_pop", "wb_log_gdppc", "wb_gdp_growth", "wb_infant_mort", "vdem_polyarchy", "vdem_libdem"]
BANDS6 = [(0, 5, "0-5"), (6, 11, "6-11"), (12, 23, "12-23"), (24, 35, "24-35"), (36, 239, "36-239"), (240, 240, "240")]
BANDS_INF = [(0, 5, "0-5"), (6, 11, "6-11"), (12, 23, "12-23"), (24, 239, "24-239"), (240, 240, "240")]  # D4
KNOTS = np.log1p(np.array([0, 6, 12, 24, 60, 239], dtype=float))  # P3.2: ln 1, ln 7, ..., ln 240
X_LO, X_HI = math.log(7), math.log(121)                            # 6 and 120 months
# P1.4: primary-sample counts that must be reproduced before any metric (P5.4)
EXPECTED_PRIMARY = {"rows": 37758, "countries": 217, "positives": 6377,
                    "bands": {"0-5": (7010, 5867, 261, 69), "6-11": (771, 175, 84, 36), "12-23": (772, 129, 52, 25),
                              "24-239": (5507, 137, 48, 34), "240": (23698, 69, 24, 24)}}
R: dict = {"protocol": PROTOCOL, "started_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
           "status": "RUNNING", "deviations": []}


# ---------------------------------------------------------------- utilities
def save():
    (OUTDIR / "exp006_report.json").write_text(json.dumps(R, indent=1, default=str), encoding="utf-8")


def stop(reason: str):
    R["status"] = "STOPPED"
    R["stop_reason"] = reason
    save()
    print("STOPPED:", reason, flush=True)
    sys.exit(1)


def clip(p):
    return np.clip(np.asarray(p, dtype=float), EPS, 1 - EPS)


def band_of(m: np.ndarray, bands) -> np.ndarray:
    out = np.empty(len(m), dtype=object)
    for lo, hi, name in bands:
        out[(m >= lo) & (m <= hi)] = name
    return out


def episode_ids(df: pd.DataFrame, band_col: str) -> pd.Series:
    """P1.3: maximal run of consecutive months, same country, y_90 = 1, same band. Returns an id for
    every positive row (NaN otherwise) and is computed only within the rows given."""
    d = df.sort_values(["iso3", "month"])
    g = d.groupby("iso3")
    cont = ((g["y"].shift(1) == 1) & (g[band_col].shift(1) == d[band_col])
            & (g["month"].shift(1) == d["month"] - 1))
    start = (d["y"] == 1) & ~cont
    ids = start.cumsum().where(d["y"] == 1)
    return ids.reindex(df.index)


# ---------------------------------------------------------------- baselines (P2.1), fitted per fold
def b1_rates(train: pd.DataFrame) -> tuple[dict, float]:
    return train.groupby("band6")["y"].mean().to_dict(), float(train["y"].mean())


def b2_design(m: np.ndarray) -> np.ndarray:
    m = np.asarray(m, dtype=float)
    cens = m == 240
    x = np.where(cens, 0.0, np.log1p(m))
    return np.column_stack([x, x ** 2, (m == 0).astype(float), cens.astype(float)])


SKLEARN_PIN = "1.10.0"   # pipeline/requirements.txt
LOGIT_MAX_ITER = 10000
LOGIT_FITS = {"fits": 0, "not_converged": 0}


def unpenalised_logit() -> LogisticRegression:
    """P2.1 'unpenalised logistic regression' (B2, and the calibration slope in P2.3).

    Verified against the pinned scikit-learn 1.10.0 (installed signature and source, 16 Dec 2026):
    * LogisticRegression.__init__ has NO `penalty` argument in 1.10.0, so `penalty=None` is not
      available there (it would be rejected as an unexpected keyword).
    * `alpha` multiplies the penalty term; the 1.10.0 documentation states "alpha = 0 is equivalent
      to unpenalized logistic regression".
    * In fit(), alpha == 0 (with C left at its default) forces l1_ratio = 0, and the L2 strength
      passed to the solver is alpha / sum(sample_weight) = 0: the objective is the plain negative
      log-likelihood, i.e. the maximum-likelihood logistic regression the protocol specifies.
    * solver is fixed to 'lbfgs' (liblinear refuses alpha = 0; 'auto' is avoided for transparency).
    main() stops before any model is fitted if the installed version is not 1.10.0 (P5.4)."""
    return LogisticRegression(alpha=0.0, solver="lbfgs", max_iter=LOGIT_MAX_ITER)


def check_converged(lr: LogisticRegression) -> LogisticRegression:
    LOGIT_FITS["fits"] += 1
    if int(np.max(lr.n_iter_)) >= LOGIT_MAX_ITER:
        LOGIT_FITS["not_converged"] += 1
    return lr


def fit_b2(train):
    return check_converged(unpenalised_logit().fit(b2_design(train["m"].values), train["y"].values))


def fit_b3(train):
    mdl = model.make("logit")  # Version 2's logit pipeline, structural features only
    return mdl.fit(train[ANNUAL], train["y"].values)


def backtest(P: pd.DataFrame, days: int, with_all: bool):
    """Version 2's rolling-origin folds (model.folds), Version 2's models (model.fit_predict), plus the
    protocol baselines. Returns one row per test country-month with UNROUNDED forecasts."""
    ycol = f"y_{days}"
    out, b1_fallback = [], 0
    for Y, tr, te in model.folds(P, days):
        train, test = P[tr].copy(), P[te].copy()
        train["y"] = train[ycol].astype(int)
        res = pd.DataFrame({"iso3": test["iso3"].values, "month": test["month"].values, "test_year": int(Y),
                            "y": test[ycol].astype(int).values, "m": test["sb_months_since"].values,
                            "sb_any_12": test["sb_any_12"].values,
                            "sb_events_12": test["sb_events_12"].values}, index=test.index)
        for name in (("climatology", "history", "logit", "xgb") if with_all else ("logit", "xgb")):
            res[f"p_{name}"] = model.fit_predict(name, train, test, ycol)   # Version 2 code path
        train["m"] = train["sb_months_since"].values
        train["band6"] = band_of(train["m"].values, BANDS6)
        rates, overall = b1_rates(train)
        b6 = band_of(res["m"].values, BANDS6)
        missing = ~pd.Series(b6).isin(rates.keys()).values
        b1_fallback += int(missing.sum())
        res["r_b1"] = clip([rates.get(b, overall) for b in b6])
        res["r_b2"] = clip(fit_b2(train).predict_proba(b2_design(res["m"].values))[:, 1])
        if with_all:
            res["r_b3"] = clip(fit_b3(train).predict_proba(test[ANNUAL])[:, 1])
            res["r_b4"] = res["p_history"].values  # B4 = Version 2's history model (P2.1)
        out.append(res)
        print(f"  {days}d fold {Y}: train {int(tr.sum())}, test {int(te.sum())}", flush=True)
    return pd.concat(out), b1_fallback


def add_b1_audit(D: pd.DataFrame) -> np.ndarray:
    """P2.1 B1-audit (comparison only): mean outcome of quiet rows (m >= 12) in all EARLIER test years
    (whole years), defined from 2013. NaN where undefined."""
    q = D[D["m"] >= 12]
    yr = q.groupby("test_year")["y"].agg(["sum", "size"]).sort_index().cumsum().shift(1)
    rate = (yr["sum"] / yr["size"]).to_dict()
    return np.where(D["m"] >= 12, D["test_year"].map(rate).astype(float), np.nan)


# ---------------------------------------------------------------- metrics (P2.2, P2.3, P2.4)
def bss(y, p, r):
    den = np.sum((r - y) ** 2)
    return float(1 - np.sum((p - y) ** 2) / den) if den > 0 else np.nan


def ap(y, p):
    return float(average_precision_score(y, p)) if 0 < y.sum() < len(y) else np.nan


def calib(y, p):
    lp = np.log(p / (1 - p))
    if y.sum() in (0, len(y)):
        return {"slope": np.nan, "intercept": np.nan, "citl_intercept": np.nan}
    lr = check_converged(unpenalised_logit().fit(lp.reshape(-1, 1), y))
    a = 0.0                                   # intercept with logit(p) as offset: Newton-Raphson
    for _ in range(100):
        mu = 1 / (1 + np.exp(-(a + lp)))
        step = np.sum(y - mu) / np.sum(mu * (1 - mu))
        a += step
        if abs(step) < 1e-10:
            break
    return {"slope": float(lr.coef_[0, 0]), "intercept": float(lr.intercept_[0]), "citl_intercept": float(a)}


def dm_test(y, p, r, iso):
    d = (r - y) ** 2 - (p - y) ** 2
    n, dbar = len(d), d.mean()
    s = pd.Series(d - dbar).groupby(np.asarray(iso)).sum().values
    G = len(s)
    se = math.sqrt(G / (G - 1) * np.sum(s ** 2)) / n
    z = dbar / se if se > 0 else np.nan
    pval = math.erfc(abs(z) / math.sqrt(2)) if np.isfinite(z) else np.nan
    return {"mean_d": float(dbar), "se_cr1": se, "z": z, "p_two_sided": pval, "clusters": G}


def top10_flags(mcode: np.ndarray, p: np.ndarray) -> np.ndarray:
    """P2.3 top-10% rule, applied to the rows of ONE band of the scored set (called separately per band).

    For each calendar month, the threshold is the 90th percentile of the forecasts of that month's
    rows, by NumPy's default ('linear') definition: with the n values sorted v_0 <= ... <= v_{n-1},
    h = 0.9 (n - 1), threshold = v_floor(h) + (h - floor(h)) (v_ceil(h) - v_floor(h)).
    A row is flagged if its forecast is AT OR ABOVE the threshold, so ties at the threshold are all
    flagged. Rows passed more than once (a country drawn twice in a bootstrap replicate) count as
    separate rows, as in every other bootstrap statistic.
    Returns (flags, number of rows whose forecast equals its month's threshold exactly). Because ties
    are all flagged, the ACTUAL share of rows flagged can exceed 10%; it is reported, not forced."""
    order = np.lexsort((p, mcode))
    ms, ps = mcode[order], p[order]
    starts = np.r_[0, np.flatnonzero(ms[1:] != ms[:-1]) + 1]
    sizes = np.diff(np.r_[starts, len(ms)])
    h = 0.9 * (sizes - 1)
    lo = np.floor(h).astype(int)
    hi = np.minimum(lo + 1, sizes - 1)
    v_lo, v_hi = ps[starts + lo], ps[starts + hi]
    thr_g = np.minimum(v_lo + (h - lo) * (v_hi - v_lo), v_hi)  # guard: never above v_ceil(h) by rounding
    thr = np.empty(len(p))
    thr[order] = np.repeat(thr_g, sizes)
    return p >= thr, int(np.sum(p == thr))


def recall_burden(flags: np.ndarray, first: np.ndarray) -> tuple[float, float]:
    """P2.3: recall = caught first months / episodes; alert burden = flagged rows / caught episodes."""
    n_ep = int(first.sum())
    caught = int(flags[first].sum())
    recall = caught / n_ep if n_ep else np.nan
    burden = flags.sum() / caught if caught else np.nan
    return recall, burden


# ---------------------------------------------------------------- E1 spline (P3.2)
def rcs_basis(x: np.ndarray) -> np.ndarray:
    k = KNOTS
    pos = lambda u: np.maximum(u, 0.0) ** 3
    cols = [np.ones_like(x), x]
    for j in range(4):
        cols.append(pos(x - k[j]) - pos(x - k[4]) * (k[5] - k[j]) / (k[5] - k[4])
                    + pos(x - k[5]) * (k[4] - k[j]) / (k[5] - k[4]))
    return np.column_stack(cols)


BASIS_LO, BASIS_HI = rcs_basis(np.array([X_LO]))[0], rcs_basis(np.array([X_HI]))[0]


def theta(X: np.ndarray, d: np.ndarray) -> float:
    beta, *_ = np.linalg.lstsq(X, d, rcond=None)
    return float((BASIS_HI - BASIS_LO) @ beta / (X_HI - X_LO))


# ---------------------------------------------------------------- bootstrap engine (P3.6)
class Boot:
    """Country-cluster bootstrap (P3.6): each replicate draws, with replacement, as many countries as
    the sample has, from the sample's own countries; a drawn country brings ALL its rows (positions in
    D), so clusters stay whole. Draws come from numpy default_rng(20261216); samples with the same
    country set (Primary, S1, S2, R1, R2 all have the same 217 countries if the counts hold) get the
    identical replicates."""
    def __init__(self, D: pd.DataFrame, mask: np.ndarray):
        self.countries = np.array(sorted(D.loc[mask, "iso3"].unique()))
        iso = D["iso3"].values
        self.rows = {c: np.flatnonzero(iso == c) for c in self.countries}
        rng = np.random.default_rng(SEED)
        self.draws = [rng.choice(self.countries, size=len(self.countries), replace=True) for _ in range(B)]

    def replicate(self, b: int) -> np.ndarray:
        return np.concatenate([self.rows[c] for c in self.draws[b]])


def pct(a, q):
    a = np.asarray([v for v in a if np.isfinite(v)])
    return float(np.percentile(a, q)) if len(a) else np.nan


def verdict_e1(lo, hi):
    return "SUPPORTED" if hi < 0 else ("CONTRADICTED" if lo > 0 else "INCONCLUSIVE")


def verdict_e3(L5, U95):
    return "SUPPORT" if U95 < 0.05 else ("EVIDENCE AGAINST" if L5 > 0.05 else "INCONCLUSIVE")


def verdict_e4(lo, hi):
    return "SUPPORTED" if hi < 1 else ("CONTRADICTED" if lo > 1 else "INCONCLUSIVE")


def sufficient(sub: pd.DataFrame, ep_col: str) -> tuple[bool, int, int]:
    eps = int(sub[ep_col].nunique())
    ctry = int(sub.loc[sub["y"] == 1, "iso3"].nunique())
    return (eps >= 20 and ctry >= 15), eps, ctry


def analyse(name: str, D: pd.DataFrame, mask: np.ndarray, pcol="p_xgb", b1col="r_b1",
            b2col="r_b2", e1=True, extra_refs=("r_b3", "r_b4", "p_climatology")) -> dict:
    """Primary-style analysis of one sample (P3.2-P3.5), with bootstrap intervals."""
    boot = Boot(D, mask)
    y_all, p_all, b1_all, b2_all = (D[c].values.astype(float) for c in ("y", pcol, b1col, b2col))
    m_all, inf_all = D["m"].values, D["band_inf"].values
    mcode, first_any = D["mcode"].values, D["first_of_ep"].values
    out = {"sample": name, "rows": int(mask.sum()), "countries": int(D.loc[mask, "iso3"].nunique()),
           "positives": int(y_all[mask].sum())}
    groups = {g: mask & (inf_all == g) for _, _, g in BANDS_INF}
    # Point estimates (P2.2, P2.3)
    pts = {}
    for g, gm in groups.items():
        y, p, r1, r2 = y_all[gm], p_all[gm], b1_all[gm], b2_all[gm]
        suff, eps, ctry = sufficient(D[gm], "ep_inf")
        pi = float(y.mean()) if len(y) else np.nan
        e = {"rows": int(gm.sum()), "positives": int(y.sum()), "prevalence": pi, "episodes": eps,
             "countries_with_positive": ctry, "sufficient": suff,
             "ap_xgb": ap(y, p), "ap_b2": ap(y, r2), "bss_vs_b1": bss(y, p, r1), "bss_vs_b2": bss(y, p, r2),
             "citl_ratio": float(p.mean() / y.mean()) if y.sum() else np.nan, **calib(y, p),
             "dm_vs_b2": dm_test(y, p, r2, D.loc[gm, "iso3"].values) if len(y) else None}
        e["ap_lift"] = e["ap_xgb"] / pi if pi else np.nan
        e["ap_diff_vs_b2"] = e["ap_xgb"] - e["ap_b2"]
        for rc in (b1col, *extra_refs):    # P2.2: paired AP difference against each baseline
            if rc in D:
                rv = D[rc].values[gm].astype(float)
                e[f"bss_vs_{rc}"] = bss(y, p, rv)
                e[f"ap_{rc}"] = ap(y, rv)
                e[f"ap_diff_vs_{rc}"] = e["ap_xgb"] - e[f"ap_{rc}"]
        if "p_climatology" in extra_refs:
            e["climatology_note"] = "reported for continuity only; misspecified reference (protocol 2.1)"
        # P2.3 episode recall / alert burden: thresholds from this band's scored rows, month by month
        gi0 = np.flatnonzero(gm)
        fl, ties = top10_flags(mcode[gi0], p_all[gi0])
        e["episode_recall_top10"], e["alert_burden"] = recall_burden(fl, first_any[gi0])
        e["alerts"] = {"rows_flagged": int(fl.sum()), "actual_alert_share": float(fl.mean()) if len(fl) else np.nan,
                       "rows_tied_at_threshold": ties, "band_months": int(len(np.unique(mcode[gi0]))),
                       "nominal_share": 0.10}
        pts[g] = e
    out["bands"] = pts
    out["dm_vs_b2_overall"] = dm_test(y_all[mask], p_all[mask], b2_all[mask], D["iso3"].values[mask])  # P2.4
    # E1 (P3.2): rows with 0 <= m <= 239
    curve = mask & (m_all <= 239)
    d_all = (b2_all - y_all) ** 2 - (p_all - y_all) ** 2
    X_all = rcs_basis(np.log1p(np.minimum(m_all, 239).astype(float)))
    if e1:
        th = theta(X_all[curve], d_all[curve])
        out["E1"] = {"theta": th, "delta_6_to_120": th * (X_HI - X_LO), "rows": int(curve.sum())}
    # Bootstrap (P3.6): same replicates for every statistic
    bs = {g: {k: [] for k in ("ap_lift", "ap_diff_vs_b2", "bss_vs_b1", "bss_vs_b2", "citl_ratio", "recall",
                              "alert_share")}
          for g in groups}
    th_bs, degenerate, bss_den0 = [], {g: 0 for g in groups}, {g: 0 for g in groups}
    e1_rank_deficient = 0
    for b in range(B):
        idx = boot.replicate(b)
        if e1:
            ci = idx[curve[idx]]
            if np.linalg.matrix_rank(X_all[ci]) < X_all.shape[1]:
                e1_rank_deficient += 1   # recorded only; the estimate itself is not altered
            th_bs.append(theta(X_all[ci], d_all[ci]))
        for g, gm in groups.items():
            gi = idx[gm[idx]]
            if len(gi) == 0:
                degenerate[g] += 1
                continue
            y, p, r1, r2 = y_all[gi], p_all[gi], b1_all[gi], b2_all[gi]
            if y.sum() == 0:
                degenerate[g] += 1
            else:
                a_x, a_2 = ap(y, p), ap(y, r2)
                bs[g]["ap_lift"].append(a_x / y.mean())
                bs[g]["ap_diff_vs_b2"].append(a_x - a_2)
                bs[g]["citl_ratio"].append(p.mean() / y.mean())
                # thresholds RECALCULATED in this replicate, per month, within this band (forecasts fixed)
                fl, _ = top10_flags(mcode[gi], p)
                bs[g]["recall"].append(recall_burden(fl, first_any[gi])[0])
                bs[g]["alert_share"].append(float(fl.mean()))
            v1, v2 = bss(y, p, r1), bss(y, p, r2)
            bs[g]["bss_vs_b1"].append(v1)
            bs[g]["bss_vs_b2"].append(v2)
            if not np.isfinite(v2):
                bss_den0[g] += 1   # P3.4: replicate dropped (denominator 0), counted and reported
    if e1:
        lo, hi = pct(th_bs, 2.5), pct(th_bs, 97.5)
        out["E1"].update({"ci95": [lo, hi], "verdict": verdict_e1(lo, hi), "replicates": len(th_bs),
                          "replicates_non_finite": int(np.sum(~np.isfinite(th_bs))),
                          "replicates_rank_deficient_design": e1_rank_deficient})
    for g in groups:
        e = pts[g]
        e["degenerate_replicates"] = degenerate[g]
        e["bss_vs_b2_replicates_dropped_den0"] = bss_den0[g]
        e["ap_interval_unreliable"] = degenerate[g] > 0.05 * B
        for k, v in bs[g].items():
            e[f"{k}_ci95"] = [pct(v, 2.5), pct(v, 97.5)]
            # every replicate is accounted for: B = used + recorded-but-invalid (NaN) + skipped (degenerate)
            e[f"{k}_replicates_used"] = int(np.sum(np.isfinite(v)))
            e[f"{k}_replicates_invalid_nan"] = int(np.sum(~np.isfinite(v)))
        v = bs[g]["bss_vs_b2"]
        e["bss_vs_b2_L5"], e["bss_vs_b2_U95"] = pct(v, 5), pct(v, 95)
        if g in ("24-239", "240"):   # E3 (P3.4)
            e["E3"] = verdict_e3(e["bss_vs_b2_L5"], e["bss_vs_b2_U95"]) if e["sufficient"] else "INSUFFICIENT FOR INFERENCE"
        if g in ("12-23", "24-239", "240"):  # E4 (P3.5)
            lo, hi = e["citl_ratio_ci95"]
            e["E4"] = verdict_e4(lo, hi) if e["sufficient"] else "INSUFFICIENT FOR INFERENCE"
    # E2 (P3.3): consistency check on point estimates
    L = {g: pts[g]["ap_lift"] for g in groups}
    out["E2_consistent"] = bool(min(L["6-11"], L["12-23"]) > max(L["24-239"], L["240"]))
    return out


def descriptive(D: pd.DataFrame, mask: np.ndarray, pcol="p_xgb") -> dict:
    """P1.2 descriptive tables: six bands and overlapping thresholds (point estimates)."""
    out = {"bands6": {}, "thresholds_excl_240": {}, "thresholds_incl_240": {}}
    def block(gm, ep_col):
        y, p = D["y"].values[gm], D[pcol].values[gm]
        pi = float(y.mean()) if gm.sum() else np.nan
        return {"rows": int(gm.sum()), "positives": int(y.sum()), "prevalence": pi,
                "episodes": int(D.loc[gm, ep_col].nunique()),
                "countries_with_positive": int(D.loc[gm & (D["y"].values == 1), "iso3"].nunique()),
                "ap_xgb": ap(y, p), "ap_lift": ap(y, p) / pi if pi else np.nan,
                "bss_vs_b1": bss(y, p, D["r_b1"].values[gm]), "bss_vs_b2": bss(y, p, D["r_b2"].values[gm])}
    for _, _, g in BANDS6:
        out["bands6"][g] = block(mask & (D["band6"].values == g), "ep6")
    for th in (6, 12, 24, 36):
        out["thresholds_excl_240"][th] = block(mask & (D["m"].values >= th) & (D["m"].values < 240), "ep_inf")
        out["thresholds_incl_240"][th] = block(mask & (D["m"].values >= th), "ep_inf")
    return out


def prepare(D: pd.DataFrame, pcol="p_xgb") -> pd.DataFrame:
    D = D.copy()
    D["band6"] = band_of(D["m"].values, BANDS6)
    D["band_inf"] = band_of(D["m"].values, BANDS_INF)
    D["ep_inf"] = episode_ids(D, "band_inf")
    D["ep6"] = episode_ids(D, "band6")
    order = D.sort_values(["iso3", "month"]).index
    first = D.loc[order].groupby("ep_inf").head(1).index
    D["first_of_ep"] = D.index.isin(first)
    D["mcode"] = pd.factorize(D["month"])[0]  # calendar-month code for the top-10% rule (P2.3)
    return D


def check_counts(D: pd.DataFrame, mask: np.ndarray):
    """P5.4 validation: the primary sample must match protocol section 1.4 exactly."""
    got = {"rows": int(mask.sum()), "countries": int(D.loc[mask, "iso3"].nunique()),
           "positives": int(D.loc[mask, "y"].sum()), "bands": {}}
    for _, _, g in BANDS_INF:
        gm = mask & (D["band_inf"].values == g)
        got["bands"][g] = (int(gm.sum()), int(D.loc[gm, "y"].sum()), int(D.loc[gm, "ep_inf"].nunique()),
                           int(D.loc[gm & (D["y"].values == 1), "iso3"].nunique()))
    R["primary_counts"] = got
    if got != EXPECTED_PRIMARY:
        stop(f"primary-sample counts differ from protocol 1.4: {got}")


# ---------------------------------------------------------------- main sequence (P5.5)
def main():
    t0 = time.time()
    # 1. environment
    R["environment"] = rr.environment()
    save()
    import inspect
    import sklearn
    if sklearn.__version__ != SKLEARN_PIN or "alpha" not in inspect.signature(LogisticRegression).parameters:
        stop(f"scikit-learn {sklearn.__version__} is not the pinned {SKLEARN_PIN}: unpenalised-logit API unverified")
    # 2. Gate A (P5.1): UCDP, auxiliary inputs, forecasts.json/meta.json (run_repro), plus backtest-90d.csv
    # run_repro keeps its own detailed diagnostic report (unchanged); the main report records the outcome
    detail = str(rr.OUT / "report.json")
    try:
        rr.verify_inputs()          # on failure run_repro writes its report, then calls sys.exit(1)
    except SystemExit:
        reason = rr.report.get("stop_reason", "unknown")
        R["gate_A"] = {"result": "FAIL", "failure_reason": reason, "failed_in": "run_repro.verify_inputs",
                       "diagnostic_report": detail, "inputs": rr.report.get("input_checks")}
        stop(f"Gate A failed: {reason} (details: {detail})")
    bt_path = rr.REPO / "data/early-warning/backtest-90d.csv"
    got = hashlib.sha256(bt_path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
    R["gate_A"] = {"result": "PASS", "failure_reason": None, "diagnostic_report": detail,
                   "inputs": rr.report.get("input_checks"),
                   "backtest_90d_sha256": {"expected": BACKTEST_SHA, "got": got, "ok": got == BACKTEST_SHA}}
    if got != BACKTEST_SHA:
        R["gate_A"].update({"result": "FAIL", "failure_reason": "backtest-90d.csv checksum mismatch",
                            "failed_in": "exp006 backtest checksum"})
        stop("Gate A failed: backtest-90d.csv checksum mismatch")
    save()
    # 3. panel, 4. Gate B (P5.2, unchanged)
    P = rr.build_panel()
    pubj = json.loads((rr.REPO / "data/early-warning/forecasts.json").read_text(encoding="utf-8"))
    pub = pd.DataFrame({int(h): {c["iso3"]: c["forecasts"][h]["p"] for c in pubj["countries"]} for h in ("30", "90", "180")})
    R["gate_B"] = rr.gate(rr.forecasts(P, XGB_THREADS), pub)
    save()
    if R["gate_B"]["result"] != "PASS":
        stop("Gate B (point-forecast reproduction) failed")
    # 5. rebuild the 90-day backtest, 6. Gate C (P5.3)
    print("Rebuilding the 90-day backtest with Version 2's model.validate (Gate C)", flush=True)
    v2_rows: list = []
    model.validate(P, 90, rows_out=v2_rows)                  # P5.3: Version 2's own code path
    V = pd.concat(v2_rows, ignore_index=True)
    pb = pd.read_csv(bt_path)
    m_v2 = np.concatenate([P.loc[te, "sb_months_since"].values for _, _, te in model.folds(P, 90)])  # same row order as validate
    mine = V.rename(columns={"month": "month_s", "outcome": "y"}).assign(m=m_v2)
    j = pb.merge(mine, left_on=["iso3", "month"], right_on=["iso3", "month_s"], how="outer",
                 suffixes=("_pub", ""), indicator=True)
    gc = {"published_rows": len(pb), "rebuilt_rows": len(V), "p_comparisons": 4 * len(pb),
          "missing_in_rebuild": int((j["_merge"] == "left_only").sum()),
          "extra_in_rebuild": int((j["_merge"] == "right_only").sum())}
    jb = j[j["_merge"] == "both"]
    gc["test_year_mismatch"] = int((jb["test_year_pub"] != jb["test_year"]).sum())
    # columns ending "_pub" are the published file; unsuffixed ones are the model.validate rebuild
    gc["outcome_mismatch"] = int((jb["outcome"] != jb["y"]).sum())
    onset = jb["onset_subset_pub"].astype(str).str.lower().eq("true")
    gc["onset_subset_mismatch"] = int((onset != jb["onset_subset"].astype(bool)).sum())
    gc["sb_events_last_12m_maxdiff"] = float((jb["sb_events_last_12m_pub"].astype(float)
                                              - jb["sb_events_last_12m"].astype(float)).abs().max())
    gc["m_consistency_mismatch"] = int(((jb["m"] >= 12) != onset).sum())   # internal check: m >= 12 <=> onset
    for mname in ("climatology", "history", "logit", "xgb"):
        diff = (jb[f"p_{mname}"] - jb[f"p_{mname}_pub"]).abs()
        gc[f"p_{mname}"] = {"max_abs_diff": float(diff.max()), "mean_abs_diff": float(diff.mean()),
                            "outside_tol": int((diff > TOL).sum())}
    ok = (gc["missing_in_rebuild"] == 0 and gc["extra_in_rebuild"] == 0 and gc["test_year_mismatch"] == 0
          and gc["outcome_mismatch"] == 0 and gc["onset_subset_mismatch"] == 0
          and gc["sb_events_last_12m_maxdiff"] <= 1e-9 and gc["m_consistency_mismatch"] == 0
          and all(gc[f"p_{m}"]["outside_tol"] == 0 for m in ("climatology", "history", "logit", "xgb")))
    gc["result"] = "PASS" if ok else "FAIL"
    R["gate_C"] = gc
    save()
    if not ok:
        j.to_csv(OUTDIR / "gate_C_comparison.csv", index=False)
        stop("Gate C (90-day backtest reproduction) failed")
    print("Gates A, B and C passed", flush=True)

    # 7. baselines: only now, after all three gates, re-run the same Version 2 folds with the protocol
    #    baselines (P2.1) fitted on each fold's training rows
    print("Re-running the same folds with the protocol baselines attached", flush=True)
    D, fb = backtest(P, 90, with_all=True)
    R["b1_fallback_rows_90d"] = fb
    # the analysis forecasts must be the Gate C forecasts: same rows, same order, identical to 5 dp
    link = {"rows_equal": len(V) == len(D),
            "keys_equal": bool(len(V) == len(D) and (V["iso3"].values == D["iso3"].values).all()
                               and (V["month"].values == D["month"].astype(str).values).all())}
    if link["keys_equal"]:
        for mname in ("climatology", "history", "logit", "xgb"):
            link[f"p_{mname}_rows_differing_at_5dp"] = int((np.round(D[f"p_{mname}"].values, 5)
                                                           != V[f"p_{mname}"].values).sum())
    R["analysis_forecasts_equal_gate_C"] = link
    if not link["keys_equal"] or any(v for k, v in link.items() if k.endswith("_5dp")):
        save()
        stop("analysis forecasts differ from the model.validate rebuild used for Gate C")

    # B1-audit (comparison only)
    D["r_b1_audit"] = add_b1_audit(D)
    # 8. bands, episodes, samples; validate counts
    D = prepare(D)
    month = D["month"].values
    primary = (month != JUL26)
    S1 = np.ones(len(D), dtype=bool)
    S2 = (month < CAND_FROM)
    S3 = (month != JUL26) & (month < CAND_FROM)   # two separate filters (P4.1)
    R["S3_equals_S2"] = bool(np.array_equal(S2, S3))
    if not R["S3_equals_S2"]:
        stop("S3 differs from S2, contradicting protocol 4.1")
    check_counts(D, primary)
    ann = D[["iso3"]].join(P[ANNUAL])
    pre = D["month"].values <= pd.Period("2026-06", "M")
    complete = ann[pre].groupby("iso3")[ANNUAL].apply(lambda x: bool(x.notna().all().all()))
    X1 = primary & D["iso3"].isin(complete[complete].index).values
    R["X1_countries"] = int(complete.sum())
    save()
    # 9. descriptive tables
    R["descriptive_primary"] = descriptive(D, primary)
    # 10-11. E1 (primary, confirmatory) and E2-E4 (secondary)
    print("Primary analysis", flush=True)
    R["primary"] = analyse("Primary", D, primary)
    save()
    # 12. sensitivity (P4.1)
    print("Sensitivity analyses", flush=True)
    R["S1_incl_2026_07"] = analyse("S1", D, S1)
    R["S1_incl_2026_07"]["descriptive"] = descriptive(D, S1)
    R["S2_excl_candidate"] = analyse("S2", D, S2)
    R["S2_excl_candidate"]["descriptive"] = descriptive(D, S2)
    R["S3_both"] = {"identical_to": "S2", "rows": int(S3.sum()), "note": "J is a subset of C (protocol 4.1)"}
    save()
    # 13. robustness (P4.2)
    print("Robustness R1 and R2", flush=True)
    tr1 = P["y_90"].notna() & (P["month"] <= pd.Period("2019-09", "M"))
    train = P[tr1].copy()
    train["y"] = train["y_90"].astype(int)
    train["m"] = train["sb_months_since"].values
    train["band6"] = band_of(train["m"].values, BANDS6)
    r1mask = primary & (D["month"].values >= pd.Period("2020-01", "M"))
    test = P.loc[D.index]
    D["p_xgb_r1"] = model.fit_predict("xgb", train, test, "y_90", seed=XGB_SEED)  # Version 2's XGB, fitted once
    rates, overall = b1_rates(train)
    D["r_b1_r1"] = clip([rates.get(b, overall) for b in D["band6"].values])
    D["r_b2_r1"] = clip(fit_b2(train).predict_proba(b2_design(D["m"].values))[:, 1])
    D["r_b3_r1"] = clip(fit_b3(train).predict_proba(test[ANNUAL])[:, 1])               # P4.2: B1-B4 once
    D["r_b4_r1"] = model.fit_predict("history", train, test, "y_90")
    R["R1_single_split"] = analyse("R1", D, r1mask, pcol="p_xgb_r1", b1col="r_b1_r1", b2col="r_b2_r1",
                                   extra_refs=("r_b3_r1", "r_b4_r1"))
    r2mask = primary & ((D["y"].values == 0) | D["first_of_ep"].values)
    R["R2_episode_level"] = analyse("R2", D, r2mask)
    for k in ("R1_single_split", "R2_episode_level"):
        e1 = R[k]["E1"]
        R[k]["E5_E1_holds"] = bool(e1["theta"] < 0 and e1["ci95"][1] < 0)
        R[k]["E5_E3_same_as_primary"] = {g: R[k]["bands"][g].get("E3") == R["primary"]["bands"][g].get("E3")
                                         for g in ("24-239", "240")}
    save()
    # 14. exploratory (P4.3) - labelled exploratory; no verdicts are drawn from these
    print("Exploratory analyses", flush=True)
    ex = {"label": "EXPLORATORY - no verdicts"}
    ex["X1_complete_structural_data"] = analyse("X1", D, X1, e1=True)
    ex["logit_instead_of_xgb"] = descriptive(D.assign(p_xgb=D["p_logit"]), primary)
    q = primary & D["r_b1_audit"].notna().values
    yq, pq = D["y"].values[q], D["p_xgb"].values[q]
    ex["B1_audit_vs_B1_quiet_rows"] = {"rows": int(q.sum()), "bss_vs_b1": bss(yq, pq, D["r_b1"].values[q]),
                                       "bss_vs_b1_audit": bss(yq, pq, clip(D["r_b1_audit"].values[q]))}
    curve = []
    for m0 in range(6, 121, 6):
        w = primary & (D["m"].values <= 239) & (np.abs(np.log1p(D["m"].values) - math.log1p(m0)) <= 0.25)
        y = D["y"].values[w]
        if y.sum() >= 10:
            curve.append({"m0": m0, "rows": int(w.sum()), "positives": int(y.sum()),
                          "ap_lift": ap(y, D["p_xgb"].values[w]) / y.mean()})
    ex["rolling_ap_lift_curve"] = {"window": "|ln(1+m) - ln(1+m0)| <= 0.25, >= 10 positives", "points": curve}
    for days in (30, 180):
        H, _ = backtest(P, days, with_all=False)
        H = H[H["month"].values < JUL26]  # no test month with all-missing infant mortality (cf. D2)
        H["band6"] = band_of(H["m"].values, BANDS6)
        H["band_inf"] = band_of(H["m"].values, BANDS_INF)
        ex[f"horizon_{days}d"] = {g: {"rows": int((H["band_inf"] == g).sum()),
                                      "ap_lift": (ap(H.loc[H["band_inf"] == g, "y"].values, H.loc[H["band_inf"] == g, "p_xgb"].values)
                                                  / H.loc[H["band_inf"] == g, "y"].mean()) if H.loc[H["band_inf"] == g, "y"].sum() else None,
                                      "bss_vs_b2": bss(H.loc[H["band_inf"] == g, "y"].values, H.loc[H["band_inf"] == g, "p_xgb"].values,
                                                       H.loc[H["band_inf"] == g, "r_b2"].values)}
                                  for _, _, g in BANDS_INF}
    R["exploratory"] = ex
    # 15. outputs
    keep = ["iso3", "month", "test_year", "y", "m", "band6", "band_inf", "ep_inf", "first_of_ep",
            "p_climatology", "p_history", "p_logit", "p_xgb", "r_b1", "r_b1_audit", "r_b2", "r_b3", "r_b4",
            "p_xgb_r1", "r_b1_r1", "r_b2_r1", "r_b3_r1", "r_b4_r1"]
    out = D[keep].copy()
    out["month"] = out["month"].astype(str)
    out.to_csv(OUTDIR / "exp006_rows_90d.csv", index=False)
    R["unpenalised_logit_fits"] = dict(LOGIT_FITS)   # any non-converged fit is reported, not hidden
    R["runtime_s"] = round(time.time() - t0)
    R["status"] = "COMPLETED"
    save()
    pr = R["primary"]
    lines = ["## EXP006 (lab-only) - protocol v1.1",
             f"* Gates: A {R['gate_A']['result']}, B {R['gate_B']['result']}, C {R['gate_C']['result']}",
             f"* E1 (primary): theta {pr['E1']['theta']:.6f}, 95% CI {pr['E1']['ci95']}, verdict **{pr['E1']['verdict']}**",
             *[f"* E3 {g}: {pr['bands'][g]['E3']} (BSS vs B2 {pr['bands'][g]['bss_vs_b2']:.4f}, "
               f"L5 {pr['bands'][g]['bss_vs_b2_L5']:.4f}, U95 {pr['bands'][g]['bss_vs_b2_U95']:.4f})" for g in ("24-239", "240")],
             f"* E2 consistent: {pr['E2_consistent']}",
             f"* E5: R1 E1 holds {R['R1_single_split']['E5_E1_holds']}, R2 E1 holds {R['R2_episode_level']['E5_E1_holds']}"]
    (OUTDIR / "summary.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
