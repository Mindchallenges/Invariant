"""An agent's question, and what the user may do with it (ADR-045 I9 to I11).

Every time is in seconds since 1970. A file is named by its SHA-256. ``turn``
is what a sending must carry: it is good for one, and a new one comes with
every answer.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from .core import Feature, Route
from .shared import Detail

When = Literal["hour", "evening", "tomorrow", "now"]


@dataclass(frozen=True)
class Choice:
    """One way to decide, and what it leads to.

    ``picture`` is the file that shows it. ``why`` is there on the recommended
    one alone, and ``signs`` where it will ask for a signature afterwards.
    """

    number: int
    title: str
    leads_to: str
    picture: str | None
    why: str | None
    signs: str | None


@dataclass(frozen=True)
class OpenAnswer:
    """What stands in place of choices where only the user can word the answer:
    what helps to decide, an example, and the answer proposed with its reason."""

    helps: str
    example: str
    answer: str
    why: str


@dataclass(frozen=True)
class Attached:
    """A picture, a text or a page the question shows; a size where it has one.

    ``page`` and ``section`` say where a page stands among its project's
    documents, null for the rest; ``file`` holds it as it was when asked.
    """

    file: str
    kind: Literal["picture", "text", "page"]
    caption: str
    width: int | None
    height: int | None
    page: str | None
    section: str | None


@dataclass(frozen=True)
class Said:
    """A line of the talk back and forth."""

    by: Literal["you", "agent"]
    words: str
    at: float


@dataclass(frozen=True)
class Reminder:
    """One choice of when to be reminded, with its hour in words."""

    when: When
    words: str


@dataclass(frozen=True)
class Answered:
    """The answer that counts, where it was given, until when it can be changed,
    or null, and whether the agent has it."""

    choices: tuple[int, ...]
    words: str
    files: tuple[str, ...]
    where: str
    at: float
    until: float | None
    got: str


@dataclass(frozen=True)
class Speaking:
    """Whether the question can be answered by speaking, why not, or null, and
    the language it is read in."""

    can: bool
    why_not: str | None
    language: str


@dataclass(frozen=True)
class Question:
    """One question, whole.

    ``asks`` is the sentence under its title. ``open`` is null where there are
    choices, and ``many`` says that several may be picked. ``place`` is "1 of
    3" among those filed together and ``following`` the next one's id.
    ``lacks`` names what its writer left out. ``later`` are the choices for
    putting it off and ``put_off`` the sentence once it is. ``taken_back`` is
    the agent's reason for that, else null.
    """

    id: str
    project: str
    name: str
    tint: int
    asked: float
    question: str
    asks: str
    about: str
    why_now: str
    choices: tuple[Choice, ...]
    open: OpenAnswer | None
    many: bool
    attached: tuple[Attached, ...]
    talk: tuple[Said, ...]
    place: str | None
    following: str | None
    lacks: tuple[str, ...]
    state: Literal["open", "put_off", "answered", "read", "taken_back"]
    later: tuple[Reminder, ...]
    put_off: str | None
    answer: Answered | None
    taken_back: str | None
    speaking: Speaking
    technical: tuple[Detail, ...]
    turn: str


@dataclass(frozen=True)
class Answering:
    """An answer: choices by number, own words, files, or any of them together.
    ``spoken`` is the id of what was heard, where it was spoken."""

    choices: tuple[int, ...]
    words: str
    files: tuple[str, ...]
    spoken: str | None
    turn: str


@dataclass(frozen=True)
class Asking:
    """Something asked back; the question stays open."""

    words: str
    turn: str


@dataclass(frozen=True)
class Later:
    """When to be reminded; ``now`` takes a postponement back."""

    when: When
    turn: str


@dataclass(frozen=True)
class Kept:
    """A picture the user sent, as it was kept."""

    file: str
    type: str
    width: int
    height: int


@dataclass(frozen=True)
class Heard:
    """What was made of a recording: the text, the choices and own words read in
    it, the sentence to say yes to, or null, and whether it was a yes. ``why``
    says why nothing was heard, else null."""

    id: str
    state: Literal["working", "done", "nothing"]
    text: str
    choices: tuple[int, ...]
    words: str
    says: str | None
    yes: bool
    why: str | None


GET_QUESTION = Route("GET", "/questions/<id>", answer=Question)
GET_FILE = Route("GET", "/questions/<id>/files/<file>", answer=bytes)
POST_ANSWER = Route("POST", "/questions/<id>/answer", answer=Question, request=Answering)
POST_ASK_BACK = Route("POST", "/questions/<id>/ask-back", answer=Question, request=Asking)
POST_LATER = Route("POST", "/questions/<id>/later", answer=Question, request=Later)
POST_FILE = Route("POST", "/questions/<id>/files", answer=Kept, request=bytes)
POST_SPEECH = Route("POST", "/questions/<id>/speech", answer=Heard, request=bytes)
GET_SPEECH = Route("GET", "/questions/<id>/speech/<heard>", answer=Heard)

FEATURE = Feature("questions", "oracle-questions", (
    GET_QUESTION, GET_FILE, POST_ANSWER, POST_ASK_BACK, POST_LATER, POST_FILE, POST_SPEECH,
    GET_SPEECH))
