# Data sources (Version 2.0)

Every source is reached by a documented connector in `pipeline/ewlab/sources/`. Each run records, per source: status (success, partial, failed, needs credentials, skipped), source version, the provider's publication or last-update date, the run's ingestion time, rows received, valid, rejected and duplicates removed, coverage dates, URLs and SHA-256 checksums of downloaded files. The log is in `data/early-warning/sources.json`, the Supabase table `ew_ingestion_runs`, and the app's **Early Warning Centre > Data sources** tab.

Country identifiers are standardised to **ISO 3166-1 alpha-3** throughout (`pipeline/ewlab/countries.py`).

| Source | Access | Used for | Connector |
|---|---|---|---|
| UCDP GED + Candidate | Public download, no key | Target and conflict-history features; observed events | `ucdp.py` |
| World Bank WDI | Public API, no key | Country list; structural features | `worldbank.py` |
| V-Dem (via Our World in Data) | Public CSV, no key | Democracy features | `vdem.py` |
| GDELT 1.0 daily events + DOC 2.0 | Public, no key | Monitoring and news evidence only | `gdelt.py` |
| ACLED | **Needs your account** | Monitoring (country-month counts) | `acled.py` |
| VIEWS | Public API, no key | External benchmark | `views.py` |

## UCDP Georeferenced Event Dataset (GED)

* **What:** individual events of organised violence (state-based, non-state, one-sided) with at least one death, in conflicts that reached 25 battle-related deaths in a calendar year.
* **Route:** `https://ucdp.uu.se/downloads/ged/ged261-csv.zip` (final, global, 1989 to the end of the previous year) and the monthly Candidate files `https://ucdp.uu.se/downloads/candidateged/GEDEvent_v26_0_<month>.csv` for the current year. The UCDP API requires a token, so it is not used.
* **Validation:** required columns present; dates parse; `type_of_violence` in 1–3; deaths ≥ 0; coordinates in range; end date not before start date; Gleditsch-Ward state number maps to ISO3 (unmapped rows are counted as rejected).
* **Duplicates:** event `id` is unique. A Candidate event dated inside the final release's period is dropped; an id in several monthly files keeps its latest version.
* **Gaps:** if a Candidate month is missing, later months are not used, because a missing month would look like a month without violence. The run is then marked "partial".
* **Licence:** CC BY 4.0.
* **Cite:** Sundberg, R. and Melander, E. (2013) 'Introducing the UCDP Georeferenced Event Dataset', *Journal of Peace Research*, 50(4), pp. 523–532; Hegre, H., Croicu, M., Eck, K. and Högbladh, S. (2020) 'Introducing the UCDP Candidate Events Dataset', *Research & Politics*, 7(3); plus the annual release article that UCDP lists with each version.

## World Bank World Development Indicators

* **Route:** `https://api.worldbank.org/v2` (JSON). The country list removes aggregates (region id "NA").
* **Indicators:** `SP.POP.TOTL`, `NY.GDP.PCAP.KD`, `NY.GDP.MKTP.KD.ZG`, `SP.DYN.IMRT.IN`.
* **Validation:** ISO3 in the country universe, numeric year and value; duplicates on (country, year) removed. Publication date: the API's `lastupdated` field.
* **Licence:** CC BY 4.0. **Cite:** World Bank (2026) *World Development Indicators*. Washington, DC: World Bank. Available at: https://data.worldbank.org/ (Accessed: date of the run).

## V-Dem

* **Route:** Our World in Data's public CSVs `electoral-democracy-index` (v2x_polyarchy) and `liberal-democracy-index` (v2x_libdem), with their metadata for the update date.
* **Official file (optional):** V-Dem's own download asks for an e-mail address, so the pipeline cannot fetch it. Download the Country-Year Core CSV yourself and set `VDEM_CSV_PATH`; the pipeline then uses `v2x_polyarchy`, `v2x_libdem`, `v2x_clphy` and `v2x_corr` from it.
* **Validation:** ISO3 in universe; values within 0–1; duplicates removed.
* **Licence:** V-Dem CC BY-SA 4.0; OWID processing CC BY 4.0. **Cite:** Coppedge, M. et al. (2026) *V-Dem Country-Year Dataset v16*. Varieties of Democracy (V-Dem) Project; and Our World in Data as the processor. Check the exact citation in the V-Dem codebook.

## GDELT

* **Route:** daily event files `http://data.gdeltproject.org/events/YYYYMMDD.export.CSV.zip` (last 14 days by default) and the DOC 2.0 API for recent English-language articles about the 15 highest-risk countries.
* **Processing:** location `ActionGeo_CountryCode` (FIPS 10-4) mapped to ISO3 with a vendored table (`reference/fips_iso3.csv`); counts of all events, material-conflict events (QuadClass 4) and violent events (CAMEO roots 18–20); duplicates by event id removed.
* **Role:** monitoring and evidence only. GDELT is **not** a model feature: its volumes follow media attention and coding changes, and a consistent 25-year history would need thousands of files. News items are labelled "unverified", and only kept when the headline names the country. The DOC API often refuses requests from GitHub's servers (rate limits); the run then records which countries got no news and marks the step "partial".
* **Cite:** Leetaru, K. and Schrodt, P.A. (2013) 'GDELT: Global data on events, location, and tone, 1979–2012', paper presented at the International Studies Association Annual Convention, San Francisco.

## ACLED (needs your credentials)

* **Route:** OAuth token from `https://acleddata.com/oauth/token` with your myACLED e-mail and password, then `https://acleddata.com/api/acled/read`.
* **What you need to provide:** GitHub secrets `ACLED_EMAIL` and `ACLED_PASSWORD`, for an account whose tier includes API access.
* **Until then:** each run records ACLED as "needs credentials". Nothing is simulated.
* **Licence:** ACLED's terms restrict redistributing raw events, so only country-month counts by event type are stored and shown.
* **Cite:** Raleigh, C., Linke, A., Hegre, H. and Karlsen, J. (2010) 'Introducing ACLED: An Armed Conflict Location and Event Dataset', *Journal of Peace Research*, 47(5), pp. 651–660.

## VIEWS (benchmark)

* **Route:** `https://api.viewsforecasting.org`, latest `fatalities003_*` run, country-month, state-based.
* **Compatibility:** VIEWS forecasts fatalities, while this lab forecasts the probability of at least one event. They are shown side by side, not scored against each other. A like-for-like comparison would need VIEWS' probability of at least one fatality, if published for the run. This connector is the least tested: its response format is discovered at run time, and any failure is recorded, not hidden.
* **Cite:** Hegre, H. et al. (2019) 'ViEWS: A political violence early-warning system', *Journal of Peace Research*, 56(2), pp. 155–174.

> All references are given in Harvard style from the providers' own pages. Check each against the publisher before using it in assessed work.
