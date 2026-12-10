"""T13: заявка переживає повторний запуск застосунку з тим самим файлом БД."""
from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from app.main import create_app

ISSUE_PAYLOAD = {
    "title": "Заявка для перевірки збереження",
    "description": "Має пережити повторний запуск застосунку",
}


def test_t13_issue_persists_after_app_restart(db_path: Path) -> None:
    """Повторний запуск застосунку з тим самим файлом БД зберігає створену заявку."""
    # Перший запуск: створюємо заявку.
    with TestClient(create_app(db_path)) as first_client:
        created_response = first_client.post("/issues", json=ISSUE_PAYLOAD)
        assert created_response.status_code in (200, 201), created_response.text
        created = created_response.json()
        assert created["id"] == 1

        users_before = first_client.get("/users")
        assert users_before.status_code == 200
        assert len(users_before.json()) == 2

    # Другий запуск: новий екземпляр застосунку з тим самим файлом БД.
    with TestClient(create_app(db_path)) as second_client:
        issue_response = second_client.get("/issues/1")
        assert issue_response.status_code == 200
        assert issue_response.json() == created

        users_after = second_client.get("/users")
        assert users_after.status_code == 200
        assert len(users_after.json()) == 2
        assert users_after.json() == users_before.json()
