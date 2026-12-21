"""Provenance records: where every historical file came from and exactly which bytes were used.

One JSON line per retrieved file, appended to a manifest. A later run can prove it used the same
input by comparing checksums (:func:`verify`). Records are never edited; a new version of a
source gets a new line.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path


@dataclass
class Record:
    source_id: str
    url: str
    sha256: str
    bytes: int
    retrieved_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat(timespec="seconds"))
    version: str | None = None          # the owner's version label, if any
    last_modified: str | None = None    # from the server, when given
    licence: str | None = None          # licence name as recorded in sources.json
    parser: str | None = None           # module.function that read the file
    rows: int | None = None
    notes: str = ""


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def append(manifest: Path, rec: Record) -> None:
    manifest = Path(manifest)
    manifest.parent.mkdir(parents=True, exist_ok=True)
    with manifest.open("a", encoding="utf-8") as f:
        f.write(json.dumps(asdict(rec), sort_keys=True) + "\n")


def read(manifest: Path) -> list[dict]:
    p = Path(manifest)
    if not p.exists():
        return []
    return [json.loads(line) for line in p.read_text(encoding="utf-8").splitlines() if line.strip()]


def verify(manifest: Path, files: dict[str, Path]) -> list[str]:
    """Compare files on disk with the newest manifest entry for each source id.
    Returns a list of mismatches (empty = all inputs identical)."""
    latest = {}
    for r in read(manifest):
        latest[r["source_id"]] = r
    out = []
    for sid, path in files.items():
        if sid not in latest:
            out.append(f"{sid}: no provenance record")
        elif sha256_file(path) != latest[sid]["sha256"]:
            out.append(f"{sid}: checksum differs from the record of {latest[sid]['retrieved_at']}")
    return out
