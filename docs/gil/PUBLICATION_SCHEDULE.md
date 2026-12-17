# Publication schedule

The editor decided the schedule on 17 December 2026. Every publication is reviewed by a person
before release, and nothing with an incomplete judgement is published automatically.

| Output | Type on the site | Cadence | Draft prepared by | Reference |
|---|---|---|---|---|
| Weekly geopolitical intelligence briefing | Intelligence briefing | Every week | Automatically, Mondays 08:30 UTC | GIL-WIB-YYYY-Wnn |
| Monthly global risk assessment | Global risk assessment | Monthly, one per new UCDP data month | Automatically, the first Monday after new data arrive | GIL-GRA-YYYY-nnn |
| Monthly forecasting performance report | Forecasting performance report | Monthly | Automatically, the first Monday of the month | GIL-FPR-YYYY-MM |
| Country risk assessment | Country risk assessment | When significant developments justify one | On demand (see below) | GIL-CRA-YYYY-nnn |
| Special report | Special report | For major geopolitical crises | On demand (see below) | GIL-SR-YYYY-nnn |
| Corrections | Dated line on the page | Within 2 working days of a confirmed error | The analyst | – |

## How a draft becomes a publication

1. **Drafted.**
   - The *Publication drafts* workflow writes drafts from GIL's public data. It runs on Mondays, or by hand from GitHub: Actions › Publication drafts › Run workflow, choosing the type and country codes.
   - It puts the drafts on a new `drafts/...` branch and opens a draft pull request for review. If GitHub does not allow the workflow to open pull requests, it opens an issue with a link instead.
   - It never changes the main branch or the live site.
2. **Written.**
   - A draft holds only facts read from GIL's data, each labelled: verified, preliminary, machine-coded, or model forecast.
   - Every judgement is an `[ANALYST: ...]` marker for the analyst to replace.
   - The analyst checks the figures, writes the judgements with likelihood and confidence, and adds sources.
3. **Published.**
   - The analyst sets `status: published`, and the pull request is merged.
   - The site build refuses to publish a file that still contains an `[ANALYST: ...]` marker.
   - Until then, drafts appear only on preview builds, never on the live site.
4. **Not needed?** Delete the draft from the branch, or close the pull request. A draft that is already waiting for review is not offered again.

The same drafts can be made locally with `python -m ewlab brief weekly|monthly|performance|country|special`, run from the `pipeline/` folder.

## Rules

- No automatic publication, ever.
- A missed weekly or monthly report is stated in the next one, not hidden.
- Live forecast scores first appear in the performance report after 31 January 2027, when the first 90-day windows close and UCDP data for them are published. Until then the report covers the backtest and says plainly that no live forecast has been scored.
- Country risk assessments and special reports cover all five risk categories in their text. GIL's quantitative data currently cover armed conflict only, and the drafts say so.

## Drafts ready now

| Draft | File |
|---|---|
| Global risk assessment, data to 31 October 2026 (GIL-GRA-2026-001) | `web/content/publications/gil-gra-2026-10-global-risk-assessment.md` |
| Weekly intelligence briefing, week 51 of 2026 (GIL-WIB-2026-W51) | `web/content/publications/gil-wib-2026-w51-weekly-briefing.md` |
| Forecasting performance report, December 2026 (GIL-FPR-2026-12) | `web/content/publications/gil-fpr-2026-12-forecasting-performance.md` |
