"""A task put on a line, words first (ADR-045 I26, I26C). Part of the feature
``oracle-queues``, whose schema file ``lines`` holds.

``/adding?project=`` says what a new task can be there; without a project it is the first
one that can be read. Then it goes in the steps of any change that may need the passkey: a
:class:`NewTask` gets an :class:`AddingPlan`, nothing is written, and its ``turn`` begins it
(``/adding/apply``). ``/adding/added?turn=`` says how it stands until it is over,
``/adding/sign`` takes what the passkey gave, and ``/adding/decline`` is "Go back".

The words are asked about with each pause in typing, so a refused plan is the everyday
answer to words half typed. ``/adding/plan`` takes 16 kB: 2000 letters may be long.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from .core import Route
from .shared import Action, Change, Planned, ProjectName, RunSignature, RunTurn


@dataclass(frozen=True)
class AfterTask:
    """A task a new one may stand behind: its stop's key, and what it goes by."""

    key: str
    title: str


@dataclass(frozen=True)
class TaskPick:
    """One route, one model or one effort a new task can have.

    ``value`` is what is sent for it, and null for "As the project has it: Opus". ``more``
    is what it means, "Smaller and faster.", or null. ``short`` is how the sheet's one
    sentence says it, "a new feature", "high effort". ``locked`` says that it asks
    for the passkey, and ``warning`` what can go wrong with it, or null.
    """

    value: str | None
    says: str
    more: str | None
    short: str
    locked: bool
    warning: str | None


@dataclass(frozen=True)
class TaskPicks:
    """What can be picked of one kind. ``says`` stands above the list. The project's own is
    first and there once."""

    says: str
    picks: tuple[TaskPick, ...]


@dataclass(frozen=True)
class Adding:
    """What a new task can be in one project.

    ``says`` is the sheet's first line. ``project`` is the one it is about, null where there
    is none to pick. ``unread`` says why nothing can be put on its line now, or is null;
    with it the lists are empty and ``then`` is null. ``then`` is what comes of the task once
    it is on the line. ``next`` names the first place, and ``ahead`` how many tasks stand
    before the last one. ``after`` are the tasks it may stand behind, and ``most`` is the
    letters of its words.
    """

    says: str
    projects: tuple[ProjectName, ...]
    project: str | None
    unread: str | None
    then: str | None
    next: str
    ahead: str
    after: tuple[AfterTask, ...]
    route: TaskPicks
    model: TaskPicks
    effort: TaskPicks
    most: int


@dataclass(frozen=True)
class NewTask:
    """A task as it is wanted. ``after`` is a stop's key for that place and null for the
    others; ``route``, ``model`` and ``effort`` are null as the project has them."""

    project: str
    words: str
    place: Literal["next", "end", "after"]
    after: str | None
    route: str | None
    model: str | None
    effort: str | None


@dataclass(frozen=True)
class AddingPlan(Planned):
    """A :class:`Planned` for a new task. ``was`` is how the project's own tasks work and
    ``becomes`` how this one would, "A new feature, Fable, high effort". ``steps`` is empty.
    ``title`` is what it will go by, null where it is refused, and ``marks`` are the words that
    caused a refusal, as they were typed."""

    title: str | None
    marks: tuple[str, ...]


@dataclass(frozen=True)
class Added:
    """How it stands. ``stop`` is its key on the line and ``off`` what takes it off again;
    each is null until that is so."""

    change: Change
    stop: str | None
    off: Action | None


GET_ADDING = Route("GET", "/adding", answer=Adding)
POST_PLAN = Route("POST", "/adding/plan", answer=AddingPlan, request=NewTask)
POST_APPLY = Route("POST", "/adding/apply", answer=Added, request=RunTurn)
GET_ADDED = Route("GET", "/adding/added", answer=Added)
POST_SIGN = Route("POST", "/adding/sign", answer=Added, request=RunSignature)
POST_DECLINE = Route("POST", "/adding/decline", answer=Added, request=RunTurn)
ROUTES = (GET_ADDING, POST_PLAN, POST_APPLY, GET_ADDED, POST_SIGN, POST_DECLINE)
