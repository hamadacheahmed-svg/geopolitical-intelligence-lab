"""Test fixtures. ALL DATA HERE IS SYNTHETIC: generated to exercise the code,
not real conflict events. Nothing from these fixtures is ever published."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

GW = {"AAA": 2, "BBB": 365, "CCC": 770, "DDD": 750, "EEE": 816, "FFF": 260}
ISO_OF_GW = {2: "USA", 365: "RUS", 770: "PAK", 750: "IND", 816: "VNM", 260: "DEU"}


def ged_row(i, gw, date, tov=1, best=1, **kw):
    r = {"id": i, "type_of_violence": tov, "conflict_name": "Synthetic conflict", "dyad_name": "A - B",
         "side_a": "Side A", "side_b": "Side B", "country": "Synthetic", "country_id": gw,
         "date_start": date, "date_end": date, "best": best, "low": best, "high": best,
         "latitude": 10.0, "longitude": 20.0, "where_prec": 1, "date_prec": 1,
         "deaths_civilians": 0, "source_headline": "synthetic", "where_description": "x", "adm_1": "y"}
    r.update(kw)
    return r


@pytest.fixture
def synthetic_events() -> pd.DataFrame:
    """Six fake countries, 1989-2020. Country risk differs so models can learn."""
    rng = np.random.default_rng(0)
    rows, i = [], 1
    rates = {770: 0.7, 750: 0.5, 365: 0.25, 816: 0.05, 2: 0.0, 260: 0.0}
    for gw, rate in rates.items():
        state = 0
        for m in pd.period_range("1989-01", "2020-12", freq="M"):
            state = 1 if rng.random() < (0.85 if state else rate * 0.3) else 0
            if state:
                for _ in range(rng.integers(1, 4)):
                    rows.append(ged_row(i, gw, m.to_timestamp().strftime("%Y-%m-%d"), tov=1,
                                        best=int(rng.integers(1, 30))))
                    i += 1
            if rng.random() < rate * 0.2:
                rows.append(ged_row(i, gw, m.to_timestamp().strftime("%Y-%m-%d"), tov=3, best=2))
                i += 1
    return pd.DataFrame(rows)


@pytest.fixture
def countries() -> pd.DataFrame:
    return pd.DataFrame({"iso3": sorted(ISO_OF_GW.values()), "name": sorted(ISO_OF_GW.values()),
                         "wb_region": "Synthetic", "income_group": "Synthetic", "lat": 0.0, "lon": 0.0})
