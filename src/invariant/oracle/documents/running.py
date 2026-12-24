"""Running a program for a build: at low priority, for so long and no longer
(ADR-045 I20).

What is built is another project's code, and it may hang, or leave programs of
its own behind. So a program runs as the head of its own group, and past its
time, or when the agent stops, the whole group is ended. Only a group whose
head has not been waited for is ever ended, so its number cannot have become
another's.

:class:`Programs` is the port, which the CLI fills with :class:`LowPriority`;
a test fills it with a stand-in.
"""

from __future__ import annotations

import contextlib
import os
import signal
import subprocess
import tempfile
import threading
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

#: How far a build steps back for everything else on the Mac.
NICENESS = 15
#: How much of what a program printed is read back, from its end.
MAX_SAID = 4000


@dataclass(frozen=True)
class Ran:
    """How a program ended. ``code`` is ``None`` when it was ended by us."""

    code: int | None
    said: str = ""


class Programs(Protocol):
    """How a build's programs are run (an Adapter's port, ``patterns.rst#gof.adapter``)."""

    def run(self, argv: Sequence[str], cwd: Path, env: Mapping[str, str],
            seconds: float) -> Ran:
        """Run ``argv`` for at most ``seconds``."""

    def stop(self) -> None:
        """End what runs now, and let nothing more start."""


class LowPriority:
    """:class:`Programs`, one at a time."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._running: subprocess.Popen | None = None
        self._stopped = False

    def run(self, argv: Sequence[str], cwd: Path, env: Mapping[str, str],
            seconds: float) -> Ran:
        # Into a file and not a pipe: a program left behind would hold a pipe
        # open, and the reader with it.
        with tempfile.TemporaryFile() as said:
            with self._lock:
                if self._stopped:
                    return Ran(None)
                try:
                    program = subprocess.Popen(
                        ["/usr/bin/nice", "-n", str(NICENESS), *argv], cwd=str(cwd),
                        env=dict(env), stdin=subprocess.DEVNULL, stdout=said,
                        stderr=subprocess.STDOUT, start_new_session=True)
                except OSError as exc:
                    return Ran(127, f"{type(exc).__name__}: {exc.strerror}")
                self._running = program
            code = None
            with contextlib.suppress(subprocess.TimeoutExpired):
                code = program.wait(timeout=max(seconds, 0))
            with self._lock:
                self._running = None
                if code is None:
                    self._end(program)
                    program.wait()
                elif self._stopped:
                    code = None
            said.seek(max(said.seek(0, os.SEEK_END) - MAX_SAID, 0))
            return Ran(code, said.read().decode("utf-8", "replace").strip())

    def stop(self) -> None:
        with self._lock:
            self._stopped = True
            if self._running is not None and self._running.poll() is None:
                self._end(self._running)

    @staticmethod
    def _end(program: subprocess.Popen) -> None:
        with contextlib.suppress(ProcessLookupError, PermissionError):
            os.killpg(program.pid, signal.SIGKILL)
