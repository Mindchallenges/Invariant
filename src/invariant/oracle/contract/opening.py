"""A conversation opened by hand (ADR-045 I26, I26D). Part of the feature ``oracle-sessions``,
whose schema file ``sessions`` holds.

``/conversation/new?project=`` says what a new conversation can be there. Then it goes in the
steps of any change that may need the passkey: an :class:`Opening` gets an
:class:`OpeningPlan`, nothing is opened, and its ``turn`` begins it
(``/conversation/new/open``). ``/conversation/new/opened?turn=`` says how it stands, and which
conversation it became, for as long as the Mac remembers it. ``/conversation/new/sign`` takes
what the passkey gave, and ``/conversation/new/decline`` is "Go back".

What is typed is asked about with each pause, and a plan with nothing typed can be opened.
``/conversation/new/plan`` takes 40 kB: 4000 letters may be long.
"""

from __future__ import annotations

from dataclasses import dataclass

from .core import Route
from .shared import Change, Detail, Planned, RunSignature, RunTurn, WorkChoice


@dataclass(frozen=True)
class NewTalk:
    """What a new conversation can be in one project.

    ``says`` is the sheet's first line. ``unread`` says why none can be opened there from
    here, or is null; with it ``models`` is empty. ``model_says`` stands above the list of
    ``models``, of which the project's own is first and there once. ``most`` is the letters of
    a first message, and ``most_name`` those of a name.
    """

    says: str
    project: str
    name: str
    tint: int
    unread: str | None
    model_says: str
    models: tuple[WorkChoice, ...]
    most: int
    most_name: int


@dataclass(frozen=True)
class Opening:
    """A conversation as it is wanted. ``name``, ``words`` (its first message) and ``model``
    are null where nothing was typed or picked."""

    project: str
    name: str | None
    words: str | None
    model: str | None


@dataclass(frozen=True)
class OpeningPlan(Planned):
    """A :class:`Planned` for a new conversation. ``was`` is what the project's own work with
    and ``becomes`` what this one would, "Fable, high effort". ``steps`` is empty and
    ``warning`` null.

    ``name`` is what it will go by, null where it is refused. ``checked`` is what was looked
    at just now, a sentence each. ``marks`` are the words that caused a refusal, as they were
    typed, and ``technical`` the exact command and its folder.
    """

    name: str | None
    checked: tuple[str, ...]
    marks: tuple[str, ...]
    technical: tuple[Detail, ...]


@dataclass(frozen=True)
class Opened:
    """How it stands. ``conversation`` is its key once it is there, else null, and ``waits``
    says that it was opened and is still looked for."""

    change: Change
    conversation: str | None
    waits: bool


GET_NEW = Route("GET", "/conversation/new", answer=NewTalk)
POST_PLAN = Route("POST", "/conversation/new/plan", answer=OpeningPlan, request=Opening)
POST_OPEN = Route("POST", "/conversation/new/open", answer=Opened, request=RunTurn)
GET_OPENED = Route("GET", "/conversation/new/opened", answer=Opened)
POST_SIGN = Route("POST", "/conversation/new/sign", answer=Opened, request=RunSignature)
POST_DECLINE = Route("POST", "/conversation/new/decline", answer=Opened, request=RunTurn)
ROUTES = (GET_NEW, POST_PLAN, POST_OPEN, GET_OPENED, POST_SIGN, POST_DECLINE)
