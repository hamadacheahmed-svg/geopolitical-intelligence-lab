# How each application contributes to the lab

**Phase 5, deliverable 7** · 15 December 2026 · applies to the `lab/` folder on `main`

This guide explains what each university application does in the Geopolitical Intelligence Lab, why it is there, how it is connected and where its limits are. Status was checked by running each application (Phases 1–4), not just by seeing it listed in AppsAnywhere.

**The core idea.** Version 2 (the live site and its Monday pipeline) makes the forecasts. The lab never changes them. Its job is to test them independently, with different software and different methods, and to keep an evidence trail that would stand up in academic work. Most applications are therefore used as **independent second opinions**, not as extra forecasting machinery.

## 1. Summary

| Application | Role | Connected how | Used in | Status |
|---|---|---|---|---|
| **Python** (Anaconda, `geolab` env) | Orchestration: runs everything, scoring, statistics, evidence | Native | All | Automated, weekly on GitHub |
| **R 4.4.2** | Independent re-estimation and scoring cross-check | `Rscript --vanilla` batch | EXP001, EXP002 | Automated (laptop and GitHub) |
| **Stata 19.5 BE** | Independent re-estimation | Batch mode (`/e do`) | EXP001 | Automated, laptop only |
| **SPSS 31** | Independent re-estimation | SPSS's own Python (`import spss`) | EXP001 | Automated, laptop only |
| **ArcGIS Pro 3.7** | Spatial analysis: conflict hot spots | `arcpy` in ArcGIS's Python | EXP003 | Automated, laptop only |
| **Neo4j** | Graph database of conflict actors | Local HTTP API (localhost only) | EXP004 | Automated, laptop only, Neo4j must be running |
| **Gephi 0.10** | Visual network exploration | File export (GEXF) | EXP004 | Manual: open the file |
| **Google Earth Pro** | Visual check of event locations | File export (KML) | EXP003 | Manual: open the file |
| **Supabase** (V2 database) | Source of published forecasts | Read-only key, GET requests only | EXP002, EXP005, archive | Automated |
| **Git / GitHub** | Version record; weekly cloud automation | Git; GitHub Actions | Provenance, QC | Automated |
| JupyterLab, RStudio | Interactive exploration of lab outputs | Not connected; open the files | — | Optional |
| NVivo, VOSviewer, Mendeley | Literature and qualitative work | Not connected | Your written research | Outside the lab |
| Power BI | Dashboards | Not connected (the website already does this) | — | Not used |
| QGIS | — | Not installed on the laptop | — | Not used |
| Refinitiv / LSEG | Economic and market data | **Blocked in code** until the Library confirms the licence | — | Excluded |

## 2. Each application in detail

### Python: the orchestrator
- **Does:** loads Version 2's public snapshot and Supabase records, validates them, builds the country-month panel, runs the reference models, and computes every score (Brier, log loss, AUC, calibration, clustered significance tests). It also launches the other applications, collects their results and writes each run's evidence manifest.
- **Why Python:** Version 2 is written in Python with pinned package versions. The `geolab` environment uses the same versions, so differences cannot come from mismatched software.
- **Limit:** a single implementation can be wrong in ways its own tests miss. That is why R, Stata and SPSS check its key numbers.

### R: second implementation of the statistics
- **Does:**
  - Fits the same logistic regression as Python (EXP001).
  - Re-computes the forecast scores with two published R packages, `verification` and `scoringRules` (EXP002).
- **Evidence:**
  - Coefficients agree with Python to 1.1 × 10⁻⁸.
  - Scores agree to 1.9 × 10⁻¹¹.
- **Why it matters:** an examiner or reviewer can see that the headline scores do not depend on one programmer's code.

### Stata and SPSS: third and fourth implementations
- **Do:** fit the same regression on the same frozen dataset, in batch mode, with no clicking.
- **Evidence:** all four packages agree, so EXP001 is labelled `validated`. This validates only the *computation*, not the forecast's accuracy.
- **Practical notes:**
  - Stata takes about 80 seconds to start under AppsAnywhere.
  - Stata always reports success to Windows, so the lab reads its log for errors instead.
- **Limit:** these are the packages the university licenses, so they matter for coursework that requires Stata or SPSS output. They add nothing the forecasts need beyond verification.

### ArcGIS Pro: where conflict concentrates
- **Does:** turns UCDP events into points and projects them to an equal-area map. It then runs **Optimized Hot Spot Analysis** (Getis-Ord Gi*) on hexagons and lists statistically significant clusters (EXP003).
- **Evidence:** 6,156 recent events fall in 306 hexagons, giving 16 hot spots at 95% confidence or more and no cold spots.
- **Limit:** hot spots describe where events *were*, not where they will be. Results depend on the hexagon size and on UCDP's location precision.
- **Licence:** University site licence. Paid research use is not allowed (Phase 1 audit).

### Neo4j and Gephi: who fights whom
- **Do:** EXP004 builds a network of conflict actors (UCDP sides and dyads): 275 actors, 293 links and 36 separate groups. Neo4j stores it for queries, such as "which actors connect two conflicts?". Gephi gets the same network as a file for visual layout.
- **Limit:** this is the least mature part of the lab (confidence *low*). Links record that two actors fought, not alliances, strength or direction. Treat it as an exploration tool.

### Supabase: read-only source
- The lab uses only the **publishable** key. The code refuses the secret key and allows only reading listed tables.
- Each week the lab keeps a checksummed copy of every forecast. It also checks that no published forecast was changed or deleted afterwards. This is your independent audit trail that the forecast record is honest.

### Git and GitHub Actions: the record and the automation
- Every run's manifest records the exact code version (Git commit).
- Every Monday after the production pipeline, GitHub runs the parts of the quality check that need no laptop. Results are saved to the separate `lab-qc` branch (Phase 4, section 5).

## 3. Applications deliberately not integrated, and why

- **Refinitiv/LSEG:** no confirmed licence, and the data probably cannot be redistributed on a public site. The lab stops if a Refinitiv setting is added. Next step: ask the University Library in writing.
- **NVivo, VOSviewer, Mendeley:** these support your literature review and qualitative analysis. They are valuable for the dissertation, but they produce nothing the forecasting checks can use.
- **Power BI:** the public website already provides dashboards. A second one adds maintenance, not insight.
- **QGIS:** not on the laptop. ArcGIS Pro covers the need.

## 4. What this means for academic use

- Cite a lab result together with its **run bundle** (`python -m geolab bundle <run id>`). The bundle contains the inputs, outputs, manifest and a `CITATION.txt` for the upstream datasets.
- Report each model with its **release-gate label**: `provisional`, `historically validated` or `prospectively supported`. None of these means "confirmed".
- Cross-package agreement (EXP001) shows that a computation is right. It does **not** show that a forecast is right.
