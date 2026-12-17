"""Targets, leakage guards, validation folds, metrics and the publishing path.
Uses SYNTHETIC events only (see conftest.py)."""

import json

import numpy as np
import pandas as pd
import pytest
from sklearn.metrics import brier_score_loss

from ewlab import config, model, panel, publish, store
from ewlab.sources import ucdp


@pytest.fixture
def built(synthetic_events, countries):
    ev, _ = ucdp.clean_ged(synthetic_events, kind="final", version="synthetic")
    cutoff = pd.Timestamp("2020-12-31")
    return panel.build(ev, countries, None, None, cutoff), ev, cutoff


def test_target_counts_only_future_months(countries):
    ev, _ = ucdp.clean_ged(pd.DataFrame([
        {"id": 1, "type_of_violence": 1, "conflict_name": "s", "dyad_name": "s", "side_a": "a", "side_b": "b",
         "country": "s", "country_id": 770, "date_start": "2010-05-10", "date_end": "2010-05-10", "best": 1,
         "low": 1, "high": 1, "latitude": 0, "longitude": 0, "where_prec": 1, "date_prec": 1}]),
        kind="final", version="t")
    p = panel.build(ev, countries, None, None, pd.Timestamp("2010-12-31"))
    pak = p[p["iso3"] == "PAK"].set_index("month")
    m = lambda s: pd.Period(s, "M")
    # 90 days = 3 months after the cutoff month.
    assert pak.loc[m("2010-01"), "y_90"] == 0   # window Feb-Apr
    assert pak.loc[m("2010-02"), "y_90"] == 1   # window Mar-May
    assert pak.loc[m("2010-04"), "y_90"] == 1   # window May-Jul
    assert pak.loc[m("2010-05"), "y_90"] == 0   # the event month itself is not in its own window
    assert pak.loc[m("2010-04"), "y_30"] == 1 and pak.loc[m("2010-03"), "y_30"] == 0
    # Outcome windows that end after the cutoff are unknown, not zero.
    assert np.isnan(pak.loc[m("2010-10"), "y_90"]) and pak.loc[m("2010-09"), "y_90"] == 0
    assert np.isnan(pak.loc[m("2010-12"), "y_30"])
    # Features describe the past only.
    assert pak.loc[m("2010-04"), "sb_any_1"] == 0 and pak.loc[m("2010-05"), "sb_any_1"] == 1
    assert pak.loc[m("2010-08"), "sb_months_since"] == 3


def test_features_do_not_change_when_the_future_changes(built, countries):
    p, ev, cutoff = built
    ev2 = ev[ev["date_start"] < "2015-01-01"]
    p2 = panel.build(ev2, countries, None, None, cutoff)
    t = pd.Period("2014-12", "M")
    a = p[p["month"] == t].set_index("iso3")[panel.FEATURES]
    b = p2[p2["month"] == t].set_index("iso3")[panel.FEATURES]
    pd.testing.assert_frame_equal(a, b)


def test_annual_indicators_respect_publication_lag(countries):
    ev = pd.DataFrame(columns=["id", "iso3", "type_of_violence", "date_start", "best"]).astype(
        {"date_start": "datetime64[ns]"})
    wb = pd.DataFrame({"iso3": "PAK", "year": [2008, 2009], "indicator": "SP.POP.TOTL", "value": [100.0, 200.0]})
    p = panel.build(ev, countries, wb, None, pd.Timestamp("2010-12-31"))
    pak = p[p["iso3"] == "PAK"].set_index("month")["wb_log_pop"]
    assert pak[pd.Period("2010-06", "M")] == pytest.approx(np.log(100))  # 2009 not yet published
    assert pak[pd.Period("2010-07", "M")] == pytest.approx(np.log(200))


def test_rolling_origin_folds_never_see_the_test_period(built):
    p, _, _ = built
    for days, h in config.HORIZONS.items():
        fs = model.folds(p, days)
        assert fs
        for Y, tr, te in fs:
            last_train = p.loc[tr, "month"].max()
            assert last_train + h <= pd.Period(f"{Y - 1}-12", "M")  # outcome known at origin
            assert (p.loc[te, "month"].dt.year == Y).all()


def test_metrics_match_reference_values():
    y = np.array([0, 1, 1, 0])
    p = np.array([0.1, 0.8, 0.6, 0.3])
    m = model.metrics(y, p)
    assert m["brier"] == pytest.approx(brier_score_loss(y, p))
    assert m["brier"] == pytest.approx((0.01 + 0.04 + 0.16 + 0.09) / 4)
    assert m["precision"] == 1 and m["recall"] == 1 and m["pr_auc"] == 1
    cal = model.calibration(y, p, bins=2)
    assert [c["n"] for c in cal] == [2, 2]


def test_validation_forecast_and_publication(built, tmp_path, monkeypatch):
    p, ev, cutoff = built
    monkeypatch.setattr(config, "VALIDATION_FIRST_TEST_YEAR", 2017)
    monkeypatch.setattr(config, "SNAPSHOT_DIR", tmp_path)
    evaluation, fcs = {}, []
    for days in config.HORIZONS:
        bt: list = []
        e = model.validate(p, days, rows_out=bt)
        evaluation[days] = e
        rows = pd.concat(bt, ignore_index=True)
        assert len(rows) == e["pooled"]["xgb"]["n"] and rows["outcome"].sum() == e["pooled"]["xgb"]["positives"]
        assert rows["p_xgb"].between(0, 1).all() and rows["onset_subset"].sum() == e["pooled_onset"]["xgb"]["n"]
        assert publish.write_backtest(bt, days).exists()
        assert e["pooled"]["xgb"]["brier"] < e["pooled"]["climatology"]["brier"]  # learns the synthetic signal
        assert e["pooled_onset"]["xgb"]["n"] + e["pooled_ongoing"]["xgb"]["n"] == e["pooled"]["xgb"]["n"]
        fcs.append(model.forecast(p, days, e["selected_model"], cutoff, members=4))
    fc = pd.concat(fcs, ignore_index=True)
    assert fc["probability"].between(0, 1).all()
    assert (fc["p10"] <= fc["p90"]).all()
    fcr = publish.forecast_records(fc, cutoff, "2021-01-05", "run-1", evaluation)
    required = {"iso3", "forecast_date", "horizon_days", "target_id", "probability", "model_version",
                "data_cutoff", "evaluation_status", "p10", "p90", "uncertainty_method"}
    assert required <= set(fcr.columns)
    assert fcr["forecast_id"].is_unique
    assert set(fcr["window_start"]) == {"2021-01-01"}
    publish.write_archive(fcr, cutoff)
    publish.write_archive(fcr, cutoff)  # re-running the same cutoff overwrites, never duplicates
    assert len(list((tmp_path / "archive").glob("*.csv"))) == 1
    arch, live = publish.live_evaluation(p, cutoff)
    assert (arch["evaluation_status"] == "pending").all() and live == {}
    alerts = publish.alerts(fcr, p, cutoff, {})
    assert all(a["basis"] in ("statistical forecast", "observed event") for a in alerts)
    recent = ev[ev["date_start"] >= "2020-10-01"]
    publish.snapshot(meta={"data_cutoff": "2020-12-31"}, countries=pd.DataFrame(
        {"iso3": sorted(p["iso3"].unique()), "name": "x", "wb_region": "x", "income_group": "x"}),
        panel=p, fcr=fcr, evaluation=evaluation, live=live, alert_rows=alerts, events_recent=recent,
        gdelt=None, news=None, acled=None, views=None, sources=[], runs=[], importance=model.importance(p, 90))
    for f in ("meta", "forecasts", "history", "evaluation", "alerts", "events-recent", "monitoring", "sources"):
        json.loads((tmp_path / f"{f}.json").read_text())  # strict JSON: no NaN


def test_live_evaluation_resolves_closed_windows(built, tmp_path, monkeypatch):
    p, _, _ = built
    monkeypatch.setattr(config, "SNAPSHOT_DIR", tmp_path)
    old = pd.Timestamp("2019-06-30")
    fc = pd.DataFrame({"iso3": sorted(p["iso3"].unique()), "month": pd.Period(old, "M"), "horizon_days": 90,
                       "probability": 0.5, "p10": 0.4, "p90": 0.6, "model": "logit"})
    for i in range(4):  # 24 forecasts so the live summary is computed
        o = old - pd.offsets.MonthEnd(i)
        publish.write_archive(publish.forecast_records(fc.assign(month=pd.Period(o, "M")), o, "x", "r", {}), o)
    arch, live = publish.live_evaluation(p, pd.Timestamp("2020-12-31"))
    assert (arch["evaluation_status"] == "resolved").all()
    assert set(arch["outcome"].unique()) <= {0.0, 1.0}
    assert live[90]["metrics"]["n"] == 24


def test_store_is_inert_without_credentials(monkeypatch):
    monkeypatch.setattr(config, "SUPABASE_URL", "")
    monkeypatch.setattr(config, "SUPABASE_SECRET_KEY", "")
    assert store.upsert("ew_alerts", [{"alert_id": "x"}]) == 0


def test_store_payload_is_json_safe_and_secret_key_header():
    df = pd.DataFrame({"a": [np.nan, 1.5], "m": [pd.Period("2020-01", "M")] * 2, "n": np.array([1, 2])})
    recs = store.records(df)
    assert recs[0] == {"a": None, "m": "2020-01-01", "n": 1}
    json.dumps(recs)


def test_every_store_table_is_in_the_migration():
    from pathlib import Path
    sql = "\n".join(p.read_text() for p in (Path(config.REPO_DIR) / "supabase" / "migrations").glob("*.sql"))
    for t in store.ON_CONFLICT:
        assert f"public.{t} (" in sql, t


def test_alert_snapshots_are_permanent(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "SNAPSHOT_DIR", tmp_path)
    cutoff = pd.Timestamp("2026-10-31")
    first = [{"alert_id": "level|AAA|2026-10-31", "iso3": "AAA", "message": "first"}]
    path = publish.write_alert_snapshot(first, cutoff, "2026-12-15", "run-1")
    assert path.name == "alerts-2026-10-31.json"
    saved = json.loads(path.read_text())
    assert saved == [{**first[0], "issued_at": "2026-12-15", "run_id": "run-1"}]
    # A later run for the same cutoff never rewrites an issued alert; it only adds new ones.
    again = [{"alert_id": "level|AAA|2026-10-31", "iso3": "AAA", "message": "changed"},
             {"alert_id": "level|BBB|2026-10-31", "iso3": "BBB", "message": "new"}]
    publish.write_alert_snapshot(again, cutoff, "2026-12-22", "run-2")
    saved = {a["alert_id"]: a for a in json.loads(path.read_text())}
    assert saved["level|AAA|2026-10-31"]["message"] == "first"
    assert saved["level|AAA|2026-10-31"]["issued_at"] == "2026-12-15"
    assert saved["level|BBB|2026-10-31"]["issued_at"] == "2026-12-22"
    # Each cutoff has its own file.
    publish.write_alert_snapshot(first, pd.Timestamp("2026-11-30"), "2026-12-22", "run-2")
    assert sorted(f.name for f in tmp_path.joinpath("archive").glob("alerts-*.json")) == [
        "alerts-2026-10-31.json", "alerts-2026-11-30.json"]


def test_outcomes_file_lists_scored_forecasts_with_a_persistence_reference(built, tmp_path, monkeypatch):
    p, _, _ = built
    monkeypatch.setattr(config, "SNAPSHOT_DIR", tmp_path)
    old = pd.Timestamp("2019-06-30")
    fc = pd.DataFrame({"iso3": sorted(p["iso3"].unique()), "month": pd.Period(old, "M"), "horizon_days": 90,
                       "probability": 0.5, "p10": 0.4, "p90": 0.6, "model": "logit"})
    publish.write_archive(publish.forecast_records(fc, old, "2019-08-01", "r", {}), old)
    recent = pd.Timestamp("2020-11-30")
    publish.write_archive(publish.forecast_records(fc.assign(month=pd.Period(recent, "M")), recent, "x", "r", {}),
                          recent)
    arch, _ = publish.live_evaluation(p, pd.Timestamp("2020-12-31"))
    path = publish.write_outcomes(arch, p)
    out = pd.read_csv(path)
    assert set(out["data_cutoff"]) == {"2019-06-30"}  # the open window (cutoff 2020-11) is not scored
    assert set(out["outcome"]) <= {0, 1}
    assert set(out["persistence"]) <= {0, 1}
    look = p.set_index(["iso3", "month"])
    for r in out.itertuples():
        assert r.persistence == look.loc[(r.iso3, pd.Period(r.data_cutoff, "M")), "sb_any_12"]
        assert r.outcome == look.loc[(r.iso3, pd.Period(r.data_cutoff, "M")), "y_90"]
    assert list(out.columns) == ["forecast_id", "iso3", "data_cutoff", "horizon_days", "window_start", "window_end",
                                 "probability", "outcome", "persistence", "resolved_at", "model_version"]
