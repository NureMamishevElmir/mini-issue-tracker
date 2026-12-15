"""Маршрут FR-08: POST /issues/{id}/triage."""
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, Request

from app.api.issues import MAX_ISSUE_ID
from app.api.query_params import no_query_params, validate_path_id
from app.services import issue_service
from app.triage.models import TriageResponse

router = APIRouter()


@router.post(
    "/issues/{id}/triage",
    response_model=TriageResponse,
    dependencies=[Depends(no_query_params), Depends(validate_path_id)],
)
def triage_issue(
    request: Request,
    id: Annotated[int, Path(gt=0, le=MAX_ISSUE_ID)],  # noqa: A002 — loc має бути ["path", "id"]
) -> dict:
    try:
        return request.app.state.triage_service.triage(request.app.state.db_path, id)
    except issue_service.NotFound as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
