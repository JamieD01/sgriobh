-- Test class from BUILD-HANDOFF section 15, plus TA1, its tags and the 8 starter names.
set search_path to sgriobh, public;
-- Safe to run once after 0001_init.sql.

with c as (
  insert into classes (name, class_code) values ('TEST', 'TEST01') returning id
), p as (
  insert into pupils (class_id, first_name)
  select c.id, n from c, unnest(array['Eilidh','Calum','Mòrag','Ruairidh','Seonag','Iain']) n
), a as (
  insert into anon_names (class_id, name)
  select c.id, n from c, unnest(array['Ròn Spòrsail','Dòbhran Dàna','Muc Mhòr','Cat Crosta',
    'Feòrag Fhiadhaich','Gobhar Ghlic','Caora Chaoimhneil','Faoileag Fhuadain']) n
), aim as (
  insert into aims (class_id, seq, wording, started_on)
  select c.id, 1,
    'By 18 Dec 2026, 5 of 6 pupils use capital letters, full stops and commas correctly to separate sentences in independent writing.',
    '2026-11-17'
  from c returning id
), t as (
  insert into tags (aim_id, label, colour, sort)
  select aim.id, x.label, x.colour, x.sort from aim, (values
    ('Litir mhòr', '#E0584A', 1),
    ('Stad-phuing', '#1A9E9A', 2),
    ('Cromag an àite stad', '#7B5CD6', 3),
    ('Seantans a'' ruith', '#7B5CD6', 4),
    ('Cromag a dhìth', '#E08A1E', 5),
    ('Cainnt “ ”', '#2D7FB8', 6)) as x(label, colour, sort)
)
insert into baseline_points (class_id, date, present, achieving)
select c.id, d::date, 6, a from c, (values
  ('2026-11-17', 1), ('2026-11-19', 1), ('2026-11-20', 1),
  ('2026-11-27', 3), ('2026-12-01', 6), ('2026-12-04', 6)) as v(d, a);
