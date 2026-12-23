"""Phase 3 (lab) category frameworks: parsers, panels, leakage rules and validation."""

import numpy as np
import pandas as pd

from ewlab import domains
from ewlab.risk import annual, data, evaluate
from ewlab.risk.frameworks import CATEGORIES, all_targets

PT = "country\tccode\tyear\tmonth\tday\tcoup\tversion\n" \
     "Mali\t432\t2012\t3\t22\t2\t\nMali\t432\t2020\t8\t18\t2\t\nMali\t432\t2021\t5\t24\t2\t\n" \
     "Turkey\t640\t2016\t7\t15\t1\t\nGerman Federal Republic\t255\t1960\t1\t1\t1\t\n"


def test_categories_cover_all_domains_once():
    assert {c.domain_id for c in CATEGORIES} == {d.id for d in domains.DOMAINS}
    ids = [t.id for _, t in all_targets()]
    assert len(ids) == len(set(ids)) == 8
    for c, t in all_targets():
        assert set(t.history_features) <= set(t.features) | {"ns_events_1", "os_events_1"}
        for i in c.indicators:
            assert i.evidence in {"verified-event", "reported", "external-data", "gil-judgement", "model-forecast"}
        assert t.rule is not None


def test_parse_powell_thyne():
    df = data.parse_powell_thyne(PT)
    assert list(df["iso3"]) == ["DEU", "MLI", "TUR", "MLI", "MLI"]
    assert df["success"].tolist() == [0, 1, 0, 1, 1]


def test_parse_acd_interstate_and_intrastate():
    raw = pd.DataFrame({"year": [2022, 2022, 2023], "type_of_conflict": [2, 3, 4],
                        "gwno_a": ["365", "432", "475"], "gwno_a_2nd": [None, None, "2, 200"],
                        "gwno_b": ["369", None, None], "gwno_b_2nd": [None, None, None]})
    df = data.parse_acd(raw).set_index(["iso3", "year"])
    assert df.loc[("RUS", 2022), "inter"] == 1 and df.loc[("UKR", 2022), "inter"] == 1
    assert df.loc[("MLI", 2022), "intra"] == 1 and df.loc[("MLI", 2022), "inter"] == 0
    assert df.loc[("USA", 2023), "intra"] == 1 and df.loc[("GBR", 2023), "intra"] == 1
    assert df.loc[("RUS", 2022), "inter_primary"] == 1 and df.loc[("USA", 2023), "inter_primary"] == 0


def _wb(isos, years):
    rows = []
    for i in isos:
        for y in years:
            rows += [(i, y, "SP.POP.TOTL", 1e7), (i, y, "NY.GDP.PCAP.KD", 1000.0),
                     (i, y, "NY.GDP.MKTP.KD.ZG", -5.0 if (i, y) == ("MLI", 2020) else 3.0),
                     (i, y, "FP.CPI.TOTL.ZG", 5.0)]
    return pd.DataFrame(rows, columns=["iso3", "year", "indicator", "value"])


def _vd(isos, years):
    return pd.DataFrame([(i, y, "v2x_polyarchy", 0.6 - (0.1 if i == "MLI" and y >= 2021 else 0)) for i in isos
                         for y in years], columns=["iso3", "year", "indicator", "value"])


def test_annual_panel_targets_and_information_set():
    coups = data.parse_powell_thyne(PT)
    isos = ["MLI", "TUR"]
    p = annual.build(isos, None, coups, None, _wb(isos, range(1990, 2026)), _vd(isos, range(1990, 2026)),
                     first=1990, last=2026, coups_complete=2025, acd_complete=2025, wb_complete=2025,
                     vdem_complete=2025).set_index(["iso3", "year"])
    # Coup target is next year's coup; features stop at year y.
    assert p.loc[("MLI", 2019), "y_PI-COUP"] == 1 and p.loc[("MLI", 2019), "coup_any_1y"] == 0
    assert p.loc[("MLI", 2020), "coup_any_1y"] == 1 and p.loc[("MLI", 2020), "coup_years_since"] == 0
    assert p.loc[("MLI", 2024), "coup_n_5y"] == 2
    assert np.isnan(p.loc[("MLI", 2025), "y_PI-COUP"])  # 2026 not complete
    # World Bank features lag one year: row 2021 sees the 2020 contraction, row 2020 does not.
    assert p.loc[("MLI", 2021), "wb_gdp_growth"] == -5.0 and p.loc[("MLI", 2020), "wb_gdp_growth"] == 3.0
    assert p.loc[("MLI", 2019), "y_EC-DIST"] == 1 and p.loc[("MLI", 2021), "dist_l1"] == 1
    # Backsliding: polyarchy 2019 -> 2021 falls 0.1, seen by row 2020; not yet a feature there.
    assert p.loc[("MLI", 2020), "y_EL-BACK"] == 1 and p.loc[("MLI", 2020), "vdem_polyarchy_d1"] == 0
    assert p.loc[("TUR", 2020), "y_EL-BACK"] == 0


def test_annual_folds_never_train_on_unobserved_outcomes():
    p = pd.DataFrame({"year": np.repeat(np.arange(1995, 2010), 3), "y": 0.0})
    for T, tr, te in evaluate.annual_folds(p, 2000):
        assert p.loc[tr, "year"].max() + 1 <= T - 1  # training outcome years end before T
        assert set(p.loc[te, "year"]) == {T - 1}


def test_validate_and_pass_rule_on_synthetic_signal():
    rng = np.random.default_rng(1)
    n = 4000
    x = rng.normal(size=n)
    y = (rng.random(n) < 1 / (1 + np.exp(-(x * 2 - 2)))).astype(float)
    p = pd.DataFrame({"iso3": [f"C{i % 80}" for i in range(n)], "year": 1990 + (np.arange(n) // 160),
                      "x": x, "h": rng.normal(size=n), "y": y})
    p["period"] = p["year"].astype(str)
    from ewlab.risk.frameworks import TargetSpec
    spec = TargetSpec("T", "country-year", "test", ("x", "h"), ("h",), "h", 0.3)
    rep, oos = evaluate.validate(p, spec, evaluate.annual_folds(p, 2000))
    assert rep["passed"] and rep["checks"]["beats_history"]
    s = rep["pooled"][rep["best_model"]]["skill_vs_climatology"]
    assert s["low"] > 0 and s["low"] <= s["point"] <= s["high"]
    assert len(oos) == (p["year"] >= 1999).sum() and set(oos.columns) >= {"p_xgb", "onset"}


def test_lab_run_end_to_end_offline(tmp_path, monkeypatch):
    """The whole lab run on synthetic inputs (network functions replaced)."""
    import json

    from ewlab.risk import run
    rng = np.random.default_rng(3)
    isos = [f"C{i:02d}" for i in range(30)] + ["MLI", "TUR"]
    countries = pd.DataFrame({"iso3": isos, "name": isos})
    n = 6000
    ev = pd.DataFrame({"iso3": rng.choice(isos[:12] + ["MLI"], n),
                       "date_start": pd.Timestamp("1995-01-01") + pd.to_timedelta(rng.integers(0, 11200, n), "D"),
                       "type_of_violence": rng.choice([1, 2, 3], n), "best": rng.integers(0, 20, n).astype(float)})
    ev = ev[ev["date_start"] <= "2026-10-31"]
    years = range(1985, 2026)
    wb = _wb(isos, years)
    extra = pd.DataFrame([(i, y, c, rng.normal(3, 2)) for i in isos for y in years
                          for c in ("FI.RES.TOTL.MO", "BN.CAB.XOKA.GD.ZS", "MS.MIL.XPND.GD.ZS")],
                         columns=["iso3", "year", "indicator", "value"])
    wb = pd.concat([wb, extra], ignore_index=True)
    wb.loc[wb["indicator"] == "NY.GDP.MKTP.KD.ZG", "value"] = rng.normal(2, 4, (wb["indicator"] == "NY.GDP.MKTP.KD.ZG").sum())
    vd = pd.DataFrame([(i, y, v, float(np.clip(0.5 + rng.normal(0, 0.1), 0, 1))) for i in isos for y in years
                       for v in ("v2x_polyarchy", "v2x_libdem")], columns=["iso3", "year", "indicator", "value"])
    cps = pd.DataFrame({"iso3": rng.choice(isos, 60), "country": "x", "year": rng.integers(1990, 2026, 60),
                        "month": 1, "day": 1, "success": rng.integers(0, 2, 60)})
    acd = pd.DataFrame({"iso3": rng.choice(isos, 80), "year": rng.integers(1990, 2026, 80),
                        "inter": rng.integers(0, 2, 80), "intra": 1}).drop_duplicates(["iso3", "year"])
    monkeypatch.setattr(run.data, "probe", lambda: [{"id": "x", "ok": True}])
    monkeypatch.setattr(run.worldbank, "fetch_countries", lambda: countries)
    monkeypatch.setattr(run.ucdp, "ingest", lambda rec: (ev, pd.Timestamp("2026-10-31")))
    monkeypatch.setattr(run.data, "fetch_worldbank", lambda u: wb)
    monkeypatch.setattr(run.vdem, "ingest", lambda rec, u: vd)
    monkeypatch.setattr(run.data, "fetch_powell_thyne", lambda: (cps.sort_values("year"), {"rows": 60}))
    monkeypatch.setattr(run.data, "fetch_acd", lambda: (acd, {"rows": len(acd)}))
    cow = {"MLI": 432, "TUR": 640}
    lists = {
        "leaderlist": pd.DataFrame({"ccode": [432, 432, 640], "leader": ["a", "b", "c"], "sdate": [1, 1, 1],
                                    "smonth": [1, 6, 1], "syear": [1990, 2012, 2003], "emonth": [5, None, None],
                                    "eyear": [2012, None, None], "militarycareer": [0, 1, 0]}),
        "regimelist": pd.DataFrame({"cowcode": [432, 640], "gwf_startdate": ["1992-06-08", "1950-05-14"],
                                    "gwf_enddate": [None, None], "gwf_regimetype": ["military", "democracy"]}),
        "electionlist": pd.DataFrame({"ccode": [432, 640, 640], "country": ["Mali", "Turkey", "Turkey"],
                                      "elec_year": [2013, 2018, 2023], "elec_month": [7, 6, 5],
                                      "event": ["Vote, As Scheduled"] * 3}),
    }
    assert cow  # codes used above
    monkeypatch.setattr(run.data, "fetch_powell_list", lambda name: lists[name])
    ff = pd.DataFrame([(i, y, "v2xel_frefair", float(rng.uniform(0, 1))) for i in isos for y in years],
                      columns=["iso3", "year", "indicator", "value"])
    monkeypatch.setattr(run.data, "fetch_freefair", lambda u: ff)
    sanc = {"un": {"MLI": {"regime": "Mali", "designations": 3}},
            "ofac": {"TUR": {"programmes": ["TURKEY-EO13894"], "designations": 2}}}
    monkeypatch.setattr(run.data, "fetch_sanctions", lambda: (sanc, {"un_generated": "2026-12-01"}))
    cal = [{"year": 2027, "month": 4, "day": None, "country": "Mali", "office": "President",
            "source_url": "https://en.wikipedia.org/wiki/2027_national_electoral_calendar", "iso3": "MLI"}]
    monkeypatch.setattr(run.data, "fetch_election_calendar", lambda ys: cal)
    assert run.lab(tmp_path) == 0
    mon = json.loads((tmp_path / "monitor.json").read_text())
    assert set(mon["validation"]) == {"PV-NS", "PV-OS", "PI-COUP", "PI-COUP2", "IS-WAR", "EC-DIST", "EL-BACK",
                                      "EL-BACK2"}
    for v in mon["validation"].values():
        assert "early_warning" in v and "lead_time" in v
    mli = next(c for c in mon["countries"] if c["iso3"] == "MLI")
    assert mli["political-violence"]["model_ns"]["probability"] is not None
    assert mli["interstate-tensions"]["model"] is None
    assert mon["status"] == "lab only - not published"


def test_latest_powell_thyne_url_picks_newest_file():
    html = ('<a href="https://jonathanmpowell.com/wp-content/uploads/2026/08/pt_20260829.csv">csv</a>'
            '<a href="https://jonathanmpowell.com/wp-content/uploads/2026/07/pt_20260708.csv">old</a>')
    assert data.latest_powell_thyne_url(html).endswith("pt_20260829.csv")
    assert data.latest_powell_thyne_url("<p>none</p>") is None
    assert len(data.parse_powell_thyne(PT.replace("\t", ","))) == 5


def test_leader_regime_election_lists():
    raw = pd.DataFrame({"ccode": [432, 432], "leader": ["a", "b"], "sdate": [1, 1], "smonth": [1, 6],
                        "syear": [1990, 2012], "emonth": [5, None], "eyear": [2012, None], "militarycareer": [0, 1]})
    ly = data.leader_years(raw, range(2011, 2014)).set_index("year")
    assert ly.loc[2011, "leader_military"] == 0 and ly.loc[2012, "leader_military"] == 1
    assert 0.5 < ly.loc[2012, "leader_tenure"] < 0.6  # in office since June 2012
    rg = pd.DataFrame({"cowcode": [432, 432], "gwf_startdate": ["1968-11-19", "1992-06-08"],
                       "gwf_enddate": ["1991-03-26", None], "gwf_regimetype": ["military", "democracy"]})
    ry = data.regime_years(rg, range(1990, 1994)).set_index("year")
    assert ry.loc[1990, "gwf_military"] == 1 and ry.loc[1993, "gwf_democracy"] == 1
    assert 1991 not in ry.index  # transition year: no regime in force on 31 December
    el = pd.DataFrame({"ccode": [432, 432], "elec_year": [2013, 2028], "event": ["Vote, As Scheduled", "Announced"]})
    v, last = data.election_years(el)
    assert list(v["year"]) == [2013] and last == 2013  # announced votes are not "held"


def test_lead_times_counts_warnings_before_onset():
    from ewlab.risk import evaluate
    oos = pd.DataFrame({"iso3": "AAA", "period": [str(pd.Period("2020-01", "M") + k) for k in range(12)],
                        "p_xgb": [0.0] * 12})
    oos.loc[oos["period"] == "2020-04", "p_xgb"] = 0.5  # 2 months before a June onset
    on = pd.DataFrame({"iso3": ["AAA", "AAA"], "period": ["2020-06", "2020-12"]})
    lt = evaluate.lead_times(oos, on, "xgb", 0.3)
    assert lt["onsets"] == 2 and lt["warned_1_3_months"] == 1 and lt["not_warned"] == 1
    assert lt["median_lead_months"] == 2.0


def test_every_v11_target_keeps_v10_outcome():
    from ewlab.risk.frameworks import all_targets
    t = {s.id: s for _, s in all_targets()}
    assert t["PI-COUP2"].outcome == "PI-COUP" and t["PI-COUP2"].protocol == "1.1"
    assert t["EL-BACK2"].outcome == "EL-BACK" and t["EL-BACK2"].protocol == "1.1"
    for s in t.values():  # hindsight-coded ERT episodes are never features
        assert not any("ert" in f for f in s.features)


def test_annual_panel_builds_without_world_bank():
    from ewlab.risk import annual
    isos = ["AAA", "BBB"]
    p = annual.build(isos, None, None, None, None, None, last=2025, coups_complete=2025, acd_complete=0,
                     wb_complete=0, vdem_complete=0)
    assert p["wb_log_pop"].isna().all()  # builds; no crash on a missing source


def test_calendar_stops_at_non_month_heading():
    w = ("== December ==\n* 13 December: [[France]], [[Senate of France|Senate]]\n"
         "== Indirect elections ==\n* [[Iran]], [[Supreme Leader of Iran|Supreme Leader]]\n")
    e = data.parse_wiki_calendar(w, 2026)
    assert [x["country"] for x in e] == ["France"]
