# Матриця T0 і T1 на мутаціях M1–M3 (ЛР3, крок 5)

Прогін виконано на комп'ютері автора коміту цього файлу; повний вивід скрипта збережено в `reports/lr3/matrix-console.txt`, журнали pytest у `reports/lr3/run-logs/`.

## Що зафіксовано перед прогоном

| Об'єкт | Ідентифікатор |
|---|---|
| Код R0 (тег `lab02-implemented`) | `b46e96e3278f85beedf71cfcd026b994147bdb98` |
| T1 (коміт із замороженим набором тестів) | `a409b40dd906588345f718b35e9f2a1a18c9d725` |
| Гілка з патчами мутацій `exp/lr3-mutants` | `30ebb521f2aa6ade3946561d9f006aa2d8cf44e9` |
| Патч M1, sha256 | `87327aae40f4bf27320c9d6e78eaca2198f8ce6d62c83e27cda65de08c17baae` |
| Патч M2, sha256 | `84f95244567a8c3be4ab4eeeaceba9970b7dc2b3b09163bce4638de519861076` |
| Патч M3, sha256 | `1e83800feb383e4ac2183de4f300c6d7f6e0f054a70bc5c53576c63e4fe69270` |

На кожній копії спочатку запущено T0 (190 тестів із тегу), потім T1 (204 тести) з тими самими файлами застосунку. Кожен тест працює з власною тимчасовою БД. Контрольний прогін на R0: T0 — 190 passed, T1 — 204 passed.

## Матриця

| Копія | Зміна поведінки | T0 виявив? | T1 виявив? | Тести, що впали у T1 | Походження цих тестів | Доказ у журналі |
|---|---|---|---|---|---|---|
| M1 | CLOSED → OPEN дозволено | так (2 тести) | так (2 тести) | `test_t09_t10_transition_matrix[CLOSED-OPEN]`, `test_t10_closed_to_open_is_409_and_status_unchanged` | успадковані з T0 | `assert 200 == 409` (`T0-M1.txt`, `T1-M1.txt`) |
| M2 | часткове збереження після відхиленого PATCH | ні (190 passed) | так (2 тести) | `test_patch_with_unknown_assignee_is_atomic[valid_priority_plus_unknown_assignee]`, `test_patch_with_unknown_assignee_is_atomic[valid_title_plus_unknown_assignee]` | прийняті від AI без змін | `assert 'high' == 'medium'`; `assert 'Valid new title' == 'Login fails'` (`T1-M2.txt`) |
| M3 | допустима назва з апострофом ламає запис | ні (190 passed) | так (2 тести) | `test_create_preserves_valid_title_exactly[apostrophe]`, `test_list_returns_titles_with_apostrophe_exactly` | перший прийнятий від AI без змін, другий власний сценарій студента | `sqlite3.OperationalError: near "Brien": syntax error` (`T1-M3.txt`) |

Ці самі тести проходять на R0 (журнали `T1-R0.txt`), тому падіння на M1–M3 спричинене внесеною зміною.

## Оцінка сили тестів

| Набір | Виявлено мутацій | Застосовних мутацій | MS(T) |
|---|---|---|---|
| T0 | 1 | 3 | 33,3 % |
| T1 | 3 | 3 | 100 % |

Час окремих прогонів у журналах (11–30 с) залежить від навантаження комп'ютера, тому для таблиці метрик час буде виміряно окремо, однаково для T0 і T1.
