"""SPSS Statistics through its bundled Python 3 ('import spss' starts the SPSS backend headless).

The lab writes a small Python driver that submits SPSS syntax; spss.Submit raises
spss.SpssError on a syntax or licence error, which becomes a non-zero exit code here.
"""

from __future__ import annotations

import re
from pathlib import Path

from .base import EngineError, require_file, run_process

NAME = "SPSS"

_DRIVER = r'''
import sys, spss
syntax = open(sys.argv[1], encoding="utf-8").read()
try:
    spss.Submit(syntax)
except spss.SpssError as exc:
    print("SPSS_ERROR", exc, spss.GetLastErrorLevel(), spss.GetLastErrorMessage())
    sys.exit(3)
print("SPSS_OK")
'''


class SPSSEngine:
    def __init__(self, cfg: dict, timeout: int = 900):
        self.python = require_file(cfg.get("python"), NAME)
        self.timeout = timeout

    def run_syntax(self, syntax: str, workdir: Path):
        workdir.mkdir(parents=True, exist_ok=True)
        sps = workdir / "job.sps"
        sps.write_text(syntax, encoding="utf-8")
        driver = workdir / "spss_driver.py"
        driver.write_text(_DRIVER, encoding="utf-8")
        r = run_process(NAME, [str(self.python), "-I", str(driver), str(sps)], workdir, self.timeout)
        if r.returncode != 0 or "SPSS_OK" not in r.stdout:
            raise EngineError(f"SPSS failed (exit {r.returncode}):\n{r.tail()}")
        return r

    def version(self, workdir: Path) -> str:
        r = self.run_syntax("SHOW VERSION.\n", workdir)
        m = re.search(r"STATS\.EXE\s*\|\s*([\d.]+)", r.stdout)
        return m.group(1) if m else "unknown"
