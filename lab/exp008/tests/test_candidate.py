"""Synthetic tests for the EXP008 candidate correction (no downloads)."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from candidate import ANNUAL, carry_forward, coherent  # noqa: E402


def _panel():
    months = pd.period_range("2020-01", "2024-12", freq="M")
    rows = []
    for iso in ("AAA", "BBB"):
        for i, m in enumerate(months):
            rows.append({"iso3": iso, "month": m, **{c: np.nan for c in ANNUAL}})
    p = pd.DataFrame(rows)
    # AAA has a value only in its first month; BBB never has one.
    p.loc[(p.iso3 == "AAA") & (p.month == months[0]), "wb_infant_mort"] = 50.0
    return p


def test_carry_forward_uses_only_earlier_values_and_stops_after_the_limit():
    p = _panel()
    out = carry_forward(p, months=36)
    a = out[out.iso3 == "AAA"].reset_index(drop=True)
    assert a.loc[0, "wb_infant_mort"] == 50.0
    assert (a.loc[1:36, "wb_infant_mort"] == 50.0).all()
    assert a.loc[37:, "wb_infant_mort"].isna().all()


def test_carry_forward_never_crosses_countries_or_fills_backwards():
    p = _panel()
    p.loc[(p.iso3 == "BBB") & (p.month == pd.Period("2022-06", "M")), "vdem_polyarchy"] = 0.4
    out = carry_forward(p, months=36)
    b = out[out.iso3 == "BBB"].set_index("month")
    assert b["wb_infant_mort"].isna().all()  # AAA's value does not leak into BBB
    assert b.loc[:"2022-05", "vdem_polyarchy"].isna().all()  # no backward fill
    assert (b.loc["2022-06":"2022-12", "vdem_polyarchy"] == 0.4).all()


def test_carry_forward_leaves_the_input_unchanged():
    p = _panel()
    before = p.copy()
    carry_forward(p, months=36)
    pd.testing.assert_frame_equal(p, before)


def _fc(rows):
    return pd.DataFrame(rows, columns=["iso3", "horizon_days", "probability", "p10", "p90"])


def test_coherent_raises_longer_horizons_to_the_shorter_ones():
    fc = _fc([("AAA", 30, 0.5, 0.4, 0.6), ("AAA", 90, 0.3, 0.2, 0.7), ("AAA", 180, 0.4, 0.1, 0.5)])
    out = coherent(fc).set_index("horizon_days")
    assert out.loc[90, "probability"] == 0.5 and out.loc[180, "probability"] == 0.5
    assert out.loc[90, "p10"] == 0.4 and out.loc[180, "p10"] == 0.4
    assert out.loc[90, "p90"] == 0.7 and out.loc[180, "p90"] == 0.7
    assert out.loc[30].tolist()[1:] == [0.5, 0.4, 0.6]


def test_coherent_leaves_coherent_forecasts_alone_and_never_lowers():
    fc = _fc([("BBB", 30, 0.1, 0.05, 0.2), ("BBB", 90, 0.2, 0.1, 0.3), ("BBB", 180, 0.3, 0.2, 0.4),
              ("CCC", 180, 0.9, 0.8, 0.95), ("CCC", 30, 0.95, 0.9, 0.99), ("CCC", 90, 0.92, 0.85, 0.97)])
    out = coherent(fc)
    b = out[out.iso3 == "BBB"].sort_values("horizon_days")
    assert b["probability"].tolist() == [0.1, 0.2, 0.3]
    merged = fc.merge(out, on=["iso3", "horizon_days"], suffixes=("_in", "_out"))
    for c in ("probability", "p10", "p90"):
        assert (merged[f"{c}_out"] >= merged[f"{c}_in"]).all()
    c = out[out.iso3 == "CCC"].set_index("horizon_days")
    assert c.loc[90, "probability"] == 0.95 and c.loc[180, "probability"] == 0.95
