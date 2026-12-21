"""HX004: coups. (H1) Do political, economic and conflict indicators forecast new coup attempts
better than coup history alone? (H2) Does coup history improve HX003's forecasts of new
intrastate conflict?

Rules frozen in docs/gil/history/HX004_PROTOCOL.md before any model run. Lab only.

Coup data: Cline Center Coup d'Etat Project v2.1.1 (CC BY 4.0), downloaded by Med from the
Illinois Data Bank (which refuses GitHub's servers) and committed with attribution under
data/history/cline/. Its SHA-256 is checked before use.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

from . import hx002, hx003, inventory, licence, provenance, walkforward as wf

PROTOCOL_VERSION = "1.0"
CORE_SOURCES = ["ucdp-prio-acd", "vdem", "maddison", "worldbank-wdi", "cline-coups"]
CLINE_FILE = Path(__file__).resolve().parents[3] / "data" / "history" / "cline" / "Coup_data_2.1.1.csv"
CLINE_SHA256 = "1b64148d16fa8e100cab87908310817da5223f0b34c11aec4ff6dc9f118ce1fa"
CLINE_FIRST, CLINE_LAST = 1945, 2022
FIRST_ORIGIN = 1990
TRAIN_FROM_COUP = 1950
N_BOOT = 1000
N_PLACEBO = 20
SEED = 20261222
H_COUP, H_PV = 3, 5
BLOCK_YEARS = 5
SPLITS_COUP = ((1990, 2004), (2005, 2019))
SPLITS_PV = ((1990, 2004), (2005, 2020))
COUP_THRESHOLD = 0.10
COUP_LAG = 1
COUP_FEATS = ["coup", "coups5", "years_since_coup"]


# ----------------------------------------------------------------------------------- data
def cow_to_gw(cow: int, year: int) -> int:
    """Correlates of War code in the Cline file -> Gleditsch-Ward code (only the cases present)."""
    if cow == 679:                 # Yemen (unified, COW 679) = GW 678
        return 678
    if cow == 340 and year < 2006:  # COW 'Serbia' before 2006 = GW 345 (Yugoslavia / Serbia and Montenegro)
        return 345
    return cow


def parse_cline(raw: pd.DataFrame) -> pd.DataFrame:
    """gw, t, coup (realised or attempted coup in the year), with_consp (also conspiracies)."""
    need = {"cowcode", "year", "event_type"}
    if not need <= set(raw.columns):
        raise ValueError(f"Cline file lacks {need - set(raw.columns)}")
    df = raw.copy()
    df["gw"] = [cow_to_gw(int(c), int(y)) for c, y in zip(df["cowcode"], df["year"])]
    df["is_coup"] = df["event_type"].isin(["coup", "attempted"]).astype(int)
    out = df.groupby(["gw", "year"]).agg(coup=("is_coup", "max"), with_consp=("event_type", "size")).reset_index()
    out["with_consp"] = (out["with_consp"] > 0).astype(int)
    return out.rename(columns={"year": "t"})


def load_cline() -> tuple[pd.DataFrame, dict]:
    b = CLINE_FILE.read_bytes()
    sha = hashlib.sha256(b).hexdigest()
    if sha != CLINE_SHA256:
        raise ValueError(f"Cline file checksum {sha} differs from the frozen {CLINE_SHA256}")
    raw = pd.read_csv(CLINE_FILE)
    return parse_cline(raw), {"file": str(CLINE_FILE.name), "sha256": sha, "bytes": len(b), "events": len(raw),
                              "first_year": int(raw["year"].min()), "last_year": int(raw["year"].max())}


def add_coups(panel: pd.DataFrame, coups: pd.DataFrame) -> tuple[pd.DataFrame, list]:
    df = panel.merge(coups, on=["gw", "t"], how="left")
    inside = (df["t"] >= CLINE_FIRST) & (df["t"] <= CLINE_LAST)
    for c in ("coup", "with_consp"):
        df[c] = df[c].fillna(0).where(inside)
    df = df.sort_values(["unit", "t"]).reset_index(drop=True)
    g = df.groupby("unit")
    df["coups5"] = g["coup"].transform(lambda s: s.rolling(5, min_periods=1).sum())
    ys, out = [], []
    for _, s in g["coup"]:
        last, vals = None, []
        for t, v in zip(df.loc[s.index, "t"], s):
            if v == 1:
                last = t
            vals.append(np.nan if np.isnan(v) else (min(t - last, 20) if last is not None else 20))
        out.append(pd.Series(vals, index=s.index))
    df["years_since_coup"] = pd.concat(out)
    unmatched = sorted(set(map(tuple, coups[["gw", "t"]].to_numpy())) - set(zip(panel["gw"], panel["t"])))
    return df, [list(map(int, u)) for u in unmatched]


# ---------------------------------------------------------------------------------- setup
def coup_added(extra_cols: list[str]) -> list[str]:
    return hx003.TEN + hx003.added_features(extra_cols) + hx003.SPILL


def prepare_coup(panel: pd.DataFrame, extra_cols: list[str], target: str = "coup") -> pd.DataFrame:
    df = panel[panel["t"] >= TRAIN_FROM_COUP].copy()
    df["y"] = wf.future_target(df, target, H_COUP)
    df["onset_case"] = (df["coups5"] == 0).astype(int)
    df["block"] = np.minimum((df["t"] - FIRST_ORIGIN) // BLOCK_YEARS, 5)
    df = hx003.lag_all(df, extra_cols)
    return wf.lag_features(df, COUP_FEATS, COUP_LAG)


def coup_specs(extra_cols: list[str]) -> list[wf.ModelSpec]:
    return [wf.ModelSpec("climatology", "climatology", baseline=True),
            wf.ModelSpec("recent_coup", "logit", tuple(COUP_FEATS), baseline=True),
            wf.ModelSpec("coup_combined", "logit", tuple(COUP_FEATS + coup_added(extra_cols)))]


def prepare_pv(panel: pd.DataFrame, extra_cols: list[str]) -> pd.DataFrame:
    df = hx003.prepare(panel, H_PV, extra_cols)
    return wf.lag_features(df, COUP_FEATS, COUP_LAG)


def pv_specs(extra_cols: list[str]) -> list[wf.ModelSpec]:
    base = tuple(hx003.TEN + hx003.added_features(extra_cols))
    return [wf.ModelSpec("climatology", "climatology", baseline=True),
            wf.ModelSpec("hx003_combined", "logit", base, baseline=True),
            wf.ModelSpec("hx003_plus_coups", "logit", base + tuple(COUP_FEATS))]


def run_pred(df, sp, h, last_origin):
    pred = wf.run(df, sp, h, FIRST_ORIGIN, last_origin, seed=SEED)
    return pred.merge(df[["unit", "t", "block"]], on=["unit", "t"], how="left")


def placebo(df, pred, sp_test: wf.ModelSpec, added: list[str], ref: str, h: int, last_origin: int, n: int) -> list[float]:
    """Onset skill of the test model vs `ref` after `added` columns are shuffled across countries
    within each year (each country's vector kept together)."""
    rng = np.random.default_rng(SEED + 11)
    m = pred["onset_case"].to_numpy(bool)
    y, r = pred["y"].to_numpy(float)[m], pred[ref].to_numpy()[m]
    spec = wf.ModelSpec("placebo", "logit", sp_test.features)
    out = []
    for _ in range(n):
        sh = df.copy()
        for _, idx in sh.groupby("t").groups.items():
            idx = np.asarray(idx)
            sh.loc[idx, added] = sh.loc[rng.permutation(idx), added].to_numpy()
        pp = wf.run(sh, [spec], h, FIRST_ORIGIN, last_origin, seed=SEED)
        p = pred[["unit", "t"]].merge(pp[["unit", "t", "placebo"]], on=["unit", "t"], how="left")["placebo"].to_numpy()[m]
        out.append(float(1 - np.mean((p - y) ** 2) / np.mean((r - y) ** 2)))
    return out


def analyse(pred: pd.DataFrame, sp: list[wf.ModelSpec], test: str, ref: str, splits, plc: list[float]) -> dict:
    rep = wf.evaluate(pred, sp, N_BOOT, SEED)
    on = pred["onset_case"].to_numpy(bool)
    sub = pred[on]
    y, p, r = sub["y"].to_numpy(float), sub[test].to_numpy(), sub[ref].to_numpy()
    units, blocks, regions = sub["unit"].to_numpy(), sub["block"].to_numpy(), sub["region"].to_numpy(dtype=object)
    t = sub["t"].to_numpy()
    y_all = pred["y"].to_numpy(float)
    return {
        "origins": [int(pred["t"].min()), int(pred["t"].max())], "n_all": int(len(pred)), "events_all": int(y_all.sum()),
        "n_onset": int(on.sum()), "events_onset": int(y.sum()),
        "scores_all": {s.name: {k: rep["all"][s.name].get(k) for k in ("n", "events", "brier", "auc", "mean_forecast", "base_rate", "log_loss")} for s in sp},
        "scores_onset": {s.name: {k: rep["onsets_only"][s.name].get(k) for k in ("n", "events", "brier", "auc", "mean_forecast", "base_rate", "log_loss")} for s in sp},
        "primary": wf.skill_vs(y, p, r, units, N_BOOT, SEED),
        "time_block": wf.block_skill(y, p, r, blocks, N_BOOT, SEED),
        "two_way": wf.twoway_skill(y, p, r, units, blocks, N_BOOT, SEED),
        "leave_one_region_out": wf.leave_one_group_out(y, p, r, regions, units, N_BOOT, SEED),
        "by_region": {g: wf.skill_vs(y[regions == g], p[regions == g], r[regions == g], units[regions == g], N_BOOT, SEED)
                      for g in sorted({x for x in regions if isinstance(x, str)}) if y[regions == g].sum()},
        "splits": {f"{a}-{b}": wf.skill_vs(y[(t >= a) & (t <= b)], p[(t >= a) & (t <= b)], r[(t >= a) & (t <= b)],
                                           units[(t >= a) & (t <= b)], N_BOOT, SEED) for a, b in splits},
        "thresholds_onset": {test: wf.threshold_table(y, p, (0.05, COUP_THRESHOLD, 0.2, 0.3)),
                             ref: wf.threshold_table(y, r, (0.05, COUP_THRESHOLD, 0.2, 0.3))},
        "false_alarms_matched_recall": wf.matched_recall_false_alarms(y, p, r, COUP_THRESHOLD),
        "calibration_all": hx003.calibration_rule(y_all, pred[test].to_numpy()),
        "calibration_onset": wf.calibration(y, p),
        "placebo": {"skills": plc, "max": max(plc) if plc else None},
    }


def verdict_coup(r: dict) -> dict:
    th = next(x for x in r["thresholds_onset"]["coup_combined"] if x["threshold"] == COUP_THRESHOLD)
    s = {"S1_country_ci_above_zero": r["primary"]["lo"] > 0,
         "S2_two_way_ci_above_zero": r["two_way"]["lo"] > 0,
         "S3_recall30_precision20_at_0.10": (th["recall"] or 0) >= 0.30 and (th["precision"] or 0) >= 0.20,
         "S4_gain_in_both_halves": all(v["skill"] > 0 for v in r["splits"].values()),
         "S5_calibration": r["calibration_all"]["passed"],
         "S6_positive_each_region_removed": bool(r["leave_one_region_out"]) and all(v["skill"] > 0 for v in r["leave_one_region_out"].values()),
         "S7_beats_every_placebo": r["placebo"]["max"] is not None and r["primary"]["skill"] > r["placebo"]["max"]}
    v = "FAILED" if not s["S1_country_ci_above_zero"] else "SUPPORTED-ROBUST" if all(s.values()) else "SUPPORTED-FRAGILE"
    return {"criteria": s, "verdict": v}


def verdict_pv(r: dict) -> dict:
    s = {"P1_country_ci_above_zero": r["primary"]["lo"] > 0,
         "P2_two_way_ci_above_zero": r["two_way"]["lo"] > 0,
         "P3_gain_in_both_halves": all(v["skill"] > 0 for v in r["splits"].values()),
         "P4_positive_each_region_removed": bool(r["leave_one_region_out"]) and all(v["skill"] > 0 for v in r["leave_one_region_out"].values()),
         "P5_beats_every_placebo": r["placebo"]["max"] is not None and r["primary"]["skill"] > r["placebo"]["max"]}
    v = "FAILED" if not s["P1_country_ci_above_zero"] else "SUPPORTED-ROBUST" if all(s.values()) else "SUPPORTED-FRAGILE"
    return {"criteria": s, "verdict": v}


def experiment(panel: pd.DataFrame, extra_cols: list[str], n_placebo: int = N_PLACEBO,
               last_coup_origin: int = CLINE_LAST - H_COUP, last_pv_origin: int | None = None) -> dict:
    res = {}
    # H1: new coup attempts
    sp = coup_specs(extra_cols)
    df = prepare_coup(panel, extra_cols, "coup")
    pred = run_pred(df, sp, H_COUP, last_coup_origin)
    plc = placebo(df, pred, sp[-1], coup_added(extra_cols), "recent_coup", H_COUP, last_coup_origin, n_placebo)
    res["H1_coup"] = analyse(pred, sp, "coup_combined", "recent_coup", SPLITS_COUP, plc)
    res["H1_coup"]["decision"] = verdict_coup(res["H1_coup"])
    # sensitivity: conspiracies counted as events (reported only)
    dfc = prepare_coup(panel, extra_cols, "with_consp")
    pc = run_pred(dfc, sp, H_COUP, last_coup_origin)
    on = pc["onset_case"].to_numpy(bool)
    res["H1_sensitivity_with_conspiracies"] = wf.skill_vs(pc["y"].to_numpy(float)[on], pc["coup_combined"].to_numpy()[on],
                                                         pc["recent_coup"].to_numpy()[on], pc["unit"].to_numpy()[on], N_BOOT, SEED)
    # H2: coup history added to HX003 for new intrastate conflict
    sp2 = pv_specs(extra_cols)
    df2 = prepare_pv(panel, extra_cols)
    last_pv = last_pv_origin if last_pv_origin is not None else int(df2["t"].max()) - H_PV
    last_pv = min(last_pv, CLINE_LAST)  # coup features exist only up to the Cline file's last year (+ lag)
    pred2 = run_pred(df2, sp2, H_PV, last_pv)
    plc2 = placebo(df2, pred2, sp2[-1], COUP_FEATS, "hx003_combined", H_PV, last_pv, n_placebo)
    res["H2_pv_with_coups"] = analyse(pred2, sp2, "hx003_plus_coups", "hx003_combined", SPLITS_PV, plc2)
    res["H2_pv_with_coups"]["decision"] = verdict_pv(res["H2_pv_with_coups"])
    return res


def main(out_dir: str) -> int:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    licence.require(inventory.load(), CORE_SOURCES, "commercial")
    coups, cm = load_cline()
    frames, meta = hx003._load(hx003.EXTRA_OWID)
    spells, acd, owid, mad, wdi, extra = frames
    meta["cline"] = cm
    manifest = out / "provenance.jsonl"
    provenance.append(manifest, provenance.Record("cline-coups", "https://databank.illinois.edu/datasets/IDB-8049473",
                                                  cm["sha256"], cm["bytes"], licence="CC BY 4.0", rows=cm["events"]))
    last = meta["acd"]["last_year"]
    panel = hx003.add_hx003_features(hx002.build(spells, acd, owid, mad, 1946, last), wdi, extra)
    panel, unmatched = add_coups(panel, coups)
    res = {"protocol_version": PROTOCOL_VERSION,
           "data": {"inputs": meta, "coup_country_years_not_in_panel": unmatched,
                    "coup_years_in_panel": int(panel["coup"].sum())},
           "results": experiment(panel, list(hx003.EXTRA_OWID))}
    (out / "hx004_results.json").write_text(json.dumps(res, indent=1, default=float))
    print("=====HX004 RESULTS JSON BEGIN=====")
    print(json.dumps(res, indent=1, default=float))
    print("=====HX004 RESULTS JSON END=====")
    return 0
