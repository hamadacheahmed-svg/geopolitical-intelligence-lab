"""Country identifiers. Everything is standardised to ISO 3166-1 alpha-3.

* UCDP uses Gleditsch-Ward (GW) state numbers.
* GDELT 1.0 uses FIPS 10-4 two-letter codes.
* The World Bank and Our World in Data use ISO3 (plus aggregates we drop).
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import pandas as pd

REF = Path(__file__).parent / "reference"

# GW numbers that country_converter does not resolve, or resolves to a
# historical state, mapped to the present-day ISO3 successor used here.
GW_OVERRIDES = {
    345: "SRB",  # Yugoslavia / Serbia and Montenegro / Serbia
    340: "SRB",  # Serbia (some releases)
    347: "XKX",  # Kosovo (World Bank code)
    260: "DEU",  # German Federal Republic
    678: "YEM",  # Yemen (Arab Republic of Yemen code used for unified Yemen)
    816: "VNM",  # Vietnam (Democratic Republic)
    626: "SSD",  # South Sudan
}


@lru_cache(maxsize=1)
def _coco():
    import logging

    import country_converter as coco

    logging.getLogger("country_converter").setLevel(logging.ERROR)
    return coco.CountryConverter()


def convert_codes(codes: list[int], src: str) -> dict[int, str | None]:
    """country_converter lookup returning None (not the input) for unknown codes."""
    if not codes:
        return {}
    conv = _coco().convert([str(c) for c in codes], src=src, to="ISO3", not_found=None)
    if isinstance(conv, str):
        conv = [conv]
    return {c: (v if isinstance(v, str) and len(v) == 3 and v.isalpha() and v.isupper() else None)
            for c, v in zip(codes, conv)}


def gw_to_iso3(codes) -> pd.Series:
    """Map an iterable of GW numbers to ISO3 (None where unknown)."""
    s = pd.Series(list(codes))
    uniq = sorted({int(c) for c in s.dropna().unique()})
    table = convert_codes(uniq, "GWcode")
    table.update(GW_OVERRIDES)
    return s.map(lambda c: table.get(int(c)) if pd.notna(c) else None)


@lru_cache(maxsize=1)
def fips_table() -> dict[str, str]:
    df = pd.read_csv(REF / "fips_iso3.csv", comment="#", keep_default_na=False)
    return dict(zip(df.fips, df.iso3))


def fips_to_iso3(codes) -> pd.Series:
    t = fips_table()
    return pd.Series(list(codes)).map(lambda c: t.get(c) if isinstance(c, str) else None)


def countries_from_world_bank(payload: list) -> pd.DataFrame:
    """Turn the World Bank /country response into the country universe.

    Aggregates (regions, income groups) have region id "NA" and are dropped.
    """
    rows = []
    for c in payload:
        if c.get("region", {}).get("id") in (None, "", "NA"):
            continue
        iso3 = c.get("id")
        if not iso3 or len(iso3) != 3:
            continue
        rows.append({
            "iso3": iso3,
            "name": c.get("name"),
            "wb_region": c.get("region", {}).get("value"),
            "income_group": c.get("incomeLevel", {}).get("value"),
            "lat": float(c["latitude"]) if c.get("latitude") else None,
            "lon": float(c["longitude"]) if c.get("longitude") else None,
        })
    df = pd.DataFrame(rows).drop_duplicates("iso3").sort_values("iso3").reset_index(drop=True)
    # Readable short names ("Iran" rather than "Iran, Islamic Rep."); World Bank name kept as fallback.
    short = _coco().convert(list(df["iso3"]), src="ISO3", to="name_short", not_found=None)
    short = [short] if isinstance(short, str) else short
    df["name"] = [s if isinstance(s, str) and s != i else n for s, i, n in zip(short, df["iso3"], df["name"])]
    return df
