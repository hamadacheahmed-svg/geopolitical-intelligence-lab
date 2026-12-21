# EXP002 forecast evaluation — 20261221T131448Z-exp002-12dc17

**Status:** experimental

## 1. Published forecast validation
- Snapshot: passed (651 rows); warnings: ['11 point forecasts fall outside their own p10-p90 interval']
- Supabase (read-only): {"supabase_rows_total": 1302, "latest_rows": 651, "matched_rows": 651, "max_abs_probability_difference": 0.0, "same_data_cutoff": true}

## 2. Prospective scoring
- {"resolved_forecasts": 217, "by_horizon": {"30": {"n": 217, "positives": 38, "base_rate": 0.17511520737327188, "brier": 0.03361137907834101, "log_loss": 0.10932676440291855, "roc_auc": 0.987797706556895, "murphy_reliability": 0.005268350487132918, "murphy_resolution": 0.11532635114399556, "murphy_uncertainty": 0.14444987151988786, "murphy_brier_from_decomposition": 0.034391870863025226}}}

## 3. Historical out-of-sample, 30-day target (lab benchmarks, recomputed)

| Model | n | Brier | Log loss | ROC AUC | Brier skill vs climatology |
|---|---|---|---|---|---|
| lab climatology | 33418 | 0.1238 | 0.4137 | 0.5145 | 0.000 |
| lab persistence | 33418 | 0.0365 | 0.1523 | 0.9172 | 0.705 |
| lab lab_logit | 33418 | 0.0259 | 0.0919 | 0.9807 | 0.790 |

Independent recomputation in R (R_SCORE_OK verification 1.45 scoringRules 1.1.3): largest difference from Python 2.2e-11, agrees: True

### Mean yearly Brier score, lab vs V2 reported, test years 2014-2026 (lower is better)

| Model | Mean Brier |
|---|---|
| V2 xgb | 0.0244 |
| V2 logit | 0.0247 |
| lab logit | 0.0260 |
| V2 history | 0.0332 |
| lab persistence | 0.0366 |
| lab climatology | 0.1240 |
| V2 climatology | 0.1248 |

Per-year table: `brier_by_year_lab_vs_v2.csv`. Calibration: `reliability_lab_logit.csv`.

## Limitations
- Lab and V2 backtests use the same test years but not necessarily identical rows, so compare levels, not tiny gaps.
- No prospective (live) scores exist until V2 forecast windows close and are resolved.
- Conflict persistence makes every model look good on Brier; skill vs persistence is the more honest yardstick.
- All numbers are experimental research outputs, not confirmed predictions.
