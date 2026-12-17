"""Forecast validation report: accuracy, calibration, false alarms and missed events.

    python -m ewlab validation [--snapshot DIR] [--json PATH]

Reads the rolling-origin backtest predictions (backtest-90d.csv, out-of-sample: each year is
predicted by a model trained only on earlier years) and, when they exist, the scored live
forecasts (archive/outcomes.csv). It writes nothing to the database and changes no forecast.

What it reports, for the model and the two baselines (climatology, conflict history):
  * Brier score and its decomposition (reliability, resolution, uncertainty; Murphy 1973)
  * calibration in ten bins, with Wilson 95% intervals on each observed rate
  * at each alert threshold (watch 30%, warning 60%): alerts issued, false alarms, missed
    events, precision, recall and false-alarm rate, overall and for ONSETS only
    (country-months with no state-based event in the previous 12 months), where an early
    warning system earns its keep
  * the same by test year, so a reader can see whether performance is stable.
"""

from __future__ import annotations

import csv
import math
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

from . import config

MODELS = {"p_xgb": "GIL model (XGBoost)", "p_logit": "Logistic regression", "p_history": "Conflict history baseline",
          "p_climatology": "Climatology baseline"}
BINS = 10


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return (0.0, 1.0)
    p = k / n
    den = 1 + z * z / n
    mid = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return (max(0.0, mid - half), min(1.0, mid + half))


def brier_decomposition(p: list[float], y: list[int], bins: int = BINS) -> dict:
    n = len(p)
    if n == 0:
        return {}
    base = sum(y) / n
    groups: dict[int, list[tuple[float, int]]] = defaultdict(list)
    for pi, yi in zip(p, y):
        groups[min(int(pi * bins), bins - 1)].append((pi, yi))
    rel = res = 0.0
    table = []
    for b in range(bins):
        g = groups.get(b, [])
        if not g:
            continue
        nk = len(g)
        fk = sum(x for x, _ in g) / nk
        ok = sum(v for _, v in g)
        ok_rate = ok / nk
        rel += nk * (fk - ok_rate) ** 2
        res += nk * (ok_rate - base) ** 2
        lo, hi = wilson(ok, nk)
        table.append({"bin_low": b / bins, "bin_high": (b + 1) / bins, "n": nk, "events": ok,
                      "mean_predicted": round(fk, 4), "observed_rate": round(ok_rate, 4),
                      "observed_low95": round(lo, 4), "observed_high95": round(hi, 4),
                      "within_interval": lo <= fk <= hi})
    brier = sum((pi - yi) ** 2 for pi, yi in zip(p, y)) / n
    return {"n": n, "events": sum(y), "base_rate": round(base, 5), "brier": round(brier, 5),
            "reliability": round(rel / n, 5), "resolution": round(res / n, 5),
            "uncertainty": round(base * (1 - base), 5),
            "brier_skill_vs_climatology": round(1 - brier / (base * (1 - base)), 4) if 0 < base < 1 else None,
            "calibration": table}


def threshold_table(p: list[float], y: list[int], threshold: float) -> dict:
    tp = sum(1 for a, b in zip(p, y) if a >= threshold and b == 1)
    fp = sum(1 for a, b in zip(p, y) if a >= threshold and b == 0)
    fn = sum(1 for a, b in zip(p, y) if a < threshold and b == 1)
    tn = sum(1 for a, b in zip(p, y) if a < threshold and b == 0)
    div = lambda a, b: round(a / b, 4) if b else None  # noqa: E731
    return {"threshold": threshold, "alerts": tp + fp, "hits": tp, "false_alarms": fp, "missed_events": fn,
            "correct_quiet": tn, "precision": div(tp, tp + fp), "recall": div(tp, tp + fn),
            "false_alarm_ratio": div(fp, tp + fp), "false_alarm_rate": div(fp, fp + tn)}


def load_backtest(path: Path) -> list[dict]:
    with path.open() as f:
        return [r for r in csv.DictReader(f)]


def evaluate(rows: list[dict], models: dict = MODELS) -> dict:
    present = [m for m in models if rows and m in rows[0]]
    y_all = [int(r["outcome"]) for r in rows]
    onset = [r["onset_subset"] in ("True", "true", "1") for r in rows]
    out: dict = {"models": {}}
    thresholds = config.ALERT_THRESHOLDS
    for m in present:
        p = [float(r[m]) for r in rows]
        po = [x for x, o in zip(p, onset) if o]
        yo = [x for x, o in zip(y_all, onset) if o]
        by_year = defaultdict(lambda: ([], []))
        for r, pi, yi in zip(rows, p, y_all):
            by_year[r["test_year"]][0].append(pi)
            by_year[r["test_year"]][1].append(yi)
        out["models"][m] = {
            "label": models[m],
            "all": brier_decomposition(p, y_all),
            "onsets": brier_decomposition(po, yo),
            "alerts": {lvl: threshold_table(p, y_all, t) for lvl, t in thresholds.items()},
            "alerts_onsets": {lvl: threshold_table(po, yo, t) for lvl, t in thresholds.items()},
            "by_year": {yr: {"brier": round(sum((a - b) ** 2 for a, b in zip(ps, ys)) / len(ps), 5), "n": len(ps),
                             "events": sum(ys), **{f"missed_{lvl}": threshold_table(ps, ys, t)["missed_events"]
                                                   for lvl, t in thresholds.items()},
                             **{f"false_alarms_{lvl}": threshold_table(ps, ys, t)["false_alarms"]
                                for lvl, t in thresholds.items()}}
                        for yr, (ps, ys) in sorted(by_year.items())},
        }
    out["n_rows"] = len(rows)
    out["n_onset_rows"] = sum(onset)
    out["test_years"] = sorted({r["test_year"] for r in rows})
    return out


def live_outcomes(path: Path) -> dict:
    """Scored live forecasts (archive/outcomes.csv), if the pipeline has written any yet."""
    if not path.exists():
        return {"status": "none", "message": "No live forecast has reached the end of its window yet."}
    with path.open() as f:
        rows = [r for r in csv.DictReader(f) if r.get("outcome") not in (None, "")]
    if not rows:
        return {"status": "none", "message": "No live forecast has been scored yet."}
    res = {}
    for h in sorted({r["horizon_days"] for r in rows}):
        sub = [r for r in rows if r["horizon_days"] == h]
        p = [float(r["probability"]) for r in sub]
        y = [int(float(r["outcome"])) for r in sub]
        res[h] = {**brier_decomposition(p, y),
                  "alerts": {lvl: threshold_table(p, y, t) for lvl, t in config.ALERT_THRESHOLDS.items()}}
    return {"status": "scored", "by_horizon": res}


def build(snapshot: Path) -> dict:
    bt = snapshot / "backtest-90d.csv"
    rep = {"generated_at": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
           "model_version": config.MODEL_VERSION, "horizon_days": config.PRIMARY_HORIZON_DAYS,
           "method": "Rolling-origin backtest: each test year predicted by models trained only on earlier years. "
                     "Onsets are country-months with no state-based event in the previous 12 months.",
           "thresholds": config.ALERT_THRESHOLDS}
    rep["backtest"] = evaluate(load_backtest(bt)) if bt.exists() else {"status": "missing"}
    rep["live"] = live_outcomes(snapshot / "archive" / "outcomes.csv")
    return rep


def markdown(rep: dict) -> str:
    b = rep["backtest"]
    if "models" not in b:
        return "No backtest file found.\n"
    L = [f"## Forecast validation ({rep['horizon_days']}-day horizon, model {rep['model_version']})", "",
         f"{b['n_rows']:,} out-of-sample country-months, test years {b['test_years'][0]}-{b['test_years'][-1]}; "
         f"{b['n_onset_rows']:,} of them are possible onsets.", "",
         "| Model | Brier (all) | Skill vs climatology | Brier (onsets) | Reliability | Resolution |", "|---|---|---|---|---|---|"]
    for m in b["models"].values():
        a, o = m["all"], m["onsets"]
        L.append(f"| {m['label']} | {a['brier']} | {a['brier_skill_vs_climatology']} | {o.get('brier')} | "
                 f"{a['reliability']} | {a['resolution']} |")
    L += ["", "### Alerts at each threshold (GIL model)", "",
          "| Level | Subset | Alerts | Hits | False alarms | Missed events | Precision | Recall |", "|---|---|---|---|---|---|---|---|"]
    gm = b["models"].get("p_xgb")
    if gm:
        for subset, key in (("all", "alerts"), ("onsets", "alerts_onsets")):
            for lvl, t in gm[key].items():
                L.append(f"| {lvl} ({int(t['threshold'] * 100)}%) | {subset} | {t['alerts']} | {t['hits']} | "
                         f"{t['false_alarms']} | {t['missed_events']} | {t['precision']} | {t['recall']} |")
        L += ["", "### Calibration (GIL model, all country-months)", "",
              "| Forecast band | n | Mean forecast | Observed (95% interval) | Inside interval |", "|---|---|---|---|---|"]
        for c in gm["all"]["calibration"]:
            L.append(f"| {c['bin_low']:.1f}-{c['bin_high']:.1f} | {c['n']} | {c['mean_predicted']} | "
                     f"{c['observed_rate']} ({c['observed_low95']}-{c['observed_high95']}) | {'yes' if c['within_interval'] else 'NO'} |")
    live = rep["live"]
    L += ["", f"Live forecasts: {live.get('message') or 'scored, see JSON'}"]
    return "\n".join(L) + "\n"
