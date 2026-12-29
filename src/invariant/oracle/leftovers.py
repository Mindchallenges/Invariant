"""What stayed behind, for the app: the tasks nothing else on the first screen leads to (ADR-045
ruling 47), and the conversations and folders that outlived their task (I26B). Part of the
feature ``oracle-sessions``, whose entry ``tasks`` serves its route.

Which they are and how each stands is the reads' to say (``Project.stayed``, ``Reads.left``);
here that becomes sentences. A task has the step its own screen has (``taskscreen.due_step``). :data:`STAYS` has a row for each way a
conversation can stand and is asked in its order: with its button, where the engine recommends a
step that can run, or else with why there is none. :data:`WHY` words the engine's reasons.
What only others know is lent (:class:`Lent`) and asked for this screen alone: the count needs
nothing but the reads.

:class:`Lent` is filled by the composition root (``patterns.rst#enterprise.dependency-injection``).
The rest are tables and pure functions, so no pattern is named.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import PurePath

from ..core.plainwords import plain
from . import slots
from .contract.leftovers import LeftConversation, LeftFolder, Leftovers, LeftTask
from .contract.shared import Action, Count, Detail, Opens
from .reads import (
    CONFLICT,
    FROM_SCAN,
    GONE,
    ITSELF,
    NO_NAME,
    RESUMED,
    WAITING_ANSWERED,
    Facts,
    Left,
    Project,
    Reads,
    Session,
    asked,
    comes_back,
    sentence,
    session_stop,
    short,
)
from .taskscreen import SCREEN as TASK
from .taskscreen import Due, StepWords, due_step
from .taskwords import (
    CLOSED,
    ELSEWHERE_ON,
    NOT_KNOWN,
    START_ANEW,
    lasted,
    many,
    not_open,
    planned,
    program,
)

#: Its screen in the app.
SCREEN = "leftovers"


@dataclass(frozen=True)
class Lent:
    """What this screen needs of others: what a command is called as a step, what the agent of
    a conversation said last, by its row's key, and how much in the folder at a path never
    landed. Each answers ``None`` where it cannot say. ``expects`` is told of which folders that
    is asked next, so that it may begin with all of them at once."""

    step: Callable[[Sequence[str]], StepWords | None]
    said: Callable[[str], str | None]
    unlanded: Callable[[str], int | None]
    expects: Callable[[Sequence[str]], None] = lambda paths: None


def count(reads: Reads) -> Count | None:
    """How many there are, for the first screen; ``None`` where nothing is left."""
    found = len(reads.left) + sum(len(project.stayed) for project in reads.projects)
    if not found:
        return None
    return Count(SCREEN, f"{many(found, 'leftover')}, nothing is asked",
                 Opens("screen", SCREEN, {}))


def leftovers(reads: Reads, lent: Lent) -> Leftovers:
    """The whole screen."""
    unread = [project.name for project in reads.projects if project.unread == FROM_SCAN]
    # What outlived a task is read of these all the same.
    torn = [project.name for project in reads.projects if project.unread not in (None, FROM_SCAN)]
    if unread and len(unread) == len(reads.projects):
        return Leftovers(NOTHING_READ, None, slots.SHOWN, (), None, (), None, (), None, (), None,
                         None, ())
    lent.expects([left.path for left in reads.left if left.folder and left.path is not None])
    behind = [_behind(project, session, facts, lent) for project in reads.projects
              for session in project.stayed if (facts := reads.about(session)) is not None]
    behind.sort(key=lambda one: (one.due is None, one.session.idle_since is None,
                                 one.session.idle_since or 0.0))
    closed = [one for one in behind if not one.session.landed]
    landed = [one for one in behind if one.session.landed]
    talks = [(left, _conversation(left, reads, lent)) for left in reads.left if not left.folder]
    talks.sort(key=lambda one: _order(*one))
    folders = [(left, _folder(left, reads, lent)) for left in reads.left if left.folder]
    return Leftovers(
        says=_first(reads, len(reads.projects) - len(unread) - len(torn) if unread or torn else None),
        unread=" ".join(says.format(names=_all_of(names)) for says, names in (
            (UNREAD, unread), (TASKS_UNREAD, torn)) if names) or None,
        shown=slots.SHOWN,
        closed=tuple(_task(one, reads.at) for one in closed), more_closed=_more(closed),
        landed=tuple(_task(one, reads.at) for one in landed), more_landed=_more(landed),
        conversations=tuple(row for _, row in talks), more_conversations=_more(talks),
        folders=tuple(row for _, row in folders), more_folders=_more(folders),
        how=" ".join(filter(None, (AT_THE_MAC if folders else None, ASKS_FIRST.get((
            any(row.action is not None and row.action.id == "close" for _, row in talks),
            any(one.step == _REMOVES for one in landed)))))) or None,
        technical=(
            *(Detail(_called(one), ", ".join(filter(None, (one.session.id, one.facts.branch))))
              for one in (*closed, *landed)),
            *(Detail(row.title, value) for left, row in (*talks, *folders)
              if (value := _technical(left)))))


# -- the first line -----------------------------------------------------------------------------

NO_CALLS = "No calls for you here."
LEFT = f"{NO_CALLS} These things stayed behind, and nothing happens if you leave them."
#: The same where Oracle reopens a task's conversation by itself, so that something does. And what
#: a pause keeps from it.
BY_ITSELF = f"{NO_CALLS} These things stayed behind."
IF_NOTHING = "If you do nothing, {who} by {itself}{closed}{rest}."
ONCE_RESUMED = "{who} once you resume {where}{closed}."
NOTHING_READ = "What is left over cannot be read now. Oracle asks again by itself."
UNREAD = "What is left over in {names} cannot be read now."
TASKS_UNREAD = "Which tasks of {names} stayed behind cannot be read now."
AT_THE_MAC = "A folder without a task is removed at the Mac."
#: What asks first, by whether a conversation can be closed here and a task's folder removed.
ASKS_FIRST = {
    (True, True): "Closing and removing always ask first.",
    (True, False): "Closing always asks first.", (False, True): "Removing always asks first."}



def _first(reads: Reads, others: int | None) -> str:
    """Whether an open conversation without a task keeps a project's next one from starting,
    else that nothing is asked. One that is not in the lists has a card, and is said to.
    ``others`` is how many projects could be read, where not all of them could."""
    by_itself, resumed = ([(project, session) for project in reads.projects
                           for session in project.stayed if comes_back(project, session) == how]
                          for how in (ITSELF, RESUMED))
    back = _comes(by_itself, resumed, rest=False)
    there = {left.project for left in reads.left if left.alive}
    calls = [call for call in reads.calls if call.readable and call.session is None]
    held = [project for project in reads.projects
            if project.idle is not None and project.idle.window
            and (project.key in there or any(call.project == project.key for call in calls))]
    if held:
        holds = (f"o task starts by itself in {_all_of([one.name for one in held])} while a "
                 "conversation is open there")
        unlisted = [one for one in held if one.key not in there]
        calls = [call for call in calls if any(call.project == one.key for one in unlisted)]
        if not calls:
            return " ".join((f"{NO_CALLS} But n{holds}.", *back))
        several = len(calls) > 1
        asks = all(any(asked(sign) not in (None, WAITING_ANSWERED) for sign in call.causes)
                   for call in calls)
        wants = (f"{'ask' if several else 'asks'} you something" if asks
                 else f"{'need' if several else 'needs'} you to look")
        card = "their cards are above the lines" if several else "its card is above the lines"
        if len(unlisted) == len(held):
            says = f"N{holds}, and {'those' if several else 'that one'} {wants}: {card}."
        else:
            says = (f"N{holds}. The {'ones' if several else 'one'} in "
                    f"{_all_of([one.name for one in unlisted])} {wants}: {card}.")
        return " ".join((says, *back))
    if by_itself or resumed:
        left = len(reads.left) + sum(len(project.stayed) for project in reads.projects)
        return " ".join((BY_ITSELF if by_itself else LEFT, *_comes(
            by_itself, resumed, rest=left > len(by_itself) + len(resumed))))
    if reads.left or any(project.stayed for project in reads.projects):
        return LEFT
    nothing = f"{NO_CALLS} Nothing is left over"
    if others is None:
        return f"{nothing}."
    return (f"{nothing} in the other {'project' if others == 1 else 'projects'}." if others
            else f"{nothing} in what can be read.")


def _comes(by_itself: Sequence[tuple[Project, Session]],
           resumed: Sequence[tuple[Project, Session]], rest: bool) -> tuple[str, ...]:
    """What happens if one does nothing, where that is something, and what only a resume brings:
    a sentence each. ``rest``: there are others, to which nothing happens."""
    def who(found: Sequence[tuple[Project, Session]]) -> str:
        return ("one task’s conversation reopens" if len(found) == 1
                else f"the conversations of {len(found)} tasks reopen")

    def closed(found: Sequence[tuple[Project, Session]]) -> str:
        if all(session.window == GONE for _, session in found):
            return ""
        return " if it is closed" if len(found) == 1 else ", each if it is closed"

    says = []
    if by_itself:
        says.append(IF_NOTHING.format(
            who=who(by_itself), itself="itself" if len(by_itself) == 1 else "themselves",
            closed=closed(by_itself), rest=", and nothing happens to the rest" if rest else ""))
    if resumed:
        names = list(dict.fromkeys(project.name for project, _ in resumed))
        said = who(resumed)
        says.append(ONCE_RESUMED.format(
            who=said[0].upper() + said[1:], closed=closed(resumed),
            where=names[0] if len(names) == 1 else f"their projects, {_all_of(names)}"))
    return tuple(says)


# -- a task -------------------------------------------------------------------------------------

#: What the scan says of a conversation whose program is gone and that never said it ends, and
#: the steps that are looked for by name.
_NO_WORD = "host_gone"
_REOPENS, _REMOVES = frozenset({"resume", "resume_force"}), "teardown"

NO_CONVERSATION = "No conversation of it is known."
WAS_CLOSED = "Its conversation was closed {ago} ago."
NO_WORD = "Its conversation ended without a word."
LAST_ACTIVE = "It was last active {ago} ago."
LOOK_BEFORE, LOOK = "Look on the Mac before you reopen it.", "To know, look on the Mac."

STILL_THERE = "Its folder and branch are still on the Mac."
FOLDER_GONE = "Its folder is gone from the Mac already; its branch may still be there."
NO_FOLDER = "It has no folder of its own, so nothing of it is to be removed here."
REMOVE_THEM, PUT_AWAY = "Remove them on the Mac.", "Put it away on the Mac."


@dataclass(frozen=True)
class _Behind:
    """One task that stayed behind, with the step it can have (``patterns.rst#domain.value-object``)."""

    project: Project
    session: Session
    facts: Facts
    due: Due | None

    @property
    def step(self) -> str | None:
        return self.due.name if self.due is not None else None


def _behind(project: Project, session: Session, facts: Facts, lent: Lent) -> _Behind:
    return _Behind(project, session, facts, due_step(project, session, facts, lent.step))


def _called(one: _Behind) -> str:
    said = f"a task in {one.project.name}"
    return (f"“{short(one.session.title)}”, {said}" if one.session.title != NO_NAME
            else f"A{said[1:]}")


def _task(one: _Behind, now: float) -> LeftTask:
    project, session = one.project, one.session
    says = (_landed if session.landed else _closed)(one, now)
    return LeftTask(
        key=session.key, project=project.key, name=project.name, tint=project.tint,
        title=_called(one), says=" ".join(filter(None, says)),
        opens=Opens("screen", TASK, {"key": session_stop(project.key, session.id)}),
        action=one.due.step.action if one.due is not None else None)


def _closed(one: _Behind, now: float) -> Iterable[str | None]:
    """How its conversation is, how much is done, and what is to be done where no button does."""
    session, facts, back = one.session, one.facts, comes_back(one.project, one.session)
    if back is not None or session.window != GONE:
        yield not_open(session.window, back)
    elif not facts.conversations:
        yield NO_CONVERSATION
    elif facts.ended is not None:
        yield WAS_CLOSED.format(ago=lasted(now - facts.ended))
    elif any(sign.kind == _NO_WORD for sign in facts.signs):
        yield NO_WORD
        if session.idle_since is not None:
            yield LAST_ACTIVE.format(ago=lasted(now - session.idle_since))
    else:
        yield CLOSED
    yield planned(facts.done, facts.parts) if facts.parts else None
    if back is not None:
        return
    if session.window != GONE:
        yield LOOK_BEFORE if one.step in _REOPENS else LOOK
    elif one.step not in _REOPENS:
        yield ELSEWHERE_ON


def _landed(one: _Behind, now: float) -> Iterable[str | None]:
    """When it landed, what of it is still there, and how that goes where no button does it."""
    yield _day(one.session.landed_at, now)
    gone = any(sign.kind == "stranded" for sign in one.facts.signs)
    if not one.facts.own_folder:
        yield NO_FOLDER
    else:
        yield FOLDER_GONE if gone else STILL_THERE
        if one.step != _REMOVES:
            yield PUT_AWAY if gone else REMOVE_THEM
    yield NOT_KNOWN if one.session.window != GONE else None


def _day(at: float | None, now: float) -> str:
    """When it landed, by the Mac's days."""
    if at is None:
        return "It has landed."
    then, today = (datetime.fromtimestamp(one, timezone.utc).astimezone().date() for one in (at, now))
    days = (today - then).days
    return ("It landed today." if days <= 0 else "It landed yesterday." if days == 1
            else f"It landed {days} days ago.")


# -- a conversation -----------------------------------------------------------------------------

#: Why one that is open cannot be closed from here, by the engine's reason.
WHY: Mapping[str, str] = {
    "close_ps": "its program could not be looked at",
    "close_start": "it is not known when its program started",
    "close_newer": "its program may be a newer one",
    "close_records": "the records of the programs on the Mac could not be read",
    "close_other": "another conversation is in its place now",
    "close_cwd": "its folder could not be read",
    "close_not_rooted": "it was started outside of this project",
    "close_claimed": "a task of another project uses it",
}
#: The same where it names none.
UNNAMED = "not all is known of it"


@dataclass(frozen=True)
class Stay:
    """One way a conversation without a task stands: whether it is so, given the name of the
    step it can have, and what is said. ``{open}`` is that it is open and since when it is
    quiet, ``{name}`` its project and ``{why}`` why it cannot be closed from here. ``button``
    is what the step's button says, where that is not the step's own name."""

    holds: Callable[[Left, str | None], bool]
    says: str
    button: str | None = None


#: What the scan calls a conversation no task ever used.
_NEVER_HAD = "unmanaged"
_MAY_BE_IT = "One task in {name} has no conversation; this may be it."
#: The states are the scan's, and ``close`` and ``adopt`` the names of the steps.
STAYS: tuple[Stay, ...] = (
    Stay(lambda left, step: step == "close", "{open}", "Close it"),
    Stay(lambda left, step: step is not None and left.state == "active",
         f"In use on the Mac, or it was a moment ago. {_MAY_BE_IT}"),
    Stay(lambda left, step: step is not None, f"{{open}} {_MAY_BE_IT}"),
    Stay(lambda left, step: left.state == "gone",
         "It has closed already. It goes from this list by itself within a day."),
    Stay(lambda left, step: left.state == "active",
         "In use on the Mac, or it was a moment ago, so it is left alone. Whether it can be "
         "closed is looked at once it has been quiet for an hour."),
    Stay(lambda left, step: left.state == CONFLICT or left.alive is None,
         "It cannot be told whether it is still open. Look at it on the Mac."),
    Stay(lambda left, step: True,
         "{open} It cannot be closed from here: {why}. Close it on the Mac."),
)


def _conversation(left: Left, reads: Reads, lent: Lent) -> LeftConversation:
    name, tint = _whose(left, reads)
    step = lent.step(left.due.argv) if left.due is not None and left.due.kind == "run" else None
    stay = next(one for one in STAYS if one.holds(left, step.name if step is not None else None))
    said = f"a conversation in {name}"
    return LeftConversation(
        key=left.key, project=left.project, name=name, tint=tint,
        title=f"“{short(left.title)}”, {said}" if left.title else f"A{said[1:]}",
        says=stay.says.format(open=_open(left, reads.at), name=name, why=WHY.get(
            left.due.reason if left.due is not None else "", UNNAMED))
        + (f" {START_ANEW}" if left.anew and left.alive else ""),
        last=_last(lent.said(left.key)),
        opens=slots.conversation(left.key) if left.alive else None,
        action=Action(step.name, stay.button or step.title, left.key, None, None)
        if step is not None else None)


def _order(left: Left, row: LeftConversation) -> tuple[bool, bool, float]:
    """Those that can be closed first, then the longest quiet."""
    return row.action is None or row.action.id != "close", left.since is None, left.since or 0.0


def _open(left: Left, now: float) -> str:
    """That it is open, and for how long nothing happened in it, as far as that is known."""
    # An hour at least, since what is quiet for less is in use.
    quiet = "" if left.since is None else f", quiet for {lasted(max(3600.0, now - left.since))}"
    never = " It never had a task." if left.state == _NEVER_HAD else ""
    return f"Still open on the Mac{quiet}.{never}"


#: The marks an agent writes a heading, a list or a stress with, which are no words.
_MARKS = re.compile(r"^\s*(?:#+|[-*•>]|\d+[.)])\s+|(\*{1,3}|__)(?=\S)|(?<=\S)(\*{1,3}|__)")
#: And what a block of code or a table begins with, which is no sentence.
_NO_SENTENCE = ("```", "~~~", "|")


def _last(text: str | None) -> str | None:
    """The first sentence of what the agent said last, where that is plain words and no block
    of code, table or rule."""
    line = _MARKS.sub("", next(filter(str.strip, (text or "").splitlines()), "")).strip()
    if line.startswith(_NO_SENTENCE) or not any(map(str.isalnum, line)):
        return None
    said = sentence(line)
    if not said or not plain(said):
        return None
    cut = short(said)
    # ``sentence`` takes its full stop, which belongs to what was said.
    stop = "." if cut == " ".join(said.split()) and line.startswith(f"{said}.") else ""
    return f"Last said: “{cut}{stop}”"


# -- a folder --------------------------------------------------------------------------------------


def _folder(left: Left, reads: Reads, lent: Lent) -> LeftFolder:
    name, tint = _whose(left, reads)
    never = lent.unlanded(left.path) if left.path is not None else None
    if never is None:
        landed = "It cannot be told whether everything in it has landed."
    elif never:
        landed = f"{many(never, 'change')} in it never landed."
    else:
        landed = "Everything in it has landed."
    return LeftFolder(left.key, left.project, name, tint, f"A folder in {name}",
                      f"No task uses it. {landed}")


# -- what both have ---------------------------------------------------------------------------------


def _whose(left: Left, reads: Reads) -> tuple[str, int]:
    project = reads.project(left.project)
    return (project.name, project.tint) if project is not None else ("", 0)


def _technical(left: Left) -> str:
    """A conversation's id, with the programs that claim it where two do, or a folder's name and
    branch."""
    if left.folder:
        return ", ".join(filter(None, (
            PurePath(left.path).name if left.path is not None else None,
            left.branch or "on no branch")))
    named = [(one.pid, one.alive, one.source) for one in left.programs]
    return ", ".join(filter(None, (left.id, f"programs: {program(named)}" if named else None)))


def _more(rows: Sequence[object]) -> str | None:
    return f"{len(rows) - slots.SHOWN} more" if len(rows) > slots.SHOWN else None


def _all_of(names: Iterable[str]) -> str:
    """The names of some projects inside a sentence."""
    *first, last = names
    return f"{', '.join(first)} and {last}" if first else last
