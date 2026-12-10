"""Зріз B: PATCH /issues/{id}, PATCH /issues/{id}/status, призначення виконавця.

Сценарії T07–T10, T14; критерії AC-03-01…06, AC-04-01…06, AC-05-02…04.
Усі тести працюють на тимчасовій базі з фікстури client (tmp_path).
"""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

STATUSES = ("OPEN", "IN_PROGRESS", "CLOSED")

# BR-01: дозволені пари (поточний, запитаний); повтор поточного — успіх без змін.
ALLOWED_TRANSITIONS = {
    ("OPEN", "OPEN"),
    ("OPEN", "IN_PROGRESS"),
    ("OPEN", "CLOSED"),
    ("IN_PROGRESS", "IN_PROGRESS"),
    ("IN_PROGRESS", "CLOSED"),
    ("CLOSED", "CLOSED"),
}


# --- допоміжні функції ---------------------------------------------------


def create_issue(client: TestClient, **overrides: object) -> dict:
    body = {
        "title": "Login fails",
        "description": "Crash after login",
        "priority": "medium",
    } | overrides
    response = client.post("/issues", json=body)
    assert response.status_code == 201
    return response.json()


def get_issue(client: TestClient, issue_id: int) -> dict:
    response = client.get(f"/issues/{issue_id}")
    assert response.status_code == 200
    return response.json()


def set_status(client: TestClient, issue_id: int, status: str):
    return client.patch(f"/issues/{issue_id}/status", json={"status": status})


def move_to(client: TestClient, issue_id: int, status: str) -> None:
    """Доводить нову заявку до потрібного статусу лише через API."""
    if status != "OPEN":
        assert set_status(client, issue_id, status).status_code == 200


def closed_issue(client: TestClient, **overrides: object) -> dict:
    issue = create_issue(client, **overrides)
    move_to(client, issue["id"], "CLOSED")
    return get_issue(client, issue["id"])


# --- T07: частковий PATCH ------------------------------------------------


def test_t07_patch_changes_only_given_fields(client: TestClient) -> None:
    """AC-03-01."""
    issue = create_issue(client)

    response = client.patch(f"/issues/{issue['id']}", json={"priority": "high"})

    assert response.status_code == 200
    assert response.json() == issue | {"priority": "high"}
    assert get_issue(client, issue["id"]) == issue | {"priority": "high"}


def test_t07_patch_several_fields_and_strips_title(client: TestClient) -> None:
    issue = create_issue(client)

    response = client.patch(
        f"/issues/{issue['id']}",
        json={"title": "  New title  ", "description": "", "assignee_id": 1},
    )

    assert response.status_code == 200
    assert response.json() == issue | {
        "title": "New title",
        "description": "",
        "assignee_id": 1,
    }


def test_t07_patch_same_values_on_open_issue_is_200(client: TestClient) -> None:
    """BR-03: значення збігаються, заявка не CLOSED — 200 без фактичних змін."""
    issue = create_issue(client)

    response = client.patch(f"/issues/{issue['id']}", json={"priority": "medium"})

    assert response.status_code == 200
    assert response.json() == issue


@pytest.mark.parametrize("field", ["title", "description", "priority"])
def test_t07_null_in_non_nullable_field_is_422(client: TestClient, field: str) -> None:
    """D-05: null лише для assignee_id."""
    issue = create_issue(client)

    response = client.patch(f"/issues/{issue['id']}", json={field: None})

    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["body", field]
    assert get_issue(client, issue["id"]) == issue


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("title", "ab"),
        ("title", "   "),
        ("title", "a" * 121),
        ("title", 123),
        ("description", "a" * 2001),
        ("priority", "urgent"),
        ("priority", "HIGH"),
    ],
)
def test_t07_invalid_field_values_are_422(
    client: TestClient, field: str, value: object
) -> None:
    issue = create_issue(client)

    response = client.patch(f"/issues/{issue['id']}", json={field: value})

    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["body", field]
    assert get_issue(client, issue["id"]) == issue


def test_t07_patch_is_atomic_when_one_field_is_invalid(client: TestClient) -> None:
    """AC-03-02: коректні й некоректні поля разом — жодної зміни."""
    issue = create_issue(client)

    response = client.patch(
        f"/issues/{issue['id']}",
        json={"title": "Valid new title", "priority": "urgent"},
    )

    assert response.status_code == 422
    assert get_issue(client, issue["id"]) == issue


# --- T08: призначення виконавця ------------------------------------------


def test_t08_assign_known_user_then_unassign(client: TestClient) -> None:
    """AC-05-02."""
    issue = create_issue(client)
    assert issue["assignee_id"] is None

    assigned = client.patch(f"/issues/{issue['id']}", json={"assignee_id": 2})
    assert assigned.status_code == 200
    assert assigned.json()["assignee_id"] == 2

    unassigned = client.patch(f"/issues/{issue['id']}", json={"assignee_id": None})
    assert unassigned.status_code == 200
    assert unassigned.json()["assignee_id"] is None
    assert get_issue(client, issue["id"])["assignee_id"] is None


@pytest.mark.parametrize("assignee_id", [3, 0])
def test_t08_unknown_assignee_is_422(client: TestClient, assignee_id: int) -> None:
    """AC-05-03: виконавець лишається 1."""
    issue = create_issue(client)
    client.patch(f"/issues/{issue['id']}", json={"assignee_id": 1})
    before = get_issue(client, issue["id"])
    assert before["assignee_id"] == 1

    response = client.patch(f"/issues/{issue['id']}", json={"assignee_id": assignee_id})

    assert response.status_code == 422
    error = response.json()["detail"][0]
    assert error["loc"] == ["body", "assignee_id"]
    assert error["type"] == "value_error"
    assert get_issue(client, issue["id"]) == before


@pytest.mark.parametrize("assignee_id", ["2", True, 2.0])
def test_t08_assignee_must_be_strict_integer(
    client: TestClient, assignee_id: object
) -> None:
    """AC-05-04, D-14: рядок, bool і 2.0 не перетворюються на 2."""
    issue = create_issue(client)

    response = client.patch(f"/issues/{issue['id']}", json={"assignee_id": assignee_id})

    assert response.status_code == 422
    error = response.json()["detail"][0]
    assert error["loc"] == ["body", "assignee_id"]
    assert error["type"] == "int_type"
    assert get_issue(client, issue["id"])["assignee_id"] is None


# --- T09: дозволені переходи статусу -------------------------------------


def test_t09_allowed_transition_changes_status(client: TestClient) -> None:
    """AC-04-01."""
    issue = create_issue(client)

    response = set_status(client, issue["id"], "IN_PROGRESS")

    assert response.status_code == 200
    assert response.json() == issue | {"status": "IN_PROGRESS"}
    assert get_issue(client, issue["id"])["status"] == "IN_PROGRESS"


def test_t09_repeating_current_status_is_200_without_changes(
    client: TestClient,
) -> None:
    """AC-04-03."""
    issue = create_issue(client)
    move_to(client, issue["id"], "IN_PROGRESS")
    before = get_issue(client, issue["id"])

    response = set_status(client, issue["id"], "IN_PROGRESS")

    assert response.status_code == 200
    assert response.json() == before
    assert get_issue(client, issue["id"]) == before


@pytest.mark.parametrize("requested", STATUSES)
@pytest.mark.parametrize("current", STATUSES)
def test_t09_t10_transition_matrix(
    client: TestClient, current: str, requested: str
) -> None:
    """AC-04-05: усі 9 комбінацій відповідають таблиці BR-01."""
    issue = create_issue(client)
    move_to(client, issue["id"], current)
    before = get_issue(client, issue["id"])
    assert before["status"] == current

    response = set_status(client, issue["id"], requested)

    if (current, requested) in ALLOWED_TRANSITIONS:
        assert response.status_code == 200
        assert response.json() == before | {"status": requested}
        assert get_issue(client, issue["id"]) == before | {"status": requested}
    else:
        assert response.status_code == 409
        assert get_issue(client, issue["id"]) == before


# --- T10: заборонені переходи --------------------------------------------


def test_t10_closed_to_open_is_409_and_status_unchanged(client: TestClient) -> None:
    """AC-04-02."""
    issue = closed_issue(client)

    response = set_status(client, issue["id"], "OPEN")

    assert response.status_code == 409
    assert response.json() == {"detail": "Transition CLOSED -> OPEN is not allowed"}
    assert get_issue(client, issue["id"])["status"] == "CLOSED"


@pytest.mark.parametrize("status", ["RESOLVED", "open", "", None])
def test_t10_status_outside_enum_is_422(client: TestClient, status: object) -> None:
    """AC-04-04."""
    issue = create_issue(client)

    response = client.patch(f"/issues/{issue['id']}/status", json={"status": status})

    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["body", "status"]
    assert get_issue(client, issue["id"]) == issue


@pytest.mark.parametrize(
    "body", [{}, {"status": "CLOSED", "priority": "high"}, {"state": "CLOSED"}]
)
def test_t10_status_body_must_be_exactly_status(
    client: TestClient, body: dict
) -> None:
    issue = create_issue(client)

    response = client.patch(f"/issues/{issue['id']}/status", json=body)

    assert response.status_code == 422
    assert get_issue(client, issue["id"]) == issue


def test_t10_status_of_missing_issue_is_404(client: TestClient) -> None:
    """AC-04-06."""
    response = set_status(client, 999, "CLOSED")

    assert response.status_code == 404
    assert response.json() == {"detail": "Issue 999 not found"}


# --- T14: некоректне тіло PATCH ------------------------------------------


def test_t14_empty_patch_is_422(client: TestClient) -> None:
    """AC-03-03, D-02."""
    issue = create_issue(client)

    response = client.patch(f"/issues/{issue['id']}", json={})

    assert response.status_code == 422
    assert get_issue(client, issue["id"]) == issue


def test_t14_status_through_general_patch_is_422(client: TestClient) -> None:
    """AC-03-03, D-03: status змінюється лише окремою операцією."""
    issue = create_issue(client)

    response = client.patch(f"/issues/{issue['id']}", json={"status": "CLOSED"})

    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["body", "status"]
    assert get_issue(client, issue["id"]) == issue


@pytest.mark.parametrize(
    "body",
    [
        {"foo": "bar"},
        {"id": 5},
        {"created_at": "2026-11-10T09:15:30Z"},
        {"priority": "high", "foo": "bar"},
    ],
)
def test_t14_unknown_or_forbidden_field_is_422(client: TestClient, body: dict) -> None:
    """D-03: зайве поле → 422 для всього запиту, жодна зміна не зберігається."""
    issue = create_issue(client)

    response = client.patch(f"/issues/{issue['id']}", json=body)

    assert response.status_code == 422
    assert get_issue(client, issue["id"]) == issue


@pytest.mark.parametrize("body", [[], "text", 5, None])
def test_t14_body_must_be_json_object(client: TestClient, body: object) -> None:
    issue = create_issue(client)

    response = client.patch(f"/issues/{issue['id']}", json=body)

    assert response.status_code == 422
    assert get_issue(client, issue["id"]) == issue


def test_t14_check_order_422_before_404(client: TestClient) -> None:
    """AC-03-05, D-01, D-02."""
    assert client.patch("/issues/999", json={}).status_code == 422

    missing = client.patch("/issues/999", json={"priority": "high"})
    assert missing.status_code == 404
    assert missing.json() == {"detail": "Issue 999 not found"}


@pytest.mark.parametrize("path", ["/issues/0", "/issues/-1", "/issues/abc"])
def test_t14_invalid_path_id_is_422_for_both_routes(
    client: TestClient, path: str
) -> None:
    """D-15: некоректний id у шляху — 422, а не 404."""
    assert client.patch(path, json={"priority": "high"}).status_code == 422
    assert client.patch(f"{path}/status", json={"status": "CLOSED"}).status_code == 422


def test_t14_path_id_above_sqlite_limit_is_422(client: TestClient) -> None:
    too_big = 9223372036854775808
    assert client.patch(f"/issues/{too_big}", json={"priority": "high"}).status_code == 422
    assert (
        client.patch(f"/issues/{too_big}/status", json={"status": "CLOSED"}).status_code
        == 422
    )


def test_t14_query_parameters_are_rejected(client: TestClient) -> None:
    issue = create_issue(client)

    response = client.patch(f"/issues/{issue['id']}?foo=1", json={"priority": "high"})

    assert response.status_code == 422
    assert get_issue(client, issue["id"]) == issue


# --- закрита заявка (BR-02, D-04) ----------------------------------------


def test_closed_issue_cannot_be_edited(client: TestClient) -> None:
    """AC-03-04."""
    issue = closed_issue(client)

    response = client.patch(f"/issues/{issue['id']}", json={"title": "New title"})

    assert response.status_code == 409
    assert response.json() == {
        "detail": f"Issue {issue['id']} is CLOSED and cannot be edited"
    }
    assert get_issue(client, issue["id"]) == issue


def test_closed_issue_same_value_is_still_409(client: TestClient) -> None:
    """AC-03-06: BR-02 має пріоритет над «значення збігаються»."""
    issue = closed_issue(client, priority="medium")

    response = client.patch(f"/issues/{issue['id']}", json={"priority": "medium"})

    assert response.status_code == 409
    assert get_issue(client, issue["id"]) == issue


@pytest.mark.parametrize("assignee_id", [1, None])
def test_closed_issue_assignee_cannot_change(
    client: TestClient, assignee_id: int | None
) -> None:
    """D-04: виконавець — теж основні дані закритої заявки."""
    issue = closed_issue(client)

    response = client.patch(f"/issues/{issue['id']}", json={"assignee_id": assignee_id})

    assert response.status_code == 409
    assert get_issue(client, issue["id"]) == issue


def test_closed_issue_invalid_body_is_422_not_409(client: TestClient) -> None:
    """D-01: форма запиту перевіряється раніше за стан."""
    issue = closed_issue(client)

    response = client.patch(f"/issues/{issue['id']}", json={"priority": "urgent"})

    assert response.status_code == 422
    assert get_issue(client, issue["id"]) == issue
