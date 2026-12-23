"""A reading of this machine, and whether one more session of a batch may start on it.

Ruling 10 of ADR-046: the machine is measured before each start of a batch, and
nothing starts while it is busy (D19). ``hosts/machine`` measures; this module
judges. Nothing asks it before the batch does (increment 8).
"""

from __future__ import annotations

import math
from dataclasses import dataclass

#: What waits for a core, per core, above which the machine is busy. One heavy
#: run by itself is about 1, so it alone holds nobody; two at once do.
BUSY_PER_CORE = 1.5

#: What the system says of its memory: enough, or not.
NORMAL = "normal"
TIGHT = "tight"


@dataclass(frozen=True)
class Reading:
    """What was measured (``patterns.rst#domain.value-object``): the work that
    waited for a core over the last minute, per core, and :data:`NORMAL` or
    :data:`TIGHT`. ``None`` is what could not be read, a number that makes no
    sense among it."""

    per_core: float | None = None
    memory: str | None = None

    def __post_init__(self) -> None:
        number = self.per_core
        if number is not None and not (math.isfinite(number) and number >= 0):
            object.__setattr__(self, "per_core", None)


@dataclass(frozen=True)
class Room:
    """Whether one may start and, if not, why (``patterns.rst#domain.value-object``).

    ``measured`` is false where the answer rests on something nobody could
    read, which whoever asks says once.
    """

    free: bool
    why: str = ""
    measured: bool = True


def room_for(reading: Reading, running: int) -> Room:
    """Whether another of a batch may start beside the ``running`` ones.

    What was measured as busy holds, whatever else is unknown. What is unknown
    holds too, except that one may start while none runs: a machine that
    cannot be measured works one at a time instead of standing still.
    """
    busy = []
    if reading.per_core is not None and reading.per_core > BUSY_PER_CORE:
        busy.append(f"is less busy ({reading.per_core:.1f} per core)")
    if reading.memory == TIGHT:
        busy.append("has more free memory")
    if busy:
        return Room(False, f"waits until this machine {' and '.join(busy)}")
    if reading.per_core is None or reading.memory is None:
        return Room(running == 0, "how busy this machine is cannot be measured, so one task "
                                  "runs at a time", measured=False)
    return Room(True)
