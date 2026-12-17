"""Data-quality checks on the public snapshot (data/early-warning).

    python -m ewlab qc [--snapshot DIR] [--json PATH]

Read-only. Each check has an id, a level and a plain-language result:

    error    the snapshot must not be published as it is (exit code 1)
    warning  publishable, but a person should look (known issues are warnings, not errors)
    ok       passed

The checks look for the faults that have actually occurred in this project or would mislead
a reader: stale data, missing countries or horizons, impossible probabilities, alerts missing
from the permanent archive, failed sources hidden behind a green run, and model-version drift.
"""

from __future__ import annotations

import csv
import json
from dataclasses import asdict, dataclass
from datetime import date, datetime, timezone
from pathlib import Path

from . import config

MAX_CUTOFF_AGE_DAYS = 75  # UCDP Candidate data arrive about a month after the month ends
MAX_RUN_AGE_DAYS = 9  # weekly run plus two days' grace
HORIZONS = [str(d) for d in config.HORIZONS]
REQUIRED_FILES = ["meta.json", "forecasts.json", "alerts.json", "sources.json", "evaluation.json"]


@dataclass
class Result:
    id: str
    level: str  # ok | warning | error
    message: str
    count: int | None = None


def _load(p: Path):
    return json.loads(p.read_text())


def _alert_level(p: float) -> str | None:
    t = config.ALERT_THRESHOLDS
    return "warning" if p >= t["warning"] else "watch" if p >= t["watch"] else None


def check_snapshot(d: Path, today: date | None = None) -> list[Result]:
    today = today or datetime.now(timezone.utc).date()
    out: list[Result] = []
    missing = [f for f in REQUIRED_FILES if not (d / f).exists()]
    if missing:
        return [Result("files", "error", f"Missing snapshot files: {', '.join(missing)}")]
    meta, fc, alerts, sources = (_load(d / f) for f in ("meta.json", "forecasts.json", "alerts.json", "sources.json"))

    # 1. Model version: production must stay on the approved version.
    mv = meta.get("model_version")
    out.append(Result("model-version", "ok" if mv == config.MODEL_VERSION else "error",
                      f"Snapshot model {mv}; pipeline configured for {config.MODEL_VERSION}."))

    # 2. Freshness.
    cutoff = date.fromisoformat(meta["data_cutoff"])
    age = (today - cutoff).days
    out.append(Result("cutoff-age", "ok" if age <= MAX_CUTOFF_AGE_DAYS else "warning",
                      f"Data cutoff {cutoff} is {age} days old (limit {MAX_CUTOFF_AGE_DAYS}).", age))
    gen = datetime.fromisoformat(meta["generated_at"]).date()
    rage = (today - gen).days
    out.append(Result("run-age", "ok" if rage <= MAX_RUN_AGE_DAYS else "warning",
                      f"Last run {gen}, {rage} days ago (limit {MAX_RUN_AGE_DAYS}).", rage))

    # 3. Countries and horizons.
    countries = fc.get("countries", [])
    n_universe = next((r["rows_valid"] for r in sources.get("runs", []) if r["source_id"] == "worldbank-countries"), None)
    level = "ok" if countries and (n_universe is None or len(countries) == n_universe) else "error"
    out.append(Result("country-count", level, f"{len(countries)} countries with forecasts; country list has {n_universe}.",
                      len(countries)))
    gaps, bad, outside, inversions, inv_big = [], [], [], [], []
    for c in countries:
        f = c.get("forecasts", {})
        for h in HORIZONS:
            x = f.get(h)
            if not x or x.get("p") is None:
                gaps.append(f"{c['iso3']}/{h}d")
                continue
            p, lo, hi = x["p"], x.get("p10"), x.get("p90")
            if not 0 <= p <= 1 or (lo is not None and hi is not None and not 0 <= lo <= hi <= 1):
                bad.append(f"{c['iso3']}/{h}d")
            elif lo is not None and hi is not None and not lo - 1e-9 <= p <= hi + 1e-9:
                outside.append(f"{c['iso3']}/{h}d")
        if f.get("90") and f.get("180") and f["180"]["p"] + 1e-9 < f["90"]["p"]:
            inversions.append(c["iso3"])
            if f["90"]["p"] - f["180"]["p"] >= 0.05:
                inv_big.append(c["iso3"])
    out.append(Result("horizons-complete", "error" if gaps else "ok",
                      f"Missing forecasts: {', '.join(gaps[:20])}" if gaps else "Every country has 30, 90 and 180-day forecasts.",
                      len(gaps)))
    out.append(Result("probability-range", "error" if bad else "ok",
                      f"Impossible probabilities or intervals: {', '.join(bad[:20])}" if bad else "All probabilities and intervals lie in [0, 1].",
                      len(bad)))
    out.append(Result("point-in-interval", "warning" if outside else "ok",
                      f"{len(outside)} point forecasts lie outside their own 80% interval (known issue; see the audit)."
                      if outside else "Every point forecast lies inside its interval.", len(outside)))
    out.append(Result("horizon-coherence", "warning" if inversions else "ok",
                      f"{len(inversions)} countries have a lower 180-day than 90-day probability; {len(inv_big)} by 5 points "
                      "or more (known 180-day fault, disclosed on the site; correction awaits approval)."
                      if inversions else "180-day probabilities are never below 90-day ones.", len(inversions)))

    # 4. Alerts: consistent with thresholds, and all in the permanent archive.
    by_iso = {c["iso3"]: c for c in countries}
    wrong = []
    for a in alerts:
        if a.get("kind") != "forecast_level":
            continue
        c = by_iso.get(a["iso3"])
        p = c and c["forecasts"].get(str(config.PRIMARY_HORIZON_DAYS), {}).get("p")
        if p is None or _alert_level(p) != a["level"]:
            wrong.append(a["iso3"])
    expected = {i for i, c in by_iso.items()
                if _alert_level(c["forecasts"].get(str(config.PRIMARY_HORIZON_DAYS), {}).get("p") or 0)}
    issued = {a["iso3"] for a in alerts if a.get("kind") == "forecast_level"}
    missing_alerts = sorted(expected - issued)
    out.append(Result("alert-thresholds", "error" if wrong or missing_alerts else "ok",
                      (f"Alert level does not match the 90-day forecast for: {', '.join(wrong)}. " if wrong else "")
                      + (f"Forecast above a threshold but no alert: {', '.join(missing_alerts)}." if missing_alerts else "")
                      or f"{len(issued)} forecast alerts match the thresholds {config.ALERT_THRESHOLDS}.",
                      len(wrong) + len(missing_alerts)))
    arch = d / "archive" / f"alerts-{meta['data_cutoff']}.json"
    if not arch.exists():
        out.append(Result("alert-archive", "error", f"No permanent archive file {arch.name} for this round."))
    else:
        archived = {a["alert_id"] for a in _load(arch)}
        not_archived = [a["alert_id"] for a in alerts if a["alert_id"] not in archived]
        out.append(Result("alert-archive", "error" if not_archived else "ok",
                          f"Alerts not in the archive: {', '.join(not_archived[:10])}" if not_archived
                          else f"All {len(alerts)} alerts are in {arch.name}.", len(not_archived)))
    fc_arch = d / "archive" / f"forecasts-{meta['data_cutoff'][:7]}.csv"
    if fc_arch.exists():
        with fc_arch.open() as f:
            ids = {r["forecast_id"] for r in csv.DictReader(f) if r.get("model_version") == mv}
        expect = len(countries) * len(HORIZONS)
        out.append(Result("forecast-archive", "ok" if len(ids) >= expect else "error",
                          f"{len(ids)} forecasts archived in {fc_arch.name} (expected at least {expect}).", len(ids)))
    else:
        out.append(Result("forecast-archive", "error", f"No forecast archive {fc_arch.name}."))

    # 5. Sources: a failed source must be visible, never hidden behind a green run.
    for r in sources.get("runs", []):
        sid, st = r["source_id"], r["status"]
        if st in ("success", "skipped"):
            continue
        required = sid in ("ucdp-ged", "worldbank-countries", "worldbank-wdi")
        lvl = "error" if required and st == "failed" else "warning"
        if sid == "supabase-publish" and st == "failed":
            lvl = "error"
        msg = ((r.get("message") or "").splitlines() or [""])[0][:200]
        out.append(Result(f"source:{sid}", lvl, f"{sid} {st}. {msg}"))
    ucdp = next((r for r in sources.get("runs", []) if r["source_id"] == "ucdp-ged"), None)
    if ucdp and ucdp.get("coverage_end") != meta["data_cutoff"]:
        out.append(Result("cutoff-matches-ucdp", "error",
                          f"Cutoff {meta['data_cutoff']} differs from UCDP coverage end {ucdp.get('coverage_end')}."))
    return out


def report(results: list[Result]) -> dict:
    return {
        "checked_at": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        "ok": not any(r.level == "error" for r in results),
        "errors": sum(r.level == "error" for r in results),
        "warnings": sum(r.level == "warning" for r in results),
        "results": [asdict(r) for r in results],
    }


def markdown(rep: dict) -> str:
    lines = [f"## Snapshot quality checks, {rep['checked_at']}", "",
             f"**{rep['errors']} errors, {rep['warnings']} warnings.**", "", "| Check | Result | Detail |", "|---|---|---|"]
    for r in rep["results"]:
        lines.append(f"| {r['id']} | {r['level'].upper()} | {r['message']} |")
    return "\n".join(lines) + "\n"
