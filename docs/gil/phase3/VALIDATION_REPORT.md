# GIL Phase 3: consolidated validation report, five risk categories (18 December 2026)

Lab results on the development branch (`claude/project-thread-h8lgln`, draft PR 11). Nothing here is
published or deployed. Model ew-cm-sb-1.0.0, its forecasts, the Supabase tables and the live website
are unchanged.

Protocols: `VALIDATION_PROTOCOL.md` v1.0 (frozen 17 December, before the first run) and
`VALIDATION_PROTOCOL_V1_1.md` v1.1 (frozen 18 December, before the v1.1 run). Lab runs:
50315774127 (results commit 6d9fec8 on branch `lab-phase3-results`), repeated as run 50318024975 (results
895415d) for reproducibility: every count, pass/fail check and alert figure was identical, and the
largest difference in any score was 0.0000006 (floating-point rounding). Data cutoff 31 October 2026; last complete year 2025 for coups, UCDP/PRIO ACD,
World Bank and V-Dem.

## 1. Summary

| Category | Target | Protocol result | Warns of new cases? | Shown on the branch site |
|---|---|---|---|---|
| Political instability | PI-COUP (v1.0) coup attempt next year | **Not passed**: no better than persistence | No | No probability |
| Political instability | PI-COUP2 (v1.1, leader, regime, election and regional features) | **Not passed**: no better than persistence | No | No probability |
| Interstate tensions | IS-WAR party to an interstate conflict next year | Passed | **No**: equal to persistence on new conflicts | Not shown (no current-year ACD data) |
| Terrorism and political violence | PV-NS non-state violence, next 3 months | Passed | Ranking only: 4 of 117 new outbreaks warned at the 30% threshold | Experimental probability |
| Terrorism and political violence | PV-OS violence against civilians, next 3 months | Passed | Ranking only: 15 of 184 new outbreaks warned | Experimental probability |
| Economic and geopolitical crises | EC-DIST macroeconomic distress next year | Passed (weak, AUC 0.64) | **No**: new-case AUC 0.56 | Experimental probability |
| Elections and democracy | EL-BACK (v1.0) democracy index falls 0.05+ | **Not passed**: miscalibrated (31%) | n/a | No probability |
| Elections and democracy | EL-BACK2 (v1.1, free-and-fair elections, regime, leader, regional features, recalibration) | **Passed all five v1.1 checks** | **Yes** (new-case AUC 0.84 vs 0.60) | Experimental probability, replaces EL-BACK |

Plain reading: three of the five categories have a model that passes. Only one model, democratic
backsliding v1.1, warns of new cases better than "what happened last year", and it is a post-hoc
second attempt, so it needs prospective confirmation. The political-violence models pass because they
track continuing violence very well; they rarely raise an alert before a new outbreak. Coups cannot
be forecast better than persistence with the open data tested here.

## 2. Measured results (pooled out-of-sample, rolling origin)

Brier: lower is better. Skill: against the base rate, with 95% country-bootstrap interval. Persistence
= logistic regression on the target's own history. Simple rule = the one-sentence baseline in
protocol v1.1, section 3.

| Target | Test cases / events | Best model | Brier: model / persistence / rule | Skill (95% interval) | AUC | Calibration error |
|---|---|---|---|---|---|---|
| PV-NS | 37,975 / 3,612 | boosted trees | 0.0261 / 0.0262 / 0.0380 | 0.70 (0.60 to 0.77) | 0.980 | 4% |
| PV-OS | 37,975 / 5,880 | logistic | 0.0360 / 0.0375 / 0.0606 | 0.73 (0.66 to 0.78) | 0.977 | 1% |
| PI-COUP | 5,642 / 67 | logistic | 0.0115 / 0.0114 / 0.0115 | 0.03 (0.01 to 0.05) | 0.850 | 20% |
| PI-COUP2 | 5,642 / 67 | logistic | 0.0115 / 0.0114 / 0.0115 | 0.02 (0.01 to 0.04) | 0.849 | 20% |
| IS-WAR | 5,642 / 106 | logistic | 0.0115 / 0.0119 / 0.0117 | 0.38 (0.23 to 0.46) | 0.909 | 3% |
| EC-DIST | 5,406 / 674 | boosted trees | 0.1039 / 0.1087 / 0.1126 | 0.10 (0.06 to 0.14) | 0.642 | 5% |
| EL-BACK | 4,498 / 316 | boosted trees | 0.0607 / 0.0645 / 0.0634 | 0.08 (0.05 to 0.10) | 0.800 | **31%** |
| EL-BACK2 | 4,498 / 316 | boosted trees, recalibrated | 0.0556 / 0.0645 / 0.0634 | 0.15 (0.12 to 0.18) | 0.843 | 1% |

EL-BACK2 skill in the earlier and later halves of the test years: 0.13 and 0.17 (stable).
PI-COUP2 beat the simple rule and was stable, but failed the persistence check, as v1.0 did.

## 3. Early warning: new cases, false alarms, missed events, lead time

New cases = no event in the previous 12 months (monthly) or previous year (annual).

| Target | New cases | New-case AUC: model vs persistence | New-case Brier: model vs persistence | Alerts at threshold: hits / false alarms / missed | Top 10% alerts: hits / false alarms / missed |
|---|---|---|---|---|---|
| PV-NS (30%) | 330 | 0.885 vs 0.816 | 0.0094 vs 0.0094 | 3,015 / 891 / 597 | 2,984 / 814 / 628 |
| PV-OS (30%) | 500 | 0.875 vs 0.809 | 0.0153 vs 0.0157 | 5,015 / 1,066 / 865 | 3,677 / 121 / 2,203 |
| PI-COUP2 (10%) | 59 | 0.840 vs 0.835 | 0.0103 vs 0.0102 | 5 / 71 / 62 | 31 / 534 / 36 |
| IS-WAR (10%) | 42 | 0.776 vs 0.703 | 0.0075 vs 0.0075 | 66 / 48 / 40 | 79 / 486 / 27 |
| EC-DIST (30%) | 481 | 0.559 vs 0.391 | 0.0940 vs 0.0936 | 177 / 322 / 497 | 191 / 350 / 483 |
| EL-BACK2 (30%) | 262 | 0.840 vs 0.600 | 0.0504 vs 0.0586 | 73 / 106 / 243 | 146 / 304 / 170 |

Lead time:

* PV-NS: of 117 new outbreaks with forecasts in the six months before, 2 were warned 1-3 months
  ahead, 2 were warned 4-6 months ahead, 113 were not warned at 30%.
* PV-OS: of 184 new outbreaks, 15 were warned 4-6 months ahead, 169 were not warned.
* Coups (PI-COUP, forecasts issued 1 January): 9 of 67 coup attempts had a forecast of 10% or more;
  median 9 months between forecast and coup. For PI-COUP2: 5 of 67.
* Annual targets (IS-WAR, EC-DIST, EL-BACK2) are issued on 1 January for the following calendar year
  (two years for EL-BACK2); the source data do not date the onset within the year.

What this means: at a fixed alert threshold the violence models almost never flag a new outbreak in
advance. Their early-warning value is in ranking (countries without recent violence but with a higher
forecast do break out more often), not in alerts. Democratic backsliding v1.1 is the only target where
the model clearly improves on persistence for new cases, but at 30% it still misses 243 of 316 events
(recall 23%) and 106 of 179 alerts are false alarms (precision 41%).

## 4. Sources (all checked live from GitHub Actions)

| Source | Use | Licence or terms | Status 18 Dec 2026 |
|---|---|---|---|
| UCDP GED 26.1 + Candidate; UCDP/PRIO ACD 26.1 | violence counts, interstate target | CC BY 4.0 | loaded |
| Powell and Thyne coup data (pt_20260829.csv, 497 events, latest Aug 2026) | coups | free academic data, cited | loaded |
| Powell leader, regime (Geddes-Wright-Frantz types) and election lists | coup and backsliding features | free academic data, cited | loaded (2,673 votes, to 2026) |
| World Bank WDI | economic indicators and target | CC BY 4.0 | loaded (one 502 error, now retried) |
| V-Dem via Our World in Data (electoral democracy, free and fair elections) | democracy target and features | CC BY | loaded |
| UN Security Council consolidated list (official XML, generated 18 Dec 2026) | sanctions monitoring | official public list | 13 countries under a country regime |
| US Treasury OFAC SDN list (last modified 17 Dec 2026) | sanctions monitoring | US government public data | 16 countries under a country programme |
| Wikipedia national electoral calendar 2026 and 2027 | election calendar | CC BY-SA 4.0, attribution shown | 112 dated entries, 78 with a cited source; 26 still to come, 16 of them sourced |
| Not used | GTD (licence forbids republication); ElectionGuide (access conditions in its terms); IMF DataMapper (blocks GitHub runners, HTTP 403); ACLED (licence tier needed) | | |

Sanctions and the calendar are monitoring only. They cannot be validated historically because no
dated snapshots of the lists exist in GIL yet, so they are not used in any model.

## 5. Limitations

1. **EL-BACK2 is a second attempt made after seeing the v1.0 failure.** Its pass is weaker evidence
   than a first-attempt pass. It needs a prospective test.
2. **Backtests use today's data versions** (final UCDP releases, revised World Bank and V-Dem values).
   Real-time performance will be somewhat worse.
3. **Rare events.** 67 coup attempts and 106 interstate-conflict country-years in the test period.
   Intervals are wide, and a single additional feature can change a result.
4. **Eight targets were tested in two rounds.** Some passes may be luck; the 95% intervals do not
   correct for that.
5. **V-Dem is expert-coded and published once a year (March).** EL-BACK2 forecasts a change in an
   index, not an event, and the outcome is known only up to 15 months late. Some current forecasts
   need analyst review before any public use (for example Portugal at 51%, driven by regional
   backsliding and recent small declines; Portugal's index is 0.82).
6. **Interstate conflict** counts secondary (supporting) parties, and ACD has no current-year data, so
   no current forecast is shown.
7. **Economic distress** relies on annual World Bank data that lag about a year; the IMF could not be
   reached from the runners.
8. **Sanctions** counts are numbers of designations, not economic intensity; OFAC is a US unilateral
   list; EU and UK lists are not yet included.
9. **The election calendar is reported, not verified.** Entries without a cited source are shown as
   such. Each must be checked against the national electoral authority before GIL relies on it.

## 6. Recommendations

1. **Keep coup probabilities unavailable.** Publish coups as verified-event monitoring only. A third
   attempt should not be made on the same data; it would need new signals (protest and elite-purge
   events from a licensed source such as ACLED) and a new protocol version.
2. **EL-BACK2: run a prospective test before any public use.** Archive the 1 January 2027 forecasts
   (append-only, like the alert archive) and score them when V-Dem publishes the 2027 values (March
   2028). Until then, show it only as an experimental lab result, as on the branch.
3. **Describe the political-violence models as situation-monitoring models,** not early warning. A
   separate onset-only target (protocol v1.2, written before running) could add neighbouring conflict,
   election proximity and protest data.
4. **Interstate tensions:** restrict the target to primary parties and add dyadic rivalry data after a
   licence check (for example the Correlates of War Militarized Interstate Disputes).
5. **Economic crises:** add monthly inflation and exchange-rate data from an openly licensed source;
   retry the IMF with a mirrored download.
6. **Sanctions:** add the EU consolidated list and the UK sanctions list, and store a dated daily
   snapshot so the indicator can be validated later.
7. **Elections:** add an analyst check step (status "verified" only after the electoral authority's
   page is cited) before any calendar entry is used in a GIL publication.
8. **PR 11 stays a draft.** Merging it would publish the risk monitor page; that needs your review and
   explicit approval.
