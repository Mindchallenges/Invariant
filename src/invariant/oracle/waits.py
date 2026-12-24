"""What keeps a queued task from ever starting (ADR-045 D3, I5).

``core/queue`` judges each wait alone: one that can never be met is ``never``,
one on a queued entry is ``pending``, though that entry may itself never
start. Behind such an entry a task can never start either, and what is to be
decided is the first thing that failed or is gone. The lines say it
(``oracle/reads``) and the actions on a fold are named by it
(``oracle/deeds``), so it is told here once. A pure function, so no pattern is
named.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass


@dataclass(frozen=True)
class Waiting:
    """A queued entry: what it waits on that is not met, each with whether it can
    never be, and the circle it is in."""

    on: tuple[tuple[str, bool], ...] = ()
    circle: tuple[str, ...] = ()


def never_behind(queued: Mapping[str, Waiting], entry: str) -> str | None:
    """The id of what keeps ``entry`` from ever starting, else ``None``: a circle by
    its first entry, else the first wait that can never be met, its own before
    those of the entries it waits on."""
    return _behind(queued, entry, frozenset({entry}))


def _behind(queued: Mapping[str, Waiting], entry: str, seen: frozenset[str]) -> str | None:
    waiting = queued.get(entry)
    if waiting is None:
        return None
    if waiting.circle:
        return waiting.circle[0]
    for on, never in waiting.on:
        if never:
            return on
    for on, _ in waiting.on:
        if on not in seen:
            found = _behind(queued, on, seen | {on})
            if found is not None:
                return found
    return None
