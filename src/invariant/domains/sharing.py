"""The record of what running tasks share, kept and handed out (ADR-046 D13, D14).

A *Mediator* (``patterns.rst#gof.mediator``): two tasks never speak to each other, each speaks
to this. ``core/sharing`` judges and ``domains/telling`` words what each side is told; here
the record is locked, settled and written. Making and taking a patch is ``domains/patches``',
answering a look ``domains/looks``'.

With no batch on there is no record, every method answers from that and nothing is written.
"""

from __future__ import annotations

import shutil
import time
from collections.abc import Callable, Iterator, Mapping
from contextlib import contextmanager
from dataclasses import replace
from pathlib import Path
from typing import Any

from ..core import git
from ..core import sharing as record
from ..core.errors import UsageError
from ..core.parts import Common
from ..core.queue import (
    OPEN_STATES,
    QUEUED,
    STARTED,
    Queue,
    entry_named,
    queue_path,
    read_queue,
    taken_up,
)
from ..core.sharing import (
    ASKS_YOU,
    PATCHES,
    RECORD,
    Reached,
    Sharing,
    Sign,
    TakenUp,
    Task,
)
from ..core.store import LOCK_TIMEOUT_SECONDS
from . import telling
from .landing import Window


class NoBatch(UsageError):
    """This project runs one task at a time now, so nothing is shared."""

    def __init__(self) -> None:
        super().__init__("this project runs its tasks one at a time now, so there is nobody "
                         "to ask: change the file. Nothing was written")


class SharingDomain:
    """One project's shared files, read and written through their lock."""

    def __init__(
        self,
        manifest,
        store,
        sessions,
        *,
        common: Callable[[Any], Common] = lambda manifest: Common(),
        window: Callable[[str], Window | None] = lambda host: None,
        asks: Callable[[str], bool] = lambda session: False,
        clock: Callable[[], float] = time.time,
        lock_timeout: float = LOCK_TIMEOUT_SECONDS,
    ) -> None:
        self.manifest = manifest
        self.store = store
        self.sessions = sessions
        #: The files two tasks of the project may both change.
        self.common = common
        #: What the host knows of a host session's window, by its id.
        self.window = window
        #: Whether a session, by its id, waits on a question it filed (ADR-045 I8).
        self.asks = asks
        self.clock = clock
        self.lock_timeout = lock_timeout

    # -- the record ----------------------------------------------------------------------

    @property
    def on(self) -> bool:
        """Whether there is anything to ask: one look whether a file is there."""
        return self.store.exists(RECORD)

    def look(self) -> Sharing | None:
        """The record as it stands now; ``None`` with no batch on. Writes nothing."""
        found = record.read(self.store)
        return found.settle(self._sign) if found is not None else None

    @contextmanager
    def changing(self) -> Iterator[Sharing]:
        """The record, to change: read and settled under its lock, and written if it changed.

        The one route to a write. The last lock of the three (D13): no other is taken in it,
        and no git runs. An exception leaves the record as it was.
        """
        if not self.on:
            raise NoBatch
        with self.store.lock(RECORD, timeout=self.lock_timeout):
            shared = record.read(self.store)
            if shared is None:
                raise NoBatch
            before = shared.to_dict()
            yield shared.settle(self._sign)
            after = shared.to_dict()
            if after != before:
                self.store.write(RECORD, after)

    def _sign(self, session_id: str) -> Sign:
        session = self.sessions.get(session_id)
        found = record.sign_of(session.to_dict() if session is not None else None)
        if session is None or found.landed or found.ended:
            return found
        host = session.host_session_id
        window = self._window_of(session)
        if host and window.gone:
            return replace(found, waits="has lost its window")
        if self.asks(session.id):
            # It waits for the answer in a command that runs, so its window is no sign.
            return replace(found, waits=ASKS_YOU)
        # A report stands until the next one: a window that is at work again has its answer.
        return replace(found, waits="") if window.working else found

    def _window_of(self, session) -> Window:
        """What is known of a session's window; gone where it never had one."""
        host = session.host_session_id
        found = (self.window(host) if host else None) or Window(gone=not host)
        return replace(found, gone=True) if session.host_ended else found

    def taken_up(self) -> dict[str, TakenUp]:
        """The queued entries a live session somebody started by hand works on, by entry. The
        oracle starts none of them a second time (ADR-046 D7, I8)."""
        queue, found = self._queue(), {}
        for session in self.sessions.live():
            entry = taken_up(queue, session.id, session.name, OPEN_STATES)
            if entry is not None and entry.state == QUEUED:
                found[entry.id] = TakenUp(session.id, session.name, self._window_of(session).gone)
        return found

    def joined(self, shared: Sharing, session) -> Task:
        """The task ``session`` runs; one started by hand is noted here."""
        return shared.joined(session.id, session.name, self.clock())

    def _queue(self) -> Queue:
        return read_queue(queue_path(self.manifest))

    # -- the batch: what the chain step writes ----------------------------------------------

    def begun(self) -> Sharing:
        """The record as a batch switched on now would begin it: the running tasks with their
        parts, and every live session with what it has changed so far (D9, D10). Writes
        nothing."""
        root = Path(self.manifest.root)
        top = git.toplevel(root)
        folder = root.resolve().relative_to(top.resolve()).as_posix() if top else "."
        shared = Sharing.begun(self.clock(), "" if folder == "." else folder,
                               self.common(self.manifest))
        queue = self._queue()
        places = {e.id: n for n, e in enumerate(queue.entries, 1)}
        changed: dict[str, set[str]] = {}
        for session in self.sessions.live():
            entry = taken_up(queue, session.id, session.name)
            if entry is None:
                key = shared.joined(session.id, session.name, session.created).key
            else:
                key = shared.start(entry.id, name=entry.ref, parts=entry.parts,
                                   place=places[entry.id], looking=False, now=session.created,
                                   running=True).key
                shared.bound(key, session.id)
            if session.worktree and Path(session.worktree).is_dir():
                changed[key] = git.changed_since(Path(session.worktree), session.base) or set()
        for key, names in changed.items():
            for name in filter(None, map(shared.inside, sorted(names))):
                shared.reach(key, name)
        return shared.settle(self._sign)

    def switch_on(self) -> None:
        """Begin the record of a batch."""
        if self.on:
            raise UsageError("this project runs its tasks side by side already")
        shared = self.begun()
        with self.store.lock(RECORD, timeout=self.lock_timeout):
            if self.on:
                raise UsageError("this project runs its tasks side by side already")
            self.store.write(RECORD, shared.to_dict())

    def start(self, entry_id: str, place: float | None = None) -> list[str] | None:
        """Note the start of a queue entry, in the write that finds its parts free, or refuse
        it saying what is taken. Its parts; ``None`` for one that has not said them.

        One that has said nothing looks first (D22); one that cannot say runs by itself.
        ``place`` is where the walk has it; its place on the queue without one.
        """
        if not self.on:
            return None
        queue = self._queue()
        entry = queue.find(entry_id)
        common = self.common(self.manifest)
        with self.changing() as shared:
            shared.common = common
            shared.only_kept(e.id for e in queue.entries if e.state in OPEN_STATES)
            shared.start(entry.id, name=entry.ref, parts=entry.parts,
                         place=queue.entries.index(entry) + 1 if place is None else place,
                         looking=not entry.parts and not entry.looked, now=self.clock())
        return list(entry.parts) if entry.parts else None

    def keep(self, places: Mapping[str, float]) -> None:
        """Keep the parts of the entries in ``places``, which do not start now, from what
        stands behind the place each has in the walk; what was kept for any other entry goes
        (D5, I8)."""
        kept = {e.id: Task(name=e.ref, entry=e.id, place=places[e.id],
                           parts=tuple(e.parts) if e.parts else None)
                for e in self._queue().entries if e.id in places}
        with self.changing() as shared:
            shared.keep(kept)

    def follow(self, starts: Mapping[str, str | None]) -> dict[str, list[str] | None]:
        """The starts the ledger follows, by entry, with the session each is bound to. A
        start nobody follows and no session took up is let go. The parts each has now."""
        with self.changing() as shared:
            for entry, session in starts.items():
                if session:
                    shared.bound(entry, session)
            shared.unfollowed(starts)
            return {key: list(task.parts) if task.parts is not None else None
                    for key, task in shared.tasks.items() if key in starts}

    def close(self) -> None:
        """The batch is over: the record and the patches go."""
        if not self.on:
            return
        with self.store.lock(RECORD, timeout=self.lock_timeout):
            self.store.delete(RECORD)
        shutil.rmtree(Path(self.store.root) / PATCHES, ignore_errors=True)

    def take_up(self, session, name: str) -> Task | None:
        """The task ``session`` took up, read from the name it was started under, as
        ``session start``'s warning reads it, or from the chain's mark; ``None`` for none."""
        if not self.on:
            return None
        queue = self._queue()
        entry = entry_named(queue, name, STARTED) or taken_up(queue, session.id, session.name)
        if entry is None:
            return None
        with self.changing() as shared:
            task = shared.tasks.get(entry.id)
            if task is None or task.session is not None:
                return None
            shared.bound(entry.id, session.id)
            return shared.tasks[entry.id]

    # -- the guard -------------------------------------------------------------------------------

    def reach(self, session, target: Path) -> Reached | None:
        """What an edit of ``target`` by ``session`` comes to, a first change noted in the
        same write (D13); ``None`` with no batch on or outside the session's own worktree."""
        if not self.on or not session.worktree:
            return None
        with self.changing() as shared:
            name = shared.name_in(session.worktree, target)
            if name is None:
                return None
            return shared.reach(self.joined(shared, session).key, name)

    # -- telling each side (D14) --------------------------------------------------------------

    def news(self, session_id: str) -> list[str]:
        """What the running turn of ``session_id`` has not heard yet. Told once."""
        return self._tell(session_id, telling.unheard)

    def turn_lines(self, session_id: str) -> list[str]:
        """What a turn of ``session_id`` begins with: what it has not heard yet, what still
        needs its answer, and what it has to say about its own files."""
        if not self.on:
            return []
        lines = self._tell(session_id, lambda shared, key: [
            m for m in telling.matters(shared, key)
            if m.owed or m in telling.unheard(shared, key)])
        shared = self.look()
        task = shared.task_of(session_id) if shared is not None else None
        return [*lines, *([] if task is None else telling.own_words(task))]

    def _tell(self, session_id: str,
              which: Callable[[Sharing, str], list[telling.Matter]]) -> list[str]:
        shared = self.look() if self.on else None
        task = shared.task_of(session_id) if shared is not None else None
        if task is None or not telling.matters(shared, task.key):
            return []
        with self.changing() as shared:
            told = which(shared, task.key) if task.key in shared.tasks else []
            telling.heard(shared, told)
        return [m.text for m in told]

    def line_for(self, session_id: str) -> telling.Line | None:
        """What to type into the quiet window of ``session_id``, marked as typed before it
        is, so that each thing is typed once."""
        shared = self.look() if self.on else None
        task = shared.task_of(session_id) if shared is not None else None
        if task is None or not telling.to_type(shared, task.key):
            return None
        with self.changing() as shared:
            news = telling.to_type(shared, task.key) if task.key in shared.tasks else []
            telling.typed(shared, news)
        return telling.line_of(news) if news else None

    # -- the landing (D15) --------------------------------------------------------------------

    def lands_after(self, session_id: str) -> tuple[str, ...]:
        """The tasks that have to land before ``session_id`` does, each with what it waits
        for itself; none with no batch on."""
        shared = self.look() if self.on else None
        task = shared.task_of(session_id) if shared is not None else None
        return tuple(shared.waits_words(task.key)) if task is not None else ()

    def shared_files(self, session_id: str) -> frozenset[str]:
        """The files ``session_id`` shared with another task."""
        shared = self.look() if self.on else None
        task = shared.task_of(session_id) if shared is not None else None
        return frozenset(shared.shared_with(task.key)) if task is not None else frozenset()

    def status(self, session_id: str) -> dict[str, Any] | None:
        """How ``session_id`` stands in the batch; ``None`` where it is in none."""
        shared = self.look() if self.on else None
        task = shared.task_of(session_id) if shared is not None else None
        if task is None:
            return None
        return {"task": task.key, "name": task.name,
                "parts": list(task.parts) if task.parts is not None else None,
                "looking": task.looking, "after": [t.name for t in shared.before(task.key)],
                "waits": shared.waits_words(task.key),
                "to_answer": [m.patch for m in telling.matters(shared, task.key) if m.owed]}
