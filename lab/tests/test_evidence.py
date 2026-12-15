"""Phase 3: lineage, input archive, output checksums, registry, verification, bundles, forecast integrity."""

import json
import os
import stat
import zipfile
from dataclasses import dataclass
from pathlib import Path

import pandas as pd
import pytest

from geolab import evidence
from geolab.forecast_archive import compare_forecasts
from geolab.provenance import Manifest
from geolab.runlog import Run


def _snapshot(tmp_path):
    snap = tmp_path / "snap"
    snap.mkdir()
    (snap / "history.json").write_text('{"x": 1}', encoding="utf-8")
    (snap / "sources.json").write_text(json.dumps({
        "catalog": [{"id": "ucdp-ged", "name": "UCDP GED", "provider": "UCDP", "licence": "CC BY 4.0",
                     "citation": "Sundberg and Melander (2013)"}],
        "runs": [{"source_id": "ucdp-ged", "source_version": "26.1", "started_at": "2026-12-01T00:00:00+00:00",
                  "status": "success", "run_id": "a"},
                 {"source_id": "ucdp-ged-candidate", "source_version": "26.0.10", "started_at": "2026-12-15T00:00:00+00:00",
                  "status": "success", "run_id": "b"}]}), encoding="utf-8")
    return snap


@dataclass
class _Cfg:
    workspace: Path
    snapshot_dir: Path


def _manifest(run_id):
    m = Manifest(run_id=run_id, experiment="test", lab_model_version="lab-test-0.1")
    m.sources = [{"dataset": "x", "path": "p", "sha256": "0" * 64}]
    m.collection_date, m.processing = "2026-12-15", "test processing"
    m.software, m.assumptions, m.confidence_and_limitations = {"python": "3"}, ["a"], ["c"]
    return m


def test_lineage_takes_latest_ingestion_and_licence(tmp_path):
    up = evidence.upstream_sources(_snapshot(tmp_path), ["history.json"])
    assert len(up) == 1 and up[0]["licence"] == "CC BY 4.0" and up[0]["version"] == "26.0.10"


def test_full_run_finalise_verify_bundle_and_tamper_detection(tmp_path):
    snap = _snapshot(tmp_path)
    cfg = _Cfg(tmp_path / "ws", snap)
    run_ = Run.start(cfg.workspace, "test")
    (run_.folder / "REPORT.md").write_text("result", encoding="utf-8")
    m = _manifest(run_.run_id)
    evidence.finalise(cfg, run_, m, [snap / "history.json"], ("medium", "because"),
                      {"description": "1 country", "iso3": ["AAA"]})
    run_.close()

    archived = next((cfg.workspace / "evidence" / "inputs").rglob("history.json"))
    assert not os.access(archived, os.W_OK) or not (archived.stat().st_mode & stat.S_IWRITE)
    assert evidence.verify_run(run_.folder, cfg.workspace)["ok"]

    z = zipfile.ZipFile(evidence.bundle_run(run_.folder, cfg.workspace))
    assert "CITATION.txt" in z.namelist() and "Sundberg" in z.read("CITATION.txt").decode()

    (run_.folder / "REPORT.md").write_text("tampered", encoding="utf-8")
    rep = evidence.verify_run(run_.folder, cfg.workspace)
    assert not rep["ok"] and rep["changed_outputs"] == ["REPORT.md"]
    assert evidence.Registry(cfg.workspace).runs()[0][0] == run_.run_id


def test_manifest_rules():
    m = json.loads(json.dumps({"lab_model_version": "ew-1", "confidence": {"level": "certain"}}))
    problems = evidence.validate_manifest(m)
    assert any("lab-" in p for p in problems) and any("confidence" in p for p in problems)
    assert any("missing" in p for p in problems)


def _fc(**over):
    base = {"forecast_id": "f1", "iso3": "AFG", "probability": 0.9, "evaluation_status": "pending", "outcome": None,
            "forecast_date": "2026-12-15", "horizon_days": 30}
    base.update(over)
    return pd.DataFrame([base])


def test_resolution_is_allowed():
    r = compare_forecasts(_fc(), _fc(evaluation_status="resolved", outcome=1))
    assert r["integrity_ok"] and r["newly_resolved"] == 1


def test_rewritten_probability_is_flagged():
    r = compare_forecasts(_fc(), _fc(probability=0.2))
    assert not r["integrity_ok"] and r["altered"][0]["fields"] == ["probability"]


def test_deleted_forecast_is_flagged():
    r = compare_forecasts(_fc(), _fc().iloc[0:0])
    assert not r["integrity_ok"] and r["removed"] == ["f1"]


def test_changed_outcome_after_resolution_is_flagged():
    old = _fc(evaluation_status="resolved", outcome=1)
    r = compare_forecasts(old, _fc(evaluation_status="resolved", outcome=0))
    assert not r["integrity_ok"]
