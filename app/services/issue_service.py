"""Правила роботи із заявками. HTTP-відповідей не формує."""
from __future__ import annotations

from datetime import datetime, timezone

from app import db, repository


class NotFound(Exception):
    """Заявки не існує. API перетворює на 404."""


def _now_utc() -> str:
    """D-09: ISO 8601 UTC, точність до секунд, суфікс Z."""
    now = datetime.now(timezone.utc).replace(microsecond=0)
    return now.strftime("%Y-%m-%dT%H:%M:%SZ")


def create_issue(
    db_path: db.DbPath, *, title: str, description: str, priority: str
) -> dict:
    with db.connection(db_path) as conn:
        return repository.create_issue(
            conn,
            title=title,
            description=description,
            status="OPEN",
            priority=priority,
            assignee_id=None,
            created_at=_now_utc(),
        )


def get_issue(db_path: db.DbPath, issue_id: int) -> dict:
    with db.connection(db_path) as conn:
        issue = repository.get_issue(conn, issue_id)
    if issue is None:
        raise NotFound(f"Issue {issue_id} not found")
    return issue


def list_issues(db_path: db.DbPath) -> list[dict]:
    with db.connection(db_path) as conn:
        return repository.list_issues(conn)
