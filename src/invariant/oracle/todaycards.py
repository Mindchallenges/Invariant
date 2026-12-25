"""The two counts that only today's page has a screen for (ADR-045 I5, I14).

How many landings the reviews show and how many leftovers there are: both ask for
nothing, and each opens today's page. They end when the app has a screen for them
(I26). What waits on a task has its card from the feature ``oracle-sessions``, and
what is the Mac's own from ``oracle/hostcards``. Pure over the reads, so no pattern
is named.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from typing import Any

from ..core.errors import InvariantError
from . import panel, slots
from .contract.shared import Count, Opens
from .reads import Reads

#: The contribution's id. It has no screen and no plug-in of the app.
FEATURE = "today"


class TodayCards:
    """The counts, from today's page's own reads. ``document`` is the scan's document
    the reads were made of and ``landings`` the reviews' read; one that raises an
    :class:`InvariantError` is no count."""

    def __init__(self, document: Callable[[], Mapping[str, Any]],
                 landings: Callable[[], Mapping[str, Any]] | None = None) -> None:
        self._document = document
        self._landings = landings

    def contribution(self) -> slots.Contribution:
        return slots.Contribution(FEATURE, counts=self.counts)

    def counts(self, reads: Reads) -> Sequence[Count]:
        found = []
        landed = self._landed()
        if landed is not None:
            found.append(landed)
        left = _leftovers(self._document())
        if left:
            found.append(Count("leftovers", f"{_many(left, 'leftover')}, nothing is asked",
                               Opens("today", "leftovers", {})))
        return found

    def _landed(self) -> Count | None:
        try:
            read = self._landings() if self._landings is not None else None
        except InvariantError:
            return None
        n = len((read or {}).get("landings") or ())
        if not n:
            return None
        return Count("landings", f"{_many(n, 'landing')} in {_many(read['days'], 'day')}",  # type: ignore[index]
                     Opens("today", "reviews", {}))


def _leftovers(document: Mapping[str, Any]) -> int:
    return sum(1 for project in document.get("projects") or () for row in project.get("rows") or ()
               if panel.group_of(dict(row)) == panel.LEFTOVERS)


def _many(n: int, one: str) -> str:
    return f"{n} {one}" if n == 1 else f"{n} {one}s"
