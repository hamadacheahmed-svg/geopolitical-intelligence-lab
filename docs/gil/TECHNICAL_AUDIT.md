# GIL technical audit (17 December 2026)

Checked directly against the repository (`main` at a6efffc), the live Vercel site, the Supabase project
(ref `ecctvimxaioqfzyusacx`) and GitHub Actions run history. Nothing was assumed from earlier plans.

## What works

| Area | State | Evidence |
|---|---|---|
| Weekly pipeline | Works. UCDP, World Bank, V-Dem (OWID), GDELT events and VIEWS collected; model validated and published | `data/early-warning/last-run-log.txt`, run cc3f36bd on 15 Dec 2026 |
| Forecasts | 651 forecasts (217 countries × 30/90/180 days), cutoff 31 Oct 2026, archived in `archive/forecasts-2026-10.csv` | Supabase `ew_forecasts` = 651 rows |
| Database | 35 tables, RLS on; `ew_` tables public read, pipeline write only. 48,126 events, 82,997 indicator rows, 45 alerts | SQL row counts; security advisor shows one warning only (leaked-password protection, irrelevant to magic-link sign-in) |
| Public API | `/api/v1/forecasts`, `/api/v1/sources` read Supabase with the publishable key | Code review, earlier tests |
| Research OS | Public at `/lab` (static app with Early Warning Centre tabs) | |
| Private workspace | Next.js app, magic-link sign-in for approved users only, signups off | |
| CI | Web checks (typecheck, lint, format, unit, build, Playwright) and pipeline unit tests pass | Actions history |
| QC | Weekly lab QC workflow writes to `lab-qc` | Last run succeeded 15 Dec |

## What is incomplete or unreliable

1. **No public website.** A visitor to the production address is sent to the sign-in page. The only public
   pages are `/lab` (an analyst tool, not a publication site) and the JSON API.
2. **Model is provisional.** Gain over a persistence baseline is about 21% (90-day Brier 0.0262 vs 0.0330);
   6 of 340 backtest onsets reach the watch threshold. It fails the strict calibration criterion.
3. **Horizon defect.** 168 of 217 countries have a 180-day probability below the 90-day one (54 by ≥1 point),
   linked to infant mortality missing for all countries (EXP007). Fix prepared, not approved, not applied.
4. **Lead time.** Forecasts are issued ~45 days after the cutoff, so a "90-day" forecast has ~45 usable days.
5. **No live track record.** No forecast has resolved; there is no scoring job for live outcomes yet.
6. **Alerts are overwritten weekly.** `alerts.json` is replaced each run; earlier alerts survive only in git
   history. (Fixed on the website side by an archive folder; the pipeline still needs to write to it.)
7. **Data gaps.** ACLED needs credentials; GDELT news API rate-limited (fails each run); indicator years not
   recorded in the snapshot; UCDP assigns Gaza and the West Bank to Israel.
8. **No publications, standards or institutional pages** existed.
9. **Coverage.** Only armed conflict is modelled. Coups, terrorism, economic crises and elections are not monitored.
10. **Alerts by email:** none. No subscriber system exists.

## What was missing for a public launch, and what this branch adds

| Needed | Added in this branch |
|---|---|
| Public home with global overview and map | `/` overview, interactive map (30/90/180 days), stat tiles, developing situations, unusual increases, recent events |
| Early-warning view with reasons and uncertainty | `/early-warning`: thresholds, observed vs forecast separated, 80% intervals, "why this alert" from model inputs |
| Country intelligence | `/countries` (search, filter, sort) and 217 prerendered profiles with forecasts, history chart, events with source headlines, indicators, external comparisons |
| Track record | `/performance`: backtest vs baselines, false alarms, missed events, onset detection, calibration, lead time, freshness, live record status |
| Alert archive | `/alerts` and `data/early-warning/archive/alerts-<cutoff>.json` |
| Publications | Markdown publication system with draft/published/withdrawn, corrections, citation; first draft technical note |
| Standards and identity | `/standards` (evidence classes, PHIA probability yardstick, corrections, conflicts of interest, AI use), `/methodology`, `/about`, `/coverage`, `/sources` |
| Free alerts | RSS feed `/feed.xml` (no personal data held) |
| Search engines | `robots.txt` (private workspace excluded), `sitemap.xml` |
| Correct 404s | Proxy returns real 404 for unknown country or publication addresses |

## Added after Med's decisions of 17 December 2026

| Decision | What was done |
|---|---|
| Alert history (approved) | `pipeline/ewlab/publish.py` `write_alert_snapshot`: every run adds its alerts to `data/early-warning/archive/alerts-<cutoff>.json`. Append-only: an alert already issued is never rewritten; each carries `issued_at` and `run_id`. |
| Score past forecasts automatically | `write_outcomes`: every run writes `archive/outcomes.csv`, one row per forecast whose window has closed, with the outcome and a persistence reference. The website's track-record page and alert archive read it. The first windows (30 days from the 31 October cutoff) close once UCDP data for November 2026 are released. |
| 180-day fault (investigation approved) | Lab experiment EXP008 in `lab/exp008` (protocol fixed before the run). Production code and forecasts are unchanged. See `lab/exp008/PROTOCOL.md` and `docs/gil/LAUNCH_REVIEW.md`. |
| First publication (approved) | GIL-FA-2026-001 "What GIL's conflict forecasting model can and cannot reliably do", published. |
| Transparency | `/transparency` and `/contact`, read from `web/content/institution/*.json`. Both are empty until Med supplies the facts, and say so. |
| Launch hardening | Security headers on every page (CSP frame-ancestors/object-src/base-uri/form-action, X-Frame-Options, nosniff, Referrer-Policy, Permissions-Policy); publication file names restricted. |

## Still needs Med's decision

- Merging PR 7 (changes the production home page from sign-in to the public site; the private workspace moves to
  `/dashboard`; the next Monday pipeline run starts writing the alert archive and outcomes file).
- Deploying the 180-day correction (only if EXP008 passes, as a new model version).
- Funding and interests register entries; contact addresses; custom domain.
- Email alerts (needs an email provider and a privacy notice: personal data).
