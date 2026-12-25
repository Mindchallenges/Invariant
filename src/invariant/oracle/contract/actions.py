"""An action asked about, confirmed and run (ADR-045 I7): the host's own, since
every feature confirms. ``/confirm?key=&note=`` and ``/job?id=``."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from .core import Feature, Route
from .shared import Detail


@dataclass(frozen=True)
class Confirm:
    """What a tap is about to do, before it is done.

    ``ends`` is what it closes or deletes. ``run`` holds the words of the
    button, or null where it may not run, and ``refused`` then says why.
    ``nonce`` is good for one run, until ``expires``, in seconds since 1970.
    """

    key: str
    title: str
    sentence: str
    place: str
    ends: tuple[str, ...]
    run: str | None
    refused: str | None
    nonce: str | None
    expires: float | None
    technical: tuple[Detail, ...]


@dataclass(frozen=True)
class Act:
    """The yes to one confirm."""

    key: str
    nonce: str


@dataclass(frozen=True)
class Job:
    """An action that runs or ran. ``ok`` is null until it is done, and ``why``
    is the reason of a failure, or null. ``over`` says whose it is, "Billing,
    Invoice export", and is null where it is about no task."""

    id: str
    state: Literal["running", "done"]
    ok: bool | None
    headline: str
    line: str
    why: str | None
    output: str
    over: str | None


GET_CONFIRM = Route("GET", "/confirm", answer=Confirm)
POST_ACT = Route("POST", "/act", answer=Job, request=Act)
GET_JOB = Route("GET", "/job", answer=Job)

FEATURE = Feature("actions", None, (GET_CONFIRM, POST_ACT, GET_JOB))
