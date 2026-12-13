"""Власний сценарій ЛР3 (Ельмір): зміна статусу не чіпає інші поля."""
from __future__ import annotations

from fastapi.testclient import TestClient


def test_status_change_keeps_all_other_fields(client: TestClient) -> None:
    created = client.post(
        "/issues",
        json={"title": "Save button", "description": "Крок 1", "priority": "high"},
    ).json()
    issue_id = created["id"]
    assert client.patch(f"/issues/{issue_id}", json={"assignee_id": 1}).status_code == 200
    before = client.get(f"/issues/{issue_id}").json()
    assert before["assignee_id"] == 1
    assert before["priority"] == "high"

    response = client.patch(f"/issues/{issue_id}/status", json={"status": "IN_PROGRESS"})

    assert response.status_code == 200
    expected = before | {"status": "IN_PROGRESS"}
    assert response.json() == expected
    assert client.get(f"/issues/{issue_id}").json() == expected
