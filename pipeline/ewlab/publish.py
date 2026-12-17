"""Forecast records, archive, live evaluation, alerts and the public snapshot."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from . import config
from .model import calibration, metrics
from .panel import FEATURE_LABELS, FEATURES

UNCERTAINTY_METHOD = ("10th-90th percentile of a country-cluster bootstrap of the training data "
                      f"({config.BOOTSTRAP_MEMBERS} refits); estimation uncertainty only")


def forecast_id(model_version: str, days: int, iso3: str, cutoff: str) -> str:
    return f"{model_version}|{config.TARGET_ID}|{days}d|{iso3}|{cutoff}"


def forecast_records(fc: pd.DataFrame, cutoff: pd.Timestamp, run_date: str, run_id: str,
                     validated: dict[int, dict]) -> pd.DataFrame:
    cm = pd.Period(cutoff, "M")
    rows = []
    for r in fc.itertuples(index=False):
        h = config.HORIZONS[r.horizon_days]
        v = validated.get(r.horizon_days, {})
        rows.append({
            "forecast_id": forecast_id(config.MODEL_VERSION, r.horizon_days, r.iso3, cutoff.date().isoformat()),
            "iso3": r.iso3, "forecast_date": run_date, "data_cutoff": cutoff.date().isoformat(),
            "horizon_days": int(r.horizon_days),
            "window_start": (cm + 1).to_timestamp().date().isoformat(),
            "window_end": ((cm + h).to_timestamp() + pd.offsets.MonthEnd(0)).date().isoformat(),
            "target_id": config.TARGET_ID,
            "probability": round(float(r.probability), 4),
            "p10": None if pd.isna(r.p10) else round(float(r.p10), 4),
            "p90": None if pd.isna(r.p90) else round(float(r.p90), 4),
            "uncertainty_method": UNCERTAINTY_METHOD,
            "model_version": config.MODEL_VERSION, "model": r.model,
            "validation": (f"Rolling-origin {v.get('test_years', [None])[0]}-{v.get('test_years', [None])[-1]}: "
                           f"Brier {v['pooled'][r.model]['brier']:.4f}") if v else "not validated",
            "evaluation_status": "pending", "outcome": None, "resolved_at": None, "run_id": run_id,
        })
    return pd.DataFrame(rows)


def archive_path(cutoff: pd.Timestamp) -> Path:
    return config.SNAPSHOT_DIR / "archive" / f"forecasts-{cutoff:%Y-%m}.csv"


def write_archive(fcr: pd.DataFrame, cutoff: pd.Timestamp) -> None:
    p = archive_path(cutoff)
    p.parent.mkdir(parents=True, exist_ok=True)
    fcr.drop(columns=["uncertainty_method"]).to_csv(p, index=False)  # same cutoff -> same file: idempotent


def live_evaluation(panel: pd.DataFrame, cutoff: pd.Timestamp) -> tuple[pd.DataFrame, dict]:
    """Score archived forecasts whose outcome window has closed."""
    files = sorted((config.SNAPSHOT_DIR / "archive").glob("forecasts-*.csv"))
    if not files:
        return pd.DataFrame(), {}
    arch = pd.concat([pd.read_csv(f) for f in files], ignore_index=True).drop_duplicates("forecast_id", keep="last")
    cm = pd.Period(cutoff, "M")
    arch["resolved_at"] = arch["resolved_at"].astype(object)
    arch["evaluation_status"] = arch["evaluation_status"].astype(object)
    arch["outcome"] = pd.to_numeric(arch["outcome"], errors="coerce")
    arch["window_end_m"] = pd.to_datetime(arch["window_end"]).dt.to_period("M")
    done = arch["window_end_m"] <= cm
    lookup = panel.set_index(["iso3", "month"])
    outcomes = []
    for r in arch[done].itertuples():
        col = f"y_{int(r.horizon_days)}"
        key = (r.iso3, pd.Period(r.data_cutoff, "M"))
        outcomes.append(lookup[col].get(key, np.nan) if key in lookup.index else np.nan)
    arch.loc[done, "outcome"] = outcomes
    arch.loc[done & arch["outcome"].notna(), "evaluation_status"] = "resolved"
    arch.loc[done & arch["outcome"].notna(), "resolved_at"] = cutoff.date().isoformat()
    summary = {}
    res = arch[arch["evaluation_status"] == "resolved"]
    for days, g in res.groupby("horizon_days"):
        if len(g) >= 20:
            summary[int(days)] = {"metrics": metrics(g["outcome"].values, g["probability"].values),
                                  "calibration": calibration(g["outcome"].values, g["probability"].values),
                                  "cutoffs": sorted(g["data_cutoff"].unique().tolist())}
    return arch.drop(columns=["window_end_m"]), summary


def write_alert_snapshot(alert_rows: list[dict], cutoff: pd.Timestamp, run_date: str, run_id: str) -> Path:
    """Keep every issued alert permanently in archive/alerts-<cutoff>.json.

    An alert, once issued, is never rewritten: a later run for the same data cutoff only adds alerts whose id is
    new. Each entry records when it was first issued and by which run, so rounds can be compared over time.
    """
    path = config.SNAPSHOT_DIR / "archive" / f"alerts-{cutoff.date().isoformat()}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    kept = json.loads(path.read_text()) if path.exists() else []
    seen = {a["alert_id"] for a in kept}
    for a in sanitize(alert_rows):
        if a["alert_id"] not in seen:
            kept.append({**a, "issued_at": run_date, "run_id": run_id})
            seen.add(a["alert_id"])
    path.write_text(json.dumps(kept, ensure_ascii=False, indent=0, allow_nan=False))
    return path


OUTCOME_COLUMNS = ["forecast_id", "iso3", "data_cutoff", "horizon_days", "window_start", "window_end",
                   "probability", "outcome", "persistence", "resolved_at", "model_version"]


def write_outcomes(archive: pd.DataFrame, panel: pd.DataFrame) -> Path:
    """Every archived forecast whose window has closed, with its observed outcome (archive/outcomes.csv).

    "persistence" is a reference forecast available at the same cutoff: 1 if the country had any state-based
    event in the 12 months to the cutoff, else 0. Outcomes use the UCDP data available at scoring time
    (GED final releases plus Candidate events), so recent outcomes are provisional until UCDP's final release.
    """
    path = config.SNAPSHOT_DIR / "archive" / "outcomes.csv"
    path.parent.mkdir(parents=True, exist_ok=True)
    res = archive[archive["evaluation_status"] == "resolved"].copy() if not archive.empty else pd.DataFrame()
    if res.empty:
        pd.DataFrame(columns=OUTCOME_COLUMNS).to_csv(path, index=False)
        return path
    look = panel.set_index(["iso3", "month"])["sb_any_12"]
    keys = list(zip(res["iso3"], pd.to_datetime(res["data_cutoff"]).dt.to_period("M")))
    res["persistence"] = [int(look.get(k, np.nan)) if k in look.index else pd.NA for k in keys]
    res["outcome"] = res["outcome"].astype(int)
    res.sort_values(["data_cutoff", "horizon_days", "iso3"])[OUTCOME_COLUMNS].to_csv(path, index=False)
    return path


def fmt_p(p: float) -> str:
    """Percentages as shown to readers: never a misleading 0% or 100%."""
    return "<1%" if p < 0.005 else ">99%" if p > 0.995 else f"{p:.0%}"


def alerts(fcr: pd.DataFrame, panel: pd.DataFrame, cutoff: pd.Timestamp, names: dict) -> list[dict]:
    out = []
    cm = pd.Period(cutoff, "M")
    p90 = fcr[fcr["horizon_days"] == config.PRIMARY_HORIZON_DAYS].set_index("iso3")
    prev_file = config.SNAPSHOT_DIR / "archive" / f"forecasts-{(cm - 1).to_timestamp():%Y-%m}.csv"
    prev = None
    if prev_file.exists():
        pf = pd.read_csv(prev_file)
        prev = pf[pf["horizon_days"] == config.PRIMARY_HORIZON_DAYS].set_index("iso3")["probability"]
    for iso3, r in p90.iterrows():
        level = ("warning" if r.probability >= config.ALERT_THRESHOLDS["warning"]
                 else "watch" if r.probability >= config.ALERT_THRESHOLDS["watch"] else None)
        if level:
            out.append({"alert_id": f"level|{iso3}|{cutoff.date()}", "iso3": iso3, "kind": "forecast_level",
                        "level": level, "basis": "statistical forecast", "data_cutoff": cutoff.date().isoformat(),
                        "message": f"{names.get(iso3, iso3)}: {fmt_p(r.probability)} probability of at least one "
                                   f"state-based armed-conflict event in the next 90 days "
                                   f"(80% interval {fmt_p(r.p10)} to {fmt_p(r.p90)}).",
                        "evidence": {"probability": r.probability, "p10": r.p10, "p90": r.p90}})
        if prev is not None and iso3 in prev.index and r.probability - prev[iso3] >= 0.15:
            out.append({"alert_id": f"change|{iso3}|{cutoff.date()}", "iso3": iso3, "kind": "forecast_change",
                        "level": "watch", "basis": "statistical forecast", "data_cutoff": cutoff.date().isoformat(),
                        "message": f"{names.get(iso3, iso3)}: 90-day probability rose from {fmt_p(prev[iso3])} to "
                                   f"{fmt_p(r.probability)} since the previous month's forecast.",
                        "evidence": {"previous": float(prev[iso3]), "current": r.probability}})
    now = panel[panel["month"] == cm].set_index("iso3")
    for iso3, r in now.iterrows():
        if r.sb_n > 0 and r.sb_months_since == 0:
            hist = panel[(panel["iso3"] == iso3) & (panel["month"] < cm) & (panel["month"] >= cm - 12)]
            if hist["sb_n"].sum() == 0:
                out.append({"alert_id": f"onset|{iso3}|{cutoff.date()}", "iso3": iso3, "kind": "observed_onset",
                            "level": "warning", "basis": "observed event", "data_cutoff": cutoff.date().isoformat(),
                            "message": f"{names.get(iso3, iso3)}: UCDP recorded {int(r.sb_n)} state-based event(s) in "
                                       f"{cm} after 12 months without any.",
                            "evidence": {"events": int(r.sb_n), "fatalities_best": float(r.sb_f)}})
    return out


def sanitize(o):
    """Make an object JSON-safe: NaN/inf -> null, numpy and pandas scalars -> Python."""
    if isinstance(o, dict):
        return {str(k): sanitize(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [sanitize(v) for v in o]
    if isinstance(o, (np.bool_, bool)):
        return bool(o)
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (float, np.floating)):
        return None if not np.isfinite(o) else float(o)
    if o is None or o is pd.NaT:
        return None
    if isinstance(o, (pd.Timestamp, pd.Period)):
        return str(o)
    return o


def _json(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(sanitize(obj), ensure_ascii=False, separators=(",", ":"), default=str, allow_nan=False))


def _nan_none(x):
    return None if x is None or (isinstance(x, float) and np.isnan(x)) else x


def snapshot(*, meta: dict, countries: pd.DataFrame, panel: pd.DataFrame, fcr: pd.DataFrame,
             evaluation: dict, live: dict, alert_rows: list, events_recent: pd.DataFrame,
             gdelt: pd.DataFrame | None, news: pd.DataFrame | None, acled: pd.DataFrame | None,
             views: pd.DataFrame | None, sources: list, runs: list, importance: list) -> None:
    d = config.SNAPSHOT_DIR
    cm = pd.Period(meta["data_cutoff"], "M")
    latest = panel[panel["month"] == cm].set_index("iso3")
    gd = None
    if gdelt is not None and not gdelt.empty:
        gd = gdelt.groupby("iso3")[["events_total", "material_conflict", "violent_events"]].sum()
    rows = []
    for c in countries.itertuples():
        f = fcr[fcr["iso3"] == c.iso3].set_index("horizon_days")
        lr = latest.loc[c.iso3] if c.iso3 in latest.index else None
        ind = {}
        if lr is not None:
            ind = {k: _nan_none(round(float(lr[k]), 4)) for k in FEATURES}
            ind["sb_events_12_raw"] = int(round(np.expm1(lr["sb_events_12"])))
            ind["sb_fat_12_raw"] = int(round(np.expm1(lr["sb_fat_12"])))
        rows.append({
            "iso3": c.iso3, "name": c.name, "region": c.wb_region, "income": c.income_group,
            "forecasts": {str(h): {"p": f.loc[h, "probability"], "p10": f.loc[h, "p10"], "p90": f.loc[h, "p90"],
                                   "window_end": f.loc[h, "window_end"], "model": f.loc[h, "model"]}
                          for h in f.index},
            "indicators": ind,
            "gdelt": None if gd is None or c.iso3 not in gd.index else {k: int(v) for k, v in gd.loc[c.iso3].items()},
        })
    _json(d / "meta.json", meta)
    _json(d / "forecasts.json", {"data_cutoff": meta["data_cutoff"], "model_version": config.MODEL_VERSION,
                                 "target_definition": config.TARGET_DEFINITION, "feature_labels": FEATURE_LABELS,
                                 "uncertainty_method": UNCERTAINTY_METHOD, "countries": rows})
    # Monthly state-based history, last 15 years, only for countries with any event.
    h = panel[panel["month"] >= cm - 179]
    hist = {}
    for iso3, g in h.groupby("iso3"):
        if g["sb_n"].sum() + g["ns_n"].sum() + g["os_n"].sum() == 0:
            continue
        hist[iso3] = {"sb_n": g["sb_n"].astype(int).tolist(), "sb_f": g["sb_f"].astype(int).tolist(),
                      "ns_n": g["ns_n"].astype(int).tolist(), "os_n": g["os_n"].astype(int).tolist()}
    _json(d / "history.json", {"months": [str(m) for m in sorted(h["month"].unique())], "countries": hist,
                               "note": "UCDP GED counts by month of date_start; best-estimate fatalities."})
    _json(d / "evaluation.json", {"rolling_origin": evaluation, "live": live, "importance": importance,
                                  "feature_labels": FEATURE_LABELS})
    _json(d / "alerts.json", alert_rows)
    ev = events_recent.copy()
    for c in ("date_start", "date_end"):
        ev[c] = ev[c].dt.date.astype(str)
    _json(d / "events-recent.json", ev.to_dict("records"))
    _json(d / "monitoring.json", {
        "gdelt": None if gdelt is None else gdelt.to_dict("records"),
        "news": None if news is None or news.empty else news.assign(seen_at=news["seen_at"].astype(str)).to_dict("records"),
        "acled": None if acled is None else acled.to_dict("records"),
        "views": None if views is None else views.head(5000).to_dict("records"),
    })
    _json(d / "sources.json", {"catalog": sources, "runs": runs})


def write_backtest(rows: list[pd.DataFrame], days: int) -> Path | None:
    """Every out-of-sample backtest prediction for one horizon, as a CSV that can be opened in
    pandas or a spreadsheet to inspect individual hits, misses and false alarms."""
    if not rows:
        return None
    path = config.SNAPSHOT_DIR / f"backtest-{days}d.csv"
    path.parent.mkdir(parents=True, exist_ok=True)
    pd.concat(rows, ignore_index=True).to_csv(path, index=False)
    return path
