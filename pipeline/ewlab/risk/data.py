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
    import time
    for code in WB_EXTRA:
        for attempt in range(4):  # the API returns occasional 502s; retry with backoff
            try:
                rows, _ = worldbank._pages(f"country/all/indicator/{code}",
                                           {"date": f"{start}:{pd.Timestamp.now().year}"})
                break
            except Exception:
                if attempt == 3:
                    raise
                time.sleep(20 * (attempt + 1))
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


# ------------------------------------------------- Powell's leader, regime and election lists (v1.1)
POWELL_LISTS = "https://jonathanmpowell.com/wp-content/uploads/2026/04/{}.xlsx"


def cow_to_iso3(codes) -> list:
    s = pd.Series(list(codes))
    iso = gw_to_iso3(pd.to_numeric(s, errors="coerce")).values
    return [COW_OVERRIDES.get(int(c), i) if pd.notna(c) else None for c, i in zip(pd.to_numeric(s, errors="coerce"), iso)]


def fetch_powell_list(name: str) -> pd.DataFrame:
    url = POWELL_LISTS.format(name)
    d = download(url, f"powell-{name}.xlsx", max_age_hours=24 * 7)
    return pd.read_excel(d.path)


def leader_years(raw: pd.DataFrame, years: range) -> pd.DataFrame:
    """Leader in office on 31 December of each year: tenure in years and military career (0/1)."""
    df = raw.copy()
    df.columns = [str(c).strip().lower() for c in df.columns]
    df["iso3"] = cow_to_iso3(df["ccode"])
    df = df.dropna(subset=["iso3", "syear"])
    start = pd.to_datetime(dict(year=df["syear"].astype(int), month=df["smonth"].fillna(1).astype(int).clip(1, 12),
                                day=df["sdate"].fillna(1).astype(int).clip(1, 28)), errors="coerce")
    end_y = df["eyear"].fillna(9999).astype(int)
    end_m = df["emonth"].fillna(12).astype(int).clip(1, 12)
    rows = []
    for y in years:
        ref = pd.Timestamp(f"{y}-12-31")
        on = (start <= ref) & ((end_y > y) | ((end_y == y) & (end_m >= 13)))  # still in office at year end
        cur = df[on].assign(start=start[on]).sort_values("start").groupby("iso3").tail(1)
        for r in cur.itertuples(index=False):
            rows.append((r.iso3, y, (ref - r.start).days / 365.25, float(r.militarycareer) if pd.notna(r.militarycareer) else None))
    return pd.DataFrame(rows, columns=["iso3", "year", "leader_tenure", "leader_military"])


GWF_GROUPS = {"military": "gwf_military", "indirect military": "gwf_military", "military-personal": "gwf_military",
              "personal": "gwf_personal", "party": "gwf_party", "party-personal": "gwf_party",
              "party-military": "gwf_party", "party-military-personal": "gwf_party", "oligarchy": "gwf_party",
              "monarchy": "gwf_monarchy", "presidential": "gwf_democracy", "parliamentary": "gwf_democracy",
              "democracy": "gwf_democracy"}


def regime_years(raw: pd.DataFrame, years: range) -> pd.DataFrame:
    """Regime type in force on 31 December of each year (Geddes-Wright-Frantz types, Powell's list)."""
    df = raw.copy()
    df.columns = [str(c).strip().lower() for c in df.columns]
    df["iso3"] = cow_to_iso3(df["cowcode"])
    df["start"] = pd.to_datetime(df["gwf_startdate"], errors="coerce")
    df["end"] = pd.to_datetime(df["gwf_enddate"], errors="coerce")
    df["group"] = df["gwf_regimetype"].astype(str).str.strip().str.lower().map(GWF_GROUPS)
    df = df.dropna(subset=["iso3", "start"])
    rows = []
    for y in years:
        ref = pd.Timestamp(f"{y}-12-31")
        cur = df[(df["start"] <= ref) & (df["end"].isna() | (df["end"] > ref))]
        cur = cur.sort_values("start").groupby("iso3").tail(1)
        rows += [(r.iso3, y, r.group) for r in cur.itertuples(index=False)]
    out = pd.DataFrame(rows, columns=["iso3", "year", "group"])
    for g in sorted(set(GWF_GROUPS.values())):
        out[g] = (out["group"] == g).astype(float)
    return out.drop(columns="group")


def election_years(raw: pd.DataFrame) -> tuple[pd.DataFrame, int]:
    """National votes actually held (event starts with "Vote"): iso3, year. Returns (votes, last coded year)."""
    df = raw.copy()
    df.columns = [str(c).strip().lower() for c in df.columns]
    df = df[df["event"].astype(str).str.lower().str.startswith("vote") & df["elec_year"].notna()]
    df["iso3"] = cow_to_iso3(df["ccode"])
    v = df.dropna(subset=["iso3"])[["iso3", "elec_year"]].rename(columns={"elec_year": "year"})
    v["year"] = v["year"].astype(int)
    return v.drop_duplicates().reset_index(drop=True), int(v["year"].max()) if len(v) else 0


# ------------------------------------------------------------------ sanctions lists (official)
UN_SANCTIONS_URL = "https://scsanctions.un.org/resources/xml/en/consolidated.xml"
OFAC_SDN_URL = "https://sanctionslistservice.ofac.treas.gov/api/PublicationPreview/exports/SDN.CSV"
# UN Security Council regimes tied to one country (thematic lists such as Al-Qaida are not).
UN_REGIME_ISO3 = {"DPRK": "PRK", "Iran": "IRN", "Iraq": "IRQ", "DRC": "COD", "Libya": "LBY", "Somalia": "SOM",
                  "CAR": "CAF", "Sudan": "SDN", "Haiti": "HTI", "Yemen": "YEM", "SouthSudan": "SSD",
                  "GB": "GNB", "Taliban": "AFG", "Mali": "MLI", "Lebanon": "LBN"}
# OFAC programme tags tied to one country (thematic programmes such as SDGT or CYBER are not).
OFAC_PROGRAM_ISO3 = {"CUBA": "CUB", "IRAN": "IRN", "SYRIA": "SYR", "DPRK": "PRK", "VENEZUELA": "VEN",
                     "BELARUS": "BLR", "BURMA": "MMR", "SUDAN": "SDN", "SOUTH SUDAN": "SSD", "CAR": "CAF",
                     "DRCONGO": "COD", "LIBYA": "LBY", "SOMALIA": "SOM", "YEMEN": "YEM", "MALI": "MLI",
                     "IRAQ": "IRQ", "LEBANON": "LBN", "NICARAGUA": "NIC", "ZIMBABWE": "ZWE", "ETHIOPIA": "ETH",
                     "HONG KONG": "HKG", "AFGHANISTAN": "AFG", "HAITI": "HTI"}


OFAC_LABELS = {"DPRK": "North Korea", "CAR": "Central African Republic", "DRCONGO": "Democratic Republic of the Congo",
               "BURMA": "Burma", "HONG KONG": "Hong Kong"}
UN_LABELS = {"DPRK": "North Korea", "Taliban": "Taliban (Afghanistan)", "DRC": "Democratic Republic of the Congo",
             "CAR": "Central African Republic", "GB": "Guinea-Bissau", "SouthSudan": "South Sudan"}


def parse_un_sanctions(xml: bytes) -> tuple[dict[str, dict], str | None]:
    import xml.etree.ElementTree as ET
    root = ET.fromstring(xml)
    out: dict[str, dict] = {}
    for el in list(root.iter("INDIVIDUAL")) + list(root.iter("ENTITY")):
        t = (el.findtext("UN_LIST_TYPE") or "").strip()
        iso = UN_REGIME_ISO3.get(t)
        if iso:
            d = out.setdefault(iso, {"regime": UN_LABELS.get(t, t), "designations": 0})
            d["designations"] += 1
    return out, root.attrib.get("dateGenerated")


def _ofac_tag(p: str) -> str | None:
    p = p.strip().upper()
    if p in OFAC_PROGRAM_ISO3:
        return p
    for k in OFAC_PROGRAM_ISO3:  # e.g. RUSSIA-EO14024, UKRAINE-EO13660, IRAN-EO13902, SYRIA-EO13894
        if p.startswith(k + "-") or p.startswith(k + "_"):
            return k
    if p.startswith("RUSSIA"):
        return "RUSSIA"
    return None  # thematic programmes, and UKRAINE-EO1366x tags (which name a conflict, not a target state)


def parse_ofac_sdn(text: str) -> dict[str, dict]:
    df = pd.read_csv(io.StringIO(text), header=None, dtype=str, on_bad_lines="skip")
    out: dict[str, dict] = {}
    for v in df[3].fillna(""):
        tags = {t for t in (_ofac_tag(p) for p in re.split(r"[\]\[]", v)) if t}
        for t in tags:
            iso = "RUS" if t == "RUSSIA" else OFAC_PROGRAM_ISO3[t]
            d = out.setdefault(iso, {"programs": set(), "designations": 0})
            d["programs"].add(OFAC_LABELS.get(t, t.title()))
            d["designations"] += 1
    return {k: {"programs": sorted(v["programs"]), "designations": v["designations"]} for k, v in out.items()}


def fetch_sanctions() -> tuple[dict, dict]:
    s = session()
    r = s.get(UN_SANCTIONS_URL, timeout=config.HTTP_TIMEOUT)
    r.raise_for_status()
    un, generated = parse_un_sanctions(r.content)
    r2 = s.get(OFAC_SDN_URL, timeout=config.HTTP_TIMEOUT)
    r2.raise_for_status()
    ofac = parse_ofac_sdn(r2.content.decode("latin-1"))
    return {"un": un, "ofac": ofac}, {"un_generated": generated, "ofac_last_modified": r2.headers.get("Last-Modified")}


# --------------------------------------------- election calendar (Wikipedia, CC BY-SA 4.0, cited sources)
WIKI_API = "https://en.wikipedia.org/w/api.php"
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
          "November", "December"]


def parse_wiki_calendar(wikitext: str, year: int) -> list[dict]:
    """Entries of a Wikipedia "national electoral calendar" page: date (day may be unknown), country,
    office, and the first cited source URL. Dependent territories map to their own ISO3 when they have one."""
    out, month, day = [], None, None
    for line in wikitext.splitlines():
        h = re.match(r"^==(?!=)\s*(.*?)\s*==\s*$", line)
        if h:  # a level-2 heading that is not a month (e.g. "Indirect elections", "Unknown date") ends dated entries
            month = h.group(1) if h.group(1) in MONTHS else None
            day = None
            continue
        if month is None or not line.startswith("*"):
            continue
        depth = len(line) - len(line.lstrip("*"))
        body = line.lstrip("* ").strip()
        m = re.match(r"^(\d{1,2})(?:[–-]\d{1,2})? %s:?\s*(.*)$" % month, body)
        if m:
            day, body = int(m.group(1)), m.group(2)
        elif depth == 1:
            day = None
        links = re.findall(r"\[\[([^\]|]+)(?:\|([^\]]+))?\]\]", body)
        if len(links) < 2:
            continue
        country = (links[0][1] or links[0][0]).strip()
        office = re.sub(r"<ref.*", "", (links[1][1] or links[1][0])).strip()
        ref = re.search(r"url\s*=\s*([^\s|}]+)", body)
        out.append({"year": year, "month": MONTHS.index(month) + 1, "day": day, "country": country,
                    "office": office, "source_url": ref.group(1) if ref else None})
    if out:
        names = _coco().convert([e["country"] for e in out], to="ISO3", not_found=None)
        names = [names] if isinstance(names, str) else names
        for e, n in zip(out, names):
            e["iso3"] = n if isinstance(n, str) and len(n) == 3 else None
    return out


def fetch_election_calendar(years: list[int]) -> list[dict]:
    out = []
    for y in years:
        r = session().get(WIKI_API, params={"action": "parse", "page": f"{y} national electoral calendar",
                                            "prop": "wikitext", "format": "json", "formatversion": 2},
                          timeout=config.HTTP_TIMEOUT)
        r.raise_for_status()
        out += parse_wiki_calendar(r.json()["parse"]["wikitext"], y)
    return out


def fetch_freefair(universe: set[str]) -> pd.DataFrame:
    """V-Dem clean elections index (v2xel_frefair) via Our World in Data (CC BY)."""
    from ..sources.vdem import clean_owid
    url = f"{config.OWID_GRAPHER.format(slug='free-and-fair-elections-index')}.csv?v=1&csvType=full&useColumnShortNames=true"
    d = download(url, "owid-free-and-fair-elections-index.csv", max_age_hours=24 * 7)
    df, _ = clean_owid(pd.read_csv(d.path), "v2xel_frefair", universe)
    return df
