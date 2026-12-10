"""Нестандартні значення JSON у тілі запиту дають 422, а не 500."""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

JSON = {"content-type": "application/json"}


@pytest.mark.parametrize("value", ["NaN", "Infinity", "-Infinity"])
@pytest.mark.parametrize(
    ("method", "path", "template"),
    [
        ("POST", "/issues", '{"title": %s}'),
        ("PATCH", "/issues/1", '{"assignee_id": %s}'),
        ("PATCH", "/issues/1/status", '{"status": %s}'),
    ],
)
def test_non_finite_number_in_body_is_422(
    client: TestClient, method: str, path: str, template: str, value: str
) -> None:
    client.post("/issues", json={"title": "abc"})

    response = client.request(method, path, content=template % value, headers=JSON)

    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"][0] == "body"
