# Explaining the model in a postgraduate interview

This is a model answer to learn from, not a script. Interviewers notice memorised text, so rewrite it in your own words, and make sure you can defend every sentence with a number from the [technical documentation](1-technical-model-documentation.md).

## The two-minute explanation

> I built an open, automated early-warning system that estimates, for every country, the probability of at least one state-based armed-conflict event in the next three months, using the Uppsala Conflict Data Program's event data.
>
> Each month is a row for each country. The model sees only what was knowable at the end of that month: how much state-based, non-state and one-sided violence there has been recently, how long it has been since the last event, and slower indicators such as population, income and V-Dem's democracy scores, which are used only after they would actually have been published.
>
> I compare four models: the base rate, a persistence baseline that simply says "violence continues where it already is", a logistic regression and XGBoost. To avoid fooling myself, I test them the way they would have been used in real time: for every year from 2012, the models are trained only on what was known before that year and then scored on that year. That gives about 38,000 out-of-sample forecasts.
>
> The headline result is a Brier score of 0.026, but the honest comparison is with persistence, which scores 0.033. So the model improves on "violence continues" by about a fifth, and it does so in every test year. When I split the results, I found that the model is good at predicting whether ongoing conflicts continue, and much weaker on new outbreaks in countries that have been quiet for a year. It can rank those countries, but it never gives an onset more than about 40%, and its probabilities for quiet countries are too low.
>
> Every forecast is archived before the outcome is known, so the system is building a genuine real-time track record. What I want to study next is exactly the gap it exposes: whether spatial spill-over, political events or text data can improve forecasts of conflict onset, which is the part policymakers most need and where models are weakest.

## Questions you should expect, with the core of a good answer

**"How do you know it isn't just memorising the past?"**
Rolling-origin validation: each test year is forecast by a model trained only on earlier data, and unit tests check that features never use future information. Then add the honest caveat: indicator revisions and model selection make backtests slightly optimistic, which is why live scoring matters.

**"Why the Brier score rather than accuracy?"**
Because the output is a probability. Accuracy throws away the probability and is misleading when positives are rare: always predicting "no conflict" would be about 83% accurate. The Brier score is a proper scoring rule, so it rewards honest probabilities.

**"Isn't 0.81 skill amazing?"**
Only against the base rate, which is a straw man. Against persistence the skill is 0.21. Make this point *before* they do, as it shows that you understand the evaluation.

**"Could it have predicted the war in Sudan in 2023, or the invasion of Ukraine?"**
No, and you should say so. It gave Sudan 85% in January 2023 and Ukraine 99.7% in December 2021, but in both cases it was predicting the continuation of existing low-level violence. The target cannot tell a skirmish from a war. This is a limitation of the outcome definition, not only of the model.

**"What is its biggest weakness?"**
Onsets. In quiet countries, only 6 of 340 onset cases received a probability of 30% or more. Missed examples include the Cambodia–Thailand border fighting in July 2025.

**"How does it compare with ViEWS?"**
ViEWS forecasts fatalities, partly at sub-national level, and is a far larger system. The two have different targets, so you have not claimed to be better or worse; a fair comparison needs a common target and the same live months. That is planned.

**"What would you do with more time?"**
Pick one, and give a reason: an onset-specific model with neighbouring-country features; a proper real-time evaluation; or adding intensity, so that the system can separate escalation from continuation.

## Three numbers to remember

* **0.026 vs 0.033**: Brier score of the model against the persistence baseline, 90 days, 2012–2026.
* **0.158 vs 0.011**: the model's PR-AUC for onsets against the onset base rate (it ranks onsets far better than chance, but probabilities stay low).
* **Zero**: live forecasts scored so far. The first 90-day forecasts can be scored in early 2027.
