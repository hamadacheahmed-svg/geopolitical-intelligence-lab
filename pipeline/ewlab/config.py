"""Central settings for the early-warning pipeline.

Everything that affects a published forecast (target, horizons, model version,
source versions) lives here so that it is recorded with every run.
"""

from __future__ import annotations

import os
from pathlib import Path

PIPELINE_DIR = Path(__file__).resolve().parent.parent
REPO_DIR = PIPELINE_DIR.parent
CACHE_DIR = Path(os.environ.get("EWLAB_CACHE_DIR", PIPELINE_DIR / ".cache"))
BUILD_DIR = Path(os.environ.get("EWLAB_BUILD_DIR", PIPELINE_DIR / "build"))
# Public snapshot read by the Research OS when Supabase is not configured.
SNAPSHOT_DIR = Path(os.environ.get("EWLAB_SNAPSHOT_DIR", REPO_DIR / "data" / "early-warning"))

USER_AGENT = "geopolitical-intelligence-lab-pipeline/2.0 (research; non-commercial)"
HTTP_TIMEOUT = 120

# ---------------------------------------------------------------- forecasting
MODEL_FAMILY = "ew-cm-sb"
MODEL_VERSION = "ew-cm-sb-1.0.0"
PANEL_START = "2000-01"  # first country-month in the panel

# Horizon in days -> number of whole calendar months after the cutoff month.
HORIZONS = {30: 1, 90: 3, 180: 6}
PRIMARY_HORIZON_DAYS = 90

TARGET_ID = "ucdp-ged-sb-any"
TARGET_DEFINITION = (
    "At least one UCDP Georeferenced Event Dataset (GED) event of state-based armed "
    "conflict (type_of_violence = 1) whose date_start falls inside the country during "
    "the H calendar months after the data cutoff month (H = 1, 3 or 6 for the 30, 90 "
    "and 180-day horizons). Country = GED country_id (Gleditsch-Ward) mapped to ISO3."
)

# Rolling-origin validation: one fold per calendar year.
VALIDATION_FIRST_TEST_YEAR = 2012
BOOTSTRAP_MEMBERS = 25  # ensemble members for uncertainty intervals
ALERT_THRESHOLDS = {"watch": 0.30, "warning": 0.60}  # on the 90-day probability

# ------------------------------------------------------------------- sources
UCDP_GED_VERSION = os.environ.get("UCDP_GED_VERSION", "26.1")
UCDP_GED_URL = "https://ucdp.uu.se/downloads/ged/ged{v}-csv.zip"
UCDP_CANDIDATE_URL = "https://ucdp.uu.se/downloads/candidateged/GEDEvent_v{yy}_0_{m}.csv"

WORLD_BANK_API = "https://api.worldbank.org/v2"
WORLD_BANK_INDICATORS = {
    "SP.POP.TOTL": "Population, total",
    "NY.GDP.PCAP.KD": "GDP per capita (constant 2015 US$)",
    "NY.GDP.MKTP.KD.ZG": "GDP growth (annual %)",
    "SP.DYN.IMRT.IN": "Infant mortality rate (per 1,000 live births)",
}

# V-Dem indicators as republished by Our World in Data (public CSV, no form).
OWID_GRAPHER = "https://ourworldindata.org/grapher/{slug}"
VDEM_OWID_SERIES = {
    "electoral-democracy-index": "v2x_polyarchy",
    "liberal-democracy-index": "v2x_libdem",
}
# Optional: the official V-Dem Country-Year Core CSV, downloaded by hand.
VDEM_CSV_PATH = os.environ.get("VDEM_CSV_PATH", "")
VDEM_OFFICIAL_VARS = ["v2x_polyarchy", "v2x_libdem", "v2x_clphy", "v2x_corr"]

GDELT_DAILY_URL = "http://data.gdeltproject.org/events/{d}.export.CSV.zip"
GDELT_DOC_API = "https://api.gdeltproject.org/api/v2/doc/doc"
GDELT_DAYS = int(os.environ.get("GDELT_DAYS", "14"))
GDELT_NEWS_COUNTRIES = int(os.environ.get("GDELT_NEWS_COUNTRIES", "15"))

ACLED_TOKEN_URL = "https://acleddata.com/oauth/token"
ACLED_READ_URL = "https://acleddata.com/api/acled/read"
ACLED_DAYS = int(os.environ.get("ACLED_DAYS", "90"))

VIEWS_API = "https://api.viewsforecasting.org"

# --------------------------------------------------------------- publication
SUPABASE_URL = os.environ.get("SUPABASE_URL") or os.environ.get("NEXT_PUBLIC_SUPABASE_URL", "")
SUPABASE_SECRET_KEY = os.environ.get("SUPABASE_SECRET_KEY", "")
# Only events from this many recent months are stored row by row (free-tier size).
EVENTS_STORE_MONTHS = int(os.environ.get("EVENTS_STORE_MONTHS", "24"))
