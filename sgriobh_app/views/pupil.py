"""Pupil app, as in the mock-ups: navy page, white cards, yellow press-buttons.
Screens: Clàraich a-steach → Tagh → Sgrìobh → Fuirich → Sgrùd → Ceartaich → Deiseil."""
from __future__ import annotations

from datetime import timezone

import pandas as pd
import streamlit as st

from sgriobh_app import auth, style
from sgriobh_app import lesson as L
from sgriobh_app.db import one, q, secrets_ready
from sgriobh_app.editor import editor
from sgriobh_app.style import esc

ss = st.session_state
style.pupil_shell()

if not secrets_ready():
    st.error("Chan eil an aplacaid deiseil fhathast (no database settings).")
    st.stop()


def ms(dt) -> int:
    return int(dt.astimezone(timezone.utc).timestamp() * 1000) if dt else 0


def fresh(v, key: str) -> bool:
    """True once per new message from a component."""
    if not v or not isinstance(v, dict) or v.get("msg_id") == ss.get("seen_" + key):
        return False
    ss["seen_" + key] = v["msg_id"]
    return True


# Small things that rarely change: cached so each 3-second refresh stays quick
# (the app runs in the USA, the database is in London).
@st.cache_data(ttl=20, show_spinner=False)
def class_settings(class_id: str) -> dict:
    return L.settings(one("select settings from classes where id = %s", (class_id,)))


@st.cache_data(ttl=60, show_spinner=False)
def class_words(class_id: str) -> list[str]:
    return [r["w"] for r in q("""select word as w from custom_words where class_id = %s
                                 union select first_name from pupils where class_id = %s""", (class_id, class_id))]


@st.cache_data(ttl=600, show_spinner=False)
def prompt_text(prompt_id: str) -> str | None:
    r = one("select text from prompts where id = %s", (prompt_id,))
    return r["text"] if r else None


@st.cache_data(ttl=600, show_spinner=False)
def lesson_number(class_id: str, lesson_id: str) -> int:
    r = one("""select count(*) as n from lessons where class_id = %s
               and date <= (select date from lessons where id = %s)""", (class_id, lesson_id))
    return r["n"] if r else 0


@st.cache_data(ttl=60, show_spinner=False)
def anon_of(piece_id: str) -> str | None:
    r = one("select anon_name from pieces where id = %s", (piece_id,))
    return r["anon_name"] if r else None


# ---------- device memory ----------
dev = editor("device", key="device", set_token=ss.get("new_token"), clear=ss.get("clear_token", False))
if dev is None:
    st.stop()
token = ss.get("new_token") or (None if ss.get("clear_token") else dev.get("token"))
pupil = auth.pupil_from_token(token)


# ---------- 1. Clàraich a-steach ----------
def login() -> None:
    cls = one("select * from classes where id = %s", (ss.login_class,)) if ss.get("login_class") else None
    pupils = []
    if cls:
        pupils = [{"id": r["id"], "name": r["first_name"], "needs_set": bool(r["needs"])} for r in q(
            """select id, first_name, (pin_hash is null or pin_reset_required) as needs from pupils
               where class_id = %s and active order by first_name""", (cls["id"],))]
    avs = [style.avatar_svg(n) for n in ("Ròn", "Dòbhran", "Feòrag")]
    v = editor("login", key="login", step="names" if cls else "code", class_name=cls["class_code"] if cls else None,
               pupils=pupils, avatars=avs, error=ss.get("login_err"), nonce=ss.get("login_nonce", 0))
    if not fresh(v, "login"):
        return
    kind = v.get("kind")
    err = None
    if kind == "code":
        c = auth.class_by_code(v.get("code", ""))
        if c:
            ss.login_class = c["id"]
        else:
            err = "Cha do lorg sinn an còd sin."
    elif kind == "reset":
        ss.login_class = None
    elif kind in ("set", "check"):
        p = one("select * from pupils where id = %s and class_id = %s", (v.get("pupil_id"), ss.get("login_class")))
        pin = str(v.get("pin", ""))
        if not p or len(pin) != 4 or not pin.isdigit():
            err = "Feuch a-rithist."
        elif kind == "set" and (p["pin_hash"] is None or p["pin_reset_required"]):
            auth.set_pin(p["id"], pin)
            return finish_login(p)
        elif kind == "check" and auth.check_pin(p, pin):
            return finish_login(p)
        else:
            err = "Chan eil am PIN ceart."
    ss.login_err = err
    ss.login_nonce = ss.get("login_nonce", 0) + 1
    st.rerun()


def finish_login(p: dict) -> None:
    ss.new_token = auth.new_device(p["id"])
    ss.clear_token = False
    for k in ("login_err", "login_nonce"):
        ss.pop(k, None)
    st.rerun()


if not pupil:
    login()
    st.stop()
ss.login_class = pupil["class_id"]  # "Chan e mise" goes back to this class's names


# ---------- shared bits ----------
def hdr(anon: str | None, step: int) -> dict:
    """Top-bar data for the editor screens (drawn inside the component)."""
    return {"anon": anon, "avatar": style.avatar_svg(anon), "step": step}


def watch_only(piece_id, release=False):
    v = editor("watch", key=f"watch_{piece_id}_{release}", piece_id=piece_id, release=release, exit_fs=release,
               ack_event=ss.get(f"ackev_{piece_id}", 0))
    if fresh(v, f"watch_{piece_id}") and piece_id:
        ss[f"ackev_{piece_id}"] = max(ss.get(f"ackev_{piece_id}", 0), L.save_events(piece_id, v.get("events")))


RULE_ICON = (("cromag", ","), ("stad", "."), ("litir", "A"), ("cainnt", "“ ”"), ("seantans", "."))


def waiting(lesson: dict, piece: dict | None, step: int, title: tuple[str, str], msg: str) -> None:
    anon = piece["anon_name"] if piece else None
    style.top_bar(None, step, edge=True)
    done, total = L.stage_progress(lesson)
    dots = "".join(f'<i class="{"" if i < done else "off"}"></i>' for i in range(total))
    rules = class_settings(lesson["class_id"])["rule_reminders"]
    rule = rules[(pd.Timestamp.now().minute // 2) % len(rules)] if rules else ""
    icon = next((c for k, c in RULE_ICON if k in rule.lower()), "!")
    st.markdown(f"""<div class="sg-wait">{style.avatar(anon, 96) if anon else ""}
      <h1 class="sg-h">{esc(title[0])} <span class="y">{esc(title[1])}</span></h1>
      <p class="sg-sub">{esc(msg)}</p>
      <div class="sg-dots">{dots}<span>{done} de {total} deiseil</span></div>
      {f'<div class="sg-card sg-rule"><div class="ic">{esc(icon)}</div><p><b>Cuimhnich:</b> {esc(rule)}</p></div>' if rule else ''}
    </div>""", unsafe_allow_html=True)
    if piece and lesson["stage"] in ("writing", "locked", "proofreading", "correcting"):
        watch_only(piece["id"])


def message(step: int | None, title: tuple[str, str], msg: str) -> None:
    style.top_bar(None, step, edge=True)
    st.markdown(f'<div class="sg-msg"><h1 class="sg-h">{esc(title[0])} <span class="y">{esc(title[1])}</span></h1>'
                f'<p class="sg-sub">{esc(msg)}</p></div>', unsafe_allow_html=True)


def class_panel(lesson: dict) -> str:
    """Whole-class totals per session plus this pupil's own ticks. Never another pupil's data."""
    rows = q(
        """select l.id, l.date, count(*) filter (where length(trim(p.draft_text)) > 0) as present,
                  count(*) filter (where s.met = 1) as ach
           from lessons l join pieces p on p.lesson_id = l.id left join scores s on s.piece_id = p.id and s.version = 'draft'
           where l.class_id = %s group by l.id, l.date having count(s.id) > 0 order by l.date""",
        (lesson["class_id"],),
    )
    base = q("select date, present, achieving as ach from baseline_points where class_id = %s order by date", (lesson["class_id"],))
    pts = [{"date": b["date"], "pct": b["ach"] / b["present"] * 100 if b["present"] else 0, "id": None} for b in base]
    pts += [{"date": r["date"], "pct": r["ach"] / r["present"] * 100 if r["present"] else 0, "id": r["id"]} for r in rows]
    pts = sorted(pts, key=lambda p: p["date"])[-8:]
    if not pts:
        return ""
    aim = one("select aim_pct from aims where id = %s", (lesson["aim_id"],))
    mine = {r["lesson_id"]: r["met"] for r in q(
        """select p.lesson_id, s.met from pieces p left join scores s on s.piece_id = p.id and s.version = 'draft'
           where p.pupil_id = %s""", (pupil["id"],))}
    bars, labels, me = [], [], []
    for p in pts:
        now = p["id"] == lesson["id"]
        lab = "An-diugh" if now else f"{p['date']:%-d/%-m}"
        bars.append(f'<div><em>{p["pct"]:.0f}%</em><u class="{"now" if now else ""}" style="height:{max(p["pct"], 4) * 1.1:.0f}px"></u></div>')
        labels.append(f"<span>{lab}</span>")
        m = mine.get(p["id"]) if p["id"] else None
        cls = "now" if now and m == 1 else "ok" if m == 1 else ""
        me.append(f'<div><i class="{cls}">{"✓" if m == 1 else "–"}</i><span>{lab}</span></div>')
    streak = 0
    for p in reversed(pts):
        if p["id"] and mine.get(p["id"]) == 1:
            streak += 1
        elif p["id"]:
            break
    words = (f"{streak} {'turas' if streak == 1 else 'tursan'} an sreath a-nis. Cùm a’ dol!" if streak else "Cùm a’ dol!")
    return f"""<div class="sg-panel sg-class"><div class="hd"><h4>An clas air fad</h4>
      <span class="aim">Amas: {float(aim['aim_pct']) if aim else 83:.0f}%</span></div>
      <div class="sg-bars">{''.join(bars)}</div><div class="sg-xl">{''.join(labels)}</div>
      <h4 style="margin-top:18px">Thusa</h4><div class="sg-me-row">{''.join(me)}</div>
      <p class="streak">{words}</p><p class="note">Chan fhaic duine eile na puingean agad fhèin.</p></div>"""


def done_screen(lesson: dict, piece: dict) -> None:
    style.top_bar(None, 3, edge=True)
    words = len((piece["draft_text"] or "").split())
    found = one("""select count(*) as n from reviews r join highlights h on h.review_id = r.id
                   where r.reviewer_piece_id = %s""", (piece["id"],))["n"]
    fixed = one("""select count(*) as n from reviews r join highlights h on h.review_id = r.id
                   where r.target_piece_id = %s and h.writer_response = 'fixed'""", (piece["id"],))["n"]
    left, right = st.columns([1, 1.05], gap="large")
    with left:
        st.markdown(f"""<div class="sg-done"><div class="thanks">{style.avatar(piece['anon_name'], 70)}
            Tapadh leat, {esc(piece['anon_name'])}.</div>
          <h1 class="sg-h">Math fhèin!<br><span class="y">Tha thu deiseil.</span></h1>
          <div class="sg-stats"><div class="sg-stat"><b>{words}</b><span>faclan sgrìobhte</span></div>
            <div class="sg-stat"><b>{found}</b><span>mearachdan a lorg thu</span></div>
            <div class="sg-stat wide"><b>{fixed}</b><span>rudan a cheartaich thu</span></div></div></div>""",
                    unsafe_allow_html=True)
        if st.button("Fàg an sgrìn shlàn", key="leave_fs"):
            ss[f"released_{piece['id']}"] = True
    watch_only(piece["id"], release=True)
    if lesson["show_pupil_chart"]:
        with right:
            st.markdown(class_panel(lesson), unsafe_allow_html=True)


# ---------- 2. Tagh ----------
def choose_screen(lesson: dict, piece: dict | None) -> None:
    if piece and not ss.get("changing"):
        waiting(lesson, piece, 0, ("Sgoinneil!", "Fuirich mionaid."),
                "Tha do roghainn agad. Tòisichidh an uaireadair nuair a bhrùthas an tidsear am putan.")
        if st.button("Atharraich mo roghainn", key="change"):
            ss.changing = True
            st.rerun()
        return
    s = class_settings(lesson["class_id"])
    past = L.past_pieces(pupil["id"], lesson["id"])
    key = f"choose_{lesson['id']}_{ss.get('choose_n', 0)}"
    v = editor(
        "choose", key=key, hdr=hdr(None, 0), lesson_label=f"Leasan {lesson_number(lesson['class_id'], lesson['id'])}",
        prompts=[{"id": p["id"], "letter": p["letter"], "text": p["text"]} for p in L.prompts(lesson["id"])],
        past=[{"id": p["id"], "label": f"{p['title'] or 'Gun tiotal'} · {p['date']:%-d/%-m}"} for p in past],
        musts=s["must_haves"],
        current={"prompt_id": piece["prompt_id"], "own_title": piece["own_title"], "continued_from": piece["continued_from"]} if piece else None,
    )
    if fresh(v, key) and v.get("kind") == "choose":
        L.choose(lesson, pupil["id"], prompt_id=v.get("prompt_id"), own_title=(v.get("own_title") or "").strip() or None,
                 continued_from=v.get("continued_from"))
        ss.changing = False
        ss.choose_n = ss.get("choose_n", 0) + 1
        st.rerun()


# ---------- 3. Sgrìobh ----------
def write_screen(lesson: dict, piece: dict) -> None:
    s = class_settings(lesson["class_id"])
    prompt = prompt_text(piece["prompt_id"]) if piece["prompt_id"] else None
    earlier = None
    if piece["continued_from"]:
        ek = "earlier_" + piece["id"]
        if ek not in ss:
            ss[ek] = {"title": piece["title"] or "", "text": L.story_so_far(piece["continued_from"])}
        earlier = ss[ek]
    end = piece.get("ends") or L.end_time(piece["id"])
    key = f"write_{piece['id']}"
    v = editor(
        "write", key=key, hdr=hdr(piece["anon_name"], 0),
        piece_id=piece["id"], text=piece["draft_text"], title=piece["title"] or piece["own_title"] or "",
        saved_at_ms=ms(piece["draft_saved_at"]), end_ms=ms(end), now_ms=ms(piece.get("db_now") or L.now()),
        duration_ms=(lesson["duration_s"] + piece["extra_time_s"]) * 1000,
        paused=lesson["paused"], locked=piece["locked_at"] is not None,
        spellcheck=lesson["spellcheck_on"], custom_words=class_words(lesson["class_id"]),
        prompt=prompt or piece["own_title"] or (piece["title"] and f"Lean air: {piece['title']}"),
        musthaves=s["must_haves"], chips=s["chips"], earlier=earlier,
        ack_delta=ss.get("ackd_" + piece["id"], 0), ack_event=ss.get(f"ackev_{piece['id']}", 0),
    )
    if fresh(v, key) and v.get("kind") == "save":
        ok, top = L.save_draft(piece["id"], v.get("text", ""), v.get("title"), v.get("deltas", []))
        if ok:
            ss["ackd_" + piece["id"]] = max(ss.get("ackd_" + piece["id"], 0), top)
        ss[f"ackev_{piece['id']}"] = max(ss.get(f"ackev_{piece['id']}", 0), L.save_events(piece["id"], v.get("events")))


# ---------- 5. Sgrùd ----------
def proofread_screen(lesson: dict, piece: dict) -> None:
    rv = L.review_by(piece["id"])
    if not rv:
        waiting(lesson, piece, 1, ("Chan eil sgrìobhadh", "agad an-diugh."),
                "Cha robh sgrìobhadh eile ri fhaighinn dhut an turas seo. Fuirich gus an tòisich Ceartaich.")
        return
    if rv["submitted_at"]:
        waiting(lesson, piece, 1, ("Taing!", "Fuirich mionaid."),
                "Chaidh do sgrùdadh a chur air ais. Tòisichidh an ath cheum nuair a bhrùthas an tidsear am putan.")
        return
    target = one("select * from pieces where id = %s", (rv["target_piece_id"],))
    key = f"proof_{rv['id']}"
    v = editor(
        "proofread", key=key, hdr=hdr(piece["anon_name"], 1), piece_id=piece["id"], text=target["draft_text"], title=target["title"],
        writer_anon=target["anon_name"], writer_avatar=style.avatar_svg(target["anon_name"]),
        tags=L.lesson_tags(lesson), highlights=L.highlights(rv["id"]),
        fix_box_on=lesson["fix_box_on"], ack_event=ss.get(f"ackev_{piece['id']}", 0),
    )
    if fresh(v, key):
        ss[f"ackev_{piece['id']}"] = max(ss.get(f"ackev_{piece['id']}", 0), L.save_events(piece["id"], v.get("events")))
        if v.get("kind") in ("highlights", "submit"):
            hls = v.get("highlights", [])
            if not lesson["fix_box_on"]:
                for h in hls:
                    h["suggestion"] = None
            L.save_highlights(rv["id"], hls, target["draft_text"])
        if v.get("kind") == "submit":
            L.submit_review(rv, bool(v.get("no_mistakes")))
            st.rerun()


# ---------- 6. Ceartaich ----------
def correct_screen(lesson: dict, piece: dict) -> None:
    rv = L.review_of(piece["id"])
    if not rv:
        waiting(lesson, piece, 2, ("Cha deach do sgrìobhadh", "a sgrùdadh."),
                "Leugh thairis air an sgrìobhadh agad aon turas eile, agus fuirich gus an crìochnaich an tidsear.")
        return
    hls = L.highlights(rv["id"])
    reviewer = anon_of(rv["reviewer_piece_id"])
    if not hls:
        style.top_bar(piece["anon_name"], 2)
        st.markdown(f"""<div class="sg-wait">{style.avatar(reviewer, 96)}
          <h1 class="sg-h">Cha do lorg {esc(reviewer)} <span class="y">mearachd sam bith.</span></h1>
          <p class="sg-sub">Leugh thairis air an sgrìobhadh agad aon turas eile, an uair sin cuir a-steach e.</p></div>""",
                    unsafe_allow_html=True)
        watch_only(piece["id"])
        c = st.columns([1, 1, 1])[1]
        if c.button("Cuir a-steach", key="submit_none", use_container_width=True):
            L.finish_correction(piece["id"])
            st.rerun()
        return
    key = f"corr_{rv['id']}"
    v = editor(
        "correct", key=key, hdr=hdr(piece["anon_name"], 2), piece_id=piece["id"], text=piece["draft_text"], title=piece["title"],
        reviewer_anon=reviewer, reviewer_avatar=style.avatar_svg(reviewer),
        tags=L.lesson_tags(lesson), highlights=hls, fix_box_on=lesson["fix_box_on"],
        ack_event=ss.get(f"ackev_{piece['id']}", 0),
    )
    if fresh(v, key):
        ss[f"ackev_{piece['id']}"] = max(ss.get(f"ackev_{piece['id']}", 0), L.save_events(piece["id"], v.get("events")))
        if v.get("kind") in ("responses", "submit"):
            L.save_responses(rv["id"], v.get("items", []))
        if v.get("kind") == "submit":
            L.finish_correction(piece["id"])
            st.rerun()


# ---------- router (polls every 3 s) ----------
STEP = {"choosing": 0, "writing": 0, "locked": 0, "proofreading": 1, "correcting": 2, "ended": 3}


@st.fragment(run_every=3)
def main() -> None:
    lesson = L.active_lesson(pupil["class_id"])
    if lesson is None:
        last = L.latest_lesson(pupil["class_id"])
        piece = L.piece_for(last["id"], pupil["id"]) if last else None
        if piece and piece["locked_at"]:
            done_screen(last, piece)
        else:
            message(None, ("Halò,", f"{pupil['first_name']}!"), "Chan eil leasan sgrìobhaidh a’ dol an-dràsta.")
        return
    piece = L.piece_with_end(lesson["id"], pupil["id"])
    # Lock on time: only when this pupil's own time is up (the teacher's page locks the rest).
    if lesson["stage"] == "writing" and piece and piece["locked_at"] is None and not lesson["paused"] \
            and piece["ends"] is not None and piece["ends"] <= piece["db_now"]:
        if L.lock_due(lesson["id"]):
            lesson = L.get_lesson(lesson["id"])
            piece = L.piece_with_end(lesson["id"], pupil["id"])
    stage = lesson["stage"]
    sig = (lesson["id"], stage, bool(piece), piece and piece["locked_at"] is not None, piece and piece["submitted_at"] is not None,
           ss.get("changing"))
    if ss.get("sig") not in (None, sig):
        ss.sig = sig
        st.rerun()  # a new screen: redraw the whole page
    ss.sig = sig

    if stage == "setup":
        message(None, ("Fuirich", "mionaid."), "Tha an tidsear a’ deasachadh an leasain.")
    elif stage == "choosing":
        choose_screen(lesson, piece)
    elif stage in ("writing", "locked"):
        if stage == "writing" and piece is None:
            L.ensure_piece(lesson, pupil["id"])
            piece = L.piece_with_end(lesson["id"], pupil["id"])
        recently = piece and piece["locked_at"] and (piece["db_now"] - piece["locked_at"]).total_seconds() < 8
        if piece and (piece["locked_at"] is None or recently):
            write_screen(lesson, piece)
        else:
            waiting(lesson, piece, 1, ("Sgoinneil!", "Fuirich mionaid."),
                    "Chaidh an sgrìobhadh agad gu cuideigin eile. Tòisichidh an ath cheum nuair a bhrùthas an tidsear am putan.")
    elif piece is None or not (piece["draft_text"] or "").strip():
        message(STEP.get(stage), ("Cha do sgrìobh thu", "an-diugh."), "Bruidhinn ris an tidsear.")
    elif stage == "proofreading":
        proofread_screen(lesson, piece)
    elif stage == "correcting":
        if piece["submitted_at"]:
            done_screen(lesson, piece)
        else:
            correct_screen(lesson, piece)


main()
st.markdown("<div style='height:30px'></div>", unsafe_allow_html=True)
if st.button("Chan e mise a th’ ann", key="logout"):
    ss.new_token = None
    ss.clear_token = True
    ss.pop("sig", None)
    st.rerun()
