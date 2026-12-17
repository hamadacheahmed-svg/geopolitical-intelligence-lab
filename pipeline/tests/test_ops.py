"""Source health, snapshot quality checks and the validation report.

No network: the health checks run against a fake HTTP function. The snapshot is synthetic.
"""

from __future__ import annotations

import csv
import json
from datetime import date

import pytest

from ewlab import config, health, qc, validation
from ewlab.health import Resp

TODAY = date(2026, 12, 17)


def fake_fetch(table: dict):
    """table maps a URL substring to (status, body, headers); first match wins; default 404."""
    def fetch(url, params=None, **kw):
        for key, (status, body, headers) in table.items():
            if key in url:
                return Resp(status, headers, body, 12)
        return Resp(404, {}, b"", 5)
    return fetch


def test_candidate_finds_latest_month_and_is_fresh():
    f = fake_fetch({"GEDEvent_v26_0_11": (200, b"", {"Last-Modified": "Mon, 15 Dec 2026 10:00:00 GMT"})})
    c = health.check_ucdp_candidate(f, TODAY)
    assert c.status == "ok" and c.latest_release == "Candidate 26.0.11" and c.latest_data == "2026-11-30"
    assert c.lag_days == 17 and c.details["published"] == "2026-12-15"


def test_candidate_is_stale_when_only_old_months_exist():
    c = health.check_ucdp_candidate(fake_fetch({"GEDEvent_v26_0_9": (200, b"", {})}), TODAY)
    assert c.status == "stale" and c.lag_days == 78


def test_candidate_rate_limit_is_reported_not_hidden():
    c = health.check_ucdp_candidate(fake_fetch({"candidateged": (429, b"", {})}), TODAY)
    assert c.status == "rate_limited"


def test_new_ucdp_annual_release_is_flagged_for_approval():
    f = fake_fetch({"ged261": (200, b"", {}), "ged271": (200, b"", {})})
    c = health.check_ucdp_final(f, TODAY)
    assert c.status == "new_release" and "approval" in c.message


def test_gdelt_events_freshness():
    f = fake_fetch({"20261216.export": (200, b"", {})})
    c = health.check_gdelt_events(f, TODAY)
    assert c.status == "ok" and c.lag_days == 1


def test_gdelt_doc_non_json_rate_limit_text():
    f = fake_fetch({"api.gdeltproject.org": (200, b"Please limit requests to one every 5 seconds", {})})
    assert health.check_gdelt_doc(f, TODAY).status == "rate_limited"


def test_worldbank_flags_lagging_indicator():
    def wb(code, year):
        return json.dumps([{}, [{"date": str(year), "value": 1.0}, {"date": "2020", "value": None}]]).encode()
    table = {f"indicator/{code}": (200, wb(code, 2025), {}) for code in config.WORLD_BANK_INDICATORS}
    table["indicator/SP.DYN.IMRT.IN"] = (200, wb("x", 2023), {})
    c = health.check_worldbank(fake_fetch(table), TODAY)
    assert c.status == "stale" and "SP.DYN.IMRT.IN" in c.message


def test_acled_without_credentials(monkeypatch):
    monkeypatch.delenv("ACLED_EMAIL", raising=False)
    monkeypatch.delenv("ACLED_PASSWORD", raising=False)
    c = health.check_acled(fake_fetch({"acleddata.com": (401, b"", {})}), TODAY)
    assert c.status == "needs_credentials" and "401" in c.message


def test_one_broken_check_does_not_hide_the_others(monkeypatch):
    def boom(fetch, today):
        raise RuntimeError("bug")
    monkeypatch.setattr(health, "CHECKS", [boom, health.check_gdelt_events])
    out = health.run_checks(fake_fetch({"20261216.export": (200, b"", {})}), TODAY)
    assert [c.status for c in out] == ["down", "ok"]


def test_summary_fails_only_on_required_sources():
    a = health.Check("ucdp-candidate", "x", status="ok", required=True)
    b = health.Check("gdelt-news", "y", status="down")
    assert health.summary([a, b])["ok"]
    a.status = "stale"
    assert health.summary([a, b])["failing_required"] == ["ucdp-candidate"]


# ---------------------------------------------------------------- snapshot QC
def _snapshot(tmp_path, *, p90=0.5, alert_level="watch", archive=True, model=config.MODEL_VERSION, ucdp_status="success"):
    d = tmp_path
    (d / "archive").mkdir(parents=True)
    countries = []
    for iso, p in (("AAA", p90), ("BBB", 0.05)):
        countries.append({"iso3": iso, "forecasts": {
            "30": {"p": p, "p10": p / 2, "p90": min(1, p * 1.5)},
            "90": {"p": p, "p10": p / 2, "p90": min(1, p * 1.5)},
            "180": {"p": p, "p10": p / 2, "p90": min(1, p * 1.5)}}})
    meta = {"model_version": model, "data_cutoff": "2026-10-31", "generated_at": "2026-12-15T17:00:00+00:00"}
    alerts = [{"alert_id": "level|AAA|2026-10-31", "iso3": "AAA", "kind": "forecast_level", "level": alert_level}]
    runs = [{"source_id": "worldbank-countries", "status": "success", "rows_valid": 2},
            {"source_id": "ucdp-ged", "status": ucdp_status, "rows_valid": 9, "coverage_end": "2026-10-31", "message": ""}]
    for name, obj in (("meta", meta), ("forecasts", {"countries": countries}), ("alerts", alerts),
                      ("sources", {"runs": runs}), ("evaluation", {})):
        (d / f"{name}.json").write_text(json.dumps(obj))
    if archive:
        (d / "archive" / "alerts-2026-10-31.json").write_text(json.dumps(alerts))
    with (d / "archive" / "forecasts-2026-10.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, ["forecast_id", "model_version"])
        w.writeheader()
        for c in countries:
            for h in ("30", "90", "180"):
                w.writerow({"forecast_id": f"{c['iso3']}{h}", "model_version": model})
    return d


def _levels(results):
    return {r.id: r.level for r in results}


def test_clean_snapshot_passes(tmp_path):
    res = qc.check_snapshot(_snapshot(tmp_path), TODAY)
    assert qc.report(res)["ok"], [r for r in res if r.level == "error"]


def test_model_version_drift_is_an_error(tmp_path):
    lv = _levels(qc.check_snapshot(_snapshot(tmp_path, model="ew-cm-sb-1.1.0"), TODAY))
    assert lv["model-version"] == "error"


def test_alert_inconsistent_with_threshold_is_an_error(tmp_path):
    lv = _levels(qc.check_snapshot(_snapshot(tmp_path, alert_level="warning"), TODAY))
    assert lv["alert-thresholds"] == "error"


def test_missing_alert_archive_is_an_error(tmp_path):
    lv = _levels(qc.check_snapshot(_snapshot(tmp_path, archive=False), TODAY))
    assert lv["alert-archive"] == "error"


def test_failed_required_source_is_an_error(tmp_path):
    lv = _levels(qc.check_snapshot(_snapshot(tmp_path, ucdp_status="failed"), TODAY))
    assert lv["source:ucdp-ged"] == "error"


def test_old_cutoff_is_a_warning(tmp_path):
    lv = _levels(qc.check_snapshot(_snapshot(tmp_path), date(2027, 3, 1)))
    assert lv["cutoff-age"] == "warning" and lv["run-age"] == "warning"


# ---------------------------------------------------------------- validation
def test_wilson_interval():
    lo, hi = validation.wilson(5, 10)
    assert lo == pytest.approx(0.2366, abs=1e-3) and hi == pytest.approx(0.7634, abs=1e-3)


def test_brier_decomposition_adds_up():
    p = [0.1, 0.1, 0.9, 0.9, 0.5, 0.5, 0.2, 0.8]
    y = [0, 1, 1, 1, 0, 1, 0, 1]
    d = validation.brier_decomposition(p, y)
    # Murphy: Brier = reliability - resolution + uncertainty (exact when forecasts are constant within bins)
    assert d["brier"] == pytest.approx(d["reliability"] - d["resolution"] + d["uncertainty"], abs=1e-4)


def test_threshold_table_counts_false_alarms_and_misses():
    t = validation.threshold_table([0.9, 0.7, 0.2, 0.1], [1, 0, 1, 0], 0.6)
    assert (t["hits"], t["false_alarms"], t["missed_events"], t["correct_quiet"]) == (1, 1, 1, 1)
    assert t["precision"] == 0.5 and t["recall"] == 0.5


def test_evaluate_separates_onsets():
    rows = [{"p_xgb": "0.8", "outcome": "1", "onset_subset": "False", "test_year": "2020"},
            {"p_xgb": "0.1", "outcome": "1", "onset_subset": "True", "test_year": "2020"},
            {"p_xgb": "0.05", "outcome": "0", "onset_subset": "True", "test_year": "2021"}]
    out = validation.evaluate(rows, {"p_xgb": "GIL"})
    m = out["models"]["p_xgb"]
    assert out["n_onset_rows"] == 2
    assert m["alerts_onsets"]["watch"]["missed_events"] == 1 and m["alerts"]["warning"]["hits"] == 1
    assert set(m["by_year"]) == {"2020", "2021"}


def test_worldbank_unanswered_indicator_is_partial_not_ok():
    def wb(year):
        return json.dumps([{}, [{"date": str(year), "value": 1.0}]]).encode()
    table = {f"indicator/{code}": (200, wb(2025), {}) for code in config.WORLD_BANK_INDICATORS
             if code != "SP.DYN.IMRT.IN"}
    table["indicator/SP.DYN.IMRT.IN"] = (500, b"", {})
    c = health.check_worldbank(fake_fetch(table), TODAY)
    assert c.status == "partial" and "SP.DYN.IMRT.IN: no answer" in c.message


# ---------------------------------------------------------------- GDELT news (no network)
class _Rec:
    def __init__(self):
        self.status, self.message, self.urls = "running", "", []


def test_news_uses_few_combined_queries_and_assigns_by_title():
    from ewlab.sources import gdelt

    calls = []

    def q(params):
        calls.append(params["query"])
        return [{"url": "u1", "title": "Clashes in Sudan kill 10", "seendate": "20261216T101500Z"},
                {"url": "u2", "title": "Mali army offensive", "seendate": "20261216T101500Z"},
                {"url": "u3", "title": "Unrelated story", "seendate": "20261216T101500Z"}], None

    countries = [(f"C{i:02d}", f"Name{i}") for i in range(13)] + [("SDN", "Sudan"), ("MLI", "Mali")]
    rec = _Rec()
    df = gdelt.fetch_news(rec, countries, sleep=lambda s: None, query_fn=q)
    assert len(calls) == 3  # 15 countries in batches of 5
    assert set(df["iso3"]) == {"SDN", "MLI"} and rec.status == "running"


def test_news_failure_is_recorded_with_reason():
    from ewlab.sources import gdelt

    rec = _Rec()
    df = gdelt.fetch_news(rec, [("SDN", "Sudan")], sleep=lambda s: None,
                          query_fn=lambda p: (None, "rate limited (HTTP 429: )"))
    assert df.empty and rec.status == "partial" and "SDN (rate limited" in rec.message


def test_doc_query_retries_once_after_rate_limit(monkeypatch):
    from ewlab import http
    from ewlab.sources import gdelt

    answers = iter([(200, "Please limit requests to one every 5 seconds"), (200, '{"articles": [{"url": "x"}]}')])

    class R:
        def __init__(self, code, text):
            self.status_code, self.text = code, text

        def json(self):
            return json.loads(self.text)

    class S:
        def get(self, *a, **k):
            return R(*next(answers))

    monkeypatch.setattr(http, "session", lambda: S())
    slept = []
    arts, err = gdelt._doc_query({}, sleep=slept.append)
    assert err is None and arts == [{"url": "x"}] and slept == [gdelt.NEWS_BACKOFF_S]


# ---------------------------------------------------------------- monthly report draft
def test_brief_changes_between_rounds():
    from ewlab import brief

    prev = [{"iso3": "A", "kind": "forecast_level", "level": "watch"},
            {"iso3": "B", "kind": "forecast_level", "level": "warning"},
            {"iso3": "C", "kind": "forecast_level", "level": "watch"}]
    cur = [{"iso3": "A", "kind": "forecast_level", "level": "warning"},
           {"iso3": "B", "kind": "forecast_level", "level": "watch"},
           {"iso3": "D", "kind": "forecast_level", "level": "watch"},
           {"iso3": "E", "kind": "observed_onset", "level": "warning"}]
    ch = brief.changes(cur, prev)
    assert ch == {"first_round": False, "new": ["D"], "ended": ["C"], "raised": ["A"], "lowered": ["B"]}
    assert brief.changes(cur, None) == {"first_round": True}


def _brief_snapshot(tmp_path):
    snap = _snapshot(tmp_path / "s")
    data = json.loads((snap / "forecasts.json").read_text())
    for c in data["countries"]:
        c["name"] = {"AAA": "Alpha", "BBB": "Beta"}[c["iso3"]]
        c["indicators"] = {"sb_events_12_raw": 12, "sb_fat_12_raw": 30, "sb_any_12": 1}
    (snap / "forecasts.json").write_text(json.dumps(data))
    meta = json.loads((snap / "meta.json").read_text())
    meta["run_id"] = "r1"
    (snap / "meta.json").write_text(json.dumps(meta))
    (snap / "monitoring.json").write_text(json.dumps({"gdelt": [
        {"iso3": "AAA", "day": f"2026-12-{d:02d}", "violent_events": 10 if d > 7 else 2} for d in range(1, 15)]}))
    pubs = tmp_path / "pubs"
    pubs.mkdir()
    return snap, pubs


@pytest.mark.parametrize("kind,kw,ref,slug", [
    ("monthly", {}, "GIL-GRA-2026-005", "gil-gra-2026-10-global-risk-assessment"),
    ("weekly", {}, "GIL-WIB-2026-W51", "gil-wib-2026-w51-weekly-briefing"),
    ("performance", {}, "GIL-FPR-2026-12", "gil-fpr-2026-12-forecasting-performance"),
    ("country", {"iso3": "aaa"}, "GIL-CRA-2026-001", "gil-cra-2026-12-17-aaa"),
    ("special", {"iso3": "AAA,BBB", "title": "Border crisis"}, "GIL-SR-2026-001", "gil-sr-2026-12-17-border-crisis"),
])
def test_every_draft_kind_is_a_draft_with_markers_and_valid_front_matter(tmp_path, kind, kw, ref, slug):
    from ewlab import brief

    snap, pubs = _brief_snapshot(tmp_path)
    (pubs / "old.md").write_text("---\nreference: GIL-GRA-2026-004\n---\n")
    got_slug, text = brief.draft(kind, snap, pubs, today=date(2026, 12, 17), **kw)
    assert got_slug == slug
    assert "status: draft" in text and f"reference: {ref}" in text and f"type: {brief.TYPES[kind]}" in text
    assert text.count(brief.MARK) >= 4
    # front matter values must not start with "[" except the countries list (the site parser reads them as lists)
    fm = text.split("---")[1]
    assert all(not line.split(":", 1)[1].strip().startswith("[") for line in fm.strip().splitlines()
               if not line.startswith("countries:"))
    assert "None |" not in text
    # the website build rejects anything that looks like active content (web/scripts/build-public-data.mjs)
    import re
    assert not re.search(r"<\s*(script|iframe|object|embed|form)\b|\son[a-z]+\s*=|javascript:", text.split("---", 2)[2], re.I)


def test_monthly_lists_watch_country_with_its_probability(tmp_path):
    from ewlab import brief

    snap, pubs = _brief_snapshot(tmp_path)
    _, text = brief.draft("monthly", snap, pubs, today=date(2026, 12, 17))
    assert "Alpha: 50%" in text


def test_weekly_reports_machine_coded_change_with_label(tmp_path):
    import re

    from ewlab import brief

    snap, pubs = _brief_snapshot(tmp_path)
    _, text = brief.draft("weekly", snap, pubs, today=date(2026, 12, 17))
    assert re.search(r"\| Alpha +\| 70 +\| 14 +\| \+56 +\|", text) and brief.MACHINE in text


def test_unknown_country_is_refused(tmp_path):
    from ewlab import brief

    snap, pubs = _brief_snapshot(tmp_path)
    with pytest.raises(ValueError):
        brief.draft("country", snap, pubs, iso3="ZZZ")


def test_brief_never_overwrites(tmp_path):
    from ewlab import brief

    snap, pubs = _brief_snapshot(tmp_path)
    assert brief.write("monthly", snap, pubs) is not None
    before = next(pubs.glob("gil-gra-*.md")).read_text()
    assert brief.write("monthly", snap, pubs) is None
    assert next(pubs.glob("gil-gra-*.md")).read_text() == before


# ---------------------------------------------------------------- risk domains
def test_domain_registry_is_consistent_and_only_the_approved_target_is_in_production():
    from ewlab import domains

    assert domains.validate_registry() == []
    assert [t.id for t in domains.production_targets()] == [config.TARGET_ID]


def test_domain_ids_match_the_website():
    import re
    from pathlib import Path

    from ewlab import domains

    ts = (Path(__file__).resolve().parents[2] / "web" / "lib" / "gil" / "coverage.ts").read_text()
    web_ids = re.findall(r'^\s{4}id: "([a-z-]+)"', ts, re.M)
    web_status = re.findall(r'^\s{4}status: "([a-z]+)"', ts, re.M)
    assert web_ids == [d.id for d in domains.DOMAINS]
    assert web_status == [d.status for d in domains.DOMAINS]


def test_forward_any_works_for_any_count_column():
    import pandas as pd

    from ewlab.panel import forward_any

    months = pd.period_range("2020-01", "2020-06", freq="M")
    p = pd.DataFrame({"iso3": ["A"] * 6, "month": months, "sb_n": [0, 0, 1, 0, 0, 0], "ns_n": [0, 0, 0, 0, 2, 0]})
    y = forward_any(p, "sb_n", 1, pd.Period("2020-06", "M"))
    assert list(y.fillna(-1)) == [0, 1, 0, 0, 0, -1]
    y = forward_any(p, "ns_n", 3, pd.Period("2020-06", "M"))
    assert list(y.fillna(-1)) == [0, 1, 1, -1, -1, -1]


def test_candidate_targets_have_panel_columns():
    from ewlab import domains, panel

    import inspect
    src = inspect.getsource(panel)
    for t in domains.TARGETS:
        if t.status in ("production", "candidate"):
            assert t.panel_column and f'"{t.panel_column}"' in src, t.id


def test_news_fallback_from_daily_event_files():
    import pandas as pd

    from ewlab.sources import gdelt

    def row(i, root, fips, mentions, url):
        r = [""] * 58
        r[0], r[1], r[28], r[29], r[31], r[51], r[57] = str(i), "20261216", str(root), "4", str(mentions), fips, url
        return r

    raw = pd.DataFrame([row(1, 19, "SU", 50, "https://a.example/1"), row(2, 19, "SU", 10, "https://a.example/1"),
                        row(3, 4, "SU", 99, "https://b.example/2"), row(4, 18, "ML", 5, "not a url"),
                        row(5, 20, "ML", 7, "https://c.example/3")])
    links = gdelt.violent_sources(raw, {"SDN", "MLI"})
    assert sorted(links["url"]) == ["https://a.example/1", "https://c.example/3"]  # one row per URL, violent only
    news = gdelt.news_from_events(links, [("SDN", "Sudan"), ("MLI", "Mali")])
    assert set(news["iso3"]) == {"SDN", "MLI"} and news["title"].str.contains("not checked").all()
    assert news.loc[news["iso3"] == "SDN", "domain"].item() == "a.example"

    # fallback only fills countries the DOC API returned nothing for
    doc = pd.DataFrame([{"iso3": "SDN", "url": "https://x", "title": "t", "domain": "x", "seen_at": None,
                         "language": "English", "query": "q"}])
    merged, added = gdelt.fill_missing(doc, links, [("SDN", "Sudan"), ("MLI", "Mali")])
    assert added == 1 and sorted(merged["iso3"]) == ["MLI", "SDN"]


def test_table_is_padded_like_prettier():
    from ewlab.brief import table

    assert table(["A", "Long header"], [["x", 1], ["longer", "–"]]) == [
        "| A      | Long header |", "| ------ | ----------- |", "| x      | 1           |", "| longer | –           |"]
