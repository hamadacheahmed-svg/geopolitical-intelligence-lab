# Phased implementation roadmap and first tasks

## Current direction (21 December 2026)

**The historical experiments are closed and no further one is planned on the 1990–2020 test
years.** HX005 was discontinued without a finding. The recommended next direction, a prospective
test of ranking for new intrastate conflict, is in [RESEARCH_REPORT.md](RESEARCH_REPORT.md) §10 and
awaits Med's decision. Everything below is the earlier plan, kept as a record.

Status: proposal, 18 December 2026. Every phase is lab work on branches until Med approves a
merge. Production (model ew-cm-sb-1.0.0, its forecasts, Supabase, the live site) changes only
with Med's explicit approval.

## Status after HX002 (18 December 2026)

HX001 and HX002 are done and reproduced. Med's licence decision is implemented (core =
commercially usable licences only). Neither experiment has produced a publishable model. The
order of work below replaces the earlier H1 list; it puts first the experiment most likely to
improve GIL's live product.

| Order | Experiment | Area | Inputs (all core unless stated) | Needs Med? | Success test (frozen before the run) |
| --- | --- | --- | --- | --- | --- |
| 1 | **HX003** (done 21 Dec 2026: FAILED, see below): confirmatory test of combined indicators for new intrastate conflict, 1990+ origins, WDI economic data to 2025 | Political violence | UCDP/PRIO, V-Dem (OWID), Maddison, WDI | No | Onset skill vs ten-year model with 95% CI > 0 at 5 years; ≥25% fewer false alarms at equal recall; calibration rule; gain in 1990–2004 and 2005–2020 |
| 2 | HX004: coups and irregular leader exits; sanctions episodes | Political instability | Cline coups (CC BY, manual download), official sanctions lists | One download | Skill vs recent-history baseline with CI > 0 on onsets; recall ≥30% at precision ≥20% |
| 3 | HX005: confirm or drop EC-SHOCK on 1990+ origins with WDI and inflation data | Economic crises | Maddison, WDI, World Bank inflation database (licence to verify) | No | Same rule as HX002, origins 1990+ only |
| 4 | HX006: democratic-decline episodes (V-Dem ERT via OWID if published there) instead of a fixed 0.10 fall | Elections and democracy | V-Dem | No | As HX002 plus calibration rule |
| – | Interstate tensions: paused until rivalry/crisis/alliance data with usable licences exist (ICB, ATOP, Thompson replies) | Interstate | – | Licence enquiries | – |

Details and the expected value of HX003: [HX002_RESULTS.md](HX002_RESULTS.md) §7.

## Status after HX003 (21 December 2026)

HX003 FAILED its frozen rule by a narrow margin (onset skill +3.6%, 95% interval −0.05% to
+7.5%; two identical runs). The signal is real (beats all placebo shuffles, larger on states
at peace for ten years) but concentrated in Europe and 2005–2020 and absent in Africa. No
production change. Details: [HX003_RESULTS.md](HX003_RESULTS.md). Lessons for all later
protocols: report the two-way (country × time-block) interval next to the country interval,
and add leave-one-region-out and placebo checks.

**HX004 (next, as agreed): coups.** Draft design, to be frozen before running:
* Data: Cline Center Coup d'État Project (CC BY 4.0), one manual download by Med (the Illinois
  Data Bank refuses GitHub's servers); checksum recorded; HX002/HX003 panel otherwise.
* Targets: (a) PI-COUP, any coup attempt (successful or failed) in t+1 … t+3; (b) PV-INTRA
  onsets as in HX003, with coup history as an added input.
* Comparators: recent-coup baseline (coups in the last 5 years); ten-year conflict model for (b).
* Success (a): onset-case skill vs recent-coup baseline with country *and* two-way intervals
  above 0; recall ≥ 30% at precision ≥ 20%; gain in both 1990–2004 and 2005–2020; positive with
  each region removed; beats every placebo shuffle.
* Success (b): coup history raises HX003's onset skill with the two-way interval above 0.
* Optional, prospective: freeze HX003's model and score its 2026–2030 forecasts as outcomes
  arrive (no re-fitting).

## Phase H0: foundations (this branch, done)

* Inventory of 37 sources with coverage, licence evidence, biases and tiers; licence checker;
  provenance manifests; coverage probe on GitHub Actions; walk-forward validation harness with
  the publication gate; HX001 frozen, run twice and reported.

## Phase H1: open long-run panel (next)

1. Parsers and tests for V-Dem (OWID copy, incl. ERT), Maddison 2023, Powell-Thyne and Cline
   coups (Cline by one manual download, checksum recorded).
2. One annual state-year panel 1946–2025 (1926–2025 for the variables that allow it), built
   "as of" each origin with publication lags, written as a versioned Parquet artefact.
3. HX002 and HX003 protocols frozen, then run.
4. Send the licence enquiries (Med) for ICB, Archigos, ATOP, NELDA, BMR, NAVCO, Powell-Thyne.

## Phase H2: interstate and economic history

1. ICB, ATOP, UNGA voting (after licence replies); HX004 (interstate crises 1918–2021).
2. BoC-BoE defaults (Valet API), World Bank inflation database, Laeven-Valencia; HX005.
3. HX006: cross-category links (e.g. default → coup within three years).

## Phase H3: database and products (needs Med's approval of the architecture)

1. Supabase `hist_` tables from [schema_draft.sql](schema_draft.sql) as a migration, with
   row-level security and public views limited to open-licence releases.
2. Country-profile "historical record" section: dated events with evidence class and source;
   no model output unless the model passed the gate and Med approved it.
3. Historical analogues tool for analysts (nearest situations on indicators as known at the
   time), labelled "analytical aid, not a forecast".

## Phase H4: models in service

1. Models that passed two identical lab runs and the gate are written up as a GIL publication
   (method, validation, limits) and proposed to Med as production candidates, each with its own
   production protocol, version number and rollback plan.
2. Track record: every published historical-model forecast is archived and scored like the
   production forecasts.
3. API: read-only, open-licence views only, after the website versions are stable.

## First practical tasks (ready to start)

| # | Task | Output | Needs Med? |
| --- | --- | --- | --- |
| 1 | Review this PR and decide on the open questions in [ARCHITECTURE.md](ARCHITECTURE.md) §6 | Decision | Yes |
| 2 | Send licence enquiries (drafted on request) | Replies recorded in `sources.json` | Yes (sender) |
| 3 | Download Cline coups v2.2.x once on the laptop (Illinois refuses GitHub) | File + checksum in the lab folder | Yes (one click) |
| 4 | V-Dem/Maddison/coup parsers + tests | Code | No |
| 5 | Freeze HX002 (leader exits and coups) and HX003 (regime episodes, income shocks) | Protocols | No |
| 6 | Run HX002/HX003 twice on Actions | Results docs | No |
| 7 | Decide whether to accept COW terms for internal benchmarks | Decision | Yes |

## Status after HX004 (21 December 2026)

HX004 (coups, Cline v2.1.1) FAILED on both questions (two identical runs): indicators do not
beat coup history for new coup attempts (−1.9%, CI −6.4% to +2.9%), and coup history does not
help the HX003 conflict model (−0.27%). Across HX002–HX004 the added indicators improve ranking
(AUC) but not calibrated probabilities. Prospective HX003 forecasts for 2026–2030 are frozen in
[prospective/](prospective/HX003_PROSPECTIVE.md). Recommended options for Med: HX005 (one
pre-specified recalibration test) or consolidation. Details: [HX004_RESULTS.md](HX004_RESULTS.md).
