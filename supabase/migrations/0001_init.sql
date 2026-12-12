-- Sgrìobh: initial schema (BUILD-HANDOFF section 9).
-- Run once in the Supabase SQL editor of the London (eu-west-2) project.
-- Note: highlights use start_pos / end_pos because "end" is a reserved word in SQL.
--
-- Everything lives in its own schema, "sgriobh", so it shares the nat5-reading
-- Supabase project (London) without touching any of nat5-reading's tables.

create schema if not exists sgriobh;
set search_path to sgriobh, public;
-- Run supabase/setup_db.py (it creates the sgriobh_app user first).

create type lesson_stage as enum
  ('setup', 'choosing', 'writing', 'locked', 'proofreading', 'correcting', 'ended');
create type integrity_type as enum ('fullscreen_exit', 'tab_hidden', 'paste_blocked', 'burst');
create type writer_response as enum ('fixed', 'not_wrong', 'unaddressed');
create type score_version as enum ('draft', 'corrected');
create type chart_kind as enum ('official', 'corrected', 'both');

create table classes (
  id uuid primary key default gen_random_uuid(),
  name text not null,
  class_code text not null unique,
  created_at timestamptz not null default now()
);

create table pupils (
  id uuid primary key default gen_random_uuid(),
  class_id uuid not null references classes(id) on delete cascade,
  first_name text not null,
  pin_hash text,
  pin_reset_required boolean not null default true,
  active boolean not null default true,
  unique (class_id, first_name)
);

create table devices (
  id uuid primary key default gen_random_uuid(),
  pupil_id uuid not null references pupils(id) on delete cascade,
  token_hash text not null unique,
  created_at timestamptz not null default now(),
  last_seen timestamptz not null default now()
);

create table anon_names (
  id uuid primary key default gen_random_uuid(),
  class_id uuid not null references classes(id) on delete cascade,
  name text not null,
  active boolean not null default true
);

create table aims (
  id uuid primary key default gen_random_uuid(),
  class_id uuid not null references classes(id) on delete cascade,
  seq int not null,
  wording text not null,
  aim_pct numeric not null default 83,
  started_on date not null default current_date,
  combined_prev_tag text,
  new_chart boolean not null default false,
  unique (class_id, seq)
);

create table tags (
  id uuid primary key default gen_random_uuid(),
  aim_id uuid not null references aims(id) on delete cascade,
  label text not null,
  colour text not null,
  sort int not null default 0,
  is_combined boolean not null default false
);

create table lessons (
  id uuid primary key default gen_random_uuid(),
  class_id uuid not null references classes(id) on delete cascade,
  aim_id uuid not null references aims(id),
  date date not null default current_date,
  label text,
  stage lesson_stage not null default 'setup',
  started_at timestamptz,
  duration_s int not null default 900,
  paused boolean not null default false,
  paused_at timestamptz,
  paused_total_s int not null default 0,
  practice_text_on boolean not null default false,
  fix_box_on boolean not null default false,
  spellcheck_on boolean not null default true,
  show_pupil_chart boolean not null default true
);

create table prompts (
  id uuid primary key default gen_random_uuid(),
  lesson_id uuid not null references lessons(id) on delete cascade,
  letter text not null,
  text text not null,
  kind text
);

create table pieces (
  id uuid primary key default gen_random_uuid(),
  lesson_id uuid not null references lessons(id) on delete cascade,
  pupil_id uuid not null references pupils(id) on delete cascade,
  anon_name text,
  prompt_id uuid references prompts(id),
  own_title text,
  title text,
  continued_from uuid references pieces(id),
  draft_text text not null default '',
  draft_saved_at timestamptz,
  locked_at timestamptz,
  extra_time_s int not null default 0,
  final_text text,
  submitted_at timestamptz,
  no_mistakes_found boolean not null default false,
  unique (lesson_id, pupil_id)
);

create table input_log (
  id bigint generated always as identity primary key,
  piece_id uuid not null references pieces(id) on delete cascade,
  batch jsonb not null,
  created_at timestamptz not null default now()
);

create table integrity_events (
  id bigint generated always as identity primary key,
  piece_id uuid not null references pieces(id) on delete cascade,
  type integrity_type not null,
  started_at timestamptz not null default now(),
  duration_s numeric,
  detail jsonb
);

create table reviews (
  id uuid primary key default gen_random_uuid(),
  lesson_id uuid not null references lessons(id) on delete cascade,
  reviewer_piece_id uuid not null references pieces(id) on delete cascade,
  target_piece_id uuid not null references pieces(id) on delete cascade,
  submitted_at timestamptz,
  unique (lesson_id, reviewer_piece_id)
);

create table highlights (
  id uuid primary key default gen_random_uuid(),
  review_id uuid not null references reviews(id) on delete cascade,
  start_pos int not null,
  end_pos int not null,
  quote text not null,
  tag_id uuid references tags(id),
  suggestion text,
  writer_response writer_response,
  replacement text,
  check (end_pos > start_pos)
);

create table scores (
  id uuid primary key default gen_random_uuid(),
  piece_id uuid not null references pieces(id) on delete cascade,
  version score_version not null,
  sc1 boolean,
  sc2 boolean,
  sc3 boolean,
  met smallint check (met in (0, 1)),
  scored_at timestamptz not null default now(),
  unique (piece_id, version)
);

create table annotations (
  id uuid primary key default gen_random_uuid(),
  class_id uuid not null references classes(id) on delete cascade,
  date date not null,
  text text not null,
  chart chart_kind not null default 'both',
  auto boolean not null default false
);

create table custom_words (
  id uuid primary key default gen_random_uuid(),
  class_id uuid not null references classes(id) on delete cascade,
  word text not null,
  unique (class_id, word)
);

-- Baseline run-chart points recorded on paper before the app (section 6).
create table baseline_points (
  id uuid primary key default gen_random_uuid(),
  class_id uuid not null references classes(id) on delete cascade,
  date date not null,
  present int not null,
  achieving int not null
);

create index on pieces (lesson_id);
create index on highlights (review_id);
create index on integrity_events (piece_id);
create index on input_log (piece_id);

-- Access: the app connects as its own database user, "sgriobh_app" (created
-- with a password by the setup script, never in this file). That user can
-- only see this schema. Row-level security is on, with a policy for
-- sgriobh_app only, so Supabase's public anon/authenticated keys get nothing.
do $$
declare t text;
begin
  foreach t in array array['classes','pupils','devices','anon_names','aims','tags',
    'lessons','prompts','pieces','input_log','integrity_events','reviews',
    'highlights','scores','annotations','custom_words','baseline_points']
  loop
    execute format('alter table sgriobh.%I enable row level security', t);
    execute format('create policy app_all on sgriobh.%I for all to sgriobh_app using (true) with check (true)', t);
  end loop;
end $$;

revoke all on schema sgriobh from public;
grant usage on schema sgriobh to sgriobh_app;
grant select, insert, update, delete on all tables in schema sgriobh to sgriobh_app;
grant usage, select on all sequences in schema sgriobh to sgriobh_app;
alter role sgriobh_app set search_path = sgriobh;

-- 90-day purge of integrity logs (section 10). Called by the app on teacher login.
create or replace function sgriobh.purge_old_integrity_events() returns void
language sql as $$
  delete from sgriobh.integrity_events where started_at < now() - interval '90 days';
$$;
grant execute on function sgriobh.purge_old_integrity_events() to sgriobh_app;
