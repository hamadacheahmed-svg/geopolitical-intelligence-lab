# HX001 results: long conflict memory does not measurably improve forecasts

Protocol: [HX001_PROTOCOL.md](HX001_PROTOCOL.md) v1.0, frozen before the run.
Run 1: GitHub Actions run 50317443761, 18 December 2026, commit f9da920.
Lab only. Nothing published; production model ew-cm-sb-1.0.0 untouched.

## Data actually used

| Item | Value |
| --- | --- |
| UCDP/PRIO ACD 26.1 | 2,816 conflict-years, 1946–2025; server date 8 Jun 2026; SHA-256 `5f951743…c878a` |
| Gleditsch-Ward state list | 216 spells; last end date 2017, server date 4 Jul 2018; SHA-256 `c9e55902…8e067` |
| Panel | 11,534 state-years, 181 states, 1946–2025; 1,811 state-years with intrastate conflict; 290 onsets |
| Not matched | ACD codes 55 (Grenada) and 751 (Hyderabad, 1948) are not in the main state list (they are microstates or short-lived), so their conflict-years are not in the panel |

## Main result (primary run: 5-year horizon, 1-year publication lag, origins 1960–2020)

**H1: INCONCLUSIVE.** On the 7,679 onset cases (790 with a conflict in the next five years),
the long-memory model's Brier skill against the ten-year-memory model is **−0.005, 95%
interval −0.026 to +0.016**. Remembering conflicts back to 1946 neither helped nor clearly
hurt. The same verdict holds in all four runs (h = 1 or 5, lag 0 or 1).

| Model (all 9,468 cases) | Brier | AUC | Skill vs climatology (95% CI) | Skill vs persistence (95% CI) | Gate |
| --- | --- | --- | --- | --- | --- |
| climatology | 0.1869 | 0.50 | 0 | −0.72 | baseline |
| persistence | 0.1085 | 0.77 | 0.42 (0.35 to 0.49) | 0 | baseline |
| short_logit (10-year memory) | 0.1006 | 0.84 | 0.46 (0.38 to 0.53) | 0.073 (0.042 to 0.104) | passed |
| long_logit (memory since 1946) | 0.1005 | 0.85 | 0.46 (0.38 to 0.53) | 0.074 (0.033 to 0.112) | passed |
| long_xgb | 0.1064 | 0.84 | 0.43 (0.35 to 0.51) | 0.019 (−0.037 to 0.074) | not passed |

| Onset cases (7,679, 790 events) | Brier | AUC | Skill vs persistence (95% CI) |
| --- | --- | --- | --- |
| persistence | 0.0931 | 0.47 | 0 |
| short_logit | 0.0891 | 0.61 | 0.043 (0.011 to 0.076) |
| long_logit | 0.0896 | 0.66 | 0.038 (−0.004 to 0.079) |
| long_xgb | 0.0961 | 0.64 | −0.032 (−0.099 to 0.032) |

Warning performance on onset cases at the 30% threshold (five-year horizon):

| Model | Alerts | Hits | False alarms | Missed | Precision | Recall |
| --- | --- | --- | --- | --- | --- | --- |
| short_logit | 436 | 143 | 293 | 647 | 0.33 | 0.18 |
| long_logit | 575 | 182 | 393 | 608 | 0.32 | 0.23 |

## Reading

1. **Fact (from this run):** a simple model of the last ten years of conflict beats pure
   persistence by about 7% in Brier score, also on onset cases, and passes GIL's publication
   gate in the lab. This is the first GIL model with clear skill on *new* conflicts against
   persistence, although the gain is small.
2. **Fact:** adding memory back to 1946 improves the *ranking* of onset risk (AUC 0.61 → 0.66)
   but not the probabilities (Brier unchanged). Long memory finds slightly more onsets at the
   30% threshold (recall 0.18 → 0.23) at the cost of 100 more false alarms.
3. **Interpretation:** the predictive content of conflict history is mostly in the recent
   decade. Older history adds little on its own. This fits the "conflict trap" literature
   (Walter, 2004; Hegre, Nygård and Ræder, 2017), where risk is highest soon after a conflict.
4. **Implication for the programme:** deep history is unlikely to help by remembering *more of
   the same outcome*. The next experiments should add *different* historical information
   (leader changes, regime episodes, economic shocks) — HX002 and HX003.
5. **Not shown:** nothing here says conflict history *causes* conflict. Even ten years of
   memory is a proxy for conditions the model does not see.

Limitations: ACD starts in 1946 (left-censored for older states); the state list ends in 2017;
the lead-time measure is uninformative when the warning threshold is close to the base rate
(persistence "warns" of every onset at 10% because its forecast for every peaceful state is
about 10%), so lead times are not used to rank models here.

## Reproducibility

* Run 2 (50318297138) failed before modelling: the state-list host answered with a short
  7,103-byte page instead of the 9,093-byte file. The fetch now discards an unparseable answer
  and retries; this changes retrieval only, not data, features, models or rules, so the
  protocol stays at v1.0.
* Run 3 (50319295357, commit 7e32457) used **byte-identical inputs** (both SHA-256 checksums
  match run 1) and produced **identical results** in every number of the summary. The results
  above are therefore reproduced.

## Known gaps in the source probe

The probe could not yet profile wide-format files (World Bank inflation database) or Dataverse
files served without a file extension (Maddison). Dedicated parsers for these sources are
roadmap phase H1; the stated coverage in the inventory is used until then.
