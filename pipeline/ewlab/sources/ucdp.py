"""UCDP Georeferenced Event Dataset (GED): the final annual release plus the
monthly Candidate releases that extend it into the current year.

Licence: CC BY 4.0. Cite Sundberg and Melander (2013) and Davies et al. for the
release year, plus Hegre et al. (2020) for Candidate data (see docs).
Downloads are public; the UCDP API needs a token, so it is not used.
"""

from __future__ import annotations

import io
import zipfile

import pandas as pd

from .. import config
from ..countries import gw_to_iso3
from ..http import NotFound, download

REQUIRED = [
    "id", "type_of_violence", "conflict_name", "dyad_name", "side_a", "side_b",
    "country", "country_id", "date_start", "date_end", "best", "low", "high",
    "latitude", "longitude", "where_prec", "date_prec",
]
KEEP = REQUIRED + ["deaths_civilians", "source_headline", "where_description", "adm_1"]


def _read_csv_or_zip(path) -> pd.DataFrame:
    if str(path).endswith(".zip"):
        with zipfile.ZipFile(path) as z:
            name = next(n for n in z.namelist() if n.lower().endswith(".csv"))
            with z.open(name) as f:
                return pd.read_csv(io.TextIOWrapper(f, encoding="utf-8"), low_memory=False)
    return pd.read_csv(path, low_memory=False)


def clean_ged(raw: pd.DataFrame, *, kind: str, version: str) -> tuple[pd.DataFrame, dict]:
    """Validate and standardise GED rows. Returns (clean, stats)."""
    missing = [c for c in REQUIRED if c not in raw.columns]
    if missing:
        raise ValueError(f"GED file is missing columns: {missing}")
    df = raw[[c for c in KEEP if c in raw.columns]].copy()
    n0 = len(df)
    df["date_start"] = pd.to_datetime(df["date_start"], errors="coerce")
    df["date_end"] = pd.to_datetime(df["date_end"], errors="coerce")
    for c in ("best", "low", "high", "latitude", "longitude", "type_of_violence", "country_id"):
        df[c] = pd.to_numeric(df[c], errors="coerce")
    ok = (
        df["id"].notna()
        & df["date_start"].notna()
        & df["type_of_violence"].isin([1, 2, 3])
        & (df["best"] >= 0)
        & df["latitude"].between(-90, 90)
        & df["longitude"].between(-180, 180)
        & df["country_id"].notna()
        & (df["date_end"].isna() | (df["date_end"] >= df["date_start"]))
    )
    df = df[ok].copy()
    df["iso3"] = gw_to_iso3(df["country_id"]).values
    unmapped = int(df["iso3"].isna().sum())
    df = df[df["iso3"].notna()].copy()
    df["id"] = df["id"].astype("int64")
    before = len(df)
    df = df.sort_values("id").drop_duplicates("id", keep="last")
    df["type_of_violence"] = df["type_of_violence"].astype(int)
    df["release_kind"] = kind
    df["source_version"] = version
    stats = {
        "rows_received": n0,
        "rows_rejected": int(n0 - ok.sum()) + unmapped,
        "duplicates_removed": before - len(df),
        "rows_valid": len(df),
    }
    return df.reset_index(drop=True), stats


def fetch_final(rec) -> pd.DataFrame:
    v = config.UCDP_GED_VERSION
    url = config.UCDP_GED_URL.format(v=v.replace(".", ""))
    d = download(url, f"ucdp-ged-{v}.zip", max_age_hours=24 * 7)
    rec.urls.append(url)
    rec.checksums[url] = d.sha256
    df, st = clean_ged(_read_csv_or_zip(d.path), kind="final", version=v)
    rec.published_at = rec.published_at or d.last_modified
    return df, st


def fetch_candidates(rec, year: int) -> list[tuple[pd.DataFrame, dict, int]]:
    """Monthly Candidate releases for `year` (v{yy}_0_{m}). Missing months are skipped."""
    out = []
    yy = year - 2000
    for m in range(1, 13):
        url = config.UCDP_CANDIDATE_URL.format(yy=yy, m=m)
        try:
            d = download(url, f"ucdp-candidate-{yy}-0-{m}.csv", max_age_hours=24 * 3)
        except NotFound:
            continue
        rec.urls.append(url)
        rec.checksums[url] = d.sha256
        df, st = clean_ged(_read_csv_or_zip(d.path), kind="candidate", version=f"{yy}.0.{m}")
        out.append((df, st, m))
        if d.last_modified:
            rec.published_at = d.last_modified
    return out


def combine(final: pd.DataFrame, candidates: list[pd.DataFrame]) -> tuple[pd.DataFrame, int]:
    """Final data wins for its period; candidate events extend it.

    Candidate events dated inside the final release's period are dropped, and an
    event id that appears in several monthly files keeps its latest version.
    """
    if not candidates:
        return final, 0
    final_end = final["date_start"].max()
    cand = pd.concat(candidates, ignore_index=True)
    n = len(cand)
    cand = cand[cand["date_start"] > final_end]
    cand = cand.drop_duplicates("id", keep="last")
    cand = cand[~cand["id"].isin(final["id"])]
    return pd.concat([final, cand], ignore_index=True), n - len(cand)


def ingest(rec) -> tuple[pd.DataFrame, pd.Timestamp]:
    """Return (events, data_cutoff). The cutoff is the last day of the last month
    that a release fully covers."""
    final, st = fetch_final(rec)
    totals = dict(st)
    final_end = final["date_start"].max()
    rec.source_version = f"GED {config.UCDP_GED_VERSION}"
    cutoff = pd.Timestamp(final_end.year, 12, 31)  # annual release covers whole years
    cand_year = cutoff.year + 1
    cands, expected = [], 1
    for df, cst, m in fetch_candidates(rec, cand_year):
        if m != expected:
            # A missing month would look like a month without violence: stop here.
            rec.message += f"Candidate month {expected}/{cand_year} missing; later months not used. "
            rec.status = "partial"
            break
        expected += 1
        cands.append(df)
        for k, v in cst.items():
            totals[k] += v
        cutoff = pd.Timestamp(cand_year, m, 1) + pd.offsets.MonthEnd(0)
    if cands:
        rec.source_version += f" + Candidate {cands[-1]['source_version'].iloc[0]}"
    events, dropped = combine(final, cands)
    totals["duplicates_removed"] += dropped
    totals["rows_valid"] = len(events)
    for k, v in totals.items():
        setattr(rec, k, v)
    rec.coverage_start = events["date_start"].min().date().isoformat()
    rec.coverage_end = cutoff.date().isoformat()
    return events, cutoff
