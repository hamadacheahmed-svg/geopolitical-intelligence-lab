"""EXP007 (approved by Med, 2026-12-15 23:58 UTC): why do Version 2's cumulative 180-day
probabilities fall below its 90-day probabilities? Lab-only, Linux workflow.

Protocol pre-registered before this script ran:
https://claude.ai/artifact/DYMdcj74JKTWXJGh6KBA6T (section 1).

Safeguards: re-verifies every input checksum and re-runs the unchanged reproduction gate first
(stops unless it passes); imports Version 2 code read-only; never clamps or adjusts probabilities;
writes only to the output folder given as the first argument.
"""
from __future__ import annotations

import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

OUTDIR = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent / "exp007_results"
sys.argv = [sys.argv[0], str(OUTDIR / "gate")]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_repro as rr  # noqa: E402  (also puts Version 2's pipeline on the path)
from ewlab import model, panel  # noqa: E402
from ewlab.panel import FEATURES  # noqa: E402

OUTDIR.mkdir(parents=True, exist_ok=True)
CUT = pd.Timestamp(2026, 10, 31)
THREADS = 4
ANNUAL = ["wb_log_pop", "wb_log_gdppc", "wb_gdp_growth", "wb_infant_mort", "vdem_polyarchy", "vdem_libdem"]
LONG_MEMORY = ["sb_months_since", "sb_decay"]
NS_OS = ["ns_events_12", "os_events_12", "os_fat_12"]
R: dict = {"protocol": "https://claude.ai/artifact/DYMdcj74JKTWXJGh6KBA6T", "started_at": datetime.now(timezone.utc).isoformat(timespec="seconds")}


def fit(kind, train, ycol, feats, seed=0):
    m = model.make(kind, seed)
    if kind == "xgb":
        m.set_params(n_jobs=THREADS)
    return m.fit(train[feats], train[ycol].astype(int))


def proba(m, X):
    return np.clip(m.predict_proba(X)[:, 1], model.EPS, 1 - model.EPS)


def run(P, *, feats=FEATURES, same_rows=False, start=None, seed=0, cutoff=CUT, kind="xgb"):
    cm = pd.Period(cutoff, "M")
    Q = P[P["month"] >= start] if start is not None else P
    now = Q[Q["month"] == cm]
    out = {}
    for d in (90, 180):
        rows = Q["y_180"].notna() if (same_rows and d == 90) else Q[f"y_{d}"].notna()
        out[d] = proba(fit(kind, Q[rows], f"y_{d}", feats, seed), now[feats])
    return pd.DataFrame(out, index=now["iso3"].values)


def summ(w):
    g = w[90] - w[180]
    return {"inv": int((g > 0).sum()), "inv5": int((g > 0.05).sum()), "mean_gap": round(float(g.mean()), 5),
            "inv_rounded_4dp": int((w[180].round(4) < w[90].round(4)).sum()), "n": int(len(w))}


def hazard(P, feats=FEATURES, seed=0):
    """Comparison model (NOT a correction of Version 2): for k = 1..6 months ahead, fit
    P(event in month t+k | no event in t+1..t+k-1, X_t); cumulative = 1 - prod(1 - h_k)."""
    cm = pd.Period(CUT, "M")
    Q = P.sort_values(["iso3", "month"]).copy()
    g = Q.groupby("iso3")["sb_n"]
    for k in range(1, 7):
        Q[f"e{k}"] = g.shift(-k)
    now = Q[Q["month"] == cm]
    surv = np.ones(len(now)); out = {}
    none_before = pd.Series(True, index=Q.index)
    for k in range(1, 7):
        lab = Q[f"e{k}"].notna() & (Q["month"] <= cm - k) & none_before
        tr = Q[lab].assign(yk=lambda d: (d[f"e{k}"] > 0).astype(int))
        surv = surv * (1 - proba(fit("xgb", tr, "yk", feats, seed), now[feats]))
        if k in (3, 6):
            out[{3: 90, 6: 180}[k]] = 1 - surv
        none_before &= Q[f"e{k}"].fillna(0).eq(0)
    return pd.DataFrame(out, index=now["iso3"].values)


def masked_at(P, cutoff):
    """The panel as Version 2 would have built it at an earlier cut-off (current data vintage)."""
    cm = pd.Period(cutoff, "M")
    Q = P[P["month"] <= cm].copy()
    g = Q.groupby("iso3")["sb_n"]
    for d, h in {30: 1, 90: 3, 180: 6}.items():
        fwd = g.transform(lambda x: x[::-1].rolling(h, min_periods=h).sum()[::-1].shift(-1))
        y = (fwd > 0).astype(float); y[Q["month"] > cm - h] = np.nan
        Q[f"y_{d}"] = y
    return Q


def main():
    t0 = time.time()
    rr.report["environment"] = rr.environment()
    rr.verify_inputs()
    P = rr.build_panel()
    pubj = json.loads((rr.REPO / "data/early-warning/forecasts.json").read_text(encoding="utf-8"))
    pub = pd.DataFrame({int(h): {c["iso3"]: c["forecasts"][h]["p"] for c in pubj["countries"]} for h in ("30", "90", "180")})
    g = rr.gate(rr.forecasts(P, THREADS), pub)
    R["gate"] = g; R["environment"] = rr.report["environment"]
    if g["result"] != "PASS":
        R["result"] = "STOPPED: reproduction gate failed"
        (OUTDIR / "exp007_results.json").write_text(json.dumps(R, indent=1, default=str), encoding="utf-8")
        print(R["result"]); sys.exit(1)
    print("gate PASS; starting EXP007", flush=True)

    forecasts = {}
    def record(name, w):
        forecasts[name] = w
        R.setdefault("configs", {})[name] = summ(w)
        print(name, R["configs"][name], flush=True)

    A0 = run(P); record("A0 Version 2 as published", A0)
    # H5: each seed separately
    for s in range(10):
        record(f"H5 seed {s}", run(P, seed=s))
    inv5s = [R["configs"][f"H5 seed {s}"]["inv5"] for s in range(10)]
    noise = max(inv5s) - min(inv5s)
    R["noise_threshold_inv5"] = noise
    # Single-factor changes
    P_cf = P.copy(); P_cf[ANNUAL] = P_cf.groupby("iso3")[ANNUAL].ffill(limit=36)
    no = lambda drop: [f for f in FEATURES if f not in drop]
    single = {
        "H2a infant mortality carried forward": dict(P=P_cf),
        "H2b infant mortality dropped": dict(feats=no(["wb_infant_mort"])),
        "H3 90-day trained on 180-day rows": dict(same_rows=True),
        "H4a training from 2012-11 only": dict(start=pd.Period("2012-11", "M")),
        "H4b no long-memory features": dict(feats=no(LONG_MEMORY)),
        "H4c no non-state/one-sided features": dict(feats=no(NS_OS)),
        "H4d no structural features": dict(feats=no(ANNUAL)),
    }
    def apply(active):
        Pc, feats, kw = P, list(FEATURES), {}
        for k in active:
            c = single[k]
            if "P" in c: Pc = c["P"]
            if "feats" in c: feats = [f for f in feats if f in c["feats"]]
            if "same_rows" in c: kw["same_rows"] = True
            if "start" in c: kw["start"] = c["start"]
        return run(Pc, feats=feats, **kw)
    for k in single:
        record(k, apply([k]))
    b5 = R["configs"]["A0 Version 2 as published"]["inv5"]
    helpful = [k for k in single if R["configs"][k]["inv5"] <= 0.5 * b5]
    R["helpful_factors"] = helpful
    if helpful:
        record("Combined helpful factors", apply(helpful))
        for k in helpful:
            record(f"Combined minus [{k}]", apply([h for h in helpful if h != k]))
    verdict = {}
    for k in single:
        change = b5 - R["configs"][k]["inv5"]
        removes = R["configs"][k]["inv5"] <= 0.2 * b5 and change > noise
        restores = f"Combined minus [{k}]" in R["configs"] and R["configs"][f"Combined minus [{k}]"]["inv5"] >= 0.8 * b5
        verdict[k] = "CAUSE" if (removes and restores) else ("REJECTED" if abs(change) <= noise else "PARTIAL")
    R["verdicts_H2_H4"] = verdict
    # H6 model class
    record("H6 logistic regression (Version 2's logit)", run(P, kind="logit"))
    R["H6_verdict"] = ("XGBoost-specific" if R["configs"]["H6 logistic regression (Version 2's logit)"]["inv5"] < 0.2 * b5
                       else "not XGBoost-specific")
    # H1 comparison model (coherent by construction; not a correction)
    record("H1 conditional-hazard comparison model", hazard(P))
    # H7 earlier forecast dates (current-vintage data)
    R["H7_past_october_cutoffs"] = {}
    for y in range(2019, 2026):
        c = pd.Timestamp(y, 10, 31)
        R["H7_past_october_cutoffs"][str(y)] = summ(run(masked_at(P, c), cutoff=c))
        print("H7", y, R["H7_past_october_cutoffs"][str(y)], flush=True)
    # H8 rolling out-of-sample forecasts, Version 2's fold rules, same rows for both horizons
    R["H8_backtest_by_year"] = {}
    bt = []
    cm = pd.Period(CUT, "M")
    for Y in range(2012, 2027):
        origin = pd.Period(f"{Y - 1}-12", "M")
        test = P[(P["month"].dt.year == Y) & (P["month"] <= cm)]
        pr = {}
        for d, h in ((90, 3), (180, 6)):
            tr = P[P[f"y_{d}"].notna() & (P["month"] <= origin - h)]
            pr[d] = proba(fit("xgb", tr, f"y_{d}", FEATURES), test[FEATURES])
        w = pd.DataFrame(pr, index=test.index)
        s = summ(w); s["share_inv"] = round(s["inv"] / s["n"], 4); s["share_inv5"] = round(s["inv5"] / s["n"], 4)
        R["H8_backtest_by_year"][str(Y)] = s
        bt.append(test[["iso3", "month", "sb_any_12", "sb_months_since"]].assign(p90=w[90].values, p180=w[180].values))
        print("H8", Y, s, flush=True)
    btd = pd.concat(bt); btd["month"] = btd["month"].astype(str)
    btd.to_csv(OUTDIR / "h8_backtest_pairs.csv", index=False)
    # Exploratory: where inversions occur (A0 and backtest)
    now = P[P["month"] == pd.Period(CUT, "M")].set_index("iso3")
    a = A0.join(now[["sb_any_12", "sb_months_since"]])
    a["inv5"] = (a[90] - a[180]) > 0.05; a["inv"] = a[180] < a[90]
    a["recency"] = pd.cut(a["sb_months_since"], [-1, 0, 2, 11, 23, 239, 240], labels=["0", "1-2", "3-11", "12-23", "24-239", "240+"])
    a["p90_band"] = pd.cut(a[90], [0, .05, .2, .5, .8, 1])
    R["exploratory_A0_by_recency"] = a.groupby("recency", observed=True).agg(n=("inv", "size"), inv=("inv", "sum"), inv5=("inv5", "sum")).to_dict("index")
    R["exploratory_A0_by_p90_band"] = {str(k): v for k, v in a.groupby("p90_band", observed=True).agg(n=("inv", "size"), inv=("inv", "sum"), inv5=("inv5", "sum")).to_dict("index").items()}
    btd["inv5"] = (btd.p90 - btd.p180) > 0.05
    btd["recency"] = pd.cut(btd["sb_months_since"], [-1, 0, 2, 11, 23, 239, 240], labels=["0", "1-2", "3-11", "12-23", "24-239", "240+"])
    R["exploratory_backtest_by_recency"] = btd.groupby("recency", observed=True).agg(n=("inv5", "size"), share_inv5=("inv5", "mean")).round(4).to_dict("index")
    for name, w in forecasts.items():
        w.to_csv(OUTDIR / ("forecasts_" + "".join(ch if ch.isalnum() else "_" for ch in name)[:60] + ".csv"))
    R["runtime_s"] = round(time.time() - t0)
    R["result"] = "COMPLETED"
    (OUTDIR / "exp007_results.json").write_text(json.dumps(R, indent=1, default=str), encoding="utf-8")
    lines = ["## EXP007 (lab-only)", f"* Gate: {g['result']} ({g['within_tol']}/{g['values']} within 0.01)",
             f"* Noise threshold (inv5 range over seeds): {noise}"]
    lines += [f"* {k}: inv {v['inv']}, inv5 {v['inv5']}, mean gap {v['mean_gap']}" for k, v in R["configs"].items()]
    lines += [f"* Verdict {k}: {v}" for k, v in verdict.items()] + [f"* H6: {R['H6_verdict']}"]
    lines += [f"* H7 {y}: inv {v['inv']}, inv5 {v['inv5']}" for y, v in R["H7_past_october_cutoffs"].items()]
    lines += [f"* H8 {y}: share inv {v['share_inv']}, share inv5 {v['share_inv5']}" for y, v in R["H8_backtest_by_year"].items()]
    (OUTDIR / "summary.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
