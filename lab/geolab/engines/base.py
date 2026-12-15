"""Common engine plumbing: each engine runs as a separate process with a timeout and its own folder."""

from __future__ import annotations

import os
import subprocess
import time
from dataclasses import dataclass
from pathlib import Path


class EngineUnavailable(RuntimeError):
    """The engine is not installed, not licensed or not running. Tests skip on this."""


class EngineError(RuntimeError):
    """The engine ran but reported an error."""


@dataclass
class EngineResult:
    engine: str
    returncode: int
    stdout: str
    stderr: str
    seconds: float
    workdir: Path

    def tail(self, n: int = 40) -> str:
        return "\n".join((self.stdout + "\n" + self.stderr).strip().splitlines()[-n:])


def require_file(path: str | None, engine: str) -> Path:
    if not path:
        raise EngineUnavailable(f"{engine}: no path configured in lab/config.toml")
    p = Path(path)
    if not p.exists():
        raise EngineUnavailable(f"{engine}: {p} not found (launch it once from AppsAnywhere?)")
    return p


def run_process(engine: str, args: list[str], workdir: Path, timeout: int,
                env_extra: dict[str, str] | None = None) -> EngineResult:
    workdir.mkdir(parents=True, exist_ok=True)
    env = os.environ.copy()
    env.update(env_extra or {})
    # Keep Python engines isolated from the lab's own interpreter settings.
    for var in ("PYTHONPATH", "PYTHONHOME", "CONDA_PREFIX"):
        env.pop(var, None)
    start = time.monotonic()
    try:
        proc = subprocess.run(args, cwd=workdir, capture_output=True, timeout=timeout, env=env,
                              encoding="utf-8", errors="replace")
    except subprocess.TimeoutExpired as exc:
        raise EngineError(f"{engine}: timed out after {timeout}s") from exc
    except OSError as exc:
        raise EngineUnavailable(f"{engine}: could not start ({exc})") from exc
    return EngineResult(engine, proc.returncode, proc.stdout or "", proc.stderr or "",
                        round(time.monotonic() - start, 2), workdir)
