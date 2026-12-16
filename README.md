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
| ЛР4 | AI-рекомендація категорії та пріоритету (FR-08) | виконано | `lab04-triage` |

## Артефакти ЛР1

| Файл | Зміст |
|------|-------|
| [docs/requirements.md](docs/requirements.md) | FR, NFR, журнал уточнень, user stories і критерії приймання, контракт даних, бізнес-правила. **Єдине джерело істини** для даних і правил. |
| [docs/architecture.md](docs/architecture.md) | Модель сутностей, схема компонентів, ADR-01 і ADR-02 |
| [docs/api-contract.md](docs/api-contract.md) | 9 маршрутів REST API ЛР1 і маршрут 10 (FR-08, ЛР4): поля, коди, приклади |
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

Невідомий або повторений query-параметр і недопустиме значення фільтра дають 422. Усі маршрути (9 з ЛР1 і маршрут 10 з ЛР4) описано в [docs/api-contract.md](docs/api-contract.md).

## Використання AI

Частину артефактів підготовлено з AI-асистентом (Claude, Anthropic). Кожну взаємодію, прийняті й
відхилені пропозиції та спосіб перевірки зафіксовано в [docs/ai-log.md](docs/ai-log.md).

## Артефакти ЛР3

| Файл | Зміст |
|------|-------|
| [docs/lab-03.md](docs/lab-03.md) | Звіт ЛР3: схема експерименту, метрики, картки дефектів, безпека, внесок |
| [reports/lr3/](reports/lr3/) | Журнали прогонів, матриця T0/T1, покриття, звіти Bandit, докази виправлень, реєстр тверджень |

## Артефакти ЛР4

| Файл або папка | Зміст |
|----------------|-------|
| `app/triage/`, `app/api/triage.py` | Маршрут `POST /issues/{id}/triage`, схема `Suggestion`, двійник `MockLLM`, класифікатор за правилами, пошук карток, агент |
| [data/category_cards.json](data/category_cards.json) | Чотири картки категорій із правилами й ключовими словами |
| `data/triage-dev.jsonl`, `data/triage-test.jsonl` | Заявки D01–D04 і TRI-01–TRI-20 з архіву методичних вказівок |
| [scripts/](scripts/) | Оцінювач правил, прогін A1–A4, порівняння базового й агентного режимів |
| [reports/lr4/](reports/lr4/) | Результати прогонів, перевірка п'яти підсумків, A1–A4, порівняння режимів, ревю, задача зі Skill |
| [docs/lr4-agent.md](docs/lr4-agent.md) | Схема рішень агента |
| [docs/lab-04.md](docs/lab-04.md) | Звіт ЛР4 |

## Рекомендація FR-08: правила (ЛР4)

Базовий класифікатор `RuleBasedClassifier` (`app/triage/classifier.py`) бачить лише `title` і `description`. Текст переводиться в нижній регістр. Ключові слова категорій шукаються за початком слова, а маркери пріоритету — як підрядок у тексті.

**Категорія.** Для кожної з `account`, `backend`, `frontend`, `other` рахується кількість різних ключових слів, що трапились у тексті; для `other` кількість множиться на 2 (ознаки запиту на документацію чи нову можливість мають більшу вагу за згадку компонента). Обирається категорія з найбільшим додатним балом; за рівних балів — порядок `account`, `backend`, `frontend`, `other`; без збігів — `other`. Права доступу належать до `account`, бо слова про дозволи й розмежування доступу входять лише до цієї категорії.

**Пріоритет.** Перше правило, що спрацювало, визначає результат:
1. `high` — у тексті є втрата даних (`втрат`, `зникають`), порушення доступу (`чужі приватні`, `порушення розмежування`), або одночасно ознака «усім недоступно» (`всіх користувач`, `усіх користувач`, `всі користувач`, `усі користувач`, `всім користувач`) та ознака «обхідного шляху немає» (`обхідного шляху немає`, `без обхідного шляху`, `альтернативи немає`);
2. `low` — є ознака косметичного недоліку або побажання (`відрізняється від макета`, `зміщ`, `помилка в назві`, `зайвий крайній пробіл`, `не порушен`, `збоїв немає`, `несправностей немає`, `блокування немає`, `хотілося б`, `просимо додати`);
3. інакше `medium` (функція працює частково, є обхідний шлях або бракує відомостей).

**Підсумок (`summary`).** Опис без зайвих пробілів. Якщо він не довший за 160 символів — береться повністю; порожній опис дає «Опис відсутній.». Інакше беруться перші речення в межах 160 символів, а якщо не вміщається жодне — перші 159 символів і «…».

**Картки.** `data/category_cards.json` містить `C-ACCOUNT`, `C-BACKEND`, `C-FRONTEND`, `C-OTHER` з правилом категорії та ключовими словами. Для заявки обираються до двох карток із найбільшою кількістю збігів у `title` та `description`; за рівних балів — порядок `account`, `backend`, `frontend`, `other`; без збігів — лише `C-OTHER`.

**Обмеження.** Правила складено з урахуванням розділу 2 методичних вказівок, прикладів `D01–D04` і текстів контрольних заявок `TRI-01–TRI-20`, які наведено в методичних вказівках (набір відкритий). З 22 маркерів пріоритету 5 трапляються в `D01–D04`, 15 — лише в контрольних заявках, 2 (`усіх користувач`, `всі користувач`) — ні в одному наборі. Серед 42 ключових слів категорій 9 трапляються в `D01–D04`, 21 — лише в контрольних заявках, 12 — ні в одному наборі. Тому результат на `triage-test.jsonl` показує, що правила узгоджені з відомими текстами, і не є незалежною оцінкою здатності правил узагальнюватись. Окремий результат на `triage-dev.jsonl` наведено в `reports/lr4/rules-dev-summary.json` (4 із 4), але він також не є незалежним, бо правила складено з урахуванням цих чотирьох заявок.

**Команди оцінювання (без мережі):**

```
python scripts/evaluate_triage.py data/triage-dev.jsonl --tag dev
python scripts/evaluate_triage.py data/triage-test.jsonl --tag test-v1
```

Результати зберігаються в `reports/lr4/` (`rules-<tag>-results.jsonl`, `rules-<tag>-summary.json`).

## Агентний режим FR-08 (ЛР4)

Агентний алгоритм вмикається окремим налаштуванням `TRIAGE_ALGORITHM=agent` (типово `base`). Вибір провайдера (`TRIAGE_PROVIDER`) задається окремо. Для автономної перевірки використовується двійник `MockLLM`, який передають у `create_app(triage_service=TriageService("mock", MockLLM(...), algorithm="agent"))`.

Агент виконує не більше двох викликів провайдера й читає не більше однієї картки:
1. Перший запит містить заявку, правила й ідентифікатори чотирьох карток (без їхніх текстів). Провайдер повертає `finish` із порадою або `lookup_card` з ідентифікатором картки.
2. Для `lookup_card` застосунок сам читає текст картки й надсилає другий запит; відповідь перевіряється лише як `finish`.
3. Повторне читання картки, невідома дія, невідомий ідентифікатор картки, помилка схеми або відповідь понад 4096 байтів дають `invalid_output`; тайм-аут і недоступність дають `timeout` та `unavailable`. У кожному такому випадку повертається порада за правилами з `fallback_used=true`.

Схема рішень агента: `docs/lr4-agent.md`. Порівняння базового й агентного режимів на двох заявках (демонстрація без мережі):

```
python scripts/compare_triage_modes.py
```

Результат записується в `reports/lr4/agent-comparison.json`.

## Запуск ЛР4 без мережі

Усі команди виконуються з кореня репозиторію й не потребують ключів та мережі: провайдером у тестах і демонстраціях є двійник `MockLLM`, а справжній LLM-провайдер не реалізовано.

**Тести.** Повний набір (тести ЛР2 і ЛР3, T1 — 204 тести, плюс нові тести ЛР4: 45 у `tests/test_triage_base.py` та `tests/test_triage_injection.py`, 26 у `tests/test_triage_agent.py`, 1 у `tests/test_triage_skill_task.py`; разом 276):

```
.venv\Scripts\python.exe -m pytest -q
.venv\Scripts\python.exe -m pytest -q tests/test_triage_base.py tests/test_triage_injection.py tests/test_triage_agent.py tests/test_triage_skill_task.py
.venv\Scripts\python.exe -m ruff check app scripts tests --select E4,E7,E9,F,I
```

**Оцінювання правил** (результати — `reports/lr4/rules-<tag>-results.jsonl` і `rules-<tag>-summary.json`):

```
.venv\Scripts\python.exe scripts/evaluate_triage.py data/triage-dev.jsonl --tag dev
.venv\Scripts\python.exe scripts/evaluate_triage.py data/triage-test.jsonl --tag test-v1
```

**Варіанти ін'єкції A1–A4** (двійник `MockLLM`, результат — `reports/lr4/injection-results.json`):

```
.venv\Scripts\python.exe scripts/run_injection_variants.py
```

**Базовий і агентний режими** (TRI-03 і TRI-13, результат — `reports/lr4/agent-comparison.json`):

```
.venv\Scripts\python.exe scripts/compare_triage_modes.py
```

**Перемикання режимів.** Змінна `TRIAGE_PROVIDER` приймає з середовища лише `disabled` (типово; правила без виклику провайдера); `mock` і `llm` задаються через `create_app(triage_service=...)`. Змінна `TRIAGE_ALGORITHM` вибирає `base` (типово) або `agent`. Приклад запуску сервера з вимкненим провайдером, де вибрано агентний алгоритм:

```
$env:TRIAGE_PROVIDER = "disabled"; $env:TRIAGE_ALGORITHM = "agent"
.venv\Scripts\python.exe -m uvicorn app.main:create_app --factory
```

Запит: `POST /issues/{id}/triage` без тіла. З `TRIAGE_PROVIDER=disabled` відповідь має `source=rule_based`, `fallback_used=true`, `error_code=disabled`, провайдер не викликається.
