---
title: How far can GIL's first conflict forecasting model be trusted?
type: Technical note
date: 2026-12-17
status: draft
reference: GIL-TN-2026-001
summary: GIL's model ew-cm-sb-1.0.0 forecasts where armed conflict will continue far better than a base rate, but adds only modest skill over a simple persistence rule and almost never anticipates new conflicts. Its forecasts should be read as a structured baseline, not as warnings of new crises.
confidence: High (for the evaluation results); the judgements on use are GIL's
data_cutoff: 2026-10-31
corrections: None.
---

## Key judgements

1. **The model is a good guide to where state-based armed conflict will continue** (high confidence). In out-of-sample tests from 2012 to 2026 its 90-day Brier score was 0.0262, against 0.1413 for a constant base rate.
2. **Most of that skill comes from conflict history** (high confidence). A persistence baseline that uses only whether a country had conflict last month and in the last 12 months scores 0.0330. The model improves on it by about a fifth.
3. **The model almost never anticipates new conflicts** (high confidence). Of 340 onsets in the backtest (country-months with conflict after 12 quiet months), it reached GIL's watch threshold of 30% in 6 cases. The highest probability it gave to any onset that then occurred was 43%.
4. **The current run has a known defect at the 180-day horizon** (high confidence). For 168 of 217 countries the 180-day probability is below the 90-day probability, which is logically impossible for nested windows; 54 differ by a percentage point or more. GIL's investigation links the larger cases to a World Bank indicator that is missing for all countries in the latest months. A fix has been prepared but not applied.

## What the model forecasts

The target is narrow by design: at least one state-based armed-conflict event recorded by the Uppsala Conflict Data Program (UCDP) in a country within 30, 90 or 180 days after the data cutoff. It does not forecast escalation, intensity, coups, terrorism, unrest or economic crises.

## Evidence

All figures below come from the evaluation files published with the pipeline run of 15 December 2026 (data to 31 October 2026), and from the 37,975 out-of-sample predictions in `data/early-warning/backtest-90d.csv`.

| 90-day horizon, 2012–2026 | Brier score (lower is better) |
| ------------------------- | ----------------------------- |
| Base rate                 | 0.1413                        |
| Persistence baseline      | 0.0330                        |
| Logistic regression       | 0.0267                        |
| GIL model (XGBoost)       | 0.0262                        |

At the warning threshold (60%), the model's alerts came true about 94% of the time, but it missed 1,036 country-months in which conflict did occur, and it caught none of the 340 onsets.

## What this means for users

- Treat high probabilities as confirmation that an existing conflict is expected to continue, not as news.
- Treat low probabilities with caution in countries showing new tension: the model is structurally blind to onsets. GIL's "observed onset" alerts, which flag the first recorded events after a quiet year, are a better early signal than the model for such cases.
- Prefer the 90-day forecast over the 180-day one until the horizon defect is fixed.
- The model has no live track record yet. The first forecasts will be scored once UCDP publishes data covering their windows.

## Alternative interpretations

A more favourable reading is that continuation forecasts are themselves useful for humanitarian planning, and that a 20% gain over persistence is not trivial at the scale of 217 countries. A less favourable reading is that the gain over persistence partly reflects the use of preliminary UCDP data and may shrink under live conditions. Only the live track record can settle this.

## What would change these judgements

A model that raised onset detection substantially in pre-registered out-of-sample tests, or a live record that differed markedly from the backtest.

## Sources

Hegre, H., Croicu, M., Eck, K. and Högbladh, S. (2020) 'Introducing the UCDP Candidate Events Dataset', _Research & Politics_, 7(3).

Sundberg, R. and Melander, E. (2013) 'Introducing the UCDP Georeferenced Event Dataset', _Journal of Peace Research_, 50(4), pp. 523–532.

Geopolitical Intelligence Lab (2026) _Pipeline evaluation output, run cc3f36bd, data to 31 October 2026_. Files `evaluation.json` and `backtest-90d.csv`.
