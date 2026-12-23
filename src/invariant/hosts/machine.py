"""This machine, read for ``core/room`` (ADR-046 D19).

An adapter (``patterns.rst#gof.adapter``) over what the two known systems say
of themselves. It never raises: what cannot be read is unknown, and a system it
does not know is unknown whole.
"""

from __future__ import annotations

import os
import platform
import subprocess
from collections.abc import Callable, Sequence
from pathlib import Path

from ..core.room import NORMAL, TIGHT, Reading

#: How long the system is given to answer, in seconds.
_ANSWER_SECONDS = 5

#: macOS's own word for its memory pressure: 1 normal, 2 warning, 4 critical.
_MACOS_PRESSURE = ("/usr/sbin/sysctl", "-n", "kern.memorystatus_vm_pressure_level")
_MACOS_LEVELS = {"1": NORMAL, "2": TIGHT, "4": TIGHT}

#: The share of the last minute, in percent, in which tasks on a Linux stood
#: still for memory, above which it is tight. Linux gives the share and no
#: verdict, so this limit is ours (DEC_ADR_046_I5).
LINUX_STALLED = 10.0


class Machine:
    """This machine. Every way to ask it is handed in; the defaults are the
    system's own."""

    def __init__(
        self,
        system: str | None = None,
        load: Callable[[], Sequence[float]] | None = None,
        cores: Callable[[], int | None] = os.cpu_count,
        run: Callable[..., subprocess.CompletedProcess] = subprocess.run,
        pressure: Path = Path("/proc/pressure/memory"),
    ) -> None:
        self.system = platform.system() if system is None else system
        self._load = load or getattr(os, "getloadavg", None)
        self._cores = cores
        self._run = run
        self._pressure = pressure

    def read(self) -> Reading:
        memory = _MEMORY.get(self.system)
        if memory is None:
            return Reading()
        return Reading(self._per_core(), memory(self))

    def _per_core(self) -> float | None:
        """The load average of the last minute, per logical core."""
        try:
            cores = self._cores()
            return float(self._load()[0]) / cores if self._load and cores else None
        except (OSError, ValueError, IndexError):
            return None

    def _macos_memory(self) -> str | None:
        try:
            done = self._run(list(_MACOS_PRESSURE), capture_output=True, text=True,
                             timeout=_ANSWER_SECONDS, check=False)
        except (OSError, subprocess.SubprocessError):
            return None
        return _MACOS_LEVELS.get(done.stdout.strip()) if done.returncode == 0 else None

    def _linux_memory(self) -> str | None:
        try:
            lines = self._pressure.read_text(encoding="utf-8").splitlines()
        except (OSError, ValueError):
            return None
        for line in lines:
            kind, *facts = line.split() or [""]
            if kind != "some":
                continue
            told = dict(fact.partition("=")[::2] for fact in facts)
            try:
                return TIGHT if float(told["avg60"]) > LINUX_STALLED else NORMAL
            except (KeyError, ValueError):
                return None
        return None


#: How each known system says whether its memory is enough, by its name
#: (``patterns.rst#gof.strategy``).
_MEMORY: dict[str, Callable[[Machine], str | None]] = {
    "Darwin": Machine._macos_memory,
    "Linux": Machine._linux_memory,
}
