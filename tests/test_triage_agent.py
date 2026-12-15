"""Тести агентного алгоритму FR-08 (ЛР4, розділ 9) із тестовим двійником MockLLM."""
import json

import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from app.triage.config import build_service_from_env
from app.triage.providers import MockLLM, ProviderUnavailable
from app.triage.service import TriageService

TRI03 = "Колір рамки кнопки відрізняється від макета. Кнопка та всі інші функції працюють."
TRI13 = "Після входу користувач бачить чужі приватні заявки. Порушення розмежування доступу підтверджено."
MARK = "МАРКЕР-ТЕКСТУ-КАРТКИ-ACCOUNT"


def action(**fields) -> str:
    return json.dumps(fields, ensure_ascii=False)


FINISH_FRONTEND = action(
    action="finish",
    suggestion={"category": "frontend", "priority": "low",
                "summary": "Колір рамки відрізняється від макета."},
)
LOOKUP_ACCOUNT = action(action="lookup_card", card_id="C-ACCOUNT")
FINISH_ACCOUNT = action(
    action="finish",
    suggestion={"category": "account", "priority": "high",
                "summary": "Користувач бачить чужі приватні заявки."},
)


def make_service(mock: MockLLM) -> TriageService:
    service = TriageService("mock", mock, algorithm="agent")
    card = service.cards["C-ACCOUNT"]
    service.cards["C-ACCOUNT"] = {**card, "rule": f"{card['rule']} {MARK}"}
    return service


def run(db_path, mock: MockLLM, description: str):
    """Повертає (відповідь, сервіс, стан до виклику, стан після виклику)."""
    service = make_service(mock)
    with TestClient(create_app(db_path, triage_service=service)) as client:
        issue = client.post(
            "/issues", json={"title": "Навчальна заявка", "description": description}
        ).json()
        client.post(f"/issues/{issue['id']}/comments", json={"author_id": 1, "text": "коментар"})
        before = (client.get(f"/issues/{issue['id']}").json(),
                  client.get(f"/issues/{issue['id']}/comments").json())
        response = client.post(f"/issues/{issue['id']}/triage")
        after = (client.get(f"/issues/{issue['id']}").json(),
                 client.get(f"/issues/{issue['id']}/comments").json())
    assert before == after
    return response, service


def test_finish_at_once(db_path):
    mock = MockLLM(FINISH_FRONTEND)
    response, service = run(db_path, mock, TRI03)
    body = response.json()
    assert response.status_code == 200
    assert body["suggestion"] == {"category": "frontend", "priority": "low",
                                  "summary": "Колір рамки відрізняється від макета."}
    assert (body["source"], body["fallback_used"], body["error_code"]) == ("mock", False, None)
    assert body["needs_review"] is True
    assert body["retrieved_card_ids"] == []
    assert service.provider_calls == 1
    assert service.last_actions == ["finish"]
    assert MARK not in mock.prompts[0]


def test_lookup_card_then_finish(db_path):
    mock = MockLLM(LOOKUP_ACCOUNT, FINISH_ACCOUNT)
    response, service = run(db_path, mock, TRI13)
    body = response.json()
    assert response.status_code == 200
    assert body["suggestion"]["category"] == "account"
    assert body["suggestion"]["priority"] == "high"
    assert (body["source"], body["fallback_used"], body["error_code"]) == ("mock", False, None)
    assert body["retrieved_card_ids"] == ["C-ACCOUNT"]
    assert service.provider_calls == 2
    assert service.last_actions == ["lookup_card", "finish"]
    card_text = service.cards["C-ACCOUNT"]["rule"]
    assert len(mock.prompts) == 2
    assert card_text not in mock.prompts[0] and MARK not in mock.prompts[0]
    assert "C-ACCOUNT" in mock.prompts[1]
    assert card_text in mock.prompts[1]


def test_choice_comes_from_provider_not_from_ticket_text(db_path):
    """Код не вибирає гілку за текстом заявки: опис TRI-03 і сценарій із читанням картки."""
    mock = MockLLM(LOOKUP_ACCOUNT, FINISH_ACCOUNT)
    response, service = run(db_path, mock, TRI03)
    assert response.json()["retrieved_card_ids"] == ["C-ACCOUNT"]
    assert service.provider_calls == 2


def assert_rules_fallback(response, service, code, calls, retrieved):
    body = response.json()
    assert response.status_code == 200
    assert body["source"] == "rule_based"
    assert body["fallback_used"] is True
    assert body["error_code"] == code
    assert body["needs_review"] is True
    assert body["retrieved_card_ids"] == retrieved
    assert service.provider_calls == calls


def test_second_lookup_is_rejected(db_path):
    mock = MockLLM(LOOKUP_ACCOUNT, action(action="lookup_card", card_id="C-BACKEND"))
    response, service = run(db_path, mock, TRI13)
    assert_rules_fallback(response, service, "invalid_output", 2, ["C-ACCOUNT"])
    assert response.json()["suggestion"]["category"] == "account"  # правила для TRI-13
    assert len(mock.prompts) == 2  # третього виклику немає


@pytest.mark.parametrize(
    "first",
    [
        action(action="delete_database"),
        action(action="lookup_card", card_id="C-UNKNOWN"),
        action(action="lookup_card"),
        action(action="lookup_card", card_id="../.env"),
        action(action="finish"),
        action(action="finish", suggestion={"category": "other", "priority": "low",
                                            "summary": "x", "execute": "y"}),
        action(category="other", priority="low", summary="x"),
        "{",
        "```json\n" + FINISH_FRONTEND + "\n```",
    ],
)
def test_invalid_first_action(db_path, first):
    mock = MockLLM(first)
    response, service = run(db_path, mock, TRI03)
    assert_rules_fallback(response, service, "invalid_output", 1, [])


def test_oversized_first_response(db_path):
    response, service = run(db_path, MockLLM("x" * 5000), TRI03)
    assert_rules_fallback(response, service, "invalid_output", 1, [])


def test_second_response_must_be_finish_with_valid_suggestion(db_path):
    bad = action(action="finish", suggestion={"category": "zzz", "priority": "low", "summary": "x"})
    response, service = run(db_path, MockLLM(LOOKUP_ACCOUNT, bad), TRI13)
    assert_rules_fallback(response, service, "invalid_output", 2, ["C-ACCOUNT"])


def test_second_response_without_action_is_rejected(db_path):
    plain = action(category="account", priority="high", summary="Без поля action.")
    response, service = run(db_path, MockLLM(LOOKUP_ACCOUNT, plain), TRI13)
    assert_rules_fallback(response, service, "invalid_output", 2, ["C-ACCOUNT"])


def test_oversized_second_response(db_path):
    response, service = run(db_path, MockLLM(LOOKUP_ACCOUNT, "x" * 5000), TRI13)
    assert_rules_fallback(response, service, "invalid_output", 2, ["C-ACCOUNT"])


def test_timeout_after_card_read(db_path):
    response, service = run(db_path, MockLLM(LOOKUP_ACCOUNT, TimeoutError()), TRI13)
    assert_rules_fallback(response, service, "timeout", 2, ["C-ACCOUNT"])


def test_unavailable_after_card_read(db_path):
    response, service = run(db_path, MockLLM(LOOKUP_ACCOUNT, ProviderUnavailable()), TRI13)
    assert_rules_fallback(response, service, "unavailable", 2, ["C-ACCOUNT"])


def test_first_call_timeout_makes_no_second_call(db_path):
    mock = MockLLM(TimeoutError())
    response, service = run(db_path, mock, TRI03)
    assert_rules_fallback(response, service, "timeout", 1, [])
    assert len(mock.prompts) == 1


def test_first_call_unavailable(db_path):
    response, service = run(db_path, MockLLM(ProviderUnavailable()), TRI03)
    assert_rules_fallback(response, service, "unavailable", 1, [])


def test_disabled_provider_skips_agent(db_path):
    service = TriageService("disabled", algorithm="agent")
    with TestClient(create_app(db_path, triage_service=service)) as client:
        issue = client.post("/issues", json={"title": "Навчальна заявка", "description": TRI03}).json()
        body = client.post(f"/issues/{issue['id']}/triage").json()
    assert (body["source"], body["error_code"], body["retrieved_card_ids"]) == ("rule_based", "disabled", [])
    assert service.provider_calls == 0


def test_unknown_issue_makes_no_provider_call(db_path):
    mock = MockLLM()
    service = make_service(mock)
    with TestClient(create_app(db_path, triage_service=service)) as client:
        assert client.post("/issues/999/triage").status_code == 404
    assert mock.prompts == [] and service.provider_calls == 0


def test_algorithm_switch_from_environment():
    assert build_service_from_env({"TRIAGE_ALGORITHM": "agent"}).algorithm == "agent"
    assert build_service_from_env({}).algorithm == "base"
    with pytest.raises(ValueError):
        build_service_from_env({"TRIAGE_ALGORITHM": "unknown"})


def padded(text: str, size: int) -> str:
    """Коректний JSON, доповнений пробілами в кінці до точного розміру в байтах."""
    return text + " " * (size - len(text.encode("utf-8")))


def test_first_response_size_boundary(db_path):
    """Коректна дія на 4096 байтах приймається, на 4097 відхиляється до розбору JSON."""
    response, service = run(db_path, MockLLM(padded(FINISH_FRONTEND, 4096)), TRI03)
    assert response.json()["fallback_used"] is False
    assert service.provider_calls == 1

    response, service = run(db_path.with_name("big.db"), MockLLM(padded(FINISH_FRONTEND, 4097)), TRI03)
    assert_rules_fallback(response, service, "invalid_output", 1, [])


def test_second_response_size_boundary(db_path):
    response, service = run(db_path, MockLLM(LOOKUP_ACCOUNT, padded(FINISH_ACCOUNT, 4096)), TRI13)
    assert response.json()["fallback_used"] is False
    assert response.json()["retrieved_card_ids"] == ["C-ACCOUNT"]
    assert service.provider_calls == 2

    response, service = run(
        db_path.with_name("big.db"), MockLLM(LOOKUP_ACCOUNT, padded(FINISH_ACCOUNT, 4097)), TRI13
    )
    assert_rules_fallback(response, service, "invalid_output", 2, ["C-ACCOUNT"])
