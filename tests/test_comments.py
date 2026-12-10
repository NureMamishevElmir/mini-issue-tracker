"""Зріз C: коментарі (T11, T12, AC-06-01 – AC-06-05; D-01, D-05, D-08, D-11, D-14, D-15)."""
from __future__ import annotations

import re

import pytest
from fastapi.testclient import TestClient

ISO_UTC = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")
MAX_ISSUE_ID = 9223372036854775807
JSON_HEADERS = {"Content-Type": "application/json"}


def _create_issue(client: TestClient, title: str = "Broken login") -> int:
    response = client.post("/issues", json={"title": title})
    assert response.status_code == 201
    return response.json()["id"]


def _url(issue_id: int | str) -> str:
    return f"/issues/{issue_id}/comments"


def _locs(response) -> list[list]:
    return [error["loc"] for error in response.json()["detail"]]


# --- T11 -------------------------------------------------------------------


def test_t11_valid_comment_created_and_listed(client: TestClient) -> None:
    issue_id = _create_issue(client)

    response = client.post(_url(issue_id), json={"author_id": 1, "text": "Reproduced on Chrome"})

    assert response.status_code == 201
    created = response.json()
    assert client.get(_url(issue_id)).json() == [created]


@pytest.mark.parametrize("text", ["", "   ", "\t\n", "\u00a0"])
def test_t11_empty_text_is_422(client: TestClient, text: str) -> None:
    issue_id = _create_issue(client)

    response = client.post(_url(issue_id), json={"author_id": 1, "text": text})

    assert response.status_code == 422
    assert ["body", "text"] in _locs(response)
    assert response.json()["detail"][0]["type"] == "string_too_short"
    assert client.get(_url(issue_id)).json() == []


# --- T12 -------------------------------------------------------------------


def test_t12_unknown_issue_is_404(client: TestClient) -> None:
    post = client.post(_url(999), json={"author_id": 1, "text": "hello"})
    get = client.get(_url(999))

    assert post.status_code == 404
    assert post.json() == {"detail": "Issue 999 not found"}
    assert get.status_code == 404
    assert get.json() == {"detail": "Issue 999 not found"}


def test_t12_comment_on_closed_issue_allowed(client: TestClient) -> None:
    issue_id = _create_issue(client)
    closed = client.patch(f"/issues/{issue_id}/status", json={"status": "CLOSED"})
    assert closed.status_code == 200

    response = client.post(_url(issue_id), json={"author_id": 2, "text": "Post-mortem"})

    assert response.status_code == 201
    assert client.get(_url(issue_id)).json() == [response.json()]


# --- AC-06-01 – AC-06-05 -----------------------------------------------------


def test_ac_06_01_fields_and_order(client: TestClient) -> None:
    issue_id = _create_issue(client)
    first = client.post(_url(issue_id), json={"author_id": 2, "text": "First"})
    assert first.status_code == 201

    response = client.post(_url(issue_id), json={"author_id": 1, "text": "Reproduced on Chrome"})

    assert response.status_code == 201
    body = response.json()
    assert set(body) == {"id", "issue_id", "author_id", "text", "created_at"}
    assert body["issue_id"] == issue_id
    assert body["author_id"] == 1
    assert body["text"] == "Reproduced on Chrome"
    assert ISO_UTC.match(body["created_at"])
    listed = client.get(_url(issue_id)).json()
    assert listed[-1] == body
    assert [item["id"] for item in listed] == sorted(item["id"] for item in listed)
    assert len(listed) == 2


def test_ac_06_02_length_boundaries(client: TestClient) -> None:
    issue_id = _create_issue(client)

    blank = client.post(_url(issue_id), json={"author_id": 1, "text": "   "})
    max_len = client.post(_url(issue_id), json={"author_id": 1, "text": "a" * 1000})
    too_long = client.post(_url(issue_id), json={"author_id": 1, "text": "a" * 1001})

    assert blank.status_code == 422
    assert max_len.status_code == 201
    assert too_long.status_code == 422
    assert ["body", "text"] in _locs(too_long)
    assert len(client.get(_url(issue_id)).json()) == 1


def test_d11_length_counts_code_points_after_strip(client: TestClient) -> None:
    issue_id = _create_issue(client)

    ok = client.post(_url(issue_id), json={"author_id": 1, "text": " " + "я" * 1000 + " "})
    too_long = client.post(_url(issue_id), json={"author_id": 1, "text": "я" * 1001})

    assert ok.status_code == 201
    assert ok.json()["text"] == "я" * 1000
    assert too_long.status_code == 422


def test_d08_text_is_stored_trimmed(client: TestClient) -> None:
    issue_id = _create_issue(client)

    response = client.post(_url(issue_id), json={"author_id": 1, "text": "\u00a0 hi there \t\n"})

    assert response.status_code == 201
    assert response.json()["text"] == "hi there"
    assert client.get(_url(issue_id)).json()[0]["text"] == "hi there"


def test_ac_06_03_unknown_author_is_422(client: TestClient) -> None:
    issue_id = _create_issue(client)

    response = client.post(_url(issue_id), json={"author_id": 5, "text": "hello"})

    assert response.status_code == 422
    error = response.json()["detail"][0]
    assert error["loc"] == ["body", "author_id"]
    assert error["type"] == "value_error"
    assert client.get(_url(issue_id)).json() == []


@pytest.mark.parametrize("author_id", [0, 3, -1])
def test_ac_06_03_author_outside_directory_is_422(client: TestClient, author_id: int) -> None:
    issue_id = _create_issue(client)

    response = client.post(_url(issue_id), json={"author_id": author_id, "text": "hello"})

    assert response.status_code == 422
    assert ["body", "author_id"] in _locs(response)


def test_ac_06_03_422_wins_over_404(client: TestClient) -> None:
    """D-01: некоректне тіло для неіснуючої заявки → 422, а не 404."""
    response = client.post(_url(999), json={"author_id": 5, "text": "   "})

    assert response.status_code == 422
    assert ["body", "author_id"] in _locs(response)
    assert ["body", "text"] in _locs(response)


def test_ac_06_04_closed_issue_accepts_comment(client: TestClient) -> None:
    issue_id = _create_issue(client)
    client.patch(f"/issues/{issue_id}/status", json={"status": "IN_PROGRESS"})
    client.patch(f"/issues/{issue_id}/status", json={"status": "CLOSED"})

    response = client.post(_url(issue_id), json={"author_id": 1, "text": "Still discussing"})

    assert response.status_code == 201


@pytest.mark.parametrize("author_id", [True, 1.0, "1"])
def test_ac_06_05_strict_author_type(client: TestClient, author_id: object) -> None:
    issue_id = _create_issue(client)

    response = client.post(_url(issue_id), json={"author_id": author_id, "text": "x"})

    assert response.status_code == 422
    error = response.json()["detail"][0]
    assert error["loc"] == ["body", "author_id"]
    assert error["type"] == "int_type"
    assert client.get(_url(issue_id)).json() == []


# --- форма тіла (D-03, D-05, D-14) -----------------------------------------------


@pytest.mark.parametrize(
    ("body", "loc"),
    [
        ({}, ["body", "author_id"]),
        ({"text": "x"}, ["body", "author_id"]),
        ({"author_id": 1}, ["body", "text"]),
        ({"author_id": None, "text": "x"}, ["body", "author_id"]),
        ({"author_id": 1, "text": None}, ["body", "text"]),
        ({"author_id": 1, "text": 123}, ["body", "text"]),
        ({"author_id": 1, "text": "x", "issue_id": 5}, ["body", "issue_id"]),
    ],
)
def test_invalid_body_is_422_and_changes_nothing(
    client: TestClient, body: dict, loc: list[str]
) -> None:
    issue_id = _create_issue(client)

    response = client.post(_url(issue_id), json=body)

    assert response.status_code == 422
    assert loc in _locs(response)
    assert client.get(_url(issue_id)).json() == []


def test_text_of_wrong_type_has_string_type_error(client: TestClient) -> None:
    issue_id = _create_issue(client)

    response = client.post(_url(issue_id), json={"author_id": 1, "text": 123})

    assert response.json()["detail"][0]["type"] == "string_type"


@pytest.mark.parametrize(
    "raw",
    [
        '{"author_id": NaN, "text": "x"}',
        '{"author_id": Infinity, "text": "x"}',
        '{"author_id": 1, "text": NaN}',
        '{"author_id": 1, "text": -Infinity}',
    ],
)
def test_nan_and_infinity_in_body_are_422_not_500(client: TestClient, raw: str) -> None:
    issue_id = _create_issue(client)

    response = client.post(_url(issue_id), content=raw, headers=JSON_HEADERS)

    assert response.status_code == 422
    assert client.get(_url(issue_id)).json() == []


# --- {id} у шляху (D-15) -----------------------------------------------------


@pytest.mark.parametrize("bad_id", ["0", "-1", "abc", str(MAX_ISSUE_ID + 1)])
def test_invalid_path_id_is_422(client: TestClient, bad_id: str) -> None:
    post = client.post(_url(bad_id), json={"author_id": 1, "text": "hello"})
    get = client.get(_url(bad_id))

    for response in (post, get):
        assert response.status_code == 422
        assert response.json()["detail"][0]["loc"] == ["path", "id"]


def test_max_valid_path_id_is_404_not_500(client: TestClient) -> None:
    post = client.post(_url(MAX_ISSUE_ID), json={"author_id": 1, "text": "hello"})
    get = client.get(_url(MAX_ISSUE_ID))

    assert post.status_code == 404
    assert get.status_code == 404


# --- читання, порядок, query-параметри ------------------------------------------


def test_get_without_comments_is_empty_list(client: TestClient) -> None:
    issue_id = _create_issue(client)

    response = client.get(_url(issue_id))

    assert response.status_code == 200
    assert response.json() == []


def test_comments_are_per_issue_and_ordered_by_id(client: TestClient) -> None:
    first_issue = _create_issue(client, "First issue")
    second_issue = _create_issue(client, "Second issue")
    client.post(_url(first_issue), json={"author_id": 1, "text": "a1"})
    client.post(_url(second_issue), json={"author_id": 2, "text": "b1"})
    client.post(_url(first_issue), json={"author_id": 2, "text": "a2"})

    first = client.get(_url(first_issue)).json()
    second = client.get(_url(second_issue)).json()

    assert [item["text"] for item in first] == ["a1", "a2"]
    assert first[0]["id"] < first[1]["id"]
    assert all(item["issue_id"] == first_issue for item in first)
    assert [item["text"] for item in second] == ["b1"]


def test_unknown_query_param_is_422(client: TestClient) -> None:
    issue_id = _create_issue(client)

    post = client.post(
        _url(issue_id) + "?foo=1", json={"author_id": 1, "text": "hello"}
    )
    get = client.get(_url(issue_id) + "?foo=1")

    for response in (post, get):
        assert response.status_code == 422
        assert response.json()["detail"][0]["loc"] == ["query", "foo"]
    assert client.get(_url(issue_id)).json() == []
