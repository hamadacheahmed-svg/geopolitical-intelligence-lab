# Geopolitical Intelligence Lab

A personal research platform for International Relations, geopolitics, conflict forecasting and academic research.

**Status:** version 1, a working static web app (HTML, CSS and JavaScript, no build step). A move to Next.js, TypeScript and Supabase is planned: see [docs/MIGRATION_PLAN.md](docs/MIGRATION_PLAN.md). Until that migration is complete and tested, this version stays the working application.

## What it does

- **Global coverage:** 9 macro-regions, their subregions, 250 countries and territories, and international organisations.
- **Intelligence:** a global intelligence centre, an interactive world map, country and organisation profiles, actors and relationships, events classified as verified / assessment / forecast / unverified, early-warning indicators, scenarios and risk assessments.
- **Research:** projects, research questions, hypotheses, literature reviews, theoretical frameworks, methodology, gaps, notes and timelines.
- **Library:** source management with Harvard references (Cite Them Right style), verification status and reference lists.
- **Theory lab:** 12 IR frameworks, side-by-side comparison, and application to cases.
- **Conflict and forecasting lab:** CSV and Excel import, charts, correlation, linear and logistic regression, Brier scores, calibration and validation records.
- **Writing studio, AI assistant and progress tracking.**
- **Data safety:** CSV and JSON export for every record type, full backup and restore.

The app contains no real-world intelligence data. Everything analytical is entered or imported by the user. Illustrative examples use fictional places and are clearly marked.

## Running it

### Inside Claude
The published version runs as a Claude artifact. Records are saved to private storage, and the AI assistant uses Claude.

### On a Windows computer
Open the folder through a small local web server (double-clicking `index.html` will not load the map).

With Python:
```
cd path\to\geopolitical-intelligence-lab
python -m http.server 8000
```
Then open <http://localhost:8000>. If `python` is not recognised, try `py -m http.server 8000`.

When run locally, records are saved in that browser only and the AI assistant reports that it is unavailable. Use **Data and backup** to move records between the Claude version and a local copy.

## Project structure

```
index.html          Page shell and script order
styles.css          Dark navy theme, responsive layout
js/core.js          Utilities, CSV parser, statistics, storage, backup and restore
js/geo-data.js      Countries, regions and world map shapes (generated)
js/global.js        Regions, themes, disciplines, organisations, theory notes
js/ui.js            Reusable components: dialogs, forms, tables, import/export, charts
js/schemas.js       Field definitions for every record type; Harvard engine
js/demo.js          Illustrative example records (fictional)
js/modules-a.js     Dashboard, research, intelligence workspace, library
js/modules-b.js     Forecasting lab, writing studio, AI assistant, progress, backup
js/modules-c.js     Intelligence centre, world map, theory lab, risks, regression, Excel
js/app.js           Navigation and start-up
docs/               Setup guide and migration plan
```

## Security

- This version needs **no API keys or passwords**.
- Never commit secrets. `.gitignore` blocks `.env` files, key files and personal backups. `.env.example` is a blank template only.
- Never commit `research-os-backup-*.json` files: they contain your research records.
- If a secret is ever uploaded by mistake, **revoke it at the provider immediately**. Deleting the file afterwards is not enough, because Git keeps history.

## Data sources bundled in the code

- Countries and territories: `world-countries` 5.1.0 (mledoze, ODbL licence), regrouped into this app's regions.
- Map boundaries: Natural Earth 1:110m via `world-atlas` 2.0.2 (public domain).

## Documentation

- [docs/GITHUB_SETUP.md](docs/GITHUB_SETUP.md): creating the private repository and using GitHub Desktop on Windows.
- [docs/MIGRATION_PLAN.md](docs/MIGRATION_PLAN.md): technical plan for Next.js, TypeScript and Supabase.
