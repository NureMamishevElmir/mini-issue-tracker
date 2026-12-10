"""Запити до бази. Бізнес-правила тут не перевіряються."""
from __future__ import annotations

import sqlite3


def list_users(conn: sqlite3.Connection) -> list[dict]:
    rows = conn.execute("SELECT id, name FROM users ORDER BY id").fetchall()
    return [{"id": row["id"], "name": row["name"]} for row in rows]
