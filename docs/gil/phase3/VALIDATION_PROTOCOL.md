# Phase 3 validation protocol: category early-warning models (v1.0, frozen before the first run)

Status: **frozen 17 December 2026, before any result was seen.** Any change after the first run is a
new version with its reason recorded below. Lab only: nothing here changes model ew-cm-sb-1.0.0,
its forecasts, the Supabase tables or the public website.

## 1. Why separate models

The production model forecasts one thing: state-based armed conflict. The five GIL categories have
different event types, units and data rhythms, so each gets its own target, its own features and its
own validation. A category may show model forecasts in public only after passing section 5.

## 2. Targets (exact definitions)

| ID | Category | Unit | Outcome = 1 when | Source (licence) |
|---|---|---|---|---|
| PV-NS | Terrorism and political violence | country-month | at least one UCDP GED non-state conflict event (type 2) in months t+1..t+3 | UCDP GED 26.1 + Candidate (CC BY 4.0) |
| PV-OS | Terrorism and political violence | country-month | at least one UCDP GED one-sided violence event (type 3) in months t+1..t+3 | as above |
| PI-COUP | Political instability | country-year | at least one coup attempt (successful or failed) in year y+1 | Powell and Thyne coup data (free academic data, cited) |
| IS-WAR | Interstate tensions | country-year | the country is a primary or secondary party to an interstate armed conflict (UCDP/PRIO ACD type 2) in year y+1 | UCDP/PRIO ACD 26.1 (CC BY 4.0) |
| EC-DIST | Economic and geopolitical crises | country-year | macroeconomic distress in year y+1: real GDP growth below -2% or consumer-price inflation above 20% | World Bank WDI (CC BY 4.0) |
| EL-BACK | Elections and democracy | country-year | the V-Dem electoral democracy index falls by 0.05 or more between year y-1 and year y+1 | V-Dem via Our World in Data (CC BY) |

Information set (no leakage): a country-year forecast is made at 1 January of year y+1. Event data
(GED, coups, ACD) are used up to the end of year y. World Bank and V-Dem values are used only for
year y-1 and earlier, because year y is not yet published on 1 January. For country-month targets
the production rules apply (annual indicators only after publication).

## 3. Models compared

* **climatology**: the training base rate.
* **history**: logistic regression on the target's own past only (persistence baseline).
* **logit**: logistic regression on all features (median imputation, standardised).
* **xgb**: gradient-boosted trees (depth 3, 300 trees, learning rate 0.05).

Features per target are fixed in `pipeline/ewlab/risk/frameworks.py` at the commit that freezes
this protocol.

## 4. Validation design

Rolling origin, one fold per test year. Training rows are only those whose outcome was fully observed
before the forecast origin. Test years: 2012 to the last fully observed year for monthly targets;
2000 to the last fully observed year for annual targets. Metrics on pooled out-of-sample predictions:
Brier score, Brier skill against climatology with a 95% bootstrap interval (1,000 resamples of
countries), area under the ROC curve, calibration in ten bins, false alarms and missed events at the
category threshold, and the same on the onset subset (no outcome event in the previous 12 months or
previous year).

## 5. Pass rule (all must hold for the best of logit or xgb)

1. Brier skill against climatology above 0, with the lower end of its 95% interval above 0.
2. Brier score lower than the history baseline (so the model adds something to persistence).
3. Calibration in the large: mean forecast within 25% (relative) of the observed rate.

A target that passes may be shown as **experimental**, labelled as a model forecast with its
validation record. A target that fails is not shown as a forecast. Its indicators are still monitored
as verified events and data. No target replaces or changes the production model.

## 6. Known limits stated in advance

* Historical backtests use today's data vintages (UCDP final releases, revised World Bank values), so
  they are somewhat more favourable than real-time use.
* Interstate war and coups are rare. A pass with few events is weak evidence, and results are
  reported with event counts.
* Elections are monitored through a sourced calendar and the democracy indicators. No election
  outcome model is attempted.

## Version history

* v1.0 (17 December 2026): first version, frozen before the first run.
* v1.1 (18 December 2026): added in `VALIDATION_PROTOCOL_V1_1.md` (second-attempt coup and
  backsliding targets, simple-rule baselines, early-warning measures). This file is otherwise unchanged.
