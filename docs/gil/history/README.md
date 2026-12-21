# GIL Historical Intelligence and Predictive Early-Warning Programme

Started 18 December 2026 at Med's request. Lab work on branch `claude/project-thread-jc8sxd`.
Nothing is merged or deployed; model ew-cm-sb-1.0.0, its forecasts, the Supabase tables and the
live site are unchanged.

## Start here

* [EXECUTIVE_SUMMARY.md](EXECUTIVE_SUMMARY.md): what was learned, on one page.
* [RESEARCH_REPORT.md](RESEARCH_REPORT.md): the technical report on HX001–HX004.
* [HX005_DISCONTINUED.md](HX005_DISCONTINUED.md): why HX005 has no finding.
* [evidence/](evidence/README.md): results, logs, checksums and a script that rechecks them.

The sections below were written as the work went on. Where they differ from the report, the
report applies.

## Deliverables

| # | Deliverable | Document |
| --- | --- | --- |
| 0 | Audit of the existing repository, data infrastructure, models and validation results | this page, §1 |
| 1 | Historical data-source inventory (37 sources) | [INVENTORY.md](INVENTORY.md), tables in [INVENTORY_TABLES.md](INVENTORY_TABLES.md) |
| 2 | 1926–2026 database architecture | [ARCHITECTURE.md](ARCHITECTURE.md), [schema_draft.sql](schema_draft.sql) |
| 3 | Research and data acquisition plan | [ACQUISITION_PLAN.md](ACQUISITION_PLAN.md) |
| 4 | Predictive modelling and validation strategy | [MODELLING_AND_VALIDATION.md](MODELLING_AND_VALIDATION.md) |
| 5 | Phased roadmap and first tasks | [ROADMAP.md](ROADMAP.md) |
| 6 | First implemented tasks and the first historical experiment | code below; [HX001_PROTOCOL.md](HX001_PROTOCOL.md), [HX001_RESULTS.md](HX001_RESULTS.md) |
| 7 | Second stage (Med's decisions of 18 December 2026): commercial-grade core, HX002 across the five coverage areas, pre-1946 limits, next experiment | [ARCHITECTURE.md](ARCHITECTURE.md) §6, [HX002_PROTOCOL.md](HX002_PROTOCOL.md), [HX002_RESULTS.md](HX002_RESULTS.md), [ROADMAP.md](ROADMAP.md) |
| 8 | HX003: confirmatory test for new intrastate conflict with dependence-robust checks | [HX003_PROTOCOL.md](HX003_PROTOCOL.md), [HX003_RESULTS.md](HX003_RESULTS.md) |
| 9 | HX004 (coups) and the prospective HX003 check | [HX004_PROTOCOL.md](HX004_PROTOCOL.md), [HX004_RESULTS.md](HX004_RESULTS.md), [prospective/HX003_PROSPECTIVE.md](prospective/HX003_PROSPECTIVE.md) |
| – | Bibliography (DOIs checked against Crossref) | [BIBLIOGRAPHY.md](BIBLIOGRAPHY.md) |

## 1. Audit (18 December 2026)

| Area | State found | Gap for a historical programme |
| --- | --- | --- |
| Production pipeline (`pipeline/ewlab`) | Weekly GitHub Actions run; UCDP GED 1989+, World Bank 1960+ (panel from 2000), V-Dem via OWID; country-month XGBoost ew-cm-sb-1.0.0 for 1/3/6 months | No data before 1989 in any model; no notion of states appearing or disappearing |
| Validation | Rolling-origin yearly backtests 2012+, Brier, calibration, alerts (`validation.py`); live scoring from Jan 2027 | No shared harness for other targets; lead time not measured; no explicit publication gate in code |
| Model results | Brier 0.0262 vs 0.0330 for the history baseline: mostly persistence; 6 of 340 onsets caught at the watch threshold | Early warning of *new* events is the weak point |
| Phase 3 lab (draft PR 11, open) | Six category targets; 4 pass a frozen protocol; coups ≈ persistence; backsliding miscalibrated; Powell-Thyne and ACD parsers | Annual targets start 1950/1985; same harness pattern reusable |
| Sources and licences | Catalogue of six sources in `catalog.py`; ACLED blocked on an account; GDELT rate-limited | No licence-class rules; no provenance manifest for lab inputs |
| Data infrastructure | Supabase `ew_` tables (35 tables, RLS); public snapshot JSON | No versioned historical store; no "available from" dates |

## 2. What was built (all lab-only)

| Module | Purpose | Tests |
| --- | --- | --- |
| `pipeline/ewlab/history/sources.json` | The inventory as data | schema and honesty checks; Markdown kept in sync |
| `history/licence.py` | Licence class → decision per use (internal research, publish derived, redistribute raw, commercial); unverified licences never allow publication | matrix, GTD exception, `require()` |
| `history/provenance.py` | Append-only manifest: URL, SHA-256, size, dates, licence, parser | round trip, tamper detection |
| `history/profile.py` | Observed coverage of a file (long or wide), compared with the stated coverage | yes |
| `history/probe.py` | Reaches every source from GitHub; downloads only where no new terms are accepted | restricted sources never downloaded |
| `history/walkforward.py` | Walk-forward harness: availability lags, leakage-safe folds, baselines, Brier skill with cluster bootstrap, precision/recall, false alarms, missed events, calibration, lead time, region and decade breakdowns, publication gate | leakage rules, metrics, gate |
| `history/data.py`, `history/hx001.py` | Gleditsch-Ward state-year backbone, ACD parser, memory features; experiment HX001 | end-to-end on synthetic data |
| `history/licence.py` `environment()` | Med's rule: core = verified licence allowing commercial use; research environment = non-commercial or research-only licences; everything else on hold | follows the decision; core sources commercial-grade |
| `history/hx002.py` | Experiment HX002: core-licence panel (UCDP/PRIO, V-Dem via OWID, Maddison), one target per coverage area, pre-1946 coverage and long-training test; refuses to run if an input is mostly missing | end-to-end on synthetic data |
| `.github/workflows/lab-history.yml` | Runs tests, HX001, HX002 and the probe on push to this branch; read-only, no secrets | – |

Commands: `python -m ewlab.history inventory | licences --use commercial | cite-check | probe OUT | hx001 OUT | hx002 OUT`.

## 3. First result in one paragraph

HX001 (protocol frozen before the run) found that remembering conflicts back to 1946 does not
measurably improve forecasts of intrastate conflict over a ten-year memory (skill −0.005, 95%
interval −0.026 to +0.016: inconclusive). The ten-year-memory model itself beats pure
persistence by about 7% in Brier score, including on new conflicts, and passes the lab gate.
Deep history is therefore unlikely to help by remembering more of the same outcome; the next
experiments add different kinds of historical information. Details: [HX001_RESULTS.md](HX001_RESULTS.md).

## 4. Second result in one paragraph

HX002 (protocol frozen, two identical runs) added democracy, regime and economic history to the
ten-year conflict model for one target in each of GIL's five coverage areas, using only
commercially usable sources. One target (economic shocks) improved significantly and passed the
lab gate, but the gain comes from 1960–1989 and the model is over-confident above 50%; the
other four were inconclusive. Under the protocol (two SUPPORTED targets needed) the programme
has **not** yet shown genuine historical value, and no probability is published. The combined
indicators rank new conflicts better (AUC 0.61 → 0.72) and cut low-threshold false alarms by
38%, which makes political violence the area for the next, confirmatory experiment (HX003).
Data before 1946 covers only ~69 states, lacks GDP for a third of them and has no open conflict
series; adding 1926–1945 to training gave no gain. Details: [HX002_RESULTS.md](HX002_RESULTS.md).

## 5. Third result in one paragraph

HX003 (protocol frozen before any model was fitted, two identical runs) retested the
political-violence signal on 1990–2020 origins with World Bank data and two extra V-Dem
indices. It **failed** its primary rule by a hair: onset skill against the ten-year model
+3.6%, 95% interval −0.05% to +7.5%. The signal is genuine in the sense that it is about new
conflicts (larger on states at peace for ten years), not regional contagion, and survives 20
placebo shuffles; it halves false alarms at equal recall. But it is concentrated in Europe
and 2005–2020, absent in Africa, and a two-way country × time bootstrap widens the interval
to −3.1% to +9.7%. No production change. Details:
[HX003_RESULTS.md](HX003_RESULTS.md).

## 6. Fourth result in one paragraph

HX004 (frozen protocol, Cline coup data v2.1.1, two identical runs) failed on both questions:
conflict, political and economic indicators do not forecast new coup attempts better than coup
history (Brier skill −1.9%, 95% CI −6.4% to +2.9%), and coup history does not improve the HX003
conflict model (−0.27%). Ranking improves (AUC 0.63 → 0.74) but the probabilities are too
high. Details: [HX004_RESULTS.md](HX004_RESULTS.md).
