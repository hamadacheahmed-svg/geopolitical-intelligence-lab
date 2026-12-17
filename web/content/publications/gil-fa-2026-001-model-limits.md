---
title: What GIL's conflict forecasting model can and cannot reliably do
type: Forecasting analysis
date: 2026-12-17
status: published
reference: GIL-FA-2026-001
summary: GIL's first model (ew-cm-sb-1.0.0) is a good guide to where state-based armed conflict will continue, and beats a persistence rule in every test year since 2012. It is not an early-warning system for new conflicts. It reached GIL's watch threshold for 6 of the 340 new conflicts in its backtest. It has no live track record yet, and its 180-day forecasts are currently faulty.
confidence: High for the evaluation figures; moderate for the judgements on use
data_cutoff: 2026-10-31
corrections: None.
---

## Key judgements

1. **The model reliably identifies where existing armed conflict will continue** (high confidence). Over 37,975 out-of-sample country-month forecasts from 2012 to 2026, its 90-day Brier score was 0.0262, against 0.1413 for a constant base rate. When it gave 90% or more, conflict followed 98.8% of the time.
2. **Its added value over a simple persistence rule is real but modest** (high confidence). A rule that uses only whether a country had conflict last month and in the last 12 months scores 0.0330. The model improves on it by about 21%, and it did better than that rule in each of the 15 test years.
3. **It is almost blind to new conflicts** (high confidence). For 340 onsets (conflict after 12 quiet months), its watch threshold (30%) was reached 6 times, its warning threshold (60%) never. The highest probability it gave to any onset that then happened was 43%. It does rank onset-prone countries above others (area under the ROC curve 0.89 on the onset subset), but its probabilities for them stay very low.
4. **Low probabilities are slightly too low** (moderate confidence). In the 10–40% range, conflict followed more often than forecast (for example, 40% observed against 35% forecast in the 30–40% band).
5. **The live record is empty and the 180-day forecasts are currently faulty** (high confidence). No published forecast has yet been scored against what happened. In the current run, 168 of 217 countries have a 180-day probability below their 90-day probability, which cannot be right because the longer window contains the shorter one.

## What the model forecasts

The model forecasts one narrow, checkable outcome. It gives the probability that the Uppsala Conflict Data Program (UCDP) records at least one state-based armed-conflict event in a country within 30, 90 or 180 days after the data cutoff. It does not forecast escalation, the number of deaths, coups, terrorism, protest, economic crises or elections. A high probability means conflict events are expected. It does not mean a crisis is new or getting worse.

## Performance against baselines

All figures are rolling-origin backtests. For each test year, the model was trained only on earlier data and then scored on that year. Source: pipeline run of 15 December 2026, with data to 31 October 2026.

| Brier score (lower is better) | 30 days | 90 days | 180 days |
| ----------------------------- | ------- | ------- | -------- |
| Constant base rate            | 0.1205  | 0.1413  | 0.1540   |
| Persistence rule              | 0.0320  | 0.0330  | 0.0370   |
| Logistic regression           | 0.0238  | 0.0267  | 0.0316   |
| GIL model (gradient boosting) | 0.0235  | 0.0262  | 0.0308   |

On new conflicts alone (30,136 country-months, 340 onsets), the 90-day Brier score was 0.0103 for the model, against 0.0112 for persistence. That is a gain of about 8%, much smaller than the overall figure.

## False alarms and missed events

At the 90-day horizon:

|                                     | Watch (≥30%) | Warning (≥60%) |
| ----------------------------------- | ------------ | -------------- |
| Alerts that came true               | 5,838        | 5,385          |
| False alarms                        | 849          | 323            |
| Missed country-months with conflict | 583          | 1,036          |
| Onsets caught (of 340)              | 6            | 0              |

Most warnings are therefore correct, but they almost all concern conflicts that were already under way.

## Uncertainty

Each forecast comes with an 80% interval. The interval is the 10th to 90th percentile of 25 refits on resampled countries. It measures estimation uncertainty only, not errors in the data or in the model's design. In the current run, 5 of 651 point forecasts fall outside their own interval. The interval should therefore be read as a rough guide, not as a calibrated range.

Three further sources of uncertainty are not in the interval:

- **Preliminary data.** Recent months use UCDP Candidate events, which may be revised.
- **Lead time.** Forecasts are published about 45 days after the data cutoff, so roughly half of a "90-day" window has passed when users see it.
- **Coding.** The outcome follows UCDP's coding. For example, events in Gaza and the West Bank count towards Israel.

## The 180-day fault

GIL's investigation links the large inconsistencies to one World Bank indicator, infant mortality. It is missing for every country in the most recent months. In training, a missing value was typical of territories that never had conflict, so its absence pushes 180-day probabilities down. Smaller inconsistencies arise because each horizon is fitted separately. A correction is being developed and tested separately from the published model. Until it is validated and approved, use the 90-day figure.

## What this means for users

- Read high probabilities as confirmation that an existing conflict is expected to continue, not as news.
- Do not read a low probability as reassurance for a country showing new tension. For such cases, GIL's observed-onset alerts (first recorded events after a quiet year) are a better early signal than the model.
- Prefer the 90-day forecast until the 180-day fault is corrected.
- Treat all figures as provisional until the live track record exists. Scoring is automatic, and results will appear on the Track record page.

## Alternative interpretations

A more favourable reading is that reliable continuation forecasts for 217 countries are useful in themselves, for example for humanitarian planning, and that a gain of about a fifth over persistence is not trivial. A less favourable reading is that part of the backtest gain may not survive live conditions: the backtest is scored with revised data and without publication delays. Only the live record can settle this.

## What would change these judgements

- A live record that differs markedly from the backtest, in either direction.
- A new model version that detects onsets substantially better in tests specified before they are run.

## Sources

Geopolitical Intelligence Lab (2026) _Early-warning pipeline output, run cc3f36bd, data to 31 October 2026_. Files `evaluation.json`, `forecasts.json` and `backtest-90d.csv`.

Hegre, H., Croicu, M., Eck, K. and Högbladh, S. (2020) 'Introducing the UCDP Candidate Events Dataset', _Research & Politics_, 7(3).

Sundberg, R. and Melander, E. (2013) 'Introducing the UCDP Georeferenced Event Dataset', _Journal of Peace Research_, 50(4), pp. 523–532.
