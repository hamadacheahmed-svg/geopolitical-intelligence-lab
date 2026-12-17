"""Command line entry point.

    python -m ewlab run            # ingest, validate, forecast, publish
    python -m ewlab run --quick    # fewer bootstrap members, no GDELT news (for testing)
    python -m ewlab health         # source reachability and freshness (read-only)
    python -m ewlab qc             # quality checks on the public snapshot (read-only)
    python -m ewlab validation     # accuracy, calibration, false alarms, missed events (read-only)
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone

import numpy as np
import pandas as pd

from . import catalog, config, model, panel as panel_mod, publish, store
from .runlog import RunLog, now_iso
from .sources import acled, gdelt, ucdp, vdem, views, worldbank


def run(quick: bool = False, skip_news: bool = False) -> int:
    log = RunLog()
    run_date = datetime.now(timezone.utc).date().isoformat()
    print(f"Run {log.run_id} on {run_date}; model {config.MODEL_VERSION}")
    config.BUILD_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Country universe (World Bank list of economies, aggregates removed).
    with log.source("worldbank-countries") as rec:
        countries = worldbank.fetch_countries()
        rec.rows_valid = len(countries)
        rec.source_version = "World Bank country API"
    if not log.ok("worldbank-countries"):
        print("Cannot build the country list; stopping.")
        return _finish(log, ok=False)
    universe = set(countries["iso3"])
    names = dict(zip(countries["iso3"], countries["name"]))

    # 2. Sources. Each failure is recorded and the run carries on where it can.
    events = cutoff = wb = vd = gd = acl = vw = None
    with log.source("ucdp-ged") as rec:
        events, cutoff = ucdp.ingest(rec)
    with log.source("worldbank-wdi") as rec:
        wb = worldbank.ingest(rec, universe)
    with log.source("vdem") as rec:
        vd = vdem.ingest(rec, universe)
    gd_links: list = []
    with log.source("gdelt-events") as rec:
        gd = gdelt.ingest_events(rec, universe, links_out=gd_links)
    with log.source("acled") as rec:
        acl = acled.ingest(rec, universe)
    with log.source("views") as rec:
        vw = views.ingest(rec, universe)

    if events is None:
        print("UCDP GED is required for the target; no forecasts this run.")
        return _finish(log, ok=False)

    # 3. Panel, validation, forecasts.
    print(f"Data cutoff: {cutoff.date()}")
    if vw is not None and {"year", "month"} <= set(vw.columns):
        # Keep VIEWS forecasts for the months our longest horizon covers.
        cm0 = pd.Period(cutoff, "M")
        vm = pd.PeriodIndex.from_fields(year=vw["year"].astype(int), month=vw["month"].astype(int), freq="M")
        vw = vw[(vm > cm0) & (vm <= cm0 + max(config.HORIZONS.values()))].reset_index(drop=True)
    p = panel_mod.build(events, countries, wb, vd, cutoff)
    p.to_parquet(config.BUILD_DIR / "panel.parquet")
    evaluation, fcs = {}, []
    members = 5 if quick else config.BOOTSTRAP_MEMBERS
    for days in config.HORIZONS:
        print(f"Validating {days}-day horizon")
        bt_rows: list = []
        ev = model.validate(p, days, rows_out=bt_rows if days == config.PRIMARY_HORIZON_DAYS else None)
        evaluation[days] = ev
        if bt_rows:
            print(f"Backtest predictions written to {publish.write_backtest(bt_rows, days)}")
        fcs.append(model.forecast(p, days, ev["selected_model"], cutoff, members=members))
    fc = pd.concat(fcs, ignore_index=True)
    fcr = publish.forecast_records(fc, cutoff, run_date, log.run_id, evaluation)
    publish.write_archive(fcr, cutoff)
    archive, live = publish.live_evaluation(p, cutoff)
    if not archive.empty:  # update statuses of the current run's rows from the archive
        st = archive.set_index("forecast_id")
        fcr["evaluation_status"] = fcr["forecast_id"].map(st["evaluation_status"]).fillna("pending")
    alert_rows = publish.alerts(fcr, p, cutoff, names)
    print(f"Alert archive: {publish.write_alert_snapshot(alert_rows, cutoff, run_date, log.run_id)}")
    print(f"Scored forecasts: {publish.write_outcomes(archive, p)}")
    imp = model.importance(p, config.PRIMARY_HORIZON_DAYS)

    # 4. News evidence for the highest-risk countries (GDELT DOC API).
    news = None
    if not skip_news and not quick:
        top = (fcr[fcr["horizon_days"] == config.PRIMARY_HORIZON_DAYS]
               .sort_values("probability", ascending=False).head(config.GDELT_NEWS_COUNTRIES))
        with log.source("gdelt-news") as rec:
            news = gdelt.fetch_news(rec, [(i, names[i]) for i in top["iso3"]])
            rec.rows_valid = len(news)
            rec.source_version = "GDELT DOC 2.0 API"
            if gd_links:
                # The DOC API refuses GitHub's shared runners at times; for countries it returned nothing
                # for, use source links from the daily event files (downloaded anyway, not rate limited).
                news, added = gdelt.fill_missing(news, pd.concat(gd_links, ignore_index=True),
                                                 [(i, names[i]) for i in top["iso3"]])
                if added:
                    rec.rows_valid = len(news)
                    rec.source_version = "GDELT DOC 2.0 API + daily event files (fallback)"
                    rec.status = "partial"
                    rec.message += f"Added {added} source links from the daily event files. "
            if news.empty:
                rec.status = "failed"
                rec.message += "No articles returned."

    # 5. Recent events for the map (last 3 months, slim columns).
    cm = pd.Period(cutoff, "M")
    recent = events[events["date_start"] >= (cm - 2).to_timestamp()][
        ["id", "iso3", "type_of_violence", "date_start", "date_end", "best", "latitude", "longitude",
         "conflict_name", "side_a", "side_b", "where_description", "source_headline", "release_kind"]].copy()
    recent["source_headline"] = recent["source_headline"].astype(str).str.slice(0, 200)

    # 6. Publish to Supabase (if the secret key is present) and to the snapshot.
    meta = {
        "run_id": log.run_id, "generated_at": now_iso(), "forecast_date": run_date,
        "data_cutoff": cutoff.date().isoformat(), "model_version": config.MODEL_VERSION,
        "target_id": config.TARGET_ID, "target_definition": config.TARGET_DEFINITION,
        "horizons": {str(d): {"months": m, "validated": True, "selected_model": evaluation[d]["selected_model"]}
                     for d, m in config.HORIZONS.items()},
        "alert_thresholds": config.ALERT_THRESHOLDS, "supabase": store.enabled(), "quick_mode": quick,
        "status_note": ("Statistical forecasts from a validated model. They are probabilities, not predictions "
                        "that an event will happen, and they inherit the limits of UCDP coverage."),
    }
    if store.enabled():
        with log.source("supabase-publish") as rec:
            n = 0
            n += store.upsert("ew_sources", catalog.SOURCES)
            n += store.upsert("ew_countries", countries)
            cmo = p[["iso3", "month", "sb_n", "sb_f", "ns_n", "ns_f", "os_n", "os_f"]].rename(columns={
                "sb_n": "sb_events", "sb_f": "sb_fatalities", "ns_n": "ns_events", "ns_f": "ns_fatalities",
                "os_n": "os_events", "os_f": "os_fatalities"})
            n += store.upsert("ew_country_month", cmo.assign(source_version=log.sources["ucdp-ged"].source_version))
            keep_from = (cm - config.EVENTS_STORE_MONTHS + 1).to_timestamp()
            ev = events[events["date_start"] >= keep_from].rename(columns={"id": "ucdp_id"})
            ev = ev[["ucdp_id", "iso3", "type_of_violence", "date_start", "date_end", "best", "low", "high",
                     "deaths_civilians", "conflict_name", "dyad_name", "side_a", "side_b", "where_description",
                     "adm_1", "latitude", "longitude", "where_prec", "date_prec", "source_headline",
                     "release_kind", "source_version"]].copy()
            for c in ("date_start", "date_end"):
                ev[c] = ev[c].dt.date
            n += store.upsert("ew_conflict_events", ev)
            ind = pd.concat([x.assign(source_id=s) for x, s in ((wb, "worldbank-wdi"), (vd, "vdem")) if x is not None])
            n += store.upsert("ew_indicators", ind[["iso3", "year", "indicator", "value", "source_id"]])
            if gd is not None:
                n += store.upsert("ew_gdelt_country_day", gd)
            if news is not None and not news.empty:
                n += store.upsert("ew_news_items", news)
            if acl is not None:
                n += store.upsert("ew_acled_country_month", acl)
            if vw is not None:
                cols = [c for c in vw.columns if c not in ("iso3", "run", "month_id")]
                vrows = [{"run": r["run"], "iso3": r["iso3"], "month_id": int(r.get("month_id", 0) or 0),
                          "data": {c: r[c] for c in cols}} for r in store.records(vw)]
                n += store.upsert("ew_views_forecasts", vrows)
            n += store.upsert("ew_model_versions", [{
                "model_version": config.MODEL_VERSION, "family": config.MODEL_FAMILY, "target_id": config.TARGET_ID,
                "target_definition": config.TARGET_DEFINITION, "features": panel_mod.FEATURE_LABELS,
                "horizons": config.HORIZONS}])
            evrows = [{"model_version": config.MODEL_VERSION, "horizon_days": d, "kind": "rolling_origin",
                       "data_cutoff": meta["data_cutoff"], "selected_model": e["selected_model"],
                       "metrics": e["pooled"], "calibration": e["calibration"], "folds": e["folds"]}
                      for d, e in evaluation.items()]
            evrows += [{"model_version": config.MODEL_VERSION, "horizon_days": d, "kind": "live",
                        "data_cutoff": meta["data_cutoff"], "selected_model": None,
                        "metrics": e["metrics"], "calibration": e["calibration"], "folds": None}
                       for d, e in live.items()]
            n += store.upsert("ew_evaluations", publish.sanitize(evrows))
            allf = pd.concat([archive.drop(columns=[c for c in ("uncertainty_method",) if c in archive]), fcr],
                             ignore_index=True).drop_duplicates("forecast_id", keep="last") if not archive.empty else fcr
            allf = allf.assign(uncertainty_method=publish.UNCERTAINTY_METHOD)
            n += store.upsert("ew_forecasts", allf)
            n += store.upsert("ew_alerts", publish.sanitize(alert_rows))
            rec.rows_stored = n
            rec.source_version = "Supabase REST upsert"
        meta["supabase"] = log.ok("supabase-publish")
    else:
        with log.source("supabase-publish") as rec:
            rec.status = "skipped"
            rec.message = "The database keys are not set in GitHub secrets: wrote the public snapshot only."

    publish.snapshot(meta=meta, countries=countries, panel=p, fcr=fcr, evaluation=evaluation, live=live,
                     alert_rows=alert_rows, events_recent=recent, gdelt=gd, news=news, acled=acl, views=vw,
                     sources=catalog.SOURCES, runs=log.as_records(), importance=imp)
    # The snapshot is written either way, but a failed database publish must fail the run so it
    # is noticed (it used to leave the run green while the website's API served old data).
    published = log.sources["supabase-publish"].status != "failed"
    if not published:
        print("::error::Publishing to the database failed; the snapshot was written but the API is out of date.")
    return _finish(log, ok=published)


def _finish(log: RunLog, ok: bool) -> int:
    recs = log.as_records()
    config.BUILD_DIR.mkdir(parents=True, exist_ok=True)
    (config.BUILD_DIR / "run-log.json").write_text(json.dumps(recs, indent=1, default=str))
    if store.enabled():
        try:
            store.upsert("ew_ingestion_runs", recs)
        except Exception as e:  # the log itself must not hide the run's result
            print(f"Could not store the run log: {e}")
    print(json.dumps([{k: r[k] for k in ("source_id", "status", "rows_valid", "message")} for r in recs], indent=1))
    return 0 if ok else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="ewlab")
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run", help="ingest, validate, forecast and publish")
    r.add_argument("--quick", action="store_true")
    r.add_argument("--skip-news", action="store_true")
    for name, hlp in (("health", "check source reachability and freshness"),
                      ("qc", "quality checks on the public snapshot"),
                      ("validation", "forecast validation report from the backtest")):
        x = sub.add_parser(name, help=hlp)
        x.add_argument("--snapshot", default=str(config.SNAPSHOT_DIR))
        x.add_argument("--json", default="", help="also write the report as JSON to this path")
        x.add_argument("--markdown", default="", help="also append a Markdown summary to this path "
                       "(for example $GITHUB_STEP_SUMMARY)")
    x = sub.add_parser("news", help="test the GDELT news fetch for the current highest-risk countries (read-only)")
    x.add_argument("--snapshot", default=str(config.SNAPSHOT_DIR))
    x.add_argument("--json", default="")
    x = sub.add_parser("brief", help="draft a GIL publication (status: draft; never published automatically)")
    x.add_argument("kind", choices=["weekly", "monthly", "performance", "country", "special"])
    x.add_argument("--iso3", default="", help="country code(s), comma-separated, for country and special reports")
    x.add_argument("--title", default="", help="title of a special report")
    x.add_argument("--snapshot", default=str(config.SNAPSHOT_DIR))
    x.add_argument("--out", default=str(config.REPO_DIR / "web" / "content" / "publications"))
    a = ap.parse_args(argv)
    np.seterr(all="ignore")
    if a.cmd == "brief":
        from pathlib import Path

        from . import brief
        out = brief.write(a.kind, Path(a.snapshot), Path(a.out),
                          config.REPO_DIR / "web" / "content" / "review" / "notes.json", iso3=a.iso3, title=a.title)
        print(f"Draft written to {out}" if out else "A report for this period already exists; nothing written.")
        return 0
    if a.cmd == "news":
        return _news(a)
    if a.cmd == "run":
        return run(quick=a.quick, skip_news=a.skip_news)
    return _report(a)


def _report(a) -> int:
    from pathlib import Path

    from . import health, qc, validation

    if a.cmd == "health":
        rep = health.summary(health.run_checks())
        md, ok = health.markdown(rep), rep["ok"]
    elif a.cmd == "qc":
        rep = qc.report(qc.check_snapshot(Path(a.snapshot)))
        md, ok = qc.markdown(rep), rep["ok"]
    else:
        rep = validation.build(Path(a.snapshot))
        md, ok = validation.markdown(rep), "models" in rep["backtest"]
    print(md)
    if a.json:
        Path(a.json).parent.mkdir(parents=True, exist_ok=True)
        Path(a.json).write_text(json.dumps(rep, indent=1, default=str))
    if a.markdown:
        with open(a.markdown, "a") as f:
            f.write(md + "\n")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())


def _news(a) -> int:
    """Fetch news for the snapshot's 15 highest 90-day forecasts and report what came back.
    Writes nothing to the database or the snapshot."""
    from pathlib import Path

    from .runlog import SourceRun

    fc = json.loads((Path(a.snapshot) / "forecasts.json").read_text())["countries"]
    top = sorted(fc, key=lambda c: -(c["forecasts"].get("90", {}).get("p") or 0))[:config.GDELT_NEWS_COUNTRIES]
    rec = SourceRun("gdelt-news")
    pairs = [(c["iso3"], c["name"]) for c in top]
    df = gdelt.fetch_news(rec, pairs)
    doc_rows = len(df)
    links: list = []  # same fallback as `ewlab run`
    gdelt.ingest_events(SourceRun("gdelt-events"), {c["iso3"] for c in fc}, links_out=links)
    df, added = gdelt.fill_missing(df, pd.concat(links, ignore_index=True) if links else None, pairs)
    rec.message += f"DOC API rows: {doc_rows}; fallback rows from daily event files: {added}. "
    counts = df.groupby("iso3").size().to_dict() if not df.empty else {}
    rep = {"checked_at": now_iso(), "status": rec.status if rec.status != "running" else "success",
           "message": rec.message, "articles": len(df), "countries_with_articles": len(counts),
           "by_country": {c["iso3"]: counts.get(c["iso3"], 0) for c in top},
           "newest": str(df["seen_at"].max()) if not df.empty else None}
    print(json.dumps(rep, indent=1))
    if a.json:
        Path(a.json).parent.mkdir(parents=True, exist_ok=True)
        Path(a.json).write_text(json.dumps(rep, indent=1))
    return 0 if len(df) else 1
