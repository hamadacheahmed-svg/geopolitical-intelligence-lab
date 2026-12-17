# Jamaica: documented review (17 December 2026)

**Decision in force:** model version 1.0.0 stays active. Jamaica has **no alert** (90-day probability 26%,
below the 30% watch threshold). The candidate model 1.1.0 figure (46%) is **not published**. Jamaica's
country page carries an "Under editorial review" note. Evidence: `lab/exp008` runs 50105711927 (EXP008b) and
50138097581 (EXP008c), protocol v1.3.

## Finding

Jamaica's risk rests on **one preliminary, single-source record**.

1. **The event.** Since 2000 UCDP has one state-based (type 1) record for Jamaica: UCDP Candidate 26.0.6,
   10 June 2026, Retirement, St James, 4 deaths, one source (The Gleaner, "Four killed in Retirement, cops
   accused of murder"), parties not identified (placeholder codes). It reads as an alleged police killing;
   whether UCDP's final data will keep it as state-based armed conflict is uncertain. Jamaica's other UCDP
   records are gang violence (non-state, 2024; one in 2026) and one one-sided killing (May 2026).
2. **Infant mortality.** World Bank: 16.4 per 1,000 in 2024 (17.2 in 2020; steady decline). Version 1.0.0
   looks for the 2025 value, which is not published, so the value is missing; the candidate carries 2024
   forward. Missing values pushed the forecast down: with the variable removed altogether the forecast is
   also 46%; with the Latin America and Caribbean median (12.0) it is 35%. The correction removes an
   artefact; it does not create the risk.
3. **Instability.** The candidate's 46% lies above its own 80% bootstrap interval (14% to 41%).
4. **Historical base rate.** For country-months with exactly one state-based event in the past 12 months,
   none in the past 3 and none in the 10 years before, an event followed within 90 days 11.3% of the time
   (301 country-months, 38 countries, 2000 to 2026).
5. **Independent indicators.** VIEWS (fatalities model, October 2026 run) forecasts about 0.02 to 0.04
   state-based deaths a month for Jamaica, and 0 for its 25-death indicator. GDELT shows daily violent-event
   reports (3 to 11 a day, 12 to 14 December), consistent with high criminal violence, not armed conflict.

## Judgement

A watch alert for Jamaica is **not justified** on present evidence. Both the 26% (v1.0.0) and the 46%
(candidate) are far above the 11% historical rate for comparable cases and depend on a record that may be
reclassified. GIL keeps Jamaica under review and labelled as such.

## What would change it

* UCDP's final GED for 2026 confirms the June event as state-based conflict, or further state-based events
  are recorded.
* A review rule for model 1.1.0 (proposed): any alert whose only recent state-based evidence is a single
  preliminary, single-source record with unidentified parties is held as "requires review" and not
  published as an alert until confirmed.

## The website launch does not depend on model 1.1.0

PR 7 changes no model code, retrains nothing and publishes the existing v1.0.0 forecasts. EXP008 lives only
in `lab/exp008` and a lab workflow that never runs on `main`. The 180-day fault is disclosed on every affected
page. The site can launch on v1.0.0 alone.
