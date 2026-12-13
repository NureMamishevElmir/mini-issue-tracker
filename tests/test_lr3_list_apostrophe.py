"""Власний сценарій ЛР3 (Ус): назви зі спецсимволами в списку задач."""
from __future__ import annotations

from fastapi.testclient import TestClient


def test_list_returns_titles_with_apostrophe_exactly(client: TestClient) -> None:
    titles = ["Save button", "O'Brien"]
    created_ids = []
    for title in titles:
        response = client.post("/issues", json={"title": title})
        assert response.status_code == 201
        created_ids.append(response.json()["id"])

    response = client.get("/issues")

    assert response.status_code == 200
    items = response.json()
    assert [item["id"] for item in items] == created_ids
    assert [item["title"] for item in items] == titles
