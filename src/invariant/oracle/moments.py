"""How a time is said, by the Mac's own days (ADR-045 I27).

One form for the technical details, one for a day and one for since when, for the features
(which are handed them by ``reads``) and for the host's own cards. Pure functions, so no
pattern is named.
"""

from __future__ import annotations

from datetime import date, datetime, timezone

_MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
_WHOLE = ("January", "February", "March", "April", "May", "June", "July", "August", "September",
          "October", "November", "December")


def local(at: float) -> datetime:
    """A time by the Mac's own clock."""
    return datetime.fromtimestamp(at, timezone.utc).astimezone()


def at(epoch: float | None) -> str | None:
    """A time as Technical details have it."""
    return None if epoch is None else datetime.fromtimestamp(epoch, timezone.utc).isoformat(
        timespec="seconds")


def lasted(seconds: float) -> str:
    """For how long something is so."""
    for unit, holds in (("day", 86400), ("hour", 3600)):
        if seconds >= (2 * holds if unit == "day" else holds):
            break
    else:
        unit, holds = "minute", 60
    count = max(1, int(seconds // holds))
    return f"{count} {unit}" if count == 1 else f"{count} {unit}s"


def day(at: float, now: float) -> str:
    """The Mac's own day of a time, with its year where it is another."""
    then = local(at)
    said = f"{then.day} {_MONTHS[then.month - 1]}"
    return said if then.year == local(now).year else f"{said} {then.year}"


def whole_day(at: float, now: float) -> str:
    """The same with the whole name of its month, where there is room for it: 12 December."""
    then = local(at)
    said = f"{then.day} {_WHOLE[then.month - 1]}"
    return said if then.year == local(now).year else f"{said} {then.year}"


def back_on(until: str, today: date) -> str:
    """When a day to come is, inside a sentence: tomorrow, 13 December; on 6 January. Its year
    is said once the day without it could be another."""
    then = date.fromisoformat(until)
    ahead = (then - today).days
    said = dated(until) + (f" {then.year}" if ahead > 300 else "")
    return f"tomorrow, {said}" if ahead == 1 else f"on {said}"


def dated(until: str) -> str:
    """A day as the record writes it, in words: 6 January."""
    then = date.fromisoformat(until)
    return f"{then.day} {_WHOLE[then.month - 1]}"


def since(at: float, now: float) -> str:
    """Since when, as a person says it: this morning, yesterday, 12 Dec."""
    then, today = local(at), local(now)
    days = (today.date() - then.date()).days
    if days <= 0:
        part = "morning" if then.hour < 12 else "afternoon" if then.hour < 18 else "evening"
        return f"since this {part}"
    return "since yesterday" if days == 1 else f"since {day(at, now)}"
