"""Shared look: pupil dark-teal shell, white writing page, yellow buttons."""
import streamlit as st

TAG_COLOURS = {
    "capitals": "#E0584A",
    "full_stop": "#1A9E9A",
    "splice": "#7B5CD6",
    "comma": "#E08A1E",
    "speech": "#2D7FB8",
}

STEPS = ("Sgrìobh", "Sgrùd", "Ceartaich")


def pupil_shell() -> None:
    st.markdown(
        """
<style>
  [data-testid="stAppViewContainer"] { background: #0F4C4A; }
  [data-testid="stHeader"] { background: transparent; }
  .sg-page { background: #fff; border-radius: 14px; padding: 28px 32px;
             max-width: 820px; margin: 12px auto; color: #1d2b2a; }
  .sg-steps { display: flex; gap: 10px; justify-content: center; margin: 4px 0 8px; }
  .sg-step { color: #cfe5e3; font-weight: 600; padding: 6px 14px; border-radius: 999px; }
  .sg-step.on { background: #F6C945; color: #1d2b2a; }
  .stButton > button { background: #F6C945; color: #1d2b2a; border: 0;
                       font-weight: 700; border-radius: 10px; }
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
