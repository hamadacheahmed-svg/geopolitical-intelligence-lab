# Early-warning pipeline (`ewlab`)

Downloads public conflict, economic and political data, builds a country-month panel, validates
the forecasting model with rolling-origin backtests, makes 30/90/180-day forecasts, and publishes
them to Supabase and to the static snapshot in `../data/early-warning/`.

```
pip install -r requirements.txt
python -m pytest -q          # unit tests (synthetic data only, no internet)
python -m ewlab run          # full run (needs internet; Supabase keys optional)
python -m ewlab run --quick  # fewer bootstrap refits, no news collection
```

| Module | Role |
|---|---|
| `config.py` | Target, horizons, model version, source URLs, thresholds |
| `sources/` | One connector per source: download, validate, standardise, de-duplicate |
| `countries.py` | ISO3 standardisation (Gleditsch-Ward, FIPS, ISO numeric) |
| `panel.py` | Country-month panel, features and targets, with the leakage rules |
| `model.py` | Baselines, logistic regression, XGBoost, rolling-origin validation, metrics, forecasts |
| `publish.py` | Forecast records, archive, live scoring, alerts, JSON snapshot |
| `store.py` | Supabase upserts with the server-side secret key |
| `runlog.py` | Per-source status, counts and failures |
| `cli.py` | The `run` command |

Every run also writes `../data/early-warning/backtest-90d.csv`: each out-of-sample 90-day backtest forecast, for checking hits and misses in pandas or a spreadsheet.

Methodology: `../docs/v2/FORECASTING_METHODOLOGY.md`. Audit (15 December 2026): `../docs/v2/audit/README.md`. Sources: `../docs/v2/DATA_SOURCES.md`.
In GitHub Actions: `.github/workflows/early-warning-pipeline.yml` (weekly, or **Run workflow**).
