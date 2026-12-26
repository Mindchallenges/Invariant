"""A task put on a line from the app, words first (ADR-045 I26C).

Part of the feature ``oracle-queues``. What a project's tasks can be, what of it asks for the
passkey, and whether a text has something private in it is asked of :class:`TaskDesk`, which
gives facts; the words are here. A task goes on the line as every change goes, over this
feature's own four routes (``oracle/signedruns``), by ``invariant queue add``.

**None of the user's words is an argument of that command.** They reach it in a private file
that goes once somebody asks how the run went, with this device's next change, or at the next
start, and the title of the task is made from them there, so the audit of a run holds no word
of the user's.
"""

from __future__ import annotations

import functools
import shlex
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from http import HTTPStatus
from pathlib import Path
from typing import Any, Literal, Protocol

from ..core.errors import InvariantError
from ..core.signing import Signer
from . import linehalts
from .contract import adding as contract
from .contract.shared import Action, Change, ProjectName, RunSignature
from .linewords import many, named, quoted
from .reads import (
    QUEUED,
    STARTED,
    Project,
    Reads,
    Task,
    Usage,
    stop_key,
)
from .routes import Answer, Call, Data, Endpoint, Refused
from .signedruns import Followed, Offered, Run, SignedRuns, Told, Turns

#: The letters of a task's words, as many as a first prompt may have.
MOST = 2000
#: The most ``/adding/plan`` takes: that many letters may be long.
CAP = 16 * 1024

SAYS = ("Say what should be done. The rest is filled in as {name} usually has it, and you can "
        "change it. Nothing goes on the line until you put it there.")
NOBODY = "No project is registered on this Mac, so there is no line to put a task on."
GONE = "This project is not here any more."
NO_LINE = "The line of {name} cannot be read now, so nothing can be put on it."
NO_CHOICES = ("What a task in {name} works with cannot be read now, so nothing can be put on its "
              "line.")
NO_LONGER = "What a task in {name} works with cannot be read now. Look at it on the Mac."
AT_THE_MAC = "Look at it on the Mac."
ELSEWHERE = "Pick another project, or look at it on the Mac."
#: The same on the project's own row, where its name stands.
ROW_NO_LINE = "Its line cannot be read now."
ROW_NO_CHOICES = "What its tasks work with cannot be read now."

ITSELF = "It starts by itself when its turn comes."
BY_HAND = "Nothing on this line starts by itself: start the task there when you want it."
BY_HAND_PAUSED = ("Nothing on this line starts by itself, and it is paused. Resume it, then start "
                  "the task there when you want it.")
UNTIL_THEN = "Until then you can move it or take it off."
UNTIL_IT_STARTS = "Until it starts you can move it or take it off."

SMALLER = "Smaller and faster."
BIGGER = "Bigger. It spends more of the week’s budget."

NOTHING_TYPED = "Say first what should be done."
NO_TEXT = "There is a character in these words that cannot be sent. Type them again without it."
PRIVATE = ("There is something private in these words, such as an address or a key, so they cannot "
           "go on the line: it is kept with the project. Take out what is marked.")
TOO_LONG = f"These words are too long: {MOST} letters is the most. Shorten them."
THERE = "This task is on the line already, word for word. Change its words to add another."
AFTER_GONE = "The task it was to stand behind is not to come any more. Pick another place."
CHOICE_GONE = "What was picked cannot be picked any more. Look at the choices again."

MOVED = "Something changed since this was shown. Nothing was written. Look again first."
FAILED = "The task was not put on the line. Try again, or look at it on the Mac."
UNKNOWN = ("It is not known here any more how this went. Look on the line whether the task is "
           "there.")
OFF = "Take it off again"

#: What one of the three lists of a new task is of.
Of = Literal["route", "model", "effort"]


class Choice(Protocol):
    """One route, model or effort as it is judged (``patterns.rst#domain.value-object``).
    ``value`` is ``None`` for the project's own, and ``says`` its name in words there too.
    ``size`` is how it compares with that; ``locked`` whether picking it asks for the
    passkey, and ``warning`` what can go wrong then, or ``None``."""

    @property
    def value(self) -> str | None: ...

    @property
    def says(self) -> str: ...

    @property
    def size(self) -> Literal["same", "smaller", "bigger"]: ...

    @property
    def locked(self) -> bool: ...

    @property
    def warning(self) -> str | None: ...


class Weighed(Protocol):
    """What a task with a route, a model and an effort would need
    (``patterns.rst#domain.value-object``). ``was`` is how the project's own tasks work and
    ``becomes`` how this one would, in words. ``fewer`` checkpoints, ``bigger`` for the model or
    the effort, ``always`` where the user's signature is asked for that model whatever the
    project has: each asks for the passkey. ``warning`` is the route's, or ``None``."""

    @property
    def was(self) -> str: ...

    @property
    def becomes(self) -> str: ...

    @property
    def fewer(self) -> bool: ...

    @property
    def bigger(self) -> bool: ...

    @property
    def always(self) -> bool: ...

    @property
    def warning(self) -> str | None: ...


class Words(Protocol):
    """The user's words where the command will read them: the path, what puts them there right
    before it starts, and what takes them away once it is over (``signedruns.Offered``)."""

    @property
    def path(self) -> Path: ...

    @property
    def before(self) -> Callable[[], None]: ...

    @property
    def after(self) -> Callable[[], None]: ...


class TaskDesk(Protocol):
    """What is asked of a project beside the machine's reads: an Adapter's port
    (``patterns.rst#gof.adapter``) that ``cli/adding_wiring`` fills. ``root`` is its folder. A
    project that cannot be read raises :class:`~invariant.core.errors.InvariantError`."""

    def choices(self, root: Path, of: Of) -> Sequence[Choice]:
        """What a task can have of one of the three. The project's own is first and there once;
        then the routes as the settings have them, a model or an effort from the smallest. One
        that is never used is not there."""

    def weigh(self, root: Path, route: str | None, model: str | None,
              effort: str | None) -> Weighed:
        """What all three together would need; ``None`` is as the project has it."""

    def starts(self, root: Path) -> bool:
        """Whether this line starts what is put on it by itself, as the project has it set."""

    def private(self, root: Path, words: str) -> tuple[str, ...]:
        """The words that must not be kept, as they were typed."""

    def there(self, root: Path, words: str) -> bool:
        """Whether a task that is under way or to come has these very words."""

    def called(self, root: Path, words: str) -> str:
        """What a task of these words will go by on the line as it is now."""

    def hold(self, words: str) -> Words:
        """A private file for them. Nothing is written yet."""


@dataclass(frozen=True)
class Lent:
    """What the composition root hands this half of the feature
    (``patterns.rst#enterprise.dependency-injection``). ``runs``, ``signers`` and ``sign`` are what
    ``signedruns.Turns`` follows a change with. ``command`` is how ``invariant`` is started,
    before its own arguments. ``root_of`` is the folder of a project's key, ``None`` where it is
    gone. ``fresh`` drops what was read of the machine: called once a run is over, so that the
    answer to it has the task on its line."""

    desk: TaskDesk
    runs: SignedRuns
    signers: Callable[[], Sequence[Signer]]
    sign: Callable[[RunSignature, str | None], str | None]
    command: Sequence[str]
    root_of: Callable[[str], Path | None]
    fresh: Callable[[], None]


# -- what is said of each kind ---------------------------------------------------------


def _small(said: str) -> str:
    """As it stands inside a sentence."""
    return said[:1].lower() + said[1:]


def _route_short(says: str) -> str:
    """"a new feature"; a route that is not called so is named."""
    return _small(says) if says.startswith(("A ", "An ")) else f"a task of the route {quoted(says)}"


@dataclass(frozen=True)
class _List:
    """One of the three lists (``patterns.rst#domain.value-object``): what the project's own
    tasks have of it, what is said where ``warns`` finds one that asks for the passkey, how
    the sheet's one sentence says a choice, and what it ``means`` beside the project's own."""

    own: str
    asks: str
    warns: Callable[[Choice], bool]
    short: Callable[[str], str]
    means: Mapping[str, str]


_LISTS: Mapping[Of, _List] = {
    "route": _List("{name}’s tasks take the route “{says}”.",
                   "One with fewer checkpoints needs your passkey.",
                   lambda one: one.locked, _route_short, {}),
    "model": _List("{name}’s tasks run on {says}.",
                   "A bigger one spends more of the week’s budget, so it needs your passkey.",
                   lambda one: one.size == "bigger", str, {"smaller": SMALLER, "bigger": BIGGER}),
    "effort": _List("{name}’s tasks run at {small} effort.",
                    "A higher one spends more of the week’s budget, so it needs your passkey.",
                    lambda one: one.size == "bigger", lambda says: f"{_small(says)} effort", {}),
}
_NONE = contract.TaskPicks("", ())

#: Why the passkey is asked for. The first that holds is said.
REASONS: tuple[tuple[Callable[[Weighed], bool], str], ...] = (
    (lambda one: one.fewer and one.bigger,
     ("The route has fewer checkpoints and the model or the effort is bigger than the project’s "
      "own, so it needs your passkey.")),
    (lambda one: one.fewer,
     "This route has fewer checkpoints than the project’s own, so it needs your passkey."),
    (lambda one: one.bigger, "It is bigger than the project’s own, so it needs your passkey."),
    (lambda one: one.always, "This model always needs your passkey."),
)


# -- the places --------------------------------------------------------------------------


def _open(project: Project) -> list[Task]:
    """The tasks of a line that are under way or to come, in its order, without what is only
    suggested. One that is offered because its line starts nothing by itself is a task."""
    return [task for task in project.tasks if task.id is not None and (
        task.state == STARTED or task.state == QUEUED and not task.aside)]


def _under_way(project: Project) -> str:
    """" after the task under way", or nothing where none is."""
    going = sum(task.state == STARTED for task in _open(project))
    return "" if not going else f" after the task{'s' if going > 1 else ''} under way"


def _may_follow(project: Project) -> list[Task]:
    """The tasks a new one may stand behind: none that can never land."""
    return [task for task in _open(project) if task.behind is None and not task.loop]


def _said_at_the_end(project: Project, task: Task, after: Task | None) -> str | None:
    line = _open(project)
    if line[-1].id != task.id:
        return None
    ahead = len(line) - 1
    return (f"stands at the end, after {many(ahead, 'other')}." if ahead
            else "is the only task on the line.")


def _said_next(project: Project, task: Task, after: Task | None) -> str | None:
    first = next(one for one in _open(project) if one.state == QUEUED)
    if first.id != task.id:
        return None
    going = _under_way(project)
    return f"comes next{',' if going else ''}{going}."


def _said_after(project: Project, task: Task, after: Task | None) -> str | None:
    if after is None or all(wait.on != after.id for wait in task.waits):
        return None
    return f"stands behind {named(after.title)} and waits until that has landed."


@dataclass(frozen=True)
class _Place:
    """One place on the line (``patterns.rst#domain.value-object``): how the command is told of
    it, and what is said of a task that stands there, ``None`` once it does so no more."""

    told: Callable[[Task | None], tuple[str, ...]]
    said: Callable[[Project, Task, Task | None], str | None]


PLACES: Mapping[str, _Place] = {
    "next": _Place(lambda after: ("--next",), _said_next),
    "end": _Place(lambda after: (), _said_at_the_end),
    "after": _Place(lambda after: ("--after", str(after and after.id)), _said_after),
}


# -- a task as it is judged ----------------------------------------------------------------


@dataclass(frozen=True)
class _Judged:
    """A new task as it is judged now (``patterns.rst#domain.value-object``). ``refused`` says
    why it cannot be put there, with the words that caused it as ``marks``; else ``title`` is
    what it will go by."""

    project: Project
    root: Path
    asked: contract.NewTask
    after: Task | None
    weighed: Weighed
    title: str | None
    refused: str | None
    marks: tuple[str, ...]

    @property
    def digest(self) -> str:
        """What a turn is a seal of. The name in front keeps it from being another kind of
        plan's. The task's own name is in it where it is signed: another may take it meanwhile."""
        asked, one = self.asked, self.weighed
        return repr(("task-added", asked.project, asked.words, asked.place,
                     self.after and self.after.id, asked.route, asked.model, asked.effort,
                     one.was, one.becomes, one.fewer, one.bigger, one.always, one.warning,
                     self.title if self.why is not None else None))

    @property
    def why(self) -> str | None:
        """Why it asks for the passkey, ``None`` where it does not."""
        return next((says for holds, says in REASONS if holds(self.weighed)), None)

    @property
    def flags(self) -> tuple[str, ...]:
        """What the command is told of it beside its words."""
        asked = self.asked
        more = (("--methodology", asked.route), ("--model", asked.model),
                ("--effort", asked.effort))
        return (*PLACES[asked.place].told(self.after),
                *(word for flag, value in more if value is not None for word in (flag, value)))


@dataclass(frozen=True)
class _Put(Offered):
    """An :class:`Offered` that knows on which project's line it puts its task."""

    project: str = ""


class AddingTasks:
    """The routes below ``/adding``: what a new task can be, its plan, and how it ended.

    ``read`` are the machine's reads as they are now.
    """

    def __init__(self, read: Callable[[], Reads], lent: Lent) -> None:
        self._read = read
        self._desk = lent.desk
        self._root_of = lent.root_of
        self._command = tuple(lent.command)
        self._fresh = lent.fresh
        self._turns = Turns(lent.runs, lent.signers, lent.sign, Followed(
            contract.POST_APPLY, contract.GET_ADDED, contract.POST_SIGN, contract.POST_DECLINE,
            answer=self._added, gone=UNKNOWN))

    def endpoints(self) -> tuple[Endpoint, ...]:
        """None of them packs: each holds what the user wrote, or a turn."""
        return (Endpoint(contract.GET_ADDING, self._show),
                Endpoint(contract.POST_PLAN, self._plan, cap=CAP), *self._turns.endpoints())

    # -- what a new task can be ----------------------------------------------------------

    def _show(self, call: Call) -> Answer:
        reads, asked = self._read(), call.query.get("project", "")
        roots = {one.key: root for one in reads.projects
                 if (root := self._root_of(one.key)) is not None}
        projects = [one for one in reads.projects if one.key in roots]
        if asked and asked not in roots:
            return Refused(HTTPStatus.NOT_FOUND, GONE)
        if not projects:
            return Data(contract.Adding(NOBODY, (), None, None, None, "Next", "", (),
                                        _NONE, _NONE, _NONE, MOST))
        unread = {one.key: self._unread(one, roots[one.key]) for one in projects}
        shown, works = projects[0], None
        for one in [one for one in projects if one.key == asked] or projects:
            if unread[one.key] is None:
                works = self._works(one, reads.usage, roots[one.key])
                unread[one.key] = None if works is not None else ROW_NO_CHOICES
            if works is not None or one.key == asked:
                shown = one
                break
        if works is None:
            # Before another is named it must really be there to pick: what is broken may be
            # the Mac's own settings.
            unread = {key: why or (None if self._can_choose(roots[key]) else ROW_NO_CHOICES)
                      for key, why in unread.items()}
        rows = tuple(ProjectName(one.key, one.name, one.tint, unread[one.key])
                     for one in projects)
        if works is None:
            why = NO_LINE if unread[shown.key] == ROW_NO_LINE else NO_CHOICES
            says = (f"{why.format(name=shown.name)} "
                    f"{ELSEWHERE if None in unread.values() else AT_THE_MAC}")
            return Data(contract.Adding(says, rows, shown.key, unread[shown.key], None, "Next", "",
                                        (), _NONE, _NONE, _NONE, MOST))
        picks, then = works
        ahead = len(_open(shown))
        return Data(contract.Adding(
            SAYS.format(name=shown.name), rows, shown.key, None, then, _next(shown),
            f"{many(ahead, 'task')} {'is' if ahead == 1 else 'are'} ahead of it now." if ahead
            else "No task is ahead of it.",
            tuple(contract.AfterTask(stop_key(shown.key, str(one.id)), one.title)
                  for one in _may_follow(shown)), *picks, MOST))

    def _unread(self, project: Project, root: Path) -> str | None:
        """Why nothing can be put on its line now, or ``None``, as far as a short look tells."""
        if project.unread is not None:
            return ROW_NO_LINE
        try:
            self._desk.starts(root)
        except (InvariantError, OSError):
            return ROW_NO_CHOICES
        return None

    def _works(self, project: Project, usage: Usage, root: Path
               ) -> tuple[tuple[contract.TaskPicks, ...], str] | None:
        """What a task there can have and what comes of it; ``None`` where it cannot be read."""
        try:
            return (tuple(_picks_of(project, _LISTS[of], self._desk.choices(root, of))
                          for of in _LISTS), " ".join(self._comes(project, usage, root)))
        except (InvariantError, OSError):
            return None

    def _can_choose(self, root: Path) -> bool:
        try:
            return bool(self._desk.choices(root, "route"))
        except (InvariantError, OSError):
            return False

    def _comes(self, project: Project, usage: Usage, root: Path) -> tuple[str, str]:
        """What comes of a task on this line, and what can be done until then."""
        if not self._desk.starts(root):
            return BY_HAND_PAUSED if project.paused else BY_HAND, UNTIL_IT_STARTS
        said = linehalts.comes(project, usage, ITSELF)
        return said, UNTIL_THEN if said == ITSELF else UNTIL_IT_STARTS

    # -- the plan --------------------------------------------------------------------------

    def _plan(self, call: Call) -> Answer:
        judged = self._judge(call.request)
        if isinstance(judged, Refused):
            return judged
        where, weighed = f"In {judged.project.name}", judged.weighed
        if judged.refused is not None:
            return Data(contract.AddingPlan(
                None, judged.refused, where, weighed.was, None, False, None, None, (), None,
                title=None, marks=judged.marks))
        locked = judged.why is not None
        return Data(contract.AddingPlan(
            self._offer(call, judged), None, where, weighed.was, weighed.becomes, locked,
            judged.why, weighed.warning, (),
            self._turns.signing(call.rp_id, _line(judged)) if locked else None,
            title=judged.title, marks=()))

    def _judge(self, asked: contract.NewTask) -> _Judged | Refused:
        """The task as it is wanted, over the line and the project as they are now."""
        project, root = self._read().project(asked.project), self._root_of(asked.project)
        if project is None or root is None:
            return Refused(HTTPStatus.NOT_FOUND, GONE)
        if project.unread is not None:
            return Refused(HTTPStatus.CONFLICT, f"{NO_LINE.format(name=project.name)} {AT_THE_MAC}")
        after = next((one for one in _may_follow(project) if asked.place == "after"
                      and stop_key(project.key, str(one.id)) == asked.after), None)
        try:
            refused, marks = self._refusal(root, asked, after)
            picked = (asked.route, asked.model, asked.effort)
            weighed = self._desk.weigh(root, *(picked if refused is None else (None,) * 3))
            title = self._desk.called(root, asked.words) if refused is None else None
        except (InvariantError, OSError):
            return Refused(HTTPStatus.CONFLICT, NO_LONGER.format(name=project.name))
        return _Judged(project, root, asked, after, weighed, title, refused, marks)

    def _refusal(self, root: Path, asked: contract.NewTask, after: Task | None
                 ) -> tuple[str | None, tuple[str, ...]]:
        """Why it cannot be put there, and the words that caused it. What is private is looked
        for first and in any words: the app keeps in its tab what came back with no mark."""
        marks, words = self._desk.private(root, asked.words), asked.words.strip()
        if marks:
            return PRIVATE, marks
        if not _is_text(asked.words):
            return NO_TEXT, ()
        if not words:
            return NOTHING_TYPED, ()
        if len(words) > MOST:
            return TOO_LONG, ()
        if self._desk.there(root, asked.words):
            return THERE, ()
        if asked.place == "after" and after is None:
            return AFTER_GONE, ()
        picked: dict[Of, str | None] = {
            "route": asked.route, "model": asked.model, "effort": asked.effort}
        gone = any(value not in [one.value for one in self._desk.choices(root, of)]
                   for of, value in picked.items() if value is not None)
        return CHOICE_GONE if gone else None, ()

    # -- the change ------------------------------------------------------------------------

    def _offer(self, call: Call, judged: _Judged) -> str:
        """The turn that puts it on the line. Its words are in the file alone."""
        words = self._desk.hold(judged.asked.words)
        locked = judged.why is not None
        argv = (*self._command, "--json", "queue", "add", "--brief-file", str(words.path),
                *judged.flags, "--project", str(judged.root),
                *(("--sign", "--by", self._turns.signer(call.rp_id)) if locked else ()))

        def after() -> None:
            words.after()
            self._fresh()

        why = functools.cache(lambda: self._moved(judged) or FAILED)
        return self._turns.offer(call.device.id, judged.digest, _Put(
            argv, locked, "task-added", moved=lambda: self._moved(judged),
            done=lambda said: self._done(judged, said), failed=lambda said: Told(why()),
            before=words.before, after=after, project=judged.project.key))

    def _moved(self, judged: _Judged) -> str | None:
        """Why it is not what was shown any more, or ``None``. A line that only moved is no
        reason: the place is found once the command holds it."""
        now = self._judge(judged.asked)
        if isinstance(now, Refused):
            return now.sentence
        return now.refused or (None if now.digest == judged.digest else MOVED)

    def _done(self, judged: _Judged, said: Mapping[str, Any]) -> Told:
        """Where it stands and what comes of it, by the line as it is now."""
        reads = self._read()
        project, task = _on_the_line(reads, judged.project.key, said)
        title = quoted(task.title if task is not None else str(judged.title))
        if project is not None and task is not None and task.state == QUEUED:
            stands = PLACES[judged.asked.place].said(project, task, judged.after)
            try:
                then = self._comes(project, reads.usage, judged.root)[0]
            except (InvariantError, OSError):
                then = None
            return Told(f"{title} {stands or 'was put on the line.'}", then)
        under_way = task is not None and task.state == STARTED
        return Told(f"{title} {'is under way.' if under_way else 'was put on the line.'}")

    def _added(self, change: Change, run: Run) -> contract.Added:
        """How it stands, and once it is done its stop and what takes it off again."""
        key = run.about.project
        entry = _entry_of(run.said)
        if change.state != "done" or entry is None:
            return contract.Added(change, None, None)
        project, _ = _on_the_line(self._read(), key, run.said)
        off = project.offer("remove", entry) if project is not None else None
        return contract.Added(change, stop_key(key, entry), None if off is None else Action(
            "remove", OFF, off, None, None))


def _entry_of(said: Mapping[str, Any]) -> str | None:
    """The entry a command says it wrote."""
    entry = said.get("entry")
    return str(entry["id"]) if isinstance(entry, Mapping) and entry.get("id") else None


def _on_the_line(reads: Reads, key: str, said: Mapping[str, Any]
                 ) -> tuple[Project | None, Task | None]:
    """The project and the task a command wrote, as the reads have them now."""
    project = reads.project(key)
    return project, project.task(_entry_of(said)) if project is not None else None


def _next(project: Project) -> str:
    going = _under_way(project)
    return f"Next{',' if going else ''}{going}"


def _picks_of(project: Project, kind: _List, choices: Sequence[Choice]) -> contract.TaskPicks:
    own = choices[0].says
    says = kind.own.format(name=project.name, says=own, small=_small(own))
    return contract.TaskPicks(
        f"{says} {kind.asks}" if any(map(kind.warns, choices)) else says,
        tuple(contract.TaskPick(
            one.value, one.says if one.value is not None else f"As the project has it: {one.says}",
            None if one.value is None else kind.means.get(one.size), kind.short(one.says),
            one.locked, one.warning) for one in choices))


def _is_text(words: str) -> bool:
    """Whether a file can hold them and the line takes them: no NUL, and no half of a letter,
    which a browser may send where one was cut."""
    try:
        words.encode("utf-8")
    except UnicodeEncodeError:
        return False
    return "\0" not in words


def _line(judged: _Judged) -> str:
    """What puts the same task there at the Mac. Only a route with fewer checkpoints and the
    user's own line for a model ask for their name there."""
    asks = judged.weighed.fewer or judged.weighed.always
    return " ".join(["invariant queue add --brief-file <file with your words>",
                     *map(shlex.quote, judged.flags), "--project",
                     shlex.quote(judged.project.name), *(["--by <your name>"] if asks else [])])
