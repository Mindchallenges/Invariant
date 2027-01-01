"""One heavy run at a time on this machine, for all projects (ADR-046 D18).

Tests, coverage and builds use every core, so two at once make each other slow
and make tests fail that are right. The turn is a lock file in invariant's own
folder: whoever holds it runs, everyone else waits and says so.

Who keeps the file open decides when the turn is free. Only the command that
took it does, and the watcher ``domains/heavyrun`` puts beside it; never what
the command starts, since a build daemon left behind would hold the turn of
every project for ever (DEC_ADR_046_I5).

A run inside a run goes ahead. It is known by the mark in its environment, the
word the holder wrote into the lock file, and a mark counts only while that
file is locked and has that word, so what outlives its run waits like anyone.

Three files' worth of locks, each free the moment its holder is gone:

* ``turn``: the turn, and in it which run has it.
* ``door``: held for one look at ``turn`` or one line written to it. Without
  it the word of a killed holder could be read as the next one's.
* ``waiting/<word>``: one per command that waits, locked by it while it lives.

What the machine lacks for any such run (ADR-051 D8) is waited for before the
turn, so nobody behind it waits with it, and asked again once the turn is had.
What that is, is not known here: the question is handed in.
"""

from __future__ import annotations

import functools
import json
import os
import time
import uuid
from collections.abc import Callable, Iterator, Mapping
from contextlib import AbstractContextManager, contextmanager, suppress
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Protocol, runtime_checkable

from .errors import TurnNotReached

#: The environment variable that tells a run it is inside another one.
MARK = "INVARIANT_HEAVY_RUN"

#: How long a command waits: below the ten minutes an agent's shell lasts.
PATIENCE_SECONDS = 9 * 60
#: How often somebody who waits looks, and how often it says so.
LOOK_SECONDS = 0.5
SAY_SECONDS = 30.0

#: How long a reader tries the door. It is held for one look at a time.
_DOOR_SECONDS = 2.0


@dataclass(frozen=True)
class Run:
    """A heavy run, in the words of whoever starts it
    (``patterns.rst#domain.value-object``): ``what`` it is, ``of`` which task
    or project, and the ``session`` and ``project`` it belongs to."""

    what: str
    of: str = ""
    session: str = ""
    project: str = ""

    @property
    def named(self) -> str:
        return f"{self.what} of {self.of}" if self.of else self.what


@dataclass(frozen=True)
class Lack:
    """What the machine lacks for a heavy run (``patterns.rst#domain.value-object``): what is said
    while a run ``waits`` for it, and once the wait ``ended`` with nothing run."""

    waits: str
    ended: str


#: Stands for a holder whose own words cannot be read.
_SOMEBODY = Run("another heavy run")


@dataclass(frozen=True)
class Standing:
    """A run that has the turn or waits for it, and for how many seconds
    (``patterns.rst#domain.value-object``)."""

    run: Run
    seconds: float

    @property
    def said(self) -> str:
        return f"{self.run.named}, {lasting(self.seconds)} so far"

    def to_dict(self) -> dict[str, Any]:
        return {"what": self.run.what, "of": self.run.of, "session": self.run.session,
                "project": self.run.project, "seconds": round(self.seconds, 1)}


@dataclass(frozen=True)
class State:
    """Who has the turn and who waits, longest first
    (``patterns.rst#domain.value-object``)."""

    running: Standing | None = None
    waiting: tuple[Standing, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        return {"running": self.running.to_dict() if self.running else None,
                "waiting": [standing.to_dict() for standing in self.waiting]}

    def lines(self) -> list[str]:
        """The whole machine's, for ``oracle chain status``; none when nothing runs."""
        if self.running is None:
            return []
        return [f"heavy runs: {self.running.said}",
                *(f"  waits: {standing.said}" for standing in self.waiting)]

    def of_session(self, session: str) -> str | None:
        """What one session's own run does about the turn, or ``None``."""
        if self.running is None or not session:
            return None
        if self.running.run.session == session:
            running = self.running
            return f"has the turn: {running.run.what}, {lasting(running.seconds)} so far"
        mine = next((s for s in self.waiting if s.run.session == session), None)
        return _waits_for(self.running.run, mine.seconds) if mine else None


@dataclass(frozen=True)
class Holding:
    """What a run has while it runs (``patterns.rst#domain.value-object``):
    what its programs carry in their environment, and the open lock file, or
    ``None`` where it holds none (inside another run, or with no lock to be had)."""

    env: Mapping[str, str] = field(default_factory=dict)
    lock: int | None = None

    def running(self, run: Callable[..., Any]) -> Callable[..., Any]:
        """``run``, told about this holding where there is one to be told of:
        beside a real turn it takes the holding as ``held``."""
        return run if self.lock is None else functools.partial(run, held=self)


NOT_HELD = Holding()


@runtime_checkable
class Turn(Protocol):
    """What a domain asks of a turn, whichever it was handed
    (``patterns.rst#enterprise.dependency-injection``): to hold it for one run,
    waiting for it first. ``TurnNotReached`` where the wait ends before that."""

    def taken(self, run: Run) -> AbstractContextManager[Holding]: ...


class NoTurn:
    """The turn that is always free (``patterns.rst#domain.null-object``): it
    waits for nobody and writes nothing."""

    @contextmanager
    def taken(self, run: Run) -> Iterator[Holding]:
        yield NOT_HELD


class HeavyTurn:
    """The turn all projects on this machine share, kept in ``folder``.

    ``patience`` is how long :meth:`taken` waits, in seconds, ``None`` for as
    long as it takes; ``say`` is given each line about the wait; ``environ``
    is where a mark is looked for. ``lacking`` is what the machine lacks for any
    run, ``None`` with nothing lacking. For that nobody waits longer than the
    usual patience, one that waits for its turn without an end included.
    """

    def __init__(
        self,
        folder: Path,
        *,
        patience: float | None = PATIENCE_SECONDS,
        say: Callable[[str], None] = lambda line: None,
        environ: Mapping[str, str] | None = None,
        clock: Callable[[], float] = time.time,
        pause: Callable[[float], None] = time.sleep,
        lacking: Callable[[], Lack | None] = lambda: None,
    ) -> None:
        self.folder = Path(folder)
        self.patience = patience
        self.say = say
        self.environ = os.environ if environ is None else environ
        self.clock = clock
        self.pause = pause
        self.lacking = lacking

    @contextmanager
    def taken(self, run: Run) -> Iterator[Holding]:
        """Hold the turn for ``run``, waiting for it first.

        ``TurnNotReached`` when the patience ends. A lock that cannot be made
        lets the run go ahead, which is said: the turn spares the machine and
        protects no data.
        """
        try:
            held = self._reached(run)
        except OSError as exc:
            self.say(f"this run does not wait for other heavy runs, nor they for it: "
                     f"{self.folder} cannot be used ({exc})")
            held = NOT_HELD
        try:
            yield held
        finally:
            if held.lock is not None:
                _give_back(held.lock)

    def _reached(self, run: Run) -> Holding:
        """The turn, with nothing lacking. The patience is one for both waits."""
        self.folder.mkdir(parents=True, exist_ok=True)
        since = self.clock()
        while True:
            self._nothing_lacks(since)
            held = self._in_turn(run, since)
            if held.lock is None or self.lacking() is None:
                return held
            _give_back(held.lock)

    def _nothing_lacks(self, since: float) -> None:
        """Wait until the machine lacks nothing, standing in nobody's way. ``TurnNotReached`` when
        the patience ends, which began at ``since``, or here for a turn without an end."""
        lack = self.lacking()
        if lack is None or self._inside():
            return
        patience, began = self.patience, since
        if patience is None:
            patience, began = PATIENCE_SECONDS, self.clock()
        said = None
        while lack is not None:
            waited = self.clock() - began
            if said is None or waited - said >= SAY_SECONDS:
                self.say(f"{lack.waits}; {lasting(waited)} so far")
                said = waited
            if waited >= patience:
                raise TurnNotReached(lack.ended)
            self.pause(LOOK_SECONDS)
            lack = self.lacking()

    def _inside(self) -> bool:
        """Whether this is started by the run that has the turn now."""
        mark = self.environ.get(MARK)
        if not mark or not (self.folder / "turn").is_file():
            return False
        with _behind_the_door(self.folder) as inside:
            if not inside:
                return False
            lock = _open(self.folder / "turn")
            try:
                return not _lock(lock) and _read(lock).get("mark") == mark
            finally:
                os.close(lock)

    def _in_turn(self, run: Run, since: float) -> Holding:
        found = self._look(run)
        if isinstance(found, Holding):
            return found
        said, stood = None, self.clock()
        with waits(self.folder, run, stood):
            while True:
                waited = self.clock() - stood
                if said is None or waited - said >= SAY_SECONDS:
                    self.say(_waits_for(found, waited))
                    said = waited
                if self.patience is not None and self.clock() - since >= self.patience:
                    raise TurnNotReached(
                        f"not run, another heavy run is going ({found.named}); run it again")
                self.pause(LOOK_SECONDS)
                found = self._look(run)
                if isinstance(found, Holding):
                    return found

    def _look(self, run: Run) -> Holding | Run:
        """The turn, if it is free or this is inside it; else who has it."""
        with _behind_the_door(self.folder) as inside:
            if not inside:
                return _SOMEBODY
            lock = _open(self.folder / "turn")
            try:
                if not _lock(lock):
                    entry = _read(lock)
                    os.close(lock)
                    mark = self.environ.get(MARK)
                    return NOT_HELD if mark and entry.get("mark") == mark else _run_of(entry)
                word = uuid.uuid4().hex
                _write(lock, run, self.clock(), word)
            except BaseException:
                with suppress(OSError):
                    os.close(lock)
                raise
            return Holding({MARK: word}, lock)


@contextmanager
def waits(folder: Path, run: Run, since: float | None = None) -> Iterator[None]:
    """Say in ``folder`` that ``run`` waits, for as long as this lasts.

    The file is locked before it gets its name, so no reader ever finds one
    that nobody holds but its owner is just about to.
    """
    place = Path(folder) / "waiting"
    place.mkdir(parents=True, exist_ok=True)
    word = uuid.uuid4().hex
    unnamed, named = place / f".{word}", place / word
    lock = _open(unnamed)
    try:
        _lock(lock)
        _write(lock, run, time.time() if since is None else since, word)
        os.replace(unnamed, named)
        yield
    finally:
        for path in (unnamed, named):
            path.unlink(missing_ok=True)
        os.close(lock)


def state(folder: Path) -> State:
    """Who has the turn and who waits; nobody where that cannot be read.

    Makes nothing that is not there. A waiter's file that nobody holds is
    what a killed one left, and is removed.
    """
    folder = Path(folder)
    try:
        if not (folder / "turn").is_file():
            return State()
        now = time.time()
        running = _running(folder, now)
        waiting = _waiting(folder / "waiting", now) if running is not None else ()
        return State(running, waiting)
    except OSError:
        return State()


def _running(folder: Path, now: float) -> Standing | None:
    with _behind_the_door(folder) as inside:
        if not inside:
            return None
        lock = _open(folder / "turn")
        try:
            return None if _lock(lock) else _standing(_read(lock), now)
        finally:
            os.close(lock)


def _waiting(place: Path, now: float) -> tuple[Standing, ...]:
    found = []
    for path in place.iterdir() if place.is_dir() else ():
        if path.name.startswith("."):
            continue
        try:
            lock = os.open(path, os.O_RDWR | os.O_CLOEXEC)
        except FileNotFoundError:
            continue
        try:
            if _lock(lock):
                path.unlink(missing_ok=True)
            else:
                found.append(_standing(_read(lock), now))
        finally:
            os.close(lock)
    return tuple(sorted(found, key=lambda standing: -standing.seconds))


# -- the words -----------------------------------------------------------------


def _waits_for(run: Run, seconds: float) -> str:
    return f"waits for {run.named}, {lasting(seconds)} so far"


def lasting(seconds: float) -> str:
    """``40 seconds``, ``2 minutes``, ``1 hour 5 minutes``."""
    whole = max(0, int(seconds))
    if whole < 60:
        return _counted(whole, "second")
    hours, minutes = divmod(whole // 60, 60)
    parts = [_counted(hours, "hour")] if hours else []
    return " ".join([*parts, *([_counted(minutes, "minute")] if minutes or not hours else [])])


def _counted(number: int, unit: str) -> str:
    return f"{number} {unit}{'' if number == 1 else 's'}"


# -- the files -----------------------------------------------------------------


def _open(path: Path) -> int:
    # Not inherited by what this process starts: the watcher alone is handed it.
    return os.open(path, os.O_RDWR | os.O_CREAT | os.O_CLOEXEC, 0o600)


def _lock(lock: int) -> bool:
    """Whether ``lock`` is this process's now. Never waits. ``OSError`` where
    the system or the disk has no such lock."""
    try:
        import fcntl
    except ImportError as exc:
        raise OSError("this system has no such lock") from exc
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        return False
    return True


@contextmanager
def _behind_the_door(folder: Path) -> Iterator[bool]:
    """The door locked for one look, and whether it was: somebody else's look
    takes no time, unless that process was stopped in the middle of it."""
    door = _open(folder / "door")
    try:
        deadline = time.monotonic() + _DOOR_SECONDS
        inside = _lock(door)
        while not inside and time.monotonic() < deadline:
            time.sleep(0.01)
            inside = _lock(door)
        yield inside
    finally:
        os.close(door)


def _give_back(lock: int) -> None:
    """End the holding, whoever else has the file open: the watcher may."""
    import fcntl

    with suppress(OSError):
        os.ftruncate(lock, 0)
    with suppress(OSError):
        fcntl.flock(lock, fcntl.LOCK_UN)
    os.close(lock)


def _write(lock: int, run: Run, since: float, word: str) -> None:
    text = json.dumps({"mark": word, "since": since, "what": run.what, "of": run.of,
                       "session": run.session, "project": run.project, "pid": os.getpid()})
    os.ftruncate(lock, 0)
    os.pwrite(lock, text.encode("utf-8"), 0)


def _read(lock: int) -> Mapping[str, Any]:
    try:
        entry = json.loads(os.pread(lock, 65536, 0).decode("utf-8"))
    except ValueError:
        return {}
    return entry if isinstance(entry, Mapping) else {}


def _run_of(entry: Mapping[str, Any]) -> Run:
    if not entry.get("what"):
        return _SOMEBODY
    return Run(*(str(entry.get(key) or "") for key in ("what", "of", "session", "project")))


def _standing(entry: Mapping[str, Any], now: float) -> Standing:
    since = entry.get("since")
    return Standing(_run_of(entry), max(0.0, now - since) if isinstance(since, (int, float)) else 0.0)
