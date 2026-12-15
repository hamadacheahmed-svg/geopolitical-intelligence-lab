"""Evidence management (Phase 3).

* Upstream lineage: every lab output names the original datasets behind the V2 snapshot
  (provider, version, licence, citation, retrieval date), not just the snapshot file.
* Content-addressed input archive: each input file is copied once to
  workspace/evidence/inputs/<sha256>/<name>, so the exact bytes behind any result can be recovered
  even after the V2 snapshot moves on.
* Output checksums: every file a run produces is listed with its SHA-256 in the manifest.
* Run registry: a local SQLite database (workspace/registry.sqlite) indexing runs, datasets,
  lab model versions, inputs and outputs.
* Verification and bundles: `verify` re-checks a run against its manifest; `bundle` packs a run,
  its inputs and a citation file into one zip for academic evidence.
"""

from __future__ import annotations

import json
import shutil
import sqlite3
import zipfile
from datetime import datetime, timezone
from pathlib import Path

from .provenance import Manifest, sha256_file

SCHEMA_VERSION = "2"
CONFIDENCE_LEVELS = ("low", "medium", "high")
# Which upstream sources each V2 snapshot file depends on (from pipeline/ewlab/publish.py).
SNAPSHOT_LINEAGE = {
    "history.json": ["ucdp-ged"],
    "events-recent.json": ["ucdp-ged"],
    "forecasts.json": ["ucdp-ged", "worldbank-wdi", "vdem"],
    "evaluation.json": ["ucdp-ged", "worldbank-wdi", "vdem"],
    "backtest-90d.csv": ["ucdp-ged", "worldbank-wdi", "vdem"],
    "meta.json": [],
}


# ---------------------------------------------------------------- upstream lineage
def upstream_sources(snapshot_dir: Path, files: list[str]) -> list[dict]:
    """Catalogue entries (licence, citation) plus the latest ingestion record for each upstream source."""
    path = snapshot_dir / "sources.json"
    if not path.exists():
        return []
    doc = json.loads(path.read_text(encoding="utf-8"))
    catalog = {c["id"]: c for c in doc.get("catalog", [])}
    runs: dict[str, dict] = {}
    for r in doc.get("runs", []):
        sid = r.get("source_id", "")
        for cid in catalog:
            if sid == cid or sid.startswith(cid):
                prev = runs.get(cid)
                if prev is None or (r.get("started_at") or "") > (prev.get("started_at") or ""):
                    runs[cid] = r
    wanted = sorted({s for f in files for s in SNAPSHOT_LINEAGE.get(Path(f).name, [])})
    out = []
    for sid in wanted:
        c, r = catalog.get(sid, {}), runs.get(sid, {})
        out.append({
            "source_id": sid, "name": c.get("name"), "provider": c.get("provider"), "url": c.get("url"),
            "licence": c.get("licence"), "citation": c.get("citation"),
            "version": r.get("source_version"), "retrieved_at": r.get("started_at"),
            "ingestion_status": r.get("status"), "coverage": [r.get("coverage_start"), r.get("coverage_end")],
            "v2_run_id": r.get("run_id"),
        })
    return out


# ---------------------------------------------------------------- input archive and outputs
def archive_inputs(workspace: Path, files: list[Path]) -> list[dict]:
    records = []
    for f in files:
        digest = sha256_file(f)
        target = workspace / "evidence" / "inputs" / digest / f.name
        if not target.exists():
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(f, target)
            target.chmod(0o444)  # read-only copy: the archive is append-only
        records.append({"name": f.name, "original_path": str(f), "sha256": digest, "bytes": f.stat().st_size,
                        "archived_at": str(target)})
    return records


def output_records(folder: Path) -> list[dict]:
    skip = {"manifest.json", "run.log", "steps.json"}  # logs keep growing after the manifest is written
    out = []
    for p in sorted(folder.rglob("*")):
        if not p.is_file() or p.name in skip:
            continue
        if any(part.endswith(".gdb") for part in p.relative_to(folder).parts[:-1]):
            continue  # geodatabase internals change on every open; the gdb is summarised in results instead
        out.append({"path": p.relative_to(folder).as_posix(), "sha256": sha256_file(p), "bytes": p.stat().st_size})
    return out


# ---------------------------------------------------------------- manifest validation
def validate_manifest(doc: dict) -> list[str]:
    """Structural rules for schema version 2. Returns a list of problems (empty = valid)."""
    problems = []
    for f in ("run_id", "experiment", "lab_model_version", "status", "sources", "collection_date", "processing",
              "software", "geographic_scope", "assumptions", "confidence_and_limitations", "confidence",
              "outputs", "schema_version"):
        if f not in doc or doc[f] in (None, "", [], {}):
            problems.append(f"missing or empty: {f}")
    if "upstream_sources" not in doc:  # may be empty only when no input depends on an upstream dataset
        problems.append("missing: upstream_sources")
    if not str(doc.get("lab_model_version", "")).startswith("lab-"):
        problems.append("lab_model_version must start with 'lab-'")
    conf = doc.get("confidence") or {}
    if conf and (conf.get("level") not in CONFIDENCE_LEVELS or not conf.get("rationale")):
        problems.append("confidence needs level (low/medium/high) and a rationale")
    scope = doc.get("geographic_scope")
    if isinstance(scope, dict) and not scope.get("description"):
        problems.append("geographic_scope needs a description")
    for s in doc.get("sources", []):
        if "path" in s and "sha256" not in s:
            problems.append(f"source without checksum: {s.get('path')}")
    for u in doc.get("upstream_sources", []):
        for k in ("source_id", "licence", "citation"):
            if not u.get(k):
                problems.append(f"upstream source {u.get('source_id')} missing {k}")
    if doc.get("status") == "validated" and conf.get("level") == "low":
        problems.append("a 'validated' result cannot carry low confidence")
    return problems


# ---------------------------------------------------------------- finalise a run
def finalise(cfg, run_, manifest: Manifest, input_files: list[Path], confidence: tuple[str, str],
             geographic_scope: dict) -> Path:
    """Archive inputs, add lineage, checksum outputs, validate and write the manifest, register the run."""
    level, rationale = confidence
    manifest.geographic_scope = geographic_scope
    lineage_file = cfg.snapshot_dir / "sources.json"
    if lineage_file.exists() and lineage_file not in input_files:
        input_files = [*input_files, lineage_file]  # archived too, so lineage is reproducible
    manifest.inputs_archive = archive_inputs(cfg.workspace, input_files)
    manifest.upstream_sources = upstream_sources(cfg.snapshot_dir, [f.name for f in input_files])
    manifest.confidence = {"level": level, "rationale": rationale}
    manifest.schema_version = SCHEMA_VERSION
    manifest.outputs = output_records(run_.folder)
    from dataclasses import asdict

    problems = validate_manifest(asdict(manifest))
    if problems:
        raise ValueError("Manifest failed validation: " + "; ".join(problems))
    path = manifest.write(run_.folder)
    Registry(cfg.workspace).record_run(run_.folder)
    return path


# ---------------------------------------------------------------- registry
class Registry:
    def __init__(self, workspace: Path):
        workspace.mkdir(parents=True, exist_ok=True)
        self.path = workspace / "registry.sqlite"
        self.db = sqlite3.connect(self.path)
        self.db.executescript("""
            create table if not exists runs (run_id text primary key, experiment text, lab_model_version text,
              status text, confidence text, created_at text, git_commit text, folder text, manifest_sha256 text);
            create table if not exists run_inputs (run_id text, name text, sha256 text, primary key (run_id, sha256));
            create table if not exists run_outputs (run_id text, path text, sha256 text, primary key (run_id, path));
            create table if not exists upstream (run_id text, source_id text, version text, licence text,
              retrieved_at text, primary key (run_id, source_id));
            create table if not exists lab_models (lab_model_version text primary key, experiment text,
              first_run text, description text);
        """)

    def record_run(self, folder: Path) -> None:
        m = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
        with self.db:
            self.db.execute("insert or replace into runs values (?,?,?,?,?,?,?,?,?)", (
                m["run_id"], m["experiment"], m["lab_model_version"], m["status"],
                (m.get("confidence") or {}).get("level"), m["created_at"], m.get("git_commit"), str(folder),
                sha256_file(folder / "manifest.json")))
            for i in m.get("inputs_archive", []):
                self.db.execute("insert or replace into run_inputs values (?,?,?)", (m["run_id"], i["name"], i["sha256"]))
            for o in m.get("outputs", []):
                self.db.execute("insert or replace into run_outputs values (?,?,?)", (m["run_id"], o["path"], o["sha256"]))
            for u in m.get("upstream_sources", []):
                self.db.execute("insert or replace into upstream values (?,?,?,?,?)",
                                (m["run_id"], u["source_id"], u.get("version"), u.get("licence"), u.get("retrieved_at")))
            self.db.execute("insert or ignore into lab_models values (?,?,?,?)",
                            (m["lab_model_version"], m["experiment"], m["run_id"], m["processing"][:500]))

    def runs(self, limit: int = 50) -> list[tuple]:
        return self.db.execute("select run_id, experiment, status, confidence, created_at from runs "
                               "order by created_at desc limit ?", (limit,)).fetchall()

    def folder(self, run_id: str) -> Path:
        row = self.db.execute("select folder from runs where run_id = ? or run_id like ?",
                              (run_id, f"%{run_id}%")).fetchall()
        if len(row) != 1:
            raise KeyError(f"{len(row)} runs match {run_id!r}")
        return Path(row[0][0])


def verify_run(folder: Path, workspace: Path) -> dict:
    """Re-check a run: manifest rules, output checksums, archived inputs, registry entry."""
    m = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    report = {"run_id": m["run_id"], "manifest_problems": validate_manifest(m), "changed_outputs": [],
              "missing_outputs": [], "input_problems": []}
    for o in m.get("outputs", []):
        p = folder / o["path"]
        if not p.exists():
            report["missing_outputs"].append(o["path"])
        elif sha256_file(p) != o["sha256"]:
            report["changed_outputs"].append(o["path"])
    for i in m.get("inputs_archive", []):
        p = workspace / "evidence" / "inputs" / i["sha256"] / i["name"]
        if not p.exists():
            report["input_problems"].append(f"{i['name']}: archived copy missing")
        elif sha256_file(p) != i["sha256"]:
            report["input_problems"].append(f"{i['name']}: archived copy altered")
    reg = Registry(workspace)
    row = reg.db.execute("select manifest_sha256 from runs where run_id = ?", (m["run_id"],)).fetchone()
    report["registered"] = row is not None
    report["manifest_unchanged_since_registration"] = bool(row and row[0] == sha256_file(folder / "manifest.json"))
    report["ok"] = (not report["manifest_problems"] and not report["changed_outputs"] and not report["missing_outputs"]
                    and not report["input_problems"] and report["registered"]
                    and report["manifest_unchanged_since_registration"])
    return report


def bundle_run(folder: Path, workspace: Path) -> Path:
    """Zip a run with its archived inputs and a Harvard-style citation file."""
    m = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    out = workspace / "evidence" / "bundles" / f"{m['run_id']}.zip"
    out.parent.mkdir(parents=True, exist_ok=True)
    cites = ["Sources to cite (check each licence before sharing):", ""]
    for u in m.get("upstream_sources", []):
        cites.append(f"- {u['name']} ({u['provider']}), version {u.get('version')}, retrieved "
                     f"{(u.get('retrieved_at') or '')[:10]}. Licence: {u['licence']}.\n  {u['citation']}")
    cites += ["", f"Lab output: Geopolitical Intelligence Lab, run {m['run_id']} "
              f"({m['lab_model_version']}), status {m['status']}, created {m['created_at']}."]
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for p in folder.rglob("*"):
            if p.is_file():
                z.write(p, f"run/{p.relative_to(folder).as_posix()}")
        for i in m.get("inputs_archive", []):
            p = workspace / "evidence" / "inputs" / i["sha256"] / i["name"]
            if p.exists():
                z.write(p, f"inputs/{i['sha256'][:12]}-{i['name']}")
        z.writestr("CITATION.txt", "\n".join(cites) + "\n")
        z.writestr("BUNDLE_INFO.json", json.dumps({
            "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "run_id": m["run_id"], "verify": verify_run(folder, workspace)}, indent=2))
    return out
