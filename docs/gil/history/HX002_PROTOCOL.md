# HX002 protocol v1.0: do combined historical indicators improve forecasts in GIL's five coverage areas?

Status: **frozen on 18 December 2026, before any HX002 result existed.** Changes that can affect
results need a new version with the reason written here. Lab only: nothing is published, the
production model and live site are not touched, and no probability is shown publicly without
Med's approval even if a model passes.

## 1. Question

HX001 showed that remembering *more conflict* adds little. HX002 asks whether *different*
historical information (regime type, democratic decline, regime transitions, economic shocks)
improves forecasts beyond (a) the ten-year conflict model from HX001 and (b) each target's own
recent-history baseline, for one target in each GIL coverage area.

## 2. Core-data rule

Following Med's decision of 18 December 2026, every data dependency must have a licence that
permits commercial use. The code checks this (`licence.require(..., "commercial")`) before
downloading anything.

| Source | Licence | Use |
| --- | --- | --- |
| UCDP/PRIO ACD 26.1 | CC BY 4.0 | conflict targets and features |
| V-Dem v16 via Our World in Data (electoral and liberal democracy indices, Regimes of the World) | CC BY-SA 4.0 (V-Dem); OWID processing CC BY 4.0 | regime features and two targets |
| Maddison Project Database 2023 | CC BY 4.0 | economic features and one target |
| Gleditsch-Ward state list | not stated (reference list of independence dates) | which states exist in which year; licence enquiry to be sent before any product use |

Leadership changes (Archigos), coups (Powell-Thyne; Cline is CC BY but its host refuses
GitHub), sanctions (GSDB) and instability episodes (PITF) are **not** used: their licences are
unconfirmed or non-commercial, or the file cannot be fetched reproducibly. This is a known gap,
recorded as such, not filled with substitutes.

## 3. Targets (annual, state-year; origins 1960 to last observed year minus h)

| ID | Area | Event | h |
| --- | --- | --- | --- |
| PV-INTRA | Terrorism and political violence | Intrastate armed conflict (ACD types 3–4, ≥ 25 deaths) in *T+1…T+5* | 5 |
| IS-INTER | Interstate tensions | Primary party to an interstate armed conflict (ACD type 2) in *T+1…T+5* | 5 |
| EL-DECLINE | Elections and democracy | Electoral democracy index at *T+3* at least 0.10 below its value at *T* | 3 |
| EC-SHOCK | Economic and geopolitical crises | GDP per capita falls by 5% or more in at least one year of *T+1…T+3* | 3 |
| PI-TRANS | Political instability (proxy) | Regimes of the World category changes in at least one year of *T+1…T+3* | 3 |

PI-TRANS is a **proxy**: regime transitions include democratisation, so it is not a measure of
coups or collapse. It is the best open-licence instability target available today.

"Onset cases" (reported separately): no event currently under way (PV, IS: none in *T* or
*T−1*; EL: no 0.10 decline over the previous three years; EC: no 5% fall in the last three
years; PI: no category change in the last three years).

## 4. Publication lags (availability, not reference year)

ACD 1 year; V-Dem 1 year (released each March); Maddison 2 years. A forecast issued at the end
of year *T* sees ACD and V-Dem up to *T−1* and Maddison up to *T−2*. Maddison releases are in
fact irregular (the 2023 release covers to 2022), so the two-year lag is generous to the model;
this is a stated limitation.

## 5. Models (refitted at every origin; seed 20261218)

| Name | Role | Inputs |
| --- | --- | --- |
| climatology | baseline | training event rate |
| recent | baseline | the target's own recent state (PV: `intra`; IS: `inter`; EL: 3-year change in democracy; EC: contractions in the last 3 years; PI: category changes in the last 3 years) |
| ten_year | baseline | HX001 ten-year conflict model (conflict, war, interstate, capped years since conflict, conflict years in last 10) |
| combined_logit | **test** | ten-year features + democracy level, liberal democracy, regime category, 3-year democracy change, recent regime change, log GDP per capita, 1- and 3-year growth, recent contractions, state age |
| combined_xgb | exploratory | same inputs, XGBoost (depth 3, 300 trees) |

## 6. Decision rules

For each target, **H-all**: Brier skill of `combined_logit` against the *best* of the three
baselines (the one with the lowest Brier on all cases), with a 95% country-cluster bootstrap
interval (1,000 draws): lower bound > 0 SUPPORTED, upper bound < 0 CONTRADICTED, otherwise
INCONCLUSIVE. **H-onsets**: the same on onset cases (secondary). Five targets are tested, so a
single SUPPORTED result is treated with caution; the programme counts as having found genuine
historical value only if at least two targets are SUPPORTED on all cases.

The publication gate is unchanged from HX001 (skill vs climatology and vs best baseline both
clearly above 0; mean forecast within 25% of the observed rate). Reported for every target:
alerts, false alarms, missed events, precision and recall at 0.1/0.3/0.5, calibration, lead
time at 0.2 and 0.4, Brier by region, by decade, and for 1960–1989 vs 1990 onwards.

## 7. Pre-1946 data (exploratory, pre-specified)

* **Coverage table:** for 1926–1935, 1936–1945, 1946–1959, 1960–1989 and 1990–2022, the share
  of existing state-years with V-Dem and with Maddison values (ACD: none before 1946).
* **Long-training test:** for EL, EC and PI (which do not need ACD), a V-Dem + Maddison model
  trained on data from 1926 vs the same model trained from 1946, scored on the same 1960+
  origins. Reported as skill (1926 vs 1946) with a 95% interval. Exploratory only.

## 8. Known limitations

Retrospective data (today's V-Dem and Maddison, not what analysts had then); V-Dem revises
history between versions; Maddison pre-1950 values for many countries are interpolated; ISO3
matching assigns some historical states (e.g. USSR) to their successor's series; East Germany,
South Yemen and South Vietnam are kept separate and get no V-Dem/Maddison values if the sources
use other codes. Correlation in these models is not causation.

## 9. Deviation log

**v1.0.1 (18 December 2026, implementation correction, no design change).** Run 1
(GitHub Actions run 50322017274) stopped on PI-TRANS with "no folds". Cause: the Our World in
Data regime file publishes the Regimes of the World category as text labels ("Closed
autocracy" … "Liberal democracy", checked in the browser on 18 December 2026), so the numeric
parser read it as 100% missing for every target. The parser now maps the four labels to 0–3
(tests added), and HX002 refuses to model if any input is more than 50% missing (run 2,
50323252360, stopped correctly at that check before the label mapping was added). Targets, features, models, lags, origins and decision rules are
unchanged. For transparency, the interim verdicts of the faulty run 1 (regime-category
features missing) were: PV-INTRA inconclusive, IS-INTER inconclusive, EL-DECLINE inconclusive,
EC-SHOCK supported on all cases. They are superseded by the corrected runs and are not results.
