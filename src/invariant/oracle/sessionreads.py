"""The facts of one task's row, as values (ADR-045 I14).

The assessed document says of a session in many places what is so: its route
and where on it it stands, its plan, what it waits for or failed at, the step
that is due, what stops it. :func:`about` gathers that once for every screen
of the app, as ``oracle/panel`` does for today's page from the same row. It
**words nothing**: a cause, a rule and a step keep the engine's own names, and
what they mean for a person is the feature's to say. What a row does not say is
``None`` or empty, never guessed. :func:`left_of` says the same of a row no task has:
a conversation or a folder that outlived its own (I26B).

The values are value objects (``patterns.rst#domain.value-object``) made by
pure functions over a row.
"""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from ..core.plainwords import plain
from . import attach
from .scan import ROW_HOST, ROW_WORKTREE, row_key
from .signals import ORPHAN_HOST, TURN_BACKGROUND

#: What an event of the record is, in the engine's names.
PERMISSION = "permission"
QUESTION = "question"
BLOCKED = "blocked"
DEGRADED = "degraded"
TURN_BEGAN = "turn_running"
TURN_ENDED = "turn_ended"
PLAN = "plan"

#: Two programs say that they are one conversation (:class:`Left`); every other state is the
#: scan's own class of it (``signals.orphan_class``).
CONFLICT = "conflict"


@dataclass(frozen=True)
class Sign:
    """Something the oracle found about the session (``oracle/signals``): its
    kind, its cause or an empty text, and whether it calls for the user."""

    kind: str
    cause: str
    alert: bool


@dataclass(frozen=True)
class Due:
    """The step that is recommended next, exactly as it would run; ``kind`` says
    whether it can be run, opens a terminal, or only informs, and ``reason``
    why it does no more than that. ``masked`` names what may not be shown."""

    kind: str
    argv: tuple[str, ...]
    env: Mapping[str, str]
    masked: tuple[str, ...]
    cwd: str | None
    reason: str


@dataclass(frozen=True)
class Stopper:
    """A checkpoint that stops the work: its rule's id, what it found in the
    rule's own words, and the states it keeps the work from."""

    rule: str
    found: str
    to: tuple[str, ...]


@dataclass(frozen=True)
class Event:
    """Something that happened, by its kind, and when."""

    kind: str
    at: float


@dataclass(frozen=True)
class Facts:
    """All that is known of one session beside what ``reads.Session`` says.

    ``route`` is its methodology and ``state`` where on it it stands; ``over``
    says that nothing follows on it. ``failed`` is how many tests failed in the
    last run, ``None`` where none did or none ran. ``refused`` are the rules
    that refused its last step. ``stops_old`` says that ``stops`` were found
    before the last change. ``behind_it`` is how many agents and commands it
    left at work while its turn is over. ``attach`` is the key that opens its
    window in a terminal. ``choices`` are the things that stop its work with the ways past
    each, as ``core/routes`` has them, and ``asked`` the checkpoints that answered.
    """

    route: str | None
    state: str | None
    over: bool
    done: int
    parts: int
    signs: tuple[Sign, ...]
    failed: int | None
    refused: tuple[str, ...]
    due: Due | None
    stops: tuple[Stopper, ...]
    stops_old: bool
    behind_it: tuple[int, int] | None
    attach: str | None
    events: tuple[Event, ...]
    branch: str | None
    folder: str | None
    choices: tuple[Mapping[str, Any], ...] = ()
    asked: frozenset[str] = frozenset()


@dataclass(frozen=True)
class Left:
    """Something that outlived its task and calls for nobody: a ``folder``, else a
    conversation.

    ``key`` is its row's, by which its step is asked for. ``title`` is the name it was opened
    with. ``alive`` says whether a conversation is open, ``None`` where nobody can tell, and
    ``state`` is the scan's class of it, or :data:`CONFLICT`. ``since`` is when something last
    happened in it. ``due`` is the step the engine recommends: where none can be run its
    ``reason`` names why. ``id`` is the conversation's own, which is technical, as ``path`` and
    ``branch`` of a folder are.
    """

    project: str
    key: str
    folder: bool
    title: str | None
    alive: bool | None
    state: str
    since: float | None
    due: Due | None
    path: str | None
    branch: str | None
    id: str | None


def about(row: Mapping[str, Any]) -> Facts:
    """The facts of a session's row in the assessed document."""
    pipeline = _mapping(row.get("pipeline"))
    record = _mapping(window_of(row).get("attention"))
    gates = _mapping(row.get("gates"))
    failed = _mapping(pipeline.get("last_test")).get("failed")
    return Facts(
        route=_text(pipeline.get("methodology")), state=_text(pipeline.get("state")),
        over=bool(pipeline.get("terminal")),
        done=int(row.get("plan_done") or 0), parts=int(row.get("plan_total") or 0),
        signs=signs_of(row),
        failed=failed if type(failed) is int and failed > 0 else None,
        refused=tuple(sorted(str(r) for r in _mapping(record.get(BLOCKED)).get("rules") or ())),
        due=_due(_mapping(row.get("recommendation"))),
        stops=tuple(Stopper(str(g.get("rule_id") or ""), str(g.get("message") or ""),
                            tuple(str(state) for state in g.get("to") or ()))
                    for g in _mappings(gates.get("owed")) if g.get("blocks")),
        stops_old=bool(gates.get("stale")),
        behind_it=_behind(row), attach=attach.offer(row), events=_events(row, record),
        branch=_text(row.get("branch")),
        folder=_text(row.get("worktree")) or _text(row.get("path")) or _text(row.get("root")),
        choices=tuple(_mappings(gates.get("choices"))),
        asked=frozenset(str(gate) for gate in gates.get("asked") or ()))


def left_of(row: Mapping[str, Any]) -> Left | None:
    """What of ``row`` is left over; ``None`` for a task's, for one that could not be read, and
    for one that calls for the user, which has a card."""
    kind, signs, host = row.get("kind"), signs_of(row), window_of(row)
    if kind not in (ROW_HOST, ROW_WORKTREE) or any(sign.alert for sign in signs):
        return None
    alive = host.get("alive")
    return Left(
        project=str(row.get("project") or ""), key=row_key(dict(row)),
        folder=kind == ROW_WORKTREE, title=opened_as(row),
        alive=alive if isinstance(alive, bool) else None,
        state=CONFLICT if host.get("pid_conflict") else next(
            (sign.cause for sign in signs if sign.kind == ORPHAN_HOST), ""),
        since=_time(row.get("last_activity")), due=_due(_mapping(row.get("recommendation"))),
        path=_text(row.get("path")), branch=_text(row.get("branch")),
        id=_text(host.get("host_session_id")))


def signs_of(row: Mapping[str, Any]) -> tuple[Sign, ...]:
    """What the oracle found about a row, in its order."""
    return tuple(Sign(str(s.get("kind") or ""), str(s.get("cause") or ""), bool(s.get("alert")))
                 for s in _mappings(row.get("signals")))


def opened_as(row: Mapping[str, Any]) -> str | None:
    """What a conversation no task belongs to goes by: the name its window was opened with,
    as :func:`spelled` says it."""
    return spelled(_text(window_of(row).get("launched_name")))


def spelled(name: str | None) -> str | None:
    """The name of a window as words; ``None`` where it has none or one that is no plain
    words. Whoever opens one asks here what it will go by (ADR-045 I26D)."""
    said = re.sub(r"[-_\s]+", " ", name or "").strip()
    return said[0].upper() + said[1:] if said and plain(said) else None


def window_of(row: Mapping[str, Any]) -> Mapping[str, Any]:
    """The row's current window, else its first; empty where it never had one."""
    hosts = _mappings(row.get("hosts"))
    return next((h for h in hosts if h.get("current")), hosts[0] if hosts else {})


def _due(advice: Mapping[str, Any]) -> Due | None:
    if not advice:
        return None
    return Due(str(advice.get("kind") or ""), tuple(advice.get("argv") or ()),
               dict(advice.get("env") or {}), tuple(advice.get("masked") or ()),
               _text(advice.get("cwd")), str(advice.get("reason") or ""))


def _behind(row: Mapping[str, Any]) -> tuple[int, int] | None:
    if row.get("turn_state") != TURN_BACKGROUND:
        return None
    counts = _mapping(row.get("background"))
    return int(counts.get("agents") or 0), int(counts.get("commands") or 0)


def _events(row: Mapping[str, Any], record: Mapping[str, Any]) -> tuple[Event, ...]:
    """What the window's record and the plan say happened, the newest first."""
    waiting = _mapping(record.get("waiting"))
    found = [(waiting.get("kind"), waiting.get("since"))
             if waiting.get("kind") in (PERMISSION, QUESTION) else (None, None)]
    found += [(kind, _mapping(record.get(kind)).get("since")) for kind in (BLOCKED, DEGRADED)]
    if record.get("turn") in ("running", "ended"):
        found.append((f"turn_{record['turn']}", record.get("turn_since")))
    found.append((PLAN, row.get("plan_touched")))
    events = [Event(str(kind), at) for kind, said in found
              if kind is not None and (at := _time(said)) is not None]
    return tuple(sorted(events, key=lambda e: -e.at))


def _mapping(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def _mappings(value: Any) -> Sequence[Mapping[str, Any]]:
    return [v for v in value if isinstance(v, Mapping)] if isinstance(value, (list, tuple)) else []


def _text(value: Any) -> str | None:
    return value if isinstance(value, str) and value else None


def _time(value: Any) -> float | None:
    """A time as the records write them: an ISO text, or seconds."""
    if isinstance(value, str):
        try:
            return datetime.fromisoformat(value).timestamp()
        except ValueError:
            return None
    return (float(value) if isinstance(value, (int, float)) and not isinstance(value, bool)
            else None)
