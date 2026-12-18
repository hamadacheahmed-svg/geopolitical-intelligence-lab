"""`python -m ewlab.risk lab OUT_DIR` : Phase 3 lab run (GitHub Actions only; read-only).

1. probes candidate sources, 2. builds the category panels, 3. validates every target under the
frozen protocol, 4. writes a country-level and global monitor. Nothing is published."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from ..runlog import RunLog
from ..sources import ucdp, vdem, worldbank
from . import annual, data, evaluate, monthly
from .frameworks import CATEGORIES, all_targets

PROTOCOL = "docs/gil/phase3/VALIDATION_PROTOCOL.md v1.0 + VALIDATION_PROTOCOL_V1_1.md v1.1"


def _r(x, k=4):
    return None if x is None or (isinstance(x, float) and np.isnan(x)) else round(float(x), k)


def _latest(long: pd.DataFrame | None, code: str) -> dict[str, tuple[int, float]]:
    if long is None or long.empty:
        return {}
    d = long[long["indicator"] == code].dropna(subset=["value"]).sort_values("year")
    return {i: (int(g.iloc[-1].year), float(g.iloc[-1].value)) for i, g in d.groupby("iso3")}


def lab(out: Path) -> int:
    out.mkdir(parents=True, exist_ok=True)
    now = datetime.now(timezone.utc)
    log = RunLog()
    res: dict = {"generated_at": now.replace(microsecond=0).isoformat(), "protocol": PROTOCOL,
                 "status": "lab only - not published", "sources": {}, "targets": {}}

    res["probe"] = data.probe()
    with log.source("worldbank-countries") as rec:
        countries = worldbank.fetch_countries()
    universe = set(countries["iso3"])
    names = dict(zip(countries["iso3"], countries["name"]))
    events = cutoff = wb = vd = coups = acd = None
    with log.source("ucdp-ged") as rec:
        events, cutoff = ucdp.ingest(rec)
    with log.source("worldbank-wdi") as rec:
        wb = data.fetch_worldbank(universe)
    with log.source("vdem") as rec:
        vd = vdem.ingest(rec, universe)
    with log.source("powell-thyne") as rec:
        coups, meta = data.fetch_powell_thyne()
        res["sources"]["powell-thyne"] = meta
    with log.source("ucdp-acd") as rec:
        acd, meta = data.fetch_acd()
        res["sources"]["ucdp-acd"] = meta
    leaders = regimes = votes = freefair = sanctions = calendar = None
    votes_last = 0
    years = range(1946, now.year + 1)
    with log.source("powell-leaders") as rec:
        leaders = data.leader_years(data.fetch_powell_list("leaderlist"), years)
    with log.source("powell-regimes") as rec:
        regimes = data.regime_years(data.fetch_powell_list("regimelist"), years)
    with log.source("powell-elections") as rec:
        votes, votes_last = data.election_years(data.fetch_powell_list("electionlist"))
        res["sources"]["powell-elections"] = {"last_year": votes_last, "rows": len(votes)}
    with log.source("vdem-freefair") as rec:
        freefair = data.fetch_freefair(universe)
    with log.source("sanctions") as rec:
        sanctions, meta = data.fetch_sanctions()
        res["sources"]["sanctions"] = meta | {"un_countries": len(sanctions["un"]), "ofac_countries": len(sanctions["ofac"])}
    with log.source("election-calendar") as rec:
        calendar = data.fetch_election_calendar([now.year, now.year + 1])
        res["sources"]["election-calendar"] = {"entries": len(calendar),
                                               "with_source": sum(1 for e in calendar if e["source_url"]),
                                               "unmapped": sorted({e["country"] for e in calendar if not e["iso3"]})}
    regions = dict(zip(countries["iso3"], countries["wb_region"])) if "wb_region" in countries else None
    res["sources"]["runlog"] = [{k: r[k] for k in ("source_id", "status", "rows_valid", "message")}
                                for r in log.as_records()]
    if events is None:
        print("UCDP GED unavailable; stopping.")
        return 1
    res["data_cutoff"] = str(cutoff.date())

    # ------------------------------------------------------------------ annual targets
    this_year = now.year
    growth = wb[wb["indicator"] == "NY.GDP.MKTP.KD.ZG"] if wb is not None else pd.DataFrame()
    per_year = growth.groupby("year")["iso3"].nunique() if len(growth) else pd.Series(dtype=int)
    # A year counts as complete once it has at least 80% of the best-covered year's countries.
    wb_complete = int(per_year[per_year >= 0.8 * per_year.max()].index.max()) if len(per_year) else 0
    vdem_complete = int(vd["year"].max()) if vd is not None and len(vd) else 0
    acd_complete = int(acd["year"].max()) if acd is not None and len(acd) else 0
    coups_complete = this_year - 1  # the current year is not over
    res["completeness"] = {"coups": coups_complete, "acd": acd_complete, "worldbank": wb_complete,
                           "vdem": vdem_complete}
    ap = annual.build(sorted(universe), events, coups, acd, wb, vd, last=this_year,
                      coups_complete=coups_complete, acd_complete=acd_complete,
                      wb_complete=wb_complete, vdem_complete=vdem_complete, leaders=leaders, regimes=regimes,
                      votes=votes, votes_last=votes_last, freefair=freefair, regions=regions)
    current: dict[str, dict[str, float]] = {}
    oos_all = []
    for cat, spec in all_targets():
        ycol = f"y_{spec.outcome or spec.id}"
        if spec.unit == "country-year":
            panel = ap.assign(y=ap[ycol])
            folds = evaluate.annual_folds(panel, 2000)
        else:
            continue
        src_missing = ((spec.id.startswith("PI-COUP") and coups is None) or (spec.id == "IS-WAR" and acd is None)
                       or (spec.id == "EC-DIST" and wb is None)
                       or (spec.id == "PI-COUP2" and (leaders is None or regimes is None or votes is None))
                       or (spec.id == "EL-BACK2" and (freefair is None or leaders is None or regimes is None
                                                      or votes is None)))
        if src_missing:
            rep, oos = {"target": spec.id, "status": "not run", "reason": "source unavailable this run",
                        "passed": False, "checks": {}, "best_model": None,
                        "relative_calibration_error": None}, pd.DataFrame()
        else:
            rep, oos = evaluate.validate(panel, spec, folds)
        res["targets"][spec.id] = {"category": cat.id, **rep}
        if rep["status"] != "run":
            continue
        oos_all.append(oos.assign(target=spec.id))
        if spec.id.startswith("PI-COUP") and coups is not None:
            # Forecasts are issued on 1 January, so the lead time of a warned coup is its month of the year.
            first = coups.groupby(["iso3", "year"])["month"].min()
            hit = oos[(oos["y"] == 1) & (oos[f"p_{rep['best_model']}"] >= spec.threshold)]
            months = [first.get((r.iso3, int(r.test_year))) for r in hit.itertuples(index=False)]
            months = [m for m in months if m is not None and m == m]
            res["targets"][spec.id]["lead_time"] = {"warned_events": len(months), "events": int(oos["y"].sum()),
                                "median_lead_months": float(np.median(months)) if months else None,
                                "note": "forecast issued 1 January for the calendar year"}
        if spec.id != "IS-WAR":  # ACD has no data for the current year yet
            cur = panel[panel["year"] == this_year]
            p = evaluate.fit_current(panel, spec, rep["best_model"], cur)
            current[spec.id] = dict(zip(cur["iso3"], p))
            res["targets"][spec.id]["current_origin"] = f"1 January {this_year + 1}"

    # ----------------------------------------------------------------- monthly targets
    mp = monthly.build(events, countries, wb, vd, cutoff)
    for cat, spec in all_targets():
        if spec.unit != "country-month":
            continue
        panel = mp.assign(y=mp[f"y_{spec.id}"])
        rep, oos = evaluate.validate(panel, spec, evaluate.monthly_folds(panel, 2012, monthly.H))
        res["targets"][spec.id] = {"category": cat.id, **rep}
        if rep["status"] != "run":
            continue
        tag = spec.id[-2:].lower()  # ns | os
        n = mp[f"{tag}_n"]
        quiet = n.groupby(mp["iso3"]).transform(lambda x: x.shift(1).rolling(12, min_periods=12).sum()) == 0
        ons = mp[(n > 0) & quiet][["iso3", "period"]]
        res["targets"][spec.id]["lead_time"] = evaluate.lead_times(oos, ons, rep["best_model"], spec.threshold)
        oos_all.append(oos.assign(target=spec.id))
        cur = panel[panel["month"] == panel["month"].max()]
        p = evaluate.fit_current(panel, spec, rep["best_model"], cur)
        current[spec.id] = dict(zip(cur["iso3"], p))
        res["targets"][spec.id]["current_origin"] = f"data cutoff {cutoff.date()}"
    if oos_all:
        pd.concat(oos_all, ignore_index=True).to_csv(out / "oos_predictions.csv.gz", index=False)

    # ------------------------------------------------------------------- monitor
    last_m = mp[mp["month"] == mp["month"].max()].set_index("iso3")
    lw = {c: _latest(wb, c) for c in data.WB_EXTRA}
    lv = _latest(vd, "v2x_polyarchy")
    poly = vd[vd["indicator"] == "v2x_polyarchy"].set_index(["iso3", "year"])["value"] if vd is not None else None
    acd_i = acd.set_index(["iso3", "year"]) if acd is not None else None
    passed = {k: v.get("passed", False) for k, v in res["targets"].items()}
    today = now.date()

    def _edate(e):
        return pd.Timestamp(year=e["year"], month=e["month"], day=e["day"] or 28).date()

    upcoming = sorted([dict(e, date=f"{e['year']}-{e['month']:02d}" + (f"-{e['day']:02d}" if e["day"] else ""))
                       for e in (calendar or []) if e["iso3"] and _edate(e) >= today], key=_edate)
    countries_out = []
    for iso in sorted(universe):
        cps = coups[coups["iso3"] == iso] if coups is not None else pd.DataFrame(columns=["year"])
        recent = cps[cps["year"] >= this_year - 4]
        lc = cps.iloc[-1] if len(cps) else None
        row = last_m.loc[iso] if iso in last_m.index else None

        def ev(col):
            return int(round(float(np.expm1(row[col])))) if row is not None and col in row else None

        def wbv(code):
            yv = lw[code].get(iso)
            return {"value": _r(yv[1], 2), "year": yv[0]} if yv else None

        pv = lv.get(iso)
        ch3 = None
        if pv and poly is not None and (iso, pv[0] - 3) in poly.index:
            ch3 = _r(pv[1] - poly[(iso, pv[0] - 3)], 3)
        inter10 = 0
        if acd_i is not None:
            inter10 = int(sum(acd_i["inter"].get((iso, y), 0) for y in range(acd_complete - 9, acd_complete + 1)))

        def model(tid):
            alt = f"{tid}2"  # a v1.1 target replaces its v1.0 version once it passes
            if passed.get(alt):
                tid = alt
            p = current.get(tid, {}).get(iso)
            return {"target": tid, "probability": _r(p, 4), "validated": bool(passed.get(tid))} if p is not None else None

        countries_out.append({
            "iso3": iso, "name": names.get(iso),
            "political-instability": {
                "coups_5y": int(len(recent)),
                "last_coup": ({"date": f"{int(lc.year)}-{int(lc.month):02d}-{int(lc.day):02d}",
                               "outcome": "successful" if lc.success else "failed"} if lc is not None else None),
                "polyarchy": {"value": _r(pv[1], 3), "year": pv[0]} if pv else None,
                "sb_events_12m": ev("sb_events_12"), "gdp_growth": wbv("NY.GDP.MKTP.KD.ZG"),
                "model": model("PI-COUP")},
            "interstate-tensions": {
                "interstate_now": bool(acd_i["inter"].get((iso, acd_complete), 0)) if acd_i is not None else None,
                "interstate_primary": (bool(acd_i["inter_primary"].get((iso, acd_complete), 0))
                                       if acd_i is not None and "inter_primary" in acd_i else None),
                "interstate_year": acd_complete, "interstate_10y": inter10,
                "milex": wbv("MS.MIL.XPND.GD.ZS"), "sb_events_12m": ev("sb_events_12"), "model": None},
            "political-violence": {
                "ns_events_12m": ev("ns_events_12"), "os_events_12m": ev("os_events_12"),
                "os_fat_12m": ev("os_fat_12"), "model_ns": model("PV-NS"), "model_os": model("PV-OS")},
            "economic-crises": {
                "sanctions_un": (sanctions or {}).get("un", {}).get(iso),
                "sanctions_ofac": (sanctions or {}).get("ofac", {}).get(iso),
                "inflation": wbv("FP.CPI.TOTL.ZG"), "gdp_growth": wbv("NY.GDP.MKTP.KD.ZG"),
                "reserves": wbv("FI.RES.TOTL.MO"), "current_account": wbv("BN.CAB.XOKA.GD.ZS"),
                "model": model("EC-DIST")},
            "elections-democracy": {
                "polyarchy": {"value": _r(pv[1], 3), "year": pv[0]} if pv else None,
                "polyarchy_change_3y": ch3, "model": model("EL-BACK"),
                "elections": [e for e in upcoming if e["iso3"] == iso]},
        })
    monitor = {"generated_at": res["generated_at"], "data_cutoff": res["data_cutoff"], "protocol": PROTOCOL,
               "status": "lab only - not published", "completeness": res["completeness"],
               "categories": [{"id": c.id, "domain_id": c.domain_id, "title": c.title, "question": c.question,
                               "method": c.method, "limits": list(c.limits),
                               "indicators": [vars(i) for i in c.indicators],
                               "targets": [{"id": t.id, "definition": t.definition, "unit": t.unit,
                                            "validated": bool(passed.get(t.id))} for t in c.targets]}
                              for c in CATEGORIES],
               "elections": upcoming,
               "sanctions_meta": res["sources"].get("sanctions"),
               "validation": {k: ({kk: v.get(kk) for kk in ("status", "reason", "passed", "checks", "best_model",
                                                                      "relative_calibration_error", "early_warning",
                                                                      "early_warning_value", "lead_time",
                                                                      "split_half_skill")}
                              | ({"pooled": {m: {x: v["pooled"][m].get(x) for x in (
                                  "n", "events", "brier", "auc", "skill_vs_climatology", "alerts", "hits",
                                  "false_alarms", "missed", "precision", "recall", "top10", "threshold")}
                                            for m in v["pooled"]},
                                 "onset": {m: {x: v["onset"][m].get(x) for x in (
                                     "n", "events", "brier", "auc", "alerts", "hits", "false_alarms", "missed")}
                                           for m in v["onset"]}} if v.get("status") == "run" else {}))
                              for k, v in res["targets"].items()},
               "countries": countries_out}
    (out / "results.json").write_text(json.dumps(res, indent=1, default=str))
    (out / "monitor.json").write_text(json.dumps(monitor, default=str))
    summary = {"data_cutoff": res["data_cutoff"], "completeness": res["completeness"],
               "probe": [{k: p.get(k) for k in ("id", "ok", "http", "last_modified", "error")} for p in res["probe"]],
               "sources": {k: v for k, v in res["sources"].items() if k != "runlog"},
               "runlog": res["sources"]["runlog"], "validation": monitor["validation"]}
    print("=====PHASE3 RESULTS JSON")
    print(json.dumps(summary, default=str))
    print("=====END PHASE3 RESULTS JSON")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="ewlab.risk")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("lab")
    s.add_argument("out", type=Path)
    sub.add_parser("probe")
    sub.add_parser("inspect")
    a = ap.parse_args(argv)
    if a.cmd == "inspect":
        from .inspect import main as inspect_main
        return inspect_main()
    if a.cmd == "probe":
        print(json.dumps(data.probe(), indent=1))
        return 0
    return lab(a.out)


if __name__ == "__main__":
    sys.exit(main())
