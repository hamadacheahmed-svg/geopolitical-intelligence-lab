# Phase 2: first increment — test report

**Date:** 15 December 2026 · **Branch:** `v3-local-lab` · **Interpreter:** Anaconda base, Python 3.13.9 (nothing installed)
**Version 2 untouched:** no file under `pipeline/`, `.github/`, `supabase/`, `web/` or `data/` was changed. No write was made to Supabase.

## 1. Each integration tested on its own

| Component | Test | Result |
|---|---|---|
| R 4.4.2 | `geolab doctor`; logit on synthetic data vs Python | Pass |
| Stata 19.5 BE | batch do-file; logit vs Python | Pass (≈80 s per launch, mostly start-up and licence check) |
| SPSS 31 | syntax through bundled Python; OMS capture; logit vs Python | Pass |
| ArcGIS Pro 3.7 | `arcpy` licence check (Advanced); hot spot analysis | Pass |
| Supabase, read-only | publishable key; `GET` only; table allow-list; refuses secret and `service_role` keys | Pass |
| Supabase, database side | `information_schema.role_table_grants`: roles `anon` and `authenticated` hold **SELECT only** on all 16 `ew_*` tables/views | Confirmed (read-only query) |
| Neo4j | HTTP query adapter tested against a simulated server; localhost-only rule | Pass. **Live test skipped**: no local database yet |
| Gephi | GEXF file written by networkx | Pass (file produced; opening in Gephi is manual) |

Automated tests: `python -m pytest --engines` → **34 passed, 1 skipped** (the live Neo4j test) in 101 s.

## 2. Experiments run end to end

### EXP001: same model, four statistical packages
Pooled logit, any state-based event next month on three conflict-history features, 33,201 country-months (217 countries).

| Comparison with Python | Largest coefficient difference | Largest standard-error difference |
|---|---|---|
| R, Stata, SPSS | 1.1 × 10⁻⁸ | 3.1 × 10⁻⁷ |

All engines agree far inside the tolerance (10⁻⁴ / 10⁻³), so the lab's estimation layer is numerically sound. This says nothing about forecasting skill.

### EXP002: independent evaluation of V2
- **Published forecasts:** 651 rows valid. The snapshot and Supabase are identical (651/651 rows, max difference 0, same cutoff).
- **Warning found:** 5 forecasts lie outside their own 10th–90th percentile interval. Probably an artefact of how V2's bootstrap interval is built; worth a look, not an error.
- **Prospective scoring:** 0 resolved forecasts so far. The first 30-day window (November 2026) can be scored once V2 records outcomes.
- **Historical out-of-sample, 30-day target, test years 2014–2026 (mean yearly Brier, lower is better):**

| Model | Brier |
|---|---|
| V2 XGBoost (19 features) | 0.0244 |
| V2 logit (19 features) | 0.0247 |
| Lab logit (3 features) | 0.0261 |
| V2 "history" baseline | 0.0333 |
| Lab persistence | 0.0367 |
| Lab climatology | 0.1239 |
| V2 climatology | 0.1247 |

Interpretation, with caution: (a) lab climatology reproduces V2's within 0.001, which checks that the lab rebuilt the same target and country universe; (b) V2's models beat a three-feature benchmark by about 0.0015–0.002 Brier, a real but modest gain; (c) XGBoost and logit are practically tied in V2. These are not identical row sets, so small gaps should not be over-read.

### EXP003: ArcGIS Pro hot spots
6,156 recent UCDP events → 306 hexagons, **16 hot spots at 95%+ confidence**, 0 cold spots. Output: file geodatabase plus `hot_spots.kml` for Google Earth Pro. Descriptive, not a forecast.

### EXP004: actor network
275 actors, 293 links, 36 separate components. Output: `actor_network.gexf` for Gephi. Neo4j load skipped until the local database exists.

## 3. Issues found during testing

1. **Selection in `history.json`.** V2 publishes monthly history only for countries with at least one event. Used naïvely, this inflates base rates (lab climatology Brier 0.20 instead of 0.12). Fixed in the lab by adding zero series for the other countries; the assumption is recorded in every manifest. V2 itself is unaffected.
2. **Intermittent "Access is denied"** when Anaconda's Python is launched twice in quick succession from one PowerShell command. It is likely the Cloudpaging virtualisation; a retry works. Run experiments one per command.
3. **Stata start-up is slow** (≈80 s): acceptable for batch validation, too slow for interactive loops.

## 4. Increment 2 (same evening): approved installs and Neo4j

Med approved all installs in section 9 and created a local Neo4j database.

| Item | Result |
|---|---|
| `geolab` conda environment (`lab/environment.yml`) | Python 3.12.16, pandas 3.0.5, scikit-learn 1.10.0, xgboost 3.4.1 (V2's pins), plus statsmodels, httpx, networkx, neo4j driver 6.4.1. Location `%USERPROFILE%\.conda\envs\geolab`; Anaconda base untouched. |
| Version 2's own unit tests run in this environment (code unchanged) | **25 passed**: the lab now runs the same package versions as production. |
| R `scoringRules` 1.1.3, `verification` 1.45 (+ dependencies) in the user library | Load correctly. One CRAN mirror gave intermittent download failures; the Imperial College mirror worked. |
| Neo4j 2026.11.0 local database | Live round-trip test passes; EXP004 loaded 275 actors and 293 links as `:LabActor` / `:FOUGHT`. |
| New: R scoring cross-check in EXP002 | Brier, log loss and AUC recomputed with R's `verification`/`scoringRules`: largest difference from Python **1.9 × 10⁻¹¹**. |
| Full lab test suite with all engines, in `geolab` | **35 passed, 0 skipped**. |
| All four experiments re-run in `geolab` | All completed; EXP001 status `validated`. |
