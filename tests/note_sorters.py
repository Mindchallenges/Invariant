"""A project's line as the notebook meets it (ADR-045 I24B): what stands in for ``LineSorter``
in the tests of the notes, and the line itself, held to the same cases by ``test_note_wiring``.
"""

from __future__ import annotations

from invariant.core.errors import StateError
from invariant.core.queue import DONE, FAILED, QUEUED, STARTED


class StandIn:
    """``Sorter`` over a list in memory. ``shut`` makes the line one that cannot be used."""

    def __init__(self) -> None:
        self.entries: dict[str, dict[str, str]] = {}
        self.shut = False
        self._next = 1

    def hand(self, project: str) -> str:
        self._open()
        line = self.entries.setdefault(project, {})
        for entry, state in line.items():
            if state in (QUEUED, STARTED):
                return entry
        entry, self._next = f"Q{self._next}", self._next + 1
        line[entry] = QUEUED
        return entry

    def stands(self, project: str, entry: str) -> str | None:
        self._open()
        return self.entries.get(project, {}).get(entry)

    def _open(self) -> None:
        if self.shut:
            raise StateError("the line cannot be used")

    # -- what the line does by itself ---------------------------------------------------

    def goes(self, project: str, entry: str, state: str) -> None:
        assert state in (QUEUED, STARTED, DONE, FAILED)
        self.entries[project][entry] = state

    def takes_off(self, project: str, entry: str) -> None:
        del self.entries[project][entry]
