# Installing and running Version 2.0

No programming is needed. You will click through four websites: GitHub, Supabase, Vercel and your own site. Allow about 30 minutes.

## What runs where

```
GitHub Actions (weekly, free)                Supabase (database)             Vercel (website)
  pipeline/ downloads public data  ──writes──▶  ew_ tables: public read,   ◀──reads── /api/v1/forecasts
  trains and validates the model                no public write                        /api/v1/sources
  commits data/early-warning/*.json  ───────────────────────────────────────────────▶ /lab  (Research OS +
                                                                                             Early Warning Centre)
```

* The secret database key lives **only** in GitHub's encrypted secrets, used by the pipeline.
* The website uses only the publishable key, which can read but never write these tables.
* Your own research records in the Research OS stay in your browser, as in Version 1.

## Step 1. Merge in the right order

1. Merge **PR 2** (sign-in and private tables) first, if you have not already.
2. Then merge the **Version 2.0** pull request. GitHub retargets it to `main` automatically after PR 2 merges.

## Step 2. Create the database tables (Supabase)

1. Open supabase.com and your project **geopolitical-intelligence-lab**.
2. Left menu: **SQL Editor** > **New query**.
3. If you have not run it yet: open `supabase/migrations/20261213000000_initial_schema.sql` on GitHub, click **Raw**, select all, copy, paste into the editor, click **Run**. Wait for "Success".
4. New query again. Do the same with `supabase/migrations/20261214000000_early_warning.sql`.
   Then once more with `supabase/migrations/20261215000000_early_warning_service_role_grants.sql`, which lets the pipeline write these tables, and then with `supabase/migrations/20261215000100_ew_indicators_year_from_1789.sql`.
5. Check: left menu **Table Editor**. You should see 14 tables whose names start with `ew_`.

If step 4 reports that PostGIS is missing, open **Database > Extensions**, switch on **postgis**, and run step 4 again in a new query. (Supabase normally allows it, and the file switches it on itself.)

## Step 3. Give the pipeline its keys (GitHub)

1. Supabase: **Project Settings** (gear) > **API Keys**. Under **Secret keys**, create a key if there is none, then click **Reveal** and copy it. It starts with `sb_secret_`.
2. GitHub: your repository > **Settings** > **Secrets and variables** > **Actions** > **New repository secret**.
3. Add two secrets:
   * Name `SUPABASE_URL`, value `https://ecctvimxaioqfzyusacx.supabase.co`
   * Name `SUPABASE_SECRET_KEY`, value the `sb_secret_...` key you copied.
4. Optional, only if your ACLED account includes API access: `ACLED_EMAIL` and `ACLED_PASSWORD`.

Never put the secret key anywhere else: not in Vercel, not in a file, not in a chat.

## Step 4. Run the pipeline once

1. GitHub: **Actions** tab > **Early-warning pipeline** (left) > **Run workflow** > **Run workflow**.
2. A full run takes roughly 20–40 minutes. A green tick means it finished. It then runs by itself every Monday at 05:17 UK time in winter (06:17 in summer).
3. Each run commits the updated public snapshot to `data/early-warning/`, which makes Vercel redeploy the site.

## Step 5. Vercel

Nothing new to add. Check one setting: Vercel project > **Settings** > **Build and Deployment** > Root Directory `web`, and **Include files outside the root directory in the Build Step** switched **on** (it is on by default). The build copies the Research OS from the repository root into the site.

## Step 6. Open it

* Research OS with the Early Warning Centre: `https://YOUR-SITE.vercel.app/lab` (use the address under **Domains** on the Vercel project's Overview page).
* Public data API: `https://YOUR-SITE.vercel.app/api/v1/forecasts?horizon=90` and `/api/v1/sources`.

## Environment variables

| Name | Where | Secret? | Purpose |
|---|---|---|---|
| `NEXT_PUBLIC_SUPABASE_URL` | Vercel | No | Website reads the database |
| `NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY` | Vercel | No (public by design) | Website reads the database |
| `SUPABASE_URL` | GitHub secret | No | Pipeline writes the database |
| `SUPABASE_SECRET_KEY` | GitHub secret | **Yes** | Pipeline writes the database |
| `ACLED_EMAIL`, `ACLED_PASSWORD` | GitHub secrets | **Yes** | ACLED connector (optional) |
| `VDEM_CSV_PATH` | GitHub (advanced) | No | Use the official V-Dem file (optional) |

The template is `.env.example` at the repository root.

## Backups

* **Forecast history** (the part that cannot be recreated, because each forecast must be stored when it is made) is kept in Git: `data/early-warning/archive/`. Every run adds or updates one file per month. GitHub keeps every version.
* **Everything else in the `ew_` tables** can be rebuilt by running the pipeline again.
* **A full database copy**, when you want one: Supabase dashboard > **Database** > **Backups** shows the daily backups that your plan includes (the Free plan's are not downloadable). For a file you keep yourself, a developer can run `supabase db dump --data-only -f backup.sql` with the Supabase command-line tool and your database password. Keep such files out of the repository.
* **Your Research OS records:** **Data and backup** > Download a full backup, as in Version 1.

## Running it on your own computer (optional)

* Research OS: in the repository folder, run `python -m http.server 8000`, then open http://localhost:8000 and choose **Early Warning Centre**.
* Pipeline: in `pipeline/`, run `pip install -r requirements.txt`, then `python -m pytest -q` (tests) and `python -m ewlab run` (real data; needs internet). Without Supabase keys it writes only the snapshot.
