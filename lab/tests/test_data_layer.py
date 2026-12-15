"""Panel construction (leakage rules), validation rules, provenance rules, snapshot reader."""

import json

import numpy as np
import pandas as pd
import pytest

from geolab import provenance
from geolab.config import load_config
from geolab.engines.gephi import actor_graph
from geolab.panel import FEATURES, TARGET, build_panel
from geolab.sources.snapshot import Snapshot
from geolab.validation import validate_events, validate_forecasts, validate_panel


def _history(counts, iso3="AAA"):
    months = pd.period_range("2020-01", periods=len(counts), freq="M")
    return pd.DataFrame({"iso3": iso3, "month": months, "sb_n": counts, "sb_f": 0, "ns_n": 0, "os_n": 0})


def test_panel_target_is_next_month_and_features_use_past_only():
    counts = [0] * 12 + [5, 0, 0, 3]
    p = build_panel(_history(counts))
    first = p.iloc[0]  # month index 11 (first with a full 12-month window)
    assert first["month"] == "2020-12"
    assert first[TARGET] == 1  # month 12 has 5 events
    assert first["log_sb_1"] == 0 and first["any_sb_12"] == 0  # month 12 not leaked into features
    assert p["month"].iloc[-1] == "2021-03"  # last month has no observable target and is dropped
    assert not p[FEATURES + [TARGET]].isna().any().any()


def test_panel_validation_catches_problems():
    bad = pd.concat([_history([1, 2]), _history([1, 2])])
    assert not validate_panel(bad).ok
    neg = _history([1, -1])
    assert not validate_panel(neg).ok


def test_forecast_validation():
    ok = pd.DataFrame({"iso3": ["AFG"], "horizon_days": [30], "probability": [0.5], "p10": [0.4], "p90": [0.6]})
    assert validate_forecasts(ok).ok
    bad = ok.assign(probability=[1.5], iso3=["af"])
    assert len(validate_forecasts(bad).errors) >= 2
    assert not validate_forecasts(ok.iloc[0:0]).ok


def test_event_validation():
    ev = pd.DataFrame({"id": [1, 1], "iso3": ["AFG"] * 2, "latitude": [10, 95], "longitude": [0, 0],
                       "date_start": ["2026-01-01"] * 2, "type_of_violence": [1, 4]})
    assert len(validate_events(ev).errors) == 3


def test_manifest_requires_all_provenance_fields(tmp_path):
    m = provenance.Manifest(run_id="r", experiment="e", lab_model_version="lab-x")
    with pytest.raises(ValueError, match="missing required provenance"):
        m.write(tmp_path)
    for f in provenance.REQUIRED_FIELDS:
        setattr(m, f, ["x"] if f in ("sources", "assumptions", "confidence_and_limitations")
                else ({"python": "3"} if f == "software" else "x"))
    m.write(tmp_path)
    assert json.loads((tmp_path / "manifest.json").read_text())["status"] == "experimental"
    m.lab_model_version = "ew-cm-sb-1.0.0"  # production namespace is refused
    with pytest.raises(ValueError):
        m.write(tmp_path)


def test_snapshot_reader_on_real_snapshot():
    cfg = load_config()
    snap = Snapshot(cfg.snapshot_dir)
    if not (cfg.snapshot_dir / "history.json").exists():
        pytest.skip("snapshot not present")
    fc = snap.forecasts()
    hist = snap.history_panel()
    assert validate_forecasts(fc).ok
    assert validate_panel(hist).ok
    assert set(fc["iso3"]) <= set(hist["iso3"])  # complete universe


def test_actor_graph():
    ev = pd.DataFrame({"side_a": ["A", "A", "B"], "side_b": ["B", "B", "C"], "best": [1, 2, 3],
                       "type_of_violence": [1, 1, 2], "iso3": ["X", "X", "Y"]})
    g = actor_graph(ev)
    assert g["A"]["B"]["weight"] == 2 and g.nodes["B"]["events"] == 3
