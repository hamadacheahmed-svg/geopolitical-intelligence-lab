"""HX003: confirmatory test. Do combined political and economic indicators improve forecasts of
*new* intrastate armed conflict over the ten-year conflict model, in the post-Cold-War period,
and is any gain robust to temporal dependence, regional spillovers and resampling choices?

Rules frozen in docs/gil/history/HX003_PROTOCOL.md before any modelling run. Lab only: nothing
is published, production model ew-cm-sb-1.0.0 is untouched.

Core-data rule (Med, 18 Dec 2026): only commercially usable licences (UCDP/PRIO ACD, V-Dem via
OWID, Maddison, World Bank WDI). `licence.require(..., "commercial")` runs before any download.

Two commands:
* ``inputs OUT``: download and describe the inputs only (no model is fitted). Used once before
  the protocol is frozen, to confirm which series exist; it cannot see any forecast result.
* ``run OUT``: the frozen experiment.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from . import data, hx002, inventory, licence, provenance, walkforward as wf
from ..http import download

PROTOCOL_VERSION = "1.0"
CORE_SOURCES = ["ucdp-prio-acd", "vdem", "maddison", "worldbank-wdi"]
FIRST_ORIGIN = 1990
TRAIN_FROM = 1946           # training rows from 1946 (expanding window); test origins 1990+
HORIZONS = (5, 1)            # 5 = primary, 1 = secondary
PRIMARY_H = 5
N_BOOT = 1000
N_PLACEBO = 20
SEED = 20261221
BLOCK_YEARS = 5
SPLITS = ((1990, 2004), (2005, 2020))

WDI_SERIES = {"NY.GDP.PCAP.KD.ZG": "wdi_growth", "FP.CPI.TOTL.ZG": "wdi_infl_raw"}
WDI_URL = "https://api.worldbank.org/v2/country/all/indicator/{code}?format=json&per_page=20000&date=1960:2025&page={page}"
# Extra V-Dem indices via OWID. Candidates are tried by `inputs`; the protocol fixes the slugs.
EXTRA_OWID_CANDIDATES = {
    "physviol": ("physical-violence-index", "human-rights-index-vdem", "physical-integrity-rights-index-vdem"),
    "civlib": ("civil-liberties-index-vdem", "civil-liberties-index", "civil-liberties-vdem"),
}
# Fixed in the protocol after the inputs check (run 50740334200): the file behind each slug
# carries the V-Dem variable named in the comment.
EXTRA_OWID: dict[str, str] = {
    "physviol": "physical-integrity-rights-index-vdem",  # phys_integr_libs_vdem (V-Dem physical violence index)
    "civlib": "civil-liberties-index-vdem",              # civ_libs_vdem (V-Dem civil liberties index)
}

LAGS = {"acd": 1, "vdem": 1, "maddison": 2, "wdi": 1}
TEN = list(data.SHORT_FEATURES)
VDEM = list(hx002.VDEM_COLS)
MAD = list(hx002.MAD_COLS)
WDI = ["wdi_growth", "wdi_infl"]
SPILL = ["region_conflict_share"]


# ----------------------------------------------------------------------------------- data
def parse_wdi(pages: list, name: str) -> pd.DataFrame:
    rows = []
    for page in pages:
        for r in (page[1] or []) if isinstance(page, list) and len(page) > 1 else []:
            rows.append({"iso3": r.get("countryiso3code") or "", "year": r.get("date"), name: r.get("value")})
    df = pd.DataFrame(rows, columns=["iso3", "year", name])
    df["year"] = pd.to_numeric(df["year"], errors="coerce")
    df[name] = pd.to_numeric(df[name], errors="coerce")
    df = df[df["iso3"].astype(str).str.fullmatch(r"[A-Z]{3}") & df["year"].notna()]
    df["year"] = df["year"].astype(int)
    return df.drop_duplicates(["iso3", "year"], keep="last").reset_index(drop=True)


def fetch_wdi() -> tuple[pd.DataFrame, list[dict]]:
    out, metas = None, []
    for code, name in WDI_SERIES.items():
        pages, shas, nbytes, page, n_pages = [], [], 0, 1, 1
        while page <= n_pages:
            d = download(WDI_URL.format(code=code, page=page), f"wdi-{code}-{page}.json", max_age_hours=24 * 7)
            js = json.loads(d.path.read_text())
            if not isinstance(js, list) or len(js) < 2:
                raise ValueError(f"unexpected World Bank response for {code}: {str(js)[:200]}")
            n_pages = int(js[0].get("pages", 1))
            pages.append(js)
            shas.append(d.sha256)
            nbytes += d.bytes
            page += 1
        df = parse_wdi(pages, name)
        metas.append({"source": "worldbank-wdi", "indicator": code, "url": WDI_URL.format(code=code, page=1),
                      "sha256": shas[0] if len(shas) == 1 else "|".join(shas), "bytes": nbytes,
                      "last_updated": pages[0][0].get("lastupdated"), "rows": len(df),
                      "first_year": int(df["year"].min()), "last_year": int(df["year"].max())})
        out = df if out is None else out.merge(df, on=["iso3", "year"], how="outer")
    return out, metas


def fetch_extra_owid(slugs: dict[str, str]) -> tuple[pd.DataFrame | None, list[dict]]:
    out, metas = None, []
    for name, slug in slugs.items():
        url = data.OWID_URL.format(slug=slug)
        d = download(url, f"owid-{slug}.csv", max_age_hours=24 * 7)
        raw = pd.read_csv(d.path)
        df = data.parse_owid(raw, name)
        metas.append({"source": "vdem", "slug": slug, "columns": [str(c) for c in raw.columns], "url": url,
                      "sha256": d.sha256, "bytes": d.bytes, "rows": len(df),
                      "first_year": int(df["year"].min()), "last_year": int(df["year"].max())})
        out = df if out is None else out.merge(df, on=["iso3", "year"], how="outer")
    return out, metas


def add_hx003_features(panel: pd.DataFrame, wdi: pd.DataFrame, extra: pd.DataFrame | None) -> pd.DataFrame:
    """WDI growth and (signed-log) inflation, extra V-Dem indices, and the share of *other*
    states in the same region with intrastate conflict in year t (spillover). Values describe
    year t; lags are applied later."""
    df = panel.merge(wdi.rename(columns={"year": "t"}), on=["iso3", "t"], how="left")
    if extra is not None:
        df = df.merge(extra.rename(columns={"year": "t"}), on=["iso3", "t"], how="left")
    infl = df["wdi_infl_raw"].clip(-50, 10000)
    df["wdi_infl"] = np.sign(infl) * np.log1p(infl.abs())
    df["region"] = df["gw"].map(data.region_of)
    grp = df.groupby(["region", "t"])["intra"]
    tot, n = grp.transform("sum"), grp.transform("count")
    df["region_conflict_share"] = ((tot - df["intra"]) / (n - 1)).where(n > 1)
    return df.sort_values(["unit", "t"]).reset_index(drop=True)


# ---------------------------------------------------------------------------------- model
def lag_all(df: pd.DataFrame, extra_cols: list[str]) -> pd.DataFrame:
    out = wf.lag_features(df, TEN + SPILL, LAGS["acd"])
    out = wf.lag_features(out, VDEM + extra_cols, LAGS["vdem"])
    out = wf.lag_features(out, MAD, LAGS["maddison"])
    return wf.lag_features(out, WDI, LAGS["wdi"])


def added_features(extra_cols: list[str]) -> list[str]:
    return VDEM + MAD + ["state_age"] + WDI + extra_cols


def specs(extra_cols: list[str]) -> list[wf.ModelSpec]:
    return [wf.ModelSpec("climatology", "climatology", baseline=True),
            wf.ModelSpec("ten_year", "logit", tuple(TEN), baseline=True),
            wf.ModelSpec("spillover", "logit", tuple(TEN + SPILL), baseline=True),
            wf.ModelSpec("combined_logit", "logit", tuple(TEN + added_features(extra_cols)))]


def prepare(panel: pd.DataFrame, h: int, extra_cols: list[str]) -> pd.DataFrame:
    df = panel[panel["t"] >= TRAIN_FROM].copy()
    df["y"] = wf.future_target(df, "intra", h)
    prev = df.groupby("unit")["intra"].shift(1).fillna(0)
    df["onset_case"] = ((df["intra"] == 0) & (prev == 0)).astype(int)
    # strict: no intrastate conflict in the ten years up to and including t (true values)
    df["strict_new"] = (df["intra_years_short"] == 0).astype(int)
    df["block"] = np.minimum((df["t"] - FIRST_ORIGIN) // BLOCK_YEARS, (2020 - FIRST_ORIGIN) // BLOCK_YEARS - 1)
    return lag_all(df, extra_cols)


def predict(df: pd.DataFrame, sp: list[wf.ModelSpec], h: int, last_origin: int) -> pd.DataFrame:
    pred = wf.run(df, sp, h, FIRST_ORIGIN, last_origin, seed=SEED)
    keys = df[["unit", "t", "strict_new", "block"]]
    return pred.merge(keys, on=["unit", "t"], how="left")


def placebo_skills(df: pd.DataFrame, pred: pd.DataFrame, h: int, last_origin: int, extra_cols: list[str],
                   n: int = N_PLACEBO) -> list[float]:
    """Onset skill against the ten-year model after the added indicators are shuffled across
    countries within each year (keeping each country's indicator vector together). A real
    signal should beat every shuffled copy."""
    cols = added_features(extra_cols)
    spec = wf.ModelSpec("placebo", "logit", tuple(TEN + cols))
    rng = np.random.default_rng(SEED + 7)
    m = pred["onset_case"].to_numpy(bool)
    y = pred["y"].to_numpy(float)[m]
    ref = pred["ten_year"].to_numpy()[m]
    out = []
    for _ in range(n):
        sh = df.copy()
        for _, idx in sh.groupby("t").groups.items():
            idx = np.asarray(idx)
            sh.loc[idx, cols] = sh.loc[rng.permutation(idx), cols].to_numpy()
        pp = wf.run(sh, [spec], h, FIRST_ORIGIN, last_origin, seed=SEED)
        p = pred[["unit", "t"]].merge(pp[["unit", "t", "placebo"]], on=["unit", "t"], how="left")["placebo"].to_numpy()[m]
        out.append(float(1 - np.mean((p - y) ** 2) / np.mean((ref - y) ** 2)))
    return out


def calibration_rule(y: np.ndarray, p: np.ndarray) -> dict:
    cal = wf.calibration(y, p)
    bad = [c for c in cal if c["n"] >= 50 and abs(c["mean_forecast"] - c["observed"]) > 0.10]
    rel = abs(p.mean() - y.mean()) / y.mean() if y.mean() else None
    return {"mean_forecast": float(p.mean()), "observed": float(y.mean()), "relative_error": rel,
            "bins_off_by_more_than_0.1": bad, "passed": rel is not None and rel <= 0.25 and not bad, "table": cal}


def analyse(pred: pd.DataFrame, sp: list[wf.ModelSpec], h: int, placebo: list[float] | None) -> dict:
    """All pre-registered quantities for one horizon."""
    y_all = pred["y"].to_numpy(float)
    rep = wf.evaluate(pred, sp, N_BOOT, SEED)
    on = pred["onset_case"].to_numpy(bool)
    sub = pred[on]
    y, p, ref, spl = (sub["y"].to_numpy(float), sub["combined_logit"].to_numpy(),
                      sub["ten_year"].to_numpy(), sub["spillover"].to_numpy())
    units, blocks, regions = sub["unit"].to_numpy(), sub["block"].to_numpy(), sub["region"].to_numpy(dtype=object)
    res = {"h": h, "origins": [int(pred["t"].min()), int(pred["t"].max())], "n_all": int(len(pred)),
           "events_all": int(y_all.sum()), "n_onset": int(on.sum()), "events_onset": int(y.sum()),
           "scores_all": {s.name: rep["all"][s.name] for s in sp},
           "scores_onset": {s.name: rep["onsets_only"][s.name] for s in sp},
           "primary": wf.skill_vs(y, p, ref, units, N_BOOT, SEED)}
    if h != PRIMARY_H:
        return res
    st = sub["strict_new"].to_numpy(bool)
    ongoing = ~on
    res.update({
        "time_block": wf.block_skill(y, p, ref, blocks, N_BOOT, SEED),
        "two_way": wf.twoway_skill(y, p, ref, units, blocks, N_BOOT, SEED),
        "leave_one_region_out": wf.leave_one_group_out(y, p, ref, regions, units, N_BOOT, SEED),
        "by_region": {str(r): wf.skill_vs(y[regions == r], p[regions == r], ref[regions == r], units[regions == r], N_BOOT, SEED)
                      for r in sorted({x for x in regions if isinstance(x, str)}) if y[regions == r].sum()},
        "strict_new": {"n": int(st.sum()), "events": int(y[st].sum()),
                       **wf.skill_vs(y[st], p[st], ref[st], units[st], N_BOOT, SEED)},
        "vs_spillover": wf.skill_vs(y, p, spl, units, N_BOOT, SEED),
        "spillover_vs_ten_year": wf.skill_vs(y, spl, ref, units, N_BOOT, SEED),
        "ongoing_cases": wf.skill_vs(y_all[ongoing], pred["combined_logit"].to_numpy()[ongoing],
                                     pred["ten_year"].to_numpy()[ongoing], pred["unit"].to_numpy()[ongoing], N_BOOT, SEED),
        "splits": {f"{a}-{b}": wf.skill_vs(y[(sub["t"] >= a).to_numpy() & (sub["t"] <= b).to_numpy()],
                                           p[(sub["t"] >= a).to_numpy() & (sub["t"] <= b).to_numpy()],
                                           ref[(sub["t"] >= a).to_numpy() & (sub["t"] <= b).to_numpy()],
                                           units[(sub["t"] >= a).to_numpy() & (sub["t"] <= b).to_numpy()], N_BOOT, SEED)
                   for a, b in SPLITS},
        "false_alarms_matched_recall": wf.matched_recall_false_alarms(y, p, ref, 0.1),
        "thresholds_onset": {k: wf.threshold_table(y, v) for k, v in (("ten_year", ref), ("combined_logit", p))},
        "calibration_all": calibration_rule(y_all, pred["combined_logit"].to_numpy()),
        "calibration_onset": wf.calibration(y, p),
        "placebo": {"skills": placebo, "max": max(placebo) if placebo else None},
    })
    return res


def verdict(r5: dict, r1: dict) -> dict:
    """Decision rules of protocol section 6."""
    s = {"S1_primary_ci_above_zero": r5["primary"]["lo"] > 0,
         "S2_false_alarms_down_25pct": (r5["false_alarms_matched_recall"]["reduction"] or -1) >= 0.25,
         "S3_calibration": r5["calibration_all"]["passed"],
         "S4_gain_in_both_halves": all(v["skill"] > 0 for v in r5["splits"].values()),
         "S5_h1_not_contradicted": r1["primary"]["hi"] >= 0}
    rb = {"R1_time_block_ci_above_zero": r5["time_block"]["lo"] > 0,
          "R2_two_way_ci_above_zero": r5["two_way"]["lo"] > 0,
          "R3_no_single_region": bool(r5["leave_one_region_out"]) and all(v["skill"] > 0 for v in r5["leave_one_region_out"].values()),
          "R4_strict_new_positive": r5["strict_new"]["skill"] > 0,
          "R5_beats_spillover": r5["vs_spillover"]["skill"] > 0,
          "R6_beats_every_placebo": r5["placebo"]["max"] is not None and r5["primary"]["skill"] > r5["placebo"]["max"]}
    if not s["S1_primary_ci_above_zero"]:
        v = "FAILED"
    elif all(s.values()) and all(rb.values()):
        v = "SUPPORTED-ROBUST"
    else:
        v = "SUPPORTED-FRAGILE"
    return {"success_criteria": s, "robustness_criteria": rb, "verdict": v}


# ------------------------------------------------------------------------------- commands
def _load(extra_slugs: dict[str, str]):
    src = inventory.load()
    licence.require(src, CORE_SOURCES, "commercial")
    spells, gm = data.fetch_gw()
    acd, am = data.fetch_acd("26.1")
    owid, om = data.fetch_owid()
    mad, mm = data.fetch_maddison()
    wdi, wm = fetch_wdi()
    extra, em = fetch_extra_owid(extra_slugs) if extra_slugs else (None, [])
    return (spells, acd, owid, mad, wdi, extra), {"gw": gm, "acd": am, "owid": om, "maddison": mm, "wdi": wm, "extra_owid": em}


def inputs(out_dir: str) -> int:
    """Describe the inputs (no model). Tries the candidate OWID slugs for the extra indices."""
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    found: dict[str, list] = {}
    for name, slugs in EXTRA_OWID_CANDIDATES.items():
        found[name] = []
        for slug in slugs:
            try:
                _, m = fetch_extra_owid({name: slug})
                found[name].append({"slug": slug, **{k: v for k, v in m[0].items() if k != "sha256"}})
            except Exception as e:  # noqa: BLE001 - report every candidate
                found[name].append({"slug": slug, "error": str(e)[:200]})
    (frames, meta) = _load({})
    spells, acd, owid, mad, wdi, _ = frames
    panel = add_hx003_features(hx002.build(spells, acd, owid, mad, 1946, meta["acd"]["last_year"]), wdi, None)
    miss = {c: round(float(panel.loc[panel["t"] >= 1985, c].isna().mean()), 3) for c in ["wdi_growth", "wdi_infl", "region_conflict_share"]}
    res = {"extra_owid_candidates": found, "wdi": meta["wdi"], "missing_share_1985_plus": miss}
    print("=====HX003 INPUTS JSON BEGIN=====")
    print(json.dumps(res, indent=1, default=str))
    print("=====HX003 INPUTS JSON END=====")
    return 0


def main(out_dir: str) -> int:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    frames, meta = _load(EXTRA_OWID)
    spells, acd, owid, mad, wdi, extra = frames
    manifest = out / "provenance.jsonl"
    for sid, m, lic in [("gw-statelist", meta["gw"], "To check"), ("ucdp-prio-acd", meta["acd"], "CC BY 4.0"),
                        *[("vdem", x, "CC BY-SA 4.0 (via OWID, CC BY 4.0)") for x in meta["owid"] + meta["extra_owid"]],
                        ("maddison", meta["maddison"], "CC BY 4.0"),
                        *[("worldbank-wdi", x, "CC BY 4.0") for x in meta["wdi"]]]:
        provenance.append(manifest, provenance.Record(sid, m["url"], m["sha256"], m["bytes"], licence=lic, rows=m.get("rows")))
    last = meta["acd"]["last_year"]
    extra_cols = list(EXTRA_OWID)
    panel = add_hx003_features(hx002.build(spells, acd, owid, mad, 1946, last), wdi, extra)
    check = VDEM + MAD + WDI + extra_cols + SPILL
    recent = panel[panel["t"] >= 1985]
    for c in check:  # an input mostly missing in the test period means a parsing fault: stop
        if recent[c].isna().mean() > 0.5:
            raise ValueError(f"input {c} is more than 50% missing from 1985; check the parser")
    sp = specs(extra_cols)
    results = {}
    for h in HORIZONS:
        df = prepare(panel, h, extra_cols)
        pred = predict(df, sp, h, last - h)
        pred.to_csv(out / f"hx003_oos_h{h}.csv", index=False)
        plc = placebo_skills(df, pred, h, last - h, extra_cols) if h == PRIMARY_H else None
        results[f"h{h}"] = analyse(pred, sp, h, plc)
        print(f"h={h}: primary {results[f'h{h}']['primary']}")
    res = {"protocol_version": PROTOCOL_VERSION,
           "data": {"inputs": meta, "panel_rows": int(len(panel)), "states": int(panel["unit"].nunique()),
                    "missing_share_1985_plus": {c: round(float(recent[c].isna().mean()), 3) for c in check}},
           "results": results, "decision": verdict(results[f"h{PRIMARY_H}"], results["h1"])}
    (out / "hx003_results.json").write_text(json.dumps(res, indent=1, default=float))
    print("=====HX003 RESULTS JSON BEGIN=====")
    print(json.dumps(summary(res), indent=1, default=float))
    print("=====HX003 RESULTS JSON END=====")
    return 0


def summary(res: dict) -> dict:
    keep = ("n", "events", "brier", "auc", "mean_forecast", "base_rate", "log_loss")
    out = {"protocol_version": res["protocol_version"], "data": res["data"], "decision": res["decision"], "results": {}}
    for k, r in res["results"].items():
        s = {x: v for x, v in r.items() if x not in ("scores_all", "scores_onset", "calibration_all")}
        s["scores_all"] = {m: {x: v.get(x) for x in keep} for m, v in r["scores_all"].items()}
        s["scores_onset"] = {m: {x: v.get(x) for x in keep} for m, v in r["scores_onset"].items()}
        if "calibration_all" in r:
            s["calibration_all"] = r["calibration_all"]
        out["results"][k] = s
    return out


# ------------------------------------------------------------------- prospective check (B)
PROSPECTIVE_ORIGIN = 2025   # forecasts for 2026-2030 (h = 5) and 2026 (h = 1)


def prospective_forecasts(panel: pd.DataFrame, extra_cols: list[str], origin: int = PROSPECTIVE_ORIGIN) -> pd.DataFrame:
    """Frozen HX003 models fitted on every row whose outcome window had ended by `origin`
    (t + h <= origin), then applied to the rows dated `origin`. Same features, lags and model
    settings as the walk-forward runs; no re-fitting afterwards."""
    sp = [s for s in specs(extra_cols) if s.name != "climatology"]
    names = panel.set_index("unit")["name"].to_dict() if "name" in panel else {}
    parts = []
    for h in HORIZONS:
        df = prepare(panel, h, extra_cols)
        train = df[(df["t"] + h <= origin) & df["y"].notna()]
        test = df[df["t"] == origin]
        out = test[["unit", "iso3", "region", "onset_case", "strict_new"]].copy()
        out.insert(0, "horizon", h)
        out.insert(1, "window", f"{origin + 1}-{origin + h}")
        for s in sp:
            out[s.name] = np.round(s.fit_predict(train, test, seed=SEED), 6)
        out["train_rows"] = len(train)
        parts.append(out)
    res = pd.concat(parts, ignore_index=True)
    res["name"] = res["unit"].map(names)
    return res.sort_values(["horizon", "unit"]).reset_index(drop=True)


def prospective(out_dir: str) -> int:
    import hashlib

    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    frames, meta = _load(EXTRA_OWID)
    spells, acd, owid, mad, wdi, extra = frames
    last = meta["acd"]["last_year"]
    if last != PROSPECTIVE_ORIGIN:
        raise ValueError(f"ACD ends in {last}, expected {PROSPECTIVE_ORIGIN}; the frozen origin would be wrong")
    panel = add_hx003_features(hx002.build(spells, acd, owid, mad, 1946, last), wdi, extra)
    panel = panel.merge(spells.groupby("gw")["name"].last().rename("name"), left_on="unit", right_index=True, how="left")
    fc = prospective_forecasts(panel, list(EXTRA_OWID))
    csv = fc.to_csv(index=False, lineterminator="\n")
    (out / "hx003_prospective_2025.csv").write_text(csv)
    inputs = {k: ([{"url": x["url"], "sha256": x["sha256"]} for x in v] if isinstance(v, list) else {"url": v["url"], "sha256": v["sha256"]})
              for k, v in meta.items()}
    print(json.dumps({"inputs": inputs, "rows": len(fc), "csv_sha256": hashlib.sha256(csv.encode()).hexdigest()}, indent=1))
    print("=====HX003 PROSPECTIVE CSV BEGIN=====")
    print(csv, end="")
    print("=====HX003 PROSPECTIVE CSV END=====")
    return 0
