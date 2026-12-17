"""EXP008c (protocol v1.3, section 9): documented review inputs for Jamaica. Lab only, read-only.

    python lab/exp008/exp008c.py <repro_dir> <out_dir>
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import exp008 as e  # noqa: E402
from candidate import carry_forward  # noqa: E402

model, config, ucdp, FEATURES = e.model, e.config, e.ucdp, e.panel.FEATURES
R: dict = {"experiment": "EXP008c", "protocol": "lab/exp008/PROTOCOL.md v1.3 section 9"}


def p90(P, feats=FEATURES, members=0):
    tr = P[P["y_90"].notna()]
    now = P[(P["month"] == e.CM) & (P["iso3"] == "JAM")]
    m = model.make("xgb", 0).fit(tr[feats], tr["y_90"].astype(int))
    out = {"p": round(float(m.predict_proba(now[feats])[0, 1]), 4)}
    if members:
        rng = np.random.default_rng(42)
        isos = tr["iso3"].unique()
        groups = {i: g for i, g in tr.groupby("iso3")}
        boot = []
        for b in range(members):
            bt = pd.concat([groups[i] for i in rng.choice(isos, size=len(isos), replace=True)], ignore_index=True)
            boot.append(float(model.make("xgb", b).fit(bt[feats], bt["y_90"].astype(int)).predict_proba(now[feats])[0, 1]))
        out["p10"], out["p90"] = round(float(np.percentile(boot, 10)), 4), round(float(np.percentile(boot, 90)), 4)
    return out


def main():
    A = e.inputs()
    # 1. Every UCDP record for Jamaica since 2015 (GW code 51), from the frozen files.
    recs = []
    for f in e.CK["ucdp"]:
        raw = ucdp._read_csv_or_zip(e.RAW / Path(f["url"]).name)
        cid = pd.to_numeric(raw.get("country_id"), errors="coerce")
        r = raw[(cid == 51) & (pd.to_datetime(raw["date_start"], errors="coerce") >= "2015-01-01")]
        cols = [c for c in ("id", "date_start", "date_end", "type_of_violence", "conflict_name", "dyad_name", "side_a",
                            "side_b", "best", "low", "high", "deaths_civilians", "where_description", "adm_1",
                            "where_prec", "date_prec", "event_clarity", "source_headline", "source_article",
                            "source_office", "number_of_sources") if c in r]
        for row in r[cols].to_dict("records"):
            recs.append({"dataset_version": f["version"], **{k: (None if pd.isna(v) else str(v)) for k, v in row.items()}})
    R["ucdp_records_jamaica_since_2015"] = recs
    # 2. Infant mortality series.
    wb = pd.read_csv(e.REPRO / "inputs" / "wb.csv")
    imr = wb[(wb["indicator"] == "SP.DYN.IMRT.IN")]
    R["jamaica_infant_mortality"] = imr[imr["iso3"] == "JAM"].sort_values("year")[["year", "value"]].tail(12).to_dict("records")
    countries = pd.read_csv(e.REPRO / "inputs" / "countries.csv")
    # 3. Sensitivity.
    B = carry_forward(A, months=36)
    lac = set(countries.loc[countries["wb_region"].astype(str).str.contains("Latin America", na=False), "iso3"])
    C = B.copy()
    rowj = (C["iso3"] == "JAM") & (C["month"] == e.CM)
    lac_now = C[(C["month"] == e.CM) & C["iso3"].isin(lac)]["wb_infant_mort"]
    C.loc[rowj, "wb_infant_mort"] = float(lac_now.median())
    R["sensitivity_90d"] = {
        "v1.0.0": p90(A),
        "C1 (candidate), with 80% bootstrap interval": p90(B, members=25),
        "infant mortality dropped": p90(B, feats=[f for f in FEATURES if f != "wb_infant_mort"]),
        f"infant mortality = LAC median ({lac_now.median():.1f}, n={lac_now.notna().sum()})": p90(C),
    }
    # 4. Empirical base rate for 'one isolated event'.
    P = A.sort_values(["iso3", "month"]).copy()
    g = P.groupby("iso3")["sb_n"]
    P["prior_120"] = g.transform(lambda x: x.shift(12).rolling(120, min_periods=1).sum())
    case = (P["y_90"].notna() & (np.expm1(P["sb_events_12"]).round() == 1) & (P["sb_any_3"] == 0) & (P["prior_120"].fillna(0) == 0))
    R["empirical_base_rate_isolated_single_event"] = {
        "country_months": int(case.sum()), "countries": int(P.loc[case, "iso3"].nunique()),
        "event_within_90d_rate": round(float(P.loc[case, "y_90"].mean()), 4) if case.any() else None,
        "countries_with_any_follow_up_event": sorted(P.loc[case & (P["y_90"] == 1), "iso3"].unique().tolist())}
    e.R.clear()
    e.R.update(R)
    e.finish("COMPLETED", 0)


if __name__ == "__main__":
    main()
