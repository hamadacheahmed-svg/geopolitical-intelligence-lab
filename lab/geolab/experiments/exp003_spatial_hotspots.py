"""EXP003: geospatial hot spots of recent UCDP events in ArcGIS Pro, plus a KML for Google Earth Pro.

Uses Optimized Hot Spot Analysis (Getis-Ord Gi*) on hexagon counts of events from the V2
snapshot (events-recent.json). Descriptive only: hot spots show where events cluster,
not where conflict will happen.
"""

from __future__ import annotations

import json
from pathlib import Path
from xml.sax.saxutils import escape

import pandas as pd

from .. import evidence, provenance
from ..config import LAB_DIR, REPO_DIR, Config
from ..engines.arcgis import ArcGISEngine
from ..runlog import Run
from ..sources.snapshot import Snapshot
from ..validation import validate_events

NAME = "exp003-spatial-hotspots"
MODEL_VERSION = "lab-hotspots-0.1.0"


def events_scope(ev: pd.DataFrame) -> dict:
    iso = sorted(ev["iso3"].unique())
    return {"description": f"Global; {len(iso)} countries with recorded events, "
                           f"{ev['date_start'].min()} to {ev['date_start'].max()}",
            "unit": "event point", "iso3_count": len(iso), "iso3": iso,
            "bbox_wgs84": [float(ev["longitude"].min()), float(ev["latitude"].min()),
                           float(ev["longitude"].max()), float(ev["latitude"].max())],
            "period": [str(ev["date_start"].min()), str(ev["date_start"].max())]}


def write_kml(hot: pd.DataFrame, path: Path) -> None:
    marks = []
    for r in hot.itertuples():
        conf = {3: "99%", 2: "95%"}.get(int(r.gi_bin), "")
        marks.append(f"<Placemark><name>Hot spot ({conf})</name><description>{escape(str(r.events))} events in hexagon"
                     f"</description><Point><coordinates>{r.lon},{r.lat},0</coordinates></Point></Placemark>")
    path.write_text('<?xml version="1.0" encoding="UTF-8"?>\n<kml xmlns="http://www.opengis.net/kml/2.2">'
                    "<Document><name>Lab hot spots (experimental)</name>" + "".join(marks) + "</Document></kml>\n",
                    encoding="utf-8")


def run(cfg: Config) -> Path:
    run_ = Run.start(cfg.workspace, "exp003")
    snap = Snapshot(cfg.snapshot_dir)
    m = provenance.Manifest(run_id=run_.run_id, experiment=NAME, lab_model_version=MODEL_VERSION)
    try:
        ev = snap.events()
        rep = validate_events(ev)
        run_.step("validate events", "ok" if rep.ok else "failed", **rep.as_dict())
        rep.raise_if_failed()
        cols = ["id", "iso3", "type_of_violence", "date_start", "best", "latitude", "longitude"]
        ev[cols].to_csv(run_.folder / "events.csv", index=False)
        eng = ArcGISEngine(cfg.engine("arcgis"), cfg.timeout)
        result = eng.run_script(LAB_DIR / "scripts" / "arcgis" / "hotspots.py", run_.folder,
                                [str(run_.folder / "events.csv"), str(run_.folder)])
        run_.step("arcgis hot spot analysis", "ok", **result)
        hot = pd.read_csv(run_.folder / "hot_bins.csv")
        write_kml(hot, run_.folder / "hot_spots.kml")

        meta = snap.meta()
        m.sources = [snap.source_record("events-recent.json")]
        m.collection_date = f"V2 snapshot generated {meta.get('generated_at')}; events {ev['date_start'].min()} to {ev['date_start'].max()}"
        m.processing = ("UCDP GED / GED Candidate events -> points (WGS84) -> World Cylindrical Equal Area -> "
                        "ArcGIS Optimized Hot Spot Analysis (Getis-Ord Gi*, hexagon aggregation, FDR correction).")
        m.software = {**provenance.python_versions(["pandas"]), "ArcGIS Pro": result["arcgis_version"],
                      "arcgis_licence": result["licence"]}
        m.geographic_scope = f"Global; {ev['iso3'].nunique()} countries with events"
        m.assumptions = ["Event coordinates are accurate to the precision UCDP reports (where_prec varies).",
                         "Hexagon size is chosen automatically by ArcGIS from the data.",
                         "All violence types and all events weigh equally (counts, not fatalities)."]
        m.confidence_and_limitations = ["Descriptive clustering only; not a forecast.",
                                        "Recent events are partly provisional (GED Candidate).",
                                        "Imprecise locations (country or region centroids) can create artificial hot spots."]
        m.results = result
        m.git_commit = provenance.git_commit(cfg.engine("git").get("executable"), REPO_DIR)
        (run_.folder / "REPORT.md").write_text(
            f"# EXP003 spatial hot spots — {run_.run_id}\n\n**Status:** {m.status}\n\n```json\n"
            f"{json.dumps(result, indent=2)}\n```\n\nOpen `hot_spots.kml` in Google Earth Pro, or "
            "`hotspots.gdb` in ArcGIS Pro / QGIS.\n", encoding="utf-8")
        evidence.finalise(cfg, run_, m, [snap.folder / "events-recent.json", snap.folder / "meta.json"],
                          ("medium", "Standard Gi* method with FDR correction on validated coordinates; results are "
                                     "sensitive to automatic hexagon size and imprecise event locations."),
                          events_scope(ev))
        run_.step("finish", "ok")
    except Exception as exc:
        run_.fail("exp003", exc)
        (run_.folder / "FAILED.txt").write_text(f"{type(exc).__name__}: {exc}\n", encoding="utf-8")
        raise
    finally:
        run_.close()
    return run_.folder
