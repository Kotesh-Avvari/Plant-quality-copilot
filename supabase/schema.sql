-- Plant Quality Copilot — Supabase / Postgres schema
-- Run in Supabase SQL editor (or psql). Auth: Supabase email OTP / magic link.
-- Roles: view = SELECT only; edit = lines/checkpoints/incidents/workflow;
--        admin = everything incl. people/roles/thresholds. Admin can promote admins.

create extension if not exists pgcrypto;

create type public.app_role as enum ('view', 'edit', 'admin');
create type public.workflow_step as enum
  ('detected','acknowledge','containment','capa','lesson','closure','closed');

create table public.profiles (
  id uuid primary key references auth.users(id) on delete cascade,
  email text not null unique,
  name text not null default '',
  role public.app_role not null default 'view',
  active boolean not null default true,
  created_at timestamptz not null default now()
);

create table public.lines (
  id uuid primary key default gen_random_uuid(),
  code text not null unique,               -- SPR4.1 / SPR8 / FS1 / ESA4.0 / new lines
  name text not null default '',
  limit_percent numeric not null default 2.0,
  ack_minutes int not null default 30,
  active boolean not null default true,
  created_by uuid references public.profiles(id),
  created_at timestamptz not null default now()
);

create table public.stations (
  id uuid primary key default gen_random_uuid(),
  line_id uuid not null references public.lines(id) on delete cascade,
  code text not null,                      -- OP10, OP12, ...
  name text not null default '',
  position int not null default 0,
  is_checkpoint boolean not null default false,
  unique (line_id, code)
);

-- Org chart: who is responsible per line + role (replaces config/org_chart.csv)
create table public.org_chart (
  id uuid primary key default gen_random_uuid(),
  line_id uuid references public.lines(id) on delete cascade,  -- null = all lines
  role text not null check (role in
    ('line_owner','shift_quality_lead','quality_engineer','quality_manager','admin')),
  name text not null default '',
  email text not null,
  escalation_order int not null default 1,
  ack_minutes int not null default 30,
  active boolean not null default true
);

create table public.incidents (
  id text primary key,                     -- INC-001
  line_id uuid not null references public.lines(id),
  defect text not null,
  rate_percent numeric,
  limit_percent numeric not null default 2.0,
  summary text not null default '',
  failure_tree jsonb not null default '{}'::jsonb,  -- {title, branches[], reading}
  current_step public.workflow_step not null default 'detected',
  detected_at timestamptz not null default now(),
  closed_at timestamptz
);

create table public.workflow_events (
  id uuid primary key default gen_random_uuid(),
  incident_id text not null references public.incidents(id) on delete cascade,
  step public.workflow_step not null,
  actor_email text not null,
  note text not null default '',
  emailed_to text[] not null default '{}',
  created_at timestamptz not null default now()
);

create table public.lessons (
  id uuid primary key default gen_random_uuid(),
  incident_id text references public.incidents(id),
  line_id uuid references public.lines(id),
  title text not null,
  body text not null default '',
  created_by uuid references public.profiles(id),
  created_at timestamptz not null default now()
);

create table public.audit_log (
  id bigint generated always as identity primary key,
  actor_email text not null default '',
  action text not null,
  detail jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default now()
);

-- Seed lines + routing (every role: Kotesh Avvari + Bharath K)
insert into public.lines (code) values ('SPR4.1'),('SPR8'),('FS1'),('ESA4.0')
on conflict (code) do nothing;
insert into public.org_chart (line_id, role, name, email, escalation_order)
select l.id, r.role, p.name, p.email, r.ord
from public.lines l
cross join (values
  ('line_owner',1),('shift_quality_lead',2),('quality_engineer',3),('quality_manager',4)
) as r(role, ord)
cross join (values
  ('Kotesh Avvari','avvari.kotesh@ranegroup.com'),('Bharath K','k.bharath-contr@ranegroup.com')
) as p(name, email);

-- Role helpers
create or replace function public.my_role() returns public.app_role
language sql stable security definer set search_path = public as
$$ select role from public.profiles where id = auth.uid() and active $$;
create or replace function public.is_admin() returns boolean
language sql stable as $$ select public.my_role() = 'admin' $$;
create or replace function public.can_edit() returns boolean
language sql stable as $$ select public.my_role() in ('edit','admin') $$;

-- New auth user -> profile (view by default; admin promotes).
-- First admin: after signing up once, run:
--   update public.profiles set role='admin' where email in ('avvari.kotesh@ranegroup.com','k.bharath-contr@ranegroup.com');
create or replace function public.handle_new_user() returns trigger
language plpgsql security definer set search_path = public as $$
begin
  insert into public.profiles (id, email) values (new.id, new.email)
  on conflict (id) do nothing;
  return new;
end $$;
drop trigger if exists on_auth_user_created on auth.users;
create trigger on_auth_user_created after insert on auth.users
  for each row execute function public.handle_new_user();

-- Row Level Security
alter table public.profiles enable row level security;
alter table public.lines enable row level security;
alter table public.stations enable row level security;
alter table public.org_chart enable row level security;
alter table public.incidents enable row level security;
alter table public.workflow_events enable row level security;
alter table public.lessons enable row level security;
alter table public.audit_log enable row level security;

create policy "read all" on public.profiles for select to authenticated using (true);
create policy "admin manages people" on public.profiles for all to authenticated
  using (public.is_admin()) with check (public.is_admin());

create policy "read lines" on public.lines for select to authenticated using (true);
create policy "edit lines" on public.lines for insert to authenticated with check (public.can_edit());
create policy "update lines" on public.lines for update to authenticated
  using (public.can_edit()) with check (public.can_edit());
create policy "admin deletes lines" on public.lines for delete to authenticated using (public.is_admin());

create policy "read stations" on public.stations for select to authenticated using (true);
create policy "edit stations" on public.stations for all to authenticated
  using (public.can_edit()) with check (public.can_edit());

create policy "read org" on public.org_chart for select to authenticated using (true);
create policy "admin org" on public.org_chart for all to authenticated
  using (public.is_admin()) with check (public.is_admin());

create policy "read incidents" on public.incidents for select to authenticated using (true);
create policy "edit incidents" on public.incidents for all to authenticated
  using (public.can_edit()) with check (public.can_edit());

create policy "read workflow" on public.workflow_events for select to authenticated using (true);
create policy "edit workflow" on public.workflow_events for insert to authenticated
  with check (public.can_edit());

create policy "read lessons" on public.lessons for select to authenticated using (true);
create policy "edit lessons" on public.lessons for all to authenticated
  using (public.can_edit()) with check (public.can_edit());

create policy "read audit" on public.audit_log for select to authenticated using (public.is_admin());
create policy "write audit" on public.audit_log for insert to authenticated with check (true);
-- No update/delete policy on audit_log: append-only for app users.
