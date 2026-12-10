"""Перевірка query-параметрів: FastAPI типово ігнорує невідомі та мовчки
бере останнє значення повтореного параметра (D-13)."""
from __future__ import annotations

from collections.abc import Collection

from fastapi import Request
from fastapi.exceptions import RequestValidationError


def validate_query_params(request: Request, allowed: Collection[str] = ()) -> None:
    """422 у форматі contract: loc = ("query", <назва>).

    Кидаємо RequestValidationError, а не HTTPException: той дає
    {"detail": "рядок"} без loc, що порушує NFR-02.
    """
    values: dict[str, list[str]] = {}
    for name, value in request.query_params.multi_items():
        values.setdefault(name, []).append(value)

    errors: list[dict] = []
    for name, found in values.items():
        loc = ("query", name)
        given = found[0] if len(found) == 1 else found
        if name not in allowed:
            errors.append(
                {
                    "type": "extra_forbidden",
                    "loc": loc,
                    "msg": "Extra inputs are not permitted",
                    "input": given,
                }
            )
        elif len(found) > 1:
            errors.append(
                {
                    "type": "duplicate_query_param",
                    "loc": loc,
                    "msg": "Query parameter must not be repeated",
                    "input": given,
                }
            )
    if errors:
        raise RequestValidationError(errors)


def no_query_params(request: Request) -> None:
    """Залежність для маршрутів без query-параметрів."""
    validate_query_params(request)
