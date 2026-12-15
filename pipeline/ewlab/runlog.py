"""Records what happened to each source in a run, including failures."""

from __future__ import annotations

import traceback
import uuid
from contextlib import contextmanager
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone

from .http import NotFound, SourceUnavailable


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


class CredentialsMissing(RuntimeError):
    """The source needs credentials that have not been supplied."""


@dataclass
class SourceRun:
    source_id: str
    status: str = "running"  # success | partial | failed | needs_credentials | skipped
    started_at: str = field(default_factory=now_iso)
    finished_at: str | None = None
    source_version: str | None = None
    published_at: str | None = None  # the provider's release or last-update date
    rows_received: int = 0
    rows_valid: int = 0
    rows_rejected: int = 0
    duplicates_removed: int = 0
    rows_stored: int = 0
    coverage_start: str | None = None
    coverage_end: str | None = None
    message: str = ""
    urls: list[str] = field(default_factory=list)
    checksums: dict[str, str] = field(default_factory=dict)


class RunLog:
    def __init__(self) -> None:
        self.run_id = str(uuid.uuid4())
        self.started_at = now_iso()
        self.sources: dict[str, SourceRun] = {}

    @contextmanager
    def source(self, source_id: str):
        rec = SourceRun(source_id)
        self.sources[source_id] = rec
        try:
            yield rec
            if rec.status == "running":
                rec.status = "success"
        except CredentialsMissing as e:
            rec.status, rec.message = "needs_credentials", str(e)
        except (SourceUnavailable, NotFound) as e:
            rec.status, rec.message = "failed", str(e)
        except Exception as e:  # keep the run going; record the failure
            rec.status = "failed"
            rec.message = f"{type(e).__name__}: {e}\n" + traceback.format_exc(limit=3)
        finally:
            rec.finished_at = now_iso()
            print(f"[{source_id}] {rec.status} valid={rec.rows_valid} rejected={rec.rows_rejected} "
                  f"dupes={rec.duplicates_removed} {rec.message.splitlines()[0] if rec.message else ''}")

    def ok(self, source_id: str) -> bool:
        r = self.sources.get(source_id)
        return bool(r and r.status in ("success", "partial"))

    def as_records(self) -> list[dict]:
        return [{"run_id": self.run_id, **asdict(r)} for r in self.sources.values()]
