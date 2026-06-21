from __future__ import annotations

import sqlite3

from x_monitor.config_layer.defaults import DEFAULT_SETTINGS
from x_monitor.data_layer.db import json_dumps, to_iso, utc_now


def seed_defaults(conn: sqlite3.Connection) -> None:
    now = to_iso(utc_now())
    conn.executemany(
        "DELETE FROM settings WHERE key = ?",
        [("admin_password_hash",), ("session_secret",)],
    )
    for key, value in DEFAULT_SETTINGS.items():
        conn.execute(
            """
            INSERT OR IGNORE INTO settings(key, value_json, updated_at)
            VALUES (?, ?, ?)
            """,
            (key, json_dumps(value), now),
        )
