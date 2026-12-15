"""V-Dem democracy indicators.

Default route: V-Dem's indices as republished by Our World in Data (public CSV,
no form). Cite V-Dem (Coppedge et al.) and OWID as the processing source.

Optional route: the official V-Dem Country-Year Core CSV. V-Dem asks for an
e-mail address before download, so the pipeline cannot fetch it alone; download
it yourself and set VDEM_CSV_PATH to its location.
"""

from __future__ import annotations

import pandas as pd

from .. import config
from ..http import download, get_json


def clean_owid(raw: pd.DataFrame, variable: str, universe: set[str]) -> tuple[pd.DataFrame, dict]:
    value_cols = [c for c in raw.columns if c not in ("entity", "Entity", "code", "Code", "year", "Year", "owid_region")]
    if not value_cols:
        raise ValueError("OWID file has no value column")
    df = raw.rename(columns={"Code": "code", "Year": "year"})
    df = pd.DataFrame({"iso3": df["code"], "year": pd.to_numeric(df["year"], errors="coerce"),
                       "value": pd.to_numeric(df[value_cols[0]], errors="coerce")})
    n0 = len(df)
    df = df[df["iso3"].isin(universe) & df["year"].notna() & df["value"].between(0, 1)].copy()
    df["year"] = df["year"].astype(int)
    before = len(df)
    df = df.drop_duplicates(["iso3", "year"], keep="last")
    df["indicator"] = variable
    return df.reset_index(drop=True), {"rows_received": n0, "rows_rejected": n0 - before,
                                       "duplicates_removed": before - len(df), "rows_valid": len(df)}


def clean_official(raw: pd.DataFrame, universe: set[str]) -> tuple[pd.DataFrame, dict]:
    keep = [v for v in config.VDEM_OFFICIAL_VARS if v in raw.columns]
    long = raw[["country_text_id", "year", *keep]].melt(["country_text_id", "year"], var_name="indicator", value_name="value")
    long = long.rename(columns={"country_text_id": "iso3"})
    n0 = len(long)
    long["value"] = pd.to_numeric(long["value"], errors="coerce")
    long = long[long["iso3"].isin(universe) & long["value"].notna()].copy()
    long["year"] = long["year"].astype(int)
    before = len(long)
    long = long.drop_duplicates(["iso3", "year", "indicator"], keep="last")
    return long.reset_index(drop=True), {"rows_received": n0, "rows_rejected": n0 - before,
                                         "duplicates_removed": before - len(long), "rows_valid": len(long)}


def ingest(rec, universe: set[str]) -> pd.DataFrame:
    if config.VDEM_CSV_PATH:
        raw = pd.read_csv(config.VDEM_CSV_PATH, low_memory=False)
        df, st = clean_official(raw, universe)
        rec.source_version = "V-Dem Country-Year Core (official CSV supplied by the user)"
        rec.urls.append(f"file:{config.VDEM_CSV_PATH}")
    else:
        frames, st = [], {"rows_received": 0, "rows_rejected": 0, "duplicates_removed": 0, "rows_valid": 0}
        for slug, var in config.VDEM_OWID_SERIES.items():
            base = config.OWID_GRAPHER.format(slug=slug)
            url = f"{base}.csv?v=1&csvType=full&useColumnShortNames=true"
            d = download(url, f"owid-{slug}.csv", max_age_hours=24 * 7)
            rec.urls.append(url)
            rec.checksums[url] = d.sha256
            f, s = clean_owid(pd.read_csv(d.path), var, universe)
            frames.append(f)
            for k in st:
                st[k] += s[k]
            try:
                meta = get_json(f"{base}.metadata.json?v=1&csvType=full&useColumnShortNames=true")
                col = next(iter(meta.get("columns", {}).values()), {})
                rec.published_at = col.get("lastUpdated") or rec.published_at
                rec.source_version = col.get("citationShort") or col.get("titleShort") or rec.source_version
            except Exception:
                pass
        df = pd.concat(frames, ignore_index=True)
        rec.source_version = rec.source_version or "V-Dem via Our World in Data"
    for k, v in st.items():
        setattr(rec, k, v)
    rec.coverage_start, rec.coverage_end = str(df["year"].min()), str(df["year"].max())
    return df
