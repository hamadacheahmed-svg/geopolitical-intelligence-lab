# Risk domains: architecture for the five categories

GIL covers five risk categories (domains):

1. Armed conflict
2. Political violence
3. Regime instability
4. Economic disruption
5. Elections and backsliding

They are defined twice, and a test keeps the two in step:

- `pipeline/ewlab/domains.py` is the registry the pipeline uses. It holds each domain, its sources, and the forecast **targets** in it.
- `web/lib/gil/coverage.ts` holds the reader-facing descriptions on /coverage.

The test `test_domain_ids_match_the_website` fails if the two disagree on ids or status.

## Status ladder

A domain or target moves up one step at a time. Each step is a separate decision.

| Step | Meaning | Needs |
|---|---|---|
| idea | Described, no data | Nothing |
| candidate | Data collected automatically; target defined | A source with its licence checked, plus quality checks |
| validated (lab) | Pre-registered backtest passed | A protocol written before the run, as for EXP006 and EXP008 |
| production | Forecasts and alerts on the public site | Med's explicit approval, and a new model version |

Only `production` targets are forecast by `ewlab run`. A test makes sure that today this is
`ucdp-ged-sb-any` (armed conflict) alone.

## Where each domain stands

| Domain | Status | Next concrete step |
|---|---|---|
| Armed conflict | Live (ew-cm-sb-1.0.0) | Decide on 1.1.0 (180-day correction) |
| Political violence | Partial | Two candidate targets are already defined from data GIL collects: UCDP non-state (`ucdp-ged-ns-any`) and one-sided violence (`ucdp-ged-os-any`). Next is a lab protocol and backtest, as for EXP006. |
| Regime instability | Planned | Choose a coup dataset (Powell and Thyne, or the Cline Center), check its licence, add it as a source |
| Economic disruption | Planned | Define a checkable outcome first (for example IMF programme requests or sovereign default) |
| Elections and backsliding | Planned | V-Dem episodes (ERT) as the outcome. Annual data, so the horizon is a year, not months. |

Political violence is the obvious next domain. Its data are already in every run. The panel's
outcome function (`panel.forward_any`) builds a target from any monthly count column, so a new
UCDP-based target needs no new model code, only its own validation.
