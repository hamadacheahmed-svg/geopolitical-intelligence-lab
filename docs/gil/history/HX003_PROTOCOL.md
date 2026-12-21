# HX003 protocol v1.0: do combined indicators predict *new* intrastate conflict better than the ten-year model, robustly?

Frozen 21 December 2026, before any HX003 model was fitted on real data. Approved by Med as a
lab-only experiment on 18 December 2026. Any change after the first run needs a new version
number and the reason written in §10. Lab only: nothing is published; production model
ew-cm-sb-1.0.0, its forecasts, Supabase and the live site are not touched. Code:
`pipeline/ewlab/history/hx003.py`; harness: `walkforward.py`.

**What was seen before freezing.** The HX002 results (which motivated this test) and one
inputs-only run (GitHub Actions 50740334200) that downloaded the series and reported which
OWID file names exist and how much is missing. No HX003 model was fitted, so no HX003 result
was seen. That run fixed the two extra V-Dem series (§3).

## 1. Question and hypothesis

HX002 found that democracy, regime and economic history ranked new intrastate conflicts better
than the ten-year conflict model (onset AUC 0.61 → 0.72) but its Brier gain was not
significant (+0.014, 95% CI −0.006 to +0.036). HX003 is the confirmatory test, restricted to the
post-Cold-War world where GIL operates, with fresher economic data and two extra V-Dem indices.

**H1.** For states with no intrastate conflict in the current and previous year, a logistic
model using the ten-year conflict features plus political and economic indicators gives
better five-year forecasts of intrastate conflict (lower Brier score) than the same model
with the conflict features alone.

## 2. Data (core licences only, all commercially usable)

| Source | Licence | Use | Publication lag |
| --- | --- | --- | --- |
| UCDP/PRIO Armed Conflict Dataset 26.1 | CC BY 4.0 | outcome; ten-year conflict features; regional spillover | 1 year |
| V-Dem v16 via Our World in Data | CC BY-SA 4.0 / CC BY 4.0 | electoral and liberal democracy, Regimes of the World, 3-year democracy change, recent regime change, physical integrity (physical violence index), civil liberties | 1 year |
| Maddison Project Database 2023 | CC BY 4.0 | log GDP per capita, 1- and 3-year growth, recent contractions | 2 years |
| World Bank WDI (API, current vintage) | CC BY 4.0 | GDP per capita growth (NY.GDP.PCAP.KD.ZG), inflation (FP.CPI.TOTL.ZG, signed log, clipped to −50…10,000%) | 1 year |
| Gleditsch-Ward state list | reference list | which states exist each year | – |

The run refuses to model if any input is more than 50% missing from 1985 onwards. Every file's
SHA-256 is printed; the two runs must have identical checksums (WDI is updated in place, so the
two runs are made back to back).

## 3. Units, outcome, cases

* Unit: independent state-year (Gleditsch-Ward), 1946–2025; training rows from 1946.
* Outcome `y`: at least one UCDP/PRIO intrastate conflict-year (types 3–4, located in the
  state, ≥25 battle deaths) in years t+1 … t+h. Primary h = 5; secondary h = 1.
* **Onset cases (primary population):** no intrastate conflict in t and t−1.
* **Strict new cases (robustness):** no intrastate conflict in any of the ten years up to t.
* **Ongoing cases (contrast):** all other cases; a gain there would be about persistence.

## 4. Design

Walk-forward: forecasts issued at the end of each year T = 1990 … 2020 (h = 5) or 1990 … 2024
(h = 1); training uses only rows whose whole outcome window ended by T (t + h ≤ T). Models are
refitted at every origin.

| Model | Role | Inputs |
| --- | --- | --- |
| climatology | baseline | training event rate |
| ten_year | **primary comparator** | current conflict, war, interstate conflict, capped years since conflict, conflict years in last ten |
| spillover | robustness comparator | ten_year + share of other states in the same UCDP region with intrastate conflict |
| combined_logit | **test** | ten_year + all V-Dem, Maddison and WDI indicators above + state age |

No XGBoost (it added nothing in HX002). Logistic regression with median imputation and
standardisation, as in HX001–HX002.

## 5. Dependence and the bootstrap: is the country-cluster bootstrap enough?

The HX001–HX002 intervals resample **whole countries**. That correctly handles the strongest
dependence in these data: the same country's forecasts in consecutive years share most of
their five-year outcome window, and a country's errors persist. It does **not** handle two
other kinds of dependence, which make the effective sample smaller than it looks and the
country intervals too narrow:

1. **Common shocks in time.** All countries are hit together by the same world events (end of
   the Cold War, 2011 uprisings, commodity cycles). A gain concentrated in a few such years can
   look significant when countries are treated as independent.
2. **Regional spillovers.** Neighbouring conflicts are linked (refugees, armed groups, arms).
   If the extra indicators mainly pick up "a bad neighbourhood", the gain is contagion that a
   simple regional baseline would also capture.

So the country bootstrap is necessary but not sufficient. HX003 adds, for the primary
comparison (onset cases, h = 5):

* **Time-block bootstrap:** origins grouped into six blocks (1990–94, 95–99, 2000–04, 05–09,
  10–14, 15–20); whole blocks resampled. Crude with six blocks, and adjacent blocks overlap in
  outcome years, so it is a stress test rather than a precise interval.
* **Two-way (country × time-block) bootstrap:** countries and blocks resampled independently,
  each cell weighted by the product of draw counts.
* **Leave one region out:** the skill recomputed with each of the five UCDP regions removed.
  (Five regions are too few to bootstrap.)
* **Spillover comparator:** the test model must also beat the ten-year model plus regional
  conflict share.
* **Placebo:** the added indicators are shuffled across countries within each year (20
  shuffles; each country's vector kept together) and the whole walk-forward re-run. A real
  signal must beat every shuffled copy; a gain that survives shuffling is overfitting or
  year-level information.

Model selection is not resampled (protocol frozen, one test model), and all intervals assume
history is a fair sample of the future, which no resampling can check.

## 6. Decision rules

**Success criteria (all required):**

| # | Criterion |
| --- | --- |
| S1 | Primary: onset-case Brier skill of combined_logit vs ten_year, h = 5, country-cluster 95% interval entirely above 0 |
| S2 | At the threshold with the same recall as ten_year at 0.10 (onset cases, h = 5), at least 25% fewer false alarms |
| S3 | Calibration on all cases, h = 5: mean forecast within 25% of the observed rate, and no 0.1-wide bin with ≥ 50 cases off by more than 0.10 |
| S4 | Point skill > 0 in both 1990–2004 and 2005–2020 origins (onset cases) |
| S5 | h = 1 not contradicted: upper end of its interval ≥ 0 |

**Robustness criteria (all required for "robust"):**

| # | Criterion |
| --- | --- |
| R1 | Time-block bootstrap interval entirely above 0 |
| R2 | Two-way bootstrap interval entirely above 0 |
| R3 | Point skill > 0 with each region removed in turn |
| R4 | Point skill > 0 on strict new cases (no conflict in ten years) |
| R5 | Point skill > 0 against the spillover comparator |
| R6 | Primary skill above every one of the 20 placebo skills |

**Verdict:** S1 false → **FAILED** (move to HX004 as agreed). All S and R true →
**SUPPORTED-ROBUST** (candidate input for a model 1.2.0 proposal to Med, with its own
production protocol). S1 true but anything else false → **SUPPORTED-FRAGILE** (no production
proposal; report which check failed).

Reported in addition: AUC, log loss, alerts, false alarms, missed events, precision and recall at
0.1/0.3/0.5; skill on ongoing cases; skill by region; calibration tables; the spillover model's
own skill against ten_year.

## 7. Reproducibility

Run twice from the same commit by `workflow_dispatch` (experiment = hx003), back to back. Pass:
identical input checksums and identical summary numbers (tolerance 1e-6 for floating point).
Both job logs and the uploaded artefacts (results JSON, out-of-sample forecasts for h = 1 and
5, provenance manifest) are kept; summaries are copied to `/mnt/project-files/gil-history/`.

## 8. Known limitations

Retrospective data (today's vintages, not what was known then); V-Dem and WDI revise history;
WDI inflation is missing for about 12% of state-years since 1985 (imputed by the training
median); UCDP regions are coarse (a spillover measure by contiguity would be better but needs a
border dataset whose licence is not yet checked); five-year windows give few independent
observations (31 origins); correlation is not causation.

## 9. What success would and would not mean

Success would mean the indicators help to identify which peaceful states are at higher risk
of a new conflict within five years, beyond conflict memory and regional contagion, in the
post-1990 world. It would not show that they predict *when* within the window, nor that the
gain holds for monthly forecasts; that needs a separate test before any production change.

## 10. Deviation log

**21 December 2026, download only (no design change, no model had been fitted).** The first two
HX003 runs (GitHub Actions 50740982573 and 50740994778, commit d98d5dd) stopped while
downloading the Gleditsch-Ward state list: the owner's server answered every attempt with a
7,093-byte web page instead of the file. The fetcher now also tries the owner's https and www
addresses (no third-party copies), records the page title when it fails, and reports whether
the file is byte-identical to the one used by HX001–HX002 (SHA-256 `c9e55902…8e067`). Targets,
features, models, origins and decision rules are unchanged.
