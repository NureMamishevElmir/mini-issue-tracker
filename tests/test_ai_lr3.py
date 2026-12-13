"""Тести ЛР3 (крок 2): прогалини в покритті T0.

Закривають: атомарність PATCH для пари «коректне поле + невідомий виконавець»
(AC-03-02, NFR-06), точне збереження допустимої назви під час POST
(AC-01-01, D-11) і під час PATCH (BR-03).
"""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient


def create_issue(client: TestClient, **overrides) -> dict:
    """Створює заявку через API; повертає тіло відповіді 201."""
    body = {
        "title": "Login fails",
        "description": "Crash after login",
        "priority": "medium",
    } | overrides
    response = client.post("/issues", json=body)
    assert response.status_code == 201
    return response.json()


def get_issue(client: TestClient, issue_id: int) -> dict:
    """Повертає заявку через GET; очікує 200."""
    response = client.get(f"/issues/{issue_id}")
    assert response.status_code == 200
    return response.json()


@pytest.mark.parametrize(
    "payload",
    [
        pytest.param(
            {"priority": "high", "assignee_id": 999},
            id="valid_priority_plus_unknown_assignee",
        ),
        pytest.param(
            {"title": "Valid new title", "assignee_id": 999},
            id="valid_title_plus_unknown_assignee",
        ),
    ],
)
def test_patch_with_unknown_assignee_is_atomic(
    client: TestClient, payload: dict
) -> None:
    """AC-03-02, NFR-06, BR-03 («коректні й некоректні поля разом»).

    Дано: заявка з title "Login fails", priority "medium", assignee_id 1
    (виконавець призначається окремим PATCH).
    Коли: PATCH з коректним полем і assignee_id = 999 (виконавця 999 не існує).
    Тоді: 422, жодна зміна не зберігається.

    Очікувані дані після повторного GET: усі поля такі самі, як до PATCH;
    зокрема title = "Login fails", priority = "medium", assignee_id = 1.
    """
    issue = create_issue(client)
    issue_id = issue["id"]
    assign = client.patch(f"/issues/{issue_id}", json={"assignee_id": 1})
    assert assign.status_code == 200
    before = get_issue(client, issue_id)
    assert before["priority"] == "medium"
    assert before["assignee_id"] == 1

    response = client.patch(f"/issues/{issue_id}", json=payload)
    assert response.status_code == 422

    after = get_issue(client, issue_id)
    assert after["title"] == "Login fails"
    assert after["priority"] == "medium"
    assert after["assignee_id"] == 1
    assert after == before


@pytest.mark.parametrize(
    "title",
    [
        pytest.param("Save button", id="plain"),
        pytest.param("O'Brien", id="apostrophe"),
        pytest.param('Fix "login" bug', id="double_quotes"),
        pytest.param("a; DROP TABLE issues; --", id="sql_like_text"),
    ],
)
def test_create_preserves_valid_title_exactly(
    client: TestClient, title: str
) -> None:
    """AC-01-01, D-11: змінюється лише обрізання крайніх пробільних символів.

    Дано: порожня база.
    Коли: POST /issues з {"title": <назва>} (назва допустима: 3-120 символів,
    без крайніх пробілів).
    Тоді: 201, у тілі відповіді title збігається з надісланим.

    Очікувані дані після повторного GET за поверненим id: title точно збігається
    з надісланим (посимвольно); status = "OPEN", priority = "medium",
    assignee_id = null.
    """
    response = client.post("/issues", json={"title": title})
    assert response.status_code == 201
    created = response.json()
    assert created["title"] == title

    fetched = get_issue(client, created["id"])
    assert fetched["title"] == title
    assert fetched["status"] == "OPEN"
    assert fetched["priority"] == "medium"
    assert fetched["assignee_id"] is None


def test_patch_preserves_title_with_apostrophe_exactly(
    client: TestClient,
) -> None:
    """BR-03 (змінюються лише передані поля), AC-03-01 за аналогією.

    Дано: заявка {title: "Login fails", description: "Crash after login",
    priority: "medium"}.
    Коли: PATCH /issues/{id} з {"title": "O'Neil's report"}.
    Тоді: 200, у тілі title = "O'Neil's report".

    Очікувані дані після повторного GET: title = "O'Neil's report" (точно);
    description, priority, status, assignee_id, id і created_at такі самі,
    як до PATCH.
    """
    new_title = "O'Neil's report"
    issue = create_issue(client)
    issue_id = issue["id"]
    before = get_issue(client, issue_id)

    response = client.patch(f"/issues/{issue_id}", json={"title": new_title})
    assert response.status_code == 200
    assert response.json()["title"] == new_title

    after = get_issue(client, issue_id)
    assert after["title"] == new_title
    assert after == before | {"title": new_title}
