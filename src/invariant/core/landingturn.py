"""Whose turn it is to land in one project (ADR-046 D16).

One session of a project lands at a time, from taking in the base branch to the merge
and the steps after it. The turn outlives the single commands of a landing, so it is a
record, ``landing.json`` in the project's shared state root, and not a held lock::

    {"version": 1,
     "holder": {"session", "since", "seen"[, "merging": <pid>]},
     "line": [{"session", "since", "seen"}, ...]}

``since`` is when the turn or the place was taken, ``seen`` when the session last ran a
landing command. Every change is one read and one write under the record's lock: places
that are given up go, and a free turn goes to the first in the line in the same write.

What can be said of a session (it has landed, it asks, its window is gone) is handed in
as ``sign``. This module reads no session and looks at no window.
"""

from __future__ import annotations

import time
from collections.abc import Callable, Mapping
from dataclasses import dataclass, replace
from typing import Any

from .errors import StateError
from .store import JsonStore

#: The record, in the project's shared state root.
RECORD = "landing.json"
#: After this long with no sign of life a place is given up.
QUIET_SECONDS = 30 * 60
#: A sign of life is written at most this often.
SEEN_SECONDS = 60


@dataclass(frozen=True)
class Place:
    """The turn, or a place in the line (a value)."""

    session: str
    since: float
    seen: float
    #: The process of the ``session merge`` under way, on the holder only.
    merging: int | None = None

    def record(self) -> dict[str, Any]:
        kept: dict[str, Any] = {"session": self.session, "since": self.since, "seen": self.seen}
        return kept if self.merging is None else {**kept, "merging": self.merging}


@dataclass(frozen=True)
class Sign:
    """What can be said of a session that has a place (a value)."""

    #: It has landed or ended.
    over: bool = False
    #: When it last said that it is stuck or needs the user.
    asked: float | None = None
    #: The window it ran in is gone.
    gone: bool = False
    #: It is at work now, whatever the record last saw of it.
    working: bool = False


@dataclass(frozen=True)
class Line:
    """Who has the turn and who waits for it, at one moment (a value)."""

    holder: Place | None = None
    waiting: tuple[Place, ...] = ()

    def place_of(self, session: str) -> int | None:
        """0 for the holder, else the place in the line from 1, or ``None``."""
        if self.holder is not None and self.holder.session == session:
            return 0
        return next((n for n, p in enumerate(self.waiting, 1) if p.session == session), None)


class LandingTurn:
    """The turn of one project, over its record."""

    def __init__(self, store: JsonStore, sign: Callable[[Place], Sign],
                 clock: Callable[[], float] = time.time) -> None:
        self.store = store
        self.sign = sign
        self.clock = clock

    def look(self) -> Line:
        """How the line stands now. Writes nothing."""
        return self._settled(self._read(), self.clock())

    def take(self, session: str, merging: int | None = None) -> Line:
        """Take the turn, or join the line, or keep the place there is.

        ``merging`` marks the holder's merge as under way; it never joins the line.
        """
        def change(line: Line, now: float) -> Line:
            place = line.place_of(session)
            if place is None and line.holder is not None:
                if merging is not None:
                    return line
                return replace(line, waiting=(*line.waiting, Place(session, now, now)))
            if place is None:
                return Line(Place(session, now, now, merging), line.waiting)
            line = _seen(line, session, now)
            if place == 0 and merging is not None:
                line = replace(line, holder=replace(line.holder, merging=merging, seen=now))
            return line

        return self._change(change)

    def touch(self, session: str) -> None:
        """A sign of life from a session that may have a place."""
        if self._read().place_of(session) is not None:
            self._change(lambda line, now: _seen(line, session, now))

    def rest(self, session: str) -> None:
        """The holder's merge is over and did not land: the turn is kept."""
        def change(line: Line, now: float) -> Line:
            if line.place_of(session) != 0:
                return line
            return replace(line, holder=Place(session, line.holder.since, now))

        self._change(change)

    def give_back(self, session: str) -> Line:
        """Return the turn, or leave the line; the next in line has it at once."""
        return self._change(lambda line, now: Line(
            None if line.place_of(session) == 0 else line.holder,
            tuple(p for p in line.waiting if p.session != session)))

    # -- the record ------------------------------------------------------------

    def _change(self, change: Callable[[Line, float], Line]) -> Line:
        with self.store.lock(RECORD):
            raw = self._raw()
            now = self.clock()
            before = _parsed(raw)
            line = _handed_on(change(self._settled(before, now), now), now)
            if line != before:
                self.store.write(RECORD, {
                    **raw, "version": 1,
                    "holder": line.holder.record() if line.holder is not None else None,
                    "line": [p.record() for p in line.waiting]})
            return line

    def _settled(self, line: Line, now: float) -> Line:
        """``line`` without the places that are given up, a free turn handed on."""
        holder = line.holder
        return _handed_on(Line(
            holder if holder is not None and self._stays(holder, now) else None,
            tuple(p for p in line.waiting if self._stays(p, now))), now)

    def _stays(self, place: Place, now: float) -> bool:
        sign = self.sign(place)
        if sign.over or sign.gone or (sign.asked is not None and sign.asked > place.seen):
            return False
        return sign.working or now - place.seen <= QUIET_SECONDS

    def _read(self) -> Line:
        return _parsed(self._raw())

    def _raw(self) -> dict[str, Any]:
        raw = self.store.read(RECORD, {})
        if not isinstance(raw, dict):
            raise _damaged("it is no record")
        return raw


def _seen(line: Line, session: str, now: float) -> Line:
    """``line`` with a sign of life at ``session``'s place, at most once a minute."""
    def seen(place: Place) -> Place:
        due = place.session == session and now - place.seen >= SEEN_SECONDS
        return replace(place, seen=now) if due else place

    return Line(seen(line.holder) if line.holder is not None else None,
                tuple(seen(p) for p in line.waiting))


def _handed_on(line: Line, now: float) -> Line:
    """A free turn goes to the first in the line, whose half hour starts anew."""
    if line.holder is not None or not line.waiting:
        return line
    first, *others = line.waiting
    return Line(Place(first.session, now, now), tuple(others))


def _parsed(raw: Mapping[str, Any]) -> Line:
    line = raw.get("line") or []
    if not isinstance(line, list):
        raise _damaged("its line is no list")
    holder = raw.get("holder")
    return Line(_place(holder) if holder is not None else None, tuple(_place(p) for p in line))


def _place(raw: Any) -> Place:
    try:
        merging = raw.get("merging")
        return Place(str(raw["session"]), float(raw["since"]), float(raw["seen"]),
                     int(merging) if merging is not None else None)
    except (AttributeError, KeyError, TypeError, ValueError):
        raise _damaged("a place in it cannot be read") from None


def _damaged(why: str) -> StateError:
    return StateError(f"{RECORD} in the project's state root says whose turn it is to land, and "
                      f"{why}. Look at it and delete it: whoever lands takes the turn again")
