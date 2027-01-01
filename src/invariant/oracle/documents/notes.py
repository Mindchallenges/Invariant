"""The routes of the user's notes on a page (ADR-045 I24B): how each stands, what becomes of a
new one, and one that goes to an agent instead.

:data:`STATES` says how a note stands: the first row that holds, over the note, its project's
line and its item, which are read when somebody asks and never kept. :data:`COURSES` says what
becomes of a new one, over the project's settings. A row is one state or one course, so another
is another row. Who starts a task is asked of the task, as ``oracle/chain.decide`` has it: what
the backlog put on the line starts by a setting of its own.

A note for an agent is one message by ADR-029, bound to what is read of its conversation in the
same moment. Which page it was sent from stands in the memory alone, by the sending's id.

:class:`NotePages` is the routes of one subject and names no pattern.
"""

from __future__ import annotations

import re
import threading
from collections import OrderedDict
from collections.abc import Callable, Container, Iterable, Mapping, Sequence
from dataclasses import dataclass, replace
from http import HTTPStatus
from pathlib import Path
from typing import TYPE_CHECKING, Any, Literal

from ...core.errors import InvariantError
from ..contract import documents as contract
from ..contract.core import Route
from ..contract.shared import Action, Card, Opens
from ..exchange import log_failure
from ..reads import (
    CLOSED,
    DELIVERED,
    FAILED,
    QUEUED,
    STARTED,
    Item,
    Project,
    Reads,
    Session,
    Task,
    Usage,
    stop_key,
)
from ..routes import Answer, Call, Data, Refused
from ..talk import KIND_MESSAGE, SessionTalk, Talker
from ..talkreads import Window, WindowRead, bind, find, read
from . import said
from .kept import Gone
from .notebook import BeingSorted, HasItem, KeptNote, Notebook
from .pages import Page
from .reading import Reading

if TYPE_CHECKING:
    from .routes import Registered

#: The most bytes of a body with a note.
NOTE_CAP = 16 << 10
#: How many sendings are remembered with the page they came from.
_TOLD_MOST = 64
#: The name the app makes for a note as its sheet opens.
_ONCE = re.compile(r"[A-Za-z0-9_-]{1,64}")
#: What a page is called where its own title has private text.
UNNAMED = "This page"


@dataclass(frozen=True)
class Course:
    """What becomes of a note in a project, by its settings
    (``patterns.rst#domain.value-object``): whether it has a ``backlog``, whether that is put
    ``on_the_line``, whether what is put there ``starts`` by itself, and whether what comes from
    the backlog does (``items_start``)."""

    backlog: bool
    on_the_line: bool
    starts: bool
    items_start: bool


@dataclass(frozen=True)
class Lent:
    """What the notes and the tasks behind a page are given of the host
    (``patterns.rst#domain.value-object``).

    ``reads`` is the machine as every feature reads it, ``document`` the scan made anew, as a
    sending needs it, ``talk`` and ``talker`` the way into a conversation. ``course`` answers for
    a project's folder, ``None`` where its settings cannot be read, and ``private`` the words of
    a text that must not be kept.
    """

    reads: Callable[[], Reads]
    document: Callable[[], Mapping[str, Any]]
    talk: SessionTalk
    talker: Talker
    course: Callable[[Path], Course | None]
    private: Callable[[Path, str], tuple[str, ...]]


# -- how a note stands ----------------------------------------------------------------------


@dataclass(frozen=True)
class _Moment:
    """A project as a note of it is read: ``machine`` is its line and its backlog, ``None``
    where they cannot be read, and ``course`` its settings."""

    named: Registered
    machine: Project | None
    usage: Usage
    course: Course | None


@dataclass(frozen=True)
class _Case:
    """A note with the task that sorts it, the item it became and that item's task."""

    note: KeptNote
    at: _Moment
    sorting: Task | None
    item: Item | None
    task: Task | None

    @property
    def line(self) -> Project:
        """The project, in the rows that hold only where it was read."""
        assert self.at.machine is not None
        return self.at.machine


_CHANGE: tuple[Literal["change", "take_back"], ...] = ("change", "take_back")
_TRY: tuple[Literal["change", "try", "take_back"], ...] = ("change", "try", "take_back")


@dataclass(frozen=True)
class _State:
    """One way a note can stand: when it holds, what it says, what can be done with the note,
    which task its sentence speaks of, whether nothing more comes of it by itself, and what the
    first line of the page says of so many such notes, where they ask something of the user."""

    holds: Callable[[_Case], bool]
    says: Callable[[_Case], str]
    may: tuple[Literal["change", "take_back", "try"], ...] = ()
    tone: Literal["plain", "warn"] = "plain"
    opens: Callable[[_Case], Task | None] = lambda case: None
    over: bool = False
    asks: Callable[[int], str] | None = None


def _word(says: str) -> Callable[[_Case], str]:
    return lambda case: says


def _sorts(case: _Case) -> Task | None:
    return case.sorting


def _its(case: _Case) -> Task | None:
    return case.task


def _stopped(why: str) -> Callable[[_Case], bool]:
    return lambda case: case.note.stopped == why and case.sorting is None


def _is(task: Callable[[_Case], Task | None], state: str) -> Callable[[_Case], bool]:
    return lambda case: (one := task(case)) is not None and one.state == state


def _waits(more: Callable[[_Case, Task], bool]) -> Callable[[_Case], bool]:
    """A row of a note whose sorting stands on the line and has not begun."""
    return lambda case: case.sorting is not None and case.sorting.state == QUEUED and more(
        case, case.sorting)


def _calls(case: _Case) -> bool:
    """Whether the task that sorts it cannot go on without the user."""
    if case.sorting is None or case.sorting.state != STARTED:
        return False
    session, start = case.line.session_of(case.sorting), case.line.start_of(case.sorting.id)
    lost = start.lost if start is not None else None
    return bool(session is not None and session.calls) or (lost is not None and not lost.due)


def _by_hand(case: _Case, task: Task) -> bool:
    """Whether it starts only when the user starts it."""
    course = case.at.course
    return task.offered or (course is not None and not (
        course.items_start if task.mirrored else course.starts))


def _is_passed(case: _Case, task: Task) -> bool:
    """Whether the line goes past it to one behind: a suggestion, and what the backlog put there
    where that starts only by hand. One of the user's own never is, whoever starts it."""
    course = case.at.course
    return task.aside or (task.mirrored and (
        task.offered if course is None else not course.items_start))


def _held(case: _Case, task: Task) -> bool:
    """Whether something else than a task keeps the line from starting the next one."""
    idle, usage = case.line.idle, case.at.usage
    return bool(usage.hold or usage.loosened or usage.short or case.line.holding or (idle is not None and (
        idle.window or idle.limit or idle.stopped or (idle.failed and not case.line.starts))))


def _before(case: _Case, task: Task) -> int:
    """How many tasks stand before ``task`` that the line does not go past."""
    tasks = case.line.tasks[:case.line.tasks.index(task)]
    return sum(one.state == QUEUED and not _is_passed(case, one) for one in tasks)


def _place(case: _Case) -> str:
    before = _before(case, case.task)  # type: ignore[arg-type]
    return "In the backlog, and on the line. " + (
        said.before(before, "it") if before else "It stands first on the line.")


WAITS = "Waits to be sorted."

#: The first that holds is said: what became of the sorting, then of the item.
STATES: tuple[_State, ...] = (
    _State(lambda c: not c.note.sorted and c.note.asked is None and c.note.held is not None,
           _word("Kept. The line cannot be written just now; it is tried again by itself."),
           _CHANGE, "warn"),
    _State(lambda c: not c.note.sorted and c.note.asked is None,
           _word("Kept. It goes to an agent to be sorted."), _CHANGE),
    _State(_stopped("failed"), _word("Not sorted yet: the task for it did not finish."), _TRY,
           "warn", asks=said.not_yet),
    _State(_stopped("twice"), _word("Not sorted yet: two tasks ended without it."), _TRY, "warn",
           asks=said.not_yet),
    _State(_stopped("off"), _word("Not sorted: you took that task off the line."), _TRY),
    _State(lambda c: c.note.nothing is not None,
           lambda c: f"No item came of it. The agent says: “{c.note.nothing}”", _CHANGE, over=True),
    _State(_calls, _word("The task that sorts it needs you."), (), "warn", _sorts,
           asks=said.needs_you),
    _State(_is(_sorts, STARTED), _word("An agent is sorting it now."), (), opens=_sorts),
    _State(_waits(lambda c, task: c.line.paused and _by_hand(c, task)),
           lambda c: f"{WAITS[:-1]}, once you resume the line and start “{c.sorting.title}” there.",  # type: ignore[union-attr]
           _CHANGE, opens=_sorts),
    _State(_waits(lambda c, task: c.line.paused),
           _word(f"{WAITS} The line is paused, so that waits until you resume it."), _CHANGE,
           opens=_sorts),
    _State(_waits(_by_hand),
           lambda c: f"{WAITS[:-1]}, once you start “{c.sorting.title}” on the line.",  # type: ignore[union-attr]
           _CHANGE, opens=_sorts),
    _State(_waits(_held),
           _word(f"{WAITS} Nothing starts on the line now; the line says why."), _CHANGE,
           opens=_sorts),
    # Somebody had it wait for something: when that is over, nobody can say.
    _State(_waits(lambda c, task: bool(task.waits or task.loop)),
           _word(f"{WAITS} The line says why."), _CHANGE, opens=_sorts),
    _State(_waits(lambda c, task: _before(c, task) > 0),
           lambda c: f"{WAITS} {said.before(_before(c, c.sorting), 'that')}",  # type: ignore[arg-type]
           _CHANGE, opens=_sorts),
    # What is added while a batch runs waits for its end, also while its last tasks finish.
    _State(_waits(lambda c, task: c.line.beside or len(c.line.starts) > 1),
           _word(f"{WAITS} Its turn comes at the latest when the parallel tracks are done."), _CHANGE,
           opens=_sorts),
    _State(_waits(lambda c, task: bool(c.line.starts)),
           _word(f"{WAITS} That comes next, when the task under way is done."), _CHANGE,
           opens=_sorts),
    _State(_waits(lambda c, task: True), _word(f"{WAITS} That starts by itself soon."), _CHANGE,
           opens=_sorts),
    _State(lambda c: c.note.item is None, _word(WAITS), _CHANGE),
    _State(lambda c: c.item is not None and c.item.stands == DELIVERED,
           _word("The work has landed."), over=True),
    _State(lambda c: c.item is not None and c.item.stands == CLOSED, _word("It was dropped."),
           over=True),
    _State(_is(_its, STARTED), _word("Being worked on."), opens=_its),
    _State(_is(_its, FAILED), _word("In the backlog. A task for it did not finish."), opens=_its),
    _State(lambda c: c.task is not None and _by_hand(c, c.task),
           _word("In the backlog, and on the line. It starts when you start it."), opens=_its),
    _State(lambda c: c.task is not None, _place, opens=_its),
    _State(lambda c: c.item is not None, _word("In the backlog, not on the line.")),
    _State(lambda c: True, _word("In the backlog.")),
)


def _sorting_of(note: KeptNote, project: Project | None) -> Task | None:
    """The task that sorts the note. One that was stopped has one too where the user started
    that task anew on the line, or another note's is there."""
    if project is None:
        return None
    if note.stopped is None:
        return project.task(note.asked)
    return next((task for task in project.tasks if task.sorts_notes
                 and task.state in (QUEUED, STARTED)), None)


def _task_of(item: str, project: Project) -> Task | None:
    """The task of an item: under way, else on the line, else the last one if that failed."""
    its = [task for task in project.tasks
           if task.id is not None and item in (task.ref, task.serves)]
    for state in (STARTED, QUEUED):
        for task in its:
            if task.state == state:
                return task
    return its[-1] if its and its[-1].state == FAILED and not its[-1].retried else None


def _case(note: KeptNote, at: _Moment) -> _Case:
    if note.item is None or at.machine is None:
        return _Case(note, at, _sorting_of(note, at.machine), None, None)
    return _Case(note, at, None, at.machine.items.get(note.item), _task_of(note.item, at.machine))


def _on_line(project: str, task: Task | None) -> Opens | None:
    """What shows ``task`` on its line: a page of the Library has no sheet for a stop."""
    if task is None or task.id is None:
        return None
    return Opens("screen", "project", {"project": project, "stop": stop_key(project, task.id)})


def _where(place: str | None, heading: str, page: Page | None) -> str | None:
    """Where a note stands now: at its place, else under its heading, else nowhere."""
    if page is None or place in page.places:
        return place if page is not None else None
    title = page.title if heading == UNNAMED else heading
    found = next((entry for entry in page.contents if entry.title == title), None)
    if found is None or found.place is not None:
        return found.place if found is not None else None
    # The page's own title is listed without a place, and its section may have one.
    return next((name for name, block in page.places.items() if block == found.block), None)


def _state(case: _Case) -> _State:
    return next(state for state in STATES if state.holds(case))


def _asked(notes: Iterable[KeptNote], at: _Moment) -> str:
    """The first line of a page with these notes: what they ask of the user, or that nothing
    is asked."""
    asking = [state.asks for state in (_state(_case(note, at)) for note in notes) if state.asks]
    return asking[0](asking.count(asking[0])) if asking else said.PAGE_ASKED


def _shown(note: KeptNote, at: _Moment, page: Page | None) -> contract.Note:
    case = _case(note, at)
    state = _state(case)
    left_out = f" {said.LEFT_OUT}" if note.left_out and not note.sorted else ""
    title = (case.item.title if case.item is not None
             else case.task.title if case.task is not None else None)
    return contract.Note(
        note.id, _where(note.place, note.heading, page), note.heading, note.quote, note.words,
        note.at, (said.covers(title) if note.covered else "") + state.says(case) + left_out,
        state.tone,
        state.may, _on_line(at.named.key, state.opens(case)),
        contract.NoteItem(note.item, title) if note.item is not None and title is not None
        else None, not state.over)


def _order(note: contract.Note) -> tuple[int, float]:
    """What may want something of the user, what is open, what is over; the newest first."""
    wants = note.tone != "plain" or "try" in note.may
    return 0 if wants else 1 if note.open else 2, -note.at


# -- what becomes of a new one --------------------------------------------------------------

_BY_RANK = " and gives it a place on the line by how important it is."
#: What follows "An agent sorts it first" where the sorting starts only by hand.
_ONCE_STARTED = ", once you start that on the line"

#: How that ends in a project, by what becomes of the item: the first that holds.
COURSES: tuple[tuple[Callable[[Course], bool], str], ...] = (
    (lambda c: not c.on_the_line and c.items_start,
     ". It starts by itself once nothing is left to start on the line."),
    (lambda c: not c.on_the_line, ". It goes on the line when you put it there."),
    (lambda c: not c.items_start, f"{_BY_RANK} It starts when you start it."),
    (lambda c: True, _BY_RANK),
)
PAUSED = " The line is paused, so this waits until you resume it."


def _becomes(at: _Moment) -> str:
    """What becomes of a note in a project that has a backlog, or whose settings nobody can
    read: then no more is said than is so everywhere."""
    course = at.course
    if course is None:
        return f"{said.becomes(at.named.name)}."
    ends = next(says for holds, says in COURSES if holds(course))
    if not course.starts:                       # a comma before what goes on: ", and gives it"
        ends = f"{_ONCE_STARTED}{',' if ends.startswith(' ') else ''}{ends}"
    waits = course.starts and at.machine is not None and at.machine.paused
    return f"{said.becomes(at.named.name)}{ends}{PAUSED if waits else ''}"


# -- the routes -----------------------------------------------------------------------------


@dataclass(frozen=True)
class _Told:
    """A message that was sent from a page: from where, by which device and to whom."""

    once: str
    device: str
    row: str
    project: str
    page: str
    place: str | None
    heading: str


class _NotKept(Exception):
    """An answer that is a refusal, from wherever it is found out."""

    def __init__(self, status: int, sentence: str) -> None:
        super().__init__(sentence)
        self.refused = Refused(status, sentence)


class NotePages:
    """The user's notes for the app.

    ``registered`` gives the projects and ``landed`` the landed documents of one, ``None``
    where there are none to read. ``changing`` answers which tasks under way change a page.
    """

    def __init__(self, book: Notebook, lent: Lent, registered: Callable[[], Iterable[Registered]],
                 landed: Callable[[str], tuple[Registered, Reading] | None],
                 changing: Callable[[Registered, str], frozenset[str]]) -> None:
        self._book = book
        self._lent = lent
        self._registered = registered
        self._landed = landed
        self._changing = changing
        #: One message at a time, so a second tap finds the first.
        self._telling = threading.Lock()
        self._told: OrderedDict[str, _Told] = OrderedDict()

    def endpoints(self) -> tuple[tuple[Route, Callable[[Call], Answer]], ...]:
        return ((contract.GET_NOTES, self._show), (contract.POST_NOTE, self._keep),
                (contract.POST_NOTE_CHANGE, self._change), (contract.POST_NOTE_TELL, self._tell),
                (contract.POST_NOTE_UNTELL, self._untell))

    # -- what is read --------------------------------------------------------------------

    def _named(self, key: str | None) -> Registered | None:
        return next((one for one in self._registered() if one.key == key), None)

    def _moment(self, named: Registered) -> _Moment:
        """The project now. A note is shown all the same where the machine cannot be read."""
        machine, usage = None, Usage(None, None)
        try:
            reads = self._lent.reads()
            machine, usage = reads.project(named.key), reads.usage
        except (InvariantError, OSError) as exc:
            log_failure(exc)
        if machine is not None and machine.unread is not None:
            machine = None
        return _Moment(named, machine, usage, self._lent.course(named.root))

    def _page(self, project: str, name: str) -> Page | None:
        """The landed page, ``None`` where these documents have it not, or no more."""
        landed = self._landed(project)
        return landed[1].edition.page(name) if landed is not None and name in landed[1].leaves \
            else None

    def first_line(self, named: Registered, name: str) -> str:
        """What the page ``name`` says first. It is there all the same where the notes cannot be
        read: their own part says so."""
        try:
            kept = self._kept_on(named, name)
        except (InvariantError, OSError):
            return said.PAGE_ASKED
        return _asked(kept, self._moment(named)) if kept else said.PAGE_ASKED

    def _kept_on(self, named: Registered, name: str) -> list[KeptNote]:
        return [note for note in self._book.of(named.key) if note.page == name]

    def _show(self, call: Call) -> Answer:
        named, name = self._named(call.query.get("project")), call.query.get("page", "")
        if named is None:
            return Refused(HTTPStatus.NOT_FOUND, said.NOT_REGISTERED)
        page = self._page(named.key, name)
        if page is None:
            return Refused(HTTPStatus.NOT_FOUND, said.NO_PAGE)
        try:
            kept = self._kept_on(named, name)
        except (InvariantError, OSError) as exc:
            log_failure(exc)
            return Refused(HTTPStatus.SERVICE_UNAVAILABLE, said.NOTES_UNREAD)
        at = self._moment(named)
        agents, why_no_agent = self._agents(at, name)
        why_not = None
        if at.course is not None and not at.course.backlog:
            why_not = said.no_backlog(named.name)
            if not agents and why_no_agent is None:
                why_not = f"{why_not} {said.AGENT_INSTEAD}"
        return Data(contract.Notes(
            _asked(kept, at), _becomes(at) if why_not is None else None, why_not, contract.WORDS_MOST,
            contract.QUOTE_MOST, tuple(sorted((_shown(note, at, page) for note in kept),
                                              key=_order)),
            agents, why_no_agent, self._sendings(call.device.id, named.key, name, page)))

    # -- keeping and changing ------------------------------------------------------------

    def _private(self, named: Registered, text: str) -> tuple[str, ...]:
        """What of ``text`` must not be kept. Where nobody can tell, nothing is."""
        try:
            return self._lent.private(named.root, text) if text else ()
        except (InvariantError, OSError, ValueError) as exc:
            log_failure(exc)
            raise _NotKept(HTTPStatus.SERVICE_UNAVAILABLE, said.NOTE_NOT_KEPT) from None

    def _vetted(self, named: Registered, words: str) -> contract.NoteKept | None:
        """The answer where these words cannot be kept, or ``None``."""
        if not words.strip():
            raise _NotKept(HTTPStatus.BAD_REQUEST, said.NOTE_EMPTY)
        if len(words) > contract.WORDS_MOST:
            raise _NotKept(HTTPStatus.BAD_REQUEST, said.NOTE_LONG)
        marks = self._private(named, words)
        return contract.NoteKept(None, said.NOTE_PRIVATE, marks) if marks else None

    def _keep(self, call: Call) -> Answer:
        return self._answering(lambda: self._kept(call))

    def _kept(self, call: Call) -> contract.NoteKept:
        sent: contract.NoteSent = call.request
        named = self._named(sent.project)
        if named is None:
            raise _NotKept(HTTPStatus.NOT_FOUND, said.NOT_REGISTERED)
        course = self._lent.course(named.root)
        if course is not None and not course.backlog:
            raise _NotKept(HTTPStatus.CONFLICT, said.no_backlog(named.name))
        if not _ONCE.fullmatch(sent.once):
            raise _NotKept(HTTPStatus.BAD_REQUEST, said.NOTE_NOT_KEPT)
        landed, page = self._landed(named.key), self._page(named.key, sent.page)
        if landed is None or page is None:
            raise _NotKept(HTTPStatus.NOT_FOUND, said.NO_PAGE)
        refused = self._vetted(named, sent.words)
        if refused is not None:
            return refused
        note = self._book.keep(sent.once, project=named.key, page=sent.page, words=sent.words,
                               device=call.device.id,
                               **self._around(named, sent, landed[1].pages_of_needs, page))
        return contract.NoteKept(_shown(note, self._moment(named), page), None, ())

    def _around(self, named: Registered, sent: contract.NoteSent, needs: Container[str],
                page: Page) -> dict[str, Any]:
        """What is kept of the section around the words. That is the document's, or should be:
        private text in it is left out, and that is said, since nobody could change it here."""
        # Asked of the whole sentence, since a cut one may hide what it is.
        heading, quote = _line(sent.heading), _line(sent.quote)
        need = sent.need if sent.need in needs else None
        place = sent.place if sent.place in page.places else None
        hides = {text: bool(self._private(named, text))
                 for text in dict.fromkeys((heading, quote, need or "", place or ""))}
        # An address is its heading in other letters, which the patterns may not find, so it goes
        # with it. A need's address is its id, which is made of no heading.
        if hides[place or ""] or (hides[heading] and place != need):
            place = None
        if hides[heading]:
            title = _line(page.title)
            heading = UNNAMED if self._private(named, title) else title
        return {"need": None if hides[need or ""] else need, "place": place, "heading": heading,
                "quote": "" if hides[quote] else quote[:contract.QUOTE_MOST],
                "left_out": any(hides.values())}

    def _change(self, call: Call) -> Answer:
        asked: contract.NoteChanged = call.request
        # Only where something was typed is anything said of what was typed.
        return self._answering(lambda: self._changed(asked), said.NOTE_NOT_KEPT
                               if asked.words is not None else said.NOTE_NOT_DONE)

    def _changed(self, asked: contract.NoteChanged) -> contract.NoteKept:
        if asked.do == "take_back":
            self._book.take_back(asked.id)
            return contract.NoteKept(None, None, ())
        note = self._book.get(asked.id)
        named = self._named(note.project) if note is not None else None
        if note is None or named is None:
            raise _NotKept(HTTPStatus.NOT_FOUND,
                           said.NOTE_GONE if note is None else said.NOT_REGISTERED)
        if asked.do == "change":
            words = asked.words or ""
            refused = self._vetted(named, words)
            if refused is not None:
                return refused
            note = self._book.change(asked.id, words)
        else:
            note = self._book.again(asked.id)
        if note is None:                    # taken back meanwhile, on another device
            raise _NotKept(HTTPStatus.NOT_FOUND, said.NOTE_GONE)
        return contract.NoteKept(
            _shown(note, self._moment(named), self._page(named.key, note.page)), None, ())

    @staticmethod
    def _answering(do: Callable[[], contract.NoteKept], unwritten: str = said.NOTE_NOT_KEPT
                   ) -> Answer:
        """What came of it, or why nothing did, in the same words for every one of them but
        where the notes cannot be written."""
        try:
            return Data(do())
        except _NotKept as exc:
            return exc.refused
        except BeingSorted as exc:
            return Refused(HTTPStatus.CONFLICT, said.NOTE_NOT_TAKEN if exc.back
                           else said.NOTE_NOT_CHANGED)
        except HasItem:
            return Refused(HTTPStatus.CONFLICT, said.NOTE_HAS_ITEM)
        except Gone:                            # newer documents came: the Library asks again
            raise
        except (InvariantError, OSError) as exc:
            log_failure(exc)
            return Refused(HTTPStatus.SERVICE_UNAVAILABLE, unwritten)

    # -- to an agent ---------------------------------------------------------------------

    def _agents(self, at: _Moment, page: str) -> tuple[tuple[contract.NoteAgent, ...], str | None]:
        """Whom a note can go to now, who changes this page first, or why to nobody."""
        going = _under_way(at.machine)
        if not going:
            return (), None
        document = self._document()
        able = [one for one in going
                if document is not None and self._writable(document, one) is not None]
        if not able:
            return (), said.NO_AGENT
        first = self._changing(at.named, page) if len(able) > 1 else frozenset()
        able.sort(key=lambda one: one.id not in first)
        return tuple(contract.NoteAgent(one.id, one.title) for one in able), None

    def _document(self) -> Mapping[str, Any] | None:
        try:
            return self._lent.document()
        except Exception as exc:  # noqa: BLE001 - said to the page, which asks again
            log_failure(exc)
            return None

    def _writable(self, document: Mapping[str, Any],
                  session: Session) -> tuple[Window, WindowRead] | None:
        """The conversation of ``session`` as it is now, where a message can be sent to it."""
        window = find(document, session.key)
        if window is None or not window.live:
            return None
        found = read(window, self._lent.talk, self._lent.talker)
        return (window, found) if found.offered["send"] else None

    def _tell(self, call: Call) -> Answer:
        asked: contract.NoteTold = call.request
        named = self._named(asked.project)
        if named is None:
            return Refused(HTTPStatus.NOT_FOUND, said.NOT_REGISTERED)
        if not asked.words.strip():
            return Refused(HTTPStatus.BAD_REQUEST, said.not_sent("empty"))
        if len(asked.words) > contract.WORDS_MOST:
            return Refused(HTTPStatus.BAD_REQUEST, said.MESSAGE_LONG)
        landed = self._landed(named.key)
        leaf = landed[1].leaves.get(asked.page) if landed is not None else None
        if leaf is None:
            return Refused(HTTPStatus.NOT_FOUND, said.NO_PAGE)
        heading = _line(asked.heading)
        text = said.to_agent(leaf.title, heading, leaf.source or leaf.name,
                             _line(asked.quote)[:contract.QUOTE_MOST], asked.words)
        with self._telling:
            return self._sent(call, named, replace(asked, heading=heading), text)

    def _sent(self, call: Call, named: Registered, asked: contract.NoteTold, text: str) -> Answer:
        device = call.device
        known = next((key for key, one in self._told.items()
                      if (one.once, one.device) == (asked.once, device.id)), None)
        if known is not None:
            send = self._sending(known)
            return (Data(said.sent(send, text)) if send is not None
                    else Refused(HTTPStatus.CONFLICT, said.not_sent("nonce")))
        session = next((one for one in _under_way(self._moment(named).machine)
                        if one.id == asked.session), None)
        if session is None:
            return Refused(HTTPStatus.CONFLICT, said.AGENT_GONE)
        document = self._document()
        if document is None:
            return Refused(HTTPStatus.SERVICE_UNAVAILABLE, said.MAC_UNREAD)
        there = self._writable(document, session)
        turn = bind(*there, self._lent.talker, device, session.title) if there is not None else None
        if there is None or turn is None:
            return Refused(HTTPStatus.CONFLICT, said.NO_AGENT)
        reply = self._lent.talker.post(device, there[0].key, turn, KIND_MESSAGE, text)
        if "send" not in reply.body:
            return Refused(reply.status, said.not_sent(reply.body["reason"]))
        send = reply.body["send"]
        self._told[send["id"]] = _Told(asked.once, device.id, send["row"], named.key, asked.page,
                                       asked.place, asked.heading)
        while len(self._told) > _TOLD_MOST:
            self._told.popitem(last=False)
        return Data(said.sent(send, text))

    def _sending(self, key: str) -> Mapping[str, Any] | None:
        """How a message of the page stands, ``None`` once the talker lists it no more."""
        one = self._told[key]
        return next((send for send in self._lent.talker.sends(one.device, one.row)
                     if send["id"] == key), None)

    def _sendings(self, device: str, project: str, name: str,
                  page: Page) -> tuple[contract.Told, ...]:
        """What this device sent from the page, while it is still to be told of."""
        found = []
        with self._telling:
            for key, one in list(self._told.items()):
                if (one.device, one.project, one.page) != (device, project, name):
                    continue
                send = self._sending(key)
                if send is None:
                    del self._told[key]
                else:
                    found.append(contract.Told(_where(one.place, one.heading, page), one.heading,
                                               said.sent(send)))
        return tuple(found)

    def _untell(self, call: Call) -> Answer:
        key = call.request.id
        if key not in self._told:
            return Refused(HTTPStatus.NOT_FOUND, said.not_sent("unknown"))
        reply = self._lent.talker.cancel(call.device, key)
        if "send" not in reply.body:
            return Refused(reply.status, said.not_sent(reply.body["reason"]))
        return Data(said.sent(reply.body["send"]))

    # -- what waits for the user ---------------------------------------------------------

    def cards(self, reads: Reads) -> Iterable[Card]:
        """One card a project, for notes whose sorting did not finish or left them out twice.
        One that waits, and one the user stopped, is no call."""
        try:
            kept = self._book.notes()
        except (InvariantError, OSError):       # the page itself says so
            return
        for project in reads.projects:
            notes = sorted((note for note in kept if note.project == project.key
                            and note.stopped in ("failed", "twice")
                            and _sorting_of(note, project) is None), key=lambda note: note.at)
            if notes:
                yield self._card(project, notes)

    def _card(self, project: Project, notes: Sequence[KeptNote]) -> Card:
        says, still = said.not_sorted(len(notes), project.name,
                                      all(note.stopped == "twice" for note in notes))
        opens = self._leads(project, notes)
        return Card(f"{project.key}|card:problem:notes", "problem", project.key, project.name,
                    project.tint, says, still,
                    min((note.ended for note in notes if note.ended is not None), default=None),
                    Action("notes", "Look at it", None, opens, None) if opens is not None else None,
                    None if opens is not None else said.PAGE_GONE, None, ())

    def _leads(self, project: Project, notes: Sequence[KeptNote]) -> Opens | None:
        """The page at the first of ``notes`` whose page is there, else the task that was to
        sort one."""
        for note in notes:
            try:
                page = self._page(project.key, note.page)
            except Gone:                        # a newer edition takes its place just now
                page = None
            if page is not None:
                place = _where(note.place, note.heading, page)
                query = {"project": project.key, "page": note.page}
                return Opens("screen", "page", query if place is None
                             else {**query, "place": place})
        asked = next(filter(None, (project.task(note.asked) for note in notes)), None)
        return _on_line(project.key, asked)


def _line(text: str) -> str:
    """Words of the document as one line."""
    return " ".join(text.split())


def _under_way(machine: Project | None) -> list[Session]:
    """The tasks a note can be meant for: those an agent may still be at, whose work has not
    landed. The one that sorts the notes works on no document."""
    if machine is None:
        return []
    sorting = [machine.session_of(task) for task in machine.tasks
               if task.sorts_notes and task.state == STARTED]
    return [one for one in machine.sessions if not one.landed and one not in sorting]
