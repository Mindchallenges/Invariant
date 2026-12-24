"""When each start of the chain ended (ADR-045 D3, I5).

The ledger keeps a project's last hundred starts and drops the rest, so what a
line says of a finished task, the day and how long it took, is kept here as
well: one line an end, appended to ``<oracle home>/oracle/history/<name>.jsonl``,
``<name>`` the first 16 hex digits of the SHA-256 of the project's key. The
file is machine-local, its owner's alone, and derived: it holds no work, so
losing it loses times and nothing else (ADR-007 D9).

**Writing never fails its caller.** An end is told from inside the chain's
step, under the ledger's lock and before the ledger is written, so an end may
be told twice when that write fails, and :meth:`History.note` logs what it
cannot keep. **Reading takes the last line of a start,** passes over a line it
cannot read, and so is right after both.

:class:`History` is a Repository (``patterns.rst#enterprise.repository``) of
:class:`Ended` values.
"""

from __future__ import annotations

import hashlib
import json
import sys
from collections.abc import Callable, Mapping
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from ..core.errors import StateError
from .home import append_private

HISTORY_DIR = "oracle/history"
VERSION = 1


@dataclass(frozen=True)
class Ended:
    """One start's end. ``how`` is the ledger's outcome; times are seconds
    since 1970, ``started`` ``None`` where the ledger did not say."""

    project: str
    start: str
    entry: str | None
    ref: str | None
    session: str | None
    started: float | None
    ended: float
    how: str


def _say(text: str) -> None:
    print(text, file=sys.stderr, flush=True)


class History:
    """Every project's ends, under one oracle home."""

    def __init__(self, home: Path, log: Callable[[str], None] = _say) -> None:
        self._folder = Path(home) / HISTORY_DIR
        self._log = log

    def path(self, project: str) -> Path:
        name = hashlib.sha256(project.encode("utf-8")).hexdigest()[:16]
        return self._folder / f"{name}.jsonl"

    def note(self, project: str, start: Mapping[str, Any], how: str, now: float) -> None:
        """Keep that the ledger's ``start`` ended ``now``, as ``how``."""
        ended = Ended(project, str(start.get("id")), start.get("entry"), start.get("ref"),
                      start.get("session"), _number(start.get("at_epoch")), now, how)
        path = self.path(project)
        line = json.dumps({"v": VERSION, **asdict(ended)}, sort_keys=True) + "\n"
        try:
            append_private(path, line if _whole(path) else "\n" + line)
        except (OSError, StateError) as exc:
            self._log(f"oracle: when {ended.start} ended was not kept: {exc}")

    def read(self, project: str) -> tuple[Ended, ...]:
        """The project's ends as they were last told, in the order of the file."""
        try:
            lines = self.path(project).read_bytes().splitlines()
        except OSError:
            return ()
        found: dict[str, Ended] = {}
        for line in lines:
            ended = _parsed(line, project)
            if ended is not None:
                found.pop(ended.start, None)
                found[ended.start] = ended
        return tuple(found.values())

    def of(self, project: str) -> dict[str, Ended]:
        """Each entry's newest end: one yielded and started again has several."""
        newest: dict[str, Ended] = {}
        for ended in sorted(self.read(project), key=lambda e: e.ended):
            if ended.entry is not None:
                newest[ended.entry] = ended
        return newest


def _number(value: Any) -> float | None:
    return (float(value) if isinstance(value, (int, float)) and not isinstance(value, bool)
            else None)


def _whole(path: Path) -> bool:
    """Whether the file's last line is ended, or there is none: after a write cut
    short the next one begins a line of its own."""
    try:
        with path.open("rb") as handle:
            handle.seek(-1, 2)
            return handle.read(1) == b"\n"
    except OSError:
        return True


def _parsed(line: bytes, project: str) -> Ended | None:
    try:
        said = json.loads(line)
    except ValueError:
        return None
    if (not isinstance(said, dict) or said.get("v") != VERSION
            or said.get("project") != project or not isinstance(said.get("start"), str)):
        return None
    ended = _number(said.get("ended"))
    if ended is None:
        return None
    return Ended(project, said["start"], said.get("entry"), said.get("ref"), said.get("session"),
                 _number(said.get("started")), ended, str(said.get("how")))
