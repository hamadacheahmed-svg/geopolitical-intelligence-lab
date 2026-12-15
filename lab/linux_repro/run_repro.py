"""Lab-only Linux reproduction test (approved by Med, 2026-12-15 23:48 UTC).

Question: does Version 2's own code, on a Linux machine like the one that produced the published
forecasts, reproduce those forecasts within the original gate (every value within 0.01, same
inversion set)? It also measures the effect of XGBoost thread count (1, 2, 4, 8; seed 0).

Safeguards
* Reads Version 2's code read-only; writes only to the folder given as the first argument.
* Uses no secrets and talks only to the public UCDP download site.
* Every input is checked against checksums recorded on the lab laptop; any mismatch stops the run
  before a model is fitted.
* Does not run EXP007 or EXP006.
"""
from __future__ import annotations

import hashlib
import json
import os
import platform
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import requests

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "results"
OUT.mkdir(parents=True, exist_ok=True)
RAW = OUT / "raw"; RAW.mkdir(exist_ok=True)
sys.path.insert(0, str(REPO / "pipeline"))
from ewlab import model, panel  # noqa: E402
from ewlab.sources import ucdp  # noqa: E402

CK = json.loads((HERE / "checksums.json").read_text(encoding="utf-8"))
CUT = pd.Timestamp(2026, 10, 31)
TOL = 0.01  # original gate tolerance: unchanged
report: dict = {"started_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "tolerance": TOL}


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def stop(msg: str):
    report["result"] = "STOPPED"
    report["stop_reason"] = msg
    (OUT / "report.json").write_text(json.dumps(report, indent=1, default=str), encoding="utf-8")
    print("STOPPED:", msg)
    sys.exit(1)


def environment() -> dict:
    env = {"platform": platform.platform(), "python": sys.version, "machine": platform.machine(),
           "os_cpu_count": os.cpu_count()}
    try:
        info = Path("/proc/cpuinfo").read_text()
        env["cpu_model"] = sorted({l.split(":", 1)[1].strip() for l in info.splitlines() if l.startswith("model name")})
        flags = next((l.split(":", 1)[1].split() for l in info.splitlines() if l.startswith("flags")), [])
        env["cpu_simd_flags"] = sorted(f for f in flags if f.startswith(("avx", "sse", "fma")))
    except OSError:
        env["cpu_model"] = platform.processor()
    for cmd in (["nproc"], ["lscpu"]):
        try:
            env[cmd[0]] = subprocess.run(cmd, capture_output=True, text=True, timeout=30).stdout.strip()
        except Exception as e:  # noqa: BLE001
            env[cmd[0]] = f"unavailable: {e}"
    import sklearn, xgboost
    env["versions"] = {"numpy": np.__version__, "pandas": pd.__version__, "scikit-learn": sklearn.__version__,
                       "xgboost": xgboost.__version__}
    try:
        env["xgboost_build_info"] = xgboost.build_info()
    except Exception as e:  # noqa: BLE001
        env["xgboost_build_info"] = f"unavailable: {e}"
    env["pip_freeze"] = subprocess.run([sys.executable, "-m", "pip", "freeze"], capture_output=True, text=True).stdout.splitlines()
    env["omp_env"] = {k: v for k, v in os.environ.items() if k.startswith(("OMP_", "MKL_", "OPENBLAS_"))}
    return env


def verify_inputs():
    checks = {"ucdp": [], "inputs": {}, "published": {}}
    for f in CK["ucdp"]:
        dest = RAW / Path(f["url"]).name
        if not dest.exists():
            for a in range(5):
                try:
                    r = requests.get(f["url"], timeout=300, headers={"User-Agent": "geolab-research (university coursework)"})
                    r.raise_for_status(); dest.write_bytes(r.content); break
                except Exception:  # noqa: BLE001
                    time.sleep(10 * (a + 1))
            else:
                stop(f"download failed: {f['url']}")
        got = sha(dest.read_bytes())
        checks["ucdp"].append({"version": f["version"], "expected": f["sha256"], "got": got, "ok": got == f["sha256"]})
        if got != f["sha256"]:
            report["input_checks"] = checks
            stop(f"checksum mismatch for UCDP {f['version']}")
    for n, exp in CK["inputs"].items():
        got = sha((HERE / "inputs" / n).read_bytes())
        checks["inputs"][n] = {"expected": exp, "got": got, "ok": got == exp}
        if got != exp:
            report["input_checks"] = checks
            stop(f"checksum mismatch for {n}")
    for p, exp in CK["published"].items():
        got = sha((REPO / p).read_bytes().replace(b"\r\n", b"\n"))
        checks["published"][p] = {"expected": exp, "got": got, "ok": got == exp}
        if got != exp:
            report["input_checks"] = checks
            stop(f"published file {p} is not the 15 December snapshot")
    report["input_checks"] = checks
    report["input_checks_passed"] = True


def build_panel() -> pd.DataFrame:
    final, cands = None, []
    for f in CK["ucdp"]:
        df, _ = ucdp.clean_ged(ucdp._read_csv_or_zip(RAW / Path(f["url"]).name),
                               kind="final" if f["version"] == "26.1" else "candidate", version=f["version"])
        if f["version"] == "26.1": final = df
        else: cands.append(df)
    ev, _ = ucdp.combine(final, cands)
    report["events_valid"] = len(ev)
    inp = HERE / "inputs"
    return panel.build(ev, pd.read_csv(inp / "countries.csv"), pd.read_csv(inp / "wb.csv"), pd.read_csv(inp / "vdem.csv"), CUT)


def forecasts(P: pd.DataFrame, threads: int) -> pd.DataFrame:
    cm = pd.Period(CUT, "M"); now = P[P["month"] == cm]; out = {}
    for d in (30, 90, 180):
        tr = P[P[f"y_{d}"].notna()]
        m = model.make("xgb", 0); m.set_params(n_jobs=threads)
        m.fit(tr[panel.FEATURES], tr[f"y_{d}"].astype(int))
        out[d] = pd.Series(np.clip(m.predict_proba(now[panel.FEATURES])[:, 1], model.EPS, 1 - model.EPS), index=now["iso3"].values)
    return pd.DataFrame(out)


def gate(lab: pd.DataFrame, pub: pd.DataFrame) -> dict:
    labr = lab.round(4)
    common = pub.index.intersection(labr.index)
    diff = (labr.loc[common] - pub.loc[common]).abs()
    inv_lab = set(labr.index[labr[180] < labr[90]]); inv_pub = set(pub.index[pub[180] < pub[90]])
    g = {"values": int(diff.size), "within_tol": int((diff <= TOL).sum().sum()), "outside_tol": int((diff > TOL).sum().sum()),
         "exact_4dp": int((diff < 1e-9).sum().sum()), "max_abs_diff": float(diff.max().max()),
         "mean_abs_diff": float(diff.mean().mean()),
         "max_abs_diff_by_horizon": {str(d): float(diff[d].max()) for d in diff},
         "inversions_lab_rounded": len(inv_lab), "inversions_published": len(inv_pub),
         "same_inversion_set": inv_lab == inv_pub,
         "inversions_lab_unrounded": int((lab[180] < lab[90]).sum())}
    g["result"] = "PASS" if (g["outside_tol"] == 0 and len(common) == len(pub) and g["same_inversion_set"]) else "FAIL"
    return g


def main():
    t0 = time.time()
    report["environment"] = environment()
    verify_inputs()
    P = build_panel()
    report["panel_shape"] = list(P.shape)
    pubj = json.loads((REPO / "data/early-warning/forecasts.json").read_text(encoding="utf-8"))
    pub = pd.DataFrame({int(h): {c["iso3"]: c["forecasts"][h]["p"] for c in pubj["countries"]} for h in ("30", "90", "180")})
    win = pd.read_csv(HERE / "inputs/windows_stage2_point_forecasts.csv", index_col=0).rename(columns=int)
    disc = pd.read_csv(HERE / "inputs/discrepancy_82.csv")
    runs, table = {}, []
    for t in (1, 2, 4, 8):
        f = forecasts(P, t); runs[t] = f
        f.to_csv(OUT / f"linux_forecasts_threads{t}.csv")
        report[f"gate_threads{t}"] = gate(f, pub)
        print(f"threads={t}:", json.dumps(report[f"gate_threads{t}"]), flush=True)
    # The gate verdict uses 4 threads, as Version 2 does (model.make sets n_jobs=4)
    report["gate_verdict_4_threads"] = report["gate_threads4"]["result"]
    report["any_thread_count_passes"] = any(report[f"gate_threads{t}"]["result"] == "PASS" for t in (1, 2, 4, 8))
    spread = pd.concat(runs.values()).groupby(level=0).agg(lambda x: x.max() - x.min())
    report["thread_effect"] = {"max_spread_by_horizon": {str(d): float(spread[d].max()) for d in spread},
                               "mean_spread_by_horizon": {str(d): float(spread[d].mean()) for d in spread},
                               "linux_4_threads_vs_windows_4_threads_max_diff": float((runs[4].round(4) - win.loc[runs[4].index]).abs().max().max())}
    for r in disc.itertuples():
        row = {"country": r.country, "horizon_days": r.horizon_days, "published": r.published, "windows_rebuilt": r.rebuilt}
        for t in (1, 2, 4, 8):
            row[f"linux_threads{t}"] = round(float(runs[t].loc[r.country, r.horizon_days]), 4)
        row["linux4_abs_diff"] = round(abs(row["linux_threads4"] - r.published), 4)
        row["linux4_within_tol"] = row["linux4_abs_diff"] <= TOL
        table.append(row)
    t82 = pd.DataFrame(table); t82.to_csv(OUT / "discrepancy_82_linux.csv", index=False)
    report["discrepant_82"] = {"now_within_tol_at_4_threads": int(t82["linux4_within_tol"].sum()),
                               "benin_90": t82[(t82.country == "BEN") & (t82.horizon_days == 90)].to_dict("records")}
    report["runtime_s"] = round(time.time() - t0)
    report["result"] = "COMPLETED"
    (OUT / "report.json").write_text(json.dumps(report, indent=1, default=str), encoding="utf-8")
    summary = OUT / "summary.md"
    g = report["gate_threads4"]
    summary.write_text("\n".join([
        "## Lab-only Linux reproduction test",
        f"* Input checksums: all verified",
        f"* CPU: {report['environment'].get('cpu_model')} | cores: {report['environment'].get('nproc')}",
        f"* Gate at 4 threads (Version 2 setting): **{g['result']}** - {g['within_tol']} of {g['values']} within 0.01; "
        f"max difference {g['max_abs_diff']:.4f}; inversions {g['inversions_lab_rounded']} vs published {g['inversions_published']}",
        *[f"* Threads {t}: {report[f'gate_threads{t}']['result']}, {report[f'gate_threads{t}']['within_tol']} within tolerance, "
          f"max diff {report[f'gate_threads{t}']['max_abs_diff']:.4f}" for t in (1, 2, 8)],
        f"* Previously discrepant 82: {report['discrepant_82']['now_within_tol_at_4_threads']} now within tolerance at 4 threads",
    ]), encoding="utf-8")
    print(summary.read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
