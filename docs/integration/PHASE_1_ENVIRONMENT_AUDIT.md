# Phase 1: Software environment audit

**Status:** for review. No integration has been built. Nothing was installed, configured or changed on the laptop, in Supabase or on `main`.
**Audit date:** 15 December 2026
**Machine:** Windows 11 Pro (build 26300), Intel i7-1165G7, 15.7 GB RAM, 318 GB free on C:, not domain-joined (personal laptop).
**Repository state audited:** `origin/main` at `772c23c` (Version 2: `pipeline/ewlab`, Supabase migrations, weekly GitHub Actions workflow). The local `main` checkout was 24 commits behind `origin/main`; this branch starts from `origin/main`.

## How each finding was checked

| Label | Meaning |
|---|---|
| **Verified (ran)** | I ran the program or its interpreter from a script and it produced output, including a licence check where one exists. |
| **Verified (files)** | The executable exists and I read its version from the file, but I did not run it (GUI-only programs). |
| **Not present** | Not found on the machine. |
| **Unverified** | Cannot be confirmed without Med launching or signing in to the application. |

All the commercial applications are delivered through AppsAnywhere 2.7.0 with Cloudpaging Player 9.6.4. Their files appear under `C:\Program Files\...`, but none is on the system `PATH`, so every automation module will need explicit paths (kept in a local, untracked config file).

## 1. Compatibility matrix

| Application | Version found | Status | Scriptable interface | Automation class | Licence and off-campus notes |
|---|---|---|---|---|---|
| **Python (system)** | 3.14.4 (default on PATH); launcher also lists 3.11, 3.12 | Verified (ran) | Full | **Automatable** | Open source. Version 2 is pinned and tested on Python 3.12–3.13, so 3.14 should **not** be used for the lab tier. |
| **Anaconda3** | conda 26.1.1, Python 3.13.9 (`C:\ProgramData\anaconda3`); Miniconda Python 3.12 with `jupyter_env` | Verified (ran) | `conda.exe`, Python | **Automatable** | Sussex lists Anaconda as open source and installable on your own computer ([ITS](https://www.sussex.ac.uk/its/services/software/list?filter=all&id=392)). Not on PATH. Best base for a dedicated lab environment. |
| **JupyterLab Desktop** | 4.2.5 (`C:\JupyterLab`) | Verified (files) | Notebooks run headless via `jupyter nbconvert`/`papermill` from a conda env, not via the desktop app | Automatable (via conda), app itself manual | Open source. |
| **R / RStudio** | R 4.4.2 and 4.4.1; RStudio 2024.12.1 | Verified (ran `Rscript`) | `Rscript.exe` | **Automatable** | Open source; Sussex also offers RStudio Server on campus ([ITS](https://www.sussex.ac.uk/its/services/software/list?filter=all&id=174)). Only 30 base packages installed: none of tidyverse, fixest, scoringRules, sf, igraph, haven, testthat, renv. |
| **Java** | Amazon Corretto OpenJDK 24 | Verified (ran) | `java.exe` | Automatable | `JAVA_HOME` is not set. Gephi and VOSviewer ship their own Java runtimes. |
| **SPSS Statistics** | 31.0 (build 117) | **Verified (ran)**: headless syntax run through SPSS's bundled Python (`import spss`) | Python 3.13 `spss` module, R plug-in, syntax files | **Automatable** | Licence valid to 01-Aug-2027 (single user). Sussex: limited-purpose licence for teaching, study and certain academic research, home use allowed under the same terms ([ITS](https://www.sussex.ac.uk/its/services/software/list?filter=all&id=1)). SPSS's Python has no pandas/numpy, so exchange data as CSV/`.sav`. |
| **StataNow BE** | 19.5 (Basic Edition) | **Verified (ran)**: `StataBE-64.exe /e do file.do` produced a log | Batch mode; `pystata` folder present in `utilities` | **Automatable** | University 100-user concurrent network licence, expires 21 May 2027 (from Stata's own log; Sussex: [ITS](https://www.sussex.ac.uk/its/services/software/list?filter=all&id=51)). A network licence needs a connection to the licence server; off-campus behaviour not tested. **BE limits: 2,048 variables, 1 core.** |
| **ArcGIS Pro** | 3.7 (`arcgispro-py3`, Python 3.13.13, `arcgis` 2.4.3) | **Verified (ran)**: `import arcpy`, `ProductInfo()` = ArcInfo (Advanced), Spatial Analyst available | `arcpy` via ArcGIS's own Python | **Automatable** | Sussex site licence for Pro Advanced, office or home use, overseas permitted; **paid-for research prohibited** ([ITS](https://www.sussex.ac.uk/its/services/software/list?filter=all&id=569)). Licence was available tonight; if it is a named-user licence it may need periodic sign-in. |
| **QGIS Desktop** | — | **Not present** | (`qgis_process` CLI and PyQGIS would be automatable once installed) | Automatable in principle | Open source ([ITS](https://www.sussex.ac.uk/its/services/software/list?filter=all&id=848)). It is in AppsAnywhere but has not been launched on this laptop, so nothing is on disk. |
| **Gephi** | 0.10.1 | Verified (files) | No CLI. Automation is through the separate Gephi Toolkit (Java library), not this desktop app | **Manual** (desktop); toolkit possible later | Open source; needs an OpenGL graphics card ([ITS](https://www.sussex.ac.uk/its/services/software/list?filter=all&id=656)). Python `networkx` can produce `.gexf` files that Gephi opens. |
| **Neo4j Desktop** | Desktop 2.3.2, with a cached DBMS `neo4j-enterprise-2026.10.2` that includes `cypher-shell` | Verified (files); app running, **no database running** (ports 7474/7687 closed) | Bolt protocol via the `neo4j` Python driver; `cypher-shell` | **Automatable once a local database is started** | Desktop bundles Enterprise Edition for local development; terms should be checked before any non-local use. Unverified: whether a project/database exists. |
| **NVivo** | 15.5 | Verified (files) | No public API or CLI | **Manual** | Sussex site licence (NVivo Pro) for university and personal computers; outside UK/Ireland up to three months; Collaboration Cloud and Transcription excluded ([ITS](https://www.sussex.ac.uk/its/services/software/list?filter=all&id=41)). Exchange via exported codebooks and coded-reference spreadsheets. |
| **Refinitiv / LSEG Workspace** | 1.26.718 (installed with `--vdi`) | Verified (files); **not signed in or running** | LSEG Data Library for Python, "desktop session" (Workspace must be running and signed in on the same machine) ([LSEG](https://developers.lseg.com/en/api-catalog/lseg-data-platform/lseg-data-library-for-python/quick-start)) | **Semi-automatable**: scripts work only while Med is signed in | Sussex's page gives no licence or off-campus detail ([ITS](https://www.sussex.ac.uk/its/services/software/list?filter=all&id=852)) and it is **not** on the home-use list. Other universities restrict use to academic, non-commercial purposes. Redistribution of LSEG data on a public site is very likely prohibited. **Must not feed the public site or Supabase until the terms are confirmed in writing.** |
| **Power BI Desktop** | 2.161.732 (Dec 2026) | Verified (files) | No supported CLI; reports read from files or databases | **Manual** (authoring) | Free desktop app. Publishing to the web service needs a Microsoft account with a licence; "Publish to web" would make data public. |
| **Google Earth Pro** | 7.3.7 | Verified (files) | No API; opens KML/KMZ files | **Manual** (viewer) | Free. Python can generate KML for it. |
| **VOSviewer** | 1.6.21 | Verified (files) | Documented command-line options in the manual (not tested) | Manual; possibly semi-automatable | Free for use; check the manual before relying on CLI. |
| **Mendeley Reference Manager** | 2.85.0 | Verified (files) | No local API. Elsevier's web API needs OAuth registration | **Manual** (export BibTeX/RIS) | Free with an Elsevier account. |
| **GitHub Desktop** | 4.0.0, bundled git 2.56.1 | **Verified (ran)** bundled git | `git.exe` inside the app folder | Automatable (git) | Git is not on PATH. Push from the command line failed for lack of stored credentials; pushing works from GitHub Desktop. |
| **Inkscape** | 1.3.2 | Verified (files) | `inkscape.com` CLI (export SVG→PDF/PNG) | **Automatable** | Open source (GPL). |
| **7-Zip** | 24.07 | Verified (files) | `7z.exe` CLI | **Automatable** | Open source. |

### Not on the list but relevant

- `node`/`npm` are not on PATH, so the Next.js web app cannot be built locally on this laptop yet (it builds in CI).
- No Supabase CLI, `psql` or Docker. Supabase access from the laptop would therefore be through Python over HTTPS only.

## 2. Python package coverage

| Package group | System Python 3.14 | Anaconda 3.13 | ArcGIS Pro 3.13 |
|---|---|---|---|
| numpy, pandas, scipy, scikit-learn | yes | yes (pandas 2.3.3) | no scikit-learn |
| statsmodels, seaborn, plotly | no | yes | partly |
| **xgboost, pyarrow, country_converter (V2 needs these)** | no | pyarrow only | no |
| networkx | no | yes | yes |
| geopandas, shapely, pyproj | no | no | `arcgis` instead |
| neo4j driver | no | no | no |
| lseg-data | no | no | no |
| pyreadstat (read .sav/.dta) | no | no | no |
| pytest | no | yes | yes |
| supabase / psycopg | no | no | no |

**Consequence:** none of the existing interpreters can run the Version 2 pipeline as pinned (`pandas==3.0.5`, `scikit-learn==1.10.0`, `xgboost==3.4.1`). Phase 2 should create one dedicated conda environment from `pipeline/requirements.txt` plus the lab extras, and leave the base environments alone. I have not done this.

## 3. Architectural finding that shapes Phase 2

The Monday forecast runs on **GitHub's Ubuntu servers**, not on this laptop. SPSS, Stata, ArcGIS Pro, NVivo and Refinitiv are licensed Windows desktop applications delivered to Med's account; they cannot run inside GitHub Actions and must not be copied there. So:

1. The production pipeline (GitHub Actions → Supabase → public snapshot) should stay exactly as it is.
2. The specialist applications belong in a separate **local lab tier** on this laptop that *reads* the published snapshot or Supabase (read-only), runs validation, geospatial and network analysis, and writes its outputs to a local `lab/outputs/` folder with full provenance.
3. Anything that should reach the public site goes back through a reviewed pull request, never written directly from a desktop tool.

## 4. Automation summary

- **Automatable from Python now:** Python/conda, R (`Rscript`), SPSS (bundled Python), Stata (batch mode), ArcGIS Pro (`arcpy`), git, Inkscape, 7-Zip.
- **Automatable after a small step by Med:** Neo4j (start a local database), Refinitiv (sign in; licence confirmation first), QGIS (launch once from AppsAnywhere).
- **Manual, fed by files Python prepares:** NVivo, Gephi, Power BI Desktop, Google Earth Pro, VOSviewer, Mendeley.

MCP: no application here ships an MCP server I could detect. Writing our own MCP wrappers would only help where Claude needs live interactive access (for example, querying Neo4j). For batch work, plain Python modules are simpler and more testable. This is a Phase 2 decision.

## 5. Licensing risks to settle before Phase 2

| Risk | Why it matters | Who can confirm |
|---|---|---|
| Refinitiv/LSEG redistribution | Publishing derived LSEG data on a public site may breach the licence | Sussex Library / Business School, or the LSEG account manager |
| Refinitiv off-campus use | Sussex's page is silent; the app is not on the home-use list | Sussex ITS |
| ArcGIS Pro "no paid-for research" | Relevant if the lab ever becomes funded or commercial work | Sussex ITS |
| SPSS "limited purpose" | Same limitation for funded or commercial work | Sussex ITS |
| Stata network licence off-campus | May need a campus connection or VPN; not tested off-campus | Test from home; Sussex ITS |
| AppsAnywhere generally | Sussex warns licence restrictions may stop some apps off-campus and some apps need an internet connection to run ([ITS guide](https://www.sussex.ac.uk/its/help/guide?id=285)) | Observe in use |

## 6. Steps Med needs to take to complete the audit

These are optional, but each closes one "unverified" row.

1. **QGIS:** open the AppsAnywhere portal at `appsanywhere.sussex.ac.uk`, sign in with your short Sussex username, search **QGIS Desktop**, click **Launch**, wait until QGIS opens, then close it.
2. **Neo4j:** in Neo4j Desktop (already open), click **Create instance** (or the existing one), give it a name and a password you keep private, click **Start**. Tell me only that it is running, never the password.
3. **Refinitiv/LSEG Workspace:** launch it from AppsAnywhere and sign in with your Sussex-provided account. Tell me whether it signs in successfully off-campus.
4. **Licence question:** ask the Library or Business School whether derived LSEG Workspace data (for example, a monthly index computed from it) may be shown on a public academic website. Until they say yes, the plan treats it as **local-only**.

## 7. Method and limitations

- Detection: PATH lookup, Windows uninstall registry, program folders, Start-menu shortcut targets, running services/processes, and file version metadata.
- Execution tests ran only harmless version, licence and package checks in a temporary folder. No database, no repository data and no network service was changed.
- Sussex licence information came from ITS web pages read on 15 December 2026; vendor terms were not read in full, and Sussex's own contracts were not available. Treat the licence column as a guide, not legal confirmation.
- Licence serial numbers and customer IDs seen during testing are deliberately omitted.
