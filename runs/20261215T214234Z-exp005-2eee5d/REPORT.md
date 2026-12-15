# EXP005 quality-control scorecard

Probabilities only. No label below means a forecast is confirmed; the strongest label is 'prospectively supported'.

**Live record:** 0 resolved of 651 issued V2 forecasts.

## Version 2 backtest, 90-day horizon (V2's own predictions, re-scored independently)

37,975 predictions, 217 countries, base rate 0.169.

| Model | Brier | Skill vs climatology | AUC | Calibration slope | CITL | ECE | Spiegelhalter p | Gate |
|---|---|---|---|---|---|---|---|---|
| V2 climatology | 0.1413 | 0.000 | 0.525 | 1.39 | 0.24 | 0.0309 | 0.000 | benchmark |
| V2 history | 0.0330 | 0.767 | 0.959 | 1.00 | 0.14 | 0.0057 | 0.248 | benchmark |
| V2 logit | 0.0267 | 0.811 | 0.988 | 0.98 | 0.25 | 0.0062 | 0.000 | provisional |
| V2 xgb | 0.0262 | 0.815 | 0.988 | 0.91 | 0.22 | 0.0063 | 0.000 | provisional |

**Paired Brier comparisons** (negative = first model better; 95% CI from country bootstrap):

| A vs B | Mean difference | 95% CI | p (clustered) | Verdict |
|---|---|---|---|---|
| V2 climatology vs V2 history | 0.10837 | [0.08019, 0.13846] | 0.000 | B better |
| V2 climatology vs V2 logit | 0.11467 | [0.08591, 0.14567] | 0.000 | B better |
| V2 climatology vs V2 xgb | 0.11516 | [0.08642, 0.14591] | 0.000 | B better |
| V2 history vs V2 logit | 0.00629 | [0.00480, 0.00810] | 0.000 | B better |
| V2 history vs V2 xgb | 0.00679 | [0.00493, 0.00904] | 0.000 | B better |
| V2 logit vs V2 xgb | 0.00049 | [-0.00035, 0.00136] | 0.266 | no significant difference |

**Onset subset** (no state-based event in the previous 12 months): 30,136 rows, 340 onsets.

| Model | Brier | Skill vs climatology | AUC |
|---|---|---|---|
| V2 climatology | 0.02723 | 0.000 | 0.573 |
| V2 history | 0.01116 | 0.590 | 0.426 |
| V2 logit | 0.01048 | 0.615 | 0.888 |
| V2 xgb | 0.01028 | 0.623 | 0.891 |

- **V2 logit: provisional.** Do not use for public claims. Failed: Calibration-in-the-large between -0.2 and 0.2 (log-odds)

- **V2 xgb: provisional.** Do not use for public claims. Failed: Calibration-in-the-large between -0.2 and 0.2 (log-odds)

## Lab benchmarks, 30-day horizon

33,201 predictions, 217 countries, base rate 0.144.

| Model | Brier | Skill vs climatology | AUC | Calibration slope | CITL | ECE | Spiegelhalter p | Gate |
|---|---|---|---|---|---|---|---|---|
| lab climatology | 0.1236 | 0.000 | 0.514 | 0.51 | 0.12 | 0.0140 | 0.000 | benchmark |
| lab persistence | 0.0365 | 0.705 | 0.917 | 1.00 | 0.06 | 0.0020 | 0.899 | benchmark |
| lab logit | 0.0259 | 0.791 | 0.980 | 1.00 | -0.01 | 0.0033 | 0.624 | historically validated |

**Paired Brier comparisons** (negative = first model better; 95% CI from country bootstrap):

| A vs B | Mean difference | 95% CI | p (clustered) | Verdict |
|---|---|---|---|---|
| lab climatology vs lab persistence | 0.08710 | [0.06235, 0.11396] | 0.000 | B better |
| lab climatology vs lab logit | 0.09772 | [0.07206, 0.12564] | 0.000 | B better |
| lab persistence vs lab logit | 0.01062 | [0.00792, 0.01371] | 0.000 | B better |

**Onset subset** (no state-based event in the previous 12 months): 26,105 rows, 109 onsets.

| Model | Brier | Skill vs climatology | AUC |
|---|---|---|---|
| lab climatology | 0.02007 | 0.000 | 0.587 |
| lab persistence | 0.00449 | 0.776 | 0.497 |
| lab logit | 0.00416 | 0.793 | 0.454 |

- **lab logit: historically validated.** Out-of-sample history supports it; only 0 resolved live forecasts (need 100). Present as experimental probabilities.

Gate criteria (fixed in advance):
- Brier better than climatology, country-bootstrap 95% CI excludes 0
- Brier better than the naive conflict-history benchmark, 95% CI excludes 0
- Recalibration slope between 0.8 and 1.25
- Calibration-in-the-large between -0.2 and 0.2 (log-odds)
- Expected calibration error at most 0.02
- Prospective: at least 100 resolved live forecasts with positive skill

Figures: `reliability_v2_90d.png`, `reliability_lab_30d.png`. Full numbers: `scorecard.json`.
