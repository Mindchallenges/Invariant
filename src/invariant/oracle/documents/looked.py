"""When the user last looked at a page, and what is new since (ADR-045 D10, I22).

``<oracle home>/web/looked/<the project's fingerprint>.json``, the user's alone:
for each page its marks as they were, how its needs stood, and when. It is a
record and nothing derived, so it lies beside what else the user did on the
page, and no build deletes it. There is one for the user and not one a device.

A project met for the first time is noted as seen whole (:meth:`Looked.meet`),
so nothing that was there already is called new. Where nothing is known,
nothing is new.

The file holds some megabytes and hundreds of pages may have changed, so it is
read once however many pages are asked about, and a page is compared again only
where its look, its marks or how a need on it stands is another
(DEC_ADR_050_I3).

:class:`Looked` is a Repository (``patterns.rst#enterprise.repository``). It
says what is new page by page; how many are shown is the page's question.
"""

from __future__ import annotations

import hashlib
import json
import threading
import time
from collections.abc import Callable, Hashable, Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from ..home import write_private
from .compare import Change, compare
from .kept import Edition, Leaf, fingerprint
from .needs import NeedHead
from .pages import Mark, written

FOLDER = Path("web") / "looked"
#: The shape of the file. One of another shape knows nothing.
FORMAT = 2
#: For so long after a change the file has no stamp to be known again by. No disk's clock ticks
#: more coarsely than in two seconds.
SETTLES_SECONDS = 2.0
#: Two devices may look at once. Only the web agent writes here, so its own
#: threads are all that must wait for each other.
_WRITING = threading.Lock()

#: What is said of a need here: the word it is called by, and how it stands.
_Named = tuple[str, str | None]


@dataclass(frozen=True)
class Look:
    """A page as it was when it was last looked at."""

    when: float
    #: The mark of the whole page, which tells at once that nothing changed.
    mark: str
    #: Its marks as they are kept. Most pages are as they were, and nobody asks for theirs.
    short: Sequence[Any]
    #: How each need drawn on it stood, by id.
    stood: Mapping[str, str | None] = field(default_factory=dict)

    @property
    def marks(self) -> tuple[Mark, ...]:
        return tuple(map(_long, self.short))

    def fingerprint(self, text: str) -> str:
        """The same for the same look beside the same ``text``."""
        said = written([self.when, self.mark, self.short, self.stood])
        return hashlib.sha256(f"{said}\n{text}".encode()).hexdigest()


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


def _needs_of(marks: Iterable[Mark]) -> set[str]:
    """The needs that are drawn on a page with these marks."""
    return {mark.place for mark in _every(marks) if mark.kind == "need" and mark.place is not None}


def _named(heads: Mapping[str, NeedHead], need: str) -> _Named | None:
    return (heads[need].word, heads[need].status) if need in heads else None


def _is_own(change: Change, now: Sequence[Mark]) -> bool:
    """Whether what changed is only what is said above a need's text."""
    return change.kind == "changed" and _at(now, change.at).kind == "need"


@dataclass(frozen=True)
class _Said:
    """What a comparison gave, with all it was made from: the look and the page's marks as one
    fingerprint, and what the page's needs are called and how they stand."""

    made_of: str
    needs: Mapping[str, _Named | None]
    what: str


class Looked:
    """The last looks at one project's documents, and what each comparison with one gave.

    Several threads may ask at once; what two of them make is the same.
    """

    def __init__(self, home: Path, project: str) -> None:
        self._file = home / FOLDER / f"{fingerprint(project)}.json"
        #: By page, those alone that are not as they were.
        self._said: Mapping[str, _Said] = {}

    @property
    def stamp(self) -> Hashable | None:
        """Another whenever a look was noted, for who keeps an answer. ``None`` where nothing is
        known, and for a moment after each change: a disk may give the next one the same time."""
        try:
            found = self._file.stat()
        except OSError:
            return None
        if time.time() - max(found.st_mtime, found.st_ctime) < SETTLES_SECONDS:
            return None
        return found.st_ino, found.st_size, found.st_mtime_ns, found.st_ctime_ns

    def looks(self) -> dict[str, Look]:
        """The last look at each page, by the page, from one read of the file."""
        return {page: Look(raw["when"], raw["mark"], raw["marks"], raw["stood"])
                for page, raw in self._pages().items()}

    def meet(self, edition: Edition, now: float) -> None:
        """Note every page as seen, where nothing of this project is known."""
        with _WRITING:
            if not self._pages():
                self._say(self._as_it_is(edition, edition.book().pages, now))

    def saw(self, edition: Edition, page: str, now: float) -> None:
        """Note that ``page`` was looked at as it is in ``edition``."""
        noted = self._as_it_is(edition, [leaf for leaf in edition.book().pages if leaf.name == page], now)
        if noted:
            with _WRITING:
                self._say({**self._pages(), **noted})

    def news(self, edition: Edition,
             heads: Callable[[], Mapping[str, NeedHead]] | None = None) -> tuple[News, ...]:
        """The pages of ``edition`` that are not as they were, the newest first. ``heads`` gives
        its needs, where somebody has read them already."""
        looks = self.looks()
        if not looks:
            return ()
        leaves = edition.book().pages
        others = [leaf.name for leaf in leaves if leaf.name in looks and looks[leaf.name].mark != leaf.mark]
        needs = (heads or edition.needs)() if others else {}
        self._said = said = {page: self._compared(page, looks[page], text, needs)
                             for page, text in edition.marks_texts(others)}
        found = [News(leaf.name, leaf.title,
                      said[leaf.name].what if leaf.name in said else "new page", leaf.changed)
                 for leaf in leaves if leaf.name in said or leaf.name not in looks]
        return tuple(sorted(found, key=lambda news: -(news.when or 0)))

    def _compared(self, page: str, look: Look, text: str, heads: Mapping[str, NeedHead]) -> _Said:
        """What changed on ``page`` since ``look``, now that its marks are ``text``."""
        made_of = look.fingerprint(text)
        before = self._said.get(page)
        if before is not None and before.made_of == made_of \
                and all(_named(heads, need) == named for need, named in before.needs.items()):
            return before
        marks = Edition.marks_in(text)
        return _Said(made_of, {need: _named(heads, need) for need in _needs_of(marks)},
                     what_changed(look, marks, heads))

    @staticmethod
    def _as_it_is(edition: Edition, leaves: Iterable[Leaf], now: float) -> dict[str, dict[str, Any]]:
        """These pages of ``edition`` as looks at them, by the page."""
        seen = {leaf.name: leaf.mark for leaf in leaves}
        heads, noted = edition.needs() if seen else {}, {}
        for page, text in edition.marks_texts(seen):
            marks = Edition.marks_in(text)
            noted[page] = {"when": now, "mark": seen[page], "marks": [_short(m) for m in marks],
                           "stood": {need: heads[need].status for need in sorted(_needs_of(marks))
                                     if need in heads}}
        return noted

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
