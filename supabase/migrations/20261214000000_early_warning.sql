-- Geopolitical Intelligence Lab, version 2.0: public early-warning data (UCDP, World Bank, V-Dem,
-- GDELT, ACLED counts, VIEWS) and the lab's forecasts, evaluations and alerts.
--
-- How to apply: run AFTER 20261213000000_initial_schema.sql. Supabase dashboard > SQL Editor >
-- New query > paste this whole file > Run. It creates tables, indexes, views and security
-- policies only. It does not touch the private research tables.
--
-- Security model
-- * These tables hold published, non-personal data. Anyone, including visitors who are not
--   signed in (role anon), may READ them. That is what makes the public website possible.
-- * Nobody using the website can WRITE them: there are no insert, update or delete policies and
--   those privileges are revoked from anon and authenticated.
-- * Only the data pipeline writes, from GitHub Actions, with the secret key (service role). That
--   key bypasses row-level security and must never appear in browser code or in the repository.
-- * Every table has a natural primary key, and the pipeline upserts on it, so re-runs never
--   create duplicates.

-- Data sources and how they are reached.
create table public.ew_sources (
  id text primary key,
  name text not null,
  provider text not null,
  url text,
  licence text,
  access text not null check (access ~ '^(public|credentials|manual)'),
  role text,
  citation text,
  updated_at timestamptz not null default now()
);
comment on table public.ew_sources is 'Early warning: source catalogue with licence, access route and citation.';

-- One row per source per pipeline run, including failures.
create table public.ew_ingestion_runs (
  run_id uuid not null,
  source_id text not null,
  status text not null check (status in ('running', 'success', 'partial', 'failed', 'needs_credentials', 'skipped')),
  started_at timestamptz not null,
  finished_at timestamptz,
  source_version text,
  published_at text,
  rows_received integer not null default 0,
  rows_valid integer not null default 0,
  rows_rejected integer not null default 0,
  duplicates_removed integer not null default 0,
  rows_stored integer not null default 0,
  coverage_start text,
  coverage_end text,
  message text not null default '',
  urls jsonb not null default '[]'::jsonb,
  checksums jsonb not null default '{}'::jsonb,
  primary key (run_id, source_id)
);
create index ew_ingestion_runs_source_started on public.ew_ingestion_runs (source_id, started_at desc);
comment on table public.ew_ingestion_runs is 'Early warning: ingestion log; failed and credential-blocked updates are recorded too.';

-- Country universe (World Bank economies; ISO 3166-1 alpha-3).
create table public.ew_countries (
  iso3 text primary key check (iso3 ~ '^[A-Z]{3}$'),
  name text not null,
  wb_region text,
  income_group text,
  lat double precision check (lat between -90 and 90),
  lon double precision check (lon between -180 and 180),
  updated_at timestamptz not null default now()
);

-- UCDP GED events (the most recent months only, to fit the free tier).
create table public.ew_conflict_events (
  ucdp_id bigint primary key,
  iso3 text not null check (iso3 ~ '^[A-Z]{3}$'),
  type_of_violence smallint not null check (type_of_violence in (1, 2, 3)),
  date_start date not null,
  date_end date,
  best integer not null check (best >= 0),
  low integer,
  high integer,
  deaths_civilians integer,
  conflict_name text,
  dyad_name text,
  side_a text,
  side_b text,
  where_description text,
  adm_1 text,
  latitude double precision not null check (latitude between -90 and 90),
  longitude double precision not null check (longitude between -180 and 180),
  where_prec smallint,
  date_prec smallint,
  source_headline text,
  release_kind text not null check (release_kind in ('final', 'candidate')),
  source_version text not null,
  source_id text not null default 'ucdp-ged',
  ingested_at timestamptz not null default now(),
  check (date_end is null or date_end >= date_start)
);
create index ew_conflict_events_country_date on public.ew_conflict_events (iso3, date_start desc);
comment on table public.ew_conflict_events is 'Early warning: OBSERVED events from UCDP GED (final) and GED Candidate (provisional) releases.';

-- PostGIS: a geography column and spatial index for map queries, when PostGIS is available
-- (it is on Supabase; enable it under Database > Extensions if this block reports it missing).
do $$
declare sch text;
begin
  if exists (select 1 from pg_available_extensions where name = 'postgis') then
    if not exists (select 1 from pg_extension where extname = 'postgis') then
      create schema if not exists extensions;
      create extension postgis with schema extensions;
    end if;
    -- Use whichever schema PostGIS lives in (Supabase: extensions).
    select n.nspname into sch from pg_extension e join pg_namespace n on n.oid = e.extnamespace where e.extname = 'postgis';
    execute format('alter table public.ew_conflict_events add column geom %1$I.geography(Point, 4326) '
                   'generated always as (%1$I.st_setsrid(%1$I.st_makepoint(longitude, latitude), 4326)::%1$I.geography) stored', sch);
    execute 'create index ew_conflict_events_geom on public.ew_conflict_events using gist (geom)';
  else
    raise notice 'PostGIS is not available: ew_conflict_events has no geom column.';
  end if;
end $$;

-- Country-month counts from UCDP GED (full history since 2000).
create table public.ew_country_month (
  iso3 text not null check (iso3 ~ '^[A-Z]{3}$'),
  month date not null check (extract(day from month) = 1),
  sb_events integer not null check (sb_events >= 0),
  sb_fatalities double precision not null check (sb_fatalities >= 0),
  ns_events integer not null check (ns_events >= 0),
  ns_fatalities double precision not null check (ns_fatalities >= 0),
  os_events integer not null check (os_events >= 0),
  os_fatalities double precision not null check (os_fatalities >= 0),
  source_version text,
  primary key (iso3, month)
);
create index ew_country_month_month on public.ew_country_month (month);

-- Annual indicators (World Bank WDI, V-Dem).
create table public.ew_indicators (
  iso3 text not null check (iso3 ~ '^[A-Z]{3}$'),
  year integer not null check (year between 1800 and 2100),
  indicator text not null,
  value double precision not null,
  source_id text not null,
  ingested_at timestamptz not null default now(),
  primary key (iso3, year, indicator)
);
create index ew_indicators_indicator_year on public.ew_indicators (indicator, year);

-- GDELT daily event counts by country (monitoring only).
create table public.ew_gdelt_country_day (
  iso3 text not null check (iso3 ~ '^[A-Z]{3}$'),
  day date not null,
  events_total integer not null check (events_total >= 0),
  material_conflict integer not null check (material_conflict >= 0),
  violent_events integer not null check (violent_events >= 0),
  mean_goldstein double precision,
  primary key (iso3, day)
);

-- News articles found through the GDELT DOC API (unverified, machine-collected).
create table public.ew_news_items (
  iso3 text not null check (iso3 ~ '^[A-Z]{3}$'),
  url text not null check (url ~ '^https?://'),
  title text not null,
  domain text,
  seen_at timestamptz,
  language text,
  query text,
  source_id text not null default 'gdelt-doc',
  primary key (iso3, url)
);
create index ew_news_items_seen on public.ew_news_items (iso3, seen_at desc);

-- ACLED country-month counts (only once credentials are supplied; no raw events stored).
create table public.ew_acled_country_month (
  iso3 text not null check (iso3 ~ '^[A-Z]{3}$'),
  month text not null check (month ~ '^\d{4}-\d{2}$'),
  event_type text not null,
  events integer not null check (events >= 0),
  fatalities double precision not null check (fatalities >= 0),
  primary key (iso3, month, event_type)
);

-- VIEWS forecasts as published (external benchmark).
create table public.ew_views_forecasts (
  run text not null,
  iso3 text not null check (iso3 ~ '^[A-Z]{3}$'),
  month_id integer not null,
  data jsonb not null check (jsonb_typeof(data) = 'object'),
  primary key (run, iso3, month_id)
);

-- Model versions with their target and features.
create table public.ew_model_versions (
  model_version text primary key,
  family text not null,
  target_id text not null,
  target_definition text not null,
  features jsonb not null,
  horizons jsonb not null,
  created_at timestamptz not null default now()
);

-- Validation results: rolling-origin backtests and live (out-of-sample) scoring.
create table public.ew_evaluations (
  model_version text not null references public.ew_model_versions (model_version),
  horizon_days integer not null check (horizon_days > 0),
  kind text not null check (kind in ('rolling_origin', 'live')),
  data_cutoff date not null,
  selected_model text,
  metrics jsonb not null,
  calibration jsonb,
  folds jsonb,
  computed_at timestamptz not null default now(),
  primary key (model_version, horizon_days, kind, data_cutoff)
);

-- Forecasts. Every row carries country, dates, horizon, target, probability, model version,
-- data cutoff, evaluation status and an uncertainty interval.
create table public.ew_forecasts (
  forecast_id text primary key,
  iso3 text not null check (iso3 ~ '^[A-Z]{3}$'),
  forecast_date date not null,
  data_cutoff date not null,
  horizon_days integer not null check (horizon_days > 0),
  window_start date not null,
  window_end date not null,
  target_id text not null,
  probability double precision not null check (probability between 0 and 1),
  p10 double precision check (p10 between 0 and 1),
  p90 double precision check (p90 between 0 and 1),
  uncertainty_method text not null,
  model_version text not null references public.ew_model_versions (model_version),
  model text not null,
  validation text,
  evaluation_status text not null check (evaluation_status in ('pending', 'resolved')),
  outcome smallint check (outcome in (0, 1)),
  resolved_at date,
  run_id uuid,
  created_at timestamptz not null default now(),
  check (window_end >= window_start and window_start > data_cutoff),
  check (evaluation_status = 'pending' or outcome is not null)
);
create index ew_forecasts_cutoff on public.ew_forecasts (data_cutoff desc, horizon_days);
create index ew_forecasts_country on public.ew_forecasts (iso3, data_cutoff desc);

-- Alerts. basis says whether an alert comes from a statistical forecast or an observed event.
create table public.ew_alerts (
  alert_id text primary key,
  iso3 text not null check (iso3 ~ '^[A-Z]{3}$'),
  kind text not null check (kind in ('forecast_level', 'forecast_change', 'observed_onset')),
  level text not null check (level in ('watch', 'warning')),
  basis text not null check (basis in ('statistical forecast', 'observed event')),
  data_cutoff date not null,
  message text not null,
  evidence jsonb,
  created_at timestamptz not null default now()
);
create index ew_alerts_cutoff on public.ew_alerts (data_cutoff desc);

-- Latest forecasts: the most recent data cutoff of each model version.
create view public.ew_latest_forecasts with (security_invoker = true) as
  select f.* from public.ew_forecasts f
  where f.data_cutoff = (select max(data_cutoff) from public.ew_forecasts g where g.model_version = f.model_version);

-- Latest status of each source.
create view public.ew_source_status with (security_invoker = true) as
  select distinct on (source_id) * from public.ew_ingestion_runs order by source_id, started_at desc;

-- Row-level security: public read, no public write.
do $$
declare t text;
begin
  foreach t in array array['ew_sources', 'ew_ingestion_runs', 'ew_countries', 'ew_conflict_events',
                           'ew_country_month', 'ew_indicators', 'ew_gdelt_country_day', 'ew_news_items',
                           'ew_acled_country_month', 'ew_views_forecasts', 'ew_model_versions',
                           'ew_evaluations', 'ew_forecasts', 'ew_alerts']
  loop
    execute format('alter table public.%I enable row level security', t);
    execute format('revoke all on public.%I from anon, authenticated', t);
    execute format('grant select on public.%I to anon, authenticated', t);
    execute format('create policy "Anyone can read %s" on public.%I for select to anon, authenticated using (true)', t, t);
  end loop;
end $$;
revoke all on public.ew_latest_forecasts, public.ew_source_status from anon, authenticated;
grant select on public.ew_latest_forecasts, public.ew_source_status to anon, authenticated;
