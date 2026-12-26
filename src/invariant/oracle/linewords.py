"""How a line says a number, a time and a task's title (ADR-045 I5).

Part of the feature ``oracle-queues``: the few forms its stops, its sheet and
its cards share, so that a day or a title reads the same on each. Pure
functions, so no pattern is named.
"""

from __future__ import annotations

from datetime import datetime, timezone

from .reads import NO_NAME, NO_TITLE

_MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
_DAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")


def many(n: int, one: str, several: str | None = None) -> str:
    return f"{n} {one if n == 1 else several or one + 's'}"


def span(seconds: float) -> str:
    """How long something took or has lasted."""
    if seconds < 60:
        return "less than a minute"
    if seconds < 3600:
        return many(int(seconds // 60), "minute")
    if seconds < 2 * 86400:
        return many(int(seconds // 3600), "hour")
    return many(int(seconds // 86400), "day")


def short_span(seconds: float) -> str:
    """The same beside a date, where there is little room."""
    if seconds < 3600:
        return f"{max(1, int(seconds // 60))} min"
    if seconds < 2 * 86400:
        return f"{int(seconds // 3600)} h"
    return many(int(seconds // 86400), "day")


def _local(at: float) -> datetime:
    return datetime.fromtimestamp(at, timezone.utc).astimezone()


def day(at: float, now: float) -> str:
    """The Mac's own day of a time, with its year where it is another."""
    then = _local(at)
    said = f"{then.day} {_MONTHS[then.month - 1]}"
    return said if then.year == _local(now).year else f"{said} {then.year}"


def since(at: float, now: float) -> str:
    """Since when, as a person says it: this morning, yesterday, 12 Dec."""
    then, today = _local(at), _local(now)
    days = (today.date() - then.date()).days
    if days <= 0:
        part = "morning" if then.hour < 12 else "afternoon" if then.hour < 18 else "evening"
        return f"since this {part}"
    return "since yesterday" if days == 1 else f"since {day(at, now)}"


def coming(at: float, now: float) -> str | None:
    """When something comes: today, in 5 hours; tomorrow; on Monday, in 3 days. ``None`` once
    it is past."""
    if at <= now:
        return None
    then = _local(at)
    days = (then.date() - _local(now).date()).days
    if days > 1:
        return f"on {_DAYS[then.weekday()]}, in {days} days"
    return f"{'tomorrow' if days else 'today'}, in {span(at - now)}"


def headed(said: str) -> str:
    """A stop's words as the beginning of a line; the rest keeps its letters."""
    return said[0].upper() + said[1:]


def quoted(said: str) -> str:
    return f"“{said}”"


def named(title: str) -> str:
    """A task by its title inside a sentence; one without a title is no quotation."""
    return title[0].lower() + title[1:] if title in (NO_TITLE, NO_NAME) else quoted(title)
