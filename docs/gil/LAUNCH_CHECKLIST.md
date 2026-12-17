# GIL final launch checklist (17 December 2026)

Status key: **Done** (checked, with evidence) · **Open** (needs action) · **Med** (Med's decision or action).
Nothing is merged or deployed. PR 7 stays undeployed until Med has checked the site and approves.

## Blocking launch

| Item | Status |
| --- | --- |
| Med checks the Vercel preview personally (it is behind Med's Vercel login) | **Med** |
| Med approves merging PR 7 | **Med** |

No technical, security or accessibility issue blocks launch.

## Data reliability

| Item | Status | Evidence |
| --- | --- | --- |
| Site built only from the committed, checksummed snapshot; no database calls | Done | unit test `gil-data.test.ts` |
| Every one of the 217 country pages served with its own heading | Done | `launch.spec.ts` |
| Alert archive: append-only, issued alerts never rewritten | Done | pipeline test `test_alert_snapshots_are_permanent`; every alert has an anchor (`launch.spec.ts`) |
| Automatic scoring of closed forecasts | Done (code) | pipeline test; first scores appear once UCDP publishes November 2026 data |
| Model labelled provisional; limits published (GIL-FA-2026-001) | Done | |
| 180-day fault still in production forecasts, disclosed on every relevant page | Open (disclosed) | correction validated in lab, not deployed |
| Jamaica | Done (under review) | no alert under v1.0.0; review note on its page; candidate 46% not published; see `JAMAICA_REVIEW.md` |
| GDELT news rate-limited; ACLED needs credentials | Open (known) | labelled on `/sources` |
| UCDP codes Gaza/West Bank events to Israel | Open (known) | noted in audit |

## Transparency

| Item | Status |
| --- | --- |
| Funding and interests register with the founder's declaration, quoted exactly | Done |
| No claim of university endorsement; About page says the University does not fund, sponsor or endorse GIL | Done |
| Contact page: GIL's own address only, no postal address or telephone | Done |
| `/.well-known/security.txt` with the contact address | Done |
| Corrections policy and evidence labels | Done |
| Custom domain (site currently uses the vercel.app address) | **Med** (optional) |

## Accessibility (WCAG 2.1 A/AA, automated scan with axe on 12 key pages, desktop and mobile)

| Item | Status |
| --- | --- |
| Text contrast below 4.5:1 for small grey text and the map buttons | Fixed |
| Links in running text identified by colour only | Fixed (underlined) |
| Map: country links nested inside an "image" | Fixed (now a labelled group) |
| Scrollable tables unreachable by keyboard | Fixed |
| Scan now reports no serious or critical problems | Done (`launch.spec.ts`) |
| Manual check with a screen reader | Open (automated scans find about a third of problems) |

## Security

| Item | Status |
| --- | --- |
| Security review of the whole diff: no exploitable finding | Done |
| Security headers on every page (CSP framing/plugins/base/forms, X-Frame-Options, nosniff, Referrer-Policy, Permissions-Policy) | Done, tested |
| No secrets in web code (enforced by test); pipeline secret key only in GitHub secrets | Done |
| Private workspace pages refuse anonymous visitors | Done, tested |
| Publications reject scripts, frames, forms, event handlers; strict file names | Done |
| Full script Content-Security-Policy (needs nonces) | Open (later) |
| Supabase "leaked password protection" warning | Not applicable (email-link sign-in) |

## Model 1.1.0 (lab only; version 1.0.0 and all issued forecasts untouched)

Validation (EXP008 protocol v1.2, Actions run 50105711927):

| Check | Result |
| --- | --- |
| K1 calibration (expected calibration error) | Pass: 90d 0.0063 to 0.0057; 180d 0.0100 to 0.0099 (after coherence); 30d 0.0033 to 0.0031 |
| K2 backtest alert levels (F1) | Pass: watch 0.892 to 0.891; warning 0.889 to 0.889 |
| K3 preservation of v1.0.0 snapshot and archive | Pass: byte-identical |
| J3 calibration of 30-50% forecasts | Pass |
| **Jamaica** | **Flagged for human review** (J2 failed) |

Jamaica: 90-day probability 26% (v1.0.0) to 46% (v1.1.0), crossing the watch threshold. UCDP records one
state-based event in Jamaica since 2000, in June 2026; before that the model gave Jamaica about 0.1% each
October (2019 to 2025). The rise comes almost entirely from infant mortality (16.4 per 1,000) being filled
in: the annual indicators account for +0.75 of a +0.90 log-odds change. So the correction does what it is
meant to do, but the size of the jump rests on a single event and on how the model treats a country with
full data and one recent event. The pre-registered rule therefore does not call it justified; a person
should decide whether a watch alert for Jamaica is credible before v1.1.0 is deployed.

The other five alert changes (Benin, Venezuela to warning; Algeria, Ghana, Oman to watch) are also driven
mainly by infant mortality being filled in. At 180 days, 43 countries change by more than 5 points
(e.g. Ecuador 9% to 72%), confirming that published 180-day forecasts are biased low.
