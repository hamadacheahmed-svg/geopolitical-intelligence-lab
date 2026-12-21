"""Tests for the historical lab (ewlab.history). ALL DATA HERE IS SYNTHETIC: made up to exercise
the code, not real conflicts, states or crises."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from ewlab.history import data, hx001, inventory, licence, profile, provenance
from ewlab.history import walkforward as wf

REPO = Path(__file__).resolve().parents[2]


# ------------------------------------------------------------------------------ inventory
def test_inventory_is_valid():
    src = inventory.load()
    assert len(src) >= 30
    assert inventory.problems(src) == []


def test_inventory_markdown_in_sync():
    """docs/gil/history/INVENTORY_TABLES.md must be regenerated whenever sources.json changes."""
    doc = REPO / "docs" / "gil" / "history" / "INVENTORY_TABLES.md"
    assert doc.read_text(encoding="utf-8") == inventory.to_markdown(inventory.load())


def test_problems_catch_dishonest_entries():
    good = inventory.load()[0]
    bad = dict(good, id="x", coverage={"start": 1950, "end": 1940, "status": "made-up"},
               licence={"name": "?", "class": "open-commercial", "verified": True, "evidence": ""})
    probs = inventory.problems([bad])
    assert any("start after end" in p for p in probs)
    assert any("coverage status" in p for p in probs)
    assert any("needs its evidence" in p for p in probs)


def test_stated_on_page_needs_evidence():
    s = dict(inventory.load()[0], id="y", coverage={"start": 1, "end": 2, "status": "stated-on-page"}, evidence=[])
    assert any("evidence entry" in p for p in inventory.problems([s]))


def test_window_share():
    assert inventory.window_share({"start": 1946, "end": 2025}) == pytest.approx(80 / 101)
    assert inventory.window_share({"start": 1800, "end": None}) == 1.0
    assert inventory.window_share({"start": None, "end": 2000}) == 0.0


# -------------------------------------------------------------------------------- licence
def _src(cls, verified=True, sid="s"):
    return {"id": sid, "licence": {"name": "n", "class": cls, "verified": verified, "evidence": "e"}}


def test_licence_matrix():
    assert licence.check(_src("open-commercial"), "commercial").decision == licence.ALLOWED
    assert licence.check(_src("research-only"), "redistribute_raw").decision == licence.BLOCKED
    assert licence.check(_src("research-only"), "commercial").decision == licence.BLOCKED
    assert licence.check(_src("noncommercial-public"), "commercial").decision == licence.BLOCKED
    assert licence.check(_src("open-sharealike"), "commercial").decision == licence.CONDITIONS
    assert licence.check(_src("unknown"), "publish_derived").decision == licence.ASK


def test_unverified_licence_never_allows_publication():
    d = licence.check(_src("open-commercial", verified=False), "publish_derived")
    assert d.decision == licence.ASK and not d.ok
    assert licence.check(_src("open-commercial", verified=False), "internal_research").ok


def test_gtd_override_and_require():
    src = inventory.load()
    gtd = next(s for s in src if s["id"] == "gtd")
    assert licence.check(gtd, "publish_derived").decision == licence.CONDITIONS
    assert licence.check(gtd, "redistribute_raw").decision == licence.BLOCKED
    licence.require(src, ["ucdp-prio-acd", "maddison"], "commercial")
    with pytest.raises(PermissionError):
        licence.require(src, ["ucdp-prio-acd", "cow-mid"], "commercial")


def test_restricted_sources_are_never_downloaded_by_the_probe():
    from ewlab.history import probe
    src = {s["id"]: s for s in inventory.load()}
    for sid, (_, may_download, _) in probe.PROBES.items():
        if src[sid]["licence"]["class"] in ("research-only", "restricted"):
            assert not may_download, sid


# ----------------------------------------------------------------------------- provenance
def test_provenance_roundtrip(tmp_path):
    f = tmp_path / "a.csv"
    f.write_text("year,x\n1950,1\n")
    m = tmp_path / "manifest.jsonl"
    provenance.append(m, provenance.Record("src", "https://example.org/a.csv", provenance.sha256_file(f), 15))
    assert provenance.verify(m, {"src": f}) == []
    f.write_text("year,x\n1950,2\n")
    assert "checksum differs" in provenance.verify(m, {"src": f})[0]
    assert "no provenance record" in provenance.verify(m, {"other": f})[0]


# -------------------------------------------------------------------------------- profile
def test_profile_and_compare():
    df = pd.DataFrame({"country": ["A"] * 5 + ["B"] * 3, "year": [1930, 1931, 1933, 1934, 1935, 1960, 1961, 1962]})
    p = profile.profile(df)
    assert (p["first_year"], p["last_year"], p["units"]) == (1930, 1962, 2)
    assert 1932 in p["window_years_missing"]
    assert p["units_starting_after_window_start"] == 2
    notes = profile.compare({"start": 1926, "end": 1970}, p)
    assert any("starts 1930" in n for n in notes) and any("ends 1962" in n for n in notes)


def test_profile_reads_dates():
    df = pd.DataFrame({"start_date": ["1931-05-01", "2001-01-09"], "ccode": [2, 3]})
    p = profile.profile(df)
    assert (p["first_year"], p["last_year"]) == (1931, 2001)


# ------------------------------------------------------------------------- walk-forward rules
def _toy(n_units=4, years=range(1950, 1961)):
    rows = [(u, t, int((u + t) % 3 == 0)) for u in range(n_units) for t in years]
    return pd.DataFrame(rows, columns=["unit", "t", "ev"])


def test_future_target_windows():
    df = _toy()
    df["y1"] = wf.future_target(df, "ev", 1)
    df["y3"] = wf.future_target(df, "ev", 3)
    r = df[(df.unit == 0) & (df.t == 1950)].iloc[0]
    # unit 0: events when t % 3 == 0 -> 1953, 1956, 1959
    assert r.y1 == 0 and r.y3 == 1
    last = df[(df.unit == 0) & (df.t == 1960)].iloc[0]
    assert np.isnan(last.y1)  # 1961 not observed
    # an event inside an incomplete window still counts
    df2 = df[~((df.unit == 0) & (df.t == 1960))]
    r2 = df2[(df2.unit == 0) & (df2.t == 1957)]
    assert wf.future_target(df2, "ev", 3)[r2.index].iloc[0] == 1  # 1959 event, 1960 missing


def test_folds_never_train_on_unresolved_outcomes():
    df = _toy(n_units=30, years=range(1950, 1990))
    h = 5
    df["y"] = wf.future_target(df, "ev", h)
    for T, tr, te in wf.folds(df, h, 1965):
        assert (df.loc[tr, "t"] + h <= T).all()
        assert (df.loc[te, "t"] == T).all()


def test_lag_features_shifts_within_unit_and_respects_gaps():
    df = pd.DataFrame({"unit": [1, 1, 1, 2, 2], "t": [2000, 2001, 2003, 2000, 2001], "x": [1.0, 2, 3, 10, 20]})
    out = wf.lag_features(df, ["x"], 1).sort_values(["unit", "t"])
    assert out["x"].isna().tolist() == [True, False, True, True, False]  # 2003 has no 2002 row
    assert out.loc[(out.unit == 1) & (out.t == 2001), "x"].item() == 1.0
    assert out.loc[(out.unit == 2) & (out.t == 2001), "x"].item() == 10.0


def test_threshold_table_and_lead_times():
    y = np.array([1, 0, 1, 0, 0])
    p = np.array([0.6, 0.4, 0.2, 0.1, 0.7])
    t = wf.threshold_table(y, p, (0.3,))[0]
    assert (t["alerts"], t["hits"], t["false_alarms"], t["missed"]) == (3, 1, 2, 1)
    pred = pd.DataFrame({"unit": [1, 1, 1], "t": [2000, 2001, 2002], "m": [0.5, 0.2, 0.4]})
    ev = pd.DataFrame({"unit": [1], "year": [2003]})
    lt = wf.lead_times(pred, "m", ev, 3, 0.3)
    assert lt["onsets_warned"] == 1 and lt["median_lead_years"] == 3.0


def test_skill_and_gate_on_synthetic_panel():
    rng = np.random.default_rng(1)
    rows = []
    for u in range(60):
        risk = rng.uniform(0.02, 0.5)
        for t in range(1950, 2001):
            rows.append((u, t, risk, int(rng.random() < risk)))
    df = pd.DataFrame(rows, columns=["unit", "t", "risk", "ev"])
    df["y"] = wf.future_target(df, "ev", 1)
    specs = [wf.ModelSpec("climatology", "climatology", baseline=True),
             wf.ModelSpec("informed", "logit", ("risk",))]
    pred = wf.run(df, specs, 1, 1970, 1995)
    rep = wf.evaluate(pred, specs, n_boot=200)
    assert rep["all"]["informed"]["skill_vs_climatology"]["lo"] > 0
    g = wf.gate(rep, "informed")
    assert g["passed"], g
    assert not wf.gate(rep, "climatology")["passed"]


def test_gate_rejects_miscalibrated_model():
    rep = {"all": {"m": {"base_rate": 0.1, "mean_forecast": 0.2,
                         "skill_vs_climatology": {"skill": 0.2, "lo": 0.1, "hi": 0.3},
                         "skill_vs_best_baseline": {"skill": 0.1, "lo": 0.05, "hi": 0.2}}}}
    g = wf.gate(rep, "m")
    assert not g["passed"] and "25%" in g["reasons"][0]


# ------------------------------------------------------------------------------- data/HX001
GW_TEXT = """2\tUSA\tUnited States of America\t01:01:1816\t31:12:2020
700\tAFG\tAfghanistan\t01:01:1919\t31:12:2020
626\tSSD\tSouth Sudan\t09:07:2011\t31:12:2020
260\tGFR\tGerman Federal Republic\t21:09:1949\t02:10:1990
"""


def test_parse_gw_and_backbone():
    s = data.parse_gw_states(GW_TEXT)
    assert len(s) == 4
    b = data.state_years(s, 1946, 2025)
    assert b[b.gw == 626]["t"].min() == 2011 and b[b.gw == 626]["t"].max() == 2025  # survives to panel end
    assert b[b.gw == 260]["t"].max() == 1990  # ended
    assert b[(b.gw == 700) & (b.t == 1950)]["state_age"].item() == 31
    assert set(b.region.dropna()) == {"Americas", "Asia and Oceania", "Africa", "Europe"}


def _acd_raw():
    return pd.DataFrame({
        "conflict_id": [1, 1, 2, 3, 3],
        "year": [1950, 1951, 1960, 1979, 1980],
        "type_of_conflict": [3, 3, 2, 4, 4],
        "intensity_level": [1, 2, 1, 2, 2],
        "gwno_loc": ["700", "700", "2, 700", "700", "700"],
        "gwno_a": ["700", "700", "2", "700", "700"],
        "gwno_b": ["", "", "700", "", ""],
    })


def test_parse_acd():
    acd = data.parse_acd(_acd_raw())
    a = acd.set_index(["gw", "t"])
    assert a.loc[(700, 1951), "intra_war"] == 1
    assert a.loc[(2, 1960), "inter"] == 1 and a.loc[(2, 1960), "intra"] == 0
    with pytest.raises(ValueError):
        data.parse_acd(pd.DataFrame({"year": [1]}))


def test_build_panel_memory_features():
    b = data.state_years(data.parse_gw_states(GW_TEXT), 1946, 1985)
    p = data.build_panel(b, data.parse_acd(_acd_raw()))
    afg = p[p.gw == 700].set_index("t")
    assert afg.loc[1952, "years_since_intra_long"] == 1
    assert afg.loc[1970, "years_since_intra_short"] == 10  # capped
    assert afg.loc[1970, "years_since_intra_long"] == 19
    assert afg.loc[1981, "intra_episodes_long"] == 2
    usa = p[p.gw == 2].set_index("t")
    assert usa.loc[1970, "never_intra"] == 1 and usa.loc[1970, "inter"] == 0


def test_hx001_runs_end_to_end_on_synthetic_states():
    rng = np.random.default_rng(3)
    spells = pd.DataFrame({"gw": range(100, 160), "abbrev": "X", "name": "Synthetic",
                           "start_year": 1946, "end_year": 2020})
    rows = []
    for gw in range(100, 160):
        base, state = rng.uniform(0.01, 0.08), 0
        for t in range(1946, 2021):
            state = int(rng.random() < (0.8 if state else base))
            if state:
                rows.append((gw, t, 1, 0, 0))
    acd = pd.DataFrame(rows, columns=["gw", "t", "intra", "intra_war", "inter"])
    panel = data.build_panel(data.state_years(spells, 1946, 2020), acd)
    old = (hx001.N_BOOT, hx001.LAGS, hx001.FIRST_ORIGIN)
    hx001.N_BOOT, hx001.LAGS, hx001.FIRST_ORIGIN = 100, (1,), 1990
    try:
        res = hx001.run_experiment(panel, 2020, progress=lambda *_: None)
    finally:
        hx001.N_BOOT, hx001.LAGS, hx001.FIRST_ORIGIN = old
    assert len(res["runs"]) == 2
    for r in res["runs"]:
        assert r["h1"]["verdict"] in ("SUPPORTED", "CONTRADICTED", "INCONCLUSIVE")
        assert set(r["gate"]) == {"short_logit", "long_logit", "long_xgb"}
        assert r["origins"][1] == 2020 - r["horizon_years"]
    s = hx001._summary(res)
    assert s["runs"][0]["best_baseline"] in ("climatology", "persistence")


def test_profile_wide_layout():
    df = pd.DataFrame({"Country": ["A", "B"], 1970: [1.0, None], 1971: [2.0, None], 1990: [3.0, 4.0]})
    p = profile.profile(df)
    assert p["layout"] == "wide" and (p["first_year"], p["last_year"]) == (1970, 1990)
    assert p["rows_with_data_by_decade"] == {"1970": 1, "1990": 2}


# ------------------------------------------------------------------------------------ HX002
def test_parse_owid_and_maddison():
    from ewlab.history import data as d
    raw = pd.DataFrame({"Entity": ["A", "A", "World"], "Code": ["AAA", "AAA", "OWID_WRL"], "Year": [1950, 1951, 1950],
                        "v2x_polyarchy": [0.2, 0.3, 0.5], "v2x_polyarchy_low": [0.1, 0.2, 0.4]})
    o = d.parse_owid(raw, "polyarchy")
    assert list(o["iso3"]) == ["AAA", "AAA"] and list(o["polyarchy"]) == [0.2, 0.3]
    m = d.parse_maddison({"Notes": pd.DataFrame({"x": [1]}),
                          "Full data": pd.DataFrame({"countrycode": ["AAA"], "country": ["A"], "year": [1950],
                                                     "gdppc": [1000.0], "pop": [5.0]})})
    assert m.iloc[0]["gdppc"] == 1000.0
    with pytest.raises(ValueError):
        d.parse_maddison({"x": pd.DataFrame({"a": [1]})})


def _hx002_panel(n_states=40, first=1926, last=2020, seed=5):
    """SYNTHETIC states with regime, income and conflict histories."""
    from ewlab.history import hx002
    rng = np.random.default_rng(seed)
    spells = pd.DataFrame({"gw": range(100, 100 + n_states), "abbrev": "X", "name": "Synthetic",
                           "start_year": first, "end_year": last})
    acd_rows, owid_rows, mad_rows = [], [], []
    for i, gw in enumerate(range(100, 100 + n_states)):
        iso = f"Z{i:02d}"
        poly, gdp, state = rng.uniform(0.1, 0.9), 1000.0, 0
        for t in range(first, last + 1):
            poly = float(np.clip(poly + rng.normal(0, 0.04), 0, 1))
            gdp *= 1 + rng.normal(0.02, 0.04 + 0.05 * (poly < 0.3))
            state = int(rng.random() < (0.7 if state else 0.03 + 0.05 * (poly < 0.3)))
            if state and t >= 1946:
                acd_rows.append((gw, t, 1, 0, 0))
            owid_rows.append((iso, t, poly, poly * 0.8, int(poly * 3.99)))
            mad_rows.append((iso, t, gdp, 1.0))
    acd = pd.DataFrame(acd_rows, columns=["gw", "t", "intra", "intra_war", "inter"])
    owid = pd.DataFrame(owid_rows, columns=["iso3", "year", "polyarchy", "libdem", "row"])
    mad = pd.DataFrame(mad_rows, columns=["iso3", "year", "gdppc", "pop"])
    iso_of = {gw: f"Z{i:02d}" for i, gw in enumerate(range(100, 100 + n_states))}

    def build(f):
        b = data.state_years(spells, f, last)
        b["iso3"] = b["gw"].map(iso_of)
        p = data.build_panel(b, acd, data_first_year=f)
        if f < 1946:
            for c in ("intra", "intra_war", "inter"):
                p.loc[p["t"] < 1946, c] = np.nan
        return data.add_indicators(p, owid, mad)
    return hx002, build(1946), build(first), owid, mad


def test_hx002_targets_have_no_lookahead_in_features():
    hx002, panel, _, _, _ = _hx002_panel(n_states=5, last=1980)
    tgt = next(t for t in hx002.TARGETS if t.id == "EC-SHOCK")
    df = panel.copy()
    df["y"], df["onset_case"] = hx002.make_target(df, tgt)
    lagged = hx002.lag_all(df).sort_values(["unit", "t"])
    u = lagged[lagged.unit == lagged.unit.iloc[0]].set_index("t")
    raw = panel[panel.unit == lagged.unit.iloc[0]].set_index("t")
    assert u.loc[1960, "growth1"] == pytest.approx(raw.loc[1958, "growth1"])  # Maddison lag 2
    assert u.loc[1960, "polyarchy"] == pytest.approx(raw.loc[1959, "polyarchy"])  # V-Dem lag 1
    # the EL target at t compares t+3 with t
    el = next(t for t in hx002.TARGETS if t.id == "EL-DECLINE")
    y, _ = hx002.make_target(panel, el)
    r = panel[(panel.unit == panel.unit.iloc[0])].set_index("t")
    yy = y[panel.unit == panel.unit.iloc[0]].set_axis(r.index)
    assert yy.loc[1950] == float(r.loc[1953, "polyarchy"] - r.loc[1950, "polyarchy"] <= -0.10)
    assert np.isnan(yy.loc[1980])


def test_hx002_end_to_end_synthetic(monkeypatch):
    hx002, panel, panel_long, owid, mad = _hx002_panel()
    monkeypatch.setattr(hx002, "N_BOOT", 50)
    monkeypatch.setattr(hx002, "FIRST_ORIGIN", 1985)
    runs = []
    for t in hx002.TARGETS:
        r = hx002.run_target(panel, t, 2020, progress=lambda *_: None)
        assert r["h_all"]["verdict"] in ("SUPPORTED", "CONTRADICTED", "INCONCLUSIVE", "NOT TESTABLE")
        assert set(r["gate"]) == {"combined_logit", "combined_xgb"}
        runs.append(r)
    s = hx002.summary({"protocol_version": "test", "data": {}, "coverage_by_period": [], "targets": runs, "long_training": {}})
    assert s["targets"][0]["by_decade_brier"] and "combined_logit" in next(iter(s["targets"][0]["by_decade_brier"].values()))
    cov = hx002.pre1946_coverage(panel_long[["gw", "t", "iso3"]], owid, mad)
    assert cov[0]["period"] == "1926-1935" and cov[0]["with_acd"] == 0.0 and cov[0]["with_vdem"] == 1.0
    lt = hx002.long_training_test(panel_long, 2020)
    assert set(lt) == {"EL-DECLINE", "EC-SHOCK", "PI-TRANS"}


def test_core_sources_are_commercial_grade():
    from ewlab.history import hx002
    licence.require(inventory.load(), hx002.CORE_SOURCES, "commercial")


def test_environments_follow_med_decision():
    src = {s["id"]: s for s in inventory.load()}
    assert licence.environment(src["ucdp-prio-acd"]) == licence.CORE
    assert licence.environment(src["maddison"]) == licence.CORE
    assert licence.environment(src["vdem"]) == licence.CORE  # share-alike, commercial allowed
    assert licence.environment(src["cow-mid"]) == licence.RESEARCH
    assert licence.environment(src["gtd"]) == licence.RESEARCH
    assert licence.environment(src["archigos"]) == licence.HOLD  # licence not stated
    assert licence.environment(src["acled"]) == licence.HOLD
    from ewlab.history import hx002
    assert all(licence.environment(src[i]) == licence.CORE for i in hx002.CORE_SOURCES)


def test_parse_owid_skips_text_columns():
    from ewlab.history import data as d
    raw = pd.DataFrame({"Entity": ["A", "A"], "Code": ["AAA", "AAA"], "Year": [1950, 1951],
                        "annotation": ["closed autocracy", "electoral autocracy"], "regime_row_owid": [0, 1]})
    assert list(d.parse_owid(raw, "row")["row"]) == [0, 1]


def test_parse_owid_regime_labels():
    from ewlab.history import data as d
    raw = pd.DataFrame({"Entity": ["A", "A"], "Code": ["AAA", "AAA"], "Year": [1950, 1951],
                        "regime_row_owid": ["Closed autocracy", "Liberal democracy"]})
    assert list(d.parse_owid(raw, "row")["row"]) == [0, 3]


# ------------------------------------------------------------------------------ HX003
def test_twoway_and_block_intervals_are_wider_than_needed_when_years_are_shocked():
    """SYNTHETIC: a model gain that exists only in some years must give a wide time-block and
    two-way interval, while the country bootstrap (which ignores common shocks) stays narrow."""
    rng = np.random.default_rng(1)
    units = np.repeat(np.arange(100), 30)
    years = np.tile(np.arange(30), 100)
    y = (rng.random(3000) < 0.2).astype(float)
    ref = np.full(3000, 0.2)
    good = (years // 5) % 2 == 0                       # model helps only in alternate 5-year blocks
    p = np.where(good, np.where(y == 1, 0.5, 0.1), np.where(y == 1, 0.1, 0.35))
    blocks = years // 5
    c = wf.skill_vs(y, p, ref, units, 300, 0)
    b = wf.block_skill(y, p, ref, blocks, 300, 0)
    t = wf.twoway_skill(y, p, ref, units, blocks, 300, 0)
    assert (b["hi"] - b["lo"]) > 2 * (c["hi"] - c["lo"])
    assert (t["hi"] - t["lo"]) >= (b["hi"] - b["lo"]) * 0.9
    assert abs(t["skill"] - c["skill"]) < 1e-12


def test_matched_recall_false_alarms():
    y = np.array([1, 1, 0, 0, 0, 0, 1, 0])
    ref = np.array([.2, .2, .2, .2, .2, .2, .05, .2])     # recall 2/3 at 0.1 with 5 false alarms
    p = np.array([.6, .5, .4, .1, .1, .1, .1, .1])
    r = wf.matched_recall_false_alarms(y, p, ref, 0.1)
    assert r["ref_false_alarms"] == 5 and r["threshold"] == 0.5 and r["false_alarms"] == 0 and r["reduction"] == 1.0


def test_hx003_end_to_end_synthetic(monkeypatch):
    from ewlab.history import hx003
    hx002, panel, _, _, _ = _hx002_panel(n_states=40, first=1946, last=2020)
    regions = ["Africa", "Americas", "Asia and Oceania", "Europe", "Middle East"]
    monkeypatch.setattr(data, "region_of", lambda g: regions[int(g) % 5])
    monkeypatch.setattr(hx003, "N_BOOT", 40)
    rng = np.random.default_rng(3)
    wdi = pd.DataFrame([(f"Z{i:02d}", t, rng.normal(2, 3), rng.lognormal(1.5, 1)) for i in range(40) for t in range(1960, 2021)],
                       columns=["iso3", "year", "wdi_growth", "wdi_infl_raw"])
    p = hx003.add_hx003_features(panel, wdi, None)
    assert p["region_conflict_share"].between(0, 1).all()
    # the spillover share excludes the state itself
    row = p[(p["t"] == 2000)].iloc[0]
    same = p[(p["t"] == 2000) & (p["region"] == row["region"]) & (p["unit"] != row["unit"])]
    assert abs(row["region_conflict_share"] - same["intra"].mean()) < 1e-12
    sp = hx003.specs([])
    res = {}
    for h in hx003.HORIZONS:
        df = hx003.prepare(p, h, [])
        # features are lagged: the value used at t is the true value of t-1
        u = df[df["unit"] == df["unit"].iloc[0]].set_index("t")
        tru = p[p["unit"] == df["unit"].iloc[0]].set_index("t")
        assert u.loc[2000, "wdi_growth"] == tru.loc[1999, "wdi_growth"]
        assert u.loc[2000, "log_gdppc"] == tru.loc[1998, "log_gdppc"]
        pred = hx003.predict(df, sp, h, 2020 - h)
        assert pred["t"].min() == 1990
        plc = hx003.placebo_skills(df, pred, h, 2020 - h, [], n=2) if h == 5 else None
        res[f"h{h}"] = hx003.analyse(pred, sp, h, plc)
    d = hx003.verdict(res["h5"], res["h1"])
    assert d["verdict"] in ("FAILED", "SUPPORTED-FRAGILE", "SUPPORTED-ROBUST")
    assert set(res["h5"]["leave_one_region_out"]) == set(regions)
    s = hx003.summary({"protocol_version": "t", "data": {}, "results": res, "decision": d})
    json.dumps(s, default=float)


def test_hx003_prospective_uses_only_resolved_training_rows(monkeypatch):
    from ewlab.history import hx003
    _, panel, _, _, _ = _hx002_panel(n_states=20, first=1946, last=2020)
    rng = np.random.default_rng(4)
    wdi = pd.DataFrame([(f"Z{i:02d}", t, rng.normal(2, 3), rng.lognormal(1.5, 1)) for i in range(20) for t in range(1960, 2021)],
                       columns=["iso3", "year", "wdi_growth", "wdi_infl_raw"])
    p = hx003.add_hx003_features(panel, wdi, None)
    fc = hx003.prospective_forecasts(p, [], origin=2020)
    assert set(fc["horizon"]) == {5, 1} and set(fc["window"]) == {"2021-2025", "2021-2021"}
    assert fc.loc[fc["horizon"] == 5, "train_rows"].max() < fc.loc[fc["horizon"] == 1, "train_rows"].min()
    assert fc[["ten_year", "spillover", "combined_logit"]].stack().between(0, 1).all()
    assert len(fc) == 2 * p.loc[p["t"] == 2020, "unit"].nunique()


def test_cline_parser_and_crosswalk():
    from ewlab.history import hx004
    raw = pd.DataFrame({"cowcode": [679, 340, 340, 100, 100], "year": [2011, 1999, 2010, 1990, 1990],
                        "event_type": ["coup", "attempted", "conspiracy", "conspiracy", "coup"]})
    c = hx004.parse_cline(raw).set_index(["gw", "t"])
    assert c.loc[(678, 2011), "coup"] == 1 and c.loc[(345, 1999), "coup"] == 1
    assert c.loc[(340, 2010), "coup"] == 0 and c.loc[(340, 2010), "with_consp"] == 1
    assert c.loc[(100, 1990), "coup"] == 1


def test_hx004_end_to_end_synthetic(monkeypatch):
    from ewlab.history import hx003, hx004
    _, panel, _, _, _ = _hx002_panel(n_states=40, first=1946, last=2020)
    regions = ["Africa", "Americas", "Asia and Oceania", "Europe", "Middle East"]
    monkeypatch.setattr(data, "region_of", lambda g: regions[int(g) % 5])
    monkeypatch.setattr(hx004, "N_BOOT", 30)
    rng = np.random.default_rng(8)
    wdi = pd.DataFrame([(f"Z{i:02d}", t, rng.normal(2, 3), rng.lognormal(1.5, 1)) for i in range(40) for t in range(1960, 2021)],
                       columns=["iso3", "year", "wdi_growth", "wdi_infl_raw"])
    p = hx003.add_hx003_features(panel, wdi, None)
    ev = [(g, t) for g in p["gw"].unique() for t in range(1946, 2021) if rng.random() < 0.04]
    coups = pd.DataFrame(ev, columns=["gw", "t"]).assign(coup=1, with_consp=1)
    p, unmatched = hx004.add_coups(p, coups)
    assert not unmatched
    row = p[(p["coup"] == 1)].iloc[0]
    assert row["years_since_coup"] == 0 and row["coups5"] >= 1
    assert p.loc[p["t"] > hx004.CLINE_LAST, "coup"].isna().all() if (p["t"] > hx004.CLINE_LAST).any() else True
    res = hx004.experiment(p, [], n_placebo=2, last_coup_origin=2016, last_pv_origin=2015)
    for k in ("H1_coup", "H2_pv_with_coups"):
        assert res[k]["decision"]["verdict"] in ("FAILED", "SUPPORTED-FRAGILE", "SUPPORTED-ROBUST")
    json.dumps(res, default=float)


def test_cline_file_checksum():
    from ewlab.history import hx004
    c, m = hx004.load_cline()
    assert m["events"] == 975 and m["first_year"] == 1945 and m["last_year"] == 2022
    assert c["coup"].sum() > 300


def test_run_recalibrated_uses_only_resolved_rows_and_fixes_bias():
    from ewlab.history import walkforward as wf
    rng = np.random.default_rng(3)
    rows = []
    for u in range(60):
        for t in range(1950, 2011):
            x = rng.normal()
            rows.append((f"U{u}", t, x, int(rng.random() < 1 / (1 + np.exp(-(-2.5 + x)))), "R", bool(rng.random() < 0.7)))
    df = pd.DataFrame(rows, columns=["unit", "t", "x", "y", "region", "onset_case"])
    sp = [wf.ModelSpec("climatology", "climatology", baseline=True), wf.ModelSpec("m", "logit", ("x",))]
    a = wf.run_recalibrated(df, sp, 1, 2000, 2009, seed=1)
    assert {"m", "m_rc", "climatology"} <= set(a.columns) and "climatology_rc" not in a
    assert a["t"].min() == 2000 and a["t"].max() == 2009
    # future outcomes must not influence the forecast for an origin
    df2 = df.copy()
    df2.loc[df2["t"] > 2005, "y"] = 1
    b = wf.run_recalibrated(df2, sp, 1, 2000, 2004, seed=1)
    a5 = a[a["t"] <= 2004].reset_index(drop=True)
    assert np.allclose(a5["m_rc"], b["m_rc"]) and np.allclose(a5["m"], b["m"])
    # too few events in the window -> forecasts pass through unchanged
    c = wf.run_recalibrated(df, sp, 1, 2000, 2002, seed=1, min_events=10**6)
    assert np.allclose(c["m"], c["m_rc"])


def test_hx005_end_to_end_synthetic(monkeypatch):
    from ewlab.history import hx003, hx004, hx005
    _, panel, _, _, _ = _hx002_panel(n_states=40, first=1946, last=2020)
    regions = ["Africa", "Americas", "Asia and Oceania", "Europe", "Middle East"]
    monkeypatch.setattr(data, "region_of", lambda g: regions[int(g) % 5])
    monkeypatch.setattr(hx005, "N_BOOT", 30)
    rng = np.random.default_rng(9)
    wdi = pd.DataFrame([(f"Z{i:02d}", t, rng.normal(2, 3), rng.lognormal(1.5, 1)) for i in range(40) for t in range(1960, 2021)],
                       columns=["iso3", "year", "wdi_growth", "wdi_infl_raw"])
    p = hx003.add_hx003_features(panel, wdi, None)
    ev = [(g, t) for g in p["gw"].unique() for t in range(1946, 2021) if rng.random() < 0.04]
    p, _ = hx004.add_coups(p, pd.DataFrame(ev, columns=["gw", "t"]).assign(coup=1, with_consp=1))
    res = hx005.experiment(p, [], last_pv=2015, last_coup=2016, n_placebo=2)
    for k in ("PV_new_conflict", "PI_new_coup"):
        r = res[k]
        assert r["decision"]["verdict"] in ("FAILED", "SUPPORTED-FRAGILE", "SUPPORTED-ROBUST")
        assert r["comparator"] in (("ten_year", "ten_year_rc") if k.startswith("PV") else ("recent_coup", "recent_coup_rc"))
        assert len(r["placebo"]["skills"]) == 2 if "skills" in r["placebo"] else True
    json.dumps(res, default=float)


def test_hx005_onset_flag_respects_publication_lag():
    from ewlab.history import hx005
    df = pd.DataFrame({"unit": ["A"] * 4 + ["B"] * 2, "t": [2000, 2001, 2002, 2003, 2000, 2001],
                       "onset_case": [1, 0, 0, 1, 0, 1]})
    out = hx005.add_known_onset(df)
    assert out["onset_known"].tolist() == [1, 1, 0, 0, 1, 0]
    assert out["onset_case"].tolist() == df["onset_case"].tolist()


def test_run_recalibrated_uses_the_given_onset_column():
    from ewlab.history import walkforward as wf
    rng = np.random.default_rng(4)
    df = pd.DataFrame([(f"U{u}", t, rng.normal(), int(rng.random() < 0.2), "R", int(rng.random() < 0.7))
                       for u in range(40) for t in range(1970, 2003)], columns=["unit", "t", "x", "y", "region", "onset_case"])
    df["onset_known"] = 1 - df["onset_case"].shift(1).fillna(0).astype(int)
    sp = [wf.ModelSpec("m", "logit", ("x",))]
    a = wf.run_recalibrated(df, sp, 1, 2000, 2001, onset_col="onset_known")
    flipped = df.assign(onset_case=1 - df["onset_case"])
    b = wf.run_recalibrated(flipped, sp, 1, 2000, 2001, onset_col="onset_known")
    assert np.allclose(a["m_rc"], b["m_rc"])
