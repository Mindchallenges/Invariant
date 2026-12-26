"""The conversations and folders that outlived their task, for the app (ADR-045 I26B). Part of
the feature ``oracle-sessions``, whose entry ``tasks`` serves its route.

What is left over, how a conversation stands and which step it can have is the reads' to say
(``Reads.left``); here that becomes sentences. :data:`STAYS` has a row for each way a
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
from pathlib import PurePath

from ..core.plainwords import plain
from . import slots
from .contract.leftovers import LeftConversation, LeftFolder, Leftovers
from .contract.shared import Action, Count, Detail, Opens
from .reads import (
    CONFLICT,
    FROM_SCAN,
    WAITING_ANSWERED,
    Left,
    Reads,
    asked,
    sentence,
    short,
)
from .taskscreen import StepWords

#: Its screen in the app.
SCREEN = "leftovers"


@dataclass(frozen=True)
class Lent:
    """What this screen needs of others: what a command is called as a step, what the agent of
    a conversation said last, by its row's key, and how much in the folder at a path never
    landed. Each answers ``None`` where it cannot say."""

    step: Callable[[Sequence[str]], StepWords | None]
    said: Callable[[str], str | None]
    unlanded: Callable[[str], int | None]


def count(reads: Reads) -> Count | None:
    """How many there are, for the first screen; ``None`` where nothing is left."""
    if not reads.left:
        return None
    return Count(SCREEN, f"{_many(len(reads.left), 'leftover')}, nothing is asked",
                 Opens("screen", SCREEN, {}))


def leftovers(reads: Reads, lent: Lent) -> Leftovers:
    """The whole screen."""
    unread = [project.name for project in reads.projects if project.unread == FROM_SCAN]
    if unread and len(unread) == len(reads.projects):
        return Leftovers(NOTHING_READ, None, slots.SHOWN, (), None, (), None, None, ())
    talks = [(left, _conversation(left, reads, lent)) for left in reads.left if not left.folder]
    talks.sort(key=lambda one: _order(*one))
    folders = [(left, _folder(left, reads, lent)) for left in reads.left if left.folder]
    return Leftovers(
        says=_first(reads, len(reads.projects) - len(unread) if unread else None),
        unread=f"What is left over in {_all_of(unread)} cannot be read now." if unread else None,
        shown=slots.SHOWN,
        conversations=tuple(row for _, row in talks), more_conversations=_more(talks),
        folders=tuple(row for _, row in folders), more_folders=_more(folders),
        how=" ".join(how for how, there in ((AT_THE_MAC, folders), (ASKS_FIRST, talks)) if there)
        or None,
        technical=tuple(Detail(row.title, value) for left, row in (*talks, *folders)
                        if (value := _technical(left))))


# -- the first line -----------------------------------------------------------------------------

NO_CALLS = "No calls for you here."
LEFT = f"{NO_CALLS} These things outlived their task, and nothing happens if you leave them."
NOTHING_READ = "What is left over cannot be read now. Oracle asks again by itself."
AT_THE_MAC = "Folders are removed at the Mac."
ASKS_FIRST = ("Closing always asks first, and looks again whether anybody uses the "
              "conversation.")


def _first(reads: Reads, others: int | None) -> str:
    """Whether an open conversation without a task keeps a project's next one from starting,
    else that nothing is asked. One that is not in the lists has a card, and is said to.
    ``others`` is how many projects could be read, where not all of them could."""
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
            return f"{NO_CALLS} But n{holds}."
        several = len(calls) > 1
        asks = all(any(asked(sign) not in (None, WAITING_ANSWERED) for sign in call.causes)
                   for call in calls)
        wants = (f"{'ask' if several else 'asks'} you something" if asks
                 else f"{'need' if several else 'needs'} you to look")
        card = "their cards are above the lines" if several else "its card is above the lines"
        if len(unlisted) == len(held):
            return f"N{holds}, and {'those' if several else 'that one'} {wants}: {card}."
        return (f"N{holds}. The {'ones' if several else 'one'} in "
                f"{_all_of([one.name for one in unlisted])} {wants}: {card}.")
    if reads.left:
        return LEFT
    nothing = f"{NO_CALLS} Nothing is left over"
    return f"{nothing}." if others is None else (
        f"{nothing} in the other {'project' if others == 1 else 'projects'}.")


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
            left.due.reason if left.due is not None else "", UNNAMED)),
        last=_last(lent.said(left.key)),
        opens=slots.conversation(left.key) if left.alive else None,
        action=Action(step.name, stay.button or step.title, left.key, None, None)
        if step is not None else None)


def _order(left: Left, row: LeftConversation) -> tuple[bool, bool, float]:
    """Those that can be closed first, then the longest quiet."""
    return row.action is None or row.action.id != "close", left.since is None, left.since or 0.0


def _open(left: Left, now: float) -> str:
    """That it is open, and for how long nothing happened in it, as far as that is known."""
    quiet = "" if left.since is None else f", quiet for {_span(now - left.since)}"
    return f"Still open on the Mac{quiet}."


def _span(seconds: float) -> str:
    """A time of an hour and more, since what is quiet for less is in use."""
    if seconds < 2 * 86400:
        return _many(max(1, int(seconds // 3600)), "hour")
    return _many(int(seconds // 86400), "day")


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
        landed = f"{_many(never, 'change')} in it never landed."
    else:
        landed = "Everything in it has landed."
    return LeftFolder(left.key, left.project, name, tint, f"A folder in {name}",
                      f"No task uses it. {landed}")


# -- what both have ---------------------------------------------------------------------------------


def _whose(left: Left, reads: Reads) -> tuple[str, int]:
    project = reads.project(left.project)
    return (project.name, project.tint) if project is not None else ("", 0)


def _technical(left: Left) -> str:
    """A conversation's id, or a folder's name and branch."""
    folder = PurePath(left.path).name if left.path is not None else None
    return ", ".join(filter(None, (folder, left.branch) if left.folder else (left.id,)))


def _more(rows: Sequence[object]) -> str | None:
    return f"{len(rows) - slots.SHOWN} more" if len(rows) > slots.SHOWN else None


def _many(n: int, one: str) -> str:
    return f"{n} {one}" if n == 1 else f"{n} {one}s"


def _all_of(names: Iterable[str]) -> str:
    """The names of some projects inside a sentence."""
    *first, last = names
    return f"{', '.join(first)} and {last}" if first else last
