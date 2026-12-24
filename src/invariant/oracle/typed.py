"""What the oracle typed into a window by itself (ADR-045 I8).

``<oracle home>/oracle/typed.json``: the fingerprint of each line and when it
was last typed. A question answered in its window is answered by what a person
typed there, and to the host a line the oracle typed looks the same. So every
line of the oracle's own (the health check, a queue's line, the pointer to an
answer, a new conversation's first message) is noted here **before** it is
typed, and no answer is ever read from one. A message the user sent from their
phone is not noted: a person wrote it.

The fingerprint is the host's own of a submitted prompt, handed in, so that
the two are compared like with like; no line is kept. A Repository
(``patterns.rst#enterprise.repository``).
"""

from __future__ import annotations

import time
from collections.abc import Callable
from pathlib import Path

from ..core.errors import StateError
from .index import HomeStore

FILE = "oracle/typed.json"
#: How many different lines are kept. The oracle has a handful of its own, and
#: one for each conversation it opened.
KEPT = 500

#: Types a line into a terminal, and says what became of it: a word and why.
Typer = Callable[[str, str], tuple[str, str]]


class TypedLines:
    """The lines the oracle typed by itself, as fingerprints."""

    def __init__(self, home: Path, digest: Callable[[str], str],
                 clock: Callable[[], float] = time.time) -> None:
        self.store = HomeStore(home)
        self.digest = digest
        self.clock = clock

    def note(self, line: str) -> None:
        """Keep that ``line`` is about to be typed, or :class:`StateError`."""
        with self.store.locked(FILE) as held:
            lines = held.get("lines")
            lines = lines if isinstance(lines, dict) else {}
            said = self.digest(line)
            lines.pop(said, None)
            lines[said] = self.clock()
            held["lines"] = dict(list(lines.items())[-KEPT:])

    def has(self, line: str) -> bool:
        """Whether the oracle ever typed ``line``. A file that cannot be read
        raises: then nobody knows, and nothing counts as a person's."""
        held = self.store.read(FILE)
        if held is None:
            return False
        lines = held.get("lines") if isinstance(held, dict) else None
        if not isinstance(lines, dict):
            raise StateError(f"{FILE} does not say what was typed")
        return self.digest(line) in lines

    def noting(self, typer: Typer) -> Typer:
        """``typer``, which types nothing it could not note first."""
        def typed(tty: str, line: str) -> tuple[str, str]:
            try:
                self.note(line)
            except StateError as exc:
                return "failed", str(exc)
            return typer(tty, line)

        return typed
