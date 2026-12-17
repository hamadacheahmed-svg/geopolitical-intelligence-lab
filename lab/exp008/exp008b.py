"""EXP008b (protocol v1.2, section 8): Jamaica, calibration, alert levels and preservation.

    python lab/exp008/exp008b.py <repro_dir> <out_dir>

Lab only, same safeguards as exp008.py: read-only, no secrets, frozen inputs, writes only to <out_dir>.
"""
from __future__ import annotations

import hashlib
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import exp008 as e  # noqa: E402  (parses argv: <repro_dir> <out_dir>)
from candidate import ANNUAL, carry_forward, coherent  # noqa: E402

model, config, FEATURES = e.model, e.config, e.panel.FEATURES
R: dict = {"experiment": "EXP008b", "protocol": "lab/exp008/PROTOCOL.md v1.2 section 8", "checks": {}}
LEVEL_ORDER = ["none", "watch", "warning"]


def tree_hash() -> dict:
    files = sorted((e.REPO / "data/early-warning").rglob("*"))
    return {str(f.relative_to(e.REPO)): hashlib.sha256(f.read_bytes()).hexdigest() for f in files if f.is_file()}


def fitted(P, d):
    tr = P[P[f"y_{d}"].notna()]
    m = model.make("xgb", 0)
    return m.fit(tr[FEATURES], tr[f"y_{d}"].astype(int))


def contribs(m, X) -> pd.DataFrame:
    import xgboost as xgb
    c = m.get_booster().predict(xgb.DMatrix(X[FEATURES]), pred_contribs=True)
    return pd.DataFrame(c, columns=FEATURES + ["bias"], index=X["iso3"].values)


def ece(y, p, bins=10) -> float:
    y, p = np.asarray(y, float), np.asarray(p, float)
    idx = np.clip(np.digitize(p, np.linspace(0, 1, bins + 1)[1:-1]), 0, bins - 1)
    return float(sum(abs(p[idx == b].mean() - y[idx == b].mean()) * (idx == b).sum() for b in range(bins) if (idx == b).any()) / len(y))


def band_gap(y, p, lo, hi):
    m = (p >= lo) & (p < hi)
    return {"n": int(m.sum()), "mean_forecast": float(p[m].mean()) if m.any() else None,
            "observed": float(np.asarray(y)[m].mean()) if m.any() else None,
            "abs_gap": float(abs(p[m].mean() - np.asarray(y)[m].mean())) if m.any() else None}


def prf(y, p, t):
    y, pred = np.asarray(y, int), np.asarray(p) >= t
    tp, fp, fn = int((pred & (y == 1)).sum()), int((pred & (y == 0)).sum()), int((~pred & (y == 1)).sum())
    pr = tp / (tp + fp) if tp + fp else 0.0
    rc = tp / (tp + fn) if tp + fn else 0.0
    return {"tp": tp, "fp": fp, "fn": fn, "precision": pr, "recall": rc, "f1": 2 * pr * rc / (pr + rc) if pr + rc else 0.0}


def main():
    t0 = time.time()
    before = tree_hash()
    A = e.inputs()
    B = carry_forward(A, months=36)
    cm = e.CM
    nowA, nowB = A[A["month"] == cm].set_index("iso3"), B[B["month"] == cm].set_index("iso3")

    # ---- live forecasts (point), contributions for the 90-day horizon
    fa = e.live(A, members=1)
    fb = e.live(B, members=1)
    fc = coherent(fb)
    wa, wb, wc = e.wide(fa), e.wide(fb), e.wide(fc)
    mA, mB = fitted(A, 90), fitted(B, 90)
    cA = contribs(mA, A[A["month"] == cm])
    cB = contribs(mB, B[B["month"] == cm])

    def breakdown(iso):
        filled = [c for c in ANNUAL if pd.isna(nowA.loc[iso, c]) and not pd.isna(nowB.loc[iso, c])]
        d = (cB.loc[iso] - cA.loc[iso])
        return {"p90_baseline": round(float(wa.loc[iso, 90]), 4), "p90_candidate": round(float(wc.loc[iso, 90]), 4),
                "filled_by_C1": filled,
                "features_baseline": {c: (None if pd.isna(nowA.loc[iso, c]) else round(float(nowA.loc[iso, c]), 4)) for c in FEATURES},
                "features_candidate": {c: (None if pd.isna(nowB.loc[iso, c]) else round(float(nowB.loc[iso, c]), 4)) for c in FEATURES},
                "logodds_contrib_baseline": cA.loc[iso].round(4).to_dict(),
                "logodds_contrib_candidate": cB.loc[iso].round(4).to_dict(),
                "contrib_change_annual": round(float(d[ANNUAL].sum()), 4),
                "contrib_change_other": round(float(d.drop(ANNUAL).sum()), 4),
                "largest_contrib_changes": d.abs().sort_values(ascending=False).head(6).index.tolist()}

    # ---- Jamaica
    j = breakdown("JAM")
    sb = A[A["iso3"] == "JAM"]
    j["ucdp_state_based_months_with_events_since_2000"] = int((sb["sb_n"] > 0).sum())
    j["ucdp_state_based_events_since_2000"] = int(sb["sb_n"].sum())
    j["months_with_events"] = sb.loc[sb["sb_n"] > 0, "month"].astype(str).tolist()[-24:]
    j["other_violence_events_last_12m"] = {"non_state": int(round(np.expm1(nowA.loc["JAM", "ns_events_12"]))),
                                           "one_sided": int(round(np.expm1(nowA.loc["JAM", "os_events_12"])))}
    past = {}
    for y in range(2019, 2026):
        c = pd.Timestamp(y, 10, 31)
        Q = _masked(A, c)
        now = Q[Q["month"] == pd.Period(c, "M")]
        tr = Q[Q["y_90"].notna()]
        m = model.make("xgb", 0).fit(tr[FEATURES], tr["y_90"].astype(int))
        jr = now[now["iso3"] == "JAM"]
        past[str(y)] = {"p90": round(float(m.predict_proba(jr[FEATURES])[0, 1]), 4),
                        "infant_mort_missing": bool(jr["wb_infant_mort"].isna().iloc[0])}
        print("JAM", y, past[str(y)], flush=True)
    j["past_october_forecasts_baseline_model"] = past
    med = float(np.median([v["p90"] for v in past.values()]))
    j["J1"] = abs(j["contrib_change_annual"]) > abs(j["contrib_change_other"])
    j["J2"] = {"median_past": round(med, 4), "pass": abs(j["p90_candidate"] - med) <= 0.10}
    R["jamaica"] = j

    # ---- all live forecasts
    chg = {}
    for d in (30, 90, 180):
        dc1, dc12 = wb[d] - wa[d], wc[d] - wa[d]
        chg[str(d)] = {"C1_mean": float(dc1.mean()), "C1_mean_abs": float(dc1.abs().mean()), "C1_max_up": float(dc1.max()),
                       "C1_max_down": float(dc1.min()), "C1_over_5pts": int((dc1.abs() > 0.05).sum()),
                       "C1_C2_over_5pts": int((dc12.abs() > 0.05).sum()), "C1_C2_over_10pts": int((dc12.abs() > 0.10).sum())}
    long = pd.concat([(wc[d] - wa[d]).rename("change").rename_axis("iso3").reset_index().assign(horizon=d)
                      for d in (30, 90, 180)], ignore_index=True)
    top = long.loc[long["change"].abs().sort_values(ascending=False).index].head(20)
    chg["largest_20"] = [{"iso3": r.iso3, "horizon": int(r.horizon), "baseline": round(float(wa.loc[r.iso3, r.horizon]), 4),
                          "candidate": round(float(wc.loc[r.iso3, r.horizon]), 4)} for r in top.itertuples()]
    R["live_changes"] = chg
    lvl = lambda p: e.level(p)  # noqa: E731
    changed = [i for i in wa.index if lvl(wa.loc[i, 90]) != lvl(wc.loc[i, 90])]
    R["alert_changes_explained"] = {i: {k: v for k, v in breakdown(i).items() if k not in ("features_baseline", "features_candidate")}
                                    for i in changed}

    # ---- backtest: calibration and alert levels
    rows = {}
    for tag, P in (("A", A), ("B", B)):
        rows[tag] = {}
        for d in config.HORIZONS:
            bt: list = []
            model.validate(P, d, models=("climatology", "history", "xgb"), rows_out=bt)
            rows[tag][d] = pd.concat(bt, ignore_index=True)
    keys = ["iso3", "month"]
    paired = {}
    for tag in ("A", "B"):
        m = rows[tag][30][keys + ["onset_subset", "outcome", "p_xgb"]].rename(columns={"outcome": "y30", "p_xgb": "p30"})
        for d in (90, 180):
            m = m.merge(rows[tag][d][keys + ["outcome", "p_xgb"]].rename(columns={"outcome": f"y{d}", "p_xgb": f"p{d}"}), on=keys)
        for d in (30, 90, 180):
            m[f"p{d}"] = m[f"p{d}"].astype(float)
        m["q90"] = np.maximum(m["p30"], m["p90"])
        m["q180"] = np.maximum(m["q90"], m["p180"])
        paired[tag] = m
    cal, k1 = {}, True
    for d in config.HORIZONS:
        ya, pa = rows["A"][d]["outcome"].values, rows["A"][d]["p_xgb"].values.astype(float)
        yb, pb = rows["B"][d]["outcome"].values, rows["B"][d]["p_xgb"].values.astype(float)
        oa, ob = rows["A"][d]["onset_subset"].values, rows["B"][d]["onset_subset"].values
        r = {"ece_baseline": ece(ya, pa), "ece_C1": ece(yb, pb),
             "citl_baseline": float(pa.mean() - ya.mean()), "citl_C1": float(pb.mean() - yb.mean()),
             "onset_ece_baseline": ece(ya[oa], pa[oa]), "onset_ece_C1": ece(yb[ob], pb[ob]),
             "reliability_baseline": model.calibration(ya, pa), "reliability_C1": model.calibration(yb, pb)}
        if d != 30:
            q = paired["B"]
            r["ece_C1_C2_paired"] = ece(q[f"y{d}"], q[f"q{d}"])
            r["ece_baseline_paired"] = ece(paired["A"][f"y{d}"], paired["A"][f"p{d}"])
            r["citl_C1_C2_paired"] = float(q[f"q{d}"].mean() - q[f"y{d}"].mean())
        limit = max(0.10 * r["ece_baseline"], 0.002)
        r["K1_pass"] = r["ece_C1"] - r["ece_baseline"] <= limit and (d == 30 or r["ece_C1_C2_paired"] - r["ece_baseline_paired"] <= limit)
        k1 &= r["K1_pass"]
        cal[str(d)] = r
        print("cal", d, {k: v for k, v in r.items() if not k.startswith("reliability")}, flush=True)
    R["checks"]["K1_calibration"] = {"by_horizon": cal, "pass": bool(k1)}
    pa_, pb_ = paired["A"], paired["B"]
    R["checks"]["J3_band_0.3_0.5"] = {"baseline": band_gap(pa_["y90"], pa_["p90"], .3, .5),
                                      "candidate": band_gap(pb_["y90"], pb_["q90"], .3, .5)}
    R["checks"]["J3_band_0.3_0.5"]["pass"] = (R["checks"]["J3_band_0.3_0.5"]["candidate"]["abs_gap"]
                                              <= R["checks"]["J3_band_0.3_0.5"]["baseline"]["abs_gap"] + 0.02)
    la = pa_["p90"].map(lvl)
    lb = pb_.set_index(keys).loc[pa_.set_index(keys).index, "q90"].map(lvl).values
    tab = pd.DataFrame({"a": la.values, "b": lb, "y": pa_["y90"].values})
    R["backtest_alert_levels"] = {f"{a}->{b}": {"n": int(len(g)), "observed_rate": round(float(g["y"].mean()), 4)}
                                  for (a, b), g in tab.groupby(["a", "b"])}
    k2 = {}
    for name, t in config.ALERT_THRESHOLDS.items():
        k2[name] = {"baseline": prf(pa_["y90"], pa_["p90"], t), "candidate": prf(pb_["y90"], pb_["q90"], t)}
        k2[name]["pass"] = k2[name]["candidate"]["f1"] >= k2[name]["baseline"]["f1"] - 0.01
    R["checks"]["K2_alert_levels"] = {**k2, "pass": all(v["pass"] for v in k2.values())}

    # ---- preservation
    after = tree_hash()
    R["checks"]["K3_preservation"] = {"files": len(before), "pass": before == after}
    j3 = R["checks"]["J3_band_0.3_0.5"]["pass"]
    R["jamaica_verdict"] = ("JUSTIFIED" if (j["J1"] and j["J2"]["pass"] and j3)
                            else "FLAG FOR HUMAN REVIEW BEFORE ANY DEPLOYMENT")
    R["runtime_s"] = round(time.time() - t0)
    e.R.clear()
    e.R.update(R)
    e.finish("COMPLETED", 0)


def _masked(P, cutoff):
    """The panel as Version 2 would have built it at an earlier cutoff (EXP007 H7)."""
    cmo = pd.Period(cutoff, "M")
    Q = P[P["month"] <= cmo].copy()
    g = Q.groupby("iso3")["sb_n"]
    for d, h in config.HORIZONS.items():
        fwd = g.transform(lambda x: x[::-1].rolling(h, min_periods=h).sum()[::-1].shift(-1))
        y = (fwd > 0).astype(float)
        y[Q["month"] > cmo - h] = np.nan
        Q[f"y_{d}"] = y
    return Q


if __name__ == "__main__":
    main()
