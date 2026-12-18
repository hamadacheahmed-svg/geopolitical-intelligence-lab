"""Observed coverage: what a file really contains, compared with what its owner states.

The inventory records the coverage an owner *states*. Before a source is used, the lab measures
the coverage it *observes* in the file, because the two often differ (later start for some
countries, missing years, truncated last year)."""

from __future__ import annotations

import re

import pandas as pd

YEAR_NAMES = ("year", "yr", "date", "start_date", "startdate", "start_year", "styear")
UNIT_NAMES = ("iso3", "iso", "country_text_id", "countrycode", "ccode", "gwno", "gwno_loc", "cowcode",
              "statenme", "country", "country_name", "location", "entity", "code")


def guess_columns(df: pd.DataFrame) -> tuple[str | None, str | None]:
    """Best guess of the year and unit columns, by name."""
    low = {str(c).lower().strip(): c for c in df.columns}
    year = next((low[n] for n in YEAR_NAMES if n in low), None)
    unit = next((low[n] for n in UNIT_NAMES if n in low), None)
    return year, unit


def to_year(s: pd.Series) -> pd.Series:
    num = pd.to_numeric(s, errors="coerce")
    if num.notna().mean() > 0.9 and num.dropna().between(1000, 2100).mean() > 0.9:
        return num
    found = s.astype(str).str.extract(r"((?:1[0-9]|20)\d\d)")[0]
    return pd.to_numeric(found, errors="coerce")


def wide_years(df: pd.DataFrame) -> list[int]:
    """Years used as column names (wide files such as the World Bank inflation database)."""
    out = []
    for c in df.columns:
        m = re.fullmatch(r"\s*(?:YR|y|X)?((?:1[5-9]|20)\d\d)(?:\.0)?\s*", str(c))
        if m:
            out.append(int(m.group(1)))
    return sorted(out)


def profile(df: pd.DataFrame, year_col: str | None = None, unit_col: str | None = None,
            window: tuple[int, int] = (1926, 2026)) -> dict:
    gy, gu = guess_columns(df)
    year_col, unit_col = year_col or gy, unit_col or gu
    out = {"rows": int(len(df)), "columns": int(df.shape[1]), "year_column": year_col, "unit_column": unit_col}
    if year_col is None:
        wy = wide_years(df)
        if len(wy) >= 3:
            out.update(layout="wide", first_year=wy[0], last_year=wy[-1], units=int(len(df)),
                       year_columns=len(wy))
            first_value = df[[c for c in df.columns if str(c).strip().lstrip("YRyX").split(".")[0].isdigit()]].notna()
            out["rows_with_data_by_decade"] = {
                str(d): int(first_value[[c for c in first_value.columns
                                         if int(re.sub(r"\D", "", str(c))[:4]) // 10 * 10 == d]].any(axis=1).sum())
                for d in sorted({y // 10 * 10 for y in wy})}
            return out
        out["note"] = "no year column found"
        return out
    y = to_year(df[year_col])
    ok = y.dropna()
    if ok.empty:
        out["note"] = "year column has no readable years"
        return out
    out.update(first_year=int(ok.min()), last_year=int(ok.max()),
               rows_without_year=int(y.isna().sum()))
    dec = (ok // 10 * 10).astype(int).value_counts().sort_index()
    out["rows_by_decade"] = {str(k): int(v) for k, v in dec.items()}
    lo, hi = window
    years = set(int(v) for v in ok.unique())
    out["window_years_present"] = int(sum(1 for t in range(lo, hi + 1) if t in years))
    out["window_years_missing"] = [t for t in range(lo, hi + 1) if t not in years and t <= out["last_year"]
                                   and t >= max(lo, out["first_year"])][:50]
    if unit_col is not None:
        out["units"] = int(df[unit_col].nunique())
        per = df.assign(_y=y).dropna(subset=["_y"]).groupby(unit_col)["_y"].min()
        out["units_starting_after_window_start"] = int((per > lo).sum())
    miss = df.isna().mean()
    out["most_missing_columns"] = {str(k): round(float(v), 3) for k, v in miss.sort_values(ascending=False).head(8).items() if v > 0}
    return out


def compare(stated: dict, observed: dict) -> list[str]:
    """Differences between the owner's stated coverage and the observed file."""
    notes = []
    if "first_year" not in observed:
        return ["observed coverage unknown"]
    if stated.get("start") is not None and observed["first_year"] > stated["start"]:
        notes.append(f"file starts {observed['first_year']}, stated {stated['start']}")
    if stated.get("start") is not None and observed["first_year"] < stated["start"]:
        notes.append(f"file starts earlier ({observed['first_year']}) than stated ({stated['start']})")
    if stated.get("end") is not None and observed["last_year"] < stated["end"]:
        notes.append(f"file ends {observed['last_year']}, stated {stated['end']}")
    if stated.get("end") is not None and observed["last_year"] > stated["end"]:
        notes.append(f"file runs to {observed['last_year']}, later than stated {stated['end']}: update the inventory")
    return notes
