"""The screens of lines of the feature ``oracle-queues``, and the feature itself as
the host is handed it (ADR-045 I5): the entry of its half in the engine.

The first screen is every project's line with what waits above it; one
project's screen is its line drawn further, and whether anything is asked
there. Both count what is suggested in one row a project, which opens the third,
the list of a project's suggestions (BUG_287). The two are put together from the
lines, from the cards every feature hands in, and say that nothing waits only as
far as it is known. Pure functions over the reads, so no pattern is named.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence

from . import budget, slots
from .contract.lines import Line, Lines, Project, Suggested, SuggestionRow, Suggestions
from .contract.shared import Action, Card, Detail, Opens
from .linecards import SUGGESTIONS, cards, counts
from .linehalts import call_of, first_ready, halt_after, said_of, to_come
from .lines import line, unread_says
from .linewords import at, many, whole_day
from .reads import Project as Machine
from .reads import Reads, Task, Usage, stop_key
from .stopkinds import Case, Kind, judged_stops
from .stopsheet import comes_back, made_by, steps

#: The feature's id, in the app and here.
FEATURE = "oracle-queues"
#: Its screens there: the front, one project's, what is suggested in one, and the week's budget.
SCREENS = ("", "project", SUGGESTIONS, budget.SCREEN)
#: The screen of one task, which another feature has, or nobody.
TASK = "task"

#: How many stops each way one project's screen draws, and how many projects that
#: rest are drawn before they fold.
PROJECT_AROUND = 20
RESTING = 3


def contribution() -> slots.Contribution:
    """What the feature puts on the first screen. ``lineroutes`` adds its routes."""
    return slots.Contribution(FEATURE, cards=cards, counts=counts, screens=SCREENS, steps=steps)


# -- the screens -------------------------------------------------------------------------------


def front(reads: Reads, features: Sequence[slots.Contribution],
          made: Iterable[Card] | None = None) -> Lines:
    """The first screen. ``made`` are every feature's cards, where they were made already."""
    tasks = slots.there(features, TASK)
    lines = tuple(line(reads, project, tasks=tasks) for project in reads.projects)
    waits = slots.waiting(features, reads, made=made)
    resting = sum(1 for found in lines if found.rests)
    return Lines(None if waits else _nothing(reads, lines), waits,
                 tuple(filter(None, (_suggested(project, reads.at) for project in reads.projects))), lines,
                 f"{resting} projects have nothing to do" if resting > RESTING else None,
                 slots.counts(features, reads))


def _nothing(reads: Reads, lines: Sequence[Line]) -> str:
    """That nothing waits, said only as far as it is known, and never while a
    line says that it is the user's call."""
    if (any(stop.kind == "asks" for found in lines for stop in found.now)
            or any(call_of(found, reads.usage) for found in reads.projects)):
        return "Your calls are on their projects’ lines."
    if any(found.unread is not None for found in lines):
        return "No calls for you in what can be read."
    return "No calls for you."


def project(reads: Reads, key: str,
            features: Sequence[slots.Contribution],
            made: Iterable[Card] | None = None) -> Project | None:
    """One project's screen; ``None`` when no such project is registered."""
    found = reads.project(key)
    if found is None:
        return None
    judged = judged_stops(found, reads.usage, reads.at)
    waits = slots.waiting(features, reads, key, made)
    actions = [Action(action, words, offered, None, None)
               for action, words in (("pause", "Pause"), ("resume", "Resume"),
                                     ("renew", "Try to reopen the conversation"))
               if (offered := found.offer(action)) is not None]
    return Project(line(reads, found, PROJECT_AROUND, tasks=slots.there(features, TASK)),
                   _asked(found, reads.usage, judged, waits),
                   _parts(judged), waits, _suggested(found, reads.at), tuple(actions),
                   tuple(_technical(reads, found)))


# -- what is suggested (BUG_287) -----------------------------------------------------------------


def _counted(project: Machine) -> list[Task]:
    """The suggestions that are not put off, the longest wait first, and last those nobody
    knows a day of."""
    return sorted((task for task in project.tasks if task.suggested and task.put_off is None),
                  key=lambda task: (task.since is None, task.since or 0.0))


def _suggested(project: Machine, now: float) -> Suggested | None:
    """The row that counts them, and opens their list."""
    found = _counted(project)
    if not found:
        return None
    one, since = len(found) == 1, found[0].since
    return Suggested(
        project.key, project.name, project.tint, many(len(found), "suggestion"),
        ("It never starts unless you take it." if one else "None starts unless you take it.")
        + (f" {'It' if one else 'The oldest'} is from {whole_day(since, now)}." if since is not None else ""),
        Opens("screen", SUGGESTIONS, {"project": project.key}))


def suggestions(reads: Reads, key: str) -> Suggestions | None:
    """What is suggested in one project; ``None`` when no such project is registered."""
    project = reads.project(key)
    if project is None:
        return None
    if project.unread is not None:
        return Suggestions(key, project.name, project.tint, "Suggestions", unread_says(project), (),
                           None, ())
    found = _counted(project)
    away = sorted((task for task in project.tasks if task.suggested and task.put_off is not None),
                  key=lambda task: task.put_off.until or "~")  # type: ignore[union-attr]
    return Suggestions(
        key, project.name, project.tint, many(len(found), "suggestion") if found else "No suggestions",
        _asked_there(len(found), len(away)),
        tuple(_row(project, task, _made(project, task, reads.at)) for task in found),
        f"{len(away)} put off" if away else None,
        tuple(_row(project, task, f"Comes back {back}." if (back := comes_back(task, reads.at))
                   else "Stays here until you look for it.") for task in away))


def _asked_there(counted: int, away: int) -> str:
    """The list's first line: that nothing is asked, and what comes of leaving them."""
    if counted > 1:
        then = ("None of them starts unless you take it, and nothing happens if you leave them.")
    elif counted:
        then = "It never starts unless you take it, and nothing happens if you leave it."
    else:
        then = "All of them are put off." if away else "Nothing is suggested here now."
    return f"Nothing is asked of you. {then}"


def _made(project: Machine, task: Task, now: float) -> str:
    """By whom and when one was made, and how many wait for it."""
    since = f", {whole_day(task.since, now)}" if task.since is not None else ""
    n = len({*task.awaited, *task.behind_it})
    waits = f" {many(n, 'other waits', 'others wait')} for it." if n else ""
    return f"{made_by(project, task)}{since}.{waits}"


def _row(project: Machine, task: Task, under: str) -> SuggestionRow:
    return SuggestionRow(stop_key(project.key, task.id or f"item:{task.item}"), task.whole, under)


def _technical(reads: Reads, project: Machine) -> Iterable[Detail]:
    """Who paused it, what holds it, why it or a record of its tasks cannot be read, and what
    Oracle runs while that is older than what is installed, each in the engine's own words."""
    pause, idle, older = project.pause, project.idle, reads.older
    unread = [f"{call.session}: {call.error}" if call.session else call.error
              for call in reads.calls if call.project == project.key and call.error is not None]
    named = (
        *((("Paused by", "you" if pause.by == "user" else pause.by), ("Paused since", at(pause.since)),
           ("Why it is paused", pause.reason)) if pause is not None else ()),
        ("What holds it", idle.withheld if idle is not None else None),
        *(("Cannot be read", why) for why in dict.fromkeys((project.error, *unread))),
        *((("Oracle was started from", older.started), ("Installed now", older.installed),
           ("Rules it does not know", ", ".join(older.lacks))) if older is not None else ()))
    return (Detail(name, value) for name, value in named if value)


def _parts(judged: Sequence[tuple[Case, Kind]]) -> str | None:
    """How far the running task is, where one runs and has a plan on record."""
    running = [case.session for case, kind in judged
               if kind.id == "running" and case.session is not None]
    if len(running) != 1 or not running[0].parts:
        return None
    return f"{running[0].done} of {many(running[0].parts, 'part')} done"


def _asked(project: Machine, usage: Usage, judged: Sequence[tuple[Case, Kind]],
           waits: Sequence[Card]) -> str:
    """Whether anything is asked of the user here, and what comes if they do
    nothing (guideline 6)."""
    if project.unread is not None:
        return "Nothing can be done here until it can be read again."
    kinds = [kind.id for case, kind in judged if not (kind.id == "stuck" and case.paused_loss)]
    alone = project.alone
    held = [card for fold in waits for card in (fold, *fold.holds)]
    carded, said = {card.session for card in held}, {card.kind for card in held}
    asks = [case for case, kind in judged if kind.id == "asks"]
    if any(case.session.id not in carded for case in asks):  # type: ignore[union-attr]
        what = "one thing" if len(asks) == 1 else f"{len(asks)} things"
        return f"{project.name} asks you {what}. " + slots.meanwhile(
            project, "Nothing else starts here until you answer.")
    call = call_of(project, usage)
    if call is not None and call.calls not in said:
        return call.asked(project, usage)
    calls = sum(len(card.holds) or 1 for card in waits)
    if calls:
        # Each card says what is asked and what stands still meanwhile, so it is only counted.
        return "One call for you here." if calls == 1 else f"{calls} calls for you here."
    halt = said_of(project, usage)
    if halt is not None:
        return halt.asked(project, usage)
    later = halt_after(project, usage) if project.starts and to_come(project) else None
    if later is not None:
        return later.asked(project, usage)
    if "running" not in kinds and "reopening" in kinds:
        return "No calls for you. The conversation reopens by itself."
    if "running" in kinds and alone and project.starts and first_ready(project) is not None:
        return ("No calls for you here. The next task starts by itself when this one is done.")
    return "No calls for you here."
