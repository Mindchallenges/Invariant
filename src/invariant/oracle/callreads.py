"""Who calls for the user, and with what, as values (ADR-045 I14, I15B).

**One place says what of a row calls now** (:func:`calling`), so a task's stop, its card,
its screen and its conversation cannot part. The scan's signals say what is so; which of
them wants something of the user depends on how the conversation is and whether the agent
is at work: what an agent may still settle itself calls nobody until its turn is over, and
an agent that is not there waits for nobody. Work a checkpoint refused is not finished,
and one that has landed asks for nothing more. What a cause means for a person is the
feature's that words it.

While an agent is at work this is less than today's page shows: that page groups by the
signals alone (``oracle/panel``).

A call is a value object (``patterns.rst#domain.value-object``); the rest are pure
functions over the scan's assessed document.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from .scan import ROW_ERROR, ROW_HOST, ROW_SESSION, row_key
from .sessionreads import Sign, opened_as, signs_of, window_of
from .signals import (
    DOCS_GRANTED,
    ERROR,
    FINISHED,
    GATE_BLOCKED,
    STALLED,
    STRANDED,
    STUCK,
    STUCK_REPORTED,
    STUCK_WINDOW,
    TEARDOWN_PENDING,
    TURN_BACKGROUND,
    TURN_BUSY,
    TURN_IDLE,
    WAITING,
    WAITING_FILED,
)

#: What a call is of: a task, a conversation no task belongs to, or something that
#: could not be read.
TASK, TALK, UNREAD = "task", "talk", "unread"
_KINDS = {ROW_SESSION: TASK, ROW_HOST: TALK, ROW_ERROR: UNREAD}

#: Two signs more than the scan has: a typing found that no agent is in the place its
#: conversation is open in, and one that asked is in a window nobody can tell of.
LEFT, UNTOLD = "left", "untold"

#: What a task asks beside a prompt (``permission``, ``question``, ``input``) and a
#: ``filed`` question: it reported that it does not get on, the documents it needed are
#: free, or a checkpoint refused its last step.
REPORT, DOCS, REFUSED = "report", "docs", "refused"
#: Those a message to the agent answers.
REPLY = frozenset({REPORT, DOCS, REFUSED})
_REPLIES = {(STUCK, STUCK_REPORTED): REPORT, (DOCS_GRANTED, ""): DOCS, (GATE_BLOCKED, ""): REFUSED}

#: What is said first of a row, by kind and cause; a cause that is not here goes by its
#: kind. What holds the agent comes before what is finished, and that before what is wrong.
_ORDER = (
    (WAITING, "permission"), (WAITING, "question"), (WAITING, ""), (WAITING, WAITING_FILED),
    (UNTOLD, ""), *_REPLIES, (FINISHED, "reviewed"), (FINISHED, ""), (LEFT, ""),
    (ERROR, "tests"), (ERROR, ""), (STRANDED, ""), (STALLED, ""), (STUCK, ""))


@dataclass(frozen=True)
class Call:
    """One row that calls. ``key`` is the row's on today's page, ``title`` the name of
    a conversation without a task, and ``readable`` says that it is open to be read.
    ``causes`` has what is said first at its beginning, and ``error`` why it cannot be read,
    which is technical."""

    project: str
    key: str
    kind: str
    session: str | None
    title: str | None
    causes: tuple[Sign, ...]
    readable: bool
    error: str | None = None


def silent(sign: Sign) -> bool:
    """Whether nothing happened for longer than it should, and no answer is waited for."""
    return sign.kind == STALLED or sign.kind == STUCK and sign.cause not in (
        STUCK_REPORTED, STUCK_WINDOW)


def untold(sign: Sign) -> bool:
    """Whether it asked for something in a window nobody can tell of."""
    return sign.kind == UNTOLD


def asked(sign: Sign) -> str | None:
    """What an agent waits for that ``sign`` speaks of, in the reads' names; ``None`` where
    it waits for nothing."""
    if sign.kind == WAITING:
        return sign.cause or "input"
    return _REPLIES.get((sign.kind, sign.cause))


def calling(row: Mapping[str, Any], reopens: bool = False) -> tuple[Sign, ...]:
    """The signs of a task's or a conversation's row that call for the user now. Where its
    closed conversation ``reopens`` by itself, its agent is about to go on with it."""
    signs, window = signs_of(row), window_of(row)
    alive = window.get("alive")
    turn = row.get("turn_state") if alive is not False else TURN_IDLE
    if any(sign.kind == TEARDOWN_PENDING for sign in signs):     # nothing is to be done but to ask
        signs = tuple(sign for sign in signs if sign.kind == WAITING
                      and (alive or sign.cause == WAITING_FILED))
    refused = bool((window.get("attention") or {}).get("blocked"))
    left = any(sign.kind == LEFT for sign in signs)
    found = [sign for sign in signs if _calls(sign, alive, turn, left)
             and not (reopens and alive is not True and _settles(sign))
             and not (refused and sign.kind == FINISHED)]
    if alive is None and window:        # nobody can tell that it still asks
        waits = [sign for sign in found if asked(sign) not in (None, WAITING_FILED)]
        found = [sign for sign in found if sign not in waits]
        found += [Sign(UNTOLD, "", True)] if waits else []
    return tuple(sorted(found, key=_rank))


def _calls(sign: Sign, alive: bool | None, turn: str | None, left: bool) -> bool:
    asks = asked(sign)
    if asks == WAITING_FILED or sign.kind == STRANDED:
        return True
    if asks in REPLY:
        return not left and turn not in ((TURN_BUSY, TURN_BACKGROUND) if asks == REFUSED
                                         else (TURN_BUSY,))
    if asks is not None:
        return not left and alive is not False
    if sign.kind == FINISHED or (sign.kind, sign.cause) == (ERROR, "tests"):
        # What it left going brings the agent back by itself, and it may still change this.
        return turn not in (TURN_BUSY, TURN_BACKGROUND)
    if sign.kind == LEFT:
        return True
    return alive is True and not left and (sign.kind == ERROR or silent(sign))


def _settles(sign: Sign) -> bool:
    """Whether an agent that comes back may settle it without the user."""
    return (asked(sign) in REPLY or sign.kind == FINISHED
            or (sign.kind, sign.cause) == (ERROR, "tests"))


def _rank(sign: Sign) -> int:
    named = (sign.kind, sign.cause)
    return _ORDER.index(named if named in _ORDER else (sign.kind, ""))


def calls(document: Mapping[str, Any]) -> tuple[Call, ...]:
    """Every row that calls, in the scan's order."""
    found = []
    for project in document.get("projects") or ():
        for row in project.get("rows") or ():
            kind = _KINDS.get(row.get("kind"))
            causes: Sequence[Sign] = (
                () if kind is None else signs_of(row) if kind == UNREAD else calling(row))
            if kind is None or not causes and kind != UNREAD:
                continue
            found.append(Call(
                project["project"]["key"], row_key(dict(row)), kind,
                row.get("session_id") or None, opened_as(row) if kind == TALK else None,
                tuple(causes), window_of(row).get("alive") is True,
                str(row["error"]) if row.get("error") else None))
    return tuple(found)
