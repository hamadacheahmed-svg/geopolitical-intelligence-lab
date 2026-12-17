# Data infrastructure audit (Phase 2)

Date: 17 December 2026. Scope: every source GIL collects, the weekly pipeline, monitoring,
forecast validation and the publishing workflow. Everything described here sits on a
development branch. Nothing is deployed, no production forecast was changed and no database
was written to.

The source checks ran on GitHub's servers, the same machines the weekly pipeline uses, through
the new read-only workflow **Data operations checks** (`.github/workflows/data-ops.yml`).

## 1. Source status (checked live, 17 December 2026)

| Source | Role | Status | Newest data | Evidence and notes |
|---|---|---|---|---|
| UCDP GED 26.1 (annual) | Outcome and model history | OK | 31 Dec 2025 | File published 8 Jun 2026. There is no newer annual release. |
| UCDP Candidate (monthly) | Extends the GED to the data cutoff | OK | 31 Oct 2026 (26.0.10) | 47 days old. November (26.0.11) is not out yet. The next weekly run picks it up automatically once it appears. UCDP's API also lists 26.0.10 as the latest. |
| World Bank WDI | Model features, country list | OK, slow | 2024–2025 | One indicator request timed out after 30 s in the first check and answered quickly in the second. The check now retries. Infant mortality has a known gap (see the EXP007/EXP008 notes). |
| V-Dem via Our World in Data | Model features | OK | 2025 | |
| GDELT daily event files | Monitoring only | OK | 16 Dec 2026 | One day old. These files are bulk downloads and are not rate limited. |
| GDELT DOC 2.0 news API | Headlines for the analyst workspace | **Unreliable from GitHub** | – | It answered once and refused with HTTP 429 on later runs, even on the first request. GitHub's runners share IP addresses, so the per-address limit of one request per 5 s is often already used up by other users. |
| VIEWS API | External comparison | OK | Run fatalities003_2026_10 | |
| ACLED API | Not used yet | **Needs an account** | – | The API answers (HTTP 403 without credentials). API access needs a myACLED *Research*, *Partner* or *Enterprise* account. Research accounts get event data **with a lag**, so ACLED cannot be a real-time source unless GIL has Partner access. |
| ReliefWeb API (candidate) | Possible curated news source | **Needs an application name** | – | Since 1 November 2025 ReliefWeb requires a pre-approved `appname`. |

## 2. Faults found and fixed (on the branch)

1. **GDELT news returned nothing** (production run of 15 December: "failed" for all 15 countries).
   - Cause: 15 separate requests from shared GitHub addresses.
   - Fix part 1: 3 combined queries, spaced 10 s apart, with one retry after a refusal. In a live test this recovered articles for 4 of 15 countries.
   - Fix part 2: for the countries still refused, the pipeline now uses the source links of the most-reported violent events in the daily GDELT files. These are labelled "machine-coded, not checked".
   - Live result (17 December, 20:15 UTC): links for **15 of 15** countries. 6 came from the news API and 107 from the daily files.
2. **A failed database publish left the run green.**
   - The pipeline now exits with an error.
   - The public snapshot is still committed, so the website keeps working.
3. **No automatic check of the published snapshot.**
   - `python -m ewlab qc` now runs after every pipeline run.
   - It runs 13 checks: model version, data freshness, all 217 countries and 3 horizons present, probabilities within range, alerts matching thresholds, every alert in the permanent archive, every forecast archived, and failed sources made visible.
   - An error fails the run. GitHub then e-mails the repository owner.
4. **No source monitoring between weekly runs.**
   - `python -m ewlab health` checks reachability, response time and freshness for every source, against written limits.
   - Once merged, it runs daily at 06:40 UTC.
   - It fails if UCDP or the World Bank is down or stale.
   - It flags a new UCDP annual release for approval instead of adopting it.
5. **The health check could report the World Bank as OK while an indicator gave no answer.** This was found by the first live run and fixed. Such an indicator is now reported as "partial".

## 3. Forecast validation (`python -m ewlab validation`)

The report uses the committed out-of-sample backtest: 37,975 country-months, 2012–2026, 90-day horizon. It agrees with publication GIL-FA-2026-001.

| | Brier | Skill vs base rate | Brier, onsets only |
|---|---|---|---|
| GIL model | 0.0262 | 0.81 | 0.0103 |
| Conflict-history baseline | 0.0330 | 0.77 | 0.0112 |
| Climatology | 0.1413 | 0.00 | 0.0272 |

Alert performance by threshold:

| Threshold | Cases | Alerts | False alarms | Missed events | Precision | Recall |
|---|---|---|---|---|---|---|
| Watch (30%) | All | 6,687 | 849 | 583 | 0.87 | 0.91 |
| Warning (60%) | All | 5,708 | 323 | 1,036 | 0.94 | 0.84 |
| Watch (30%) | Onsets only | 17 | 11 | **334 of 340** | 0.35 | **0.02** |

- **Calibration:** forecasts below 40% are slightly too low. In each of the four bands from 0% to 40%, the observed rate is above the forecast, outside the 95% interval. Forecasts above 40% are well calibrated.
- **Live record:** no forecast has been scored yet. The first 90-day windows close on 31 January 2027.

## 4. What still needs Med

| Item | Why it needs Med |
|---|---|
| Merge this work | It changes the production pipeline (exit codes, news fallback, quality step) and adds a daily workflow. |
| ACLED account | Only an account holder can request API access and accept ACLED's terms. Without a Partner account the data are lagged, so it is worth applying only for context or backtesting. |
| ReliefWeb application name | Requested by the account holder at apidoc.reliefweb.int. Stored as the `RELIEFWEB_APPNAME` secret. |
| UCDP API token (optional) | E-mail to UCDP. It is not needed: the public downloads work. |
| Monthly report | The draft GIL-EWR-2026-001 needs an analyst's judgements before it can be published. |
