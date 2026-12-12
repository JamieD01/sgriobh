"""Teacher app (light theme). M0: password gate + database health check."""
import hmac

import streamlit as st

from sgriobh_app import db

st.title("Sgrìobh · Tidsear")

expected = db.teacher_password()
if not expected:
    st.warning("TEACHER_PASSWORD is not set in secrets yet.")
    st.stop()

if not st.session_state.get("teacher_ok"):
    with st.form("teacher_login"):
        pw = st.text_input("Facal-faire", type="password")
        if st.form_submit_button("Thig a-steach"):
            if hmac.compare_digest(pw.encode(), expected.encode()):
                st.session_state.teacher_ok = True
                st.rerun()
            else:
                st.error("Chan eil am facal-faire ceart.")
    st.stop()

ok, msg = db.health()
(st.success if ok else st.error)(msg)
st.info("M0: skeleton. The dashboard comes in M6.")
