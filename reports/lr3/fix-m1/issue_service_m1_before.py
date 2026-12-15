"""Правила роботи із заявками. HTTP-відповідей не формує."""
from __future__ import annotations

from datetime import datetime, timezone

from app import db, repository
from app.filters import matches_priority, matches_status


class NotFound(Exception):
    """Заявки не існує. API перетворює на 404."""


class Conflict(Exception):
    """Операція суперечить стану заявки. API перетворює на 409."""


# BR-01: поточний статус -> дозволені запитані (повтор поточного — успіх без змін).
ALLOWED_STATUSES: dict[str, frozenset[str]] = {
    "OPEN": frozenset({"OPEN", "IN_PROGRESS", "CLOSED"}),
    "IN_PROGRESS": frozenset({"IN_PROGRESS", "CLOSED"}),
    "CLOSED": frozenset({"CLOSED", "OPEN"}),
}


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


def list_issues(
    db_path: db.DbPath,
    status: str | None = None,
    priority: str | None = None,
) -> list[dict]:
    """GET /issues: фільтри status і priority необов'язкові, разом діють як AND
    (BR-04). Порядок за зростанням id задає репозиторій; фільтрація його не
    змінює. Нічого не знайдено — порожній список. Значення фільтрів уже
    перевірила схема (422)."""
    with db.connection(db_path) as conn:
        issues = repository.list_issues(conn)
    return [
        issue
        for issue in issues
        if matches_status(issue, status) and matches_priority(issue, priority)
    ]


def update_issue(db_path: db.DbPath, issue_id: int, fields: dict) -> dict:
    """PATCH /issues/{id}: застосовує лише передані поля (BR-03).

    Читання, перевірки 404 → 409 і запис — в одній транзакції; виняток
    відкочує її (NFR-06). Форму запиту (422) вже перевірила схема.
    """
    with db.connection(db_path) as conn:
        issue = repository.get_issue(conn, issue_id)
        if issue is None:
            raise NotFound(f"Issue {issue_id} not found")
        if issue["status"] == "CLOSED":
            raise Conflict(f"Issue {issue_id} is CLOSED and cannot be edited")
        updated = repository.update_issue_fields(conn, issue_id, fields)
    assert updated is not None  # рядок щойно прочитано в тій самій транзакції
    return updated


def change_status(db_path: db.DbPath, issue_id: int, status: str) -> dict:
    """PATCH /issues/{id}/status за матрицею BR-01."""
    with db.connection(db_path) as conn:
        issue = repository.get_issue(conn, issue_id)
        if issue is None:
            raise NotFound(f"Issue {issue_id} not found")
        current = issue["status"]
        if status not in ALLOWED_STATUSES[current]:
            raise Conflict(f"Transition {current} -> {status} is not allowed")
        if status == current:
            return issue
        updated = repository.update_status(conn, issue_id, status)
    assert updated is not None
    return updated


def add_comment(
    db_path: db.DbPath, issue_id: int, *, author_id: int, text: str
) -> dict:
    """POST /issues/{id}/comments. Перевірка існування заявки й запис — в одній
    транзакції. Статус заявки не перевіряється: коментувати можна й CLOSED (BR-02).
    Форму запиту (422) вже перевірила схема."""
    with db.connection(db_path) as conn:
        if repository.get_issue(conn, issue_id) is None:
            raise NotFound(f"Issue {issue_id} not found")
        return repository.create_comment(
            conn,
            issue_id=issue_id,
            author_id=author_id,
            text=text,
            created_at=_now_utc(),
        )


def list_comments(db_path: db.DbPath, issue_id: int) -> list[dict]:
    """GET /issues/{id}/comments: за зростанням id (BR-04); немає — []."""
    with db.connection(db_path) as conn:
        if repository.get_issue(conn, issue_id) is None:
            raise NotFound(f"Issue {issue_id} not found")
        return repository.list_comments(conn, issue_id)
