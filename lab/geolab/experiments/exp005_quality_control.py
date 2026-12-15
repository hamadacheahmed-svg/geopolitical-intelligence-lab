"""EXP005: quality-control scorecard.

For each forecast set (Version 2's own row-level backtest, read-only; and the lab's benchmarks):
scores, calibration, country-clustered paired tests between models, scores on the conflict-ONSET
subset (no state-based event in the last 12 months: where early warning matters most), and a
release-gate label. Prospective evidence comes from the local forecast archive.
"""

from __future__ import annotations

import json
import subprocess
from itertools import combinations
from pathlib import Path

import pandas as pd

from .. import evidence, gate, provenance, scoring, stat_tests
from ..config import REPO_DIR, Config
from ..panel import build_panel
from ..runlog import Run
from ..sources.snapshot import Snapshot
from .exp001_cross_engine_logit import scope_from_panel
from .exp002_forecast_evaluation import rolling_origin

NAME = "exp005-quality-control"
MODEL_VERSION = "lab-qc-0.1.0"


def load_v2_backtest(cfg: Config, run_) -> Path | None:
    local = cfg.snapshot_dir / "backtest-90d.csv"
    if local.exists():
        return local
    ref = cfg.data.get("sources", {}).get("v2_backtest_git_ref")
    git = cfg.engine("git").get("executable")
    if not (ref and git):
        return None
    target = cfg.workspace / "cache" / f"backtest-90d@{ref.replace('/', '_')}.csv"
    target.parent.mkdir(parents=True, exist_ok=True)
    try:
        r = subprocess.run([git, "-C", str(REPO_DIR), "show", f"{ref}:data/early-warning/backtest-90d.csv"],
                           capture_output=True, timeout=120)
    except OSError as exc:
        run_.step("load V2 backtest", "skipped", reason=f"git not available ({exc})")
        return None
    if r.returncode != 0:
        run_.step("load V2 backtest", "skipped", reason=r.stderr.decode(errors="replace")[:300])
        return None
    target.write_bytes(r.stdout)
    commit = subprocess.run([git, "-C", str(REPO_DIR), "rev-parse", ref], capture_output=True, text=True).stdout.strip()
    run_.step("load V2 backtest", "ok", ref=ref, commit=commit)
    return target


def live_record(cfg: Config) -> dict:
    """Resolved V2 forecasts from the latest local forecast-archive pull."""
    from ..forecast_archive import previous_pulls, table_file

    folder = cfg.workspace / "evidence" / "forecast-archive"
    pulls = previous_pulls(folder)
    if not pulls:
        return {"source": "no forecast-archive pull yet", "by_horizon": {}}
    f = pd.read_csv(table_file(folder, pulls[-1], "ew_forecasts"))
    res = f[(f["evaluation_status"] == "resolved") & f["outcome"].notna()]
    out = {"source": pulls[-1]["tables"]["ew_forecasts"]["file"], "pulled_at": pulls[-1]["pulled_at"],
           "issued": len(f), "resolved": len(res), "by_horizon": {}, "_resolved_frames": {}}
    for h, g in res.groupby("horizon_days"):
        out["by_horizon"][int(h)] = scoring.score_all(g["probability"], g["outcome"].astype(int))
        out["_resolved_frames"][int(h)] = g
    return out


def assess(df: pd.DataFrame, cols: dict[str, str], naive: str, clim: str, title: str, folder: Path,
           slug: str, live: dict | None) -> dict:
    """cols maps display name -> probability column."""
    y, cl = df["outcome"].to_numpy(), df["iso3"].to_numpy()
    out = {"rows": len(df), "countries": int(df["iso3"].nunique()), "base_rate": float(df["outcome"].mean()),
           "models": {}, "pairwise": [], "onset_subset": {}}
    for name, c in cols.items():
        s = scoring.score_all(df[c], y, reference_p=df[cols[clim]])
        s.update(stat_tests.calibration(df[c], y))
        out["models"][name] = s
    for a, b in combinations(cols, 2):
        for loss in ("brier", "log"):
            t = stat_tests.paired_score_test(df[cols[a]], df[cols[b]], y, cl, loss=loss)
            out["pairwise"].append({"a": a, "b": b, **t})
    for name, c in cols.items():
        if name in (clim, naive):
            continue
        vs_c = stat_tests.paired_score_test(df[c], df[cols[clim]], y, cl)
        vs_n = stat_tests.paired_score_test(df[c], df[cols[naive]], y, cl)
        out["models"][name]["gate"] = gate.evaluate(vs_c, vs_n, out["models"][name], live)
    if "onset_subset" in df.columns:
        sub = df[df["onset_subset"].astype(str).str.lower() == "true"]
        if len(sub) and sub["outcome"].sum() > 0:
            out["onset_subset"] = {"rows": len(sub), "onsets": int(sub["outcome"].sum()), "models": {
                name: scoring.score_all(sub[c], sub["outcome"].to_numpy(), reference_p=sub[cols[clim]])
                for name, c in cols.items()}}
            ysub, csub = sub["outcome"].to_numpy(), sub["iso3"].to_numpy()
            out["onset_subset"]["pairwise_brier"] = [
                {"a": a, "b": b, **stat_tests.paired_score_test(sub[cols[a]], sub[cols[b]], ysub, csub)}
                for a, b in combinations(cols, 2)]
    stat_tests.reliability_plot({n: (df[c], y) for n, c in cols.items() if n != clim},
                                folder / f"reliability_{slug}.png", title)
    return out


def run(cfg: Config) -> Path:
    run_ = Run.start(cfg.workspace, "exp005")
    snap = Snapshot(cfg.snapshot_dir)
    m = provenance.Manifest(run_id=run_.run_id, experiment=NAME, lab_model_version=MODEL_VERSION)
    results: dict = {"gate_criteria": gate.CRITERIA, "min_live_resolved": gate.MIN_LIVE_RESOLVED}
    inputs = [cfg.snapshot_dir / f for f in ("history.json", "forecasts.json", "meta.json", "evaluation.json")]
    try:
        live = live_record(cfg)
        results["live"] = {k: v for k, v in live.items() if not k.startswith("_")}
        run_.step("live record", "ok", resolved=live.get("resolved", 0))

        bt_path = load_v2_backtest(cfg, run_)
        if bt_path is not None:
            bt = pd.read_csv(bt_path)
            need = {"iso3", "outcome", "p_climatology", "p_history", "p_logit", "p_xgb"}
            if not need <= set(bt.columns):
                raise ValueError(f"V2 backtest file lacks columns {need - set(bt.columns)}")
            bt = bt.dropna(subset=list(need))
            live90 = None
            res90 = live.get("_resolved_frames", {}).get(90)
            if res90 is not None and len(res90):
                # Reference: climatology fixed from the most recent backtest year (known before the live window).
                last = bt[bt["test_year"] == bt["test_year"].max()]["p_climatology"].mean()
                yl = res90["outcome"].astype(int)
                live90 = {"n": len(res90), "brier_skill_vs_climatology":
                          scoring.brier_skill(res90["probability"], yl, [last] * len(yl))}
            results["v2_backtest_90d"] = assess(
                bt, {"V2 climatology": "p_climatology", "V2 history": "p_history", "V2 logit": "p_logit",
                     "V2 xgb": "p_xgb"}, naive="V2 history", clim="V2 climatology",
                title="V2 out-of-sample backtest, 90-day horizon", folder=run_.folder, slug="v2_90d", live=live90)
            inputs.append(bt_path)
            run_.step("assess V2 backtest", "ok", rows=len(bt))
        else:
            results["v2_backtest_90d"] = {"skipped": "V2 backtest predictions not available"}

        history = snap.history_panel()
        panel = build_panel(history)
        preds = rolling_origin(panel)
        preds["onset_subset"] = preds.merge(panel[["iso3", "month", "any_sb_12"]], on=["iso3", "month"])["any_sb_12"].eq(0).values
        preds.to_csv(run_.folder / "lab_backtest_30d.csv", index=False)
        results["lab_backtest_30d"] = assess(
            preds, {"lab climatology": "p_climatology", "lab persistence": "p_persistence", "lab logit": "p_lab_logit"},
            naive="lab persistence", clim="lab climatology", title="Lab benchmarks, 30-day horizon",
            folder=run_.folder, slug="lab_30d", live=None)
        run_.step("assess lab benchmarks", "ok", rows=len(preds))

        (run_.folder / "scorecard.json").write_text(json.dumps(results, indent=2, default=str), encoding="utf-8")
        _report(run_.folder, results)
        meta = snap.meta()
        m.sources = [snap.source_record(f) for f in ("history.json", "forecasts.json", "meta.json", "evaluation.json")]
        if bt_path is not None:
            m.sources.append({"dataset": "V2 row-level backtest predictions (backtest-90d.csv)", "path": str(bt_path),
                              "sha256": provenance.sha256_file(bt_path),
                              "git_ref": cfg.data.get("sources", {}).get("v2_backtest_git_ref")})
        m.collection_date = f"V2 snapshot generated {meta.get('generated_at')}; live record pulled {live.get('pulled_at')}"
        m.processing = ("Brier, log loss, AUC, Murphy decomposition; logistic recalibration (intercept, slope, "
                        "calibration-in-the-large), ECE, Spiegelhalter Z; paired loss-difference tests with "
                        "country-clustered SEs and 2,000-draw country block bootstrap; onset-subset scoring; "
                        "pre-registered release gate (geolab/gate.py).")
        m.software = provenance.python_versions(["pandas", "numpy", "statsmodels", "matplotlib"])
        m.assumptions = ["Country-months are independent across countries but may be dependent within a country.",
                         "V2's backtest file is a faithful export of its rolling-origin predictions.",
                         "Gate thresholds were fixed before this run and are not tuned to results."]
        m.confidence_and_limitations = [
            "Backtests are pseudo out-of-sample: features were built with today's data revisions.",
            "Overlapping 90-day windows make neighbouring months strongly dependent; clustering by country addresses this only partly.",
            "No live forecast has resolved yet, so no model can pass the prospective criterion.",
            "Labels describe evidence quality, not certainty about any country's future."]
        m.results = {k: v for k, v in results.items() if k in ("live",)} | {
            "labels": {s: {n: mm["gate"]["label"] for n, mm in results[s].get("models", {}).items() if "gate" in mm}
                       for s in ("v2_backtest_90d", "lab_backtest_30d")}}
        m.git_commit = provenance.git_commit(cfg.engine("git").get("executable"), REPO_DIR)
        evidence.finalise(cfg, run_, m, inputs,
                          ("medium", "Standard proper scoring rules and clustered tests on large out-of-sample sets; "
                                     "limited by pseudo-out-of-sample design and no resolved live forecasts."),
                          scope_from_panel(panel))
        run_.step("finish", "ok")
    except Exception as exc:
        run_.fail("exp005", exc)
        (run_.folder / "FAILED.txt").write_text(f"{type(exc).__name__}: {exc}\n", encoding="utf-8")
        raise
    finally:
        run_.close()
    return run_.folder


def _fmt(x, d=4):
    return "" if x is None or (isinstance(x, float) and x != x) else f"{x:.{d}f}"


def _section(lines: list, title: str, r: dict) -> None:
    lines += [f"## {title}", ""]
    if "skipped" in r:
        lines += [f"Skipped: {r['skipped']}", ""]
        return
    lines += [f"{r['rows']:,} predictions, {r['countries']} countries, base rate {r['base_rate']:.3f}.", "",
              "| Model | Brier | Skill vs climatology | AUC | Calibration slope | CITL | ECE | Spiegelhalter p | Gate |",
              "|---|---|---|---|---|---|---|---|---|"]
    for n, s in r["models"].items():
        lines.append(f"| {n} | {_fmt(s['brier'])} | {_fmt(s.get('brier_skill_vs_reference'), 3)} | {_fmt(s['roc_auc'], 3)} | "
                     f"{_fmt(s.get('calibration_slope'), 2)} | {_fmt(s.get('calibration_in_the_large'), 2)} | "
                     f"{_fmt(s.get('ece'))} | {_fmt(s.get('spiegelhalter_p'), 3)} | "
                     f"{s.get('gate', {}).get('label', 'benchmark')} |")
    lines += ["", "**Paired Brier comparisons** (negative = first model better; 95% CI from country bootstrap):", "",
              "| A vs B | Mean difference | 95% CI | p (clustered) | Verdict |", "|---|---|---|---|---|"]
    for t in r["pairwise"]:
        if t["loss"] != "brier":
            continue
        verdict = ("A better" if t["a_better_significant"] else "B better" if t["b_better_significant"]
                   else "no significant difference")
        lines.append(f"| {t['a']} vs {t['b']} | {t['mean_difference']:.5f} | [{t['ci95_bootstrap'][0]:.5f}, "
                     f"{t['ci95_bootstrap'][1]:.5f}] | {_fmt(t['p_value'], 3)} | {verdict} |")
    o = r.get("onset_subset")
    if o:
        lines += ["", f"**Onset subset** (no state-based event in the previous 12 months): {o['rows']:,} rows, "
                      f"{o['onsets']} onsets.", "", "| Model | Brier | Skill vs climatology | AUC |", "|---|---|---|---|"]
        for n, s in o["models"].items():
            lines.append(f"| {n} | {_fmt(s['brier'], 5)} | {_fmt(s.get('brier_skill_vs_reference'), 3)} | {_fmt(s['roc_auc'], 3)} |")
    for n, s in r["models"].items():
        if "gate" in s:
            lines.append(f"\n- **{n}: {s['gate']['label']}.** {s['gate']['note']}")
    lines.append("")


def _report(folder: Path, r: dict) -> None:
    lines = ["# EXP005 quality-control scorecard", "",
             "Probabilities only. No label below means a forecast is confirmed; the strongest label is "
             "'prospectively supported'.", "",
             f"**Live record:** {r['live'].get('resolved', 0)} resolved of {r['live'].get('issued', 'n/a')} issued V2 forecasts.", ""]
    _section(lines, "Version 2 backtest, 90-day horizon (V2's own predictions, re-scored independently)", r["v2_backtest_90d"])
    _section(lines, "Lab benchmarks, 30-day horizon", r["lab_backtest_30d"])
    lines += ["Gate criteria (fixed in advance):", *[f"- {v}" for v in r["gate_criteria"].values()],
              f"- Prospective: at least {r['min_live_resolved']} resolved live forecasts with positive skill", "",
              "Figures: `reliability_v2_90d.png`, `reliability_lab_30d.png`. Full numbers: `scorecard.json`."]
    (folder / "REPORT.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
