"""EXP008 candidate correction for the 180-day fault (lab only; see PROTOCOL.md).

Nothing in the production pipeline imports this module.
"""
from __future__ import annotations

import pandas as pd

ANNUAL = ["wb_log_pop", "wb_log_gdppc", "wb_gdp_growth", "wb_infant_mort", "vdem_polyarchy", "vdem_libdem"]
HORIZON_ORDER = (30, 90, 180)


def carry_forward(panel: pd.DataFrame, months: int = 36) -> pd.DataFrame:
    """C1: fill a missing annual indicator with the same country's latest earlier value, for at most
    `months` rows (one row per month). Returns a copy; the input is not changed."""
    out = panel.sort_values(["iso3", "month"]).copy()
    out[ANNUAL] = out.groupby("iso3", sort=False)[ANNUAL].ffill(limit=months)
    return out.loc[panel.index]


def coherent(fc: pd.DataFrame, cols=("probability", "p10", "p90")) -> pd.DataFrame:
    """C2: within each country, raise each longer horizon to the shorter horizon's value where it is
    lower (running maximum over 30, 90, 180 days), separately for each column. Returns a copy."""
    out = fc.copy()
    order = out["horizon_days"].map({h: i for i, h in enumerate(HORIZON_ORDER)})
    out = out.assign(_o=order).sort_values(["iso3", "_o"])
    for c in cols:
        if c in out:
            out[c] = out.groupby("iso3", sort=False)[c].cummax()
    return out.drop(columns="_o").loc[fc.index]
