# Local analytical lab (Version 3)

A research laboratory on your laptop that **reads** Version 2's forecasts and tests them independently with Python, R, Stata, SPSS, ArcGIS Pro, Neo4j and Gephi. It never writes to Supabase or to the Monday pipeline. Design: [`docs/integration/PHASE_2_ARCHITECTURE.md`](../docs/integration/PHASE_2_ARCHITECTURE.md).

## One-time setup

1. **Settings.** The lab works with `config.example.toml` as it is. To change a path, copy it to `config.toml` and edit the copy.
2. **Supabase (read-only).** Create a file `lab/.env` containing:
   ```
   SUPABASE_URL=https://<your-project>.supabase.co
   SUPABASE_PUBLISHABLE_KEY=sb_publishable_...
   ```
   Only the *publishable* key. The lab refuses the secret key on purpose.
3. **Neo4j (optional).** In Neo4j Desktop: click **Create instance**, choose a name such as `geolab`, type a password, click **Create**, then **Start**. Add the line `NEO4J_PASSWORD=<that password>` to `lab/.env`. Never paste the password into chat or code.

`lab/.env`, `lab/config.toml` and `lab/workspace/` are never uploaded to GitHub.

4. **Python environment** (done on 15 December 2026): `conda env create -f environment.yml --prefix %USERPROFILE%\.conda\envs\geolab`. It matches Version 2's package versions. Remove with `conda env remove --prefix %USERPROFILE%\.conda\envs\geolab`.
5. **R packages** (done): `scoringRules` and `verification`, in your personal R library (`%LOCALAPPDATA%\R\win-library\4.4`).

## Everyday commands

Open **Anaconda Prompt** (Start menu > Anaconda (anaconda3) > Anaconda Prompt), then:

```
conda activate %USERPROFILE%\.conda\envs\geolab
cd %USERPROFILE%\Documents\GitHub\geopolitical-intelligence-lab\lab
python -m geolab doctor          # checks every application and data source
python -m geolab run exp001      # same regression in Python, R, Stata and SPSS: do they agree?
python -m geolab run exp002      # independent evaluation of V2's forecasts
python -m geolab run exp003      # ArcGIS Pro hot spots + a KML file for Google Earth Pro
python -m geolab run exp004      # actor network: GEXF for Gephi, and Neo4j if running
python -m geolab qc              # WEEKLY: full quality-control cycle (about 4 minutes)
python -m geolab run exp005      # quality-control scorecard: tests, calibration, release gate
python -m geolab reproduce <run id>  # re-run a result from its archived inputs and compare
python -m geolab runs            # list registered runs
python -m geolab verify all      # re-check every run against its manifest (detects edited outputs)
python -m geolab bundle <run id> # zip a run + inputs + CITATION.txt for academic evidence
python -m geolab sources         # upstream datasets, versions, licences, citations
python -m geolab archive-forecasts  # weekly: read-only copy of V2 forecasts + check history was not rewritten
python -m pytest                 # fast tests
python -m pytest --engines       # also launches each application once
```

## Where results go

Each run creates `lab/workspace/runs/<run id>/` with:

- `REPORT.md` — the readable summary,
- `manifest.json` — sources, collection date, processing, software versions, geographic scope, assumptions, confidence and limitations,
- the engines' own logs and output files.

Every result starts as **experimental**. "Validated" in EXP001 means only that four statistical packages gave the same numbers; it is not a statement about forecast accuracy. No lab output is a confirmed prediction.

## Not included on purpose

- **Refinitiv/LSEG**: disabled until the University Library confirms the licence. Adding a `[refinitiv]` section to the config stops the lab.
- Anything that writes to Supabase, the public site or the Monday workflow.
