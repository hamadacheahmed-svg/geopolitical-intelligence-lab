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
from ..http import NotFound, SourceUnavailable, download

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


VIOLENT_ROOTS = {18: "assault", 19: "fighting", 20: "mass violence"}


def violent_sources(raw: pd.DataFrame, universe: set[str]) -> pd.DataFrame:
    """Source articles of violent events (CAMEO roots 18-20) in one daily file, one row per URL."""
    df = pd.DataFrame({"id": raw[COL["id"]], "sqldate": raw[COL["sqldate"]], "root": pd.to_numeric(raw[COL["root"]], errors="coerce"),
                       "mentions": pd.to_numeric(raw[COL["mentions"]], errors="coerce").fillna(0),
                       "iso3": fips_to_iso3(raw[COL["geo_country"]]).values, "url": raw[COL["url"]]})
    df = df[df["root"].isin(list(VIOLENT_ROOTS)) & df["iso3"].isin(universe)
            & df["url"].astype(str).str.match(r"^https?://")]
    return (df.sort_values("mentions", ascending=False).drop_duplicates(["iso3", "url"])
              [["iso3", "sqldate", "root", "mentions", "url"]])


def news_from_events(links: pd.DataFrame, countries: list[tuple[str, str]], per_country: int = 8) -> pd.DataFrame:
    """Fallback news list when the DOC API refuses: the most-mentioned source articles of violent
    events GDELT coded in the daily files. No headline is available, so the title says what the link is."""
    cols = ["iso3", "url", "title", "domain", "seen_at", "language", "query"]
    if links is None or links.empty:
        return pd.DataFrame(columns=cols)
    want = [i for i, _ in countries]
    df = links[links["iso3"].isin(want)].sort_values(["iso3", "mentions"], ascending=[True, False])
    df = df.drop_duplicates(["iso3", "url"]).groupby("iso3").head(per_country).copy()
    day = pd.to_datetime(df["sqldate"], format="%Y%m%d", errors="coerce")
    df["title"] = [f"Source article for a violent event ({VIOLENT_ROOTS[int(r)]}) that GDELT coded on "
                   f"{d:%d %b %Y}; machine-coded, not checked" for r, d in zip(df["root"], day)]
    df["domain"] = df["url"].str.extract(r"^https?://([^/]+)")[0]
    df["seen_at"] = day.dt.tz_localize("UTC")
    df["language"] = "unknown"
    df["query"] = "GDELT daily event files (fallback: DOC API unavailable)"
    return df[cols].reset_index(drop=True)


def fill_missing(news: pd.DataFrame, links: pd.DataFrame | None, countries: list[tuple[str, str]]) -> tuple[pd.DataFrame, int]:
    """Add fallback links for countries the DOC API returned nothing for. Returns (news, rows added)."""
    have = set(news["iso3"]) if not news.empty else set()
    missing = [(i, n) for i, n in countries if i not in have]
    extra = news_from_events(links, missing) if missing else pd.DataFrame()
    if extra.empty:
        return news, 0
    return (extra if news.empty else pd.concat([news, extra], ignore_index=True)), len(extra)


def ingest_events(rec, universe: set[str], end: pd.Timestamp | None = None,
                  links_out: list | None = None) -> pd.DataFrame:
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
        raw = read_daily(f.path)
        agg, st = aggregate_daily(raw, pd.Timestamp(d).date().isoformat(), universe)
        if links_out is not None and i < 7:
            links_out.append(violent_sources(raw, universe))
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


NEWS_BATCH = 5  # countries per DOC API query
NEWS_PAUSE_S = 10  # between queries; the DOC API allows about one request every 5 seconds per address
NEWS_BACKOFF_S = 45  # after a refusal, wait this long and try once more
NEWS_PER_COUNTRY = 8
TERMS = "(clashes OR attack OR killed OR offensive OR ceasefire OR airstrike)"


def _doc_query(params: dict, sleep=time.sleep):
    """One DOC API request. Returns (articles, error). Retries once after a rate-limit refusal.

    The API signals overload with HTTP 429 or with a plain-text message instead of JSON."""
    from ..http import session

    for attempt in range(2):
        try:
            r = session().get(config.GDELT_DOC_API, params=params, timeout=config.HTTP_TIMEOUT)
            text = r.text
            if r.status_code == 429 or (r.status_code == 200 and not text.lstrip().startswith("{")):
                err = f"rate limited (HTTP {r.status_code}: {text[:80].strip()})"
            elif r.status_code != 200:
                return None, f"HTTP {r.status_code}"
            else:
                return (r.json() or {}).get("articles", []), None
        except Exception as e:  # timeout or network error
            err = f"{type(e).__name__}"
        if attempt == 0:
            sleep(NEWS_BACKOFF_S)
    return None, err


def assign_articles(articles: list[dict], countries: list[tuple[str, str]], query: str,
                    per_country: int = NEWS_PER_COUNTRY) -> list[dict]:
    """Give each article to the first country its title names; drop articles that name none."""
    rows, kept = [], {}
    for a in articles:
        if not a.get("url") or not a.get("title"):
            continue
        for iso3, name in countries:
            if _relevant(a["title"], name) and kept.get(iso3, 0) < per_country:
                kept[iso3] = kept.get(iso3, 0) + 1
                rows.append({"iso3": iso3, "url": a["url"], "title": a["title"][:300],
                             "domain": a.get("domain"), "seen_at": a.get("seendate"),
                             "language": a.get("language"), "query": query})
                break
    return rows


def fetch_news(rec, countries: list[tuple[str, str]], sleep=time.sleep, query_fn=None) -> pd.DataFrame:
    """Latest articles about each (iso3, name), fetched in a few combined queries.

    Earlier versions sent one request per country (15 requests); from GitHub's shared runners
    the DOC API refused them as too many. Combining five countries per query cuts this to three
    requests, spaced out, with one retry after a refusal."""
    query_fn = query_fn or (lambda params: _doc_query(params, sleep))
    rows, failed = [], []
    batches = [countries[i:i + NEWS_BATCH] for i in range(0, len(countries), NEWS_BATCH)]
    for n, batch in enumerate(batches):
        if n:
            sleep(NEWS_PAUSE_S)
        names = " OR ".join(f'"{name}"' for _, name in batch)
        q = f"({names}) {TERMS} sourcelang:english" if len(batch) > 1 else f"{names} {TERMS} sourcelang:english"
        params = {"query": q, "mode": "ArtList", "format": "json", "maxrecords": 75, "timespan": "7d", "sort": "DateDesc"}
        arts, err = query_fn(params)
        if arts is None:
            failed += [f"{iso3} ({err})" if i == 0 else iso3 for i, (iso3, _) in enumerate(batch)]
            continue
        rows += assign_articles(arts, batch, q)
    rec.urls.append(config.GDELT_DOC_API)
    if failed:
        rec.status = "partial"
        rec.message += f"News requests failed for {', '.join(failed)}. "
    df = pd.DataFrame(rows, columns=["iso3", "url", "title", "domain", "seen_at", "language", "query"])
    if not df.empty:
        df["seen_at"] = pd.to_datetime(df["seen_at"], format="%Y%m%dT%H%M%SZ", errors="coerce", utc=True)
        df = df.drop_duplicates(["iso3", "url"])
    return df
