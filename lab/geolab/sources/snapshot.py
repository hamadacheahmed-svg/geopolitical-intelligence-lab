"""Read Version 2's public snapshot (data/early-warning/). Read-only: files are opened for reading only."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from ..provenance import sha256_file

FILES = ("meta.json", "forecasts.json", "history.json", "evaluation.json", "events-recent.json")


@dataclass
class Snapshot:
    folder: Path

    def _load(self, name: str):
        with open(self.folder / name, encoding="utf-8") as fh:
            return json.load(fh)

    def source_record(self, name: str) -> dict:
        path = self.folder / name
        return {"dataset": f"Version 2 public snapshot: {name}", "path": str(path), "sha256": sha256_file(path)}

    def meta(self) -> dict:
        return self._load("meta.json")

    def forecasts(self) -> pd.DataFrame:
        """One row per country x horizon, as published."""
        doc = self._load("forecasts.json")
        rows = []
        for c in doc["countries"]:
            for horizon, f in c.get("forecasts", {}).items():
                rows.append({"iso3": c["iso3"], "name": c.get("name"), "region": (c.get("region") or "").strip(),
                             "horizon_days": int(horizon), "probability": f.get("p"), "p10": f.get("p10"),
                             "p90": f.get("p90"), "window_end": f.get("window_end"), "model": f.get("model"),
                             "data_cutoff": doc["data_cutoff"], "model_version": doc["model_version"]})
        return pd.DataFrame(rows)

    def history_panel(self, complete_universe: bool = True) -> pd.DataFrame:
        """Country-month UCDP GED counts: iso3, month, sb_n, sb_f, ns_n, os_n.

        V2 writes history.json only for countries with at least one GED event in the window
        (pipeline/ewlab/publish.py). With complete_universe=True, every other country in
        forecasts.json is added with zero counts, because GED is a global census of events:
        absence from it means no recorded event. Without this, the panel would be selected on
        the outcome and base rates would be badly inflated.
        """
        doc = self._load("history.json")
        months = pd.PeriodIndex(doc["months"], freq="M")
        series_map = dict(doc["countries"])
        if complete_universe:
            keys = list(next(iter(series_map.values())).keys())
            for c in self._load("forecasts.json")["countries"]:
                series_map.setdefault(c["iso3"], {k: [0] * len(months) for k in keys})
        frames = []
        for iso3, series in series_map.items():
            df = pd.DataFrame({k: v for k, v in series.items()}, index=months[: len(next(iter(series.values())))])
            df["iso3"] = iso3
            frames.append(df.rename_axis("month").reset_index())
        panel = pd.concat(frames, ignore_index=True)
        return panel[["iso3", "month"] + [c for c in panel.columns if c not in ("iso3", "month")]]

    def evaluation(self) -> dict:
        return self._load("evaluation.json")

    def events(self) -> pd.DataFrame:
        return pd.DataFrame(self._load("events-recent.json"))
