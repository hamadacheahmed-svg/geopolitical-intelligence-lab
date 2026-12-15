"""Run folders, structured logging and error capture."""

from __future__ import annotations

import json
import logging
import secrets
import traceback
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path


def new_run_id(experiment: str) -> str:
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    return f"{stamp}-{experiment}-{secrets.token_hex(3)}"


@dataclass
class Run:
    run_id: str
    folder: Path
    log: logging.Logger
    events: list[dict] = field(default_factory=list)

    @classmethod
    def start(cls, workspace: Path, experiment: str) -> "Run":
        run_id = new_run_id(experiment)
        folder = workspace / "runs" / run_id
        folder.mkdir(parents=True, exist_ok=False)  # never reuse a run folder
        (workspace / "logs").mkdir(parents=True, exist_ok=True)
        log = logging.getLogger(f"geolab.{run_id}")
        log.setLevel(logging.INFO)
        log.propagate = False
        fmt = logging.Formatter("%(asctime)s %(levelname)s %(message)s")
        for handler in (logging.FileHandler(folder / "run.log", encoding="utf-8"),
                        logging.FileHandler(workspace / "logs" / "lab.log", encoding="utf-8"),
                        logging.StreamHandler()):
            handler.setFormatter(fmt)
            log.addHandler(handler)
        log.info("run %s started", run_id)
        return cls(run_id=run_id, folder=folder, log=log)

    def step(self, _step: str, _status: str, /, **detail) -> None:
        event = {"step": _step, "status": _status,
                 "at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "detail": detail}
        self.events.append(event)
        (self.log.error if _status == "failed" else self.log.info)("%s: %s %s", _step, _status,
                                                                     json.dumps(detail, default=str)[:500])

    def fail(self, name: str, exc: BaseException) -> None:
        self.step(name, "failed", error=f"{type(exc).__name__}: {exc}",
                  traceback=traceback.format_exc(limit=5))

    def close(self) -> None:
        (self.folder / "steps.json").write_text(json.dumps(self.events, indent=2, default=str), encoding="utf-8")
        for h in list(self.log.handlers):
            h.close()
            self.log.removeHandler(h)
