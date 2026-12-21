# Historical database architecture, 1926–2026 (proposal)

Status: proposal for Med's review, 18 December 2026. Nothing here has been applied to Supabase.
The SQL sketch is in [`schema_draft.sql`](schema_draft.sql); it lives in `docs/`, not in
`supabase/migrations/`, so it cannot be applied by accident.

## 1. Design principles

1. **Entities change; the database must know it.** Between 1926 and 2026 empires dissolved,
   about 140 states appeared and several merged or split. Every row is tied to a *state spell*
   (Gleditsch-Ward), so a state that did not exist is never counted as "no event".
2. **Two clocks for every value.** Each value has the time it *describes* (`ref_date`) and the
   time it *became available* (`available_from`, the release date of the version it came from).
   Backtests may only use values with `available_from` on or before the forecast date. This is
   the database-level guard against leakage; `walkforward.lag_features` is the lab-level one.
3. **Versions, not overwrites.** Sources revise the past (V-Dem, World Bank, UCDP). Each import
   is a new `source_release` with a checksum; earlier releases are kept, so any backtest can be
   re-run on exactly the data it used.
4. **Licence travels with the data.** Every release carries its licence class. Views that feed
   the public site or an API include only releases whose class allows that use (`licence.py`
   decides; the database enforces it with a column, not a convention).
5. **Evidence class on everything shown.** Every record is one of: `verified_dataset`,
   `preliminary_dataset`, `external_reporting`, `analytical_judgement`, `model_forecast`.
   These map to the evidence labels already used on the public site.
6. **Outcomes and indicators are separate.** Events (a coup, a war onset, a default) are
   outcomes; slow series (GDP, democracy scores) are indicators. Models read both through the
   same availability rule.

## 2. Layers

| Layer | What it holds | Where |
| --- | --- | --- |
| 0. Raw files | Downloaded files exactly as published, with SHA-256 | GitHub Actions cache and run artefacts (90 days); permanent copy in Supabase Storage for open-licence files only |
| 1. Provenance | `hist_source`, `hist_source_release` (URL, checksum, version, licence, retrieved, released) | Supabase |
| 2. Reference | `hist_entity` and `hist_entity_spell` (GW, COW, ISO3 codes with validity dates), `hist_crosswalk` | Supabase |
| 3. Standardised records | `hist_event` (+ `hist_event_party`), `hist_indicator_value`, `hist_dyad_year` | Supabase |
| 4. Analysis panels | Materialised country-year and country-month panels per experiment, rebuilt from layer 3 with an `as_of` date | Lab (Parquet in Actions), not stored permanently |
| 5. Models and audit | `hist_model`, `hist_experiment` (protocol version, data releases, code commit), `hist_forecast`, `hist_score` | Supabase (later), lab JSON now |
| 6. Products | Country profiles, historical comparisons, briefings, API | Website reads public views only |

## 3. Core tables (summary)

| Table | Key columns | Notes |
| --- | --- | --- |
| `hist_source` | `id`, `name`, `owner`, `licence_class`, `tier` | Mirrors `sources.json` |
| `hist_source_release` | `source_id`, `version`, `url`, `sha256`, `released_on`, `retrieved_at`, `licence_name`, `public_ok` | One row per imported file; `public_ok` computed by `licence.py` |
| `hist_entity` | `id`, `kind` (state, non-state actor, organisation), `name` | |
| `hist_entity_spell` | `entity_id`, `gw_code`, `cow_code`, `iso3`, `valid_from`, `valid_to` | Lets 1926 Austria, 1950 FRG and 2026 Germany be handled correctly |
| `hist_event` | `id`, `category` (PI, IS, PV, EC, EL), `event_type`, `start_date`, `start_precision`, `end_date`, `location_entity_id`, `intensity`, `release_id`, `source_record_id`, `evidence_class`, `available_from` | Coup attempt, crisis onset, war, default, sanctions imposition, election, irregular leader exit |
| `hist_event_party` | `event_id`, `entity_id`, `side`, `role` (primary, supporting, target, sender) | |
| `hist_indicator_value` | `entity_id`, `indicator_id`, `ref_year`, `ref_month`, `value`, `release_id`, `available_from` | Long format; one row per value per release |
| `hist_definition` | `event_type` or `indicator_id`, `source_id`, definition text, threshold | Stops definitions being mixed silently (Powell-Thyne vs Cline coups) |
| `hist_experiment` | `id` (HX001…), `protocol_version`, `code_commit`, `releases[]`, `status`, `result_summary` | The audit trail |
| `hist_forecast` / `hist_score` | model, origin, horizon, entity, probability; outcome and score once known | Same shape as the production `ew_` tables so the track record can be compared |

## 4. Access rules

* Row-level security on, as for the existing `ew_` tables: public read only through views
  that filter `public_ok = true` and `evidence_class <> 'analytical_judgement'` unless an
  analyst has published it; writes only with the service key from GitHub Actions.
* `research-only` sources (COW, Center for Systemic Peace, GSDB, GTD) never enter Supabase.
  They stay inside lab runs, and only results that their terms allow are published.
* Size: country-year data for 1926–2026 is small (about 200 entities × 100 years × a few
  hundred indicators ≈ under 10 million rows at most), inside the free tier only if indicators
  are limited to those a model uses. Event-level GED stays monthly-aggregated, as now.

## 5. What this enables

* **Country and regional profiles** with a historical timeline (wars, crises, coups, irregular
  leader exits, defaults, sanctions) and each item's evidence class and source.
* **Historical comparisons:** nearest analogues for a current situation, found on standardised
  indicators *as they were known at the time*, with a warning that analogues are illustrations,
  not forecasts.
* **Multiple independent models** sharing one validation harness and one audit trail.
* **An API** later: the public views are the API's contract.

## 6. Decisions by Med (18 December 2026)

1. **The core is built for future commercial use.** Only sources whose licence is verified and
   allows commercial use (and redistribution where needed) may be dependencies of the core
   forecasting system and database. Today that is UCDP (GED, ACD, non-state, one-sided), V-Dem
   (share-alike), Maddison, World Bank WDI, OWID energy and Cline coups. `licence.environment()`
   classifies every source; `licence.require(..., "commercial")` is called by core experiments.
2. **Restricted data live in a separate research environment**, and only where the verified
   terms permit non-commercial research: COW, Center for Systemic Peace, GSDB, GTD. They never
   enter Supabase, the website, an API or a core model.
3. **Everything else is on hold** (22 sources, mostly "licence not stated") until the owner's
   terms are confirmed in writing. The Gleditsch-Ward state list is used as a reference list of
   independence dates in the lab; its licence must be confirmed before product use.
4. The production model ew-cm-sb-1.0.0 already uses only core sources (UCDP GED, WDI, V-Dem via
   OWID).

## 7. Open questions for Med

1. Supabase or files? Country-year history could live as versioned Parquet files in the
   repository or Storage, with Supabase holding only what the website needs. Files are cheaper
   and easier to audit; Supabase is better for the API. Recommendation: files for the lab now,
   Supabase tables only when a page or API needs them.
