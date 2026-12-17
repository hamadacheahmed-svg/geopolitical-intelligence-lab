"""Country-month panel, features and targets.

Leakage rules (see docs/v2/FORECASTING_METHODOLOGY.md):
* A row for month t describes what was knowable at the END of month t.
* Conflict features use only months <= t.
* Annual indicators are used only once published: World Bank year y from 1 July
  of y+1; V-Dem year y from 1 April of y+1.
* The target for t uses months t+1 .. t+H only, and exists only when t+H is no
  later than the data cutoff month.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from . import config

HISTORY_START = "1989-01"  # GED begins in 1989; used to build lagged features

FEATURES = [
    "sb_events_1", "sb_events_3", "sb_events_12", "sb_fat_1", "sb_fat_12",
    "sb_any_1", "sb_any_3", "sb_any_12", "sb_months_since", "sb_decay",
    "ns_events_12", "os_events_12", "os_fat_12",
    "wb_log_pop", "wb_log_gdppc", "wb_gdp_growth", "wb_infant_mort",
    "vdem_polyarchy", "vdem_libdem",
]
FEATURE_LABELS = {
    "sb_events_1": "State-based events, last month (log)",
    "sb_events_3": "State-based events, last 3 months (log)",
    "sb_events_12": "State-based events, last 12 months (log)",
    "sb_fat_1": "State-based fatalities, last month (log)",
    "sb_fat_12": "State-based fatalities, last 12 months (log)",
    "sb_any_1": "Any state-based event last month",
    "sb_any_3": "Any state-based event in last 3 months",
    "sb_any_12": "Any state-based event in last 12 months",
    "sb_months_since": "Months since last state-based event (capped at 240)",
    "sb_decay": "Recency of state-based violence (12-month half-life)",
    "ns_events_12": "Non-state events, last 12 months (log)",
    "os_events_12": "One-sided violence events, last 12 months (log)",
    "os_fat_12": "One-sided violence fatalities, last 12 months (log)",
    "wb_log_pop": "Population (log)",
    "wb_log_gdppc": "GDP per capita, constant US$ (log)",
    "wb_gdp_growth": "GDP growth, %",
    "wb_infant_mort": "Infant mortality per 1,000",
    "vdem_polyarchy": "V-Dem electoral democracy index",
    "vdem_libdem": "V-Dem liberal democracy index",
}


def month_range(start: str, end: pd.Period) -> pd.PeriodIndex:
    return pd.period_range(pd.Period(start, "M"), end, freq="M")


def monthly_counts(events: pd.DataFrame, isos: list[str], months: pd.PeriodIndex) -> pd.DataFrame:
    """Events and best-estimate fatalities by country, month and violence type.
    Country-months with no events are explicit zeros (GED is exhaustive within
    its coverage)."""
    ev = events[events["iso3"].isin(isos)].copy()
    ev["month"] = ev["date_start"].dt.to_period("M")
    ev = ev[ev["month"].between(months[0], months[-1])]
    grid = pd.MultiIndex.from_product([isos, months], names=["iso3", "month"])
    out = pd.DataFrame(index=grid)
    for tov, tag in ((1, "sb"), (2, "ns"), (3, "os")):
        g = ev[ev["type_of_violence"] == tov].groupby(["iso3", "month"])
        out[f"{tag}_n"] = g.size().reindex(grid, fill_value=0).astype("int64")
        out[f"{tag}_f"] = pd.to_numeric(g["best"].sum().reindex(grid, fill_value=0)).astype("float64")
    return out.reset_index()


def _roll(s: pd.Series, by: pd.Series, w: int) -> pd.Series:
    return s.groupby(by).transform(lambda x: x.rolling(w, min_periods=1).sum())


def _asof_year(months: pd.Series, publish_month: int) -> pd.Series:
    """Latest data year published by the start of each month."""
    y, m = months.dt.year, months.dt.month
    return np.where(m >= publish_month, y - 1, y - 2)


def forward_any(p: pd.DataFrame, column: str, h: int, cutoff_m: pd.Period) -> pd.Series:
    """1.0 if the monthly count `column` is above zero in any of months t+1 .. t+h, 0.0 if not,
    NaN where that window is not fully observed by the cutoff. Any count column in the panel
    (sb_n, ns_n, os_n) can define a target this way (see ewlab/domains.py)."""
    fwd = p.groupby("iso3")[column].transform(
        lambda x: x[::-1].rolling(h, min_periods=h).sum()[::-1].shift(-1))
    y = (fwd > 0).astype(float)
    y[p["month"] > cutoff_m - h] = np.nan  # outcome window not yet observed
    return y


def build(events: pd.DataFrame, countries: pd.DataFrame, wb: pd.DataFrame | None,
          vdem: pd.DataFrame | None, cutoff: pd.Timestamp) -> pd.DataFrame:
    cutoff_m = pd.Period(cutoff, "M")
    isos = sorted(countries["iso3"])
    months = month_range(HISTORY_START, cutoff_m)
    p = monthly_counts(events, isos, months).sort_values(["iso3", "month"]).reset_index(drop=True)
    by = p["iso3"]
    log = np.log1p
    p["sb_events_1"] = log(p["sb_n"])
    p["sb_events_3"] = log(_roll(p["sb_n"], by, 3))
    p["sb_events_12"] = log(_roll(p["sb_n"], by, 12))
    p["sb_fat_1"] = log(p["sb_f"])
    p["sb_fat_12"] = log(_roll(p["sb_f"], by, 12))
    p["sb_any_1"] = (p["sb_n"] > 0).astype(int)
    p["sb_any_3"] = (_roll(p["sb_n"], by, 3) > 0).astype(int)
    p["sb_any_12"] = (_roll(p["sb_n"], by, 12) > 0).astype(int)
    idx = p.groupby("iso3").cumcount()
    last = idx.where(p["sb_n"] > 0).groupby(by).ffill()
    p["sb_months_since"] = (idx - last).fillna(240).clip(upper=240)
    p["sb_decay"] = np.power(0.5, p["sb_months_since"] / 12)
    p["ns_events_12"] = log(_roll(p["ns_n"], by, 12))
    p["os_events_12"] = log(_roll(p["os_n"], by, 12))
    p["os_fat_12"] = log(_roll(p["os_f"], by, 12))

    ts = p["month"].dt.to_timestamp()
    p["wb_year"] = _asof_year(ts, 7)
    p["vdem_year"] = _asof_year(ts, 4)
    wb_map = {"SP.POP.TOTL": "wb_log_pop", "NY.GDP.PCAP.KD": "wb_log_gdppc",
              "NY.GDP.MKTP.KD.ZG": "wb_gdp_growth", "SP.DYN.IMRT.IN": "wb_infant_mort"}
    for code, col in wb_map.items():
        p[col] = np.nan
        if wb is not None and not wb.empty:
            s = wb[wb["indicator"] == code].set_index(["iso3", "year"])["value"]
            if col in ("wb_log_pop", "wb_log_gdppc"):
                s = np.log(s.clip(lower=1))
            p[col] = s.reindex(pd.MultiIndex.from_arrays([p["iso3"], p["wb_year"]])).values
    for var, col in (("v2x_polyarchy", "vdem_polyarchy"), ("v2x_libdem", "vdem_libdem")):
        p[col] = np.nan
        if vdem is not None and not vdem.empty:
            s = vdem[vdem["indicator"] == var].set_index(["iso3", "year"])["value"]
            p[col] = s.reindex(pd.MultiIndex.from_arrays([p["iso3"], p["vdem_year"]])).values

    # Targets: any state-based event in months t+1 .. t+H.
    for days, h in config.HORIZONS.items():
        p[f"y_{days}"] = forward_any(p, "sb_n", h, cutoff_m)

    p = p[p["month"] >= pd.Period(config.PANEL_START, "M")].reset_index(drop=True)
    return p
