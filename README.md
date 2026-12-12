# Sgrìobh

Writing and anonymous peer-proofreading app for an S2 Gàidhlig (GME) class.
Full brief: `docs/BUILD-HANDOFF.md`. Mock-ups: `docs/Sgriobh-mockups.pdf`.

- Pupils: the app URL. Teacher: `<app URL>/tidsear`.
- Database: the nat5-reading Supabase project (London), in its own `sgriobh` schema.
  Run `supabase/migrations/0001_init.sql`, then (for testing) `supabase/seed_test_class.sql`,
  and add `sgriobh` to Project Settings → Data API → Exposed schemas.
- Secrets: copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml`.
- Spelling dictionary: `dictionaries/` is hunspell-gd 3.3 (Am Faclair Beag), GPL-3; see README_gd_GB.txt.

## Progress
- [x] M0 skeleton (local); schema written
- [ ] M0 deploy + tables created in Supabase
- [ ] M1 login … M8 (see the brief, section 14)
