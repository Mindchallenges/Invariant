"""A task says which files it changes, before it changes any (ADR-046 D22).

``session parts``: the entry on the queue and the holding in ``sharing.json`` are written in one
go, under the queue's lock and then the shared files'. ``core/sharing`` judges what is free,
``domains/queue`` vets the parts and writes the entry, and the session of a task that is put back
is ended once both locks are free. The chain's step then puts the entry back, as it does for
every session set aside before any work (ADR-027 D73).
"""

from __future__ import annotations

import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Any

from ..core.errors import UsageError
from ..core.queue import taken_up
from ..core.sharing import ALONE, KEEP, NOT_YET, PUT_BACK, Answer, Sharing, Task

#: How often a session that waits for a look above it asks again.
ASK_SECONDS = 2.0


class _NotYet(Exception):
    """A look above has to answer first: both records stay as they are."""

    def __init__(self, answer: Answer) -> None:
        super().__init__(answer.kind)
        self.answer = answer


@dataclass(frozen=True)
class Said:
    """What saying its files came to for a session (a value)."""

    answer: Answer
    #: The entry it is about.
    entry: str
    #: What was found of its parts.
    told: tuple[str, ...] = ()


class LooksDomain:
    """The one answer a looking task gives."""

    def __init__(self, sharing, queue: Callable[[], Any], sessions,
                 sleep: Callable[[float], None] = time.sleep) -> None:
        self.sharing = sharing
        #: Asked for each time: a queue that moved is written where it is now.
        self.queue = queue
        self.sessions = sessions
        self.sleep = sleep

    def say(self, session, parts: Sequence[str] | None, unknown: str | None,
            minutes: float) -> Said:
        """Say that ``session``'s task changes ``parts``, or in ``unknown`` why nobody can
        tell. Waits at most ``minutes`` for the looks above it."""
        until = self.sharing.clock() + minutes * 60
        while True:
            said = self._once(session, parts, unknown)
            left = until - self.sharing.clock()
            if said.answer.kind != NOT_YET or left <= 0:
                break
            self.sleep(min(ASK_SECONDS, max(left, 0.01)))
        if said.answer.kind == PUT_BACK:
            self.sessions.set_aside(session.id, "put back on the queue: its files are taken")
        return said

    def _once(self, session, parts: Sequence[str] | None, unknown: str | None) -> Said:
        shared = self.sharing.look() if self.sharing.on else None
        task = (shared.task_of(session.id) or self.sharing.take_up(session, session.name)
                if shared is not None else None)
        if task is not None and task.put_back:
            # Its session could not be ended the last time: that is all that is left.
            return Said(Answer(PUT_BACK, task.parts), task.key)
        queue = self.queue()
        entry = self._entry_of(session, shared, task, queue)

        def decide(changes: Sequence[str] | None, write: Callable[[], None]) -> Answer:
            if shared is None:
                write()
                return (Answer(ALONE) if changes is None else Answer(KEEP, tuple(changes)))
            with self.sharing.changing() as now:
                answer = now.answer(entry, changes, self.sharing.clock())
                if answer.kind == NOT_YET:
                    raise _NotYet(answer)
                # The entry first: parts on it hold nothing, should this die right here.
                write()
            return answer

        try:
            answer = queue.say_started(entry, parts, unknown, decide)
        except _NotYet as waits:
            answer = waits.answer
        return Said(answer, entry, tuple(queue.told))

    @staticmethod
    def _entry_of(session, shared: Sharing | None, task: Task | None, queue) -> str:
        if task is not None and task.entry is not None:
            return task.entry
        entry = taken_up(queue.list(), session.id, session.name)
        if entry is None or shared is not None:
            raise UsageError(
                f"session {session.name} runs no entry of the queue, so nobody waits for it to "
                f"say its files: it holds what it changes first. Nothing was written")
        return entry.id
