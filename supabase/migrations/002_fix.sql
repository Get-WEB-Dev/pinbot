create table if not exists public.sources (
  id uuid primary key default gen_random_uuid(),
  name text not null,
  url text not null unique,
  status text default 'active',
  last_scanned timestamptz,
  created_at timestamptz default now()
);

alter table public.sources enable row level security;
drop policy if exists sources_admin on public.sources;
create policy sources_admin on public.sources for all
  using (public.is_admin()) with check (public.is_admin());

grant select, insert, update, delete on public.sources to authenticated, service_role;

alter table public.pins
  add column if not exists verified boolean default false,
  add column if not exists verification jsonb;