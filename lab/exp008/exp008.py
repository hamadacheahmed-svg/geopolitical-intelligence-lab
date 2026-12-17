"""EXP008: validate the candidate correction for the 180-day fault (lab only; see PROTOCOL.md).

    python lab/exp008/exp008.py <repro_dir> <out_dir>

<repro_dir> is lab/linux_repro from the `lab-linux-repro` branch (frozen 15 December inputs and their
checksums). Production code is imported read-only; nothing is written outside <out_dir>, no secrets are
used, and the only network access is the public UCDP download site.
"""
from __future__ import annotations

import hashlib
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import requests

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO / "pipeline"))
sys.path.insert(0, str(HERE))
from ewlab import config, model, panel  # noqa: E402
from ewlab.sources import ucdp  # noqa: E402

from candidate import carry_forward, coherent  # noqa: E402

REPRO = Path(sys.argv[1]).resolve()
OUT = Path(sys.argv[2]).resolve()
OUT.mkdir(parents=True, exist_ok=True)
RAW = OUT / "raw"
RAW.mkdir(exist_ok=True)
CK = json.loads((REPRO / "checksums.json").read_text(encoding="utf-8"))
CUT = pd.Timestamp(2026, 10, 31)
CM = pd.Period(CUT, "M")
TOL = 0.01
LEVELS = config.ALERT_THRESHOLDS
R: dict = {"experiment": "EXP008", "protocol": "lab/exp008/PROTOCOL.md v1.1",
           "started_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "checks": {}}


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def finish(result: str, code: int):
    R["result"] = result
    R["finished_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    text = json.dumps(R, indent=1, default=str)
    (OUT / "exp008_results.json").write_text(text, encoding="utf-8")
    print("=====EXP008 RESULTS JSON BEGIN=====")
    print(text)
    print("=====EXP008 RESULTS JSON END=====")
    sys.exit(code)


def inputs() -> pd.DataFrame:
    for f in CK["ucdp"]:
        dest = RAW / Path(f["url"]).name
        for a in range(5):
            if dest.exists():
                break
            try:
                r = requests.get(f["url"], timeout=300, headers={"User-Agent": config.USER_AGENT})
                r.raise_for_status()
                dest.write_bytes(r.content)
            except Exception:  # noqa: BLE001
                time.sleep(10 * (a + 1))
        if not dest.exists() or sha(dest.read_bytes()) != f["sha256"]:
            finish(f"STOPPED: UCDP {f['version']} missing or checksum mismatch", 1)
    for n, exp in CK["inputs"].items():
        if sha((REPRO / "inputs" / n).read_bytes()) != exp:
            finish(f"STOPPED: checksum mismatch for {n}", 1)
    for p, exp in CK["published"].items():
        if sha((REPO / p).read_bytes().replace(b"\r\n", b"\n")) != exp:
            finish(f"STOPPED: {p} is not the 15 December snapshot", 1)
    R["inputs_verified"] = True
    final, cands = None, []
    for f in CK["ucdp"]:
        df, _ = ucdp.clean_ged(ucdp._read_csv_or_zip(RAW / Path(f["url"]).name),
                               kind="final" if f["version"] == "26.1" else "candidate", version=f["version"])
        if f["version"] == "26.1":
            final = df
        else:
            cands.append(df)
    ev, _ = ucdp.combine(final, cands)
    inp = REPRO / "inputs"
    return panel.build(ev, pd.read_csv(inp / "countries.csv"), pd.read_csv(inp / "wb.csv"),
                       pd.read_csv(inp / "vdem.csv"), CUT)


def live(P: pd.DataFrame, members: int) -> pd.DataFrame:
    """Forecasts from the cutoff month for every horizon, as production makes them (XGBoost)."""
    return pd.concat([model.forecast(P, d, "xgb", CUT, members=members) for d in config.HORIZONS],
                     ignore_index=True)


def wide(fc: pd.DataFrame, col: str = "probability") -> pd.DataFrame:
    return fc.pivot(index="iso3", columns="horizon_days", values=col)


def inversions(fc: pd.DataFrame) -> dict:
    out = {}
    for col in ("probability", "p10", "p90"):
        w = wide(fc, col)
        out[col] = {"180_below_90": int((w[180] < w[90]).sum()),
                    "180_below_90_by_5pts": int((w[90] - w[180] > 0.05).sum()),
                    "90_below_30": int((w[90] < w[30]).sum()),
                    "180_below_90_rounded_4dp": int((w[180].round(4) < w[90].round(4)).sum())}
    return out


def level(p: float) -> str:
    return "warning" if p >= LEVELS["warning"] else "watch" if p >= LEVELS["watch"] else "none"


def np_brier(y, p) -> float:
    y = np.asarray(y, dtype=float)
    p = np.asarray(p, dtype=float)
    return float(np.mean((p - y) ** 2))


def main():
    t0 = time.time()
    import sklearn
    import xgboost
    R["versions"] = {"numpy": np.__version__, "pandas": pd.__version__, "scikit-learn": sklearn.__version__,
                     "xgboost": xgboost.__version__, "python": sys.version.split()[0]}
    A = inputs()
    B = carry_forward(A, months=36)
    now = A["month"] == CM
    R["live_rows_missing_infant_mortality"] = {"baseline": int(A.loc[now, "wb_infant_mort"].isna().sum()),
                                               "candidate": int(B.loc[now, "wb_infant_mort"].isna().sum()),
                                               "countries": int(now.sum())}

    # V1 reproduction gate (point forecasts, seed 0, 4 threads, as production).
    fa = live(A, members=1)
    pubj = json.loads((REPO / "data/early-warning/forecasts.json").read_text(encoding="utf-8"))
    pub = pd.DataFrame({int(h): {c["iso3"]: c["forecasts"][h]["p"] for c in pubj["countries"]}
                        for h in ("30", "90", "180")})
    wa = wide(fa).round(4)
    common = pub.index.intersection(wa.index)
    diff = (wa.loc[common, pub.columns] - pub.loc[common]).abs()
    same_inv = set(wa.index[wa[180] < wa[90]]) == set(pub.index[pub[180] < pub[90]])
    v1 = {"values": int(diff.size), "within_0_01": int((diff <= TOL).sum().sum()),
          "max_abs_diff": float(diff.max().max()), "same_inversion_set": same_inv,
          "countries_compared": len(common), "countries_published": len(pub)}
    v1["pass"] = bool(v1["within_0_01"] == v1["values"] and same_inv and len(common) == len(pub))
    R["checks"]["V1_reproduction_gate"] = v1
    print("V1", v1, flush=True)
    if not v1["pass"]:
        finish("STOPPED: reproduction gate failed", 1)

    # V2 cause removed (live forecasts at the cutoff, with bootstrap bounds as production).
    fb = live(B, members=config.BOOTSTRAP_MEMBERS)
    fc = coherent(fb)
    R["live_inversions"] = {"baseline_published": {"180_below_90_rounded_4dp": int((pub[180] < pub[90]).sum()),
                                                   "180_below_90_by_5pts": int((pub[90] - pub[180] > 0.05).sum())},
                            "C1": inversions(fb), "C1_C2": inversions(fc)}
    c1, c12 = R["live_inversions"]["C1"], R["live_inversions"]["C1_C2"]
    v2 = {"C1_gaps_over_5pts": c1["probability"]["180_below_90_by_5pts"],
          "C1_C2_any_inversion": sum(v["180_below_90"] + v["90_below_30"] for v in c12.values())}
    v2["pass"] = v2["C1_gaps_over_5pts"] == 0 and v2["C1_C2_any_inversion"] == 0
    R["checks"]["V2_cause_removed"] = v2
    print("V2", v2, flush=True)
    wb, wc = wide(fb), wide(fc)
    R["live_changes_from_C2"] = {str(d): {"rows_raised": int((wc[d] > wb[d]).sum()),
                                          "max_raise": float((wc[d] - wb[d]).max())} for d in (90, 180)}
    lo, hi = wide(fc, "p10"), wide(fc, "p90")
    R["live_points_outside_interval_after_C1_C2"] = int(((wc < lo) | (wc > hi)).sum().sum())

    # V3 accuracy (rolling origin) and V4 coherence on backtest rows.
    v3, rows = {}, {"A": {}, "B": {}}
    evals = {}
    for tag, P in (("A", A), ("B", B)):
        for d in config.HORIZONS:
            bt: list = []
            evals[(tag, d)] = model.validate(P, d, rows_out=bt)
            rows[tag][d] = pd.concat(bt, ignore_index=True)
    for d in config.HORIZONS:
        a, b = evals[("A", d)], evals[("B", d)]
        r = {"selected_baseline": a["selected_model"], "selected_candidate": b["selected_model"]}
        for sub in ("pooled", "pooled_onset"):
            ba, bb = a[sub]["xgb"]["brier"], b[sub]["xgb"]["brier"]
            r[sub] = {"brier_baseline": ba, "brier_candidate": bb, "relative_change": bb / ba - 1,
                      "log_loss_baseline": a[sub]["xgb"]["log_loss"], "log_loss_candidate": b[sub]["xgb"]["log_loss"],
                      "roc_auc_baseline": a[sub]["xgb"]["roc_auc"], "roc_auc_candidate": b[sub]["xgb"]["roc_auc"],
                      "history_baseline_brier": a[sub]["history"]["brier"], "n": a[sub]["xgb"]["n"]}
        r["by_year_brier"] = {str(fa_["test_year"]): [fa_["models"]["xgb"]["brier"], fb_["models"]["xgb"]["brier"]]
                              for fa_, fb_ in zip(a["folds"], b["folds"])}
        r["pass"] = r["pooled"]["relative_change"] <= 0.01 and r["pooled_onset"]["relative_change"] <= 0.05
        v3[str(d)] = r
        print("V3", d, {k: r[k] for k in ("pooled", "pass")}, flush=True)
    R["checks"]["V3_accuracy"] = {"by_horizon": v3, "pass": all(v["pass"] for v in v3.values())}

    keys = ["iso3", "month"]
    v4 = {}
    for tag in ("A", "B"):
        m = rows[tag][30][keys + ["outcome", "p_xgb"]].rename(columns={"outcome": "y30", "p_xgb": "p30"})
        for d in (90, 180):
            m = m.merge(rows[tag][d][keys + ["outcome", "p_xgb"]].rename(columns={"outcome": f"y{d}", "p_xgb": f"p{d}"}),
                        on=keys)
        long = pd.concat([pd.DataFrame({"iso3": m["iso3"] + "|" + m["month"], "horizon_days": d,
                                        "probability": m[f"p{d}"].values}) for d in (30, 90, 180)], ignore_index=True)
        cw = coherent(long).pivot(index="iso3", columns="horizon_days", values="probability")
        cw = cw.loc[(m["iso3"] + "|" + m["month"]).values]
        res = {"paired_rows": int(len(m)), "inversions_before": int((m["p180"] < m["p90"]).sum()),
               "inversions_before_over_1pt": int((m["p90"] - m["p180"] > 0.01).sum())}
        ok = True
        for d in (90, 180):
            before, after = np_brier(m[f"y{d}"], m[f"p{d}"]), np_brier(m[f"y{d}"], cw[d].values)
            res[str(d)] = {"brier_before": before, "brier_after": after,
                           "rows_changed": int((cw[d].values > m[f"p{d}"].values).sum())}
            ok &= after <= before + 1e-5
        res["pass"] = bool(ok)
        v4[tag] = res
        print("V4", tag, res, flush=True)
    R["checks"]["V4_coherence_backtest"] = {**v4, "pass": v4["B"]["pass"]}

    # V5 alert impact at the cutoff (90-day level).
    la = wide(fa)[90].map(level)
    lb = wc[90].map(level)
    ch = [{"iso3": i, "baseline": la[i], "candidate": lb[i], "p90_baseline": round(float(wide(fa)[90][i]), 4),
           "p90_candidate": round(float(wc[90][i]), 4)} for i in la.index if la[i] != lb[i]]
    R["checks"]["V5_alert_changes"] = {"changes": ch, "counts_baseline": la.value_counts().to_dict(),
                                       "counts_candidate": lb.value_counts().to_dict()}

    # V6 independent arithmetic.
    from sklearn.metrics import brier_score_loss
    # Protocol v1.1: both calculations get the same 64-bit copy (XGBoost returns 32-bit values).
    y, p32 = rows["B"][90]["outcome"].values, rows["B"][90]["p_xgb"].values
    p = np.asarray(p32, dtype=np.float64)
    v6 = {"protocol": "v1.1", "sklearn": float(brier_score_loss(y, p)), "numpy": np_brier(y, p),
          "input_dtype": str(np.asarray(p32).dtype), "sklearn_on_original_dtype": float(brier_score_loss(y, p32))}
    v6["pass"] = abs(v6["sklearn"] - v6["numpy"]) < 1e-12
    R["checks"]["V6_arithmetic"] = v6

    # Outputs for review.
    out = fc.merge(fa[["iso3", "horizon_days", "probability"]].rename(columns={"probability": "baseline_probability"}),
                   on=["iso3", "horizon_days"])
    out = out[["iso3", "horizon_days", "baseline_probability", "probability", "p10", "p90"]].sort_values(["iso3", "horizon_days"])
    out.round(5).to_csv(OUT / "exp008_candidate_forecasts.csv", index=False)
    R["candidate_forecasts_csv"] = out.round(4).to_csv(index=False)
    R["runtime_s"] = round(time.time() - t0)
    passed = all(R["checks"][k]["pass"] for k in ("V1_reproduction_gate", "V2_cause_removed", "V3_accuracy",
                                                   "V4_coherence_backtest", "V6_arithmetic"))
    R["decision_rule"] = "ALL PASS: recommend for Med's decision" if passed else "NOT ALL PASS: do not recommend"
    finish("COMPLETED", 0)


if __name__ == "__main__":
    main()
