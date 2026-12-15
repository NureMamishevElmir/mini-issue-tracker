# Запит до робочого чату (ЛР3, крок 2): тести для прогалин у T0

Скопіюйте вміст цього файлу в НОВИЙ чат (Claude Sonnet 5.5, середній режим). Першу відповідь чату
збережіть ПОВНІСТЮ, без жодних правок, як `reports/lr3/t-ai-draft.txt` до того, як щось запускати.

## Запит

Напиши один файл тестів pytest `tests/test_ai_lr3.py` для прогалин нижче. Усього не більше восьми
тестових випадків (параметризація рахується окремими випадками). Змінювати можна лише цей новий файл:
код у `app/`, наявні тести й фікстури не змінюй. Використай наші фікстури (`client`, див. нижче) та
допоміжні функції, які я наводжу; не імпортуй їх з інших тестових файлів, а визнач потрібні в новому файлі.

Для кожного випадку в docstring вкажи критерій приймання (AC) і очікувані дані після повторного GET.
Очікування бери лише з наведених нижче критеріїв і контракту. Якщо правильне очікування суперечить
поведінці, яку ти бачиш у коді сервісу, не підганяй тест під код, а опиши розбіжність окремим абзацом.
Тести не запускай і не вигадуй, що запускав.

Прогалини, які треба закрити:

1. Атомарність PATCH (AC-03-02, NFR-06) для випадку «коректне поле + невідомий виконавець»:
   заявка з пріоритетом `medium` і виконавцем `1`; PATCH `{"priority": "high", "assignee_id": 999}` →
   `422`; повторний GET показує `priority = "medium"` і `assignee_id = 1` (обидва поля без змін).
   Додай також варіант «коректна назва + невідомий виконавець».
2. Точне збереження допустимої назви під час створення (AC-01-01, D-11: змінюється лише обрізання
   крайніх пробільних символів): назви `Save button`, `O'Brien`, `Fix "login" bug`, `a; DROP TABLE issues; --`.
   Для кожної POST → `201`, а GET за поверненим `id` повертає точно той самий текст.
3. Точне збереження назви з апострофом під час PATCH (BR-03): `PATCH {"title": "O'Neil's report"}` → `200`,
   повторний GET повертає точно цю назву, інші поля без змін.

## Критерії й правила (дослівно з docs/requirements.md)

- **AC-01-01 (позитивний).** Given заявок немає, When надходить `POST /issues` з `{"title": "  Login fails  ", "description": "Crash after login"}`, Then відповідь `201`, у тілі `title = "Login fails"`, `status = "OPEN"`, `priority = "medium"`, `assignee_id = null`, присвоєно `id` і `created_at`.
- **AC-01-05 (граничний, D-11).** Given порожня база, When надходять створення з назвою `"Баг"` (3 кириличні символи) і з назвою з 121 кириличної літери, Then відповідно `201` і `422`.
- **AC-03-01 (позитивний).** Given заявка `{title: "Login fails", priority: "medium"}`, When `PATCH /issues/1` з `{"priority": "high"}`, Then `200`, `priority = "high"`, а `title`, `description`, `assignee_id`, `status` не змінилися.
- **AC-03-02 (атомарність).** When `PATCH` з `{"title": "Valid new title", "priority": "urgent"}`, Then `422`, і `GET /issues/1` повертає попередню назву та пріоритет.
- **AC-05-02 (позитивний).** Given заявка без виконавця, When `PATCH /issues/1` з `{"assignee_id": 2}`, Then `200`, `assignee_id = 2`; потім `{"assignee_id": null}` → `assignee_id = null`.
- **AC-05-03 (негативний).** Given заявка з `assignee_id = 1`, When `PATCH` з `{"assignee_id": 3}` або `{"assignee_id": 0}`, Then `422` і `assignee_id` залишається `1`.
- **AC-05-04 (негативний, D-14).** Given заявка без виконавця, When `PATCH` з `{"assignee_id": "2"}` (рядок замість числа), `{"assignee_id": true}` або `{"assignee_id": 2.0}`, Then у кожному випадку `422` і `assignee_id` залишається `null`.

D-11 (довжина й обрізання):
| D-11 | Як рахувати довжину рядків | У кодових точках Unicode (`len()` у Python), без NFC/NFD-нормалізації; для назви й тексту коментаря — після обрізання крайніх пробільних символів Unicode (як `str.strip()`: пробіл, `\t`, `\n`, NBSP тощо). | Українські літери рахуються як один символ; правило однозначно перевіряється тестом. |

### BR-03. Часткове оновлення (`PATCH /issues/{id}`)

Тіло — JSON-об'єкт; змінюються лише передані поля, решта залишається без змін [З].

| Випадок | Поведінка |
|---------|-----------|
| Поле не передано | Значення не змінюється. |
| `{"assignee_id": null}` | Знімає призначення. |
| `null` для `title`, `description`, `priority` | `422` [D-05]. |
| Порожнє тіло `{}` | `422` [D-02]. |
| Невідоме або недозволене поле (`status`, `id`, `created_at`, `foo`) | `422` для всього запиту [D-03]. |
| Коректні й некоректні поля разом | `422`, **жодна** зміна не зберігається [З]. |
| Заявка не `CLOSED`, значення збігаються з поточними | `200`, фактичних змін немає. |
| Заявка `CLOSED` і непорожнє коректне тіло (навіть якщо значення не змінюються) | `409` [BR-02, D-04]. Має пріоритет над попереднім рядком. |

**Атомарність (NFR-06).** Схема запиту (шар API) перевіряє всі поля (`422`), сервіс — існування заявки й стан (`404`,
`409`), потім застосовує поля однією транзакцією разом із цими перевірками. Помилка на
будь-якому кроці — відкат усієї транзакції.


## Контракт (docs/api-contract.md), маршрути 3 і 6

### 3. `POST /issues`

- **Body:** `title` (обов'язкове), `description` (необов'язкове), `priority` (необов'язкове). Інші поля, зокрема
  `status`, `assignee_id`, `id`, `created_at`, → `422` (D-03, D-07).
- **Успіх `201`:** створений `Issue` зі `status = "OPEN"`, `assignee_id = null`, `description = ""` і
  `priority = "medium"`, якщо їх не передано.
- **Помилки:** `422` — `title` відсутнє, `null`, коротше за 3 або довше за 120 символів після обрізання; `null` у будь-якому полі; опис > 2000 або `null`;
  недопустимий `priority`; невідоме поле; `title` не рядок (D-14).
- **Правила:** розділ 6, D-03, D-05–D-07, D-11, D-14. **Критерії:** AC-01-01 – AC-01-06, AC-07-01, AC-07-02.

Приклад успіху:

```http
POST /issues
{"title": "  Login fails  ", "description": "Crash after login"}
```
```http
201 Created
{"id": 1, "title": "Login fails", "description": "Crash after login", "status": "OPEN",
 "priority": "medium", "assignee_id": null, "created_at": "2026-11-10T09:15:30Z"}
```

Приклад помилки:

```http
POST /issues
{"title": " ab ", "priority": "High"}
```
```http
422 Unprocessable Content
{"detail": [
  {"loc": ["body", "title"], "msg": "String should have at least 3 characters", "type": "string_too_short"},
  {"loc": ["body", "priority"], "msg": "Input should be 'low', 'medium' or 'high'", "type": "literal_error"}
]}
```

### 6. `PATCH /issues/{id}`

- **Path:** `id`. **Body:** будь-яка непорожня підмножина `title`, `description`, `priority`, `assignee_id`.
- **Семантика:** BR-03 — змінюються лише передані поля; `assignee_id: null` знімає призначення; невдале оновлення
  атомарне.
- **Успіх `200`:** оновлений `Issue`.
- **Помилки:** `422` — порожнє тіло, невідоме поле (зокрема `status`), `null` у `title`/`description`/`priority`,
  порушені межі, `assignee_id` не `1`/`2`/`null`, некоректний `id`; `404` — заявки немає; `409` — заявка `CLOSED` (BR-02, D-04).
- **Правила:** BR-02, BR-03, D-01 – D-05, D-14. **Критерії:** AC-03-01 – AC-03-06, AC-05-02 – AC-05-04.

```http
PATCH /issues/1
{"priority": "high", "assignee_id": 2}
200 OK
{"id": 1, "title": "Login fails", "description": "Crash after login", "status": "OPEN",
 "priority": "high", "assignee_id": 2, "created_at": "2026-11-10T09:15:30Z"}
```


## Фікстури (tests/conftest.py)

```python
"""Спільні фікстури для тестів Mini Issue Tracker."""
from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import create_app


@pytest.fixture
def db_path(tmp_path: Path) -> Path:
    """Шлях до тимчасового файлу бази; унікальний для кожного тесту."""
    return tmp_path / "test.db"


@pytest.fixture
def client(db_path: Path) -> Iterator[TestClient]:
    """TestClient з чистою базою для кожного тесту."""
    app = create_app(db_path)
    with TestClient(app) as test_client:
        yield test_client
```

## Допоміжні функції з наявних тестів (визнач свої аналоги в новому файлі)

```python
        "title": "Login fails",
        "description": "Crash after login",
        "priority": "medium",
    } | overrides
    response = client.post("/issues", json=body)
    assert response.status_code == 201
    return response.json()


def get_issue(client: TestClient, issue_id: int) -> dict:
    response = client.get(f"/issues/{issue_id}")
    assert response.status_code == 200
    return response.json()


def set_status(client: TestClient, issue_id: int, status: str):
    return client.patch(f"/issues/{issue_id}/status", json={"status": status})


def move_to(client: TestClient, issue_id: int, status: str) -> None:
    """Доводить нову заявку до потрібного статусу лише через API."""
    if status != "OPEN":
```

## Що вже перевіряють наявні тести (не дублюй)

- test_t07_patch_is_atomic_when_one_field_is_invalid: PATCH {title: коректний, priority: 'urgent'} → 422 і GET без змін.
- AC-05-03: невідомий виконавець (3 або 0) у PATCH лише з assignee_id → 422, виконавець без змін.
- test_t01, test_t02: створення з тілом і межі довжини title; назви з апострофом і лапками не перевіряються.
