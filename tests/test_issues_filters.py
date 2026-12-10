"""Зріз D: фільтри status і priority в GET /issues (T04, T05, T06)."""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient


def _has_loc(response, loc: list[str]) -> bool:
    return any(error["loc"] == loc for error in response.json()["detail"])


def _ids(response) -> list[int]:
    return [issue["id"] for issue in response.json()]


def _seed(client: TestClient) -> None:
    """#1 OPEN/high, #2 OPEN/low, #3 CLOSED/high (дані з AC-02-02, AC-02-06)."""
    for title, priority in (
        ("Issue one", "high"),
        ("Issue two", "low"),
        ("Issue three", "high"),
    ):
        created = client.post("/issues", json={"title": title, "priority": priority})
        assert created.status_code == 201
    closed = client.patch("/issues/3/status", json={"status": "CLOSED"})
    assert closed.status_code == 200


def test_list_without_filters_keeps_id_order(client: TestClient) -> None:
    _seed(client)

    response = client.get("/issues")

    assert response.status_code == 200
    assert _ids(response) == [1, 2, 3]


def test_t04_status_filter_alone(client: TestClient) -> None:
    _seed(client)
    everything = {issue["id"]: issue for issue in client.get("/issues").json()}

    opened = client.get("/issues", params={"status": "OPEN"})
    assert opened.status_code == 200
    assert _ids(opened) == [1, 2]
    assert opened.json() == [everything[1], everything[2]]

    closed = client.get("/issues", params={"status": "CLOSED"})
    assert closed.status_code == 200
    assert _ids(closed) == [3]


def test_t04_status_filter_without_matches_returns_empty_list(
    client: TestClient,
) -> None:
    _seed(client)

    response = client.get("/issues", params={"status": "IN_PROGRESS"})

    assert response.status_code == 200
    assert response.json() == []


def test_t04_filter_on_empty_database_returns_empty_list(client: TestClient) -> None:
    response = client.get("/issues", params={"status": "OPEN"})

    assert response.status_code == 200
    assert response.json() == []


@pytest.mark.parametrize("bad", ["open", "Open", "DONE", "IN-PROGRESS", ""])
def test_t04_invalid_status_value_returns_422(client: TestClient, bad: str) -> None:
    _seed(client)

    response = client.get("/issues", params={"status": bad})

    assert response.status_code == 422, bad
    assert _has_loc(response, ["query", "status"]), bad


def test_t05_priority_filter_alone(client: TestClient) -> None:
    _seed(client)

    high = client.get("/issues", params={"priority": "high"})
    assert high.status_code == 200
    assert _ids(high) == [1, 3]

    low = client.get("/issues", params={"priority": "low"})
    assert low.status_code == 200
    assert _ids(low) == [2]

    # Жодна заявка не має priority=medium: це не помилка, а порожній результат.
    medium = client.get("/issues", params={"priority": "medium"})
    assert medium.status_code == 200
    assert medium.json() == []


@pytest.mark.parametrize("bad", ["urgent", "High", "HIGH", ""])
def test_t05_invalid_priority_value_returns_422(client: TestClient, bad: str) -> None:
    _seed(client)

    response = client.get("/issues", params={"priority": bad})

    assert response.status_code == 422, bad
    assert _has_loc(response, ["query", "priority"]), bad


def test_t06_both_filters_return_intersection(client: TestClient) -> None:
    _seed(client)

    open_high = client.get("/issues", params={"status": "OPEN", "priority": "high"})
    assert open_high.status_code == 200
    assert _ids(open_high) == [1]

    open_low = client.get("/issues", params={"status": "OPEN", "priority": "low"})
    assert _ids(open_low) == [2]


def test_t06_both_filters_are_and_not_or(client: TestClient) -> None:
    _seed(client)

    # За OR тут було б [2, 3]; перетин порожній.
    response = client.get("/issues", params={"status": "CLOSED", "priority": "low"})

    assert response.status_code == 200
    assert response.json() == []


def test_t06_invalid_filter_with_valid_one_returns_422(client: TestClient) -> None:
    _seed(client)

    response = client.get("/issues", params={"status": "OPEN", "priority": "urgent"})

    assert response.status_code == 422
    assert _has_loc(response, ["query", "priority"])


@pytest.mark.parametrize(
    "params",
    [
        {"foo": "1"},
        {"Status": "OPEN"},
        {"status": "OPEN", "foo": "1"},
    ],
)
def test_unknown_query_param_returns_422(
    client: TestClient, params: dict[str, str]
) -> None:
    _seed(client)

    response = client.get("/issues", params=params)

    assert response.status_code == 422
    unknown = next(name for name in params if name not in ("status", "priority"))
    assert _has_loc(response, ["query", unknown])


@pytest.mark.parametrize(
    ("params", "name"),
    [
        ([("status", "OPEN"), ("status", "CLOSED")], "status"),
        ([("priority", "low"), ("priority", "high")], "priority"),
    ],
)
def test_repeated_query_param_returns_422(
    client: TestClient, params: list[tuple[str, str]], name: str
) -> None:
    _seed(client)

    response = client.get("/issues", params=params)

    assert response.status_code == 422
    assert _has_loc(response, ["query", name])


def test_filters_do_not_change_data(client: TestClient) -> None:
    _seed(client)
    before = client.get("/issues").json()

    client.get("/issues", params={"status": "open"})
    client.get("/issues", params={"status": "OPEN", "priority": "high"})

    assert client.get("/issues").json() == before
