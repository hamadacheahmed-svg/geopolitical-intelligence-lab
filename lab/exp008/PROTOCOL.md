# EXP008: correcting the 180-day fault (pre-registered protocol)

Status: **lab only. Nothing here changes the production pipeline, the website or the database.**
Approved by Med on 2026-12-17 ("Approved for investigation and development of a correction. Treat this
as a methodology change ... Do not deploy until the correction has been independently tested and
explained."). This protocol is committed **before** the experiment first runs; the commit history is
the record of that order.

## 1. The fault

For the 31 October 2026 cutoff, Version 2 (model `ew-cm-sb-1.0.0`) gave 168 of 217 countries a lower
probability of at least one state-based event within 180 days than within 90 days (rounded to 4
decimals; 32 by more than 5 points). That is logically impossible: any event inside the first three
months is also inside the first six, so the 180-day probability can never be smaller.

## 2. Cause (established by EXP007, 2026-12-16, run 49679716912)

* **Main cause (large gaps).** The pipeline uses World Bank year *y* only from 1 July of *y*+1. From
  July 2026 it looks for 2025 values, and infant mortality for 2025 is not yet published for any
  country. In the training data a missing infant-mortality value mostly belongs to small territories
  that have never had conflict, so every country's live row looked like such a territory. The two
  horizons are separate models and reacted to that by different amounts. Carrying the last published
  value forward removed every gap above 5 points (32 to 0); dropping the variable did the same.
* **Secondary cause (small gaps).** Each horizon is fitted separately, so nothing forces the 180-day
  model to stay above the 90-day one. In past backtests 19 to 34% of country-months had a small
  inversion, almost always below 1 point.

## 3. Proposed correction (candidate `ew-cm-sb-1.1.0`)

* **C1. Carry annual indicators forward.** For the four World Bank and two V-Dem indicators, a missing
  value is replaced by the same country's most recent earlier value, for at most 36 months. Only past
  values are used, so nothing leaks from the future, and the rule applies identically to training rows
  and to the live forecast row.
* **C2. Make horizons coherent.** After forecasting, the 90-day probability is raised to the 30-day one
  where it is lower, and the 180-day probability to the (new) 90-day one. The same is done separately
  for the 10th and 90th percentile bounds. Probabilities are only ever raised to the shorter horizon's
  value, never invented.

Alternatives considered and not chosen now: dropping infant mortality (loses an informative variable
for every period, not just the gap); a conditional-hazard model that is coherent by construction
(EXP007 H1; a larger architectural change that would need its own evaluation).

## 4. Data

The frozen 15 December 2026 data vintage that reproduced the published forecasts in the Linux test
(branch `lab-linux-repro`, inputs checked against `lab/linux_repro/checksums.json`): UCDP GED 26.1 plus
Candidate 26.0.1 to 26.0.10 (downloaded from UCDP, checksums verified), World Bank, V-Dem and country
list as recorded. Cutoff 2026-10-31.

## 5. Pre-specified checks and pass rules

| Check | What is measured | Pass rule |
| --- | --- | --- |
| V1 Reproduction gate | Baseline (unchanged code) point forecasts vs the published ones | Every value within 0.01 and the same inversion set. Otherwise the run stops. |
| V2 Cause removed | Live forecasts at the cutoff | C1 alone: no country with the 180-day probability more than 5 points below the 90-day one. C1+C2: no inversion at all, for points and bounds. |
| V3 Accuracy not harmed | Rolling-origin validation 2012 to 2026, same folds and models as production, XGBoost | For every horizon, pooled Brier with C1 at most 1% (relative) above baseline. Onset subset (no event in the previous 12 months) at most 5% above. |
| V4 Coherence step does no harm | Out-of-sample backtest predictions paired by country-month across horizons | Brier of the 90 and 180-day predictions after C2 no higher than before (tolerance 0.00001). |
| V5 Alert impact | 90-day levels at the cutoff (watch 0.30, warning 0.60) | Reported only: every country whose level would change. |
| V6 Independent arithmetic | Brier recomputed with plain NumPy | Equal to scikit-learn's value within 1e-12. |

Unit tests on synthetic data check that C1 never uses a later value, respects the 36-month limit and
works per country, and that C2 only raises values and leaves coherent forecasts unchanged.

## 6. Decision rule

The correction is recommended for deployment only if V1 to V4 and V6 all pass. Even then nothing is
deployed without Med's explicit approval. Deployment would mean a new model version `ew-cm-sb-1.1.0`,
a changelog entry on the public methodology page, and keeping every forecast already issued by
`ew-cm-sb-1.0.0` unchanged in the archive. If any check fails, the result is reported as it is and the
correction is revised under a new protocol version.

## 7. Amendment v1.1 (2026-12-17, after run 1)

Run 1 (Actions run 50093321519, protocol v1.0) passed V1 to V4 and **failed V6**: scikit-learn gave a
Brier score of 0.026120712980628 and plain NumPy 0.026120712782895, a difference of 2e-10 against a
tolerance of 1e-12. Cause, checked by hand: XGBoost returns 32-bit probabilities and scikit-learn
computes the score in 32-bit arithmetic when given 32-bit input, while the NumPy check used 64-bit.
Given the same 64-bit input the two agree exactly. The failure is therefore in the design of the check,
not in the correction. Under v1.0's decision rule run 1's verdict stands as "NOT ALL PASS".

v1.1 changes V6 only: both calculations receive the same 64-bit copy of the probabilities (tolerance
still 1e-12), and the 32-bit difference is reported alongside. Every other check, threshold and input is
unchanged, and the run is repeated in full, which also shows whether V1 to V5 reproduce exactly.

## 8. Amendment v1.2 (2026-12-17): Jamaica and full validation, requested by Med

Med supports the correction in principle but asked, before any deployment, for: an explanation of
Jamaica's alert change and whether it is justified; validation across every affected forecast,
including calibration and alert-level changes; and preservation of version 1.0.0 and every issued
forecast. These analyses (`exp008b.py`) are fixed here before they run. They use the same frozen
inputs; nothing is deployed.

**Jamaica (90-day probability 26% to 46%).** Reported: its live feature values under both versions and
which were filled by C1 (and from which year); the model's per-feature contributions (XGBoost SHAP
values, log-odds) under both versions; its UCDP state-based event history; and its 90-day forecasts at
the seven previous October cutoffs (2019 to 2025), when the World Bank data were not missing.
The change is judged **justified** only if all three hold:
J1 the change is driven mainly by the carried-forward indicators (their summed contribution change is
larger than that of all other features together);
J2 the candidate value lies within 10 percentage points of the median of the seven earlier October
forecasts (it restores the model's usual view rather than creating a new one);
J3 in the backtest, candidate forecasts between 0.3 and 0.5 are not worse calibrated than baseline ones
(absolute gap between mean forecast and observed rate not larger by more than 0.02).
Otherwise the Jamaica alert is flagged for human review before any deployment, and the report says so.

**All affected forecasts.** For all 651 live forecasts: distribution of changes (C1, then C1+C2), the
20 largest, and the same contribution breakdown for every country whose alert level changes.

**Calibration.** For each horizon and for the onset subset: reliability tables (10 bins), expected
calibration error (bin-weighted absolute gap) and calibration-in-the-large (mean forecast minus
observed rate), baseline vs candidate (C1, and C1+C2 on paired rows). Pass rule K1: the candidate's
expected calibration error is not more than 10% (relative) or 0.002 (absolute, whichever is larger)
above baseline for any horizon.

**Alert levels in the backtest.** For the 90-day horizon over 2012 to 2026: a level-by-level table of
baseline against candidate, the observed event rate in each cell, and precision and recall at the watch
and warning thresholds for both. Pass rule K2: at each threshold, the candidate's F1 score is not lower
than baseline's by more than 0.01.

**Preservation.** Pass rule K3: the published 15 December snapshot and every file in
`data/early-warning/archive/` are byte-identical before and after the experiment.

## 9. Amendment v1.3 (2026-12-17): documented human review of Jamaica, requested by Med

Med: do not publish the candidate's 46% for Jamaica as a confirmed watch alert; verify the underlying data,
investigate the influence of the infant-mortality correction, and compare with independent indicators.
Version 1.0.0 stays active. `exp008c.py` reports, without pass/fail rules (this is input to a human
judgement, not a test):

1. **The event.** Every UCDP GED or Candidate record for Jamaica since 2015, as released (date, type of
   violence, sides, fatality estimates, location, precision, source headline, dataset version).
2. **The indicator.** Jamaica's World Bank infant-mortality series as frozen, and which year C1 carries
   forward.
3. **Sensitivity.** Jamaica's 90-day probability under: v1.0.0; C1; infant mortality dropped from the model
   (EXP007 H2b); infant mortality set to the Latin America and Caribbean median of the same year; and the
   bootstrap 80% interval under C1.
4. **Empirical base rate.** In 2000 to 2026, how often did a country-month with exactly one state-based
   event in the previous 12 months, none in the previous 3 months, and none in the 120 months before that
   year, see an event within the next 90 days? With the number of cases.
5. **Independent indicators** (from the committed snapshot, read outside this script): VIEWS's own
   forecast for Jamaica and GDELT event counts.
