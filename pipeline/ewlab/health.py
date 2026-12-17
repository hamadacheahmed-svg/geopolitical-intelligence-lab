"""Source health checks: is each data source reachable, and how fresh is its latest release?

    python -m ewlab health                 # print a table, write build/source-health.json
    python -m ewlab health --json PATH     # also write the report to PATH

Read-only. It downloads no full datasets and writes nothing to the database. Each check
records when it ran, how long the source took to answer, the HTTP status, the newest
release or data date it found, and a status:

    ok                 reachable and within its expected publication lag
    partial            some of the source's series could not be checked this time
    stale              reachable, but the newest data is older than expected
    rate_limited       the source refused because of request volume (HTTP 429)
    down               unreachable, or answered with an error
    needs_credentials  needs an account or key that has not been supplied
    new_release        (UCDP annual release only) a newer release exists; adopting it changes
                       forecasts and needs approval

Freshness rules are written next to each check (MAX_LAG) so they can be reviewed.
The exit code is 1 when a required source (UCDP, World Bank) is down or stale, so a
scheduled job fails visibly instead of publishing on old data.
"""

from __future__ import annotations

import json
import os
import re
import time
from dataclasses import asdict, dataclass, field
from datetime import date, datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from typing import Callable

import requests

from . import config

# Days between the end of the period covered and today before data counts as stale.
MAX_LAG = {
    "ucdp-candidate": 60,  # monthly Candidate release; month M normally appears during month M+1
    "gdelt-events": 3,  # daily files, published the next morning
    "views": 75,  # monthly forecast runs
}
# Years between the latest year with data and the current year before annual data counts as stale.
MAX_YEAR_LAG = {"worldbank-wdi": 2, "vdem": 2}
REQUIRED = {"ucdp-ged", "ucdp-candidate", "worldbank-wdi"}


@dataclass
class Check:
    source_id: str
    name: str
    status: str = "down"
    checked_at: str = ""
    latency_ms: int | None = None
    http_status: int | None = None
    url: str = ""
    latest_release: str | None = None  # provider version or file name
    latest_data: str | None = None  # last date (or year) the newest data covers
    lag_days: int | None = None
    max_lag_days: int | None = None
    required: bool = False
    message: str = ""
    details: dict = field(default_factory=dict)


@dataclass
class Resp:
    status: int
    headers: dict
    body: bytes
    ms: int


Fetch = Callable[..., Resp]


def http_fetch(url: str, params: dict | None = None, *, method: str = "GET", data: dict | None = None,
               body: bool = True, timeout: int = 45) -> Resp:
    """One request with no retries (a health check reports what it sees)."""
    t = time.monotonic()
    h = {"User-Agent": config.USER_AGENT}
    with requests.request(method, url, params=params, data=data, headers=h, timeout=timeout,
                          stream=True, allow_redirects=True) as r:
        content = r.content[:2_000_000] if body else b""
        return Resp(r.status_code, dict(r.headers), content, int((time.monotonic() - t) * 1000))


def _now() -> datetime:
    return datetime.now(timezone.utc).replace(microsecond=0)


def _month_end(y: int, m: int) -> date:
    return (date(y + (m == 12), m % 12 + 1, 1) - timedelta(days=1))


def freshness(latest: date | None, today: date, max_lag: int) -> tuple[str, int | None]:
    if latest is None:
        return "down", None
    lag = (today - latest).days
    return ("ok" if lag <= max_lag else "stale"), lag


def _probe(c: Check, fetch: Fetch, url: str, **kw) -> Resp | None:
    c.url = url
    try:
        r = fetch(url, **kw)
    except Exception as e:  # network error, DNS, timeout, proxy
        c.status, c.message = "down", f"{type(e).__name__}: {e}"[:300]
        return None
    c.http_status, c.latency_ms = r.status, r.ms
    if r.status == 429:
        c.status, c.message = "rate_limited", "HTTP 429: too many requests."
        return None
    return r


def _last_modified(r: Resp) -> str | None:
    lm = r.headers.get("Last-Modified") or r.headers.get("last-modified")
    try:
        return parsedate_to_datetime(lm).date().isoformat() if lm else None
    except (TypeError, ValueError):
        return None


# ------------------------------------------------------------------------- checks
def check_ucdp_final(fetch: Fetch, today: date) -> Check:
    v = config.UCDP_GED_VERSION
    c = Check("ucdp-ged", "UCDP GED annual release", required=True, latest_release=f"GED {v}")
    r = _probe(c, fetch, config.UCDP_GED_URL.format(v=v.replace(".", "")), body=False)
    if r is None:
        return c
    if r.status != 200:
        c.status, c.message = "down", f"The configured release GED {v} answered HTTP {r.status}."
        return c
    c.status = "ok"
    c.latest_data = f"{int(v.split('.')[0]) + 2000 - 1}-12-31"  # GED yy.1 covers up to the end of year yy-1
    c.details["published"] = _last_modified(r)
    nxt = f"{int(v.split('.')[0]) + 1}.1"
    try:
        r2 = fetch(config.UCDP_GED_URL.format(v=nxt.replace(".", "")), body=False)
        if r2.status == 200:
            c.status = "new_release"
            c.message = (f"UCDP has published GED {nxt}. The pipeline still uses {v}. Moving to the new "
                         "release changes forecasts, so it needs approval and a validation run.")
            c.details["newer_release"] = nxt
    except Exception:
        pass
    return c


def check_ucdp_candidate(fetch: Fetch, today: date) -> Check:
    """Find the newest monthly Candidate file, searching back from this month."""
    c = Check("ucdp-candidate", "UCDP Candidate Events (monthly)", required=True,
              max_lag_days=MAX_LAG["ucdp-candidate"])
    y, m = today.year, today.month
    for _ in range(14):
        url = config.UCDP_CANDIDATE_URL.format(yy=y - 2000, m=m)
        r = _probe(c, fetch, url, body=False)
        if r is None and c.status != "down":
            return c  # rate limited
        if r is not None and r.status == 200:
            c.latest_release = f"Candidate {y - 2000}.0.{m}"
            c.latest_data = _month_end(y, m).isoformat()
            c.details["published"] = _last_modified(r)
            c.status, c.lag_days = freshness(_month_end(y, m), today, c.max_lag_days)
            if c.status == "stale":
                c.message = f"The newest Candidate file covers {y}-{m:02d}; a newer month was expected by now."
            return c
        if r is not None and r.status not in (404, 403):
            c.message = f"HTTP {r.status} for {url}. "
        m -= 1
        if m == 0:
            y, m = y - 1, 12
    c.status = "down"
    c.message += "No Candidate file found for the last 14 months."
    return c


def check_gdelt_events(fetch: Fetch, today: date) -> Check:
    c = Check("gdelt-events", "GDELT daily event files", max_lag_days=MAX_LAG["gdelt-events"])
    for back in range(0, 8):
        d = today - timedelta(days=back)
        r = _probe(c, fetch, config.GDELT_DAILY_URL.format(d=d.strftime("%Y%m%d")), body=False)
        if r is not None and r.status == 200:
            c.latest_release = f"{d:%Y%m%d}.export.CSV.zip"
            c.latest_data = d.isoformat()
            c.status, c.lag_days = freshness(d, today, c.max_lag_days)
            return c
        if r is None and c.status == "rate_limited":
            return c
    c.status = "stale" if c.http_status == 404 else "down"
    c.message = "No daily file found for the last 8 days."
    return c


def check_gdelt_doc(fetch: Fetch, today: date) -> Check:
    c = Check("gdelt-news", "GDELT DOC 2.0 news API")
    params = {"query": '"Sudan" sourcelang:english', "mode": "ArtList", "format": "json",
              "maxrecords": 5, "timespan": "1d"}
    r = _probe(c, fetch, config.GDELT_DOC_API, params=params)
    if r is None:
        return c
    if r.status != 200:
        c.status, c.message = "down", f"HTTP {r.status}"
        return c
    try:
        arts = json.loads(r.body or b"{}").get("articles", [])
    except ValueError:
        text = (r.body or b"")[:200].decode("utf-8", "replace")
        c.status = "rate_limited" if "limit" in text.lower() else "down"
        c.message = f"Not JSON: {text}"
        return c
    c.status = "ok" if arts else "stale"
    c.details["articles"] = len(arts)
    if arts:
        seen = max(a.get("seendate", "") for a in arts)
        c.latest_data = f"{seen[:4]}-{seen[4:6]}-{seen[6:8]}" if len(seen) >= 8 else None
    else:
        c.message = "The API answered but returned no articles for a test query on Sudan in the last day."
    return c


def check_worldbank(fetch: Fetch, today: date) -> Check:
    """Latest year with data, per model indicator, across all countries."""
    c = Check("worldbank-wdi", "World Bank WDI", required=True)
    years = {}
    for code in config.WORLD_BANK_INDICATORS:
        url = f"{config.WORLD_BANK_API}/country/all/indicator/{code}"
        r = _probe(c, fetch, url, params={"format": "json", "per_page": 300, "date": f"{today.year - 4}:{today.year}"})
        if r is None or r.status != 200:
            r = _probe(c, fetch, url, params={"format": "json", "per_page": 300,
                                               "date": f"{today.year - 4}:{today.year}"}, timeout=90)
        if r is None or r.status != 200:
            c.message += f"{code}: no answer. "
            years[code] = None
            continue
        try:
            rows = json.loads(r.body)[1] or []
        except (ValueError, IndexError, TypeError):
            c.message += f"{code}: unreadable answer. "
            years[code] = None
            continue
        with_data = [int(x["date"]) for x in rows if x.get("value") is not None and str(x.get("date", "")).isdigit()]
        years[code] = max(with_data) if with_data else None
    c.details["latest_year_by_indicator"] = years
    if not any(years.values()):
        c.status = "down"
        return c
    known = [y for y in years.values() if y]
    oldest = min(known) if known else None
    c.latest_data = str(oldest) if oldest else None
    lagging = [k for k, y in years.items() if y and today.year - y > MAX_YEAR_LAG["worldbank-wdi"]]
    unanswered = [k for k, y in years.items() if not y]
    if unanswered:
        c.status = "partial"
    if lagging:
        c.status = "stale"
    elif not unanswered:
        c.status = "ok"
    if lagging:
        c.message += (f"Indicators with no value in the last {MAX_YEAR_LAG['worldbank-wdi']} years: "
                      f"{', '.join(lagging)}. The model fills gaps as described in its documentation.")
    return c


def check_vdem(fetch: Fetch, today: date) -> Check:
    c = Check("vdem", "V-Dem indices via Our World in Data")
    latest = None
    for slug in config.VDEM_OWID_SERIES:
        r = _probe(c, fetch, config.OWID_GRAPHER.format(slug=slug) + ".csv",
                   params={"v": 1, "csvType": "full", "useColumnShortNames": "true"})
        if r is None or r.status != 200:
            c.message += f"{slug}: HTTP {c.http_status}. "
            continue
        yrs = [int(x) for x in re.findall(rb",(\d{4}),", r.body or b"")]
        if yrs:
            latest = max(latest or 0, max(yrs))
    if latest is None:
        c.status = "down"
        return c
    c.latest_data = str(latest)
    c.status = "ok" if today.year - latest <= MAX_YEAR_LAG["vdem"] else "stale"
    return c


def check_views(fetch: Fetch, today: date) -> Check:
    c = Check("views", "VIEWS forecasts API", max_lag_days=MAX_LAG["views"])
    r = _probe(c, fetch, config.VIEWS_API)
    if r is None:
        return c
    if r.status != 200:
        c.status, c.message = "down", f"HTTP {r.status}"
        return c
    try:
        runs = json.loads(r.body).get("runs", [])
    except ValueError:
        c.status, c.message = "down", "Not JSON"
        return c
    from .sources.views import latest_run

    try:
        run = latest_run(runs)
    except ValueError as e:
        c.status, c.message = "down", str(e)
        return c
    c.latest_release = run
    mt = re.search(r"(\d{4})_(\d{2})", run)
    if mt:
        d = _month_end(int(mt.group(1)), int(mt.group(2)))
        c.latest_data = d.isoformat()
        c.status, c.lag_days = freshness(d, today, c.max_lag_days)
    else:
        c.status = "ok"
    return c


def check_acled(fetch: Fetch, today: date) -> Check:
    c = Check("acled", "ACLED API")
    email, pw = os.environ.get("ACLED_EMAIL"), os.environ.get("ACLED_PASSWORD")
    if not email or not pw:
        r = _probe(c, fetch, config.ACLED_READ_URL, params={"limit": 1}, body=False)
        c.status = "needs_credentials"
        reach = f"The API answered HTTP {c.http_status} without credentials. " if r is not None else ""
        c.message = (reach + "No myACLED account is configured (GitHub secrets ACLED_EMAIL and ACLED_PASSWORD). "
                     "API access needs a Research, Partner or Enterprise myACLED account; Research accounts "
                     "receive event data with a lag.")
        return c
    r = _probe(c, fetch, config.ACLED_TOKEN_URL, method="POST", data={
        "username": email, "password": pw, "grant_type": "password", "client_id": "acled", "scope": "authenticated"})
    if r is None:
        return c
    if r.status != 200:
        c.status, c.message = "down", f"Sign-in refused (HTTP {r.status}). Check the account and its API access."
        return c
    c.status, c.message = "ok", "Sign-in accepted."
    return c


def check_reliefweb(fetch: Fetch, today: date) -> Check:
    """Candidate replacement for GDELT news: UN OCHA ReliefWeb reports (needs an approved appname)."""
    c = Check("reliefweb", "ReliefWeb API (candidate source)")
    app = os.environ.get("RELIEFWEB_APPNAME", "")
    if not app:
        c.status = "needs_credentials"
        c.message = ("ReliefWeb requires an approved application name (appname) since 1 November 2025. "
                     "Request one at https://apidoc.reliefweb.int/ and set the RELIEFWEB_APPNAME secret.")
        return c
    r = _probe(c, fetch, "https://api.reliefweb.int/v2/reports", params={
        "appname": app, "limit": 1, "sort[]": "date.created:desc", "fields[include][]": "date.created"})
    if r is None:
        return c
    if r.status != 200:
        c.status, c.message = "down", f"HTTP {r.status}"
        return c
    try:
        created = json.loads(r.body)["data"][0]["fields"]["date"]["created"][:10]
        c.latest_data = created
        c.status, c.lag_days = freshness(date.fromisoformat(created), today, 2)
    except (ValueError, KeyError, IndexError):
        c.status, c.message = "down", "Unexpected answer"
    return c


CHECKS = [check_ucdp_final, check_ucdp_candidate, check_worldbank, check_vdem, check_gdelt_events,
          check_gdelt_doc, check_views, check_acled, check_reliefweb]


def run_checks(fetch: Fetch = http_fetch, today: date | None = None) -> list[Check]:
    today = today or _now().date()
    out = []
    for fn in CHECKS:
        started = _now().isoformat()
        try:
            c = fn(fetch, today)
        except Exception as e:  # a bug in one check must not hide the others
            c = Check(fn.__name__.removeprefix("check_"), fn.__name__, message=f"{type(e).__name__}: {e}")
        c.checked_at = started
        c.required = c.source_id in REQUIRED
        out.append(c)
    return out


def summary(checks: list[Check]) -> dict:
    failing_required = [c.source_id for c in checks if c.required and c.status in ("down", "stale")]
    return {
        "checked_at": _now().isoformat(),
        "ok": not failing_required,
        "failing_required": failing_required,
        "counts": {s: sum(c.status == s for c in checks) for s in sorted({c.status for c in checks})},
        "checks": [asdict(c) for c in checks],
    }


def markdown(report: dict) -> str:
    icon = {"ok": "OK", "stale": "STALE", "down": "DOWN", "rate_limited": "RATE LIMITED",
            "needs_credentials": "NEEDS ACCOUNT", "new_release": "NEW RELEASE", "partial": "PARTIAL"}
    lines = [f"## Source health, {report['checked_at']}", "",
             "| Source | Status | Newest data | Lag (days) | Release | Answer | Note |",
             "|---|---|---|---|---|---|---|"]
    for c in report["checks"]:
        req = " (required)" if c["required"] else ""
        lines.append(f"| {c['name']}{req} | {icon.get(c['status'], c['status'])} | {c['latest_data'] or '–'} | "
                     f"{'' if c['lag_days'] is None else c['lag_days']} | {c['latest_release'] or '–'} | "
                     f"{c['http_status'] or '–'} in {c['latency_ms'] or '–'} ms | {c['message'][:160]} |")
    return "\n".join(lines) + "\n"
