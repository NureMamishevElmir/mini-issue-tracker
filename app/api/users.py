from fastapi import APIRouter, Depends, Request

from app.api.query_params import no_query_params
from app.schemas import User
from app.services import user_service

router = APIRouter(dependencies=[Depends(no_query_params)])


@router.get("/users", response_model=list[User])
def get_users(request: Request) -> list[dict]:
    return user_service.list_users(request.app.state.db_path)
