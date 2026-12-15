-- Geopolitical Intelligence Lab, version 2.0: let the data pipeline write the ew_ tables.
--
-- How to apply: run AFTER 20261214000000_early_warning.sql (Supabase dashboard > SQL Editor).
--
-- Why: the pipeline writes with the secret key, which acts as the role service_role. That role
-- bypasses row-level security but still needs ordinary table privileges. Newer Supabase projects no
-- longer grant those automatically on new tables, so the first pipeline run (2026-12-15) failed with
-- "permission denied for table ew_sources". Grants here cover the public ew_ tables only; the private
-- research tables stay reachable only by their signed-in owner.
do $$
declare t text;
begin
  foreach t in array array['ew_sources', 'ew_ingestion_runs', 'ew_countries', 'ew_conflict_events',
                           'ew_country_month', 'ew_indicators', 'ew_gdelt_country_day', 'ew_news_items',
                           'ew_acled_country_month', 'ew_views_forecasts', 'ew_model_versions',
                           'ew_evaluations', 'ew_forecasts', 'ew_alerts']
  loop
    execute format('grant select, insert, update, delete on public.%I to service_role', t);
  end loop;
end $$;
grant select on public.ew_latest_forecasts, public.ew_source_status to service_role;
