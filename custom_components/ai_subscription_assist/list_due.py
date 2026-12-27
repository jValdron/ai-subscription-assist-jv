"""Turn a list item's due arguments into todo.add_item service data."""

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
