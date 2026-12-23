"""One counter per kind of record, shared by every worktree (ADR-046 D11).

An item's number and a decision record's were the highest one seen, plus one, seen in
the files of the worktree the command ran in. Two worktrees do not see each other's
files, so both gave the same number. ``numbers.json`` holds the last number given of
each kind, in the state root all worktrees of a repository share::

    {"BUG": 220, "DEC_ADR": 47, "IDEA": 102}

:func:`take` gives the next one: past that line, past the caller's own files and past
those in the main checkout, which has the base branch checked out. While a kind has no
line, the files of every worktree are read, so a number on an unlanded branch counts.
The files are read before the lock is taken, and the lock is free again before the
caller writes its record: a write that fails leaves a gap, never a number used twice.

A counter that cannot be read is refused. Taken for a new one it would begin again at
the highest number in sight, which an unlanded branch may have passed long ago.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path

from . import git
from .doclock import store_state
from .errors import StateError
from .store import JsonStore

#: The counter, in a state root or in a store's own folder. Its lock is
#: ``locks/numbers.lock`` there.
NUMBERS = "numbers.json"


@dataclass(frozen=True)
class Kind:
    """What is counted: a value the owner of a record makes for one number.

    ``name`` is the kind's line, the project's prefix included. ``record`` is its type in
    ``records``, which says whether a store keeps it. ``own`` is the highest number this
    checkout's files have spent, 0 for none. ``paths`` is where they lie, and ``spent``
    reads the numbers of a copy that lies elsewhere.
    """

    name: str
    record: str
    own: int
    paths: tuple[Path, ...]
    spent: Callable[[Path], Iterable[int]]

    def id(self, number: int) -> str:
        return f"{self.name}_{number:03d}"


def take(manifest, kind: Kind) -> int:
    """The next number of ``kind``, written down as given before it is returned."""
    store, root = _home(manifest, kind)
    known = _last(store, kind)
    seen = _seen(root, kind, everywhere=known is None)
    with store.lock(NUMBERS):
        last = _last(store, kind)
        if last is None and known is not None:
            raise StateError(
                f"the counter {store.root / NUMBERS} went away while a number was taken; "
                "no number was taken. Run the command again."
            )
        number = max(last or 0, seen) + 1
        store.write(NUMBERS, {**_lines(store), kind.name: number})
    return number


def following(manifest, kind: Kind) -> int:
    """The number :func:`take` would give now. Nothing is written."""
    store, root = _home(manifest, kind)
    last = _last(store, kind)
    return max(last or 0, _seen(root, kind, everywhere=last is None)) + 1


def _home(manifest, kind: Kind) -> tuple[JsonStore, Path]:
    """Where the kind's counter is kept, and the checkout its files lie in: the
    project's state root, or the store's own folder for a record a store keeps, since
    several repositories may use one store."""
    kept = (manifest.get("records") or {}).get(kind.record)
    if kept == "store" and manifest.store_root is not None:
        root = Path(manifest.store_root)
        return store_state(root), root
    return JsonStore(manifest.state_root), Path(manifest.root)


def _lines(store: JsonStore) -> Mapping[str, object]:
    """The counter as it is kept, empty when there is none."""
    try:
        lines = store.read(NUMBERS, {})
    except StateError as exc:
        raise _damaged(store, str(exc.__cause__ or exc)) from exc
    if not isinstance(lines, Mapping):
        raise _damaged(store, "it does not hold one line per kind")
    return lines


def _last(store: JsonStore, kind: Kind) -> int | None:
    """The last number given of ``kind``, ``None`` before the first."""
    lines = _lines(store)
    if kind.name not in lines:
        return None
    last = lines[kind.name]
    if isinstance(last, bool) or not isinstance(last, int) or last < 0:
        raise _damaged(store, f"its line {kind.name} is {last!r}, not a whole number")
    return last


def _damaged(store: JsonStore, why: str) -> StateError:
    return StateError(
        f"the counter {store.root / NUMBERS} cannot be read ({why}); no number was taken. "
        'Put it right by hand, one line per kind with the last number given ("BUG": 12). '
        "Or remove it: the next command then counts again from the files of every "
        "worktree, which misses a number given on a branch that has no worktree now."
    )


def _seen(root: Path, kind: Kind, *, everywhere: bool) -> int:
    """The highest number spent in the files looked at: this checkout's and the main
    checkout's, or every worktree's."""
    highest = kind.own
    for copy in _copies(root, kind, everywhere=everywhere):
        try:
            highest = max([highest, *kind.spent(copy)])
        except Exception as exc:  # whatever stopped it, the copy is unread
            raise StateError(
                f"{copy} cannot be read, and its numbers count ({exc}); no number was taken"
            ) from exc
    return highest


def _copies(root: Path, kind: Kind, *, everywhere: bool) -> list[Path]:
    """Where the same files lie in the other checkouts of the repository."""
    top = git.toplevel(root)
    if top is None:
        return []  # no repository, so no other checkout
    trees = git.worktrees(root)
    if not trees:
        raise StateError(
            f"git could not list the worktrees of {root}, whose numbers count; "
            "no number was taken"
        )
    top = top.resolve()
    inside = [path.resolve() for path in kind.paths]
    relative = [path.relative_to(top) for path in inside if path.is_relative_to(top)]
    return [
        tree.path / path
        for tree in trees if (everywhere or tree.is_main) and tree.path.resolve() != top
        for path in relative if (tree.path / path).exists()
    ]
