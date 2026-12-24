"""When a project's documents are built, and by what steps (ADR-045 D9, I20).

:class:`Builds` holds one queue over all projects and works through it one at a
time. Two things put a build into it:

- :meth:`Builds.look`, which asks of every registered project whether its main
  branch is on another commit than the one shown **and** something under its
  documents changed between the two. Where nothing did, the one shown is said
  to be of the new commit;
- :meth:`Builds.draft`, when somebody opens a session's documents.

A build that failed is not tried again for the same commit, or the same draft,
until the environment is another: the same files give the same mistake.

The steps of one build are programs, run through the port :class:`~.running.
Programs` inside one time limit: git copies the commit out, the project's own
Python runs the driver on the copy, and invariant's own makes the result into
what is kept. A landed build is then shown, and after that its words go into
the index (:mod:`.index`), so a hit never leads to a page that is not there yet;
a search that lags or fails takes no page away. Everything lies in one folder of ours that is emptied before and
after, and a lock on it holds off a second agent on the same Mac.

What is kept of a project that is not registered any more is deleted, its words
with it. A list of projects that cannot be read, or is empty, deletes nothing.

It names no pattern: the queue is a list, and what is kept is
:class:`~.kept.Shelf`'s.
"""

from __future__ import annotations

import contextlib
import fcntl
import os
import shutil
import sqlite3
import sys
import threading
import time
from collections.abc import Callable, Iterable, Iterator, Mapping
from dataclasses import dataclass
from pathlib import Path

from ...core.errors import InvariantError
from ...core.git import repository_env
from ...core.manifest import DATA_DIR
from ..exchange import log_failure
from ..home import private_dir
from . import index, sources
from .index import Index
from .kept import Edition, Failure, Shelf, forget_all_but
from .looked import Looked
from .running import Programs
from .sources import NotReadable, Source
from .why import SENTENCES, Why

#: Everything of this package, under the oracle's home.
FOLDER = Path("oracle") / "documents"
DRIVER = DATA_DIR / "docs_reader" / "driver.py"

#: The longest one build may take, and how often the projects are asked. This
#: repository's documents take one minute of work, and four on a busy Mac.
BUILD_SECONDS = 1800.0
LOOK_SECONDS = 60.0

#: What a project's build is told of the agent's surroundings. The rest is the
#: agent's own: a key it was started with is no business of a ``conf.py``.
_TOLD = ("PATH", "HOME", "USER", "LOGNAME", "LANG", "TMPDIR", "SHELL", "JAVA_HOME")


@dataclass(frozen=True)
class Project:
    """A registered project: its key in the index, and its main checkout."""

    key: str
    root: Path


@dataclass(frozen=True)
class LiveTask:
    """A task under way: its session, its title, and the worktree it is done in."""

    session: str
    title: str
    worktree: Path


#: The tasks under way in the project with a key; ``None`` where nobody can say.
Tasks = Callable[[str], Iterable[LiveTask] | None]


@dataclass(frozen=True)
class Standing:
    """What can be read of a project's documents, or of a draft, and what is to
    be said beside it."""

    edition: Edition | None
    #: Since when it is shown, ``None`` where nothing is.
    since: float | None
    #: Why there is none, or why it is not the newest.
    why: Why | None
    #: What the edition was made of, which is its id.
    made_of: str | None = None

    @property
    def sentence(self) -> str | None:
        return SENTENCES[self.why] if self.why is not None else None


@dataclass(frozen=True)
class _Job:
    """A build to make. Without a source there is one already, and only its
    words are missing from the index."""

    project: Project
    source: Source | None
    session: str | None = None


class _Ended(Exception):
    """A step that gave nothing, and why."""

    def __init__(self, why: Why, detail: str) -> None:
        super().__init__(detail)
        self.why = why


def _surroundings() -> dict[str, str]:
    env = {name: os.environ[name] for name in _TOLD if name in os.environ}
    env.update({name: value for name, value in os.environ.items() if name.startswith("LC_")})
    return {**env, "PYTHONDONTWRITEBYTECODE": "1", "PYTHONIOENCODING": "utf-8", "NO_COLOR": "1"}


def _ours() -> dict[str, str]:
    """The same for a program of invariant's own, which is found where this is."""
    return {**_surroundings(), "PYTHONPATH": str(Path(__file__).resolve().parents[3])}


class Builds:
    """The queue of builds, and what each project's documents stand at."""

    def __init__(self, home: Path, projects: Callable[[], Iterable[Project]],
                 programs: Programs, *, clock: Callable[[], float] = time.time,
                 seconds: float = BUILD_SECONDS, tasks: Tasks = lambda key: None) -> None:
        self._home = home
        self._root = home / FOLDER
        self.index = Index(self._root / index.FILE)
        #: The builds whose words could not be indexed: they are tried once.
        self._unindexed: set[tuple[str, str]] = set()
        self._projects = projects
        self._programs = programs
        self.clock = clock
        self._seconds = seconds
        self._tasks = tasks
        self._lock = threading.Lock()
        self._jobs: list[_Job] = []
        self._now: _Job | None = None
        #: Why a project has nothing to build, as :meth:`look` last found it.
        self._without: dict[str, Why] = {}
        self._wake = threading.Event()
        self._closing = False
        self._thread: threading.Thread | None = None

    def shelf(self, project: Project) -> Shelf:
        return Shelf(self._root, project.key)

    # -- what is due -----------------------------------------------------------

    def look(self) -> None:
        """Queue every project whose landed documents are due. One that raises
        is said and never keeps the others from being read."""
        projects = tuple(self._projects())
        for project in projects:
            try:
                why = self._due(project)
            except (InvariantError, OSError) as exc:
                log_failure(exc)
                why = "unreadable"
            with self._lock:
                self._without.pop(project.key, None)
                if why is not None:
                    self._without[project.key] = why
            self._keep_drafts(project)
        if projects:
            keys = [project.key for project in projects]
            forget_all_but(self._root, keys)
            with contextlib.suppress(sqlite3.Error):
                self.index.forget_all_but(keys)

    def _keep_drafts(self, project: Project) -> None:
        """Forget the drafts of tasks that are over. Where nobody can say which
        are under way, all stay."""
        try:
            tasks = self._tasks(project.key)
            if tasks is not None:
                self.shelf(project).keep_drafts([task.session for task in tasks])
        except (InvariantError, OSError) as exc:
            log_failure(exc)

    def _due(self, project: Project) -> Why | None:
        try:
            source = sources.landed(project.root)
        except NotReadable as exc:
            return exc.why
        shelf = self.shelf(project)
        record = shelf.record()
        shown = record.shown if shelf.edition() is not None else None
        failed = record.failed
        if failed is not None and failed.tools == source.tools \
                and not sources.changed(source, failed.of):
            if failed.of != source.of:
                shelf.still(source.of)
        elif shown is not None and failed is None and not sources.changed(source, shown.of):
            if shown.of != source.of:
                shelf.still(source.of)
            if self._lacks_words(project, shown.made_of):
                self._add(_Job(project, None))
        else:
            self._add(_Job(project, source))
        return None

    def _lacks_words(self, project: Project, made_of: str) -> bool:
        return (self.index.filled().get(project.key) != made_of
                and (project.key, made_of) not in self._unindexed and index.possible())

    def draft(self, project: Project, session: str, worktree: Path) -> Standing:
        """A session's documents as they stand, built when they are due: asked
        for by whoever opens them, and by nothing else."""
        try:
            source = sources.draft(project.root, worktree)
        except NotReadable as exc:
            return Standing(None, None, exc.why)
        record = self.shelf(project).record(session)
        failed = record.failed
        tried = failed is not None and (failed.of, failed.tools) == (source.of, source.tools)
        there = record.shown is not None and record.shown.of == source.of and failed is None \
            and self.shelf(project).edition(session) is not None
        if not tried and not there:
            self._add(_Job(project, source, session))
        return self.standing(project, session)

    def _add(self, job: _Job) -> None:
        """Queue ``job`` once: a newer one of the same documents takes the place
        of one that waits, and a draft somebody waits for goes first."""
        with self._lock:
            same = [(j.project.key, j.session) for j in self._jobs]
            ours = (job.project.key, job.session)
            if self._now == job:
                return
            if ours in same:
                self._jobs[same.index(ours)] = job
            elif job.session is not None:
                self._jobs.insert(0, job)
            else:
                self._jobs.append(job)
        self._wake.set()

    # -- what stands -----------------------------------------------------------

    def standing(self, project: Project, session: str | None = None) -> Standing:
        """What can be read now, and what is to be said beside it."""
        shelf = self.shelf(project)
        record = shelf.record(session)
        edition = shelf.edition(session)
        since = record.shown.since if record.shown and edition else None
        with self._lock:
            busy = [*self._jobs, *([self._now] if self._now else [])]
            making = any((j.project.key, j.session) == (project.key, session)
                         and j.source is not None for j in busy)
            without = self._without.get(project.key) if session is None else None
        why: Why | None = "making" if making else without
        if why is None and record.failed is not None:
            why = record.failed.why
        if why is None and edition is None:
            # Nothing has looked at it yet; the next look does.
            why = "making"
        return Standing(edition, since, why,
                        record.shown.made_of if record.shown and edition else None)

    # -- one build -------------------------------------------------------------

    def step(self) -> bool:
        """Make the first build that waits; whether there was one."""
        with self._lock:
            if self._closing or not self._jobs or self._now is not None:
                return False
            job = self._now = self._jobs.pop(0)
        try:
            if job.source is not None:
                self._make(job)
            if job.session is None:
                self._index(job.project)
        finally:
            with self._lock:
                self._now = None
        return True

    def _make(self, job: _Job) -> None:
        shelf = self.shelf(job.project)
        with self._alone() as folder:
            try:
                made = self._built(job, folder)
                shelf.put(made, job.source.of, self.clock(), job.session)
                if job.session is None:
                    shelf.keep_drawings(folder / "raw" / "images")
                    Looked(self._home, job.project.key).meet(shelf.edition(), self.clock())
            except (_Ended, OSError, InvariantError) as exc:
                # One the agent itself ended says nothing about the documents.
                if not self._closing:
                    why = exc.why if isinstance(exc, (_Ended, NotReadable)) else "unreadable"
                    detail = str(exc).replace(str(folder), "").strip()
                    shelf.failed(Failure(job.source.of, job.source.tools, why, detail,
                                         self.clock()), job.session)

    def _index(self, project: Project) -> None:
        """Put the words of what is shown into the index. The documents are
        there without them, so a failure is said in the log and no more."""
        shelf = self.shelf(project)
        shown, edition = shelf.record().shown, shelf.edition()
        if shown is None or edition is None or not self._lacks_words(project, shown.made_of):
            return
        ran = self._programs.run(
            [sys.executable, "-m", index.__name__, str(edition.folder), str(self.index.path),
             project.key, shown.made_of], self._root, _ours(), self._seconds)
        if ran.code != 0 and not self._closing:
            self._unindexed.add((project.key, shown.made_of))
            print("The words of a project’s documents could not be kept for searching:",
                  ran.said[-500:], file=sys.stderr, flush=True)

    def _built(self, job: _Job, folder: Path) -> Path:
        source, until = job.source, time.monotonic() + self._seconds
        copy, raw, made = folder / "copy", folder / "raw", folder / "made"
        for path in (copy, raw, made):
            path.mkdir()
        self._copy(job, folder, copy, until)
        srcdir = copy / source.folder
        env = _surroundings()
        self._run([str(source.python), str(DRIVER), str(srcdir), str(raw),
                   str(self.shelf(job.project).drawings)], srcdir, env, until,
                  # The driver says itself what stopped it.
                  gives=raw / "said.json")
        self._run([sys.executable, "-m", f"{__package__}.making", str(raw), str(made),
                   *self._history(job, folder, until)], folder, _ours(), until,
                  gives=made / "said.json", clean=True)
        return made

    def _history(self, job: _Job, folder: Path, until: float) -> list[str]:
        """The file with when each document last changed. A draft has not landed,
        and a page whose time nobody knows is read all the same."""
        if job.session is not None:
            return []
        file, top = folder / "history", job.source.top
        self._programs.run(sources.history(job.source, file), top, repository_env(top),
                           until - time.monotonic())
        return [str(file)] if file.is_file() else []

    def _copy(self, job: _Job, folder: Path, copy: Path, until: float) -> None:
        source = job.source
        if job.session is not None:
            sources.gather(source, copy)
            return
        for tree, place in sources.archives(source):
            file = folder / "archive.tar"
            self._run(["git", "archive", "--format=tar", "-o", str(file), tree], source.top,
                      repository_env(source.top), until, gives=file, clean=True)
            sources.unpack(file, copy / place)
            file.unlink()

    def _run(self, argv: list[str], cwd: Path, env: Mapping[str, str], until: float, *,
             gives: Path, clean: bool = False) -> None:
        ran = self._programs.run(argv, cwd, env, until - time.monotonic())
        if ran.code is None:
            raise _Ended("too-long", f"stopped after {self._seconds:g} seconds")
        if not gives.is_file() or (clean and ran.code != 0):
            raise _Ended("failed", ran.said or f"it ended with {ran.code}")

    @contextlib.contextmanager
    def _alone(self) -> Iterator[Path]:
        """The folder a build is made in, empty, and ours alone. It lies beside
        what is kept, so the finished build is renamed and not copied."""
        private_dir(self._root)
        folder = self._root / ".making"
        with open(self._root / ".making.lock", "a+") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            shutil.rmtree(folder, ignore_errors=True)
            private_dir(folder)
            try:
                yield folder
            finally:
                shutil.rmtree(folder, ignore_errors=True)

    # -- the agent's thread ----------------------------------------------------

    def start(self, every: float = LOOK_SECONDS) -> None:
        """Look and build in a thread of its own, until :meth:`close`."""
        self._thread = threading.Thread(target=self._work, args=(every,), daemon=True,
                                        name="documents")
        self._thread.start()

    def _work(self, every: float) -> None:
        while not self._closing:
            self._wake.clear()
            try:
                self.look()
                while self.step():
                    pass
            except Exception as exc:  # noqa: BLE001 - said, and tried again at the next look
                log_failure(exc)
            self._wake.wait(every)

    def close(self) -> None:
        """End the build that runs, if one does, and the thread, and wait ten
        seconds at most until it is over."""
        self._closing = True
        self._programs.stop()
        self._wake.set()
        if self._thread is not None:
            self._thread.join(timeout=10)
