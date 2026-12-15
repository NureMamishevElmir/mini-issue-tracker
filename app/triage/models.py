"""Схеми FR-08: рекомендація, інтерфейс провайдера, відповідь маршруту."""
from typing import Literal, Protocol

from pydantic import BaseModel, ConfigDict, Field

Category = Literal["frontend", "backend", "account", "other"]
Priority = Literal["low", "medium", "high"]
Source = Literal["llm", "mock", "rule_based"]
ErrorCode = Literal["timeout", "invalid_output", "unavailable", "disabled"]


class Suggestion(BaseModel):
    """Рекомендація рівно з трьома полями; зайві поля й нетипові значення відхиляються."""

    model_config = ConfigDict(extra="forbid", strict=True, str_strip_whitespace=True)

    category: Category
    priority: Priority
    summary: str = Field(min_length=1, max_length=160)


class ReadCard(BaseModel):
    """Дія агента: прочитати одну з чотирьох карток."""

    model_config = ConfigDict(extra="forbid", strict=True)

    action: Literal["lookup_card"]
    card_id: Literal["C-ACCOUNT", "C-BACKEND", "C-FRONTEND", "C-OTHER"]


class Finish(BaseModel):
    """Дія агента: завершити роботу з готовою рекомендацією."""

    model_config = ConfigDict(extra="forbid", strict=True)

    action: Literal["finish"]
    suggestion: Suggestion


class TextProvider(Protocol):
    """Провайдер отримує лише текст запиту й повертає текст відповіді."""

    def generate(self, prompt: str) -> str:
        ...


class TriageResponse(BaseModel):
    """Тіло відповіді POST /issues/{id}/triage (docs/api-contract.md, розділ 10)."""

    issue_id: int
    suggestion: Suggestion
    source: Source
    fallback_used: bool
    error_code: ErrorCode | None
    needs_review: bool
    retrieved_card_ids: list[str]
    latency_ms: int = Field(ge=0)
