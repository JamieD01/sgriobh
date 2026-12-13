"""Teacher app (light theme): runs every stage, scores, live view, data, aims, settings."""
from __future__ import annotations

import hashlib
import hmac
import html as htmlmod
import json
from datetime import date, timezone

import altair as alt
import pandas as pd
import streamlit as st

from sgriobh_app import auth, data
from sgriobh_app import lesson as L
from sgriobh_app.db import health, one, q, secrets_ready, teacher_password, tx
from sgriobh_app.editor import editor

ss = st.session_state
st.markdown(
    """<style>
  @import url('https://fonts.googleapis.com/css2?family=Fredoka:wght@500;600;700&family=Nunito:wght@400;600;700;800&display=swap');
  :root { --ink: #1f2a32; --muted: #66737b; --line: #e6e9ec; --soft: #f4f6f7; --yellow: #f7d55e; --yd: #e3b93a; }
  html, body, [data-testid="stAppViewContainer"], [data-testid="stMarkdownContainer"], button, input, textarea {
    font-family: 'Nunito', system-ui, sans-serif; }
  [data-testid="stAppViewContainer"] { background: #fff; color: var(--ink); }
  [data-testid="stHeader"] { display: none; }
  [data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"] { display: none; }
  [data-stale="true"], .stale-element { opacity: 1 !important; transition: none !important; }
  [data-testid="stStatusWidget"] { visibility: hidden; }
  .block-container { padding-top: 84px !important; max-width: 1240px; }
  h1, h2, h3, h4, .fr { font-family: 'Fredoka', 'Nunito', sans-serif !important; color: var(--ink); }

  /* top bar + tabs as its nav */
  .tk-top { position: fixed; top: 0; left: 0; right: 0; height: 66px; background: #24313e; z-index: 999980;
            display: flex; align-items: center; gap: 18px; padding: 0 30px; color: #fff; }
  .tk-top b { font: 700 25px 'Fredoka', sans-serif; letter-spacing: -.3px; }
  .tk-top b i { color: var(--yellow); font-style: normal; }
  .tk-top span { color: #c9d3da; font-size: 15px; }
  .stTabs [data-baseweb="tab-list"] { position: fixed; top: 0; right: 26px; height: 66px; z-index: 999990;
            align-items: center; gap: 6px; background: transparent; }
  .stTabs [data-baseweb="tab"] { color: #fff; background: transparent; border-radius: 9px; padding: 8px 14px; height: auto; }
  .stTabs [data-baseweb="tab"] p { font-size: 15px; font-weight: 600; }
  .stTabs [aria-selected="true"] { background: #3a4754; }
  .stTabs [data-baseweb="tab-highlight"], .stTabs [data-baseweb="tab-border"] { display: none; }

  /* buttons */
  .stButton button, .stDownloadButton button, .stFormSubmitButton button, [data-testid="stPopover"] button {
    border-radius: 11px; border: 1.5px solid #d5dade; background: #fff; color: var(--ink); font-weight: 700; }
  .stButton button[kind="primary"], .stDownloadButton button[kind="primary"], .stFormSubmitButton button[kind="primary"] {
    background: var(--yellow); border: 0; box-shadow: 0 4px 0 var(--yd); color: var(--ink); font-weight: 800; }
  .stButton button[kind="primary"]:hover { background: #f9dc74; color: var(--ink); }
  .stButton button[kind="tertiary"] { border: 0; background: transparent; color: #2a6f8f; text-decoration: underline;
    padding: 0; min-height: 0; font-weight: 600; font-size: 13px; }

  .kicker { color: var(--muted); font-size: 14px; margin-bottom: -6px; }
  .headline { font: 700 40px/1.15 'Fredoka', sans-serif; color: var(--ink); margin: 0 0 6px; }
  .sec { font: 600 22px 'Fredoka', sans-serif; color: var(--ink); margin: 18px 0 10px; display: flex; gap: 8px; align-items: center; }
  .sec .n { background: #f9d7d2; color: #b23a2b; font: 700 13px 'Nunito'; border-radius: 99px; padding: 1px 8px; }
  .small { color: var(--muted); font-size: 13px; line-height: 1.45; }

  /* stage cards */
  .st-key-stages { border: 1px solid var(--line); border-radius: 16px; padding: 12px 14px 6px; }
  .stage { border-radius: 12px; padding: 14px 16px; min-height: 78px; background: var(--soft); color: #8a959c; }
  .stage b { display: block; font: 600 17px 'Fredoka', sans-serif; }
  .stage small { font-size: 13px; }
  .stage.done { background: #e5f1e7; color: #3f7a4e; }
  .stage.on { background: #24313e; color: #fff; }
  .stage.on small { color: #c9d3da; }
  .stage .pbar { height: 7px; background: #46545f; border-radius: 99px; margin-top: 8px; overflow: hidden; }
  .stage .pbar i { display: block; height: 100%; background: var(--yellow); }
  .advnote { text-align: center; color: var(--muted); font-size: 13px; margin-top: -4px; }

  /* table */
  .tt { width: 100%; border-collapse: separate; border-spacing: 0; border: 1px solid var(--line); border-radius: 14px; overflow: hidden; font-size: 15px; }
  .tt th { background: var(--soft); color: var(--muted); font-weight: 600; font-size: 13px; text-align: left; padding: 12px; }
  .tt td { padding: 12px; border-top: 1px solid var(--line); vertical-align: middle; }
  .tt td:first-child { font-weight: 800; }
  .tt .c { text-align: center; }
  .bd { display: inline-block; min-width: 28px; padding: 3px 8px; border-radius: 8px; font-weight: 800; text-align: center; }
  .bd.b1 { background: #dff1e3; color: #2f7a45; }
  .bd.b0 { background: #f9d7d2; color: #b23a2b; }
  .bd.bx { color: #a6b0b6; }

  /* side panels */
  .panel { background: var(--soft); border-radius: 14px; padding: 12px; }
  .al { background: #fff; border-radius: 11px; padding: 10px 12px; margin-bottom: 8px; font-size: 14px; }
  .al .dot { display: inline-block; width: 9px; height: 9px; border-radius: 99px; margin-right: 7px; }
  .al small { color: var(--muted); }
  .circ { background: var(--soft); border-radius: 14px; padding: 14px 18px; font-size: 15px; line-height: 1.9; }
  .st-key-alerts { background: var(--soft); border-radius: 14px; padding: 12px; gap: 0; }
  .st-key-alerts [data-testid="stVerticalBlock"] { gap: 0; }
  .st-key-alerts [data-testid="stMarkdownContainer"] { margin-bottom: 0 !important; }
  .st-key-alerts .al { margin: 0; border-radius: 11px 11px 0 0; padding-bottom: 2px; }
  .st-key-alerts .stButton { background: #fff; border-radius: 0 0 11px 11px; padding: 0 12px 9px; margin-bottom: 8px; }
  .st-key-alerts .stButton button p { font-size: 13px; }

  /* tag bars */
  .tb { display: grid; grid-template-columns: 170px 1fr 30px; gap: 12px; align-items: center; margin: 9px 0; font-size: 15px; }
  .tb .tr { height: 24px; background: #f1f3f4; border-radius: 6px; overflow: hidden; }
  .tb .tr i { display: block; height: 100%; }
  .tb b { text-align: right; }

  /* live tiles */
  .lt-h { background: var(--soft); margin: -16px -16px 0; padding: 11px 16px; border-radius: 12px 12px 0 0; display: flex; gap: 8px; align-items: center; }
  .lt-h b { font-weight: 800; } .lt-h span { color: var(--muted); } .lt-h em { margin-left: auto; font-style: normal; color: var(--muted); font-size: 14px; }
  .lt-t { white-space: pre-wrap; font-size: 13.5px; line-height: 1.6; height: 132px; overflow: hidden; display: flex; flex-direction: column; justify-content: center; padding: 8px 0; color: #333; }
  [data-testid="stColumn"] [data-testid="stColumn"] .stButton button { padding: 4px 6px; min-height: 36px; }
  [data-testid="stColumn"] [data-testid="stColumn"] .stButton button p { white-space: nowrap; font-size: 14px; }
  .lt-time { font: 700 19px 'Fredoka', sans-serif; padding-top: 6px; }
  .lt-al { background: #f9dfdb; color: #9b2d20; font-weight: 700; font-size: 13px; margin: 0 -16px -16px; padding: 8px 16px; border-radius: 0 0 12px 12px; }
  .sdot { display:inline-block; width:10px; height:10px; border-radius:99px; }
  .piece { white-space: pre-wrap; font-size: 17px; line-height: 1.7; background: #fafbfc; border: 1px solid var(--line); border-radius: 12px; padding: 12px 14px; }
  .piece mark { background: transparent; border-radius: 3px; }
  .alert { color: #c0392b; font-weight: 600; font-size: 13px; }

  /* aims */
  .aimc { border: 2px solid transparent; background: var(--soft); border-radius: 14px; padding: 12px 16px; }
  .aimc.on { background: #fff; border-color: var(--ink); }
  .aimc small { color: var(--muted); font-size: 13px; } .aimc b { display: block; font-size: 16px; margin: 2px 0; }
  .aimc .ok { color: #3f7a4e; } .aimc .wip { color: #a9661a; }
  .chip { display: inline-block; border: 2px solid var(--c); background: color-mix(in srgb, var(--c) 14%, white); border-radius: 10px;
          padding: 6px 12px; margin: 0 8px 8px 0; font-weight: 800; font-size: 14px; }
  .bar2 { background: var(--soft); border-radius: 14px; padding: 4px 18px; }
</style>""",
    unsafe_allow_html=True,
)

TYPE_GD = {"fullscreen_exit": "dh’fhàg an sgrìn shlàn", "tab_hidden": "dh’fhàg an duilleag",
           "paste_blocked": "feuch ri pasgadh · air a bhacadh", "burst": "mòran teacsa gu h-obann"}
TYPE_DOT = {"fullscreen_exit": "#d9534f", "tab_hidden": "#d9534f", "paste_blocked": "#6b7780", "burst": "#E08A1E"}


def top(sub: str = "") -> None:
    st.markdown(f'<div class="tk-top"><b>Sgrìobh<i>.</i> Tidsear</b><span>{htmlmod.escape(sub)}</span></div>',
                unsafe_allow_html=True)


# ---------- login ----------
if not secrets_ready():
    st.error("DATABASE_URL is not set in secrets yet.")
    st.stop()
expected = teacher_password()
if not expected:
    st.warning("TEACHER_PASSWORD is not set in secrets yet.")
    st.stop()
# This device remembers the teacher: a token derived from the password
# (changing TEACHER_PASSWORD signs every device out).
remember = hmac.new(expected.encode(), b"sgriobh-teacher-device", hashlib.sha256).hexdigest()
tdev = editor("device", key="tdevice", store="sg_teacher", set_token=remember if ss.get("teacher_ok") else None,
              clear=bool(ss.get("teacher_logout")))
if tdev is None:
    st.stop()
if not ss.get("teacher_logout") and tdev.get("token") and hmac.compare_digest(tdev["token"], remember):
    ss.teacher_ok = True
if not ss.get("teacher_ok"):
    top()
    _, mid, _ = st.columns([1, 1.2, 1])
    with mid:
        st.markdown('<div class="headline" style="margin-top:60px">Halò!</div>', unsafe_allow_html=True)
        with st.form("teacher_login"):
            pw = st.text_input("Facal-faire", type="password")
            if st.form_submit_button("Thig a-steach", type="primary"):
                if hmac.compare_digest(pw.encode(), expected.encode()):
                    ss.teacher_ok = True
                    ss.teacher_logout = False
                    q("select sgriobh.purge_old_integrity_events()")  # 90-day retention
                    st.rerun()
                st.error("Chan eil am facal-faire ceart.")
    st.stop()

ok, msg = health()
if not ok:
    st.error(msg)
    st.stop()

# ---------- class picker ----------
classes = q("select * from classes order by created_at")
cls_ids = [c["id"] for c in classes]
default_cls = ss.get("cls") if ss.get("cls") in cls_ids else (cls_ids[-1] if cls_ids else None)
cls_id = default_cls
if len(cls_ids) > 1:
    _, cB = st.columns([4, 1])
    cls_id = cB.selectbox("Clas", cls_ids, index=cls_ids.index(default_cls), label_visibility="collapsed",
                          format_func=lambda i: next(c["name"] + " · " + c["class_code"] for c in classes if c["id"] == i))
ss.cls = cls_id
cls = next((c for c in classes if c["id"] == cls_id), None)
s = L.settings(cls) if cls else dict(L.DEFAULT_SETTINGS)
top(f"{cls['name']} · Còd: {cls['class_code']}" if cls else "")
if not classes:
    st.info("Chan eil clas ann fhathast. Cruthaich fear ann an Sgoilearan.")

tabs = st.tabs(["An-diugh", "Sealladh beò", "Clàr ruith", "Amasan", "Sgoilearan"])


def esc(t) -> str:
    return htmlmod.escape(t or "")


def render_marked(text: str, hls: list[dict], tags: dict) -> str:
    out, i = "", 0
    for h in sorted(hls, key=lambda h: h["start"]):
        t = tags.get(h["tag_id"], {"colour": "#999", "label": "?"})
        out += esc(text[i:h["start"]])
        resp = {"fixed": " ✓", "not_wrong": " ✗?", "unaddressed": " …"}.get(h.get("writer_response") or "", "")
        out += (f'<mark title="{esc(t["label"])}" style="background:{t["colour"]}33;border-bottom:3px solid {t["colour"]}">'
                f'{esc(text[h["start"]:h["end"]])}<sup>{esc(resp)}</sup></mark>')
        i = h["end"]
    return out + esc(text[i:])


def upsert_score(piece_id: str, version: str, met, sc=None) -> None:
    if met is None:
        q("delete from scores where piece_id = %s and version = %s", (piece_id, version))
        return
    sc = sc or {}
    q("""insert into scores (piece_id, version, met, sc1, sc2, sc3) values (%s, %s, %s, %s, %s, %s)
         on conflict (piece_id, version) do update set met = excluded.met,
           sc1 = coalesce(excluded.sc1, scores.sc1), sc2 = coalesce(excluded.sc2, scores.sc2),
           sc3 = coalesce(excluded.sc3, scores.sc3), scored_at = now()""",
      (piece_id, version, met, sc.get("sc1"), sc.get("sc2"), sc.get("sc3")))


def badge(v) -> str:
    return {1: '<span class="bd b1">1</span>', 0: '<span class="bd b0">0</span>'}.get(v, '<span class="bd bx">…</span>')


def dur_gd(sec) -> str:
    """' · 1 mion 40 d' / ' · 12 d' / '' for an event's length."""
    if not sec or float(sec) < 1:
        return ""
    sec = int(float(sec))
    return f" · {sec // 60} mion {sec % 60} d" if sec >= 60 else f" · {sec} d"


def mmss(sec: float) -> str:
    sec = max(0, int(sec))
    return f"{sec // 60}:{sec % 60:02d}"


def lesson_no(lid: str) -> int:
    r = one("""select count(*) as n from lessons where class_id = %s
               and date <= (select date from lessons where id = %s)""", (cls_id, lid))
    return r["n"] if r else 0


def setting_toggle(label: str, desc: str, key: str, col: str, disabled: bool = False) -> None:
    a, b = st.columns([5, 1], vertical_alignment="center")
    a.markdown(f"**{label}**<br><span class='small'>{desc}</span>", unsafe_allow_html=True)
    v = b.toggle(label, value=bool(s[key]), key=f"tg_{key}", label_visibility="collapsed", disabled=disabled)
    if v != bool(s[key]):
        L.save_settings(cls_id, {key: v})
        act = L.active_lesson(cls_id)
        if act:
            q(f"update lessons set {col} = %s where id = %s", (v, act["id"]))
        st.rerun()


VERB = {"writing": "a’ sgrìobhadh", "proofreading": "a’ sgrùdadh", "correcting": "a’ ceartachadh"}


# =====================================================================
# 8. Tidsear: An-diugh
# =====================================================================
with tabs[0]:
    if cls:
        lessons = q("select * from lessons where class_id = %s order by date desc, started_at desc nulls first", (cls_id,))
        active = L.active_lesson(cls_id)
        ids = [l["id"] for l in lessons]
        cur = ss.get("lesson") if ss.get("lesson") in ids else (active["id"] if active else (ids[0] if ids else None))
        hL, hR1, hR2 = st.columns([3.2, 1.3, 0.9], vertical_alignment="center")
        with hR1:
            if lessons:
                cur = st.selectbox("Leasan", ids, index=ids.index(cur), label_visibility="collapsed",
                                   format_func=lambda i: next(f"{l['date']:%d/%m} · {l['label'] or 'Leasan'} · {L.STAGE_GD[l['stage']]}"
                                                              for l in lessons if l["id"] == i))
        with hR2.popover("➕ Leasan ùr", use_container_width=True):
            if active:
                st.warning("Tha leasan a’ dol mu thràth. Crìochnaich e mus tòisich thu fear ùr.")
            else:
                with st.form("new_lesson"):
                    d = st.date_input("Ceann-latha", value=date.today(), format="DD/MM/YYYY")
                    label = st.text_input("Ainm (roghainneil)")
                    pr = st.text_area("Cuspairean (aon air gach loidhne: A, B, C…)", height=120)
                    if st.form_submit_button("Fosgail an leasan", type="primary"):
                        ss.lesson = L.create_lesson(cls, d, label, pr.splitlines())
                        st.rerun()
        ss.lesson = cur
        if not lessons:
            hL.markdown('<div class="headline">Gun leasan fhathast</div><p class="small">Brùth ➕ Leasan ùr gus tòiseachadh.</p>',
                        unsafe_allow_html=True)

        if cur:
            lid = cur

            @st.fragment(run_every=5)
            def dashboard(lid: str) -> None:
                lesson = L.get_lesson(lid)
                if lesson["stage"] == "writing":
                    L.lock_due(lid)
                    lesson = L.get_lesson(lid)
                rows = q(
                    """select pu.id as pupil_id, pu.first_name, p.id as piece_id, p.anon_name, p.title, p.own_title,
                              pr.letter, pr.text as prompt, p.draft_text, p.final_text, p.locked_at, p.submitted_at,
                              p.no_mistakes_found, p.continued_from,
                              (select coalesce(title, own_title) from pieces c where c.id = p.continued_from) as cont_title,
                              (select met from scores where piece_id = p.id and version = 'draft') as d_met,
                              (select met from scores where piece_id = p.id and version = 'corrected') as c_met,
                              (select tp.anon_name from reviews r join pieces tp on tp.id = r.target_piece_id where r.reviewer_piece_id = p.id) as reviewing,
                              (select r.submitted_at from reviews r where r.reviewer_piece_id = p.id) as review_done,
                              (select count(*) from reviews r join highlights h on h.review_id = r.id where r.reviewer_piece_id = p.id) as tags_given
                       from pupils pu left join pieces p on p.pupil_id = pu.id and p.lesson_id = %s
                       left join prompts pr on pr.id = p.prompt_id
                       where pu.class_id = %s and pu.active order by pu.first_name""",
                    (lid, cls_id),
                )
                wrote = [r for r in rows if r["piece_id"] and (r["draft_text"] or "").strip()]
                met = sum(1 for r in wrote if r["d_met"] == 1)
                stage = lesson["stage"]
                scored = any(r["d_met"] is not None for r in wrote)
                head = (f"{met} de {len(wrote)} a sgrìobh: ceart (SC 1–3)" if scored
                        else f"Sgrìobh {len(wrote)} · gun sgòr fhathast" if stage in ("proofreading", "correcting", "ended") and wrote
                        else {"setup": "Ullachadh", "choosing": "A’ taghadh cuspair", "writing": "A’ sgrìobhadh",
                              "locked": "Sgrìobhadh glaiste"}.get(stage, f"{len(wrote)} a sgrìobh"))
                st.markdown(f'<div class="kicker">Leasan {lesson_no(lid)} · {esc(lesson["label"] or lesson["date"].strftime("%d/%m/%Y"))}</div>'
                            f'<div class="headline">{esc(head)}</div>', unsafe_allow_html=True)

                # Stage cards + next-step button.
                done_n, total = L.stage_progress(lesson)
                order = [("writing", "Sgrìobh"), ("proofreading", "Sgrùd"), ("correcting", "Ceartaich"), ("ended", "Crìoch")]
                stg = {"setup": "writing", "choosing": "writing", "locked": "writing"}.get(stage, stage)
                k = [o for o, _ in order].index(stg)
                with st.container(key="stages"):
                    cols = st.columns([1, 1, 1, 1, 1.25], vertical_alignment="center")
                    for i, (o, name) in enumerate(order):
                        if i < k:
                            sub = f"✓ {lesson['duration_s'] // 60}:00" if o == "writing" else "✓"
                            cols[i].markdown(f'<div class="stage done"><b>{name}</b><small>{sub}</small></div>', unsafe_allow_html=True)
                        elif i == k and stage != "ended":
                            sub = ("Tagh: " if stage == "choosing" else "") + f"{done_n} de {total} deiseil"
                            if stage == "setup":
                                sub = "Ullachadh"
                            if stage == "writing" and lesson["paused"]:
                                sub = "⏸ Stad"
                            pct = done_n / total * 100 if total else 0
                            cols[i].markdown(f'<div class="stage on"><b>{name}</b><small>{sub}</small>'
                                             f'<div class="pbar"><i style="width:{pct:.0f}%"></i></div></div>', unsafe_allow_html=True)
                        else:
                            cls_ = "stage done" if stage == "ended" else "stage"
                            cols[i].markdown(f'<div class="{cls_}"><b>{name}</b><small>{"✓" if stage == "ended" else "&nbsp;"}</small></div>',
                                             unsafe_allow_html=True)
                    with cols[4]:
                        nxt = L.next_stage(lesson)
                        if nxt:
                            label = {"writing": "Tòisich an ùine →", "proofreading": "Ath cheum: Sgrùd →",
                                     "correcting": "Ath cheum: Ceartaich →", "ended": "Crìochnaich →"}[nxt]
                            if st.button(label, type="primary", use_container_width=True, key="adv"):
                                left = L.unfinished(lesson)
                                if left:
                                    ss.confirm_adv = (lid, left)
                                else:
                                    L.advance(lesson)
                                st.rerun(scope="app")
                            left = L.unfinished(lesson)
                            if left and stage in VERB:
                                st.markdown(f'<div class="advnote">Tha {esc(", ".join(left[:3]))}{"…" if len(left) > 3 else ""} '
                                            f'fhathast {VERB[stage]}</div>', unsafe_allow_html=True)
                        if stage == "writing":
                            if st.button("▶ Lean air adhart" if lesson["paused"] else "⏸ Cuir stad air a h-uile duine",
                                         use_container_width=True, key="pause1"):
                                L.set_pause(lesson, not lesson["paused"])
                                st.rerun(scope="fragment")
                if stage == "proofreading" and len(wrote) == 1:
                    st.warning("Cha do sgrìobh ach aon sgoilear: chan eil sgrùdadh piuthrach ann an-diugh.")

                main, side = st.columns([2.25, 1], gap="large")
                with main:
                    st.markdown('<div class="sec">Cò a sgrìobh, cò a sgrùd</div>', unsafe_allow_html=True)

                    def status(r) -> str:
                        if not r["piece_id"]:
                            return "A’ taghadh" if stage == "choosing" else "—" if stage in ("setup", "writing") else "Cha do sgrìobh"
                        if stage == "choosing":
                            return "Air taghadh"
                        if stage in ("writing", "locked"):
                            return "Glaiste" if r["locked_at"] else "A’ sgrìobhadh"
                        if not (r["draft_text"] or "").strip():
                            return "Cha do sgrìobh"
                        if r["submitted_at"]:
                            return "Deiseil"
                        if stage == "proofreading":
                            return "Sgrùdadh ✓" if r["review_done"] else "A’ sgrùdadh"
                        return "Ceartachadh" if stage == "correcting" else "Deiseil"

                    def task(r) -> str:
                        if r["continued_from"]:
                            return f"Lean air: {r['cont_title'] or '…'}"
                        if r["own_title"]:
                            return f"Fhèin: “{r['own_title']}”"
                        return r["letter"] or ""

                    if ss.get("edit_scores"):
                        tbl = pd.DataFrame([{
                            "piece_id": r["piece_id"], "Sgoilear": r["first_name"],
                            "Dreach": {1: "1", 0: "0"}.get(r["d_met"], "–"),
                            "Ceartaichte": {1: "1", 0: "0"}.get(r["c_met"], "–"),
                        } for r in rows if r["piece_id"]])
                        if not tbl.empty:
                            edited = st.data_editor(
                                tbl, hide_index=True, use_container_width=True, key=f"tbl_{lid}",
                                column_config={"piece_id": None,
                                               "Dreach": st.column_config.SelectboxColumn("Dreach 1/0", options=["–", "1", "0"]),
                                               "Ceartaichte": st.column_config.SelectboxColumn("Ceartaichte 1/0", options=["–", "1", "0"])},
                                disabled=["Sgoilear"])
                            for (_, a), (_, b) in zip(tbl.iterrows(), edited.iterrows()):
                                for col, ver in (("Dreach", "draft"), ("Ceartaichte", "corrected")):
                                    if a[col] != b[col]:
                                        upsert_score(a["piece_id"], ver, int(b[col]) if b[col] in ("1", "0") else None)
                    else:
                        body = "".join(
                            f"<tr><td>{esc(r['first_name'])}</td><td>{esc(r['anon_name']) or '—'}</td><td>{esc(task(r))}</td>"
                            f"<td>{esc(r['reviewing']) or ('—' if stage not in ('choosing', 'writing', 'locked', 'setup') else '')}</td>"
                            f"<td class='c'>{badge(r['d_met']) if r['piece_id'] else ''}</td>"
                            f"<td class='c'>{badge(r['c_met']) if r['piece_id'] else ''}</td>"
                            f"<td class='c'>{r['tags_given'] or (0 if r['piece_id'] else '')}</td><td>{status(r)}</td></tr>"
                            for r in rows)
                        st.markdown(f"""<table class="tt"><tr><th>Sgoilear</th><th>Ainm an-diugh</th><th>Obair</th><th>A’ sgrùdadh</th>
                            <th class="c">Dreachd 1</th><th class="c">Ceartaichte</th><th class="c">Tagan</th><th>Inbhe</th></tr>{body}</table>""",
                                    unsafe_allow_html=True)
                    a, b = st.columns([3, 1.1], vertical_alignment="center")
                    a.markdown('<p class="small">Dreachd 1 = an sgrìobhadh glaiste, airson a’ chlàr ruith oifigeil.</p>', unsafe_allow_html=True)
                    if b.button("✓ Deiseil" if ss.get("edit_scores") else "✎ Cuir sgòran", use_container_width=True, key="edsc"):
                        ss.edit_scores = not ss.get("edit_scores")
                        st.rerun(scope="fragment")

                with side:
                    evs = q("""select e.*, pu.first_name, p.id as piece_id from integrity_events e join pieces p on p.id = e.piece_id
                               join pupils pu on pu.id = p.pupil_id where p.lesson_id = %s order by e.started_at desc""", (lid,))
                    st.markdown(f'<div class="sec">Rabhaidhean <span class="n">{len(evs)}</span></div>', unsafe_allow_html=True)
                    with st.container(key="alerts"):
                        if not evs:
                            st.markdown('<p class="small" style="margin:4px">Chan eil rabhadh ann.</p>', unsafe_allow_html=True)
                        for e in evs[:8]:
                            dur = dur_gd(e["duration_s"])
                            st.markdown(f'<div class="al"><span class="dot" style="background:{TYPE_DOT[e["type"]]}"></span>'
                                        f'<b>{esc(e["first_name"])}</b> {TYPE_GD[e["type"]]}{dur}</div>', unsafe_allow_html=True)
                            if st.button(f"{e['started_at'].astimezone():%H:%M} · Seall ath-chluich", key=f"ev{e['id']}", type="tertiary"):
                                ss.replay_dlg = e["piece_id"]
                                st.rerun()
                        if len(evs) > 8:
                            st.markdown(f'<p class="small">…agus {len(evs) - 8} eile</p>', unsafe_allow_html=True)
                    st.markdown('<p class="small">Ath-chluich: chì thu an sgrìobhadh a’ fàs, iuchair às dèidh iuchrach.</p>', unsafe_allow_html=True)

                    cir = L.circle(lid)
                    st.markdown('<div class="sec">An cearcall an-diugh</div>', unsafe_allow_html=True)
                    if cir:
                        lines = "".join(f"{esc(c['reviewer_name'])} sgrùd {esc(c['target_name'])}<br>" for c in cir)
                        st.markdown(f'<div class="circ">{lines}<span class="small">Òrdugh ùr gach leasan.</span></div>', unsafe_allow_html=True)
                    else:
                        st.markdown('<div class="circ"><span class="small">Thèid an cearcall a dhèanamh nuair a thòisicheas Sgrùd.</span></div>',
                                    unsafe_allow_html=True)
                    if stage in ("writing", "locked") and st.button("Measgaich a-rithist", key="shuffle", use_container_width=True):
                        L.build_circle(lid)
                        st.rerun(scope="fragment")

                bL, bR = st.columns([1.15, 1], gap="large")
                with bL:
                    par = q("""select t.label, t.colour, count(*) as n from reviews r join highlights h on h.review_id = r.id
                               join tags t on t.id = h.tag_id where r.lesson_id = %s group by t.label, t.colour order by n desc""", (lid,))
                    if par:
                        mx = max(p["n"] for p in par)
                        bars = "".join(
                            f'<div class="tb"><span>{esc(p["label"])}</span><div class="tr"><i style="width:{p["n"] / mx * 100:.0f}%;'
                            f'background:{p["colour"]}38;border-right:4px solid {p["colour"]}"></i></div><b>{p["n"]}</b></div>' for p in par)
                        st.markdown(f'<div class="sec">{esc(par[0]["label"])}: am mearachd as cumanta an-diugh</div>{bars}'
                                    f'<p class="small">Tagaichean bho na sgrùdairean, {sum(p["n"] for p in par)} uile gu lèir.</p>',
                                    unsafe_allow_html=True)
                with bR:
                    st.markdown('<div class="sec">Roghainnean</div>', unsafe_allow_html=True)
                    setting_toggle("Bogsa ceartachaidh", "Sgrìobhaidh an sgrùdair ceartachadh; gabhaidh an sgrìobhadair ris no diùltaidh e e.",
                                   "fix_box_on", "fix_box_on")
                    setting_toggle("Litreachadh rè sgrìobhadh", "Dearbhair litreachaidh fhad ’s a tha iad a’ sgrìobhadh.",
                                   "spellcheck_on", "spellcheck_on")
                    setting_toggle("Teacs cleachdaidh", "Teacs ri sgrùdadh ron fhìor fhear (fhathast ri thogail).",
                                   "practice_text_on", "practice_text_on", disabled=True)

            dashboard(lid)

            def piece_viewer(lid: str) -> None:
                lesson = L.get_lesson(lid)
                tags = {t["id"]: t for t in L.lesson_tags(lesson)}
                rows = q("select p.id as piece_id, pu.first_name from pieces p join pupils pu on pu.id = p.pupil_id where p.lesson_id = %s order by pu.first_name", (lid,))
                with st.expander("🔎 Seall pìos agus cuir sgòr SC 1–3", expanded=bool(ss.get("view_piece"))):
                    opts = {r["piece_id"]: r["first_name"] for r in rows if r["piece_id"]}
                    if opts:
                        pid = st.selectbox("Sgoilear", list(opts), format_func=opts.get,
                                           index=list(opts).index(ss["view_piece"]) if ss.get("view_piece") in opts else 0, key="vp")
                        ss.view_piece = pid
                        p = one("select * from pieces where id = %s", (pid,))
                        rv = L.review_of(pid)
                        hls = L.highlights(rv["id"]) if rv else []
                        c1, c2 = st.columns(2)
                        with c1:
                            st.markdown("**Dreach glaiste** (le comharran an sgrùdaidh)")
                            st.markdown(f'<div class="piece">{render_marked(p["draft_text"], hls, tags)}</div>', unsafe_allow_html=True)
                        with c2:
                            st.markdown("**Às dèidh ceartachadh**")
                            st.markdown(f'<div class="piece">{esc(p["final_text"] or "—")}</div>', unsafe_allow_html=True)
                        for ver, name in (("draft", "Dreach"), ("corrected", "Ceartaichte")):
                            sc = one("select * from scores where piece_id = %s and version = %s", (pid, ver)) or {}
                            cols = st.columns([1.2, 1, 1, 1, 1])
                            cols[0].markdown(f"**{name}**")
                            v1 = cols[1].checkbox("SC1", value=bool(sc.get("sc1")), key=f"{pid}{ver}1")
                            v2 = cols[2].checkbox("SC2", value=bool(sc.get("sc2")), key=f"{pid}{ver}2")
                            v3 = cols[3].checkbox("SC3", value=bool(sc.get("sc3")), key=f"{pid}{ver}3")
                            if cols[4].button("Sàbhail", key=f"{pid}{ver}save"):
                                upsert_score(pid, ver, 1 if (v1 and v2 and v3) else 0, {"sc1": v1, "sc2": v2, "sc3": v3})
                                st.rerun()
                        st.caption("Sàbhail: 1 ma tha na trì ceart (leig le aon mhearachd mar a chì thu iomchaidh, agus atharraich an 1/0 le ✎ Cuir sgòran).")
                        if st.toggle("Seall ath-chluich", key=f"rp_{pid}", value=ss.get("replay") == pid):
                            ds = L.replay_deltas(pid)
                            editor("replay", key=f"replay_{pid}_{len(ds)}", deltas=ds)

            piece_viewer(lid)

            if ss.get("replay_dlg"):
                @st.dialog("Ath-chluich", width="large")
                def replay_dialog(pid: str) -> None:
                    who = one("select pu.first_name from pieces p join pupils pu on pu.id = p.pupil_id where p.id = %s", (pid,))
                    st.markdown(f"**{who['first_name']}**: sgrìobhadh, putan air phutan")
                    ds = L.replay_deltas(pid)
                    if ds:
                        editor("replay", key=f"dlg_replay_{pid}_{len(ds)}", deltas=ds)
                    else:
                        st.caption("Chan eil clàr sgrìobhaidh ann.")
                    for e in q("select * from integrity_events where piece_id = %s order by started_at", (pid,)):
                        dur = f" · {float(e['duration_s']):.0f} diog" if e["duration_s"] is not None else ""
                        st.markdown(f'<span class="alert">{e["started_at"].astimezone():%H:%M:%S} {TYPE_GD[e["type"]]}{dur}</span>', unsafe_allow_html=True)
                replay_dialog(ss.pop("replay_dlg"))

            if ss.get("confirm_adv"):
                @st.dialog("A bheil thu cinnteach?")
                def confirm():
                    lid2, left = ss.confirm_adv
                    st.write("Chan eil iad seo deiseil fhathast: **" + ", ".join(left) + "**.")
                    st.caption("Thèid sgrìobhadh a ghlasadh mar a tha e; thèid sgrùdaidhean neo-chrìochnaichte a chur mar a tha iad; "
                               "bidh comharran gun fhuasgladh mar ‘gun dèiligeadh riutha’.")
                    c1, c2 = st.columns(2)
                    if c1.button("Gluais air adhart", type="primary"):
                        L.advance(L.get_lesson(lid2))
                        ss.confirm_adv = None
                        st.rerun()
                    if c2.button("Sguir dheth"):
                        ss.confirm_adv = None
                        st.rerun()
                confirm()

# =====================================================================
# 9. Sealladh beò
# =====================================================================
with tabs[1]:
    if cls:
        @st.fragment(run_every=3)
        def live() -> None:
            lesson = L.active_lesson(cls_id)
            if not lesson or lesson["stage"] not in ("choosing", "writing", "locked"):
                st.info("Chì thu an sgrìobhadh beò nuair a tha leasan aig ìre Sgrìobh.")
                return
            if lesson["stage"] == "writing":
                L.lock_due(lesson["id"])
                lesson = L.get_lesson(lesson["id"])
            h1, h2 = st.columns([3, 1.3], vertical_alignment="center")
            h1.markdown('<div class="headline">A h-uile duine, beò</div><p class="small">⤢ gus sgrìobhadh a mheudachadh</p>',
                        unsafe_allow_html=True)
            if lesson["stage"] == "writing":
                if h2.button("▶ Lean air adhart" if lesson["paused"] else "Cuir stad air a h-uile duine", type="primary", key="pause2",
                             use_container_width=True):
                    L.set_pause(lesson, not lesson["paused"])
                    st.rerun(scope="fragment")
                if lesson["paused"]:
                    st.warning("Tha a h-uile duine air stad.")
            ps = q(f"""select p.*, pu.first_name, {L.END_SQL} as ends,
                         (select count(*) from integrity_events e where e.piece_id = p.id) as alerts
                       from pieces p join pupils pu on pu.id = p.pupil_id join lessons l on l.id = p.lesson_id
                       where p.lesson_id = %s order by pu.first_name""", (lesson["id"],))
            now = L.now()
            zoom = ss.get("zoom")
            if zoom and any(p["id"] == zoom for p in ps):
                p = next(p for p in ps if p["id"] == zoom)
                if st.button("← A h-uile duine"):
                    ss.zoom = None
                    st.rerun(scope="fragment")
                left = max(0, (p["ends"] - now).total_seconds()) if lesson["started_at"] else None
                st.subheader(f"{p['first_name']} · {p['anon_name']}")
                st.caption(("glaiste" if p["locked_at"] else f"{int(left // 60)}:{int(left % 60):02d} air fhàgail") if left is not None else "")
                c1, c2, _ = st.columns([1, 1, 4])
                if c1.button("+2 mion."):
                    L.add_extra(p["id"], 120)
                    st.rerun(scope="fragment")
                if c2.button("+5 mion."):
                    L.add_extra(p["id"], 300)
                    st.rerun(scope="fragment")
                st.markdown(f'<div class="piece">{esc(p["draft_text"]) or "…"}</div>', unsafe_allow_html=True)
                for e in q("select * from integrity_events where piece_id = %s order by started_at desc", (p["id"],)):
                    dur = f" · {float(e['duration_s']):.0f} diog" if e["duration_s"] is not None else ""
                    st.markdown(f'<span class="alert">{e["started_at"].astimezone():%H:%M:%S} {TYPE_GD[e["type"]]}{dur}</span>', unsafe_allow_html=True)
                return
            cols = st.columns(3)
            for i, p in enumerate(ps):
                with cols[i % 3].container(border=True):
                    words = len((p["draft_text"] or "").split())
                    colour = "#c4cbd0" if not lesson["started_at"] or not words else "#3f8a5a"
                    saved = p["draft_saved_at"]
                    if p["alerts"]:
                        colour = "#d9534f"
                    elif saved and not p["locked_at"] and (now - saved).total_seconds() > 30 and lesson["stage"] == "writing":
                        colour = "#E08A1E"  # no save for 30 s
                    st.markdown(f'<div class="lt-h"><span class="sdot" style="background:{colour}"></span><b>{esc(p["first_name"])}</b>'
                                f'<span>{esc(p["anon_name"])}</span><em>{words} facal</em></div>', unsafe_allow_html=True)
                    tail = (p["draft_text"] or "")[-300:]
                    st.markdown(f'<div class="lt-t"><div>{esc(tail) or "<span class=small>Cha do thòisich fhathast.</span>"}</div></div>',
                                unsafe_allow_html=True)
                    left = (p["ends"] - now).total_seconds() if lesson["started_at"] and p["ends"] else None
                    t = "Glaiste" if p["locked_at"] else mmss(left) if left is not None else "–"
                    c0, c1, c2, c3 = st.columns([1, 1.15, 1.15, 0.6], vertical_alignment="center", gap="small")
                    c0.markdown(f'<div class="lt-time">{t}</div>', unsafe_allow_html=True)
                    if lesson["started_at"]:
                        if c1.button("+2 mion", key=f"a2{p['id']}", use_container_width=True):
                            L.add_extra(p["id"], 120)
                            st.rerun(scope="fragment")
                        if c2.button("+5 mion", key=f"a5{p['id']}", use_container_width=True):
                            L.add_extra(p["id"], 300)
                            st.rerun(scope="fragment")
                    if c3.button("⤢", key=f"z{p['id']}", help="Fosgail", use_container_width=True):
                        ss.zoom = p["id"]
                        st.rerun(scope="fragment")
                    if p["alerts"]:
                        e = one("select * from integrity_events where piece_id = %s order by started_at desc limit 1", (p["id"],))
                        dur = dur_gd(e["duration_s"])
                        more = f" (+{p['alerts'] - 1})" if p["alerts"] > 1 else ""
                        st.markdown(f'<div class="lt-al">{TYPE_GD[e["type"]].capitalize()}{dur}{more}</div>', unsafe_allow_html=True)

        live()

# =====================================================================
# 10. Clàr ruith agus às-mhalairt
# =====================================================================
@st.fragment(run_every=20)
def data_tab() -> None:
        aim = L.current_aim(cls_id)
        since = aim["started_on"] if aim and aim["new_chart"] else None
        aim_pct = float(aim["aim_pct"]) if aim else 83.0
        df = data.chart_frame(cls_id, "draft", since)
        res = data.run_chart(df, s, aim_pct, data.annotations(cls_id, "official"), "Clàr ruith oifigeil · dreachd 1 (glaiste)")
        med = res[1] if res else None
        if aim:
            st.markdown(f'<div class="kicker">Amas teagaisg {aim["seq"]} · {esc(aim["wording"][:110])}</div>', unsafe_allow_html=True)
        if not df.empty:
            last = df.iloc[-1]
            pos = ("os cionn an amais" if last["pct"] >= aim_pct else "fon amas") + (
                "" if med is None else ", os cionn a’ mheadhain" if last["pct"] > med else ", fon mheadhan" if last["pct"] < med else ", air a’ mheadhan")
            st.markdown(f'<div class="headline">{int(last["achieving"])} de {int(last["present"])} '
                        f'{"an-diugh" if last["date"].date() == date.today() else "air " + last["date"].strftime("%-d/%-m")}: {pos}</div>',
                        unsafe_allow_html=True)
        if res:
            with st.container(border=True):
                st.altair_chart(res[0], use_container_width=True)
            st.markdown('<p class="small">% a choilean de na sgoilearan a sgrìobh. Puingean làn = pàipear; falamh = bhon aplacaid; '
                        'orains = comharra (6+ air aon taobh, no 5+ a’ dol suas/sìos).</p>', unsafe_allow_html=True)
        else:
            st.info("Chan eil puingean ann fhathast.")

        c1, c2 = st.columns([1, 1], gap="large")
        with c1:
            df2 = data.chart_frame(cls_id, "corrected", since)
            res2 = data.run_chart(df2, s, aim_pct, data.annotations(cls_id, "corrected"), "Clàr ruith 2 · às dèidh ceartachaidh", show_median=False)
            if res2:
                with st.container(border=True):
                    st.altair_chart(res2[0].properties(height=200), use_container_width=True)
                st.markdown('<p class="small">Seallaidh e dè na dh’ionnsaich iad bhon sgrùdadh.</p>', unsafe_allow_html=True)
        with c2:
            st.markdown('<div class="sec">Às-mhalairt</div>', unsafe_allow_html=True)
            incl = st.checkbox("Cuir a-steach na puingean bunaiteach (pàipear)", value=False)
            csv = data.wave5_csv(cls_id, incl)
            st.download_button("Airson WAVE 5 (CSV)", csv, file_name=f"sgriobh_wave5_{date.today():%Y%m%d}.csv", mime="text/csv", type="primary")
            st.dataframe(pd.read_csv(__import__("io").StringIO(csv)), hide_index=True, use_container_width=True)
            cur = L.latest_lesson(cls_id)
            if cur:
                st.download_button("An leasan seo (.xlsx)", data.xlsx(data.pupil_rows(cls_id, cur["id"])),
                                   file_name=f"sgriobh_{cur['date']:%Y%m%d}.xlsx")
            st.download_button("A h-uile leasan (.xlsx)", data.xlsx(data.pupil_rows(cls_id)), file_name="sgriobh_uile.xlsx")
        st.divider()
        c1, c2 = st.columns([1, 1], gap="large")
        with c1:
            st.markdown('<div class="sec">Nòtaichean air a’ chlàr</div>', unsafe_allow_html=True)
            with st.form("note"):
                nd = st.date_input("Ceann-latha", value=date.today(), format="DD/MM/YYYY")
                nt = st.text_input("Nòta")
                nc = st.selectbox("Clàr", ["both", "official", "corrected"], format_func={"both": "An dà chlàr", "official": "Oifigeil", "corrected": "Clàr 2"}.get)
                if st.form_submit_button("Cuir nòta ris") and nt.strip():
                    q("insert into annotations (class_id, date, text, chart) values (%s, %s, %s, %s)", (cls_id, nd, nt.strip(), nc))
                    st.rerun()
            for n in q("select * from annotations where class_id = %s order by date", (cls_id,)):
                a, b = st.columns([5, 1])
                a.write(f"{n['date']:%d/%m} · {n['text']}")
                if b.button("✕", key="dn" + n["id"]):
                    q("delete from annotations where id = %s", (n["id"],))
                    st.rerun()
        with c2:
            st.markdown('<div class="sec">Meadhan</div>', unsafe_allow_html=True)
            st.caption("Gu bunaiteach: na puingean ron aplacaid. Ath-shuidhich e às dèidh gluasad seasmhach.")
            with st.form("median"):
                m1 = st.date_input("Bho", value=pd.to_datetime(s["median_from"]).date() if s.get("median_from") else None, format="DD/MM/YYYY")
                m2 = st.date_input("Gu", value=pd.to_datetime(s["median_to"]).date() if s.get("median_to") else None, format="DD/MM/YYYY")
                if st.form_submit_button("Sàbhail"):
                    L.save_settings(cls_id, {"median_from": m1.isoformat() if m1 else None, "median_to": m2.isoformat() if m2 else None})
                    st.rerun()
            show = st.toggle("Seall clàr a’ chlas do sgoilearan", value=s["show_pupil_chart"])
            if show != s["show_pupil_chart"]:
                L.save_settings(cls_id, {"show_pupil_chart": show})
                q("update lessons set show_pupil_chart = %s where class_id = %s", (show, cls_id))
                st.rerun()
            with st.expander("Puingean bunaiteach (pàipear)"):
                bp = pd.DataFrame(q("select date, present, achieving from baseline_points where class_id = %s order by date", (cls_id,)),
                                  columns=["date", "present", "achieving"])
                ed = st.data_editor(bp, num_rows="dynamic", hide_index=True, key="bp",
                                    column_config={"date": st.column_config.DateColumn("Ceann-latha", format="DD/MM/YYYY"),
                                                   "present": "An làthair", "achieving": "A’ coileanadh"})
                if st.button("Sàbhail puingean"):
                    stmts = [("delete from baseline_points where class_id = %s", (cls_id,))]
                    for _, r in ed.dropna().iterrows():
                        stmts.append(("insert into baseline_points (class_id, date, present, achieving) values (%s,%s,%s,%s)",
                                      (cls_id, r["date"], int(r["present"]), int(r["achieving"]))))
                    tx(stmts)
                    st.rerun()


with tabs[2]:
    if cls:
        data_tab()

# =====================================================================
# 11. Amasan
# =====================================================================
with tabs[3]:
    if cls:
        aims = q("""select a.*, (select count(*) from lessons l where l.aim_id = a.id) as n_lessons,
                           (select min(date) from lessons l where l.aim_id = a.id) as d0,
                           (select max(date) from lessons l where l.aim_id = a.id) as d1
                    from aims a where class_id = %s order by seq desc""", (cls_id,))
        sel = ss.get("aim_sel") if ss.get("aim_sel") in [x["id"] for x in aims] + ["new"] else (aims[0]["id"] if aims else "new")
        left, right = st.columns([1, 2.6], gap="large")
        with left:
            st.markdown('<div class="sec">Blocaichean sgrìobhaidh</div>', unsafe_allow_html=True)
            for i, a in enumerate(sorted(aims, key=lambda x: x["seq"])):
                live = a["id"] == aims[0]["id"]
                when = f"{a['d0']:%-d/%-m}–{a['d1']:%-d/%-m}" if a["d0"] else "gun leasan fhathast"
                state = ('<span class="wip">Ga chleachdadh</span>' if live else
                         f'<span class="ok">✓ Crìochnaichte · {a["n_lessons"]} seiseanan</span>')
                st.markdown(f'<div class="aimc {"on" if a["id"] == sel else ""}"><small>Amas teagaisg {a["seq"]} · {when}</small>'
                            f'<b>{esc(a["wording"][:70])}{"…" if len(a["wording"]) > 70 else ""}</b><small>{state}</small></div>',
                            unsafe_allow_html=True)
                if st.button("Fosgail", key=f"as{a['id']}", type="tertiary"):
                    ss.aim_sel = a["id"]
                    st.rerun()
            if st.button("＋ Amas ùr", use_container_width=True, key="aimnew"):
                ss.aim_sel = "new"
                st.rerun()
        with right:
            if sel != "new":
                a = next(x for x in aims if x["id"] == sel)
                i = 0 if a["id"] == aims[0]["id"] else 1
                st.markdown(f'<div class="kicker">Amas teagaisg {a["seq"]}</div><div class="headline">Na tagaichean a chì na sgrùdairean</div>',
                            unsafe_allow_html=True)
                chips = "".join(f'<span class="chip" style="--c:{t["colour"]}">{esc(t["label"])}</span>'
                                for t in q("select label, colour from tags where aim_id = %s order by sort", (a["id"],)))
                st.markdown(chips, unsafe_allow_html=True)
                with st.form(f"aim{a['id']}"):
                    w = st.text_area("Faclan", a["wording"])
                    pct = st.number_input("Amas %", 0, 100, int(a["aim_pct"]))
                    tg = pd.DataFrame(q("select id::text, label, colour, sort from tags where aim_id = %s order by sort", (a["id"],)),
                                      columns=["id", "label", "colour", "sort"])
                    edt = st.data_editor(tg, num_rows="dynamic", hide_index=True, key=f"tg{a['id']}",
                                         column_config={"id": None, "label": "Taga", "colour": "Dath (#hex)", "sort": "Òrdugh"},
                                         disabled=i != 0)
                    if st.form_submit_button("Sàbhail", disabled=i != 0):
                        stmts = [("update aims set wording = %s, aim_pct = %s where id = %s", (w, pct, a["id"]))]
                        keep = []
                        for _, r in edt.iterrows():
                            if not str(r.get("label") or "").strip():
                                continue
                            if r.get("id"):
                                keep.append(r["id"])
                                stmts.append(("update tags set label = %s, colour = %s, sort = %s where id = %s",
                                              (r["label"], r["colour"] or "#888888", int(r["sort"] or 0), r["id"])))
                            else:
                                stmts.append(("insert into tags (aim_id, label, colour, sort) values (%s,%s,%s,%s)",
                                              (a["id"], r["label"], r["colour"] or "#888888", int(r["sort"] or 0))))
                        gone = [t for t in tg["id"] if t not in keep]
                        for t in gone:
                            stmts.append(("update highlights set tag_id = null where tag_id = %s", (t,)))
                            stmts.append(("delete from tags where id = %s", (t,)))
                        tx(stmts)
                        st.rerun()
                if i != 0:
                    st.caption("Seann amas: ri fhaicinn a-mhàin.")
            else:
                st.markdown('<div class="kicker">Amas teagaisg ùr</div><div class="headline">Tòisich amas ùr</div>', unsafe_allow_html=True)
                with st.form("newaim"):
                    w = st.text_area("Faclan an amais ùir")
                    pct = st.number_input("Amas %", 0, 100, 83)
                    tl = st.text_area("Tagaichean ùra (aon air gach loidhne: Ainm, #dath)", "Taga ùr, #2D7FB8")
                    combine = st.checkbox("Cuir tagaichean an amais roimhe còmhla mar aon taga: “Puingeachadh ceart”", value=True)
                    note = st.checkbox("Cuir nòta “amas teagaisg ùr” air a’ chlàr ruith", value=True)
                    newc = st.checkbox("Tòisich clàr ruith ùr airson an amais seo", value=False)
                    if st.form_submit_button("Tòisich an t-amas ùr", type="primary") and w.strip():
                        prev = aims[0] if aims else None
                        seq = (prev["seq"] + 1) if prev else 1
                        na = one("""insert into aims (class_id, seq, wording, aim_pct, combined_prev_tag, new_chart)
                                    values (%s,%s,%s,%s,%s,%s) returning id""",
                                 (cls_id, seq, w.strip(), pct, "Puingeachadh ceart" if combine and prev else None, newc))
                        k = 0
                        if combine and prev:
                            q("insert into tags (aim_id, label, colour, sort, is_combined) values (%s, 'Puingeachadh ceart', '#5A6B6A', 0, true)", (na["id"],))
                        for line in tl.splitlines():
                            if not line.strip():
                                continue
                            lab, _, col = line.partition(",")
                            k += 1
                            q("insert into tags (aim_id, label, colour, sort) values (%s,%s,%s,%s)", (na["id"], lab.strip(), col.strip() or "#888888", k))
                        if note:
                            q("insert into annotations (class_id, date, text, chart, auto) values (%s, current_date, 'Amas teagaisg ùr', 'both', true)", (cls_id,))
                        ss.aim_sel = None
                    st.rerun()


# =====================================================================
# Settings
# =====================================================================
with tabs[4]:
    if cls:
        st.subheader("Roghainnean a’ chlas")
        with st.form("settings"):
            c1, c2 = st.columns(2)
            fix = c1.toggle("Bogsa ceartachaidh aig an sgrùdair", value=s["fix_box_on"])
            spell = c1.toggle("Dearbhair litreachaidh fhad ’s a tha iad a’ sgrìobhadh", value=s["spellcheck_on"])
            prac = c1.toggle("Teacsa cleachdaidh ron fhìor sgrùdadh", value=s["practice_text_on"],
                             help="Chan eil an ceum seo air a thogail fhathast: feumaidh sinn an teacsa (ceist fhosgailte 5).")
            mins = c2.number_input("Fad na h-ùine (mionaidean)", 1, 60, int(s["duration_min"]))
            musts = c2.text_area("Feumaidh tu… (aon air gach loidhne)", "\n".join(s["must_haves"]))
            chips = c2.text_area("Faclan-sreatha (aon air gach loidhne)", "\n".join(s["chips"]))
            rules = st.text_area("Cuimhneachain riaghailt air an sgrìn Fuirich (aon air gach loidhne)", "\n".join(s["rule_reminders"]))
            if st.form_submit_button("Sàbhail"):
                L.save_settings(cls_id, {"fix_box_on": fix, "spellcheck_on": spell, "practice_text_on": prac, "duration_min": mins,
                                         "must_haves": [x.strip() for x in musts.splitlines() if x.strip()],
                                         "chips": [x.strip() for x in chips.splitlines() if x.strip()],
                                         "rule_reminders": [x.strip() for x in rules.splitlines() if x.strip()]})
                act = L.active_lesson(cls_id)
                if act:
                    q("update lessons set fix_box_on = %s, spellcheck_on = %s, practice_text_on = %s where id = %s", (fix, spell, prac, act["id"]))
                    if act["stage"] in ("setup", "choosing"):
                        q("update lessons set duration_s = %s where id = %s", (mins * 60, act["id"]))
                st.rerun()

        c1, c2 = st.columns(2)
        with c1:
            st.subheader("Sgoilearan agus PINs")
            st.caption("Cuir PIN 4 àireamhan airson gach sgoilear agus innis dhaibh e. Chan fhaic thu PIN a-rithist às dèidh "
                       "a shàbhaladh: sgrìobh sìos e, no cuir fear ùr.")
            ps = q("select * from pupils where class_id = %s order by first_name", (cls_id,))
            for p in ps:
                a_, b_, c_, d_ = st.columns([2.2, 1.6, 1.3, 1.2], vertical_alignment="center")
                a_.markdown(f"**{esc(p['first_name'])}**" + ("" if p["active"] else " (falaichte)") +
                            ("<br><span class='small'>✓ PIN ann</span>" if p["pin_hash"] else "<br><span class='small' style='color:#b23a2b'>gun PIN</span>"),
                            unsafe_allow_html=True)
                newpin = b_.text_input("PIN ùr", key="pin" + p["id"], max_chars=4, placeholder="PIN ùr", label_visibility="collapsed")
                if c_.button("Sàbhail PIN", key="sp" + p["id"]):
                    if len(newpin) == 4 and newpin.isdigit():
                        auth.set_pin(p["id"], newpin)
                        ss.shown_pins = {**ss.get("shown_pins", {}), p["first_name"]: newpin}
                        del ss["pin" + p["id"]]
                        st.rerun()
                    else:
                        st.toast("Feumaidh am PIN a bhith 4 àireamhan.")
                if d_.button("Falaich" if p["active"] else "Seall", key="ac" + p["id"]):
                    q("update pupils set active = not active where id = %s", (p["id"],))
                    st.rerun()
            if st.button("🎲 PIN air thuaiteamas do gach sgoilear gun PIN", key="randpins"):
                made = {}
                for p in ps:
                    if not p["pin_hash"]:
                        pin = auth.random_pin()
                        auth.set_pin(p["id"], pin)
                        made[p["first_name"]] = pin
                ss.shown_pins = {**ss.get("shown_pins", {}), **made}
                st.rerun()
            if ss.get("shown_pins"):
                st.success("PINs ùra: sgrìobh sìos iad an-dràsta (cha nochd iad a-rithist).")
                st.markdown("<table class='tt'><tr><th>Sgoilear</th><th>PIN</th></tr>" + "".join(
                    f"<tr><td>{esc(n)}</td><td style='font:700 20px Fredoka;letter-spacing:3px'>{pin}</td></tr>"
                    for n, pin in sorted(ss.shown_pins.items())) + "</table>", unsafe_allow_html=True)
                if st.button("Tha mi air an sgrìobhadh sìos", key="hidepins"):
                    ss.shown_pins = {}
                    st.rerun()
            with st.form("addpupil"):
                nn = st.text_input("Ainm ùr (ciad ainm a-mhàin)")
                if st.form_submit_button("Cuir ris") and nn.strip():
                    q("insert into pupils (class_id, first_name) values (%s, %s) on conflict do nothing", (cls_id, nn.strip()))
                    st.rerun()
        with c2:
            st.subheader("Ainmean dìomhair")
            an = pd.DataFrame(q("select id::text, name, active from anon_names where class_id = %s order by name", (cls_id,)),
                              columns=["id", "name", "active"])
            ae = st.data_editor(an, num_rows="dynamic", hide_index=True, key="anon",
                                column_config={"id": None, "name": "Ainm", "active": "Gnìomhach"})
            if st.button("Sàbhail ainmean"):
                stmts = [("delete from anon_names where class_id = %s", (cls_id,))]
                for _, r in ae.iterrows():
                    if str(r.get("name") or "").strip():
                        stmts.append(("insert into anon_names (class_id, name, active) values (%s,%s,%s)",
                                      (cls_id, r["name"].strip(), bool(r["active"]) if r["active"] is not None else True)))
                tx(stmts)
                st.rerun()
            st.subheader("Faclan a bharrachd (litreachadh)")
            cw = "\n".join(r["word"] for r in q("select word from custom_words where class_id = %s order by word", (cls_id,)))
            with st.form("cw"):
                nw = st.text_area("Ainmean àiteachan, msaa (aon air gach loidhne). Tha ainmean nan sgoilearan ann mu thràth.", cw)
                if st.form_submit_button("Sàbhail faclan"):
                    stmts = [("delete from custom_words where class_id = %s", (cls_id,))]
                    for w in {x.strip() for x in nw.splitlines() if x.strip()}:
                        stmts.append(("insert into custom_words (class_id, word) values (%s, %s)", (cls_id, w)))
                    tx(stmts)
                    st.rerun()

        st.divider()
        c1, c2 = st.columns(2)
        with c1:
            st.subheader("Clas ùr")
            with st.form("newclass"):
                cn = st.text_input("Ainm a’ chlas (m.e. S2 GME)")
                cc = st.text_input("Còd a’ chlas (6 litrichean/àireamhan)")
                pn = st.text_area("Ciad ainmean nan sgoilearan (aon air gach loidhne)")
                aw = st.text_area("Amas teagaisg 1", "By 18 Dec 2026, 5 of 6 pupils use capital letters, full stops and commas correctly to separate sentences in independent writing.")
                if st.form_submit_button("Cruthaich") and cn.strip() and cc.strip():
                    if auth.class_by_code(cc):
                        st.error("Tha an còd sin ga chleachdadh mu thràth.")
                    else:
                        c = one("insert into classes (name, class_code) values (%s, %s) returning id", (cn.strip(), cc.strip().upper()))
                        for n in [x.strip() for x in pn.splitlines() if x.strip()]:
                            q("insert into pupils (class_id, first_name) values (%s, %s) on conflict do nothing", (c["id"], n))
                        for n in ["Ròn Spòrsail", "Dòbhran Dàna", "Muc Mhòr", "Cat Crosta", "Feòrag Fhiadhaich", "Gobhar Ghlic",
                                  "Caora Chaoimhneil", "Faoileag Fhuadain"]:
                            q("insert into anon_names (class_id, name) values (%s, %s)", (c["id"], n))
                        a = one("insert into aims (class_id, seq, wording) values (%s, 1, %s) returning id", (c["id"], aw.strip()))
                        for k, (lab, col) in enumerate([("Litir mhòr", "#E0584A"), ("Stad-phuing", "#1A9E9A"), ("Cromag an àite stad", "#7B5CD6"),
                                                        ("Seantans a’ ruith", "#7B5CD6"), ("Cromag a dhìth", "#E08A1E"), ("Cainnt “ ”", "#2D7FB8")], 1):
                            q("insert into tags (aim_id, label, colour, sort) values (%s,%s,%s,%s)", (a["id"], lab, col, k))
                        ss.cls = c["id"]
                        st.rerun()
        with c2:
            st.subheader("Glan an clas (deireadh na bliadhna)")
            st.caption("Às-mhalairt an toiseach (Clàr ruith → A h-uile leasan). Sguabaidh seo às gach leasan, sgrìobhadh, logaichean agus inneal. "
                       "Fanaidh an clas, na sgoilearan agus na h-amasan.")
            conf = st.text_input("Sgrìobh ainm a’ chlas airson dearbhadh", key="purge")
            if st.button("Glan an clas", disabled=conf.strip() != cls["name"]):
                tx([("delete from lessons where class_id = %s", (cls_id,)),
                    ("delete from annotations where class_id = %s and auto", (cls_id,)),
                    ("delete from devices where pupil_id in (select id from pupils where class_id = %s)", (cls_id,))])
                st.success("Glan.")

with tabs[4]:
    st.divider()
    if st.button("Clàraich a-mach", key="tlogout"):
        ss.teacher_ok = False
        ss.teacher_logout = True
        st.rerun()
