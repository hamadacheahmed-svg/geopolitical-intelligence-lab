"""HX001: does long conflict history (back to 1946) improve forecasts of intrastate armed
conflict, compared with a model that only remembers the last ten years?

Rules are frozen in docs/gil/history/HX001_PROTOCOL.md (v1.0). Changing anything that affects
results (data, features, models, origins, metrics, decision rules) needs a new protocol version.
Lab only: nothing is published and the production model is not touched.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from . import data, provenance, walkforward as wf

PROTOCOL_VERSION = "1.0"
ACD_VERSION = "26.1"
HORIZONS = (1, 5)
PRIMARY_HORIZON = 5
LAGS = (1, 0)             # 1 = primary (ACD for year T appears in mid T+1); 0 = sensitivity
FIRST_ORIGIN = 1960
LEAD_THRESHOLDS = (0.1, 0.3)
N_BOOT = 1000
SEED = 20261218
# Inputs of run 1 (GitHub Actions run 50317443761). Later runs report whether they used the same bytes.
RUN1_SHA256 = {"ucdp-prio-acd": "5f951743222964674a446e32a5a871077b29bd13349588d85fc59953d89c878a",
               "gw-statelist": "c9e559020492c246d2d7b60ac5b6fbd75ba1e681136be2212ed1444b0a28e067"}


def specs() -> list[wf.ModelSpec]:
    return [
        wf.ModelSpec("climatology", "climatology", baseline=True),
        wf.ModelSpec("persistence", "logit", ("intra",), baseline=True),
        wf.ModelSpec("short_logit", "logit", data.SHORT_FEATURES),
        wf.ModelSpec("long_logit", "logit", data.LONG_FEATURES),
        wf.ModelSpec("long_xgb", "xgb", data.LONG_FEATURES),
    ]


ACD_FEATURES = [f for f in data.LONG_FEATURES if f != "state_age"]


def prepare(panel: pd.DataFrame, h: int, lag: int) -> pd.DataFrame:
    df = panel.copy()
    df["y"] = wf.future_target(df, "intra", h)
    prev = df.groupby("unit")["intra"].shift(1)
    # evaluation subset, defined from the truth: no conflict in year T or T-1 (a state that
    # entered the system in year T counts as conflict-free in T-1)
    df["onset_case"] = ((df["intra"] == 0) & (prev.fillna(0) == 0)).astype(int)
    df = wf.lag_features(df, ACD_FEATURES, lag)
    return df


def onsets(panel: pd.DataFrame) -> pd.DataFrame:
    prev = panel.groupby("unit")["intra"].shift(1)
    m = (panel["intra"] == 1) & (prev == 0)
    return panel.loc[m, ["unit", "t"]].rename(columns={"t": "year"})


def h1_test(pred: pd.DataFrame) -> dict:
    m = pred["onset_case"].to_numpy(bool)
    y = pred["y"].to_numpy(float)[m]
    s = wf.skill_vs(y, pred["long_logit"].to_numpy()[m], pred["short_logit"].to_numpy()[m],
                    pred["unit"].to_numpy()[m], N_BOOT, SEED)
    verdict = "SUPPORTED" if s["lo"] > 0 else "CONTRADICTED" if s["hi"] < 0 else "INCONCLUSIVE"
    return {"skill_long_vs_short_onsets": s, "verdict": verdict, "n": int(m.sum()), "events": int(y.sum())}


def run_experiment(panel: pd.DataFrame, last_year: int, progress=print) -> dict:
    sp = specs()
    events = onsets(panel)
    out = {"protocol_version": PROTOCOL_VERSION, "runs": []}
    for lag in LAGS:
        for h in HORIZONS:
            df = prepare(panel, h, lag)
            pred = wf.run(df, sp, h, FIRST_ORIGIN, last_year - h, seed=SEED)
            rep = wf.evaluate(pred, sp, N_BOOT, SEED)
            res = {"horizon_years": h, "lag_years": lag, "primary": lag == 1 and h == PRIMARY_HORIZON,
                   "origins": [int(pred["t"].min()), int(pred["t"].max())], "report": rep,
                   "gate": {s.name: wf.gate(rep, s.name) for s in sp if not s.baseline},
                   "h1": h1_test(pred),
                   "lead_times": {s.name: [wf.lead_times(pred, s.name, events, h, th) for th in LEAD_THRESHOLDS]
                                  for s in sp}}
            out["runs"].append(res)
            progress(f"lag {lag}, h {h}: H1 {res['h1']['verdict']} "
                     f"(skill {res['h1']['skill_long_vs_short_onsets']['skill']:.4f}); "
                     f"gate passed: {[k for k, v in res['gate'].items() if v['passed']]}")
    return out


def main(out_dir: str) -> int:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    manifest = out / "provenance.jsonl"
    spells, gmeta = data.fetch_gw()
    provenance.append(manifest, provenance.Record("gw-statelist", gmeta["url"], gmeta["sha256"], gmeta["bytes"],
                                                  last_modified=gmeta["last_modified"], licence="To check",
                                                  parser="ewlab.history.data.parse_gw_states", rows=gmeta["rows"]))
    acd, ameta = data.fetch_acd(ACD_VERSION)
    provenance.append(manifest, provenance.Record("ucdp-prio-acd", ameta["url"], ameta["sha256"], ameta["bytes"],
                                                  version=ACD_VERSION, last_modified=ameta["last_modified"],
                                                  licence="CC BY 4.0", parser="ewlab.history.data.parse_acd",
                                                  rows=ameta["conflict_years"]))
    last = ameta["last_year"]
    backbone = data.state_years(spells, 1946, last)
    panel = data.build_panel(backbone, acd)
    unmatched = sorted(set(acd["gw"]) - set(backbone["gw"]))
    meta = {"gw": gmeta, "acd": ameta, "panel_rows": len(panel), "states": int(panel["unit"].nunique()),
            "years": [int(panel["t"].min()), int(panel["t"].max())],
            "intra_state_years": int(panel["intra"].sum()), "onsets": int(len(onsets(panel))),
            "acd_gw_codes_not_in_state_list": unmatched,
            "inputs_identical_to_run1": {"ucdp-prio-acd": ameta["sha256"] == RUN1_SHA256["ucdp-prio-acd"],
                                         "gw-statelist": gmeta["sha256"] == RUN1_SHA256["gw-statelist"]}}
    print(json.dumps(meta, indent=1))
    res = run_experiment(panel, last)
    res["data"] = meta
    (out / "hx001_results.json").write_text(json.dumps(res, indent=1, default=float))
    print("=====HX001 RESULTS JSON BEGIN=====")
    print(json.dumps(_summary(res), indent=1, default=float))
    print("=====HX001 RESULTS JSON END=====")
    return 0


def _summary(res: dict) -> dict:
    """Compact version for the job log (the full report is in hx001_results.json)."""
    rows = []
    for r in res["runs"]:
        a, o = r["report"]["all"], r["report"].get("onsets_only", {})
        rows.append({
            "h": r["horizon_years"], "lag": r["lag_years"], "primary": r["primary"], "origins": r["origins"],
            "best_baseline": r["report"]["best_baseline"],
            "all": {k: {x: v.get(x) for x in ("n", "events", "brier", "auc", "mean_forecast", "base_rate",
                                               "skill_vs_climatology", "skill_vs_best_baseline")} for k, v in a.items()},
            "onsets": {k: {x: v.get(x) for x in ("n", "events", "brier", "auc", "skill_vs_climatology",
                                                  "skill_vs_best_baseline")} for k, v in o.items()},
            "thresholds_onsets": {k: v["thresholds"] for k, v in o.items()},
            "gate": r["gate"], "h1": r["h1"], "lead_times": r["lead_times"],
            "by_region_brier": {g: {k: v["brier"] for k, v in m.items()} for g, m in r["report"].get("by_region", {}).items()},
            "by_period_brier": {g: {k: v["brier"] for k, v in m.items()} for g, m in r["report"]["by_period"].items()},
        })
    return {"protocol_version": res["protocol_version"], "data": res.get("data"), "runs": rows}
