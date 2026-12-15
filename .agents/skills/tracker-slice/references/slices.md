# Зрізи Mini Issue Tracker

Контракт не копіюється: усі правила лише в docs/. Нижче — де їх шукати.
Перелік сценаріїв T01–T14 міститься в docs/lab-02.md, розділ «Сценарії».

## Поза зрізами (крок 1, каркас)

- GET /health; ініціалізація бази; два користувачі довідника; GET /users.
- Читати: docs/api-contract.md — маршрути 1 і 2; docs/architecture.md — розділ 2 (Database).
- Критерії: docs/requirements.md — AC-05-01.

## A. Створення й читання

- Код (app/): schemas.py, services/issue_service.py, api/, repository.py, db.py
- Тести (tests/): conftest.py, test_issues_create_read.py
- Читати: docs/api-contract.md — POST /issues, GET /issues/{id}, GET /issues без фільтрів
- Критерії: docs/requirements.md — US-01 (AC-01-01 – AC-01-06), US-02 (AC-02-01, AC-02-04, AC-02-08; з AC-02-07 лише `GET /issues/0`), US-07 (AC-07-01, AC-07-02)
- Правила: розділ 6 (контракт даних), D-03, D-05 – D-07, D-11, D-14, D-15
- Сценарії: T01, T02, T03, T13

## B. Зміни й стани

- Код (app/): schemas.py, services/issue_service.py, api/, repository.py (лише запит оновлення)
- Тести (tests/): test_issues_update.py (новий файл; test_issues_create_read.py не змінювати)
- Читати: docs/api-contract.md — PATCH /issues/{id}, PATCH /issues/{id}/status
- Критерії: docs/requirements.md — US-03 (AC-03-01 – AC-03-06), US-04 (AC-04-01 – AC-04-06), US-05 (AC-05-02 – AC-05-04)
- Правила: BR-01 (матриця переходів), BR-02, BR-03, D-01 – D-05, D-14
- Сценарії: T07, T08, T09, T10, T14

## C. Коментарі

- Код (app/): schemas.py, services/issue_service.py, api/, repository.py
- Тести (tests/): test_comments.py
- Читати: docs/api-contract.md — POST і GET /issues/{id}/comments
- Критерії: docs/requirements.md — US-06 (AC-06-01 – AC-06-05)
- Правила: BR-02, BR-04, D-05, D-08, D-14
- Сценарії: T11, T12

## D. Фільтри

- Код (app/): schemas.py, services/issue_service.py, api/, repository.py (лише запит списку); api/query_params.py для невідомих і повторених параметрів
- Тести (tests/): test_issues_filters.py (новий файл); тест test_t03_unknown_query_param_still_422 у test_issues_create_read.py змінити під дозволені фільтри й пояснити чому
- Читати: docs/api-contract.md — GET /issues, параметри status і priority
- Критерії: docs/requirements.md — US-02 (AC-02-02, AC-02-03, AC-02-05, AC-02-06; з AC-02-07 невідомий і повторений параметр запиту)
- Правила: BR-04, D-13
- Сценарії: T04, T05, T06

## E. Рекомендація FR-08

- Код (app/): triage/ (models.py, service.py, prompt.py, providers.py, cards.py, classifier.py, config.py, agent.py), api/triage.py, підключення в main.py; картки в data/category_cards.json
- Тести (tests/): triage_support.py (спільні функції), test_triage_base.py, test_triage_injection.py, test_triage_agent.py
- Читати: docs/api-contract.md — маршрут 10 (POST /issues/{id}/triage)
- Критерії: docs/requirements.md — US-08 (AC-08-01 – AC-08-09); розділ 8 (NFR-05 і NFR-06 для FR-08)
- Правила: провайдер бачить лише текст запиту (TextProvider.generate), без файлів, SQL і змін заявки; відповідь понад 4096 байтів UTF-8 відхиляється до розбору JSON; без автоматичних повторів; будь-який збій або непридатна відповідь дають 200 і пораду за правилами; заявка й коментарі не змінюються; D-15 для id у шляху
- Сценарії: ЛР4, розділ 5 (відповіді провайдера, збої, 404, пошук карток) і варіанти A1–A4
