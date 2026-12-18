# Phase 3 validation protocol v1.1: second-attempt models and early-warning measures

Status: **frozen 18 December 2026, before the first v1.1 run.** It adds to protocol v1.0
(`VALIDATION_PROTOCOL.md`); everything in v1.0 still applies unless a section below says otherwise.
Lab only: nothing here changes model ew-cm-sb-1.0.0, its forecasts, the Supabase tables or the public
website.

## 1. Why a new version

The v1.0 run (18 December 2026) failed two targets: PI-COUP (coups; no better than persistence) and
EL-BACK (democratic backsliding; mean forecast 31% away from the observed rate). Med asked for
genuine early-warning value rather than reproduction of recent history, comparison with simple
baselines, and measurement of false alarms, missed events and lead time.

**This is a post-hoc second attempt.** The v1.0 results were seen before v1.1 was written, so a v1.1
pass is weaker evidence than a first-attempt pass. The v1.0 records are kept unchanged and are
reported next to the v1.1 records. No v1.0 rule is relaxed: v1.1 only adds checks.

## 2. New targets (same outcomes as v1.0)

| ID | Outcome | Added features (all known on 1 January of the forecast year) | Sources (licence) |
|---|---|---|---|
| PI-COUP2 | as PI-COUP | leader tenure on 31 December; leader's military career; regime type (Geddes-Wright-Frantz: military, personal, party, monarchy, democracy); coup attempts elsewhere in the same World Bank region in the last two years; years since the last national vote held; V-Dem free and fair elections index (previous year) | Powell leader, regime and election lists (free academic data, cited); V-Dem via Our World in Data (CC BY) |
| EL-BACK2 | as EL-BACK | free and fair elections index and its three-year change (previous year); leader tenure; personalist or democratic regime; years since the last vote; share of countries in the region that backslid in the latest observed year | as above |

Leakage exclusions decided in advance:

* V-Dem "episodes of regime transformation" (ERT) are coded with hindsight (an episode's start is
  known only once it has developed), so they are **not** used as features.
* The Powell election list records votes actually held. "An election is due next year" would leak
  the outcome of postponements and cancellations, so only "years since the last vote held" is used,
  and it is left missing after the last year the list covers.

## 3. Models compared (added)

* **rule**: a simple baseline an analyst could state in one sentence. Coups: "a coup attempt in the
  last five years". Backsliding: "the democracy index fell by 0.02 or more last year". Interstate war:
  "party to an interstate conflict this year". Non-state and one-sided violence: "an event in the last
  12 months". Economic distress: "distress this year". The forecast is the training-period outcome
  rate of the rule group.
* **xgb_cal**: the xgb model with Platt scaling, fitted on the latest 20% of training periods.

The best model for a v1.1 target is chosen from logit, xgb and xgb_cal by pooled Brier score.

## 4. Pass rule for v1.1 targets (all must hold)

1. to 3. as v1.0 (skill above 0 with the lower end of the 95% interval above 0; beats the history
   baseline; mean forecast within 25% of the observed rate).
4. **Beats the simple rule** on pooled Brier score.
5. **Stable over time**: Brier skill against climatology above 0 in both the earlier and the later half
   of the test years.

A v1.1 target that passes replaces the failed v1.0 target in the lab monitor, labelled experimental.
A target that fails stays unavailable: no probability is shown anywhere.

## 5. Early-warning measures (reported for every target, v1.0 and v1.1)

* **Early-warning grade** on the onset subset (no event in the previous 12 months or previous year):
  beats persistence, beats the simple rule, and onset AUC at least 0.70. A target with all three has
  "early-warning value"; one that passes section 4 without it is described as a **monitoring model**
  (it tracks continuing situations but adds little warning of new ones).
* **False alarms and missed events** at the category threshold and for a fixed "top 10%" alert list
  (the 10% highest out-of-sample forecasts, pooled over all test years), with precision and recall.
* **Lead time.** Monthly targets: for each onset, the earliest month in the six months before it with
  a forecast at or above the threshold; reported as warned 1-3 months ahead, 4-6 months ahead, or not
  warned. Annual targets: forecasts are issued on 1 January, so the lead time of a warned coup is its
  month within the year.

## 6. Monitoring-only additions (cannot be validated historically)

* **Sanctions**: countries under a country-specific UN Security Council regime (UN consolidated list,
  official XML) and under a country OFAC programme (US Treasury SDN list). Thematic regimes
  (terrorism, cyber, narcotics) are not attributed to a country. Shown as verified facts with the
  list's date; not used in any model, because historical list snapshots are not available.
* **Election calendar**: national votes for this year and next from Wikipedia's "national electoral
  calendar" pages (CC BY-SA 4.0), shown as **reported** with the page link, until an analyst checks
  each against the national electoral authority. ElectionGuide was not used because its terms set
  access conditions. Not used in any model.

## Version history

* v1.0 (17 December 2026): first version, frozen before the first run.
* v1.1 (18 December 2026): sections above, frozen before the first v1.1 run, after the v1.0 results.
