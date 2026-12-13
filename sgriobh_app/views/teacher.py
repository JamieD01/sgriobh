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
  [data-testid="stHeader"] { background: #1d2b2a; }
  [data-stale="true"], .stale-element { opacity: 1 !important; transition: none !important; }
  .tk-head { background: #1d2b2a; color: #fff; padding: 10px 16px; border-radius: 10px; margin-bottom: 10px;
             display: flex; justify-content: space-between; align-items: center; }
  .tk-head b { font-size: 20px; }
  .stagebar { display: flex; gap: 6px; margin: 6px 0; }
  .stagebar span { flex: 1; text-align: center; padding: 6px; border-radius: 8px; background: #eef1f1; font-weight: 600; color: #6b7877; }
  .stagebar span.on { background: #1A9E9A; color: #fff; }
  .stagebar span.done { background: #cfe9e6; color: #0F4C4A; }
  .headline { font-size: 26px; font-weight: 700; color: #0F4C4A; }
  .piece { white-space: pre-wrap; font-size: 17px; line-height: 1.7; background: #fafcfc; border: 1px solid #e3eceb; border-radius: 10px; padding: 12px 14px; }
  .piece mark { background: transparent; border-radius: 3px; }
  .tile-text { white-space: pre-wrap; font-size: 13px; line-height: 1.4; max-height: 140px; overflow: hidden; color: #333; }
  .alert { color: #c0392b; font-weight: 600; font-size: 13px; }
  .sdot { display:inline-block; width:10px; height:10px; border-radius:99px; margin-right:6px; }
</style>""",
    unsafe_allow_html=True,
)

TYPE_GD = {"fullscreen_exit": "Dh’fhàg e/i an sgrìn shlàn", "tab_hidden": "Dh’fhàg e/i an duilleag",
           "paste_blocked": "Feuchainn ri pasgadh (bacte)", "burst": "Mòran teacsa gu h-obann"}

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
    st.title("Sgrìobh · Tidsear")
    with st.form("teacher_login"):
        pw = st.text_input("Facal-faire", type="password")
        if st.form_submit_button("Thig a-steach"):
            if hmac.compare_digest(pw.encode(), expected.encode()):
                ss.teacher_ok = True
                ss.teacher_logout = False
                q("select sgriobh.purge_old_integrity_events()")  # 90-day retention
                st.rerun()
            st.error("Chan eil am facal-faire ceart.")
    st.stop()

with st.sidebar:
    if st.button("Clàraich a-mach"):
        ss.teacher_ok = False
        ss.teacher_logout = True
        st.rerun()

ok, msg = health()
if not ok:
    st.error(msg)
    st.stop()

# ---------- class + lesson pickers ----------
classes = q("select * from classes order by created_at")
if not classes:
    st.info("Chan eil clas ann fhathast. Cruthaich fear ann an Roghainnean.")
cls_ids = [c["id"] for c in classes]
default_cls = ss.get("cls") if ss.get("cls") in cls_ids else (cls_ids[-1] if cls_ids else None)
cA, cB = st.columns([3, 1])
with cB:
    cls_id = st.selectbox("Clas", cls_ids, index=cls_ids.index(default_cls) if default_cls else 0,
                          format_func=lambda i: next(c["name"] + " · " + c["class_code"] for c in classes if c["id"] == i)) if cls_ids else None
ss.cls = cls_id
cls = next((c for c in classes if c["id"] == cls_id), None)
with cA:
    st.markdown(f'<div class="tk-head"><b>Sgrìobh · Tidsear</b><span>{cls["name"] if cls else ""}</span></div>', unsafe_allow_html=True)
s = L.settings(cls) if cls else dict(L.DEFAULT_SETTINGS)

tabs = st.tabs(["Leasan", "Sealladh beò", "Clàr ruith", "Amasan", "Roghainnean"])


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


# =====================================================================
# 8. Tidsear: dashboard
# =====================================================================
with tabs[0]:
    if cls:
        lessons = q("select * from lessons where class_id = %s order by date desc, started_at desc nulls first", (cls_id,))
        active = L.active_lesson(cls_id)
        with st.expander("➕ Leasan ùr", expanded=active is None and not lessons):
            if active:
                st.warning("Tha leasan a’ dol mu thràth. Crìochnaich e mus tòisich thu fear ùr.")
            else:
                with st.form("new_lesson"):
                    d = st.date_input("Ceann-latha", value=date.today(), format="DD/MM/YYYY")
                    label = st.text_input("Ainm (roghainneil)")
                    pr = st.text_area("Cuspairean (aon air gach loidhne: A, B, C…)", height=120)
                    if st.form_submit_button("Fosgail an leasan"):
                        ss.lesson = L.create_lesson(cls, d, label, pr.splitlines())
                        st.rerun()
        if lessons:
            ids = [l["id"] for l in lessons]
            cur = ss.get("lesson") if ss.get("lesson") in ids else (active["id"] if active else ids[0])
            lid = st.selectbox("Leasan", ids, index=ids.index(cur),
                               format_func=lambda i: next(f"{l['date']:%d/%m/%Y} · {l['label'] or ''} · {L.STAGE_GD[l['stage']]}" for l in lessons if l["id"] == i))
            ss.lesson = lid

            @st.fragment(run_every=5)
            def dashboard(lid: str) -> None:
                lesson = L.get_lesson(lid)
                if lesson["stage"] == "writing":
                    L.lock_due(lid)
                    lesson = L.get_lesson(lid)
                tags = {t["id"]: t for t in L.lesson_tags(lesson)}
                rows = q(
                    """select pu.id as pupil_id, pu.first_name, p.id as piece_id, p.anon_name, p.title, p.own_title,
                              pr.letter, pr.text as prompt, p.draft_text, p.final_text, p.locked_at, p.submitted_at,
                              p.no_mistakes_found, p.continued_from,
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
                st.markdown(f'<div class="headline">{met} de {len(wrote)} a sgrìobh: ceart (SC 1–3)</div>', unsafe_allow_html=True)

                order = ["choosing", "writing", "proofreading", "correcting", "ended"]
                stg = "writing" if lesson["stage"] == "locked" else lesson["stage"]
                k = order.index(stg) if stg in order else -1
                bar = "".join(f'<span class="{"on" if i == k else "done" if i < k else ""}">{L.STAGE_GD[o]}</span>' for i, o in enumerate(order))
                st.markdown(f'<div class="stagebar">{bar}</div>', unsafe_allow_html=True)
                done, total = L.stage_progress(lesson)
                if total:
                    st.progress(done / total, text=f"{done} de {total} deiseil")

                nxt = L.next_stage(lesson)
                b1, b2 = st.columns([3, 1])
                if nxt:
                    label = {"writing": "Tòisich (tòisichidh an ùine)", "proofreading": "Ath cheum: Sgrùd",
                             "correcting": "Ath cheum: Ceartaich", "ended": "Crìochnaich"}[nxt]
                    if b1.button(label, type="primary", use_container_width=True, key="adv"):
                        left = L.unfinished(lesson)
                        if left:
                            ss.confirm_adv = (lid, left)
                        else:
                            L.advance(lesson)
                        st.rerun(scope="app")
                if lesson["stage"] == "writing":
                    if b2.button("▶ Lean air adhart" if lesson["paused"] else "⏸ Cuir stad air a h-uile duine", use_container_width=True, key="pause1"):
                        L.set_pause(lesson, not lesson["paused"])
                        st.rerun(scope="fragment")
                if lesson["stage"] in ("proofreading",) and len(wrote) == 1:
                    st.warning("Cha do sgrìobh ach aon sgoilear: chan eil sgrùdadh piuthrach ann an-diugh.")

                # Table + scoring.
                tbl = pd.DataFrame([{
                    "piece_id": r["piece_id"],
                    "Sgoilear": r["first_name"],
                    "Ainm dìomhair": r["anon_name"] or "",
                    "Cuspair": (r["letter"] + ": " if r["letter"] else "") + (r["title"] or r["own_title"] or r["prompt"] or ("(lean air adhart)" if r["continued_from"] else "")),
                    "A’ sgrùdadh": r["reviewing"] or "",
                    "Dreach": {1: "1", 0: "0"}.get(r["d_met"], "–"),
                    "Ceartaichte": {1: "1", 0: "0"}.get(r["c_met"], "–"),
                    "Tagaichean": r["tags_given"] or 0,
                    "Inbhe": ("—" if not r["piece_id"] else "deiseil" if r["submitted_at"] else
                              "sgrùdadh ✓" if r["review_done"] else "glaiste" if r["locked_at"] else
                              "a’ sgrìobhadh" if lesson["stage"] == "writing" else "air taghadh"),
                } for r in rows])
                edited = st.data_editor(
                    tbl, hide_index=True, use_container_width=True, key=f"tbl_{lid}",
                    column_config={
                        "piece_id": None,
                        "Dreach": st.column_config.SelectboxColumn("Dreach 1/0", options=["–", "1", "0"], width="small"),
                        "Ceartaichte": st.column_config.SelectboxColumn("Ceartaichte 1/0", options=["–", "1", "0"], width="small"),
                    },
                    disabled=["Sgoilear", "Ainm dìomhair", "Cuspair", "A’ sgrùdadh", "Tagaichean", "Inbhe"],
                )
                for (_, a), (_, b) in zip(tbl.iterrows(), edited.iterrows()):
                    if not a["piece_id"]:
                        continue
                    for col, ver in (("Dreach", "draft"), ("Ceartaichte", "corrected")):
                        if a[col] != b[col]:
                            upsert_score(a["piece_id"], ver, int(b[col]) if b[col] in ("1", "0") else None)

                # Circle.
                cir = L.circle(lid)
                with st.expander(f"🔄 Cearcall ({len(cir)})", expanded=False):
                    if cir:
                        st.write(" · ".join(f"{c['reviewer_name']} → {c['target_name']}" for c in cir))
                    else:
                        st.caption("Thèid an cearcall a dhèanamh nuair a thòisicheas Sgrùd.")
                    if lesson["stage"] in ("writing", "locked") and st.button("Measgaich a-rithist", key="shuffle"):
                        L.build_circle(lid)
                        st.rerun(scope="fragment")

                # Alerts.
                evs = q("""select e.*, pu.first_name, p.id as piece_id from integrity_events e join pieces p on p.id = e.piece_id
                           join pupils pu on pu.id = p.pupil_id where p.lesson_id = %s order by e.started_at desc""", (lid,))
                with st.expander(f"⚠️ Rabhaidhean ({len(evs)})", expanded=bool(evs) and lesson["stage"] == "writing"):
                    for e in evs[:60]:
                        dur = f" · {float(e['duration_s']):.0f} diog" if e["duration_s"] is not None else ""
                        a, b = st.columns([5, 1])
                        a.markdown(f"`{e['started_at'].astimezone():%H:%M:%S}` **{e['first_name']}**: {TYPE_GD[e['type']]}{dur}")
                        if b.button("Seall ath-chluich", key=f"ev{e['id']}"):
                            ss.replay_dlg = e["piece_id"]
                            st.rerun()

                # Pareto.
                par = q("""select t.label, t.colour, count(*) as n from reviews r join highlights h on h.review_id = r.id
                           join tags t on t.id = h.tag_id where r.lesson_id = %s group by t.label, t.colour order by n desc""", (lid,))
                if par:
                    st.markdown("**Tagaichean an leasain seo**")
                    dfp = pd.DataFrame(par)
                    st.altair_chart(alt.Chart(dfp).mark_bar().encode(
                        x=alt.X("n:Q", title=None), y=alt.Y("label:N", sort="-x", title=None),
                        color=alt.Color("colour:N", scale=None)).properties(height=36 * len(dfp)), use_container_width=True)

            dashboard(lid)
            def piece_viewer(lid: str) -> None:
                lesson = L.get_lesson(lid)
                tags = {t["id"]: t for t in L.lesson_tags(lesson)}
                rows = q("select p.id as piece_id, pu.first_name from pieces p join pupils pu on pu.id = p.pupil_id where p.lesson_id = %s order by pu.first_name", (lid,))
                with st.expander("🔎 Seall pìos", expanded=bool(ss.get("view_piece"))):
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
                        st.caption("Sàbhail: 1 ma tha na trì ceart (leig le aon mhearachd mar a chì thu iomchaidh, agus atharraich an 1/0 sa chlàr).")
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
            if lesson["stage"] == "writing":
                if st.button("▶ Lean air adhart" if lesson["paused"] else "⏸ Cuir stad air a h-uile duine", type="primary", key="pause2"):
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
                    colour = "#999" if not lesson["started_at"] else "#2E9E5B" if p["locked_at"] else "#1A9E9A"
                    saved = p["draft_saved_at"]
                    if saved and not p["locked_at"] and (now - saved).total_seconds() > 30 and lesson["stage"] == "writing":
                        colour = "#E08A1E"  # no save for 30 s
                    st.markdown(f'<span class="sdot" style="background:{colour}"></span>**{p["first_name"]}** · {words} facal', unsafe_allow_html=True)
                    tail = (p["draft_text"] or "")[-320:]
                    st.markdown(f'<div class="tile-text">{esc(tail) or "…"}</div>', unsafe_allow_html=True)
                    if p["alerts"]:
                        st.markdown(f'<span class="alert">⚠ {p["alerts"]} rabhadh</span>', unsafe_allow_html=True)
                    if st.button("Fosgail", key=f"z{p['id']}"):
                        ss.zoom = p["id"]
                        st.rerun(scope="fragment")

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
        res = data.run_chart(df, s, aim_pct, data.annotations(cls_id, "official"), "Clàr ruith oifigeil (dreach glaiste)")
        if res:
            chart, med = res
            st.altair_chart(chart, use_container_width=True)
            st.caption(f"Meadhan: {med:.1f}%. Amas: {aim_pct:.0f}%. Puingean orains = comharra (6+ air aon taobh, no 5+ a’ dol suas/sìos)."
                       if med is not None else "")
        else:
            st.info("Chan eil puingean ann fhathast.")
        df2 = data.chart_frame(cls_id, "corrected", since)
        res2 = data.run_chart(df2, s, aim_pct, data.annotations(cls_id, "corrected"), "Clàr ruith 2 (às dèidh ceartachadh)", show_median=False)
        if res2:
            st.altair_chart(res2[0], use_container_width=True)

        c1, c2 = st.columns(2)
        with c1:
            st.markdown("**Às-mhalairt**")
            incl = st.checkbox("Cuir a-steach na puingean bunaiteach (pàipear)", value=False)
            csv = data.wave5_csv(cls_id, incl)
            st.download_button("Airson WAVE 5 (CSV)", csv, file_name=f"sgriobh_wave5_{date.today():%Y%m%d}.csv", mime="text/csv")
            st.dataframe(pd.read_csv(__import__("io").StringIO(csv)), hide_index=True, use_container_width=True)
            cur = L.latest_lesson(cls_id)
            if cur:
                st.download_button("An leasan seo (.xlsx)", data.xlsx(data.pupil_rows(cls_id, cur["id"])),
                                   file_name=f"sgriobh_{cur['date']:%Y%m%d}.xlsx")
            st.download_button("A h-uile leasan (.xlsx)", data.xlsx(data.pupil_rows(cls_id)), file_name="sgriobh_uile.xlsx")
        with c2:
            st.markdown("**Nòtaichean air a’ chlàr**")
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
            st.markdown("**Meadhan**")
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
        aims = q("select * from aims where class_id = %s order by seq desc", (cls_id,))
        for i, a in enumerate(aims):
            with st.expander(f"Amas {a['seq']}: {a['wording'][:80]}", expanded=i == 0):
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
        with st.expander("➕ Amas ùr"):
            with st.form("newaim"):
                w = st.text_area("Faclan an amais ùir")
                pct = st.number_input("Amas %", 0, 100, 83)
                tl = st.text_area("Tagaichean ùra (aon air gach loidhne: Ainm, #dath)", "Taga ùr, #2D7FB8")
                combine = st.checkbox("Cuir tagaichean an amais roimhe còmhla mar aon taga: “Puingeachadh ceart”", value=True)
                note = st.checkbox("Cuir nòta “amas teagaisg ùr” air a’ chlàr ruith", value=True)
                newc = st.checkbox("Tòisich clàr ruith ùr airson an amais seo", value=False)
                if st.form_submit_button("Tòisich an t-amas ùr") and w.strip():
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
            st.subheader("Sgoilearan")
            ps = q("select * from pupils where class_id = %s order by first_name", (cls_id,))
            for p in ps:
                a, b, c = st.columns([3, 2, 2])
                a.write(p["first_name"] + ("" if p["active"] else " (falaichte)"))
                if b.button("Ath-shuidhich PIN", key="rp" + p["id"]):
                    auth.reset_pin(p["id"])
                    st.toast(f"Taghaidh {p['first_name']} PIN ùr an ath thuras.")
                if c.button("Falaich" if p["active"] else "Seall", key="ac" + p["id"]):
                    q("update pupils set active = not active where id = %s", (p["id"],))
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
