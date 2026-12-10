"""Схеми запитів і відповідей."""
from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

Status = Literal["OPEN", "IN_PROGRESS", "CLOSED"]
Priority = Literal["low", "medium", "high"]

# Id користувача: лише ціле число без перетворення типів. Literal[1, 2] не
# підходить: true і 1.0 проходять як 1 (D-14). Належність до довідника
# перевіряє окремий валідатор.
StrictInt = Annotated[int, Field(strict=True)]

KNOWN_USER_IDS = (1, 2)


class User(BaseModel):
    id: int
    name: str


class Utf8Body(BaseModel):
    """Базовий клас тіл запитів: рядок із непарним сурогатом (JSON "\\ud800")
    не кодується в UTF-8 і без перевірки дав би 500 під час запису в базу."""

    @field_validator("*", mode="before")
    @classmethod
    def utf8_only(cls, value: Any) -> Any:
        if isinstance(value, str):
            try:
                value.encode("utf-8")
            except UnicodeEncodeError:
                raise ValueError("String must be valid UTF-8") from None
        return value


class IssueCreate(Utf8Body):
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


class IssueUpdate(Utf8Body):
    """Тіло PATCH /issues/{id} (BR-03, D-02, D-03, D-05, D-11, D-14).

    Поля title, description і priority мають типи без None, тож явний null
    дає 422 (D-05); значення за замовчуванням слугують лише заповнювачами:
    сервіс застосовує тільки поля з model_fields_set. Для assignee_id null
    дозволено — це зняття призначення.
    """

    model_config = ConfigDict(extra="forbid", strict=True)

    title: str = Field(default="", min_length=3, max_length=120)
    description: str = Field(default="", max_length=2000)
    priority: Priority = "medium"
    assignee_id: StrictInt | None = None

    @field_validator("title", mode="before")
    @classmethod
    def strip_title(cls, value: Any) -> Any:
        """Те саме обрізання, що й у IssueCreate (D-11); лише для рядків."""
        return value.strip() if isinstance(value, str) else value

    @field_validator("assignee_id")
    @classmethod
    def known_assignee(cls, value: int | None) -> int | None:
        """Режим after: тип уже перевірено. None пропускаємо (зняти виконавця)."""
        if value is not None and value not in KNOWN_USER_IDS:
            raise ValueError("Unknown user id")
        return value

    @model_validator(mode="after")
    def not_empty(self) -> "IssueUpdate":
        """D-02: порожнє тіло → 422. Перевіряємо model_fields_set, а не
        «усі значення None», інакше {"assignee_id": null} хибно дав би 422."""
        if not self.model_fields_set:
            raise ValueError("At least one field must be provided")
        return self


class IssueStatusUpdate(BaseModel):
    """Тіло PATCH /issues/{id}/status: лише status (D-03, D-14)."""

    model_config = ConfigDict(extra="forbid", strict=True)

    status: Status


class CommentCreate(Utf8Body):
    """Тіло POST /issues/{id}/comments (D-03, D-05, D-08, D-11, D-14).

    Обидва поля обов'язкові й без None, тож відсутнє поле або null дають 422
    (D-05). author_id — StrictInt без Optional, належність до довідника
    перевіряє окремий валідатор.
    """

    model_config = ConfigDict(extra="forbid", strict=True)

    author_id: StrictInt
    text: str = Field(min_length=1, max_length=1000)

    @field_validator("text", mode="before")
    @classmethod
    def strip_text(cls, value: Any) -> Any:
        """Обрізання лише для рядків; інші типи йдуть далі на перевірку типу.
        Режим before, щоб min_length рахувався вже після обрізання (D-08, D-11)."""
        return value.strip() if isinstance(value, str) else value

    @field_validator("author_id")
    @classmethod
    def known_author(cls, value: int) -> int:
        """Режим after: тип уже перевірено; лише 1 або 2 (D-14)."""
        if value not in KNOWN_USER_IDS:
            raise ValueError("unknown user")
        return value


class Issue(BaseModel):
    id: int
    title: str
    description: str
    status: Status
    priority: Priority
    assignee_id: int | None
    created_at: str


class Comment(BaseModel):
    id: int
    issue_id: int
    author_id: int
    text: str
    created_at: str
