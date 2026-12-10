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
                    "type": "value_error",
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


def validate_path_id(request: Request) -> None:
    """`{id}` у шляху — лише десяткові цифри (D-15).

    Pydantic у звичайному режимі приймає для int рядки "1.0", "+1", " 1" і
    "1_0" (це 10), хоча контракт вимагає 422 для нечислового id. Межі
    1..2^63−1 перевіряє Path(gt, le) у самому маршруті.
    """
    raw = request.path_params.get("id")
    if raw is not None and not (raw.isascii() and raw.isdigit()):
        raise RequestValidationError(
            [
                {
                    "type": "int_parsing",
                    "loc": ("path", "id"),
                    "msg": "Input should be a valid integer, unable to parse string as an integer",
                    "input": raw,
                }
            ]
        )
