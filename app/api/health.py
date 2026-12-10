from fastapi import APIRouter, Depends

from app.api.query_params import no_query_params

router = APIRouter(dependencies=[Depends(no_query_params)])


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
