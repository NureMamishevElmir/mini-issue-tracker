# Mini Issue Tracker

Навчальний проєкт з дисципліни «Штучний інтелект у програмній інженерії» (ХНУРЕ, 2026–2027 н. р.).
Невеликий локальний REST-сервіс для обліку проблем програмного продукту: заявки, статуси, пріоритети,
виконавці та коментарі. Один репозиторій використовується для всіх чотирьох лабораторних робіт.

**Бригада ПЗПІ-23-6:** Ус Владислав, Козир Дмитро, Мамішев Ельмір, Дроздов Антон.

## Лабораторні роботи

| ЛР | Тема | Стан | Тег |
|----|------|------|-----|
| ЛР1 | Вимоги та проєктування з AI-асистентом | виконано | `lab01-spec` |
| ЛР2 | Реалізація функціональності з AI-асистентом | виконано | `lab02-implemented` |
| ЛР3 | Тестування | виконано | `lab03-verified` |
| ЛР4 | AI-рекомендація категорії та пріоритету (FR-08) | заплановано | — |

## Артефакти ЛР1

| Файл | Зміст |
|------|-------|
| [docs/requirements.md](docs/requirements.md) | FR, NFR, журнал уточнень, user stories і критерії приймання, контракт даних, бізнес-правила. **Єдине джерело істини** для даних і правил. |
| [docs/architecture.md](docs/architecture.md) | Модель сутностей, схема компонентів, ADR-01 і ADR-02 |
| [docs/api-contract.md](docs/api-contract.md) | 9 маршрутів REST API: поля, коди, приклади |
| [docs/traceability.csv](docs/traceability.csv) | FR → US/AC → компонент/API → зріз → тест (у ЛР2 замість майбутніх тестів вказано реальні) |
| [docs/ai-log.md](docs/ai-log.md) | Журнал взаємодій з AI-асистентом |
| [docs/review-log.md](docs/review-log.md) | Журнал перехресної перевірки та виправлень |
| [docs/lab-01.md](docs/lab-01.md) | Короткий звіт ЛР1 |

## Артефакти ЛР2

| Файл або папка | Зміст |
|----------------|-------|
| `app/` | Застосунок: `api/` (маршрути), `services/` (правила), `repository.py`, `db.py`, `schemas.py`, `filters.py` |
| `tests/` | Тести за зрізами A–D, T13 і граничні випадки JSON |
| `.agents/skills/tracker-slice/` | Skill для AI-асистента (v0 → v1, теги `lab02-skill-v0`, `lab02-ai-draft`) |
| [docs/lab-02.md](docs/lab-02.md) | Звіт ЛР2 |
| [docs/experiment-lr2.csv](docs/experiment-lr2.csv) | Мікроексперимент: функція без AI і з AI |
| [docs/ai-log.md](docs/ai-log.md) | Журнал AI, продовжений записами ЛР2 |
| `requirements-lock.txt` | Зафіксовані версії залежностей |

## Технології

Python 3.14.3 (інші версії не перевірялися), FastAPI, SQLite, pytest, ruff. Запуск — лише локальний, із синтетичними даними.
Автентифікації немає: два тестові користувачі (Agent A, Agent B) — це довідник, а не система ідентифікації.

## Чиста установка (Windows, PowerShell)

```
git clone https://github.com/NureMamishevElmir/mini-issue-tracker.git
cd mini-issue-tracker
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements-lock.txt
```

Активувати середовище не потрібно: команди нижче викликають `.venv\Scripts\python.exe` напряму. На Linux і macOS замініть шлях на `.venv/bin/python`.

## Запуск

```
.venv\Scripts\python.exe -m uvicorn app.main:create_app --factory
```

Сервер слухає `http://127.0.0.1:8000`, інтерактивна документація на `/docs`. База за замовчуванням лежить у `data/app.db` (створюється автоматично). Інший шлях задає змінна середовища `DATABASE_PATH`.

## Тести й перевірка стилю

```
.venv\Scripts\python.exe -m pytest -q
.venv\Scripts\python.exe -m ruff check app tests --select E4,E7,E9,F,I
```

Тести працюють з тимчасовою базою (`tmp_path`) і не чіпають `data/app.db`. Pytest виводить одне попередження Starlette про `httpx`: нових залежностей не додавалося.

## Приклад API

Створити заявку:

```
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/issues -ContentType "application/json" -Body '{"title":"Login fails","priority":"high"}'
```

Відповідь (201):

```json
{
  "id": 1,
  "title": "Login fails",
  "description": "",
  "status": "OPEN",
  "priority": "high",
  "assignee_id": null,
  "created_at": "2026-12-10T20:00:00Z"
}
```

Відфільтрувати відкриті заявки з високим пріоритетом:

```
Invoke-RestMethod "http://127.0.0.1:8000/issues?status=OPEN&priority=high"
```

Невідомий або повторений query-параметр і недопустиме значення фільтра дають 422. Усі 9 маршрутів описано в [docs/api-contract.md](docs/api-contract.md).

## Використання AI

Частину артефактів підготовлено з AI-асистентом (Claude, Anthropic). Кожну взаємодію, прийняті й
відхилені пропозиції та спосіб перевірки зафіксовано в [docs/ai-log.md](docs/ai-log.md).

## Артефакти ЛР3

| Файл | Зміст |
|------|-------|
| [docs/lab-03.md](docs/lab-03.md) | Звіт ЛР3: схема експерименту, метрики, картки дефектів, безпека, внесок |
| [reports/lr3/](reports/lr3/) | Журнали прогонів, матриця T0/T1, покриття, звіти Bandit, докази виправлень, реєстр тверджень |
