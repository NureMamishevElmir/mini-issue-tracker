"""Сервіс FR-08: рекомендація категорії й пріоритету для наявної заявки.

Сервіс лише читає заявку; заявки й коментарі він не змінює (NFR-06).
Провайдер бачить тільки текст запиту. Читання файлів, SQL і зміни заявок
лишаються поза його інтерфейсом.
"""
from __future__ import annotations

import time
from collections.abc import Callable
from dataclasses import dataclass

from pydantic import ValidationError

from app import db
from app.services import issue_service
from app.triage.cards import load_cards, select_card_ids
from app.triage.classifier import RuleBasedClassifier
from app.triage.models import Suggestion, TextProvider
from app.triage.prompt import build_prompt
from app.triage.providers import ProviderUnavailable

MODES = ("disabled", "mock", "llm")
MAX_RESPONSE_BYTES = 4096


class ProviderFailure(Exception):
    """Збій провайдера або непридатна відповідь; code — значення error_code."""

    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


@dataclass
class AlgorithmResult:
    suggestion: Suggestion | None  # None → потрібна резервна порада за правилами
    error_code: str | None
    retrieved_card_ids: list[str]


class TriageService:
    def __init__(
        self,
        mode: str = "disabled",
        provider: TextProvider | None = None,
        algorithm: str = "base",
    ):
        if mode not in MODES:
            raise ValueError(f"Невідомий режим провайдера: {mode}")
        if mode != "disabled" and provider is None:
            raise ValueError(f"Для режиму {mode} потрібен об'єкт провайдера")
        if algorithm not in ALGORITHMS:
            raise ValueError(f"Невідомий алгоритм: {algorithm}")
        self.mode = mode
        self.provider = provider
        self.algorithm = algorithm
        self.classifier = RuleBasedClassifier()
        self.cards = load_cards()
        self.provider_calls = 0

    def call(self, prompt: str) -> str:
        """Одна спроба звернення до провайдера: лічильник росте до виклику, без повторів."""
        self.provider_calls += 1
        try:
            return self.provider.generate(prompt)
        except TimeoutError:
            raise ProviderFailure("timeout") from None
        except (ProviderUnavailable, ConnectionError):
            raise ProviderFailure("unavailable") from None

    @staticmethod
    def parse(raw: object) -> Suggestion:
        """Спершу розмір (до розбору JSON), потім схема Suggestion."""
        if not isinstance(raw, str):
            raise ProviderFailure("invalid_output")
        try:
            if len(raw.encode("utf-8")) > MAX_RESPONSE_BYTES:
                raise ProviderFailure("invalid_output")
        except UnicodeEncodeError:
            raise ProviderFailure("invalid_output") from None
        try:
            return Suggestion.model_validate_json(raw)
        except ValidationError:
            raise ProviderFailure("invalid_output") from None

    def triage(self, db_path: db.DbPath, issue_id: int) -> dict:
        """Повертає тіло відповіді маршруту. Нема заявки → issue_service.NotFound
        до будь-якого звернення до провайдера."""
        started = time.perf_counter()
        issue = issue_service.get_issue(db_path, issue_id)

        if self.mode == "disabled":
            result = AlgorithmResult(None, "disabled", [])
        else:
            result = ALGORITHMS[self.algorithm](self, issue)

        if result.suggestion is not None:
            suggestion, source = result.suggestion, self.mode
            fallback_used, error_code = False, None
        else:
            ruled = self.classifier.classify(issue["title"], issue["description"])
            suggestion = Suggestion(
                category=ruled.category, priority=ruled.priority, summary=ruled.summary
            )
            source, fallback_used, error_code = "rule_based", True, result.error_code

        return {
            "issue_id": issue["id"],
            "suggestion": suggestion.model_dump(),
            "source": source,
            "fallback_used": fallback_used,
            "error_code": error_code,
            "needs_review": True,
            "retrieved_card_ids": result.retrieved_card_ids,
            "latency_ms": max(0, int((time.perf_counter() - started) * 1000)),
        }


def run_base(service: TriageService, issue: dict) -> AlgorithmResult:
    """Базовий алгоритм: добір карток → один запит → перевірка відповіді."""
    card_ids = select_card_ids(issue["title"], issue["description"], service.cards)
    prompt = build_prompt(
        issue["title"], issue["description"], [service.cards[i] for i in card_ids]
    )
    try:
        suggestion = service.parse(service.call(prompt))
    except ProviderFailure as failure:
        return AlgorithmResult(None, failure.code, card_ids)
    return AlgorithmResult(suggestion, None, card_ids)


# Реєстр алгоритмів: ключ відповідає TRIAGE_ALGORITHM. Агентний алгоритм
# додається сюди окремим записом.
ALGORITHMS: dict[str, Callable[[TriageService, dict], AlgorithmResult]] = {
    "base": run_base,
}
