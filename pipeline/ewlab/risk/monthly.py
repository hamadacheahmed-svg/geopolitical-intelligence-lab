"""Country-month panel for the political-violence targets (PV-NS, PV-OS), built on the production
panel (same leakage rules) plus features for non-state and one-sided violence."""

from __future__ import annotations

import numpy as np
import pandas as pd

from .. import panel as panel_mod

H = 3  # months (the 90-day horizon)


def _roll(s, by, w):
    return s.groupby(by).transform(lambda x: x.rolling(w, min_periods=1).sum())


def build(events, countries, wb, vdem, cutoff) -> pd.DataFrame:
    p = panel_mod.build(events, countries, wb, vdem, cutoff)
    by = p["iso3"]
    idx = p.groupby("iso3").cumcount()
    for tag in ("ns", "os"):
        n = p[f"{tag}_n"]
        p[f"{tag}_events_1"] = np.log1p(n)
        p[f"{tag}_events_3"] = np.log1p(_roll(n, by, 3))
        p[f"{tag}_any_12"] = (_roll(n, by, 12) > 0).astype(int)
        last = idx.where(n > 0).groupby(by).ffill()
        p[f"{tag}_months_since"] = (idx - last).fillna(240).clip(upper=240)
    # Months before PANEL_START are dropped by the production builder, so "months since" is
    # counted from 2000; capped at 240 like the production feature.
    cm = pd.Period(cutoff, "M")
    p["y_PV-NS"] = panel_mod.forward_any(p, "ns_n", H, cm)
    p["y_PV-OS"] = panel_mod.forward_any(p, "os_n", H, cm)
    p["period"] = p["month"].astype(str)
    return p
