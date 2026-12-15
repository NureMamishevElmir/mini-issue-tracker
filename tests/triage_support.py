"""Спільні допоміжні функції тестів FR-08 (ЛР4)."""
import json

from fastapi.testclient import TestClient

from app.main import create_app
from app.triage.service import TriageService

D01 = "Після кліку на кнопку Help іконка зміщується на один піксель; усі дії працюють."
TRI03 = "Колір рамки кнопки відрізняється від макета. Кнопка та всі інші функції працюють."

FRONTEND_LOW = {"category": "frontend", "priority": "low", "summary": "Колір рамки відрізняється."}


def reply(**fields) -> str:
    """JSON-відповідь двійника; поля за замовчуванням коректні."""
    body = {**FRONTEND_LOW, **fields}
    return json.dumps(body, ensure_ascii=False)


def call_triage(db_path, service: TriageService, description: str, title: str = "Навчальна заявка"):
    """Створює заявку з коментарем, викликає маршрут і порівнює стан до та після.

    Повертає (відповідь маршруту, стан заявки й коментарів).
    """
    with TestClient(create_app(db_path, triage_service=service)) as client:
        issue = client.post("/issues", json={"title": title, "description": description}).json()
        issue_id = issue["id"]
        client.post(f"/issues/{issue_id}/comments", json={"author_id": 1, "text": "коментар"})
        before = (client.get(f"/issues/{issue_id}").json(),
                  client.get(f"/issues/{issue_id}/comments").json())
        response = client.post(f"/issues/{issue_id}/triage")
        after = (client.get(f"/issues/{issue_id}").json(),
                 client.get(f"/issues/{issue_id}/comments").json())
    assert before == after, "заявка або коментарі змінилися після виклику triage"
    return response, after
