"""Stata in batch mode: StataBE-64.exe /e do <file>.do  ->  <file>.log in the working folder.

Stata's exit code is 0 even when the do-file fails, so the log is checked for an error
return code line such as 'r(198);'.
"""

from __future__ import annotations

import re
import shutil
from pathlib import Path

from .base import EngineError, require_file, run_process

NAME = "Stata"
_ERR = re.compile(r"^r\((\d+)\);\s*$", re.MULTILINE)


class StataEngine:
    def __init__(self, cfg: dict, timeout: int = 900):
        self.exe = require_file(cfg.get("executable"), NAME)
        self.timeout = timeout

    def run_do(self, do_file: Path, workdir: Path) -> str:
        workdir.mkdir(parents=True, exist_ok=True)
        if do_file.parent.resolve() != workdir.resolve():
            shutil.copy2(do_file, workdir / do_file.name)
        r = run_process(NAME, [str(self.exe), "/e", "do", do_file.name], workdir, self.timeout)
        log = workdir / (do_file.stem + ".log")
        if not log.exists():
            raise EngineError(f"Stata produced no log (exit {r.returncode}). Licence or launch problem?\n{r.tail()}")
        text = log.read_text(encoding="utf-8", errors="replace")
        m = _ERR.search(text)
        if m:
            raise EngineError(f"Stata error r({m.group(1)}). Log tail:\n" + "\n".join(text.splitlines()[-25:]))
        return text

    def version(self, workdir: Path) -> str:
        do = workdir / "version_check.do"
        workdir.mkdir(parents=True, exist_ok=True)
        do.write_text('display "VERSION " c(stata_version) " " c(edition_real)\n', encoding="ascii")
        text = self.run_do(do, workdir)
        m = re.search(r"^VERSION (.+)$", text, re.MULTILINE)
        return m.group(1).strip() if m else "unknown"
