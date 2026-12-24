"""What each task and each open session of a project is, right now (ADR-045 D3, I5).

Part of the feature ``oracle-queues``. **:data:`KINDS` is D3's table.** Its
entries are asked in their order and the first that holds decides. An entry
also says how the stop stands, what that means and what comes if nothing is
done, and which actions belong to it in which order, so a new kind is a new
entry and nothing else tests one.

**A stop is true.** "Running" needs a window the scan sees open, or one that is
opening. A job whose window is gone says so from the first read, whatever the
chain has noted. What cannot be told is said to be so.

Every function is pure over the reads. A case is a value object
(``patterns.rst#domain.value-object``); the table names no pattern.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, replace

from ..core.plainwords import plain
from .linehalts import comes, first_ready, halt_after, halt_of, windows_said
from .linewords import day, many, named, quoted, short_span, since, span
from .reads import (
    GONE,
    OPEN,
    REPORT,
    UNTOLD,
    Project,
    Session,
    Start,
    Subject,
    Task,
    Usage,
)
from .slots import meanwhile

QUEUED, STARTED, DONE, FAILED = "queued", "started", "done", "failed"


@dataclass(frozen=True)
class Cause:
    """Why a task can never start, or what several wait for together: what stands
    in a fold's key, how it came to be, and its title."""

    id: str
    #: ``failed``, ``gone`` (taken off the queue), ``closed`` (given up), ``loop``
    #: or ``open``, which may still be met.
    how: str
    title: str | None = None


@dataclass(frozen=True)
class Case:
    """One stop's facts: its task, its session, or both, with the start the chain
    follows for it. ``first``: of those that are ready, it is next."""

    project: Project
    usage: Usage
    now: float
    task: Task | None = None
    start: Start | None = None
    session: Session | None = None
    cause: Cause | None = None
    first: bool = False

    @property
    def window(self) -> str:
        return self.session.window if self.session is not None else GONE

    @property
    def paused_loss(self) -> bool:
        """Its window is gone, and it would be opened again but for the pause."""
        lost = self.start.lost if self.start is not None else None
        return (self.project.paused and self.start is not None
                and (lost is None or lost.due or lost.why == "paused"))

    @property
    def alone(self) -> bool:
        """Whether nothing else runs or starts in the project beside it."""
        return self.project.alone

    @property
    def subject(self) -> Subject:
        return self.task if self.task is not None else self.session  # type: ignore[return-value]

    @property
    def title(self) -> str:
        return self.subject.title

    @property
    def key(self) -> str:
        if self.task is None:
            return f"{self.project.key}|stop:session:{self.session.id}"  # type: ignore[union-attr]
        return f"{self.project.key}|stop:{self.task.id or f'item:{self.task.item}'}"

    @property
    def followed(self) -> bool:
        return self.start is not None

    def queued(self) -> bool:
        return self.task is not None and self.task.state == QUEUED

    def started(self) -> bool:
        return self.task is not None and self.task.state == STARTED


def _never(project: Project, task: Task) -> Cause | None:
    """What keeps ``task`` from ever starting, and how that came to be."""
    if task.behind is None:
        return None
    if any(task.behind in loop for loop in project.loops):
        return Cause(task.behind, "loop")
    other = project.task(task.behind)
    if other is not None:
        return Cause(task.behind, FAILED if other.state == FAILED else "closed", other.title)
    wait = next(w for t in project.tasks for w in t.waits if w.on == task.behind)
    return Cause(task.behind, "gone" if wait.of_queue else "closed", wait.title)


@dataclass(frozen=True)
class Kind:
    """One row of D3's table: when it holds, how such a stop stands, what that
    means and what follows if nothing is done, and its actions in their order."""

    id: str
    holds: Callable[[Case], bool]
    says: Callable[[Case], str]
    means: Callable[[Case], tuple[str, ...]]
    actions: tuple[str, ...]
    #: Whether neighbours with one cause are one stop.
    folds: bool = False
    #: Actions the project offers that do nothing for this stop.
    without: Callable[[Case], frozenset[str]] = lambda case: frozenset()


_ASKS = {
    "filed": ("asks you", "Its agent has a question for you."),
    "question": ("asks you", "Its agent has a question for you."),
    "permission": ("asks for your permission",
                   "Its agent wants to do something that needs your permission."),
    "input": ("your call", "Its agent waits for your reply in its conversation."),
    REPORT: ("your call", "Its agent reported that it does not get on without you."),
}
#: What is answered, rather than looked after.
ANSWERED = frozenset({"filed", "question", "permission"})


def _asks_says(case: Case) -> str:
    session: Session = case.session  # type: ignore[assignment]
    said = _ASKS.get(session.asks or "", _ASKS["input"])[0]
    at = session.asks_since
    return f"{said} {since(at, case.now)}" if at is not None else said


def _asks_means(case: Case) -> tuple[str, ...]:
    session: Session = case.session  # type: ignore[assignment]
    said = [_ASKS.get(session.asks or "", _ASKS["input"])[1]]
    # The agent's own words, where its reader can follow them, as on its card.
    if session.note and plain(session.note):
        said.append(quoted(session.note))
    if case.followed:
        said.append(meanwhile(
            case.project, f"Nothing else starts in {case.project.name} until it goes on."))
    return tuple(said)


def _is_reopening(case: Case) -> bool:
    start = case.start
    return (start is not None and case.window != OPEN and not start.starting
            and not case.project.paused and (start.lost is None or start.lost.due))


def reopening_says(case: Case) -> str:
    if case.start.session is None:  # type: ignore[union-attr]
        return "its conversation did not open, it goes back on the line"
    if case.window == UNTOLD and case.start.lost is None:  # type: ignore[union-attr]
        return "looking whether its conversation is still open"
    return "its conversation closed, reopening by itself"


def _reopening_means(case: Case) -> tuple[str, ...]:
    if case.start.session is None:  # type: ignore[union-attr]
        return ("Its conversation did not open.",
                "The task goes back to its place on the line by itself.")
    if case.window == UNTOLD and case.start.lost is None:  # type: ignore[union-attr]
        return ("It cannot be told now whether its conversation is still open.",
                "If it is closed, it reopens by itself.")
    return ("Its conversation closed before the work was done.",
            "It reopens by itself, where it left off.")


def _is_stuck(case: Case) -> bool:
    return (case.started() or case.followed) and case.window != OPEN and not (
        case.start is not None and case.start.starting)


#: The reasons for which nobody can say that the window is gone.
_UNTOLD = frozenset({"unknown", "unstarted"})
#: What has the tries begin again, by the button's words. Under a pause that is
#: Resume, whose tries begin again too (ADR-038 D19).
AGAIN = {"renew": "Try to reopen it", "resume": "Resume"}


def stuck_says(case: Case) -> str:
    if case.paused_loss:
        return "its conversation closed, it reopens once you resume"
    why = case.start.lost.why if case.start is not None and case.start.lost is not None else None
    if why in _UNTOLD or (why is None and case.window == UNTOLD):
        return "its conversation may be closed, look on the Mac"
    if why == "beside":
        return "it has no conversation of its own, your call"
    return "its conversation closed, your call"


def tried_again(case: Case) -> str | None:
    """The action that brings a lost window back, while it is offered. Only tries
    that are spent begin again, and what is only paused goes on; for any other
    reason it would open nothing (ADR-038 D22)."""
    if case.paused_loss:
        return "resume" if case.project.offer("resume") is not None else None
    lost = case.start.lost if case.start is not None else None
    if lost is None or lost.why != "spent":
        return None
    return next((action for action in AGAIN if case.project.offer(action) is not None), None)


def lost_window(case: Case) -> tuple[str, str]:
    """What happened to the window of a job nothing brings back by itself, and what
    the button beside it does, else where to act."""
    if case.paused_loss:
        return ("Its conversation closed before the work was done.",
                "It reopens once you resume the project.")
    again = tried_again(case)
    if case.start is not None and case.start.lost is not None:
        lost = case.start.lost
        return lost.words, (f"{quoted(AGAIN[again])} tries three times more." if again is not None
                            else lost.where)
    if case.session is None:
        return ("It was started, and no conversation of it is known.",
                "On the Mac, look at the line: nothing works on it.")
    if case.window == UNTOLD:
        return ("It cannot be told whether its conversation is still open.",
                "Look on the Mac: if it is closed, go on with the task in a new conversation.")
    return ("Its conversation on the Mac closed, and nothing reopens it by itself.",
            "On the Mac, go on with the task in a new conversation.")


def _without_again(case: Case) -> frozenset[str]:
    return frozenset(AGAIN) - {tried_again(case)}


def _is_running(case: Case) -> bool:
    if case.start is not None:
        return case.window == OPEN or case.start.starting
    return case.window == OPEN and not case.session.quiet  # type: ignore[union-attr]


def still_for(case: Case) -> str | None:
    """How long a window has been still, where that is longer than it should."""
    session = case.session
    if session is None or not session.quiet or session.idle_since is None:
        return None
    return span(case.now - session.idle_since)


def _running_says(case: Case) -> str:
    if case.window != OPEN:
        return "its conversation opens"
    still = still_for(case)
    if still is not None:
        return f"still for {still}"
    if case.task is None:
        return "opened by hand"
    at = case.start.since if case.start is not None else None
    return f"under way for {span(case.now - at)}" if at is not None else "under way"


def _running_means(case: Case) -> tuple[str, ...]:
    if case.window != OPEN:
        first = "A conversation opens for it on the Mac."
    elif still_for(case) is not None:
        first = ("Its conversation is open on the Mac, and nothing has happened in it for "
                 f"{still_for(case)}.")
    elif case.task is None:
        first = "It is under way in a conversation on the Mac that was opened by hand."
    else:
        first = "It is under way in its own conversation on the Mac."
    if case.project.paused:
        return (first, "Nothing else starts here until you resume it.")
    if case.followed and case.alone and first_ready(case.project) is not None:
        return first, comes(case.project, case.usage,
                            "The next task starts by itself when it is done.")
    return (first,)


def _quiet_means(case: Case) -> tuple[str, ...]:
    said = (f"Nothing has happened in this conversation for {still_for(case)}." if still_for(case)
            else "Nothing happens in this conversation.")
    holds = case.project.idle is not None and case.project.idle.window
    return (said, "While it is open, the project’s next task does not start.") if holds else (said,)


def _held_means(case: Case) -> tuple[str, ...]:
    n, name = case.project.windows or 1, case.project.name
    open_, closed = (("A conversation is", "it is") if n == 1
                     else (f"{n} conversations are", "they are"))
    return (f"{open_} open in {name}, and only one task may be under way at a time.",
            comes(case.project, case.usage,
                  f"Once {closed} closed, this task starts by itself after ten minutes."))


def _is_held(case: Case) -> bool:
    idle = case.project.idle
    return (case.queued() and idle is not None and idle.window and not case.project.starts
            and case.task.id is not None and idle.next == case.task.id)  # type: ignore[union-attr]


def cause_of(case: Case) -> Cause:
    return case.cause or Cause("", "open")


#: What a task waits for that will not come, after "It waits for".
_BECAUSE = {
    FAILED: "{title}, which failed",
    "gone": "a task that was taken off the line",
    "closed": "{title}, which was given up",
    "loop": "tasks that wait in a circle",
}


def never_for(cause: Cause) -> str:
    if cause.how == "closed" and cause.title is None:
        return "work that was given up or is gone"
    return _BECAUSE[cause.how].format(title=named(cause.title or "work"))


def _never_means(case: Case) -> tuple[str, ...]:
    cause = cause_of(case)
    others = len(case.task.loop) - 1  # type: ignore[union-attr]
    if others > 0:
        first = f"It and {many(others, 'other')} wait for each other in a circle."
    else:
        first = f"It waits for {never_for(cause)}."
    return first, "It waits for ever unless you decide."


def _waited_for(task: Task) -> str:
    first, more = task.waits[0], len(task.waits) - 1
    said = named(first.title) if first.title else "work that is not finished yet"
    return f"{said} and {more} more" if more else said


def _waits_means(case: Case) -> tuple[str, ...]:
    task: Task = case.task  # type: ignore[assignment]
    lands = "it has" if len(task.waits) == 1 else "they have"
    return (f"It waits for {_waited_for(task)}.",
            comes(case.project, case.usage,
                  f"It starts by itself once {lands} landed and its turn comes."))


def _ready_says(case: Case) -> str:
    halt = halt_of(case.project, case.usage)
    if not case.first:
        return "waits for its turn" if case.project.beside else "ready to depart"
    return f"next to depart, {halt.next}" if halt is not None else "next to depart"


def _ready_means(case: Case) -> tuple[str, ...]:
    halt = halt_of(case.project, case.usage) or halt_after(case.project, case.usage)
    if halt is not None:
        return "It waits for its turn.", halt.means(case.project)
    # A task under way may ask or be lost, and then nothing else starts: its own
    # sheet says so, and this one no more than is true all along.
    alone = not (case.project.starts or case.project.windows or case.project.beside)
    return ("Nothing holds it." if alone else "It waits for its turn.",
            "It starts when its turn comes.")


def _joined(task: Task) -> bool:
    """Whether it never ran by itself: another entry's session does its work too
    (ADR-046 D23)."""
    return task.carried and task.session is None


def _ended_says(case: Case) -> str:
    task: Task = case.task  # type: ignore[assignment]
    ended = task.ended
    if _joined(task):
        return "part of another task"
    if ended is None:
        return "failed" if task.state == FAILED else "finished"
    on = day(ended.ended, case.now)
    if task.state == FAILED:
        return f"{on}, failed"
    return (f"{on}, {short_span(ended.ended - ended.started)}" if ended.started is not None
            else on)


def _failed_means(case: Case) -> tuple[str, ...]:
    return ("It stopped before it was finished.",
            "A later task took the work over." if case.task.retried  # type: ignore[union-attr]
            else "No other task has taken the work over.")


def _finished_means(case: Case) -> tuple[str, ...]:
    task: Task = case.task  # type: ignore[assignment]
    if _joined(task):
        return ("Another task does its work too.",)
    if task.carried:
        return ("It landed, and a later task has the rest of it.",)
    return ("It landed.",) if task.session else ("It is finished.",)


def _always(said: str) -> Callable[[Case], str]:
    return lambda case: said


#: D3's table, in its order: the first that holds says what a stop is.
KINDS: tuple[Kind, ...] = (
    Kind("asks", lambda c: c.session is not None and c.session.asks is not None
         and (c.task is None or c.started()),
         _asks_says, _asks_means, ("question", "conversation", "session", "design")),
    Kind("reopening", _is_reopening, reopening_says, _reopening_means, ("design", "pause")),
    Kind("stuck", _is_stuck, stuck_says, lost_window,
         ("renew", "resume", "yield", "done", "design"), without=_without_again),
    Kind("running", lambda c: (c.task is None or c.started()) and _is_running(c),
         _running_says, _running_means, ("conversation", "design", "pause", "yield", "done")),
    Kind("quiet", lambda c: c.window == OPEN and (c.task is None or c.started()),
         lambda c: f"idle for {still_for(c)}" if still_for(c) else "idle", _quiet_means,
         ("conversation", "close", "design")),
    Kind("never", lambda c: c.queued() and c.cause is not None and c.cause.how != "open",
         lambda c: "waits in a circle" if c.task.loop else "cut off",  # type: ignore[union-attr]
         _never_means, ("retry", "unwait", "unwait_behind", "done", "remove", "remove_behind"),
         folds=True),
    Kind("held", _is_held, lambda c: f"held by {windows_said(c.project)}", _held_means,
         ("windows", "close")),
    Kind("waits", lambda c: c.queued() and bool(c.task.waits),  # type: ignore[union-attr]
         lambda c: f"after {_waited_for(c.task)}", _waits_means,  # type: ignore[arg-type]
         ("unwait", "unwait_behind", "design", "move_up", "move_down", "done", "remove",
          "remove_behind"), folds=True),
    Kind("offer", lambda c: c.queued() and c.task.offered,  # type: ignore[union-attr]
         _always("a suggestion: your yes starts it"),
         lambda c: ("It was suggested, not decided.", "It never starts unless you take it."),
         ("accept", "add_item", "start", "start_item", "dismiss", "design")),
    Kind("ready", Case.queued, _ready_says, _ready_means,
         ("start", "first", "design", "move_up", "move_down", "done", "remove")),
    Kind("failed", lambda c: c.task is not None and c.task.state == FAILED, _ended_says,
         _failed_means, ("why", "retry", "design")),
    Kind("finished", lambda c: True, _ended_says, _finished_means, ("design", "changed")),
)
NOW = frozenset({"asks", "reopening", "stuck", "running", "quiet"})
ENDED = frozenset({"failed", "finished"})


def kind_of(case: Case) -> Kind:
    return next(kind for kind in KINDS if kind.holds(case))


def kind_named(name: str) -> Kind:
    return next(kind for kind in KINDS if kind.id == name)


def judged_stops(project: Project, usage: Usage, now: float) -> list[tuple[Case, Kind]]:
    """Every stop of the project before any folds: its tasks in the queue's order,
    then the starts and the sessions no task has."""
    cases = []
    taken: set[str | None] = {None}
    for task in project.tasks:
        start = project.start_of(task.id) if task.state == STARTED else None
        at = (start.session if start is not None else None) or task.session
        session = project.session(at) if task.state == STARTED else None
        if session is not None:
            taken.add(session.id)
        cases.append(Case(project, usage, now, task, start, session, _cause(project, task)))
    cases += [Case(project, usage, now, session=session)
              for session in project.sessions if session.id not in taken
              and (session.window == OPEN or session.asks is not None)]
    first = first_ready(project)
    return [(case, kind_of(case)) for case in (
        replace(c, first=c.task is first and first is not None) for c in cases)]


def _cause(project: Project, task: Task) -> Cause | None:
    if task.state != QUEUED:
        return None
    never = _never(project, task)
    if never is not None or not task.waits:
        return never
    return Cause(task.waits[0].on, "open", task.waits[0].title)
