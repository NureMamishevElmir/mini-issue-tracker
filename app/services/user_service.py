"""Читання довідника користувачів. HTTP-відповідей не формує."""
from __future__ import annotations

from app import db, repository


def list_users(db_path: db.DbPath) -> list[dict]:
    with db.connection(db_path) as conn:
        return repository.list_users(conn)
