# EXP002 forecast evaluation — 20261215T214227Z-exp002-99897c

**Status:** experimental

## 1. Published forecast validation
- Snapshot: passed (651 rows); warnings: ['5 point forecasts fall outside their own p10-p90 interval']
- Supabase (read-only): {"supabase_rows_total": 651, "latest_rows": 651, "matched_rows": 651, "max_abs_probability_difference": 0.0, "same_data_cutoff": true}

## 2. Prospective scoring
- {"resolved_forecasts": 0, "note": "No V2 forecast window has closed and been resolved yet; nothing to score."}

## 3. Historical out-of-sample, 30-day target (lab benchmarks, recomputed)

| Model | n | Brier | Log loss | ROC AUC | Brier skill vs climatology |
|---|---|---|---|---|---|
| lab climatology | 33201 | 0.1236 | 0.4134 | 0.5139 | 0.000 |
| lab persistence | 33201 | 0.0365 | 0.1524 | 0.9171 | 0.705 |
| lab lab_logit | 33201 | 0.0259 | 0.0918 | 0.9803 | 0.791 |

Independent recomputation in R (R_SCORE_OK verification 1.45 scoringRules 1.1.3): largest difference from Python 1.9e-11, agrees: True

### Mean yearly Brier score, lab vs V2 reported, test years 2014-2026 (lower is better)

| Model | Mean Brier |
|---|---|
| V2 xgb | 0.0244 |
| V2 logit | 0.0247 |
| lab logit | 0.0261 |
| V2 history | 0.0333 |
| lab persistence | 0.0367 |
| lab climatology | 0.1239 |
| V2 climatology | 0.1247 |

Per-year table: `brier_by_year_lab_vs_v2.csv`. Calibration: `reliability_lab_logit.csv`.

## Limitations
- Lab and V2 backtests use the same test years but not necessarily identical rows, so compare levels, not tiny gaps.
- No prospective (live) scores exist until V2 forecast windows close and are resolved.
- Conflict persistence makes every model look good on Brier; skill vs persistence is the more honest yardstick.
- All numbers are experimental research outputs, not confirmed predictions.
