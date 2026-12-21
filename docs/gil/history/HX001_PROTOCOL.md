# HX001 protocol v1.0: does conflict history before 1989 improve forecasts of intrastate armed conflict?

Status: **frozen on 18 December 2026, before any HX001 result existed.** Any change that can
affect results (data, features, models, origins, metrics or decision rules) needs a new protocol
version, and the reason must be written down here. Lab only: nothing is published, the
production model ew-cm-sb-1.0.0 and its forecasts are not touched.

## 1. Question

GIL's production model starts its history in 1989 (UCDP GED) and behaves mostly like
persistence: it knows where fighting is now, and it is weak on *new* conflicts (Phase 2 audit:
the watch threshold caught 6 of 340 onsets). The historical database is meant to fix this.
HX001 asks the narrowest useful version of that claim:

> Does remembering a state's full conflict history since 1946 improve out-of-sample forecasts
> of intrastate armed conflict, compared with an otherwise identical model that remembers only
> the last ten years?

If long memory does not help even here, where the historical signal (conflict recurrence) is
best documented in the literature, it is unlikely to help elsewhere without new kinds of data.

## 2. Data

| Item | Choice |
| --- | --- |
| Outcome source | UCDP/PRIO Armed Conflict Dataset **26.1** (CC BY 4.0), 1946–2025 |
| Units | Gleditsch-Ward independent states, one row per state-year in which the state existed for at least one day (`http://ksgleditsch.com/data/iisystem.dat`). States that did not exist are not rows, so they are never scored as "no conflict". |
| Event | `intra` = 1 if an intrastate or internationalised intrastate conflict (ACD types 3 and 4, ≥ 25 battle deaths) was located in the state (`gwno_loc`) that year |
| Provenance | URL, SHA-256, size and server date of both files are written to `provenance.jsonl` in the run output and printed in the job log |

Known limitations, accepted in advance:

* **Left censoring.** ACD starts in 1946. For states older than that, conflicts before 1946 are
  invisible, so "long memory" means "since 1946 or since independence".
* **Threshold.** Conflicts below 25 battle deaths a year are not events.
* **Retrospective coding.** ACD 26.1 is today's view of the past; analysts in 1970 did not have
  this dataset. HX001 tests whether the *information* in history is predictive, not whether a
  1970 analyst could have produced these forecasts.

## 3. Targets and origins

* A forecast issued at the end of year *T* is for "at least one intrastate conflict-year in
  *T+1 … T+h*", with **h = 5 (primary)** and h = 1 (secondary).
* Origins: **1960** to **2025 − h**.
* Training at origin *T* uses only rows dated *t* with *t + h ≤ T* (the whole outcome window
  was already observed). Test rows are those dated *T*.
* **Publication lag (primary = 1 year).** ACD for year *T* appears around June of *T+1*, so all
  ACD-derived features are shifted by one year: a forecast issued at the end of *T* uses conflict
  status up to *T − 1*. Sensitivity run: lag 0 (as if current-year status were known from
  monitoring). The primary result is lag 1, h = 5.

## 4. Models (all refitted at every origin)

| Name | Role | Inputs |
| --- | --- | --- |
| climatology | baseline | mean event rate of the training rows |
| persistence | baseline | logistic regression on current conflict status only |
| short_logit | comparison | logistic regression on the **short-memory** set: `intra`, `intra_war`, `inter`, years since the last conflict-year capped at 10, number of conflict-years in the last 10 |
| long_logit | **test** | short-memory set **plus** uncapped years since the last conflict-year, "never had a conflict since 1946", share of observed years in conflict, number of past episodes, state age |
| long_xgb | exploratory | XGBoost (depth 3, 300 trees, learning rate 0.05, subsample 0.8) on the long-memory set |

Missing values (first rows of a state after the lag) are filled with the training median.
Seed 20261218.

## 5. Metrics

For every model, on all test cases and on **onset cases** (no intrastate conflict in *T* or
*T − 1*): Brier score, Brier skill against climatology and against the best baseline with 95%
country-cluster bootstrap intervals (1,000 draws), AUC, log loss, alerts, false alarms, missed
events, precision and recall at thresholds 0.1, 0.3 and 0.5, calibration in ten bins, lead time
before onsets at thresholds 0.1 and 0.3, and Brier by region and by decade.

## 6. Decision rules (fixed now)

**H1 (main hypothesis).** On onset cases, primary run (lag 1, h = 5), compute the Brier skill of
`long_logit` against `short_logit` with a 95% country-cluster bootstrap interval.

* lower bound > 0: **SUPPORTED** (long memory adds out-of-sample information);
* upper bound < 0: **CONTRADICTED** (long memory makes forecasts worse);
* otherwise: **INCONCLUSIVE**.

H1 is reported for the other three runs as well, but only the primary run decides it.

**Publication gate (all GIL historical models).** A model's probabilities may be shown
publicly only if, on all out-of-sample cases: (1) skill against climatology has a 95% interval
entirely above 0; (2) skill against the best baseline has a 95% interval entirely above 0;
(3) its mean forecast is within 25% (relative) of the observed rate. HX001 is a lab experiment:
even a model that passes is **not** published or deployed without Med's explicit approval and a
separate production protocol.

## 7. What the result can and cannot show

* A supported H1 shows that past conflict carries predictive information beyond the last
  decade. It does **not** show that past conflict *causes* new conflict: history may stand in
  for unmeasured, slow-moving conditions (state capacity, exclusion, geography).
* An inconclusive or contradicted H1 is a valid, publishable lab finding. It would point GIL
  towards new kinds of historical data (Archigos leader changes, V-Dem regime episodes, Maddison
  income shocks) rather than longer memory of the same outcome.
* No result here changes production. Any change to model ew-cm-sb needs Med's approval.

## 8. Execution

`python -m ewlab.history hx001 OUT_DIR`, run by `.github/workflows/lab-history.yml` on GitHub
Actions (the data hosts are not reachable from the development container). The job is
read-only: it writes no database rows, commits nothing and uses no secrets. Results are printed
in the job log between `=====HX001 RESULTS JSON BEGIN=====` and `END` markers.
