"""A few files written and committed on their own in the main checkouts they lie
in (ADR-045 I17, I19B).

For whoever changes a project from outside of a task: a setting
(``domains/settingplaces``), a house rule (``guidelines ... --commit``). Which
checkout a path lies in, why nothing can be written there now, the commit, and
every file put back where one is refused.

Why not is a fact (:data:`Blocked`); its words are the caller's, and so are the
lock and what is written. Functions, so no pattern is named: what commits is the
``RecordCommitter`` they are handed, and who holds a store's documents says the
``admit`` they are handed.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping
from pathlib import Path
from typing import Literal

from ..core import git
from ..core.errors import InvariantError
from ..core.textfile import read_exact, write_exact
from .recordcommit import RecordCommitter

#: Why nothing can be written there now: a file has changes nobody has kept; a merge, a
#: rebase or another git command is under way; git gives no answer, or there is none;
#: somebody has the documents; a path lies in a session's worktree.
Blocked = Literal["unsaved", "under-way", "unanswered", "held", "worktree"]

#: Raises where the documents these paths are in are somebody else's now.
Admit = Callable[[list[Path]], None]


#: A path, the checkout it lies in, and whether that is a worktree beside the main one; each
#: ``None`` where git cannot say or there is none.
_Home = tuple[Path, Path | None, bool | None]


def _homes(paths: Iterable[Path]) -> list[_Home]:
    """Where each path lies. Git is asked about a folder once, however many are in it."""
    known: dict[Path, tuple[Path | None, bool | None]] = {}
    homes = []
    for path in (Path(one).resolve() for one in paths):
        folder = next(one for one in path.parents if one.is_dir())
        if folder not in known:
            top = git.toplevel(folder)
            known[folder] = (None, None) if top is None else (
                top.resolve(), git.in_linked_worktree(top))
        homes.append((path, *known[folder]))
    return homes


def _by_checkout(homes: Iterable[_Home]) -> dict[Path, list[str]]:
    found: dict[Path, list[str]] = {}
    for path, top, linked in homes:
        if top is not None and linked is False:
            found.setdefault(top, []).append(path.relative_to(top).as_posix())
    return found


def checkouts(paths: Iterable[Path]) -> dict[Path, list[str]]:
    """The main checkouts ``paths`` lie in, each with its own of them, in their order.
    A path in a worktree, or in no repository, is in none."""
    return _by_checkout(_homes(paths))


def blocked(paths: Iterable[Path], admit: Admit | None = None) -> Blocked | None:
    """Why ``paths`` cannot be written and committed now, ``None`` where they can."""
    paths = [Path(path) for path in paths]
    if admit is not None:
        try:
            admit(paths)
        except InvariantError:
            return "held"
    homes = _homes(paths)
    linked = [one for _path, _top, one in homes]
    if any(linked):
        return "worktree"
    if None in linked:
        return "unanswered"
    for top, own in _by_checkout(homes).items():
        under_way, changed = git.under_way(top), git.changed_under(top, own)
        if under_way is None or changed is None:
            return "unanswered"
        if under_way:
            return "under-way"
        if changed:
            return "unsaved"
    return None


def committed(
    paths: Iterable[Path], message: str, committer: Callable[[Path], RecordCommitter]
) -> str | None:
    """Commit ``paths``, a repository at a time, in their order, so a log is kept
    before what rests on it. Why one was refused, ``None`` once all are in."""
    for top, own in checkouts(paths).items():
        said = committer(top).commit([top / rel for rel in own], message)
        if said is not None:
            return said
    return None


def written(
    files: Mapping[Path, str | None], message: str,
    committer: Callable[[Path], RecordCommitter],
) -> str | None:
    """Write ``files``, each its whole text or ``None`` for one that goes, and commit
    them, one commit for each repository. ``None`` once they are in, else why a commit was
    refused, with every file as it was.

    ``blocked`` is asked first: a file put back is committed as it was, in a repository
    that took its part already too, and so nothing of the change stays, staged or kept.
    """
    before = {path: read_exact(path) for path in files}
    try:
        _put(files)
        said = committed(files, message, committer)
    except BaseException:
        _put(before)
        raise
    if said is not None:
        _put(before)
        for top, own in checkouts(files).items():
            committer(top).commit([top / rel for rel in own], f"Taken back: {message}")
    return said


def _put(files: Mapping[Path, str | None]) -> None:
    for path, text in files.items():
        if text is not None:
            write_exact(path, text)
            continue
        path.unlink(missing_ok=True)
        if path.parent.is_dir() and not any(path.parent.iterdir()):
            path.parent.rmdir()
