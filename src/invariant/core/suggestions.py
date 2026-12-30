"""An entry nobody decided yet: until when it is put off, who waits for it, and its
dismissal (BUG_287, DEC_ADR_045_B287).

Pure, over a queue in memory: ``domains/queue`` edits with it under the queue's
lock, and the oracle asks it what may be done. **Put off** says how a suggestion is
shown and never what starts, so nothing here is asked by the chain's walk.

**A wait leads to a suggestion** by its entry's id, by its work item, or through what
a wait follows (``core/queue``, ADR-027 D64): a finished entry that left its rest to
it, or a failed one it tries again. Once it is dismissed each of these would wait for
ever, so :func:`dismiss` puts what is left of such a wait in its place.

:class:`PutOff` is a value object (``patterns.rst#domain.value-object``).
"""

from __future__ import annotations

import calendar
from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass
from datetime import date, timedelta

from .queue import (
    DONE,
    FAILED,
    NO_DAY,
    PROPOSE,
    QUEUED,
    Entry,
    Queue,
    carriers_of,
    newest_retry,
)


@dataclass(frozen=True)
class PutOff:
    """Until which day, ``2027-01-07``; ``None`` until the user looks for it."""

    until: str | None


def standing(entry: Entry, today: date) -> PutOff | None:
    """Until when ``entry`` is put off, seen on ``today``; ``None`` where it is not, or its
    day has come."""
    return until(entry.put_off, today)


def until(said: str | None, today: date) -> PutOff | None:
    """:func:`standing` of an entry's own word for it."""
    if said is None or said == NO_DAY:
        return PutOff(None) if said else None
    return PutOff(said) if said > today.isoformat() else None


def times(today: date) -> Mapping[str, str | None]:
    """The day each way of putting off means, seen from ``today``; ``None`` for no day. A
    month on is the same day, or that month's last."""
    year, month = today.year + today.month // 12, today.month % 12 + 1
    same = today.replace(year=year, month=month,
                         day=min(today.day, calendar.monthrange(year, month)[1]))
    return {"tomorrow": (today + timedelta(days=1)).isoformat(),
            "week": (today + timedelta(days=7)).isoformat(),
            "month": same.isoformat(), NO_DAY: None}


# -- who waits for it ------------------------------------------------------------------


def awaiting(queue: Queue, going: Collection[str],
             deps: Mapping[str, Sequence[str]] | None = None) -> list[Entry]:
    """The queued entries that wait for one of ``going`` and are none of them. ``deps``
    are the waits that count, by entry, for who has judged which are still to be met."""
    return [e for e in queue.entries if e.state == QUEUED and e.id not in going
            and any(_left_of(queue, dep, going) != [dep]
                    for dep in (e.waits_on or () if deps is None else deps.get(e.id, ())))]


def behind(queue: Queue, entry_id: str,
           deps: Mapping[str, Sequence[str]] | None = None) -> list[Entry]:
    """The suggestions that wait for ``entry_id``, and those that wait for one of these, in
    the queue's order. One that is on the line stays, so what waits for it is not among them."""
    found = {entry_id}
    while more := {e.id for e in awaiting(queue, found, deps) if e.mode == PROPOSE}:
        found |= more
    return [e for e in queue.entries if e.id in found and e.id != entry_id]


def _left_of(queue: Queue, dep: str, going: Collection[str],
             path: frozenset[str] = frozenset()) -> list[str]:
    """What a wait on ``dep`` still waits for once ``going`` are gone: ``[dep]`` where it does
    not lead to one of them, else the rest of what it leads to."""
    entry = next((e for e in queue.entries if e.id == dep), None)
    if dep in going or entry is None and any(
            e.ref == dep for e in queue.entries if e.id in going):
        return []
    if entry is None or dep in path:
        return [dep]
    if entry.state == FAILED:
        retry = newest_retry(entry, queue.entries)
        follows = [retry.id] if retry is not None else []
    else:
        follows = carriers_of(entry)
    left = [_left_of(queue, on, going, path | {dep}) for on in follows]
    if all(one == [on] for one, on in zip(left, follows, strict=True)):
        return [dep]
    return [on for one in left for on in one]


# -- the edit --------------------------------------------------------------------------


def dismiss(queue: Queue, entry_ids: Sequence[str]) -> tuple[list[Entry], list[Entry]]:
    """Take ``entry_ids`` off ``queue``, and let what waits for them go on without: those
    that are gone, and those that wait for less now. What is under way or failed is among
    these: put back on the line it waits again, and a retry takes its waits over."""
    freed = []
    for entry in queue.entries:
        if entry.state == DONE or entry.id in entry_ids or not entry.waits_on:
            continue
        left = [on for dep in entry.waits_on for on in _left_of(queue, dep, entry_ids)]
        if left != entry.waits_on:
            entry.waits_on = list(dict.fromkeys(left)) or None
            freed.append(entry)
    return [queue.remove(entry_id) for entry_id in entry_ids], freed
