# Migration plan: Next.js, TypeScript and Supabase

**Status:** plan only. Nothing has been migrated. Version 1 (the static app) remains the working application until the new version passes every test in phase 7 and you decide to switch.

## 1. Goals

1. A properly deployed web app at its own address, with secure sign-in.
2. Records in a PostgreSQL database (Supabase), with backups.
3. AI features (Claude and OpenAI) called from the server, so no key ever reaches the browser.
4. Room for later additions: data-provider imports and a Python analysis service.
5. **No data loss:** every record in a version 1 JSON backup imports into the new database unchanged.

## 2. Principles

- **Build alongside, not instead.** The new app is built in a separate folder (`web/`) on a separate branch. Version 1 at the repository root is not touched until cutover.
- **Same data model.** Record ids and field names stay the same, so a v1 backup maps one to one.
- **Secrets only on the server.** Keys live in `.env.local` (on your computer) and in the hosting provider's environment settings, never in code.
- **Small, reviewable steps.** Each phase arrives as a pull request with a description, a screenshot and passing tests. You merge it in GitHub.
- **Honesty labels survive.** The functional / demonstration / needs integration / planned labelling carries over.

## 3. Target architecture

```
Browser (Next.js pages: React + TypeScript + Tailwind)
   │  signs in with Supabase Auth; reads and writes its own rows (row-level security)
   ▼
Next.js server (route handlers and server actions, on Vercel)
   │  holds secret keys; calls AI providers and data providers
   ├──► Supabase: PostgreSQL database, Auth, Storage (dataset files)
   ├──► Anthropic API (Claude) and OpenAI API
   └──► (later) Python service: FastAPI for statistics and machine learning
```

**Recommended hosting:** Vercel for the Next.js app, because it is made by the Next.js team and deploys straight from GitHub. Supabase hosts the database. Both have free tiers. Limits and prices change, so check their pricing pages before relying on them. AI API calls are billed per use.

## 4. Repository layout during migration

```
/ (repository root)       version 1, unchanged and still deployable
/web                      new Next.js app
  /app                    pages (App Router): /dashboard, /map, /research, ...
  /components             reusable UI: RecordTable, RecordForm, Charts, Map
  /lib                    types, Harvard engine, statistics, Supabase clients
  /lib/schemas            one TypeScript schema per record type (ported from js/schemas.js)
  /tests                  Vitest unit tests and Playwright end-to-end tests
/supabase/migrations      SQL files that create tables and security policies
/docs                     this plan, setup guides
/.github/workflows        automatic checks on every pull request
```

## 5. Database design

**One table per record type,** matching version 1's collections: `projects`, `notes`, `timeline`, `priorities`, `profiles` (v1 `countries`), `actors`, `events`, `relationships`, `indicators`, `scenarios`, `sources`, `targets`, `models`, `datasets`, `dataset_files`, `documents`, `goals`, `risks`, `theory_applications`, `activity_log`.

**Every table has:**

| Column | Type | Purpose |
|---|---|---|
| `id` | text, primary key | Keeps version 1 ids, so backups import directly |
| `owner_id` | uuid → `auth.users` | Whose record it is |
| `is_demo` | boolean | Illustrative records stay labelled |
| `created_at`, `updated_at` | timestamptz | Audit |

Fields that are searched, filtered or linked become real columns, for example `events.date`, `events.classification`, `events.profile_id`, `notes.project_id`, `targets.probability`, `targets.status`. Long free-text sections, such as profile sections and writing-studio sections, go in columns or a `jsonb` field.

- **Links become foreign keys.** Examples: `notes.project_id → projects.id`, `events.profile_id → profiles.id`. Relationships store `party_a_type` and `party_a_id` (and the same for b), because a party can be a profile or an actor.
- **Datasets:** the raw CSV or Excel file goes to Supabase Storage, which is private per user. Parsed rows are read on demand. This removes version 1's 256 KB-per-record limit.
- **Row-level security** is switched on for every table. The policy is "a user can select, insert, update and delete only rows where `owner_id = auth.uid()`". It is tested automatically: a second test user must see nothing.
- **Validation** runs twice: in the browser for helpful messages, and again on the server (Zod schemas), plus database constraints such as probability between 0 and 100.

## 6. Phases

Each phase ends with a pull request that you review and merge. Acceptance checks are listed for each.

### Phase 0: Accounts and decisions (you, with guidance)
- Create a Supabase account and an empty project in a European region. Choose the region when you create it.
- Create a Vercel account and connect it to GitHub.
- Decide: sign-in method (email magic link, or email and password with two-factor), and whether anyone else will ever use the app.
- **Check:** you can open both dashboards. No keys are shared in chat. Keys go only into Vercel's environment settings and your own `.env.local`.

### Phase 1: Scaffold (me)
- Next.js (App Router), TypeScript in strict mode, Tailwind, ESLint, Prettier, Vitest, Playwright, in `/web`.
- GitHub Actions workflow: type-check, lint, unit tests and end-to-end tests on every pull request.
- The dark navy theme and sidebar ported as Tailwind components.
- **Check:** a Vercel preview link shows the empty shell. All checks are green.

### Phase 2: Database, sign-in and security (me; you paste keys into Vercel)
- SQL migrations for all tables, foreign keys, indexes and row-level security policies.
- Supabase Auth sign-in and sign-out pages, with protected routes.
- **Check:** you can sign in. A test proves a second user cannot read your rows.

### Phase 3: Core engine and data import (me)
- TypeScript types and schemas ported from `js/schemas.js`.
- Generic `RecordTable` (search, sort, filter) and `RecordForm` (validation) components.
- CSV and JSON import and export, and full backup and restore.
- **Import from version 1:** upload a v1 backup JSON. The importer shows counts per record type, then writes them.
- **Check:** a v1 backup imports with identical record counts. Re-exporting gives the same records.

### Phase 4: Modules (me, in this order)
1. Research management and timeline
2. Library and Harvard engine (unit-tested against known references)
3. Profiles, actors, relationships, events, indicators, scenarios, risks
4. Intelligence centre and world map (same Natural Earth data, rendered as a React component)
5. Theory lab
6. Conflict and forecasting lab: datasets in Storage, charts, regression, Brier and calibration (statistics unit-tested against known values)
7. Writing studio, progress, dashboard

- **Check:** for each module, the version 1 end-to-end tests are rewritten for the new app and pass.

### Phase 5: AI on the server (me; you add keys)
- `/api/ai` route: chooses Claude or OpenAI, adds the research-standards instructions, streams the answer back, and limits usage per user.
- Keys are read from the server environment only. A test fails the build if any key name appears in browser code.
- PDF text extraction for document analysis.
- **Check:** both providers answer. When a key is missing, the app says the provider is unavailable rather than inventing an answer.

### Phase 6: Data and Python (later, optional)
- Data-provider importers (UCDP, World Bank and V-Dem downloads; ACLED with your access key) run on the server, recording version and date.
- A Python FastAPI service for panel models (fixed effects, clustered errors), machine learning and cross-validation, called from the server.

### Phase 7: Parallel running and cutover (together)
- Use both versions for a period of your choosing. Compare record counts and key screens.
- When you are satisfied: export a final v1 backup, import it, and move version 1 into `/legacy-v1` as a read-only archive.
- **Check:** all automated tests pass, the import is verified, and you approve.

## 7. Testing strategy

- **Unit tests (Vitest):** Harvard formatting, Brier and Murphy decomposition, regression, CSV parser, validation rules.
- **End-to-end tests (Playwright):** the 45 checks already used for version 1 (creating, editing, validating, importing, backing up, map, theory lab, regression and more), rewritten for the new app.
- **Security tests:** row-level security with two users, and no secrets in browser code.
- Every pull request runs all of these automatically. Nothing merges with a red check.

## 8. Security checklist

- [ ] Row-level security on every table, tested
- [ ] Service-role key used only on the server, never with a `NEXT_PUBLIC_` prefix
- [ ] Keys stored in Vercel environment settings and `.env.local` only
- [ ] GitHub secret scanning and push protection on, where available
- [ ] Dependabot updates on
- [ ] Two-factor authentication on GitHub, Supabase and Vercel
- [ ] Regular JSON exports kept on your own computer, in addition to provider backups

## 9. Risks and how they are handled

| Risk | Mitigation |
|---|---|
| Data loss during migration | v1 untouched; import verified by counts and re-export; final backup before cutover |
| Leaked keys | Server-only keys, `.gitignore`, secret scanning, revoke-and-rotate rule |
| Costs growing | Free tiers first; AI rate limits per user; usage dashboards checked monthly |
| Scope creep | Phases merged one at a time; each must pass its checks |
| Dependency on one provider | Standard PostgreSQL and SQL migrations; JSON export always available |

## 10. What happens next

1. Finish the GitHub setup ([GITHUB_SETUP.md](GITHUB_SETUP.md)), including step 8 (connect the repository to the Claude project).
2. Phase 0: create the Supabase and Vercel accounts, and make the two decisions in phase 0.
3. I open the phase 1 pull request.
