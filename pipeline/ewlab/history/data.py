"""Parsers for the first historical sources and the state-year backbone.

* Gleditsch-Ward list of independent states: which states exist in which years (1816-).
* UCDP/PRIO Armed Conflict Dataset (ACD): conflict-years 1946-, turned into state-year
  incidence of intrastate conflict (by location) and interstate conflict (by primary party).

Parsers are pure functions, tested offline on synthetic text. Downloads run only in GitHub
Actions, because the data hosts are not reachable from the development container.
"""

from __future__ import annotations

import io
import re
import zipfile

import numpy as np
import pandas as pd

from ..http import SourceUnavailable, download

ACD_URLS = (
    "https://ucdp.uu.se/downloads/ucdpprio/ucdp-prio-acd-{v}-csv.zip",
    "https://ucdp.uu.se/downloads/ucdpprio/ucdp-prio-acd-{v}.csv",
)
GW_URL = "http://ksgleditsch.com/data/iisystem.dat"
# The same file at the owner's other addresses, tried in turn when the first answers with a web
# page (21 Dec 2026: every attempt returned a 7,093-byte HTML page). Only the owner's site is used.
GW_URLS = (GW_URL, "https://ksgleditsch.com/data/iisystem.dat", "https://www.ksgleditsch.com/data/iisystem.dat",
           "http://www.ksgleditsch.com/data/iisystem.dat")
# SHA-256 of the file used by HX001 and HX002 (18 Dec 2026), reported for comparison
GW_SHA256_HX002 = "c9e559020492c246d2d7b60ac5b6fbd75ba1e681136be2212ed1444b0a28e067"

# UCDP region convention by Gleditsch-Ward number.
REGIONS = ((2, 199, "Americas"), (200, 399, "Europe"), (400, 626, "Africa"),
           (630, 698, "Middle East"), (700, 999, "Asia and Oceania"))


def region_of(gw: int) -> str | None:
    for lo, hi, name in REGIONS:
        if lo <= gw <= hi:
            return name
    return None


# --------------------------------------------------------------------- Gleditsch-Ward states
_GW_LINE = re.compile(r"^\s*(\d+)\s+(\S+)\s+(.+?)\s+(\d{1,2}):(\d{1,2}):(\d{4})\s+(\d{1,2}):(\d{1,2}):(\d{4})\s*$")


def parse_gw_states(text: str) -> pd.DataFrame:
    """One row per independence spell: gw, abbrev, name, start_year, end_year.

    The file gives day:month:year dates; a state counts as existing in a year if it was
    independent on any day of that year."""
    rows = []
    for line in text.splitlines():
        m = _GW_LINE.match(line)
        if m:
            gw, ab, name, _, _, y0, _, _, y1 = m.groups()
            rows.append((int(gw), ab, name.strip(), int(y0), int(y1)))
    if not rows:
        raise ValueError("no state spells recognised in the Gleditsch-Ward file")
    return pd.DataFrame(rows, columns=["gw", "abbrev", "name", "start_year", "end_year"])


def state_years(spells: pd.DataFrame, first: int, last: int) -> pd.DataFrame:
    """State-year backbone. Spells ending in the file's final year are treated as continuing
    to `last` (the list marks surviving states with its own last update date)."""
    file_end = int(spells["end_year"].max())
    rows = []
    for r in spells.itertuples(index=False):
        end = last if r.end_year >= file_end else r.end_year
        for t in range(max(first, r.start_year), min(last, end) + 1):
            rows.append((r.gw, t))
    df = pd.DataFrame(rows, columns=["gw", "t"]).drop_duplicates()
    entry = spells.groupby("gw")["start_year"].min()
    df["state_age"] = df["t"] - df["gw"].map(entry)
    df["region"] = df["gw"].map(region_of)
    return df.sort_values(["gw", "t"]).reset_index(drop=True)


def fetch_gw(attempts: int = 4, wait: float = 20.0) -> tuple[pd.DataFrame, dict]:
    """Download and parse the state list. The host sometimes answers with a different, short
    page (seen on 18 Dec 2026: 7,103 bytes instead of 9,093), so a response that does not parse
    into a plausible list is discarded and fetched again, from each of the owner's addresses."""
    import time

    last, tried = None, []
    for i in range(attempts):
        for k, url in enumerate(GW_URLS):
            try:
                d = download(url, f"gw_iisystem_{k}.dat", max_age_hours=0 if i else 24 * 7)
            except Exception as e:  # noqa: BLE001 - try the next address
                tried.append(f"{url}: {str(e)[:120]}")
                continue
            text = d.path.read_text(encoding="latin-1")
            try:
                spells = parse_gw_states(text)
                if len(spells) < 150:
                    raise ValueError(f"only {len(spells)} state spells")
            except ValueError as e:
                title = re.search(r"<title>(.*?)</title>", text, re.S | re.I)
                last = f"{e}; {d.bytes} bytes; title {title.group(1).strip()[:100] if title else None!r}; starts {text[:80]!r}"
                tried.append(f"{url}: {last}")
                d.path.unlink(missing_ok=True)
                continue
            return spells, {"url": d.url, "sha256": d.sha256, "bytes": d.bytes, "last_modified": d.last_modified,
                            "rows": len(spells), "last_end_year": int(spells["end_year"].max()), "attempts": i + 1,
                            "same_file_as_hx002": d.sha256 == GW_SHA256_HX002}
        time.sleep(wait * (i + 1))
    raise SourceUnavailable("Gleditsch-Ward list unusable: " + " | ".join(tried[-len(GW_URLS):]))


# ----------------------------------------------------------------------------------- ACD
def _gw_list(s) -> list[int]:
    return [int(x) for x in re.findall(r"\d+", str(s))] if pd.notna(s) else []


def parse_acd(raw: pd.DataFrame) -> pd.DataFrame:
    """State-year conflict indicators from ACD conflict-years.

    intra     1 if an intrastate or internationalised intrastate conflict (types 3, 4) with at
              least 25 battle deaths was located in the state that year
    intra_war 1 if such a conflict reached 1,000 battle deaths (intensity 2)
    inter     1 if the state was a primary party to an interstate conflict (type 2)
    """
    raw = raw.rename(columns=str.lower)
    need = {"year", "type_of_conflict", "intensity_level", "gwno_loc", "gwno_a", "gwno_b"}
    if not need <= set(raw.columns):
        raise ValueError(f"ACD file lacks columns {sorted(need - set(raw.columns))}")
    rows = []
    for r in raw.itertuples(index=False):
        t, yr, inten = int(r.type_of_conflict), int(r.year), int(r.intensity_level)
        if t in (3, 4):
            for g in _gw_list(r.gwno_loc):
                rows.append((g, yr, 1, int(inten == 2), 0))
        elif t == 2:
            for g in set(_gw_list(r.gwno_a)) | set(_gw_list(r.gwno_b)):
                rows.append((g, yr, 0, 0, 1))
    df = pd.DataFrame(rows, columns=["gw", "t", "intra", "intra_war", "inter"])
    return df.groupby(["gw", "t"], as_index=False).max()


def fetch_acd(version: str = "26.1") -> tuple[pd.DataFrame, dict]:
    v = version.replace(".", "")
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
                raw = pd.read_csv(io.BytesIO(z.read(name)), low_memory=False)
        else:
            raw = pd.read_csv(d.path, low_memory=False)
        df = parse_acd(raw)
        return df, {"url": url, "sha256": d.sha256, "bytes": d.bytes, "last_modified": d.last_modified,
                    "conflict_years": len(raw), "first_year": int(raw["year"].min()),
                    "last_year": int(raw["year"].max()), "version": version}
    raise SourceUnavailable(f"UCDP/PRIO ACD {version} not found: {last}")


# ----------------------------------------------------------------------- HX001 features
def _years_since(flags: np.ndarray) -> np.ndarray:
    """Years since the last 1 up to and including this row (0 if this row is 1); NaN if none."""
    out = np.full(len(flags), np.nan)
    last = None
    for i, f in enumerate(flags):
        if f == 1:
            last = i
        out[i] = np.nan if last is None else i - last
    return out


def build_panel(backbone: pd.DataFrame, acd: pd.DataFrame, data_first_year: int = 1946,
                short_window: int = 10) -> pd.DataFrame:
    """State-year panel with conflict status and memory features computed from data dated t or
    earlier. Rows before `data_first_year` are dropped (ACD starts in 1946)."""
    df = backbone[backbone["t"] >= data_first_year].merge(acd, on=["gw", "t"], how="left")
    for c in ("intra", "intra_war", "inter"):
        df[c] = df[c].fillna(0).astype(int)
    df = df.sort_values(["gw", "t"]).reset_index(drop=True)
    feats = []
    for gw, g in df.groupby("gw", sort=False):
        f = g["intra"].to_numpy()
        ys = _years_since(f)
        # observed years for this state since the data start (left-censored before 1946)
        obs = np.arange(1, len(g) + 1)
        cum = np.cumsum(f)
        onset = np.r_[f[0], (f[1:] == 1) & (f[:-1] == 0)].astype(int)
        roll = pd.Series(f).rolling(short_window, min_periods=1).sum().to_numpy()
        feats.append(pd.DataFrame({
            "years_since_intra_short": np.where(np.isnan(ys) | (ys > short_window), short_window, ys),
            "intra_years_short": roll,
            "years_since_intra_long": np.where(np.isnan(ys), obs, ys),
            "never_intra": (cum == 0).astype(int),
            "intra_share_long": cum / obs,
            "intra_episodes_long": np.cumsum(onset),
            "observed_years": obs,
        }, index=g.index))
    df = df.join(pd.concat(feats))
    df["unit"] = df["gw"]
    return df


SHORT_FEATURES = ("intra", "intra_war", "inter", "years_since_intra_short", "intra_years_short")
LONG_FEATURES = SHORT_FEATURES + ("years_since_intra_long", "never_intra", "intra_share_long",
                                  "intra_episodes_long", "state_age")


# ------------------------------------------------------------- open-licence indicators (HX002)
OWID_SERIES = {  # OWID grapher slug -> column name. V-Dem (CC BY-SA 4.0) as processed by OWID (CC BY 4.0).
    "electoral-democracy-index": "polyarchy",
    "liberal-democracy-index": "libdem",
    "political-regime": "row",  # Regimes of the World (0 closed autocracy .. 3 liberal democracy), from V-Dem
}
ROW_LABELS = {"closed autocracy": 0, "electoral autocracy": 1, "electoral democracy": 2, "liberal democracy": 3}
OWID_URL = "https://ourworldindata.org/grapher/{slug}.csv?v=1&csvType=full&useColumnShortNames=true"
MADDISON_URLS = ("https://dataverse.nl/api/access/datafile/421302", "https://dataverse.nl/api/access/datafile/421303")


def parse_owid(raw: pd.DataFrame, name: str) -> pd.DataFrame:
    """iso3, year, value from an OWID grapher CSV (OWID aggregates such as OWID_WRL dropped)."""
    cols = {c.lower(): c for c in raw.columns}
    code, year = cols.get("code"), cols.get("year")
    if code is None or year is None:
        raise ValueError("OWID file lacks Code/Year columns")
    vals = [c for c in raw.columns if c.lower() not in ("entity", "code", "year", "owid_region")
            and not c.lower().endswith(("_low", "_high", "_upp", "_lower", "_upper", "_codelow", "_codehigh"))]
    # the first mostly-numeric column (some OWID files put a text label or annotation first)
    numeric = [c for c in vals if pd.to_numeric(raw[c], errors="coerce").notna().mean() >= 0.5]
    if numeric:
        values = pd.to_numeric(raw[numeric[0]], errors="coerce")
    else:  # Regimes of the World published as labels
        labelled = [c for c in vals if raw[c].astype(str).str.strip().str.lower().isin(ROW_LABELS).mean() >= 0.5]
        if not labelled:
            raise ValueError(f"OWID file has no usable value column; columns {list(raw.columns)}, "
                             f"first row {raw.iloc[0].to_dict() if len(raw) else {}}")
        values = raw[labelled[0]].astype(str).str.strip().str.lower().map(ROW_LABELS)
    df = pd.DataFrame({"iso3": raw[code], "year": pd.to_numeric(raw[year], errors="coerce"), name: values})
    df = df[df["iso3"].astype(str).str.fullmatch(r"[A-Z]{3}") & df["year"].notna()]
    df["year"] = df["year"].astype(int)
    return df.drop_duplicates(["iso3", "year"], keep="last").reset_index(drop=True)


def fetch_owid() -> tuple[pd.DataFrame, list[dict]]:
    out, metas = None, []
    for slug, name in OWID_SERIES.items():
        url = OWID_URL.format(slug=slug)
        d = download(url, f"owid-{slug}.csv", max_age_hours=24 * 7)
        raw = pd.read_csv(d.path)
        df = parse_owid(raw, name)
        metas.append({"source": "vdem", "columns": [str(c) for c in raw.columns], "url": url, "sha256": d.sha256, "bytes": d.bytes,
                      "rows": len(df), "first_year": int(df["year"].min()), "last_year": int(df["year"].max())})
        out = df if out is None else out.merge(df, on=["iso3", "year"], how="outer")
    return out, metas


def parse_maddison(frames: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """iso3, year, gdppc, pop from the Maddison Project Database (sheet or table with
    countrycode, year, gdppc and pop columns)."""
    for df in frames.values():
        low = {str(c).lower().strip(): c for c in df.columns}
        if {"countrycode", "year", "gdppc"} <= set(low):
            out = pd.DataFrame({"iso3": df[low["countrycode"]].astype(str),
                                "year": pd.to_numeric(df[low["year"]], errors="coerce"),
                                "gdppc": pd.to_numeric(df[low["gdppc"]], errors="coerce"),
                                "pop": pd.to_numeric(df[low["pop"]], errors="coerce") if "pop" in low else np.nan})
            out = out[out["iso3"].str.fullmatch(r"[A-Z]{3}") & out["year"].notna()]
            out["year"] = out["year"].astype(int)
            return out.drop_duplicates(["iso3", "year"]).reset_index(drop=True)
    raise ValueError("no Maddison table with countrycode, year and gdppc found")


def fetch_maddison() -> tuple[pd.DataFrame, dict]:
    last = None
    for url in MADDISON_URLS:
        try:
            d = download(url, "maddison-" + url.rsplit("/", 1)[-1], max_age_hours=24 * 7)
            head = d.path.read_bytes()[:4]
            if head.startswith(b"PK"):
                frames = pd.read_excel(d.path, sheet_name=None)
            else:
                frames = {"dta": pd.read_stata(d.path, convert_categoricals=False)}
            df = parse_maddison(frames)
            return df, {"source": "maddison", "url": url, "sha256": d.sha256, "bytes": d.bytes, "rows": len(df),
                        "first_year": int(df["year"].min()), "last_year": int(df["year"].max())}
        except Exception as e:  # try the other file
            last = e
    raise SourceUnavailable(f"Maddison Project Database not readable: {last}")


def _rolling_any(s: pd.Series, k: int) -> pd.Series:
    return s.rolling(k, min_periods=1).max()


def add_indicators(panel: pd.DataFrame, owid: pd.DataFrame, mad: pd.DataFrame) -> pd.DataFrame:
    """Merge V-Dem and Maddison onto the state-year panel (by ISO3) and derive the HX002
    indicators. All values describe year t; publication lags are applied later."""
    df = panel.merge(owid.rename(columns={"year": "t"}), on=["iso3", "t"], how="left")
    df = df.merge(mad.rename(columns={"year": "t"}), on=["iso3", "t"], how="left")
    df = df.sort_values(["unit", "t"]).reset_index(drop=True)
    g = df.groupby("unit")
    df["d3_polyarchy"] = df["polyarchy"] - g["polyarchy"].shift(3)
    df["row_change"] = (df["row"] != g["row"].shift(1)).astype(float).where(df["row"].notna() & g["row"].shift(1).notna())
    df["row_change3"] = g["row_change"].transform(lambda s: _rolling_any(s, 3))
    df["log_gdppc"] = np.log(df["gdppc"])
    df["growth1"] = df["gdppc"] / g["gdppc"].shift(1) - 1
    df["growth3"] = (df["gdppc"] / g["gdppc"].shift(3)) ** (1 / 3) - 1
    df["contraction"] = (df["growth1"] <= -0.05).astype(float).where(df["growth1"].notna())
    df["contractions3"] = g["contraction"].transform(lambda s: s.rolling(3, min_periods=1).sum())
    return df


REGIME_FEATURES = ("polyarchy", "libdem", "row", "d3_polyarchy", "row_change3")
ECON_FEATURES = ("log_gdppc", "growth1", "growth3", "contractions3")
HIST_FEATURES = REGIME_FEATURES + ECON_FEATURES + ("state_age",)
