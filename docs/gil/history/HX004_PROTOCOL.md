# HX004 protocol v1.0: coups and attempted coups

Frozen 21 December 2026, before any HX004 model was fitted. Med approved HX004 on 21 December
2026 (decision card "HX004 plus prospective HX003 check") and supplied the Cline file the same
day. Changes after the first run need a new version number and a reason in §9. Lab only:
nothing published; production model ew-cm-sb-1.0.0, its forecasts, Supabase and the live site
untouched. Code: `pipeline/ewlab/history/hx004.py`.

**Seen before freezing:** the Cline file's columns and counts (975 events, 1945–2022: 441
realised coups, 346 attempted, 188 conspiracies; country codes) and HX001–HX003 results. No
HX004 model output.

## 1. Questions

* **H1 (political instability, PI-COUP).** For states with no coup event in the last five
  years, does a model with conflict, political and economic indicators forecast a coup attempt
  (realised or failed) in the next three years better than coup history alone? (Phase 3's
  coup model only matched persistence.)
* **H2 (political violence).** Does adding coup history to the HX003 combined model improve
  five-year forecasts of new intrastate conflict?

## 2. Data

* **Cline Center Coup d'État Project v2.1.1** (CC BY 4.0, core). Downloaded by Med from the
  Illinois Data Bank; committed unchanged with attribution at `data/history/cline/`; SHA-256
  `1b64148d…8ce1fa` checked before use. Newer versions (2.2.x) exist and are not used.
* Everything else exactly as HX003 (UCDP/PRIO ACD 26.1, V-Dem via OWID incl. physical integrity
  and civil liberties, Maddison 2023, World Bank WDI, Gleditsch-Ward list).
* Country codes: Cline uses COW codes. Crosswalk to Gleditsch-Ward: COW 679 (Yemen) → GW 678;
  COW 340 (Serbia) before 2006 → GW 345. All other codes in the file are the same in both
  systems. Coup country-years not matched to a state in the panel are reported.

## 3. Variables

* `coup` (year t): at least one Cline event of type "coup" (realised) or "attempted";
  conspiracies excluded. Defined for 1945–2022; unknown after 2022.
* Coup history features (lagged one year): `coup`, `coups5` (years with a coup event in
  t−4 … t), `years_since_coup` (capped at 20; 20 if none since 1945).
* **H1 target:** `coup` in any of t+1 … t+3. **Onset cases:** `coups5` = 0 at t (true values).
  Sensitivity (reported only): conspiracies counted as events.
* **H2 target and cases:** as HX003 (intrastate conflict in t+1 … t+5; onset = none in t, t−1).

## 4. Models and design

| Question | Model | Role | Inputs |
| --- | --- | --- | --- |
| H1 | climatology | baseline | training rate |
| H1 | recent_coup | **comparator** | coup history features |
| H1 | coup_combined | **test** | coup history + HX003 ten-year conflict, V-Dem, Maddison, WDI, state age, regional conflict share |
| H2 | hx003_combined | **comparator** | HX003 combined model |
| H2 | hx003_plus_coups | **test** | HX003 combined + coup history features |

Logistic regression (median imputation, standardisation). Walk-forward: H1 origins 1990–2019
(the outcome window must end by 2022), training rows from 1950; H2 origins 1990–2020,
training from 1946. Models refitted each origin; training rows only if their outcome window
has ended.

## 5. Resampling (lessons of HX003)

Country-cluster bootstrap and two-way (country × 5-year origin block) bootstrap, 1,000 draws
each; time-block bootstrap reported; leave-one-region-out; 20 placebo shuffles of the added
inputs within each year (H1: everything beyond coup history; H2: the coup features).

## 6. Decision rules

**H1** (all on onset cases):

| # | Criterion |
| --- | --- |
| S1 | Brier skill of coup_combined vs recent_coup, country-cluster 95% interval above 0 |
| S2 | Same, two-way interval above 0 |
| S3 | At threshold 0.10: recall ≥ 30% and precision ≥ 20% |
| S4 | Point skill > 0 in 1990–2004 and 2005–2019 |
| S5 | Calibration on all cases: mean forecast within 25% of the observed rate; no bin with ≥ 50 cases off by more than 0.10 |
| S6 | Point skill > 0 with each region removed |
| S7 | Skill above all 20 placebo skills |

**H2:** P1 country interval above 0; P2 two-way interval above 0; P3 point skill > 0 in
1990–2004 and 2005–2020; P4 positive with each region removed; P5 above all placebos.

Verdicts for each question: first criterion (S1 / P1) false → **FAILED**; all true →
**SUPPORTED-ROBUST**; otherwise **SUPPORTED-FRAGILE**. Only SUPPORTED-ROBUST could lead to a
proposal to Med (its own production protocol, never a direct change).

## 7. Reproducibility

Two `workflow_dispatch` runs (experiment = hx004) from the same commit, back to back; pass if
input checksums are identical and all reported numbers agree within 1e-6. Logs, results JSON
and provenance kept (artefacts 90 days; summaries copied to the project files).

## 8. Known limitations

Coups are rare (22 Cline events in 2015–2019 and 25 in 2020–2022, the latter clustered in the Sahel in
2020–2022), so intervals will be wide and the test period ends in 2022 (version 2.1.1).
Cline coding differs from Powell-Thyne (not usable until its licence is confirmed).
Retrospective data; correlation is not causation.

## 9. Deviation log

**21 December 2026, storage and download only (no design change, no model output seen).** Runs
on the frozen commit 97e1e59 were cancelled before modelling because git had normalised the
Cline file's line endings (its checksum would have failed); commit d1ad23a keeps data files
byte for byte (`.gitattributes`). One run on d1ad23a stopped while downloading Maddison and
was repeated. Results: [HX004_RESULTS.md](HX004_RESULTS.md).
