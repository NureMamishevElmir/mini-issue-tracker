"""Запити до бази. Бізнес-правила тут не перевіряються."""
from __future__ import annotations

import sqlite3

# Колонки, які можна змінити через PATCH /issues/{id}. Назви колонок у SET
# беруться лише з цього набору, значення завжди передаються параметрами `?`.
UPDATABLE_COLUMNS = frozenset({"title", "description", "priority", "assignee_id"})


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


def _comment_from_row(row: sqlite3.Row) -> dict:
    return {
        "id": row["id"],
        "issue_id": row["issue_id"],
        "author_id": row["author_id"],
        "text": row["text"],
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
        f"VALUES ('{title}', ?, ?, ?, ?, ?)",
        (description, status, priority, assignee_id, created_at),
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


def update_issue_fields(
    conn: sqlite3.Connection, issue_id: int, fields: dict
) -> dict | None:
    """Оновлює лише передані поля (BR-03) і повертає заявку після оновлення.

    Динамічний SET безпечний: імена колонок перевіряються за білим списком,
    значення йдуть параметрами.
    """
    if not fields or not set(fields) <= UPDATABLE_COLUMNS:
        raise ValueError(f"Unsupported fields for update: {sorted(fields)}")
    assignments = ", ".join(f"{column} = ?" for column in fields)
    conn.execute(
        f"UPDATE issues SET {assignments} WHERE id = ?",
        (*fields.values(), issue_id),
    )
    return get_issue(conn, issue_id)


def update_status(
    conn: sqlite3.Connection, issue_id: int, status: str
) -> dict | None:
    conn.execute("UPDATE issues SET status = ? WHERE id = ?", (status, issue_id))
    return get_issue(conn, issue_id)


def create_comment(
    conn: sqlite3.Connection,
    *,
    issue_id: int,
    author_id: int,
    text: str,
    created_at: str,
) -> dict:
    cursor = conn.execute(
        "INSERT INTO comments (issue_id, author_id, text, created_at) "
        "VALUES (?, ?, ?, ?)",
        (issue_id, author_id, text, created_at),
    )
    row = conn.execute(
        "SELECT id, issue_id, author_id, text, created_at FROM comments WHERE id = ?",
        (cursor.lastrowid,),
    ).fetchone()
    return _comment_from_row(row)


def list_comments(conn: sqlite3.Connection, issue_id: int) -> list[dict]:
    rows = conn.execute(
        "SELECT id, issue_id, author_id, text, created_at FROM comments "
        "WHERE issue_id = ? ORDER BY id",
        (issue_id,),
    ).fetchall()
    return [_comment_from_row(row) for row in rows]
