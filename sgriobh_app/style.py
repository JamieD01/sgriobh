"""Shared look: pupil dark-teal shell, white writing page, yellow buttons."""
import hashlib

import streamlit as st

STEPS = ("Sgrìobh", "Sgrùd", "Ceartaich")
AVATAR_COLOURS = ["#E0584A", "#1A9E9A", "#7B5CD6", "#E08A1E", "#2D7FB8", "#2E9E5B", "#B8487A", "#8A6D3B"]


def pupil_shell() -> None:
    st.markdown(
        """
<style>
  [data-testid="stAppViewContainer"] { background: #0F4C4A; }
  [data-testid="stHeader"] { background: transparent; }
  [data-stale="true"], .stale-element { opacity: 1 !important; transition: none !important; }
  [data-testid="stStatusWidget"] { visibility: hidden; }
  [data-testid="stMainBlockContainer"], .block-container { max-width: 1180px; padding-top: 1.2rem; }
  [data-testid="stAppViewContainer"] h1, [data-testid="stAppViewContainer"] h2,
  [data-testid="stAppViewContainer"] h3, [data-testid="stAppViewContainer"] label,
  [data-testid="stAppViewContainer"] p, [data-testid="stCaptionContainer"] { color: #f1f7f6; }
  .sg-page { background: #fff; border-radius: 14px; padding: 22px 28px; max-width: 900px; margin: 10px auto; color: #1d2b2a; }
  .sg-page h1, .sg-page h2, .sg-page h3, .sg-page p { color: #1d2b2a !important; }
  .sg-head h1 { text-align: center; color: #fff; }
  .sg-steps { display: flex; gap: 10px; justify-content: center; margin: 0 0 6px; }
  .sg-step { color: #cfe5e3; font-weight: 600; padding: 6px 14px; border-radius: 999px; }
  .sg-step.on { background: #F6C945; color: #1d2b2a; }
  .sg-who { text-align: center; color: #cfe5e3; margin-bottom: 8px; }
  .sg-who .anon { color: #F6C945; font-weight: 700; }
  .av { display: inline-flex; width: 26px; height: 26px; border-radius: 999px; color: #fff; font-weight: 700;
        align-items: center; justify-content: center; font-size: 13px; vertical-align: middle; }
  .stButton > button, [data-testid="stFormSubmitButton"] > button, .stDownloadButton > button {
    background: #F6C945; color: #1d2b2a; border: 0; font-weight: 700; border-radius: 10px; font-size: 18px; }
  .stButton > button:hover, [data-testid="stFormSubmitButton"] > button:hover { background: #ffd95e; color: #1d2b2a; }
  [data-testid="stAppViewContainer"] button p, [data-testid="stAppViewContainer"] button div { color: #1d2b2a !important; }
  [data-testid="stAppViewContainer"] input, [data-testid="stAppViewContainer"] textarea { color: #1d2b2a; }
  [data-testid="stVerticalBlockBorderWrapper"] { background: #fff; border-radius: 14px; }
  [data-testid="stVerticalBlockBorderWrapper"] p, [data-testid="stVerticalBlockBorderWrapper"] label { color: #1d2b2a !important; font-size: 18px; }
  .pin { display: flex; gap: 14px; justify-content: center; margin: 10px 0 16px; }
  .dot { display: inline-block; width: 18px; height: 18px; border-radius: 999px; border: 2px solid #cfe5e3; margin: 0 3px; }
  .dot.on { background: #F6C945; border-color: #F6C945; }
  .sg-page .dot { border-color: #9fc3c0; }
  .sg-page .dot.on { background: #1A9E9A; border-color: #1A9E9A; }
  .dots { margin: 12px 0 4px; }
  .small { font-size: 14px; color: #4b5a59 !important; }
  .rule { background: #fff7d6; border-radius: 10px; padding: 12px 14px; margin-top: 14px; font-weight: 600; }
  .musts { background: rgba(255,255,255,.1); color: #f1f7f6; border-radius: 10px; padding: 10px 14px; margin: 10px 0; }
  .stats { display: flex; gap: 14px; margin-top: 10px; }
  .stats div { flex: 1; background: #eef6f5; border-radius: 12px; padding: 14px; text-align: center; }
  .stats b { display: block; font-size: 34px; color: #0F4C4A; }
  .stats span { font-size: 14px; color: #4b5a59; }
  .mine span { font-size: 20px; margin-right: 8px; }
  iframe[title="sgriobh_app.editor.sgriobh_editor"] { border-radius: 0; }
</style>
""",
        unsafe_allow_html=True,
    )


def step_bar(active: int) -> None:
    items = "".join(
        f'<span class="sg-step{" on" if i == active else ""}">{i + 1} {name}</span>'
        for i, name in enumerate(STEPS)
    )
    st.markdown(f'<div class="sg-steps">{items}</div>', unsafe_allow_html=True)


def avatar(name: str) -> str:
    if not name:
        return ""
    c = AVATAR_COLOURS[int(hashlib.md5(name.encode()).hexdigest(), 16) % len(AVATAR_COLOURS)]
    initials = "".join(w[0] for w in name.split()[:2])
    return f'<span class="av" style="background:{c}">{initials}</span>'
