"""Database access. Only this module opens connections.

The app connects to Postgres as the restricted "sgriobh_app" user
(DATABASE_URL in Streamlit secrets). It runs on the server only: no database
key ever reaches the pupil's browser.
"""
from __future__ import annotations

from typing import Any, Optional

import streamlit as st


def secrets_ready() -> bool:
    try:
        return bool(st.secrets.get("DATABASE_URL"))
    except Exception:  # no secrets.toml at all
        return False


@st.cache_resource(show_spinner=False)
def pool():
    from psycopg.rows import dict_row
    from psycopg.types.string import TextLoader
    from psycopg_pool import ConnectionPool

    def configure(conn):
        # UUIDs come back as plain strings (they are used as widget keys and in JSON).
        conn.adapters.register_loader("uuid", TextLoader)

    return ConnectionPool(
        st.secrets["DATABASE_URL"],
        min_size=1,
        max_size=6,
        kwargs={"autocommit": True, "row_factory": dict_row, "prepare_threshold": None},
        configure=configure,
        max_idle=240,  # drop idle connections before the pooler does
        open=True,
    )


def q(sql: str, params: Any = None) -> list[dict]:
    """Run SQL and return all rows (empty list for statements without rows).

    The app runs in the USA and the database is in London, so every call is a
    trip across the Atlantic: no per-checkout health check, and one retry if a
    pooled connection turns out to be dead."""
    import psycopg

    for attempt in (1, 2):
        try:
            with pool().connection() as conn:
                cur = conn.execute(sql, params)
                return cur.fetchall() if cur.description else []
        except psycopg.OperationalError:
            if attempt == 2:
                raise
    return []


def one(sql: str, params: Any = None) -> Optional[dict]:
    rows = q(sql, params)
    return rows[0] if rows else None


def tx(statements: list[tuple[str, Any]]) -> None:
    """Run several statements in one transaction."""
    with pool().connection() as conn:
        with conn.transaction():
            for sql, params in statements:
                conn.execute(sql, params)


def health() -> tuple[bool, str]:
    if not secrets_ready():
        return False, "Chan eil DATABASE_URL anns na secrets fhathast."
    try:
        n = one("select count(*) as n from classes")["n"]
        return True, f"Ceangailte ri Supabase (Lunnainn). Clasaichean: {n}."
    except Exception as e:
        return False, f"Mearachd stòr-dàta: {e}"


def teacher_password() -> Optional[str]:
    try:
        return st.secrets.get("TEACHER_PASSWORD")
    except Exception:
        return None
