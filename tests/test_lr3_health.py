"""Власний сценарій ЛР3 (Дроздов): GET /health."""
from __future__ import annotations

from fastapi.testclient import TestClient


def test_health_returns_ok(client: TestClient) -> None:
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_health_rejects_query_parameters(client: TestClient) -> None:
    response = client.get("/health", params={"foo": "1"})

    assert response.status_code == 422
