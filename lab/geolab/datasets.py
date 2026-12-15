"""Frozen experimental datasets: written once, named by content hash, never overwritten."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd


def freeze(df: pd.DataFrame, workspace: Path, name: str, description: dict) -> Path:
    csv_bytes = df.to_csv(index=False, lineterminator="\n", float_format="%.15g").encode("utf-8")
    digest = hashlib.sha256(csv_bytes).hexdigest()
    folder = workspace / "datasets" / f"{name}-{digest[:12]}"
    target = folder / "data.csv"
    if target.exists():
        return target  # identical content already frozen
    folder.mkdir(parents=True, exist_ok=True)
    target.write_bytes(csv_bytes)
    (folder / "dataset.json").write_text(json.dumps({
        "name": name, "sha256": digest, "rows": len(df), "columns": list(df.columns),
        "frozen_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), **description,
    }, indent=2), encoding="utf-8")
    return target
