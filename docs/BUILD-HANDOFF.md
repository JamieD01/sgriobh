# Sgrìobh: build handoff

A writing and anonymous peer-proofreading web app for an S2 Gàidhlig (GME) class, built to support the CYPIC Improving Writing Programme. This document is the complete brief: a builder should need nothing else, apart from the mock-up canvas.

- **Mock-ups (11 screens):** https://claude.ai/artifact/T8HK8G6Db5HHiGud3ZXHX9
- **Status (12 Dec 2026):** design agreed, nothing built yet.
- **Owner:** Jamie (class teacher).

---

## 1. Goal and context

**Class:** 6 pupils, S2, Gaelic-medium, CfE Third Level writing. 3 × 50-minute periods a week. Pupils use school Chromebooks with trackpads.

**Programme:** CYPIC National Improving Writing Programme (Wave 5, Western Isles cohort). Each lesson ends with a 15-minute independent write, and that write is the run-chart data point.

**Current teaching aim (TA1):** By 18 Dec 2026, 5 of 6 pupils use capital letters, full stops and commas correctly to separate sentences (no comma splices or run-ons) in independent writing.
- Each piece is scored **1 or 0**.
- It is met if all of these hold, with one slip allowed:
  - (a) capitals at sentence starts and for names, places, languages, days and months;
  - (b) every sentence ends with . ? or !;
  - (c) no comma where a full stop is needed, and no run-ons.
- Results are recorded as "X of Y who wrote".

**Success criteria the class uses:**
- SC1 capitals
- SC2 full stop at the end of every sentence
- SC3 no comma in place of a full stop
- SC4 comma where needed (after faclan-sreatha, in lists, before speech)
- SC5 speech marks with ? or !
- Only SC1–3 are scored.
- The must-haves in every write are 2 faclan-sreatha with commas, 1 list with commas, and 1 line of speech.

**What the app is for:**
1. Every 15-minute write is captured digitally, with no retyping.
2. Each piece goes anonymously to a classmate. The classmate drags over suspected mistakes and tags which success criterion each one breaks. The point is to make pupils name the rule, not just spot that something looks wrong.
3. The writer then fixes each highlight or marks it "not wrong", and resubmits.
4. The teacher gets run charts, a tag Pareto and an export for the official WAVE 5 run chart template.

**Design principles:**
- Pupils are 12–13 and easily distracted, so keep screens calm and minimal.
- The interface is Gaelic-first.
- The teacher runs every stage.
- Keep pupil data to a minimum.

---

## 2. Users and access

| Who | How they get in |
|---|---|
| **Pupil** | First time on a device: class code → tap their first name → set their own 4-digit PIN. The device then remembers them (long-lived token). Later visits go straight in. If the token is lost, they tap their name and enter the PIN. The teacher can reset a PIN. |
| **Teacher** | One teacher account. For v1, a password held in Streamlit secrets is enough. |

- Pupils have no email addresses and no Google or Glow sign-in.
- Glow sign-in was considered and dropped.

---

## 3. Screens

Each heading links to its artboard on the canvas. Gaelic wording in the mock-ups still needs Jamie's check.

### Pupil (dark teal shell, white writing "page", yellow press-buttons)

A step bar sits on every pupil screen: **1 Sgrìobh · 2 Sgrùd · 3 Ceartaich**.

Each lesson, the pupil gets a **secret animal name** (Ròn Spòrsail, Dòbhran Dàna…), with an avatar.

**1. Clàraich a-steach (first login)** [#artboard-Main](https://claude.ai/artifact/T8HK8G6Db5HHiGud3ZXHX9#artboard-Main)
- Name tiles, then a PIN dots display with an on-screen keypad. "Cuimhnichidh an Chromebook seo ort."

**2. Tagh (choose what to write)** [#artboard-Choose](https://claude.ai/artifact/T8HK8G6Db5HHiGud3ZXHX9#artboard-Choose)
- The teacher's prompts appear as A/B/C cards (any number).
- **Mo roghainn fhèin:** the pupil types their own title.
- **Lean air adhart le sgeulachd:** the pupil continues one of their own earlier pieces. They pick it from a list of their past titles and dates.
- A must-haves strip runs along the bottom, with the button "Tha mi deiseil".
- The timer does **not** start here. Pupils choose before the teacher presses Tòisich.

**3. Sgrìobh (15-min timed write)** [#artboard-Write](https://claude.ai/artifact/T8HK8G6Db5HHiGud3ZXHX9#artboard-Write)
- **Title box:** optional title at the top ("Tiotal (ma thogras tu)"). It is shown in lists and on the teacher page, and is never scored.
- **Editor:** large, 21px text.
- **Accent buttons:** à è ì ò ù, plus a shift toggle for capitals.
- **Spelling check:** wavy red underline. Tap or hover shows up to 4 suggestions plus "Tha e ceart mar-thà" (ignore). Spelling only, with no punctuation or grammar hints.
- **Sidebar:** the prompt, a must-haves checklist the pupil ticks themselves, and faclan-sreatha chips.
- **Status:** "Air a shàbhaladh ✓" autosave indicator and a word count.
- **Timer:** a ring with a calm label ("ùine gu leòr").
- **Fullscreen note:** "Sgrìn shlàn. Chan obraich lethbhreac is pasgadh. Chì an tidsear ma dh'fhàgas tu an duilleag."
- **If continuing a story:** the earlier piece shows read-only and collapsible above the editor. Only the new text is locked, proofread and scored.
- **At 0:00** (per pupil, including any extra time) the piece locks automatically.

**4. Fuirich (waiting)** [#artboard-Waiting](https://claude.ai/artifact/T8HK8G6Db5HHiGud3ZXHX9#artboard-Waiting)
- Shown between stages until the teacher moves everyone on.
- Shows "x of y deiseil" dots and a one-line rule reminder card.

**5. Sgrùd (peer proofread)** [#artboard-Proofread](https://claude.ai/artifact/T8HK8G6Db5HHiGud3ZXHX9#artboard-Proofread)
- Shows the classmate's locked draft, labelled with that writer's animal name only.
- **Highlighting:**
  - Drag over text (trackpad) to highlight it. Selection snaps to whole words.
  - Tapping a single word also selects it, for missing capitals and commas.
- **Tagging:** a popover shows this aim's tag chips. A highlight stays dashed and yellow until it is tagged.
- **No cap** on the number of tags.
- **Side list "Na lorg thu":** each tag with its quote. Clicking one re-opens it to change or delete it.
- **"Cha do lorg mi mearachd":** an allowed outcome, recorded as such.
- **Fix box:** the reviewer types a correction. It is coded but **disabled** behind a teacher setting, and hidden from pupils when off.
- **Send:** "Deiseil! Cuir air ais e" sends it back.
- **Colour = rule everywhere:**

| Rule | Colour |
|---|---|
| Litir mhòr (capitals) | coral #E0584A |
| Stad-phuing (full stop) | teal #1A9E9A |
| Cromag an àite stad / Seantans a' ruith (splice, run-on) | purple #7B5CD6 |
| Cromag a dhìth (missing comma) | orange #E08A1E |
| Cainnt “ ” (speech) | blue #2D7FB8 |

The palette follows the class decks. Tags come from the active aim (section 6), so colours are assigned per tag in the aim setup.

**6. Ceartaich (writer corrects)** [#artboard-Correct](https://claude.ai/artifact/T8HK8G6Db5HHiGud3ZXHX9#artboard-Correct)
- The writer sees their own draft with the numbered highlights and the reviewer's animal name.
- **Per highlight:** "Ceartaich" (edit that span, expandable to its sentence) or "Chan eil e ceàrr" (not wrong). A done highlight turns green with a ✓.
- **Progress:** a ring and "2 de 4 deiseil".
- **Submit** is only enabled when every highlight is resolved. The final submit releases fullscreen.

**7. Deiseil (finished)** [#artboard-Done](https://claude.ai/artifact/T8HK8G6Db5HHiGud3ZXHX9#artboard-Done)
- "Math fhèin!" with three stats: words written, mistakes they found, and things they fixed.
- A "Fàg an sgrìn shlàn" button.
- **Class run chart:** totals only, per session, with the aim at 83%.
- **The pupil's own row:** ✓ / – per session.
- **Pupils never see another pupil's individual data.**
- The teacher can switch the pupil chart off.
- (Jamie has hand-edited this screen on the canvas. Treat the canvas version as current.)

### Teacher (light theme, ink header)

**8. Tidsear (dashboard, runs the lesson)** [#artboard-Teacher](https://claude.ai/artifact/T8HK8G6Db5HHiGud3ZXHX9#artboard-Teacher)
- **Headline:** e.g. "3 de 5 a sgrìobh: ceart (SC 1–3)".
- **Stage bar:** Sgrìobh → Sgrùd → Ceartaich → Crìoch, with a who's-done count and progress bar. One big button "Ath cheum: …" moves the class on.
- **Table:** pupil, animal name, chosen prompt (and title), who they're reviewing, draft 1 score (1/0), corrected score (1/0), tags given, status.
- **Circle:** who reviews whom, plus "Measgaich a-rithist" (reshuffle).
- **Alerts panel ("Rabhaidhean"):** leaving fullscreen or the tab (with duration), large text bursts, and blocked paste attempts. Each has a timestamp and a "Seall ath-chluich" (replay) link.
- **Tag Pareto:** tag totals for this lesson, sorted.
- **Settings:**
  - Fix box (off by default)
  - Spelling check during the write (on)
  - Practice text before the real proofread (off by default)
  - Timer length (15 min)
  - Reset PIN
  - **Ainmean dìomhair:** an editable list of secret names (add, remove, edit; the 8 starter names pre-filled)
  - CSV export

**9. Sealladh beò (live view)** [#artboard-TeacherLive](https://claude.ai/artifact/T8HK8G6Db5HHiGud3ZXHX9#artboard-TeacherLive) (this artboard is clickable)
- **Grid:** one tile per pupil, showing live read-only writing, word count and a status dot. Alerts show in red on the tile.
- **Zoom:** click a tile for that pupil's full writing, timer, extra-time buttons and alerts. "← A h-uile duine" goes back.
- **Extra time:** +2 and +5 minute buttons per pupil.
- **Pause:** "Cuir stad air a h-uile duine" freezes every timer and dims every pupil screen. Pressing it again resumes.

**10. Clàr ruith agus às-mhalairt (run charts + export)** [#artboard-TeacherData](https://claude.ai/artifact/T8HK8G6Db5HHiGud3ZXHX9#artboard-TeacherData)
- **Official run chart:** % achieving on the locked draft per session, with the median line, the aim line at 83%, and annotations (e.g. "Tòisich Sgrìobh (PDSA)").
- **Run chart 2:** % achieving after correction, starting from the first app lesson.
- **Exports:** "Airson WAVE 5 (CSV)", this lesson (.xlsx), all lessons (.xlsx).
- A preview table of the WAVE 5 columns.
- A toggle for "Seall clàr a' chlas do sgoilearan".
- An "add note" button for annotations.

**11. Amasan (aims and tags per block)** [#artboard-TeacherAims](https://claude.ai/artifact/T8HK8G6Db5HHiGud3ZXHX9#artboard-TeacherAims)
- A list of writing blocks (teaching aims), with "+ Amas ùr".
- **Each aim has:**
  - its wording
  - its own tag list (add, remove, rename, colour)
- **Starting a new aim:**
  - the previous aim's tags collapse into **one combined tag**, "Puingeachadh ceart", so earlier learning is still checked;
  - the new aim's criteria appear in full;
  - an option (on by default) adds a "new teaching aim" annotation to the run chart;
  - an option starts a fresh run chart for the new aim.
- The old tag set stays viewable.

---

## 4. Lesson flow (state machine)

The teacher drives every stage. Pupils poll for the current stage.

```
SETUP ──teacher opens lesson──▶ CHOOSING ──Tòisich──▶ WRITING
WRITING ──each pupil's timer hits 0 (or teacher "Ath cheum")──▶ LOCKED
LOCKED  ──teacher "Ath cheum: Sgrùd"──▶ PROOFREADING   (circle assigned now)
PROOFREADING ──teacher "Ath cheum: Ceartaich"──▶ CORRECTING
CORRECTING ──teacher "Crìochnaich"──▶ ENDED
PAUSED is a flag that can be set during WRITING (freezes timers, dims screens)
```

**Timer:**
- Each pupil's end time is `start + duration + extra − paused time`.
- The server is the authority. The client only shows the countdown.
- The server refuses saves more than 5 seconds after a pupil's end time.

**Lock:**
- The draft is frozen at the lock and stored as `draft_text`. That is the official measure.
- "Lean air adhart" pieces store only the new text as the draft. `continued_from` points to the earlier piece.

**Pairing:**
- A **circle** (A→B→C→…→A) of the pupils who submitted, in an order shuffled each lesson.
- With 2 writers, they swap.
- With 1 writer, there's no peer review, and the teacher is told.
- The teacher can reshuffle before PROOFREADING starts.

**Moving on early:** if the teacher advances while someone is unfinished:
- a confirm dialog lists who isn't done;
- unfinished proofreads are sent as they are;
- unresolved highlights in CORRECTING count as "not addressed".

**Waiting:** pupils who finish a stage see Fuirich until the teacher advances.

**Fullscreen:**
- Requested on the pupil's first button press in the lesson (it needs a user gesture).
- Kept through WRITING, PROOFREADING and CORRECTING.
- Released only after the final submit on the Ceartaich screen.

---

## 5. Integrity (approved by Jamie)

These make cheating slow and visible to the teacher. They do not make it impossible.

1. **Paste and drop are blocked** in the editor, and each attempt is logged.
2. **Fullscreen and tab watch:**
   - `fullscreenchange` and `visibilitychange` are logged with start time and duration.
   - The pupil sees a calm overlay asking them to return to fullscreen.
   - The teacher sees an alert.
3. **Burst flag:** more than about 25 characters inserted within 2 seconds is logged and flagged. Tune the threshold in testing.
4. **Typing replay:** input deltas `(t, pos, inserted, deleted)` are stored in batches. The teacher can replay a piece being written, keystroke by keystroke.
5. **Browser help is off:** `spellcheck=false`, `autocorrect=off`, `autocapitalize=off` and `autocomplete=off` on the editor, so Chrome's own checker doesn't do the punctuation or spelling for them.

**Stronger option, if needed:** ask school IT to put the Chromebooks into kiosk mode, locked to the app during lessons. That needs council IT; it isn't part of the build.

---

## 6. Aims, tags and scoring

**Tags:**
- Tags belong to an **aim**. Each lesson belongs to one aim.
- For TA1, the default tags are the six listed in section 3.5.
- Peer tags are **learning data**, not the score. They feed the Pareto and the qualitative evidence.

**Score:**
- A 1/0 per piece, on the **locked draft** (official run chart) and on the **corrected** version (run chart 2).
- **The v1 assumption** is that the teacher sets the 1/0 by clicking the cell in the dashboard table, while viewing the piece with its peer highlights.
- Do not attempt automatic punctuation scoring in v1.
- Store the per-SC breakdown (sc1, sc2, sc3) so it can feed the Element Tracker later.

**Run chart rules:**
- y = % achieving = achieving ÷ pupils who wrote. "Present" in the WAVE 5 export = pupils who wrote, unless Jamie decides otherwise (open item).
- **Median:** median of the baseline points. Default baseline = the sessions before the app starts.
  - Jamie's real points so far: 17/11 1/6, 19/11 1/6, 20/11 1/6, 27/11 3/6, 1/12 6/6, 4/12 6/6, which gives a median of 33.5%.
  - Let the teacher re-base the median after a sustained shift.
  - Show the median as a dashed line across the baseline, extended as a dotted line after it.
- **Aim line** at 83% (5 of 6). It is set per aim.
- **Annotations:** free text, pinned to a session. They're added automatically for "Tòisich Sgrìobh (PDSA)" at the first app lesson and for "new teaching aim" when an aim starts.
- Optionally highlight run-chart signals (a shift of 6 or more points on one side of the median, a trend of 5 or more), but don't block on this.

**Exports:**
- **WAVE 5 CSV,** pasteable into the template's Data recording tab: `Date, Number present, Number achieving, Annotation`. Dates are dd/mm/yyyy.
- **Lesson .xlsx / all-lessons .xlsx:** one row per pupil per lesson: date, aim, prompt/title, animal name, reviewer animal name, draft score, sc1–3, corrected score, number of tags received by tag, tags given, "no mistakes found" flag, integrity events count.

**Pupil view:** class totals and their own ✓/– only, behind a teacher toggle.

---

## 7. Spell check

**Dictionary:** **An Dearbhair Beag**, which is `hunspell-gd` 3.3 (Am Faclair Beag; created by Kevin Scannell; **GPL-3**).
- Files: `gd_GB.dic` and `gd_GB.aff` from https://github.com/LibreOffice/dictionaries/tree/master/gd_GB
- The same data is also on npm as `dictionary-gd` (GPL-3).
- Keep its licence file in the repo.
- Jamie's other list (teanga.info Dearbhair) has **no stated licence**. Don't use it.

**Tested 12 Dec** (Python `spylls`), showing the first suggestion:

| Typed | First suggestion |
|---|---|
| cuirtearan | cùirtearan |
| dragon | dràgon |
| bhrathair | bhràthair |
| dhuisg | dhùisg |
| cunnaic | chunnaic |
| mathair | màthair |

- Lenited forms are accepted.
- Very wild spellings (cunnak, dhuisk) are flagged, but the suggestions are poor. **Jamie said to keep it simple:** plain hunspell suggestions only, with no "sounds like" layer.

**Where it runs:** run it **in the browser**, inside the editor component, using `nspell` with `dictionary-gd`. That gives instant underlines and needs no server round-trip.
- spylls is slow at suggestions. Server-side is only a fallback.
- Check each word when it's finished, not on every keystroke.

**Extras:**
- A teacher-editable **custom word list** (pupils' names, local places) that is added to the dictionary.
- "Ignore" applies to that piece only.

**Scope:** spelling only. No grammar or punctuation hints, ever. Punctuation is what's being measured.

---

## 8. Tech stack and architecture

| Part | Choice |
|---|---|
| App | **Streamlit** (Python), multipage: pupil app and teacher app |
| Hosting | **Streamlit Community Cloud** (free; deploys from GitHub) |
| Database | **Supabase**, project region **London (eu-west-2)**; Postgres via `supabase-py` with the service key held server-side in Streamlit secrets only |
| Custom UI | **One custom Streamlit component** (React + TypeScript, `streamlit-component-lib`) with three modes: `write`, `proofread`, `correct` |
| Live updates | `@st.fragment(run_every=…)` polling: pupils every 2 s for stage, teacher live view every 3 s |

Streamlit is reachable from school; Vercel is blocked.

**The editor component (the hardest part):**

**Write mode:**
- A `contenteditable` editor with browser spellcheck, autocorrect and autocapitalize off.
- Paste and drop blocked.
- Accent buttons insert at the caret.
- nspell underlines with a suggestion popover.
- Word count.
- Emits debounced `{text, deltas[], events[]}` every ~2 s and on blur.
- **Also mirrors the draft to `localStorage`** as a crash backup. The teacher can restore a pupil's draft from it.

**Proofread mode:**
- Read-only text.
- Mouse/trackpad drag selection, snapped to word boundaries; a single click selects one word.
- A chip popover from the aim's tags.
- Highlights are stored as `{start, end, quote}` character offsets against `draft_text`.
- No overlapping highlights. A new selection that overlaps an existing one edits that one instead.

**Correct mode:**
- Renders the highlights.
- Per highlight: edit the span (or its sentence) inline, or mark it not wrong.
- Produces `final_text` by applying the replacements to `draft_text`, right to left so the offsets stay valid.

**All modes:**
- Report fullscreen and visibility events.
- Request fullscreen on the first button press.

**Device memory:** the component also reads and writes a long-lived device token in `localStorage`. Store only a hash of it in the database.

---

## 9. Data model (Supabase / Postgres)

```
classes(id, name, class_code, created_at)
pupils(id, class_id, first_name, pin_hash, pin_reset_required bool, active bool)
devices(id, pupil_id, token_hash, created_at, last_seen)
anon_names(id, class_id, name, active bool)                 -- teacher-editable list
aims(id, class_id, seq, wording, aim_pct default 83, started_on, combined_prev_tag text,
     new_chart bool)
tags(id, aim_id, label, colour, sort, is_combined bool)
lessons(id, class_id, aim_id, date, label, stage enum, started_at, duration_s default 900,
        paused bool, paused_total_s, practice_text_on bool, fix_box_on bool, spellcheck_on bool,
        show_pupil_chart bool)
prompts(id, lesson_id, letter, text, kind)                  -- kind: story/factual/etc.
pieces(id, lesson_id, pupil_id, anon_name, prompt_id null, own_title text null,
       title text null, continued_from uuid null, draft_text, draft_saved_at, locked_at,
       extra_time_s default 0, final_text null, submitted_at null, no_mistakes_found bool)
input_log(id, piece_id, batch jsonb, created_at)            -- replay deltas, batched
integrity_events(id, piece_id, type enum(fullscreen_exit, tab_hidden, paste_blocked, burst),
                 started_at, duration_s null, detail jsonb)
reviews(id, lesson_id, reviewer_piece_id, target_piece_id, submitted_at)  -- circle
highlights(id, review_id, start, end, quote, tag_id, suggestion text null,   -- suggestion = fix box
           writer_response enum(fixed, not_wrong, unaddressed) null, replacement text null)
scores(id, piece_id, version enum(draft, corrected), sc1 bool, sc2 bool, sc3 bool,
       met smallint, scored_at)
annotations(id, class_id, date, text, chart enum(official, corrected, both), auto bool)
custom_words(id, class_id, word)
```

**Rules:**
- **Row-level security on.** The app uses only the service key server-side, so no Supabase key ever reaches the browser.
- **Indexes:** `pieces(lesson_id)`, `highlights(review_id)`, `integrity_events(piece_id)`.

---

## 10. Privacy and DPIA notes

- **Personal data held:** pupil first names, writing, and behaviour logs (typing replay, fullscreen exits). No surnames, emails or dates of birth.
- **Anonymity:**
  - A pupil only ever sees the animal name of the writer they review and of their reviewer.
  - Animal names are reshuffled every lesson.
  - Only the teacher sees the mapping.
- **Where data lives:**
  - The **database is in London** (Supabase eu-west-2).
  - **Streamlit Community Cloud runs the app in the US.** Pupil text passes through US servers while being processed. This must go in the DPIA and needs council or school sign-off.
  - If that's refused, the same app can be deployed to a UK-hosted container instead (e.g. a small UK VM or a council-approved host). No code changes are needed.
- **The app URL is public** (pupils have no accounts). Protection comes from the class code, PINs and device tokens. Keep the URL off public pages.
- **Retention:** the teacher can export, then **purge a class** at year end. Integrity logs are auto-deleted after 90 days.
- **Tell pupils** that typing and leaving fullscreen are visible to the teacher. This is fairer and also acts as the deterrent.

---

## 11. Accounts and setup Jamie needs

1. **GitHub** account and a private repo for the code.
2. **Streamlit Community Cloud**, signed in with GitHub. Connect the repo and add secrets: `SUPABASE_URL`, `SUPABASE_SERVICE_KEY`, `TEACHER_PASSWORD`.
3. **Supabase** account. Create a project in **London (eu-west-2)** and run the schema migration.
4. Check with school or council IT that `*.streamlit.app` and `*.supabase.co` aren't blocked on pupil Chromebooks.
5. Optional: ask IT about kiosk mode for lessons.

---

## 12. Parked (agreed not now)

- Dictionary side panel (LearnGaelic lookup)
- "Sounds like" spelling layer
- Fix box (built but **off**)
- Late join / absent handling beyond "not in the circle"
- Lesson templates
- One-screen (shared device) mode
- Projector view
- Quick-scoring tools
- Alert levels
- "Fix of the week"
- Pupil self-review step
- Proofreader accuracy scores (needs teacher tagging to compare against; possible later)

---

## 13. Open questions (for Jamie)

1. **Gaelic wording:** check all interface text and the animal names (grammar not yet checked: Ròn Spòrsail, Dòbhran Dàna, Muc Mhòr, Cat Crosta, Feòrag Fhiadhaich, Gobhar Ghlic, Caora Chaoimhneil, Faoileag Fhuadain).
2. **Scoring:** the spec assumes the teacher sets every 1/0. Confirm.
3. **"Present":** pupils who wrote, or pupils in class? This is pending the facilitators' answer.
4. **"Chan eil e ceàrr" disputes:** does the teacher adjudicate them, or are they just recorded?
5. **Practice text content:** what text, and who writes it, when the toggle is on.
6. **Paper fallback** if the Wi-Fi or app fails mid-lesson. Suggestion: keep the paper task ready, and let the teacher type a pupil's score in by hand.
7. **DPIA / council approval** for US app hosting.

---

## 14. Build order

| Milestone | Delivers | Done when |
|---|---|---|
| **M0 Setup** | Repo, Streamlit app skeleton, Supabase schema and migrations, secrets | Hello-world deployed; tables exist in London |
| **M1 Login** | Class code → name → PIN; device token; teacher password; PIN reset | 6 dummy pupils can log in on 6 browser profiles and stay remembered |
| **M2 Editor (write mode)** | Custom component: editor, accents, paste block, autosave + local backup, nspell underlines/suggestions | Typing in Gaelic works and survives a page refresh; suggestions match the table in section 7 |
| **M3 Lesson engine** | Teacher lesson setup (prompts), choosing screen, stages, server timer, auto-lock, extra time, pause, waiting screen | A full write runs end-to-end and locks on time, including +5 for one pupil and a mid-write pause |
| **M4 Proofread** | Circle pairing, proofread mode (drag/tap highlight, tag chips, "no mistakes"), fix box behind a flag | Each pupil reviews exactly one classmate; tags are saved with the right offsets |
| **M5 Correct + finish** | Correct mode, final text, finish screen, fullscreen release | Every highlight resolves; final_text is right; submit is blocked until everything is done |
| **M6 Teacher views** | Dashboard table + scoring clicks, live view grid/zoom, alerts + replay, Pareto, settings incl. animal names, aims/tags page | The teacher can run and score a lesson without touching the database |
| **M7 Data** | Run charts (official + corrected, median, aim, annotations), WAVE 5 CSV, xlsx exports, pupil class chart toggle | The CSV pastes cleanly into the WAVE 5 template; the charts match a hand calculation |
| **M8 Integrity + polish** | Fullscreen/tab watch, burst flag, replay player, purge/export, Gaelic copy pass | All integrity events appear on the teacher page within 5 s |

Build M2 and M4 (the component) early, as a spike. They are the riskiest parts.

---

## 15. Test plan (dummy class)

**Set up:** class "TEST", with 6 dummy pupils (Eilidh, Calum, Mòrag, Ruairidh, Seonag, Iain) on 6 Chrome profiles or Chromebooks, plus the teacher in another browser.

**Scenarios:**
1. **First login and device memory:** log in, close the browser, reopen. They should go straight in. Reset one PIN and log in again.
2. **Full lesson:** all 6 choose (one own title, one continuing a story), write, lock at 0:00, proofread, correct, finish. Check the scores table, Pareto, run chart point and CSV.
3. **Absent pupil:** Iain never writes. He must be excluded from the circle, and the 5 others form a circle.
4. **Extra time and pause:** +5 for Ruairidh, then pause everyone for 60 s. Every end time must shift correctly, and Ruairidh locks last.
5. **Integrity:** try to paste (blocked and logged), leave fullscreen for 10 s (alert with duration), and insert text quickly via the developer console (burst flag). Replay the piece.
6. **Network drop:** turn Wi-Fi off mid-write for 30 s, then back on. No text may be lost, and the lock still happens server-side.
7. **Refresh mid-stage:** reload the page during each stage. The pupil lands back in the right place with their data.
8. **Teacher advances early:** move to Sgrùd while 2 pupils are still writing. The confirm dialog appears, their drafts lock, and the circle is built.
9. **Edge pairings:** with 2 writers they swap; with 1, the teacher is told there's no peer review.
10. **Spell check:** the table in section 7. Custom words (pupil names) aren't flagged. Punctuation never gets an underline.
11. **New aim:** start TA2. The old tags collapse to "Puingeachadh ceart", the new tags show in Sgrùd, and the annotation appears on the run chart.
12. **Privacy:** as a pupil, try to reach another pupil's piece by ID (refused). Confirm no Supabase key appears in the browser.
13. **Chromebook check:** trackpad drag-highlighting, fullscreen, and accent buttons on a real school Chromebook. Check that the school network allows `*.streamlit.app` and `*.supabase.co`.
