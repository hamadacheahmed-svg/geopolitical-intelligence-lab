-- Minimal stand-in for the parts of Supabase that the migrations rely on, so the security tests can run
-- against plain PostgreSQL in CI. Mirrors Supabase: roles anon, authenticated and service_role, auth.users, and
-- auth.uid() reading the signed-in user's id from the request's JWT claims.
-- Never run this file on the real Supabase project.

create role anon nologin;
create role authenticated nologin;
create role service_role nologin bypassrls;
grant usage on schema public to anon, authenticated, service_role;

create schema auth;
grant usage on schema auth to anon, authenticated;
create table auth.users (id uuid primary key, email text);

create function auth.uid() returns uuid
language sql stable
as $$
  select coalesce(
    nullif(current_setting('request.jwt.claim.sub', true), ''),
    (nullif(current_setting('request.jwt.claims', true), '')::jsonb ->> 'sub')
  )::uuid
$$;
grant execute on function auth.uid() to anon, authenticated;
