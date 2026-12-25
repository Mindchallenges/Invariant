"""A task: how it stands, what stops it and what may be done (ADR-045 I14).

It is one route of the feature ``oracle-sessions``, whose schema file
``sessions`` holds: a conversation's routes stand there beside it. ``key`` is
the stop's, ``<project>|stop:<task>``; ``<project>|stop:session:<id>`` finds a
task by its session too, so a notice can name one without knowing the line.
Every time is in seconds since 1970, by the Mac's clock.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from .core import Route
from .shared import Action, Detail, Follows, Opens, Ways


@dataclass(frozen=True)
class Step:
    """One thing to do about the task: its name, what it does, and its button."""

    title: str
    says: str
    action: Action


@dataclass(frozen=True)
class Copied:
    """What chooses a way on the Mac, where this page cannot tell the agent: a line
    to run there, or, where ``run`` is false, a sentence to say to it."""

    way: str
    text: str
    run: bool


@dataclass(frozen=True)
class Stopped:
    """What stops the task: a house rule or a checkpoint, by its title.

    ``rule`` is its id, which goes back with the way that is chosen (``About``). ``found``
    is null where what it found cannot be read now; an inspector's own words stand in it
    in quotation marks, whole sentences as they are drawn. ``ways`` is null where
    the engine did not say which there are. ``copies`` has an entry for each
    open way where ``Task.can_tell`` is false, and is empty where it is true.
    """

    title: str
    rule: str
    found: str | None
    follows: Follows | None
    ways: Ways | None
    copies: tuple[Copied, ...]
    technical: tuple[Detail, ...]


@dataclass(frozen=True)
class Said:
    """The last thing one of the two said in its conversation."""

    by: Literal["you", "agent"]
    text: str
    at: float


@dataclass(frozen=True)
class Part:
    """One stretch of the task's route. ``says`` how it stands, or null."""

    title: str
    says: str | None
    here: bool


@dataclass(frozen=True)
class Far:
    """How far the task is, along its route."""

    says: str
    parts: tuple[Part, ...]


@dataclass(frozen=True)
class Happened:
    """Something that happened. ``job`` finds its result, while the Mac still
    knows it, or is null."""

    says: str
    at: float
    job: str | None


@dataclass(frozen=True)
class Task:
    """One task, whole.

    ``says`` is whether anything is asked, and what comes if nothing is done;
    ``going`` is what goes on, a sentence each. ``stopped`` holds three at
    most and ``stopped_more`` how many there are beyond them. ``answer`` is the
    way to do what ``says`` asks for, drawn right under it, before all else: where
    the agent waits in its open conversation, and where its closed one can be
    reopened. It is null for anything else, where ``signoff`` opens what is asked,
    where the choice is among the ways of ``stopped``, and where ``says`` itself
    says what to do on the Mac. ``signoff`` opens the request that waits for the user,
    or is null. ``step`` is the suggested next step, or null, and never the same as
    ``answer``; ``more`` are the others. ``conversation``
    is its key, null where there is none to open, which ``closed`` explains.
    ``route`` and ``far`` are null where the Mac cannot tell. ``can_tell`` says
    that a message to its agent can be sent from here now, else ``why_not``.
    """

    key: str
    project: str
    name: str
    tint: int
    title: str
    route: str | None
    says: str
    tone: Literal["plain", "warn", "bad"]
    going: tuple[str, ...]
    stopped: tuple[Stopped, ...]
    stopped_more: int
    signoff: Opens | None
    answer: Step | None
    step: Step | None
    last: tuple[Said, ...]
    conversation: str | None
    closed: str | None
    can_tell: bool
    why_not: str | None
    far: Far | None
    more: tuple[Step, ...]
    recent: tuple[Happened, ...]
    facts: tuple[Detail, ...]
    technical: tuple[Detail, ...]


GET_TASK = Route("GET", "/task", answer=Task)
