"""Preservation of historical forecast records (Phase 3).

`geolab archive-forecasts` reads Version 2's forecast and evaluation tables from Supabase with the
read-only key and stores each pull as an append-only, checksummed file under
workspace/evidence/forecast-archive/. Each new pull is compared with the previous one.

A forecast, once issued, should never change except to be resolved (outcome and resolved_at
filled in). Any other change to an existing forecast_id, or a forecast that disappears, is
flagged as an integrity finding. This gives Med an independent audit trail that production
history has not been rewritten, without ever writing to production.
"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from .sources.supabase_ro import SupabaseReadOnly

TABLES = {"ew_forecasts": "forecast_id", "ew_evaluations": None, "ew_model_versions": "model_version"}
# Fields allowed to change after a forecast is issued (resolution only).
MUTABLE_FORECAST_FIELDS = {"evaluation_status", "outcome", "resolved_at"}
IMMUTABLE_FORECAST_FIELDS = ("iso3", "forecast_date", "data_cutoff", "horizon_days", "window_start", "window_end",
                             "target_id", "probability", "p10", "p90", "model_version", "model", "uncertainty_method")


def _canonical(df: pd.DataFrame, key: str | None) -> pd.DataFrame:
    df = df.copy()
    for c in df.columns:
        if df[c].map(lambda v: isinstance(v, (dict, list))).any():
            df[c] = df[c].map(lambda v: json.dumps(v, sort_keys=True))
    sort_cols = [key] if key and key in df.columns else list(df.columns)
    return df.sort_values(sort_cols).reset_index(drop=True)


def pull(sb: SupabaseReadOnly, folder: Path) -> dict:
    folder.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    record = {"pulled_at": stamp, "tables": {}}
    for table, key in TABLES.items():
        df = _canonical(sb.select(table, {"select": "*"}), key)
        data = df.to_csv(index=False, lineterminator="\n").encode("utf-8")
        digest = hashlib.sha256(data).hexdigest()
        target = folder / table / f"{stamp}-{digest[:12]}.csv"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        target.chmod(0o444)
        # Path relative to the archive folder, so the archive can move between machines.
        record["tables"][table] = {"file": f"{table}/{target.name}", "rows": len(df), "sha256": digest}
    with open(folder / "pulls.jsonl", "a", encoding="utf-8") as fh:
        fh.write(json.dumps(record) + "\n")
    return record


def previous_pulls(folder: Path) -> list[dict]:
    path = folder / "pulls.jsonl"
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def table_file(folder: Path, pull_record: dict, table: str) -> Path:
    """Locate a pulled table file; older pulls stored absolute paths."""
    p = Path(pull_record["tables"][table]["file"])
    if p.is_absolute() and p.exists():
        return p
    return folder / table / p.name


def compare_forecasts(old: pd.DataFrame, new: pd.DataFrame) -> dict:
    """Integrity check between two pulls of ew_forecasts."""
    old_i, new_i = old.set_index("forecast_id"), new.set_index("forecast_id")
    removed = sorted(set(old_i.index) - set(new_i.index))
    added = sorted(set(new_i.index) - set(old_i.index))
    common = sorted(set(old_i.index) & set(new_i.index))
    altered, resolved, bad_resolution = [], [], []
    for fid in common:
        a, b = old_i.loc[fid], new_i.loc[fid]
        changed = [c for c in IMMUTABLE_FORECAST_FIELDS
                   if c in a.index and c in b.index and not (pd.isna(a[c]) and pd.isna(b[c])) and str(a[c]) != str(b[c])]
        if changed:
            altered.append({"forecast_id": fid, "fields": changed})
        if str(a.get("evaluation_status")) != str(b.get("evaluation_status")):
            if a.get("evaluation_status") == "pending" and b.get("evaluation_status") == "resolved":
                resolved.append(fid)
            else:
                bad_resolution.append({"forecast_id": fid, "from": a.get("evaluation_status"),
                                       "to": b.get("evaluation_status")})
        elif a.get("evaluation_status") == "resolved" and str(a.get("outcome")) != str(b.get("outcome")):
            bad_resolution.append({"forecast_id": fid, "outcome_changed": [a.get("outcome"), b.get("outcome")]})
    return {"added": len(added), "removed": removed, "altered": altered, "newly_resolved": len(resolved),
            "invalid_resolution_changes": bad_resolution,
            "integrity_ok": not removed and not altered and not bad_resolution}


def archive_and_check(sb: SupabaseReadOnly, folder: Path) -> dict:
    history = previous_pulls(folder)
    record = pull(sb, folder)
    result = {"pull": record, "compared_with": None, "check": None}
    if history:
        prev = history[-1]
        old = pd.read_csv(table_file(folder, prev, "ew_forecasts"))
        new = pd.read_csv(table_file(folder, record, "ew_forecasts"))
        result["compared_with"] = prev["pulled_at"]
        result["check"] = compare_forecasts(old, new)
    report = folder / "integrity-log.jsonl"
    with open(report, "a", encoding="utf-8") as fh:
        fh.write(json.dumps({"pulled_at": record["pulled_at"], "compared_with": result["compared_with"],
                             "check": result["check"]}, default=str) + "\n")
    return result
