-- Security tests for the initial schema. Each block raises an error, and so fails the run, if a
-- user can see or change another user's records, or if a visitor who is not signed in can read anything.
\set ON_ERROR_STOP on

insert into auth.users (id, email) values
  ('00000000-0000-0000-0000-00000000000a', 'a@example.test'),
  ('00000000-0000-0000-0000-00000000000b', 'b@example.test');

-- Every table in public has row-level security and the four owner policies.
do $$
declare t record;
begin
  for t in select c.relname, c.relrowsecurity,
                  (select count(*) from pg_policies p where p.schemaname = 'public' and p.tablename = c.relname) as n
           from pg_class c join pg_namespace s on s.oid = c.relnamespace
           where s.nspname = 'public' and c.relkind = 'r' and c.relname not like 'ew\_%' and c.relname <> 'spatial_ref_sys'
  loop
    if not t.relrowsecurity then raise exception 'Row-level security is off for %', t.relname; end if;
    if t.n <> 4 then raise exception '% has % policies, expected 4', t.relname, t.n; end if;
  end loop;
end $$;

-- User A adds records.
set role authenticated;
select set_config('request.jwt.claims', '{"sub":"00000000-0000-0000-0000-00000000000a","role":"authenticated"}', false);
insert into public.projects (id, title) values ('p1', 'Sahel early warning');
insert into public.notes (id, title, project_id) values ('n1', 'Research question', 'p1');
insert into public.events (id, title, classification, date) values ('e1', 'Test event', 'Forecast', '2024-01-01');
insert into public.activity_log (action, table_name, record_id) values ('create', 'projects', 'p1');
insert into public.settings (key, value) values ('theme', '{"dark": true}');
do $$ begin
  if (select count(*) from public.projects) <> 1 then raise exception 'A cannot see own project'; end if;
  if (select owner_id from public.projects where id = 'p1') <> '00000000-0000-0000-0000-00000000000a' then
    raise exception 'owner_id was not filled in from the signed-in user';
  end if;
end $$;

-- User B sees nothing of A's and cannot change it.
select set_config('request.jwt.claims', '{"sub":"00000000-0000-0000-0000-00000000000b","role":"authenticated"}', false);
do $$
declare n int;
begin
  if (select count(*) from public.projects) <> 0 then raise exception 'B can read A''s projects'; end if;
  if (select count(*) from public.notes) <> 0 then raise exception 'B can read A''s notes'; end if;
  if (select count(*) from public.events) <> 0 then raise exception 'B can read A''s events'; end if;
  if (select count(*) from public.activity_log) <> 0 then raise exception 'B can read A''s activity'; end if;
  if (select count(*) from public.settings) <> 0 then raise exception 'B can read A''s settings'; end if;

  update public.projects set title = 'hacked' where id = 'p1';
  get diagnostics n = row_count;
  if n <> 0 then raise exception 'B changed A''s project'; end if;

  delete from public.projects where id = 'p1';
  get diagnostics n = row_count;
  if n <> 0 then raise exception 'B deleted A''s project'; end if;

  begin
    insert into public.projects (owner_id, id, title) values ('00000000-0000-0000-0000-00000000000a', 'p2', 'planted');
    raise exception 'B inserted a row owned by A';
  exception when insufficient_privilege then null;
  end;

  begin
    insert into public.notes (id, title, project_id) values ('n9', 'link to A', 'p1');
    raise exception 'B linked a note to A''s project';
  exception when foreign_key_violation then null;
  end;

  -- B may use the same record id as A: ids are per user.
  insert into public.projects (id, title) values ('p1', 'B''s own project');
  if (select count(*) from public.projects) <> 1 then raise exception 'B cannot see own project'; end if;
end $$;

-- A's records are unchanged.
select set_config('request.jwt.claims', '{"sub":"00000000-0000-0000-0000-00000000000a","role":"authenticated"}', false);
do $$ begin
  if (select title from public.projects where id = 'p1') <> 'Sahel early warning' then
    raise exception 'A''s project was changed by B';
  end if;
  if (select count(*) from public.projects) <> 1 then raise exception 'A sees B''s project'; end if;
end $$;

-- Deleting a project keeps its notes and clears the link.
do $$ begin
  delete from public.projects where id = 'p1';
  if (select project_id from public.notes where id = 'n1') is not null then raise exception 'link not cleared'; end if;
  if (select count(*) from public.notes) <> 1 then raise exception 'note was deleted with its project'; end if;
end $$;

-- Validation rules in the database.
do $$ begin
  begin
    insert into public.events (id, title, classification, date, probability) values ('e2', 'x', 'Forecast', '2024-01-01', 150);
    raise exception 'probability above 100 accepted';
  exception when check_violation then null;
  end;
  begin
    insert into public.events (id, title, classification, date, lat) values ('e3', 'x', 'Forecast', '2024-01-01', 95);
    raise exception 'latitude above 90 accepted';
  exception when check_violation then null;
  end;
  begin
    insert into public.projects (id, title, data) values ('p9', 'x', '[]');
    raise exception 'non-object data accepted';
  exception when check_violation then null;
  end;
end $$;

-- updated_at changes on update.
do $$
declare before timestamptz;
begin
  select updated_at into before from public.notes where id = 'n1';
  perform pg_sleep(0.01);
  update public.notes set title = 'Research question (revised)' where id = 'n1';
  if (select updated_at from public.notes where id = 'n1') <= before then raise exception 'updated_at not set'; end if;
end $$;

-- Visitors who are not signed in can read nothing.
reset role;
select set_config('request.jwt.claims', '', false);
set role anon;
do $$ begin
  begin
    perform 1 from public.projects;
    raise exception 'anon can read projects';
  exception when insufficient_privilege then null;
  end;
end $$;
reset role;

\echo 'All database security tests passed.'
