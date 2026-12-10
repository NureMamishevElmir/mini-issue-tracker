"""Зріз A: створення й читання заявок (T01, T02, T03)."""
from __future__ import annotations

import re

import pytest
from fastapi.testclient import TestClient

ISO_UTC = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")


def _has_loc(response, loc: list[str]) -> bool:
    return any(error["loc"] == loc for error in response.json()["detail"])


def test_t01_create_with_minimal_body(client: TestClient) -> None:
    response = client.post("/issues", json={"title": "Login fails"})

    assert response.status_code == 201
    body = response.json()
    assert body["id"] == 1
    assert body["title"] == "Login fails"
    assert body["status"] == "OPEN"
    assert body["priority"] == "medium"
    assert body["description"] == ""
    assert body["assignee_id"] is None
    assert ISO_UTC.match(body["created_at"])
    assert set(body) == {
        "id", "title", "description", "status", "priority", "assignee_id", "created_at",
    }


@pytest.mark.parametrize(
    ("title", "expected_status"),
    [
        ("ab", 422),
        ("abc", 201),
        ("a" * 120, 201),
        ("a" * 121, 422),
        ("   ab   ", 422),  # після обрізання 2 символи
        ("  abc  ", 201),  # після обрізання 3 символи
        ("   ", 422),
        ("Баг", 201),  # D-11: кирилиця рахується як один символ
        ("б" * 121, 422),
    ],
)
def test_t02_title_length_after_trim(
    client: TestClient, title: str, expected_status: int
) -> None:
    response = client.post("/issues", json={"title": title})

    assert response.status_code == expected_status
    if expected_status == 201:
        assert response.json()["title"] == title.strip()
    else:
        assert _has_loc(response, ["body", "title"])

    # Помилковий запит не створює заявку (NFR-06).
    expected_count = 1 if expected_status == 201 else 0
    assert len(client.get("/issues").json()) == expected_count


def test_t03_list_and_details_match_created(client: TestClient) -> None:
    created = [
        client.post("/issues", json={"title": f"Issue {n}"}).json() for n in (1, 2, 3)
    ]

    listing = client.get("/issues")
    assert listing.status_code == 200
    assert [issue["id"] for issue in listing.json()] == [1, 2, 3]
    assert listing.json() == created

    for issue in created:
        detail = client.get(f"/issues/{issue['id']}")
        assert detail.status_code == 200
        assert detail.json() == issue


def test_t03_empty_list(client: TestClient) -> None:
    response = client.get("/issues")

    assert response.status_code == 200
    assert response.json() == []


def test_t03_unknown_id_returns_404(client: TestClient) -> None:
    response = client.get("/issues/999")

    assert response.status_code == 404
    assert response.json() == {"detail": "Issue 999 not found"}


def test_t03_id_boundaries(client: TestClient) -> None:
    max_id = client.get("/issues/9223372036854775807")
    assert max_id.status_code == 404

    too_big = client.get("/issues/9223372036854775808")
    assert too_big.status_code == 422
    assert _has_loc(too_big, ["path", "id"])

    for bad in ("0", "-1", "abc"):
        response = client.get(f"/issues/{bad}")
        assert response.status_code == 422, bad
        assert _has_loc(response, ["path", "id"]), bad


def test_t03_unknown_query_param_still_422(client: TestClient) -> None:
    # Після зрізу D параметр status дозволений (фільтр), тому невідомість
    # перевіряємо на foo (D-13, AC-02-07). Фільтри покриває test_issues_filters.py.
    response = client.get("/issues", params={"foo": "1"})

    assert response.status_code == 422
    assert _has_loc(response, ["query", "foo"])


@pytest.mark.parametrize("bad", ["1.0", "+1", "1_0", "%201", "01x", "1e0"])
def test_t03_non_decimal_id_in_path_returns_422(client: TestClient, bad: str) -> None:
    client.post("/issues", json={"title": "abc"})

    response = client.get(f"/issues/{bad}")

    assert response.status_code == 422, bad
    assert _has_loc(response, ["path", "id"]), bad
