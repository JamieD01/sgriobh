"""Shared look from the mock-ups: navy page, white cards, yellow press-buttons,
animal avatars, the top bar with step pills."""
from __future__ import annotations

import hashlib
import html
from pathlib import Path

import streamlit as st

STEPS = ("Sgrìobh", "Sgrùd", "Ceartaich")
_CSS = (Path(__file__).parent / "editor" / "frontend" / "pupil.css").read_text(encoding="utf-8")


def esc(t) -> str:
    return html.escape(str(t or ""))


# ---------- animal avatars (simple SVG faces, no images to load) ----------
def _eyes(y=50, dx=11, r=4.2, c="#1f2a32"):
    return f'<circle cx="{50 - dx}" cy="{y}" r="{r}" fill="{c}"/><circle cx="{50 + dx}" cy="{y}" r="{r}" fill="{c}"/>'


def _animal(kind: str) -> str:
    if kind == "ron":  # seal
        return ('<circle cx="50" cy="50" r="50" fill="#a9b6bf"/><ellipse cx="50" cy="56" rx="31" ry="27" fill="#d9e2e8"/>'
                + _eyes(50, 12) + '<ellipse cx="50" cy="61" rx="6" ry="4" fill="#1f2a32"/>'
                '<path d="M30 64h12M30 70h12M58 64h12M58 70h12" stroke="#1f2a32" stroke-width="2.2" stroke-linecap="round"/>')
    if kind == "dobhran":  # otter
        return ('<circle cx="50" cy="50" r="50" fill="#8a6a4c"/><circle cx="28" cy="32" r="9" fill="#6f5139"/><circle cx="72" cy="32" r="9" fill="#6f5139"/>'
                '<circle cx="50" cy="54" r="29" fill="#b48a63"/><ellipse cx="50" cy="64" rx="15" ry="11" fill="#f1e2cd"/>'
                + _eyes(50, 11) + '<ellipse cx="50" cy="60" rx="5" ry="3.6" fill="#1f2a32"/>')
    if kind == "feorag":  # squirrel
        return ('<circle cx="50" cy="50" r="50" fill="#d9692e"/><path d="M24 38 30 14 44 32Z M76 38 70 14 56 32Z" fill="#f08a4b"/>'
                '<circle cx="50" cy="54" r="28" fill="#f08a4b"/><ellipse cx="50" cy="65" rx="15" ry="11" fill="#fbe6d2"/>'
                + _eyes(50, 11) + '<ellipse cx="50" cy="60" rx="4.5" ry="3.4" fill="#1f2a32"/>')
    if kind == "muc":  # pig
        return ('<circle cx="50" cy="50" r="50" fill="#e98ea3"/><path d="M24 36 28 16 42 30Z M76 36 72 16 58 30Z" fill="#f4b3c2"/>'
                '<circle cx="50" cy="54" r="29" fill="#f6c3cf"/>' + _eyes(46, 12)
                + '<ellipse cx="50" cy="62" rx="12" ry="9" fill="#e98ea3"/><circle cx="46" cy="62" r="2.4" fill="#7b3b4b"/><circle cx="54" cy="62" r="2.4" fill="#7b3b4b"/>')
    if kind == "cat":
        return ('<circle cx="50" cy="50" r="50" fill="#7f8c99"/><path d="M24 40 26 14 44 30Z M76 40 74 14 56 30Z" fill="#b9c3cc"/>'
                '<circle cx="50" cy="55" r="28" fill="#b9c3cc"/>' + _eyes(51, 11)
                + '<path d="M46 59h8l-4 4z" fill="#e98ea3"/>'
                '<path d="M28 62h12M28 68h12M60 62h12M60 68h12" stroke="#4a555e" stroke-width="2" stroke-linecap="round"/>')
    if kind == "gobhar":  # goat
        return ('<circle cx="50" cy="50" r="50" fill="#a8977a"/><path d="M36 32C30 18 22 16 18 20M64 32C70 18 78 16 82 20" stroke="#5c4f3d" stroke-width="5" fill="none" stroke-linecap="round"/>'
                '<ellipse cx="50" cy="54" rx="24" ry="28" fill="#efe7da"/>' + _eyes(48, 10)
                + '<ellipse cx="50" cy="64" rx="5" ry="3.5" fill="#1f2a32"/><path d="M45 80 50 92 55 80Z" fill="#d8cbb4"/>')
    if kind == "caora":  # sheep
        wool = "".join(f'<circle cx="{x}" cy="{y}" r="12" fill="#f4f1ea"/>' for x, y in
                       ((30, 34), (42, 26), (58, 26), (70, 34), (76, 50), (24, 50), (30, 66), (70, 66)))
        return ('<circle cx="50" cy="50" r="50" fill="#8d979d"/>' + wool + '<ellipse cx="50" cy="55" rx="19" ry="23" fill="#4a4746"/>'
                + _eyes(50, 8, 3.6, "#fff") + '<ellipse cx="50" cy="63" rx="4" ry="2.8" fill="#222"/>')
    if kind == "faoileag":  # gull
        return ('<circle cx="50" cy="50" r="50" fill="#86b2c9"/><circle cx="50" cy="50" r="30" fill="#fbfcfd"/>'
                + _eyes(46, 11) + '<path d="M42 56h16l-8 12z" fill="#f2b632"/>')
    return ""


_KINDS = {"ròn": "ron", "ron": "ron", "dòbhran": "dobhran", "dobhran": "dobhran", "feòrag": "feorag", "feorag": "feorag",
          "muc": "muc", "cat": "cat", "gobhar": "gobhar", "caora": "caora", "faoileag": "faoileag"}
_FALLBACK = ["#E0584A", "#2b6e6a", "#7B5CD6", "#E08A1E", "#2D7FB8", "#2E9E5B", "#B8487A", "#8A6D3B"]


def avatar_svg(name: str | None) -> str:
    """An animal face for a secret name (first word picks the animal)."""
    if not name:
        return ""
    first = name.split()[0].lower()
    body = _animal(_KINDS.get(first, ""))
    if not body:
        c = _FALLBACK[int(hashlib.md5(name.encode()).hexdigest(), 16) % len(_FALLBACK)]
        initials = esc("".join(w[0] for w in name.split()[:2]).upper())
        body = (f'<circle cx="50" cy="50" r="50" fill="{c}"/><text x="50" y="62" text-anchor="middle" '
                f'font-family="Nunito,sans-serif" font-weight="800" font-size="34" fill="#fff">{initials}</text>')
    return f'<svg viewBox="0 0 100 100" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">{body}</svg>'


def avatar(name: str | None, size: int = 42) -> str:
    return f'<span class="sg-av" style="width:{size}px;height:{size}px">{avatar_svg(name)}</span>' if name else ""


# ---------- top bar ----------
def steps_html(active: int) -> str:
    """active = index of the current step; 3 means all done."""
    out = []
    for i, name in enumerate(STEPS):
        if i < active:
            out.append(f'<span class="sg-step done">✓ {name}</span>')
        elif i == active:
            out.append(f'<span class="sg-step on">{i + 1} · {name}</span>')
        else:
            out.append(f'<span class="sg-step">{i + 1} · {name}</span>')
    return f'<div class="sg-steps">{"".join(out)}</div>'


def logo() -> str:
    return '<span class="sg-logo">Sgrìobh<i>.</i></span>'


def me_html(anon: str | None) -> str:
    if not anon:
        return logo()
    return f'<div class="sg-me">{avatar(anon, 44)}<div><small>An-diugh is tusa</small><b>{esc(anon)}</b></div></div>'


def top_bar(anon: str | None = None, step: int | None = None, right: str = "", edge: bool = False) -> None:
    """edge=True: logo/avatar left, steps far right (waiting and finish screens)."""
    steps = steps_html(step) if step is not None else ""
    if edge:
        st.markdown(f'<div class="sg-top edge">{me_html(anon)}<div class="sg-right">{steps}{right}</div></div>', unsafe_allow_html=True)
    else:
        st.markdown(f'<div class="sg-top">{me_html(anon)}{steps or "<span></span>"}<div class="sg-right">{right}</div></div>',
                    unsafe_allow_html=True)


# ---------- page shell ----------
# The 2-second refresh would otherwise fade the page each time ("stale" elements).
NO_FLASH = """
  [data-stale="true"], .stale-element, [data-testid="stElementContainer"][data-stale="true"] { opacity: 1 !important; transition: none !important; }
  [data-testid="stStatusWidget"] { visibility: hidden; }
"""
def pupil_shell() -> None:
    st.markdown(
        "<style>" + _CSS + """
  [data-testid="stAppViewContainer"], [data-testid="stApp"] { background: var(--navy); }
  [data-testid="stHeader"] { background: transparent; }
  """ + NO_FLASH + """
  [data-testid="stMainBlockContainer"], .block-container { max-width: 1320px; padding: 1.2rem 2rem 2rem; }
  [data-testid="stAppViewContainer"] * { font-family: var(--body); }
  [data-testid="stAppViewContainer"] h1, [data-testid="stAppViewContainer"] h2, [data-testid="stAppViewContainer"] h3 { font-family: var(--head); color: #fff; }
  [data-testid="stAppViewContainer"] p, [data-testid="stAppViewContainer"] label, [data-testid="stCaptionContainer"] { color: var(--soft); }
  /* Streamlit buttons as press-buttons */
  .stButton > button { font-weight: 800; font-size: 17px; border-radius: 14px; padding: 10px 22px; border: 0;
                       background: var(--yellow); color: var(--ink); box-shadow: 0 4px 0 var(--yellow-dark); }
  .stButton > button:hover, .stButton > button:focus { background: #f9dc76; color: var(--ink); border: 0; }
  .stButton > button p { color: var(--ink) !important; font-weight: 800; font-size: 17px; }
  .st-key-change, .st-key-leave_fs { display: flex; justify-content: center; margin-top: -10px; }
  .st-key-change .stButton > button, .st-key-leave_fs .stButton > button { background: transparent; box-shadow: none; border: 2px solid #3a4a53; }
  .st-key-change .stButton > button p, .st-key-leave_fs .stButton > button p { color: #c9d3da !important; }
  .st-key-logout .stButton > button { background: transparent; box-shadow: none; padding: 4px 8px; }
  .st-key-logout .stButton > button p { color: #6d7b84 !important; font-size: 14px; font-weight: 600; text-decoration: underline; }
  iframe[title="sgriobh_app.editor.sgriobh_editor"] { border-radius: 0; }

  /* Waiting */
  .sg-wait { text-align: center; padding: 70px 0 10px; font-family: var(--body); }
  .sg-wait .sg-h { font-size: 52px; margin-top: 22px; }
  .sg-wait .sg-sub { max-width: 560px; margin: 16px auto 0; font-size: 18px; line-height: 1.5; }
  .sg-dots { display: inline-flex; gap: 9px; align-items: center; margin-top: 26px; color: var(--soft); font-size: 15px; }
  .sg-dots i { width: 17px; height: 17px; border-radius: 99px; background: var(--mint); display: inline-block; }
  .sg-dots i.off { background: transparent; border: 3px solid #5f6c74; }
  .sg-dots span { margin-left: 10px; }
  .sg-rule { display: flex; gap: 18px; align-items: center; text-align: left; max-width: 560px; margin: 36px auto 0; padding: 20px 24px; }
  .sg-rule .ic { width: 54px; height: 54px; border-radius: 14px; border: 3px solid #e08a1e; background: #fdf1e2; color: #c06a12;
                 font: 800 26px var(--body); display: flex; align-items: center; justify-content: center; flex: none; }
  .sg-rule p { margin: 0; color: var(--ink) !important; font-size: 16px; line-height: 1.45; }

  /* Finish */
  .sg-done .thanks { display: flex; align-items: center; gap: 16px; color: var(--soft); font-size: 18px; margin: 40px 0 26px; }
  .sg-done .sg-h { font-size: 64px; }
  .sg-stats { display: grid; grid-template-columns: 1fr 1fr; gap: 14px; margin: 28px 0 22px; }
  .sg-stat { background: #fff; border-radius: 22px; padding: 18px 22px; }
  .sg-stat.wide { grid-column: span 2; }
  .sg-stat b { display: block; font: 700 40px var(--head); color: var(--ink); }
  .sg-stat span { color: #4d5a62; font-size: 16px; }
  .sg-class { padding: 22px 24px; margin-top: 90px; }
  .sg-class .hd { display: flex; justify-content: space-between; align-items: baseline; }
  .sg-class h4 { font: 600 21px var(--head); color: #fff; margin: 0; }
  .sg-class .aim { color: var(--soft); font-size: 14px; }
  .sg-bars { display: flex; gap: 14px; align-items: flex-end; height: 150px; margin: 14px 0 4px; }
  .sg-bars div { flex: 1; text-align: center; display: flex; flex-direction: column; justify-content: flex-end; height: 100%; }
  .sg-bars em { font-style: normal; color: var(--soft); font-size: 13px; margin-bottom: 6px; }
  .sg-bars u { display: block; background: #a2d6d3; border-radius: 9px; min-height: 14px; margin: 0 6px; text-decoration: none; }
  .sg-bars u.now { background: var(--yellow); }
  .sg-xl { display: flex; gap: 14px; }
  .sg-xl span { flex: 1; text-align: center; color: var(--soft); font-size: 12px; }
  .sg-me-row { display: flex; gap: 14px; margin-top: 8px; }
  .sg-me-row div { flex: 1; text-align: center; }
  .sg-me-row i { display: inline-flex; width: 32px; height: 32px; border-radius: 99px; align-items: center; justify-content: center;
                 font-style: normal; font-weight: 800; font-size: 15px; border: 2px solid #6d7b84; color: #8d9aa2; }
  .sg-me-row i.ok { background: var(--mint); border-color: var(--mint); color: var(--ink); }
  .sg-me-row i.now { background: var(--yellow); border-color: var(--yellow); color: var(--ink); }
  .sg-me-row span { display: block; color: var(--soft); font-size: 12px; margin-top: 4px; }
  .sg-class .streak { color: var(--soft); margin: 16px 0 6px; }
  .sg-class .note { color: #7f8d95; font-size: 12px; }
  .sg-msg { text-align: center; padding: 80px 0; }
  .sg-msg .sg-h { font-size: 44px; }
</style>""",
        unsafe_allow_html=True,
    )
