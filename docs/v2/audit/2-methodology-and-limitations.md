# Methodology and limitations: `ew-cm-sb-1.0.0`

Audit date: 15 December 2026. This document explains *why* the model is designed as it is, how the backtest avoids leakage, and where its results should not be trusted. Facts about the code and results are stated as facts; interpretations are marked as such. Numbers are from [the technical documentation](1-technical-model-documentation.md).

## 1. Research design in one paragraph

The system is a **country-month, binary-outcome forecasting design** of the kind used by ViEWS (Hegre et al., 2019; Hegre et al., 2021): a transparent, public event dataset defines the outcome, past conflict and slow-moving structural indicators are the predictors, and models are judged by **out-of-sample** proper scoring rules rather than by in-sample significance. That last choice follows the argument of Ward, Greenhill and Bakke (2010) that variables which are statistically significant in conflict regressions often add little predictive power, so a model should be judged by how well it forecasts data it has not seen.

## 2. How the backtest avoids data leakage

Leakage is any way in which information from the future reaches a forecast that is supposed to be made in the past (Kaufman et al., 2012). It is the most common reason why conflict forecasts look better in papers than in practice.

| Rule | How it is enforced | Status |
|---|---|---|
| Features look only backwards | Every rolling window ends at month *t*. | **Tested**: a unit test changes every event after *t* and checks that features at *t* do not change. |
| The outcome looks only forwards | The window is *t*+1 to *t*+3; the month *t* itself is never part of its own outcome. | **Tested** |
| Unknown outcomes are missing, not zero | A month whose window runs past the data cutoff gets no label. | **Tested** |
| Annual indicators respect publication dates | World Bank year *y* is used only from 1 July of *y*+1; V-Dem year *y* from 1 April of *y*+1. | **Tested** |
| Training never sees the test period | For test year *Y*, training rows must have outcome windows ending by December of *Y*−1. | **Tested** |
| Reproducibility | Fixed random seeds; re-running the pipeline on 15 December 2026 reproduced every published validation score exactly. | **Tested** (real run) |

**Residual leakage that remains (known and documented):**

1. **Data vintages.** World Bank and V-Dem values are today's versions, which include later revisions. A forecaster in 2015 would have seen earlier, rougher numbers.
2. **Final versus Candidate data.** The backtest is scored mostly against UCDP's final annual data. A real-time forecaster sees the Candidate data first, which are later revised.
3. **Model selection on the test years.** XGBoost was chosen because it scored best on the same years it is reported on. The margin over logistic regression is tiny, so the optimism is small, but it is not zero.
4. **Missing-data mismatch.** In the backtest, annual indicators are mostly present. In live use, the most recent year is often not yet published (infant mortality is missing for every country at the October 2026 cutoff), and the code does not fall back to an earlier year.

*Interpretation:* points 1, 2 and 4 all make the backtest somewhat more optimistic than live performance. Their size is unknown. Only live scoring (from early 2027) can measure it.

## 3. Why these metrics

* **Brier score**: the mean squared difference between the probability and what happened (0 or 1). It rewards both discrimination and calibration and is a strictly proper scoring rule, so a forecaster cannot improve the expected score by reporting anything other than their true belief (Brier, 1950; Gneiting and Raftery, 2007).
* **Log loss**: punishes confident mistakes much more severely than the Brier score. A 99% forecast that is wrong is very costly.
* **Brier skill score**: the improvement over a reference forecast. Against the base rate it looks excellent (0.81); against **persistence**, the honest reference, it is 0.21.
* **PR-AUC (average precision)**: how well the model ranks true positives above negatives when positives are rare. It is more informative than ROC-AUC on imbalanced data (Saito and Rehmsmeier, 2015), which matters here because onsets are about 1% of quiet country-months.
* **Precision and recall at 50%**: reported because readers expect them, but a 50% threshold is arbitrary and meaningless for onsets, where no forecast ever reaches it.
* **Calibration**: whether "30%" happens about 30% of the time. This is what a policymaker actually needs if they are to use the number as a probability.

## 4. Limitations

### 4.1 The target

* **Binary and low-threshold.** One small event counts as a "yes". The model cannot distinguish a skirmish from a war. The Sudan example in the technical documentation shows the consequence: a "correct" 85% forecast in January 2023 that would have been equally correct with or without the April 2023 war.
* **Only state-based violence.** Non-state conflict between armed groups and one-sided violence against civilians are excluded from the target, even though they are often what an early-warning user cares about most.
* **Country as the unit.** National borders hide where violence is. A single border incident or a single attack on an embassy (the Serbia alert of October 2026) counts the same as violence across a whole country. ViEWS also forecasts at a sub-national grid level (PRIO-GRID) for this reason (Hegre et al., 2019).

### 4.2 Lead time

The "90-day" window starts on the day after the data cutoff, not on the day the forecast is issued. Because UCDP Candidate data take about three weeks to appear, and the pipeline runs weekly, roughly the first half of the window may already have passed when a forecast is published. *Interpretation:* the system currently behaves partly as a **nowcast**. Comparisons with systems that forecast further ahead must allow for this.

### 4.3 Mostly persistence

The single most important finding of this audit is that **the model's strength is persistence**: it mostly predicts that violence continues where it already exists. Its improvement over the persistence baseline is real (skill 0.21, better in all 15 test years), but most of that gain comes from predicting when ongoing conflicts go quiet. For genuine onsets, the model can rank countries (onset PR-AUC 0.158 against a base rate of 0.011) but it never produces a high probability: no onset forecast reached 50%, and only 6 of 340 onset cases received 30% or more. This is consistent with the wider literature, in which predicting the *onset* of conflict in previously peaceful places remains much harder than predicting its continuation (Bazzi et al., 2022; Vesco et al., 2022).

### 4.4 Data gaps and geographical bias

* **Coverage and reporting bias.** UCDP relies on news and other reports. Places with weak media access are likely to be under-recorded, and the model learns that under-recording as "peace". *Interpretation:* this probably biases forecasts downwards in remote or censored areas.
* **Territories and micro-states.** About 40 of the 217 units are small territories or micro-states with no conflict in the data. They add thousands of easy "zero" predictions, which make the pooled scores look better. Excluding the 134 units that never had a positive outcome in any test year raises XGBoost's Brier score from 0.0262 to 0.0683 (persistence: 0.0859; base rate: 0.3386).
* **Specific coding artefacts.** Palestine always shows zero, because GED assigns events in Gaza and the West Bank to Israel. Taiwan is absent. Countries are given false zeros for years before independence (training data only).
* **Missing structural data.** V-Dem values are missing for 44 units, GDP data for 31, and infant mortality for all units at the current cutoff.
* **No spatial information.** The model does not know what is happening in neighbouring countries, so it cannot see spill-over, for example from the central Sahel into coastal West Africa.

### 4.5 Uncertainty

* The 80% interval reflects only estimation uncertainty (25 country-cluster bootstrap refits). It ignores data errors, revisions, model choice and structural change, so it is too narrow.
* In 18 of 217 countries the point forecast lies outside its own interval, which shows that 25 refits are too few for stable percentiles.
* The three horizons are not coherent with each other (54 countries have a lower 180-day than 90-day probability), which a reader will rightly see as a contradiction.

### 4.6 False positives and false negatives

*Interpretation, supported by the backtest examples:*

* **False positives** cluster in long-running conflicts that suddenly pause, for example after a ceasefire, a peace deal or a change of government (Sudan, March 2019: 99.6%, then no state-based events for five months). 323 backtest country-months received ≥ 60% without an event following.
* **False negatives** cluster in countries without recent conflict history: interstate border clashes (Cambodia, 2025), isolated attacks in stable states (Belgium and the Netherlands, 2015–16), and the second party in an interstate war whose fighting is coded mostly on the other side's territory (Armenia, 2020). 280 country-months with an event had received < 10%.
* **The asymmetry matters for users.** Because onset forecasts are systematically too low (see the calibration chart), a low number for a quiet country is weaker evidence of safety than it looks.

## 5. Comparison with VIEWS

VIEWS is the closest academic comparator. It is an operational system that publishes monthly forecasts of state-based conflict fatalities from UCDP data at country and sub-national grid level (Hegre et al., 2019; Hegre et al., 2021), and its prediction competition compared many teams' models on the same target (Vesco et al., 2022). The pipeline stores the latest VIEWS run (`fatalities003_2026_10_t01`) and shows it beside the lab's forecasts. **No score comparison is made yet**, because VIEWS forecasts monthly fatalities while this model forecasts "at least one event in three months". A fair comparison needs either a common target or a conversion, made on the same live months (see improvement 5 in the audit summary). Until then, it would be wrong to claim that this model is better or worse than VIEWS.

## 6. What the model is suitable for

* Ranking countries by the probability that state-based violence continues or recurs in the short term.
* A transparent, reproducible baseline against which better onset or intensity models can be tested, which is a credible starting point for a dissertation.
* Teaching: every forecast is archived and will be scored, so the system will build an honest public track record.

**It is not suitable for** predicting wars, escalation or fatalities, for decisions about individual countries without qualitative analysis, or for claims about places where UCDP coverage is poor.

## References

Bazzi, S., Blair, R.A., Blattman, C., Dube, O., Gudgeon, M. and Peck, R. (2022) 'The promise and pitfalls of conflict prediction: evidence from Colombia and Indonesia', *Review of Economics and Statistics*, 104(4), pp. 764–779.

Brier, G.W. (1950) 'Verification of forecasts expressed in terms of probability', *Monthly Weather Review*, 78(1), pp. 1–3.

Gneiting, T. and Raftery, A.E. (2007) 'Strictly proper scoring rules, prediction, and estimation', *Journal of the American Statistical Association*, 102(477), pp. 359–378.

Hegre, H., Allansson, M., Basedau, M., Colaresi, M., Croicu, M., Fjelde, H., Hoyles, F., Hultman, L., Högbladh, S., Jansen, R., Mouhleb, N., Muhammad, S.A., Nilsson, D., Nygård, H.M., Olafsdottir, G., Petrova, K., Randahl, D., Rød, E.G., Schneider, G., von Uexkull, N. and Vestby, J. (2019) 'ViEWS: A political violence early-warning system', *Journal of Peace Research*, 56(2), pp. 155–174.

Hegre, H., Bell, C., Colaresi, M., Croicu, M., Hoyles, F., Jansen, R., Leis, M.R., Lindqvist-McGowan, A., Randahl, D., Rød, E.G. and Vesco, P. (2021) 'ViEWS2020: Revising and evaluating the ViEWS political Violence Early-Warning System', *Journal of Peace Research*, 58(3), pp. 599–611.

Kaufman, S., Rosset, S., Perlich, C. and Stitelman, O. (2012) 'Leakage in data mining: formulation, detection, and avoidance', *ACM Transactions on Knowledge Discovery from Data*, 6(4), Article 15.

Saito, T. and Rehmsmeier, M. (2015) 'The precision-recall plot is more informative than the ROC plot when evaluating binary classifiers on imbalanced datasets', *PLoS ONE*, 10(3), e0118432.

Vesco, P., Hegre, H., Colaresi, M., Jansen, R.B., Lo, A., Reisch, G. and Weidmann, N.B. (2022) 'United they stand: Findings from an escalation prediction competition', *International Interactions*, 48(4), pp. 860–896.

Ward, M.D., Greenhill, B.D. and Bakke, K.M. (2010) 'The perils of policy by p-value: Predicting civil conflicts', *Journal of Peace Research*, 47(4), pp. 363–375.

*Checked during this audit against publisher, PRIO, RePEc or university repository records: Bazzi et al.; both Hegre et al. articles; Kaufman et al.; Saito and Rehmsmeier; Vesco et al.; Ward, Greenhill and Bakke. Brier (1950) and Gneiting and Raftery (2007) are standard references that were not re-checked online. Confirm page numbers against the publisher before you submit any of them.*
