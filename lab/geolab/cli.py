"""Command line: python -m geolab doctor | run <exp001|exp002|exp003|exp004|all>"""

from __future__ import annotations

import argparse
import sys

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


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="geolab", description="Geopolitical Intelligence Lab, local analytical lab")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("doctor", help="check every engine and data source")
    r = sub.add_parser("run", help="run an experiment")
    r.add_argument("experiment", choices=["exp001", "exp002", "exp003", "exp004", "all"])
    args = ap.parse_args(argv)
    cfg = load_config()
    if args.cmd == "doctor":
        return doctor(cfg)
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
