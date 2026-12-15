# Запит для робочого чату: виправлення M1 (ЛР3, кроки 7–8)

Застосуй tracker-slice v1 (тег lab02-implemented) до зрізу B. Працюй у режимі чату: нижче передано SKILL.md, опис зрізу B, фрагмент контракту, невдалий тест T10 з виводом, фрагмент реалізації та мою гіпотезу. Доступу до репозиторію немає, тому diff дай як текст. Я сам застосую патч, запущу pytest і Ruff та збережу вивід.

T10 очікує 409 і статус CLOSED після повторного GET. Нижче фактичний результат на дефектній копії M1 і моя гіпотеза. Зістав причину з контрактом і запропонуй мінімальну зміну в реалізації. Змінювати дозволено лише реалізацію у файлах зрізу B. Тести й їхні очікування не змінюй: вони зафіксовані до патча.

## Моя гіпотеза (студента)

- Симптом: PATCH /issues/{id}/status з {"status": "OPEN"} на заявці CLOSED повертає 200, і статус стає OPEN; тест T10 очікує 409 і статус CLOSED.
- Порушений критерій: AC-04-02 і таблиця BR-01 (із CLOSED дозволено лише повтор CLOSED).
- Ймовірна причина: у таблиці переходів у app/services/issue_service.py (рядок 22) для CLOSED дозволено зайвий перехід в OPEN.

## Skill: .agents/skills/tracker-slice/SKILL.md (версія v1)

---
name: tracker-slice
description: Реалізує один вертикальний зріз Mini Issue Tracker (заявки, статуси та PATCH, коментарі, фільтри) як мінімальний diff за docs/api-contract.md і docs/requirements.md. Використовуй, коли треба додати або виправити маршрут API, схему запиту, правило сервісу чи їхні тести в цьому репозиторії. Не використовуй для README, налаштування середовища й залежностей, редагування документів ЛР1 та загальних питань про Python чи HTTP.
---

# Реалізація одного зрізу Mini Issue Tracker

Специфікація ЛР1 у docs/ — єдине джерело правил (docs/requirements.md). Не змінюй її, щоб спростити патч.
Шляхи docs/, app/, tests/ — від кореня репозиторію; references/ — від теки цього Skill.

## Розподіл відповідальності (docs/architecture.md, розділ 2)

- app/schemas.py — перевірка форми запиту (типи, межі, зайві поля) → 422;
- app/services/issue_service.py — бізнес-правила: переходи, CLOSED, PATCH, фільтри, порядок;
- app/repository.py, app/db.py — SQL, транзакції, схема;
- app/api/ — маршрути: результат сервісу → HTTP-код (404, 409).

Розміщуй кожну зміну в шарі, якому вона належить.

## Процедура

1. Визнач зріз (A–D) за запитом. Якщо запит охоплює кілька зрізів, запропонуй
   розділити роботу й почни з одного.
2. Знайди зріз у references/slices.md і прочитай лише зазначені там розділи docs/.
   Для технічних пасток FastAPI прочитай у docs/architecture.md абзац
   «Що потрібно запрограмувати явно».
3. Перелічи перевірки: критерії приймання AC-xx-yy та сценарії T-xx, яких стосується зміна.
   Для кожного маршруту з тілом запиту додай тест із `NaN` і `Infinity` у JSON:
   без обробника в app/api/errors.py FastAPI повертає 500 замість 422.
4. Дай план із 3–5 пунктів і дочекайся підтвердження.
5. Внеси мінімальну зміну лише в дозволених для зрізу файлах, разом із тестами
   для сценаріїв із кроку 3.
6. Перед запуском перевір свій diff: якщо він працює з файлами поза tmp_path,
   з мережею, запускає процеси або видаляє дані — зупинись і дочекайся підтвердження.
7. Запусти перевірки з кореня репозиторію:
   python -m pytest -q
   python -m ruff check app tests --select E4,E7,E9,F,I
   Якщо щось падає — виправ код і запусти знову. Після двох невдалих спроб
   зупинись і опиши ймовірну причину: далі діагностує людина.
8. Наведи фактичний підсумок перевірок і окремо — що не зроблено або потребує
   рішення людини.

## Заборони

- Не змінюй маршрути, поля, коди відповідей і порядок перевірок 422 → 404 → 409
  (docs/api-contract.md, docs/requirements.md D-01).
- Не додавай і не оновлюй залежності; не змінюй налаштування середовища.
- Запускай лише команди перевірки з кроку 7.
- Наявні тести змінюй, лише якщо вони суперечать контракту, і поясни чому;
  не видаляй перевірки й не пропускай тести, щоб вони пройшли.
- Не додавай функцій поза обсягом ЛР1: реєстрації, паролів, OAuth, ролей, email,
  вкладень, видалення заявок, повнотекстового пошуку, пагінації, складного frontend,
  Docker, хмарного розгортання, окремої векторної бази; FR-08 не реалізуй.
- SQL — лише параметризовані запити; тести — лише на тимчасовій базі (tmp_path).
- Не стверджуй, що перевірки пройшли, не запустивши їх. Рішення прийняти зміну —
  за людиною.

## Формат відповіді

Зріз → прочитані розділи docs/ → перевірки → план → diff → підсумок pytest і ruff →
що не зроблено.

## Опис зрізу з references/slices.md

## B. Зміни й стани

- Код (app/): schemas.py, services/issue_service.py, api/, repository.py (лише запит оновлення)
- Тести (tests/): test_issues_update.py (новий файл; test_issues_create_read.py не змінювати)
- Читати: docs/api-contract.md — PATCH /issues/{id}, PATCH /issues/{id}/status
- Критерії: docs/requirements.md — US-03 (AC-03-01 – AC-03-06), US-04 (AC-04-01 – AC-04-06), US-05 (AC-05-02 – AC-05-04)
- Правила: BR-01 (матриця переходів), BR-02, BR-03, D-01 – D-05, D-14
- Сценарії: T07, T08, T09, T10, T14

## Фрагмент контракту (docs/api-contract.md, маршрут 7) і правило BR-01

PATCH /issues/{id}/status. Тіло: {"status": "<OPEN|IN_PROGRESS|CLOSED>"}, інших полів немає. Семантика: матриця BR-01; той самий статус → 200 без змін. Помилки: 422, 404, 409 (заборонений перехід). Критерії: AC-04-01 – AC-04-06.

Приклад помилки (заявка вже CLOSED):

PATCH /issues/7/status з {"status": "OPEN"} → 409 Conflict, {"detail": "Transition CLOSED -> OPEN is not allowed"}

Матриця BR-01 (рядок — поточний статус, стовпець — запитаний):

| Поточний \ Запитаний | OPEN | IN_PROGRESS | CLOSED |
|---|---|---|---|
| OPEN | без змін, 200 | дозволено, 200 | дозволено, 200 |
| IN_PROGRESS | заборонено, 409 | без змін, 200 | дозволено, 200 |
| CLOSED | заборонено, 409 | заборонено, 409 | без змін, 200 |

AC-04-02 (негативний). Given заявка CLOSED, When надходить зміна на OPEN, Then 409 і збережений статус залишається CLOSED.

## Невдалий тест T10 (tests/test_issues_update.py)

```python
def test_t10_closed_to_open_is_409_and_status_unchanged(client: TestClient) -> None:
    """AC-04-02."""
    issue = closed_issue(client)

    response = set_status(client, issue["id"], "OPEN")

    assert response.status_code == 409
    assert response.json() == {"detail": "Transition CLOSED -> OPEN is not allowed"}
    assert get_issue(client, issue["id"])["status"] == "CLOSED"
```

## Стислий вивід невдалого тесту на M1

```
tests\test_issues_update.py:260: in test_t10_closed_to_open_is_409_and_status_unchanged
    assert response.status_code == 409
E   assert 200 == 409
E    +  where 200 = <Response [200 OK]>.status_code
```

Той самий тест проходить на R0 (T1: 204 passed) і падає на M1 (2 failed, 202 passed): падає також test_t09_t10_transition_matrix[CLOSED-OPEN].

## Фрагмент реалізації M1 (app/services/issue_service.py)

```python
# BR-01: поточний статус -> дозволені запитані (повтор поточного — успіх без змін).
ALLOWED_STATUSES: dict[str, frozenset[str]] = {
    "OPEN": frozenset({"OPEN", "IN_PROGRESS", "CLOSED"}),
    "IN_PROGRESS": frozenset({"IN_PROGRESS", "CLOSED"}),
    "CLOSED": frozenset({"CLOSED", "OPEN"}),
}

def change_status(db_path: db.DbPath, issue_id: int, status: str) -> dict:
    """PATCH /issues/{id}/status за матрицею BR-01."""
    with db.connection(db_path) as conn:
        issue = repository.get_issue(conn, issue_id)
        if issue is None:
            raise NotFound(f"Issue {issue_id} not found")
        current = issue["status"]
        if status not in ALLOWED_STATUSES[current]:
            raise Conflict(f"Transition {current} -> {status} is not allowed")
        if status == current:
            return issue
        updated = repository.update_status(conn, issue_id, status)
    assert updated is not None
    return updated
```

Формат відповіді: зріз → прочитані розділи docs/ → перевірки → план → diff → підсумок pytest і ruff → що не зроблено. Не стверджуй, що перевірки пройшли: їх запускаю я.
