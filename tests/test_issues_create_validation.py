"""Критерії POST /issues і GET /users, яких не покривали зрізи A–D:
AC-01-03, AC-01-04, AC-01-06, AC-05-01."""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient


def _has_loc(response, loc: list[str]) -> bool:
    return any(error["loc"] == loc for error in response.json()["detail"])


def _issue_count(client: TestClient) -> int:
    return len(client.get("/issues").json())


def test_ac_01_03_status_field_in_body_is_422(client: TestClient) -> None:
    response = client.post("/issues", json={"title": "abc", "status": "CLOSED"})

    assert response.status_code == 422
    assert _has_loc(response, ["body", "status"])
    assert _issue_count(client) == 0


@pytest.mark.parametrize("bad", ["urgent", "High", "", None, 1])
def test_ac_01_03_invalid_priority_is_422(client: TestClient, bad: object) -> None:
    response = client.post("/issues", json={"title": "abc", "priority": bad})

    assert response.status_code == 422, bad
    assert _has_loc(response, ["body", "priority"]), bad
    assert _issue_count(client) == 0


@pytest.mark.parametrize(
    ("description", "expected_status"),
    [("", 201), ("a" * 2000, 201), ("a" * 2001, 422)],
)
def test_ac_01_04_description_length_boundaries(
    client: TestClient, description: str, expected_status: int
) -> None:
    response = client.post("/issues", json={"title": "abc", "description": description})

    assert response.status_code == expected_status
    if expected_status == 201:
        assert response.json()["description"] == description
    else:
        assert _has_loc(response, ["body", "description"])
        assert _issue_count(client) == 0


@pytest.mark.parametrize("bad", [123, True, None, ["abc"], {"a": "abc"}])
def test_ac_01_06_non_string_title_is_422(client: TestClient, bad: object) -> None:
    response = client.post("/issues", json={"title": bad})

    assert response.status_code == 422, bad
    assert _has_loc(response, ["body", "title"]), bad
    assert _issue_count(client) == 0


def test_ac_05_01_users_directory_has_two_agents(client: TestClient) -> None:
    response = client.get("/users")

    assert response.status_code == 200
    assert response.json() == [
        {"id": 1, "name": "Agent A"},
        {"id": 2, "name": "Agent B"},
    ]
