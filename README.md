# Sgrìobh

Writing and anonymous peer-proofreading app for an S2 Gàidhlig (GME) class.
Full brief: `docs/BUILD-HANDOFF.md`. Mock-ups: `docs/Sgriobh-mockups.pdf`.

- Pupils: the app URL. Teacher: `<app URL>/tidsear`.
- Database: the nat5-reading Supabase project (London, eu-west-2), in its own `sgriobh` schema.
  The app logs in as its own database user, `sgriobh_app`, which can only see that schema
  (checked: it can read none of nat5-reading's tables).
- Secrets (`.streamlit/secrets.toml`, never committed): `DATABASE_URL`, `TEACHER_PASSWORD`.
  On Streamlit Cloud, paste the same two lines into the app's Settings → Secrets.

## Status (13 Dec 2026)

**Live:** pupils at <https://sgriobh.streamlit.app>, teacher at <https://sgriobh.streamlit.app/tidsear>.
The repo is public (Streamlit Cloud could not see it while private); no secrets or pupil names are in it.
Every screen now follows the mock-ups (`docs/Sgriobh-mockups.pdf`).

Speed note: the app runs in the USA and the database is in London, so each database call crosses
the Atlantic. The pupil page refreshes every 3 s with one or two queries; keep it that way
(an earlier version made ~10 calls per refresh and the writing box never appeared).

All milestones M0–M8 are built and were run end to end on a local test server against
the real London database, with the TEST class (code `TEST01`).

Tested and working:
- Login: class code → name → PIN set by the teacher (Sgoilearan tab), checked as soon as the 4th digit is entered; device remembered after reload; teacher remembered too
- Choose screen (prompts, own title, continue a story), waiting dots
- Write: Gaelic spell check (all six words from brief section 7 give the right first suggestion),
  accent buttons, autosave every 2 s, word count, paste blocked + logged, burst flag, typing replay
- Server timer: auto-lock at 0:00, +2/+5 extra time, pause shifts every end time, Ruairidh (+5) locks last
- Teacher moves on early: confirm dialog names who isn't done; drafts lock; circle built
- Absent pupil left out of the circle; 2 writers swap; 1 writer → no circle, teacher warned
- Proofread: tap a word or drag (snaps to whole words), tag chips, "Na lorg thu" list, send
- Correct: fix or "Chan eil e ceàrr", widen to whole sentence, progress ring, submit only when all done
- Finish screen stats; teacher table + scoring, piece viewer, alerts with replay pop-up, tag Pareto
- Run charts (median over paper baseline: 33.3 %, aim 83 %, PDSA note), WAVE 5 CSV, .xlsx exports
- Live view grid, zoom, extra time, pause dims pupil screens

Not yet checked (needs real hardware): fullscreen on a school Chromebook (the test browser
refuses fullscreen), trackpad drag-highlighting, school network access to `*.streamlit.app`.

## Differences from the brief (and why)

- **Database access:** direct Postgres (psycopg) as a restricted user instead of `supabase-py` with the
  service key, so Sgrìobh can share the nat5-reading project without being able to touch its data.
- **Editor:** plain JavaScript component (no React build step) and a `<textarea>` with an underline
  layer instead of `contenteditable`: more reliable caret, paste blocking and offsets.
- **Spell suggestions:** plain hunspell, re-ordered so accent-only / lenition-only fixes come first
  (that is what makes `mathair → màthair` first). No "sounds like" layer.
- **Highlights** store `start_pos` / `end_pos` (`end` is a reserved word), plus `edit_start`/`edit_end`
  for sentence-wide fixes.
- **Practice text before proofreading:** the setting exists but the step is not built (open question 5).
- **Median** of the brief's six points is 33.3 % (16.7 and 50 → 33.3), not 33.5 %.

## Going live

1. Done: Streamlit Cloud app `sgriobh` (repo `JamieD01/sgriobh`, `main`, Python 3.12, secrets pasted).
   Change the teacher password in the app's Settings → Secrets.
2. Sgoilearan tab → Clas ùr: real class name, a class code, the pupils' first names.
3. Optional: delete the TEST class rows when finished testing.

## For developers

- Re-run setup / new migrations: `ADMIN_DB_URL=<session pooler URL with postgres password> python supabase/setup_db.py --secrets .streamlit/secrets.toml`
  (rotates the `sgriobh_app` password and writes `DATABASE_URL`; update Streamlit Cloud secrets after).
- Dummy pupils for testing: `python tests/sim.py choose|write|proofread|correct|status|reset`.
- Spelling dictionary: `sgriobh_app/editor/frontend/dict/` is hunspell-gd 3.3 (Am Faclair Beag), GPL-3;
  nspell (MIT) bundled as `nspell.bundle.js`.
