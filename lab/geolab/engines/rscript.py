"""R through Rscript.exe (base R only; no packages are installed by the lab)."""

from __future__ import annotations

import re
from pathlib import Path

from .base import EngineError, require_file, run_process

NAME = "R"


class REngine:
    def __init__(self, cfg: dict, timeout: int = 900):
        self.exe = require_file(cfg.get("rscript"), NAME)
        self.timeout = timeout

    def version(self) -> str:
        r = run_process(NAME, [str(self.exe), "--version"], Path.cwd(), 60)
        m = re.search(r"version (\d+\.\d+\.\d+)", r.stdout + r.stderr)
        return m.group(1) if m else "unknown"

    def run_script(self, script: Path, workdir: Path, args: list[str] | None = None):
        r = run_process(NAME, [str(self.exe), "--vanilla", str(script), *(args or [])], workdir, self.timeout)
        if r.returncode != 0:
            raise EngineError(f"R failed (exit {r.returncode}):\n{r.tail()}")
        return r
