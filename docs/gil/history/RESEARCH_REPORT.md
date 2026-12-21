# GIL historical research programme, HX001–HX004: technical report

21 December 2026. Draft PR 12, branch `claude/project-thread-jc8sxd`. Short version:
[EXECUTIVE_SUMMARY.md](EXECUTIVE_SUMMARY.md).

Lab research only. The production model ew-cm-sb-1.0.0, its forecasts, Supabase and the live
site were not changed. Every number below was checked against the original job logs on 21
December 2026. The logs are stored in [evidence/](evidence/README.md).

## 1. Question and conclusion

The programme asked whether long-run historical data can improve GIL's forecasts, above all for
**new** events, where the production model is weakest.

**Conclusion.** On the evidence so far, no. Structural indicators (democracy, regime change,
income, growth, inflation, repression) and coup history did not reliably improve forecast
probabilities for new events. They did rank countries better for conflict within states. That
ranking gain was observed, but it was never the tested claim, and a simple regional measure
reproduces much of it.

## 2. Data, licences and checksums

All inputs except the state list have licences that allow commercial use. Every experiment that
used a file used the same version of it.

| Source | Used in | Licence | Coverage used | SHA-256 |
| --- | --- | --- | --- | --- |
| UCDP/PRIO Armed Conflict Dataset 26.1 | HX001–HX004 | CC BY 4.0 | 1946–2025 | `5f951743222964674a446e32a5a871077b29bd13349588d85fc59953d89c878a` |
| V-Dem v16 via Our World in Data: electoral democracy | HX002–HX004 | CC BY-SA 4.0 (V-Dem), CC BY 4.0 (OWID) | to 2025 | `9863dfb207f11ce67249fc608c0338f1c8834e13e25581ed6597b37cbb8b3863` |
| V-Dem via OWID: liberal democracy | HX002–HX004 | as above | to 2025 | `b9c23fc8e55f132bafb0288628ebf83252cef97c6cd243fbcf2b5e1c0e82569d` |
| V-Dem via OWID: Regimes of the World | HX002–HX004 | as above | to 2025 | `9d1e6606eda71bae9017c1e959411e38add5a7853a96e478de418d3e60d93fc2` |
| V-Dem via OWID: physical integrity | HX003–HX004 | as above | to 2025 | `7721659c37e24316eaa33330aeac1777bc63a5e4112df2e8ceed86e38789baa9` |
| V-Dem via OWID: civil liberties | HX003–HX004 | as above | to 2025 | `91ce7e082e72b40655f0eb38d02f73a65ce97d14e6ab3a276f4ff881c5e77b9c` |
| Maddison Project Database 2023 | HX002–HX004 | CC BY 4.0 | to 2022 | `ecc5916ca12789b983fc4be437f8a354bbf4291323605324ac3e0aea4c57cbb6` |
| World Bank WDI, GDP per capita growth | HX003–HX004 | CC BY 4.0 | 1960–2025, updated 16 Dec 2026 | `8784eefa9156c841690a004eac9343ee33effe5bc51f94858ca57d20e4f8a019` |
| World Bank WDI, inflation | HX003–HX004 | CC BY 4.0 | 1960–2025, updated 16 Dec 2026 | `0691e0cecc8ac6c9b38dfa95dce9ac7ac619c3a8bfbff92037360642b94a8e8f` |
| Cline Center Coup d'État Project 2.1.1 | HX004 | CC BY 4.0 | 1945–2022 | `1b64148d16fa8e100cab87908310817da5223f0b34c11aec4ff6dc9f118ce1fa` |
| Gleditsch-Ward state list | HX001–HX004 | **none stated**; reference use only | to 2017, carried forward | `c9e559020492c246d2d7b60ac5b6fbd75ba1e681136be2212ed1444b0a28e067` |

V-Dem's share-alike term applies to derived V-Dem data, even in a paid product. The state list
needs written permission or a replacement before any product use. Only the Cline file is stored
in the repository. The others are downloaded, so an exact rerun depends on the owners still
serving the same files. Licence evidence for all 37 sources reviewed is in
[INVENTORY_TABLES.md](INVENTORY_TABLES.md).

## 3. Method

* **Unit:** one row per independent state per year, 1946–2025 (11,534 state-years, 181 states).
* **Walk-forward testing:** models are refitted at each forecast year and trained only on earlier
  years. Inputs are lagged one year (two for Maddison).
* **New-event cases:** states with no such event recently. For conflict, this means none in the
  current and previous year. For coups, it means none in five years.
* **Probability accuracy:** Brier score, reported as skill against a named comparison model.
* **Discrimination:** AUC, the chance that a state with a coming event is ranked above one
  without. 0.5 is no better than guessing.
* **Uncertainty:** 95% intervals from resampling whole countries. From HX003, also a two-way
  interval that resamples countries and five-year periods, tests with each region removed, and
  20 placebo runs with shuffled indicators.
* **Frozen rules:** each protocol was committed before its first valid run:
  [HX001](HX001_PROTOCOL.md), [HX002](HX002_PROTOCOL.md), [HX003](HX003_PROTOCOL.md) and
  [HX004](HX004_PROTOCOL.md). HX002 was corrected to v1.0.1 after a data-reading fault, when some
  interim verdicts had been seen. Its deviation log records them.

## 4. Classification of findings

"Supported" means the interval required by the protocol lies above zero. It does not mean
confirmed on independent data. Nothing here has been.

### Statistically supported

| Finding | Evidence | Limits |
| --- | --- | --- |
| Ten years of conflict history beats current status alone (HX001, five years ahead) | All cases +7.3% (+4.2% to +10.4%); new conflicts +4.3% (+1.1% to +7.6%); passed the lab gate | Not HX001's main hypothesis; the comparison model is weak on new conflicts (AUC 0.47); no two-way interval |
| Combined indicators beat the baseline for economic shocks, all cases (HX002) | +2.3% (+0.3% to +4.3%); passed the lab gate | One of five targets, with no correction for multiple tests; gain mostly from 1960–1989; −0.9% on new shocks; badly over-confident above 50%; the programme rule needed two supported targets |

### Inconclusive

| Question | Skill (95% interval) |
| --- | --- |
| Conflict history to 1946 against ten years, new conflicts (HX001 main question) | −0.5% (−2.6% to +1.6%) |
| Intrastate conflict, all cases (HX002) | +1.3% (−1.2% to +3.6%) |
| Interstate conflict (HX002) | −1.5% (−9.0% to +4.8%) |
| Democratic decline (HX002) | +1.2% (−1.1% to +3.6%) |
| Regime change (HX002) | +0.5% (−1.2% to +2.0%) |
| Training from 1926 instead of 1946 (HX002, exploratory) | Decline −0.4%, shocks −0.6%, regime change +0.1%; all intervals include zero |

### Failed against a pre-set rule

| Test | Country interval | Two-way interval | Why it failed |
| --- | --- | --- | --- |
| HX003: combined indicators, new intrastate conflict | +3.6% (−0.05% to +7.5%) | −3.1% to +9.7% | Both intervals include zero |
| HX004 H1: indicators, new coup attempts | −1.9% (−6.4% to +2.9%) | −9.6% to +4.8% | No criterion met |
| HX004 H2: coup history added to HX003 | −0.27% (−0.48% to −0.09%) | −0.69% to +0.07% | No criterion met; slightly worse |

### Observed, but not tested as claims

These patterns can suggest hypotheses. They are not findings.

* AUC gains in HX002–HX004. No intervals were computed for them.
* 48% fewer false alarms at equal recall in HX003 (2,680 to 1,386), from a model that failed.
* HX003's gain on states at peace for ten years: +7.6% (+3.6% to +12.2%). This was
  pre-registered as a check on direction only.

## 5. What each experiment tells us

### HX001: more memory of the same thing

* **Indicators:** the useful part of conflict history is mostly in the last ten years.
* **Probability accuracy:** older history changed nothing measurable.
* **Discrimination:** AUC on new conflicts rose from 0.61 to 0.66, with 100 more false alarms at
  the 30% threshold.
* **Limitation:** conflict before 1946 is invisible to the data.

Details: [HX001_RESULTS.md](HX001_RESULTS.md).

### HX002: different kinds of history, five areas

* **Indicators:** no general benefit. The one supported result does not carry over to new shocks.
* **Probability accuracy:** four of five targets were inconclusive. Forecasts were too high for
  interstate conflict, democratic decline and regime change.
* **Discrimination:** for new events, AUC rose against the best baseline by Brier score: conflict
  0.61 to 0.72, decline 0.47 to 0.70, regime change 0.50 to 0.64, shocks 0.47 to 0.58. For
  interstate conflict, the plain ten-year model ranked best (0.72 against 0.70).
* **Limitation:** warnings with useful precision caught fewer than one in five new events.

Details: [HX002_RESULTS.md](HX002_RESULTS.md).

### HX003: the stricter test for new intrastate conflict

Based on 4,213 cases and 357 new conflicts, 1990–2020.

| Model | Brier (lower is better) | AUC | Mean forecast (observed 8.5%) |
| --- | --- | --- | --- |
| Ten-year conflict history | 0.0726 | 0.71 | 13.3% |
| Ten-year plus regional conflict share | 0.0726 | 0.78 | 14.0% |
| Combined indicators | 0.0699 | 0.82 | 11.8% |

* **Indicators:** they carry some signal. The real model beat all 20 shuffled versions.
* **Probability accuracy:** the gain is too uncertain to claim. It was +0.7% in 1990–2004 and
  +6.9% in 2005–2020. By region it ranged from +21% in Europe to zero in Africa and −5% in the
  Americas. Without Europe it was +1.1% (−3.0% to +5.1%). At one year ahead there was no gain.
* **Discrimination:** the regional share alone reproduces about two-thirds of the AUC gain. The
  earlier conclusion that the signal is "not regional contagion" holds for Brier score only.
* **Limitation:** calibration passed on all cases, but on new-conflict cases the average forecast
  was still 39% too high.

Details: [HX003_RESULTS.md](HX003_RESULTS.md).

### HX004: coups

Based on 4,443 cases and 223 with a new coup attempt within three years, 1990–2019.

* **Indicators:** they did not beat the simple question "has this country had a coup recently?".
  Coup history did not help forecast conflict.
* **Probability accuracy:** slightly worse than coup history alone. Across all cases the average
  forecast was 65% too high. In Africa the model was clearly worse (−8.7%, −18.3% to −2.1%).
* **Discrimination:** AUC rose from 0.63 to 0.74. Yet all 20 versions with shuffled indicators had a
  better Brier skill than the real model.
* **Limitation:** precision never reached 20% at any reported threshold, and data end in 2022.

GIL's separate Phase 3 work (draft PR 11), using a different coup dataset, also found that its
coup model only matched persistence. Details: [HX004_RESULTS.md](HX004_RESULTS.md).

### The pattern across experiments

A model can put countries in roughly the right order and still state the wrong probabilities.
That happened here for conflict and coups. The combined models forecast too much risk for rare
new events. Whether recalibration would correct this is **unknown** (§6).

## 6. HX005: started, flawed, discontinued

HX005 asked whether one recalibration step would turn better ranking into better probabilities.

1. Med chose HX005 on 21 December. Protocol v1.0 was frozen and run twice, with identical results
   (runs 50894244314 and 50894263103).
2. By its own rules, v1.0 returned a pass for new conflicts (+5.1%, +2.2% to +7.4%) and a fail for
   coups (+0.3%, −2.3% to +2.9%).
3. A code check then found a timing flaw. The recalibration step used each state's conflict or
   coup status in the forecast year, although the protocol allows only the year before.
   **The v1.0 output is therefore not a finding, including the pass.**
4. A corrected v1.1 was frozen. Its runs (50896305973 and 50896322440) stopped before fitting any
   model, because the state-list website returned a holding page. There are no v1.1 results.
5. Med then directed the programme to consolidate, and HX005 was discontinued.

**Why it was not pursued.** The aim is to establish what has been learned, not to add experiments
until one succeeds. HX005 would have been another test on the same 1990–2020 years whose results
prompted it. Even a clean pass would have needed new data to confirm it. Whether the v1.0 pass
would survive the correction is unknown. Full record:
[HX005_DISCONTINUED.md](HX005_DISCONTINUED.md).

## 7. Limitations of the whole programme

1. **No independent validation yet.** Repeated runs show that the calculations reproduce. They do
   not show that the findings hold on new data.
2. **The same years were used repeatedly.** HX003 was called confirmatory, but its test years
   overlap those of HX002, which suggested it. Its interval does not reflect that.
3. **A timing weakness in HX001–HX004, found during this review.** Inputs are lagged for
   publication delay, but training outcomes are used up to the forecast year itself. In reality
   the last year or two of outcomes would not yet have been published. Both the test and
   comparison models had this advantage. Its effect on the results has not been measured.
4. **Today's data, not the data of the time.** V-Dem, Maddison and the World Bank revise history.
5. **Country intervals are too narrow on their own.** In HX003 the two-way interval was 1.7 times
   as wide. HX001 and HX002 have only the country interval.
6. **Few new events.** Five-year windows overlap, so there is less information than the case
   counts suggest.
7. **Prediction is not causation.**

## 8. What to keep and what to abandon

| Keep for future research | Reason |
| --- | --- |
| Ten-year conflict history as the standard comparison model | The best-supported result; any new model should beat it |
| Regional conflict share as a second comparison model | One simple number ranks nearly as well as the full set of indicators |
| Ranking of new intrastate conflict risk, tested only on future data | Better ranking recurred in HX002 and HX003, on overlapping data |
| The testing tools: frozen protocols, two-way intervals, placebo runs, regional checks | They stopped weak results from being presented as findings |
| The frozen 2026–2030 forecasts | The only independent test already in place |

| Abandon | Reason |
| --- | --- |
| Conflict memory back to 1946 as a route to better probabilities | No measurable gain (HX001) |
| Training global models on 1926–1945 | No gain; about 69 states, a third of GDP values missing, no open conflict series |
| Annual structural indicators for coup probabilities | Failed, and worse in Africa |
| Coup history as an input to the conflict model | Slightly worse |
| XGBoost on these annual data | Worse than the simpler model on Brier score for all five targets in HX002 (all cases) |
| More variations of HX003–HX005 on 1990–2020 | Would be a search for a favourable result |

| Pause | Reason |
| --- | --- |
| Economic shocks | A single supported result that is weak after 1990 and absent for new shocks |
| Interstate conflict | No gain; needs data whose licences are restrictive or unknown |
| Democratic decline and regime change | Inconclusive, with forecasts too high |

## 9. Reproducibility and validation evidence

| Experiment | Code version | Runs compared | Largest difference |
| --- | --- | --- | --- |
| HX001 | f9da920, 7e32457 | 50317443761, 50319295357 | none |
| HX002 | d54071d | 50324118406, 50324160923 | none |
| HX003 | c7b96ce | 50742428866, 50742442419 | none |
| HX004 | d1ad23a | 50890310200, 50891733242 | 0.00000027 (tolerance 0.000001) |
| HX005 v1.0 (flawed) | 04acf52 | 50894244314, 50894263103 | none |

* [evidence/](evidence/README.md) holds results, job logs (failed runs included), the original HX003 archive, checksums and a
  script that rechecks them.
* To rerun an experiment, check out the commit shown, not the latest branch.
* **Independent validation, pending:** HX003 forecasts for 2026–2030 were
  [frozen](prospective/HX003_PROSPECTIVE.md) on 21 December 2026 (174 states, 140 of them
  new-conflict cases). Final scoring is possible from about mid-2031. They are not for
  publication. All inputs were already published when they were issued, so the timing weakness
  in §7 does not affect their issue.

## 10. Recommendation

**Stop testing on 1990–2020. Move to a prospective test of ranking for new intrastate conflict,
and publish no historical probabilities.**

1. **Leave the frozen HX003 forecasts and their scoring rule untouched.**
2. **Before issuing any further yearly set, freeze one new protocol.** It should use only
   outcomes published by the issue date, make ranking the primary measure, and use the regional
   model as the comparison to beat. The present rule scores Brier skill, so a ranking claim needs
   its own protocol.
3. **Accept that this is slow.** With about 15 new conflicts expected among 140 states, the
   standard error of an AUC near 0.82 is roughly 0.07. This is an approximation (Hanley-McNeil
   formula). One window cannot separate 0.82 from 0.78, or reliably from 0.71.
4. **Decide in advance when to stop.** If the combined model does not out-rank the regional model
   over several windows, drop the structural indicators.

**Why this direction.** Better ranking of new conflicts is the only pattern that recurred in
the programme, and future outcomes are the only data not already used to find it. Other ideas,
such as monthly or event-based signals, may be worth testing, but these experiments provide no
evidence for or against them.
