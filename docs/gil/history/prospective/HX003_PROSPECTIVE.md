# HX003 prospective check: frozen forecasts for 2026–2030

Approved by Med on 21 December 2026 (decision card "HX004 plus prospective HX003 check").
**Lab record only. Not for publication** on the GIL website, in briefings or elsewhere: the
model failed its historical test (see [../HX003_RESULTS.md](../HX003_RESULTS.md)) and these
numbers are kept only to score it honestly against the future.

## What was frozen

* Code: `pipeline/ewlab/history/hx003.py` at commit 2824e5d, command `hx003-prospective`.
* Run: GitHub Actions 50774671550, 21 December 2026.
* Models: the three HX003 logistic models (ten_year, spillover, combined_logit), fitted once on
  every state-year whose outcome window had ended by 2025 (10,632 rows for the five-year
  horizon, 11,353 for one year), then applied to the 174 states in the 2025 panel. No
  re-fitting afterwards.
* Inputs: UCDP/PRIO ACD 26.1 (to 2025), V-Dem v16 via OWID, Maddison 2023, World Bank WDI
  (updated 16 Dec 2026), Gleditsch-Ward list (same file as HX001–HX003). Checksums in the run log.
* File: [hx003_prospective_2025.csv](hx003_prospective_2025.csv), 348 rows (174 states × two
  horizons), **SHA-256 `d836e6f146d7a6f51060151d5a41a6b7706603e173ffbd242228796ed52fd80e`**
  (identical to the checksum printed in the run log). Any later change to this file voids the check.

Columns: horizon, window, unit (Gleditsch-Ward code), iso3, region, onset_case (no intrastate
conflict in 2024–2025), strict_new (none in 2016–2025), ten_year, spillover, combined_logit,
train_rows, name.

Of the 174 states, 140 are onset cases. On those, the combined model expects about 14.6 new
conflicts in 2026–2030 (ten-year model 16.8) and about 5.6 in 2026 (ten-year 6.0).

## Scoring rule (fixed now)

* **Final test (five-year horizon):** when a UCDP/PRIO ACD release covering 2030 appears
  (expected mid-2031), mark each onset-case state 1 if it has an intrastate conflict-year
  (types 3–4, located in the state) in 2026–2030, else 0. States that cease to exist are dropped.
  Compute the Brier score of combined_logit and ten_year on these cases and the skill
  1 − BS(combined)/BS(ten_year), with a country bootstrap interval for description.
  **The prospective check counts as confirming HX003 only if the skill is above 0**; it
  counts as contradicting it if the skill is below 0. Also reported: the same on strict-new
  cases, against the spillover model, and AUC.
* **Interim look (one-year horizon):** with the release covering 2026 (expected mid-2027), the
  same calculation for 2026. Descriptive only; it cannot confirm or reject HX003.
* **Honest power statement:** about 15 new conflicts are expected among 140 states. One
  five-year window is a single draw, so even a correct model can lose; a clear result either
  way needs several such windows. If Med wants stronger evidence sooner, the same frozen
  specification can issue a new set each December (origin 2026, 2027, …), each recorded
  in the same way before its outcomes are known.
