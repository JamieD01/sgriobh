"""One-off database setup for Sgrìobh.

Usage (ADMIN_DB_URL = the project's Session pooler URL with the postgres password):
    ADMIN_DB_URL=... python supabase/setup_db.py [--seed] [--secrets path/to/secrets.toml]

1. Creates the restricted "sgriobh_app" database user with a random password.
2. Runs migrations/*.sql that have not been run yet (tracked in sgriobh.schema_migrations).
3. Optionally loads the TEST class (--seed).
4. Writes DATABASE_URL (as sgriobh_app) into secrets.toml. Prints no secrets.
"""
from __future__ import annotations

import os
import secrets
import sys
from pathlib import Path
from urllib.parse import quote, urlsplit, urlunsplit

import psycopg

HERE = Path(__file__).parent


def app_url(admin_url: str, password: str) -> str:
    u = urlsplit(admin_url)
    user = u.username or "postgres"
    # Supabase pooler usernames look like "postgres.<project-ref>".
    suffix = user.split(".", 1)[1] if "." in user else ""
    new_user = "sgriobh_app" + (f".{suffix}" if suffix else "")
    host = u.hostname + (f":{u.port}" if u.port else "")
    return urlunsplit((u.scheme, f"{new_user}:{quote(password, safe='')}@{host}", u.path, u.query, ""))


def set_secret(path: Path, key: str, value: str, overwrite: bool = True) -> None:
    lines = path.read_text().splitlines() if path.exists() else []
    found = False
    for i, line in enumerate(lines):
        if line.split("=", 1)[0].strip() == key:
            found = True
            if overwrite:
                lines[i] = f'{key} = "{value}"'
    if not found:
        lines.append(f'{key} = "{value}"')
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n")


def main() -> None:
    admin = os.environ["ADMIN_DB_URL"]
    seed = "--seed" in sys.argv
    secrets_path = Path(sys.argv[sys.argv.index("--secrets") + 1]) if "--secrets" in sys.argv else None

    pw = secrets.token_urlsafe(24)
    with psycopg.connect(admin, autocommit=True) as conn:
        exists = conn.execute("select 1 from pg_roles where rolname = 'sgriobh_app'").fetchone()
        if exists:
            conn.execute(f"alter role sgriobh_app with login password '{pw}'")
            print("sgriobh_app user: password rotated")
        else:
            conn.execute(f"create role sgriobh_app with login password '{pw}'")
            print("sgriobh_app user: created")

        conn.execute("create schema if not exists sgriobh")
        conn.execute(
            "create table if not exists sgriobh.schema_migrations"
            " (name text primary key, run_at timestamptz default now())"
        )
        done = {r[0] for r in conn.execute("select name from sgriobh.schema_migrations")}
        for f in sorted((HERE / "migrations").glob("*.sql")):
            if f.name in done:
                continue
            with conn.transaction():
                conn.execute(f.read_text())
                conn.execute("insert into sgriobh.schema_migrations (name) values (%s)", (f.name,))
            print(f"ran {f.name}")
        conn.execute("revoke all on sgriobh.schema_migrations from sgriobh_app")

        if seed:
            has = conn.execute("select 1 from sgriobh.classes where class_code = 'TEST01'").fetchone()
            if not has:
                with conn.transaction():
                    conn.execute((HERE / "seed_test_class.sql").read_text())
                print("seeded TEST class")

    if secrets_path:
        set_secret(secrets_path, "DATABASE_URL", app_url(admin, pw))
        set_secret(secrets_path, "TEACHER_PASSWORD", secrets.token_urlsafe(9), overwrite=False)
        print(f"wrote DATABASE_URL to {secrets_path}")


if __name__ == "__main__":
    main()
