"""The free space as the watcher's step sees it, and its two alerts (ADR-051 D8, D9, I1).

One reading a step, taken before anything is decided, and handed on to the
chain's step (:meth:`SpaceStep.standing`). ``core/space`` judges it. An alert is
sent once at each limit on the way down, and what was said stands in the ledger of
the other alerts, in a block of its own, written with them under one lock::

    "space": {"warn": {"at": 1800000000.0, "clear": false}}

One that could not be sent is not noted, so a later step tries it again. How much
the open conversations' folders hold is looked at by a program of its own, which is
begun here when it is due and never waited for.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from datetime import datetime, timezone
from typing import Any

from ..core.space import STARTS, WARN, Said, Space, cleared, owed, sent
from .appaddress import FRONT
from .notify import Notification

#: The seconds between two looks at the open conversations' folders.
LOOK_SECONDS = 3600.0
#: The least there are between two, however often the space crosses the limit for starts meanwhile.
SHORTEST_SECONDS = 600.0
#: The block of the alerts' ledger this keeps.
BLOCK = "space"

_TITLE = "invariant: this Mac"
_SUBTITLE = "Free space"
#: What each alert says: a number and what follows, and no name of anything.
_SAYS = {
    WARN: "{free} GB are free on your Mac. Under {starts} GB no new task starts by itself.",
    STARTS: ("Only {free} GB are free on your Mac. No new task starts by itself until {starts} GB "
             "are free."),
}


class SpaceStep:
    """What the watcher asks about the free space, once a step."""

    def __init__(self, read: Callable[[], Space], look: Callable[[], bool] | None = None) -> None:
        """``look`` begins a look at the folders, and says whether that is settled: ``False`` where one
        is still going, and it has to be asked again."""
        self._read = read
        self._look = look
        self._looked: float | None = None
        #: Whether a look is owed since new tasks began to be held.
        self._crossed = False
        self._space = Space()

    def begin(self, now: float) -> None:
        """Read how much is free, for all of this step, and begin a look at the folders when one
        is due: every hour, and at once when new tasks begin to be held, but for that not within
        :data:`SHORTEST_SECONDS` of the last: then once they are over, if they are held still."""
        held = self._space.holds_starts
        self._space = self._read()
        self._crossed = self._space.holds_starts and (self._crossed or not held)
        since = None if self._looked is None else now - self._looked
        due = (since is None or not 0 <= since < LOOK_SECONDS
               or (since >= SHORTEST_SECONDS and self._crossed))
        if self._look is not None and due and self._look():
            self._looked, self._crossed = now, False

    def standing(self) -> Space:
        """The reading of this step."""
        return self._space

    def announce(self, ledger: dict[str, Any], now: float,
                 send: Callable[[Notification], bool]) -> list[dict[str, Any]]:
        """Send the alert that is owed, and note it in ``ledger`` once it was sent; what was sent, as
        the watcher lists its alerts."""
        said = cleared(self._space, _said_in(ledger.get(BLOCK)))
        name, out = owed(self._space, said, now), []
        if name is not None:
            says = _SAYS[name].format(free=self._space.gb, starts=self._space.limits.starts_from)
            if send(Notification(title=_TITLE, subtitle=_SUBTITLE, message=says, sound="Glass",
                                 opens=FRONT)):
                said = sent(said, name, now)
                out.append({
                    "key": f"{BLOCK}|{name}", "project": "this Mac", "subject": _SUBTITLE.lower(),
                    "kind": BLOCK, "severity": "medium", "detail": says, "notified": True,
                    "since": datetime.fromtimestamp(now, timezone.utc).isoformat(timespec="seconds")})
        ledger[BLOCK] = {one: {"at": last.at, "clear": last.clear} for one, last in said.items()}
        return out


def _said_in(block: Any) -> dict[str, Said]:
    """What was said before, of a ledger that can hold anything."""
    found = {}
    for name in (WARN, STARTS):
        one = block.get(name) if isinstance(block, Mapping) else None
        at = one.get("at") if isinstance(one, Mapping) else None
        if isinstance(at, (int, float)) and not isinstance(at, bool):
            found[name] = Said(float(at), one.get("clear") is True)
    return found
