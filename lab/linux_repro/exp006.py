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
import traceback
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


# Decision rules exactly as in P3.2, P3.4, P3.5. If no replicate gives a finite value the bounds are NaN;
# the verdict then says so instead of defaulting to "INCONCLUSIVE" (no rule is changed where it is defined).
NO_FINITE = "NOT ESTIMABLE (no finite bootstrap replicate)"


def verdict_e1(lo, hi):
    if not (np.isfinite(lo) and np.isfinite(hi)):
        return NO_FINITE
    return "SUPPORTED" if hi < 0 else ("CONTRADICTED" if lo > 0 else "INCONCLUSIVE")


def verdict_e3(L5, U95):
    if not (np.isfinite(L5) and np.isfinite(U95)):
        return NO_FINITE
    return "SUPPORT" if U95 < 0.05 else ("EVIDENCE AGAINST" if L5 > 0.05 else "INCONCLUSIVE")


def verdict_e4(lo, hi):
    if not (np.isfinite(lo) and np.isfinite(hi)):
        return NO_FINITE
    return "SUPPORTED" if hi < 1 else ("CONTRADICTED" if lo > 1 else "INCONCLUSIVE")


def sufficient(y: np.ndarray, iso: np.ndarray, ep: np.ndarray) -> tuple[bool, int, int]:
    """P1.4 / D4 sufficiency rule on one group's rows: >= 20 episodes and >= 15 countries with a positive.
    `ep` holds the episode ids of the SAME sample's rows (see sample_episodes)."""
    eps = int(pd.Series(ep).dropna().nunique())
    ctry = int(pd.Series(iso[y == 1]).nunique())
    return (eps >= 20 and ctry >= 15), eps, ctry


def sample_episodes(D: pd.DataFrame, mask: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """P1.3 applied to ONE sample's own rows: episodes (and their first months) are formed only from
    the rows inside `mask`. For Primary, S1, S2 and X1 this gives the same episodes as the full backtest
    (they drop only trailing months or whole countries); for R1, which starts in 2020-01, an episode
    already running in December 2019 starts, within R1, at its first R1 month. Returns
    (episode id per row of D, NaN outside the sample or for y = 0; first-month flag per row of D)."""
    pos = np.flatnonzero(mask)
    sub = D.iloc[pos][["iso3", "month", "y", "band_inf"]].reset_index(drop=True)
    ep = episode_ids(sub, "band_inf").values.astype(float)
    srt = sub.assign(ep=ep).sort_values(["iso3", "month"])
    first_sub = np.zeros(len(sub), dtype=bool)
    first_sub[srt.dropna(subset=["ep"]).groupby("ep").head(1).index.values] = True
    ep_full = np.full(len(D), np.nan)
    ep_full[pos] = ep
    first = np.zeros(len(D), dtype=bool)
    first[pos] = first_sub
    return ep_full, first


# Statistics reported per band, by analysis scope.
#  "full": every P2.2 / P2.3 metric and paired difference (Primary, S1, S2, X1).
#  "R1": P4.2 asks for E1 theta and E3 BSS (24-239, 240) only.
#  "R2": P4.2 asks for E1 theta, E3 and AP lift only.
# Episode recall, alert share/burden, calibration, CITL and DM are deliberately NOT computed for R1/R2,
# so that no full-sample episode metric can be read as an R1/R2 robustness result.
SCOPES = {"full": None, "R1": ("bss_vs_b2",), "R2": ("prevalence", "ap_xgb", "ap_lift", "bss_vs_b2")}
REFS_90 = {"b1": "r_b1", "b2": "r_b2", "b3": "r_b3", "b4": "r_b4", "climatology": "p_climatology"}


def band_stats(y, p, refs: dict, mcode, first, scope: str = "full") -> dict:
    """Every statistic of one group (P2.2, P2.3). The SAME function produces the point estimate (the
    group's rows) and every bootstrap replicate (the resampled rows), so P3.6 item 4 ('recomputed in
    every replicate: every metric, every paired difference ... and the episode lists') holds by
    construction and the definitions cannot drift apart. A statistic that is undefined on the given rows
    is NaN (never dropped silently); the caller counts NaNs per statistic.

    Definitions (unchanged from the protocol):
      AP = sklearn average_precision_score; undefined (NaN) without a positive and a negative row (P3.6.5).
      AP lift = AP / prevalence.  Paired AP difference = AP(XGB) - AP(reference), same rows.
      BSS(ref) = 1 - sum (p-y)^2 / sum (r-y)^2 on pooled rows; NaN if the denominator is 0.
      Calibration slope b / intercept a: unpenalised logit of y on logit(p); CITL intercept: a with b = 1
      (offset); CITL ratio = mean(p) / mean(y). Undefined if the rows are all 0 or all 1.
      Episode recall (top 10%) = caught first months / episodes; alert share = flagged rows / rows;
      alert burden = flagged rows / caught episodes. Thresholds per calendar month, within these rows."""
    keep = SCOPES[scope]
    want = (lambda k: True) if keep is None else (lambda k: k in keep)
    n = len(y)
    pos = float(y.sum()) if n else 0.0
    pi = float(y.mean()) if n else np.nan
    s = {}
    if want("prevalence"):
        s["prevalence"] = pi
    a_x = ap(y, p) if (want("ap_xgb") or want("ap_lift") or keep is None) else np.nan
    if want("ap_xgb"):
        s["ap_xgb"] = a_x
    if want("ap_lift"):
        s["ap_lift"] = a_x / pi if pos > 0 else np.nan
    for k, r in refs.items():
        if want(f"ap_diff_vs_{k}"):               # P2.2: paired AP difference against EVERY baseline
            a_r = ap(y, r)
            s[f"ap_{k}"] = a_r
            s[f"ap_diff_vs_{k}"] = a_x - a_r
        if want(f"bss_vs_{k}"):                   # P2.2: BSS against EVERY reference
            s[f"bss_vs_{k}"] = bss(y, p, r)
    if keep is None:
        s.update(calib(y, p))                     # P2.3: slope, intercept, CITL intercept
        s["citl_ratio"] = float(p.mean() / pi) if pos > 0 else np.nan
        if n:
            fl, _ = top10_flags(mcode, p)         # thresholds recalculated on THESE rows (P2.3, P3.6.4)
            s["alert_share"] = float(fl.mean())
            s["episode_recall_top10"], s["alert_burden"] = recall_burden(fl, first)
        else:
            s["alert_share"] = s["episode_recall_top10"] = s["alert_burden"] = np.nan
    return {k: float(v) for k, v in s.items()}


AP_KEYS = ("ap_xgb", "ap_lift", "ap_b1", "ap_b2", "ap_b3", "ap_b4", "ap_climatology",
           "ap_diff_vs_b1", "ap_diff_vs_b2", "ap_diff_vs_b3", "ap_diff_vs_b4", "ap_diff_vs_climatology")


def analyse(name: str, D: pd.DataFrame, mask: np.ndarray, pcol="p_xgb", refs: dict = REFS_90,
            e1=True, scope: str = "full") -> dict:
    """Analysis of one sample (P3.2-P3.5) with country-cluster bootstrap intervals (P3.6) for every
    statistic band_stats returns in this scope. The bootstrap is specific to the sample: its own
    countries, its own rows and its own episodes."""
    boot = Boot(D, mask)
    y_all, p_all = D["y"].values.astype(float), D[pcol].values.astype(float)
    ref_all = {k: D[c].values.astype(float) for k, c in refs.items()}
    b2_all = ref_all["b2"]
    m_all, inf_all, iso_all = D["m"].values, D["band_inf"].values, D["iso3"].values
    mcode = D["mcode"].values
    ep_s, first_s = sample_episodes(D, mask)      # episodes formed within THIS sample's rows
    out = {"sample": name, "scope": scope, "rows": int(mask.sum()), "countries": int(pd.Series(iso_all[mask]).nunique()),
           "positives": int(y_all[mask].sum()), "episodes_formed_within_sample": True}
    if scope != "full":
        out["scope_note"] = (f"{name}: only the statistics protocol 4.2 specifies are computed "
                             f"({', '.join(SCOPES[scope])} per band, plus E1 theta). Episode recall, alert "
                             "share/burden, calibration and CITL are not computed for this design.")
    groups = {g: mask & (inf_all == g) for _, _, g in BANDS_INF}

    def stats_on(ix):
        return band_stats(y_all[ix], p_all[ix], {k: v[ix] for k, v in ref_all.items()}, mcode[ix], first_s[ix], scope)

    # Point estimates (P2.2, P2.3)
    pts, keys = {}, {}
    for g, gm in groups.items():
        gi0 = np.flatnonzero(gm)
        suff, eps, ctry = sufficient(y_all[gi0], iso_all[gi0], ep_s[gi0])
        st0 = stats_on(gi0)
        keys[g] = list(st0)                       # the statistics that get a bootstrap interval
        e = {"rows": int(len(gi0)), "positives": int(y_all[gi0].sum()), "episodes": eps,
             "countries_with_positive": ctry, "sufficient": suff, **st0}
        if scope == "full":
            e["dm_vs_b2"] = dm_test(y_all[gi0], p_all[gi0], b2_all[gi0], iso_all[gi0]) if len(gi0) else None
            fl, ties = top10_flags(mcode[gi0], p_all[gi0]) if len(gi0) else (np.zeros(0, bool), 0)
            e["alerts"] = {"rows_flagged": int(fl.sum()), "actual_alert_share": float(fl.mean()) if len(fl) else np.nan,
                           "rows_tied_at_threshold": ties, "band_months": int(len(np.unique(mcode[gi0]))),
                           "nominal_share": 0.10}
        if "climatology" in refs and scope == "full":
            e["climatology_note"] = "reported for continuity only; misspecified reference (protocol 2.1)"
        pts[g] = e
    out["bands"] = pts
    if scope == "full":
        out["dm_vs_b2_overall"] = dm_test(y_all[mask], p_all[mask], b2_all[mask], iso_all[mask])  # P2.4
    # E1 (P3.2): rows with 0 <= m <= 239
    curve = mask & (m_all <= 239)
    d_all = (b2_all - y_all) ** 2 - (p_all - y_all) ** 2
    X_all = rcs_basis(np.log1p(np.minimum(m_all, 239).astype(float)))
    if e1:
        th = theta(X_all[curve], d_all[curve])
        out["E1"] = {"theta": th, "rows": int(curve.sum()),
                     # P3.2: Delta = f(ln 121) - f(ln 7) = ln(121/7) x theta. Reported as the protocol
                     # specifies: a point estimate only, with no interval, test or verdict of its own.
                     "delta_6_to_120": th * (X_HI - X_LO), "delta_multiplier_ln_121_over_7": X_HI - X_LO,
                     "delta_note": "point estimate only (protocol 3.2); the E1 decision rule uses theta's interval"}
    # Bootstrap (P3.6): the same replicates for every statistic of this sample
    bs = {g: {k: [] for k in keys[g]} for g in groups}
    th_bs, rank_def = [], []
    degenerate = {g: 0 for g in groups}       # P3.6.5: no positive (or no row) in the group
    all_positive = {g: 0 for g in groups}     # recorded for transparency: AP is also undefined then
    for b in range(B):
        idx = boot.replicate(b)
        if e1:
            ci = idx[curve[idx]]
            if np.linalg.matrix_rank(X_all[ci]) < X_all.shape[1]:
                rank_def.append(b)          # recorded only; theta is computed exactly as specified
            th_bs.append(theta(X_all[ci], d_all[ci]))
        for g, gm in groups.items():
            gi = idx[gm[idx]]
            if len(gi) == 0 or y_all[gi].sum() == 0:
                degenerate[g] += 1
            elif y_all[gi].sum() == len(gi):
                all_positive[g] += 1
            st = stats_on(gi) if len(gi) else {}
            for k in keys[g]:
                bs[g][k].append(st.get(k, np.nan))   # NaN kept, so every replicate is accounted for
    if e1:
        th_arr = np.asarray(th_bs, dtype=float)
        fin = np.isfinite(th_arr)
        lo, hi = pct(th_arr, 2.5), pct(th_arr, 97.5)
        out["E1"].update({
            "ci95": [lo, hi], "verdict": verdict_e1(lo, hi), "replicates": B,
            "replicates_used_in_interval": int(fin.sum()),
            "replicates_non_finite": int((~fin).sum()),
            "non_finite_replicate_indices": np.flatnonzero(~fin).tolist(),
            "replicates_rank_deficient_design": len(rank_def),
            "rank_deficient_replicate_indices": rank_def,
            "rank_deficient_replicates_with_finite_theta": int(fin[rank_def].sum()) if rank_def else 0,
            "handling": ("percentiles use every replicate with a finite theta (non-finite ones are excluded "
                         "and counted above). Rank-deficient replicates are not excluded, because the protocol "
                         "specifies no exclusion; numpy lstsq returns its minimum-norm solution for them. "
                         "They are listed so that their influence can be judged.")})
    for g in groups:
        e = pts[g]
        e["bootstrap_replicates"] = B
        e["degenerate_replicates"] = degenerate[g]
        e["all_positive_replicates"] = all_positive[g]
        e["ap_interval_unreliable"] = degenerate[g] > 0.05 * B          # P3.6.5 threshold, unchanged
        e["ap_interval_unreliable_applies_to"] = [k for k in AP_KEYS if k in bs[g]]
        for k, v in bs[g].items():
            v = np.asarray(v, dtype=float)
            e[f"{k}_ci95"] = [pct(v, 2.5), pct(v, 97.5)]
            # every replicate is accounted for: B = used + invalid (statistic undefined: NaN)
            e[f"{k}_replicates_used"] = int(np.isfinite(v).sum())
            e[f"{k}_replicates_invalid_nan"] = int((~np.isfinite(v)).sum())
        if "bss_vs_b2" in bs[g]:
            v = np.asarray(bs[g]["bss_vs_b2"], dtype=float)
            e["bss_vs_b2_L5"], e["bss_vs_b2_U95"] = pct(v, 5), pct(v, 95)
            e["bss_vs_b2_replicates_dropped_den0"] = int((~np.isfinite(v)).sum())   # P3.4
            if g in ("24-239", "240"):   # E3 (P3.4)
                e["E3"] = verdict_e3(e["bss_vs_b2_L5"], e["bss_vs_b2_U95"]) if e["sufficient"] else "INSUFFICIENT FOR INFERENCE"
        if scope == "full" and g in ("12-23", "24-239", "240"):  # E4 (P3.5)
            lo, hi = e["citl_ratio_ci95"]
            e["E4"] = verdict_e4(lo, hi) if e["sufficient"] else "INSUFFICIENT FOR INFERENCE"
    if scope == "full":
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
    ep_s, _ = sample_episodes(D, mask)            # the episodes analyse() uses for this sample
    for _, _, g in BANDS_INF:
        gm = mask & (D["band_inf"].values == g)
        got["bands"][g] = (int(gm.sum()), int(D.loc[gm, "y"].sum()), int(pd.Series(ep_s[gm]).dropna().nunique()),
                           int(D.loc[gm & (D["y"].values == 1), "iso3"].nunique()))
    R["primary_counts"] = got
    if got != EXPECTED_PRIMARY:
        stop(f"primary-sample counts differ from protocol 1.4: {got}")


# ---------------------------------------------------------------- Gate B key checks (P5.2)
GATE_B_COUNTRIES, GATE_B_HORIZONS = 217, ("30", "90", "180")   # P5.2: 217 countries x 3 horizons = 651
GATE_C_ROWS = 37975                                             # P5.3: published backtest-90d.csv rows


def gate_b_inputs(P: pd.DataFrame, pubj: dict) -> dict:
    """Before Gate B compares anything: the panel's (iso3, month) keys are unique, and the published
    forecasts.json lists each country exactly once, with a finite p for every horizon."""
    iso = [c.get("iso3") for c in pubj["countries"]]
    dup = sorted({c for c in iso if iso.count(c) > 1})
    bad = [(c.get("iso3"), h) for c in pubj["countries"] for h in GATE_B_HORIZONS
           if not (isinstance(c.get("forecasts", {}).get(h, {}).get("p"), (int, float))
                   and math.isfinite(c["forecasts"][h]["p"]))]
    chk = {"panel_duplicate_country_month_keys": int(P.duplicated(["iso3", "month"]).sum()),
           "published_country_entries": len(iso), "published_unique_countries": len(set(iso)),
           "published_duplicate_countries": dup, "published_missing_or_non_finite": bad,
           "expected_countries": GATE_B_COUNTRIES}
    chk["ok"] = (chk["panel_duplicate_country_month_keys"] == 0 and not dup and not bad
                 and len(iso) == GATE_B_COUNTRIES and len(set(iso)) == GATE_B_COUNTRIES)
    return chk


def gate_b_match(lab: pd.DataFrame, pub: pd.DataFrame) -> dict:
    """P5.2 exact country matching: the rebuilt forecasts cover exactly the published countries (none
    missing, none extra, each once), so that all 651 values are compared and none can pass unseen."""
    miss = sorted(set(pub.index) - set(lab.index))
    extra = sorted(set(lab.index) - set(pub.index))
    chk = {"rebuilt_countries": len(lab), "rebuilt_duplicate_countries": sorted(lab.index[lab.index.duplicated()].unique()),
           "published_index_unique": bool(pub.index.is_unique), "missing_in_rebuild": miss, "extra_in_rebuild": extra,
           "rebuilt_non_finite": int((~np.isfinite(lab[[30, 90, 180]].to_numpy(dtype=float))).sum()),
           "published_non_finite": int((~np.isfinite(pub[[30, 90, 180]].to_numpy(dtype=float))).sum()),
           "values_expected": GATE_B_COUNTRIES * len(GATE_B_HORIZONS)}
    chk["ok"] = (not miss and not extra and not chk["rebuilt_duplicate_countries"] and chk["published_index_unique"]
                 and chk["rebuilt_non_finite"] == 0 and chk["published_non_finite"] == 0
                 and len(lab) == len(pub) == GATE_B_COUNTRIES)
    return chk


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
    if (B, SEED) != (2000, 20261216):              # P5.4 validation: seed and B as in P3.6
        stop(f"bootstrap settings B={B}, seed={SEED} differ from protocol 3.6")
    # 2. Gate A (P5.1): UCDP, auxiliary inputs, forecasts.json/meta.json (run_repro), plus backtest-90d.csv
    # run_repro keeps its own detailed diagnostic report (unchanged); the main report records the outcome
    detail = str(rr.OUT / "report.json")
    bt_path = rr.REPO / "data/early-warning/backtest-90d.csv"
    stage = "run_repro.verify_inputs"
    try:
        rr.verify_inputs()          # on a checksum/download failure run_repro writes its report, then sys.exit(1)
        stage = "exp006 backtest-90d.csv checksum"
        got = hashlib.sha256(bt_path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
    except SystemExit as ex:        # an anticipated failure reported by run_repro.stop()
        reason = rr.report.get("stop_reason", "unknown")
        R["gate_A"] = {"result": "FAIL", "failure_reason": reason, "failed_in": stage, "exit_code": ex.code,
                       "diagnostic_report": detail, "diagnostic_report_exists": Path(detail).exists(),
                       "inputs": rr.report.get("input_checks")}
        stop(f"Gate A failed: {reason} (details: {detail})")
    except Exception as ex:         # anything unexpected: record the ORIGINAL error in full, then stop
        tb = traceback.format_exc()
        print(tb, file=sys.stderr, flush=True)
        R["gate_A"] = {"result": "FAIL", "failure_reason": f"unexpected exception: {type(ex).__name__}: {ex}",
                       "failed_in": stage, "exception_type": f"{type(ex).__module__}.{type(ex).__qualname__}",
                       "exception_message": str(ex), "traceback": tb.splitlines(),
                       "diagnostic_report": detail, "diagnostic_report_exists": Path(detail).exists(),
                       "inputs": rr.report.get("input_checks")}
        stop(f"Gate A failed with an unexpected {type(ex).__name__} in {stage}: {ex}")
    R["gate_A"] = {"result": "PASS", "failure_reason": None, "diagnostic_report": detail,
                   "inputs": rr.report.get("input_checks"),
                   "backtest_90d_sha256": {"expected": BACKTEST_SHA, "got": got, "ok": got == BACKTEST_SHA}}
    if got != BACKTEST_SHA:
        R["gate_A"].update({"result": "FAIL", "failure_reason": "backtest-90d.csv checksum mismatch",
                            "failed_in": "exp006 backtest-90d.csv checksum"})
        stop("Gate A failed: backtest-90d.csv checksum mismatch")
    save()
    # 3. panel, 4. Gate B (P5.2): the original comparison (run_repro.gate, tolerance 0.01, inversion
    #    set; unchanged) plus explicit key checks, all of which must pass
    P = rr.build_panel()
    pubj = json.loads((rr.REPO / "data/early-warning/forecasts.json").read_text(encoding="utf-8"))
    keys_in = gate_b_inputs(P, pubj)
    R["gate_B_key_checks"] = {"inputs": keys_in}
    if not keys_in["ok"]:
        R["gate_B"] = {"result": "FAIL", "failure_reason": "duplicate or incomplete keys before comparison"}
        save()
        stop("Gate B failed: duplicate or incomplete country keys (see gate_B_key_checks)")
    pub = pd.DataFrame({int(h): {c["iso3"]: c["forecasts"][h]["p"] for c in pubj["countries"]} for h in GATE_B_HORIZONS})
    lab = rr.forecasts(P, XGB_THREADS)
    match = gate_b_match(lab, pub)
    R["gate_B_key_checks"]["country_match"] = match
    R["gate_B"] = rr.gate(lab, pub)
    R["gate_B"]["original_gate_result"] = R["gate_B"]["result"]
    if R["gate_B"]["values"] != match["values_expected"]:
        match["ok"] = False
    match["values_compared"] = R["gate_B"]["values"]
    R["gate_B"]["result"] = "PASS" if (R["gate_B"]["original_gate_result"] == "PASS" and match["ok"]) else "FAIL"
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
    # Key checks BEFORE merging: each (country, month) must occur once on each side
    gc = {"published_rows": len(pb), "published_rows_expected": GATE_C_ROWS, "rebuilt_rows": len(V),
          "published_duplicate_keys": int(pb.duplicated(["iso3", "month"]).sum()),
          "rebuilt_duplicate_keys": int(V.duplicated(["iso3", "month"]).sum())}
    if gc["published_duplicate_keys"] or gc["rebuilt_duplicate_keys"]:
        gc["result"] = "FAIL"
        R["gate_C"] = gc
        save()
        pd.concat([pb[pb.duplicated(["iso3", "month"], keep=False)].assign(side="published"),
                   V[V.duplicated(["iso3", "month"], keep=False)].assign(side="rebuilt")]
                  ).to_csv(OUTDIR / "gate_C_duplicate_keys.csv", index=False)
        stop("Gate C failed: duplicate (country, month) keys before merging")
    j = pb.merge(mine, left_on=["iso3", "month"], right_on=["iso3", "month_s"], how="outer",
                 suffixes=("_pub", ""), indicator=True, validate="one_to_one")   # cardinality enforced
    gc.update({"missing_in_rebuild": int((j["_merge"] == "left_only").sum()),
               "extra_in_rebuild": int((j["_merge"] == "right_only").sum())})
    jb = j[j["_merge"] == "both"]
    gc["merge_cardinality"] = {"validate": "one_to_one", "rows_after_merge": len(j), "rows_matched": len(jb),
                               "ok": bool(len(jb) == len(pb) == len(V) == len(j))}
    gc["test_year_mismatch"] = int((jb["test_year_pub"] != jb["test_year"]).sum())
    # columns ending "_pub" are the published file; unsuffixed ones are the model.validate rebuild
    gc["outcome_mismatch"] = int((jb["outcome"] != jb["y"]).sum())
    onset = jb["onset_subset_pub"].astype(str).str.lower().eq("true")
    gc["onset_subset_mismatch"] = int((onset != jb["onset_subset"].astype(bool)).sum())
    gc["sb_events_last_12m_maxdiff"] = float((jb["sb_events_last_12m_pub"].astype(float)
                                              - jb["sb_events_last_12m"].astype(float)).abs().max())
    gc["m_consistency_mismatch"] = int(((jb["m"] >= 12) != onset).sum())   # internal check: m >= 12 <=> onset
    n_cmp = 0
    for mname in ("climatology", "history", "logit", "xgb"):
        a = pd.to_numeric(jb[f"p_{mname}"], errors="coerce").to_numpy(dtype=float)
        b = pd.to_numeric(jb[f"p_{mname}_pub"], errors="coerce").to_numpy(dtype=float)
        fin = np.isfinite(a) & np.isfinite(b)          # a pair is "compared" only if both values exist
        diff = np.abs(a[fin] - b[fin])
        gc[f"p_{mname}"] = {"rows_compared": int(fin.sum()), "rows_not_comparable": int((~fin).sum()),
                            "max_abs_diff": float(diff.max()) if len(diff) else np.nan,
                            "mean_abs_diff": float(diff.mean()) if len(diff) else np.nan,
                            "outside_tol": int((diff > TOL).sum())}
        n_cmp += int(fin.sum())
    gc["p_comparisons"] = n_cmp                        # rows actually compared, summed over the 4 models
    gc["p_comparisons_expected"] = 4 * GATE_C_ROWS     # P5.3: 4 x 37,975 = 151,900
    ok = (gc["published_rows"] == GATE_C_ROWS and gc["merge_cardinality"]["ok"]
          and gc["missing_in_rebuild"] == 0 and gc["extra_in_rebuild"] == 0 and gc["test_year_mismatch"] == 0
          and gc["outcome_mismatch"] == 0 and gc["onset_subset_mismatch"] == 0
          and gc["sb_events_last_12m_maxdiff"] <= 1e-9 and gc["m_consistency_mismatch"] == 0
          and gc["p_comparisons"] == gc["p_comparisons_expected"]
          and all(gc[f"p_{m}"]["outside_tol"] == 0 and gc[f"p_{m}"]["rows_not_comparable"] == 0
                  for m in ("climatology", "history", "logit", "xgb")))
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
            "analysis_duplicate_keys": int(D.duplicated(["iso3", "month"]).sum()),
            "analysis_index_unique": bool(D.index.is_unique),     # sample masks and episodes rely on it
            "keys_equal": bool(len(V) == len(D) and (V["iso3"].values == D["iso3"].values).all()
                               and (V["month"].values == D["month"].astype(str).values).all())}
    link["keys_equal"] = bool(link["keys_equal"] and link["analysis_duplicate_keys"] == 0 and link["analysis_index_unique"])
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
    # R1 reports only E1 theta and E3 BSS (P4.2); its episodes are formed within its own 2020-01..2026-06 rows
    R["R1_single_split"] = analyse("R1", D, r1mask, pcol="p_xgb_r1", scope="R1",
                                   refs={"b1": "r_b1_r1", "b2": "r_b2_r1", "b3": "r_b3_r1", "b4": "r_b4_r1"})
    # R2: first month of every PRIMARY-sample episode plus every y = 0 row (P4.2); reports E1, E3, AP lift only
    _, first_primary = sample_episodes(D, primary)
    D["first_of_ep_primary"] = first_primary
    r2mask = primary & ((D["y"].values == 0) | first_primary)
    R["R2_episode_level"] = analyse("R2", D, r2mask, scope="R2")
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
    keep = ["iso3", "month", "test_year", "y", "m", "band6", "band_inf", "ep_inf", "first_of_ep", "first_of_ep_primary",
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
             f"* E1 bootstrap: {pr['E1']['replicates_used_in_interval']} of {B} replicates finite; "
             f"{pr['E1']['replicates_rank_deficient_design']} rank-deficient (listed in the JSON report)",
             f"* E1 Delta (6 to 120 months, point estimate only): {pr['E1']['delta_6_to_120']:.6f}",
             f"* E2 consistent: {pr['E2_consistent']}",
             "* E5 robustness (R1: single split; R2: episode first months + non-event rows; each reports only "
             "E1, E3 and, for R2, AP lift):",
             f"  * R1: E1 holds {R['R1_single_split']['E5_E1_holds']}; E3 same as Primary {R['R1_single_split']['E5_E3_same_as_primary']}",
             f"  * R2: E1 holds {R['R2_episode_level']['E5_E1_holds']}; E3 same as Primary {R['R2_episode_level']['E5_E3_same_as_primary']}"]
    (OUTDIR / "summary.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise                          # stop() has already recorded the reason
    except BaseException as exc:       # record any unexpected error, then re-raise it unchanged
        R["status"] = "ERROR"
        R["error"] = {"type": f"{type(exc).__module__}.{type(exc).__qualname__}", "message": str(exc),
                      "traceback": traceback.format_exc().splitlines()}
        save()
        raise
