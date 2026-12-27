"""Helpers for manage_list: due fields and to-do list lookup."""

from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import Any


def resolve_due(
    due: str | None,
    due_in_minutes: int | None,
    now: datetime,
    due_in_days: int | None = None,
) -> dict[str, Any]:
    """Return the todo.add_item due field for the given arguments.

    `due` is an ISO date ("2026-12-28") or a local date and time
    ("2026-12-28T09:00"); `due_in_minutes` and `due_in_days` count from
    `now`, which must be timezone-aware. Only one may be given. A date or a
    day count gives `due_date`, a time or minutes give `due_datetime`; with
    none the result is empty.
    """
    given = [
        name
        for name, value in (
            ("due", due or None),
            ("due_in_minutes", due_in_minutes),
            ("due_in_days", due_in_days),
        )
        if value is not None
    ]
    if len(given) > 1:
        raise ValueError(f"Give only one of {', '.join(given)}")

    if due_in_days is not None:
        if due_in_days < 0:
            raise ValueError("due_in_days must not be negative")
        return {"due_date": now.date() + timedelta(days=due_in_days)}

    if due_in_minutes is not None:
        if due_in_minutes < 0:
            raise ValueError("due_in_minutes must not be negative")
        return {"due_datetime": now + timedelta(minutes=due_in_minutes)}

    if not due:
        return {}

    text = due.strip()
    try:
        return {"due_date": date.fromisoformat(text)}
    except ValueError:
        pass
    try:
        when = datetime.fromisoformat(text)
    except ValueError as err:
        raise ValueError(
            f"Invalid due '{due}': use YYYY-MM-DD or YYYY-MM-DDTHH:MM"
        ) from err
    if when.tzinfo is None:
        when = when.replace(tzinfo=now.tzinfo)
    return {"due_datetime": when}


def _normalize_list_name(name: str) -> str:
    words = name.casefold().replace("'s ", " ").split()
    while words and words[-1] in {"list", "tasks", "todo", "to-do"}:
        words.pop()
    return " ".join(words)


def match_todo_list(query: str, lists: list[tuple[str, str]]) -> str | None:
    """Return the entity_id of the to-do list that `query` names.

    `lists` holds (entity_id, friendly name) pairs. `query` may be an
    entity_id or a name; names match without regard to case or a trailing
    "list" or "tasks", so "Jason Reminders" finds "Jason Reminders Tasks".
    Raises ValueError when the name fits more than one list.
    """
    text = query.strip()
    for entity_id, _name in lists:
        if entity_id == text:
            return entity_id
    if text.startswith("todo."):
        # A guessed entity_id: match it as the name it was made from.
        text = text.removeprefix("todo.").replace("_", " ")

    folded = text.casefold()
    exact = [eid for eid, name in lists if name.casefold() == folded]
    if len(exact) == 1:
        return exact[0]

    wanted = _normalize_list_name(text)
    if not wanted:
        return None
    normalized = [eid for eid, name in lists if _normalize_list_name(name) == wanted]
    if len(normalized) == 1:
        return normalized[0]

    partial = [eid for eid, name in lists if wanted in _normalize_list_name(name)]
    if len(partial) == 1:
        return partial[0]
    matches = exact or normalized or partial
    if len(matches) > 1:
        raise ValueError(
            f"'{query}' matches more than one list: {', '.join(sorted(matches))}"
        )
    return None
