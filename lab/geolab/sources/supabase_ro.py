"""Read-only access to Version 2's Supabase forecast tables.

Safety is enforced in three layers:
1. This client only ever sends HTTP GET requests (no method parameter exists).
2. It refuses secret keys: anything starting 'sb_secret_' or a JWT whose role is not 'anon'.
3. In the database, Version 2's migration revokes insert/update/delete on every ew_* table from
   the anon and authenticated roles, so a publishable key cannot write even if (1) were bypassed.
Only the published, non-personal ew_* tables and views can be read.
"""

from __future__ import annotations

import base64
import json
import re

import httpx
import pandas as pd

ALLOWED_TABLES = frozenset({
    "ew_sources", "ew_ingestion_runs", "ew_countries", "ew_country_month", "ew_indicators",
    "ew_model_versions", "ew_evaluations", "ew_forecasts", "ew_alerts", "ew_latest_forecasts",
    "ew_source_status", "ew_views_forecasts", "ew_conflict_events",
})
_SAFE_PARAM = re.compile(r"^[A-Za-z0-9_.,:()*\-\s]+$")


class UnsafeKeyError(ValueError):
    pass


def check_key_is_publishable(key: str) -> str:
    if not key:
        raise UnsafeKeyError("No Supabase key supplied.")
    if key.startswith("sb_secret_"):
        raise UnsafeKeyError("A secret key was supplied. The lab only accepts the publishable key.")
    if key.startswith("sb_publishable_"):
        return "publishable"
    parts = key.split(".")
    if len(parts) == 3:  # legacy JWT key: inspect the role claim (no signature check needed here)
        try:
            payload = json.loads(base64.urlsafe_b64decode(parts[1] + "=" * (-len(parts[1]) % 4)))
        except ValueError as exc:
            raise UnsafeKeyError("Unreadable JWT key.") from exc
        if payload.get("role") != "anon":
            raise UnsafeKeyError(f"JWT role is {payload.get('role')!r}; only 'anon' is allowed.")
        return "legacy-anon"
    raise UnsafeKeyError("Unrecognised key format; refusing to use it.")


class SupabaseReadOnly:
    def __init__(self, url: str, key: str, timeout: float = 30.0):
        if not url or not url.startswith("https://"):
            raise ValueError("SUPABASE_URL must be an https:// address.")
        self.key_kind = check_key_is_publishable(key)
        self._client = httpx.Client(
            base_url=url.rstrip("/") + "/rest/v1/",
            headers={"apikey": key, "Authorization": f"Bearer {key}", "Accept": "application/json"},
            timeout=timeout,
        )

    def select(self, table: str, params: dict[str, str] | None = None, page_size: int = 1000,
               max_rows: int = 200_000) -> pd.DataFrame:
        if table not in ALLOWED_TABLES:
            raise ValueError(f"{table!r} is not an allowed read-only table.")
        params = dict(params or {})
        for k, v in params.items():
            if not _SAFE_PARAM.match(k) or not _SAFE_PARAM.match(str(v)):
                raise ValueError(f"Unsafe query parameter {k}={v!r}")
        rows: list[dict] = []
        offset = 0
        while offset < max_rows:
            headers = {"Range-Unit": "items", "Range": f"{offset}-{offset + page_size - 1}"}
            r = self._client.get(table, params=params, headers=headers)
            r.raise_for_status()
            batch = r.json()
            rows.extend(batch)
            if len(batch) < page_size:
                break
            offset += page_size
        return pd.DataFrame(rows)

    def close(self) -> None:
        self._client.close()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()
