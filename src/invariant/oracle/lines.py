"""A project as a line: its stops around now, and its own sentence (ADR-045 D3, I5).

Part of the feature ``oracle-queues``. What a stop is comes from
``stopkinds``; here they are put in order, neighbours with one cause fold into
one, what is too far from now is counted, and the line is given the worst of
its stops as its sentence. "Under way" needs a window that is open.

A line is made of value objects (``patterns.rst#domain.value-object``) by pure
functions over the reads.
"""

from __future__ import annotations

from collections.abc import Sequence

from .contract.lines import End, Line, Stop, Stops
from .linehalts import said_of
from .linewords import headed, many
from .reads import OPEN, Reads, Usage
from .reads import Project as Machine
from .stopkinds import (
    DONE,
    ENDED,
    NOT_BEGUN,
    NOW,
    QUEUED,
    STARTED,
    Case,
    Cause,
    Kind,
    answered,
    cause_of,
    is_opening,
    judged_stops,
    opened,
    reopening_says,
    still_for,
    stuck_says,
)

#: How many stops each way the first screen and one more asking draw.
AROUND = 8
MORE = 20

PAST = "past"
NEXT = "next"


def _stop(case: Case, kind: Kind, tasks: bool) -> Stop:
    return Stop(case.key, kind.id, 1, case.title, kind.says(case), opened(case, tasks))  # type: ignore[arg-type]


def _folded(judged: Sequence[tuple[Case, Kind]], tasks: bool) -> list[Stop]:
    """Neighbours of one kind and one cause as one stop."""
    groups: list[list[tuple[Case, Kind]]] = []
    for case, kind in judged:
        last = groups[-1][-1] if groups else None
        if (last is not None and kind.folds and last[1] is kind
                and _alike(last[0]) == _alike(case)):
            groups[-1].append((case, kind))
        else:
            groups.append([(case, kind)])
    stops, seen = [], set()
    for group in groups:
        case, kind = group[0]
        if len(group) == 1:
            stops.append(_stop(case, kind, tasks))
            continue
        cause = cause_of(case)
        key = behind_key(case.project, cause)
        if key in seen:
            key = f"{key}:{case.task.id}"  # type: ignore[union-attr]
        seen.add(key)
        stops.append(Stop(key, kind.id, len(group), many(len(group), "task"),  # type: ignore[arg-type]
                          kind.says(case), "sheet"))
    return stops


def _alike(case: Case) -> tuple[object, ...]:
    """What makes two neighbours one: their cause, and for those that only wait,
    all they wait for."""
    waits = tuple(w.on for w in case.task.waits) if cause_of(case).how == "open" else ()  # type: ignore[union-attr]
    return cause_of(case).id, waits, bool(case.task.loop)  # type: ignore[union-attr]


def behind_key(project: Machine, cause: Cause) -> str:
    return f"{project.key}|stop:behind:{cause.id}"


def _parted(judged: Sequence[tuple[Case, Kind]],
            tasks: bool) -> tuple[list[Stop], list[Stop], list[Stop]]:
    """The stops behind now, at now and before it."""
    past = [(c, k) for c, k in judged if k.id in ENDED]
    # Those whose end is known stand by it, those from before in the queue's order.
    past.sort(key=lambda found: found[0].task.ended.ended  # type: ignore[union-attr]
              if found[0].task.ended is not None else float("-inf"))  # type: ignore[union-attr]
    now = [_stop(c, k, tasks) for c, k in judged if k.id in NOW]
    return (_folded(past, tasks), now,
            _folded([(c, k) for c, k in judged if k.id not in NOW | ENDED], tasks))


def _end(stops: Sequence[Stop], at: str, word: str) -> End | None:
    n = sum(stop.count for stop in stops)
    return End(n, f"{n} {word}", at) if n else None


_UNREAD = {
    "queue": "Its line cannot be read on the Mac now.",
    "ledger": "What is under way here cannot be read on the Mac now.",
    "scan": "It cannot be read on the Mac now.",
}


def unread_says(project: Machine) -> str:
    """Why nothing can be said of a project that cannot be read."""
    return _UNREAD.get(project.unread or "", _UNREAD["scan"])


def line(reads: Reads, project: Machine, around: int = AROUND, *, tasks: bool = False) -> Line:
    """One project's line, ``around`` stops each way of now. ``tasks`` says that a task has
    a screen of its own in this app."""
    if project.unread is not None:
        return Line(project.key, project.name, project.tint, "Cannot be read", "bad", "", (), (),
                    (), None, None, False, unread_says(project))
    judged = judged_stops(project, reads.usage, reads.at)
    past, now, coming = _parted(judged, tasks)
    drawn, left = past[-around:], past[:-around]
    ahead, rest = coming[:around], coming[around:]
    says, tone = _says(project, reads.usage, judged)
    return Line(
        project.key, project.name, project.tint, says, tone, _totals(project),  # type: ignore[arg-type]
        tuple(drawn), tuple(now), tuple(ahead),
        _end(left, drawn[0].key, "earlier") if left else None,
        _end(rest, ahead[-1].key, "more") if rest else None,
        not now and not coming, None)


def _totals(project: Machine) -> str:
    """How much there is of each, but for suggestions put off. What there is none of is not said: the line's
    sentence says already that there is nothing to do."""
    to_do = sum(1 for t in project.tasks if t.state in (QUEUED, STARTED) and not t.offered)
    done = sum(1 for t in project.tasks if t.state == DONE)
    offered = sum(1 for t in project.tasks if t.suggested and t.put_off is None)
    return ", ".join(said for n, said in (
        (to_do, f"{to_do} to do"), (done, f"{done} finished"),
        (offered, many(offered, "suggestion"))) if n)


def more(reads: Reads, project: Machine, side: str, at: str, *,
         tasks: bool = False) -> Stops | None:
    """The stops of ``side`` beyond the one with the key ``at``; ``None`` where the
    line has no such stop there any more."""
    past, _, coming = _parted(judged_stops(project, reads.usage, reads.at), tasks)
    stops = past if side == PAST else coming
    place = next((n for n, stop in enumerate(stops) if stop.key == at), None)
    if place is None:
        return None
    if side == PAST:
        found = stops[max(0, place - MORE):place]
        left = stops[:max(0, place - MORE)]
        return Stops(tuple(found), _end(left, found[0].key, "earlier") if left else None)
    found, left = stops[place + 1:place + 1 + MORE], stops[place + 1 + MORE:]
    return Stops(tuple(found), _end(left, found[-1].key, "more") if left else None)


# -- the line's own sentence ----------------------------------------------------------------


#: What a sentence over a line counts: each is a track of its own at now.
_TRACKS = frozenset({"asks", "stuck", "running", "reopening"})


def _says(project: Machine, usage: Usage,
          judged: Sequence[tuple[Case, Kind]]) -> tuple[str, str]:
    """The worst of its stops, then how many tasks are cut off. Its tone is that of
    what the project does: tasks cut off beside work that goes on have a card and a
    red stop of their own, and colour no line that is well otherwise."""
    tracks = [(case, kind) for case, kind in judged
              if kind.id in _TRACKS and not (kind.id == "stuck" and case.paused_loss)]
    said, tone = (_several(project, tracks) if len(tracks) > 1
                  else _head(project, usage, judged))
    never = sum(1 for case, kind in judged if kind.id == "never"
                and not (project.holding and cause_of(case).how == "loop"))
    if never:
        said += f", {never if len(tracks) > 1 else many(never, 'task')} cut off"
    return said, tone


def _several(project: Machine, tracks: Sequence[tuple[Case, Kind]]) -> tuple[str, str]:
    """How many are under way, and on how many the user is called. One whose window
    is gone is not under way, so a call on it is said to be on another."""
    calls = [case for case, kind in tracks if kind.id in ("asks", "stuck")]
    going = [case for case, kind in tracks
             if case.window == OPEN and (kind.id == "asks" or (
                 kind.id == "running" and still_for(case) is None))]
    under_way = f"{many(len(going), 'task')} under way"
    if calls:
        lost = [case for case in calls if case not in going]
        tone = "warn" if going or any(kind.id == "asks" for _, kind in tracks) else "bad"
        if not going or 0 < len(lost) < len(calls):
            of = f" of {len(tracks)}" if len(calls) < len(tracks) else ""
            return f"Your call on {len(calls)}{of} tasks", tone
        return (f"{under_way}, your call on "
                + (many(len(lost), "other") if lost else str(len(calls)))), tone
    running = [case for case, kind in tracks if kind.id == "running"]
    reopening = len(tracks) - len(running)
    if not running:
        return f"{reopening} conversations closed, reopening by themselves", "plain"
    said = under_way if going else _working(running)
    said += f", {reopening} reopening" if reopening else ""
    return said + (", then paused" if project.paused else ""), "plain"


def _head(project: Machine, usage: Usage,
          judged: Sequence[tuple[Case, Kind]]) -> tuple[str, str]:
    """The sentence where at most one task is at now."""
    def of(kind: str) -> list[Case]:
        return [case for case, found in judged if found.id == kind]

    for case in of("asks"):
        return "Your call: it needs your answer" if answered(case) else "Your call", "warn"
    for case in of("stuck"):
        if not case.paused_loss:
            return headed(stuck_says(case)), "bad"
    if running := of("running"):
        return _working(running) + (", then paused" if project.paused else ""), "plain"
    for case in of("reopening"):
        return headed(reopening_says(case)), "plain"
    halt = said_of(project, usage)
    if halt is not None:
        return halt.says(project), halt.tone
    # Nothing moves by itself, and what is cut off is why: then that is what it is about.
    tone = "bad" if of("never") else "plain"
    if quiet := of("quiet"):
        return ("Nothing under way, a conversation is open" if len(quiet) == 1
                else f"Nothing under way, {len(quiet)} conversations are open"), tone
    if any(t.state == QUEUED for t in project.tasks):
        return "Nothing under way", tone
    return "Nothing to do", "plain"


def _working(running: Sequence[Case]) -> str:
    """What is at work: only a window that is open and not still counts."""
    working = [case for case in running if case.window == OPEN and still_for(case) is None]
    if len(working) > 1:
        return f"{len(working)} tasks under way"
    if working:
        return ("Under way" if working[0].task is not None
                else "Under way, in a conversation opened by hand")
    still = [case for case in running if still_for(case) is not None]
    if len(still) == 1:
        return f"Its conversation has been still for {still_for(still[0])}"
    if still:
        return f"Nothing moves in {len(still)} conversations"
    opening = sum(map(is_opening, running))
    if not opening:
        return (headed(NOT_BEGUN) if len(running) == 1
                else f"{len(running)} conversations are open, their tasks have not begun")
    return "Opening a conversation" if opening == 1 else f"Opening {opening} conversations"
