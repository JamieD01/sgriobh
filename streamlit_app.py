"""Sgrìobh entry point.

Pupils use the plain app URL. The teacher uses <url>/tidsear.
"""
import streamlit as st

st.set_page_config(page_title="Sgrìobh", page_icon="✏️", layout="wide")

pupil = st.Page("sgriobh_app/views/pupil.py", title="Sgrìobh", default=True)
teacher = st.Page("sgriobh_app/views/teacher.py", title="Tidsear", url_path="tidsear")

st.navigation([pupil, teacher], position="hidden").run()
