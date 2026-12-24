"""When the user last looked at a page, and what is new since (ADR-045 D10, I22).

``<oracle home>/web/looked/<the project's fingerprint>.json``, the user's alone:
for each page its marks as they were, how its needs stood, and when. It is a
record and nothing derived, so it lies beside what else the user did on the
page, and no build deletes it. There is one for the user and not one a device.

A project met for the first time is noted as seen whole (:meth:`Looked.meet`),
so nothing that was there already is called new. Where nothing is known,
nothing is new.

:class:`Looked` is a Repository (``patterns.rst#enterprise.repository``). It
says what is new page by page; how many are shown is the page's question.
"""

from __future__ import annotations

import json
import threading
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from ..home import write_private
from .compare import Change, compare
from .kept import Edition, fingerprint
from .needs import NeedHead
from .pages import Mark, written

FOLDER = Path("web") / "looked"
#: The shape of the file. One of another shape knows nothing.
FORMAT = 2
#: Two devices may look at once. Only the web agent writes here, so its own
#: threads are all that must wait for each other.
_WRITING = threading.Lock()


@dataclass(frozen=True)
class Look:
    """A page as it was when it was last looked at."""

    when: float
    #: The mark of the whole page, which tells at once that nothing changed.
    mark: str
    marks: tuple[Mark, ...]
    #: How each need drawn on it stood, by id.
    stood: Mapping[str, str | None] = field(default_factory=dict)


@dataclass(frozen=True)
class News:
    """A page that is not as it was: what changed on it, and since when."""

    page: str
    title: str
    #: In a few words: "new page", "decision accepted", "2 points added".
    what: str
    when: float | None


def _every(marks: Iterable[Mark]) -> Iterable[Mark]:
    waiting = list(marks)
    while waiting:
        mark = waiting.pop()
        yield mark
        waiting += mark.points


def _short(mark: Mark) -> list[Any]:
    """A mark as short as it gets: a project has some twenty thousand, and they
    are read whenever its documents are listed."""
    return [mark.kind, mark.mark, mark.place, mark.own, mark.like,
            [_short(point) for point in mark.points]]


def _long(raw: Sequence[Any]) -> Mark:
    kind, mark, place, own, like, points = raw
    return Mark(kind, mark, place, own, tuple(map(_long, points)), like)


def _at(marks: Sequence[Mark], way: tuple[int, ...]) -> Mark:
    mark = marks[way[0]]
    for number in way[1:]:
        mark = mark.points[number]
    return mark


def what_changed(look: Look, now: Sequence[Mark], heads: Mapping[str, NeedHead]) -> str:
    """The kind of change, the first that holds: a need that was not there, only
    how one stands, only points more, anything else."""
    changes = compare(look.marks, now)
    added = [_at(now, change.at) for change in changes if change.kind == "new"]
    for mark in added:
        if mark.kind == "need" and mark.place not in look.stood and mark.place in heads:
            return f"new {heads[mark.place].word.lower()}"
    needs = [mark for change in changes if _is_own(change, now) for mark in [_at(now, change.at)]]
    stands = [heads[mark.place] for mark in needs
              if mark.place in heads and heads[mark.place].status
              and heads[mark.place].status != look.stood.get(mark.place)]
    if stands and len(needs) == len(changes):
        return f"{stands[0].word.lower()} {stands[0].status}"
    points = [mark for mark in added if mark.kind == "item"]
    if points and len(points) + len(needs) == len(changes):
        return f"{len(points)} point{'s' if len(points) > 1 else ''} added"
    return "changed"


def _is_own(change: Change, now: Sequence[Mark]) -> bool:
    """Whether what changed is only what is said above a need's text."""
    return change.kind == "changed" and _at(now, change.at).kind == "need"


class Looked:
    """The last looks at one project's documents."""

    def __init__(self, home: Path, project: str) -> None:
        self._file = home / FOLDER / f"{fingerprint(project)}.json"

    @property
    def stamp(self) -> int | None:
        """Another number whenever a look was noted, for who keeps an answer."""
        try:
            return self._file.stat().st_mtime_ns
        except OSError:
            return None

    def last(self, page: str) -> Look | None:
        """The last look at ``page``."""
        raw = self._pages().get(page)
        if raw is None:
            return None
        return Look(raw["when"], raw["mark"], tuple(map(_long, raw["marks"])), raw["stood"])

    def meet(self, edition: Edition, now: float) -> None:
        """Note every page as seen, where nothing of this project is known."""
        with _WRITING:
            if not self._pages():
                heads = edition.needs()
                self._say({leaf.name: self._look(edition, leaf.name, leaf.mark, heads, now)
                           for leaf in edition.book().pages})

    def saw(self, edition: Edition, page: str, now: float) -> None:
        """Note that ``page`` was looked at as it is in ``edition``."""
        for leaf in edition.book().pages:
            if leaf.name == page:
                look = self._look(edition, page, leaf.mark, edition.needs(), now)
                with _WRITING:
                    self._say({**self._pages(), page: look})

    def news(self, edition: Edition) -> tuple[News, ...]:
        """The pages of ``edition`` that are not as they were, the newest first."""
        pages = self._pages()
        if not pages:
            return ()
        book, heads = edition.book(), None
        found = []
        for leaf in book.pages:
            if leaf.name not in pages:
                found.append(News(leaf.name, leaf.title, "new page", leaf.changed))
            elif pages[leaf.name]["mark"] != leaf.mark:
                heads = edition.needs() if heads is None else heads
                look = self.last(leaf.name)
                what = what_changed(look, edition.marks(leaf.name), heads) if look else "changed"
                found.append(News(leaf.name, leaf.title, what, leaf.changed))
        return tuple(sorted(found, key=lambda news: -(news.when or 0)))

    @staticmethod
    def _look(edition: Edition, page: str, mark: str, heads: Mapping[str, NeedHead],
              now: float) -> dict[str, Any]:
        marks = edition.marks(page)
        needs = {m.place for m in _every(marks) if m.kind == "need" and m.place in heads}
        return {"when": now, "mark": mark, "marks": [_short(m) for m in marks],
                "stood": {need: heads[need].status for need in sorted(filter(None, needs))}}

    # -- the file --------------------------------------------------------------

    def _pages(self) -> dict[str, dict[str, Any]]:
        try:
            raw = json.loads(self._file.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}
        if not isinstance(raw, dict) or raw.get("format") != FORMAT:
            return {}
        return raw["pages"]

    def _say(self, pages: Mapping[str, Any]) -> None:
        write_private(self._file, written({"format": FORMAT, "pages": pages}).encode("utf-8"))
