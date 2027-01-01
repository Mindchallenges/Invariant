"""How much is free on this machine, and what follows from it (ADR-051 D8, D9, D12).

A reading, the four limits it is held against, when an alert is owed, when a task
is told that its temporary folder is large, and the engine's words for all of it.
Pure: ``hosts/disk`` measures, ``core/home`` reads the limits, and whoever asks
does what follows. A free space that nobody knows holds nothing and says nothing.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field, replace
from typing import Any

from .heavyturn import Lack

#: A GB as the machine itself counts: a thousand million bytes.
GB = 1_000_000_000

#: The two alerts, each by the limit it is for.
WARN, STARTS = "warn", "starts"
#: An alert is not sent twice within this long, in seconds.
DAY = 24 * 3600


@dataclass(frozen=True)
class Limits:
    """The four limits, in whole GB, with their usual values (``patterns.rst#domain.value-object``):
    under ``warn_below`` the user is told, with less than ``starts_from`` nothing starts by
    itself, with less than ``runs_from`` no heavy run begins, and a conversation whose
    temporary folder is over ``tell_above`` is told."""

    warn_below: int = 100
    starts_from: int = 50
    runs_from: int = 20
    tell_above: int = 10


@dataclass(frozen=True)
class Space:
    """What is ``free``, in bytes, ``None`` where nobody knows, against the ``limits``
    (``patterns.rst#domain.value-object``)."""

    free: int | None = None
    limits: Limits = field(default_factory=Limits)

    @property
    def gb(self) -> int | None:
        """What is free in whole GB, never more than there is."""
        return None if self.free is None else self.free // GB

    @property
    def low(self) -> bool:
        return self._under(self.limits.warn_below)

    @property
    def holds_starts(self) -> bool:
        return self._under(self.limits.starts_from)

    @property
    def holds_runs(self) -> bool:
        return self._under(self.limits.runs_from)

    def _under(self, limit: int) -> bool:
        return self.free is not None and self.free < limit * GB

    def to_dict(self) -> dict[str, Any]:
        return {"free": self.gb, "holds_starts": self.holds_starts, "holds_runs": self.holds_runs}


@dataclass(frozen=True)
class Size:
    """What some files take up, and whether the look at them was finished
    (``patterns.rst#domain.value-object``)."""

    bytes: int
    whole: bool = True

    @property
    def said(self) -> str:
        return f"{'about' if self.whole else 'at least'} {self.bytes // GB} GB"


# -- the alerts (D9) --------------------------------------------------------------------


@dataclass(frozen=True)
class Said:
    """When an alert was last sent, and whether the space was clearly over its limit since
    (``patterns.rst#domain.value-object``)."""

    at: float
    clear: bool = False


def cleared(space: Space, said: Mapping[str, Said]) -> dict[str, Said]:
    """``said`` with each alert marked whose limit the space is a tenth over now."""
    limits = {WARN: space.limits.warn_below, STARTS: space.limits.starts_from}
    return {name: replace(one, clear=True)
            if space.free is not None and space.free * 10 >= limits[name] * GB * 11 else one
            for name, one in said.items()}


def owed(space: Space, said: Mapping[str, Said], now: float) -> str | None:
    """The alert that is to be sent now, if any. Under the limit for starts it is that one
    alone. One that was sent is owed again once the space was clearly back, and a day later."""
    name = STARTS if space.holds_starts else WARN if space.low else None
    last = said.get(name) if name is not None else None
    if last is None:
        return name
    return name if last.clear and not 0 <= now - last.at < DAY else None


def sent(said: Mapping[str, Said], name: str, now: float) -> dict[str, Said]:
    """``said`` once ``name`` was sent: with the lower limit's the upper one's counts as said."""
    return {**said, **{one: Said(now) for one in ((WARN, STARTS) if name == STARTS else (name,))}}


# -- a large folder (D8) ----------------------------------------------------------------


def steps_over(size: int, limit: int) -> int:
    """How many times ``limit``, in GB, ``size``, in bytes, is over: 0 up to it, 1 over it, 2 over
    twice as much. Told anew at each further one."""
    return max(0, -(-size // (limit * GB)) - 1)


# -- the words --------------------------------------------------------------------------


def why_nothing_starts(space: Space) -> str:
    """The hold on what starts by itself, for a command and for the ledger."""
    return (f"only {space.gb} GB are free on this machine, and nothing starts or is proposed on its own "
            f"until {space.limits.starts_from} are (storage.starts_from); a start by hand still runs")


def no_room_to_run(space: Space) -> Lack | None:
    """What a heavy run waits for, and why it was not run; ``None`` where there is room or nobody knows."""
    if not space.holds_runs:
        return None
    needs = f"and a test run or a build begins at {space.limits.runs_from}"
    return Lack(
        waits=f"waits for space: {space.gb} GB are free on this machine, {needs}",
        ended=(f"not run: only {space.gb} GB are free on this machine, {needs}. Delete what you no "
               f"longer need in your temporary folder, then run it again"))


def at_the_start(space: Space) -> str | None:
    """The one line a session starts with while space is short."""
    if not space.low:
        return None
    limits = space.limits
    if not space.holds_starts:
        return (f"{space.gb} GB are free on this machine. Under {limits.starts_from} no new task "
                f"starts by itself.")
    runs = (f", and no test run or build begins until {limits.runs_from} are" if space.holds_runs
            else "")
    return (f"Only {space.gb} GB are free on this machine. No new task starts by itself until "
            f"{limits.starts_from} are{runs}.")


def to_tidy_up(size: Size) -> str:
    """What a conversation with a large temporary folder is told."""
    return (f"your temporary folder holds {size.said}. Delete what you no longer need there: nobody "
            f"does it for you.")
