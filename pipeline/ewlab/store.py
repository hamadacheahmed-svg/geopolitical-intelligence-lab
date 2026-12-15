"""Writing to Supabase through its REST API (PostgREST) with the SECRET key.

The secret key is only ever read from the environment of the server-side job
(GitHub Actions secret SUPABASE_SECRET_KEY). It is never written to a file or
sent to the browser. Every write is an upsert on the table's natural key, so
re-running the pipeline never creates duplicates.
"""

from __future__ import annotations

import json
import math
from datetime import date, datetime

import numpy as np
import pandas as pd
import requests

from . import config

ON_CONFLICT = {
    "ew_sources": "id",
    "ew_ingestion_runs": "run_id,source_id",
    "ew_countries": "iso3",
    "ew_conflict_events": "ucdp_id",
    "ew_country_month": "iso3,month",
    "ew_indicators": "iso3,year,indicator",
    "ew_gdelt_country_day": "iso3,day",
    "ew_news_items": "iso3,url",
    "ew_acled_country_month": "iso3,month,event_type",
    "ew_views_forecasts": "run,iso3,month_id",
    "ew_model_versions": "model_version",
    "ew_evaluations": "model_version,horizon_days,kind,data_cutoff",
    "ew_forecasts": "forecast_id",
    "ew_alerts": "alert_id",
}


def enabled() -> bool:
    return bool(config.SUPABASE_URL and config.SUPABASE_SECRET_KEY)


def _clean(v):
    if v is None or v is pd.NA:
        return None
    if isinstance(v, (float, np.floating)):
        if math.isnan(v) or math.isinf(v):
            return None
        return int(v) if float(v).is_integer() else float(v)  # 3.0 -> 3 so integer columns accept it
    if isinstance(v, (np.integer,)):
        return int(v)
    if isinstance(v, (np.bool_,)):
        return bool(v)
    if isinstance(v, pd.Period):
        return v.to_timestamp().date().isoformat()
    if isinstance(v, (pd.Timestamp, datetime)):
        return None if pd.isna(v) else v.isoformat()
    if isinstance(v, date):
        return v.isoformat()
    if v is pd.NaT:
        return None
    return v


def records(df: pd.DataFrame) -> list[dict]:
    return [{k: _clean(v) for k, v in row.items()} for row in df.to_dict("records")]


def headers() -> dict:
    key = config.SUPABASE_SECRET_KEY
    h = {"apikey": key, "Content-Type": "application/json",
         "Prefer": "resolution=merge-duplicates,return=minimal"}
    if not key.startswith("sb_"):  # legacy service_role JWT
        h["Authorization"] = f"Bearer {key}"
    return h


def _error_text(r: requests.Response) -> str:
    """Supabase's error, safe for the public snapshot: code and message only, never the hint
    (which can name the database role behind the secret key)."""
    try:
        body = r.json()
        text = f"{body.get('code', '')} {body.get('message', '')}".strip()
    except ValueError:
        text = r.text[:300]
    return text.replace("service_role", "pipeline role")


def upsert(table: str, rows: list[dict] | pd.DataFrame, batch: int = 1000) -> int:
    if isinstance(rows, pd.DataFrame):
        rows = records(rows)
    if not rows or not enabled():
        return 0
    url = f"{config.SUPABASE_URL.rstrip('/')}/rest/v1/{table}"
    params = {"on_conflict": ON_CONFLICT[table]}
    n = 0
    for i in range(0, len(rows), batch):
        chunk = rows[i:i + batch]
        r = requests.post(url, params=params, headers=headers(), data=json.dumps(chunk, default=str), timeout=120)
        if r.status_code >= 300:
            raise RuntimeError(f"Supabase upsert into {table} failed (HTTP {r.status_code}): {_error_text(r)}")
        n += len(chunk)
    return n
