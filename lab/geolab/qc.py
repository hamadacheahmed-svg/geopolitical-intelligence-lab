"""One-command quality-control cycle (Phase 4).

Steps run in order; each failure is logged and the cycle continues with the steps that do not
depend on it. The summary lands in workspace/qc/<timestamp>.md (and .json).

1. archive-forecasts   read-only copy of V2 records + history-integrity check
2. experiments         EXP002 (evaluation), EXP005 (scorecard); EXP001/EXP003/EXP004 unless skipped
3. verify              every registered run against its manifest
4. reproduce           EXP005 re-run from archived inputs; numbers must match
"""

from __future__ import annotations

import json
import traceback
from datetime import datetime, timezone

from .evidence import Registry, verify_run
from .experiments import REGISTRY


def qc_cycle(cfg, skip_engines: bool = False) -> int:
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    steps: list[dict] = []

    def step(name, fn):
        try:
            detail = fn()
            steps.append({"step": name, "status": "ok", "detail": detail})
        except Exception as exc:  # noqa: BLE001 - isolate failures, keep going
            steps.append({"step": name, "status": "failed", "error": f"{type(exc).__name__}: {exc}",
                          "trace": traceback.format_exc(limit=3)})
        print(f"[{steps[-1]['status'].upper():6}] {name}")
        return steps[-1]

    def archive():
        from .forecast_archive import archive_and_check
        from .sources.supabase_ro import SupabaseReadOnly

        url, key = cfg.secret("SUPABASE_URL"), cfg.secret("SUPABASE_PUBLISHABLE_KEY")
        if not (url and key):
            return {"skipped": "no Supabase settings in lab/.env"}
        with SupabaseReadOnly(url, key) as sb:
            res = archive_and_check(sb, cfg.workspace / "evidence" / "forecast-archive")
        if res["check"] and not res["check"]["integrity_ok"]:
            raise RuntimeError(f"forecast history changed: {json.dumps(res['check'], default=str)[:400]}")
        return {"rows": {t: v["rows"] for t, v in res["pull"]["tables"].items()}, "check": res["check"]}

    step("archive-forecasts + integrity", archive)
    order = ["exp002", "exp005"] + ([] if skip_engines else ["exp001", "exp003", "exp004"])
    runs = {}
    for e in order:
        st = step(f"run {e}", lambda e=e: str(REGISTRY[e].run(cfg)))
        if st["status"] == "ok":
            runs[e] = st["detail"]

    def verify():
        reg = Registry(cfg.workspace)
        bad = []
        rows = reg.db.execute("select run_id, folder from runs").fetchall()
        for run_id, folder in rows:
            from pathlib import Path

            if not verify_run(Path(folder), cfg.workspace)["ok"]:
                bad.append(run_id)
        if bad:
            raise RuntimeError(f"{len(bad)} of {len(rows)} runs failed verification: {bad[:5]}")
        return {"runs_verified": len(rows)}

    step("verify all runs", verify)

    def repro():
        from pathlib import Path

        from .reproduce import reproduce

        if "exp005" not in runs:
            return {"skipped": "exp005 did not run"}
        rep = reproduce(cfg, Path(runs["exp005"]))
        if not rep["identical"]:
            raise RuntimeError(f"{rep['n_differences']} differences on re-run, e.g. {rep['differences'][:2]}")
        return {"compared_values": rep["compared_values"], "identical": True}

    step("reproduce exp005 from archived inputs", repro)

    out = cfg.workspace / "qc"
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{stamp}.json").write_text(json.dumps(steps, indent=2, default=str), encoding="utf-8")
    failed = [s for s in steps if s["status"] != "ok"]
    lines = [f"# QC cycle {stamp}", "", f"**{len(steps) - len(failed)} of {len(steps)} steps passed.**", "",
             "| Step | Status | Detail |", "|---|---|---|"]
    for s in steps:
        detail = s.get("error") or json.dumps(s.get("detail"), default=str)
        lines.append(f"| {s['step']} | {s['status']} | {detail[:200].replace('|', '/')} |")
    (out / f"{stamp}.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"QC summary: {out / (stamp + '.md')}")
    return 1 if failed else 0
