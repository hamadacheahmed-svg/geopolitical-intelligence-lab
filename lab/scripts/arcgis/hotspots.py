"""ArcGIS Pro (arcpy) side of EXP003. Runs inside arcgispro-py3, never the lab's Python.

Usage: python hotspots.py <events.csv> <output folder>
Writes <output>/hotspots.gdb and hot_bins.csv, prints 'RESULT <json>' as the last line.
"""

import csv
import json
import os
import sys

import arcpy

events_csv, out_dir = sys.argv[1], os.path.abspath(sys.argv[2])
arcpy.env.overwriteOutput = True
gdb = os.path.join(out_dir, "hotspots.gdb")
if not arcpy.Exists(gdb):
    arcpy.management.CreateFileGDB(out_dir, "hotspots.gdb")
arcpy.env.workspace = gdb

wgs84 = arcpy.SpatialReference(4326)
equal_area = arcpy.SpatialReference(54034)  # World Cylindrical Equal Area: distances/areas for hot spot bins

arcpy.management.XYTableToPoint(events_csv, "events_wgs84", "longitude", "latitude", coordinate_system=wgs84)
arcpy.management.Project("events_wgs84", "events_ea", equal_area)
n_events = int(arcpy.management.GetCount("events_ea")[0])

arcpy.stats.OptimizedHotSpotAnalysis(
    "events_ea", "hot_bins", Incident_Data_Aggregation_Method="COUNT_INCIDENTS_WITHIN_HEXAGON_POLYGONS")

fields = [f.name for f in arcpy.ListFields("hot_bins")]
bin_field = "Gi_Bin" if "Gi_Bin" in fields else next(f for f in fields if f.lower().endswith("gi_bin"))
count_field = "JOIN_COUNT" if "JOIN_COUNT" in fields else ("Join_Count" if "Join_Count" in fields else None)

hot = 0
cold = 0
rows = []
with arcpy.da.SearchCursor("hot_bins", [bin_field, "SHAPE@"] + ([count_field] if count_field else []),
                           spatial_reference=wgs84) as cur:
    for r in cur:
        if r[0] >= 2:
            hot += 1
            c = r[1].centroid
            rows.append({"gi_bin": r[0], "lon": round(c.X, 5), "lat": round(c.Y, 5),
                         "events": r[2] if count_field else None})
        elif r[0] <= -2:
            cold += 1

with open(os.path.join(out_dir, "hot_bins.csv"), "w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, fieldnames=["gi_bin", "lon", "lat", "events"])
    w.writeheader()
    w.writerows(rows)

print("RESULT " + json.dumps({
    "arcgis_version": arcpy.GetInstallInfo()["Version"], "licence": arcpy.ProductInfo(),
    "events": n_events, "bins_total": int(arcpy.management.GetCount("hot_bins")[0]),
    "hot_bins_95pct_plus": hot, "cold_bins_95pct_plus": cold, "gi_bin_field": bin_field,
    "projection": equal_area.name,
}))
