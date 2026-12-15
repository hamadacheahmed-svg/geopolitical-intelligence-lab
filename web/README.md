# Geopolitical Intelligence Lab: version 2 (in development)

This folder holds the new version of the Research OS, built with Next.js, TypeScript and Tailwind CSS.
It is being built in phases, following [docs/MIGRATION_PLAN.md](../docs/MIGRATION_PLAN.md).

**Version 1 (the files at the repository root) is still the working application.** Nothing in this folder
changes it.

## Status

- Phase 1 (scaffold): app shell, sidebar, module pages with status labels.
- Phase 2 (database and sign-in): email-link sign-in, every page protected, Supabase tables for all record
  types with row-level security. Setup steps: [docs/PHASE_2_SETUP.md](../docs/PHASE_2_SETUP.md).
- Not yet: importing version 1 data and the modules themselves (phases 3 and 4).

## Commands (run inside `web/`)

| Command                   | What it does                                                                      |
| ------------------------- | --------------------------------------------------------------------------------- |
| `npm install`             | Install dependencies (once)                                                       |
| `npm run dev`             | Run locally at http://localhost:3000                                              |
| `npm run build`           | Production build                                                                  |
| `npm run check`           | Type-check, lint, formatting check and unit tests                                 |
| `npm run build:test-auth` | Second build with test sign-in settings, used by the browser tests                |
| `npm run test:e2e`        | Browser tests (needs `npm run build` and `npx playwright install chromium` first) |

GitHub runs all of these automatically on every pull request that touches this folder
(`.github/workflows/web-ci.yml`).

## Layout

```
app/          pages: one folder per module, plus layout, status and not-found pages
components/   Sidebar, ModulePage, StatusBadge
lib/          modules.ts: the module list, statuses and migration phases
tests/unit    Vitest: module list matches version 1; no secrets in browser code
tests/e2e     Playwright: every page loads, navigation, mobile menu, no horizontal scrolling
```

## Secrets

No keys are needed yet. When they are (phase 2 onwards), they go in `web/.env.local` on your computer and in
Vercel's environment settings, never in code. `.env*` files are ignored by Git, and a unit test fails if
server-only key names appear in browser code.
