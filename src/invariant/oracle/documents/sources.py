"""Where a project's documents are, and a copy of them to build from (ADR-045
D9, I20).

Where they are is asked of the ones that know it: the manifest, ``domains/docs``
and its environment. A build never runs in the project: the files of the main
branch's commit come out of git (``git archive``), those of a session's draft
out of its worktree, into a folder of ours. The project is only read, and what
a build leaves beside its sources, it leaves beside the copy. A draft is copied
too, so that an edit made while it builds changes nothing under it.

The whole project is copied and not its documents alone: a ``conf.py`` may read
what lies beside them.
"""

from __future__ import annotations

import os
import shutil
import tarfile
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

from ...core import git
from ...core import needs as needs_reader
from ...core.errors import InvariantError
from ...core.manifest import Manifest
from ...domains import docs
from .why import Why


class NotReadable(InvariantError):
    """A project whose documents cannot be read, and which reason it is."""

    def __init__(self, why: Why, detail: str = "") -> None:
        super().__init__(detail or why)
        self.why: Why = why


@dataclass(frozen=True)
class Source:
    """What one build is made from."""

    #: The checkout the files come from: the project's, its store's, or a
    #: session's worktree.
    top: Path
    #: The documents' folder in it, ``.`` for the whole.
    folder: str
    #: The project's own Python, which has its Sphinx.
    python: Path
    #: What the environment was made from.
    tools: str
    #: The commit; for a draft the fingerprint of its documents.
    of: str


def _documents(root: Path) -> tuple[Manifest, Path]:
    try:
        manifest = Manifest.locate(root)
    except InvariantError as exc:
        raise NotReadable("unreadable", str(exc)) from exc
    try:
        return manifest, docs.docs_project(manifest)
    except InvariantError as exc:
        raise NotReadable("no-documents", str(exc)) from exc


def _tools(srcdir: Path) -> tuple[Path, str]:
    """The environment beside the documents. One that is behind its list is
    used as it is: a page read with an older Sphinx is better than none."""
    env = docs.venv_state(srcdir)
    python = env.venv / "bin" / "python"
    if not python.is_file():
        raise NotReadable("no-tools", env.describe())
    return python, env.recorded or ""


def landed(root: Path) -> Source:
    """The documents of the project at ``root`` as they landed: those of the
    commit its main checkout is on, or its store's."""
    _, srcdir = _documents(root)
    python, tools = _tools(srcdir)
    top = git.toplevel(srcdir)
    of = git.resolve_commit(top, "HEAD") if top is not None else None
    if top is None or of is None:
        raise NotReadable("unreadable", "the documents are in no repository with a commit")
    if not srcdir.resolve().is_relative_to(top.resolve()):
        raise NotReadable("unreadable", "the documents’ folder leads out of its repository")
    folder = srcdir.resolve().relative_to(top.resolve()).as_posix()
    if not git.exists_at(top, of, f"{folder}/conf.py".removeprefix("./")):
        # Written and not landed yet.
        raise NotReadable("no-documents", "the commit holds no conf.py where the documents are")
    return Source(top, folder, python, tools, of)


def changed(source: Source, since: str) -> bool:
    """Whether anything under the documents is another in ``source`` than in the
    commit ``since``. Where git cannot say, something is."""
    if since == source.of:
        return False
    names = git.diff_names(source.top, since, source.of)
    if names is None or source.folder == ".":
        return names != []
    return any(name.startswith(f"{source.folder}/") for name in names)


def _touched(worktree: Path, main: str, folder: str) -> frozenset[str]:
    """The files under ``folder`` that are others in ``worktree`` than in the
    commit ``main`` it left from, committed or not, named from ``folder``."""
    under = f"{folder}/" if folder != "." else ""
    with git.without_optional_locks():
        names = [path.as_posix() for path in git.branch_files(worktree, main) or ()]
        names += git.changed_under(worktree, [folder]) or []
    return frozenset(name.removeprefix(under) for name in names if name.startswith(under))


def touched(root: Path, worktree: Path) -> frozenset[str]:
    """The files of the documents of the project at ``root`` that the task in
    ``worktree`` has changed, named from the documents' folder."""
    manifest, _ = _documents(root)
    mine, top = needs_reader.srcdir_of(manifest, tree=worktree), git.toplevel(worktree)
    main = git.resolve_commit(root, "HEAD")
    if mine is None or top is None or main is None or not mine.is_relative_to(top.resolve()):
        return frozenset()
    return _touched(worktree, main, mine.relative_to(top.resolve()).as_posix())


def draft(root: Path, worktree: Path) -> Source:
    """The documents of the project at ``root`` as the session in ``worktree``
    has them now. Refused where it changed none."""
    manifest, srcdir = _documents(root)
    python, tools = _tools(srcdir)
    mine = needs_reader.srcdir_of(manifest, tree=worktree)
    top = git.toplevel(worktree)
    main = git.resolve_commit(root, "HEAD")
    if mine is None or top is None or main is None or not mine.is_dir() \
            or not mine.is_relative_to(top.resolve()):
        # Documents kept in a store have no copy of their own in a worktree.
        raise NotReadable("unchanged")
    folder = mine.relative_to(top.resolve()).as_posix()
    if not _touched(worktree, main, folder):
        raise NotReadable("unchanged")
    return Source(top, folder, python, tools, needs_reader.tree_digest(mine))


# -- copies --------------------------------------------------------------------


def archives(source: Source) -> tuple[tuple[str, str], ...]:
    """What to ask ``git archive`` for, and where in the copy it goes: the
    commit, and its documents once more, since a project may tell git to leave
    those out of an archive (``export-ignore``)."""
    whole = ((source.of, "."),)
    return whole if source.folder == "." else (
        *whole, (f"{source.of}:{source.folder}", source.folder))


def history(source: Source, file: Path) -> list[str]:
    """What to ask git so that ``file`` says when each document last changed:
    a zero byte and the commit's time, then the files it touched, named from the
    documents' folder, newest commit first (:func:`~.making.touched`)."""
    return ["git", "-c", "core.quotePath=false", "log", "--format=format:%x00%ct", "--name-only",
            f"--relative={source.folder}" if source.folder != "." else "--relative",
            f"--output={file}", source.of, "--", source.folder]


def _inside(name: str) -> bool:
    path = PurePosixPath(name)
    return not path.is_absolute() and ".." not in path.parts and "\0" not in name


def _link(to: Path, links: Iterable[tuple[str, str]]) -> None:
    """Make the links last, so that nothing is ever written through one, and
    only those that stay inside the copy."""
    for name, target in links:
        path = to / name
        aim = os.path.normpath(os.path.join(os.path.dirname(name), target))
        if not os.path.isabs(target) and _inside(aim) and not os.path.lexists(path):
            path.parent.mkdir(parents=True, exist_ok=True)
            path.symlink_to(target)


def unpack(archive: Path, to: Path) -> None:
    """The files of a ``git archive`` into ``to``, and nothing outside it."""
    links = []
    with tarfile.open(archive) as held:
        for member in held:
            if not _inside(member.name):
                continue
            path = to / member.name
            if member.isdir():
                path.mkdir(parents=True, exist_ok=True)
            elif member.issym():
                links.append((member.name, member.linkname))
            elif member.isreg() and (data := held.extractfile(member)) is not None:
                path.parent.mkdir(parents=True, exist_ok=True)
                with open(path, "wb") as file:
                    shutil.copyfileobj(data, file)
    _link(to, links)


def _names(top: Path) -> Iterator[str]:
    for kind in ("tracked", "untracked"):
        names = git.files_under(top, ["."], kind=kind)
        if names is None:
            raise NotReadable("unreadable", "git cannot list the files of the worktree")
        yield from names


def gather(source: Source, to: Path) -> None:
    """The files of a worktree into ``to``: all git knows or would take. What
    it ignores is no part of a change; what was deleted is not there."""
    links = []
    for name in _names(source.top):
        path = source.top / name
        if path.is_symlink():
            links.append((name, os.readlink(path)))
        elif path.is_file() and _inside(name):
            (to / name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(path, to / name)
    _link(to, links)
