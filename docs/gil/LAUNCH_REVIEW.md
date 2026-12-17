# GIL launch review: PR 7 (17 December 2026)

**Verdict: no critical issue blocks a public launch.** Nothing has been merged or deployed. Merging is
Med's decision; the points under "Before you merge" are what changes when you do.

## Checks run on the final branch

| Check | Result |
| --- | --- |
| Web: typecheck, lint, format, 37 unit tests | pass |
| Production build (all public pages prerendered) and test-sign-in build | pass |
| Playwright, desktop + mobile + sign-in (110 tests) | 109 pass, 1 skipped (needs a real database) |
| Pipeline unit tests (27, incl. permanent alert archive and outcome scoring) | pass |
| GitHub Actions on the PR: web checks, pipeline tests, database security, Vercel preview | all green |
| Security review of the whole diff | no exploitable finding |
| Launch hardening added in this review | security headers on every page; publication file names restricted |

## Security notes

* Public pages are static, read only committed files and never call the database. The private workspace
  and its data stay behind sign-in; tests check every workspace page refuses anonymous visitors.
* No secrets in the web code (a unit test enforces this). The production pipeline's secret key stays in
  GitHub secrets. The EXP008 lab workflow has read-only access and no secrets.
* Publication HTML is author-controlled and the build rejects scripts, frames, forms, event handlers
  and `javascript:` links. Contact addresses are validated before they can appear as links.
* New headers: `Content-Security-Policy: frame-ancestors 'none'; object-src 'none'; base-uri 'self';
  form-action 'self'`, `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`,
  `Referrer-Policy: strict-origin-when-cross-origin`, `Permissions-Policy`. A full script CSP would need
  nonces and is left for later.
* Supabase's only advisor warning (leaked-password protection) does not apply: sign-in is by email link.

## What I could not check

The Vercel preview of this branch is behind Vercel's login (Deployment Protection), so I could not open
it. The same build was tested locally with the full Playwright suite. Please look at the preview
yourself before merging: Vercel's "Visit Preview" link on the pull request.

## Before you merge (not problems, but changes)

1. The production address stops showing the sign-in page and shows the public site. Your workspace is at
   `/dashboard` (sign-in unchanged).
2. From the next Monday run, the pipeline adds files under `data/early-warning/archive/` (alert archive,
   `outcomes.csv`). The first closed forecasts (30 days from 31 October) are scored once UCDP releases
   November 2026 data; until then the live track record says "no forecasts resolved yet".
3. The funding register and contact page say they are not yet completed. That is honest, but a
   professional launch should have at least a contact address. Only you can supply these facts.
4. The 180-day fault is still in production forecasts and is disclosed on the site. The correction below
   is ready for your decision but not deployed.

## The 180-day correction (EXP008, lab only)

Protocol: `lab/exp008/PROTOCOL.md` (committed before the first run; amended v1.1 and v1.2). Follow-up validation (calibration, alert levels, Jamaica): see `LAUNCH_CHECKLIST.md`.

**Cause** (EXP007): from July 2026 the pipeline looks for 2025 World Bank values; infant mortality for
2025 is not published for any country, and in training a missing value mostly meant a small, never-in-
conflict territory. The 90 and 180-day models are fitted separately and reacted differently.

**Correction (candidate `ew-cm-sb-1.1.0`)**: C1 carries annual indicators forward for up to 36 months
(past values only, same rule in training and forecasting); C2 makes horizons coherent by raising a longer
horizon's probability (and its bounds) to the shorter one's where it is lower.

**Results.** Run 2 (Actions 50094952435, protocol v1.1) passed every check, and reproduced run 1
(50093321519) exactly for V1 to V5.

| Check | Result |
| --- | --- |
| V1 baseline reproduces the published forecasts | 651/651 within 0.01 (max difference 3e-8), same inversions |
| V2 cause removed | Live rows missing infant mortality: 217 to 21. Inversions over 5 points: 32 to 0 with C1; any inversion: 0 with C1+C2 |
| V3 accuracy, rolling origin 2012 to 2026 (Brier, XGBoost) | 30d 0.02354 to 0.02351; 90d 0.02617 to 0.02612; 180d 0.03077 to 0.03077. Onsets: 30d +0.07%, 90d -0.12%, 180d +0.27% (limits +5%) |
| V4 coherence step on 37,324 backtest country-months | Brier improves slightly: 180d 0.03077 to 0.03063, 90d 0.02580 to 0.02579 |
| V5 alert changes at 31 Oct cutoff | 6 countries: Benin and Venezuela watch to warning; Algeria, Ghana, Jamaica, Oman none to watch |
| V6 arithmetic cross-check | pass in v1.1 |

Honest caveats:

* **Run 1 failed V6** under protocol v1.0: the cross-check compared 32-bit and 64-bit arithmetic
  (difference 2e-10). The protocol was amended to compare like with like and the whole run repeated.
  This is recorded in the protocol; run 1's verdict stands as "not all pass".
* The correction does **not** make the model better at new conflicts. Accuracy is essentially unchanged;
  it removes a logical impossibility and a data-gap artefact.
* After C1+C2, 14 of 651 point forecasts sit outside their 80% bootstrap interval (5 before).
* Jamaica moves from 26% to 46% at 90 days: this follows from carrying its earlier indicators forward
  and should be looked at by a person before any alert is issued on it.
* "Independently tested" here means: fixed protocol, two full runs with identical results, synthetic
  unit tests and an arithmetic cross-check. It has not been reviewed by a second person; a supervisor or
  colleague reading `lab/exp008` would strengthen it.

**Deployment (needs your approval):** copy C1 and C2 into the pipeline as model `ew-cm-sb-1.1.0`, add a
changelog line on `/methodology`, and keep every `ew-cm-sb-1.0.0` forecast already issued unchanged in
the archive. Files: `/mnt/project-files/gil-website/exp008/` (results JSON, logs, candidate forecasts).
