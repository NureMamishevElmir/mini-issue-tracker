"""Схеми запитів і відповідей."""
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

Status = Literal["OPEN", "IN_PROGRESS", "CLOSED"]
Priority = Literal["low", "medium", "high"]


class User(BaseModel):
    id: int
    name: str


class IssueCreate(BaseModel):
    """Тіло POST /issues (D-03, D-05–D-07, D-11, D-14)."""

    model_config = ConfigDict(extra="forbid", strict=True)

    title: str = Field(min_length=3, max_length=120)
    description: str = Field(default="", max_length=2000)
    priority: Priority = "medium"

    @field_validator("title", mode="before")
    @classmethod
    def strip_title(cls, value: Any) -> Any:
        """Обрізання лише для рядків; інші типи йдуть далі на перевірку типу.
        Режим before, щоб min_length рахувався вже після обрізання (D-11)."""
        return value.strip() if isinstance(value, str) else value


class Issue(BaseModel):
    id: int
    title: str
    description: str
    status: Status
    priority: Priority
    assignee_id: int | None
    created_at: str
