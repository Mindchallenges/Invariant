"""The week's budget (ADR-045 I26, I26B). Part of the feature ``oracle-queues``, whose schema
file ``lines`` holds, so it has a route and no ``FEATURE``. Going ahead without it is confirmed
over the host's own routes, by its action's key."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from .core import Route
from .shared import Action, Opens


@dataclass(frozen=True)
class Hours:
    """The plan's second limit, over the last five hours. ``share`` is ``used`` in words."""

    used: float
    share: str
    says: str


@dataclass(frozen=True)
class Goes:
    """What goes on although the limit is reached: the first sentence bold, then the rest."""

    first: str
    rest: str


@dataclass(frozen=True)
class Budget:
    """How much of the week is used, in percent, and where the lines stop starting tasks.

    ``stands`` is ``ahead`` once the user let the lines go on without it and nothing was read
    since. ``used`` and its words ``share`` are null in that case and where it is ``unread``:
    there is nothing to draw then, and ``last`` says what was known and how it is read again.
    ``limit`` is drawn as the mark, ``stops`` is how it is said. ``begins`` is when the week
    starts anew, or null, ``goes`` what goes on at the limit, and ``line`` what is to be run at
    the Mac once where it was never read, else null. ``action`` is "Go ahead without it" or
    null, and ``then`` for how long that counts, or why there is none. ``read`` is when it was
    read, by the Mac's clock, null where nothing is drawn, and ``counts`` what the numbers
    hold. ``setting`` opens the limit, null where nothing here can change it.
    """

    stands: Literal["normal", "reached", "ahead", "unread"]
    says: str
    used: float | None
    share: str | None
    limit: float
    stops: str
    begins: str | None
    goes: Goes | None
    last: str | None
    line: str | None
    action: Action | None
    then: str | None
    hours: Hours | None
    read: float | None
    reads: str | None
    counts: str
    setting: Opens | None


GET_BUDGET = Route("GET", "/budget", answer=Budget)
