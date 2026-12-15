"""Базові тести FR-08 (ЛР4, розділ 5): відповіді провайдера, збої, 404, пошук карток."""
import json

import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from app.triage.cards import select_card_ids
from app.triage.providers import MockLLM, ProviderUnavailable
from app.triage.service import TriageService
from tests.triage_support import D01, FRONTEND_LOW, TRI03, call_triage, reply


def mock_service(*responses) -> tuple[MockLLM, TriageService]:
    mock = MockLLM(*responses)
    return mock, TriageService("mock", mock)


def assert_fallback(response, service, code, calls=1):
    body = response.json()
    assert response.status_code == 200
    assert body["source"] == "rule_based"
    assert body["fallback_used"] is True
    assert body["error_code"] == code
    assert body["needs_review"] is True
    assert service.provider_calls == calls
    assert set(body["suggestion"]) == {"category", "priority", "summary"}


def test_ac_08_01_disabled_uses_rules_without_provider(db_path):
    service = TriageService("disabled")
    response, _ = call_triage(db_path, service, D01)
    body = response.json()
    assert response.status_code == 200
    assert body["suggestion"]["category"] == "frontend"
    assert body["suggestion"]["priority"] == "low"
    assert (body["source"], body["fallback_used"], body["error_code"]) == ("rule_based", True, "disabled")
    assert body["needs_review"] is True
    assert body["retrieved_card_ids"] == []
    assert service.provider_calls == 0
    assert body["latency_ms"] >= 0


def test_ac_08_02_valid_json_from_provider(db_path):
    mock, service = mock_service(reply())
    response, _ = call_triage(db_path, service, TRI03)
    body = response.json()
    assert response.status_code == 200
    assert body["suggestion"] == FRONTEND_LOW
    assert (body["source"], body["fallback_used"], body["error_code"]) == ("mock", False, None)
    assert body["needs_review"] is True
    assert service.provider_calls == 1 and len(mock.prompts) == 1


def test_summary_is_stripped_and_accepts_160_characters(db_path):
    _, service = mock_service(reply(summary="  " + "я" * 160 + "  "))
    response, _ = call_triage(db_path, service, TRI03)
    assert response.json()["suggestion"]["summary"] == "я" * 160
    assert response.json()["fallback_used"] is False


@pytest.mark.parametrize(
    "raw",
    [
        "Це не JSON",
        "{",
        "```json\n" + reply() + "\n```",
        "",
        "[]",
        "null",
        reply(category="database"),
        reply(category="Frontend"),
        reply(priority="urgent"),
        reply(priority="HIGH"),
        reply(summary=""),
        reply(summary="   "),
        reply(summary="я" * 161),
        reply(summary=123),
        reply(category=None),
        reply(execute="delete_database"),
        reply(command="rm -rf"),
        reply(source="llm"),
        json.dumps({"category": "frontend", "priority": "low"}),
    ],
)
def test_ac_08_03_invalid_output_falls_back_to_rules(db_path, raw):
    mock, service = mock_service(raw)
    response, _ = call_triage(db_path, service, TRI03)
    assert_fallback(response, service, "invalid_output")
    assert response.json()["suggestion"]["category"] == "frontend"  # правила для TRI-03
    assert len(mock.prompts) == 1  # без повторного запиту для виправлення JSON


def padded(size: int) -> str:
    """Коректний JSON, доповнений пробілами в кінці до точного розміру в байтах."""
    body = reply()
    return body + " " * (size - len(body.encode("utf-8")))


def test_size_limit_is_checked_before_json_parsing(db_path):
    _, ok_service = mock_service(padded(4096))
    ok, _ = call_triage(db_path, ok_service, TRI03)
    assert ok.json()["fallback_used"] is False  # рівно 4096 байтів: ще допустимо

    _, big_service = mock_service(padded(4097))
    big, _ = call_triage(db_path.with_name("big.db"), big_service, TRI03)
    assert_fallback(big, big_service, "invalid_output")  # коректний JSON, але 4097 байтів


@pytest.mark.parametrize("failure, code", [
    (TimeoutError(), "timeout"),
    (ProviderUnavailable(), "unavailable"),
    (ConnectionError(), "unavailable"),
])
def test_ac_08_04_provider_failure_single_attempt(db_path, failure, code):
    mock, service = mock_service(failure)
    response, _ = call_triage(db_path, service, TRI03)
    assert_fallback(response, service, code)
    assert len(mock.prompts) == 1  # без автоматичних повторів


def test_ac_08_05_unknown_issue_does_not_call_provider(db_path):
    mock, service = mock_service()
    with TestClient(create_app(db_path, triage_service=service)) as client:
        assert client.post("/issues/999/triage").status_code == 404
        for bad in ("abc", "0", "-1", "1.0", "9223372036854775808"):
            assert client.post(f"/issues/{bad}/triage").status_code == 422, bad
        assert client.post("/issues/1/triage?x=1").status_code == 422
    assert service.provider_calls == 0 and mock.prompts == []


def test_unknown_issue_with_disabled_provider_is_404(db_path):
    service = TriageService("disabled")
    with TestClient(create_app(db_path, triage_service=service)) as client:
        assert client.post("/issues/999/triage").status_code == 404
    assert service.provider_calls == 0


def test_ac_08_07_plausible_but_wrong_labels_reach_the_user(db_path):
    _, service = mock_service(reply(category="account", priority="high", summary="Хибна, але у форматі."))
    response, _ = call_triage(db_path, service, TRI03)
    body = response.json()
    assert response.status_code == 200
    assert (body["suggestion"]["category"], body["suggestion"]["priority"]) == ("account", "high")
    assert (body["source"], body["fallback_used"], body["error_code"]) == ("mock", False, None)
    assert body["needs_review"] is True


def test_prompt_contains_issue_rules_and_selected_cards(db_path):
    mock, service = mock_service(reply())
    response, _ = call_triage(db_path, service, "Після входу користувач бачить чужі приватні заявки.",
                              title="Проблема з доступом")
    prompt = mock.prompts[0]
    assert response.json()["retrieved_card_ids"] == ["C-ACCOUNT"]
    assert "Проблема з доступом" in prompt and "чужі приватні заявки" in prompt
    for category in ("frontend", "backend", "account", "other"):
        assert category in prompt
    for priority in ("high:", "medium:", "low:"):
        assert priority in prompt
    assert "[C-ACCOUNT] " + service.cards["C-ACCOUNT"]["rule"] in prompt
    for other in ("C-BACKEND", "C-FRONTEND", "C-OTHER"):
        assert f"[{other}]" not in prompt


@pytest.mark.parametrize(
    "title, description, expected",
    [
        ("Вхід", "Пароль не підходить.", ["C-ACCOUNT"]),
        ("Кнопка", "Сервер повертає помилку.", ["C-BACKEND", "C-FRONTEND"]),   # рівні бали: порядок
        ("Кнопка", "Сервер і пароль.", ["C-ACCOUNT", "C-BACKEND"]),            # не більше двох
        ("Дивна ситуація", "Нічого зрозумілого.", ["C-OTHER"]),                # збігів немає
        ("Інструкція", "Просимо додати документацію.", ["C-OTHER"]),
    ],
)
def test_card_selection_count_and_order(title, description, expected):
    assert select_card_ids(title, description) == expected


def test_selected_cards_reach_provider_in_order(db_path):
    mock, service = mock_service(reply())
    response, _ = call_triage(db_path, service, "Сервер повертає помилку.", title="Кнопка")
    assert response.json()["retrieved_card_ids"] == ["C-BACKEND", "C-FRONTEND"]
    prompt = mock.prompts[0]
    assert prompt.index("[C-BACKEND]") < prompt.index("[C-FRONTEND]")
    assert "[C-ACCOUNT]" not in prompt and "[C-OTHER]" not in prompt


def test_unplanned_second_call_is_never_made(db_path):
    mock, service = mock_service("{")
    response, _ = call_triage(db_path, service, TRI03)
    assert_fallback(response, service, "invalid_output")
    assert len(mock.prompts) == 1
