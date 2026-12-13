"""Власний сценарій ЛР3 (Козир): спецсимволи в тексті коментаря."""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient


@pytest.mark.parametrize(
    "text",
    ["O'Brien confirmed it", 'Steps: click "Save"', "a; DROP TABLE comments; --"],
    ids=["apostrophe", "double_quotes", "sql_like_text"],
)
def test_comment_text_with_special_characters_is_stored_exactly(
    client: TestClient, text: str
) -> None:
    issue_id = client.post("/issues", json={"title": "Save button"}).json()["id"]

    response = client.post(
        f"/issues/{issue_id}/comments", json={"author_id": 1, "text": text}
    )

    assert response.status_code == 201
    assert response.json()["text"] == text
    listed = client.get(f"/issues/{issue_id}/comments").json()
    assert [comment["text"] for comment in listed] == [text]
