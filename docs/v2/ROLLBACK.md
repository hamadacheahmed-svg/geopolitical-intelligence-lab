# Version 1 preservation and rollback

## What Version 2.0 changed in Version 1's files

Version 2.0 adds files and touches only three lines of existing Version 1 code:

| File | Change |
|---|---|
| `index.html` | one added line: `<script src="js/early-warning.js">` |
| `js/app.js` | one added navigation entry: Early Warning Centre |
| `js/modules-c.js` | one added line in the Feature status list |
| `js/early-warning.js` | **new** |

Nothing in Version 1's storage changed: the same browser storage key, the same record collections, the same backup format. Existing records and backups keep working.

## The original Version 1 is preserved

* Branch **`v1-preserved`** points at the first commit, the Version 1 app exactly as first published. Do not delete or change this branch. GitHub: **Code** > branch menu > `v1-preserved` > **Code** > **Download ZIP**.
* `research-os-v1.zip` in the project files is the same app.
* The Claude artifact "Geopolitical Intelligence Lab" is unaffected by anything in this repository.

## Rollback options, from lightest to strongest

1. **The website shows a bad version:** Vercel project > **Deployments** > pick the last good deployment > **⋯** > **Promote to Production** (Instant Rollback). Takes seconds; nothing in Git changes.
2. **Bad forecasts were published:** GitHub > **Actions** > disable the "Early-warning pipeline" workflow (**⋯** > Disable workflow). Then revert the snapshot commit on GitHub (open the commit > **⋯** > Revert, or ask for help) so the previous snapshot returns.
3. **Remove Version 2.0 entirely:** on GitHub, open the merged Version 2.0 pull request and click **Revert**. That creates a new pull request that undoes it; merge it. History is kept, nothing is lost, and you can re-apply it later.
4. **Remove the database tables:** only if you are sure. In Supabase SQL Editor, `drop table` each `ew_` table (and the two `ew_` views). The private research tables are separate and untouched.

## Running Version 1 alone

Download the `v1-preserved` ZIP, unzip, and run `python -m http.server 8000` in that folder, then open http://localhost:8000.
