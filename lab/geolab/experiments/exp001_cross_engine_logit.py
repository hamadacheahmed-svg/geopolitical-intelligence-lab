"""EXP001: estimate one logistic regression in Python, R, Stata and SPSS and check they agree.

Purpose: independent statistical validation of the lab's estimation layer. If four separately
written implementations give the same coefficients on the same frozen data, numerical or
data-handling errors in any one of them become visible.
"""

from __future__ import annotations

import json
import shutil
import xml.etree.ElementTree as ET
from pathlib import Path

import pandas as pd

from .. import evidence, provenance
from ..config import LAB_DIR, REPO_DIR, Config
from ..datasets import freeze
from ..engines.base import EngineError, EngineUnavailable
from ..engines.rscript import REngine
from ..engines.spss import SPSSEngine
from ..engines.stata import StataEngine
from ..panel import FEATURE_LABELS, FEATURES, TARGET, TARGET_LABEL, build_panel
from ..runlog import Run
from ..sources.snapshot import Snapshot
from ..validation import validate_panel

NAME = "exp001-cross-engine-logit"
MODEL_VERSION = "lab-logit-xeng-0.1.0"
TOLERANCE_COEF = 1e-4
TOLERANCE_SE = 1e-3
SCRIPTS = LAB_DIR / "scripts"


def scope_from_panel(panel: pd.DataFrame) -> dict:
    iso = sorted(panel["iso3"].unique())
    return {"description": f"{len(iso)} countries (V2 forecast universe), country-months "
                           f"{panel['month'].min()} to {panel['month'].max()}",
            "unit": "country-month", "iso3_count": len(iso), "iso3": iso,
            "period": [panel["month"].min(), panel["month"].max()]}


def fit_python(panel: pd.DataFrame) -> pd.DataFrame:
    import statsmodels.api as sm

    X = sm.add_constant(panel[FEATURES].astype(float))
    res = sm.Logit(panel[TARGET].astype(float), X).fit(method="newton", maxiter=100, tol=1e-12, disp=False)
    return pd.DataFrame({"term": res.params.index, "estimate": res.params.values, "std_error": res.bse.values,
                         "n": int(res.nobs), "loglik": res.llf, "converged": bool(res.mle_retvals["converged"])})


def parse_spss_oxml(path: Path) -> pd.DataFrame:
    """Read B and S.E. per variable from SPSS's 'Variables in the Equation' OXML table."""
    root = ET.parse(path).getroot()
    rows = {}
    for cat in root.iter():
        if not cat.tag.endswith("category"):
            continue
        var = cat.get("varName") or cat.get("text")
        stats = {}
        for sub in cat:
            if not sub.tag.endswith("dimension"):
                continue
            for stat_cat in sub:
                cell = next((c for c in stat_cat if c.tag.endswith("cell")), None)
                if cell is not None and cell.get("number") is not None:
                    stats[stat_cat.get("text")] = float(cell.get("number"))
        if "B" in stats and "S.E." in stats:
            term = "const" if var in ("Constant", "constant") else var
            rows[term] = {"term": term, "estimate": stats["B"], "std_error": stats["S.E."]}
    if not rows:
        raise EngineError("Could not find B / S.E. in SPSS output")
    return pd.DataFrame(rows.values())


def compare(results: dict[str, pd.DataFrame], reference: str = "python") -> pd.DataFrame:
    ref = results[reference].set_index("term")
    out = []
    for engine, df in results.items():
        d = df.set_index("term")
        for term in ref.index:
            if term not in d.index:
                out.append({"engine": engine, "term": term, "estimate": None, "abs_diff_estimate": None,
                            "abs_diff_se": None, "agrees": False})
                continue
            de = abs(d.at[term, "estimate"] - ref.at[term, "estimate"])
            ds = abs(d.at[term, "std_error"] - ref.at[term, "std_error"])
            out.append({"engine": engine, "term": term, "estimate": d.at[term, "estimate"],
                        "std_error": d.at[term, "std_error"], "abs_diff_estimate": de, "abs_diff_se": ds,
                        "agrees": bool(de <= TOLERANCE_COEF and ds <= TOLERANCE_SE)})
    return pd.DataFrame(out)


def run(cfg: Config, engines: list[str] | None = None) -> Path:
    engines = engines or ["python", "r", "stata", "spss"]
    run_ = Run.start(cfg.workspace, "exp001")
    snap = Snapshot(cfg.snapshot_dir)
    manifest = provenance.Manifest(run_id=run_.run_id, experiment=NAME, lab_model_version=MODEL_VERSION)
    try:
        history = snap.history_panel()
        rep = validate_panel(history)
        run_.step("validate history", "ok" if rep.ok else "failed", **rep.as_dict())
        rep.raise_if_failed()
        panel = build_panel(history)
        data_path = freeze(panel, cfg.workspace, "xeng-panel", {
            "built_from": "data/early-warning/history.json", "features": FEATURE_LABELS, "target": TARGET_LABEL})
        shutil.copy2(data_path, run_.folder / "panel.csv")
        run_.step("freeze dataset", "ok", path=str(data_path), rows=len(panel))

        results: dict[str, pd.DataFrame] = {}
        versions = provenance.python_versions(["pandas", "numpy", "statsmodels"])
        status: dict[str, str] = {}

        def attempt(engine: str, fn):
            try:
                results[engine] = fn()
                status[engine] = "ok"
                run_.step(f"engine {engine}", "ok")
            except EngineUnavailable as exc:
                status[engine] = f"unavailable: {exc}"
                run_.step(f"engine {engine}", "skipped", reason=str(exc))
            except Exception as exc:  # noqa: BLE001 - one engine failing must not stop the others
                status[engine] = f"failed: {exc}"
                run_.fail(f"engine {engine}", exc)

        if "python" in engines:
            attempt("python", lambda: fit_python(panel))
        if "r" in engines:
            def _r():
                eng = REngine(cfg.engine("r"), cfg.timeout)
                versions["R"] = eng.version()
                eng.run_script(SCRIPTS / "r" / "logit_xeng.R", run_.folder, ["panel.csv", "coef_r.csv"])
                return pd.read_csv(run_.folder / "coef_r.csv")
            attempt("r", _r)
        if "stata" in engines:
            def _stata():
                eng = StataEngine(cfg.engine("stata"), cfg.timeout)
                text = eng.run_do(SCRIPTS / "stata" / "logit_xeng.do", run_.folder)
                versions["Stata"] = next((ln.split(" ", 1)[1] for ln in text.splitlines()
                                          if ln.startswith("STATA_OK ")), "unknown")
                return pd.read_csv(run_.folder / "coef_stata.csv")
            attempt("stata", _stata)
        if "spss" in engines:
            def _spss():
                eng = SPSSEngine(cfg.engine("spss"), cfg.timeout)
                eng.run_syntax((SCRIPTS / "spss" / "logit_xeng.sps").read_text(encoding="utf-8"), run_.folder)
                versions["SPSS"] = eng.version(run_.folder / "spss_version")
                return parse_spss_oxml(run_.folder / "coef_spss.xml")
            attempt("spss", _spss)

        if "python" not in results:
            raise RuntimeError("The Python reference estimate failed; nothing to compare against.")
        table = compare(results)
        table.to_csv(run_.folder / "comparison.csv", index=False)
        compared = sorted(set(table["engine"]) - {"python"})
        all_agree = bool(table["agrees"].all()) and len(compared) >= 2
        manifest.results = {
            "engines": status,
            "engines_compared_with_python": compared,
            "all_agree_within_tolerance": all_agree,
            "tolerance": {"coefficient_abs": TOLERANCE_COEF, "std_error_abs": TOLERANCE_SE},
            "max_abs_diff_estimate": float(table["abs_diff_estimate"].max(skipna=True)),
            "max_abs_diff_se": float(table["abs_diff_se"].max(skipna=True)),
            "python_reference": results["python"].to_dict(orient="records"),
        }
        manifest.status = "validated" if all_agree else "experimental"
        meta = snap.meta()
        manifest.sources = [snap.source_record(f) for f in ("history.json", "forecasts.json", "meta.json")]
        manifest.collection_date = f"V2 snapshot generated {meta.get('generated_at')} (data cutoff {meta.get('data_cutoff')})"
        manifest.processing = (f"Country-month panel from UCDP GED counts in history.json; features {FEATURES}; "
                               f"target {TARGET_LABEL}. Pooled logistic regression by maximum likelihood, "
                               "estimated separately in each engine on the same frozen CSV.")
        manifest.software = versions
        manifest.geographic_scope = f"{panel['iso3'].nunique()} countries in the V2 universe, {panel['month'].min()} to {panel['month'].max()}"
        manifest.assumptions = [
            "UCDP GED counts in the V2 snapshot are correct as published.",
            "Countries absent from history.json (no GED event of any type since 2011-11) are given zero counts.",
            "Pooled logit with no country effects; observations treated as independent (standard errors are not clustered).",
            "'validated' here means the four engines agree numerically; it says nothing about forecast skill.",
        ]
        manifest.confidence_and_limitations = [
            "This is a software-validation experiment, not a forecasting model.",
            "Unclustered standard errors understate uncertainty in country-month panels.",
            "Recent months rely partly on provisional UCDP Candidate data.",
        ]
        manifest.git_commit = provenance.git_commit(cfg.engine("git").get("executable"), REPO_DIR)
        _report(run_.folder, manifest, table)
        confidence = (("high", f"{len(compared) + 1} independent implementations agree within "
                               f"{manifest.results['max_abs_diff_estimate']:.1e} on identical frozen data.")
                      if all_agree else
                      ("low", "Engines disagree or fewer than three engines ran; numerical validity is not established."))
        evidence.finalise(cfg, run_, manifest,
                          [snap.folder / f for f in ("history.json", "forecasts.json", "meta.json")],
                          confidence, scope_from_panel(panel))
        run_.step("finish", "ok", status=manifest.status)
    except Exception as exc:
        run_.fail("exp001", exc)
        (run_.folder / "FAILED.txt").write_text(f"{type(exc).__name__}: {exc}\n", encoding="utf-8")
        raise
    finally:
        run_.close()
    return run_.folder


def _report(folder: Path, m: provenance.Manifest, table: pd.DataFrame) -> None:
    lines = [f"# EXP001 cross-engine logit — {m.run_id}", "",
             f"**Status:** {m.status}  ", f"**Lab model version:** {m.lab_model_version}", "",
             "| Engine | Status |", "|---|---|"]
    lines += [f"| {k} | {v} |" for k, v in m.results["engines"].items()]
    lines += ["", "| Engine | Term | Estimate | Std. error | Δ estimate vs Python | Agrees |", "|---|---|---|---|---|---|"]
    for r in table.itertuples():
        est = "" if r.estimate is None else f"{r.estimate:.6f}"
        se = "" if pd.isna(getattr(r, "std_error", None)) else f"{r.std_error:.6f}"
        de = "" if r.abs_diff_estimate is None or pd.isna(r.abs_diff_estimate) else f"{r.abs_diff_estimate:.2e}"
        lines.append(f"| {r.engine} | {r.term} | {est} | {se} | {de} | {'yes' if r.agrees else 'NO'} |")
    lines += ["", "## Limitations", *[f"- {x}" for x in m.confidence_and_limitations], "",
              "Full provenance: `manifest.json`."]
    (folder / "REPORT.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (folder / "results.json").write_text(json.dumps(m.results, indent=2, default=str), encoding="utf-8")
