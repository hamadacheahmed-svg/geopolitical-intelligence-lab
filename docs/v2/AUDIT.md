# Technical audit before Version 2.0

Date: 14 December 2026. Scope: every file in the repository `geopolitical-intelligence-lab` (the same files as the uploaded `research-os-v1.zip`, plus the migration work in `web/` and `supabase/`).

## 1. What exists

| Part | Files | State |
|---|---|---|
| **Research OS (Version 1)** | `index.html`, `styles.css`, `js/*.js` (10 files, about 2,000 lines) | Working static app. No build step, no server. |
| Version 1 storage | `js/core.js` | Claude artifact storage when run inside Claude; otherwise `localStorage` in the visitor's own browser. Full JSON backup and restore. |
| Version 1 modules | `js/modules-a/b/c.js` | 14 sections: dashboard, intelligence centre, world map, intelligence workspace, research, library (Harvard), theory lab, forecasting lab (Brier, calibration, regression), writing studio, AI assistant, progress, data and backup, feature status. |
| Version 1 geography | `js/geo-data.js`, `js/global.js` | 250 countries and territories (ISO3), Natural Earth 1:110m map shapes, regions, organisations. |
| **Next.js app (migration)** | `web/` | Phase 1 merged (shell, placeholders, tests, CI). Phase 2 open as PR 2: sign-in by magic link, 21 private tables with row-level security. |
| Database | `supabase/migrations/20261213000000_initial_schema.sql`, `supabase/tests/` | Private, owner-only research tables. Tested on PostgreSQL in CI. |
| Hosting | Vercel project, Root Directory `web` | Serves the Next.js app only. Version 1 is not deployed on Vercel. |
| Docs | `README.md`, `docs/GITHUB_SETUP.md`, `docs/MIGRATION_PLAN.md` | Current. |

## 2. Functionality that must be preserved

* Every Version 1 section and its data model (record ids, collections, JSON backup format).
* Local-first saving: a visitor's records stay in their own browser and can never reach other visitors.
* The honesty rules visible in the app: demo records are labelled, no live feed is claimed, AI unavailability is stated.
* The Next.js migration work (PR 1 merged, PR 2 open) and its tests.

## 3. Incomplete modules and missing integrations (before Version 2.0)

| Area | Finding |
|---|---|
| Data | No automated data collection of any kind. Every event, indicator and forecast was entered by hand. |
| Forecasting | Scoring tools existed (Brier, calibration), but there was no forecasting model and no historical dataset. |
| Early warning | Indicators and risks were the user's own judgements. No statistical early-warning signal. |
| Public access | Version 1 was reachable only inside Claude; the Vercel site showed only the empty Next.js shell. |
| Backend | No server-side code existed that could hold credentials. |
| AI assistant | Works only inside Claude; elsewhere it correctly reports that it is unavailable. Unchanged in 2.0. |

## 4. Constraints that shaped the design

* **Vercel Hobby functions** are limited in size and run time. Scikit-learn plus XGBoost exceeds the practical bundle size, and training takes minutes. Model training therefore runs in **GitHub Actions** (free minutes, full Python), not on Vercel.
* **Network access during development** reached GitHub and package registries but not the data providers, so real-data runs happen in GitHub Actions, and their output is committed back to the repository for inspection.
* **Credentials:** the UCDP API now requires a token and ACLED requires an account. The pipeline uses UCDP's public download files instead of the API, and records ACLED as "needs credentials" until you add yours.
* **V-Dem** asks for an e-mail address before its official download, so the pipeline reads V-Dem indices from Our World in Data's public copy, and can use the official file if you download it.

## 5. Decisions

1. Version 2 lives on the branch `v2-early-warning`. Version 1 is preserved on the branch `v1-preserved` and its files keep working unchanged.
2. Frontend: the Early Warning Centre is a new section of the existing Research OS (plain HTML, CSS and JavaScript), as requested.
3. The Research OS is copied into the Vercel build and served publicly at `/lab`. Visitors can read forecasts; their own research records stay in their own browsers.
4. Python pipeline in `pipeline/` (pandas, NumPy, scikit-learn, XGBoost), scheduled weekly in GitHub Actions.
5. Supabase holds the public early-warning data in 14 new `ew_` tables: anyone can read, only the pipeline can write.
6. The browser reads a static snapshot (`data/early-warning/*.json`) that each pipeline run regenerates. This is fast, works without the database, and is the same data the pipeline writes to Supabase. The `/api/v1` routes read Supabase directly.
7. Not adopted yet, with reasons: spaCy and Transformers (no validated text model to justify them yet), GeoPandas (PostGIS and simple point data suffice), and Plotly (plain SVG charts match the existing app without a 3 MB library). These remain options for later model versions.
