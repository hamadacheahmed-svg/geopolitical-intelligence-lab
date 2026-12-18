-- DRAFT ONLY. Proposed schema for the 1926-2026 historical database.
-- Kept in docs/ on purpose: it is not a migration and must not be applied until Med approves
-- the architecture (docs/gil/history/ARCHITECTURE.md). Names use the hist_ prefix so they
-- cannot collide with the production ew_ tables.

create type hist_evidence as enum
  ('verified_dataset', 'preliminary_dataset', 'external_reporting', 'analytical_judgement', 'model_forecast');
create type hist_licence_class as enum
  ('open-commercial', 'open-sharealike', 'noncommercial-public', 'research-only', 'restricted', 'unknown');

create table hist_source (
  id            text primary key,              -- same ids as pipeline/ewlab/history/sources.json
  name          text not null,
  owner         text not null,
  licence_class hist_licence_class not null,
  tier          char(1) not null check (tier in ('A', 'B', 'C', 'D')),
  citation      text not null
);

create table hist_source_release (
  id            bigint generated always as identity primary key,
  source_id     text not null references hist_source (id),
  version       text,
  url           text not null,
  sha256        char(64) not null,
  bytes         bigint,
  released_on   date,                          -- owner's publication date (server date if none)
  retrieved_at  timestamptz not null,
  licence_name  text not null,
  public_ok     boolean not null default false, -- computed by ewlab.history.licence (publish_derived)
  unique (source_id, sha256)
);

create table hist_entity (
  id    bigint generated always as identity primary key,
  kind  text not null check (kind in ('state', 'non_state_actor', 'organisation', 'region')),
  name  text not null
);

create table hist_entity_spell (
  entity_id  bigint not null references hist_entity (id),
  gw_code    int,
  cow_code   int,
  iso3       char(3),
  valid_from date not null,
  valid_to   date,                               -- null = still exists
  check (valid_to is null or valid_to >= valid_from)
);

create table hist_definition (
  id          text primary key,                  -- e.g. 'coup_attempt.powell_thyne'
  category    char(2) not null check (category in ('PI', 'IS', 'PV', 'EC', 'EL')),
  source_id   text not null references hist_source (id),
  definition  text not null,
  threshold   text
);

create table hist_event (
  id                 bigint generated always as identity primary key,
  definition_id      text not null references hist_definition (id),
  start_date         date not null,
  start_precision    text not null check (start_precision in ('day', 'month', 'year')),
  end_date           date,
  location_entity_id bigint references hist_entity (id),
  intensity          numeric,
  release_id         bigint not null references hist_source_release (id),
  source_record_id   text,
  evidence_class     hist_evidence not null,
  available_from     date not null               -- when this record could first be known
);

create table hist_event_party (
  event_id  bigint not null references hist_event (id) on delete cascade,
  entity_id bigint not null references hist_entity (id),
  side      text,
  role      text check (role in ('primary', 'supporting', 'sender', 'target', 'location'))
);

create table hist_indicator (
  id          text primary key,                  -- e.g. 'vdem.v2x_polyarchy'
  source_id   text not null references hist_source (id),
  label       text not null,
  unit        text
);

create table hist_indicator_value (
  entity_id      bigint not null references hist_entity (id),
  indicator_id   text not null references hist_indicator (id),
  ref_year       int not null check (ref_year between 1700 and 2100),
  ref_month      int check (ref_month between 1 and 12),
  value          double precision,
  release_id     bigint not null references hist_source_release (id),
  available_from date not null,
  primary key (entity_id, indicator_id, ref_year, ref_month, release_id)
);

create table hist_experiment (
  id               text primary key,             -- 'HX001'
  protocol_version text not null,
  code_commit      text not null,
  release_ids      bigint[] not null,
  status           text not null check (status in ('registered', 'run', 'reported', 'withdrawn')),
  result_summary   jsonb
);

-- Leakage guard used by every panel query: values as they were known on :as_of.
-- select ... from hist_indicator_value v where v.available_from <= :as_of
--   and v.release_id = (select max(release_id) from hist_indicator_value w
--                       where w.entity_id = v.entity_id and w.indicator_id = v.indicator_id
--                         and w.ref_year = v.ref_year and w.available_from <= :as_of);

alter table hist_source enable row level security;
alter table hist_source_release enable row level security;
alter table hist_entity enable row level security;
alter table hist_entity_spell enable row level security;
alter table hist_definition enable row level security;
alter table hist_event enable row level security;
alter table hist_event_party enable row level security;
alter table hist_indicator enable row level security;
alter table hist_indicator_value enable row level security;
alter table hist_experiment enable row level security;
-- Public read policies would be added only on views filtered by public_ok = true.
