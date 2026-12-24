"""A conversation with an agent: what is said in it, what may be sent to it and
what became of that (ADR-045 I15, ADR-029).

``of`` names the conversation: its row's key as today's page has it, so one
that has no task yet has one too. Every time is in seconds since 1970, by the
Mac's clock. ``turn`` is what a sending must carry. It is good for one, two
minutes long, and each read of the conversation gives a new one that ends the
one before. Choices are numbered from 1.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from .core import Feature, Route

#: How a sending stands, as the Mac's own talk path names it.
State = Literal["held", "queued", "due", "typed", "delivered", "not_confirmed", "refused",
                "cancelled", "dropped"]


@dataclass(frozen=True)
class Turn:
    """One thing said, or the steps an agent took between two of them.

    ``text`` is as it was written, never markup; for ``steps`` it says how
    many, and ``steps`` holds a line for each. ``going`` says that the last of
    them is under way. ``cut`` says that a text was longer than what is here,
    or that the steps began further back.
    """

    key: str
    by: Literal["you", "agent", "steps"]
    text: str
    at: float
    cut: bool
    steps: tuple[str, ...]
    going: bool


@dataclass(frozen=True)
class Choice:
    """One way to answer. ``more`` is what it leads to or, on a permission, the
    choice in the prompt's own words, or null."""

    number: int
    says: str
    more: str | None


@dataclass(frozen=True)
class Asks:
    """One question the agent put in the conversation itself. ``many`` says that
    several choices may be taken, ``other`` that own words may be written."""

    text: str
    header: str
    many: bool
    other: bool
    choices: tuple[Choice, ...]


@dataclass(frozen=True)
class Prompt:
    """What the agent waits for: an answer to its questions, or a permission.

    A permission has ``line``, exactly what it is asked for, and ``choices``;
    a question has ``questions``, all answered in one sending.
    """

    kind: Literal["question", "permission"]
    says: str
    line: str | None
    choices: tuple[Choice, ...]
    questions: tuple[Asks, ...]


@dataclass(frozen=True)
class May:
    """What can be done from here now. ``why_not`` says why nothing can be
    written, or why what is asked cannot be answered here, else null.
    ``hint`` are the words of the empty field."""

    write: bool
    stop: bool
    answer: bool
    why_not: str | None
    hint: str


@dataclass(frozen=True)
class Command:
    """A command that can be sent as a message, and what it does."""

    command: str
    does: str


@dataclass(frozen=True)
class Sent:
    """What was sent from this device, and what became of it.

    Its text is not here: the Mac keeps none. ``until`` is when it can no
    longer be undone, or null. ``back`` are the words of the button that takes
    it back, or null, and ``again`` says that it may be sent anew.
    """

    id: str
    kind: Literal["message", "interrupt", "question", "permission"]
    state: State
    says: str
    tone: Literal["plain", "warn", "bad"]
    until: float | None
    back: str | None
    again: bool


@dataclass(frozen=True)
class Conversation:
    """A conversation as it is now, whole or from where the reader has it.

    ``turns`` take the place of the turn ``joins`` and of all after it. Where
    ``joins`` is null they are all there is, and what was drawn before goes.
    No turns and a ``joins`` is nothing new. ``mark`` goes into the next read,
    with the key of the last turn. ``earlier`` is what to ask for what is
    further back, or null. ``unread`` says why the reading stops there, or
    null. ``task`` is the stop's key, or null where no task belongs to it.
    """

    of: str
    task: str | None
    project: str
    name: str
    tint: int
    title: str
    says: str
    turns: tuple[Turn, ...]
    joins: str | None
    mark: str
    earlier: str | None
    unread: str | None
    asks: Prompt | None
    may: May
    sends: tuple[Sent, ...]
    commands: tuple[Command, ...]
    turn: str | None
    boot: str


@dataclass(frozen=True)
class Earlier:
    """What was said before a turn, oldest first, and what to ask for the next
    piece, or null. ``unread`` says why it ends there, or null at the beginning."""

    turns: tuple[Turn, ...]
    earlier: str | None
    unread: str | None


@dataclass(frozen=True)
class About:
    """What a message refers to, which the Mac words: a rule that stops the task
    with the way chosen past it, or a note left in the documents."""

    rule: str | None
    way: str | None
    note: str | None

    def __post_init__(self) -> None:
        if (self.rule is None) != (self.way is None) or (self.rule is None) == (self.note is None):
            raise ValueError("about needs a rule with its way, or a note")


@dataclass(frozen=True)
class Sending:
    """A message. With ``about`` the text is what the user adds, and may be empty."""

    of: str
    turn: str
    text: str
    about: About | None


@dataclass(frozen=True)
class Stopping:
    """The wish that the agent stops what it does now."""

    of: str
    turn: str


@dataclass(frozen=True)
class Reply:
    """The answer to one question: its choices by number, own words, or both."""

    choices: tuple[int, ...]
    other: str | None


@dataclass(frozen=True)
class Answering:
    """The answers to all questions of a prompt, in their order."""

    of: str
    turn: str
    answers: tuple[Reply, ...]


@dataclass(frozen=True)
class Asked:
    """What a tap on a permission's choice is about to do, before it is done.

    ``line`` is exactly what is asked for. ``adds`` is the rule an "always"
    adds and ``kept`` where that stands, both null for any other choice.
    ``run`` are the button's words, and ``turn`` is for this choice alone.
    """

    title: str
    says: str
    line: str
    adds: str | None
    kept: str | None
    run: str
    turn: str
    expires: float


@dataclass(frozen=True)
class Choosing:
    """The yes to one asked choice."""

    of: str
    choice: int
    turn: str


@dataclass(frozen=True)
class Undoing:
    """Taking back what was sent, while it has not gone out."""

    id: str


GET_CONVERSATION = Route("GET", "/conversation", answer=Conversation)
GET_EARLIER = Route("GET", "/conversation/earlier", answer=Earlier)
POST_SEND = Route("POST", "/conversation/send", answer=Sent, request=Sending)
POST_STOP = Route("POST", "/conversation/stop", answer=Sent, request=Stopping)
POST_ANSWER = Route("POST", "/conversation/answer", answer=Sent, request=Answering)
GET_CHOICE = Route("GET", "/conversation/choice", answer=Asked)
POST_CHOICE = Route("POST", "/conversation/choice", answer=Sent, request=Choosing)
POST_UNDO = Route("POST", "/conversation/undo", answer=Sent, request=Undoing)

FEATURE = Feature("sessions", "oracle-sessions", (
    GET_CONVERSATION, GET_EARLIER, POST_SEND, POST_STOP, POST_ANSWER, GET_CHOICE, POST_CHOICE,
    POST_UNDO))
