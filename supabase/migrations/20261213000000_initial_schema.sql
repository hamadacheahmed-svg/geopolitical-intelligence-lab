-- Geopolitical Intelligence Lab, version 2: initial database schema (migration phase 2)
--
-- How to apply: Supabase dashboard > SQL Editor > New query > paste this whole file > Run.
-- It is safe to read before running: it only creates tables, triggers and security policies.
-- It does not create or change any research records.
--
-- Design (see docs/MIGRATION_PLAN.md, section 5):
-- * One table per version 1 collection. Record ids are kept, so a version 1 backup imports one to one.
-- * Every row belongs to a user (owner_id). The primary key is (owner_id, id).
-- * Fields that are searched, filtered or linked are real columns. All other fields of a version 1
--   record are kept unchanged in the "data" column, so nothing is lost on import.
-- * Links between records are foreign keys that include owner_id, so a record can never link to
--   another user's record. Deleting a record clears links to it instead of deleting other records.
-- * Row-level security is on for every table: a signed-in user can read and change only their own
--   rows. Visitors who are not signed in can read nothing.

-- Research projects (version 1 collection: projects)
create table public.projects (
  owner_id uuid not null default auth.uid() references auth.users (id) on delete cascade,
  id text not null check (char_length(id) between 1 and 200),
  title text not null,
  status text,
  priority text,
  due date,
  progress integer check (progress between 0 and 100),
  is_demo boolean not null default false,
  data jsonb not null default '{}'::jsonb check (jsonb_typeof(data) = 'object'),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  primary key (owner_id, id)
);
comment on table public.projects is 'Research projects. Version 1 collection: projects.';

-- Library sources (Harvard references) (version 1 collection: sources)
create table public.sources (
  owner_id uuid not null default auth.uid() references auth.users (id) on delete cascade,
  id text not null check (char_length(id) between 1 and 200),
  title text not null,
  source_type text,
  year text,
  verification text,
  is_demo boolean not null default false,
  data jsonb not null default '{}'::jsonb check (jsonb_typeof(data) = 'object'),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  primary key (owner_id, id)
);
comment on table public.sources is 'Library sources (Harvard references). Version 1 collection: sources.';

-- Country and organisation profiles (version 1 collection: countries)
create table public.profiles (
  owner_id uuid not null default auth.uid() references auth.users (id) on delete cascade,
  id text not null check (char_length(id) between 1 and 200),
  name text not null,
  kind text,
  iso text,
  region text,
  subregion text,
  watch_level text,
  is_demo boolean not null default false,
  data jsonb not null default '{}'::jsonb check (jsonb_typeof(data) = 'object'),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  primary key (owner_id, id)
);
comment on table public.profiles is 'Country and organisation profiles. Version 1 collection: countries.';

-- Uploaded datasets (files arrive in phase 3) (version 1 collection: datasets)
create table public.datasets (
  owner_id uuid not null default auth.uid() references auth.users (id) on delete cascade,
  id text not null check (char_length(id) between 1 and 200),
  name text not null,
  origin text,
  is_demo boolean not null default false,
  data jsonb not null default '{}'::jsonb check (jsonb_typeof(data) = 'object'),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  primary key (owner_id, id)
);
comment on table public.datasets is 'Uploaded datasets (files arrive in phase 3). Version 1 collection: datasets.';

-- Forecast questions (version 1 collection: targets)
create table public.targets (
  owner_id uuid not null default auth.uid() references auth.users (id) on delete cascade,
  id text not null check (char_length(id) between 1 and 200),
  question text not null,
  profile_id text,
  resolve_by date,
  probability numeric check (probability between 0 and 100),
  base_rate numeric check (base_rate between 0 and 100),
  status text,
  is_demo boolean not null default false,
  data jsonb not null default '{}'::jsonb check (jsonb_typeof(data) = 'object'),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  primary key (owner_id, id),
  foreign key (owner_id, profile_id) references public.profiles (owner_id, id) on delete set null (profile_id)
);
comment on table public.targets is 'Forecast questions. Version 1 collection: targets.';
create index targets_profile_id_idx on public.targets (owner_id, profile_id);

-- Research notes (version 1 collection: notes)
create table public.notes (
  owner_id uuid not null default auth.uid() references auth.users (id) on delete cascade,
  id text not null check (char_length(id) between 1 and 200),
  title text not null,
  kind text,
  project_id text,
  source_id text,
  status text,
  is_demo boolean not null default false,
  data jsonb not null default '{}'::jsonb check (jsonb_typeof(data) = 'object'),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  primary key (owner_id, id),
  foreign key (owner_id, project_id) references public.projects (owner_id, id) on delete set null (project_id),
  foreign key (owner_id, source_id) references public.sources (owner_id, id) on delete set null (source_id)
);
comment on table public.notes is 'Research notes. Version 1 collection: notes.';
create index notes_project_id_idx on public.notes (owner_id, project_id);
create index notes_source_id_idx on public.notes (owner_id, source_id);

-- Timeline milestones (version 1 collection: timeline)
create table public.timeline (
  owner_id uuid not null default auth.uid() references auth.users (id) on delete cascade,
  id text not null check (char_length(id) between 1 and 200),
  title text not null,
  date date not null,
  project_id text,
  done boolean not null default false,
  is_demo boolean not null default false,
  data jsonb not null default '{}'::jsonb check (jsonb_typeof(data) = 'object'),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  primary key (owner_id, id),
  foreign key (owner_id, project_id) references public.projects (owner_id, id) on delete set null (project_id)
);
comment on table public.timeline is 'Timeline milestones. Version 1 collection: timeline.';
create index timeline_project_id_idx on public.timeline (owner_id, project_id);

-- Research priorities (version 1 collection: priorities)
create table public.priorities (
  owner_id uuid not null default auth.uid() references auth.users (id) on delete cascade,
  id text not null check (char_length(id) between 1 and 200),
  title text not null,
  rank integer,
  active boolean not null default true,
  is_demo boolean not null default false,
  data jsonb not null default '{}'::jsonb check (jsonb_typeof(data) = 'object'),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  primary key (owner_id, id)
);
comment on table public.priorities is 'Research priorities. Version 1 collection: priorities.';

-- State and non-state actors (version 1 collection: actors)
create table public.actors (
  owner_id uuid not null default auth.uid() references auth.users (id) on delete cascade,
  id text not null check (char_length(id) between 1 and 200),
  name text not null,
  actor_type text,
  profile_id text,
  is_demo boolean not null default false,
  data jsonb not null default '{}'::jsonb check (jsonb_typeof(data) = 'object'),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  primary key (owner_id, id),
  foreign key (owner_id, profile_id) references public.profiles (owner_id, id) on delete set null (profile_id)
);
comment on table public.actors is 'State and non-state actors. Version 1 collection: actors.';
create index actors_profile_id_idx on public.actors (owner_id, profile_id);

-- Events, each with a classification (version 1 collection: events)
create table public.events (
  owner_id uuid not null default auth.uid() references auth.users (id) on delete cascade,
  id text not null check (char_length(id) between 1 and 200),
  title text not null,
  classification text not null,
  date date not null,
  profile_id text,
  theme text,
  lat numeric check (lat between -90 and 90),
  lon numeric check (lon between -180 and 180),
  probability numeric check (probability between 0 and 100),
  is_demo boolean not null default false,
  data jsonb not null default '{}'::jsonb check (jsonb_typeof(data) = 'object'),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  primary key (owner_id, id),
  foreign key (owner_id, profile_id) references public.profiles (owner_id, id) on delete set null (profile_id)
);
comment on table public.events is 'Events, each with a classification. Version 1 collection: events.';
create index events_profile_id_idx on public.events (owner_id, profile_id);

-- Relationships between profiles and actors (version 1 collection: relations)
create table public.relationships (
  owner_id uuid not null default auth.uid() references auth.users (id) on delete cascade,
  id text not null check (char_length(id) between 1 and 200),
  party_a_type text not null check (party_a_type in ('profile', 'actor')),
  party_a_id text not null,
  party_b_type text not null check (party_b_type in ('profile', 'actor')),
  party_b_id text not null,
  domain text,
  state text,
  is_demo boolean not null default false,
  data jsonb not null default '{}'::jsonb check (jsonb_typeof(data) = 'object'),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  primary key (owner_id, id)
);
comment on table public.relationships is 'Relationships between profiles and actors. Version 1 collection: relations.';

-- Early-warning and other indicators (version 1 collection: indicators)
create table public.indicators (
  owner_id uuid not null default auth.uid() references auth.users (id) on delete cascade,
  id text not null check (char_length(id) between 1 and 200),
  name text not null,
  kind text,
  profile_id text,
  status text,
  is_demo boolean not null default false,
  data jsonb not null default '{}'::jsonb check (jsonb_typeof(data) = 'object'),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  primary key (owner_id, id),
  foreign key (owner_id, profile_id) references public.profiles (owner_id, id) on delete set null (profile_id)
);
comment on table public.indicators is 'Early-warning and other indicators. Version 1 collection: indicators.';
create index indicators_profile_id_idx on public.indicators (owner_id, profile_id);

-- Scenarios with probabilities (version 1 collection: scenarios)
create table public.scenarios (
  owner_id uuid not null default auth.uid() references auth.users (id) on delete cascade,
  id text not null check (char_length(id) between 1 and 200),
  title text not null,
  scenario_set text,
  profile_id text,
  horizon date,
  probability numeric check (probability between 0 and 100),
  is_demo boolean not null default false,
  data jsonb not null default '{}'::jsonb check (jsonb_typeof(data) = 'object'),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  primary key (owner_id, id),
  foreign key (owner_id, profile_id) references public.profiles (owner_id, id) on delete set null (profile_id)
);
comment on table public.scenarios is 'Scenarios with probabilities. Version 1 collection: scenarios.';
create index scenarios_profile_id_idx on public.scenarios (owner_id, profile_id);

-- Forecasting models (version 1 collection: models)
create table public.models (
  owner_id uuid not null default auth.uid() references auth.users (id) on delete cascade,
  id text not null check (char_length(id) between 1 and 200),
  name text not null,
  target_id text,
  dataset_id text,
  is_demo boolean not null default false,
  data jsonb not null default '{}'::jsonb check (jsonb_typeof(data) = 'object'),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  primary key (owner_id, id),
  foreign key (owner_id, target_id) references public.targets (owner_id, id) on delete set null (target_id),
  foreign key (owner_id, dataset_id) references public.datasets (owner_id, id) on delete set null (dataset_id)
);
comment on table public.models is 'Forecasting models. Version 1 collection: models.';
create index models_target_id_idx on public.models (owner_id, target_id);
create index models_dataset_id_idx on public.models (owner_id, dataset_id);

-- Writing-studio documents (version 1 collection: documents)
create table public.documents (
  owner_id uuid not null default auth.uid() references auth.users (id) on delete cascade,
  id text not null check (char_length(id) between 1 and 200),
  title text not null,
  kind text,
  project_id text,
  status text,
  due date,
  is_demo boolean not null default false,
  data jsonb not null default '{}'::jsonb check (jsonb_typeof(data) = 'object'),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  primary key (owner_id, id),
  foreign key (owner_id, project_id) references public.projects (owner_id, id) on delete set null (project_id)
);
comment on table public.documents is 'Writing-studio documents. Version 1 collection: documents.';
create index documents_project_id_idx on public.documents (owner_id, project_id);

-- Goals and skills (version 1 collection: goals)
create table public.goals (
  owner_id uuid not null default auth.uid() references auth.users (id) on delete cascade,
  id text not null check (char_length(id) between 1 and 200),
  title text not null,
  area text,
  status text,
  due date,
  progress integer check (progress between 0 and 100),
  is_demo boolean not null default false,
  data jsonb not null default '{}'::jsonb check (jsonb_typeof(data) = 'object'),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  primary key (owner_id, id)
);
comment on table public.goals is 'Goals and skills. Version 1 collection: goals.';

-- Risk register (version 1 collection: risks)
create table public.risks (
  owner_id uuid not null default auth.uid() references auth.users (id) on delete cascade,
  id text not null check (char_length(id) between 1 and 200),
  title text not null,
  profile_id text,
  theme text,
  likelihood numeric,
  impact numeric,
  is_demo boolean not null default false,
  data jsonb not null default '{}'::jsonb check (jsonb_typeof(data) = 'object'),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  primary key (owner_id, id),
  foreign key (owner_id, profile_id) references public.profiles (owner_id, id) on delete set null (profile_id)
);
comment on table public.risks is 'Risk register. Version 1 collection: risks.';
create index risks_profile_id_idx on public.risks (owner_id, profile_id);

-- Theory lab applications (version 1 collection: theoryapps)
create table public.theory_applications (
  owner_id uuid not null default auth.uid() references auth.users (id) on delete cascade,
  id text not null check (char_length(id) between 1 and 200),
  case_name text not null,
  theory text,
  project_id text,
  is_demo boolean not null default false,
  data jsonb not null default '{}'::jsonb check (jsonb_typeof(data) = 'object'),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  primary key (owner_id, id),
  foreign key (owner_id, project_id) references public.projects (owner_id, id) on delete set null (project_id)
);
comment on table public.theory_applications is 'Theory lab applications. Version 1 collection: theoryapps.';
create index theory_applications_project_id_idx on public.theory_applications (owner_id, project_id);

-- Saved AI-assistant answers (labelled as AI output) (version 1 collection: aisaves)
create table public.ai_saves (
  owner_id uuid not null default auth.uid() references auth.users (id) on delete cascade,
  id text not null check (char_length(id) between 1 and 200),
  title text not null,
  is_demo boolean not null default false,
  data jsonb not null default '{}'::jsonb check (jsonb_typeof(data) = 'object'),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  primary key (owner_id, id)
);
comment on table public.ai_saves is 'Saved AI-assistant answers (labelled as AI output). Version 1 collection: aisaves.';
-- Activity log (version 1: meta/activity)
create table public.activity_log (
  owner_id uuid not null default auth.uid() references auth.users (id) on delete cascade,
  id bigint generated always as identity primary key,
  at timestamptz not null default now(),
  action text not null check (action in ('create', 'update', 'delete', 'import', 'restore', 'other')),
  table_name text,
  record_id text,
  label text
);
comment on table public.activity_log is 'Recent changes, shown on the dashboard. Version 1: meta/activity.';
create index activity_log_owner_at_idx on public.activity_log (owner_id, at desc);

-- Per-user settings (version 1: other meta documents)
create table public.settings (
  owner_id uuid not null default auth.uid() references auth.users (id) on delete cascade,
  key text not null check (char_length(key) between 1 and 100),
  value jsonb not null default '{}'::jsonb,
  updated_at timestamptz not null default now(),
  primary key (owner_id, key)
);
comment on table public.settings is 'Per-user settings. Version 1: meta collection.';

-- Keep updated_at current on every change
create function public.set_updated_at()
returns trigger
language plpgsql
set search_path = ''
as $$
begin
  new.updated_at = now();
  return new;
end;
$$;

create trigger projects_set_updated_at before update on public.projects for each row execute function public.set_updated_at();
create trigger sources_set_updated_at before update on public.sources for each row execute function public.set_updated_at();
create trigger profiles_set_updated_at before update on public.profiles for each row execute function public.set_updated_at();
create trigger datasets_set_updated_at before update on public.datasets for each row execute function public.set_updated_at();
create trigger targets_set_updated_at before update on public.targets for each row execute function public.set_updated_at();
create trigger notes_set_updated_at before update on public.notes for each row execute function public.set_updated_at();
create trigger timeline_set_updated_at before update on public.timeline for each row execute function public.set_updated_at();
create trigger priorities_set_updated_at before update on public.priorities for each row execute function public.set_updated_at();
create trigger actors_set_updated_at before update on public.actors for each row execute function public.set_updated_at();
create trigger events_set_updated_at before update on public.events for each row execute function public.set_updated_at();
create trigger relationships_set_updated_at before update on public.relationships for each row execute function public.set_updated_at();
create trigger indicators_set_updated_at before update on public.indicators for each row execute function public.set_updated_at();
create trigger scenarios_set_updated_at before update on public.scenarios for each row execute function public.set_updated_at();
create trigger models_set_updated_at before update on public.models for each row execute function public.set_updated_at();
create trigger documents_set_updated_at before update on public.documents for each row execute function public.set_updated_at();
create trigger goals_set_updated_at before update on public.goals for each row execute function public.set_updated_at();
create trigger risks_set_updated_at before update on public.risks for each row execute function public.set_updated_at();
create trigger theory_applications_set_updated_at before update on public.theory_applications for each row execute function public.set_updated_at();
create trigger ai_saves_set_updated_at before update on public.ai_saves for each row execute function public.set_updated_at();
create trigger settings_set_updated_at before update on public.settings for each row execute function public.set_updated_at();

-- Row-level security: each user sees and changes only their own rows

alter table public.projects enable row level security;
revoke all on public.projects from anon;
grant select, insert, update, delete on public.projects to authenticated;
create policy "Owners can read their own projects" on public.projects for select to authenticated using (owner_id = (select auth.uid()));
create policy "Owners can add their own projects" on public.projects for insert to authenticated with check (owner_id = (select auth.uid()));
create policy "Owners can change their own projects" on public.projects for update to authenticated using (owner_id = (select auth.uid())) with check (owner_id = (select auth.uid()));
create policy "Owners can delete their own projects" on public.projects for delete to authenticated using (owner_id = (select auth.uid()));

alter table public.sources enable row level security;
revoke all on public.sources from anon;
grant select, insert, update, delete on public.sources to authenticated;
create policy "Owners can read their own sources" on public.sources for select to authenticated using (owner_id = (select auth.uid()));
create policy "Owners can add their own sources" on public.sources for insert to authenticated with check (owner_id = (select auth.uid()));
create policy "Owners can change their own sources" on public.sources for update to authenticated using (owner_id = (select auth.uid())) with check (owner_id = (select auth.uid()));
create policy "Owners can delete their own sources" on public.sources for delete to authenticated using (owner_id = (select auth.uid()));

alter table public.profiles enable row level security;
revoke all on public.profiles from anon;
grant select, insert, update, delete on public.profiles to authenticated;
create policy "Owners can read their own profiles" on public.profiles for select to authenticated using (owner_id = (select auth.uid()));
create policy "Owners can add their own profiles" on public.profiles for insert to authenticated with check (owner_id = (select auth.uid()));
create policy "Owners can change their own profiles" on public.profiles for update to authenticated using (owner_id = (select auth.uid())) with check (owner_id = (select auth.uid()));
create policy "Owners can delete their own profiles" on public.profiles for delete to authenticated using (owner_id = (select auth.uid()));

alter table public.datasets enable row level security;
revoke all on public.datasets from anon;
grant select, insert, update, delete on public.datasets to authenticated;
create policy "Owners can read their own datasets" on public.datasets for select to authenticated using (owner_id = (select auth.uid()));
create policy "Owners can add their own datasets" on public.datasets for insert to authenticated with check (owner_id = (select auth.uid()));
create policy "Owners can change their own datasets" on public.datasets for update to authenticated using (owner_id = (select auth.uid())) with check (owner_id = (select auth.uid()));
create policy "Owners can delete their own datasets" on public.datasets for delete to authenticated using (owner_id = (select auth.uid()));

alter table public.targets enable row level security;
revoke all on public.targets from anon;
grant select, insert, update, delete on public.targets to authenticated;
create policy "Owners can read their own targets" on public.targets for select to authenticated using (owner_id = (select auth.uid()));
create policy "Owners can add their own targets" on public.targets for insert to authenticated with check (owner_id = (select auth.uid()));
create policy "Owners can change their own targets" on public.targets for update to authenticated using (owner_id = (select auth.uid())) with check (owner_id = (select auth.uid()));
create policy "Owners can delete their own targets" on public.targets for delete to authenticated using (owner_id = (select auth.uid()));

alter table public.notes enable row level security;
revoke all on public.notes from anon;
grant select, insert, update, delete on public.notes to authenticated;
create policy "Owners can read their own notes" on public.notes for select to authenticated using (owner_id = (select auth.uid()));
create policy "Owners can add their own notes" on public.notes for insert to authenticated with check (owner_id = (select auth.uid()));
create policy "Owners can change their own notes" on public.notes for update to authenticated using (owner_id = (select auth.uid())) with check (owner_id = (select auth.uid()));
create policy "Owners can delete their own notes" on public.notes for delete to authenticated using (owner_id = (select auth.uid()));

alter table public.timeline enable row level security;
revoke all on public.timeline from anon;
grant select, insert, update, delete on public.timeline to authenticated;
create policy "Owners can read their own timeline" on public.timeline for select to authenticated using (owner_id = (select auth.uid()));
create policy "Owners can add their own timeline" on public.timeline for insert to authenticated with check (owner_id = (select auth.uid()));
create policy "Owners can change their own timeline" on public.timeline for update to authenticated using (owner_id = (select auth.uid())) with check (owner_id = (select auth.uid()));
create policy "Owners can delete their own timeline" on public.timeline for delete to authenticated using (owner_id = (select auth.uid()));

alter table public.priorities enable row level security;
revoke all on public.priorities from anon;
grant select, insert, update, delete on public.priorities to authenticated;
create policy "Owners can read their own priorities" on public.priorities for select to authenticated using (owner_id = (select auth.uid()));
create policy "Owners can add their own priorities" on public.priorities for insert to authenticated with check (owner_id = (select auth.uid()));
create policy "Owners can change their own priorities" on public.priorities for update to authenticated using (owner_id = (select auth.uid())) with check (owner_id = (select auth.uid()));
create policy "Owners can delete their own priorities" on public.priorities for delete to authenticated using (owner_id = (select auth.uid()));

alter table public.actors enable row level security;
revoke all on public.actors from anon;
grant select, insert, update, delete on public.actors to authenticated;
create policy "Owners can read their own actors" on public.actors for select to authenticated using (owner_id = (select auth.uid()));
create policy "Owners can add their own actors" on public.actors for insert to authenticated with check (owner_id = (select auth.uid()));
create policy "Owners can change their own actors" on public.actors for update to authenticated using (owner_id = (select auth.uid())) with check (owner_id = (select auth.uid()));
create policy "Owners can delete their own actors" on public.actors for delete to authenticated using (owner_id = (select auth.uid()));

alter table public.events enable row level security;
revoke all on public.events from anon;
grant select, insert, update, delete on public.events to authenticated;
create policy "Owners can read their own events" on public.events for select to authenticated using (owner_id = (select auth.uid()));
create policy "Owners can add their own events" on public.events for insert to authenticated with check (owner_id = (select auth.uid()));
create policy "Owners can change their own events" on public.events for update to authenticated using (owner_id = (select auth.uid())) with check (owner_id = (select auth.uid()));
create policy "Owners can delete their own events" on public.events for delete to authenticated using (owner_id = (select auth.uid()));

alter table public.relationships enable row level security;
revoke all on public.relationships from anon;
grant select, insert, update, delete on public.relationships to authenticated;
create policy "Owners can read their own relationships" on public.relationships for select to authenticated using (owner_id = (select auth.uid()));
create policy "Owners can add their own relationships" on public.relationships for insert to authenticated with check (owner_id = (select auth.uid()));
create policy "Owners can change their own relationships" on public.relationships for update to authenticated using (owner_id = (select auth.uid())) with check (owner_id = (select auth.uid()));
create policy "Owners can delete their own relationships" on public.relationships for delete to authenticated using (owner_id = (select auth.uid()));

alter table public.indicators enable row level security;
revoke all on public.indicators from anon;
grant select, insert, update, delete on public.indicators to authenticated;
create policy "Owners can read their own indicators" on public.indicators for select to authenticated using (owner_id = (select auth.uid()));
create policy "Owners can add their own indicators" on public.indicators for insert to authenticated with check (owner_id = (select auth.uid()));
create policy "Owners can change their own indicators" on public.indicators for update to authenticated using (owner_id = (select auth.uid())) with check (owner_id = (select auth.uid()));
create policy "Owners can delete their own indicators" on public.indicators for delete to authenticated using (owner_id = (select auth.uid()));

alter table public.scenarios enable row level security;
revoke all on public.scenarios from anon;
grant select, insert, update, delete on public.scenarios to authenticated;
create policy "Owners can read their own scenarios" on public.scenarios for select to authenticated using (owner_id = (select auth.uid()));
create policy "Owners can add their own scenarios" on public.scenarios for insert to authenticated with check (owner_id = (select auth.uid()));
create policy "Owners can change their own scenarios" on public.scenarios for update to authenticated using (owner_id = (select auth.uid())) with check (owner_id = (select auth.uid()));
create policy "Owners can delete their own scenarios" on public.scenarios for delete to authenticated using (owner_id = (select auth.uid()));

alter table public.models enable row level security;
revoke all on public.models from anon;
grant select, insert, update, delete on public.models to authenticated;
create policy "Owners can read their own models" on public.models for select to authenticated using (owner_id = (select auth.uid()));
create policy "Owners can add their own models" on public.models for insert to authenticated with check (owner_id = (select auth.uid()));
create policy "Owners can change their own models" on public.models for update to authenticated using (owner_id = (select auth.uid())) with check (owner_id = (select auth.uid()));
create policy "Owners can delete their own models" on public.models for delete to authenticated using (owner_id = (select auth.uid()));

alter table public.documents enable row level security;
revoke all on public.documents from anon;
grant select, insert, update, delete on public.documents to authenticated;
create policy "Owners can read their own documents" on public.documents for select to authenticated using (owner_id = (select auth.uid()));
create policy "Owners can add their own documents" on public.documents for insert to authenticated with check (owner_id = (select auth.uid()));
create policy "Owners can change their own documents" on public.documents for update to authenticated using (owner_id = (select auth.uid())) with check (owner_id = (select auth.uid()));
create policy "Owners can delete their own documents" on public.documents for delete to authenticated using (owner_id = (select auth.uid()));

alter table public.goals enable row level security;
revoke all on public.goals from anon;
grant select, insert, update, delete on public.goals to authenticated;
create policy "Owners can read their own goals" on public.goals for select to authenticated using (owner_id = (select auth.uid()));
create policy "Owners can add their own goals" on public.goals for insert to authenticated with check (owner_id = (select auth.uid()));
create policy "Owners can change their own goals" on public.goals for update to authenticated using (owner_id = (select auth.uid())) with check (owner_id = (select auth.uid()));
create policy "Owners can delete their own goals" on public.goals for delete to authenticated using (owner_id = (select auth.uid()));

alter table public.risks enable row level security;
revoke all on public.risks from anon;
grant select, insert, update, delete on public.risks to authenticated;
create policy "Owners can read their own risks" on public.risks for select to authenticated using (owner_id = (select auth.uid()));
create policy "Owners can add their own risks" on public.risks for insert to authenticated with check (owner_id = (select auth.uid()));
create policy "Owners can change their own risks" on public.risks for update to authenticated using (owner_id = (select auth.uid())) with check (owner_id = (select auth.uid()));
create policy "Owners can delete their own risks" on public.risks for delete to authenticated using (owner_id = (select auth.uid()));

alter table public.theory_applications enable row level security;
revoke all on public.theory_applications from anon;
grant select, insert, update, delete on public.theory_applications to authenticated;
create policy "Owners can read their own theory_applications" on public.theory_applications for select to authenticated using (owner_id = (select auth.uid()));
create policy "Owners can add their own theory_applications" on public.theory_applications for insert to authenticated with check (owner_id = (select auth.uid()));
create policy "Owners can change their own theory_applications" on public.theory_applications for update to authenticated using (owner_id = (select auth.uid())) with check (owner_id = (select auth.uid()));
create policy "Owners can delete their own theory_applications" on public.theory_applications for delete to authenticated using (owner_id = (select auth.uid()));

alter table public.ai_saves enable row level security;
revoke all on public.ai_saves from anon;
grant select, insert, update, delete on public.ai_saves to authenticated;
create policy "Owners can read their own ai_saves" on public.ai_saves for select to authenticated using (owner_id = (select auth.uid()));
create policy "Owners can add their own ai_saves" on public.ai_saves for insert to authenticated with check (owner_id = (select auth.uid()));
create policy "Owners can change their own ai_saves" on public.ai_saves for update to authenticated using (owner_id = (select auth.uid())) with check (owner_id = (select auth.uid()));
create policy "Owners can delete their own ai_saves" on public.ai_saves for delete to authenticated using (owner_id = (select auth.uid()));

alter table public.activity_log enable row level security;
revoke all on public.activity_log from anon;
grant select, insert, update, delete on public.activity_log to authenticated;
create policy "Owners can read their own activity_log" on public.activity_log for select to authenticated using (owner_id = (select auth.uid()));
create policy "Owners can add their own activity_log" on public.activity_log for insert to authenticated with check (owner_id = (select auth.uid()));
create policy "Owners can change their own activity_log" on public.activity_log for update to authenticated using (owner_id = (select auth.uid())) with check (owner_id = (select auth.uid()));
create policy "Owners can delete their own activity_log" on public.activity_log for delete to authenticated using (owner_id = (select auth.uid()));

alter table public.settings enable row level security;
revoke all on public.settings from anon;
grant select, insert, update, delete on public.settings to authenticated;
create policy "Owners can read their own settings" on public.settings for select to authenticated using (owner_id = (select auth.uid()));
create policy "Owners can add their own settings" on public.settings for insert to authenticated with check (owner_id = (select auth.uid()));
create policy "Owners can change their own settings" on public.settings for update to authenticated using (owner_id = (select auth.uid())) with check (owner_id = (select auth.uid()));
create policy "Owners can delete their own settings" on public.settings for delete to authenticated using (owner_id = (select auth.uid()));
