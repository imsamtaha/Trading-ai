create table if not exists public.atlas_user_broker_profiles (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null default auth.uid() references auth.users(id) on delete cascade,
  broker_id text not null check (broker_id in ('binance_usdm_futures', 'fxpro_mt5')),
  label text not null check (char_length(trim(label)) between 1 and 60),
  account_identifier text not null check (char_length(trim(account_identifier)) between 1 and 120),
  server text,
  environment text not null default 'DEMO' check (environment in ('DEMO', 'LIVE')),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create index if not exists atlas_user_broker_profiles_owner_created_idx
  on public.atlas_user_broker_profiles(user_id, created_at desc);

alter table public.atlas_user_broker_profiles enable row level security;
revoke all on table public.atlas_user_broker_profiles from public, anon;
grant select, insert, update, delete on table public.atlas_user_broker_profiles to authenticated;

create policy atlas_user_broker_profiles_owner_all
  on public.atlas_user_broker_profiles
  for all to authenticated
  using ((select auth.uid()) = user_id)
  with check ((select auth.uid()) = user_id);

comment on table public.atlas_user_broker_profiles is
  'Per-user broker account labels and identifiers only. Never store passwords, API keys, or other broker secrets in this table.';
