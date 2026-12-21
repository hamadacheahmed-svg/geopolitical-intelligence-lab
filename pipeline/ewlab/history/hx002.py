"""HX002: do combined historical indicators (regimes, democratic decline, economic shocks)
improve forecasts in GIL's five coverage areas, compared with the ten-year conflict model of
HX001 and with baselines?

Core-data rule (Med, 18 Dec 2026): only sources whose licence allows commercial use are
dependencies. `licence.require(..., "commercial")` is checked before anything is downloaded.

Rules frozen in docs/gil/history/HX002_PROTOCOL.md (v1.0). Lab only: nothing is published.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from . import data, inventory, licence, provenance, walkforward as wf
from ..countries import gw_to_iso3

PROTOCOL_VERSION = "1.0.1"
CORE_SOURCES = ["ucdp-prio-acd", "vdem", "maddison"]
REFERENCE_LISTS = ["gw-statelist"]  # state membership facts; licence enquiry pending (see protocol)
FIRST_ORIGIN = 1960
N_BOOT = 1000
SEED = 20261218
LAGS = {"acd": 1, "vdem": 1, "maddison": 2}
ACD_COLS = list(data.SHORT_FEATURES)
VDEM_COLS = ["polyarchy", "libdem", "row", "d3_polyarchy", "row_change3"]
MAD_COLS = ["log_gdppc", "growth1", "growth3", "contractions3"]
# GW states that must not inherit their successor's ISO3 values
ISO_OVERRIDES = {265: "DDR", 680: "YMD", 817: "RVN"}


@dataclass(frozen=True)
class Target:
    id: str
    area: str
    label: str
    h: int
    recent: tuple[str, ...]      # inputs of the target's own recent-history baseline


TARGETS = [
    Target("PV-INTRA", "PV", "Intrastate armed conflict (ACD, >= 25 deaths) in the next 5 years", 5, ("intra",)),
    Target("IS-INTER", "IS", "Primary party to an interstate armed conflict (ACD) in the next 5 years", 5, ("inter",)),
    Target("EL-DECLINE", "EL", "Electoral democracy index falls by 0.10 or more within 3 years", 3, ("d3_polyarchy",)),
    Target("EC-SHOCK", "EC", "GDP per capita falls 5% or more in at least one of the next 3 years", 3, ("contractions3",)),
    Target("PI-TRANS", "PI", "Change of regime category (Regimes of the World) within 3 years", 3, ("row_change3",)),
]


def make_target(df: pd.DataFrame, tgt: Target) -> tuple[pd.Series, pd.Series]:
    """(y, onset_case). Both are computed from true values, never used as features."""
    g = df.groupby("unit")
    if tgt.id == "PV-INTRA":
        y = wf.future_target(df, "intra", tgt.h)
        onset = (df["intra"] == 0) & (g["intra"].shift(1).fillna(0) == 0)
    elif tgt.id == "IS-INTER":
        y = wf.future_target(df, "inter", tgt.h)
        onset = (df["inter"] == 0) & (g["inter"].shift(1).fillna(0) == 0)
    elif tgt.id == "EL-DECLINE":
        fut = g["polyarchy"].shift(-tgt.h)
        same = (g["t"].shift(-tgt.h) - df["t"]) == tgt.h
        y = ((fut - df["polyarchy"]) <= -0.10).astype(float).where(fut.notna() & df["polyarchy"].notna() & same)
        onset = ~(df["d3_polyarchy"] <= -0.10)
    elif tgt.id == "EC-SHOCK":
        y = wf.future_target(df, "contraction", tgt.h)
        onset = df["contractions3"].fillna(0) == 0
    elif tgt.id == "PI-TRANS":
        y = wf.future_target(df, "row_change", tgt.h)
        onset = df["row_change3"].fillna(0) == 0
    else:
        raise ValueError(tgt.id)
    return pd.Series(np.asarray(y, dtype=float), index=df.index), onset.astype(int)


def lag_all(df: pd.DataFrame) -> pd.DataFrame:
    out = wf.lag_features(df, ACD_COLS, LAGS["acd"])
    out = wf.lag_features(out, VDEM_COLS, LAGS["vdem"])
    return wf.lag_features(out, MAD_COLS, LAGS["maddison"])


def specs(tgt: Target) -> list[wf.ModelSpec]:
    combined = tuple(ACD_COLS) + tuple(VDEM_COLS) + tuple(MAD_COLS) + ("state_age",)
    return [
        wf.ModelSpec("climatology", "climatology", baseline=True),
        wf.ModelSpec("recent", "logit", tgt.recent, baseline=True),
        wf.ModelSpec("ten_year", "logit", tuple(ACD_COLS), baseline=True),
        wf.ModelSpec("combined_logit", "logit", combined),
        wf.ModelSpec("combined_xgb", "xgb", combined),
    ]


def hypothesis(rep: dict, key: str = "all") -> dict:
    r = rep[key].get("combined_logit", {})
    s = r.get("skill_vs_best_baseline")
    if not s:
        return {"verdict": "NOT TESTABLE"}
    verdict = "SUPPORTED" if s["lo"] > 0 else "CONTRADICTED" if s["hi"] < 0 else "INCONCLUSIVE"
    return {"best_baseline": rep["best_baseline"], **s, "verdict": verdict}


def era_scores(pred: pd.DataFrame, names: list[str]) -> dict:
    out = {}
    for label, m in (("1960-1989 (Cold War)", pred["t"] <= 1989), ("1990-2025", pred["t"] >= 1990)):
        sub = pred[m]
        if len(sub) and 0 < sub["y"].sum() < len(sub):
            out[label] = {n: wf.scores(sub["y"].to_numpy(float), sub[n].to_numpy()) for n in names}
    return out


def run_target(panel: pd.DataFrame, tgt: Target, last_year: int, progress=print) -> dict:
    df = panel.copy()
    df["y"], df["onset_case"] = make_target(df, tgt)
    df = lag_all(df)
    sp = specs(tgt)
    pred = wf.run(df, sp, tgt.h, FIRST_ORIGIN, last_year - tgt.h, seed=SEED)
    rep = wf.evaluate(pred, sp, N_BOOT, SEED)
    # onset events for lead time: first year of an event after a year without one
    ev = df[["unit", "t"]].copy()
    ev["e"] = {"PV-INTRA": df["intra"], "IS-INTER": df["inter"], "EC-SHOCK": df["contraction"],
               "PI-TRANS": df["row_change"], "EL-DECLINE": (df["d3_polyarchy"] <= -0.10).astype(float)}[tgt.id]
    prev = ev.groupby("unit")["e"].shift(1)
    onsets = ev[(ev["e"] == 1) & (prev == 0)][["unit", "t"]].rename(columns={"t": "year"})
    res = {"target": tgt.__dict__, "origins": [int(pred["t"].min()), int(pred["t"].max())],
           "n": int(len(pred)), "events": int(pred["y"].sum()), "report": rep,
           "h_all": hypothesis(rep, "all"), "h_onsets": hypothesis(rep, "onsets_only"),
           "gate": {s.name: wf.gate(rep, s.name) for s in sp if not s.baseline},
           "lead_times": {s.name: [wf.lead_times(pred, s.name, onsets, tgt.h, th) for th in (0.2, 0.4)] for s in sp},
           "eras": era_scores(pred, [s.name for s in sp])}
    progress(f"{tgt.id}: {res['n']} cases, {res['events']} events; all {res['h_all']['verdict']}, "
             f"onsets {res['h_onsets']['verdict']}; gate {[k for k, v in res['gate'].items() if v['passed']]}")
    return res


def pre1946_coverage(backbone: pd.DataFrame, owid: pd.DataFrame, mad: pd.DataFrame) -> list[dict]:
    """Share of existing states with data, by period. ACD has nothing before 1946."""
    b = backbone.copy()
    b["iso3"] = b["iso3"].astype(object)
    vd = set(zip(owid.dropna(subset=["polyarchy"])["iso3"], owid.dropna(subset=["polyarchy"])["year"]))
    gd = set(zip(mad.dropna(subset=["gdppc"])["iso3"], mad.dropna(subset=["gdppc"])["year"]))
    rows = []
    for lo, hi in ((1926, 1935), (1936, 1945), (1946, 1959), (1960, 1989), (1990, 2022)):
        s = b[(b["t"] >= lo) & (b["t"] <= hi)]
        keys = list(zip(s["iso3"], s["t"]))
        rows.append({"period": f"{lo}-{hi}", "state_years": len(s), "states_at_end": int((s["t"] == hi).sum()),
                     "with_vdem": round(sum(k in vd for k in keys) / len(keys), 3) if keys else None,
                     "with_maddison_gdppc": round(sum(k in gd for k in keys) / len(keys), 3) if keys else None,
                     "with_acd": 0.0 if hi < 1946 else 1.0})
    return rows


def long_training_test(panel_long: pd.DataFrame, last_year: int) -> dict:
    """Exploratory (protocol section 7): for the targets that do not need ACD (EL, EC, PI), does
    training on 1926-1945 as well improve forecasts for the same 1960+ origins? Models use
    V-Dem and Maddison indicators only."""
    out = {}
    feats = tuple(VDEM_COLS) + tuple(MAD_COLS) + ("state_age",)
    for tgt in [t for t in TARGETS if t.area in ("EL", "EC", "PI")]:
        df = panel_long.copy()
        df["y"], df["onset_case"] = make_target(df, tgt)
        df = wf.lag_features(df, VDEM_COLS, LAGS["vdem"])
        df = wf.lag_features(df, MAD_COLS, LAGS["maddison"])
        sp = [wf.ModelSpec("climatology", "climatology", baseline=True),
              wf.ModelSpec("hist_from_1946", "logit", feats)]
        p46 = wf.run(df[df["t"] >= 1946].copy(), sp, tgt.h, FIRST_ORIGIN, last_year - tgt.h, seed=SEED)
        p26 = wf.run(df, [wf.ModelSpec("hist_from_1926", "logit", feats)], tgt.h, FIRST_ORIGIN,
                     last_year - tgt.h, seed=SEED)
        m = p46.merge(p26[["unit", "t", "hist_from_1926"]], on=["unit", "t"])
        y = m["y"].to_numpy(float)
        out[tgt.id] = {"n": int(len(m)), "events": int(y.sum()),
                       "brier_from_1946": float(np.mean((m["hist_from_1946"] - y) ** 2)),
                       "brier_from_1926": float(np.mean((m["hist_from_1926"] - y) ** 2)),
                       "skill_1926_vs_1946": wf.skill_vs(y, m["hist_from_1926"].to_numpy(), m["hist_from_1946"].to_numpy(),
                                                         m["unit"].to_numpy(), N_BOOT, SEED)}
    return out


def build(spells: pd.DataFrame, acd: pd.DataFrame, owid: pd.DataFrame, mad: pd.DataFrame,
          first: int, last: int) -> pd.DataFrame:
    backbone = data.state_years(spells, first, last)
    iso = gw_to_iso3(backbone["gw"]).values
    backbone["iso3"] = [ISO_OVERRIDES.get(int(g), i) for g, i in zip(backbone["gw"], iso)]
    panel = data.build_panel(backbone, acd, data_first_year=first)
    if first < 1946:  # ACD does not exist before 1946: conflict values unknown, not zero
        for c in ("intra", "intra_war", "inter"):
            panel.loc[panel["t"] < 1946, c] = np.nan
    return data.add_indicators(panel, owid, mad)


def main(out_dir: str) -> int:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    src = inventory.load()
    licence.require(src, CORE_SOURCES, "commercial")  # fails loudly if a core source is not commercial-grade
    manifest = out / "provenance.jsonl"
    spells, gm = data.fetch_gw()
    acd, am = data.fetch_acd("26.1")
    owid, om = data.fetch_owid()
    mad, mm = data.fetch_maddison()
    for sid, m, lic in [("gw-statelist", gm, "To check"), ("ucdp-prio-acd", am, "CC BY 4.0"),
                        *[("vdem", x, "CC BY-SA 4.0 (via OWID, CC BY 4.0)") for x in om],
                        ("maddison", mm, "CC BY 4.0")]:
        provenance.append(manifest, provenance.Record(sid, m["url"], m["sha256"], m["bytes"], licence=lic,
                                                      rows=m.get("rows")))
    last = am["last_year"]
    panel = build(spells, acd, owid, mad, 1946, last)
    panel_long = build(spells, acd, owid, mad, 1926, last)
    for c in VDEM_COLS + MAD_COLS:  # an all-missing input means a parsing fault: stop, do not model
        if panel[c].isna().mean() > 0.5:
            raise ValueError(f"input {c} is more than 50% missing; check the source parser")
    meta = {"inputs": {"gw": gm, "acd": am, "owid": om, "maddison": mm},
            "panel_rows": len(panel), "states": int(panel["unit"].nunique()),
            "missing_share": {c: round(float(panel[c].isna().mean()), 3) for c in VDEM_COLS + MAD_COLS},
            "states_without_iso_match": sorted(int(g) for g in panel.loc[panel["polyarchy"].isna() & panel["gdppc"].isna(), "gw"].unique())}
    print(json.dumps(meta, indent=1, default=str))
    res = {"protocol_version": PROTOCOL_VERSION, "data": meta,
           "coverage_by_period": pre1946_coverage(panel_long[["gw", "t", "iso3"]], owid, mad),
           "targets": [run_target(panel, t, last) for t in TARGETS],
           "long_training": long_training_test(panel_long, last)}
    (out / "hx002_results.json").write_text(json.dumps(res, indent=1, default=float))
    print("=====HX002 RESULTS JSON BEGIN=====")
    print(json.dumps(summary(res), indent=1, default=float))
    print("=====HX002 RESULTS JSON END=====")
    return 0


def _brier_table(groups: dict) -> dict:
    """Brier and event count per group for the baselines and the test model (reporting only)."""
    names = ("climatology", "recent", "ten_year", "combined_logit")
    return {g: {"n": next(iter(m.values()))["n"], "events": next(iter(m.values()))["events"],
                **{k: m[k]["brier"] for k in names if k in m}} for g, m in groups.items() if m}


def summary(res: dict) -> dict:
    keep = ("n", "events", "brier", "auc", "mean_forecast", "base_rate", "skill_vs_climatology", "skill_vs_best_baseline")
    ts = []
    for r in res["targets"]:
        rep = r["report"]
        ts.append({"target": r["target"]["id"], "h": r["target"]["h"], "origins": r["origins"],
                   "best_baseline": rep["best_baseline"], "h_all": r["h_all"], "h_onsets": r["h_onsets"],
                   "all": {k: {x: v.get(x) for x in keep} for k, v in rep["all"].items()},
                   "onsets": {k: {x: v.get(x) for x in keep} for k, v in rep.get("onsets_only", {}).items()},
                   "thresholds_all": {k: v["thresholds"] for k, v in rep["all"].items() if k in ("recent", "ten_year", "combined_logit")},
                   "thresholds_onsets": {k: v["thresholds"] for k, v in rep.get("onsets_only", {}).items() if k in ("recent", "ten_year", "combined_logit")},
                   "gate": r["gate"], "lead_times": {k: v for k, v in r["lead_times"].items() if k in ("recent", "ten_year", "combined_logit")},
                   "eras_brier": {e: {k: v["brier"] for k, v in m.items()} for e, m in r["eras"].items()},
                   "calibration_combined": rep["calibration"]["combined_logit"],
                   "by_region_brier": _brier_table(rep.get("by_region", {})),
                   "by_decade_brier": _brier_table(rep.get("by_period", {}))})
    return {"protocol_version": res["protocol_version"], "data": res["data"], "coverage_by_period": res["coverage_by_period"],
            "targets": ts, "long_training": res["long_training"]}
