"""The projects as lines, and one stop of a line (ADR-045 D3, I5).

A project's key is a folder's path, so it is always in the query, never a part
of an address: ``/line?project=``, ``/suggestions?project=``, ``/stops?project=&side=&from=`` with
``side`` one of ``past`` and ``next``, and ``/stop?key=``. The week's budget is
the same feature's (``budget``).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from . import adding
from .budget import GET_BUDGET
from .core import Feature, Route
from .shared import Action, Card, Count, Detail, Opens

StopKind = Literal["asks", "reopening", "stuck", "running", "quiet", "offer", "never", "held",
                   "waits", "ready", "failed", "finished"]
#: What a tap on a stop shows: its sheet, or its task's own screen.
StopOpens = Literal["sheet", "task"]


@dataclass(frozen=True)
class Stop:
    """One task on a line, or several alike as one.

    ``key`` names the task and never its state, so it stays through a move and
    the task's own end; nobody takes it apart. ``count`` is 1, or how many
    tasks it folds. ``says`` is how it stands. ``opens`` is ``task`` for one that
    has a conversation, whose screen ``/task`` answers for under the same key.
    """

    key: str
    kind: StopKind
    count: int
    title: str
    says: str
    opens: StopOpens


@dataclass(frozen=True)
class End:
    """What is not drawn at one end of a line: how many tasks, in words too, and
    the key of the last stop that is drawn, from which more is asked for."""

    count: int
    says: str
    at: str


@dataclass(frozen=True)
class Line:
    """One project around now.

    ``tint`` is its colour's number and ``says`` the line's own sentence.
    ``earlier`` and ``later`` are null where everything is drawn. ``rests``
    says that nothing runs, waits or is to come, and ``unread`` why the project
    cannot be read, or null.
    """

    project: str
    name: str
    tint: int
    says: str
    tone: Literal["plain", "warn", "bad"]
    totals: str
    past: tuple[Stop, ...]
    now: tuple[Stop, ...]
    next: tuple[Stop, ...]
    earlier: End | None
    later: End | None
    rests: bool
    unread: str | None


@dataclass(frozen=True)
class Suggested:
    """How much is suggested in one project, without what is put off: a row, and the list it
    opens."""

    project: str
    name: str
    tint: int
    says: str
    under: str
    opens: Opens


@dataclass(frozen=True)
class Lines:
    """The first screen: what waits for the user, what is suggested, a row a project, every
    project's line, the counts.

    ``nothing`` is the sentence for when nothing waits, else null. ``resting``
    counts the projects with nothing to do where they are too many to draw.
    """

    nothing: str | None
    waits: tuple[Card, ...]
    suggested: tuple[Suggested, ...]
    lines: tuple[Line, ...]
    resting: str | None
    counts: tuple[Count, ...]


@dataclass(frozen=True)
class Project:
    """One project's screen: its line, whether anything is asked there, how far
    the running task is, or null, what waits, how much is suggested, or null, and what may be done. ``technical`` is
    empty where there is nothing technical to say of it."""

    line: Line
    asked: str
    parts: str | None
    waits: tuple[Card, ...]
    suggested: Suggested | None
    actions: tuple[Action, ...]
    technical: tuple[Detail, ...]


@dataclass(frozen=True)
class Stops:
    """More stops of one side, in the line's order, and what is left beyond them."""

    stops: tuple[Stop, ...]
    end: End | None


@dataclass(frozen=True)
class SuggestionRow:
    """One suggestion in the list, by its stop's ``key``."""

    key: str
    title: str
    under: str


@dataclass(frozen=True)
class Suggestions:
    """What is suggested in one project, the longest wait first, and by itself what is put
    off, the first to come back first; ``away`` counts those, or is null without any."""

    project: str
    name: str
    tint: int
    title: str
    says: str
    rows: tuple[SuggestionRow, ...]
    away: str | None
    put_off: tuple[SuggestionRow, ...]


@dataclass(frozen=True)
class PutOffFor:
    """One time a suggestion can be put off for: its words, its ``day`` in words, or null for
    none, and the key to ask about."""

    words: str
    day: str | None
    confirm: str


@dataclass(frozen=True)
class Dismissing:
    """What is asked before a suggestion is dismissed that others wait for: it and all the
    ``names``, or ``one``, it alone. ``then`` says what becomes of the others."""

    says: str
    names: tuple[str, ...]
    all: Action
    one: Action
    then: str


@dataclass(frozen=True)
class Suggestion:
    """What a stop's sheet has more where nobody decided the task yet: its whole ``text``, its
    line breaks in it, ``by`` whom it was made and when, who waits for it (``waiting``, or
    null, and the ``names``), the times it can be put off for, and ``dismissing`` where that
    asks what becomes of others, or null."""

    text: str
    by: str
    waiting: str | None
    names: tuple[str, ...]
    later: tuple[PutOffFor, ...]
    dismissing: Dismissing | None


@dataclass(frozen=True)
class StopSheet:
    """One stop, tapped: how it stands, what that means and what happens if
    nothing is done, then what may be done, the first of it as the main button.

    ``opens`` turns ``task`` when it gets its conversation while the sheet is open.
    ``suggestion`` is null for all that is decided."""

    key: str
    kind: StopKind
    project: str
    name: str
    tint: int
    title: str
    stands: str
    means: tuple[str, ...]
    actions: tuple[Action, ...]
    facts: tuple[Detail, ...]
    technical: tuple[Detail, ...]
    opens: StopOpens
    suggestion: Suggestion | None


GET_LINES = Route("GET", "/lines", answer=Lines)
GET_LINE = Route("GET", "/line", answer=Project)
GET_STOPS = Route("GET", "/stops", answer=Stops)
GET_STOP = Route("GET", "/stop", answer=StopSheet)
GET_SUGGESTIONS = Route("GET", "/suggestions", answer=Suggestions)

FEATURE = Feature("lines", "oracle-queues", (
    GET_LINES, GET_LINE, GET_STOPS, GET_STOP, GET_SUGGESTIONS, GET_BUDGET, *adding.ROUTES))
