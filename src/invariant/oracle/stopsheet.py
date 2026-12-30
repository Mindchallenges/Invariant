"""One stop, tapped: how it stands, what may be done about it (ADR-045 board 3, I7).

Part of the feature ``oracle-queues``. Which actions there are is not decided
here: ``oracle/chainview`` offers them, and one it does not offer is not
drawn. This module gives each its words on the kind of stop it stands on, and
the order is the kind's own entry in ``stopkinds.KINDS``. What the other
features add stands where the kind names it, else at the end. What opens a screen
is drawn where its caller says that one is there (``leads``). Of a suggestion the
sheet has its whole text, and what is picked before it is put off or dismissed
(BUG_287). Pure functions over the reads, so no pattern is named.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Sequence

from . import slots
from .contract.lines import Dismissing, PutOffFor, StopSheet, Suggestion
from .contract.shared import Action, Detail, Opens
from .contract.tasks import Step
from .linehalts import comes
from .linewords import (
    at,
    back_on,
    dated,
    headed,
    local,
    many,
    named,
    readable,
    whole_day,
)
from .reads import (
    BLIND_RUNS,
    OPEN,
    Reads,
    Session,
    Subject,
    Task,
    followed,
    session_stop,
    times,
)
from .reads import Project as Machine
from .stopkinds import (
    AGAIN,
    FAILED,
    QUEUED,
    Case,
    Kind,
    cause_of,
    judged_stops,
    never_for,
    opened,
)

#: What an action is called on a stop. One that means more on one kind than on
#: another is named again in :data:`_WORDS_ON`.
_WORDS = {
    "first": "Make it next", "start": "Start it now", "start_item": "Start it now",
    "accept": "Put it on the line", "add_item": "Put it on the line", "dismiss": "Dismiss",
    "bring_back": "Bring it back",
    "move_up": "Move it up", "move_down": "Move it down", "remove": "Take it off",
    "unwait": "Stop waiting", "unwait_behind": "Stop waiting", "remove_behind": "Take these off",
    "retry": "Try it again", "yield": "Put it back on the line", "done": "It is done already",
    "pause": "Pause after this task", "close": "Close the conversation", **AGAIN,
}
_WORDS_ON = {
    ("never", "retry"): "Try the failed task again",
    ("never", "unwait"): "Start without it",
    ("never", "unwait_behind"): "Start them without it",
    ("reopening", "pause"): "Pause, to keep it closed",
}
#: The field an action asks to be filled first.
_NOTES = {"done": "reason"}
#: What is done to a whole fold, by what its tasks wait for.
_ON_FOLD = frozenset({"retry", "unwait_behind", "remove_behind"})
_OF_PROJECT = frozenset({"pause", "resume", "renew"})


def offered(case: Case, kind: Kind, fold: bool) -> Iterable[Action]:
    """The chain's own actions on the stop, as far as it offers them now."""
    without = kind.without(case)
    for action in kind.actions:
        if action not in _WORDS or action in without or fold != (action in _ON_FOLD) and (
                fold or action.endswith("_behind")):
            continue
        key = case.project.offer(action, _argument(case, kind, action))
        if key is not None:
            words = _WORDS_ON.get((kind.id, action), _WORDS[action])
            yield Action(action, words, key, None, _NOTES.get(action))


def _argument(case: Case, kind: Kind, action: str) -> str | None:
    """What the chain names the action by: nothing, a session, what is waited for,
    or the task itself."""
    if action in _OF_PROJECT:
        return None
    if action == "close":
        idle = case.project.idle
        return case.session.id if case.session is not None else (
            idle.session if idle is not None else None)
    if action.endswith("_behind") or (action == "retry" and kind.id == "never"):
        return cause_of(case).id
    task = case.task
    return (task.id or task.item) if task is not None else None


#: Two screens of other features: one landing, and what is left over.
LANDING, LEFTOVERS = "landing", "leftovers"


def _screen(action: str, words: str, opens: Opens) -> Action:
    return Action(action, words, None, opens, None)


def _task(project: Machine, session: Session) -> Opens:
    """The screen of the task a session is of."""
    return Opens("screen", "task", {"key": session_stop(project.key, session.id)})


def _shown(case: Case, tasks: bool) -> Iterable[Action]:
    """What only opens something: the task's own screen, its conversation, the one that holds
    the line, or the landing."""
    session, task = case.session, case.task
    if opened(case, tasks) == "task":
        yield _screen("session", "Open the task", Opens("screen", "task", {"key": case.key}))
    if session is not None and session.window == OPEN:
        yield _screen("conversation", "Open the conversation", slots.conversation(session.key))
    idle = case.project.idle
    if idle is not None and idle.window:
        words = ("Show the conversations" if (case.project.windows or 1) > 1
                 else "Show the conversation")
        holder = case.project.session(idle.session)
        yield _screen("windows", words, _task(case.project, holder) if holder is not None
                      else Opens("screen", LEFTOVERS, {}))
    if task is not None and task.landing is not None:
        failed = task.state == FAILED
        yield _screen("why" if failed else "changed",
                      "See why it failed" if failed else "See what changed",
                      Opens("screen", LANDING, {"id": task.landing}))


def _found(project: Machine, judged: Sequence[tuple[Case, Kind]],
           key: str) -> tuple[list[tuple[Case, Kind]], bool]:
    """The cases ``key`` names, and whether it named a fold. A fold is all tasks
    behind the same thing, wherever on the line they stand."""
    behind = f"{project.key}|stop:behind:"
    if key.startswith(behind):
        cause = key.removeprefix(behind).partition(":")[0]
        found = [(c, k) for c, k in judged if k.folds and cause_of(c).id == cause]
        return found, len(found) > 1
    return [(c, k) for c, k in judged if c.key == key], False


def _ending(cases: Sequence[Case]) -> tuple[Case, str] | None:
    """The task of a circle that ends it by waiting no longer, the first on the line that can let
    go with one yes, and the key of that; ``None`` where none can, or it is no circle."""
    if cause_of(cases[0]).how != "loop":
        return None
    return next(((case, key) for case in cases if case.task is not None and case.task.loop
                 and (key := case.project.offer("unwait", case.task.id)) is not None), None)


def _fold_means(cases: Sequence[Case], kind: Kind) -> tuple[str, ...]:
    cause = cause_of(cases[0])
    if kind.id == "waits":
        said = named(cause.title) if cause.title else "work that is not finished yet"
        order = "" if cases[0].project.beside else ", one after another,"
        return (f"They wait for {said}.", comes(
            cases[0].project, cases[0].usage,
            f"They start by themselves{order} once it has landed."))
    if cause.how == "loop":
        first = ("They wait for each other in a circle." if all(c.task.loop for c in cases)  # type: ignore[union-attr]
                 else "They wait for each other in a circle, or for one that does.")
    else:
        first = f"They wait for {never_for(cause)}."
    ending = _ending(cases)
    return (first, "They wait for ever unless you decide.",
            *((f"The circle is gone once {named(ending[0].title)} no longer waits.",)
              if ending is not None else ()))


def sheet(reads: Reads, key: str,
          added: Callable[[Subject], Iterable[Action]], *,
          tasks: bool = False,
          leads: Callable[[Opens | None], bool] = lambda opens: True) -> StopSheet | None:
    """The stop ``key`` names, whole; ``None`` when no line has it any more.
    ``added`` is what the other features put on it, and ``tasks`` says that a task has
    a screen of its own, which then comes first. ``leads`` says of what a tap opens whether
    it is there: what is not is not drawn."""
    project = reads.project(key.rpartition("|stop:")[0])
    if project is None:
        return None
    found, fold = _found(project, judged_stops(project, reads.usage, reads.at), key)
    if not found:
        return None
    case, kind = found[0]
    cases = [c for c, _ in found]
    actions = [*offered(case, kind, fold)]
    if fold and (ending := _ending(cases)) is not None:
        actions.append(Action("unwait", _WORDS_ON[kind.id, "unwait"], ending[1], None, None))
    if not fold:
        actions += [*filter(lambda action: leads(action.opens), _shown(case, tasks)),
                    *added(case.subject)]
    known = {action: n for n, action in enumerate(kind.actions)} | ({"session": -1} if tasks else {})
    own = {*_WORDS, "conversation", "session", "windows", "why", "changed"}
    actions = sorted((a for a in actions if a.id in known or a.id not in own),
                     key=lambda a: known.get(a.id, len(known)))
    return StopSheet(
        key if fold else case.key, kind.id, project.key, project.name, project.tint,  # type: ignore[arg-type]
        many(len(cases), "task") if fold else _heading(case), headed(kind.says(case)) + ".",
        _fold_means(cases, kind) if fold else kind.means(case), tuple(actions),
        () if fold else _facts(case), _technical(cases),
        "sheet" if fold else opened(case, tasks),
        _suggestion(case, reads.at) if case.task is not None and case.task.suggested else None)


#: What each of the chain's actions does to a task, on its own screen. One that means more
#: on one kind of stop is said again in :data:`_SAYS_ON`.
_SAYS = {
    "pause": "It goes on, and nothing else starts in {project} until you resume it.",
    "resume": "The tasks of {project} start again when their turn comes, and this one goes on.",
    "renew": "The Mac tries three times more to open its conversation, where it stopped.",
    "yield": "Its conversation closes, and it waits on the line for its turn once more.",
    "done": "It counts as finished, and you say why in a sentence.",
    "close": "The agent ends, and its place on the Mac closes.",
}
_SAYS_ON = {
    ("reopening", "pause"): "Its conversation stays closed, and nothing starts in {project} until "
                            "you resume it.",
}


def steps(session: Session, reads: Reads) -> Iterable[Step]:
    """What the lines add to the screen of the task ``session`` works on: what the chain
    allows on it now, and where it stands."""
    project = reads.project(session.project)
    found = next(((case, kind) for case, kind in judged_stops(project, reads.usage, reads.at)
                  if case.session is not None and case.session.id == session.id),
                 None) if project is not None else None
    if project is None or found is None:
        return
    case, kind = found
    for action in offered(case, kind, fold=False):
        says = _SAYS_ON.get((kind.id, action.id)) or _SAYS.get(action.id)
        if says is not None:
            yield Step(action.words, says.format(project=project.name), action)
    yield Step("Show it on the line", f"Where it stands on {project.name}’s line.",
               Action("line", "Show it on the line", None,
                      Opens("screen", "project", {"project": project.key}), None))


def _facts(case: Case) -> tuple[Detail, ...]:
    task = case.task
    if task is None:
        return ()
    said = (("Route", task.route), ("Runs on", task.model), ("Effort", task.effort),
            ("Signed by", task.signed))
    return tuple(Detail(name, value) for name, value in said if value is not None)


#: Who put a task on the line; anybody else is another task.
_BY = {"user": "you", "oracle": "Oracle", "backlog": "the backlog"}


def _put_there(project: Machine, task: Task) -> Iterable[tuple[str, str]]:
    """What a task that waits was put on the line with: its words where they are more than its
    title, by whom, which failed one it tries again or looks into, what it is a part of, and
    how a look at its bug went so far. Of a suggestion the first two stand on the sheet itself."""
    def other(entry: str | None) -> str:
        found = project.task(entry)
        return f"{named(found.title)}, {entry}" if found is not None else entry or ""

    if not task.suggested:
        brief = (task.brief or "").strip()
        yield "What it is to do", brief if brief.rstrip(".") != task.title else ""
        yield "Put on the line by", _BY.get(task.by, "another task") if task.by else ""
    yield "Tried again after", other(task.retry_of)
    yield "Looks into", other(task.triage_of)
    yield "Serves", task.serves or ""
    yield "Reproduction", (f"it saw nothing {task.blind} of {BLIND_RUNS} times" if task.blind
                           else "")


def _technical(cases: Sequence[Case]) -> tuple[Detail, ...]:
    """The ids and records behind a stop, for who looks for them (guideline 5)."""
    tasks = [c.task for c in cases if c.task is not None]
    said = [("Queue entry", ", ".join(t.id for t in tasks if t.id is not None))]
    if len(cases) == 1:
        case, task = cases[0], cases[0].task
        session = case.session.id if case.session is not None else task.session if task else None
        ended = task.ended if task is not None else None
        said += [
            ("Work", task.ref if task is not None else ""), ("Session", session or ""),
            ("Waits on", ", ".join(w.on for w in task.waits) if task is not None else ""),
            ("Reason", (task.reason if task is not None else None) or ""),
            *((name, value or "") for name, value in followed(case.start)),
            ("Started", at(ended.started) if ended is not None else ""),
            ("Ended", at(ended.ended) if ended is not None else "")]
        if task is not None and task.state == QUEUED:
            said += _put_there(case.project, task)
    else:
        # Which waits for which: in a circle that is what the one yes would change.
        said.append(("Waits on", "; ".join(
            f"{t.id}: {', '.join(w.on for w in t.waits)}" for t in tasks if t.waits)))
    return tuple(Detail(name, value) for name, value in said if value)


# -- a suggestion (BUG_287) -------------------------------------------------------------

#: What is said in the place of a text where there is none.
NO_TEXT = "Nothing more than its title was written down."
#: What an agent joins lines with, since a first prompt is one line (``session.vet_line``).
JOINED = " · "
#: What each time a suggestion can be put off for is called (``core/suggestions.times``).
_TIMES = {"tomorrow": "Tomorrow", "week": "In a week", "month": "In a month",
          "open": "Until I look for it"}
STAYS = "A task that is already on the line is never dismissed here: it only stops waiting."


def made_by(project: Machine, task: Task) -> str:
    """By whom a suggestion was made, "Suggested by “Round the totals”". One the project's own
    setting offers was put on the line all the same."""
    maker = next((t.title for t in project.tasks if task.by is not None and t.session == task.by), None)
    session = project.session(task.by)
    said = maker or (session.title if session is not None else None)
    how = "Suggested by" if task.aside or task.id is None else "Put on the line by"
    return f"{how} {_BY.get(task.by or '') or (named(said) if said else 'another task')}"


def _heading(case: Case) -> str:
    """The sheet's title: of a suggestion, which is read whole, its own uncut."""
    return case.task.whole if case.task is not None and case.task.suggested else case.title


def comes_back(task: Task, now: float) -> str | None:
    """When a suggestion that is put off comes back, "on 6 January"; ``None`` where it has no
    day."""
    off = task.put_off
    return back_on(off.until, local(now).date()) if off is not None and off.until is not None else None


def _suggestion(case: Case, now: float) -> Suggestion:
    task, project = case.task, case.project
    assert task is not None
    item = project.items.get(task.item or task.ref)
    since = f" on {whole_day(task.since, now)}" if task.since is not None else ""
    off = "" if task.put_off is None else (
        f" You put it off. It comes back {back}." if (back := comes_back(task, now))
        else " You put it off until you look for it.")
    waiting = [t for t in project.tasks if t.id in {*task.awaited, *task.behind_it}]
    return Suggestion(
        "\n".join((task.brief or "").strip().split(JOINED))
        or readable(item.text if item is not None else "") or NO_TEXT,
        f"{made_by(project, task)}{since}.{off}", _waiting_says(waiting),
        tuple(t.whole for t in waiting), tuple(_later(project, task, now)), _dismissing(project, task))


def _waiting_says(waiting: Sequence[Task]) -> str | None:
    """How many wait for it, over their names."""
    n, on_line = len(waiting), sum(1 for task in waiting if not task.suggested)
    if not n:
        return None
    verb = "waits" if n == 1 else "wait"
    if not on_line:
        return f"{many(n, 'other suggestion')} {verb} for it:"
    if on_line == n:
        return f"{'One task' if n == 1 else f'{n} tasks'} on the line {verb} for it:"
    return f"{n} others wait for it, {'one' if on_line == 1 else on_line} of them on the line:"


def _later(project: Machine, task: Task, now: float) -> Iterable[PutOffFor]:
    """The times it can be put off for, as the chain offers them now."""
    for name, until in times(local(now).date()).items():
        key = project.offer(f"put_off_{name}", task.id)
        if key is not None:
            yield PutOffFor(_TIMES[name], dated(until) if until is not None else None, key)


def _dismissing(project: Machine, task: Task) -> Dismissing | None:
    """What is asked first where other suggestions wait for it: all of them, or it alone."""
    every, alone = project.offer("dismiss_all", task.id), project.offer("dismiss", task.id)
    if not task.behind_it or every is None or alone is None:
        return None
    n = len(task.behind_it)
    through = "" if set(task.behind_it) <= set(task.awaited) else ", or for one that does"
    going = {task.id, *task.behind_it}
    stays = [t for t in project.tasks if t.id not in going and any(
        t.id in other.awaited for other in project.tasks if other.id in going)]
    return Dismissing(
        f"{headed(named(task.title))} is dismissed. {many(n, 'other suggestion')} "
        f"{'waits' if n == 1 else 'wait'} for it{through}:",
        tuple(t.whole for t in project.tasks if t.id in task.behind_it),
        Action("dismiss_all", "Dismiss both" if n == 1 else f"Dismiss all {n + 1}", every, None, None),
        Action("dismiss", "Dismiss only this one", alone, None, None),
        "If you dismiss only this one, "
        + ("the other waits for it no longer and stays a suggestion. " if n == 1
           else "the others wait for it no longer and stay suggestions. ")
        + (f"{headed(named(stays[0].title))} is already on the line, so it is never dismissed here: it "
           "only stops waiting." if len(stays) == 1 else STAYS))
