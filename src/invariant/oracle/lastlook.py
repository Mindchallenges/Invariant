"""Where the app's document of the machine comes from (DEC_ADR_050_D2).

The watcher scans every registered project every few seconds and writes the assessed document
down (``oracle/watcher``). :class:`LastLook` hands that out while it will do: whole, made by the
same build as this process runs, begun not long ago, and later than what the caller names. Where
it will not, it scans, by the function it is handed.

A document is as old as its scan's *beginning*, so nothing in it is older than a :class:`Look`
says. The watcher asks the checkpoints in the background (``oracle/gates``), and a first scan here
has no answer of them yet: such a row takes over the last one known, marked as an earlier answer
where the task has moved since, which is what the cache itself says of one.

It chooses between two sources and names no pattern. A :class:`Look` is a value object
(``patterns.rst#domain.value-object``). Nothing here writes.
"""

from __future__ import annotations

import json
import time
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from ..core import kept
from .watcher import SNAPSHOT_FILE, SNAPSHOT_VERSION

#: The watcher's look will do for this long, in seconds. A tick of a busy Mac takes many, and a
#: second scan beside it would only make both slower.
USABLE = 30.0
#: How often this process scans for itself where nobody keeps watch.
OWN = 5.0
#: What an answer about the checkpoints is of (``gates.fingerprint``).
_ANSWERED_FOR = ("state", "heartbeat", "pipeline")


@dataclass(frozen=True)
class Look:
    """The assessed document, and when its scan began."""

    document: Mapping[str, Any]
    at: float


class LastLook:
    """``home`` is Oracle's folder, ``scan`` reads the machine now, and ``build`` is the digest
    of what this process runs."""

    def __init__(self, home: Path, scan: Callable[[], Mapping[str, Any]], *, build: str,
                 clock: Callable[[], float] = time.time) -> None:
        self._file = home / SNAPSHOT_FILE
        self._scan = scan
        self._build = build
        self._clock = clock
        self._stamp: kept.Stamp | None = None
        self._last: Look | None = None

    def take(self, after: float) -> Look:
        """A document whose scan began later than ``after``."""
        seen = self._usable()
        if seen is not None and seen.at > after:
            return seen
        began = self._clock()
        return Look(self._answered(self._scan()), began)

    def due(self, since: float) -> bool:
        """Whether there is more to see than in a document that began at ``since``: the watcher
        looked again, or nobody keeps watch and it is time for a scan."""
        seen = self._usable()
        return seen.at > since if seen is not None else self._clock() - since >= OWN

    def prepare(self) -> None:
        """Scan once for itself, where so far the watcher did. What is read once for as long as it
        stays the same (``core/kept``) is then there when somebody does something, and only a scan of
        this process will do."""
        if self._usable() is not None:
            self._scan()

    def _usable(self) -> Look | None:
        seen = self._watched()
        return seen if seen is not None and 0 <= self._clock() - seen.at <= USABLE else None

    def _watched(self) -> Look | None:
        """What the watcher wrote last, however old; read again only when its file changed."""
        try:
            stamp = kept.stamp(self._file)
            if stamp is None or stamp != self._stamp:
                self._last = _look(json.loads(self._file.read_text("utf-8")), self._build)
                self._stamp = stamp
        except (OSError, ValueError):
            self._last = self._stamp = None
        return self._last

    def _answered(self, document: Mapping[str, Any]) -> Mapping[str, Any]:
        """``document`` with the last answers about the checkpoints where it has none."""
        before = self._watched()
        if before is None:
            return document
        known = {_whose(project, row): row for project in before.document["projects"]
                 for row in project.get("rows") or () if row.get("session_id") and row.get("gates")}

        def filled(project: Mapping[str, Any], row: Mapping[str, Any]) -> Mapping[str, Any]:
            was = known.get(_whose(project, row)) if row.get("gates") is None else None
            if was is None:
                return row
            moved = any(row.get(name) != was.get(name) for name in _ANSWERED_FOR)
            return {**row, "gates": {**was["gates"], "stale": moved or bool(was["gates"].get("stale"))}}

        return {**document, "projects": [
            {**project, "rows": [filled(project, row) for row in project.get("rows") or ()]}
            for project in document.get("projects") or ()]}


def _whose(project: Mapping[str, Any], row: Mapping[str, Any]) -> tuple[Any, Any]:
    return (project.get("project") or {}).get("key"), row.get("session_id")


def _look(raw: Any, build: str) -> Look | None:
    """``raw`` as a look, ``None`` where it is of another shape or another build."""
    if not isinstance(raw, dict) or raw.get("version") != SNAPSHOT_VERSION:
        return None
    made_by, at = raw.get("build"), raw.get("now")
    if not isinstance(made_by, dict) or made_by.get("digest") != build:
        return None
    if isinstance(at, bool) or not isinstance(at, (int, float)) or not isinstance(raw.get("projects"), list):
        return None
    return Look(raw, float(at))
