# HX004 results: coups. Both questions FAILED

Protocol: [HX004_PROTOCOL.md](HX004_PROTOCOL.md) v1.0, frozen 21 December 2026 (commit 97e1e59)
before any HX004 model was fitted. Runs: GitHub Actions 50890310200 and 50891733242, commit
d1ad23a. **Identical inputs (all checksums), and every reported number agrees within 2.7e-7** (protocol
tolerance 1e-6; an earlier version of this page said "0 differences").
Lab only: nothing published; production model, forecasts, Supabase and the live site untouched.

Run notes (no design change): the first pair of runs on 97e1e59 was cancelled before modelling
because git had normalised the Cline file's line endings, so its checksum would not have matched;
commit d1ad23a stores it byte for byte. One run on d1ad23a (50890290175) stopped while
downloading Maddison (the host returned a web page); it was re-run.

## 1. Verdicts

| Question | Primary result (onset cases) | Verdict |
| --- | --- | --- |
| H1: do conflict, political and economic indicators beat coup history for new coup attempts (3 years)? | Brier skill −1.9% (95% CI −6.4% to +2.9%); two-way −9.6% to +4.8% | **FAILED** (no criterion met) |
| H2: does coup history improve HX003's forecasts of new intrastate conflict (5 years)? | Brier skill −0.27% (−0.48% to −0.09%); two-way −0.69% to +0.07% | **FAILED** (slightly worse; country interval entirely below zero) |

## 2. Data

Cline v2.1.1 (975 events 1945–2022; SHA-256 `1b64148d…8ce1fa`), plus the HX003 inputs (same
checksums as HX003 where the sources had not changed). 621 coup-years matched to states in the
panel. Not matched (11 country-years): microstates outside the main Gleditsch-Ward list
(Dominica 1981; Grenada 1979, 1983; São Tomé and Príncipe 1995, 2003; Seychelles 1977, 1979,
1981; COW 393 in 1993), Brazil 1945 (before the panel starts) and Sudan 1955 (before
independence).

## 3. H1: new coup attempts

Origins 1990–2019; 4,443 onset cases (no coup event in the previous five years), 223 with a
coup attempt in the next three years (5.0%).

| Onset cases | Brier | AUC | Log loss | Mean forecast (observed 0.050) |
| --- | --- | --- | --- | --- |
| climatology | 0.0606 | 0.51 | 0.260 | 0.163 |
| coup history (comparator) | **0.0506** | 0.63 | 0.214 | 0.107 |
| combined (test) | 0.0515 | **0.74** | **0.197** | 0.095 |

| Threshold (onset cases) | Model | Alerts | Hits | False alarms | Precision | Recall |
| --- | --- | --- | --- | --- | --- | --- |
| 0.10 | coup history | 1,668 | 133 | 1,535 | 0.08 | 0.60 |
| 0.10 | combined | 1,685 | 154 | 1,531 | 0.09 | 0.69 |
| 0.20 | combined | 567 | 69 | 498 | 0.12 | 0.31 |
| 0.30 | combined | 201 | 26 | 175 | 0.13 | 0.12 |

* Ranking improves (AUC 0.63 → 0.74; 27% fewer false alarms at equal recall), but the
  probabilities are too high: on all cases the mean forecast is 0.126 against 0.076 observed
  (65% too high), and forecasts of 0.3–0.4 come true 18% of the time. Precision never reaches
  20% at any reported threshold (0.05–0.30), so S3 fails too.
* By period: −4.3% in 1990–2004, +0.5% in 2005–2019. By region: gain in Europe (+19%) and the
  Middle East (+5%), loss in Africa (−8.7%, interval −18% to −2%), where most coups happen.
* Placebo: the best shuffled copy scored +2.2%, above the real model's −1.9%.
* Sensitivity with conspiracies counted: −0.5% (−5.1% to +4.4%).

## 4. H2: coup history added to the HX003 conflict model

Same 4,213 onset cases and 357 new conflicts as HX003 (the comparator reproduces HX003's Brier
of 0.0699 exactly). Adding coup history changes almost nothing and makes forecasts slightly
worse (Brier 0.0701; AUC 0.822 → 0.820), in every region and in 1990–2004; no change in
2005–2020.

## 5. What this means

1. **Coups are not forecast better than "has this country had coups recently?"** with annual
   open data. That matches Phase 3 (PI-COUP equal to persistence) with a different coup dataset,
   a longer history and stricter checks: two independent attempts now agree.
2. **A recurring pattern across HX002–HX004:** adding structural indicators raises AUC
   (better *ranking* of risky cases) but not the Brier score, because the extra-feature models
   are miscalibrated on the rare onset cases (too high for coups, too high above 0.5 for
   conflicts). A model that ranks well but states the wrong probabilities is not usable for
   published probabilities, but it can still order a watch list.
3. **No production change, nothing published.** The coup inputs are not useful for the
   conflict model either.

## 6. Recommendation

* Stop adding further structural or event-history indicators to the annual models for now:
  three frozen tests (HX002 PV, HX003, HX004) gave no robust probability gain.
* If Med wants one more experiment, the evidence points to **calibration, not more inputs**:
  HX005 would test, under a frozen protocol, whether one pre-specified recalibration step
  (logistic recalibration of the combined model on the most recent ten resolved years at each
  origin) turns the consistent ranking gain into a Brier gain for new conflicts and coups,
  with the HX003 resampling checks. One procedure, decided in advance, to avoid a search.
* Otherwise, consolidate: the ten-year conflict model (passes the lab gate since HX001), the
  prospective HX003 check, and a methods note on what historical data can and cannot do for GIL.

## Later notes (21 December 2026)

§3 reports only the best placebo (+2.2%). In fact all 20 shuffled versions had a better Brier skill
than the real model (−1.9%), so the added indicators made coup probabilities worse than noise did.

The HX005 option in §6 was started and then discontinued without a finding. See
[HX005_DISCONTINUED.md](HX005_DISCONTINUED.md). The programme's current reading is in
[RESEARCH_REPORT.md](RESEARCH_REPORT.md).
