# Technical model documentation: `ew-cm-sb-1.0.0` (90-day horizon)

Audit date: 15 December 2026. Data cutoff of the results below: **31 October 2026**.
Every number in this document comes from the repository's own outputs: `data/early-warning/evaluation.json`, the run log `data/early-warning/last-run-log.txt`, and the per-forecast backtest file `data/early-warning/backtest-90d.csv`, which was produced for this audit by a real pipeline run (GitHub Actions run 49612646558, 15 December 2026, database writes switched off). That run reproduced the published validation scores to every decimal place, so the backtest file and the published scores describe the same model.

Status labels used throughout:

* **Tested**: implemented, and checked by an automated test or a real-data run whose output is in the repository.
* **Implemented**: in the code and running, but with no test that would catch it breaking.
* **Planned**: not built.

---

## 1. What exactly does the model predict?

> The probability that a country records **at least one UCDP state-based armed-conflict event** in the **three calendar months after the data cutoff month**.

![Timeline of one forecast](figures/fig0-target-timeline.png)

| Element | Definition | Status |
|---|---|---|
| Unit of analysis | Country-month. Each row describes what was knowable at the end of month *t*. | Tested |
| Outcome | 1 if at least one qualifying event has a `date_start` in months *t*+1, *t*+2 or *t*+3; otherwise 0. | Tested (`test_target_counts_only_future_months`) |
| "90 days" | Implemented as **three whole calendar months**, not 90 days counted from the day the forecast is issued. | Tested |
| Horizons | 30, 90 and 180 days = 1, 3 and 6 months. **Each horizon is a separate model.** | Tested |
| Output | A probability between 0 and 1, an 80% interval, the model version and the data cutoff. | Tested |

**What the probability is not.** It is not a forecast of war, escalation, intensity or fatalities. One clash with one death counts exactly the same as a full-scale invasion.

**Important timing caveat (finding of this audit).** UCDP publishes its monthly Candidate data with a delay. The October 2026 file was published on 21 November 2026 (`published_at` in `sources.json`), and the forecasts were issued on 15 December 2026. So a "90-day" forecast with cutoff 31 October covers 1 November 2026 to 31 January 2027, and **about half of that window had already passed when the forecast was made**. The true lead time from the issue date is closer to six or seven weeks than to 90 days. The documentation and the app should say this plainly (see improvement 1 in the [audit summary](README.md)).

## 2. What counts as a conflict event?

A row of the **UCDP Georeferenced Event Dataset (GED)** with `type_of_violence = 1`: an incident of lethal organised violence in which at least one side is the government of a state, belonging to a conflict that has reached at least 25 battle-related deaths in a calendar year (Sundberg and Melander, 2013). Final GED data (version 26.1, to the end of 2025) are extended by the monthly UCDP **Candidate** releases for 2026 (Hegre et al., 2020).

* Non-state violence (`type_of_violence = 2`) and one-sided violence against civilians (`= 3`) are **not** the target. They are used as features.
* An event is assigned to a country through GED's `country_id` (Gleditsch–Ward number), converted to ISO3.
* Cleaning (tested in `test_ged_cleaning_rejects_invalid_rows_and_duplicates`): rows with no date, impossible coordinates, negative deaths, an unknown violence type, or an end date before the start date are rejected; duplicate event ids are removed (139 in the latest run). Candidate events never overwrite final events (tested).
* If a monthly Candidate file is missing, later months are **not** used, so a gap can never be mistaken for a peaceful month (implemented; not unit-tested).

**Coding consequences an analyst must know (found in this audit):**

* Events in Gaza and the West Bank are assigned to **Israel** in GED (148 such events in August to October 2026 all carry ISO3 `ISR`). Palestine therefore always shows zero events and a near-zero forecast. This is a coding convention of the source, not evidence of peace.
* An event is located where it happens, not where the conflict "belongs". The October 2026 event that gives **Serbia** an "observed onset" alert is coded to the conflict *Israel: Islamic State* and took place at the Israeli embassy in Belgrade. Similarly, Houthi strikes into Saudi territory make Saudi Arabia a high-probability country, and one 2026 event located in the "Eastern Pacific" is assigned to the United States.

## 3. Which countries and territories are covered?

* **217 units**: every economy in the World Bank country list, with regional and income aggregates removed (tested: `test_world_bank_aggregates_are_dropped`).
* This includes about 40 small territories and micro-states (for example Aruba, Guam, Greenland, Monaco) as well as Kosovo and Palestine.
* **Taiwan is not included**, because it is not in the World Bank list.
* Countries that did not yet exist are still given rows from 2000 with zero events (for example South Sudan before July 2011, whose earlier fighting GED records under Sudan). These false zeros affect training data only; all test years start in 2012.

## 4. Historical period and datasets

| Dataset | Use | Period used | Access | Status |
|---|---|---|---|---|
| UCDP GED 26.1 + Candidate 26.0.1–26.0.10 | Target and conflict-history features | Events from 1989 (feature history); panel rows from January 2000 to October 2026; 435,863 events | Public download, no key | Tested (real run) |
| World Bank WDI (4 indicators) | Structural features | Annual, up to 2025 | Public API, no key | Tested (real run) |
| V-Dem (via Our World in Data) | Institutional features | Annual, up to 2025 | Public CSV, no key | Tested (real run) |
| GDELT 1.0 events and DOC news | Monitoring only, **not** in the model | Last 14 days | Public; news API refuses most requests from GitHub | Events tested; news failing |
| ACLED | Monitoring only, **not** in the model | – | Needs your myACLED credentials | Not running |
| VIEWS (`fatalities003`) | Shown beside our forecasts, **not** scored against them | Latest run | Public API | Tested (real run) |

## 5. Which variables influence the prediction?

Nineteen features, all measured at the end of month *t* (code: `pipeline/ewlab/panel.py`):

| Group | Features |
|---|---|
| State-based conflict history (10) | Events in the last 1, 3 and 12 months (log); fatalities in the last 1 and 12 months (log); any event in the last 1, 3 and 12 months; months since the last event (capped at 240); recency with a 12-month half-life |
| Other organised violence (3) | Non-state events, one-sided events and one-sided fatalities, last 12 months (log) |
| Structure, World Bank (4) | Log population, log GDP per capita, GDP growth, infant mortality |
| Institutions, V-Dem (2) | Electoral democracy index, liberal democracy index |

**What actually drives the forecasts.** The only importance measure the pipeline computes is the standardised coefficients of the logistic regression on the 90-day target. The five largest in absolute size are all conflict-history features: events in the last 12 months (+1.17), months since the last event (−0.96), recency (+0.88), events in the last 3 months (+0.71) and events last month (+0.50). Log population (+0.38) is the largest non-conflict feature. Because these features are strongly correlated with each other, individual coefficients should not be read as causal effects. No importance measure is computed for XGBoost, the published model (planned).

**Feature availability problem (finding of this audit).** For the live forecasts at the October 2026 cutoff, **infant mortality is missing for all 217 countries**, GDP per capita and GDP growth for 31, and the two V-Dem indices for 44. The code uses exactly the year *y*−1 and does not fall back to the most recent available year, and the World Bank had not yet published 2025 infant mortality. In the backtest, the same values were mostly present, because today's data fill those older years. So live forecasts are made with a different pattern of missing data from the one the model was trained and validated on. The effect is probably small, because these features carry little weight, but it has not been measured.

## 6. Which algorithm is used?

Four models are fitted for each horizon (code: `pipeline/ewlab/model.py`):

| Model | What it does | Role |
|---|---|---|
| Base rate ("climatology") | Predicts the training-period share of positive country-months for everyone | Floor that any model must beat |
| Persistence ("history") | Predicts the training-period share of positives within four cells: (event last month yes/no) × (event in last 12 months yes/no) | The serious baseline: "violence continues where it already is" |
| Logistic regression | Median imputation with missing-value flags, standardised features, L2 penalty (scikit-learn defaults) | Transparent statistical model |
| XGBoost | 300 gradient-boosted trees, depth 4, learning rate 0.05, row and column subsampling 0.8 (Chen and Guestrin, 2016) | Non-linear model |

The published model is whichever of logistic regression and XGBoost has the lower pooled Brier score in validation. **XGBoost was selected for all three horizons**, but the margin over logistic regression is very small (90 days: 0.0262 against 0.0267).

## 7. How is the probability calculated?

1. The production model is trained on **every** country-month whose 3-month outcome is already known (that is, months up to July 2026 for the October cutoff).
2. It is applied to each country's feature row for the cutoff month (October 2026). The model's output is the probability.
3. Probabilities are clipped to between 0.000001 and 0.999999.
4. **Interval:** the model is refitted 25 times on country-cluster bootstrap samples (whole countries drawn with replacement), and the 10th and 90th percentiles of the 25 refits form the "80% interval". It reflects estimation uncertainty only, not data errors, model choice or structural change.

**Two problems with the published numbers (findings of this audit):**

* **Horizons are not coherent.** A 6-month window contains the 3-month window, so P(event within 180 days) can never be lower than P(event within 90 days). Because each horizon is a separate model, **54 of the 217 countries** break this rule by more than one percentage point at the current cutoff. Examples: Brazil 64% (90 days) but 26% (180 days); Benin 56% but 27%.
* **The point estimate sometimes falls outside its own interval** (18 of 217 countries at 90 days; for example Afghanistan 99.95% with an interval of 99.77–99.94%). The point estimate comes from the full-data fit, the interval from bootstrap refits, and with only 25 refits the percentiles are coarse.

---

## 8. Does it work? Validation results

### 8.1 Design: rolling-origin validation

For each test year *Y* from 2012 to 2026, the models are trained only on country-months whose 3-month outcome window had closed by December of *Y*−1, and then tested on every country-month of year *Y*. Each forecast in the test set is therefore made by a model that could have existed at the time. There are 15 folds and 37,975 out-of-sample 90-day forecasts (6,421 positives, base rate 16.9%). The 2026 fold contains only January to July 2026 origins, scored against Candidate rather than final data.

### 8.2 Pooled results, 90-day horizon (out of sample)

| Model | Brier ↓ | Log loss ↓ | Precision @50% | Recall @50% | PR-AUC ↑ | ROC-AUC ↑ | Brier skill vs base rate |
|---|---|---|---|---|---|---|---|
| Base rate | 0.1413 | 0.4577 | – | 0.000 | 0.179 | 0.525 | 0.00 |
| Persistence | 0.0330 | 0.1257 | 0.945 | 0.774 | 0.886 | 0.959 | 0.77 |
| Logistic regression | 0.0267 | 0.0948 | 0.924 | 0.858 | 0.961 | 0.988 | 0.81 |
| **XGBoost (published)** | **0.0262** | **0.0936** | 0.927 | 0.866 | **0.962** | **0.988** | **0.81** |

Lower Brier score and log loss are better (Brier, 1950; Gneiting and Raftery, 2007). PR-AUC is emphasised over ROC-AUC because positives are rare, and ROC curves look flattering on imbalanced data (Saito and Rehmsmeier, 2015).

**Against the persistence baseline**, XGBoost's Brier skill is 1 − 0.0262/0.0330 = **0.21**: a real but modest improvement. It beats persistence in every one of the 15 test years.

![Brier score by subset](figures/fig1-brier-by-subset.png)

![Brier score by year](figures/fig3-brier-by-year.png)

### 8.3 Onsets versus ongoing conflict

The pooled score mixes two very different tasks. The pipeline reports them separately:

| Subset (90 days) | n | Positives | Persistence Brier | XGBoost Brier | XGBoost skill vs persistence | XGBoost PR-AUC |
|---|---|---|---|---|---|---|
| **Onset**: no state-based event in the previous 12 months | 30,136 | 340 (1.1%) | 0.0112 | 0.0103 | 0.08 | 0.158 |
| **Ongoing**: at least one event in the previous 12 months | 7,839 | 6,081 (77.6%) | 0.1167 | 0.0873 | 0.25 | 0.981 |

What this shows:

* Almost all of the model's accuracy comes from conflicts that are already under way. **69% of XGBoost's squared error** (and 73% of persistence's) comes from the ongoing subset, even though it is only a fifth of the rows. Most of the improvement over persistence lies in predicting *when ongoing conflicts go quiet* (1,758 such cases), not in spotting new ones.
* **Onsets are hard.** No onset-subset forecast ever reached 50%, so precision and recall at the 50% threshold are both zero. At lower thresholds:

| Onset subset, threshold | Flagged | Of which had an event | Recall | Precision |
|---|---|---|---|---|
| ≥ 30% | 17 | 6 | 1.8% | 35% |
| ≥ 10% | 399 | 87 | 25.6% | 22% |
| ≥ 5% | 1,012 | 139 | 40.9% | 14% |

* There is still a useful **ranking** signal: onset PR-AUC is 0.158, about fourteen times the 1.1% base rate, and onset ROC-AUC is 0.89. The persistence baseline has no onset signal at all (PR-AUC 0.010), because it gives every quiet country the same number.

### 8.4 Calibration

![Calibration](figures/fig2-calibration.png)

Over all country-months the model is well calibrated: in each 10-point bin, the observed share of events is close to the average forecast. **In the onset subset it is systematically too low.** Where it forecast 0.1% on average, 0.4% had events; where it forecast 1.8%, 2.8% did; where it forecast 16%, 21% did; and in the 87 cases between 20% and 40% (average 26%), 40% did. For a quiet country, a forecast should be read as a lower bound.

### 8.5 Other horizons (pooled, out of sample)

| Horizon | XGBoost Brier | Persistence Brier | XGBoost onset PR-AUC | Onset base rate |
|---|---|---|---|---|
| 30 days | 0.0235 | 0.0320 | 0.060 | 0.4% |
| 90 days | 0.0262 | 0.0330 | 0.158 | 1.1% |
| 180 days | 0.0308 | 0.0370 | 0.226 | 2.0% |

### 8.6 Live (genuinely real-time) results

**None yet.** All 651 archived forecasts are for the October 2026 cutoff, and none of their windows has closed. The first 30-day forecasts can be scored after UCDP publishes November 2026 data (expected around late December 2026); the first 90-day forecasts after the January 2027 data (expected around late February 2027). Until then, every performance number above is a backtest.

---

## 9. Examples of correct and incorrect predictions (backtest)

All from `backtest-90d.csv`: each probability was made by a model trained only on data available before that year. "Persistence" is the baseline's probability for the same row.

| Origin | Country | XGBoost | Persistence | What happened in the next 3 months (UCDP) | Verdict |
|---|---|---|---|---|---|
| Nov 2023 | Bangladesh | **43%** | 1% | 1 state-based event (2 deaths) in February 2024, after more than 12 quiet months | **Correct onset warning**, its best-ranked onset, but the event was very small |
| Jan 2023 | Sudan | **85%** | 42% | Events occurred (the war that began in April 2023 falls in the window) | **Correct, but for the wrong reason:** the model was responding to 10 low-level events in the previous year, not to signs of a major war. It would have said the same without the war. |
| Dec 2021 | Ukraine | **99.7%** | 94% | Events occurred | **Correct but trivial:** 167 events in the previous 12 months (the Donbas conflict). The model predicted continuation, not the February 2022 invasion. |
| Mar 2019 | Sudan | **99.6%** | 94% | No state-based events from April to June 2019 | **False alarm**: after the April 2019 change of government, UCDP recorded no state-based events until September |
| Jul 2020 | Armenia | **9.5%** | 41% | Events in September to November 2020 | **Under-warning**, and worse than the baseline. UCDP codes almost all of that war to Azerbaijan (121 events and about 7,500 deaths there from September to November 2020, against 8 events in Armenia), and the model gave Azerbaijan 93%. |
| Apr–Jun 2025 | Cambodia | **1%** | 1% | 7 events and 47 deaths in July 2025 (border fighting with Thailand) | **Missed onset**: an interstate clash after a long quiet period, with no warning in any feature. Thailand was rated 96–99%, but because of its separate long-running southern insurgency, not the border. |

Across the backtest: **323** country-months received ≥ 60% with no event following (false alarms at that level), and **280** country-months with an event had received < 10% (misses at that level). The worst misses all came from countries with no recent conflict history: Belgium and the Netherlands in 2015–16, Malaysia in 2012, Djibouti and Bahrain in 2025, and Jamaica in 2026. It is a useful exercise to look up those GED events and ask whether they are the kind of event an early-warning system should be judged on.

---

## References

Brier, G.W. (1950) 'Verification of forecasts expressed in terms of probability', *Monthly Weather Review*, 78(1), pp. 1–3.

Chen, T. and Guestrin, C. (2016) 'XGBoost: A scalable tree boosting system', in *Proceedings of the 22nd ACM SIGKDD International Conference on Knowledge Discovery and Data Mining*. New York: ACM, pp. 785–794.

Gneiting, T. and Raftery, A.E. (2007) 'Strictly proper scoring rules, prediction, and estimation', *Journal of the American Statistical Association*, 102(477), pp. 359–378.

Hegre, H., Croicu, M., Eck, K. and Högbladh, S. (2020) 'Introducing the UCDP Candidate Events Dataset', *Research & Politics*, 7(3).

Saito, T. and Rehmsmeier, M. (2015) 'The precision-recall plot is more informative than the ROC plot when evaluating binary classifiers on imbalanced datasets', *PLoS ONE*, 10(3), e0118432.

Sundberg, R. and Melander, E. (2013) 'Introducing the UCDP Georeferenced Event Dataset', *Journal of Peace Research*, 50(4), pp. 523–532.

*Hegre et al. (2020), Saito and Rehmsmeier (2015) and Sundberg and Melander (2013) were checked against publisher or repository records during this audit. Brier (1950), Chen and Guestrin (2016) and Gneiting and Raftery (2007) are standard references that were not re-checked online.*
