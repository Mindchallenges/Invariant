"""A conversation opened by hand from the app (ADR-045 I26D).

Part of the feature ``oracle-sessions``, whose entry ``tasks`` serves its routes. What a new
conversation can be in a project, what of it asks for the passkey, how things stand on the
Mac and what it will be called is asked of :class:`TalkDesk`, which gives facts; the words
are here. It is opened as every change is made, over this feature's own four routes
(``oracle/signedruns``), by ``invariant oracle start-session``.

**Nothing of the first message is an argument of that command.** It reaches it in a private
file, so the audit of a run holds no word of it. The name is one, since every list of the Mac
shows it.
"""

from __future__ import annotations

import functools
import re
import shlex
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, replace
from http import HTTPStatus
from pathlib import Path
from typing import Literal, Protocol

from ..core.errors import InvariantError
from ..core.signing import Signer
from .contract import opening as contract
from .contract.shared import Change, Detail, RunSignature, WorkChoice
from .reads import FROM_SCAN, NO_NAME, OPEN, Project, Reads, spelled
from .routes import Answer, Call, Data, Endpoint, Refused
from .signedruns import Followed, Offered, Run, SignedRuns, Told, Turns


class Choice(Protocol):
    """One model as it is judged (``patterns.rst#domain.value-object``). ``value`` is ``None``
    for the project's own, and ``says`` its name in words there too. ``size`` is how it
    compares with that, and ``locked`` whether picking it asks for the passkey."""

    @property
    def value(self) -> str | None: ...

    @property
    def says(self) -> str: ...

    @property
    def size(self) -> Literal["same", "smaller", "bigger"]: ...

    @property
    def locked(self) -> bool: ...


class Weighed(Protocol):
    """What a conversation on a model would need (``patterns.rst#domain.value-object``).
    ``was`` is what the project's own work with and ``becomes`` what this one would, in words.
    ``bigger`` than the project's own, or ``always`` where the user's signature is asked for
    that model whatever the project has: each asks for the passkey."""

    @property
    def was(self) -> str: ...

    @property
    def becomes(self) -> str: ...

    @property
    def bigger(self) -> bool: ...

    @property
    def always(self) -> bool: ...


class Prepared(Protocol):
    """A conversation as the command would open it now (``patterns.rst#domain.value-object``).

    ``label`` is what its ``name`` was made from, the time where nothing was typed, and
    ``taken`` says that another has that name, so that this one got a number behind it.
    ``others`` are open in the project already, and ``unsaved`` is how many changes its main
    folder has that nobody saved, ``None`` where nobody can tell. ``command`` and ``folder``
    are what runs, and where."""

    @property
    def name(self) -> str: ...

    @property
    def label(self) -> str: ...

    @property
    def taken(self) -> bool: ...

    @property
    def others(self) -> int: ...

    @property
    def unsaved(self) -> int | None: ...

    @property
    def command(self) -> str: ...

    @property
    def folder(self) -> str: ...


class Words(Protocol):
    """The first message where the command will read it: the path, what puts it there right
    before it starts, and what takes it away once it is over (``signedruns.Offered``)."""

    @property
    def path(self) -> Path: ...

    @property
    def before(self) -> Callable[[], None]: ...

    @property
    def after(self) -> Callable[[], None]: ...


class TalkDesk(Protocol):
    """What is asked of a project and of the Mac beside its reads: an Adapter's port
    (``patterns.rst#gof.adapter``) that ``cli/talk_wiring`` fills. ``root`` is the project's
    folder and ``project`` its key. One that cannot be read raises
    :class:`~invariant.core.errors.InvariantError`."""

    def opens(self, root: Path) -> bool:
        """Whether this Mac can open a conversation with the program its agents work in."""

    def models(self, root: Path) -> Sequence[Choice]:
        """What it can run on: the project's own first and there once, then from the
        smallest. One that is never used is not there."""

    def weigh(self, root: Path, model: str | None) -> Weighed:
        """What it would need on that model; ``None`` is as the project has it."""

    def starts(self, root: Path) -> bool:
        """Whether anything on this project's line starts by itself, as it has it set."""

    def private(self, root: Path, text: str) -> tuple[str, ...]:
        """The words that must not go out, as they were typed."""

    def takes(self, words: str) -> bool:
        """Whether an agent takes these words as a message, and not, by how they begin, as a
        command or an option of its program."""

    def prepared(self, project: str, label: str | None, words: str | None,
                 model: str | None) -> Prepared:
        """What the command would open now. Nothing is opened."""

    def found(self, project: str, name: str) -> str | None:
        """The key that opens the conversation of this name, ``None`` while there is none. A
        task's key opens the one it is in now, so one it was in before has none, open or not."""

    def hold(self, words: str) -> Words:
        """A private file for them. Nothing is written yet."""


@dataclass(frozen=True)
class Lent:
    """What the composition root hands this part of the feature
    (``patterns.rst#enterprise.dependency-injection``). ``runs``, ``signers`` and ``sign`` are what
    ``signedruns.Turns`` follows a change with. ``command`` is how ``invariant`` is started,
    before its own arguments. ``root_of`` is the folder of a project's key, ``None`` where it is
    gone. ``fresh`` drops what was read of the machine, called once a run is over. ``most`` is
    the letters of a first message, as the Mac's own command takes them, and ``clock`` the time a
    run's end is measured by."""

    desk: TalkDesk
    runs: SignedRuns
    signers: Callable[[], Sequence[Signer]]
    sign: Callable[[RunSignature, str | None], str | None]
    command: Sequence[str]
    root_of: Callable[[str], Path | None]
    fresh: Callable[[], None]
    most: int
    clock: Callable[[], float]


# -- the words -----------------------------------------------------------------------------

#: The letters a name may have.
MOST_NAME = 60
#: The most ``/conversation/new/plan`` takes: 4000 letters may be long.
CAP = 40 * 1024

SAYS = ("It opens on the Mac, in the project’s main folder. It stands beside the line and is yours: "
        "its agent does nothing before you write to it.")
GONE = "This project is not here any more."
UNREAD = ("{name} cannot be read now, so no conversation can be opened there from here. Look at it on "
          "the Mac.")
NO_CHOICES = ("What a conversation in {name} works with cannot be read now, so none can be opened from "
              "here. Look at it on the Mac.")
ANOTHER_PROGRAM = ("Oracle cannot open a conversation in {name}: its agents work in another program. "
                   "Open one on the Mac.")
NO_LONGER = "What a conversation in {name} works with cannot be read now. Look at it on the Mac."

RUN_ON = "Conversations in {name} run on {own}."
ASKS = "A bigger one spends more of the week’s budget, so it needs your passkey."
#: What one means beside the project's own, by how it compares with it.
MEANS: Mapping[str, str] = {
    "smaller": "Smaller and faster.", "bigger": "Bigger. It spends more of the week’s budget."}

PRIVATE_WORDS = (
    "There is something private in these words, such as an address or a key. A first message can be "
    "read in the Mac’s list of programs, so these cannot be one. Take out what is marked, or write "
    "them once the conversation is open.")
PRIVATE_NAME = ("There is something private in the name, such as an address or a key, and every list on "
                "the Mac shows it. Take out what is marked.")
NO_TEXT = "There is a character in these words that cannot be sent. Type them again without it."
TOO_LONG = ("This message is too long: {most} letters is the most. Shorten it, or write the rest once the "
            "conversation is open.")
NAME_TOO_LONG = f"This name is too long: {MOST_NAME} letters is the most. Shorten it."
A_COMMAND = "The agent would take the beginning of this message for a command. Begin with a word."
NO_LETTER = "The name needs a letter from a to z or a digit."
UNSAYABLE = ("This name reads like a command or an id, so no list here could show it. Take other "
             "words.")
CHOICE_GONE = "What was picked cannot be picked any more. Look at the choices again."

NAMED = "It will go by {name}."
NUMBERED = "{first} is taken, so it will go by {name}."

NAME_TAKEN = ("Another conversation took that name. Nothing was opened. Look at the new one first.")
MOVED = "Something changed since this was shown. Nothing was opened. Look again first."
FAILED = "The conversation did not open. Try again, or open one on the Mac."
OPEN_ALL_THE_SAME = ("A conversation of that name is open on the Mac. Look under “Leftovers” before you "
                     "open another one.")
UNKNOWN = ("It is not known here any more whether the conversation opened. Look under “Leftovers” before "
           "you open another one.")
UNBEGUN = "What was shown is not known here any more. Nothing was opened. Try again."
OPENING = "Opening it on the Mac."

#: For how long one that was opened is looked for before it is said that it cannot be seen.
LOOKED_FOR_SECONDS = 60.0

#: Why the passkey is asked for. The first that holds is said.
REASONS: tuple[tuple[Callable[[Weighed], bool], str], ...] = (
    (lambda one: one.bigger, "It is bigger than the project’s own, so it needs your passkey."),
    (lambda one: one.always, "This model always needs your passkey."),
)


@dataclass(frozen=True)
class _Beside:
    """What an open conversation does to the project's line while that stands so
    (``patterns.rst#domain.value-object``). ``holds`` is asked of the project, whether anything
    there starts by itself, and how many conversations are open there already. None of what is
    said promises that a task starts: the line may be paused."""

    holds: Callable[[Project, bool, int], bool]
    says: str


#: The first that holds is said. Parallel tracks come before a line that starts nothing: they
#: start what they were switched on for, whatever that line is set to.
BESIDE: tuple[_Beside, ...] = (
    _Beside(lambda project, starts, others: project.unread is not None,
            "What the line there does meanwhile cannot be told now."),
    _Beside(lambda project, starts, others: project.beside,
            ("Parallel tracks are switched on there. Once its agent has changed a file, a task that "
             "needs that file waits, and so does one whose files are not known.")),
    _Beside(lambda project, starts, others: not starts,
            "Nothing on the line there starts by itself, so yours holds up nothing."),
    _Beside(lambda project, starts, others: _under_way(project) == 1,
            ("Yours holds up neither the task under way nor those that follow right behind it. Once "
             "none is under way, the line there starts nothing new while yours is open, unless work "
             "done in it has landed.")),
    _Beside(lambda project, starts, others: _under_way(project) > 1,
            ("Yours holds up neither the tasks under way nor those that follow right behind them. Once "
             "none is under way, the line there starts nothing new while yours is open, unless work "
             "done in it has landed.")),
    _Beside(lambda project, starts, others: others > 0,
            ("While yours is open, the line there starts nothing new, unless work done in it or in "
             "another open one has landed.")),
    _Beside(lambda project, starts, others: True,
            ("While yours is open, the line there starts nothing new, unless work done in it has "
             "landed.")),
)


@dataclass(frozen=True)
class _Stand:
    """How a conversation that was opened stands (``patterns.rst#domain.value-object``).
    ``holds`` is asked whether it is there, whether it may still come, and whether it was seen."""

    holds: Callable[[bool, bool, bool], bool]
    says: str
    more: str | None = None
    waits: bool = False


#: The first that holds is said. The last stands also for one that was closed since.
STANDS: tuple[_Stand, ...] = (
    _Stand(lambda there, soon, seen: there, "{name} is open on the Mac."),
    _Stand(lambda there, soon, seen: soon, "{name} opens on the Mac now.",
           "As soon as it is there you can open it from here.", waits=True),
    _Stand(lambda there, soon, seen: not seen,
           "{name} was opened, and cannot be seen from here. Look at it on the Mac: it may wait there "
           "for a login, or for your word that it may work in that folder."),
    _Stand(lambda there, soon, seen: True,
           "{name} was opened, and cannot be seen from here. Look at it on the Mac."),
)


# -- one as it is judged -------------------------------------------------------------------


@dataclass(frozen=True)
class _Judged:
    """A new conversation as it is judged now (``patterns.rst#domain.value-object``).
    ``refused`` says why it cannot be opened, with the words that caused it as ``marks``; else
    ``prepared`` is what the command would open. ``words`` is its first message without the
    space around it, ``None`` where there is none."""

    project: Project
    asked: contract.Opening
    words: str | None
    weighed: Weighed
    prepared: Prepared | None = None
    checked: tuple[str, ...] = ()
    refused: str | None = None
    marks: tuple[str, ...] = ()

    @property
    def digest(self) -> str:
        """What a turn is a seal of. Its name in front keeps it from being another kind of
        plan's."""
        one = self.weighed
        return repr(("conversation", self.project.key, self.prepared and self.prepared.name,
                     self.words, self.asked.model, one.was, one.becomes, one.bigger, one.always))

    @property
    def why(self) -> str | None:
        """Why it asks for the passkey, ``None`` where it does not."""
        return next((says for holds, says in REASONS if holds(self.weighed)), None)


@dataclass(frozen=True)
class _Opens(Offered):
    """An :class:`Offered` that knows which conversation it opens, and in which project."""

    project: str = ""
    name: str = ""


class OpeningTalks:
    """The routes below ``/conversation/new``: what a new conversation can be, its plan, and
    how it ended.

    ``read`` are the machine's reads as they are now.
    """

    def __init__(self, read: Callable[[], Reads], lent: Lent) -> None:
        self._read = read
        self._lent = lent
        self._desk = lent.desk
        #: The runs whose conversation was there: one that is there no more was closed since.
        self._seen: set[str] = set()
        self._turns = Turns(lent.runs, lent.signers, lent.sign, Followed(
            contract.POST_OPEN, contract.GET_OPENED, contract.POST_SIGN, contract.POST_DECLINE,
            answer=self._opened, gone=UNKNOWN, works=OPENING,
            unbegun=UNBEGUN))

    def endpoints(self) -> tuple[Endpoint, ...]:
        """None of them packs: each holds what the user wrote, or a turn."""
        return (Endpoint(contract.GET_NEW, self._show),
                Endpoint(contract.POST_PLAN, self._plan, cap=CAP), *self._turns.endpoints())

    # -- what a new one can be -------------------------------------------------------------

    def _show(self, call: Call) -> Answer:
        found = self._there(call.query.get("project", ""))
        if isinstance(found, Refused):
            return found
        project, root = found
        why, choices = self._choices(project, root)
        says = why.format(name=project.name) if why is not None else None
        return Data(contract.NewTalk(
            says or SAYS, project.key, project.name, project.tint, says,
            _above(project, choices) if says is None else "",
            tuple(map(_choice, choices)), self._lent.most, MOST_NAME))

    def _there(self, key: str) -> tuple[Project, Path] | Refused:
        """The project with this key and its folder."""
        project, root = self._read().project(key), self._lent.root_of(key)
        return (Refused(HTTPStatus.NOT_FOUND, GONE) if project is None or root is None
                else (project, root))

    def _choices(self, project: Project, root: Path) -> tuple[str | None, Sequence[Choice]]:
        """Why none can be opened there from here, or ``None`` with what it can run on. A line
        that cannot be read is no reason: a conversation may be what puts it right."""
        if project.unread == FROM_SCAN:
            return UNREAD, ()
        try:
            return (None, self._desk.models(root)) if self._desk.opens(root) else (
                ANOTHER_PROGRAM, ())
        except (InvariantError, OSError):
            return NO_CHOICES, ()

    # -- the plan ----------------------------------------------------------------------------

    def _plan(self, call: Call) -> Answer:
        judged = self._judge(call.request)
        if isinstance(judged, Refused):
            return judged
        where, weighed, prepared = f"In {judged.project.name}", judged.weighed, judged.prepared
        if judged.refused is not None or prepared is None:
            return Data(contract.OpeningPlan(
                None, judged.refused, where, weighed.was, None, False, None, None, (), None,
                name=None, checked=(), marks=judged.marks, technical=()))
        locked = judged.why is not None
        return Data(contract.OpeningPlan(
            self._offer(call, judged, prepared), None, where, weighed.was, weighed.becomes, locked,
            judged.why, None, (),
            self._turns.signing(call.rp_id, _line(judged, prepared)) if locked else None,
            name=_said(prepared.name), checked=judged.checked, marks=(),
            technical=(Detail("Command", prepared.command), Detail("Folder", prepared.folder))))

    def _judge(self, asked: contract.Opening, label: str | None = None) -> _Judged | Refused:
        """The conversation as it is wanted, over the project and the Mac as they are now.
        ``label`` is what its name was made from when it was shown, so that the time of one
        nobody named is not taken again."""
        found = self._there(asked.project)
        if isinstance(found, Refused):
            return found
        project, root = found
        words, typed = (asked.words or "").strip() or None, _label(asked.name)
        try:
            why, choices = self._choices(project, root)
            if why is not None:
                says = why if why == ANOTHER_PROGRAM else NO_LONGER
                return Refused(HTTPStatus.CONFLICT, says.format(name=project.name))
            refused, marks = self._refusal(root, asked, choices)
            weighed = self._desk.weigh(root, asked.model if refused is None else None)
            judged = _Judged(project, asked, words, weighed, refused=refused, marks=marks)
            if refused is not None:
                return judged
            prepared = self._desk.prepared(project.key, label or typed, words, asked.model)
            if typed is not None and spelled(prepared.name) is None:
                return replace(judged, refused=UNSAYABLE)
            starts = project.unread is None and self._desk.starts(root)
        except (InvariantError, OSError):
            return Refused(HTTPStatus.CONFLICT, NO_LONGER.format(name=project.name))
        return replace(judged, prepared=prepared, checked=(
            _name_says(prepared), _others_say(project, prepared.others),
            next(one.says for one in BESIDE if one.holds(project, starts, prepared.others)),
            _folder_says(prepared.unsaved)))

    def _refusal(self, root: Path, asked: contract.Opening, choices: Sequence[Choice]
                 ) -> tuple[str | None, tuple[str, ...]]:
        """Why it cannot be opened, and the words that caused it. What is private is looked for
        first and in any words: the app keeps in its tab what came back with no mark."""
        words, name = asked.words or "", asked.name or ""
        in_words, in_name = (self._desk.private(root, text) if text else ()
                             for text in (words, name))
        if in_words or in_name:
            return (PRIVATE_WORDS if in_words else PRIVATE_NAME,
                    tuple(dict.fromkeys((*in_words, *in_name))))
        message, most = words.strip(), self._lent.most
        picked = [one.value for one in choices if one.value is not None]
        found = (
            (NO_TEXT, not (_is_text(words) and _is_text(name))),
            (TOO_LONG.format(most=most), len(message) > most),
            (A_COMMAND, bool(message) and not self._desk.takes(message)),
            (NAME_TOO_LONG, len(name.strip()) > MOST_NAME),
            (NO_LETTER, bool(name.strip()) and not _LETTER.search(name.lower())),
            (CHOICE_GONE, asked.model is not None and asked.model not in picked),
        )
        return next((why for why, holds in found if holds), None), ()

    # -- the change ----------------------------------------------------------------------------

    def _offer(self, call: Call, judged: _Judged, prepared: Prepared) -> str:
        """The turn that opens it. Its first message is in the file alone."""
        held = self._desk.hold(judged.words) if judged.words is not None else None
        model, locked = judged.asked.model, judged.why is not None
        argv = (*self._lent.command, "--json", "oracle", "start-session", judged.project.key,
                "--name", prepared.label, "--if-named", prepared.name,
                *(("--prompt-file", str(held.path)) if held is not None else ()),
                *(("--model", model) if model is not None else ()),
                *(("--sign", "--by", self._turns.signer(call.rp_id)) if locked else ()))

        def before() -> None:
            if held is not None:
                held.before()

        def after() -> None:
            if held is not None:
                held.after()
            self._lent.fresh()

        failed: Callable[[bool], str] = functools.cache(
            lambda untouched: self._failed(judged, prepared, untouched))
        return self._turns.offer(call.device.id, judged.digest, _Opens(
            argv, locked, "conversation", moved=lambda: self._moved(judged, prepared),
            done=lambda said: Told(""),  # ``_opened`` says it, by how it stands then
            failed=lambda said: Told(failed("refused" in said)), before=before, after=after,
            row=judged.project.key, project=judged.project.key, name=prepared.name))

    def _moved(self, judged: _Judged, prepared: Prepared) -> str | None:
        """Why it is not what was shown any more, or ``None``. What stands beside it may have
        changed: that was no condition."""
        now = self._judge(judged.asked, prepared.label)
        if isinstance(now, Refused):
            return now.sentence
        if now.refused is not None or now.prepared is None:
            return now.refused
        if now.digest == judged.digest:
            return None
        (first, was), (still, number) = _numbered(prepared), _numbered(now.prepared)
        return NAME_TAKEN if first == still and number > was else MOVED

    def _failed(self, judged: _Judged, prepared: Prepared, untouched: bool) -> str:
        """Why it did not open, by what is so now: the command's own reason has ids and options
        in it. ``untouched`` is that the command itself said it opened nothing. Without that it
        may have opened one before it failed, so a name that is taken is likely its own."""
        if not untouched and self._found(judged.project.key, prepared.name) is not None:
            return OPEN_ALL_THE_SAME
        why = self._moved(judged, prepared)
        if why == NAME_TAKEN and not untouched:
            return OPEN_ALL_THE_SAME
        return why or FAILED

    def _found(self, project: str, name: str) -> str | None:
        """The key of the open conversation of this name; ``None`` also where nobody can look."""
        try:
            return self._desk.found(project, name)
        except (InvariantError, OSError):
            return None

    def _opened(self, change: Change, run: Run) -> contract.Opened:
        """How it stands, and once it was opened which conversation it is."""
        if not run.said.get("written"):
            return contract.Opened(change, None, False)
        name = str(run.said.get("name") or run.about.name)
        key = self._found(run.about.project, name)
        if key is not None:
            self._seen.add(run.id)
        seen = run.id in self._seen
        soon = not seen and (
            self._lent.clock() - (run.ended or 0.0) < LOOKED_FOR_SECONDS)
        stand = next(one for one in STANDS if one.holds(key is not None, soon, seen))
        return contract.Opened(
            replace(change, says=stand.says.format(name=_quoted(_said(name))), holds=stand.more),
            key, stand.waits)


# -- how it is said --------------------------------------------------------------------------

#: What a name needs, by the rule its maker has (``domains/session``).
_LETTER = re.compile(r"[a-z0-9]")


def _label(name: str | None) -> str | None:
    """What a name is made from, ``None`` where nothing was typed. A dash in front would be an
    option of the command, and is in no name."""
    return (name or "").strip().lstrip("- \t") or None


def _said(name: str) -> str:
    """What every list calls it."""
    return spelled(name) or NO_NAME


def _quoted(said: str) -> str:
    return f"“{said}”"


def _numbered(prepared: Prepared) -> tuple[str, int]:
    """Its name without the number it got because others have it, and that number."""
    if not prepared.taken:
        return prepared.name, 1
    first, _, number = prepared.name.rpartition("-")
    return first, int(number)


def _above(project: Project, choices: Sequence[Choice]) -> str:
    """What stands above the list of models."""
    says = RUN_ON.format(name=project.name, own=choices[0].says)
    return f"{says} {ASKS}" if any(one.size == "bigger" for one in choices) else says


def _choice(one: Choice) -> WorkChoice:
    own = one.value is None
    return WorkChoice(one.value, f"As the project has it: {one.says}" if own else one.says,
                      None if own else MEANS.get(one.size), own, one.locked)


def _name_says(prepared: Prepared) -> str:
    name = _quoted(_said(prepared.name))
    return (NUMBERED.format(first=_quoted(_said(_numbered(prepared)[0])), name=name)
            if prepared.taken else NAMED.format(name=name))


def _others_say(project: Project, others: int) -> str:
    if others == 0:
        return f"The Mac knows of no other open conversation in {project.name}."
    return (f"One conversation is already open in {project.name}." if others == 1
            else f"{others} conversations are already open in {project.name}.")


def _folder_says(unsaved: int | None) -> str:
    if unsaved is None:
        return "It cannot be told whether the main folder has unsaved changes."
    return (f"The main folder has {unsaved or 'no'} unsaved change{'s' if unsaved != 1 else ''}.")


def _under_way(project: Project) -> int:
    """The tasks whose end hands over to the next one: those the line follows, and those
    somebody began by hand, as long as their conversation is open: the line waits for no other."""
    followed = {start.session for start in project.starts}
    return len(project.starts) + sum(one.id not in followed and one.window == OPEN
                                     for one in project.sessions)


def _is_text(words: str) -> bool:
    """Whether a file and an argument can hold them: no NUL, and no half of a letter, which a
    browser may send where one was cut."""
    try:
        words.encode("utf-8")
    except UnicodeEncodeError:
        return False
    return "\0" not in words


def _line(judged: _Judged, prepared: Prepared) -> str:
    """What opens the same conversation at the Mac, where nobody is asked."""
    model = judged.asked.model
    return " ".join(["invariant oracle start-session", shlex.quote(judged.project.name),
                     "--name", shlex.quote(prepared.label),
                     *(["--prompt-file <file with your message>"] if judged.words else []),
                     *(["--model", shlex.quote(model)] if model is not None else [])])
