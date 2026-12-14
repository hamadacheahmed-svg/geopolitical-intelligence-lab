"""World Bank World Development Indicators via the public API (no key).

Licence: CC BY 4.0. Values are the current vintage; earlier published values
may have differed (see the methodology note on revisions).
"""

from __future__ import annotations

import pandas as pd

from .. import config
from ..countries import countries_from_world_bank
from ..http import get_json


def _pages(path: str, params: dict) -> tuple[list, dict]:
    url = f"{config.WORLD_BANK_API}/{path}"
    p = {"format": "json", "per_page": 20000, **params}
    first = get_json(url, {**p, "page": 1})
    if not isinstance(first, list) or len(first) < 2:
        raise ValueError(f"Unexpected World Bank response for {path}: {str(first)[:200]}")
    meta, rows = first[0], list(first[1] or [])
    for page in range(2, int(meta.get("pages", 1)) + 1):
        rows += get_json(url, {**p, "page": page})[1] or []
    return rows, meta


def fetch_countries() -> pd.DataFrame:
    rows, _ = _pages("country", {"per_page": 400})
    return countries_from_world_bank(rows)


def clean_indicator(rows: list, code: str, universe: set[str]) -> tuple[pd.DataFrame, dict]:
    recs = []
    for r in rows:
        recs.append({
            "iso3": r.get("countryiso3code") or "",
            "year": r.get("date"),
            "value": r.get("value"),
        })
    df = pd.DataFrame(recs, columns=["iso3", "year", "value"])
    n0 = len(df)
    df["year"] = pd.to_numeric(df["year"], errors="coerce")
    df["value"] = pd.to_numeric(df["value"], errors="coerce")
    df = df[df["iso3"].isin(universe) & df["year"].notna()]
    n_in_universe = len(df)
    df = df[df["value"].notna()].copy()
    df["year"] = df["year"].astype(int)
    before = len(df)
    df = df.drop_duplicates(["iso3", "year"], keep="last")
    df["indicator"] = code
    return df.reset_index(drop=True), {
        "rows_received": n0,
        "rows_rejected": n0 - n_in_universe,  # aggregates and malformed rows
        "duplicates_removed": before - len(df),
        "rows_valid": len(df),
    }


def ingest(rec, universe: set[str]) -> pd.DataFrame:
    frames, last_updated = [], []
    for code in config.WORLD_BANK_INDICATORS:
        rows, meta = _pages(f"country/all/indicator/{code}", {"date": f"1995:{pd.Timestamp.now().year}"})
        rec.urls.append(f"{config.WORLD_BANK_API}/country/all/indicator/{code}")
        df, st = clean_indicator(rows, code, universe)
        for k, v in st.items():
            setattr(rec, k, getattr(rec, k) + v)
        if meta.get("lastupdated"):
            last_updated.append(meta["lastupdated"])
        frames.append(df)
    out = pd.concat(frames, ignore_index=True)
    rec.source_version = "World Development Indicators (API v2)"
    rec.published_at = max(last_updated) if last_updated else None
    rec.coverage_start, rec.coverage_end = str(out["year"].min()), str(out["year"].max())
    return out
