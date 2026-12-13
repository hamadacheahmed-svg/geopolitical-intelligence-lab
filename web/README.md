# Geopolitical Intelligence Lab: version 2 (in development)

This folder holds the new version of the Research OS, built with Next.js, TypeScript and Tailwind CSS.
It is being built in phases, following [docs/MIGRATION_PLAN.md](../docs/MIGRATION_PLAN.md).

**Version 1 (the files at the repository root) is still the working application.** Nothing in this folder
changes it.

## Status

Phase 1 (scaffold): the app shell, sidebar and module pages exist. Every module page is labelled with its
status (functional, demonstration, needs integration, planned) and the phase that will build it. There is
no database, sign-in or data yet. Those arrive in phases 2 and 3.

## Commands (run inside `web/`)

| Command            | What it does                                                                      |
| ------------------ | --------------------------------------------------------------------------------- |
| `npm install`      | Install dependencies (once)                                                       |
| `npm run dev`      | Run locally at http://localhost:3000                                              |
| `npm run build`    | Production build                                                                  |
| `npm run check`    | Type-check, lint, formatting check and unit tests                                 |
| `npm run test:e2e` | Browser tests (needs `npm run build` and `npx playwright install chromium` first) |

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
