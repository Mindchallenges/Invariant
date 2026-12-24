"""One stop, tapped: how it stands, what may be done about it (ADR-045 board 3, I7).

Part of the feature ``oracle-queues``. Which actions there are is not decided
here: ``oracle/chainview`` offers them, and one it does not offer is not
drawn. This module gives each its words on the kind of stop it stands on, and
the order is the kind's own entry in ``stopkinds.KINDS``. What the other
features add stands where the kind names it, else at the end. Pure functions
over the reads, so no pattern is named.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Sequence
from datetime import datetime, timezone

from .contract.lines import StopSheet
from .contract.shared import Action, Detail, Opens
from .linehalts import comes
from .linewords import headed, many, named
from .reads import OPEN, Reads, Subject
from .reads import Project as Machine
from .stopkinds import AGAIN, FAILED, Case, Kind, cause_of, judged_stops, never_for

#: What an action is called on a stop. One that means more on one kind than on
#: another is named again in :data:`_WORDS_ON`.
_WORDS = {
    "first": "Make it next", "start": "Start it now", "start_item": "Start it now",
    "accept": "Put it on the line", "add_item": "Put it on the line", "dismiss": "Dismiss",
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


def _today(action: str, words: str, screen: str, key: str | None) -> Action:
    query = {"key": key} if key is not None else {}
    return Action(action, words, None, Opens("today", screen, query), None)


def _shown(case: Case) -> Iterable[Action]:
    """What only opens something: a page of today's that can already show it."""
    session, task = case.session, case.task
    if session is not None and session.window == OPEN:
        yield _today("conversation", "Open the conversation", "conversation", session.key)
    elif session is not None:
        yield _today("session", "Open the task", "detail", session.key)
    idle = case.project.idle
    if idle is not None and idle.window:
        words = ("Show the conversations" if (case.project.windows or 1) > 1
                 else "Show the conversation")
        holder = case.project.session(idle.session)
        yield (_today("windows", words, "detail", holder.key) if holder is not None
               else _today("windows", words, "leftovers", None))
    if task is not None and task.landing is not None:
        failed = task.state == FAILED
        yield _today("why" if failed else "changed",
                     "See why it failed" if failed else "See what changed", "landing",
                     task.landing)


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
    return first, "They wait for ever unless you decide."


def sheet(reads: Reads, key: str,
          added: Callable[[Subject], Iterable[Action]]) -> StopSheet | None:
    """The stop ``key`` names, whole; ``None`` when no line has it any more.
    ``added`` is what the other features put on it."""
    project = reads.project(key.rpartition("|stop:")[0])
    if project is None:
        return None
    found, fold = _found(project, judged_stops(project, reads.usage, reads.at), key)
    if not found:
        return None
    case, kind = found[0]
    cases = [c for c, _ in found]
    actions = [*offered(case, kind, fold)]
    if not fold:
        actions += [*_shown(case), *added(case.subject)]
    known = {action: n for n, action in enumerate(kind.actions)}
    own = {*_WORDS, "conversation", "session", "windows", "why", "changed"}
    actions = sorted((a for a in actions if a.id in known or a.id not in own),
                     key=lambda a: known.get(a.id, len(known)))
    return StopSheet(
        key if fold else case.key, kind.id, project.key, project.name, project.tint,  # type: ignore[arg-type]
        many(len(cases), "task") if fold else case.title, headed(kind.says(case)) + ".",
        _fold_means(cases, kind) if fold else kind.means(case), tuple(actions),
        () if fold else _facts(case), _technical(cases))


def _facts(case: Case) -> tuple[Detail, ...]:
    task = case.task
    if task is None or task.model is None:
        return ()
    said = [Detail("Runs on", task.model)]
    if task.signed is not None:
        said.append(Detail("Signed by", task.signed))
    return tuple(said)


def _technical(cases: Sequence[Case]) -> tuple[Detail, ...]:
    """The ids and records behind a stop, for who looks for them (guideline 5)."""
    def at(epoch: float) -> str:
        return datetime.fromtimestamp(epoch, timezone.utc).isoformat(timespec="seconds")

    tasks = [c.task for c in cases if c.task is not None]
    said = [("Queue entry", ", ".join(t.id for t in tasks if t.id is not None))]
    if len(cases) == 1:
        case, task = cases[0], cases[0].task
        session = case.session.id if case.session is not None else task.session if task else None
        ended = task.ended if task is not None else None
        lost = case.start.lost if case.start is not None else None
        said += [
            ("Work", task.ref if task is not None else ""), ("Session", session or ""),
            ("Waits on", ", ".join(w.on for w in task.waits) if task is not None else ""),
            ("Reason", (task.reason if task is not None else None) or ""),
            ("Conversation closed", lost.why if lost is not None else ""),
            ("Started", at(ended.started) if ended is not None and ended.started is not None
             else ""),
            ("Ended", at(ended.ended) if ended is not None else "")]
    return tuple(Detail(name, value) for name, value in said if value)
