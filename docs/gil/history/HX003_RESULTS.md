# HX003 results: FAILED by its pre-set rule, narrowly, with a real but unproven signal on new conflicts

Protocol: [HX003_PROTOCOL.md](HX003_PROTOCOL.md) v1.0, frozen 21 December 2026 before any HX003
model was fitted (one download-only deviation, §10 of the protocol).
Run 1: GitHub Actions 50742428866; run 2: 50742442419; both commit c7b96ce, started back to back.
**Identical input checksums and 0 differences across every reported number** (tolerance 1e-6).
The Gleditsch-Ward file was byte-identical to the one used by HX001–HX002. Lab only: nothing
published; production model ew-cm-sb-1.0.0, its forecasts, Supabase and the live site untouched.

## 1. Verdict

**FAILED.** The primary test needed the 95% interval for the onset-case Brier skill of the
combined model against the ten-year conflict model to lie entirely above zero. It is
**+3.6% (95% interval −0.05% to +7.5%)**: the lower end misses zero by 0.0005. Under the frozen
rule this is a failure, and the agreed next step is HX004. The near miss is not a reason to
change the rule or re-run with variations; doing so would turn a confirmatory test into a search.

| Success criterion | Result | Met? |
| --- | --- | --- |
| S1 onset skill vs ten-year, h = 5, interval above 0 | +0.036 (−0.0005 to +0.075) | **no** |
| S2 ≥ 25% fewer false alarms at equal recall | 2,680 → 1,386 at recall 0.85 (−48%) | yes |
| S3 calibration (all cases, h = 5) | mean 0.255 vs observed 0.244 (4% off); no bin off by > 0.10 | yes |
| S4 gain in both halves | 1990–2004: +0.007; 2005–2020: +0.069 | yes (barely in the first half) |
| S5 h = 1 not contradicted | −0.005 (−0.030 to +0.016) | yes |

| Robustness criterion | Result | Met? |
| --- | --- | --- |
| R1 time-block bootstrap above 0 | +0.036 (+0.0006 to +0.075) | yes |
| R2 two-way (country × time-block) bootstrap above 0 | +0.036 (−0.031 to +0.097) | **no** |
| R3 positive with each region removed | +0.011 (Europe removed) to +0.067 (Africa removed) | yes |
| R4 positive on strict new cases | +0.076 (+0.036 to +0.122), 3,604 cases, 191 events | yes |
| R5 beats the regional-spillover model | +0.037 (−0.001 to +0.077) | yes |
| R6 beats all 20 placebo shuffles | placebo max +0.0013 | yes |

## 2. Data actually used

All core licences. UCDP/PRIO ACD 26.1 (2,816 conflict-years, 1946–2025); V-Dem v16 via OWID
(five series incl. the physical integrity and civil liberties indices); Maddison 2023; World Bank
WDI GDP per capita growth and inflation (API last updated 16 Dec 2026, 1960–2025); Gleditsch-Ward
list (same file as HX001–HX002). Panel 11,534 state-years, 181 states. Missing from 1985:
democracy 2.5%, WDI growth 3.2%, WDI inflation 11.9%, Maddison GDP 15.1%. Checksums are in both
run logs and the provenance manifests.

## 3. Main numbers (origins 1990–2020, five-year horizon)

| Onset cases (4,213; 357 with a new conflict) | Brier | AUC | Log loss | Mean forecast (observed 0.085) |
| --- | --- | --- | --- | --- |
| climatology | 0.0995 | 0.49 | 0.366 | 0.233 |
| ten-year model | 0.0726 | 0.71 | 0.273 | 0.133 |
| ten-year + regional spillover | 0.0726 | 0.78 | 0.271 | 0.140 |
| **combined** | **0.0699** | **0.82** | **0.247** | 0.118 |

| Warning on onset cases | Threshold | Alerts | Hits | False alarms | Missed | Precision | Recall |
| --- | --- | --- | --- | --- | --- | --- | --- |
| ten-year | 0.10 | 2,984 | 304 | 2,680 | 53 | 0.10 | 0.85 |
| combined | 0.10 | 1,767 | 309 | 1,458 | 48 | 0.17 | 0.87 |
| ten-year | 0.30 | 233 | 91 | 142 | 266 | 0.39 | 0.25 |
| combined | 0.30 | 299 | 106 | 193 | 251 | 0.35 | 0.30 |
| ten-year | 0.50 | 58 | 25 | 33 | 332 | 0.43 | 0.07 |
| combined | 0.50 | 89 | 36 | 53 | 321 | 0.40 | 0.10 |

One-year horizon (secondary): no gain on onsets (Brier 0.0221 vs 0.0220; 106 onsets in 4,768
cases), although AUC rises from 0.74 to 0.79.

Calibration of the combined model on onset cases is fair below 0.3 and over-confident above
0.5 (forecasts of 0.65 → 0.46 observed; 0.75 → 0.27, 15 cases).

## 4. Is it genuine prediction of new conflict? (Med's question)

**Not persistence.** The gain is on states at peace, and it is larger on states with no
conflict for ten years (+7.6%, interval +3.6% to +12.2%) than on all onset cases (+3.6%). On
ongoing conflicts the gain is small and uncertain (+1.5%, −3.9% to +6.8%). So whatever the
indicators add is about which peaceful states are at risk, not about conflicts continuing.
Caution: R4 was pre-registered as a direction check, not as a significance test, and it is one
of several comparisons, so its interval is descriptive.

**Not regional contagion, as measured here.** The ten-year model plus the share of conflict in
the same UCDP region is no better than the ten-year model (−0.05%), and the combined model
beats it by as much as it beats the ten-year model. Caveat: UCDP regions are coarse; a
neighbour-based (contiguity) measure could tell a different story.

**Some regional concentration.** By region, the gain is largest in Europe (+21%, interval
+10% to +40%), positive but uncertain in Asia and Oceania (+5.7%) and the Middle East (+3.5%),
zero in Africa (+0.04%) and negative in the Americas (−5.2%). Dropping Europe cuts the overall
gain from +3.6% to +1.1% (interval −3.0% to +5.1%). Africa, where most new conflicts happen,
shows no gain at all. This is the most important limitation: the model is not yet better where
early warning matters most.

**Not noise or overfitting to chance patterns.** With the added indicators shuffled across
countries within each year, 20 times, the best skill was +0.13%; the real model's +3.6% is far
above every shuffle. The signal is real in the historical data; what is not established is
that it is large and stable enough.

**Time concentration.** The gain sits in 2005–2020 (+6.9%, interval +3.0% to +11.0%) and is
close to zero in 1990–2004 (+0.7%, −6.3% to +6.3%). The time-block bootstrap still puts the
overall gain above zero (R1), but the two-way bootstrap, which allows for both country and
common-year dependence, gives −3.1% to +9.7%.

## 5. Is the country-cluster bootstrap sufficient? (answer from the data)

No, not on its own. It handles dependence within a country over time, which is the largest
source of dependence. But the two-way interval here is about 1.7 times as wide as the country
interval (12.8 vs 7.5 percentage points): common shocks across countries in the same years
matter, and a country-only interval overstates certainty. Region-level resampling is not
possible with five regions, so leave-one-region-out is the right check there. Recommendation:
from now on GIL reports the two-way interval next to the country interval for any model
proposed for publication, and treats a result that passes only the country interval as
fragile. This is a change to future protocols, not to HX003's verdict.

## 6. What this means for GIL

1. **No production change and no new model proposal.** HX003 failed its frozen rule.
2. **The structural indicators are a real but modest signal** for new conflicts in peaceful
   states, strongest in Europe and in 2005–2020, absent in Africa. They are worth keeping as
   *analyst context* on country pages (for example "repression and civil-liberties indicators
   are in the worst decile"), clearly labelled, but not as published probabilities.
3. **Fewer false alarms is the most usable finding:** at the same recall, about half the
   alerts. That matters for a monitoring product, but it rests on a model that did not pass.
4. **Do not iterate on HX003.** Re-running it with other features, periods or bootstrap choices
   until it passes would be overfitting. The one honest way to confirm it is prospective: score
   the frozen HX003 model's forecasts issued for 2026–2030 when the outcomes arrive.

## 7. Next: HX004 (as agreed for a failure)

Event-based signals in the political-instability area: coups and attempted coups, with the
Cline Center Coup d'État Project (CC BY 4.0, core-eligible). Questions: (a) do coup histories
improve forecasts of new coup attempts over the recent-history baseline (where Phase 3's
coup model only matched persistence), and (b) do coup attempts add to forecasts of new
intrastate conflict? It needs one manual download by Med, because the Illinois Data Bank
refuses GitHub's servers. Leader exits (Archigos) and historical sanctions (GSDB) stay out of
the core: Archigos has no stated licence and only an old public version; GSDB is
non-commercial. Draft success rules are in [ROADMAP.md](ROADMAP.md).

## Corrections (21 December 2026, consolidation review)

* §4 says the signal is "not regional contagion". That holds for the Brier score only. Adding the
  regional conflict share to the ten-year model raises AUC on new conflicts from 0.71 to 0.78,
  about two-thirds of the combined model's gain (0.82).
* The calibration pass (S3) is for all cases. On new-conflict cases the mean forecast was 11.8%
  against 8.5% observed, 39% too high.
* HX003's test years overlap those of HX002, which suggested the hypothesis, so it is not
  independent confirmation.
* The programme's current reading, and the decision not to run further experiments, are in
  [RESEARCH_REPORT.md](RESEARCH_REPORT.md).
