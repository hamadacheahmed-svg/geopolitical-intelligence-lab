"""EXP002: independent evaluation of Version 2's forecasts.

1. Validate the published forecasts (snapshot, and Supabase if configured, with a consistency check).
2. Prospective scoring: score every V2 forecast whose window has closed and been resolved.
3. Historical out-of-sample: an independent rolling-origin backtest of simple lab benchmarks
   (climatology, persistence, lab logit) on the 30-day target, set beside V2's own reported
   backtest results. If V2's exported backtest predictions are present, they are re-scored here.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from .. import evidence, provenance, scoring
from ..config import REPO_DIR, Config
from .exp001_cross_engine_logit import scope_from_panel
from ..panel import FEATURES, TARGET, build_panel
from ..runlog import Run
from ..sources.snapshot import Snapshot
from ..sources.supabase_ro import SupabaseReadOnly
from ..validation import validate_forecasts, validate_panel

NAME = "exp002-forecast-evaluation"
MODEL_VERSION = "lab-benchmarks-0.1.0"


def rolling_origin(panel: pd.DataFrame) -> pd.DataFrame:
    """Test year Y: train on rows with month <= (Y-1)-11 (targets end by December Y-1), predict year Y."""
    import statsmodels.api as sm

    preds = []
    for year in sorted(panel["year"].unique()):
        train = panel[panel["month"] <= f"{year - 1}-11"]
        test = panel[panel["year"] == year]
        if len(train) < 1000 or test.empty:
            continue
        base = train[TARGET].mean()
        Xtr = sm.add_constant(train[FEATURES].astype(float))
        fit = sm.Logit(train[TARGET].astype(float), Xtr).fit(method="newton", maxiter=100, disp=False)
        p_logit = fit.predict(sm.add_constant(test[FEATURES].astype(float), has_constant="add"))
        # Persistence: P(event next month | event this month), estimated on the training data.
        trans = train.groupby(train["sb_n"] > 0)[TARGET].mean()
        p_pers = np.where(test["sb_n"] > 0, trans.get(True, base), trans.get(False, base))
        preds.append(pd.DataFrame({"iso3": test["iso3"], "month": test["month"], "test_year": year,
                                   "outcome": test[TARGET], "p_climatology": base,
                                   "p_persistence": p_pers, "p_lab_logit": p_logit.to_numpy()}))
    return pd.concat(preds, ignore_index=True)


def v2_reported(evaluation: dict, horizon: str = "30") -> pd.DataFrame:
    rows = []
    for fold in evaluation.get("rolling_origin", {}).get(horizon, {}).get("folds", []):
        for model, m in fold["models"].items():
            rows.append({"test_year": fold["test_year"], "model": f"V2 {model}", "brier": m["brier"],
                         "n": m["n"], "roc_auc": m.get("roc_auc")})
    return pd.DataFrame(rows)


def _r_cross_check(cfg: Config, run_, preds: pd.DataFrame, lab_scores: dict) -> dict:
    """Recompute Brier, log loss and AUC with R's verification/scoringRules and compare with Python."""
    from ..config import LAB_DIR
    from ..engines.base import EngineUnavailable
    from ..engines.rscript import REngine

    try:
        eng = REngine(cfg.engine("r"), cfg.timeout)
        preds[["outcome", "p_climatology", "p_persistence", "p_lab_logit"]].to_csv(
            run_.folder / "preds_for_r.csv", index=False, float_format="%.15g")
        r = eng.run_script(LAB_DIR / "scripts" / "r" / "score_check.R", run_.folder, ["preds_for_r.csv", "r_scores.csv"])
        rs = pd.read_csv(run_.folder / "r_scores.csv").set_index("model")
        diffs = {}
        for model, s in lab_scores.items():
            diffs[model] = {k: abs(float(rs.at[model, k]) - s[k]) for k in ("brier", "log_loss", "roc_auc")}
        worst = max(v for d in diffs.values() for v in d.values())
        out = {"packages": r.stdout.strip().splitlines()[-1], "max_abs_difference": worst,
               "agrees": bool(worst < 1e-8), "differences": diffs}
        run_.step("R scoring cross-check", "ok", max_abs_difference=worst)
        return out
    except EngineUnavailable as exc:
        run_.step("R scoring cross-check", "skipped", reason=str(exc))
        return {"skipped": str(exc)}
    except Exception as exc:  # noqa: BLE001
        run_.fail("R scoring cross-check", exc)
        return {"error": str(exc)}


def run(cfg: Config, use_supabase: bool = True) -> Path:
    run_ = Run.start(cfg.workspace, "exp002")
    snap = Snapshot(cfg.snapshot_dir)
    m = provenance.Manifest(run_id=run_.run_id, experiment=NAME, lab_model_version=MODEL_VERSION)
    results: dict = {}
    sources = [snap.source_record(f) for f in ("meta.json", "forecasts.json", "history.json", "evaluation.json")]
    try:
        # 1. Validate published forecasts.
        fc = snap.forecasts()
        rep = validate_forecasts(fc)
        run_.step("validate snapshot forecasts", "ok" if rep.ok else "failed", **rep.as_dict())
        results["snapshot_validation"] = rep.as_dict()

        live = None
        url, key = cfg.secret("SUPABASE_URL"), cfg.secret("SUPABASE_PUBLISHABLE_KEY")
        if use_supabase and url and key:
            try:
                with SupabaseReadOnly(url, key) as sb:
                    live = sb.select("ew_forecasts", {"select": "*"})
                    latest = sb.select("ew_latest_forecasts", {"select": "iso3,horizon_days,probability,data_cutoff"})
                sources.append({"dataset": "Supabase ew_forecasts and ew_latest_forecasts (read-only, publishable key)",
                                "url": url, "rows": len(live)})
                merged = fc.merge(latest, on=["iso3", "horizon_days"], suffixes=("_snapshot", "_supabase"))
                diff = (merged["probability_snapshot"] - merged["probability_supabase"]).abs()
                results["supabase_consistency"] = {
                    "supabase_rows_total": len(live), "latest_rows": len(latest), "matched_rows": len(merged),
                    "max_abs_probability_difference": float(diff.max()) if len(diff) else None,
                    "same_data_cutoff": bool((merged["data_cutoff_snapshot"].astype(str)
                                              == merged["data_cutoff_supabase"].astype(str)).all()) if len(merged) else None}
                run_.step("supabase read-only check", "ok", **results["supabase_consistency"])
            except Exception as exc:  # noqa: BLE001
                results["supabase_consistency"] = {"error": str(exc)}
                run_.fail("supabase read-only check", exc)
        else:
            results["supabase_consistency"] = {"skipped": "SUPABASE_URL / SUPABASE_PUBLISHABLE_KEY not set in lab/.env"}
            run_.step("supabase read-only check", "skipped")

        # 2. Prospective scoring.
        resolved = pd.DataFrame()
        if live is not None and not live.empty:
            resolved = live[live["evaluation_status"] == "resolved"].dropna(subset=["outcome"])
        else:
            for f in sorted((cfg.snapshot_dir / "archive").glob("forecasts-*.csv")):
                a = pd.read_csv(f)
                sources.append(snap.source_record(f"archive/{f.name}"))
                resolved = pd.concat([resolved, a[a["evaluation_status"] == "resolved"].dropna(subset=["outcome"])])
        if resolved.empty:
            results["prospective"] = {"resolved_forecasts": 0,
                                      "note": "No V2 forecast window has closed and been resolved yet; nothing to score."}
        else:
            results["prospective"] = {"resolved_forecasts": len(resolved), "by_horizon": {
                int(h): scoring.score_all(g["probability"], g["outcome"].astype(int))
                for h, g in resolved.groupby("horizon_days")}}
        run_.step("prospective scoring", "ok", resolved=int(len(resolved)))

        # 3. Historical out-of-sample (independent).
        history = snap.history_panel()
        validate_panel(history).raise_if_failed()
        panel = build_panel(history)
        preds = rolling_origin(panel)
        preds.to_csv(run_.folder / "lab_backtest_30d.csv", index=False)
        lab_scores = {}
        for col in ("p_climatology", "p_persistence", "p_lab_logit"):
            lab_scores[col[2:]] = scoring.score_all(preds[col], preds["outcome"], reference_p=preds["p_climatology"])
        results["lab_backtest_30d"] = lab_scores
        scoring.reliability_table(preds["p_lab_logit"], preds["outcome"]).to_csv(
            run_.folder / "reliability_lab_logit.csv", index=False)
        results["r_scoring_cross_check"] = _r_cross_check(cfg, run_, preds, lab_scores)

        per_year = preds.groupby("test_year").apply(
            lambda g: pd.Series({"lab climatology": scoring.brier(g["p_climatology"], g["outcome"]),
                                 "lab persistence": scoring.brier(g["p_persistence"], g["outcome"]),
                                 "lab logit": scoring.brier(g["p_lab_logit"], g["outcome"])}),
            include_groups=False).reset_index().melt(id_vars="test_year", var_name="model", value_name="brier")
        v2 = v2_reported(snap.evaluation())
        both = pd.concat([per_year, v2[["test_year", "model", "brier"]]], ignore_index=True)
        wide = both.pivot_table(index="test_year", columns="model", values="brier")
        wide.to_csv(run_.folder / "brier_by_year_lab_vs_v2.csv")
        common = wide.dropna()  # only years scored by every model, so means are comparable
        results["common_test_years"] = [int(y) for y in common.index]
        results["mean_brier_by_model"] = {k: float(v) for k, v in common.mean().sort_values().items()}

        bt = cfg.snapshot_dir / "backtest-90d.csv"
        if bt.exists():
            b = pd.read_csv(bt)
            sources.append(snap.source_record("backtest-90d.csv"))
            results["v2_backtest_90d_rescored"] = {
                c: scoring.score_all(b[c], b["outcome"], reference_p=b["p_climatology"])
                for c in b.columns if c.startswith("p_")}
        else:
            results["v2_backtest_90d_rescored"] = "backtest-90d.csv not on this branch yet (it is on an unmerged V2 branch)"

        meta = snap.meta()
        m.sources = sources
        m.collection_date = f"V2 snapshot generated {meta.get('generated_at')} (data cutoff {meta.get('data_cutoff')})"
        m.processing = ("Forecast validation rules; prospective Brier/log-loss/AUC/Murphy scoring of resolved V2 "
                        "forecasts; independent yearly rolling-origin backtest (train to Nov of the previous year) "
                        "of climatology, persistence and a 3-feature pooled logit on the 30-day target.")
        m.software = provenance.python_versions(["pandas", "numpy", "statsmodels", "httpx"])
        m.geographic_scope = f"{panel['iso3'].nunique()} countries; backtest years {preds['test_year'].min()}-{preds['test_year'].max()}"
        m.assumptions = [
            "The 30-day target equals 'any state-based GED event in the next calendar month', as V2 defines it.",
            "Countries absent from history.json (no GED event of any type since 2011-11) are given zero counts.",
            "Lab benchmarks use fewer features than V2 on purpose: they are yardsticks, not competitors.",
            "V2's yearly Brier scores are copied from evaluation.json; only the lab's numbers are recomputed here.",
        ]
        m.confidence_and_limitations = [
            "Lab and V2 backtests use the same test years but not necessarily identical rows, so compare levels, not tiny gaps.",
            "No prospective (live) scores exist until V2 forecast windows close and are resolved.",
            "Conflict persistence makes every model look good on Brier; skill vs persistence is the more honest yardstick.",
            "All numbers are experimental research outputs, not confirmed predictions.",
        ]
        m.results = results
        m.git_commit = provenance.git_commit(cfg.engine("git").get("executable"), REPO_DIR)
        (run_.folder / "results.json").write_text(json.dumps(results, indent=2, default=str), encoding="utf-8")
        _report(run_.folder, m, wide)
        if live is not None:
            live.to_csv(run_.folder / "supabase_ew_forecasts.csv", index=False)  # the exact rows read, kept as evidence
        inputs = [cfg.snapshot_dir / f for f in ("meta.json", "forecasts.json", "history.json", "evaluation.json")]
        inputs += sorted((cfg.snapshot_dir / "archive").glob("forecasts-*.csv"))
        if (cfg.snapshot_dir / "backtest-90d.csv").exists():
            inputs.append(cfg.snapshot_dir / "backtest-90d.csv")
        evidence.finalise(cfg, run_, m, inputs,
                          ("medium", "Benchmarks are recomputed independently and cross-checked in R, but V2's "
                                     "own backtest rows are not available, so lab-vs-V2 gaps are approximate; "
                                     "no live forecast is resolved yet."),
                          scope_from_panel(panel))
        run_.step("finish", "ok")
    except Exception as exc:
        run_.fail("exp002", exc)
        (run_.folder / "FAILED.txt").write_text(f"{type(exc).__name__}: {exc}\n", encoding="utf-8")
        raise
    finally:
        run_.close()
    return run_.folder


def _report(folder: Path, m: provenance.Manifest, wide: pd.DataFrame) -> None:
    r = m.results
    lines = [f"# EXP002 forecast evaluation — {m.run_id}", "", f"**Status:** {m.status}", "",
             "## 1. Published forecast validation",
             f"- Snapshot: {'passed' if r['snapshot_validation']['ok'] else 'FAILED'} "
             f"({r['snapshot_validation']['rows']} rows); warnings: {r['snapshot_validation']['warnings'] or 'none'}",
             f"- Supabase (read-only): {json.dumps(r['supabase_consistency'])}", "",
             "## 2. Prospective scoring", f"- {json.dumps(r['prospective'])}", "",
             "## 3. Historical out-of-sample, 30-day target (lab benchmarks, recomputed)", "",
             "| Model | n | Brier | Log loss | ROC AUC | Brier skill vs climatology |", "|---|---|---|---|---|---|"]
    for name, s in r["lab_backtest_30d"].items():
        lines.append(f"| lab {name} | {s['n']} | {s['brier']:.4f} | {s['log_loss']:.4f} | {s['roc_auc']:.4f} | "
                     f"{s.get('brier_skill_vs_reference', float('nan')):.3f} |")
    xc = r.get("r_scoring_cross_check", {})
    lines += ["", f"Independent recomputation in R ({xc.get('packages', 'n/a')}): "
              + (f"largest difference from Python {xc['max_abs_difference']:.1e}, agrees: {xc['agrees']}"
                 if "max_abs_difference" in xc else json.dumps(xc))]
    yrs = r["common_test_years"]
    lines += ["", f"### Mean yearly Brier score, lab vs V2 reported, test years {yrs[0]}-{yrs[-1]} (lower is better)",
              "", "| Model | Mean Brier |", "|---|---|"]
    lines += [f"| {k} | {v:.4f} |" for k, v in r["mean_brier_by_model"].items()]
    lines += ["", "Per-year table: `brier_by_year_lab_vs_v2.csv`. Calibration: `reliability_lab_logit.csv`.", "",
              "## Limitations", *[f"- {x}" for x in m.confidence_and_limitations]]
    (folder / "REPORT.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
