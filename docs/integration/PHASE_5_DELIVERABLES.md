# Phase 5: Deliverables

**University software integration, final summary** · 15 December 2026
**Lab code:** `lab/` on `main`, merged through pull request #6 · **Weekly automation:** `.github/workflows/lab-qc.yml`

This page maps each of the seven deliverables requested in the original brief to where it lives and what evidence shows it works.

## The seven deliverables

| # | Deliverable | Where | Evidence it works |
|---|---|---|---|
| 1 | Software compatibility audit | [PHASE_1_ENVIRONMENT_AUDIT.md](PHASE_1_ENVIRONMENT_AUDIT.md) | Each application launched and tested, not just listed; licence terms checked on Sussex ITS pages |
| 2 | Integration architecture diagram | [PHASE_2_ARCHITECTURE.md](PHASE_2_ARCHITECTURE.md), sections 2–5 (diagram, folders, data flow, security) | Implemented as designed; production never written to |
| 3 | Installation and configuration guide | [INSTALL_AND_CONFIGURE.md](INSTALL_AND_CONFIGURE.md); everyday commands in [lab/README.md](../../lab/README.md) | Commands re-checked on 15 December 2026: `doctor` OK for every application and data source |
| 4 | Python orchestration framework | `lab/geolab/` (command-line tool: `cli.py`; runs and logs: `runlog.py`; evidence: `evidence.py`, `provenance.py`; quality control: `qc.py`, `gate.py`, `stat_tests.py`, `reproduce.py`) | `python -m geolab qc`: 8 of 8 steps passed; the first GitHub run passed |
| 5 | Application-specific integration modules | `lab/geolab/engines/` (R, Stata, SPSS, ArcGIS, Neo4j, Gephi) and `lab/scripts/` | Python, R, Stata and SPSS agree to 1.1 × 10⁻⁸; ArcGIS hot spots and Neo4j loading run end to end |
| 6 | Automated testing framework | `lab/tests/` (pytest), plus the weekly GitHub workflow | **50 of 50** tests pass with every application launched (15 December 2026); 45 fast tests run weekly on GitHub |
| 7 | How each application contributes | [APPLICATION_GUIDE.md](APPLICATION_GUIDE.md) | — |

Supporting reports:
- [PHASE_2_TEST_REPORT.md](PHASE_2_TEST_REPORT.md): each integration tested on its own.
- [PHASE_3_EVIDENCE_MANAGEMENT.md](PHASE_3_EVIDENCE_MANAGEMENT.md): provenance, the evidence store and the forecast archive.
- [PHASE_4_QUALITY_CONTROL.md](PHASE_4_QUALITY_CONTROL.md): statistical tests, calibration, release gate, automation.

## The original requirements: how each was met

| Requirement | How it was met |
|---|---|
| Do not rebuild Version 2 or overwrite working features | The lab is a separate folder. Version 2's code, tables, workflow and site are unchanged. V2's own tests pass in the lab environment. |
| No production database change without approval | The lab uses a read-only key, sends read requests only, and reads only listed tables. It refuses the secret key in code. |
| Do not expose keys | Keys live in the git-ignored `lab/.env` and a GitHub secret. A test fails if any key appears in tracked files. |
| Respect university licences | Licence terms are documented (Phase 1). Refinitiv is blocked in code until the Library confirms the licence. |
| Separate development branch, incremental, with test evidence | Developed on branches and merged only after review (pull request #6). Each phase has its own test report. |
| Do not assume AppsAnywhere apps work | Every application is checked by `doctor` and by engine tests that really launch it |
| Never present an unvalidated forecast as confirmed | Release-gate labels: `provisional` → `historically validated` → `prospectively supported`. There is no "confirmed" label. Version 2's models are currently `provisional`. |
| Phase 3 metadata on every output | Every run's manifest has source, collection date, processing, software versions, geographic scope, assumptions, confidence and limitations, and fails without them |
| Phase 4 quality control | Reproducible re-runs, validation, clustered statistical tests, calibration, out-of-sample and prospective scoring, model comparisons, and error recovery |

## Key findings to carry forward

- Version 2's 90-day models rank risk very well, with an AUC of 0.988. They beat naive conflict history by a significant margin.
- On onsets they still rank well (AUC 0.89), but this rests on only 340 events.
- XGBoost is **not** significantly better than logistic regression.
- The forecasts run slightly **low** on average: 16.4% forecast against 16.9% observed, with a wider gap in 2026. On 15 December 2026 Med decided to keep the strict calibration criterion, so the models stay `provisional`.
- No live forecast has resolved yet. The first 30-day windows cover November 2026. They can be scored once UCDP publishes data for that month and Version 2 records the outcomes, and the weekly check then scores them automatically.

## Open items

| Item | Owner | Note |
|---|---|---|
| Pull request #5 (Version 2 audit, which includes the 90-day backtest export) | Med: review and merge | Until it merges, the lab reads the backtest from that branch, read-only |
| Refinitiv licence | Med: ask the University Library in writing | Blocked until confirmed |
| Forecasts that run low | Next lab task, if wanted | Test recalibration in the lab first. Any change to Version 2 needs separate approval. |
| 5 forecasts outside their own p10–p90 range | Next lab task, if wanted | Flagged as a warning by every run |
| Laptop-only checks (SPSS, Stata, ArcGIS, Neo4j) | Med, optionally monthly | `python -m geolab qc` |
| Gephi Toolkit, QGIS, Power BI, NVivo integration | Not planned | See [APPLICATION_GUIDE.md](APPLICATION_GUIDE.md), section 3 |

## Limitations of the whole lab

- **Backtests are pseudo out-of-sample.** They use today's data, so real-time accuracy may be lower. Only the prospective record, building from now, avoids this.
- **The cross-package checks validate computation, not forecasting.**
- **Laptop-dependent.** SPSS, Stata and ArcGIS run only while you are signed in on the laptop, and depend on university licences that expire. Stata's runs to May 2027 and SPSS's to August 2027 (Phase 1).
- **Single developer and single reviewer.** An independent reviewer outside the project has not yet examined the code.
