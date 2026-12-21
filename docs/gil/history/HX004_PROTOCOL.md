# HX004 protocol (DRAFT, not yet frozen): coups and attempted coups

Status: draft, 21 December 2026. Med approved HX004 on 21 December 2026 (decision card:
"HX004 plus prospective HX003 check"). This protocol will be frozen, with a version number and
date, **after** the Cline file has been inspected for its columns and coverage and **before**
any model is fitted. Lab only: nothing published; production untouched.

## 1. Questions

* **H1 (PI-COUP).** Does a model with political, economic and conflict history forecast new
  coup attempts (successful or failed) within three years better than a recent-coup baseline?
  Phase 3's annual coup model (PR 11) only matched persistence; this tests a longer history
  (1950 onwards) with the HX003 robustness checks.
* **H2 (PV-INTRA with coups).** Does adding coup history to the HX003 combined model improve
  five-year forecasts of new intrastate conflict?

## 2. Data

Cline Center Coup d'État Project (Illinois Data Bank, CC BY 4.0; core-eligible), downloaded once
by Med because the host refuses GitHub's servers; SHA-256 recorded and the file kept in the
project files, not committed to the repository until its redistribution terms are confirmed
(CC BY allows it, but the version's own README will be checked). Everything else as in HX003
(UCDP/PRIO, V-Dem via OWID, Maddison, WDI, Gleditsch-Ward). Country codes: the Cline file's
COW codes mapped to Gleditsch-Ward with a written crosswalk for the known differences.

## 3. Targets and cases (to be confirmed against the file)

* `coup`: at least one coup event classed as a realised or attempted coup in year t
  (conspiracies excluded; sensitivity with them included).
* PI-COUP target: `coup` in any of t+1 … t+3. Onset cases: no coup event in t−4 … t.
* PV-INTRA: as HX003.

## 4. Models

| Model | Role | Inputs |
| --- | --- | --- |
| climatology | baseline | training rate |
| recent_coup | primary comparator for H1 | coups in last 5 years, years since last coup (capped 20) |
| coup_combined | test for H1 | recent_coup + HX003 indicators + region conflict share |
| hx003_combined | primary comparator for H2 | HX003 combined model |
| hx003_plus_coups | test for H2 | HX003 combined + coup history |

Logistic regression only. Walk-forward origins 1990–2022 (h = 3) and 1990–2020 (h = 5),
training from 1950 (H1) or 1946 (H2).

## 5. Decision rules (proposed; fixed at freezing)

H1 SUPPORTED-ROBUST only if all hold: onset-case skill vs recent_coup with **country and
two-way** 95% intervals above 0; recall ≥ 30% at precision ≥ 20% at some threshold chosen in
the protocol (0.10); point skill > 0 in 1990–2005 and 2006–2022; positive with each region
removed; above all 20 placebo shuffles; calibration rule as HX003 S3. H2 as HX003 with the
two-way interval required. Anything else: report as FAILED or FRAGILE as in HX003.

## 6. Known limitations

Coups are rare (a few per year worldwide since 2000, with a cluster in the Sahel in 2020–23),
so intervals will be wide; the Cline file's last year bounds the test; retrospective data;
coding differences between coup datasets (Cline vs Powell-Thyne) are not tested because
Powell-Thyne's licence is unconfirmed.
