-- Details the app needs beyond the section 9 data model.
set search_path to sgriobh, public;

-- Correct mode: an edit can widen to the whole sentence, so keep its range.
alter table highlights add column edit_start int, add column edit_end int;

-- Class-level settings (must-haves, faclan-sreatha chips, default timer, median re-base…).
alter table classes add column settings jsonb not null default '{}'::jsonb;

-- Typing replay: skip deltas already stored (resent after a dropped connection).
alter table pieces add column last_delta_t bigint not null default 0;

-- The same integrity event can be resent; store it once.
create unique index integrity_once on integrity_events (piece_id, type, started_at);

-- One review per target piece per lesson.
create unique index review_target_once on reviews (lesson_id, target_piece_id);
