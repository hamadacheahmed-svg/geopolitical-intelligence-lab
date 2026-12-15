# Phase 4: Quality control

**Date:** 15 December 2026 · **Branch:** `v3-local-lab` · **Environment:** `geolab`
**Production untouched.** Version 2's row-level backtest predictions were *read* (not changed) from Git ref `origin/claude/project-thread-mtd9m2`, commit `95a8839`, because that V2 change is not yet merged into `main`.

## 1. What was built

| Requirement | Implementation | Where |
|---|---|---|
| Reproducible pipelines | `geolab reproduce <run>` restores the archived input bytes, re-runs the experiment and compares every number (relative tolerance 10⁻⁹) | `geolab/reproduce.py` |
| Automated data validation | Validation rules run before every experiment (Phase 2); failures stop the run | `geolab/validation.py` |
| Statistical testing | Paired loss-difference tests (Brier and log loss) with **country-clustered** standard errors, and a 2,000-draw **country block bootstrap** CI | `geolab/stat_tests.py` |
| Forecast calibration | Recalibration slope and intercept, calibration-in-the-large, expected calibration error, Spiegelhalter Z, reliability diagrams | `geolab/stat_tests.py` |
| Historical out-of-sample evaluation | V2's own 37,975 rolling-origin predictions (90-day) re-scored independently; lab benchmarks (30-day) recomputed | EXP005 |
| Prospective scoring | Reads resolved V2 forecasts from the local forecast archive; ready, but 0 resolved so far | EXP005, `forecast_archive.py` |
| Independent model comparisons | Every pair of models compared on identical rows, overall and on the **onset subset** (no conflict in the previous 12 months) | EXP005 |
| Never present unvalidated forecasts as confirmed | Release gate with criteria fixed in advance. Labels: `provisional` → `historically validated` → `prospectively supported`. There is no "confirmed" label. | `geolab/gate.py` |
| Error logging and recovery | Failed app launches retried (2 s, 5 s, 10 s back-off); each run logged; one failing step never stops the others; QC summary records every failure | `engines/base.py`, `qc.py` |

**One command:** `python -m geolab qc` archives forecasts and checks history integrity, runs all five experiments, verifies every run, and re-runs EXP005 from archived inputs. First cycle: **8 of 8 steps passed**; 10 runs verified; reproduction **identical** on 615 values.

Tests: 45 fast tests pass (plus the engine tests from earlier phases). New tests cover: an identical forecast shows no difference; true probabilities beat climatology; clustered SEs exceed naïve SEs under clustering; calibration catches systematic under-forecasting; the gate never outputs "confirmed"; the reproduction comparison detects a changed value; a launch failing twice then succeeding is recovered.

## 2. Findings about Version 2 (the substance)

### 2.1 Discrimination and skill: strong, and mostly from conflict history

| 90-day horizon, 2012–2026 | Brier | Skill vs climatology | AUC |
|---|---|---|---|
| Climatology | 0.1413 | 0 | 0.525 |
| History (naïve) | 0.0330 | 0.767 | 0.959 |
| V2 logit | 0.0267 | 0.811 | 0.988 |
| V2 XGBoost | 0.0262 | 0.815 | 0.988 |

- Both V2 models beat the naïve history benchmark significantly (Brier difference ≈ 0.0063–0.0068, 95% CI excludes zero).
- **XGBoost is not significantly better than logit** (difference 0.0005, CI −0.0004 to 0.0014, p = 0.27). The simpler, more interpretable model is statistically as good.
- Most skill comes from persistence: history alone achieves 0.767 of the 0.815 skill.

### 2.2 Onset: where early warning matters most

On the 30,136 country-quarters with **no** state-based conflict in the previous 12 months (340 onsets):

| Model | Brier | Skill vs climatology | AUC |
|---|---|---|---|
| History (naïve) | 0.0112 | 0.590 | 0.426 |
| V2 logit | 0.0105 | 0.615 | 0.888 |
| V2 XGBoost | 0.0103 | 0.623 | 0.891 |

The V2 models rank onset risk well (AUC ≈ 0.89, where naïve history cannot rank at all). This is the most policy-relevant evidence of genuine early-warning value. Caveat: 340 onsets is a small number of events, many concentrated in a few countries.

### 2.3 Calibration: a small but systematic under-forecast

![V2 reliability, 90-day](figures/reliability_v2_90d.png)

- Overall, V2 forecasts average **16.4%** while the observed rate is **16.9%**. Under-forecasting is visible in the 10–40% range: forecasts of about 15% were followed by conflict about 19% of the time.
- The gap widens in recent years: in 2026 the observed rate was 20.8% against 18.5–19.3% forecast. One reading is that conflict prevalence is rising faster than models trained on earlier years expect. That is a hypothesis to test, not a finding.
- Recalibration slopes are good (logit 0.98, XGBoost 0.91), so the ranking is sound and the problem is mainly **level**, not spread.

### 2.4 Release-gate result

| Model | Label | Reason |
|---|---|---|
| V2 logit (90-day) | **provisional** | Fails calibration-in-the-large (+0.25 log-odds; criterion ±0.2) |
| V2 XGBoost (90-day) | **provisional** | Fails calibration-in-the-large (+0.22 log-odds) |
| Lab logit (30-day) | historically validated | Passes all historical criteria; no live record |

No model can be `prospectively supported` yet: 0 of 651 live forecasts have resolved.

## 3. A decision for Med: the calibration-in-the-large criterion

The gate criteria were fixed before results were seen, and the result above stands. On reflection, though, the ±0.2 **log-odds** threshold is harsh for very sharp forecasts. Most V2 probabilities sit near 0 or 1, where a large log-odds shift moves the average probability very little. Here, +0.22 log-odds corresponds to an average gap of only 0.5 percentage points.

Options:

1. **Keep the criterion** (strict). V2 stays `provisional` until its level calibration improves, for example through recalibration in V2 itself, which would be a production change needing separate approval.
2. **Replace it, prospectively,** with an average-probability gap of at most 1 percentage point (still requiring Spiegelhalter p ≥ 0.01). That change would be recorded with today's date and applied only from the next QC cycle, never back-dated. Under it V2 would still fail the Spiegelhalter part with these 38,000 rows, so the label would not change automatically.

My recommendation is option 1 for now. The under-forecast is real (visible in the diagram and in recent years), and the honest label is "provisional on calibration, strong on discrimination".

**Decision (15 December 2026, Med): keep the strict criterion (option 1).** The gate thresholds in `lab/geolab/gate.py` are unchanged. Any future change must be recorded here with its date and applied only from the next QC cycle onwards.

## 4. Limitations

- **Pseudo out-of-sample:** V2's backtest builds features from today's data vintages, so real-time performance may be somewhat worse.
- **Dependence:** overlapping 90-day windows make neighbouring months strongly dependent. Clustering by country handles within-country dependence, but not shocks that hit many countries at once, such as global trends.
- **Onset results** rest on 340 events and should be reported with that caveat.
- **Different horizons:** the lab benchmarks (30-day) and V2's exported backtest (90-day) cannot be compared head to head. V2's 30-day row-level predictions are not exported.

## 5. Routine (automated, option A chosen by Med on 15 December 2026)

**GitHub Actions** (`.github/workflows/lab-qc.yml`) runs every Monday, as soon as the production pipeline finishes successfully, and can also be started by hand (Actions → "Lab quality control (weekly)" → Run workflow). It:

- archives the forecasts and checks history integrity;
- runs the lab tests, EXP002 (with the R cross-check) and EXP005;
- verifies the runs and reproduces EXP005 from its archived inputs.

It reads production only, with the publishable key in the GitHub secret `LAB_SUPABASE_PUBLISHABLE_KEY`, and saves everything to the separate `lab-qc` branch. It never writes to `main` or Supabase, and the production workflow is unchanged. The summary appears on the run's page. A red run means one step failed. A failed `archive-forecasts + integrity` line means production history changed and should be investigated first.

The laptop-only checks (SPSS, Stata, ArcGIS, Neo4j: EXP001, EXP003, EXP004) are not automated. Run `python -m geolab qc` on the laptop when you want them, for example once a month.
