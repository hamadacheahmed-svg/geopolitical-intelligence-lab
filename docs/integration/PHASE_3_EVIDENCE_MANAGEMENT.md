# Phase 3: Data and evidence management

**Date:** 15 December 2026 · **Branch:** `v3-local-lab` · **Environment:** `geolab` (Python 3.12)
**Production untouched:** the lab only reads Supabase (publishable key, SELECT-only grants) and the committed snapshot. No production table, workflow or historical forecast was changed.

## 1. What every lab output now carries

Each run folder has a `manifest.json` (schema version 2). A run cannot finish without one that passes validation.

| Requirement | Manifest field | Example (EXP001) |
|---|---|---|
| Source and dataset identification | `sources` (files used, with SHA-256) and `upstream_sources` (original dataset, provider, **version**, licence, Harvard citation) | `ucdp-ged`, version "GED 26.1 + Candidate 26.0.10", CC BY 4.0, Sundberg and Melander (2013) |
| Collection date | `collection_date`, plus `retrieved_at` per upstream source | snapshot generated 2026-12-15 17:34 UTC; UCDP retrieved 2026-12-15 17:31 UTC |
| Processing methodology | `processing` | panel construction, target, estimator |
| Model or software version | `lab_model_version` (always `lab-…`), `software` (every package and engine version), `git_commit` | `lab-logit-xeng-0.1.0`; Python, statsmodels, R 4.4.2, Stata 19.5 BE, SPSS 31 |
| Geographic scope | `geographic_scope`: description, unit, ISO3 list, period (and bounding box for spatial work) | 217 countries, country-months 2012-10 to 2026-09 |
| Analytical assumptions | `assumptions` | zero counts for countries absent from `history.json` |
| Confidence and limitations | `confidence` {level: low / medium / high, rationale} and `confidence_and_limitations` | high: four engines agree within 1.1 × 10⁻⁸ |

Rules enforced in code: a lab model version must start with `lab-`; a `validated` result cannot carry low confidence; every input file must have a checksum; every upstream source must have a licence and a citation.

Current confidence levels: EXP001 **high** (numerical agreement only), EXP002 **medium**, EXP003 **medium**, EXP004 **low**.

## 2. Evidence store (`lab/workspace/evidence/`, never uploaded)

| Component | What it does |
|---|---|
| `inputs/<sha256>/<file>` | Every input file is copied once, read-only, named by its checksum. The exact bytes behind any result can be recovered even after the V2 snapshot changes. |
| Output checksums | Every file a run produces is listed in the manifest with its SHA-256 (logs and ArcGIS geodatabase internals excepted). |
| `registry.sqlite` | Local index of runs, lab model versions, inputs, outputs and upstream dataset versions. |
| `bundles/<run>.zip` | One file per run for academic evidence: outputs, archived inputs, `CITATION.txt` (Harvard citations and licences) and a verification report. |
| `forecast-archive/` | Read-only copies of V2's `ew_forecasts`, `ew_evaluations` and `ew_model_versions`, one checksummed file per pull. |

## 3. Preserving historical forecast records

`python -m geolab archive-forecasts` copies V2's forecast tables (read-only) and compares the new copy with the previous one. Once a forecast is issued, only its resolution may change (`evaluation_status`, `outcome`, `resolved_at`). The command flags:

- a forecast that disappears,
- any change to an issued forecast's probability, interval, dates, target, model or version,
- an outcome that changes after resolution, or a resolution that goes backwards.

First two pulls today: 651 forecasts, 3 evaluations, 1 model version; **integrity OK** (no changes). Run it weekly after the Monday pipeline: it builds an independent audit trail showing that forecast history has not been rewritten.

## 4. New commands

```
python -m geolab runs                  # list registered runs
python -m geolab verify all            # re-check every run against its manifest
python -m geolab bundle <run id>       # zip a run with inputs and citations
python -m geolab sources               # upstream datasets, versions, licences, citations
python -m geolab archive-forecasts     # read-only copy of V2 forecasts + integrity check
```

## 5. Test evidence

- `python -m pytest --engines` (geolab environment): **42 passed**, including the new evidence tests. These cover tamper detection (an edited report is caught), read-only input archive, licence/citation lineage, and the four forecast-integrity cases (a resolution is allowed; a rewritten probability, a deleted forecast and a changed outcome are flagged).
- All four experiments re-run under schema 2; `geolab verify all` → **4/4 OK**.
- Bundle produced for EXP001 with `CITATION.txt`.

## 6. Limitations

- Lineage is mapped per snapshot file, so it is deliberately conservative. EXP001 lists World Bank and V-Dem because it reads `forecasts.json` (for the country list), even though it uses no World Bank or V-Dem values.
- Runs made before Phase 3 (earlier today) have schema-1 manifests and are not in the registry. Treat them as superseded.
- The forecast archive only detects changes between pulls. A change made and reversed between two pulls would not be seen, so pull at least weekly.
- `CITATION.txt` reproduces V2's catalogue citations. They still need checking against each provider's current recommended citation before use in submitted work.
