# Phase 2: Local analytical laboratory (Version 3) — architecture

**Status:** design approved for incremental build (Med, 15 December 2026). Built on branch `v3-local-lab`.
**Scope:** a local research laboratory on Med's Windows laptop that reads Version 2's forecasts and evaluates them independently. It never writes to production.

## 1. Design principles

1. **Version 2 stays untouched.** The lab lives in a new top-level folder `lab/`. It does not import, edit or wrap `pipeline/`, `.github/workflows/`, `supabase/` or `web/`. Nothing in the lab runs in GitHub Actions.
2. **Read-only by construction, not by promise.** The lab can only read production data, through two channels that cannot write (section 5).
3. **Python orchestrates; specialist engines compute.** A small Python package (`geolab`) prepares inputs, calls each engine as a separate process, collects outputs and records provenance. Engines never talk to each other directly.
4. **Every output carries a manifest** with the seven provenance fields Med required (section 6). An output without a manifest is treated as invalid.
5. **Experimental by default.** Every lab result is labelled `experimental` until it passes the validation gates in section 7. No lab output is ever presented as a confirmed prediction.
6. **Incremental and independently tested.** Each engine adapter has its own test that skips cleanly if the engine is not available, so one broken app never blocks the rest.
7. **No new software without approval.** The first build uses only software verified in Phase 1. Proposed installs are listed in section 9 for Med's decision.

## 2. Component architecture

```mermaid
flowchart LR
  subgraph PROD["Version 2 production (unchanged)"]
    GA["GitHub Actions<br/>Monday 05:17 UTC"] -->|secret key, write| SB[("Supabase<br/>ew_* tables")]
    GA -->|commit| SNAP["data/early-warning/<br/>public snapshot"]
  end

  subgraph LAB["Version 3 local lab (Med's laptop)"]
    direction TB
    SRC["geolab.sources<br/>snapshot reader · Supabase read-only client"]
    VAL["geolab.validation<br/>schema & range checks"]
    ORCH["geolab orchestrator<br/>experiments · run log · manifests"]
    subgraph ENG["Engine adapters (separate processes)"]
      PY["Python<br/>statsmodels · scikit-learn"]
      R["R 4.4.2<br/>Rscript"]
      STATA["Stata 19.5 BE<br/>batch do-files"]
      SPSS["SPSS 31<br/>bundled Python"]
      ARC["ArcGIS Pro 3.7<br/>arcpy"]
      NEO["Neo4j (local)<br/>HTTP query API"]
    end
    WS[("lab/workspace/<br/>datasets · outputs · logs<br/>(not in Git)")]
    MAN["Manual tools fed by files:<br/>Gephi (.gexf) · Power BI (.csv)<br/>NVivo · Google Earth (.kml)"]
  end

  SNAP -->|read files| SRC
  SB -->|publishable key, SELECT only| SRC
  SRC --> VAL --> ORCH
  ORCH <--> ENG
  ORCH --> WS
  WS --> MAN
```

## 3. Folder structure

```
lab/
├── README.md                  how to run the lab (beginner level)
├── config.example.toml        template of engine paths and settings (committed)
├── config.toml                Med's real paths (NOT committed)
├── .env                       Supabase URL + publishable key, Neo4j password (NOT committed)
├── geolab/                    the Python orchestration package
│   ├── __main__.py / cli.py   `python -m geolab doctor | run <experiment> | score`
│   ├── config.py              loads config.toml + .env, with safe defaults
│   ├── provenance.py          manifests, checksums, software versions
│   ├── runlog.py              run ids, structured logs, error capture
│   ├── validation.py          data validation rules
│   ├── scoring.py             Brier, log loss, skill, calibration, Murphy decomposition, AUC
│   ├── sources/
│   │   ├── snapshot.py        reads data/early-warning/*.json from the working tree
│   │   └── supabase_ro.py     GET-only PostgREST client; refuses secret keys
│   ├── engines/
│   │   ├── base.py            common interface: detect(), version(), run()
│   │   ├── rscript.py  stata.py  spss.py  arcgis.py
│   │   ├── neo4j_http.py      Neo4j Query API over HTTP (no driver needed)
│   │   └── gephi.py           GEXF export for Gephi (via networkx)
│   └── experiments/
│       ├── exp001_cross_engine_logit.py
│       └── exp002_snapshot_scoring.py
├── scripts/                   engine-side scripts (R, .do, SPSS syntax, arcpy)
├── tests/                     pytest: unit tests + one integration test per engine
└── workspace/                 (NOT committed)
    ├── datasets/<dataset_id>/   frozen experimental datasets + manifest
    ├── runs/<run_id>/           every run: inputs, engine logs, outputs, manifest.json
    └── logs/                    lab-wide log
```

**Separation of datasets, outputs and model versions (requirement 7).** A dataset is frozen once written, identified by `<name>-<sha256 prefix>`, and never overwritten. Each run gets a unique `run_id` folder. Lab model versions use a separate namespace, `lab-…`, so they can never be confused with production `ew-…` versions.

## 4. Data flow of one run

1. **Acquire.** `sources.snapshot` reads the committed public snapshot (offline, reproducible to a Git commit). `sources.supabase_ro` optionally reads the same tables live.
2. **Validate.** `validation` checks columns, types, ISO3 codes, probability ranges and date logic. A failure stops the run and is logged; nothing downstream runs on invalid data.
3. **Freeze.** The prepared dataset is written once to `workspace/datasets/` with its checksum.
4. **Compute.** The orchestrator writes engine-specific input files (CSV), launches each engine as a subprocess with a timeout, and captures its log.
5. **Collect and compare.** Outputs are parsed back into Python and compared (e.g. coefficients across engines, scores across models).
6. **Record.** `manifest.json` and a human-readable `REPORT.md` are written in the run folder.
7. **Export (optional).** Files for manual tools (GEXF, CSV, KML) are written into the run folder.

## 5. Security design

| Threat | Control |
|---|---|
| Lab writes to production | The Supabase client sends only `GET` requests and uses the **publishable key**. Version 2's own migration revokes insert/update/delete from the `anon` and `authenticated` roles on all `ew_*` tables, so even a bug cannot write. The client refuses to start if given a key starting `sb_secret_` or a JWT whose role is `service_role`. A test checks this. |
| Secret leaks to Git | `lab/.env`, `lab/config.toml` and `lab/workspace/` are git-ignored. The existing repository secret test pattern is extended to `lab/`. The lab never needs the secret key, so it is never on the laptop. |
| Personal data | The lab reads only published, non-personal `ew_*` tables. It does not read the private research tables (they require Med's sign-in and are not touched). |
| Licence breach | Refinitiv is excluded in code: there is no adapter, and the config rejects an `[refinitiv]` section until enabled deliberately after the Library confirms. Engine outputs stay local in `workspace/`. Nothing is uploaded. |
| Neo4j exposure | Local database only (`localhost`), password kept in `lab/.env`, never in code or chat. |
| Runaway or hung engine | Every engine call has a timeout, its own working folder and captured output; failures are logged and the run continues with the remaining engines where safe. |
| Untrusted inputs | Engine scripts are generated from fixed templates with validated parameters; no free text from data is executed. |

## 6. Provenance manifest (every output)

```json
{
  "run_id": "2026-12-15T21-03-11Z-exp001-ab12cd",
  "status": "experimental",
  "sources": [{"dataset": "ucdp-ged via V2 snapshot history.json", "path": "...", "sha256": "...", "git_commit": "772c23c"}],
  "collection_date": "2026-12-15 (snapshot generated_at)",
  "processing": "Country-month panel from history.json; target = any state-based event next month; ...",
  "software": {"python": "3.13.9", "statsmodels": "0.14.5", "R": "4.4.2", "Stata": "19.5 BE", "SPSS": "31.0.0.0"},
  "lab_model_version": "lab-logit-xeng-0.1.0",
  "geographic_scope": "Countries in the V2 universe (n = ...)",
  "assumptions": ["..."],
  "confidence_and_limitations": ["..."]
}
```

## 7. Quality control

| Requirement | How the lab meets it |
|---|---|
| Reproducible pipelines | Frozen datasets with checksums, Git commit recorded, fixed seeds, one command per experiment. |
| Automated data validation | `validation.py` rules run before every experiment; failing rows are reported, not silently dropped. |
| Statistical testing | The same model is estimated in Python, R, Stata and SPSS; coefficients must agree within a stated tolerance. Disagreement is a finding, not an error to hide. |
| Forecast calibration | Reliability tables and Murphy decomposition (reliability, resolution, uncertainty) on any probability set. |
| Historical out-of-sample evaluation | Uses V2's rolling-origin backtests and, once merged, the exported 90-day backtest predictions. Re-computed independently, not copied. |
| Prospective scoring | Live forecasts are scored only when their window has closed and V2 has recorded the outcome. Today all live forecasts are still `pending`, so this produces "nothing to score yet" rather than a number. |
| Independent model comparison | Lab models (e.g. simple logit, persistence) are compared against V2 on identical rows. |
| Error logging and recovery | Structured run log per run; engine failures captured with stderr; a failed engine does not corrupt other outputs; reruns create new run folders. |

## 8. Integration plan per application

| App | Role in lab | First increment (this branch) | Later |
|---|---|---|---|
| Python (Anaconda 3.13 base) | Orchestration, scoring, reference models | Yes | Dedicated `geolab` conda env (needs approval) |
| R 4.4.2 | Independent re-estimation (`glm`) | Yes, base R only | `scoringRules`, `fixest` (needs approval) |
| Stata 19.5 BE | Independent re-estimation (`logit`) | Yes, batch mode | — |
| SPSS 31 | Independent re-estimation (`LOGISTIC REGRESSION`) | Yes, via bundled Python | — |
| ArcGIS Pro 3.7 | Geospatial: event points, hot spots | Yes: event layer in a file geodatabase + hot spot analysis | Maps for reports |
| Neo4j | Actor network (UCDP sides and dyads) | Adapter + loader written; test runs once Med starts a local database | Graph queries on actors |
| Gephi | Visual network analysis | GEXF export (manual open in Gephi) | Gephi Toolkit (Java) if worth it |
| QGIS, NVivo, Power BI, Google Earth, VOSviewer, Mendeley | Manual tools | Not in this increment | File exports where useful |
| Refinitiv | — | **Excluded** until licence confirmed | — |

## 9. Software that would need Med's approval (not installed)

| Item | Why | Size/risk |
|---|---|---|
| Dedicated conda env `geolab` (Python 3.12) with V2's pinned packages + `pytest` | Run lab code on the same versions as V2; avoid touching Anaconda base | ~1–2 GB, reversible (`conda env remove`) |
| `neo4j` Python driver (optional) | Faster bulk loading than HTTP | Small, pip |
| R packages `scoringRules`, `verification` (optional) | Third independent implementation of scoring rules | Small, CRAN |
| Neo4j local database instance | Created inside Neo4j Desktop by Med | Uses Desktop's bundled DBMS |

The first increment runs on **Anaconda base as it is**, without installing anything.
