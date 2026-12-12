"""Pupil app (dark teal shell). M0: placeholder only; login arrives in M1."""
import streamlit as st

from sgriobh_app import style

style.pupil_shell()
style.step_bar(active=0)

st.markdown(
    """
<div class="sg-page">
  <h1>Sgrìobh</h1>
  <p>Fàilte! Thèid an duilleag seo a chur ri chèile a dh'aithghearr.</p>
</div>
""",
    unsafe_allow_html=True,
)
