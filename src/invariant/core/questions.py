"""What an agent's question is once it is filed, and how it moves (ADR-045
D18, D20, I8).

A :class:`Question` is the record the engine keeps (``core/questionstore``):
who asks, what is asked, the talk back and forth and every answer. What its
writer must have said before there is one is ``core/questiondraft``'s.

**Its states** are :data:`MOVES`, the diagram of D18 as a table, and
:func:`moved` is the only reader. **Which answer counts** is :func:`taken`:
the first one does, whoever gives it, and for a minute it may be changed by
somebody who has seen it. Nothing here has a default answer or an end by time,
because nobody but the user decides.

Values and functions over them. This module reads no clock and no file; who
may take a step, and the lock it is taken under, are ``domains/questions``'s.
"""

from __future__ import annotations

import hashlib
from collections.abc import Callable, Iterable, Iterator, Mapping
from dataclasses import dataclass, field, replace
from typing import Any, ClassVar, TypeVar

from .errors import InvariantError, StateError
from .store import PreservesUnknownKeys

# -- the states ------------------------------------------------------------------------

OPEN = "open"
PUT_OFF = "put_off"
ANSWERED = "answered"
READ = "read"
TAKEN_BACK = "taken_back"

#: The states in which the user still owes an answer.
WAITING = frozenset({OPEN, PUT_OFF})

#: Where each step leads from each state (D18). A pair that is not here is
#: refused. Asking back and replying change no state (I8).
MOVES: Mapping[tuple[str, str], str] = {
    **{(state, step): state for state in WAITING for step in ("ask_back", "reply")},
    **{(state, "put_off"): PUT_OFF for state in WAITING},
    **{(state, "withdraw"): TAKEN_BACK for state in WAITING},
    **{(state, "answer"): ANSWERED for state in (*WAITING, ANSWERED, READ)},
    (PUT_OFF, "remind"): OPEN,
    (ANSWERED, "read"): READ,
    (READ, "read"): READ,
}

_NOT_NOW = {
    OPEN: {"read": "It is not answered yet.", "remind": "It is not put off."},
    PUT_OFF: {"read": "It is not answered yet."},
    ANSWERED: {},
    READ: {},
    TAKEN_BACK: {},
}
_OVER = {
    ANSWERED: "It is answered already.",
    READ: "It is answered already.",
    TAKEN_BACK: "The question was taken back.",
}

#: How long an answer may be changed, in seconds from the first one (D20).
CHANGE_SECONDS = 60.0

#: The places an answer comes from, as they are said.
ORACLE = "oracle"
WINDOW = "window"
DIALOG = "dialog"
VOICE = "voice"
ANSWERED_WHERE = {ORACLE: "Answered in Oracle", WINDOW: "Answered at the Mac",
                  DIALOG: "Answered at the Mac", VOICE: "Answered by speaking"}

YOU = "you"
AGENT = "agent"


# -- the refusals ----------------------------------------------------------------------


class NotNow(InvariantError):
    """A step the question does not take in the state it is in."""


class NotTaken(InvariantError):
    """An answer that does not fit its question."""


# -- the values ------------------------------------------------------------------------

_K = TypeVar("_K", bound="_Kept")


class _Kept(PreservesUnknownKeys):
    """A value written to disk with the values it holds.

    A question lives under the invariant home, where builds of different ages
    write the same file, so each value keeps the keys it does not know
    (``PreservesUnknownKeys``), at every depth. ``_holds`` names the fields
    whose content is a value of its own.
    """

    _holds: ClassVar[Mapping[str, type[_Kept]]] = {}

    @classmethod
    def from_dict(cls: type[_K], raw: Mapping[str, Any]) -> _K:  # noqa: PYI019
        try:
            made = super().from_dict(raw)
        except TypeError as exc:
            raise StateError(f"a {cls.__name__} record lacks a part: {exc}") from exc
        changes: dict[str, Any] = {}
        for name in cls.__dataclass_fields__:  # type: ignore[attr-defined]
            value, kind = getattr(made, name), cls._holds.get(name)
            if isinstance(value, (list, tuple)):
                changes[name] = tuple(kind.from_dict(v) if kind else v for v in value)
            elif kind is not None and value is not None:
                changes[name] = kind.from_dict(value)
        return replace(made, **changes)  # type: ignore[type-var]

    def to_dict(self) -> dict:
        body = super().to_dict()
        for name in self.__dataclass_fields__:  # type: ignore[attr-defined]
            value = getattr(self, name)
            if isinstance(value, tuple):
                body[name] = [v.to_dict() if name in self._holds else v for v in value]
            elif name in self._holds and value is not None:
                body[name] = value.to_dict()
        return body


@dataclass(frozen=True)
class Choice(_Kept):
    title: str
    leads_to: str
    #: The file of the picture that shows it, or none.
    picture: str | None = None
    #: Whether it will ask for the user's signature (D20: a ruling is no answer).
    signature: bool = False
    _extra: dict = field(default_factory=dict, repr=False)


@dataclass(frozen=True)
class OpenAnswer(_Kept):
    """What stands in place of choices where only the user can word the answer."""

    helps: str
    example: str
    _extra: dict = field(default_factory=dict, repr=False)


@dataclass(frozen=True)
class Recommendation(_Kept):
    """The choice, by number, or for an open question the answer proposed."""

    why: str
    choice: int | None = None
    answer: str | None = None
    _extra: dict = field(default_factory=dict, repr=False)


@dataclass(frozen=True)
class Attached(_Kept):
    """One thing the question shows; ``file`` is its SHA-256."""

    name: str
    kind: str
    caption: str
    file: str
    type: str
    size: int
    width: int | None = None
    height: int | None = None
    page: str | None = None
    section: str | None = None
    _extra: dict = field(default_factory=dict, repr=False)


@dataclass(frozen=True)
class Talk(_Kept):
    """A line of the talk back and forth. An agent's says in ``to`` how many
    lines it had been shown when it was written."""

    by: str
    words: str
    at: float
    to: int = 0
    _extra: dict = field(default_factory=dict, repr=False)


@dataclass(frozen=True)
class Upload(_Kept):
    """A picture the user sent; ``over`` is the one they drew on, if any."""

    file: str
    type: str
    size: int
    at: float
    width: int | None = None
    height: int | None = None
    over: str | None = None
    _extra: dict = field(default_factory=dict, repr=False)


@dataclass(frozen=True)
class Answer(_Kept):
    """What a person answered, where, and when (``patterns.rst#domain.value-object``)."""

    channel: str
    at: float
    choices: tuple[int, ...] = ()
    words: str = ""
    files: tuple[str, ...] = ()
    device: str = ""
    _extra: dict = field(default_factory=dict, repr=False)


@dataclass(frozen=True)
class Asker:
    """Who asks: the project, the session, and the window it is asked from."""

    project: str
    project_name: str
    session: str
    session_name: str = ""
    host: str = ""


@dataclass(frozen=True)
class Question(_Kept):
    """One question as the engine keeps it (I8, "The store")."""

    _holds: ClassVar[Mapping[str, type[_Kept]]] = {
        "choices": Choice, "open": OpenAnswer, "recommends": Recommendation,
        "attached": Attached, "talk": Talk, "uploads": Upload, "answers": Answer}

    id: str
    project: str
    project_name: str
    session: str
    question: str
    filed: float
    session_name: str = ""
    host: str = ""
    #: What the questions filed together share, and "1 of 3" among them.
    batch: str = ""
    place: str = ""
    about: str = ""
    why_now: str = ""
    choices: tuple[Choice, ...] = ()
    open: OpenAnswer | None = None
    recommends: Recommendation | None = None
    many: bool = False
    language: str = "en"
    attached: tuple[Attached, ...] = ()
    #: What it lacks, where the project has such a question shown with a mark.
    lacks: tuple[dict, ...] = ()
    talk: tuple[Talk, ...] = ()
    #: How many lines of the talk the agent has been shown.
    shown: int = 0
    uploads: tuple[Upload, ...] = ()
    #: Every answer in the order given. The last one counts.
    answers: tuple[Answer, ...] = ()
    state: str = OPEN
    #: When the user is to be reminded of a question put off.
    until: float | None = None
    #: How often the user put it off or opened it again, which tells one
    #: sending of theirs from the next.
    put_offs: int = 0
    #: The number of the answer the agent has read last, from one.
    read: int = 0
    #: The process that waits for the answer, since when and at most until
    #: when, and since when its agent has done nothing but wait (``first``).
    waiting: dict | None = None
    #: The last wait that ended in vain, as ``first`` and ``until``.
    waited: dict | None = None
    #: The open dialog of its host that asks it: which ``call`` of the host's tool, in
    #: which ``window``, and ``since`` when (DEC_ADR_045_B236B).
    dialog: dict | None = None
    #: What was said outside the page: when its notice went, which answer the
    #: window was told of.
    told: dict = field(default_factory=dict)
    #: Why it was taken back or given up.
    reason: str = ""
    #: When nobody waits for anything more of it; what it holds goes some
    #: days after.
    closed: float | None = None
    _extra: dict = field(default_factory=dict, repr=False)

    @property
    def answer(self) -> Answer | None:
        """The answer that counts."""
        return self.answers[-1] if self.answers else None


@dataclass(frozen=True)
class QuestionSettings:
    """What a project says of its questions (``oracle.questions``, D18, D19, D22,
    D23)."""

    where: str = "both"
    window_minutes: int = 10
    incomplete: str = "refuse"
    keep_days: float = 30
    #: ``standstill``, or ``waiting``: as soon as it is filed.
    voice_when: str = "standstill"
    #: The minutes until it is offered aloud; ``None``: never.
    voice_after: int | None = 15
    #: The hours it may be, from the first to before the second; ``None``: any.
    voice_hours: tuple[int, int] | None = (8, 21)


# -- how it moves --------------------------------------------------------------------------


def moved(question: Question, step: str) -> str:
    """The state ``step`` leads to; :class:`NotNow`, in words, for a step the
    question does not take where it is."""
    try:
        return MOVES[(question.state, step)]
    except KeyError:
        said = _NOT_NOW.get(question.state, {}).get(step) or _OVER.get(
            question.state, "It cannot do that now.")
        raise NotNow(said) from None


def taken(question: Question, answer: Answer, *, after: int) -> Question | None:
    """``question`` with ``answer``, or ``None`` where another came first.

    ``after`` is how many answers whoever gives this one has seen. None seen
    and one there: this is a second first answer, which changes nothing (D20).
    All seen: it is a change, and stands if the minute is not over. Only an
    answer that would count is held to the question.
    """
    state = moved(question, "answer")
    if after != len(question.answers):
        return None
    changeable(question, answer.at)
    return replace(question, state=state, answers=(*question.answers, _fitting(question, answer)),
                   closed=None, until=None)


def changeable(question: Question, now: float) -> None:
    """Raise :class:`NotNow` unless an answer may still be given or changed."""
    moved(question, "answer")
    if question.answers and now - question.answers[0].at > CHANGE_SECONDS:
        raise NotNow("The minute for changing it is over. Write to the agent instead.")


def _fitting(question: Question, answer: Answer) -> Answer:
    """``answer`` as it is kept: its choices once each and in their order."""
    choices = tuple(sorted(set(answer.choices)))
    if not choices and not answer.words.strip() and not answer.files:
        raise NotTaken("Nothing was answered: pick a choice or say it in your own words.")
    for number in choices:
        if not 1 <= number <= len(question.choices):
            raise NotTaken(f"The question has no choice {number}.")
    if len(choices) > 1 and not question.many:
        raise NotTaken("One choice can be taken here, not several.")
    kept = {upload.file for upload in question.uploads}
    if any(file not in kept for file in answer.files):
        raise NotTaken("A picture of this answer was not kept. Send it again.")
    return replace(answer, choices=choices, words=answer.words.strip())


def asked_back(question: Question) -> tuple[Talk, ...]:
    """What the user asked that no reply has seen yet."""
    seen = max((one.to for one in question.talk if one.by == AGENT), default=0)
    return tuple(one for one in question.talk[seen:] if one.by == YOU)


def inside(hours: tuple[int, int] | None, hour: int) -> bool:
    """Whether ``hour`` is in the span ``hours``, which may go over midnight."""
    if hours is None:
        return True
    begin, end = hours
    return begin <= hour < end if begin < end else hour >= begin or hour < end


def settled(question: Question) -> bool:
    """Whether its session may land: the last answer is read, or the question
    was taken back."""
    return question.state in (READ, TAKEN_BACK)


def fingerprint(data: bytes) -> str:
    """The name a file is kept under."""
    return hashlib.sha256(data).hexdigest()


def words_hash(words: str) -> str:
    """The one spelling two sides compare typed words by, so that neither has
    to keep the words: a window's prompt hook, and the answer read from it."""
    lines = words.replace("\r\n", "\n").replace("\r", "\n").strip()
    return fingerprint(lines.encode("utf-8"))


# -- its forms in a window --------------------------------------------------------------------


def _title(question: Question) -> str:
    return f"A question for you{f' ({question.place})' if question.place else ''}"


def short(question: Question, *, where: str = "both") -> str:
    """The form for the window while the page has the whole. Where a project
    asks in Oracle only, that one waits there and no more."""
    if where == ORACLE:
        return "A question waits for you in Oracle."
    lines = [f"{_title(question)}:", question.question, *_choice_lines(question)]
    if question.recommends is not None and question.recommends.answer:
        lines.append(f"  Proposed: {question.recommends.answer}")
    lines.append("What it is about, what each choice leads to and what is attached: whole in "
                 "Oracle." if question.choices else
                 "What it is about and what is attached: whole in Oracle.")
    return "\n".join(lines)


def _choice_lines(question: Question, *, whole: bool = False) -> Iterator[str]:
    best = question.recommends.choice if question.recommends else None
    for number, one in enumerate(question.choices, start=1):
        marks = [mark for mark, holds in (("recommended", number == best),
                                          ("will ask for your sign-off", one.signature)) if holds]
        marked = f" ({', '.join(marks)})" if marks else ""
        yield f"  {number}. {one.title}{marked}"
        if whole and one.leads_to:
            yield f"     {one.leads_to}"


def whole(question: Question, path_of: Callable[[str], str]) -> str:
    """The question with every part, for a window where no page can show it.
    ``path_of`` says where a file is, by its SHA-256."""
    lines = [f"{_title(question)}:", question.question]
    if question.lacks:
        lines.append("Not complete: " + "; ".join(
            f"{one.get('part')} {one.get('says')}" for one in question.lacks))
    for head, text in (("What this is about", question.about), ("Why now", question.why_now)):
        if text:
            lines += ["", f"{head}: {text}"]
    if question.choices:
        many = " (several may be taken)" if question.many else ""
        lines += ["", f"Your choice{many}:", *_choice_lines(question, whole=True)]
    if question.open is not None:
        lines += ["", f"What helps: {question.open.helps}",
                  f"For example: {question.open.example}"]
    best = question.recommends
    if best is not None and best.answer:
        lines.append(f"Proposed answer: {best.answer}. {best.why}")
    elif best is not None:
        lines.append(f"The agent recommends {best.choice}: {best.why}")
    if question.attached:
        lines += ["", "Attached:"]
        lines += [f"  {one.caption}: {path_of(one.file)}" for one in question.attached]
    return "\n".join(lines)


def standing(questions: Iterable[Question]) -> tuple[str, ...]:
    """A line for each question its agent still has to do with, for an agent
    whose window was opened again or that is answered in it. It is read by the
    agent alone, so it says the id and the command."""
    said = []
    for one in questions:
        if settled(one):
            continue
        state = ("is answered and you have not read it" if one.state == ANSWERED
                 else "is not answered yet")
        said.append(f"Your question “{one.question}” {state}: run invariant ask wait {one.id}")
    return tuple(said)
