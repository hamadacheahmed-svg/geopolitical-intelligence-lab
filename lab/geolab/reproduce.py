"""Reproducibility check (Phase 4): re-run a registered result from its archived inputs and
compare every number with the original.

The archived input files (exact bytes, by checksum) are restored into a temporary snapshot
folder; the experiment is run again against that folder; numeric results must agree within a
tight tolerance. Timestamps, paths and run ids are ignored.
"""

from __future__ import annotations

import json
import math
import shutil
import tempfile
from dataclasses import replace
from pathlib import Path

from .experiments import REGISTRY

IGNORE_KEYS = ("path", "file", "run_id", "pulled_at", "created_at", "source", "packages", "git_ref", "archived_at",
               "python_executable")
REL_TOL, ABS_TOL = 1e-9, 1e-12


def _flatten(obj, prefix=""):
    if isinstance(obj, dict):
        for k, v in obj.items():
            if any(s in str(k).lower() for s in IGNORE_KEYS):
                continue
            yield from _flatten(v, f"{prefix}.{k}" if prefix else str(k))
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from _flatten(v, f"{prefix}[{i}]")
    else:
        yield prefix, obj


def compare_results(a: dict, b: dict) -> dict:
    fa, fb = dict(_flatten(a)), dict(_flatten(b))
    diffs, missing = [], sorted(set(fa) ^ set(fb))
    for k in sorted(set(fa) & set(fb)):
        x, y = fa[k], fb[k]
        if isinstance(x, (int, float)) and isinstance(y, (int, float)) and not isinstance(x, bool):
            if not (math.isnan(x) and math.isnan(y)) and not math.isclose(x, y, rel_tol=REL_TOL, abs_tol=ABS_TOL):
                diffs.append({"key": k, "original": x, "rerun": y})
        elif x != y:
            diffs.append({"key": k, "original": x, "rerun": y})
    return {"compared_values": len(set(fa) & set(fb)), "differences": diffs[:50], "n_differences": len(diffs),
            "keys_only_in_one": missing[:50], "identical": not diffs and not missing}


def _results(folder: Path) -> dict:
    out = {"manifest_results": json.loads((folder / "manifest.json").read_text(encoding="utf-8")).get("results", {})}
    for name in ("results.json", "scorecard.json"):
        if (folder / name).exists():
            out[name] = json.loads((folder / name).read_text(encoding="utf-8"))
    return out


def reproduce(cfg, folder: Path) -> dict:
    manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    key = next((k for k, mod in REGISTRY.items() if mod.NAME == manifest["experiment"]), None)
    if key is None:
        raise KeyError(f"No experiment registered as {manifest['experiment']}")
    tmp = Path(tempfile.mkdtemp(prefix="geolab-repro-"))
    try:
        for i in manifest.get("inputs_archive", []):
            src = cfg.workspace / "evidence" / "inputs" / i["sha256"] / i["name"]
            name = "backtest-90d.csv" if i["name"].startswith("backtest-90d") else i["name"]
            dest = tmp / ("archive/" + name if name.startswith("forecasts-") and name.endswith(".csv") else name)
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dest)
            dest.chmod(0o644)
        rerun_folder = REGISTRY[key].run(replace(cfg, snapshot_override=tmp))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    cmp = compare_results(_results(folder), _results(rerun_folder))
    report = {"original": manifest["run_id"], "rerun": rerun_folder.name, **cmp}
    (rerun_folder / "REPRODUCTION.json").write_text(json.dumps(report, indent=2, default=str), encoding="utf-8")
    return report
