"""A waiting task's own model and effort, for the app (ADR-045 I18B).

Part of the feature ``oracle-settings``. Which model is bigger, which are never
used and what the task has now is asked of :class:`EntryDesk`; the change goes
the settings' own way (``oracle/signedruns``), by ``invariant queue model``.
"""

from __future__ import annotations

import functools
import shlex
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass
from http import HTTPStatus
from pathlib import Path
from typing import Any, Literal, Protocol

from ..core.errors import InvariantError
from ..domains.settings import MOVED_ON, STANDS_ALREADY
from .contract import taskmodel as contract
from .contract.shared import Action, Detail, Opens, Planned, WorkChoice
from .reads import (
    NO_TITLE,
    QUEUED,
    STARTED,
    Project,
    Reads,
    Subject,
    Task,
    stop_key,
    titled,
)
from .routes import Answer, Call, Data, Endpoint, Refused
from .signedruns import Offered, Told, Turns

#: The app's screen for it, and what opens it on a stop.
SCREEN = "model"
OPENS_IT = "Change model or effort"

SAYS = "What this task works with once its turn comes."
SAYS_OF_SEVERAL = "What these tasks work with once their turn comes."
SMALLER = "Smaller and faster."
BIGGER = "Bigger. It spends more of the week’s budget."
NEEDS = "It is bigger than the project’s own, so it needs your passkey."
ALWAYS = "This model always needs your passkey."
AGAIN = "Your signature for this task covers its route too, so this needs your passkey again."

GONE = "This task is not on the line any more."
UNDER_WAY = "It is under way, so it goes on with what it has."
OVER = "It is over, so nothing about it can be changed."
NOT_WAITING = "It does not wait for its turn any more, so nothing can be changed."
NO_CHOICE = "This cannot be picked any more. Nothing was written. Look again first."
UNREAD = "What this task works with cannot be read. Look at it on the Mac."

#: What a model means beside the project's own; an effort needs no such line.
_MEANS = {"smaller": SMALLER, "bigger": BIGGER, "same": None}


class Waiting(Protocol):
    """A queued entry as it is now (``patterns.rst#domain.value-object``). ``model`` and
    ``effort`` are ``None`` as the project has it, and ``digest`` is the whole queue's,
    for ``--if-unchanged``. ``joined`` are the entries done with it as one, as the queue
    keeps them: ``entry``, ``ref`` and, where it had one, ``brief``. ``route_signed`` says that
    the user's signature on it is their yes to its route too."""

    @property
    def model(self) -> str | None: ...

    @property
    def effort(self) -> str | None: ...

    @property
    def digest(self) -> str: ...

    @property
    def joined(self) -> Sequence[Mapping[str, Any]]: ...

    @property
    def route_signed(self) -> bool: ...


class Pick(Protocol):
    """One model or effort as it is judged (``patterns.rst#domain.value-object``). ``value`` ``None`` is the project's own,
    and ``says`` its name in words, there too. ``size`` is how it compares
    with the project's own, ``now`` whether the task has it, and ``locked``
    whether picking it, beside what the task has now for the other, asks."""

    @property
    def value(self) -> str | None: ...

    @property
    def says(self) -> str: ...

    @property
    def size(self) -> Literal["same", "smaller", "bigger"]: ...

    @property
    def now(self) -> bool: ...

    @property
    def locked(self) -> bool: ...


class Weighed(Protocol):
    """What a change would do (``patterns.rst#domain.value-object``). ``was`` and ``becomes`` are in words, "Opus, high
    effort". ``bigger``: the model or the effort would be bigger than the
    project's own. ``always``: the user's signature is asked for that model whatever
    the project has. ``route_signed``: the signature the task has is for its route too, and
    does not fit what it would be. Each needs the passkey."""

    @property
    def was(self) -> str: ...

    @property
    def becomes(self) -> str: ...

    @property
    def bigger(self) -> bool: ...

    @property
    def always(self) -> bool: ...

    @property
    def route_signed(self) -> bool: ...


#: Why the passkey is asked for. The first that holds is said.
REASONS: tuple[tuple[Callable[[Weighed], bool], str], ...] = (
    (lambda one: one.bigger, NEEDS),
    (lambda one: one.always, ALWAYS),
    (lambda one: one.route_signed, AGAIN),
)


class EntryDesk(Protocol):
    """What is asked about a waiting task beside the machine's reads: an Adapter's
    port (``patterns.rst#gof.adapter``) that ``cli/model_choices`` fills. ``root`` is
    the project's folder and ``entry`` the entry's id. A project or a queue that
    cannot be read raises :class:`~invariant.core.errors.InvariantError`."""

    def waiting(self, root: Path, entry: str) -> Waiting | None:
        """The entry, read now; ``None`` where it is not queued any more."""

    def models(self, root: Path, waiting: Waiting) -> Sequence[Pick]:
        """The models the task that is ``waiting`` may have: the project's
        own first, as nothing set, then from the smallest. The project's own is not there
        a second time, and one that is never used is not there; what the task has now is
        there whatever it is."""

    def efforts(self, root: Path, waiting: Waiting) -> Sequence[Pick]:
        """The same for the efforts."""

    def weigh(self, root: Path, waiting: Waiting,
              becomes: tuple[str | None, str | None]) -> Weighed:
        """What the task would need for the model and the effort ``becomes``."""


@dataclass(frozen=True)
class _Found:
    """The task a stop names, as it is now (``patterns.rst#domain.value-object``).
    ``waiting`` is ``None`` where ``fixed`` says why nothing can be changed."""

    stop: str
    project: Project
    task: Task
    root: Path
    waiting: Waiting | None
    fixed: str | None

    @property
    def was(self) -> tuple[str | None, str | None]:
        """The model and the effort it has, each ``None`` as the project has it."""
        return (None, None) if self.waiting is None else (self.waiting.model, self.waiting.effort)

    @property
    def joined(self) -> Sequence[Mapping[str, Any]]:
        """The entries that are done with it as one."""
        return () if self.waiting is None else self.waiting.joined

    @property
    def titles(self) -> tuple[str, ...]:
        """What each of those goes by, as its own stop does."""
        return tuple(_title(self.project, one) for one in self.joined)

    @property
    def where(self) -> str:
        """Where a change of it holds, and for how many tasks where it is not one."""
        return f"In {self.project.name}{_for_all(self.joined)}"


@dataclass(frozen=True)
class _Judged:
    """A change as it is judged now (``patterns.rst#domain.value-object``)."""

    found: _Found
    becomes: tuple[str | None, str | None]
    weighed: Weighed

    @property
    def digest(self) -> str:
        """What a turn is a seal of. The name in front keeps it from being another
        kind of plan's."""
        one, waiting = self.weighed, self.found.waiting
        return repr(("task-model", self.found.stop, waiting and waiting.digest, self.found.was,
                     self.becomes, one.was, one.becomes, one.bigger, one.always,
                     one.route_signed))

    @property
    def why(self) -> str | None:
        """Why it asks for the passkey, ``None`` where it does not."""
        return next((says for holds, says in REASONS if holds(self.weighed)), None)


class TaskModels:
    """The screen of one waiting task's model and effort, and its action on a stop.

    ``entry_of`` is the task a stop's key names, however it stands, and
    ``root_of`` the folder of a project's key. ``command`` is how ``invariant`` is
    started, before its own arguments.
    """

    def __init__(self, desk: EntryDesk, entry_of: Callable[[str], tuple[Project, Task] | None],
                 root_of: Callable[[str], Path | None], turns: Turns,
                 command: Sequence[str]) -> None:
        self._desk = desk
        self._entry_of = entry_of
        self._root_of = root_of
        self._turns = turns
        self._command = tuple(command)

    def endpoints(self) -> tuple[Endpoint, ...]:
        return (Endpoint(contract.GET_TASK_MODEL, self._show),
                Endpoint(contract.POST_TASK_MODEL_PLAN, self._plan))

    @staticmethod
    def actions(subject: Subject, reads: Reads) -> Iterable[Action]:
        """What opens the screen, on a task that waits for its turn: no suggestion, and
        nothing that can never start as it stands."""
        if (isinstance(subject, Task) and subject.id is not None and subject.state == QUEUED
                and not subject.offered and subject.behind is None and not subject.loop):
            yield Action(SCREEN, OPENS_IT, None, Opens(
                "screen", SCREEN, {"stop": stop_key(subject.project, subject.id)}), None)

    # -- one task ----------------------------------------------------------------------

    def _find(self, stop: str) -> _Found | None:
        """The task ``stop`` names, read now; ``None`` where no line has it."""
        named = self._entry_of(stop)
        root = self._root_of(named[0].key) if named is not None else None
        if named is None or root is None or named[1].id is None:
            return None
        project, task = named
        if task.state != QUEUED:
            return _Found(stop, project, task, root, None,
                          UNDER_WAY if task.state == STARTED else OVER)
        waiting = self._desk.waiting(root, task.id)
        return _Found(stop, project, task, root, waiting,
                      NOT_WAITING if waiting is None else None)

    def _show(self, call: Call) -> Answer:
        try:
            found = self._find(call.query.get("stop", ""))
            if found is None:
                return Refused(HTTPStatus.NOT_FOUND, GONE)
            models, efforts = self._picks(found)
        except (InvariantError, OSError):
            return Refused(HTTPStatus.CONFLICT, UNREAD)
        project, task = found.project, found.task
        return Data(contract.TaskModel(
            stop=found.stop, project=project.key, name=project.name, tint=project.tint,
            title=task.title, more=_more(found.joined), joined=found.titles,
            says=None if found.fixed else SAYS_OF_SEVERAL if found.joined else SAYS,
            models=tuple(_choice(pick, _MEANS) for pick in models),
            efforts=tuple(_choice(pick, {}) for pick in efforts), fixed=found.fixed,
            technical=(Detail("Queue entry", str(task.id)), Detail("Work", task.ref),
                       *(Detail("Done with it", f"{one['entry']}, {one['ref']}")
                         for one in found.joined))))

    def _picks(self, found: _Found) -> tuple[Sequence[Pick], Sequence[Pick]]:
        """What it may work with: the models, and the efforts; nothing where it is fixed."""
        if found.waiting is None:
            return (), ()
        return (self._desk.models(found.root, found.waiting),
                self._desk.efforts(found.root, found.waiting))

    # -- a change ----------------------------------------------------------------------

    def _plan(self, call: Call) -> Answer:
        asked: contract.TaskModelPlanning = call.request
        becomes = (asked.model, asked.effort)
        try:
            found = self._find(asked.stop)
            if found is None:
                return Refused(HTTPStatus.NOT_FOUND, GONE)
            if found.fixed is not None:
                return Refused(HTTPStatus.CONFLICT, found.fixed)
            if any(value not in [pick.value for pick in picks]
                   for value, picks in zip(becomes, self._picks(found), strict=True)):
                return Refused(HTTPStatus.CONFLICT, NO_CHOICE)
            judged = self._judged(found, becomes)
        except (InvariantError, OSError):
            return Refused(HTTPStatus.CONFLICT, UNREAD)
        return Data(self._planned(call, judged))

    def _judged(self, found: _Found, becomes: tuple[str | None, str | None]) -> _Judged:
        assert found.waiting is not None  # nothing is planned for a task that does not wait
        return _Judged(found, becomes, self._desk.weigh(found.root, found.waiting, becomes))

    def _planned(self, call: Call, judged: _Judged) -> Planned:
        found, weighed = judged.found, judged.weighed
        if judged.becomes == found.was:
            return Planned(None, STANDS_ALREADY, found.where, weighed.was, weighed.becomes, False, None,
                           None, (), None)
        locked = judged.why is not None
        why = functools.cache(lambda: self._moved(judged) or "")
        turn = self._turns.offer(call.device.id, judged.digest, Offered(
            self._argv(judged, call.rp_id), locked, "task-model",
            moved=lambda: self._moved(judged), done=lambda said: _done(judged),
            failed=lambda said: _failed(why)))
        return Planned(
            turn, None, found.where, weighed.was, weighed.becomes, locked,
            judged.why, None, (),
            self._turns.signing(call.rp_id, _line(judged)) if locked else None)

    def _argv(self, judged: _Judged, rp_id: str | None) -> tuple[str, ...]:
        """The one command that writes it, held to the line as it was shown."""
        found, weighed = judged.found, judged.weighed
        assert found.waiting is not None  # nothing is planned for a task that does not wait
        words = [*self._command, "--json", *_words(judged), "--if-unchanged", found.waiting.digest,
                 "--project", str(found.root)]
        if judged.why is not None:
            words += ["--by", self._turns.signer(rp_id)]
        return (*words, "--sign") if weighed.bigger else tuple(words)

    def _moved(self, judged: _Judged) -> str | None:
        """Why the change is not what was shown any more, or ``None``."""
        try:
            now = self._find(judged.found.stop)
            if now is None:
                return GONE
            if now.fixed is not None:
                return now.fixed
            same = self._judged(now, judged.becomes).digest == judged.digest
        except (InvariantError, OSError):
            return UNREAD
        return None if same else MOVED_ON


def _title(project: Project, joined: Mapping[str, Any]) -> str:
    """What a joined entry goes by: the line has it as done, and where it has it no more
    its own words stand for it."""
    task = project.task(joined["entry"])
    own = titled(joined, {}) if task is None or task.title == NO_TITLE else task.title
    return own or NO_TITLE


def _more(joined: Sequence[object]) -> str | None:
    """How many are done with it, as a sign-off says it."""
    if not joined:
        return None
    return (f"and {'one more task' if len(joined) == 1 else f'{len(joined)} more tasks'}, "
            "done as one:")


def _for_all(joined: Sequence[object]) -> str:
    """That a change is for the others too; nothing for a task alone."""
    if not joined:
        return ""
    return ", for both tasks" if len(joined) == 1 else f", for all {len(joined) + 1} tasks"


def _choice(pick: Pick, means: Mapping[str, str | None]) -> WorkChoice:
    own = pick.value is None
    return WorkChoice(pick.value, f"As the project has it: {pick.says}" if own else pick.says,
                      None if own else means.get(pick.size), pick.now, pick.locked)


def _words(judged: _Judged) -> tuple[str, ...]:
    """The command's own words for the change. Both are named, whatever changes."""
    model, effort = judged.becomes
    return ("queue", "model", str(judged.found.task.id), "--clear" if model is None else model,
            *(("--clear-effort",) if effort is None else ("--effort", effort)))


def _line(judged: _Judged) -> str:
    """What makes the same change at the Mac, where only the user's own line for a
    model, and a route that is signed for, ask for a signature."""
    asks = judged.weighed.always or judged.weighed.route_signed
    return " ".join(["invariant", *map(shlex.quote, _words(judged)), "--project",
                     shlex.quote(judged.found.project.name),
                     *(["--by <your name>"] if asks else [])])


def _done(judged: _Judged) -> Told:
    joined = judged.found.joined
    return Told(f"Changed to {judged.weighed.becomes}{_for_all(joined)}.",
                f"In {judged.found.project.name}, when {'their' if joined else 'its'} turn comes.")


def _failed(why: Callable[[], str]) -> Told:
    """The command's own reason names ids and options, so it is not said here. That
    the line moved on is, as it was found when the change ended."""
    return Told(why())
