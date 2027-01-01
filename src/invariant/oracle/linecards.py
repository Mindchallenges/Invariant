"""What waits for the user on the lines, as cards, and the week's figure
(ADR-045 I5).

Part of the feature ``oracle-queues``: a window nothing reopens, the week's
allowance, a setting of the Mac's own that was loosened, tasks that did not
start, tasks in a circle and tasks that can never start. A suggestion is none of these:
it is counted (``linescreens``), and here where it is put off. What a session asks
has its card from the feature that can answer it. In which order cards stand and
which of them fold is ``oracle/slots``'. Pure functions over the reads, so no
pattern is named.
"""

from __future__ import annotations

from collections.abc import Sequence

from ..core import settings
from ..core.plainwords import plain
from . import budget
from .contract.shared import Action, Card, CardKind, Count, Opens
from .linehalts import call_of, halt_of_card, next_up
from .lines import behind_key
from .linewords import headed, many, named
from .reads import UNALLOWED, Reads
from .reads import Project as Machine
from .stopkinds import (
    AGAIN,
    FAILED,
    Case,
    Cause,
    cause_of,
    judged_stops,
    kind_named,
    lost_window,
)
from .stopsheet import offered


def _card(project: Machine, kind: str, subject: str, says: str, still: str | None,
          action: Action | None, since: float | None = None, where: str | None = None,
          session: str | None = None) -> Card:
    return Card(f"{project.key}|card:{kind}:{subject}", kind, project.key,  # type: ignore[arg-type]
                project.name, project.tint, says, still, since, action, where, session, ())


def _choose(key: str) -> Action:
    return Action("choose", "Choose what to do", None, Opens("stop", key, {}), None)


def _lost_card(case: Case) -> Card:
    lost = case.start.lost if case.start is not None else None
    what, then = lost_window(case)
    says = f"{headed(named(case.title))}: {what[0].lower()}{what[1:]}"
    again = next((a for a in offered(case, kind_named("stuck"), fold=False) if a.id in AGAIN),
                 None)
    still = (f"Nothing else starts in {case.project.name} until it is back."
             if case.followed and case.alone else None)
    return _card(case.project, "lost", case.key, f"{says} {then}" if again else says, still,
                 again, lost.since if lost is not None else None, None if again else then,
                 case.session.id if case.session is not None else None)


_NEVER_WHY = {
    FAILED: "because {title} before {them} failed",
    "gone": "because the task before {them} was taken off the line",
    "closed": "because {title} was given up",
}


def _never_card(cases: Sequence[Case]) -> Card:
    """Every task behind one cause: one thing to decide, wherever they stand."""
    case, cause, n = cases[0], cause_of(cases[0]), len(cases)
    why = (_NEVER_WHY[cause.how].format(title=named(cause.title or "work"),
                                        them="it" if n == 1 else "them")
           if cause.title or cause.how == "gone"
           else "because the work it waits for was given up or is gone" if n == 1
           else "because the work they wait for was given up or is gone")
    who = headed(named(case.title)) if n == 1 else f"{n} tasks"
    return _card(case.project, "never", cause.id, f"{who} {'is' if n == 1 else 'are'} cut off, {why}.",
                 "It waits until you decide; the rest goes on." if n == 1
                 else "They wait until you decide; the rest goes on.",
                 _choose(case.key if n == 1 else behind_key(case.project, cause)))


def _loop_card(project: Machine, loop: tuple[str, ...]) -> Card:
    """A circle: one the whole project stands behind is a card of its own kind,
    since that one never folds."""
    holds = loop == project.holding
    return _card(project, "circle" if holds else "loop", loop[0],
                 f"{len(loop)} tasks wait for each other in a circle, so they are cut off.",
                 f"Nothing else starts in {project.name} until one stops waiting." if holds
                 else "They wait until you decide; the rest goes on.",
                 _choose(behind_key(project, Cause(loop[0], "loop"))))


def _loosened_card(reads: Reads, held: Sequence[Machine]) -> Card:
    """A setting in the user's own file that is looser than they allowed: one card
    for the Mac, however many projects it holds, in the words the chain holds its
    starts with (``chainstep.unallowed_hold``), where a line stands still for it, or that these
    settings cannot be checked;
    a task under way ends first, and is no reason to say it later. It opens
    Settings at the setting.
    A default for every project opens them at none: there it would be this one
    project's."""
    first = (*held, *reads.projects)[0]
    said = next((found.idle.withheld for found in held
                 if found.idle is not None and found.idle.limit == UNALLOWED), None)
    opened = {"project": first.key}
    for key in reads.loosened[:1]:
        known = settings.catalogue().find(key)
        if known is not None and known.entry.on == "mac":
            opened["key"] = key
    return Card("oracle|card:loosened", "loosened", None, None, None,
                said if said and plain(said) and not reads.usage.unchecked
                else halt_of_card("loosened", first, reads.usage).means(first, reads.usage),
                "The tasks on every line wait.", None,
                Action("settings", "Look at it", None, Opens("screen", budget.SETTINGS, opened), None),
                None, None, ())


def _not_started_card(reads: Reads, project: Machine) -> Card:
    """Starts that did not come up. The user starts the next task from here where
    the chain offers it, or has a batch go on; else its sheet says what holds it."""
    start = next((Action("start", "Start the next task", key, None, None)
                  for task in project.tasks if not task.offered
                  and (key := project.offer("start", task.id)) is not None), None)
    resume = project.offer("resume")
    task = next_up(project)
    return _card(project, "not_started", "next", _means(reads, project),
                 "The tasks on the line wait.",
                 start if start is not None
                 else Action("resume", "Resume", resume, None, None) if resume is not None
                 else _choose(f"{project.key}|stop:{task.id}"))


def _means(reads: Reads, project: Machine) -> str:
    """What the next task's sheet says of the halt, for the card of it."""
    return call_of(project, reads.usage).means(project, reads.usage)  # type: ignore[union-attr]


def cards(reads: Reads) -> list[Card]:
    """What waits for the user here: windows nothing reopens, what keeps the next
    task from starting until they act, circles, and tasks that can never start. What a
    session asks has its card from the feature that can answer it."""
    found = []
    held: dict[CardKind | None, list[Machine]] = {}
    for project in reads.projects:
        call = call_of(project, reads.usage)
        if call is not None:
            held.setdefault(call.calls, []).append(project)
    allowed = reads.offer("greenlight")
    if allowed is not None:
        found.append(Card("oracle|card:go_ahead", "go_ahead", None, None, None,
                          "This is your call. This week’s budget cannot be read, so nothing starts "
                          "by itself until it can, or until you say go ahead.", None, None,
                          Action("greenlight", "Go ahead", allowed, None, None), None, None, ()))
    if "loosened" in held or (reads.usage.loosened and reads.projects):
        found.append(_loosened_card(reads, held.get("loosened", ())))
    found += [_not_started_card(reads, project) for project in held.get("not_started", ())]
    for project in reads.projects:
        judged = judged_stops(project, reads.usage, reads.at)
        behind: dict[str, list[Case]] = {}
        for case, kind in judged:
            if kind.id == "stuck" and not case.paused_loss:
                found.append(_lost_card(case))
            elif kind.id == "never" and cause_of(case).how != "loop":
                behind.setdefault(cause_of(case).id, []).append(case)
        # A circle of suggestions alone cuts nothing off: none of them was going to start.
        found += [_loop_card(project, loop) for loop in project.loops
                  if any((task := project.task(entry)) is None or not task.suggested for entry in loop)]
        found += [_never_card(cases) for cases in behind.values()]
    return found


#: The list of one project's suggestions, by its name in the app.
SUGGESTIONS = "suggestions"


def counts(reads: Reads) -> list[Count]:
    """The week's budget, as far as it was ever read, and the suggestions put off, a figure for
    each project that has any. Each opens its own screen."""
    says = budget.counted(reads)
    away = [(project, n) for project in reads.projects
            if (n := sum(1 for task in project.tasks if task.suggested and task.put_off))]
    return [
        *((Count("allowance", says, Opens("screen", budget.SCREEN, {})),) if says else ()),
        *(Count(f"put_off:{project.key}", (f"{project.name}: " if len(away) > 1 else "")
                + f"{many(n, 'suggestion')} put off, nothing is asked",
                Opens("screen", SUGGESTIONS, {"project": project.key})) for project, n in away)]
