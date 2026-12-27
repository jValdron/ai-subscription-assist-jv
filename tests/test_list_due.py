"""Tests for list item due resolution."""

from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
import importlib.util
from pathlib import Path

import pytest

MODULE_PATH = (
    Path(__file__).resolve().parents[1]
    / "custom_components"
    / "ai_subscription_assist"
    / "list_due.py"
)
SPEC = importlib.util.spec_from_file_location("ai_subscription_assist_list_due", MODULE_PATH)
assert SPEC and SPEC.loader
list_due = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(list_due)
resolve_due = list_due.resolve_due

TZ = timezone(timedelta(hours=-4))
NOW = datetime(2026, 12, 27, 12, 0, tzinfo=TZ)


def test_no_due() -> None:
    assert resolve_due(None, None, NOW) == {}
    assert resolve_due("", None, NOW) == {}


def test_due_in_minutes() -> None:
    assert resolve_due(None, 60, NOW) == {
        "due_datetime": datetime(2026, 12, 27, 13, 0, tzinfo=TZ)
    }


def test_due_in_days() -> None:
    assert resolve_due(None, None, NOW, 1) == {"due_date": date(2026, 12, 28)}


def test_due_date() -> None:
    assert resolve_due("2026-12-28", None, NOW) == {"due_date": date(2026, 12, 28)}


def test_naive_datetime_is_local() -> None:
    assert resolve_due("2026-12-28T09:00", None, NOW) == {
        "due_datetime": datetime(2026, 12, 28, 9, 0, tzinfo=TZ)
    }


def test_aware_datetime_kept() -> None:
    assert resolve_due("2026-12-28T09:00+00:00", None, NOW) == {
        "due_datetime": datetime(2026, 12, 28, 9, 0, tzinfo=timezone.utc)
    }


@pytest.mark.parametrize(
    ("due", "minutes", "days"),
    [
        ("tomorrow", None, None),
        ("2026-12-28", 30, None),
        (None, 30, 1),
        (None, -5, None),
        (None, None, -1),
    ],
)
def test_invalid(due: str | None, minutes: int | None, days: int | None) -> None:
    with pytest.raises(ValueError):
        resolve_due(due, minutes, NOW, days)


match_todo_list = list_due.match_todo_list

LISTS = [
    ("todo.reminders_tasks", "Jason Reminders Tasks"),
    ("todo.mandy_reminders_tasks", "Mandy Reminders Tasks"),
    ("todo.house_tasks", "House Tasks"),
    ("todo.shopping_list", "Shopping List"),
]


@pytest.mark.parametrize(
    ("query", "expected"),
    [
        ("todo.reminders_tasks", "todo.reminders_tasks"),
        ("Jason Reminders Tasks", "todo.reminders_tasks"),
        ("jason reminders", "todo.reminders_tasks"),
        ("Mandy's reminders list", "todo.mandy_reminders_tasks"),
        ("house", "todo.house_tasks"),
        ("shopping", "todo.shopping_list"),
        ("garage", None),
        ("todo.jason_reminders_tasks", "todo.reminders_tasks"),
        ("todo.garage", None),
    ],
)
def test_match_todo_list(query: str, expected: str | None) -> None:
    assert match_todo_list(query, LISTS) == expected


def test_match_todo_list_ambiguous() -> None:
    with pytest.raises(ValueError):
        match_todo_list("reminders", LISTS)
