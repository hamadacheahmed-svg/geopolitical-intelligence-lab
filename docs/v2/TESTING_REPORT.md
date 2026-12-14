# Testing report: Version 2.0

Date: 14 December 2026. Branch `v2-early-warning`, pull request #3. All results below come from runs that actually happened; where something was not tested, this report says so.

## 1. Summary

| Area | Result |
|---|---|
| Version 1 functionality | **Works.** Every one of its sections opens without errors, both on desktop and on mobile, when served from `/lab`. Local saving still works. |
| Data ingestion (real data, GitHub Actions) | **Works** for UCDP, World Bank, V-Dem (OWID) and VIEWS. GDELT events **partial**: 13 of 14 daily files; the newest is often not yet published. GDELT news **unreliable**: the news service refused most or all requests from GitHub's servers (in the final run it refused all of them). ACLED **needs your credentials**. |
| Duplicate prevention | **Works.** Unit tests cover it; it is also enforced in the database (tested). On real data, 139 duplicate UCDP rows were removed. |
| Forecast generation | **Works.** 217 countries × 3 horizons, each with an interval, model version, data cutoff and evaluation status. |
| Historical validation | **Works.** Yearly rolling-origin validation 2012–2026 on 37,975 test forecasts (90 days). |
| Public and private permissions | **Works** in tests: visitors can read the `ew_` tables but cannot write them; private tables stay owner-only. |
| Database connection (live Supabase) | **Not yet tested.** It needs the SQL files run in Supabase and the GitHub secrets added (see INSTALLATION.md). Until then, the pipeline reports "database keys not set" and publishes only the static snapshot. |
| `/api/v1` with a live database | **Not yet tested** against the real database, for the same reason. Without a database it answers HTTP 503 with an explanation (tested). |
| Mobile and desktop layouts | **Works:** Playwright desktop and Pixel 7 runs, with no horizontal scrolling on the Early Warning Centre. Screenshots were also checked by eye. |

## 2. Automated tests

| Suite | Where | Result |
|---|---|---|
| Pipeline unit tests (pytest, **synthetic data only**) | `pipeline/tests/` | 24 passed: locally, and in CI before every real run. |
| Database security and integrity (PostgreSQL 16 and 17 with PostGIS) | `supabase/tests/10_…`, `20_…` | Passed both locally and in CI. Checks: RLS on every table; read-only policies; visitors and signed-in users cannot insert, update or delete; upserts do not duplicate; impossible values are rejected; PostGIS column works under both extension layouts. Negative check: adding a write policy, or granting an update to visitors, makes the tests fail. |
| Web unit tests (Vitest) | `web/tests/unit/` | 23 passed locally once the snapshot from the final run is in place. Covers module list, public paths, table rules, and the secret scan of the app and the public data. |
| End-to-end (Playwright) | `web/tests/e2e/` | 62 passed and 1 skipped locally, across 3 projects (desktop, mobile, signed-out). Covers: `/lab` redirect; all Version 1 sections; local saving; all 6 Early Warning tabs with real data; screen width; API errors (503, 400); `/lab` and `/api/v1` needing no sign-in; POST rejected (405). |

**Two problems found and fixed during testing:** (1) When two pipeline runs overlapped, the second run's snapshot could fail to save while the step still reported success. The commit step now resolves the conflict in favour of the newer run, and fails loudly if it cannot push. (2) the first public run log contained the *name* of the server-only key variable inside a status message (not the key itself). The secret-scanning test flagged it. The message was reworded, and the next run's log is clean.

## 3. Leakage checks (unit-tested)

* Features at month t are identical when every event after t is deleted.
* An event in month m sets the target for months m−3 to m−1 (90 days), never for m itself.
* Targets whose window runs past the cutoff are missing, not zero.
* World Bank values are used only from 1 July of the following year (tested on a constructed example).
* No training row in any fold has an outcome window that ends after the fold's origin.

## 4. Real-data runs (GitHub Actions, 14 December 2026)

Four full runs completed. Runs 49185193814 and 49190487116 used the final code; their model results are identical, because the data and random seeds were the same.

| Source | Status | Notes |
|---|---|---|
| World Bank country list | success | 217 economies |
| UCDP GED 26.1 + Candidate 26.0.1–26.0.10 | success | 435,863 events, 1989 to 31 October 2026; 139 duplicates removed; provider date 21 November 2026 |
| World Bank WDI (4 indicators) | success | 25,275 values; 6,076 rows dropped (regional aggregates) |
| V-Dem via OWID (2 indices) | success | 57,722 values; 9,553 rows dropped (regions and historical entities) |
| GDELT daily events | partial | 13 of 14 files; 1.26 million coded events aggregated by country-day |
| ACLED | needs credentials | No ACLED data used or shown |
| VIEWS | success | Run `fatalities003_2026_10_t01` |
| GDELT news | partial, then failed | Run 2: 9 articles for 5 of 15 countries; final run: all 15 requests refused. The app says when there is no news. |
| Supabase | skipped | Keys not yet added |

**Data cutoff:** 31 October 2026. **Forecasts made:** 14 December 2026.

## 5. Model performance (rolling origin, 2012–2026)

Pooled over all test years. Lower Brier and log loss are better. "Skill" is the Brier skill score against the base rate.

| Horizon | Model | Brier | Skill | Log loss | PR-AUC | ROC-AUC |
|---|---|---|---|---|---|---|
| 90 days | Base rate | 0.1413 | 0 | 0.458 | 0.179 | 0.525 |
| 90 days | History baseline | 0.0330 | 0.767 | 0.126 | 0.886 | 0.959 |
| 90 days | Logistic regression | 0.0267 | 0.811 | 0.095 | 0.961 | 0.988 |
| 90 days | **XGBoost (published)** | **0.0262** | **0.815** | **0.094** | **0.962** | **0.988** |
| 30 days | XGBoost (published) | 0.0235 | 0.805 | 0.081 | 0.957 | 0.991 |
| 180 days | XGBoost (published) | 0.0308 | 0.800 | 0.112 | 0.958 | 0.984 |

At a 50% threshold, the 90-day XGBoost model has precision 0.93 and recall 0.87. Its calibration curve lies close to the diagonal in every bin (see the app's Forecast evaluation tab).

### The honest reading: onsets are hard

These headline numbers are high mainly because ongoing conflicts usually continue. The useful test of an early-warning model is **onset after a quiet year**: country-months with no state-based event in the previous 12 months.

| Horizon | Model | n | Events | Brier | PR-AUC | ROC-AUC | Recall at 50% |
|---|---|---|---|---|---|---|---|
| 90 days | Base rate | 30,136 | 340 (1.1%) | 0.0272 | 0.017 | 0.573 | 0 |
| 90 days | Logistic regression | 30,136 | 340 | 0.0105 | 0.125 | 0.888 | 0 |
| 90 days | XGBoost | 30,136 | 340 | 0.0103 | 0.158 | 0.891 | 0 |
| 180 days | XGBoost | 29,655 | 599 | 0.0176 | 0.226 | 0.886 | 0.02 |

* **Interpretation:** the model ranks quiet countries usefully: a PR-AUC of 0.16 is about nine times the 1.1% base rate. But it almost never gives an onset a probability above 50%. As an early-warning system for *new* conflicts it is a weak baseline, and should be read as relative risk among quiet countries, not as alarms.
* **Next work for that reason:** spatial spill-over, political-event features, ACLED and an onset-specific target (see the methodology, section 13).

Live (out-of-sample) scoring starts when the first archived forecasts resolve. The 30-day forecasts made on this cutoff can be scored once UCDP releases November 2026 data.

## 6. What is incomplete or needs you

| Item | Needs |
|---|---|
| Supabase tables and live API | You: run the two SQL files; add `SUPABASE_URL` and `SUPABASE_SECRET_KEY` as GitHub secrets |
| ACLED | You: an ACLED account with API access; `ACLED_EMAIL`, `ACLED_PASSWORD` secrets |
| Official V-Dem file | Optional: download manually, set `VDEM_CSV_PATH` |
| UCDP API | Not needed (public downloads are used); a token would only be useful for later extensions |
| GDELT news | Works only partly because of the service's rate limits; treat it as a convenience, not a feed |
| VIEWS comparison | Shown side by side only; no score comparison because the targets differ |
| Weekly schedule | Starts after the PR is merged into `main` (GitHub runs schedules from the default branch only) |
| spaCy, Transformers, GeoPandas, Plotly | Deliberately not used yet (see AUDIT.md, decision 7) |
