"""How a line says a number, a time and a task's title (ADR-045 I5).

Part of the feature ``oracle-queues``: the few forms its stops, its sheet and
its cards share, so that a day or a title reads the same on each. Pure
functions, so no pattern is named.
"""

from __future__ import annotations

import re

from .reads import (  # noqa: F401 - how a time is said
    NO_NAME,
    NO_TITLE,
    at,
    back_on,
    dated,
    day,
    local,
    since,
    whole_day,
)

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


def coming(when: float, now: float) -> str | None:
    """When something comes: today, in 5 hours; tomorrow; on Monday, in 3 days. ``None`` once
    it is past."""
    if when <= now:
        return None
    then = local(when)
    days = (then.date() - local(now).date()).days
    if days > 1:
        return f"on {_DAYS[then.weekday()]}, in {days} days"
    return f"{'tomorrow' if days else 'today'}, in {span(when - now)}"


def headed(said: str) -> str:
    """A stop's words as the beginning of a line; the rest keeps its letters."""
    return said[0].upper() + said[1:]


def quoted(said: str) -> str:
    return f"“{said}”"


#: The marks of the document a text is from: a role with its title or its target, a word set
#: as code or in bold.
_MARKS = re.compile(r":[\w:+-]+:`(?:([^`<]+?)\s*<[^`>]*>|([^`]+))`|``([^`]+)``|\*\*([^*]+)\*\*|`([^`]+)`")


def readable(text: str) -> str:
    """A text of a document without its marks; its words and its lines are as they were."""
    return _MARKS.sub(lambda found: next(filter(None, found.groups())), text)


def named(title: str) -> str:
    """A task by its title inside a sentence; one without a title is no quotation."""
    return title[0].lower() + title[1:] if title in (NO_TITLE, NO_NAME) else quoted(title)
