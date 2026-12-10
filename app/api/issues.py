"""Маршрути заявок: POST /issues, GET /issues, GET /issues/{id},
PATCH /issues/{id}, PATCH /issues/{id}/status та коментарі
POST/GET /issues/{id}/comments."""
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, Request

from app.api.query_params import (
    no_query_params,
    validate_path_id,
    validate_query_params,
)
from app.schemas import (
    Comment,
    CommentCreate,
    Issue,
    IssueCreate,
    IssueStatusUpdate,
    IssueUpdate,
    Priority,
    Status,
)
from app.services import issue_service

# Межа INTEGER у SQLite, D-15.
MAX_ISSUE_ID = 9223372036854775807

# Дозволені query-параметри GET /issues (D-13).
ISSUE_FILTERS = frozenset({"status", "priority"})

# Query-параметри приймає лише GET /issues (фільтри); решта маршрутів — без них,
# тому no_query_params підключено до кожного з них окремо.
router = APIRouter()


def issue_filter_params(request: Request) -> None:
    """Невідомий або повторений параметр запиту → 422 (D-13)."""
    validate_query_params(request, ISSUE_FILTERS)


@router.post(
    "/issues",
    response_model=Issue,
    status_code=201,
    dependencies=[Depends(no_query_params)],
)
def create_issue(payload: IssueCreate, request: Request) -> dict:
    return issue_service.create_issue(
        request.app.state.db_path,
        title=payload.title,
        description=payload.description,
        priority=payload.priority,
    )


@router.get(
    "/issues",
    response_model=list[Issue],
    dependencies=[Depends(issue_filter_params)],
)
def list_issues(
    request: Request,
    status: Status | None = None,
    priority: Priority | None = None,
) -> list[dict]:
    # Недопустиме або порожнє значення відсікає Literal → 422 (AC-02-05).
    return issue_service.list_issues(
        request.app.state.db_path, status=status, priority=priority
    )


@router.get(
    "/issues/{id}",
    response_model=Issue,
    dependencies=[Depends(no_query_params), Depends(validate_path_id)],
)
def get_issue(
    request: Request,
    id: Annotated[int, Path(gt=0, le=MAX_ISSUE_ID)],  # noqa: A002 — loc має бути ["path", "id"]
) -> dict:
    try:
        return issue_service.get_issue(request.app.state.db_path, id)
    except issue_service.NotFound as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.patch(
    "/issues/{id}",
    response_model=Issue,
    dependencies=[Depends(no_query_params), Depends(validate_path_id)],
)
def update_issue(
    payload: IssueUpdate,
    request: Request,
    id: Annotated[int, Path(gt=0, le=MAX_ISSUE_ID)],  # noqa: A002 — loc має бути ["path", "id"]
) -> dict:
    # Лише передані поля (BR-03); null в assignee_id лишається у словнику.
    fields = payload.model_dump(exclude_unset=True)
    try:
        return issue_service.update_issue(request.app.state.db_path, id, fields)
    except issue_service.NotFound as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except issue_service.Conflict as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.patch(
    "/issues/{id}/status",
    response_model=Issue,
    dependencies=[Depends(no_query_params), Depends(validate_path_id)],
)
def change_status(
    payload: IssueStatusUpdate,
    request: Request,
    id: Annotated[int, Path(gt=0, le=MAX_ISSUE_ID)],  # noqa: A002 — loc має бути ["path", "id"]
) -> dict:
    try:
        return issue_service.change_status(
            request.app.state.db_path, id, payload.status
        )
    except issue_service.NotFound as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except issue_service.Conflict as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.post(
    "/issues/{id}/comments",
    response_model=Comment,
    status_code=201,
    dependencies=[Depends(no_query_params), Depends(validate_path_id)],
)
def add_comment(
    payload: CommentCreate,
    request: Request,
    id: Annotated[int, Path(gt=0, le=MAX_ISSUE_ID)],  # noqa: A002 — loc має бути ["path", "id"]
) -> dict:
    try:
        return issue_service.add_comment(
            request.app.state.db_path,
            id,
            author_id=payload.author_id,
            text=payload.text,
        )
    except issue_service.NotFound as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get(
    "/issues/{id}/comments",
    response_model=list[Comment],
    dependencies=[Depends(no_query_params), Depends(validate_path_id)],
)
def list_comments(
    request: Request,
    id: Annotated[int, Path(gt=0, le=MAX_ISSUE_ID)],  # noqa: A002 — loc має бути ["path", "id"]
) -> list[dict]:
    try:
        return issue_service.list_comments(request.app.state.db_path, id)
    except issue_service.NotFound as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
