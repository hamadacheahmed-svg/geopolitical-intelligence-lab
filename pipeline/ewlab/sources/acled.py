"""ACLED: political violence and protest events (needs your own account).

ACLED's API uses OAuth: an access token is requested with your myACLED e-mail
and password (https://acleddata.com/api-documentation/getting-started). Set the
GitHub secrets ACLED_EMAIL and ACLED_PASSWORD; without them this source is
recorded as "needs credentials" and nothing is fabricated.

ACLED's terms restrict redistributing raw event data, so only country-level
monthly counts are stored and published, never individual events.
"""

from __future__ import annotations

import os

import pandas as pd
import requests

from .. import config
from ..countries import convert_codes
from ..http import SourceUnavailable
from ..runlog import CredentialsMissing


def token() -> str:
    email, password = os.environ.get("ACLED_EMAIL"), os.environ.get("ACLED_PASSWORD")
    if not email or not password:
        raise CredentialsMissing("ACLED needs your myACLED e-mail and password as GitHub secrets (see docs/v2/INSTALLATION.md). Not supplied.")
    r = requests.post(config.ACLED_TOKEN_URL, timeout=60, data={
        "username": email, "password": password, "grant_type": "password",
        "client_id": "acled", "scope": "authenticated"})
    if r.status_code != 200:
        raise SourceUnavailable(f"ACLED refused the sign-in (HTTP {r.status_code}). Check the account and its API access.")
    return r.json()["access_token"]


def aggregate(rows: list[dict], universe: set[str]) -> tuple[pd.DataFrame, dict]:
    df = pd.DataFrame(rows)
    n0 = len(df)
    if df.empty:
        return pd.DataFrame(columns=["iso3", "month", "event_type", "events", "fatalities"]), {"rows_received": 0}
    before = len(df)
    df = df.drop_duplicates("event_id_cnty")
    dupes = before - len(df)
    iso_num = sorted(int(i) for i in pd.to_numeric(df["iso"], errors="coerce").dropna().unique())
    table = convert_codes(iso_num, "ISOnumeric")
    df["iso3"] = pd.to_numeric(df["iso"], errors="coerce").map(table)
    df["month"] = pd.to_datetime(df["event_date"], errors="coerce").dt.to_period("M").astype(str)
    df["fatalities"] = pd.to_numeric(df["fatalities"], errors="coerce").fillna(0)
    ok = df["iso3"].isin(universe) & df["month"].ne("NaT")
    df = df[ok]
    out = (df.groupby(["iso3", "month", "event_type"])
             .agg(events=("event_id_cnty", "size"), fatalities=("fatalities", "sum")).reset_index())
    return out, {"rows_received": n0, "duplicates_removed": dupes,
                 "rows_rejected": int(n0 - dupes - ok.sum()), "rows_valid": int(ok.sum())}


def ingest(rec, universe: set[str]) -> pd.DataFrame:
    tok = token()
    end = pd.Timestamp.now().normalize()
    start = end - pd.Timedelta(days=config.ACLED_DAYS)
    rows, page = [], 1
    while True:
        r = requests.get(config.ACLED_READ_URL, timeout=120, headers={"Authorization": f"Bearer {tok}"}, params={
            "_format": "json", "event_date": f"{start:%Y-%m-%d}|{end:%Y-%m-%d}", "event_date_where": "BETWEEN",
            "fields": "event_id_cnty|event_date|event_type|iso|fatalities", "limit": 5000, "page": page})
        if r.status_code in (401, 403):
            raise SourceUnavailable(f"ACLED refused data access (HTTP {r.status_code}); your account tier may not include API access.")
        r.raise_for_status()
        batch = r.json().get("data", [])
        rows += batch
        if len(batch) < 5000:
            break
        page += 1
    rec.urls.append(config.ACLED_READ_URL)
    out, st = aggregate(rows, universe)
    for k, v in st.items():
        setattr(rec, k, v)
    rec.source_version = "ACLED API (aggregated to country-month)"
    rec.coverage_start, rec.coverage_end = f"{start:%Y-%m-%d}", f"{end:%Y-%m-%d}"
    return out
