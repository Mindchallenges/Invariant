"""What a project waits for where nothing runs in it (ADR-045 D3, I5).

Part of the feature ``oracle-queues``. :data:`HALTS` has one entry for each
thing that keeps the next task from starting: the user's pause, tasks that
wait in a circle, the week's allowance, starts that did not come up, an open
window, a limit, or only the ten quiet minutes. An entry says it four times,
for the four places that ask: the line's sentence, the next task's stop, its
sheet, and the project's screen. One that only the user ends names the kind of
its card too, so that no line says "Your call" while the first screen says that
no call is there. So a new one is a new entry, and no place says another thing
than the rest. The table names no pattern.

What an entry says on a sheet is true of every task, so it says what does not
happen. That a task starts by itself is said of the next one alone, and only where
nothing else holds it (:class:`Promise`, :func:`waits_only_for`).
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from ..core.settings_words import UNCHECKED
from .contract.shared import CardKind
from .linewords import many
from .reads import UNALLOWED, Project, Task, Usage


@dataclass(frozen=True)
class Promise:
    """What is said of the next task where one thing alone keeps it from starting: under it on the
    line, and on its sheet (``patterns.rst#domain.value-object``)."""

    next: str
    means: Callable[[Project, Usage], str]


@dataclass(frozen=True)
class Halt:
    """One thing that keeps the next task from starting: the line's sentence, what
    is said on the next task's stop and sheet, and on the project's screen."""

    holds: Callable[[Project, Usage], bool]
    says: Callable[[Project], str]
    next: str
    means: Callable[[Project, Usage], str]
    asked: Callable[[Project, Usage], str]
    tone: str = "plain"
    #: The kind of its card (``linecards``) where only the user ends it, else
    #: ``None``: it ends by itself, or is the user's own doing. A project whose
    #: own cards do not have it says it on its screen, whatever else waits there.
    calls: CardKind | None = None
    #: Whether it holds every line of the Mac. Such a one is there while a task is
    #: under way too, and is what the next one meets when that is done.
    everywhere: bool = False
    #: Whether nothing starts by itself for as long as it is there. One that ends
    #: by the clock, or when something else ends, takes no promise back.
    keeps: bool = True
    #: Whether it is there while a task is under way too, and holds only what comes next.
    beside: bool = False
    #: What the next task is promised where this is all it waits for (:func:`waits_only_for`).
    only: Promise | None = None
    #: Whether it keeps only what starts by itself. Where the user alone starts the next task, that one
    #: does not wait for it, so the line and its next stop do not speak of it (:func:`halt_of`).
    itself: bool = False


def windows_said(project: Project) -> str:
    n = project.windows
    return "an open conversation" if n is None or n < 1 else many(n, "open conversation")


def _limited(limit: str) -> Callable[[Project, Usage], bool]:
    return lambda project, usage: project.idle is not None and project.idle.limit == limit


def _landing(how: str) -> Callable[[Project, Usage], bool]:
    """While tasks run side by side the next one starts without waiting for that conversation."""
    return lambda project, usage: project.landing == how and not project.beside


def _word(said: str) -> Callable[..., str]:
    return lambda *_: said


def _short(project: Project, usage: Usage) -> bool:
    """Too little free space, unless something stands before it that is the user's call: a setting
    that was loosened, as the chain asks them (ADR-051 D8), or starts that did not come up."""
    idle = project.idle
    return usage.short and not (usage.unchecked or usage.loosened or _limited(UNALLOWED)(project, usage)
                                or (idle is not None and idle.failed > 0))


def _until_room(says: str) -> Callable[[Project, Usage], str]:
    """``says`` with how much has to be free on the Mac, ``needs``, and how much is, ``free``."""
    return lambda project, usage: says.format(
        needs=usage.space.limits.starts_from, free=usage.space.gb)  # type: ignore[union-attr]


def _make_room(project: Project, usage: Usage) -> str:
    """What can be done about it on the project's screen: a start only where the chain offers one,
    which it does not beside a task that is under way."""
    said = _until_room("Nothing starts here by itself until {needs} GB are free on the Mac. Now it is "
                       "{free}. Make room there")(project, usage)
    startable = project.offer("start", next_up(project).id) is not None
    return said + (", or start the next task yourself." if startable else ".")


#: The first that holds is said. A pause is the user's own and comes before all;
#: then what only they can end; then what ends by itself.
HALTS: tuple[Halt, ...] = (
    Halt(lambda p, u: p.paused, _word("Paused"), "once you resume",
         _word("Nothing starts here until you resume it."),
         _word("No calls for you here. Nothing starts until you resume it."), beside=True),
    Halt(lambda p, u: bool(p.holding), _word("Held by tasks that wait in a circle"),
         "behind tasks that wait in a circle",
         _word("Tasks here wait for each other in a circle, and nothing below them starts "
               "until one stops waiting."),
         _word("Tasks here wait for each other in a circle. Nothing below them starts until one "
               "stops waiting."), "bad", beside=True),
    Halt(_short,
         _word("The next task waits until there is space"), "not before there is space",
         _until_room("Nothing starts by itself until {needs} GB are free on the Mac. Now it is {free}."),
         _make_room, "warn", everywhere=True, itself=True,
         only=Promise("once there is space", _until_room(
             "It starts by itself once {needs} GB are free on the Mac. Now it is {free}."))),
    Halt(lambda p, u: u.hold == "unknown", _word("Your call: the week’s budget cannot be read"),
         "your call",
         _word("This week’s budget cannot be read, so nothing starts by itself until it can, "
               "or until you let it go ahead."),
         _word("Your call: this week’s budget cannot be read. Until it can, or you let the work "
               "go ahead, nothing here starts by itself."), "warn", calls="go_ahead",
         everywhere=True),
    Halt(lambda p, u: u.unchecked, _word("Your call: your settings cannot be checked"), "your call",
         _word("Your own settings on this Mac cannot be checked, so nothing starts by itself. Look "
               "at it on the Mac."),
         _word(UNCHECKED), "warn", calls="loosened", everywhere=True),
    Halt(lambda p, u: u.loosened or _limited(UNALLOWED)(p, u),
         _word("Your call: a setting on this Mac was loosened"), "your call",
         _word("One of your settings on this Mac was loosened, and nobody allowed it. Nothing "
               "starts by itself until you put it back, or sign it at the Mac."),
         _word("Your call: one of your settings on this Mac was loosened, and nobody allowed it. "
               "Put it back, or sign it at the Mac. Until you do, nothing here starts by itself."), "warn",
         calls="loosened", everywhere=True),
    Halt(lambda p, u: p.idle is not None and p.idle.failed > 0 and not p.idle.stopped, _word("Nothing under way, your call"),
         "your call",
         lambda p, u: (f"{many(p.idle.failed, 'task')} did not start, so "  # type: ignore[union-attr]
                    "nothing more starts by itself until you start one."),
         _word("Your call: start the next task. Until you do, nothing here is under way."), "warn",
         calls="not_started"),
    Halt(lambda p, u: p.idle is not None and p.idle.stopped, _word("Nothing under way, your call"),
         "once you resume",
         lambda p, u: (f"{many(p.idle.failed, 'task')} did not start, so "  # type: ignore[union-attr]
                    + ("no free place is filled" if p.starts else "nothing more starts by itself")
                    + " until you resume."),
         lambda p, u: (f"Your call: {many(p.idle.failed, 'task')} did not start. "  # type: ignore[union-attr]
                    "Until you resume, " + ("no free place is filled." if p.starts
                                            else "nothing more starts here by itself.")), "warn", calls="not_started", beside=True),
    Halt(lambda p, u: u.hold == "over", _word("Waiting for the week’s budget"),
         "once the week’s budget has room",
         _word("The budget you set for the week is used up. Nothing starts by itself until less of "
               "it is used, and once it cannot be read any more, Oracle asks you."),
         _word("No calls for you. The budget you set for the week is used up, so nothing here "
               "starts by itself until less of it is used. Once it cannot be read any more, Oracle "
               "asks you."), everywhere=True),
    *(Halt(_landing(how), _word("Waiting for the last task’s conversation"),
           f"once the last task’s conversation is {over}", _word(f"The last task has landed, and {still}"),
           _word(f"No calls for you. The last task has landed, and {still}"), keeps=False)
      for how, over, still in (
          ("ongoing", "done",
           ("work still goes on in its conversation. Nothing starts by itself until that is done.")),
          ("ending", "closed",
           ("its conversation is about to close. Nothing starts by itself until then.")))),
    Halt(lambda p, u: p.idle is not None and p.idle.window, lambda p: f"Held by {windows_said(p)}",
         "once that conversation is closed",
         _word("Nothing starts by itself while another conversation is open here."),
         lambda p, u: ("No calls for you. While "
                    + ("those conversations stay" if (p.windows or 1) > 1
                       else "that conversation stays")
                    + " open, the tasks on the line wait."), "bad", keeps=False),
    Halt(_limited("hours"), _word("Waiting for its service hours"),
         "in its service hours",
         _word("Work starts here only in the service hours you set."),
         _word("No calls for you. The tasks on the line wait for the service hours, then start "
               "by themselves."), keeps=False),
    Halt(_limited("daily_cap"), _word("Done starting for today"), "tomorrow",
         _word("This project has had its starts for today."),
         _word("No calls for you. This project has had its starts for today; the tasks on the "
               "line start by themselves tomorrow."), keeps=False),
    Halt(_limited("machine_cap"), _word("Waiting for a task elsewhere to end"),
         "once a task elsewhere ends",
         _word("As many tasks are under way on the Mac as you allow."),
         _word("No calls for you. As many tasks are under way on the Mac as you allow; the tasks "
               "on the line start by themselves once one ends."), keeps=False),
    Halt(lambda p, u: p.idle is not None and p.idle.due, _word("Starting soon"), "it starts soon",
         _word("Nothing is under way here, so it starts by itself after ten quiet minutes."),
         _word("No calls for you. The next task starts by itself after ten quiet minutes."),
         keeps=False),
)


def halt_of(project: Project, usage: Usage) -> Halt | None:
    """What keeps the next task from starting: of a project where something runs, only
    what is there beside it does; else it is that task's turn that is awaited."""
    return next((halt for halt in HALTS if (halt.beside or not project.starts)
                 and halt.holds(project, usage) and not (halt.itself and _by_hand(project))), None)


def halt_after(project: Project, usage: Usage) -> Halt | None:
    """What will keep the next task from starting once the running one is done,
    as far as that is there already: a hold on every line."""
    return next((halt for halt in HALTS if halt.everywhere and halt.holds(project, usage)), None)


def halt_of_card(calls: CardKind, project: Project, usage: Usage) -> Halt:
    """The halt a card of the kind ``calls`` is there for: the first of them that holds."""
    return next(halt for halt in HALTS if halt.calls == calls and halt.holds(project, usage))


def comes(project: Project, usage: Usage, promise: str) -> str:
    """``promise``, that a task starts by itself, unless something keeps every task
    here from it: then that, which is no promise. Whoever says when a task starts asks here."""
    kept = next((halt for halt in HALTS if halt.keeps and halt.holds(project, usage)), None)
    return promise if kept is None else kept.means(project, usage)


def waits_only_for(halt: Halt, project: Project, usage: Usage) -> bool:
    """Whether ``halt`` is all that keeps the next task from starting: the chain says so of the limit
    it named, no conversation is open here as far as is known for certain, and nothing else in the
    table holds."""
    return (project.idle is not None and project.idle.sole and not project.starts and project.windows == 0
            and not any(other.holds(project, usage) for other in HALTS if other is not halt))


def promised(halt: Halt, project: Project, usage: Usage) -> Promise:
    """What ``halt`` says of the next task: its promise where it is all that task waits for, else what
    it says of any."""
    if halt.only is not None and waits_only_for(halt, project, usage):
        return halt.only
    return Promise(halt.next, halt.means)


def said_of(project: Project, usage: Usage) -> Halt | None:
    """The halt a project's line and its screen speak of: with nothing to start,
    nothing but the user's own pause is worth a word."""
    return halt_of(project, usage) if project.paused or to_come(project) else None


def call_of(project: Project, usage: Usage) -> Halt | None:
    """What keeps the next task from starting until the user acts, if that is why."""
    halt = said_of(project, usage)
    return halt if halt is not None and halt.calls is not None else None


def to_come(project: Project) -> bool:
    """Whether there is a task to keep from starting; a suggestion is none."""
    return any(t.state == "queued" and not t.offered for t in project.tasks)


def _by_hand(project: Project) -> bool:
    """Whether the next task is one only the user starts, as the project has it set."""
    return to_come(project) and next_up(project).by_hand


def next_up(project: Project) -> Task:
    """The task to look at where nothing starts, though one is to come: the one
    the chain named, else the first that is ready, else the first of all."""
    named = project.task(project.idle.next) if project.idle is not None else None
    return named or first_ready(project) or next(
        t for t in project.tasks if t.state == "queued" and not t.offered)


def first_ready(project: Project) -> Task | None:
    """The task that starts next when nothing keeps it: the one the chain named,
    else the first that nothing holds. None while the next one is held up. In a batch
    only the walk knows it: one that nothing seems to hold may wait for a file."""
    idle = project.idle
    if idle is not None and idle.window and not project.starts:
        return None
    named = project.task(idle.next) if idle is not None else None
    if named is not None and named.state == "queued" and not named.waits:
        return named
    if project.beside:
        return None
    return next((t for t in project.tasks if t.state == "queued" and not t.waits
                 and not t.offered and not t.loop), None)
