"""Спільні перевірки для matches_status і matches_priority (мікроексперимент, крок 6).

Обидві функції лежать в app/filters.py, приймають заявку-словник і значення
фільтра. value=None означає «не фільтрувати»; інше значення — точне порівняння
(регістр важливий). Функції чисті: не змінюють вхід і не звертаються до бази.
Логіка перевірок однакова для обох полів.
"""
from __future__ import annotations

import copy

import pytest

from app.filters import matches_priority, matches_status

CASES = [
    pytest.param(matches_status, "status", ["OPEN", "IN_PROGRESS", "CLOSED"], id="status"),
    pytest.param(matches_priority, "priority", ["low", "medium", "high"], id="priority"),
]


def make_issue(**overrides: object) -> dict:
    issue = {
        "id": 1,
        "title": "Login fails",
        "description": "Crash after login",
        "status": "OPEN",
        "priority": "medium",
        "assignee_id": None,
        "created_at": "2026-11-10T09:15:30Z",
    }
    issue.update(overrides)
    return issue


@pytest.mark.parametrize(("predicate", "field", "values"), CASES)
def test_none_means_no_filtering(predicate, field, values) -> None:
    for value in values:
        assert predicate(make_issue(**{field: value}), None) is True


@pytest.mark.parametrize(("predicate", "field", "values"), CASES)
def test_exact_match_is_true(predicate, field, values) -> None:
    for value in values:
        assert predicate(make_issue(**{field: value}), value) is True


@pytest.mark.parametrize(("predicate", "field", "values"), CASES)
def test_other_value_is_false(predicate, field, values) -> None:
    for actual in values:
        for requested in values:
            if actual != requested:
                assert predicate(make_issue(**{field: actual}), requested) is False


@pytest.mark.parametrize(("predicate", "field", "values"), CASES)
def test_case_matters(predicate, field, values) -> None:
    for value in values:
        issue = make_issue(**{field: value})
        assert predicate(issue, value.swapcase()) is False


@pytest.mark.parametrize(("predicate", "field", "values"), CASES)
def test_unknown_or_empty_value_does_not_match(predicate, field, values) -> None:
    issue = make_issue(**{field: values[0]})
    assert predicate(issue, "") is False
    assert predicate(issue, "unknown") is False


@pytest.mark.parametrize(("predicate", "field", "values"), CASES)
def test_other_fields_are_ignored(predicate, field, values) -> None:
    value = values[0]
    issue = make_issue(title=value, description=value, **{field: values[1]})
    assert predicate(issue, value) is False


@pytest.mark.parametrize(("predicate", "field", "values"), CASES)
def test_input_is_not_modified(predicate, field, values) -> None:
    issue = make_issue(**{field: values[0]})
    before = copy.deepcopy(issue)

    predicate(issue, values[0])
    predicate(issue, values[1])
    predicate(issue, None)

    assert issue == before


@pytest.mark.parametrize(("predicate", "field", "values"), CASES)
def test_returns_bool(predicate, field, values) -> None:
    issue = make_issue(**{field: values[0]})
    assert type(predicate(issue, values[0])) is bool
    assert type(predicate(issue, values[1])) is bool
    assert type(predicate(issue, None)) is bool
