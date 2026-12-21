# EXP005 quality-control scorecard

Probabilities only. No label below means a forecast is confirmed; the strongest label is 'prospectively supported'.

**Live record:** 217 resolved of 1302 issued V2 forecasts.

## Version 2 backtest, 90-day horizon (V2's own predictions, re-scored independently)

38,192 predictions, 217 countries, base rate 0.169.

| Model | Brier | Skill vs climatology | AUC | Calibration slope | CITL | ECE | Spiegelhalter p | Gate |
|---|---|---|---|---|---|---|---|---|
| V2 climatology | 0.1415 | 0.000 | 0.526 | 1.41 | 0.24 | 0.0311 | 0.000 | benchmark |
| V2 history | 0.0331 | 0.766 | 0.958 | 1.00 | 0.14 | 0.0057 | 0.224 | benchmark |
| V2 logit | 0.0268 | 0.811 | 0.988 | 0.97 | 0.26 | 0.0064 | 0.000 | provisional |
| V2 xgb | 0.0263 | 0.814 | 0.988 | 0.90 | 0.25 | 0.0064 | 0.000 | provisional |

**Paired Brier comparisons** (negative = first model better; 95% CI from country bootstrap):

| A vs B | Mean difference | 95% CI | p (clustered) | Verdict |
|---|---|---|---|---|
| V2 climatology vs V2 history | 0.10841 | [0.08022, 0.13848] | 0.000 | B better |
| V2 climatology vs V2 logit | 0.11470 | [0.08594, 0.14566] | 0.000 | B better |
| V2 climatology vs V2 xgb | 0.11513 | [0.08645, 0.14596] | 0.000 | B better |
| V2 history vs V2 logit | 0.00628 | [0.00476, 0.00807] | 0.000 | B better |
| V2 history vs V2 xgb | 0.00672 | [0.00491, 0.00899] | 0.000 | B better |
| V2 logit vs V2 xgb | 0.00044 | [-0.00040, 0.00128] | 0.313 | no significant difference |

**Onset subset** (no state-based event in the previous 12 months): 30,293 rows, 343 onsets.

| Model | Brier | Skill vs climatology | AUC |
|---|---|---|---|
| V2 climatology | 0.02728 | 0.000 | 0.574 |
| V2 history | 0.01120 | 0.589 | 0.425 |
| V2 logit | 0.01053 | 0.614 | 0.885 |
| V2 xgb | 0.01031 | 0.622 | 0.891 |

- **V2 logit: provisional.** Do not use for public claims. Failed: Calibration-in-the-large between -0.2 and 0.2 (log-odds)

- **V2 xgb: provisional.** Do not use for public claims. Failed: Calibration-in-the-large between -0.2 and 0.2 (log-odds)

## Lab benchmarks, 30-day horizon

33,418 predictions, 217 countries, base rate 0.144.

| Model | Brier | Skill vs climatology | AUC | Calibration slope | CITL | ECE | Spiegelhalter p | Gate |
|---|---|---|---|---|---|---|---|---|
| lab climatology | 0.1238 | 0.000 | 0.514 | 0.53 | 0.12 | 0.0137 | 0.000 | benchmark |
| lab persistence | 0.0365 | 0.705 | 0.917 | 1.01 | 0.05 | 0.0019 | 0.690 | benchmark |
| lab logit | 0.0259 | 0.790 | 0.981 | 1.00 | -0.02 | 0.0033 | 0.500 | historically validated |

**Paired Brier comparisons** (negative = first model better; 95% CI from country bootstrap):

| A vs B | Mean difference | 95% CI | p (clustered) | Verdict |
|---|---|---|---|---|
| lab climatology vs lab persistence | 0.08727 | [0.06262, 0.11410] | 0.000 | B better |
| lab climatology vs lab logit | 0.09782 | [0.07218, 0.12571] | 0.000 | B better |
| lab persistence vs lab logit | 0.01056 | [0.00788, 0.01365] | 0.000 | B better |

**Onset subset** (no state-based event in the previous 12 months): 26,260 rows, 109 onsets.

| Model | Brier | Skill vs climatology | AUC |
|---|---|---|---|
| lab climatology | 0.02019 | 0.000 | 0.584 |
| lab persistence | 0.00448 | 0.778 | 0.497 |
| lab logit | 0.00413 | 0.795 | 0.470 |

- **lab logit: historically validated.** Out-of-sample history supports it; only 0 resolved live forecasts (need 100). Present as experimental probabilities.

Gate criteria (fixed in advance):
- Brier better than climatology, country-bootstrap 95% CI excludes 0
- Brier better than the naive conflict-history benchmark, 95% CI excludes 0
- Recalibration slope between 0.8 and 1.25
- Calibration-in-the-large between -0.2 and 0.2 (log-odds)
- Expected calibration error at most 0.02
- Prospective: at least 100 resolved live forecasts with positive skill

Figures: `reliability_v2_90d.png`, `reliability_lab_30d.png`. Full numbers: `scorecard.json`.
