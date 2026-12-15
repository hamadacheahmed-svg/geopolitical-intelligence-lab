# How an analyst should read a forecast: three examples

All three use the real forecasts with data cutoff **31 October 2026**, issued on 15 December 2026, for the window **1 November 2026 to 31 January 2027**. Half of that window had already passed when the forecasts were issued (see the [technical documentation](1-technical-model-documentation.md), section 1). Facts come from the snapshot in `data/early-warning/`. Interpretations are marked.

A forecast is a starting point for analysis, not a conclusion. For each country, an analyst should ask four questions:

1. **What is driving the number?** (Look at the indicators and the underlying events.)
2. **What does the target leave out?** (Intensity, non-state and one-sided violence, location.)
3. **How certain is it?** (Interval, horizon consistency, calibration in that range.)
4. **What evidence would change my view?** (Indicators to watch, other sources.)

---

## Example 1: Afghanistan, a near-certain forecast that says little

| Item | Value |
|---|---|
| 90-day probability | >99% (interval 99.77–99.94%) |
| Last 12 months (UCDP) | 157 state-based events, 770 deaths; last event in October 2026 |
| Conflicts in the latest events | *Afghanistan: Government* (most events), plus *Afghanistan – Pakistan* and *Pakistan: Government* events in September and October 2026 |
| VIEWS (fatalities model) | About 74 predicted fatalities for November 2026 |

**Reading it.** The probability is almost certainly right, and almost useless: it says only that violence will continue. The backtest shows that the model is reliable at this level (the 90–100% bin is well calibrated), so the number itself is not in doubt.

**What an analyst should add** *(interpretation)*: the analytical question is not *whether* there will be violence but *what kind* and *how much*. The appearance of an interstate dyad (*Afghanistan – Pakistan*) in the recent events matters more than the 99%: it suggests a change in the character of the conflict that this binary target cannot register. The VIEWS fatality forecast and, if credentials are added, ACLED's data on event types are better tools here.

**Small technical warning:** the point estimate (99.95%) lies just outside its own interval, a known weakness of the 25-member bootstrap.

---

## Example 2: Benin, a genuinely uncertain middle-range forecast

| Item | Value |
|---|---|
| 90-day probability | 56% (interval 23–57%) |
| 30-day and 180-day probabilities | 29% and 27% |
| Last 12 months (UCDP) | 8 state-based events, 26 deaths; most recent in September 2026, at a military position near Guene in Alibori department, in the far north |
| Conflict in the latest event | *Benin: Government* |
| VIEWS | Below one predicted fatality per month for November and December 2026 |

**Reading it.** This is where the model is most informative and least certain. The figure is driven by sporadic but recurring events and by the fact that the last one was recent.

* **Interval:** wide (23–57%). The point estimate sits at the top of it, so the honest reading is "somewhere between one in four and evens".
* **Horizon inconsistency:** the 180-day probability (27%) is lower than the 90-day one (56%), which is logically impossible, because the longer window contains the shorter one. This is a model artefact. It means the model is unstable for countries like Benin and should not be read to two significant figures.
* **Calibration:** in the 50–60% range the backtest is reasonably calibrated over all countries, but Benin-like cases (few events, recent) are a small part of the data.

**What an analyst should add** *(interpretation)*: the model has no spatial features, so it does not know about violence across the border. A qualitative analysis of the Sahel-to-coastal-states dynamic, using ACLED and regional reporting, should carry more weight here than the exact number. Indicators to watch: new UCDP or ACLED events in Alibori and the other northern departments, attacks on security forces, and changes in neighbouring countries.

---

## Example 3: Serbia, an alert that is technically correct and substantively misleading

| Item | Value |
|---|---|
| Alert | **Observed onset (warning)**: "UCDP recorded 1 state-based event in 2026-10 after 12 months without any." |
| 90-day probability | 19% (interval 11–23%) |
| The event | One event in October 2026, location "Israeli embassy in Belgrade", coded by UCDP to the conflict ***Israel: Islamic State*** |
| VIEWS | About 0.01 predicted fatalities per month |

**Reading it.** The alert rule worked exactly as designed: a state-based event after twelve quiet months. But the event belongs to a conflict between the Israeli government and the Islamic State, and happened to take place on Serbian soil. *Interpretation:* nothing about it suggests that armed conflict involving the Serbian state is starting. An analyst should **downgrade** this alert and record why.

**Lesson.** The model and the alerts work on where UCDP locates an event, not on which conflict it belongs to. Before acting on any alert, open the underlying events (the *Country* view or `events-recent.json`). The same reasoning applies to Saudi Arabia's high probability, which comes from cross-border strikes in the *Yemen (North Yemen): Government* conflict, and to one 2026 event located in the "Eastern Pacific" that is assigned to the United States.

---

## A template for your own forecast notes

> **Country, cutoff date.** Model: P = __ (80% interval __–__). Driver: __. Target limits that matter here: __. Consistency checks (horizons, interval, recent events): __. My adjusted judgement: __, because __. What would change my mind: __. Review date: __.

Writing your own adjusted judgement *before* the outcome is known, and scoring it later against the model, is a good forecasting exercise and good evidence of your skills for an application.
