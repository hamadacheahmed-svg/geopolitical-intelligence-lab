-- Security and integrity tests for the public early-warning tables (migration 20261214000000).
-- Visitors and signed-in users may read; only the service role (the pipeline) may write;
-- natural keys prevent duplicates; check constraints reject impossible values.
\set ON_ERROR_STOP on

-- Every ew_ table has row-level security and exactly one policy, a read policy.
do $$
declare t record;
begin
  for t in select c.relname, c.relrowsecurity,
                  (select count(*) from pg_policies p where p.schemaname = 'public' and p.tablename = c.relname) as n,
                  (select count(*) from pg_policies p where p.schemaname = 'public' and p.tablename = c.relname and p.cmd <> 'SELECT') as w
           from pg_class c join pg_namespace s on s.oid = c.relnamespace
           where s.nspname = 'public' and c.relkind = 'r' and c.relname like 'ew\_%'
  loop
    if not t.relrowsecurity then raise exception 'Row-level security is off for %', t.relname; end if;
    if t.n <> 1 or t.w <> 0 then raise exception '% must have only a read policy (has %, % write)', t.relname, t.n, t.w; end if;
  end loop;
  if (select count(*) from pg_class c join pg_namespace s on s.oid = c.relnamespace
      where s.nspname = 'public' and c.relkind = 'r' and c.relname like 'ew\_%') <> 14 then
    raise exception 'Expected 14 early-warning tables';
  end if;
end $$;

-- The pipeline (table owner here; service role on Supabase) writes sample rows.
insert into public.ew_countries (iso3, name) values ('SDN', 'Sudan'), ('NOR', 'Norway');
insert into public.ew_model_versions (model_version, family, target_id, target_definition, features, horizons)
  values ('test-1', 'test', 't', 'test target', '{}', '{"90": 3}');
insert into public.ew_forecasts (forecast_id, iso3, forecast_date, data_cutoff, horizon_days, window_start, window_end,
  target_id, probability, p10, p90, uncertainty_method, model_version, model, evaluation_status)
  values ('f1', 'SDN', '2026-12-14', '2026-11-30', 90, '2026-12-01', '2027-02-28', 't', 0.8, 0.7, 0.9, 'test', 'test-1', 'logit', 'pending');
insert into public.ew_conflict_events (ucdp_id, iso3, type_of_violence, date_start, best, latitude, longitude, release_kind, source_version)
  values (1, 'SDN', 1, '2026-11-02', 3, 15.5, 32.5, 'candidate', 'test');

-- Upsert on the natural key updates instead of duplicating.
insert into public.ew_forecasts (forecast_id, iso3, forecast_date, data_cutoff, horizon_days, window_start, window_end,
  target_id, probability, uncertainty_method, model_version, model, evaluation_status)
  values ('f1', 'SDN', '2026-12-15', '2026-11-30', 90, '2026-12-01', '2027-02-28', 't', 0.75, 'test', 'test-1', 'logit', 'pending')
  on conflict (forecast_id) do update set probability = excluded.probability;
do $$ begin
  if (select count(*) from public.ew_forecasts) <> 1 then raise exception 'duplicate forecast created'; end if;
  if (select probability from public.ew_forecasts where forecast_id = 'f1') <> 0.75 then raise exception 'upsert did not update'; end if;
end $$;

-- Impossible values are rejected.
do $$
begin
  begin
    insert into public.ew_forecasts (forecast_id, iso3, forecast_date, data_cutoff, horizon_days, window_start, window_end,
      target_id, probability, uncertainty_method, model_version, model, evaluation_status)
      values ('bad', 'SDN', '2026-12-14', '2026-11-30', 90, '2026-12-01', '2027-02-28', 't', 1.5, 'x', 'test-1', 'logit', 'pending');
    raise exception 'probability above 1 accepted';
  exception when check_violation then null;
  end;
  begin
    insert into public.ew_forecasts (forecast_id, iso3, forecast_date, data_cutoff, horizon_days, window_start, window_end,
      target_id, probability, uncertainty_method, model_version, model, evaluation_status)
      values ('bad2', 'SDN', '2026-12-14', '2026-11-30', 90, '2026-11-01', '2027-02-28', 't', 0.5, 'x', 'test-1', 'logit', 'pending');
    raise exception 'forecast window starting before the data cutoff accepted';
  exception when check_violation then null;
  end;
  begin
    insert into public.ew_forecasts (forecast_id, iso3, forecast_date, data_cutoff, horizon_days, window_start, window_end,
      target_id, probability, uncertainty_method, model_version, model, evaluation_status)
      values ('bad3', 'SDN', '2026-12-14', '2026-11-30', 90, '2026-12-01', '2027-02-28', 't', 0.5, 'x', 'test-1', 'logit', 'resolved');
    raise exception 'resolved forecast without an outcome accepted';
  exception when check_violation then null;
  end;
  begin
    insert into public.ew_conflict_events (ucdp_id, iso3, type_of_violence, date_start, best, latitude, longitude, release_kind, source_version)
      values (2, 'SDN', 4, '2026-11-02', 3, 15.5, 32.5, 'final', 'test');
    raise exception 'unknown violence type accepted';
  exception when check_violation then null;
  end;
  begin
    insert into public.ew_alerts (alert_id, iso3, kind, level, basis, data_cutoff, message)
      values ('a', 'SDN', 'forecast_level', 'warning', 'guess', '2026-11-30', 'x');
    raise exception 'alert without a valid basis accepted';
  exception when check_violation then null;
  end;
end $$;

-- PostGIS column, where available.
do $$ begin
  if exists (select 1 from information_schema.columns where table_name = 'ew_conflict_events' and column_name = 'geom') then
    if (select round(latitude::numeric, 1) from public.ew_conflict_events
        where ucdp_id = 1 and geom is not null) is distinct from 15.5 then
      raise exception 'geom column wrong';
    end if;
    raise notice 'PostGIS geometry column checked.';
  end if;
end $$;

-- Visitors who are not signed in: may read, may not write.
select set_config('request.jwt.claims', '', false);
set role anon;
do $$ begin
  if (select count(*) from public.ew_forecasts) <> 1 then raise exception 'anon cannot read forecasts'; end if;
  if (select count(*) from public.ew_latest_forecasts) <> 1 then raise exception 'anon cannot read latest forecasts view'; end if;
  begin
    insert into public.ew_alerts (alert_id, iso3, kind, level, basis, data_cutoff, message)
      values ('x', 'SDN', 'forecast_level', 'warning', 'statistical forecast', '2026-11-30', 'fake');
    raise exception 'anon can insert alerts';
  exception when insufficient_privilege then null;
  end;
  begin
    update public.ew_forecasts set probability = 0.01;
    raise exception 'anon can change forecasts';
  exception when insufficient_privilege then null;
  end;
  begin
    delete from public.ew_conflict_events;
    raise exception 'anon can delete events';
  exception when insufficient_privilege then null;
  end;
end $$;
reset role;

-- Signed-in users: same as visitors (research records stay in the private tables).
select set_config('request.jwt.claims', '{"sub":"00000000-0000-0000-0000-00000000000a","role":"authenticated"}', false);
set role authenticated;
do $$ begin
  if (select count(*) from public.ew_countries) <> 2 then raise exception 'authenticated cannot read countries'; end if;
  begin
    update public.ew_countries set name = 'changed';
    raise exception 'authenticated can change countries';
  exception when insufficient_privilege then null;
  end;
  begin
    insert into public.ew_forecasts (forecast_id, iso3, forecast_date, data_cutoff, horizon_days, window_start, window_end,
      target_id, probability, uncertainty_method, model_version, model, evaluation_status)
      values ('fake', 'NOR', '2026-12-14', '2026-11-30', 90, '2026-12-01', '2027-02-28', 't', 0.99, 'x', 'test-1', 'logit', 'pending');
    raise exception 'authenticated can insert forecasts';
  exception when insufficient_privilege then null;
  end;
end $$;
reset role;

-- The data pipeline (secret key, role service_role) can write and upsert.
set role service_role;
do $$ begin
  insert into public.ew_sources (id, name, provider, access) values ('pipeline-test', 'Test', 'Test', 'public')
    on conflict (id) do update set name = excluded.name;
  update public.ew_sources set name = 'Test 2' where id = 'pipeline-test';
  if (select name from public.ew_sources where id = 'pipeline-test') <> 'Test 2' then raise exception 'service_role cannot upsert sources'; end if;
  delete from public.ew_sources where id = 'pipeline-test';
  -- V-Dem starts in 1789.
  insert into public.ew_indicators (iso3, year, indicator, value, source_id) values ('NOR', 1789, 'v2x_polyarchy', 0.1, 'vdem');
  delete from public.ew_indicators where iso3 = 'NOR' and year = 1789;
  perform 1 from public.ew_latest_forecasts, public.ew_source_status limit 1;
end $$;
reset role;

\echo 'All early-warning database tests passed.'
