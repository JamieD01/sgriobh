"""Pupil login: class code → name → 4-digit PIN (set by the teacher), then a long-lived device token.
Only hashes of PINs and tokens are stored."""
from __future__ import annotations

import hashlib
import secrets
from typing import Optional

import bcrypt

from sgriobh_app.db import one, q


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def pupil_from_token(token: Optional[str]) -> Optional[dict]:
    if not token:
        return None
    row = one(
        """select p.*, c.name as class_name, d.id as device_id
           from devices d join pupils p on p.id = d.pupil_id join classes c on c.id = p.class_id
           where d.token_hash = %s and p.active""",
        (hash_token(token),),
    )
    if row:
        q("update devices set last_seen = now() where id = %s", (row["device_id"],))
    return row


def new_device(pupil_id: str) -> str:
    token = secrets.token_urlsafe(32)
    q("insert into devices (pupil_id, token_hash) values (%s, %s)", (pupil_id, hash_token(token)))
    return token


def class_by_code(code: str) -> Optional[dict]:
    return one("select * from classes where upper(class_code) = upper(%s)", (code.strip(),))


def class_pupils(class_id: str) -> list[dict]:
    return q("select * from pupils where class_id = %s and active order by first_name", (class_id,))


def set_pin(pupil_id: str, pin: str) -> None:
    """Teacher sets a pupil's PIN. Devices signed in with the old PIN are forgotten."""
    h = bcrypt.hashpw(pin.encode(), bcrypt.gensalt()).decode()
    q("update pupils set pin_hash = %s, pin_reset_required = false where id = %s", (h, pupil_id))
    q("delete from devices where pupil_id = %s", (pupil_id,))


def random_pin() -> str:
    while True:
        pin = f"{secrets.randbelow(10000):04d}"
        if len(set(pin)) > 1 and pin not in ("1234", "4321", "0123"):
            return pin


def check_pin(pupil: dict, pin: str) -> bool:
    if not pupil.get("pin_hash"):
        return False
    return bcrypt.checkpw(pin.encode(), pupil["pin_hash"].encode())


def reset_pin(pupil_id: str) -> None:
    """Teacher reset: the pupil sets a new PIN next time; old devices are forgotten."""
    q("update pupils set pin_hash = null, pin_reset_required = true where id = %s", (pupil_id,))
    q("delete from devices where pupil_id = %s", (pupil_id,))
