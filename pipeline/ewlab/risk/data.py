"""Extra sources for the Phase 3 categories. Parsers are pure functions so they can be tested
offline; the fetch functions run only in GitHub Actions (the data hosts are not reachable from the
development container)."""

from __future__ import annotations

import io
import re
import zipfile

import pandas as pd

from .. import config
from ..countries import _coco, gw_to_iso3
from ..http import SourceUnavailable, download, session
from ..sources import worldbank

# ------------------------------------------------------------------ World Bank (CC BY 4.0)
WB_EXTRA = {
    "FP.CPI.TOTL.ZG": "Inflation, consumer prices (annual %)",
    "FI.RES.TOTL.MO": "Total reserves in months of imports",
    "BN.CAB.XOKA.GD.ZS": "Current account balance (% of GDP)",
    "MS.MIL.XPND.GD.ZS": "Military expenditure (% of GDP)",
    "SP.POP.TOTL": "Population, total",
    "NY.GDP.PCAP.KD": "GDP per capita (constant 2015 US$)",
    "NY.GDP.MKTP.KD.ZG": "GDP growth (annual %)",
}


def fetch_worldbank(universe: set[str], start: int = 1985) -> pd.DataFrame:
    frames = []
    for code in WB_EXTRA:
        rows, _ = worldbank._pages(f"country/all/indicator/{code}", {"date": f"{start}:{pd.Timestamp.now().year}"})
        df, _ = worldbank.clean_indicator(rows, code, universe)
        frames.append(df)
    return pd.concat(frames, ignore_index=True)


# ------------------------------------------------------- Powell and Thyne coups (free, cited)
# The authors moved the data from the University of Kentucky site to Jonathan Powell's site in 2026;
# each update gets a new dated file name, so the page is read for the newest pt_YYYYMMDD.csv.
POWELL_THYNE_PAGE = "https://jonathanmpowell.com/coups/"
POWELL_THYNE_URL = "https://jonathanmpowell.com/wp-content/uploads/2026/08/pt_20260829.csv"  # fallback
# Correlates of War state numbers that differ from Gleditsch-Ward, or name states with a successor.
COW_OVERRIDES = {255: "DEU", 260: "DEU", 265: "DEU", 345: "SRB", 347: "XKX", 678: "YEM", 679: "YEM",
                 680: "YEM", 816: "VNM", 817: "VNM", 626: "SSD", 860: "TLS", 529: "ETH", 530: "ETH"}


def parse_powell_thyne(text: str) -> pd.DataFrame:
    """One row per coup attempt: iso3, year, month, day, success (1) or failure (0)."""
    raw = pd.read_csv(io.StringIO(text), sep=None, engine="python")
    raw.columns = [str(c).strip().lstrip("\ufeff").lower() for c in raw.columns]
    need = {"country", "ccode", "year", "month", "day", "coup"}
    if not need <= set(raw.columns):
        raise ValueError(f"Powell and Thyne file lacks columns {sorted(need - set(raw.columns))}")
    df = raw.copy()
    for c in ("ccode", "year", "month", "day", "coup"):
        df[c] = pd.to_numeric(df[c], errors="coerce")
    df = df[df["year"].notna() & df["coup"].isin([1, 2])].copy()
    iso = gw_to_iso3(df["ccode"]).values
    df["iso3"] = [COW_OVERRIDES.get(int(c), i) for c, i in zip(df["ccode"], iso)]
    miss = df["iso3"].isna()
    if miss.any():  # last resort: the country name
        names = _coco().convert(list(df.loc[miss, "country"].astype(str)), to="ISO3", not_found=None)
        names = [names] if isinstance(names, str) else names
        df.loc[miss, "iso3"] = [n if isinstance(n, str) and len(n) == 3 else None for n in names]
    df["success"] = (df["coup"] == 2).astype(int)
    out = df[["iso3", "country", "year", "month", "day", "success"]].dropna(subset=["iso3"])
    out["year"] = out["year"].astype(int)
    return out.sort_values(["year", "month", "day"]).reset_index(drop=True)


def latest_powell_thyne_url(html: str) -> str | None:
    full = re.findall(r"(https?://[^\s\"'<>]*/pt_\d{8}[^\s\"'<>/]*\.csv)", html)
    if not full:
        return None
    return max(full, key=lambda u: re.search(r"pt_(\d{8})", u).group(1))


def fetch_powell_thyne() -> tuple[pd.DataFrame, dict]:
    url = POWELL_THYNE_URL
    try:
        r = session().get(POWELL_THYNE_PAGE, timeout=config.HTTP_TIMEOUT)
        url = latest_powell_thyne_url(r.text) or url
    except Exception:
        pass
    d = download(url, url.rsplit("/", 1)[-1], max_age_hours=24)
    text = d.path.read_text(encoding="utf-8", errors="replace")
    df = parse_powell_thyne(text)
    return df, {"url": d.url, "sha256": d.sha256, "last_modified": d.last_modified, "rows": len(df),
                "latest": f"{int(df.iloc[-1].year)}-{int(df.iloc[-1].month):02d}" if len(df) else None}


# ----------------------------------------------------- UCDP/PRIO Armed Conflict Dataset (CC BY 4.0)
ACD_URLS = [
    "https://ucdp.uu.se/downloads/ucdpprio/ucdp-prio-acd-{v}-csv.zip",
    "https://ucdp.uu.se/downloads/ucdpprio/ucdp-prio-acd-{v}.csv",
]


def _gw_list(s) -> list[int]:
    return [int(x) for x in re.findall(r"\d+", str(s))] if pd.notna(s) else []


def parse_acd(raw: pd.DataFrame) -> pd.DataFrame:
    """Country-year participation: iso3, year, inter (party to a type-2 conflict), intra (types 3-4)."""
    raw = raw.rename(columns=str.lower)
    need = {"year", "type_of_conflict", "gwno_a", "gwno_b"}
    if not need <= set(raw.columns):
        raise ValueError(f"ACD file lacks columns {sorted(need - set(raw.columns))}")
    rows = []
    for r in raw.itertuples(index=False):
        t = int(r.type_of_conflict)
        primary = set(_gw_list(getattr(r, "gwno_a", None))) | set(_gw_list(getattr(r, "gwno_b", None)))
        parties = set(primary)
        for col in ("gwno_a_2nd", "gwno_b_2nd"):
            parties.update(_gw_list(getattr(r, col, None)))
        for g in parties:
            rows.append((g, int(r.year), int(t == 2), int(t == 2 and g in primary), int(t in (3, 4))))
    df = pd.DataFrame(rows, columns=["gw", "year", "inter", "inter_primary", "intra"])
    df["iso3"] = gw_to_iso3(df["gw"]).values
    df = df.dropna(subset=["iso3"])
    return df.groupby(["iso3", "year"], as_index=False)[["inter", "inter_primary", "intra"]].max()


def fetch_acd(version: str | None = None) -> tuple[pd.DataFrame, dict]:
    v = (version or config.UCDP_GED_VERSION).replace(".", "")
    last = None
    for tpl in ACD_URLS:
        url = tpl.format(v=v)
        try:
            d = download(url, url.rsplit("/", 1)[-1], max_age_hours=24 * 7)
        except SourceUnavailable as e:
            last = e
            continue
        if str(d.path).endswith(".zip"):
            with zipfile.ZipFile(d.path) as z:
                name = next(n for n in z.namelist() if n.lower().endswith(".csv"))
                raw = pd.read_csv(z.open(name), low_memory=False)
        else:
            raw = pd.read_csv(d.path, low_memory=False)
        df = parse_acd(raw)
        return df, {"url": url, "sha256": d.sha256, "rows": len(df), "latest_year": int(df["year"].max())}
    raise SourceUnavailable(f"UCDP/PRIO ACD {v} not found: {last}")


# --------------------------------------------------------------------------- source probe
PROBES = [
    # (id, category, url, licence note)
    ("powell-thyne", "political-instability", POWELL_THYNE_URL, "Free academic data; cite Powell and Thyne (2011)"),
    ("powell-elections", "elections-democracy", "https://jonathanmpowell.com/wp-content/uploads/2026/04/electionlist.xlsx",
     "Free academic data (Powell); terms to confirm with the authors"),
    ("ucdp-acd", "interstate-tensions", ACD_URLS[0].format(v="261"), "CC BY 4.0"),
    ("ucdp-nonstate", "political-violence", "https://ucdp.uu.se/downloads/nsos/ucdp-nonstate-261-csv.zip", "CC BY 4.0"),
    ("ucdp-onesided", "political-violence", "https://ucdp.uu.se/downloads/nsos/ucdp-onesided-261-csv.zip", "CC BY 4.0"),
    ("vdem-ert-owid", "elections-democracy",
     "https://ourworldindata.org/grapher/political-regime-ert.csv?v=1&csvType=full&useColumnShortNames=true",
     "CC BY (V-Dem ERT via OWID)"),
    ("vdem-free-fair-owid", "elections-democracy",
     "https://ourworldindata.org/grapher/free-and-fair-elections-index.csv?v=1&csvType=full&useColumnShortNames=true",
     "CC BY (V-Dem via OWID)"),
    ("imf-weo-inflation", "economic-crises", "https://www.imf.org/external/datamapper/api/v1/PCPIPCH",
     "IMF terms: free reuse with attribution"),
    ("imf-weo-growth", "economic-crises", "https://www.imf.org/external/datamapper/api/v1/NGDP_RPCH",
     "IMF terms: free reuse with attribution"),
    ("ofac-sdn", "economic-crises", "https://sanctionslistservice.ofac.treas.gov/api/PublicationPreview/exports/SDN.CSV",
     "US government work (public domain)"),
    ("un-sanctions", "economic-crises", "https://scsanctions.un.org/resources/xml/en/consolidated.xml",
     "UN Security Council consolidated list (public)"),
    ("eu-sanctions", "economic-crises",
     "https://data.europa.eu/api/hub/search/datasets/consolidated-list-of-persons-groups-and-entities-subject-to-eu-financial-sanctions",
     "EU open data (reuse allowed with attribution)"),
    ("owid-energy", "economic-crises", "https://raw.githubusercontent.com/owid/energy-data/master/owid-energy-data.csv",
     "CC BY 4.0"),
    ("worldbank-inflation", "economic-crises",
     f"{config.WORLD_BANK_API}/country/all/indicator/FP.CPI.TOTL.ZG?format=json&per_page=1&date=2025", "CC BY 4.0"),
]


def probe(timeout: int = 90) -> list[dict]:
    out = []
    s = session()
    for sid, cat, url, lic in PROBES:
        row = {"id": sid, "category": cat, "url": url, "licence": lic}
        try:
            with s.get(url, stream=True, timeout=timeout) as r:
                row["http"] = r.status_code
                row["last_modified"] = r.headers.get("Last-Modified")
                row["content_type"] = r.headers.get("Content-Type")
                head = next(r.iter_content(4096), b"") if r.ok else b""
                row["bytes_sampled"] = len(head)
                row["first_line"] = head.split(b"\n", 1)[0][:160].decode("utf-8", "replace")
                row["ok"] = bool(r.ok and head)
        except Exception as e:  # report, never fail the probe
            row.update(ok=False, error=f"{type(e).__name__}: {str(e)[:200]}")
        out.append(row)
        print(f"[probe] {sid:22s} {'OK ' if row.get('ok') else 'BAD'} {row.get('http', '')} "
              f"{row.get('last_modified') or ''} {row.get('error', row.get('first_line', ''))[:100]}")
    return out
