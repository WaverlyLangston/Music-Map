-- Tuned in: per-user saves (stars, attended marks, "Did you go?" state), one row per (user, event).
-- Shape matches app/src/state/saves.ts SaveRow. Run once in the Supabase SQL editor (see supabase/README.md).
-- Safe to re-run: every statement is idempotent.

create table if not exists public.user_events (
  user_id         uuid        not null default auth.uid() references auth.users (id) on delete cascade,
  event_id        text        not null,
  starred_at      timestamptz,
  attended        boolean,
  attended_set_at timestamptz,
  prompt_state    text        check (prompt_state in ('pending', 'asked', 'later')),
  snapshot        jsonb,
  updated_at      timestamptz not null default now(),
  primary key (user_id, event_id)
);

comment on table public.user_events is 'Tuned in saves: one row per user and event (stars, attended, prompt state, snapshot).';

-- Row-level security: each signed-in user reads and writes only their own rows. The anon role gets nothing.
alter table public.user_events enable row level security;

drop policy if exists "user_events select own" on public.user_events;
create policy "user_events select own" on public.user_events
  for select to authenticated using (auth.uid() = user_id);

drop policy if exists "user_events insert own" on public.user_events;
create policy "user_events insert own" on public.user_events
  for insert to authenticated with check (auth.uid() = user_id);

drop policy if exists "user_events update own" on public.user_events;
create policy "user_events update own" on public.user_events
  for update to authenticated using (auth.uid() = user_id) with check (auth.uid() = user_id);

drop policy if exists "user_events delete own" on public.user_events;
create policy "user_events delete own" on public.user_events
  for delete to authenticated using (auth.uid() = user_id);

grant select, insert, update, delete on public.user_events to authenticated;
revoke all on public.user_events from anon;

-- updated_at: set on every update.
create or replace function public.user_events_touch_updated_at()
returns trigger
language plpgsql
set search_path = ''
as $$
begin
  new.updated_at := now();
  return new;
end;
$$;

drop trigger if exists user_events_touch_updated_at on public.user_events;
create trigger user_events_touch_updated_at
  before update on public.user_events
  for each row execute function public.user_events_touch_updated_at();
