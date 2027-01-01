"""What the commands, the hook, the watcher and the page need of the free space, put
together once (ADR-051 D8, D11, I1).

Beside ``cli/main.py`` rather than in it, since all of them are wired from the same
pieces. :func:`disk` is the one place that names the real file system. Run as
``python -m invariant.cli.space_wiring`` this is the program that looks at the open
conversations' folders: it takes no argument, measures, and deletes nothing.
"""

from __future__ import annotations

import os
import signal
import subprocess
import sys
import time
from collections.abc import Callable

from ..core import home
from ..core.errors import InvariantError
from ..core.heavyturn import Lack
from ..core.space import Limits, Space, no_room_to_run
from ..domains.largetasks import LargeTasks

#: The lowest priority a program can have.
_LOWEST = 19
#: The longest a look at the folders may go, in seconds: it needs five minutes at most.
LONGEST_SECONDS = 3600
#: Where the number of a look that goes on stands while the watcher runs itself anew, and at no other time.
LOOK_ENV = "INVARIANT_FOLDER_LOOK"


def disk():
    """The user's disk. A seam: the suite says how much is free, for every test."""
    from ..hosts.disk import HomeDisk

    return HomeDisk()


def limits() -> Limits:
    """The user's own limits, or the usual ones where their file cannot be read: that is
    said, and held for, by whoever reads it for itself."""
    try:
        return home.space_limits(home.load_user_config())
    except (InvariantError, OSError):
        return Limits()


def standing() -> Space:
    """How much is free now, against the limits as they are now."""
    return Space(disk().free(), limits())


def lacking() -> Lack | None:
    """What a heavy run waits for before its turn (``core/heavyturn``)."""
    return no_room_to_run(standing())


def large_tasks() -> LargeTasks:
    return LargeTasks(home.invariant_home())


def step(look: Callable[[], bool] | None = None):
    """The watcher's step. One that ticks once is given no ``look``, and begins no program."""
    from ..oracle.spacestep import SpaceStep

    return SpaceStep(standing, look)


class _Handed:
    """A look that was begun before the watcher ran itself anew, as ``Popen`` has one: still a child of
    this process, and known by nothing but its number, which stays its own until it is collected."""

    def __init__(self, pid: int) -> None:
        self.pid = pid

    def poll(self) -> int | None:
        """``None`` while it goes on. This collects it, and no other: it asks after this number alone."""
        try:
            return 0 if os.waitpid(self.pid, os.WNOHANG)[0] else None
        except ChildProcessError:  # no child of this process
            return 0

    def kill(self) -> None:
        os.kill(self.pid, signal.SIGKILL)


def _handed() -> _Handed | None:
    """The look whose number was handed on, taken out so that nothing begun from here inherits it. 1 and
    below are no number of a child: to the system 0 and -1 are any."""
    said = os.environ.pop(LOOK_ENV, "")
    return _Handed(int(said)) if said.isdecimal() and int(said) > 1 else None


class FolderLook:
    """Begins the look at the folders as a program of its own, one at a time, and leaves it alone
    (``patterns.rst#gof.adapter``: the system's programs behind the one question the step asks)."""

    def __init__(self, start: Callable[..., subprocess.Popen] = subprocess.Popen,
                 clock: Callable[[], float] = time.monotonic) -> None:
        self._start = start
        self._clock = clock
        self._program: subprocess.Popen | _Handed | None = _handed()
        self._began = clock()

    def __call__(self) -> bool:
        """Begin one, and say whether that is settled: ``False`` while the last is still going. That one
        is left alone, and after :data:`LONGEST_SECONDS` ended by its own number. Nobody waits for
        its end, which can take as long as the disk it reads: the next one asked finds it gone."""
        if self._program is not None and self._program.poll() is None:
            if self._clock() - self._began > LONGEST_SECONDS:
                self._program.kill()
            return False
        self._began = self._clock()
        try:
            self._program = self._start(
                [sys.executable, "-m", "invariant.cli.space_wiring"], stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
        except OSError as exc:
            self._program = None
            print(f"oracle watch: the open conversations' folders are not looked at: {exc}",
                  file=sys.stderr, flush=True)
        return True

    def hand_on(self) -> None:
        """Just before this process runs the watcher anew, in its own place: a look that goes on stays its
        child, so the one that comes is told the number. One that ended is collected here."""
        if self._program is not None and self._program.poll() is None:
            os.environ[LOOK_ENV] = str(self._program.pid)


def look_at_folders() -> None:
    """One look, here."""
    from ..hosts.claude_code_folders import ClaudeCodeFolders

    large_tasks().look(ClaudeCodeFolders(), disk(), limits().tell_above)


def program() -> None:
    """The whole of the program: one look, giving way to all else, and over after an hour. The watcher
    that began it can have been ended since, and then nobody else knows its number."""
    os.nice(_LOWEST)
    if hasattr(signal, "alarm"):
        signal.alarm(LONGEST_SECONDS)
    look_at_folders()


if __name__ == "__main__":  # pragma: no cover - its one line of work is the function above
    program()
