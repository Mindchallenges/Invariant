"""The library's routes (ADR-045 I21 to I23): the documents of every registered
project behind ``/api/v1/documents``.

:class:`Library` answers from what is kept, and builds nothing but the draft
somebody opens, which it only asks for. It is a Facade
(``patterns.rst#gof.facade``) over the builds, the index, the last looks and
the views, for the one group of routes it gives.

**What may be asked for.** A project is found by its key among the registered
ones, a page by its name in the edition's own book, a picture by the name an
edition keeps it under. None of them is ever made part of a path, so nothing
outside what is kept can be asked for.

**What is not ready says why** in one sentence, and what there is, is shown:
an older page beside the reason there is no newer one, the landed page while a
draft is made. Only where there is nothing at all is there a refusal: 404 for
what will not come by itself, 503 for what is being made.

**A build may land while a page is read.** A reading is of one edition. When
its files go under it, the question is answered once more from the new one.
"""

from __future__ import annotations

import threading
from collections import OrderedDict
from collections.abc import Callable, Hashable, Iterable, Sequence
from dataclasses import asdict, dataclass
from http import HTTPStatus
from pathlib import Path
from typing import TypeVar

from ...core import git
from ...core import needs as needs_reader
from ...core.errors import InvariantError
from ...core.manifest import Manifest
from ...core.needs import NeedType
from ..contract import documents as contract
from ..exchange import log_failure
from ..reads import CLOSED, DELIVERED
from ..routes import Answer, Call, Data, Endpoint, Refused, RouteGroup, Sent
from ..slots import Background, Contribution
from . import index, said, sources
from .builds import Builds, LiveTask, Project, Standing, Tasks
from .compare import Change, compare
from .kept import Gone
from .looked import Looked, News
from .notebook import Notebook, Sorter
from .notes import NOTE_CAP, Lent, NotePages
from .reading import Reading
from .said import SENTENCES
from .search import FoundRow, NotPossible, find
from .tasks import TaskPages
from .why import DRAFT_SENTENCES

__all__ = ["SENTENCES", "Gone", "Library", "Registered", "Together"]

#: The feature's id, in the app and here, and its screens there: the Library and a page.
FEATURE = "oracle-documents"
SCREENS = ("documents", "page")

#: How many pages the first screen names as new.
MOST_FRESH = 20
#: How many readings and comparisons are kept.
KEPT_READINGS = 12

_PICTURES = {"png": "image/png", "jpg": "image/jpeg", "gif": "image/gif", "webp": "image/webp"}
_NO_SEARCH = {"no-module": said.NO_SEARCH, "no-index": said.NO_INDEX, "too-long": said.SLOW_SEARCH}

_T = TypeVar("_T")


@dataclass(frozen=True)
class Registered:
    """A registered project as the app shows it: ``tint`` is its colour's number,
    the same as on its line, and ``root`` its main checkout."""

    key: str
    name: str
    tint: int
    root: Path

    @property
    def project(self) -> Project:
        return Project(self.key, self.root)


class Together:
    """Several backgrounds as one: begun in their order, ended in the other, each whatever
    becomes of the rest. A Composite (``patterns.rst#gof.composite``)."""

    def __init__(self, *parts: Background) -> None:
        self._parts = parts

    def start(self) -> None:
        self._each([part.start for part in self._parts])

    def close(self) -> None:
        self._each([part.close for part in reversed(self._parts)])

    @staticmethod
    def _each(calls: Iterable[Callable[[], None]]) -> None:
        """Make every call; the first failure is raised when all were made."""
        failed: Exception | None = None
        for call in calls:
            try:
                call()
            except Exception as exc:  # noqa: BLE001 - raised below, once the others had their turn
                failed = failed or exc
        if failed is not None:
            raise failed


class _Refusal(Exception):
    """An answer that is a refusal, from wherever it is found out."""

    def __init__(self, status: int, sentence: str) -> None:
        super().__init__(sentence)
        self.refused = Refused(status, sentence)


class _Kept:
    """The answers of the last few questions, for every device and thread."""

    def __init__(self, most: int) -> None:
        self._most = most
        self._held: OrderedDict[Hashable, object] = OrderedDict()
        self._lock = threading.Lock()

    def get(self, key: Hashable, make: Callable[[], _T]) -> _T:
        with self._lock:
            if key in self._held:
                self._held.move_to_end(key)
                return self._held[key]  # type: ignore[return-value]
        # Made outside the lock: two at once make it twice, and one stays.
        value = make()
        with self._lock:
            self._held[key] = value
            while len(self._held) > self._most:
                self._held.popitem(last=False)
        return value

    def clear(self) -> None:
        with self._lock:
            self._held.clear()


class Library:
    """The documents of every registered project, as the app asks for them.

    ``registered`` gives the projects in the order of their lines, and ``tasks``
    those under way in one. ``sorter`` and ``lent`` are what the user's notes on a page and
    the tasks behind it need of the host; without them the library has its documents alone.
    """

    def __init__(self, home: Path, builds: Builds, registered: Callable[[], Iterable[Registered]],
                 tasks: Tasks, sorter: Sorter | None = None, lent: Lent | None = None) -> None:
        self._home = home
        self._builds = builds
        self._registered = registered
        self._tasks = tasks
        #: The user's notes with their routes, and the tasks behind a page.
        self._notebook: Notebook | None = None
        self._notes: NotePages | None = None
        self._behind: TaskPages | None = None
        if lent is not None:
            self._notebook = Notebook(home, sorter, over=self._over(lent),
                                  clock=lambda: self._builds.clock())
            self._notes = NotePages(self._notebook, lent, registered, self.landed, self._changing)
            self._behind = TaskPages(lent.reads, self.landed, git.paths_of_commits)
        self._readings = _Kept(KEPT_READINGS)
        self._answers = _Kept(KEPT_READINGS * 4)
        #: The user's last looks, by the project's key.
        self._looks: dict[str, Looked] = {}

    def contribution(self) -> Contribution:
        """The feature as the host is handed it: the builds go on while the page is served, and
        beside them the notes are handed over."""
        if self._notebook is None or self._notes is None or self._behind is None:
            return Contribution(FEATURE, routes=self.group(), background=self._builds,
                                screens=SCREENS)
        return Contribution(FEATURE, routes=self.group(), cards=self._notes.cards,
                            actions=self._behind.actions, steps=self._behind.steps,
                            background=Together(self._builds, self._notebook), screens=SCREENS)

    def group(self) -> RouteGroup:
        notes = self._notes.endpoints() if self._notes is not None else ()
        tasks = ((contract.GET_TASKS, self._behind.behind),) if self._behind is not None else ()
        return RouteGroup(contract.FEATURE.id, tuple(
            # A library's text holds no secret; a picture is compressed already.
            Endpoint(route, self._answering(answer), packs=route.answer is not bytes)
            for route, answer in (
                (contract.GET_BOOKS, self._books), (contract.GET_BOOK, self._book),
                (contract.GET_PAGE, self._page), (contract.GET_PART, self._part),
                (contract.GET_PICTURE, self._picture), (contract.GET_SEARCH, self._search),
                (contract.GET_VIEW, self._view), (contract.POST_LOOKED, self._looked), *tasks)
        ) + tuple(
            # They hold what the user wrote, so they are not packed.
            Endpoint(route, self._answering(answer), cap=NOTE_CAP)
            for route, answer in notes))

    def _answering(self, answer: Callable[[Call], Answer]) -> Callable[[Call], Answer]:
        def answered(call: Call) -> Answer:
            for _ in range(2):
                try:
                    return answer(call)
                except _Refusal as exc:
                    return exc.refused
                except Gone:
                    # A newer edition took this one's place: read that one.
                    self._readings.clear()
            return Refused(HTTPStatus.SERVICE_UNAVAILABLE, said.MOVED)
        return answered

    # -- what is asked about ---------------------------------------------------

    def _project(self, key: str | None) -> Registered:
        for project in self._registered():
            if project.key == key:
                return project
        raise _Refusal(HTTPStatus.NOT_FOUND, said.NOT_REGISTERED)

    def _reading(self, project: Registered, standing: Standing) -> Reading | None:
        """What ``standing`` has to read, whose folder is named after what it was
        made of, or for a draft after its task."""
        edition = standing.edition
        if edition is None or standing.made_of is None:
            return None
        made_of = standing.made_of
        return self._readings.get((project.key, str(edition.folder), made_of),
                                  lambda: Reading(edition, made_of))

    def _landed(self, project: Registered) -> tuple[Reading, Standing]:
        """The landed documents, or the refusal that says why there are none."""
        standing = self._builds.standing(project.project)
        reading = self._reading(project, standing)
        if reading is None:
            status = (HTTPStatus.SERVICE_UNAVAILABLE if standing.why == "making"
                      else HTTPStatus.NOT_FOUND)
            raise _Refusal(status, standing.sentence or said.NO_PAGE)
        return reading, standing

    def landed(self, key: str) -> tuple[Registered, Reading] | None:
        """The landed documents of the project with this key, ``None`` where there are none to
        read, for what else asks which pages there are."""
        project = next((one for one in self._registered() if one.key == key), None)
        if project is None:
            return None
        reading = self._reading(project, self._builds.standing(project.project))
        return (project, reading) if reading is not None else None

    @staticmethod
    def _over(lent: Lent) -> Callable[[str, str], bool | None]:
        """Whether the work of an item is over, for the notes that became one."""
        def over(project: str, item: str) -> bool | None:
            machine = lent.reads().project(project)
            found = machine.items.get(item) if machine is not None else None
            return found.stands in (DELIVERED, CLOSED) if found is not None else None
        return over

    def _changing(self, project: Registered, page: str) -> frozenset[str]:
        """The tasks under way that have touched the file of a page."""
        landed = self.landed(project.key)
        leaf = landed[1].leaves.get(page) if landed is not None else None
        if leaf is None:
            return frozenset()
        touched = self._touched(project, self._live(project))
        return frozenset(session for session, files in touched.items() if leaf.source in files)

    def _live(self, project: Registered) -> tuple[LiveTask, ...]:
        """The tasks under way; none where they cannot be read, since a page is
        read all the same."""
        try:
            return tuple(self._tasks(project.key) or ())
        except (InvariantError, OSError) as exc:
            log_failure(exc)
            return ()

    @staticmethod
    def _types(project: Registered) -> tuple[NeedType, ...]:
        try:
            return needs_reader.types_of(Manifest.locate(project.root))
        except InvariantError:
            return needs_reader.default_types()

    # -- the library -----------------------------------------------------------

    def _books(self, call: Call) -> Answer:
        projects = tuple(self._registered())
        books, fresh = [], []
        for project in projects:
            standing = self._builds.standing(project.project)
            reading = self._reading(project, standing)
            books.append(self._shelved(project, reading, standing, call.clock()))
            if reading is not None:
                fresh += [contract.Fresh(project.key, project.name, project.tint, news.page,
                                         news.title, news.what, news.when)
                          for news in self._news(project, reading)]
        fresh.sort(key=lambda row: -(row.when or 0))
        over = len(fresh) - MOST_FRESH
        searchable = index.possible()
        return Data(contract.Books(
            said.LIBRARY_ASKED,
            said.searching([p.name for p in projects]) if searchable else said.NO_SEARCH,
            searchable, tuple(fresh[:MOST_FRESH]),
            f"and {said.many(over, 'more page')}" if over > 0 else None, tuple(books)))

    def _shelved(self, project: Registered, reading: Reading | None, standing: Standing,
                 now: float) -> contract.Book:
        if reading is None:
            return contract.Book(project.key, project.name, project.tint, project.name, 0, "", None,
                                 standing.sentence)
        parts = tuple(dict.fromkeys(leaf.part for leaf in reading.book.pages if leaf.part))
        newest = reading.newest()
        return contract.Book(
            project.key, project.name, project.tint, reading.book.title or project.name,
            len(reading.book.pages), said.listed(parts),
            f"“{newest.title}” changed {said.lately(newest.changed, now)}."
            if newest is not None and newest.changed is not None else None, None)

    def _news(self, project: Registered, reading: Reading) -> tuple[News, ...]:
        looked = self._last_looks(project)
        stamp = looked.stamp            # before the file is read: what is noted meanwhile has another

        def news() -> tuple[News, ...]:
            return looked.news(reading.edition, lambda: reading.heads)
        return news() if stamp is None else self._answers.get(
            ("news", project.key, reading.made_of, stamp), news)

    def _last_looks(self, project: Registered) -> Looked:
        """One for each project for as long as the page is served, since it keeps what it compared."""
        return self._looks.setdefault(project.key, Looked(self._home, project.key))

    def _book(self, call: Call) -> Answer:
        project = self._project(call.query.get("project"))
        reading = None
        task = self._task(project, call.query.get("draft"))
        if task is not None:
            reading = self._reading(project, self._draft(project, task))
        if reading is None:
            reading, _ = self._landed(project)
        return Data(contract.BookPages(
            project.key, project.name, project.tint, reading.book.title or project.name,
            tuple(leaf for name in reading.leaves if (leaf := reading.leaf(name)) is not None)))

    # -- a page ----------------------------------------------------------------

    def _page(self, call: Call) -> Answer:
        project, session = self._project(call.query.get("project")), call.query.get("draft")
        task = self._task(project, session)
        standing = self._draft(project, task) if task is not None else None
        drafted = self._reading(project, standing) if standing is not None else None
        landed = older = None
        try:
            landed, stands = self._landed(project)
            older = stands.sentence
        except _Refusal:
            if drafted is None:
                raise
        name = self._named(call, drafted, landed)
        reading = drafted if drafted is not None and name in drafted.leaves else landed
        if reading is None or name not in reading.leaves:
            raise _Refusal(HTTPStatus.NOT_FOUND, said.NO_PAGE)
        shows = reading is drafted
        page = reading.edition.page(name)
        need, place = call.query.get("need"), call.query.get("place") or call.query.get("need")
        number = page.part_of(page.places.get(place or "", 0)) if page.parts else 0
        changes = self._changes(project, landed, reading, name) if shows else ()
        leaf, types = reading.leaves[name], self._types(project)
        subject = need or getattr(reading.subject(name), "id", None)
        view = subject if subject and reading.view(subject, types) is not None else None
        return Data(contract.PageRead(
            project=project.key, name=project.name, tint=project.tint, page=name,
            over=f"{project.name}, {leaf.part[0].lower()}{leaf.part[1:]}" if leaf.part
            else project.name,
            title=page.title, line=reading.line(name, call.clock()),
            asked=said.DRAFT_ASKED if shows else self._first_line(project, name),
            edition=reading.made_of,
            contents=reading.contents(page), before=reading.leaf(page.before),
            after=reading.leaf(page.after), parts=len(page.parts),
            shown=reading.part(page, number, changes, landed), older=None if shows else older,
            missing=reading.missing(page), view=view,
            draft=self._banner(project, session, task, standing, name, landed, reading, changes)))

    def _first_line(self, project: Registered, name: str) -> str:
        return self._notes.first_line(project, name) if self._notes is not None \
            else said.PAGE_ASKED

    @staticmethod
    def _named(call: Call, *readings: Reading | None) -> str:
        """The page asked for, or the one that describes the need asked for."""
        need = call.query.get("need")
        if call.query.get("page") is not None or not need:
            return call.query.get("page", "")
        for reading in readings:
            if reading is not None and need in reading.pages_of_needs:
                return reading.pages_of_needs[need]
        raise _Refusal(HTTPStatus.NOT_FOUND, said.NO_NEED)

    def _part(self, call: Call) -> Answer:
        """A further part, of the edition the page was shown from and no other."""
        project, session = self._project(call.query.get("project")), call.query.get("draft")
        landed = drafted = None
        if session:
            drafted = self._reading(project, self._builds.standing(project.project, session))
            landed = self._reading(project, self._builds.standing(project.project))
        else:
            landed, _ = self._landed(project)
        reading = drafted if session else landed
        if reading is None or reading.made_of != call.query.get("edition"):
            raise _Refusal(HTTPStatus.CONFLICT, said.NEWER)
        name, part = call.query.get("page", ""), call.query.get("part", "")
        if name not in reading.leaves:
            raise _Refusal(HTTPStatus.NOT_FOUND, said.NO_PAGE)
        page = reading.edition.page(name)
        if not (part.isascii() and part.isdigit() and len(part) < 6
                and int(part) < max(len(page.parts), 1)):
            raise _Refusal(HTTPStatus.NOT_FOUND, said.NO_PART)
        changes = self._changes(project, landed, reading, name) if session else ()
        return Data(reading.part(page, int(part), changes, landed))

    def _picture(self, call: Call) -> Answer:
        project, session = self._project(call.query.get("project")), call.query.get("draft")
        name = call.query.get("name", "")
        edition = self._builds.standing(project.project, session or None).edition
        try:
            data = edition.image(name) if edition is not None else None
        except Gone:
            data = None
        if data is None:
            raise _Refusal(HTTPStatus.NOT_FOUND, said.NO_PICTURE)
        return Sent(data, _PICTURES[name.rpartition(".")[2]])

    # -- drafts ----------------------------------------------------------------

    def _task(self, project: Registered, session: str | None) -> LiveTask | None:
        return next((task for task in self._live(project) if task.session == session), None) \
            if session else None

    def _draft(self, project: Registered, task: LiveTask) -> Standing:
        """The task's documents; asking for them has them built when they are due."""
        return self._builds.draft(project.project, task.session, task.worktree)

    def _changes(self, project: Registered, landed: Reading | None, drafted: Reading,
                 name: str) -> tuple[Change, ...]:
        """What the draft changes on a page; nothing on one that is new as a whole."""
        if landed is None or name not in landed.leaves:
            return ()
        return self._answers.get(
            ("changes", project.key, landed.made_of, drafted.made_of, name),
            lambda: compare(landed.edition.marks(name), drafted.edition.marks(name)))

    def _banner(self, project: Registered, session: str | None, task: LiveTask | None,
                standing: Standing | None, name: str, landed: Reading | None, reading: Reading,
                changes: Iterable[Change]) -> contract.Draft | None:
        """What is said above a page of the task that changes it: the one whose
        draft was asked for, else the first that has touched its file."""
        if not session:
            tasks = self._live(project)
            touched = self._touched(project, tasks)
            changing = next((live for live in tasks
                             if reading.leaves[name].source in touched[live.session]), None)
            return contract.Draft(changing.session, changing.title, said.changing(changing.title),
                                  None, False) if changing is not None else None
        if task is None or standing is None:
            return contract.Draft(session, "", said.LANDED_SHOWN, said.TASK_OVER, False)
        why = DRAFT_SENTENCES[standing.why] if standing.why is not None else None
        shows = reading is not landed
        if not shows:
            words = said.WHOLE_GONE if standing.edition is not None else said.LANDED_SHOWN
        elif landed is None or name not in landed.leaves:
            words = said.WHOLE_NEW
        else:
            words = said.CHANGES_MARKED if changes else said.UNCHANGED
        return contract.Draft(session, task.title, words, why, shows)

    @staticmethod
    def _touched(project: Registered, tasks: Sequence[LiveTask]) -> dict[str, frozenset[str]]:
        """The files each of ``tasks`` has changed, by its session: git is asked with each look,
        of all of them at once."""
        try:
            touched = sources.touched(project.root, [task.worktree for task in tasks])
        except (InvariantError, OSError) as exc:
            log_failure(exc)
            touched = {}
        return {task.session: touched.get(task.worktree, frozenset()) for task in tasks}

    # -- search and views ------------------------------------------------------

    def _search(self, call: Call) -> Answer:
        key, page = call.query.get("project"), call.query.get("page")
        projects = {p.key: p for p in self._registered()}
        if key is not None and key not in projects:
            raise _Refusal(HTTPStatus.NOT_FOUND, said.NOT_REGISTERED)
        try:
            found = find(self._builds.index.path, call.query.get("words", ""), project=key,
                         page=page if key is not None else None)
        except NotPossible as exc:
            return Data(contract.Hits(_NO_SEARCH[exc.why], (), _NO_SEARCH[exc.why]))
        shown = [row for row in found.rows if row.project in projects]
        hidden = [row for row in found.rows if row.project not in projects]
        places = found.places - sum(row.places for row in hidden)
        pages = found.pages - sum(row.pages for row in hidden)
        return Data(contract.Hits(
            f"{said.found(places, pages)}." if shown else said.FOUND_NOTHING,
            tuple(self._row(projects[row.project], row) for row in shown), None))

    def _row(self, project: Registered, row: FoundRow) -> contract.HitRow:
        hits = tuple(contract.Hit(
            hit.page, hit.title, hit.heading, hit.need, hit.place, hit.places, hit.named,
            tuple(contract.Piece(piece.text, piece.found) for piece in hit.pieces))
            for hit in row.hits)
        if len(hits) == 1:
            return contract.HitRow(project.key, project.name, project.tint, hits[0].title,
                                   said.many(row.places, "place"), hits)
        reading = self._reading(project, self._builds.standing(project.project))
        title = reading.book.title if reading is not None else ""
        return contract.HitRow(project.key, project.name, project.tint, title or project.name,
                               said.found(row.places, row.pages), hits)

    def _view(self, call: Call) -> Answer:
        project = self._project(call.query.get("project"))
        reading, _ = self._landed(project)
        view = reading.view(call.query.get("need", ""), self._types(project),
                            call.query.get("group"))
        if view is None:
            raise _Refusal(HTTPStatus.NOT_FOUND, said.NO_VIEW)
        return Data(contract.View(
            view.question, view.title, view.says,  # type: ignore[arg-type]
            contract.ViewSubject(**asdict(view.subject)),
            tuple(contract.ViewGroup(**asdict(group)) for group in view.groups),
            tuple(contract.ViewPart(**asdict(part)) for part in view.parts),
            tuple(contract.Folded(**asdict(folded)) for folded in view.folded),
            f"{len(view.parts) - view.more} are drawn, the list has all {len(view.parts)}."
            if view.more else None))

    # -- the last look ---------------------------------------------------------

    def _looked(self, call: Call) -> Answer:
        """Note a look at the edition that was shown. One at an older edition is
        no look at this one: what changed since stays new."""
        project = self._project(call.request.project)
        reading, _ = self._landed(project)
        if call.request.page not in reading.leaves:
            raise _Refusal(HTTPStatus.NOT_FOUND, said.NO_PAGE)
        if call.request.edition != reading.made_of:
            raise _Refusal(HTTPStatus.CONFLICT, said.NEWER)
        self._last_looks(project).saw(reading.edition, call.request.page, call.clock())
        return Data(None)
