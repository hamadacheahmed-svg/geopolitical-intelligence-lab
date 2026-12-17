# The public GIL website

## How it works

- Code: `web/app/(public)/` (pages), `web/components/gil/`, `web/lib/gil/`.
- Data: `web/scripts/build-public-data.mjs` runs before every build and test. It reads only files committed in
  this repository (`data/early-warning/`, `js/geo-data.js`, `web/content/publications/`) and writes
  `web/generated/` (ignored by Git). It never calls the database or the internet, so a commit always produces the
  same site.
- Every page is prerendered at build time (static HTML), so the site is fast, costs nothing to serve on the
  Vercel free plan, and keeps working if Supabase is down.
- Updates: the weekly pipeline commits a new snapshot to `main`; Vercel rebuilds the site automatically.
- The private research workspace keeps its sign-in and now starts at `/dashboard`.

## Publishing a GIL publication

1. Copy `web/content/publications/_TEMPLATE.md` to a new file, e.g. `2027-01-sudan-risk.md`.
2. Fill in the front matter and text. Keep `status: draft`.
3. Commit on a branch and open a pull request. The Vercel preview shows the draft with a "Draft" banner.
4. When approved, change `status: draft` to `status: published`, add the date, and merge.
5. To correct: add a dated line to `corrections:`. Never edit silently. To retract: `status: withdrawn`.

The build refuses publications with missing fields, unknown types, scripts or inline event handlers.

## Funding register and contact page

Edit `web/content/institution/register.json` (entries: kind funding | in-kind | affiliation | employment |
personal-interest | other; description; from; to; declared) and set `reviewed` to the date you checked it.
Edit `web/content/institution/contact.json` with real addresses (or `null`). The build rejects malformed entries.
Never add a funder, affiliation or address that is not real and confirmed.

## Alert archive and live scoring

The pipeline appends each run's alerts to `data/early-warning/archive/alerts-<cutoff>.json` (never rewriting an
issued alert) and writes `archive/outcomes.csv` with every forecast whose window has closed. The site reads both.

## Evidence labels

Defined once in `web/components/gil/ui.tsx` (`EVIDENCE`) and explained on `/standards`:
verified data, preliminary/reported, external source, GIL model forecast, GIL analytical judgement.

## Adding a monitoring domain

Edit `web/lib/gil/coverage.ts`. A domain becomes `live` only when its data are collected by the pipeline and shown
on the site. Do not mark planned sources as integrated.

## Tests

`cd web && npm run check` (typecheck, lint, format, unit tests), then `npm run build && npm run build:test-auth &&
npm run test:e2e`. `tests/unit/gil-data.test.ts` checks the site data against the snapshot; `tests/e2e/public.spec.ts`
checks every public page, the labels, the map, search, 404s, the RSS feed, robots.txt and the security headers.
