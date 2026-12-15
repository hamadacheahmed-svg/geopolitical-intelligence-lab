# Installing and configuring the lab from scratch

**Phase 5, deliverable 3** · 15 December 2026

Use this guide to rebuild the lab on a new or reset Windows laptop with University of Sussex AppsAnywhere. It takes about an hour, mostly waiting for downloads. Nothing here changes Version 2, the database or the website.

## Before you start

You need:
- a University of Sussex account, signed in to **AppsAnywhere**;
- **GitHub Desktop**, signed in to your GitHub account;
- the Supabase **publishable** key (`sb_publishable_…`). You can find it in the Supabase dashboard under Project Settings → API Keys. **Never use the `sb_secret_` key.**

## Step 1: launch each university application once

AppsAnywhere streams applications. Their files only appear on disk after the first launch, and the lab cannot find an application that has never been launched. In AppsAnywhere, click **Launch** on each of the following, wait until it opens, then close it:

1. Anaconda (Anaconda Prompt)
2. R 4.4.2
3. Stata 19 (StataNow BE)
4. IBM SPSS Statistics 31
5. ArcGIS Pro 3.7 (sign in with your university account the first time)
6. Neo4j Desktop, optional
7. Gephi and Google Earth Pro, optional

Launching an application in AppsAnywhere does not prove it works (Phase 1). Step 6 below checks each one properly.

## Step 2: get the code

In GitHub Desktop, choose **File → Clone repository** and pick `geopolitical-intelligence-lab`. Keep the default folder, `Documents\GitHub\geopolitical-intelligence-lab`. Make sure the current branch is **main**.

## Step 3: create the Python environment

Open **Anaconda Prompt** from the Start menu and run these one at a time:

```
cd %USERPROFILE%\Documents\GitHub\geopolitical-intelligence-lab\lab
conda env create -f environment.yml --prefix %USERPROFILE%\.conda\envs\geolab
conda activate %USERPROFILE%\.conda\envs\geolab
```

This takes 5–15 minutes and installs about 1–2 GB. To remove it later: `conda env remove --prefix %USERPROFILE%\.conda\envs\geolab`.

If Anaconda says **"Access is denied"**, close the window and open Anaconda Prompt again. AppsAnywhere sometimes refuses a second launch in quick succession, and a retry fixes it.

## Step 4: install the two R packages

In the same Anaconda Prompt, run:

```
"C:\Program Files\R\R-4.4.2\bin\Rscript.exe" -e "lib <- Sys.getenv('R_LIBS_USER'); dir.create(lib, recursive = TRUE, showWarnings = FALSE); install.packages(c('verification', 'scoringRules'), lib = lib, repos = 'https://cran.ma.imperial.ac.uk')"
```

This uses the Imperial College mirror, because the default CRAN mirror failed several times during setup.

## Step 5: settings and the private `.env` file

1. **Settings.** `lab\config.example.toml` already holds the paths found on this laptop. If an application lives somewhere else, copy the file to `lab\config.toml` and edit the copy.
2. **Private values.** Create a text file `lab\.env`, for example in Notepad. Save it with "All files" selected, so it does not end in `.txt`. It should contain:
   ```
   SUPABASE_URL=https://<your-project>.supabase.co
   SUPABASE_PUBLISHABLE_KEY=sb_publishable_...
   ```
3. **Neo4j (optional).** In Neo4j Desktop, click **Create instance**, name it `geolab`, choose a password, click **Create** and then **Start**. Add this line to `lab\.env`:
   ```
   NEO4J_PASSWORD=<that password>
   ```

`lab\.env`, `lab\config.toml` and `lab\workspace\` are never uploaded to GitHub. Never paste the password or the keys into a chat, an email or code.

## Step 6: check everything

```
python -m geolab doctor
python -m pytest
python -m pytest --engines
```

- `doctor` lists each application and data source with **OK** or the reason it failed.
- `pytest` runs about 45 fast tests. `--engines` also launches each application once and takes about 5 minutes.

If something fails:

| Message | Fix |
|---|---|
| `… not found (launch it once from AppsAnywhere?)` | Do step 1 for that application, or correct its path in `config.toml` |
| `Neo4j is not running` | Open Neo4j Desktop and click **Start** on the instance |
| `Neo4j rejected the password` | Correct `NEO4J_PASSWORD` in `lab\.env` |
| `set SUPABASE_URL and SUPABASE_PUBLISHABLE_KEY` | Step 5.2 |
| The lab refuses the key | You pasted the secret key. Use the publishable one. |

## Step 7: first full run

```
python -m geolab qc
```

This runs the full quality-control cycle. It takes about 4 minutes, or longer when Stata starts slowly. It ends with `QC summary: …\workspace\qc\<time>.md`, where every line should say `ok`.

## Step 8: weekly automation on GitHub (already set up)

These steps are needed only on a new repository. The current one is already done.

1. In the repository on github.com, go to **Settings → Secrets and variables → Actions → New repository secret**. Name it `LAB_SUPABASE_PUBLISHABLE_KEY` and paste the publishable key as its value.
2. Make sure `.github/workflows/lab-qc.yml` is on `main`.
3. Test it: on GitHub, go to **Actions → Lab quality control (weekly) → Run workflow**.

## Uninstalling

The lab is fully removable without affecting Version 2:
- delete `lab\workspace\` (your local results);
- remove the conda environment (step 3);
- in Neo4j Desktop, delete the `geolab` instance.
