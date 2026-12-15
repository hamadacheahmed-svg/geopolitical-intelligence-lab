"""Provenance: checksums, software versions and the manifest written beside every output.

Every manifest carries the seven fields required for the lab (Phase 3):
sources/datasets, collection date, processing method, model/software versions,
geographic scope, assumptions, and confidence and limitations.
"""

from __future__ import annotations

import hashlib
import json
import platform
import subprocess
import sys
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path

REQUIRED_FIELDS = (
    "sources",
    "collection_date",
    "processing",
    "software",
    "geographic_scope",
    "assumptions",
    "confidence_and_limitations",
)
STATUSES = ("experimental", "validated", "failed")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def git_commit(git_exe: str | None, repo: Path) -> str | None:
    if not git_exe:
        return None
    try:
        out = subprocess.run([git_exe, "-C", str(repo), "rev-parse", "HEAD"], capture_output=True,
                             text=True, timeout=30)
        dirty = subprocess.run([git_exe, "-C", str(repo), "status", "--porcelain", "--", "data", "lab"],
                               capture_output=True, text=True, timeout=30)
        commit = out.stdout.strip() or None
        if commit and dirty.stdout.strip():
            commit += "+uncommitted-changes"
        return commit
    except (OSError, subprocess.SubprocessError):
        return None


def python_versions(packages: list[str]) -> dict[str, str]:
    from importlib import metadata

    versions = {"python": platform.python_version(), "python_executable": sys.executable}
    for p in packages:
        try:
            versions[p] = metadata.version(p)
        except metadata.PackageNotFoundError:
            versions[p] = "not installed"
    return versions


@dataclass
class Manifest:
    run_id: str
    experiment: str
    lab_model_version: str
    sources: list[dict] = field(default_factory=list)
    collection_date: str = ""
    processing: str = ""
    software: dict = field(default_factory=dict)
    geographic_scope: str | dict = ""
    assumptions: list[str] = field(default_factory=list)
    confidence_and_limitations: list[str] = field(default_factory=list)
    status: str = "experimental"
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat(timespec="seconds"))
    git_commit: str | None = None
    results: dict = field(default_factory=dict)
    # Phase 3 (schema version 2): filled in by evidence.finalise()
    schema_version: str = "1"
    confidence: dict = field(default_factory=dict)
    upstream_sources: list[dict] = field(default_factory=list)
    inputs_archive: list[dict] = field(default_factory=list)
    outputs: list[dict] = field(default_factory=list)

    def missing_fields(self) -> list[str]:
        d = asdict(self)
        return [f for f in REQUIRED_FIELDS if not d.get(f)]

    def write(self, folder: Path) -> Path:
        missing = self.missing_fields()
        if missing:
            raise ValueError(f"Manifest is missing required provenance fields: {', '.join(missing)}")
        if self.status not in STATUSES:
            raise ValueError(f"Unknown status {self.status!r}")
        if not self.lab_model_version.startswith("lab-"):
            raise ValueError("Lab model versions must start with 'lab-' so they cannot be confused with production.")
        path = folder / "manifest.json"
        path.write_text(json.dumps(asdict(self), indent=2, default=str), encoding="utf-8")
        return path
