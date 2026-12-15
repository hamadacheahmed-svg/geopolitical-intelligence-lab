"""Lab country-month panel built independently from the V2 snapshot's history.json.

Deliberately simpler than Version 2's feature set: three conflict-history features only, so the
same model can be estimated identically in Python, R, Stata and SPSS.

Leakage rule: features use months <= t only; the target uses month t+1 only.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

FEATURES = ["log_sb_1", "log_sb_3", "any_sb_12"]
FEATURE_LABELS = {
    "log_sb_1": "log(1 + state-based events in month t)",
    "log_sb_3": "log(1 + state-based events in months t-2..t)",
    "any_sb_12": "1 if any state-based event in months t-11..t",
}
TARGET = "y_next"
TARGET_LABEL = "1 if at least one UCDP GED state-based event in month t+1 (V2's 30-day target)"


def build_panel(history: pd.DataFrame) -> pd.DataFrame:
    df = history.sort_values(["iso3", "month"]).copy()
    g = df.groupby("iso3", sort=False)["sb_n"]
    df["log_sb_1"] = np.log1p(df["sb_n"])
    df["log_sb_3"] = np.log1p(g.transform(lambda s: s.rolling(3, min_periods=3).sum()))
    df["any_sb_12"] = (g.transform(lambda s: s.rolling(12, min_periods=12).sum()) > 0).astype(float)
    df.loc[g.transform(lambda s: s.rolling(12, min_periods=12).count()).isna(), "any_sb_12"] = np.nan
    nxt = g.shift(-1)
    df[TARGET] = (nxt > 0).astype(float).where(nxt.notna())
    out = df.dropna(subset=FEATURES + [TARGET]).copy()
    out[TARGET] = out[TARGET].astype(int)
    out["month"] = out["month"].astype(str)
    out["year"] = out["month"].str[:4].astype(int)
    return out[["iso3", "month", "year", "sb_n", *FEATURES, TARGET]].reset_index(drop=True)
