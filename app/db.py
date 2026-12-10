"""Робота з SQLite: з'єднання, схема, довідник користувачів."""
from __future__ import annotations

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from os import PathLike

DbPath = str | PathLike[str]

# Лише DDL без параметрів; значення з даних сюди не підставляються.
SCHEMA: tuple[str, ...] = (
    """
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY,
        name TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS issues (
        id INTEGER PRIMARY KEY,
        title TEXT NOT NULL,
        description TEXT NOT NULL,
        status TEXT NOT NULL,
        priority TEXT NOT NULL,
        assignee_id INTEGER REFERENCES users (id),
        created_at TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS comments (
        id INTEGER PRIMARY KEY,
        issue_id INTEGER NOT NULL REFERENCES issues (id),
        author_id INTEGER NOT NULL REFERENCES users (id),
        text TEXT NOT NULL,
        created_at TEXT NOT NULL
    )
    """,
)

SEED_USERS: tuple[tuple[int, str], ...] = ((1, "Agent A"), (2, "Agent B"))


@contextmanager
def connection(db_path: DbPath) -> Iterator[sqlite3.Connection]:
    """Нове з'єднання з однією транзакцією на всю операцію.

    PRAGMA foreign_keys вмикається до BEGIN (усередині транзакції він
    ігнорується). BEGIN IMMEDIATE бере блокування запису одразу, тож
    читання, перевірка й запис у межах операції не перетинаються з іншими.
    """
    conn = sqlite3.connect(db_path, isolation_level=None)  # транзакції керуємо вручну
    try:
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        conn.execute("BEGIN IMMEDIATE")
        try:
            yield conn
        except BaseException:
            conn.execute("ROLLBACK")
            raise
        conn.execute("COMMIT")
    finally:
        conn.close()


def init_db(db_path: DbPath) -> None:
    """Створює таблиці та довідник користувачів. Ідемпотентна:
    не дублює користувачів і не чіпає наявні заявки та коментарі."""
    with connection(db_path) as conn:
        for statement in SCHEMA:
            conn.execute(statement)
        conn.executemany(
            "INSERT OR IGNORE INTO users (id, name) VALUES (?, ?)",
            SEED_USERS,
        )
