"""From a task to the page it is built from, and from a page to the tasks behind it (ADR-045
I24B).

:class:`TaskPages` answers both out of one question, which pages a task's work is designed on.
The first of three ways that names any answers it: the need of its increment, the needs its
item says decide it, the pages its landing changed. "Read its design" opens the first of those
pages, and the task stands behind each of them, so the two can never disagree. A page the
landed documents do not have is none. Of what a landing changed, a page that only leads to
others is none either, nor one that holds items of the backlog: nearly every landing changes
such pages, and none of them says how its work is built.

It is the routes of one subject and names no pattern; the ways, and how a task stands, are
tables whose first row that holds is taken.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Iterator, Mapping, Sequence
from http import HTTPStatus
from pathlib import Path
from typing import TYPE_CHECKING

from ...core import git
from ...core.errors import InvariantError
from ..contract import documents as contract
from ..contract.shared import Action, Opens
from ..contract.tasks import Step
from ..reads import (
    FAILED,
    QUEUED,
    STARTED,
    Project,
    Reads,
    Session,
    Subject,
    Task,
    stop_key,
)
from ..routes import Answer, Call, Data, Refused
from ..slots import SHOWN
from . import said, sources
from .kept import Gone
from .reading import Reading

if TYPE_CHECKING:
    from .routes import Registered

READ_IT = "Read its design"
BUILT_FROM = "The page in the Library it is built from."
NOT_READ = "Which tasks are behind this page cannot be read now."

#: A page of the landed documents, and the need on it that is meant, if one is.
Place = tuple[str, str | None]


class TaskPages:
    """The design of a task and the tasks behind a page.

    ``reads`` is the machine as every feature reads it, ``landed`` a project's landed documents,
    ``None`` where there are none to read, and ``changed`` the paths each of several commits
    changed, without those git cannot read.
    """

    def __init__(self, reads: Callable[[], Reads],
                 landed: Callable[[str], tuple[Registered, Reading] | None],
                 changed: Callable[[Path, Sequence[str]], Mapping[str, Sequence[str]]]) -> None:
        self._reads = reads
        self._landed = landed
        self._changed = changed
        #: The documents a commit changed under a folder. It never changes, so git is asked of it once.
        self._documents: dict[tuple[Path, str, str], tuple[str, ...]] = {}
        #: Where in a project the documents of the build that is shown lie, with that build.
        self._folders: dict[Path, tuple[str, str | None]] = {}
        self._ways = (self._by_increment, self._by_item, self._by_landing)

    # -- a task's page -----------------------------------------------------------------

    def actions(self, subject: Subject, reads: Reads) -> Iterable[Action]:
        """What opens the design of a stop's task."""
        project = reads.project(subject.project)
        task = _task_of(subject, project) if project is not None else None
        if project is None or task is None:
            return
        for page, need in self._designs(project, task)[:1]:
            query = {"project": project.key, "page": page}
            yield Action("design", READ_IT, None, Opens(
                "screen", "page", query if need is None else {**query, "place": need}), None)

    def steps(self, session: Session, reads: Reads) -> Iterable[Step]:
        """The same on a task's own screen."""
        for action in self.actions(session, reads):
            yield Step(READ_IT, BUILT_FROM, action)

    def _designs(self, project: Project, task: Task) -> tuple[Place, ...]:
        """Asked once more where newer documents took the place of those that were read: a stop
        is shown whether its design can be found or not."""
        for _ in range(2):
            landed = self._landed(project.key)
            if landed is None:
                break
            try:
                return self._places(project, [task], *landed)[0]
            except Gone:
                continue
        return ()

    # -- a page's tasks ----------------------------------------------------------------

    def behind(self, call: Call) -> Answer:
        """``GET /documents/tasks``."""
        reads, page = self._reads(), call.query.get("page", "")
        project = reads.project(call.query.get("project", ""))
        if project is None:
            return Refused(HTTPStatus.NOT_FOUND, said.NOT_REGISTERED)
        if project.unread is not None:
            return Refused(HTTPStatus.SERVICE_UNAVAILABLE, NOT_READ)
        landed = self._landed(project.key)
        if landed is None or page not in landed[1].leaves:
            return Refused(HTTPStatus.NOT_FOUND, said.NO_PAGE)
        found = []
        designs = self._places(project, project.tasks, *landed)
        for number, (task, places) in enumerate(zip(project.tasks, designs, strict=True)):
            if any(page == name for name, _ in places):
                rank, says = _stands(project, task, call.clock())
                found.append(((rank, *_newest(project, task, number)), task, says))
        found.sort(key=lambda row: row[0])
        more = len(found) - SHOWN
        return Data(contract.TasksBehind(
            tuple(_behind(project, task, says) for _, task, says in found), SHOWN,
            f"{more} more" if more > 0 else None))

    # -- the three ways ----------------------------------------------------------------

    def _places(self, project: Project, tasks: Sequence[Task], registered: Registered,
                reading: Reading) -> list[tuple[Place, ...]]:
        """For each of ``tasks`` the pages its work is designed on, by the first way that names any.
        A way is asked of all that are left at once, so that git is."""
        found: list[tuple[Place, ...]] = [()] * len(tasks)
        for way in self._ways:
            left = [number for number, places in enumerate(found) if not places]
            named = way(project, [tasks[number] for number in left], registered.root, reading)
            for number, places in zip(left, named, strict=True):
                found[number] = tuple(dict.fromkeys(places))
        return found

    @staticmethod
    def _by_increment(project: Project, tasks: Sequence[Task], root: Path,
                      reading: Reading) -> Iterator[list[Place]]:
        """An increment has a need of its own where its record gave it one."""
        for task in tasks:
            named = [increment.partition("#") for increment in task.increments]
            yield [place for record, _, number in named
                   for place in _on_pages((f"{record}_I{number}", record), reading)[:1]]

    @staticmethod
    def _by_item(project: Project, tasks: Sequence[Task], root: Path,
                 reading: Reading) -> Iterator[list[Place]]:
        for task in tasks:
            items = [project.items.get(name) for name in (task.ref, task.serves) if name is not None]
            yield [place for item in items if item is not None
                   for place in _on_pages(item.designs, reading)]

    def _by_landing(self, project: Project, tasks: Sequence[Task], root: Path,
                    reading: Reading) -> Iterator[list[Place]]:
        changed = self._changed_by([task.commit for task in tasks if task.commit is not None],
                                   root, reading)
        pages = {leaf.source: leaf.name for leaf in reading.leaves.values()} if changed else {}
        none = reading.lists.union(reading.pages_of_needs.get(item, "") for item in project.items) \
            if changed else frozenset()
        for task in tasks:
            yield [(pages[source], None) for source in changed.get(task.commit or "", ())
                   if source in pages and pages[source] not in none]

    def _changed_by(self, commits: Sequence[str], root: Path,
                    reading: Reading) -> Mapping[str, tuple[str, ...]]:
        """The files each commit changed under the documents, named from their folder. What
        cannot be said now is not kept, and asked again."""
        folder = self._folder(root, reading) if commits else None
        if folder is None:
            return {}
        under = "" if folder == "." else f"{folder}/"
        new = [commit for commit in dict.fromkeys(commits)
               if (root, folder, commit) not in self._documents]
        for commit, names in (self._changed(root, new) if new else {}).items():
            self._documents[root, folder, commit] = tuple(
                name.removeprefix(under) for name in names if name.startswith(under))
        return {commit: self._documents[root, folder, commit] for commit in commits
                if (root, folder, commit) in self._documents}

    def _folder(self, root: Path, reading: Reading) -> str | None:
        """The folder in the project at ``root`` that the pages of ``reading`` are named from.
        ``None`` where it lies elsewhere, or where nobody can say now, which is asked again:
        documents kept in a repository of their own are changed by no landing of the project."""
        made_of, folder = self._folders.get(root, (None, None))
        if made_of == reading.made_of:
            return folder
        try:
            source, top = sources.landed(root), git.toplevel(root)
        except (InvariantError, OSError):
            return None
        if top is None:
            return None
        folder = source.folder if source.top.resolve() == top.resolve() else None
        self._folders[root] = (reading.made_of, folder)
        return folder


def _on_pages(needs: Iterable[str], reading: Reading) -> list[Place]:
    """Those of ``needs`` that stand on a page of these documents, with that page."""
    return [(page, need) for need in needs
            if (page := reading.pages_of_needs.get(need)) in reading.leaves and page is not None]


def _task_of(subject: Subject, project: Project) -> Task | None:
    """The task a stop is of. A conversation may have had several: the one it is at now, else
    its newest."""
    if isinstance(subject, Task):
        return subject
    its = [task for task in project.tasks if project.session_of(task) == subject]
    return next((task for task in its if task.state == STARTED), its[-1] if its else None)


# -- how a task stands ----------------------------------------------------------------------


def _is_in(project: Project, task: Task) -> bool:
    """Whether a task under way has landed, and only what it left on the Mac is to go."""
    session = project.session_of(task)
    return session is not None and session.landed


def _landed_on(task: Task, now: float) -> str:
    if task.ended is None:
        return "It landed."
    day = said.lately(task.ended.ended, now)
    dated = day[0].isdigit() and not day.endswith("ago")
    return f"It landed {'on ' if dated else ''}{day}."


#: When a row holds, where such a task stands among the others, and how it stands in words.
_STANDS: tuple[tuple[Callable[[Project, Task], bool], int, str | None], ...] = (
    (lambda project, task: task.state == QUEUED and task.offered, 2, "A suggestion."),
    (lambda project, task: task.state == QUEUED, 1, "On the line."),
    (lambda project, task: task.state == STARTED and not _is_in(project, task), 0,
     "Being worked on."),
    (lambda project, task: task.state == FAILED, 3, "It did not finish."),
    (lambda project, task: task.carried and task.session is None, 3,
     "Another task does its work too."),
    (lambda project, task: task.session is None, 3, "It is finished."),
    (lambda project, task: True, 3, None),      # it landed, and when
)
SENTENCES = tuple(says for _, _, says in _STANDS if says is not None)


def _stands(project: Project, task: Task, now: float) -> tuple[int, str]:
    rank, says = next((rank, says) for holds, rank, says in _STANDS if holds(project, task))
    return rank, says if says is not None else _landed_on(task, now)


def _newest(project: Project, task: Task, number: int) -> tuple[float, int]:
    """What is open keeps the order of the line; of what is over the newest is first, and what
    nobody knows the end of last."""
    if task.state == STARTED:
        return float("-inf"), number        # it is over only just now, or not at all
    if task.state == QUEUED:
        return 0.0, number
    return (-task.ended.ended if task.ended is not None else 0.0), -number


def _behind(project: Project, task: Task, says: str) -> contract.TaskBehind:
    key = stop_key(project.key, task.id or f"item:{task.item}")
    return contract.TaskBehind(key, task.title, says, Opens(
        "screen", "project", {"project": project.key, "stop": key}))
