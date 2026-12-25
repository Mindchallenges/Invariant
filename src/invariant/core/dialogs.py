"""What a filed question is in a host's own dialog (DEC_ADR_045_B236B).

A host may have a tool that asks its user in a dialog. How its call is spelled
and what it can hold is the host's (``hosts/claude_code_dialog``); what is the
same for every host is here: which filed questions a dialog asks, whether it
may open now, and an answer as the one line a dialog has room for.

Values (``patterns.rst#domain.value-object``) and functions over them. This
module reads no file and no clock.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

from .questions import (
    ANSWERED,
    OPEN,
    ORACLE,
    PUT_OFF,
    READ,
    WAITING,
    Answer,
    Question,
    asked_back,
)

#: Why a dialog may not open, or is to be closed, besides the state a question is in:
#: its user asked back, and no reply has seen that yet.
ASKED_BACK = "asked"
#: Oracle could not close it (:func:`barred`).
UNCLOSED = "unclosed"
#: A dialog of another conversation asks it now (:func:`elsewhere`).
ELSEWHERE = "elsewhere"


@dataclass(frozen=True)
class Asked:
    """One question as a dialog asks it: its words, its choices in order, and
    whether several may be taken."""

    text: str
    choices: tuple[str, ...]
    many: bool = False


@dataclass(frozen=True)
class Tapped:
    """What came back for one question: the choices, by number, and own words.
    ``text`` is the line they were read from."""

    choices: tuple[int, ...] = ()
    words: str = ""
    text: str = field(default="", compare=False)


@dataclass(frozen=True)
class Dialogs:
    """The calls of the host's tool that ask some filed questions."""

    #: The tool's name; empty where the host has none.
    tool: str
    calls: tuple[Mapping[str, Any], ...]
    #: The ids of the questions they ask.
    asks: tuple[str, ...]
    #: Whether the window has to show the whole text first, since no page can.
    after_the_form: bool


def _words(text: str) -> str:
    return " ".join(text.split())


def same(asked: Asked, question: Question) -> bool:
    """Whether a dialog asks ``question``: its words, its choices in their order and
    its kind, each equal. What it says of a choice may be shorter than what was filed."""
    return (_words(asked.text) == _words(question.question) and asked.many == question.many
            and [_words(one) for one in asked.choices]
            == [_words(one.title) for one in question.choices])


def filed(asked: Sequence[Asked], questions: Sequence[Question]) -> tuple[Question, ...]:
    """The question each part of a dialog asks, one of its own for each; none where one
    part was not filed, or is over. Of two alike the later one is meant, and of two
    filed together one that is open still."""
    left = sorted((one for one in questions if one.state in (*WAITING, ANSWERED)),
                  key=lambda one: (-one.filed, one.state != OPEN))
    found = []
    for part in asked:
        mine = next((one for one in left if same(part, one)), None)
        if mine is None:
            return ()
        left.remove(mine)
        found.append(mine)
    return tuple(found)


def elsewhere(question: Question, window: str, alive: Callable[[int], bool]) -> bool:
    """Whether a dialog of another window asks it now: a hook waits beside that one."""
    note, waiting = question.dialog or {}, question.waiting or {}
    return bool(note) and note.get("window") != window and alive(waiting.get("process", 0))


def barred(where: str, *, reaches: Callable[[], bool], closes: Callable[[], bool]) -> str | None:
    """Why no filed question may be asked in a dialog here, whatever its state: the
    project asks in Oracle alone, or Oracle could not close the dialog. Neither holds
    where no alert reaches the user, since they must be askable somewhere."""
    if not reaches():
        return None
    if where == ORACLE:
        return ORACLE
    return None if closes() else UNCLOSED


def standing(questions: Sequence[Question]) -> str | None:
    """Why a dialog that asks these may not open: ``answered`` or ``put_off``,
    the state one of them is in, or :data:`ASKED_BACK`; ``None`` where each
    is open and waits for its user alone."""
    states = {one.state for one in questions}
    return next((state for state in (ANSWERED, PUT_OFF) if state in states),
                ASKED_BACK if any(asked_back(one) for one in questions) else None)


def still_asked(question: Question, questions: Iterable[Question],
                ) -> tuple[tuple[Question, ...], tuple[Question, ...]]:
    """What of the filing ``question`` belongs to is open: those that may be asked in a
    dialog again, and those the user asked back about, which wait for a reply first."""
    together = [one for one in questions if one.state == OPEN and (
        one.id == question.id or (one.batch and one.batch == question.batch))]
    return (tuple(one for one in together if not asked_back(one)),
            tuple(one for one in together if asked_back(one)))


def shown(questions: Iterable[Question]) -> dict[tuple[str, str], str]:
    """How what the dialog of each window asks stands, by the project's key and the
    window's id: ``open`` while one of its questions waits, ``answered`` once each has
    an answer. A window is left out where that is not known: a question of the call is
    not there, cannot be read or was taken back. The newest call is the one that stands."""
    calls: dict[tuple[str, str], dict[str, list[Question]]] = {}
    for one in sorted((one for one in questions if one.dialog),
                      key=lambda one: one.dialog["since"], reverse=True):
        calls.setdefault((one.project, one.dialog["window"]), {}).setdefault(
            one.dialog["call"], []).append(one)
    found = {}
    for window, by_call in calls.items():
        asked = next(iter(by_call.values()))
        if any(one.state in WAITING for one in asked):
            found[window] = OPEN
        elif len(asked) == asked[0].dialog.get("of") and all(
                one.state in (ANSWERED, READ) for one in asked):
            found[window] = ANSWERED
    return found


def said(question: Question, answer: Answer) -> str:
    """``answer`` in one line."""
    parts = []
    if answer.choices:
        parts.append(", ".join(question.choices[number - 1].title for number in answer.choices))
    if answer.words:
        parts.append(f"In their words: {answer.words}" if parts else answer.words)
    if answer.files:
        many = "picture" if len(answer.files) == 1 else "pictures"
        parts.append(f"With {len(answer.files)} {many}")
    return ". ".join(parts)
