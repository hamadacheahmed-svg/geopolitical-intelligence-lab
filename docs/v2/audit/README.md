# Version 2.0 audit: summary

Audit date: 15 December 2026. Model `ew-cm-sb-1.0.0`, data cutoff 31 October 2026.
Scope: the forecasting model, its validation, the automated pipeline and the published forecasts. No validation result in these documents is estimated or invented: each one comes from the pipeline's own output, and the audit re-ran the pipeline (GitHub Actions run 49612646558) and reproduced every published score exactly.

| Document | Contents |
|---|---|
| [1. Technical model documentation](1-technical-model-documentation.md) | Target, events, coverage, data, features, algorithm, probabilities; full validation results; correct and incorrect predictions |
| [2. Methodology and limitations](2-methodology-and-limitations.md) | Research design, leakage prevention, metrics, limitations, biases, false positives and negatives, VIEWS |
| [3. Pipeline audit](3-pipeline-audit.md) | Monday schedule, sources, failure handling, logging, credentials |
| [4. Interview explanation](4-interview-explanation.md) | A plain explanation and likely questions |
| [5. Analyst examples](5-analyst-examples.md) | Afghanistan, Benin and Serbia: how to read a forecast |
| `../../../data/early-warning/backtest-90d.csv` | All 37,975 out-of-sample 90-day backtest forecasts (new) |

## Verdict in five sentences

1. The model **works as a short-term persistence forecaster**: out of sample, its 90-day Brier score is 0.0262, against 0.0330 for a persistence baseline and 0.1413 for the base rate, and it beats persistence in all 15 test years (2012–2026).
2. It is **weak on onsets**: for countries with no event in the past year, it ranks risk far better than chance (PR-AUC 0.158 against a base rate of 0.011), but its highest onset forecast was 44%, and it systematically under-predicts onsets.
3. The backtest is **carefully protected against leakage** and unit-tested, with known residual optimism from data revisions and model selection.
4. **No forecast has yet been scored in real time.** The first 90-day results will be available in early 2027.
5. The audit found **six concrete problems** that should be fixed before the system is presented as research: a lead time shorter than "90 days" suggests; incoherent probabilities across horizons; point estimates outside their own intervals; live features with missing data that the backtest did not have; country-coding artefacts (Palestine, transnational events); and pipeline failures that can leave the run green.

## What is implemented, tested and planned

| Feature | Status | Evidence |
|---|---|---|
| UCDP download, cleaning, de-duplication, Candidate extension | **Tested** | Unit tests; 435,863 events in the real run |
| World Bank and V-Dem indicators with publication lags | **Tested** | Unit tests; real runs |
| Country-month panel, 19 features, 3 targets | **Tested** | Leakage unit tests |
| Base rate, persistence, logistic regression, XGBoost | **Tested** | Unit tests; real runs |
| Rolling-origin validation, 2012–2026 | **Tested** | Reproduced exactly in the audit run |
| Onset and ongoing subset scores | **Tested** | Unit test and real run |
| Per-forecast backtest export (`backtest-90d.csv`) | **Tested** | New in this audit; unit test checks it against the pooled scores |
| Bootstrap 80% intervals | **Implemented** (flawed) | 18 of 217 point estimates fall outside their interval |
| Forecast archive and live scoring | **Implemented**, scoring logic unit-tested | No forecast resolved yet |
| Alerts (warning, watch, rise, observed onset) | **Implemented** | Thresholds are conventions, not validated |
| Supabase publishing | **Tested** | 651 forecasts, 45 alerts, 217 countries in the database |
| Weekly Monday schedule | **Implemented, not yet verified** | First scheduled run due Monday 21 December 2026 |
| Failure logging (log file, `sources.json`, database, app) | **Tested** | Real runs including failures |
| GDELT events monitoring | **Tested** | Not a model input |
| GDELT news | **Implemented, failing** | Refused from GitHub's servers in every run |
| ACLED monitoring | **Implemented, not running** | Needs your credentials |
| VIEWS side-by-side display | **Tested** | No score comparison (different target) |
| XGBoost feature importance | **Planned** | Only logistic coefficients exist |
| Spatial (neighbour) features | **Planned** | – |
| ACLED or text features in the model | **Planned** | – |
| Onset-specific model or target | **Planned** | – |
| Calibrated, coherent intervals (conformal or Bayesian) | **Planned** | – |

## The five most important improvements, in priority order

The order reflects what most affects the credibility of the system as research, not what is easiest.

### 1. Make the forecasts honest about timing, and start the live record cleanly

*Why first:* an examiner will ask what "90 days" means. At present the window starts at the data cutoff, so about half of it has passed when the forecast is issued.
*What:* state the effective lead time in the app and the documents; add a target that starts after the issue date (for example months *t*+2 to *t*+4); keep the first-issued version of each forecast in the archive instead of overwriting it each week, so that the live record is beyond dispute; verify the first scheduled run on 21 December.

### 2. Build and evaluate an onset model

*Why:* onsets are where the system is weakest and where the academic and policy value lies. It is also the most natural dissertation question.
*What:* a separate target and model for country-months with no event in the past 12 months; neighbouring-country conflict features from GED coordinates; headline reporting of onset PR-AUC, recall at fixed alert budgets, and onset calibration (including recalibration, since onset forecasts are too low); comparison with the persistence and base-rate baselines on the same rows.

### 3. Fix the data and probability defects found in this audit

*What:* carry forward the latest published World Bank and V-Dem values (with a "years since published" feature), so that live rows look like training rows; force the three horizons to be coherent (for example one model of the timing of the first event, or a monotonic adjustment); use more bootstrap refits or a different interval method so that the point estimate lies inside its interval; drop or flag territories with no possibility of state-based conflict, and report scores with and without them; flag the Palestine/Israel coding and transnational events in the app.

### 4. Make failures impossible to miss

*What:* the run should finish red when Supabase publishing fails or when a model input (World Bank, V-Dem) fails; forecasts made with missing inputs should carry a "degraded" flag in the app; confirm that GitHub sends you an e-mail when a scheduled run fails; add a unit test for the missing-Candidate-month rule.

### 5. Benchmark properly against VIEWS and add intensity

*Why:* a model is only credible relative to the state of the art.
*What:* turn the VIEWS fatality forecasts into the same "at least one event in the window" probability (or score both on a shared fatality target), and compare them on the same live months; add an intensity target (for example fatality bands), so that the system can tell escalation from continuation, which is the weakness shown by the Sudan 2023 and Ukraine 2022 examples.
