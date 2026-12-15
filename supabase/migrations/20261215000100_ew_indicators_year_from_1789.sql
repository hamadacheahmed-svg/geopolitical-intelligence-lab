-- Geopolitical Intelligence Lab, version 2.0: allow V-Dem's full history in ew_indicators.
--
-- How to apply: run AFTER 20261215000000_early_warning_service_role_grants.sql.
--
-- Why: V-Dem country-years start in 1789, but ew_indicators only accepted years from 1800, so the
-- second live pipeline run (2026-12-15) stopped with "violates check constraint ew_indicators_year_check".
alter table public.ew_indicators drop constraint ew_indicators_year_check;
alter table public.ew_indicators add constraint ew_indicators_year_check check (year between 1700 and 2100);
