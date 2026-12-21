# HX002 results: combined historical indicators help in one coverage area out of five

Protocol: [HX002_PROTOCOL.md](HX002_PROTOCOL.md) v1.0.1, frozen before the corrected runs (the
deviation log in §9 records the two data-reading faults found in the first two runs).
Corrected run 1: GitHub Actions run 50324118406, 18 December 2026, commit d54071d.
Corrected run 2 (reproducibility): run 50324160923, same commit. **All inputs had identical
SHA-256 checksums and every reported number was identical** (0 differences across the summary).
A third run (50325941742) that only prints extra region and decade tables agreed within 1.6e-5.
Lab only. Nothing published; production model ew-cm-sb-1.0.0, its forecasts and the live site
are untouched.

## 1. Data actually used (all core, commercially usable licences)

| Input | Licence | What the run saw |
| --- | --- | --- |
| UCDP/PRIO ACD 26.1 | CC BY 4.0 | 2,816 conflict-years, 1946–2025; SHA-256 `5f951743…c878a` |
| V-Dem v16 via Our World in Data (electoral and liberal democracy, Regimes of the World) | CC BY-SA 4.0 (V-Dem), CC BY 4.0 (OWID) | 1789–2025; three files, checksums in the run log |
| Maddison Project Database 2023 | CC BY 4.0 | 131,144 rows, years 1–2022 (dataverse.nl file 421302) |
| Gleditsch-Ward state list | reference list only | 216 spells; ends 2017 (server date 4 Jul 2018); later years carried forward |

Panel: 11,534 state-years (1946–2025), 181 states. Missing shares: democracy 3.6%, regime
category 3.6%, log GDP per capita 12.6%, 3-year growth 16.8%. Eleven state codes have no ISO3
match (e.g. 265 East Germany, 680 South Yemen, 817 South Vietnam are kept separate and get no
V-Dem/Maddison values; 31, 80, 315, 347, 511, 678, 711, 835 are small or historical states).

## 2. Main results (walk-forward, origins 1960 onwards, publication lags applied)

The test model is `combined_logit`: the ten-year conflict features plus democracy level,
liberal democracy, regime category, recent democratic and regime change, log GDP per capita,
growth, recent contractions and state age. It is compared with the best of three baselines
(climatology, the target's own recent history, and the HX001 ten-year conflict model). Skill is
the proportional reduction in Brier score; intervals are 95% country-cluster bootstrap (1,000
draws).

| Area | Target (horizon) | Best baseline | Skill vs best baseline, all cases | Verdict | Onset cases | Lab gate |
| --- | --- | --- | --- | --- | --- | --- |
| Political violence | PV-INTRA: intrastate conflict in the next 5 years | ten-year model | +0.013 (−0.012 to +0.036) | INCONCLUSIVE | +0.014 (−0.006 to +0.036) | not passed |
| Interstate tensions | IS-INTER: interstate conflict in the next 5 years | recent | −0.015 (−0.090 to +0.048) | INCONCLUSIVE | −0.035 (−0.115 to +0.029) | not passed |
| Elections and democracy | EL-DECLINE: electoral democracy falls ≥0.10 within 3 years | climatology | +0.012 (−0.011 to +0.036) | INCONCLUSIVE | +0.015 (−0.009 to +0.040) | not passed |
| Economic crises | EC-SHOCK: GDP per capita falls ≥5% in a year within 3 years | recent | **+0.023 (+0.003 to +0.043)** | **SUPPORTED** | −0.009 (−0.028 to +0.011) | **passed** |
| Political instability | PI-TRANS: regime category changes within 3 years (proxy) | recent | +0.005 (−0.012 to +0.020) | INCONCLUSIVE | +0.015 (−0.005 to +0.034) | not passed |

**Programme rule (§6): not met.** One target is SUPPORTED; the protocol requires at least two
before it counts as genuine historical value. With five tests, one interval just above zero is
what chance alone would produce now and then, so EC-SHOCK is a lead, not a finding.

The exploratory XGBoost version was worse than the logistic model on four of five targets and
never passed the gate.

## 3. Early-warning performance (onset cases: no event in the current state)

| Target | Model | Threshold | Alerts | Hits | False alarms | Missed | Precision | Recall |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| PV-INTRA (790 onsets in 7,679 cases) | ten-year | 0.1 | 5,750 | 656 | 5,094 | 134 | 0.11 | 0.83 |
| | combined | 0.1 | 3,794 | 622 | 3,172 | 168 | 0.16 | 0.79 |
| | ten-year | 0.3 | 436 | 143 | 293 | 647 | 0.33 | 0.18 |
| | combined | 0.3 | 488 | 153 | 335 | 637 | 0.31 | 0.19 |
| IS-INTER (410 in 9,143) | combined | 0.3 | 312 | 61 | 251 | 349 | 0.20 | 0.15 |
| EL-DECLINE (343 in 9,174) | combined | 0.1 | 729 | 73 | 656 | 270 | 0.10 | 0.21 |
| EC-SHOCK (939 in 7,320) | recent | 0.1 | 5,950 | 791 | 5,159 | 148 | 0.13 | 0.84 |
| | combined | 0.1 | 3,929 | 597 | 3,332 | 342 | 0.15 | 0.64 |
| | combined | 0.3 | 352 | 80 | 272 | 859 | 0.23 | 0.09 |
| PI-TRANS (1,025 in 8,145) | combined | 0.1 | 5,167 | 832 | 4,335 | 193 | 0.16 | 0.81 |

Discrimination on onsets (AUC), best baseline → combined: PV-INTRA 0.61 → 0.72; IS-INTER
0.62 → 0.70; EL-DECLINE 0.47 → 0.70; EC-SHOCK 0.47 → 0.58; PI-TRANS 0.50 → 0.64.

Lead time (onset years that at least one earlier forecast covering them flagged at 0.2):
PV-INTRA 165 of 263 (ten-year model 146); IS-INTER 50 of 119 (49); EL-DECLINE 15 of 154 (0);
EC-SHOCK 204 of 434 (recent 149); PI-TRANS 239 of 460 (recent 171). When a warning came, the
median lead was the longest possible (5 years for PV/IS, 3 for EL/EC/PI): risk that is flagged
tends to stay flagged, so lead time here says more about persistent high-risk states than about
sharp pre-onset signals.

**Interpretation.** The combined indicators rank new outbreaks better in every area (higher
AUC) and, for political violence, cut false alarms at the 10% threshold by 38% (5,094 → 3,172)
while losing 34 of 656 hits. But better ranking has not yet turned into a reliably better
probability (Brier). At thresholds that produce useful precision (0.3 and above), recall stays
below 20% in every area: these models do not yet give dependable early warning.

## 4. Calibration and stability across periods

* **PV-INTRA:** well calibrated across the range (e.g. forecasts of 0.85 → 0.87 observed).
* **IS-INTER:** over-forecasts everywhere above 0.1 (forecasts of 0.24 → 0.11 observed);
  mean forecast 0.093 vs 0.063 observed, which fails the 25% rule.
* **EL-DECLINE:** over-forecasts above 0.1 (0.24 → 0.16; 0.34 → 0.15).
* **EC-SHOCK:** reasonable up to 0.5, then badly over-confident (0.64 → 0.33; 0.74 → 0.37), and
  under-forecasts the lowest bin (0.06 → 0.105).
* **PI-TRANS:** over-forecasts above 0.3 (0.44 → 0.23).

| Brier, combined vs best baseline | 1960–1989 | 1990–2025 |
| --- | --- | --- |
| PV-INTRA | 0.1156 vs 0.1165 | 0.0863 vs 0.0880 |
| IS-INTER | 0.0775 vs 0.0755 | 0.0339 vs 0.0340 |
| EL-DECLINE | 0.0380 vs 0.0382 | 0.0355 vs 0.0361 |
| EC-SHOCK | **0.1462 vs 0.1522** | 0.1267 vs 0.1276 |
| PI-TRANS | 0.1224 vs 0.1231 | 0.1229 vs 0.1234 |

**The EC-SHOCK gain comes almost entirely from 1960–1989** (4% lower Brier) and nearly vanishes
after 1990 (0.7%). The model GIL would use today lives in the post-1990 world, so the one
SUPPORTED result is weakest exactly where it would matter. PV-INTRA is the only target whose
small gain holds in both periods.

**Region and decade** (from a third run, 50325941742, commit 582a03a, which only adds these
tables to the printed summary; same input checksums, all other numbers equal to runs 1–2 within
floating-point rounding, largest difference 1.5e-5 in one AUC):

| Brier, combined vs best baseline | Africa | Americas | Asia and Oceania | Europe | Middle East |
| --- | --- | --- | --- | --- | --- |
| PV-INTRA (vs ten-year) | **0.1369** vs 0.1400 | 0.0913 vs 0.0877 | **0.0971** vs 0.1003 | **0.0406** vs 0.0451 | 0.1408 vs 0.1347 |
| EC-SHOCK (vs recent) | **0.1628** vs 0.1692 | 0.1467 vs 0.1439 | 0.1007 vs 0.0949 | 0.0963 vs 0.0991 | **0.1839** vs 0.2036 |
| PI-TRANS (vs recent) | 0.1473 vs 0.1469 | **0.1325** vs 0.1374 | 0.1286 vs 0.1277 | **0.0871** vs 0.0899 | 0.0964 vs 0.0897 |

| Brier, combined vs best baseline | 1960s | 1970s | 1980s | 1990s | 2000s | 2010s | 2020–22/25 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| PV-INTRA | 0.1238 vs 0.1254 | 0.1142 vs 0.1133 | 0.1102 vs 0.1122 | 0.1081 vs 0.1095 | 0.0865 vs 0.0864 | **0.0696 vs 0.0730** | 0.0418 vs 0.0471 (174 cases) |
| EC-SHOCK | 0.0932 vs 0.0922 | **0.1610 vs 0.1697** | **0.1774 vs 0.1869** | 0.1320 vs 0.1410 | 0.0859 vs 0.0798 | 0.1572 vs 0.1565 | – |
| PI-TRANS | 0.1211 vs 0.1208 | 0.1245 vs 0.1252 | 0.1214 vs 0.1229 | 0.1356 vs 0.1402 | 0.0992 vs 0.1025 | 0.1199 vs 0.1158 | 0.1704 vs 0.1632 |

Reading: the political-violence gain is broad (three of five regions, five of seven decades,
largest in the 2010s) but the model is worse than the ten-year baseline in the Americas and the
Middle East. The economic-shock gain sits in Africa and the Middle East in the 1970s–1980s
(commodity and debt crises) and turns negative in the 2000s, which supports treating EC-SHOCK
as unconfirmed. The regime-change gain reverses after 2010.

## 5. Data before 1946: what it can and cannot do

| Period | States at end | State-years with V-Dem | with Maddison GDP | with UCDP/PRIO conflict data |
| --- | --- | --- | --- | --- |
| 1926–1935 | 69 | 92% | 68% | none |
| 1936–1945 | 69 | 91% | 67% | none |
| 1946–1959 | 92 | 94% | 87% | 100% |
| 1960–1989 | 151 | 95% | 92% | 100% |
| 1990–2022 | 174 | 98% | 92% | 100% |

Facts: before 1946 the commercially usable sources cover only the ~69 recognised states (most
of Africa and much of Asia were colonies and are not units at all), one third of those
state-years have no GDP figure, and there is no open-licence conflict series. Training on
1926–1945 as well as later years gave **no gain** for any target (skill 1926 vs 1946:
EL −0.004 (−0.013 to +0.005); EC −0.006 (−0.020 to +0.006); PI +0.001 (−0.003 to +0.005)).

Interpretation: the interwar years are useful for case studies and analogues (e.g. the 1930s
democratic collapses), not as extra training data for global probability models. Pre-1946
conflict history needs COW (non-commercial, research environment only) or a GIL-built record
from open sources; neither may enter the core system under Med's decision.

## 6. What this means for GIL

1. **No HX002 probability may be published.** EC-SHOCK passed the lab gate, but it is a single
   result out of five, its gain is concentrated before 1990, and it is over-confident above 0.5.
   Under the protocol it is a candidate for a confirmatory test, not for publication.
2. **Political violence is the most promising area.** It has the live product, the largest
   ranking gain on new outbreaks (AUC 0.61 → 0.72), 38% fewer low-threshold false alarms, good
   calibration, and a small gain in both eras. Its interval still includes zero, so it is
   unproven.
3. **Interstate tensions is the weakest.** No model beats the target's own recent history and
   all over-forecast; it needs different information (rivalries, alliances, crises), most of
   which is under restrictive or unknown licences today.
4. **Democratic decline and regime change** are rare, and the models over-forecast; warnings
   reached 15 of 154 declines at 0.2. Better targets (V-Dem's episode data) and leader-exit and
   coup data are the obvious next inputs.

## 7. Next concrete experiment: HX003 (recommended)

**Question.** Do the combined political and economic indicators improve GIL's forecasts of
*new* intrastate conflict at the horizons the live product uses, compared with the ten-year
model, when the economic block is updated with World Bank data so that it runs to 2025?

**Why this one first.** It targets GIL's known main weakness (the v2 audit: the live model is
mostly persistence and weak on onsets), in the area with the best HX002 signal and the live
product, using only core licences (UCDP, V-Dem, Maddison, World Bank WDI, all CC BY or
CC BY-SA). It needs no approval or download from Med.

**Design (to be frozen before running).** Annual state-year panel 1960–2025; targets: any
UCDP/PRIO intrastate conflict in the next 1 and 5 years among states with none now (onset
cases are primary, not secondary); features as HX002 plus WDI GDP growth and inflation and
V-Dem physical-violence and civil-liberties indices (open via OWID); 1-year lag; origins
1990–2020 (the post-Cold-War world, where HX002 showed the EC gain disappeared); logistic model
only (XGBoost added nothing in HX002); two identical runs.

**Success, decided in advance.**

* Primary: onset Brier skill vs the ten-year model with the 95% interval above zero at the
  5-year horizon (and not below zero at 1 year).
* Early warning: at the threshold giving the same recall as the ten-year model at 0.1, at
  least 25% fewer false alarms.
* Calibration: mean forecast within 25% of the observed rate and no 0.1-wide bin with ≥50
  cases off by more than 0.1.
* Stability: Brier gain in both 1990–2004 and 2005–2020 origins.

If all four hold in two identical runs, the indicators become a candidate input for model
version 1.2.0 (a production protocol, version number and rollback plan go to Med first). If the
primary test is inconclusive again, we stop adding structural indicators to the conflict model
and move effort to event-based signals (coups, leader exits, sanctions) in HX004.

**Expected value.** Fact: HX002 measured onset skill +0.014 (−0.006 to +0.036) and 38% fewer
low-threshold false alarms at 5 years. Judgement: a confirmatory test restricted to 1990+ with
fresher economic data has a fair chance (roughly one in three, a guess, not a measurement) of
moving the interval above zero; if it does, it is the first evidence that GIL can beat its own
conflict memory on new outbreaks, which is the claim every early-warning product has to make.
Either outcome narrows what GIL should build next. Cost: about a day of lab work and two
Actions runs.

**Then HX004 (needs one decision or download from Med):** coups and irregular leader exits
(PI area) with Cline coups (CC BY 4.0, but the Illinois Data Bank refuses GitHub, so one manual
download) and sanctions episodes from official lists; Archigos and Powell-Thyne stay on hold
until their owners confirm licence terms.

## Corrections (21 December 2026, consolidation review)

* §3 says the combined indicators "rank new outbreaks better in every area". That compares them
  with the best baseline by Brier score. For IS-INTER, the ten-year model ranked new cases better
  than the combined model (AUC 0.718 against 0.698).
* The third run's largest difference from runs 1–2 is 1.5e-5 (in an AUC), not 1.2e-6 as first
  written. The text above is corrected.
* The programme's current reading of these results is in [RESEARCH_REPORT.md](RESEARCH_REPORT.md).
