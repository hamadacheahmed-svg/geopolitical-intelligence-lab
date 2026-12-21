"""HX005: does one pre-specified recalibration step turn the combined models' better ranking
(HX003, HX004) into better probabilities for new intrastate conflicts and new coup attempts?

Rules frozen in docs/gil/history/HX005_PROTOCOL.md before any model run. Lab only. Data and
models are exactly those of HX003 (conflict) and HX004 H1 (coups); the only new element is
`walkforward.run_recalibrated`.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from . import hx002, hx003, hx004, inventory, licence, provenance, walkforward as wf

PROTOCOL_VERSION = "1.1"
SEED = 20261223
N_BOOT = 1000
N_PLACEBO = 20
WINDOW, N_FOLDS, MIN_EVENTS = 10, 5, 10


def add_known_onset(df: pd.DataFrame) -> pd.DataFrame:
    """v1.1: the onset flag as known at forecast time (one-year publication lag, as for every
    ACD and coup feature). A state's first year has no earlier record and counts as onset."""
    df = df.sort_values(["unit", "t"]).copy()
    df["onset_known"] = df.groupby("unit")["onset_case"].shift(1).fillna(1).astype(int)
    return df


def _specs(names: list[tuple[str, bool]]) -> list[wf.ModelSpec]:
    return [wf.ModelSpec(n, "logit", baseline=b) for n, b in names]


def placebo_rc(df, pred, test_spec: wf.ModelSpec, added: list[str], comparator: str, h: int, first: int,
               last: int, n: int) -> list[float]:
    rng = np.random.default_rng(SEED + 5)
    m = pred["onset_case"].to_numpy(bool)
    y, r = pred["y"].to_numpy(float)[m], pred[comparator].to_numpy()[m]
    out = []
    for _ in range(n):
        sh = df.copy()
        for _, idx in sh.groupby("t").groups.items():
            idx = np.asarray(idx)
            sh.loc[idx, added] = sh.loc[rng.permutation(idx), added].to_numpy()
        pp = wf.run_recalibrated(sh, [test_spec], h, first, last, seed=SEED, window=WINDOW, n_folds=N_FOLDS, min_events=MIN_EVENTS, onset_col="onset_known")
        p = pred[["unit", "t"]].merge(pp[["unit", "t", test_spec.name + "_rc"]], on=["unit", "t"], how="left")[test_spec.name + "_rc"].to_numpy()[m]
        out.append(float(1 - np.mean((p - y) ** 2) / np.mean((r - y) ** 2)))
    return out


def run_target(df: pd.DataFrame, ref: wf.ModelSpec, test: wf.ModelSpec, added: list[str], h: int,
               last: int, splits, n_placebo: int = N_PLACEBO) -> dict:
    df = add_known_onset(df)
    sp = [wf.ModelSpec("climatology", "climatology", baseline=True), ref, test]
    pred = wf.run_recalibrated(df, sp, h, hx004.FIRST_ORIGIN, last, seed=SEED, window=WINDOW, n_folds=N_FOLDS,
                               min_events=MIN_EVENTS, onset_col="onset_known")
    pred = pred.merge(df[["unit", "t", "block"]], on=["unit", "t"], how="left")
    on = pred["onset_case"].to_numpy(bool)
    y = pred["y"].to_numpy(float)[on]
    brier = {c: float(np.mean((pred[c].to_numpy()[on] - y) ** 2))
             for c in (ref.name, ref.name + "_rc", test.name, test.name + "_rc")}
    comparator = min((ref.name, ref.name + "_rc"), key=lambda c: brier[c])
    tname = test.name + "_rc"
    names = [("climatology", True), (ref.name, True), (ref.name + "_rc", True), (test.name, False), (tname, False)]
    plc = placebo_rc(df, pred, test, added, comparator, h, hx004.FIRST_ORIGIN, last, n_placebo)
    old = hx004.N_BOOT
    hx004.N_BOOT = N_BOOT
    try:
        res = hx004.analyse(pred, _specs(names), tname, comparator, splits, plc)
    finally:
        hx004.N_BOOT = old
    res["comparator"] = comparator
    res["brier_onset_raw_vs_recalibrated"] = brier
    res["recalibration_effect_test"] = wf.skill_vs(y, pred[tname].to_numpy()[on], pred[test.name].to_numpy()[on],
                                                   pred["unit"].to_numpy()[on], N_BOOT, SEED)
    res["calibration_onset_rule"] = hx003.calibration_rule(y, pred[tname].to_numpy()[on])
    res["decision"] = verdict(res)
    return res


def verdict(r: dict) -> dict:
    s = {"S1_country_ci_above_zero": r["primary"]["lo"] > 0,
         "S2_two_way_ci_above_zero": r["two_way"]["lo"] > 0,
         "S3_onset_calibration": r["calibration_onset_rule"]["passed"],
         "S4_gain_in_both_halves": all(v["skill"] > 0 for v in r["splits"].values()),
         "S5_positive_each_region_removed": bool(r["leave_one_region_out"]) and all(v["skill"] > 0 for v in r["leave_one_region_out"].values()),
         "S6_beats_every_placebo": r["placebo"]["max"] is not None and r["primary"]["skill"] > r["placebo"]["max"]}
    v = "FAILED" if not s["S1_country_ci_above_zero"] else "SUPPORTED-ROBUST" if all(s.values()) else "SUPPORTED-FRAGILE"
    return {"criteria": {k: bool(x) for k, x in s.items()}, "verdict": v}


def experiment(panel: pd.DataFrame, extra_cols: list[str], last_pv: int, last_coup: int, n_placebo: int = N_PLACEBO) -> dict:
    pv_df = hx003.prepare(panel, hx003.PRIMARY_H, extra_cols)
    pv_ref = wf.ModelSpec("ten_year", "logit", tuple(hx003.TEN), baseline=True)
    pv_test = wf.ModelSpec("combined_logit", "logit", tuple(hx003.TEN + hx003.added_features(extra_cols)))
    coup_df = hx004.prepare_coup(panel, extra_cols, "coup")
    c_ref = wf.ModelSpec("recent_coup", "logit", tuple(hx004.COUP_FEATS), baseline=True)
    c_test = wf.ModelSpec("coup_combined", "logit", tuple(hx004.COUP_FEATS + hx004.coup_added(extra_cols)))
    res = {"PV_new_conflict": run_target(pv_df, pv_ref, pv_test, hx003.added_features(extra_cols), hx003.PRIMARY_H,
                                          last_pv, hx003.SPLITS, n_placebo),
            "PI_new_coup": run_target(coup_df, c_ref, c_test, hx004.coup_added(extra_cols), hx004.H_COUP,
                                      last_coup, hx004.SPLITS_COUP, n_placebo)}
    # Sensitivity (v1.1, not decisive): outcomes also known one year later, so training and
    # recalibration rows need t + h <= T - 1. Passing h + 1 changes only that cutoff.
    strict = {"PV_new_conflict": run_target(pv_df, pv_ref, pv_test, hx003.added_features(extra_cols),
                                            hx003.PRIMARY_H + 1, last_pv, hx003.SPLITS, 0),
              "PI_new_coup": run_target(coup_df, c_ref, c_test, hx004.coup_added(extra_cols), hx004.H_COUP + 1,
                                        last_coup, hx004.SPLITS_COUP, 0)}
    # Protocol section 6: the recalibration hypothesis holds only if at least one target is not
    # FAILED and also passes the onset calibration rule (S3).
    res["programme_decision"] = {"recalibration_hypothesis_supported": any(
        r["decision"]["verdict"] != "FAILED" and r["decision"]["criteria"]["S3_onset_calibration"] for r in res.values())}
    res["sensitivity_strict_outcome_lag"] = {k: {c: v[c] for c in ("comparator", "primary", "two_way", "splits", "scores_onset", "calibration_onset_rule")}
                                             for k, v in strict.items()}
    return res


def main(out_dir: str) -> int:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    licence.require(inventory.load(), hx004.CORE_SOURCES, "commercial")
    coups, cm = hx004.load_cline()
    frames, meta = hx003._load(hx003.EXTRA_OWID)
    spells, acd, owid, mad, wdi, extra = frames
    meta["cline"] = cm
    provenance.append(out / "provenance.jsonl", provenance.Record("cline-coups", "https://databank.illinois.edu/datasets/IDB-8049473",
                                                                  cm["sha256"], cm["bytes"], licence="CC BY 4.0", rows=cm["events"]))
    last = meta["acd"]["last_year"]
    panel = hx003.add_hx003_features(hx002.build(spells, acd, owid, mad, 1946, last), wdi, extra)
    panel, _ = hx004.add_coups(panel, coups)
    res = {"protocol_version": PROTOCOL_VERSION, "data": {"inputs": meta},
           "results": experiment(panel, list(hx003.EXTRA_OWID), last - hx003.PRIMARY_H, hx004.CLINE_LAST - hx004.H_COUP)}
    (out / "hx005_results.json").write_text(json.dumps(res, indent=1, default=float))
    print("=====HX005 RESULTS JSON BEGIN=====")
    print(json.dumps(res, indent=1, default=float))
    print("=====HX005 RESULTS JSON END=====")
    return 0
