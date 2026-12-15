"""GDELT: machine-coded news events and recent news articles.

Used for monitoring and as evidence only. It is NOT a feature of the validated
model, because GDELT counts move with media attention and coding changes, and a
consistent 25-year history would need thousands of files.

* Daily event files (GDELT 1.0 format, 58 columns), aggregated to country-day.
* DOC 2.0 API: latest English-language articles for the highest-risk countries.
Both are free and need no key. Respect the DOC API's limit (one request per 5 s).
"""

from __future__ import annotations

import time
import zipfile

import pandas as pd

from .. import config
from ..countries import fips_to_iso3
from ..http import NotFound, SourceUnavailable, download, get_json

N_COLS = 58
COL = {"id": 0, "sqldate": 1, "root": 28, "quad": 29, "goldstein": 30, "mentions": 31,
       "geo_country": 51, "dateadded": 56, "url": 57}


def read_daily(path) -> pd.DataFrame:
    with zipfile.ZipFile(path) as z:
        with z.open(z.namelist()[0]) as f:
            raw = pd.read_csv(f, sep="\t", header=None, dtype=str, quoting=3, on_bad_lines="skip")
    if raw.shape[1] != N_COLS:
        raise ValueError(f"GDELT daily file has {raw.shape[1]} columns, expected {N_COLS}")
    return raw


def aggregate_daily(raw: pd.DataFrame, day: str, universe: set[str]) -> tuple[pd.DataFrame, dict]:
    df = pd.DataFrame({k: raw[i] for k, i in COL.items()})
    n0 = len(df)
    before = len(df)
    df = df.drop_duplicates("id")
    dupes = before - len(df)
    df["iso3"] = fips_to_iso3(df["geo_country"]).values
    df["quad"] = pd.to_numeric(df["quad"], errors="coerce")
    df["root"] = pd.to_numeric(df["root"], errors="coerce")
    df["goldstein"] = pd.to_numeric(df["goldstein"], errors="coerce")
    ok = df["iso3"].isin(universe) & df["quad"].between(1, 4)
    df = df[ok]
    g = df.groupby("iso3")
    out = pd.DataFrame({
        "events_total": g.size(),
        "material_conflict": g["quad"].apply(lambda s: int((s == 4).sum())),
        "violent_events": g["root"].apply(lambda s: int(s.isin([18, 19, 20]).sum())),
        "mean_goldstein": g["goldstein"].mean().round(3),
    }).reset_index()
    out["day"] = day
    return out, {"rows_received": n0, "rows_rejected": int(n0 - dupes - ok.sum()),
                 "duplicates_removed": dupes, "rows_valid": int(ok.sum())}


def ingest_events(rec, universe: set[str], end: pd.Timestamp | None = None) -> pd.DataFrame:
    end = (end or pd.Timestamp.now(tz="UTC").tz_localize(None)).normalize() - pd.Timedelta(days=1)
    frames, misses = [], 0
    for i in range(config.GDELT_DAYS):
        d = (end - pd.Timedelta(days=i)).strftime("%Y%m%d")
        url = config.GDELT_DAILY_URL.format(d=d)
        try:
            f = download(url, f"gdelt-{d}.zip", max_age_hours=24 * 30)
        except (NotFound, SourceUnavailable):
            misses += 1
            continue
        rec.urls.append(url)
        agg, st = aggregate_daily(read_daily(f.path), pd.Timestamp(d).date().isoformat(), universe)
        frames.append(agg)
        for k, v in st.items():
            setattr(rec, k, getattr(rec, k) + v)
    if not frames:
        raise SourceUnavailable(f"No GDELT daily files could be downloaded for the last {config.GDELT_DAYS} days")
    out = pd.concat(frames, ignore_index=True)
    if misses:
        rec.status = "partial"
        rec.message += f"{misses} of {config.GDELT_DAYS} daily files unavailable. "
    rec.source_version = "GDELT 1.0 daily event export"
    rec.coverage_start, rec.coverage_end = out["day"].min(), out["day"].max()
    rec.published_at = out["day"].max()
    return out


def _relevant(title: str, name: str) -> bool:
    """Keep an article only if its title names the country (the DOC API matches full text,
    which returns many articles that merely mention it)."""
    t = title.lower()
    words = [name.lower()] + [w for w in name.lower().replace(",", " ").split() if len(w) > 4]
    return any(w in t for w in words)


def fetch_news(rec, countries: list[tuple[str, str]]) -> pd.DataFrame:
    """Latest articles about each (iso3, name) with conflict-related words in the text."""
    rows, failed, streak = [], [], 0
    for n, (iso3, name) in enumerate(countries):
        if streak >= 3:  # the service is refusing us; stop rather than wait for nothing
            failed.append(iso3)
            continue
        if n:
            time.sleep(8)  # the DOC API allows about one request every 5 seconds
        q = f'"{name}" (clashes OR attack OR killed OR offensive OR ceasefire OR airstrike) sourcelang:english'
        params = {"query": q, "mode": "ArtList", "format": "json", "maxrecords": 30, "timespan": "7d", "sort": "DateDesc"}
        try:
            data = get_json(config.GDELT_DOC_API, params, retries=1)
            streak = 0
        except Exception:
            failed.append(iso3)
            streak += 1
            continue
        kept = 0
        for a in (data or {}).get("articles", []):
            if not a.get("url") or not a.get("title") or not _relevant(a["title"], name) or kept >= 8:
                continue
            kept += 1
            rows.append({"iso3": iso3, "url": a["url"], "title": a["title"][:300],
                         "domain": a.get("domain"), "seen_at": a.get("seendate"),
                         "language": a.get("language"), "query": q})
    if failed:
        rec.status = "partial"
        rec.message += f"News requests failed for {', '.join(failed)} (rate limit or service error). "
    df = pd.DataFrame(rows, columns=["iso3", "url", "title", "domain", "seen_at", "language", "query"])
    if not df.empty:
        df["seen_at"] = pd.to_datetime(df["seen_at"], format="%Y%m%dT%H%M%SZ", errors="coerce", utc=True)
        df = df.drop_duplicates(["iso3", "url"])
    return df
