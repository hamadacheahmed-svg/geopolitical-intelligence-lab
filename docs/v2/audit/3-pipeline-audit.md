# Pipeline audit: the automated weekly update

Audit date: 15 December 2026 (a Tuesday). Evidence: the workflow file `.github/workflows/early-warning-pipeline.yml`, the GitHub Actions run history (read through the GitHub API), the run logs in `data/early-warning/`, and the `ew_ingestion_runs` table in Supabase.

## 1. Does the Monday update actually run?

**Not yet verified.** The schedule is set up correctly, but it has never fired.

| Check | Finding |
|---|---|
| Schedule in the workflow | `cron: "17 5 * * 1"`: Mondays at 05:17 UTC. |
| Is the workflow on the default branch? | Yes. GitHub runs schedules only from the default branch (`main`), and the workflow arrived on `main` when PR #3 was merged on 15 December 2026. |
| Is the workflow enabled? | Yes (`state: active` in the GitHub API). |
| Runs so far | Every run of the pipeline workflow so far has been manual (`workflow_dispatch`), a push to the old `v2-early-warning` branch, or a pull-request check. **There has been no `schedule` run**, because no Monday has passed since the merge. |
| Last successful full run | 15 December 2026, run 49603082597 (manual, on `main`, about 6 minutes, published to Supabase). |
| First expected scheduled run | **Monday 21 December 2026, about 05:17 UTC.** GitHub can start scheduled runs late when it is busy. |
| Cost | About 7 minutes a week, well within the free Actions minutes for a private repository. |

**How to check after Monday:** GitHub → the repository → **Actions** → *Early-warning pipeline*. A scheduled run shows the trigger "schedule". The run also commits `Update early-warning snapshot (run …)` to `main`, and `data/early-warning/meta.json` gets a new `generated_at` date.

**Note on content:** the weekly run will usually produce the same forecasts, because UCDP adds a new Candidate month only about once a month. The forecasts change when a new UCDP month appears.

## 2. Data sources and how often they change

| Source | Used for | Provider's update frequency | Key or special access? | Latest run status |
|---|---|---|---|---|
| World Bank country list | List of 217 units | Rarely | No | success |
| **UCDP GED + Candidate** | Target and main features | Final data once a year; Candidate data monthly, about three weeks after the month ends (October 2026 was published on 21 November 2026) | No (public files). The UCDP API needs a token, so it is not used. | success |
| World Bank WDI | Four structural features | Annual, with indicators published at different times | No | success |
| V-Dem (via Our World in Data) | Two democracy features | Once a year (spring) | No. The official V-Dem file needs a sign-up form, so the OWID copy is used. | success |
| GDELT 1.0 daily events | Monitoring panel only | Daily | No | success (13–14 of 14 days) |
| GDELT DOC news | Headlines for the 15 highest-risk countries | Continuous | No, but the service refuses most requests from GitHub's servers | **failed** in every run so far |
| ACLED | Monitoring panel only | Weekly | **Yes**: your myACLED e-mail and password as GitHub secrets | **needs credentials** |
| VIEWS | Comparison panel | Monthly | No | success |
| Supabase | Publishing | – | **Yes**: `SUPABASE_URL` and `SUPABASE_SECRET_KEY` GitHub secrets (set) | success |

## 3. What happens when a source is unavailable?

Every source runs inside a wrapper (`runlog.py`) that catches the error, records `failed`, `partial` or `needs_credentials` with a message, and lets the run continue. Downloads are retried three times, and recent downloads are reused from a cache.

| If this fails… | What the pipeline does | Status |
|---|---|---|
| World Bank country list | Stops; no forecasts. The run is marked as failed in GitHub (red). | Implemented |
| UCDP GED | Stops; no forecasts. The run is red. | Implemented |
| A UCDP Candidate month is missing | Uses data only up to the last continuous month, marks UCDP `partial`, and moves the cutoff back. | Implemented, not unit-tested |
| World Bank indicators or V-Dem | **Carries on**, with those features empty. The model still runs and forecasts are published. The source shows `failed` in the log, but the **forecasts themselves carry no warning** that they were made with fewer data. | Implemented, not tested |
| GDELT, ACLED, VIEWS | Carries on; the monitoring panels show that data are missing. They are not model inputs. | Tested for ACLED (missing credentials) |
| Supabase publishing | Records `failed`, but **the GitHub run still finishes green**. The public snapshot in the repository is still updated. | Implemented. **Weakness:** a database failure is easy to miss. |

## 4. Are failed updates logged and visible?

| Where | What you can see | Status |
|---|---|---|
| GitHub Actions | Red run if the pipeline stops (country list or UCDP failure) or if the snapshot cannot be saved. Green otherwise, **even if Supabase publishing or a feature source failed**. | Tested |
| `data/early-warning/last-run-log.txt` | Full console output of the last run, committed even after a failure. | Tested |
| `data/early-warning/sources.json` | Status, row counts, rejected rows, duplicates, publication dates and checksums for every source. | Tested |
| Supabase `ew_ingestion_runs` | The same per-source records. It currently holds 2 runs (18 rows), including one earlier `supabase-publish` failure from before the database permissions were fixed. | Tested |
| Early Warning Centre, *Sources* tab | The latest status of each source. | Tested (end-to-end tests) |
| Run log as a downloadable file | Kept for 90 days with each GitHub run. | Implemented |
| E-mail when a scheduled run fails | GitHub normally e-mails the person responsible for the schedule. Because the workflow was written through the Claude GitHub App, it is not certain that this e-mail will reach you. | **Not verified**. Check your GitHub notification settings, or look at the Actions tab each Monday. |

## 5. Changes made during this audit

* **Backtest export (new, tested).** The pipeline now writes every out-of-sample 90-day backtest forecast to `data/early-warning/backtest-90d.csv` (37,975 rows: country, month, outcome, the four models' probabilities and the onset flag). A unit test checks that it matches the pooled scores. You can open it in pandas or a spreadsheet.
* **Test runs without touching the database (new).** *Run workflow* now has a **publish** tick-box. Unticking it skips Supabase. Scheduled runs always publish. This was used for the audit run 49612646558, whose snapshot shows `supabase-publish: skipped`.

Nothing else in the pipeline's behaviour was changed. The audit run was a quick run (5 bootstrap refits) on a test branch, so only its `backtest-90d.csv` is kept; the published forecasts and snapshot on `main` are left as they were.
