# Phase 3, first iteration: audit, sources and validated category models (18 December 2026)

Lab work on branch `claude/project-thread-h8lgln`. Nothing is merged or deployed. Model
ew-cm-sb-1.0.0, its forecasts, the Supabase tables and the live site are unchanged.

## 1. Audit: what GIL could monitor before Phase 3

| Category | Data before | Model before | Gap closed in this iteration |
|---|---|---|---|
| Political instability | V-Dem only (context) | none | Coup record (Powell and Thyne, 497 attempts since 1950, updated to Aug 2026) + coup model |
| Interstate tensions | UCDP GED (mostly intrastate) | the state-based model, which is not about interstate war | UCDP/PRIO ACD interstate participation (primary vs supporting party) + model |
| Terrorism and political violence | GED types 2 and 3 shown, unmodelled | none | Two monthly models (non-state, one-sided) |
| Economic and geopolitical crises | GDP context only | none | Inflation, reserves, current account, military spending + distress model |
| Elections and democracy | V-Dem context only | none | Three-year democratic decline indicator + backsliding model |

## 2. Sources checked live from GitHub Actions (17 December 2026)

| Source | Result | Use |
|---|---|---|
| Powell and Thyne coups | OK (moved in 2026 to jonathanmpowell.com; old address now 404) | integrated |
| UCDP/PRIO ACD 26.1, Non-State 26.1, One-Sided 26.1 | OK (CC BY 4.0) | ACD integrated |
| V-Dem ERT and free-and-fair elections (via OWID) | OK | next: backsliding features |
| Powell election list (xlsx) | OK, terms to confirm with the authors | candidate election calendar |
| OFAC SDN, UN Security Council list, EU sanctions metadata | OK (public) | next: sanctions indicator |
| OWID energy data | OK (CC BY 4.0) | next: energy exposure |
| World Bank WDI | OK (CC BY 4.0) | integrated |
| IMF DataMapper (WEO) | HTTP 403 from GitHub runners | not usable from Actions |
| Global Terrorism Database | not used: licence forbids republication | none |

## 3. Validation under the frozen protocol (docs/gil/phase3/VALIDATION_PROTOCOL.md v1.0)

Out-of-sample, rolling origin. Two runs (50167492645, 50191650049) gave identical numbers.

| Target | Cases / events | Best model Brier | Persistence Brier | Skill vs base rate (95% CI) | AUC | Result |
|---|---|---|---|---|---|---|
| PV-NS non-state violence, 3 months | 37,975 / 3,612 | 0.0261 | 0.0262 | 0.70 (0.60 to 0.77) | 0.980 | Passed (gain over persistence very small) |
| PV-OS violence against civilians, 3 months | 37,975 / 5,880 | 0.0360 | 0.0375 | 0.73 (0.66 to 0.78) | 0.977 | Passed |
| IS-WAR interstate conflict, next year | 5,642 / 106 | 0.0115 | 0.0119 | 0.38 (0.23 to 0.46) | 0.909 | Passed (no gain on new conflicts) |
| EC-DIST macro distress, two years ahead | 5,406 / 674 | 0.1039 | 0.1087 | 0.10 (0.06 to 0.14) | 0.642 | Passed (weak; misses global shocks such as 2009 and 2020) |
| PI-COUP coup attempt, next year | 5,642 / 67 | 0.0115 | 0.0114 | 0.03 (0.01 to 0.05) | 0.850 | Not passed: no better than persistence |
| EL-BACK democratic decline of 0.05+ | 4,498 / 316 | 0.0607 | 0.0645 | 0.08 (0.05 to 0.10) | 0.800 | Not passed: forecasts 31% too high on average |

Plain reading: the models mostly confirm that recent history predicts the near future. Real early
warning of *new* events is weak everywhere; the onset subsets are in results.json on the
`lab-phase3-results` branch.

## 4. What the branch adds to the website (preview only)

* `/risk-monitor`: the five categories, their indicators with evidence labels, the validation table,
  and rule-based country lists. Probabilities appear only for targets that passed; the build blanks the
  rest (tested).
* Country pages: a "Five risk categories (in development)" section.
* `/coverage`: the four non-conflict domains move from "planned" to "partial".

## 5. Next, in order of value

1. Sanctions indicator from the OFAC, UN and EU lists (country exposure, verified events).
2. Coup model v1.1 with features persistence lacks (regime type from ERT, election proximity), under a
   new frozen protocol version.
3. Recalibrate the backsliding model and test it again under a new protocol version.
4. Sourced election calendar maintained by analysts.

## Update 18 December 2026 (protocol v1.1)

See `VALIDATION_REPORT.md` for the consolidated validation report covering all five categories
(second-attempt coup and backsliding models, sanctions, election calendar, early-warning measures).
