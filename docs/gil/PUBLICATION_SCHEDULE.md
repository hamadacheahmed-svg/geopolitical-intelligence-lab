# Publication and briefing schedule (proposal for approval)

GIL is run by one person. The schedule is set to what can be done well every time, not to what
looks busy. Data drive the cadence: UCDP Candidate data arrive monthly, so GIL's forecasts
change monthly, even though the pipeline runs weekly.

| Output | Type | When | What triggers it | Who |
|---|---|---|---|---|
| Source health and snapshot checks | Automatic, not published | Daily at 06:40 UTC, and after every pipeline run | Schedule | Automatic. A failure e-mails the owner. |
| Forecast update | Automatic, on the site | Weekly, Monday at 05:17 UTC | Schedule. New numbers appear only when UCDP releases a new month. | Automatic |
| **Monthly early-warning report** (GIL-EWR) | Early-warning report | Within 7 days of a new UCDP Candidate month (about mid-month) | A new data cutoff. `python -m ewlab brief` writes the draft. | Draft is automatic. The analyst writes the judgements, then publishes. |
| **Quarterly track-record review** (GIL-FA) | Forecasting analysis | February, May, August, November | Forecast windows that have closed and been scored | Analyst, using `python -m ewlab validation` |
| Country or thematic assessment | Country risk assessment or Thematic research | At most one a month, when an event justifies it | Editorial choice | Analyst |
| Corrections | Dated line on the page | Within 2 working days of a confirmed error | Report received | Analyst |

## Rules

- Nothing is published automatically. A generated draft contains `[ANALYST: ...]` markers, and
  the site build refuses to publish a file that still has one.
- A missed month is stated on the next report ("no report was published for X because ..."),
  not hidden.
- The first track-record review is due in February 2027. It will be the first to include scored
  live forecasts: the first 90-day windows close on 31 January 2027, and their outcome can be
  scored once UCDP publishes the January data.

## Calendar for the next three months

| Date (approx.) | Output |
|---|---|
| As soon as approved | GIL-EWR-2026-001, data to 31 October 2026 (draft ready) |
| Mid-to-late December 2026 | GIL-EWR for data to 30 November 2026, if UCDP releases 26.0.11 |
| Mid-January 2027 | GIL-EWR for data to 31 December 2026 |
| February 2027 | GIL-FA-2027-001, first scored live forecasts |
