create extension if not exists pgcrypto;

-- Admins
create table if not exists public.pinbot_admins (
  user_id uuid primary key references auth.users(id) on delete cascade,
  created_at timestamptz not null default now()
);

-- Extra columns on existing tables (safe to re-run)
alter table public.topics
  add column if not exists title text,
  add column if not exists category text,
  add column if not exists risk text default 'low',
  add column if not exists template text,
  add column if not exists source_name text,
  add column if not exists source_url text,
  add column if not exists excerpt text,
  add column if not exists last_used timestamptz,
  add column if not exists status text default 'active',
  add column if not exists fingerprint text,
  add column if not exists created_at timestamptz default now();

alter table public.pins
  add column if not exists topic_id uuid,
  add column if not exists pin_title text,
  add column if not exists pin_description text,
  add column if not exists link text,
  add column if not exists payload jsonb,
  add column if not exists image_url text,
  add column if not exists risk text default 'low',
  add column if not exists status text default 'pending_review',
  add column if not exists pinterest_pin_id text,
  add column if not exists error text,
  add column if not exists keywords text[],
  add column if not exists title_fingerprint text,
  add column if not exists scheduled_for timestamptz,
  add column if not exists approved_at timestamptz,
  add column if not exists created_at timestamptz default now(),
  add column if not exists published_at timestamptz;

alter table public.logs
  add column if not exists level text default 'info',
  add column if not exists message text,
  add column if not exists created_at timestamptz default now();

-- Admin check used by policies
create or replace function public.is_admin()
returns boolean language sql stable security definer set search_path = public as $$
  select exists (select 1 from public.pinbot_admins where user_id = auth.uid());
$$;

-- Row Level Security
alter table public.pinbot_admins enable row level security;
alter table public.topics enable row level security;
alter table public.pins enable row level security;
alter table public.logs enable row level security;
alter table public.tokens enable row level security;  -- no policies = browser can never read it

drop policy if exists admins_self on public.pinbot_admins;
create policy admins_self on public.pinbot_admins for select using (user_id = auth.uid());

drop policy if exists topics_admin on public.topics;
create policy topics_admin on public.topics for all using (public.is_admin()) with check (public.is_admin());

drop policy if exists pins_admin on public.pins;
create policy pins_admin on public.pins for all using (public.is_admin()) with check (public.is_admin());

drop policy if exists logs_admin on public.logs;
create policy logs_admin on public.logs for select using (public.is_admin());

-- Storage bucket for Pin images (public read, writes only via service key)
insert into storage.buckets (id, name, public)
values ('posters', 'posters', true)
on conflict (id) do nothing;