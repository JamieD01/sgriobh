"""Lesson engine: stages, server timer, locking, anonymous names, the review circle,
and saving what the editor component sends. The server is the authority on time."""
from __future__ import annotations

import json
import random
from datetime import datetime, timedelta, timezone
from typing import Optional

from sgriobh_app.db import one, q, tx

STAGES = ["setup", "choosing", "writing", "locked", "proofreading", "correcting", "ended"]
STAGE_GD = {
    "setup": "Ullachadh",
    "choosing": "Tagh",
    "writing": "Sgrìobh",
    "locked": "Glaiste",
    "proofreading": "Sgrùd",
    "correcting": "Ceartaich",
    "ended": "Crìoch",
}

DEFAULT_SETTINGS = {
    "must_haves": [
        "2 fhacal-sreatha le cromagan",
        "1 liosta le cromagan",
        "1 loidhne cainnt “ ”",
    ],
    "chips": ["An toiseach,", "An uairsin,", "Às dèidh sin,", "Mu dheireadh,", "Aig a’ cheann thall,"],
    "rule_reminders": [
        "Litir mhòr aig toiseach gach seantans, agus airson ainmean.",
        "Stad-phuing aig deireadh gach seantans.",
        "Na cuir cromag far am bu chòir stad-phuing a bhith.",
        "Cromag às dèidh facal-sreatha: “An uairsin, …”",
    ],
    "duration_min": 15,
    "fix_box_on": False,
    "spellcheck_on": True,
    "practice_text_on": False,
    "show_pupil_chart": True,
    "median_from": None,
    "median_to": None,
}

# End time for a piece, in SQL: start + duration + extra + all paused time.
END_SQL = """(l.started_at + make_interval(secs => l.duration_s + p.extra_time_s + l.paused_total_s
     + case when l.paused then extract(epoch from now() - l.paused_at) else 0 end))"""


def now() -> datetime:
    return datetime.now(timezone.utc)


def settings(cls: dict) -> dict:
    s = dict(DEFAULT_SETTINGS)
    s.update(cls.get("settings") or {})
    return s


def save_settings(class_id: str, new: dict) -> None:
    q("update classes set settings = settings || %s::jsonb where id = %s", (json.dumps(new), class_id))


# ---------- lessons ----------

def active_lesson(class_id: str) -> Optional[dict]:
    return one(
        "select * from lessons where class_id = %s and stage <> 'ended' order by date desc, started_at desc nulls first limit 1",
        (class_id,),
    )


def latest_lesson(class_id: str) -> Optional[dict]:
    return one("select * from lessons where class_id = %s order by date desc, id desc limit 1", (class_id,))


def get_lesson(lesson_id: str) -> Optional[dict]:
    return one("select * from lessons where id = %s", (lesson_id,))


def current_aim(class_id: str) -> Optional[dict]:
    return one("select * from aims where class_id = %s order by seq desc limit 1", (class_id,))


def create_lesson(cls: dict, date, label: str, prompts: list[str]) -> str:
    s = settings(cls)
    aim = current_aim(cls["id"])
    row = one(
        """insert into lessons (class_id, aim_id, date, label, stage, duration_s, fix_box_on,
             spellcheck_on, practice_text_on, show_pupil_chart)
           values (%s, %s, %s, %s, 'choosing', %s, %s, %s, %s, %s) returning id""",
        (cls["id"], aim["id"], date, label or None, int(s["duration_min"] * 60), s["fix_box_on"],
         s["spellcheck_on"], s["practice_text_on"], s["show_pupil_chart"]),
    )
    for i, text in enumerate(p for p in prompts if p.strip()):
        q("insert into prompts (lesson_id, letter, text) values (%s, %s, %s)", (row["id"], chr(65 + i), text.strip()))
    # The first app lesson gets the PDSA annotation on the run chart.
    first = one("select count(*) as n from lessons where class_id = %s", (cls["id"],))["n"] == 1
    if first:
        q("insert into annotations (class_id, date, text, chart, auto) values (%s, %s, 'Tòisich Sgrìobh (PDSA)', 'both', true)",
          (cls["id"], date))
    return row["id"]


def prompts(lesson_id: str) -> list[dict]:
    return q("select * from prompts where lesson_id = %s order by letter", (lesson_id,))


# ---------- pieces ----------

def piece_for(lesson_id: str, pupil_id: str) -> Optional[dict]:
    return one("select * from pieces where lesson_id = %s and pupil_id = %s", (lesson_id, pupil_id))


def _free_anon_name(lesson: dict) -> str:
    names = [r["name"] for r in q("select name from anon_names where class_id = %s and active", (lesson["class_id"],))]
    used = {r["anon_name"] for r in q("select anon_name from pieces where lesson_id = %s", (lesson["id"],))}
    free = [n for n in names if n not in used]
    if free:
        return random.choice(free)
    base = names or ["Sgrìobhadair"]
    k = 2
    while True:
        for n in base:
            if f"{n} {k}" not in used:
                return f"{n} {k}"
        k += 1


def choose(lesson: dict, pupil_id: str, prompt_id=None, own_title=None, continued_from=None) -> dict:
    """Record (or change) the pupil's choice. Creates their piece for this lesson."""
    p = piece_for(lesson["id"], pupil_id)
    title = None
    if continued_from:
        prev = one("select title, own_title from pieces where id = %s and pupil_id = %s", (continued_from, pupil_id))
        if not prev:
            continued_from = None
        else:
            title = prev["title"] or prev["own_title"]
    if own_title:
        title = own_title
    if p:
        q("update pieces set prompt_id = %s, own_title = %s, continued_from = %s, title = coalesce(title, %s) where id = %s",
          (prompt_id, own_title, continued_from, title, p["id"]))
    else:
        q("""insert into pieces (lesson_id, pupil_id, anon_name, prompt_id, own_title, continued_from, title)
             values (%s, %s, %s, %s, %s, %s, %s) on conflict (lesson_id, pupil_id) do nothing""",
          (lesson["id"], pupil_id, _free_anon_name(lesson), prompt_id, own_title, continued_from, title))
    return piece_for(lesson["id"], pupil_id)


def ensure_piece(lesson: dict, pupil_id: str) -> dict:
    return piece_for(lesson["id"], pupil_id) or choose(lesson, pupil_id)


def past_pieces(pupil_id: str, exclude_lesson: str) -> list[dict]:
    return q(
        """select p.id, coalesce(p.title, p.own_title, pr.text, 'Gun tiotal') as title, l.date
           from pieces p join lessons l on l.id = p.lesson_id left join prompts pr on pr.id = p.prompt_id
           where p.pupil_id = %s and p.lesson_id <> %s and length(p.draft_text) > 0
           order by l.date desc""",
        (pupil_id, exclude_lesson),
    )


def story_so_far(piece_id: str) -> str:
    """Full text of a continued story: each earlier piece's final (or draft) text, oldest first."""
    parts = []
    cur = piece_id
    seen = set()
    while cur and cur not in seen:
        seen.add(cur)
        r = one("select continued_from, coalesce(final_text, draft_text) as t from pieces where id = %s", (cur,))
        if not r:
            break
        parts.append(r["t"])
        cur = r["continued_from"]
    return "\n\n".join(reversed(parts))


def piece_with_end(lesson_id: str, pupil_id: str) -> Optional[dict]:
    """The pupil's piece plus its end time and the server's clock, in one trip."""
    return one(f"""select p.*, {END_SQL} as ends, now() as db_now from pieces p join lessons l on l.id = p.lesson_id
                    where p.lesson_id = %s and p.pupil_id = %s""", (lesson_id, pupil_id))


def end_time(piece_id: str) -> Optional[datetime]:
    r = one(f"select {END_SQL} as e from pieces p join lessons l on l.id = p.lesson_id where p.id = %s", (piece_id,))
    return r["e"] if r else None


def lock_due(lesson_id: str) -> int:
    """Lock every piece whose time is up. Returns how many were locked now."""
    rows = q(
        f"""update pieces p set locked_at = now() from lessons l
            where p.lesson_id = l.id and l.id = %s and l.stage = 'writing' and not l.paused
              and p.locked_at is null and {END_SQL} <= now() returning p.id""",
        (lesson_id,),
    )
    if rows:
        left = one("select count(*) as n from pieces where lesson_id = %s and locked_at is null", (lesson_id,))["n"]
        if left == 0:
            q("update lessons set stage = 'locked' where id = %s and stage = 'writing'", (lesson_id,))
    return len(rows)


# ---------- saving what the component sends ----------

def save_events(piece_id: str, events: list[dict]) -> int:
    top = 0
    for e in events or []:
        top = max(top, int(e.get("id") or 0))
        if e.get("type") not in ("fullscreen_exit", "tab_hidden", "paste_blocked", "burst"):
            continue
        q("""insert into integrity_events (piece_id, type, started_at, duration_s, detail)
             values (%s, %s, %s, %s, %s) on conflict do nothing""",
          (piece_id, e["type"], e["started_at"], e.get("duration_s"), json.dumps(e.get("detail")) if e.get("detail") else None))
    return top


def save_draft(piece_id: str, text: str, title: Optional[str], deltas: list[dict]) -> tuple[bool, int]:
    """Store a draft unless the pupil's time ran out more than 5 s ago.
    Returns (accepted, highest delta id received)."""
    top = max([int(d.get("id") or 0) for d in deltas or []] or [0])
    ok = one(
        f"""update pieces p set draft_text = %s, title = %s, draft_saved_at = now()
            from lessons l where p.lesson_id = l.id and p.id = %s
              and l.stage in ('writing', 'locked', 'proofreading')
              and (p.locked_at is null or now() <= p.locked_at + interval '5 seconds')
              and (l.started_at is null or now() <= {END_SQL} + interval '5 seconds')
            returning p.last_delta_t""",
        (text, (title or "").strip() or None, piece_id),
    )
    if ok is None:
        return False, top
    fresh = [d for d in deltas or [] if int(d.get("t") or 0) > (ok["last_delta_t"] or 0)]
    if fresh:
        batch = [{"t": d["t"], "pos": d["pos"], "ins": d["ins"], "del": d["del"]} for d in fresh]
        tx([
            ("insert into input_log (piece_id, batch) values (%s, %s)", (piece_id, json.dumps(batch))),
            ("update pieces set last_delta_t = %s where id = %s", (max(d["t"] for d in fresh), piece_id)),
        ])
    return True, top


def replay_deltas(piece_id: str) -> list[dict]:
    out = []
    for r in q("select batch from input_log where piece_id = %s order by id", (piece_id,)):
        out.extend(r["batch"])
    out.sort(key=lambda d: d["t"])
    return out


# ---------- teacher controls ----------

def start_writing(lesson: dict) -> None:
    q("update lessons set stage = 'writing', started_at = now(), paused = false, paused_total_s = 0 where id = %s",
      (lesson["id"],))
    # Everyone present who hasn't chosen yet still gets a piece when they open the app.


def set_pause(lesson: dict, on: bool) -> None:
    if on:
        q("update lessons set paused = true, paused_at = now() where id = %s and not paused", (lesson["id"],))
    else:
        q("""update lessons set paused = false,
               paused_total_s = paused_total_s + extract(epoch from now() - paused_at)::int, paused_at = null
             where id = %s and paused""", (lesson["id"],))


def add_extra(piece_id: str, seconds: int) -> None:
    q("update pieces set extra_time_s = extra_time_s + %s, locked_at = null where id = %s", (seconds, piece_id))
    q("update lessons l set stage = 'writing' from pieces p where p.id = %s and l.id = p.lesson_id and l.stage = 'locked'",
      (piece_id,))


def writers(lesson_id: str) -> list[dict]:
    """Pupils in the circle: those who wrote something."""
    return q("select * from pieces where lesson_id = %s and length(trim(draft_text)) > 0", (lesson_id,))


def build_circle(lesson_id: str) -> list[tuple[str, str]]:
    """A→B→C→…→A over the pupils who wrote, in a fresh random order."""
    ps = writers(lesson_id)
    random.shuffle(ps)
    stmts = [("delete from reviews where lesson_id = %s", (lesson_id,))]
    pairs = []
    if len(ps) >= 2:
        for i, p in enumerate(ps):
            target = ps[(i + 1) % len(ps)]
            pairs.append((p["id"], target["id"]))
            stmts.append(("insert into reviews (lesson_id, reviewer_piece_id, target_piece_id) values (%s, %s, %s)",
                          (lesson_id, p["id"], target["id"])))
    tx(stmts)
    return pairs


def circle(lesson_id: str) -> list[dict]:
    return q(
        """select r.*, a.anon_name as reviewer_anon, ap.first_name as reviewer_name,
                  b.anon_name as target_anon, bp.first_name as target_name
           from reviews r join pieces a on a.id = r.reviewer_piece_id join pupils ap on ap.id = a.pupil_id
                join pieces b on b.id = r.target_piece_id join pupils bp on bp.id = b.pupil_id
           where r.lesson_id = %s order by ap.first_name""",
        (lesson_id,),
    )


def unfinished(lesson: dict) -> list[str]:
    """First names of pupils not done with the current stage."""
    st = lesson["stage"]
    if st == "choosing":
        return []
    if st == "writing":
        sql = "select pu.first_name from pieces p join pupils pu on pu.id = p.pupil_id where p.lesson_id = %s and p.locked_at is null"
    elif st == "proofreading":
        sql = """select pu.first_name from reviews r join pieces p on p.id = r.reviewer_piece_id join pupils pu on pu.id = p.pupil_id
                 where r.lesson_id = %s and r.submitted_at is null"""
    elif st == "correcting":
        sql = """select pu.first_name from reviews r join pieces p on p.id = r.target_piece_id join pupils pu on pu.id = p.pupil_id
                 where r.lesson_id = %s and p.submitted_at is null"""
    else:
        return []
    return [r["first_name"] for r in q(sql + " order by 1", (lesson["id"],))]


def next_stage(lesson: dict) -> Optional[str]:
    return {"choosing": "writing", "writing": "proofreading", "locked": "proofreading",
            "proofreading": "correcting", "correcting": "ended"}.get(lesson["stage"])


def advance(lesson: dict) -> str:
    """Move the whole class on one stage. Returns the new stage."""
    lid = lesson["id"]
    st = lesson["stage"]
    if st == "choosing":
        start_writing(lesson)
        return "writing"
    if st in ("writing", "locked"):
        if lesson["paused"]:
            set_pause(lesson, False)
        q("update pieces set locked_at = now() where lesson_id = %s and locked_at is null", (lid,))
        existing = {r["reviewer_piece_id"] for r in q("select reviewer_piece_id from reviews where lesson_id = %s", (lid,))}
        if existing != {p["id"] for p in writers(lid)} or not existing:
            build_circle(lid)
        q("update lessons set stage = 'proofreading' where id = %s", (lid,))
        return "proofreading"
    if st == "proofreading":
        # Unfinished proofreads are sent as they are.
        q("update reviews set submitted_at = now() where lesson_id = %s and submitted_at is null", (lid,))
        # Writers with no highlights to fix are done already.
        q("""update pieces p set final_text = p.draft_text, submitted_at = now()
             where p.lesson_id = %s and p.submitted_at is null and not exists
               (select 1 from reviews r join highlights h on h.review_id = r.id where r.target_piece_id = p.id)
               and exists (select 1 from reviews r where r.target_piece_id = p.id)""", (lid,))
        q("update lessons set stage = 'correcting' where id = %s", (lid,))
        return "correcting"
    if st == "correcting":
        for p in q("select id from pieces where lesson_id = %s and submitted_at is null", (lid,)):
            finish_correction(p["id"], force=True)
        q("update lessons set stage = 'ended' where id = %s", (lid,))
        return "ended"
    return st


# ---------- proofread + correct ----------

def review_by(piece_id: str) -> Optional[dict]:
    return one("select * from reviews where reviewer_piece_id = %s", (piece_id,))


def review_of(piece_id: str) -> Optional[dict]:
    return one("select * from reviews where target_piece_id = %s", (piece_id,))


def lesson_tags(lesson: dict) -> list[dict]:
    return q("select id::text, label, colour from tags where aim_id = %s order by sort, label", (lesson["aim_id"],))


def highlights(review_id: str) -> list[dict]:
    return q(
        """select id::text, start_pos as start, end_pos as "end", quote, tag_id::text, suggestion,
                  writer_response::text, replacement, edit_start, edit_end
           from highlights where review_id = %s order by start_pos""",
        (review_id,),
    )


def save_highlights(review_id: str, hls: list[dict], text: str) -> None:
    stmts = [("delete from highlights where review_id = %s", (review_id,))]
    taken = []
    for h in sorted(hls or [], key=lambda h: h["start"]):
        s, e = int(h["start"]), int(h["end"])
        if not (0 <= s < e <= len(text)) or not h.get("tag_id"):
            continue
        if any(s < te and ts < e for ts, te in taken):
            continue  # no overlaps
        taken.append((s, e))
        stmts.append(("insert into highlights (review_id, start_pos, end_pos, quote, tag_id, suggestion) values (%s,%s,%s,%s,%s,%s)",
                      (review_id, s, e, text[s:e], h["tag_id"], (h.get("suggestion") or None))))
    tx(stmts)


def submit_review(review: dict, no_mistakes: bool) -> None:
    q("update reviews set submitted_at = now() where id = %s", (review["id"],))
    q("update pieces set no_mistakes_found = %s where id = %s", (no_mistakes, review["reviewer_piece_id"]))


def save_responses(review_id: str, items: list[dict]) -> None:
    stmts = []
    for it in items or []:
        resp = it.get("response")
        if resp not in ("fixed", "not_wrong", None):
            continue
        stmts.append((
            "update highlights set writer_response = %s, replacement = %s, edit_start = %s, edit_end = %s where id = %s and review_id = %s",
            (resp, it.get("replacement") if it.get("edit_start") is not None else None,
             it.get("edit_start"), it.get("edit_end"), it["id"], review_id),
        ))
    if stmts:
        tx(stmts)


def apply_edits(text: str, hls: list[dict]) -> str:
    """Apply the writer's edits right to left so offsets stay valid."""
    edits = sorted(
        [(h["edit_start"], h["edit_end"], h["replacement"] or "") for h in hls
         if h.get("writer_response") == "fixed" and h.get("edit_start") is not None],
        key=lambda x: x[0], reverse=True,
    )
    last = len(text) + 1
    for s, e, rep in edits:
        if e > last or s < 0 or e > len(text):
            continue  # overlapping or out of range: skip
        text = text[:s] + rep + text[e:]
        last = s
    return text


def finish_correction(piece_id: str, force: bool = False) -> bool:
    """Build final_text. Without force, refuses while any highlight is unresolved."""
    piece = one("select * from pieces where id = %s", (piece_id,))
    rv = review_of(piece_id)
    hls = highlights(rv["id"]) if rv else []
    if not force and any(h["writer_response"] is None for h in hls):
        return False
    if rv:
        q("update highlights set writer_response = 'unaddressed' where review_id = %s and writer_response is null", (rv["id"],))
    final = apply_edits(piece["draft_text"], hls)
    q("update pieces set final_text = %s, submitted_at = coalesce(submitted_at, now()) where id = %s", (final, piece_id))
    return True


# ---------- pupil-facing progress ----------

def stage_progress(lesson: dict) -> tuple[int, int]:
    """(done, total) for the waiting screen dots."""
    lid = lesson["id"]
    st = lesson["stage"]
    if st == "choosing":
        total = one("select count(*) as n from pupils where class_id = %s and active", (lesson["class_id"],))["n"]
        done = one("select count(*) as n from pieces where lesson_id = %s", (lid,))["n"]
    elif st in ("writing", "locked"):
        r = one("select count(*) as t, count(locked_at) as d from pieces where lesson_id = %s", (lid,))
        total, done = r["t"], r["d"]
    elif st == "proofreading":
        r = one("select count(*) as t, count(submitted_at) as d from reviews where lesson_id = %s", (lid,))
        total, done = r["t"], r["d"]
    elif st == "correcting":
        r = one("""select count(*) as t, count(p.submitted_at) as d from reviews r join pieces p on p.id = r.target_piece_id
                   where r.lesson_id = %s""", (lid,))
        total, done = r["t"], r["d"]
    else:
        total = done = 0
    return done, total
