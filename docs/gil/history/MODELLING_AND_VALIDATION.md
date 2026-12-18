# Predictive modelling and validation strategy

Status: proposal, 18 December 2026. Code: `pipeline/ewlab/history/walkforward.py`.

## 1. Starting point (what GIL has shown so far)

| Model | Result | Source |
| --- | --- | --- |
| Production ew-cm-sb-1.0.0 (state-based conflict, 1/3/6 months) | Brier 0.0262 vs conflict-history baseline 0.0330: mostly persistence. Watch threshold catches 6 of 340 onsets. | Phase 2 audit, publication GIL-FA-2026-001 |
| Phase 3 lab models (draft PR 11) | Four of six targets passed their protocol, but every gain over persistence is small; coups no better than persistence; backsliding forecasts 31% too high | `docs/gil/phase3/PHASE3_RESULTS.md` on PR 11's branch |
| EXP006 (recency as a continuous variable) | Primary hypothesis supported with a small effect (θ −0.0081) | Frozen research note, `exp006-run-1/` |

The honest summary: GIL can say *where* violence is likely to continue. It cannot yet give
useful warning of *new* crises. The historical programme exists to test whether longer and
broader history changes that. It may not, and the plan treats that as a possible result.

## 2. Questions, in order

Each question becomes one experiment with a protocol frozen before it runs (HX = historical
experiment). Later experiments depend on what earlier ones find.

| ID | Question | Data (licence) | Categories |
| --- | --- | --- | --- |
| HX001 | Does conflict history since 1946 beat ten-year memory for intrastate conflict? | ACD (CC BY), GW states | PV, IS |
| HX002 | Do irregular leader exits (Archigos, 1926–2025) and coups predict each other and conflict onset? | Archigos (no licence stated), Powell-Thyne, Cline (CC BY) | PI |
| HX003 | Do V-Dem regime episodes (ERT) and income shocks (Maddison) add warning for coups, conflict and democratic breakdown, back to 1926? | V-Dem (CC BY-SA), Maddison (CC BY) | PI, EL |
| HX004 | Interstate crises 1918–2021: do rivalry, alliance commitments and recent crises predict new crises? | ICB (no licence stated), ATOP | IS |
| HX005 | Economic crisis cascades: do inflation, debt and default histories predict sovereign default and banking crises, 1960–2025? | BoC-BoE, WB inflation, Laeven-Valencia | EC |
| HX006 | Cross-category links: does a crisis in one category raise the risk in another within 1–3 years (e.g. default → coup, coup → conflict)? | Outputs of HX001–HX005 | all |
| HX007 | Stability over time: are models trained before 1990 still calibrated after 1990 (Cold War vs post-Cold War)? | all of the above | all |

## 3. Validation rules (all experiments)

1. **Chronological, walk-forward.** Refit at every origin; train only on outcomes fully
   observed by that origin (`t + h ≤ T`). No random cross-validation, ever.
2. **Availability, not reference date.** Features are lagged by their publication delay
   (ACD and V-Dem one year; Maddison two to three years; World Bank one year with revisions).
   Where the database has release dates, panels are built "as of" the forecast date.
3. **Baselines first.** Every model is compared with climatology, persistence and, where
   relevant, a short-memory history model. A model that does not beat the best baseline with a
   95% interval above zero does not pass.
4. **Onsets reported separately.** All-case skill is dominated by ongoing conflicts and
   stable states. The onset subset is the early-warning question and is always reported.
5. **Required metrics:** Brier and Brier skill (country-cluster bootstrap), AUC, log loss,
   calibration, alerts, false alarms, missed events, precision and recall at fixed thresholds,
   lead time before onsets, and breakdowns by region and decade.
6. **Pre-registration.** Protocol frozen in the repository before the run; deviations need a
   new version with the reason. Two identical runs are compared before results are reported.
7. **Publication gate.** No probability is shown publicly unless the model passes (skill vs
   climatology and vs the best baseline both clearly above zero; mean forecast within 25% of
   the observed rate) *and* Med approves it. Failed models are reported as failed.

## 4. Horizons

| Horizon | Unit | Use |
| --- | --- | --- |
| Short (1–6 months) | country-month, 1989+ only (GED) | Current monitoring; production model |
| Medium (1–2 years) | country-year | Annual risk assessments |
| Long (5 years) | country-year, 1946+ (1926+ where data allow) | Strategic outlooks; the main use of deep history |

Monthly models cannot use pre-1989 data, because no global monthly event data exist before
then. Deep history is therefore mainly a tool for medium and long horizons, and for base rates
and analogues.

## 5. Correlation and causation

The models are forecasting tools. A predictor that improves forecasts (recent conflict, an
irregular leader exit) may be a symptom of deeper conditions rather than a cause. Reports must:

* call model inputs "predictors" or "warning indicators", never "causes";
* cite the theoretical literature for any causal story, separately from the forecast evidence;
* show where predictors change meaning over time (for example, coups were far more common
  during the Cold War; Powell and Thyne record most attempts before 1980).

## 6. Risks to validity

| Risk | Mitigation |
| --- | --- |
| Hindsight in coding (crises and campaigns dated after the fact) | Prefer event-dated sources; label hindsight-coded targets; test start-date sensitivity |
| Revised data (V-Dem, WDI) | Store releases; use the earliest available release in backtests where possible |
| Changing state system | GW state spells; no rows for non-existent states |
| Era effects (decolonisation, Cold War end) | Results by decade; HX007 tests stability |
| Rare events and small samples (interstate war) | Cluster bootstrap intervals; report "inconclusive" honestly |
| Many experiments, chance findings | Pre-registered primary hypothesis per experiment; others labelled exploratory |
