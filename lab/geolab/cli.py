"""Command line: python -m geolab doctor | run <exp001|exp002|exp003|exp004|all>"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .config import load_config


def doctor(cfg) -> int:
    from .engines.arcgis import ArcGISEngine
    from .engines.base import EngineUnavailable
    from .engines.neo4j_http import Neo4jHTTP
    from .engines.rscript import REngine
    from .engines.spss import SPSSEngine
    from .engines.stata import StataEngine
    from .sources.supabase_ro import SupabaseReadOnly

    tmp = cfg.workspace / "doctor"
    checks = {
        "R": lambda: REngine(cfg.engine("r")).version(),
        "Stata": lambda: StataEngine(cfg.engine("stata")).version(tmp / "stata"),
        "SPSS": lambda: SPSSEngine(cfg.engine("spss")).version(tmp / "spss"),
        "ArcGIS Pro": lambda: ArcGISEngine(cfg.engine("arcgis")).licence(tmp / "arcgis"),
        "Neo4j": lambda: Neo4jHTTP(cfg.engine("neo4j"), cfg.secret("NEO4J_PASSWORD")).ping().get("neo4j_version"),
        "Supabase (read-only)": lambda: _supabase(cfg, SupabaseReadOnly),
        "V2 snapshot": lambda: (cfg.snapshot_dir / "meta.json").read_text(encoding="utf-8")[:80],
    }
    worst = 0
    for name, fn in checks.items():
        try:
            print(f"[ OK ] {name}: {fn()}")
        except EngineUnavailable as exc:
            print(f"[SKIP] {name}: {exc}")
        except Exception as exc:  # noqa: BLE001
            print(f"[FAIL] {name}: {type(exc).__name__}: {exc}")
            worst = 1
    return worst


def _supabase(cfg, cls):
    from .engines.base import EngineUnavailable

    url, key = cfg.secret("SUPABASE_URL"), cfg.secret("SUPABASE_PUBLISHABLE_KEY")
    if not (url and key):
        raise EngineUnavailable("set SUPABASE_URL and SUPABASE_PUBLISHABLE_KEY in lab/.env")
    with cls(url, key) as sb:
        n = len(sb.select("ew_model_versions", {"select": "model_version"}))
        return f"{sb.key_kind} key, {n} model version(s) readable"


def evidence_command(cfg, args) -> int:
    import json

    from . import evidence

    reg = evidence.Registry(cfg.workspace)
    if args.cmd == "runs":
        for row in reg.runs():
            print(" | ".join(str(x) for x in row))
        return 0
    if args.cmd == "verify":
        folders = ([Path(r[0]) for r in reg.db.execute("select folder from runs order by created_at")]
                   if args.run == "all" else [reg.folder(args.run)])
        bad = 0
        for f in folders:
            rep = evidence.verify_run(f, cfg.workspace)
            bad += not rep["ok"]
            print(("[ OK ] " if rep["ok"] else "[FAIL] ") + rep["run_id"]
                  + ("" if rep["ok"] else " " + json.dumps({k: v for k, v in rep.items() if v and k not in ("ok", "run_id",
                     "registered", "manifest_unchanged_since_registration")})))
        return 1 if bad else 0
    if args.cmd == "bundle":
        print(evidence.bundle_run(reg.folder(args.run), cfg.workspace))
        return 0
    if args.cmd == "sources":
        for u in evidence.upstream_sources(cfg.snapshot_dir, list(evidence.SNAPSHOT_LINEAGE)):
            print(f"{u['source_id']}: {u['name']} | version {u['version']} | retrieved {u['retrieved_at']} "
                  f"| licence {u['licence']}\n    {u['citation']}")
        return 0
    if args.cmd == "archive-forecasts":
        from .engines.base import EngineUnavailable
        from .forecast_archive import archive_and_check
        from .sources.supabase_ro import SupabaseReadOnly

        url, key = cfg.secret("SUPABASE_URL"), cfg.secret("SUPABASE_PUBLISHABLE_KEY")
        if not (url and key):
            raise EngineUnavailable("set SUPABASE_URL and SUPABASE_PUBLISHABLE_KEY in lab/.env")
        with SupabaseReadOnly(url, key) as sb:
            res = archive_and_check(sb, cfg.workspace / "evidence" / "forecast-archive")
        print(json.dumps({t: {"rows": v["rows"], "sha256": v["sha256"][:12]} for t, v in res["pull"]["tables"].items()}))
        if res["check"] is None:
            print("First archive copy: nothing to compare with yet.")
            return 0
        print(json.dumps(res["check"], default=str))
        return 0 if res["check"]["integrity_ok"] else 2
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="geolab", description="Geopolitical Intelligence Lab, local analytical lab")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("doctor", help="check every engine and data source")
    r = sub.add_parser("run", help="run an experiment")
    r.add_argument("experiment", choices=["exp001", "exp002", "exp003", "exp004", "exp005", "all"])
    sub.add_parser("runs", help="list registered runs")
    v = sub.add_parser("verify", help="re-check runs against their manifests")
    v.add_argument("run", help="run id (or part of it), or 'all'")
    b = sub.add_parser("bundle", help="zip a run with its inputs and citations")
    b.add_argument("run")
    sub.add_parser("sources", help="upstream datasets with licence and citation")
    sub.add_parser("archive-forecasts", help="read-only copy of V2 forecast records, with integrity check")
    rp = sub.add_parser("reproduce", help="re-run a result from its archived inputs and compare")
    rp.add_argument("run")
    q = sub.add_parser("qc", help="full quality-control cycle with a summary report")
    q.add_argument("--skip-engines", action="store_true", help="skip EXP001/EXP003 (Stata, SPSS, ArcGIS)")
    args = ap.parse_args(argv)
    cfg = load_config()
    if args.cmd == "doctor":
        return doctor(cfg)
    if args.cmd == "reproduce":
        import json

        from .evidence import Registry
        from .reproduce import reproduce

        rep = reproduce(cfg, Registry(cfg.workspace).folder(args.run))
        print(json.dumps({k: v for k, v in rep.items() if k != "differences"}, indent=2))
        for d in rep["differences"][:10]:
            print("  DIFF", d)
        return 0 if rep["identical"] else 1
    if args.cmd == "qc":
        from .qc import qc_cycle

        return qc_cycle(cfg, skip_engines=args.skip_engines)
    if args.cmd in ("runs", "verify", "bundle", "sources", "archive-forecasts"):
        return evidence_command(cfg, args)
    from .experiments import REGISTRY

    names = list(REGISTRY) if args.experiment == "all" else [args.experiment]
    failed = 0
    for n in names:
        try:
            folder = REGISTRY[n].run(cfg)
            print(f"{n}: done -> {folder}")
        except Exception as exc:  # noqa: BLE001
            failed += 1
            print(f"{n}: FAILED ({type(exc).__name__}: {exc})", file=sys.stderr)
    return 1 if failed else 0
