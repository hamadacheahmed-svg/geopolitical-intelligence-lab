"""ArcGIS Pro through its own Python environment (arcgispro-py3), so arcpy runs with the
university licence without touching the lab's interpreter."""

from __future__ import annotations

import json
from pathlib import Path

from .base import EngineError, require_file, run_process

NAME = "ArcGIS Pro"


class ArcGISEngine:
    def __init__(self, cfg: dict, timeout: int = 900):
        self.python = require_file(cfg.get("python"), NAME)
        self.timeout = timeout

    def run_script(self, script: Path, workdir: Path, args: list[str] | None = None) -> dict:
        """Runs an arcpy script that prints one final line 'RESULT <json>'."""
        r = run_process(NAME, [str(self.python), "-I", str(script), *(args or [])], workdir, self.timeout)
        lines = [ln for ln in r.stdout.splitlines() if ln.startswith("RESULT ")]
        if r.returncode != 0 or not lines:
            raise EngineError(f"ArcGIS script failed (exit {r.returncode}):\n{r.tail()}")
        return json.loads(lines[-1][len("RESULT "):])

    def licence(self, workdir: Path) -> dict:
        script = workdir / "arcgis_licence.py"
        workdir.mkdir(parents=True, exist_ok=True)
        script.write_text(
            "import json, arcpy\n"
            "print('RESULT ' + json.dumps({'version': arcpy.GetInstallInfo()['Version'],"
            " 'product': arcpy.ProductInfo(), 'spatial_analyst': arcpy.CheckExtension('Spatial')}))\n",
            encoding="utf-8")
        return self.run_script(script, workdir)
