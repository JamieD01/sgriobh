"""Run charts (official + after correction), median and signals, and exports."""
from __future__ import annotations

import io
from statistics import median
from typing import Optional

import altair as alt
import pandas as pd

from sgriobh_app.db import q


def lesson_points(class_id: str, version: str = "draft", since=None) -> pd.DataFrame:
    """One row per app lesson that has at least one score of this version.
    present = pupils who wrote; achieving = scored 1."""
    rows = q(
        """select l.id as lesson_id, l.date,
                  count(*) filter (where length(trim(p.draft_text)) > 0) as present,
                  count(*) filter (where s.met = 1) as achieving,
                  count(s.id) as scored
           from lessons l join pieces p on p.lesson_id = l.id
                left join scores s on s.piece_id = p.id and s.version = %s
           where l.class_id = %s and (%s::date is null or l.date >= %s::date)
           group by l.id, l.date having count(s.id) > 0 order by l.date""",
        (version, class_id, since, since),
    )
    df = pd.DataFrame(rows, columns=["lesson_id", "date", "present", "achieving", "scored"])
    df["source"] = "app"
    return df


def baseline_points(class_id: str, since=None) -> pd.DataFrame:
    rows = q(
        "select date, present, achieving from baseline_points where class_id = %s and (%s::date is null or date >= %s::date) order by date",
        (class_id, since, since),
    )
    df = pd.DataFrame(rows, columns=["date", "present", "achieving"])
    df["source"] = "baseline"
    return df


def chart_frame(class_id: str, version: str, since=None) -> pd.DataFrame:
    parts = [lesson_points(class_id, version, since)]
    if version == "draft":
        parts.insert(0, baseline_points(class_id, since))
    df = pd.concat([p for p in parts if not p.empty], ignore_index=True) if any(not p.empty for p in parts) else pd.DataFrame(
        columns=["date", "present", "achieving", "source"])
    if df.empty:
        return df
    df["date"] = pd.to_datetime(df["date"])
    df = df.sort_values("date").reset_index(drop=True)
    df["pct"] = (df["achieving"] / df["present"].where(df["present"] > 0)).fillna(0) * 100
    df["label"] = df["achieving"].astype(int).astype(str) + "/" + df["present"].astype(int).astype(str)
    return df


def median_info(df: pd.DataFrame, settings: dict) -> tuple[Optional[float], Optional[pd.Timestamp], Optional[pd.Timestamp]]:
    """Median of the baseline points. Default baseline = sessions before the app;
    the teacher can re-base it to a date range after a sustained shift."""
    if df.empty:
        return None, None, None
    mf, mt = settings.get("median_from"), settings.get("median_to")
    if mf and mt:
        base = df[(df["date"] >= pd.Timestamp(mf)) & (df["date"] <= pd.Timestamp(mt))]
    else:
        base = df[df["source"] == "baseline"]
        if base.empty:
            base = df.head(6)
    if base.empty:
        return None, None, None
    return float(median(base["pct"])), base["date"].min(), base["date"].max()


def signals(df: pd.DataFrame, med: Optional[float]) -> set[int]:
    """Indexes of points in a shift (6+ on one side of the median) or trend (5+ rising/falling)."""
    out: set[int] = set()
    if med is None or df.empty:
        return out
    run, side = [], 0
    for i, v in enumerate(df["pct"]):
        s = (v > med) - (v < med)
        if s == 0:
            continue  # points on the median neither break nor add to a shift
        if s == side:
            run.append(i)
        else:
            run, side = [i], s
        if len(run) >= 6:
            out.update(run)
    vals = list(df["pct"])
    up, down = [0], [0]
    for i in range(1, len(vals)):
        up = up + [i] if vals[i] > vals[i - 1] else [i]
        down = down + [i] if vals[i] < vals[i - 1] else [i]
        if len(up) >= 5:
            out.update(up)
        if len(down) >= 5:
            out.update(down)
    return out


def run_chart(df: pd.DataFrame, settings: dict, aim_pct: float, notes: pd.DataFrame, title: str, show_median=True):
    if df.empty:
        return None
    df = df.copy()
    med, b0, b1 = median_info(df, settings) if show_median else (None, None, None)
    sig = signals(df, med)
    df["signal"] = ["Comharra" if i in sig else "" for i in range(len(df))]
    ink, grid = "#1f2a32", "#eef1f3"
    df["is_base"] = df["source"] != "app" if "source" in df else False
    df["pct_lab"] = df["pct"].map(lambda v: f"{v:.0f}%")
    sigcol = df["signal"] == "Comharra"
    df["fill"] = ["#E08A1E" if sg else ink if b else "#fff" for sg, b in zip(sigcol, df["is_base"])]
    df["stroke"] = ["#E08A1E" if sg else ink for sg in sigcol]
    x = alt.X("date:T", title=None, axis=alt.Axis(format="%-d/%-m", labelAngle=0, grid=False, domain=False, ticks=False,
                                                    labelColor="#5b6870", labelFontSize=12))
    y = alt.Y("pct:Q", title=None, scale=alt.Scale(domain=[0, 100]),
              axis=alt.Axis(values=[0, 25, 50, 75, 100], labelExpr="datum.value + '%'", gridColor=grid, domain=False,
                            ticks=False, labelColor="#5b6870", labelFontSize=12))
    base = alt.Chart(df)
    layers = [
        alt.Chart(pd.DataFrame({"y": [aim_pct]})).mark_rule(color="#1A9E9A", strokeDash=[2, 4], strokeWidth=2).encode(y="y:Q"),
        alt.Chart(pd.DataFrame({"y": [aim_pct], "t": [f"Amas {aim_pct:.0f}%"]})).mark_text(
            align="right", dy=-9, fontSize=12, fontWeight=600, color="#1A6E6A").encode(y="y:Q", x=alt.value("width"), text="t:N"),
        base.mark_line(color=ink, strokeWidth=2).encode(x=x, y=y),
        base.mark_point(size=110, filled=True, opacity=1).encode(
            x=x, y=y,
            # Filled = paper baseline; hollow = from the app; orange = a signal.
            fill=alt.Fill("fill:N", scale=None), stroke=alt.Stroke("stroke:N", scale=None),
            strokeWidth=alt.value(2),
            tooltip=[alt.Tooltip("date:T", format="%d/%m/%Y", title="Ceann-latha"), alt.Tooltip("label:N", title="Àireamh"),
                     alt.Tooltip("pct:Q", format=".0f", title="%")]),
    ]
    last = df.tail(1)
    layers.append(alt.Chart(last).mark_text(dy=-16, fontSize=13, fontWeight=700, color=ink).encode(x=x, y=y, text="pct_lab:N"))
    if med is not None:
        d0, dl = df["date"].min(), df["date"].max()
        layers.append(alt.Chart(pd.DataFrame({"x": [b0], "x2": [b1], "y": [med]}))
                      .mark_rule(color="#7d878d", strokeDash=[6, 4], strokeWidth=2).encode(x="x:T", x2="x2:T", y="y:Q"))
        layers.append(alt.Chart(pd.DataFrame({"x": [b0], "y": [med], "t": [f"Meadhan {med:.1f}%"]}))
                      .mark_text(align="left", dy=-9, fontSize=12, color="#5b6870").encode(x="x:T", y="y:Q", text="t:N"))
        if dl > b1:
            layers.append(alt.Chart(pd.DataFrame({"x": [b1], "x2": [dl], "y": [med]}))
                          .mark_rule(color="#7d878d", strokeDash=[2, 4], strokeWidth=2).encode(x="x:T", x2="x2:T", y="y:Q"))
    if notes is not None and not notes.empty:
        n = notes.copy()
        n["date"] = pd.to_datetime(n["date"])
        layers.append(alt.Chart(n).mark_rule(color="#E08A1E", strokeWidth=2).encode(x="date:T"))
        layers.append(alt.Chart(n).mark_text(align="left", dx=6, fontSize=12, fontWeight=600, color="#A9661A")
                      .encode(x="date:T", y=alt.value(10), text="text:N"))
    chart = (alt.layer(*layers).properties(height=320, title=alt.TitleParams(title, anchor="start", fontSize=17, color=ink, font="Fredoka"))
             .configure_view(stroke=None).configure(font="Nunito"))
    return chart, med


def annotations(class_id: str, chart: str) -> pd.DataFrame:
    rows = q("select date, text from annotations where class_id = %s and chart in (%s, 'both') order by date", (class_id, chart))
    return pd.DataFrame(rows, columns=["date", "text"])


# ---------- exports ----------

def wave5_csv(class_id: str, include_baseline: bool) -> str:
    """Date, Number present, Number achieving, Annotation — dates as dd/mm/yyyy."""
    df = chart_frame(class_id, "draft")
    if not include_baseline and not df.empty:
        df = df[df["source"] == "app"]
    notes = annotations(class_id, "official")
    lines = ["Date,Number present,Number achieving,Annotation"]
    for _, r in df.iterrows():
        d = r["date"].date()
        txt = "; ".join(notes[pd.to_datetime(notes["date"]).dt.date == d]["text"]) if not notes.empty else ""
        txt = '"' + txt.replace('"', '""') + '"' if ("," in txt or '"' in txt) else txt
        lines.append(f"{d.strftime('%d/%m/%Y')},{int(r['present'])},{int(r['achieving'])},{txt}")
    return "\n".join(lines) + "\n"


def pupil_rows(class_id: str, lesson_id: Optional[str] = None) -> pd.DataFrame:
    rows = q(
        """select l.date, a.wording as aim, coalesce(p.title, p.own_title, pr.text) as prompt_title,
                  pu.first_name as pupil, p.anon_name,
                  (select rp.anon_name from reviews r join pieces rp on rp.id = r.reviewer_piece_id where r.target_piece_id = p.id) as reviewer,
                  sd.met as draft_score, sd.sc1, sd.sc2, sd.sc3, sc.met as corrected_score,
                  (select string_agg(t.label || ': ' || c::text, '; ' order by t.label) from
                     (select h.tag_id, count(*) c from reviews r join highlights h on h.review_id = r.id
                      where r.target_piece_id = p.id group by h.tag_id) x join tags t on t.id = x.tag_id) as tags_received,
                  (select count(*) from reviews r join highlights h on h.review_id = r.id where r.reviewer_piece_id = p.id) as tags_given,
                  p.no_mistakes_found,
                  (select count(*) from integrity_events e where e.piece_id = p.id) as integrity_events,
                  length(trim(p.draft_text)) > 0 as wrote,
                  p.draft_text, p.final_text
           from pieces p join lessons l on l.id = p.lesson_id join aims a on a.id = l.aim_id
                join pupils pu on pu.id = p.pupil_id left join prompts pr on pr.id = p.prompt_id
                left join scores sd on sd.piece_id = p.id and sd.version = 'draft'
                left join scores sc on sc.piece_id = p.id and sc.version = 'corrected'
           where l.class_id = %s and (%s::uuid is null or l.id = %s::uuid)
           order by l.date, pu.first_name""",
        (class_id, lesson_id, lesson_id),
    )
    return pd.DataFrame(rows)


def xlsx(df: pd.DataFrame) -> bytes:
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as w:
        df.to_excel(w, index=False, sheet_name="Sgrìobh")
    return buf.getvalue()
