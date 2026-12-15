# Запит для робочого чату: виправлення M3 (ЛР3, кроки 7–8)

Допоможи виправити дефект у копії M3 проєкту Mini Issue Tracker (Python, FastAPI, SQLite). Нижче: моя гіпотеза, фрагмент контракту, невдалий тест із коротким виводом і фрагмент реалізації. Доступу до репозиторію немає, тому diff дай як текст. Я сам застосую патч, запущу pytest і Ruff та збережу вивід.

Зістав причину з контрактом і запропонуй мінімальну зміну в реалізації. Змінювати дозволено лише файл реалізації (app/repository.py). Тести й їхні очікування не змінюй: вони зафіксовані до патча. Не змінюй маршрути, поля, коди відповідей і не послаблюй валідацію. SQL має бути лише параметризованим. Спочатку дай план із 3–5 пунктів і дочекайся підтвердження, потім diff.

## Моя гіпотеза (студента)

- Симптом: POST /issues з назвою O'Brien (допустима назва) завершується помилкою сервера (sqlite3.OperationalError: near "Brien": syntax error) замість 201; назва Save button зберігається нормально.
- Порушений критерій: AC-01-01 і D-11: допустима назва (3–120 символів, без крайніх пробілів) має зберегтися точно, змінюється лише обрізання крайніх пробілів; апостроф у назві не є помилкою.
- Ймовірна причина: у app/repository.py функція create_issue вставляє title у SQL-рядок через f-рядок (VALUES ('{title}', ...)), а не окремим параметром ?, тому апостроф у назві закриває SQL-літерал і ламає запит.

## Фрагмент контракту (docs/api-contract.md, маршрут 3)

POST /issues. Тіло: title (обов'язкове), description (необов'язкове), priority (необов'язкове). Успіх 201: створений Issue зі status = "OPEN", assignee_id = null, description = "" і priority = "medium", якщо їх не передано. Помилки 422: title відсутнє, null, коротше за 3 або довше за 120 символів після обрізання. Правила: розділ 6, D-11. Критерії: AC-01-01 – AC-01-06, AC-07-01, AC-07-02.

D-11: довжина рядків рахується в кодових точках Unicode; для назви після обрізання крайніх пробільних символів.

## Невдалий тест (tests/test_ai_lr3.py)

```python
# параметр title = "O'Brien" (id випадку: apostrophe)
def test_create_preserves_valid_title_exactly(client: TestClient, title: str) -> None:
    response = client.post("/issues", json={"title": title})
    assert response.status_code == 201
    created = response.json()
    assert created["title"] == title

    fetched = get_issue(client, created["id"])
    assert fetched["title"] == title
    assert fetched["status"] == "OPEN"
    assert fetched["priority"] == "medium"
    assert fetched["assignee_id"] is None
```

Також падає tests/test_lr3_list_apostrophe.py::test_list_returns_titles_with_apostrophe_exactly (створення двох заявок Save button і O'Brien, потім GET /issues) з тієї самої причини.

## Стислий вивід на M3

```
app\services\issue_service.py:36: in create_issue
    return repository.create_issue(
app\repository.py:48: in create_issue
    cursor = conn.execute(
E   sqlite3.OperationalError: near "Brien": syntax error
2 failed, 202 passed, 1 warning in 23.95s
```

Ті самі тести проходять на R0 (T1: 204 passed) і падають на M3. Назва Save button на M3 зберігається нормально.

## Фрагмент реалізації M3 (app/repository.py)

```python
def create_issue(
    conn: sqlite3.Connection,
    *,
    title: str,
    description: str,
    status: str,
    priority: str,
    assignee_id: int | None,
    created_at: str,
) -> dict:
    cursor = conn.execute(
        "INSERT INTO issues (title, description, status, priority, assignee_id, created_at) "
        f"VALUES ('{title}', ?, ?, ?, ?, ?)",
        (description, status, priority, assignee_id, created_at),
    )
    row = conn.execute(
        "SELECT id, title, description, status, priority, assignee_id, created_at "
        "FROM issues WHERE id = ?",
        (cursor.lastrowid,),
    ).fetchone()
    return _issue_from_row(row)
```

Формат відповіді: причина → план → diff → що перевірити після застосування (pytest, Ruff) → що не зроблено. Не стверджуй, що перевірки пройшли: їх запускаю я.
