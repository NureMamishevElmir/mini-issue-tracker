"""Запити до бази. Бізнес-правила тут не перевіряються."""
from __future__ import annotations

import sqlite3


def list_users(conn: sqlite3.Connection) -> list[dict]:
    rows = conn.execute("SELECT id, name FROM users ORDER BY id").fetchall()
    return [{"id": row["id"], "name": row["name"]} for row in rows]


def _issue_from_row(row: sqlite3.Row) -> dict:
    return {
        "id": row["id"],
        "title": row["title"],
        "description": row["description"],
        "status": row["status"],
        "priority": row["priority"],
        "assignee_id": row["assignee_id"],
        "created_at": row["created_at"],
    }


def create_issue(
    conn: sqlite3.Connection,
    *,
    title: str,
    description: str,
    status: str,
    priority: str,
    assignee_id: int | None,
    created_at: str,
) -> dict:
    cursor = conn.execute(
        "INSERT INTO issues (title, description, status, priority, assignee_id, created_at) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        (title, description, status, priority, assignee_id, created_at),
    )
    row = conn.execute(
        "SELECT id, title, description, status, priority, assignee_id, created_at "
        "FROM issues WHERE id = ?",
        (cursor.lastrowid,),
    ).fetchone()
    return _issue_from_row(row)


def get_issue(conn: sqlite3.Connection, issue_id: int) -> dict | None:
    row = conn.execute(
        "SELECT id, title, description, status, priority, assignee_id, created_at "
        "FROM issues WHERE id = ?",
        (issue_id,),
    ).fetchone()
    return _issue_from_row(row) if row is not None else None


def list_issues(conn: sqlite3.Connection) -> list[dict]:
    rows = conn.execute(
        "SELECT id, title, description, status, priority, assignee_id, created_at "
        "FROM issues ORDER BY id"
    ).fetchall()
    return [_issue_from_row(row) for row in rows]
