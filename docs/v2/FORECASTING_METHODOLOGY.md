# Forecasting methodology: model `ew-cm-sb-1.0.0`

## 1. Question

> What is the probability that a country will experience at least one qualifying armed-conflict event within the next 90 days?

The same model family is also fitted for 30 and 180 days. Every horizon is validated before it is shown.

## 2. Target definition (`ucdp-ged-sb-any`)

* **Qualifying event:** a UCDP GED event with `type_of_violence = 1` (**state-based armed conflict**: organised violence in which at least one party is the government of a state, within a conflict that reached 25 battle-related deaths in a calendar year).
* **Country:** the GED `country_id` (Gleditsch-Ward), mapped to ISO3.
* **Time:** the month of the event's `date_start`.
* **Unit of analysis:** country-month. A forecast is made at the end of the cutoff month *t*.
* **Horizon:** 30, 90 and 180 days are implemented as the **1, 3 and 6 whole calendar months after t**. So the "90-day" window for a cutoff of 30 November is 1 December to 28 February.
* **Outcome:** 1 if at least one qualifying event falls in the window, else 0. An outcome is defined only when the whole window is covered by released UCDP data.

**Why this target:** it is public, transparent, global, consistently coded since 1989, and released monthly (Candidate data) so forecasts can be scored quickly. **What it misses:** violence below UCDP's thresholds, non-state and one-sided violence (used as features, not targets), protest, and intensity (one event counts like a hundred).

## 3. Data and panel

* Countries: World Bank economies (aggregates removed). Panel months from January 2000 to the data cutoff; conflict history from 1989 is used to build lagged features.
* Country-months without GED events are true zeros, because GED is exhaustive within its coverage.
* The data cutoff is the last day of the last month fully covered by a UCDP release (annual final data, extended by consecutive monthly Candidate releases).

## 4. Features (19, all knowable at the end of month t)

| Group | Features |
|---|---|
| State-based history | events in the last 1, 3 and 12 months (log); fatalities last 1 and 12 months (log); any event last 1, 3, 12 months; months since the last event (capped at 240); recency decay with a 12-month half-life |
| Other violence | non-state events, one-sided events and one-sided fatalities in the last 12 months (log) |
| Structure (World Bank) | log population, log GDP per capita (constant US$), GDP growth, infant mortality |
| Institutions (V-Dem) | electoral democracy index, liberal democracy index |

## 5. Leakage prevention

1. **Features look backwards only.** Rolling windows end at month t. A unit test changes all events after t and checks that features at t are identical.
2. **Targets look forward only,** from t+1; the event month is never in its own window (unit-tested).
3. **Publication lags:** a World Bank value for year y is used only from 1 July of y+1; a V-Dem value from 1 April of y+1 (unit-tested).
4. **Unobserved outcomes are missing, not zero:** months whose window extends beyond the cutoff have no target.
5. **Rolling-origin validation** (below) never trains on outcomes that were unknown at the forecast origin (unit-tested).
6. **Known residual leakage:** World Bank and V-Dem values are today's vintage, which may include revisions not available at the time; UCDP final data replace the Candidate data that a real-time forecaster would have seen. Both make backtests slightly optimistic; live scoring (section 8) is free of this.

## 6. Models

| Name | Description | Role |
|---|---|---|
| `climatology` | Training-period base rate | Simple baseline |
| `history` | Base rate within cells of (any event last month, any event last 12 months) | Persistence baseline: "violence continues" |
| `logit` | Logistic regression (median imputation with missing-value indicators, standardised features, L2 penalty) | Transparent statistical baseline |
| `xgb` | XGBoost, 300 trees, depth 4, learning rate 0.05, subsampling 0.8 | Non-linear model |

The published model for each horizon is whichever of `logit` and `xgb` has the lower pooled Brier score in validation. This selection uses the validation years, so the reported score of the winner is slightly optimistic; live scoring corrects this over time.

## 7. Rolling-origin validation

For each test year Y from 2012 to the last year with observed outcomes:

* **Train** on all country-months t with t + H ≤ December of Y−1 (outcomes known at the origin).
* **Test** on every country-month of year Y.

Metrics, pooled over all test years and per year: **Brier score**, **Brier skill score** against the base rate, **log loss**, **precision** and **recall** at a 50% threshold, **PR-AUC** (average precision), **ROC-AUC**, and **calibration** in ten equal-width probability bins. PR-AUC matters more than ROC-AUC here because most country-months have no event.

The same metrics are also reported for the **onset subset** (country-months with no state-based event in the previous 12 months) and the **ongoing subset**. Pooled scores are dominated by conflicts that continue; the onset subset shows how much genuine early warning the model gives.

## 8. Live evaluation

Every forecast is archived when made (`data/early-warning/archive/forecasts-YYYY-MM.csv` and the `ew_forecasts` table), with its model version and data cutoff. Once later UCDP releases cover its window, the next run marks it `resolved`, records the outcome and adds it to the live scores. These are genuine out-of-sample results. Re-running a month overwrites that month's forecasts (same `forecast_id`), so the archive never holds duplicates.

## 9. Uncertainty

Each probability carries an **80% interval**: the 10th–90th percentile across 25 refits of the published model on **country-cluster bootstrap** samples of the training data (whole countries resampled). It reflects estimation uncertainty only, not data revisions, model choice, or structural breaks. Calibration curves show how well the probabilities themselves can be trusted.

## 10. Every forecast record contains

country (ISO3) · forecast date · data cutoff · horizon (days) and window dates · target id · probability · 10th and 90th percentiles · uncertainty method · model version and model · validation summary · evaluation status (pending or resolved) and, once resolved, the outcome.

## 11. Alerts

Fixed rules, never manual: **warning** at a 90-day probability ≥ 60%, **watch** at ≥ 30%; a **rise** of 15 percentage points since the previous month; and an **observed onset**: UCDP events after 12 months without any. The thresholds are conventions for triage, not validated decision rules.

## 12. Comparison with VIEWS

VIEWS forecasts state-based fatalities, a different target. Its forecasts are stored and shown beside the lab's, but no score comparison is claimed until a compatible probability is available.

## 13. Planned next steps

Spatial features (neighbours' conflict, from GED coordinates and PostGIS), ACLED features once credentials exist, text features from news (spaCy or Transformers) after a validated design, an onset-only target for countries at peace, and conformal or Bayesian intervals.
