"""VIEWS (Uppsala/PRIO) published country-month forecasts, for comparison.

VIEWS forecasts *fatalities* from state-based violence; this lab forecasts the
probability of at least one state-based event. The two targets differ, so the
lab shows VIEWS side by side and only compares them where VIEWS publishes a
probability-type column. The public API needs no key
(https://github.com/prio-data/views_api/wiki).
"""

from __future__ import annotations

import pandas as pd

from .. import config
from ..http import get_json

RUN_PREFIX = "fatalities003_"


def latest_run(runs: list[str]) -> str:
    cand = sorted(r for r in runs if r.startswith(RUN_PREFIX) and "predictors" not in r)
    if not cand:
        raise ValueError(f"No VIEWS run starting with {RUN_PREFIX}")
    return cand[-1]


def _rows(payload) -> list[dict]:
    data = payload.get("data", [])
    if data and isinstance(data[0], list):  # row arrays plus a column list
        cols = payload.get("columns") or payload.get("column_names") or []
        return [dict(zip(cols, r)) for r in data]
    return data


def ingest(rec, universe: set[str]) -> pd.DataFrame:
    runs = get_json(config.VIEWS_API).get("runs", [])
    run = latest_run(runs)
    url = f"{config.VIEWS_API}/{run}/cm/sb"
    rows, page, nxt = [], 1, url
    params = {"pagesize": 1000}
    while nxt and page <= 50:
        payload = get_json(nxt, params if page == 1 else None)
        rows += _rows(payload)
        nxt = payload.get("next_page") or None
        page += 1
    df = pd.DataFrame(rows)
    rec.rows_received = len(df)
    if df.empty:
        raise ValueError("VIEWS returned no rows")
    iso_col = next((c for c in df.columns if c.lower() in ("isoab", "iso", "iso3")), None)
    if iso_col is None:
        raise ValueError(f"VIEWS response has no ISO column; columns were {list(df.columns)[:20]}")
    df["iso3"] = df[iso_col].astype(str).str.upper()
    keep_vals = [c for c in df.columns if c.startswith(("main_", "sc_cm_sb_main"))]
    month_cols = [c for c in ("year", "month", "month_id") if c in df.columns]
    df = df[df["iso3"].isin(universe)][["iso3", *month_cols, *keep_vals]].drop_duplicates()
    rec.rows_valid = len(df)
    rec.source_version = f"VIEWS {run}"
    rec.urls.append(url)
    return df.assign(run=run)
