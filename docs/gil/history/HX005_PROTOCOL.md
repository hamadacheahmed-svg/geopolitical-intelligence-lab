# HX005 protocol v1.0: one pre-specified recalibration test

Frozen 21 December 2026, before any HX005 model was fitted on real data. Med chose HX005 on 21
December 2026 (decision card "Choose the next step after HX004", option "HX005 recalibration
test"). Changes after the first run need a new version number and a reason in §9. Lab only:
nothing published; production model ew-cm-sb-1.0.0, its forecasts, Supabase and the live site
untouched. Code: `pipeline/ewlab/history/hx005.py` and `walkforward.run_recalibrated`.

**Seen before freezing:** HX003 and HX004 results (the combined models rank cases better, AUC
0.61→0.72 for new conflicts and 0.63→0.74 for coups, but their probabilities are too high, so
Brier skill is not positive). Synthetic-data tests only. No HX005 output on real data.

## 1. Question

HX002–HX004 show the same pattern: better ranking (AUC) without better probabilities (Brier).
**Does one fixed recalibration step, chosen now and applied the same way to both targets, turn
the better ranking into better probabilities for genuinely new events?**

* **PV-NEW:** a new intrastate conflict within five years, states with no conflict in the last
  ten years (HX003 primary population and target).
* **PI-NEWCOUP:** a coup attempt (realised or failed) within three years, states with no coup in
  the last five years (HX004 H1 population and target).

## 2. Data

Exactly the HX003 and HX004 inputs, fetched the same way and with the same checksums reported:
UCDP/PRIO ACD, V-Dem via OWID, Maddison, WDI, Cline Coup d'État Project v2.1.1 (all licences
allow commercial use, CC BY / CC BY-SA). Gleditsch–Ward list as reference only. Same
publication lags (ACD 1, V-Dem 1, Maddison 2, WDI 1, coups 1). No new source.

## 3. Models

Unchanged from HX003/HX004; only the recalibration is new.

| Target     | Comparator (baseline)           | Test model                                  |
| ---------- | ------------------------------- | ------------------------------------------- |
| PV-NEW     | `ten_year` logit (HX003)        | `combined_logit` (HX003) then recalibration |
| PI-NEWCOUP | `recent_coup` logit (HX004 H1)  | `coup_combined` (HX004 H1) then recalibration |

## 4. The recalibration step (fixed)

At each forecast origin T, using only rows whose outcome is known by T (t + h ≤ T):

1. Out-of-fold predictions for every resolved training row, from a 5-fold split **grouped by
   country** (a country never predicts itself).
2. A logistic recalibration fitted on the out-of-fold predictions of the **last 10 resolved
   years**: y ~ logit(p) + onset + onset × logit(p), i.e. separate intercept and slope for
   onset cases. Unpenalised (C = 10⁶).
3. The model refitted on all resolved rows; its forecasts for origin T are passed through that
   recalibration.
4. If the 10-year window has fewer than 10 events or 10 non-events, or there are fewer than 5
   countries, the forecast is left unchanged.

Settings: window 10, folds 5, minimum events 10, seed 20261223. No tuning on test years.

**Fair comparator.** The same recalibration is applied to the comparator, and the comparator
used for the test is whichever of raw or recalibrated comparator has the lower onset-case Brier
score over the test period (this favours the baseline).

## 5. Design and resampling

* Walk-forward origins: PV-NEW 1990 to (last ACD year − 5); PI-NEWCOUP 1990 to 2019 (Cline ends
  2022).
* Primary population: onset cases only. Primary measure: Brier skill of the recalibrated test
  model against the chosen comparator.
* Intervals: country-cluster bootstrap (1,000), two-way country × 5-year time-block bootstrap,
  time-block bootstrap; leave-one-region-out; 20 placebo runs in which the added features are
  shuffled within year and the whole pipeline, recalibration included, is rerun.
* Also reported (not decisive): raw vs recalibrated Brier for both models, the effect of
  recalibration alone (recalibrated vs raw test model), AUC, false alarms at matched recall,
  calibration tables, period halves (PV 1990–2004 / 2005–2020; coups 1990–2004 / 2005–2019).

## 6. Decision rules

Per target:

* **S1** country-bootstrap 95% CI of the primary skill above 0.
* **S2** two-way country × time-block CI above 0.
* **S3** onset calibration: mean forecast within 25% of the observed rate and no bin with ≥ 50
  cases off by more than 0.10.
* **S4** positive skill in both period halves.
* **S5** positive skill with each region left out in turn.
* **S6** primary skill above every placebo.

Verdict: **FAILED** if S1 fails; **SUPPORTED-ROBUST** if S1–S6 all pass; otherwise
**SUPPORTED-FRAGILE**.

Programme decision: the recalibration hypothesis is supported only if at least one target is
not FAILED **and** passes S3. Even then nothing is published: a supported result goes to a
prospective test first, as for HX003.

## 7. Reproducibility

Two runs from the same commit with `experiment=hx005` (workflow `lab-history.yml`). Results must
be identical; any difference is reported. Logs and result JSON kept in the repository docs and
project files.

## 8. Known limitations

* Recalibration can fix level and slope but cannot add information: if HX004's coup model is
  overconfident because of thin data, recalibration on a 10-year window may be noisy.
* The window and the onset interaction are judgement calls made now; no alternative will be
  tried under this protocol version.
* Coup data end in 2022, so PI-NEWCOUP has only ~30 origins and few events per year.

## 9. Deviation log

None yet.
