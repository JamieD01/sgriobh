"""Database access. Only this module talks to Supabase.

The service key lives in Streamlit secrets and is used server-side only:
it never reaches the pupil's browser.
"""
from __future__ import annotations

from typing import Optional

import streamlit as st

SCHEMA = "sgriobh"
REQUIRED_SECRETS =("SUPABASE_URL", "SUPABASE_SERVICE_KEY")


def secrets_ready() -> bool:
    try:
        return all(st.secrets.get(k) for k in REQUIRED_SECRETS)
    except Exception:  # no secrets.toml at all
        return False


@st.cache_resource(show_spinner=False)
def client():
    """Shared Supabase client, or None if secrets are not set yet."""
    if not secrets_ready():
        return None
    from supabase import ClientOptions, create_client

    # All Sgrìobh tables live in their own "sgriobh" schema (shared project).
    return create_client(
        st.secrets["SUPABASE_URL"],
        st.secrets["SUPABASE_SERVICE_KEY"],
        options=ClientOptions(schema=SCHEMA),
    )


def health() -> tuple[bool, str]:
    """(ok, message) for the M0 'tables exist' check."""
    c = client()
    if c is None:
        return False, "Chan eil iuchraichean Supabase ann fhathast (no Supabase keys yet)."
    try:
        res = c.table("classes").select("id", count="exact").limit(1).execute()
        return True, f"Ceangailte. classes: {res.count or 0} row(s)."
    except Exception as e:  # tables missing or bad key
        return False, f"Supabase error: {e}"


def teacher_password() -> Optional[str]:
    try:
        return st.secrets.get("TEACHER_PASSWORD")
    except Exception:
        return None
