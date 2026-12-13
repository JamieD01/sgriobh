"""Pupil app: dark teal shell, white writing page, yellow press-buttons.
Screens: Clàraich a-steach → Tagh → Sgrìobh → Fuirich → Sgrùd → Ceartaich → Deiseil."""
from __future__ import annotations

from datetime import timezone

import altair as alt
import pandas as pd
import streamlit as st

from sgriobh_app import auth, style
from sgriobh_app import lesson as L
from sgriobh_app.db import one, q, secrets_ready
from sgriobh_app.editor import editor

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


def page(html: str) -> None:
    st.markdown(f'<div class="sg-page">{html}</div>', unsafe_allow_html=True)


# ---------- device memory ----------
dev = editor("device", key="device", set_token=ss.get("new_token"), clear=ss.get("clear_token", False))
if dev is None:
    page("<p>A’ luchdadh…</p>")
    st.stop()
token = ss.get("new_token") or (None if ss.get("clear_token") else dev.get("token"))
pupil = auth.pupil_from_token(token)


# ---------- 1. Clàraich a-steach ----------
def keypad(key: str) -> str | None:
    """On-screen keypad with PIN dots. Returns the 4 digits once complete."""
    pin = ss.get(key, "")
    dots = "".join('<span class="dot on"></span>' if i < len(pin) else '<span class="dot"></span>' for i in range(4))
    st.markdown(f'<div class="pin">{dots}</div>', unsafe_allow_html=True)
    rows = [["1", "2", "3"], ["4", "5", "6"], ["7", "8", "9"], ["⌫", "0", "✓"]]
    for r in rows:
        cols = st.columns([1, 1, 1, 1, 1])
        for c, label in zip(cols[1:4], r):
            if c.button(label, key=f"{key}_{label}", use_container_width=True):
                if label == "⌫":
                    ss[key] = pin[:-1]
                elif label == "✓":
                    if len(pin) == 4:
                        return pin
                elif len(pin) < 4:
                    ss[key] = pin + label
                st.rerun()
    return None


def login() -> None:
    step = ss.get("login_step", "code")
    st.markdown('<div class="sg-head"><h1>Sgrìobh</h1></div>', unsafe_allow_html=True)
    if step == "code":
        with st.form("code"):
            st.markdown("### Còd a’ chlas")
            code = st.text_input("Còd a’ chlas", label_visibility="collapsed", max_chars=12)
            if st.form_submit_button("Air adhart"):
                cls = auth.class_by_code(code)
                if cls:
                    ss.login_class = cls["id"]
                    ss.login_step = "name"
                    st.rerun()
                st.error("Cha do lorg sinn an còd sin.")
        return
    if step == "name":
        st.markdown("### Cò thusa?")
        pupils = auth.class_pupils(ss.login_class)
        cols = st.columns(3)
        for i, p in enumerate(pupils):
            if cols[i % 3].button(p["first_name"], key="n_" + p["id"], use_container_width=True):
                ss.login_pupil = p["id"]
                ss.login_step = "pin"
                ss.pin1 = ""
                st.rerun()
        if st.button("← Air ais"):
            ss.login_step = "code"
            st.rerun()
        return
    p = one("select * from pupils where id = %s", (ss.login_pupil,))
    setting = p["pin_hash"] is None or p["pin_reset_required"]
    if setting and ss.get("pin_first"):
        st.markdown(f"### {p['first_name']}: cuir a-steach am PIN a-rithist")
        pin = keypad("pin2")
        if pin:
            if pin == ss.pin_first:
                auth.set_pin(p["id"], pin)
                finish_login(p)
            else:
                ss.pin_first = None
                ss.pin2 = ""
                ss.pin1 = ""
                st.error("Cha robh iad an aon rud. Feuch a-rithist.")
                st.rerun()
    else:
        st.markdown(f"### {p['first_name']}: " + ("tagh PIN ùr (4 àireamhan)" if setting else "cuir a-steach do PIN"))
        pin = keypad("pin1")
        if pin:
            if setting:
                ss.pin_first = pin
                ss.pin2 = ""
                st.rerun()
            elif auth.check_pin(p, pin):
                finish_login(p)
            else:
                ss.pin1 = ""
                st.error("Chan eil am PIN ceart.")
    st.caption("Cuimhnichidh an Chromebook seo ort.")
    if st.button("← Chan e mise a th’ ann"):
        ss.login_step = "name"
        st.rerun()


def finish_login(p: dict) -> None:
    ss.new_token = auth.new_device(p["id"])
    ss.clear_token = False
    for k in ("login_step", "pin1", "pin2", "pin_first"):
        ss.pop(k, None)
    st.rerun()


if not pupil:
    login()
    st.stop()


# ---------- shared bits ----------
def header(stage_idx: int, anon: str | None) -> None:
    style.step_bar(stage_idx)
    who = f"{pupil['first_name']}" + (f' · an-diugh: <span class="anon">{style.avatar(anon)} {anon}</span>' if anon else "")
    st.markdown(f'<div class="sg-who">{who}</div>', unsafe_allow_html=True)


def watch_only(piece_id, release=False):
    v = editor("watch", key=f"watch_{piece_id}_{release}", piece_id=piece_id, release=release, exit_fs=release,
               ack_event=ss.get(f"ackev_{piece_id}", 0))
    if fresh(v, f"watch_{piece_id}") and piece_id:
        ss[f"ackev_{piece_id}"] = max(ss.get(f"ackev_{piece_id}", 0), L.save_events(piece_id, v.get("events")))


def waiting(lesson: dict, piece: dict | None, msg: str) -> None:
    done, total = L.stage_progress(lesson)
    dots = "".join(f'<span class="dot{" on" if i < done else ""}"></span>' for i in range(total))
    s = class_settings(lesson["class_id"])
    rules = s["rule_reminders"]
    rule = rules[(pd.Timestamp.now().minute // 2) % len(rules)] if rules else ""
    page(f"""<h2>Fuirich mionaid</h2><p>{msg}</p>
             <div class="dots">{dots}</div><p class="small">{done} de {total} deiseil</p>
             <div class="rule">{rule}</div>""")
    if piece and lesson["stage"] in ("writing", "locked", "proofreading", "correcting"):
        watch_only(piece["id"])


def class_chart(lesson: dict) -> None:
    """Totals only, per session, with the aim line. Never another pupil's data."""
    rows = q(
        """select l.date, count(*) filter (where length(trim(p.draft_text)) > 0) as present,
                  count(*) filter (where s.met = 1) as ach
           from lessons l join pieces p on p.lesson_id = l.id left join scores s on s.piece_id = p.id and s.version = 'draft'
           where l.class_id = %s group by l.date having count(s.id) > 0 order by l.date""",
        (lesson["class_id"],),
    )
    if not rows:
        return
    df = pd.DataFrame(rows)
    df["pct"] = df["ach"] / df["present"].where(df["present"] > 0) * 100
    df["date"] = pd.to_datetime(df["date"])
    aim = one("select aim_pct from aims where id = %s", (lesson["aim_id"],))["aim_pct"]
    ch = alt.layer(
        alt.Chart(df).mark_line(point=True, color="#0F4C4A").encode(
            x=alt.X("date:T", title=None, axis=alt.Axis(format="%d/%m")), y=alt.Y("pct:Q", title="% a’ chlas", scale=alt.Scale(domain=[0, 100]))),
        alt.Chart(pd.DataFrame({"y": [float(aim)]})).mark_rule(color="#2E9E5B", strokeWidth=2).encode(y="y:Q"),
    ).properties(height=200)
    st.markdown('<div class="sg-page"><h3>An clas air fad</h3></div>', unsafe_allow_html=True)
    st.altair_chart(ch, use_container_width=True)
    mine = q(
        """select l.date, s.met from pieces p join lessons l on l.id = p.lesson_id
           left join scores s on s.piece_id = p.id and s.version = 'draft'
           where p.pupil_id = %s order by l.date""",
        (pupil["id"],),
    )
    marks = " ".join(f"<span title='{r['date']:%d/%m}'>{'✓' if r['met'] == 1 else '–'}</span>" for r in mine)
    page(f"<p><b>Thusa:</b> <span class='mine'>{marks}</span></p>")


def done_screen(lesson: dict, piece: dict) -> None:
    words = len((piece["draft_text"] or "").split())
    found = one("""select count(*) as n from reviews r join highlights h on h.review_id = r.id
                   where r.reviewer_piece_id = %s""", (piece["id"],))["n"]
    fixed = one("""select count(*) as n from reviews r join highlights h on h.review_id = r.id
                   where r.target_piece_id = %s and h.writer_response = 'fixed'""", (piece["id"],))["n"]
    page(f"""<h1>Math fhèin!</h1>
      <div class="stats"><div><b>{words}</b><span>facal sgrìobhte</span></div>
      <div><b>{found}</b><span>mearachdan a lorg thu</span></div>
      <div><b>{fixed}</b><span>rudan a cheartaich thu</span></div></div>""")
    if st.button("Fàg an sgrìn shlàn"):
        ss[f"released_{piece['id']}"] = True
    watch_only(piece["id"], release=True)
    if lesson["show_pupil_chart"]:
        class_chart(lesson)


# ---------- 2. Tagh ----------
def choose_screen(lesson: dict, piece: dict | None) -> None:
    if piece and not ss.get("changing"):
        waiting(lesson, piece, "Tha do roghainn agad. Tòisichidh an tidsear an ùine a dh’aithghearr.")
        if st.button("Atharraich mo roghainn"):
            ss.changing = True
            st.rerun()
        return
    s = class_settings(lesson["class_id"])
    st.markdown('<div class="sg-page"><h2>Dè a sgrìobhas tu an-diugh?</h2></div>', unsafe_allow_html=True)
    ps = L.prompts(lesson["id"])
    past = L.past_pieces(pupil["id"], lesson["id"])
    opts = [f"{p['letter']}: {p['text']}" for p in ps] + ["Mo roghainn fhèin"] + (["Lean air adhart le sgeulachd"] if past else [])
    with st.container(border=True):
        pick = st.radio("Tagh", opts, label_visibility="collapsed", key="pick")
        own = cont = None
        if pick == "Mo roghainn fhèin":
            own = st.text_input("Tiotal", placeholder="Sgrìobh an tiotal agad", key="own_title", max_chars=120)
        elif pick == "Lean air adhart le sgeulachd":
            labels = {p["id"]: f"{p['title']} ({p['date']:%d/%m})" for p in past}
            cont = st.selectbox("Cò an sgeulachd?", list(labels), format_func=labels.get, key="cont")
    musts = " · ".join(s["must_haves"])
    st.markdown(f'<div class="musts"><b>Feumaidh tu:</b> {musts}</div>', unsafe_allow_html=True)
    if st.button("Tha mi deiseil", type="primary", use_container_width=True):
        if pick == "Mo roghainn fhèin" and not (own or "").strip():
            st.error("Sgrìobh tiotal an toiseach.")
            return
        prompt_id = None
        for p in ps:
            if pick.startswith(p["letter"] + ":"):
                prompt_id = p["id"]
        L.choose(lesson, pupil["id"], prompt_id=prompt_id, own_title=(own or "").strip() or None,
                 continued_from=cont if pick == "Lean air adhart le sgeulachd" else None)
        ss.changing = False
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
    words = class_words(lesson["class_id"])
    key = f"write_{piece['id']}"
    v = editor(
        "write", key=key,
        piece_id=piece["id"], text=piece["draft_text"], title=piece["title"] or piece["own_title"] or "",
        saved_at_ms=ms(piece["draft_saved_at"]), end_ms=ms(end), now_ms=ms(piece.get("db_now") or L.now()),
        duration_ms=(lesson["duration_s"] + piece["extra_time_s"]) * 1000,
        paused=lesson["paused"], locked=piece["locked_at"] is not None,
        spellcheck=lesson["spellcheck_on"], custom_words=words,
        prompt=prompt or (piece["own_title"] and f"Do roghainn fhèin: {piece['own_title']}"),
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
        waiting(lesson, piece, "Chan eil sgrìobhadh agad ri sgrùdadh an-diugh.")
        return
    if rv["submitted_at"]:
        waiting(lesson, piece, "Taing! Chaidh do sgrùdadh a chur air ais.")
        return
    target = one("select * from pieces where id = %s", (rv["target_piece_id"],))
    key = f"proof_{rv['id']}"
    v = editor(
        "proofread", key=key, piece_id=piece["id"], text=target["draft_text"], title=target["title"],
        writer_anon=target["anon_name"], tags=L.lesson_tags(lesson), highlights=L.highlights(rv["id"]),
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
        waiting(lesson, piece, "Cha deach do sgrìobhadh a sgrùdadh an-diugh.")
        return
    hls = L.highlights(rv["id"])
    reviewer = one("select anon_name from pieces where id = %s", (rv["reviewer_piece_id"],))["anon_name"]
    if not hls:
        page(f"<h2>Cha do lorg {reviewer} mearachd sam bith.</h2><p>Leugh thairis air an sgrìobhadh agad aon turas eile.</p>")
        watch_only(piece["id"])
        if st.button("Cuir a-steach", type="primary"):
            L.finish_correction(piece["id"])
            st.rerun()
        return
    key = f"corr_{rv['id']}"
    v = editor(
        "correct", key=key, piece_id=piece["id"], text=piece["draft_text"], title=piece["title"],
        reviewer_anon=reviewer, tags=L.lesson_tags(lesson), highlights=hls, fix_box_on=lesson["fix_box_on"],
        ack_event=ss.get(f"ackev_{piece['id']}", 0),
    )
    if fresh(v, key):
        ss[f"ackev_{piece['id']}"] = max(ss.get(f"ackev_{piece['id']}", 0), L.save_events(piece["id"], v.get("events")))
        if v.get("kind") in ("responses", "submit"):
            L.save_responses(rv["id"], v.get("items", []))
        if v.get("kind") == "submit":
            L.finish_correction(piece["id"])
            st.rerun()


# ---------- router (polls every 2 s) ----------
STEP = {"choosing": 0, "writing": 0, "locked": 0, "proofreading": 1, "correcting": 2, "ended": 2}


@st.fragment(run_every=3)
def main() -> None:
    lesson = L.active_lesson(pupil["class_id"])
    if lesson is None:
        last = L.latest_lesson(pupil["class_id"])
        piece = L.piece_for(last["id"], pupil["id"]) if last else None
        if piece and piece["locked_at"]:
            header(2, piece["anon_name"])
            done_screen(last, piece)
        else:
            header(0, None)
            page("<h2>Halò!</h2><p>Chan eil leasan sgrìobhaidh a’ dol an-dràsta.</p>")
        return
    piece = L.piece_with_end(lesson["id"], pupil["id"])
    # Lock on time: only when this pupil's own time is up (the teacher's page locks the rest).
    if lesson["stage"] == "writing" and piece and piece["locked_at"] is None and not lesson["paused"] \
            and piece["ends"] is not None and piece["ends"] <= piece["db_now"]:
        if L.lock_due(lesson["id"]):
            lesson = L.get_lesson(lesson["id"])
            piece = L.piece_with_end(lesson["id"], pupil["id"])
    stage = lesson["stage"]
    sig = (lesson["id"], stage, bool(piece), piece and piece["locked_at"] is not None, piece and piece["submitted_at"] is not None)
    if ss.get("sig") not in (None, sig):
        ss.sig = sig
        st.rerun()  # a new screen: redraw the whole page
    ss.sig = sig
    header(STEP.get(stage, 0), piece["anon_name"] if piece else None)

    if stage == "setup":
        page("<h2>Fuirich mionaid</h2><p>Tha an tidsear a’ deasachadh an leasain.</p>")
    elif stage == "choosing":
        choose_screen(lesson, piece)
    elif stage in ("writing", "locked"):
        if stage == "writing" and piece is None:
            L.ensure_piece(lesson, pupil["id"])
            piece = L.piece_with_end(lesson["id"], pupil["id"])
        recently = piece and piece["locked_at"] and (L.now() - piece["locked_at"]).total_seconds() < 8
        if piece and (piece["locked_at"] is None or recently):
            write_screen(lesson, piece)
        else:
            waiting(lesson, piece, "Tha do sgrìobhadh glaiste is sàbhailte. Fuirich gus an tòisich an sgrùdadh.")
    elif piece is None or not (piece["draft_text"] or "").strip():
        page("<h2>Cha do sgrìobh thu an-diugh</h2><p>Bruidhinn ris an tidsear.</p>")
    elif stage == "proofreading":
        proofread_screen(lesson, piece)
    elif stage == "correcting":
        if piece["submitted_at"]:
            done_screen(lesson, piece)
        else:
            correct_screen(lesson, piece)


main()
st.markdown("<div style='height:40px'></div>", unsafe_allow_html=True)
if st.button("Chan e mise a th’ ann", key="logout"):
    ss.new_token = None
    ss.clear_token = True
    ss.pop("sig", None)
    st.rerun()
