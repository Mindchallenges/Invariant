"""What is kept of each project's documents, and what is said of it (ADR-045 D9,
I20).

::

    <oracle home>/oracle/documents/<the project's fingerprint>/
        state.json            what is shown, and what failed last
        drawings/             the drawings of the landed build, for the next one
        landed/<commit>/      the one landed build
        draft/<session>/      the drafts in use

All of it is derived and safe to delete: what is gone is built again. Each
build is an :class:`Edition`, a folder that is whole or not there: it is made
beside the others and renamed into its place, then ``state.json`` names it, and
only then does the one before it go. So whoever reads while a build lands
reads the old one or the new one; one who asks for a file of the old one after
that gets :class:`Gone`, and asks for the edition again.

:class:`Shelf` is a Repository (``patterns.rst#enterprise.repository``): it
hands out editions, and nobody else knows where they lie. The files are the
user's alone: documents are read by paired devices only.
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
from collections.abc import Collection, Iterable, Iterator, Mapping
from dataclasses import asdict, dataclass, fields
from pathlib import Path
from typing import Any

from ...core.errors import InvariantError, StateError
from ...core.store import JsonStore
from ..home import PRIVATE_FILE_MODE, private_dir
from .making import KEPT
from .needs import DescribedNeed, NeedHead, described, heads, pages_of
from .pages import Mark, Page, PartBody
from .why import Why

STATE = "state.json"
_NOT_HERE = "That page is not here any more."


class Gone(InvariantError):
    """What was asked for is not there: no such page, or a newer build took this
    one's place while it was read."""


@dataclass(frozen=True)
class Leaf:
    """A page in the book, by its place in the reading order."""

    name: str
    title: str
    #: How deep it lies: 0 for the front page.
    depth: int
    #: The caption of the table of contents it stands under.
    part: str | None
    #: No table of contents names it.
    loose: bool
    #: The same as long as every word of the page is.
    mark: str
    #: When a landed change last touched its file, ``None`` where nobody knows.
    changed: float | None
    #: Its file, named from the documents' folder, ``None`` where nobody knows.
    source: str | None


@dataclass(frozen=True)
class Book:
    """A project's documents: their title, and every page in reading order."""

    title: str
    front: str
    pages: tuple[Leaf, ...]


def _parsed(text: str) -> Any:
    try:
        return json.loads(text)
    except ValueError as exc:
        raise Gone(_NOT_HERE) from exc


def _number(files: Mapping[str, int], name: str) -> int:
    if name not in files:
        raise Gone("There is no such page in these documents.")
    return files[name]


class Edition:
    """One finished build, read from its folder."""

    def __init__(self, folder: Path) -> None:
        self.folder = folder

    def _read(self, name: str) -> str:
        try:
            return (self.folder / name).read_text(encoding="utf-8")
        except (OSError, ValueError) as exc:
            raise Gone(_NOT_HERE) from exc

    def _load(self, name: str) -> Any:
        return _parsed(self._read(name))

    def is_whole(self) -> bool:
        """Whether this build can be read by the invariant that asks."""
        try:
            return self._load("book.json").get("format") == KEPT
        except Gone:
            return False

    def book(self) -> Book:
        raw = self._load("book.json")
        names = tuple(field.name for field in fields(Leaf))
        return Book(raw["title"], raw["front"], tuple(
            Leaf(*(leaf[name] for name in names)) for leaf in raw["pages"]))

    def _files(self) -> dict[str, int]:
        """The number each page is kept under: a name comes from a request, so it
        is looked up and never made part of a path."""
        return {leaf["name"]: int(leaf["file"]) for leaf in self._load("book.json")["pages"]}

    def _file(self, name: str) -> int:
        return _number(self._files(), name)

    def page(self, name: str) -> Page:
        return Page.from_plain(self._load(f"pages/{self._file(name)}.json"))

    def part(self, name: str, number: int) -> PartBody:
        """The blocks of one part of the page ``name``, counted from 0."""
        return PartBody.from_plain(self._load(f"pages/{self._file(name)}.{int(number)}.json"))

    def marks(self, name: str) -> tuple[Mark, ...]:
        """The marks of the page ``name``, one for each of its blocks, in order."""
        (_, text), = self.marks_texts([name])
        return self.marks_in(text)

    def marks_texts(self, names: Iterable[str]) -> Iterator[tuple[str, str]]:
        """Each of these pages with its marks as they are written, for who reads many pages: the
        table of contents is read once for all of them."""
        files = self._files()
        for name in names:
            yield name, self._read(f"pages/{_number(files, name)}.marks.json")

    @staticmethod
    def marks_in(text: str) -> tuple[Mark, ...]:
        """The marks that ``text`` holds."""
        return tuple(map(Mark.from_plain, _parsed(text)))

    @property
    def needs_file(self) -> Path:
        """``needs.json``, for ``core/needs`` to read."""
        return self.folder / "needs.json"

    def needs(self) -> dict[str, NeedHead]:
        return heads(self._load("needs.json"))

    def places_of_needs(self) -> dict[str, str]:
        """Each need, and the page it is described on."""
        return pages_of(self._load("needs.json"))

    def described(self) -> tuple[DescribedNeed, ...]:
        """The needs as a view is asked of them."""
        return described(self._load("needs.json"))

    def said(self) -> Mapping[str, Any]:
        """The build's warnings, and what was left out over all pages."""
        return self._load("said.json")

    def image(self, name: str) -> bytes:
        """A picture by the name a page gives it."""
        stem, _, kind = name.partition(".")
        if not (stem.isascii() and stem.isalnum() and kind in ("png", "jpg", "gif", "webp")):
            raise Gone("There is no such picture in these documents.")
        try:
            return (self.folder / "images" / name).read_bytes()
        except OSError as exc:
            raise Gone("There is no such picture in these documents.") from exc


@dataclass(frozen=True)
class Failure:
    """A build that was tried and gave nothing. ``of`` is the commit or, for a
    draft, the files it was tried for, and ``tools`` the environment, so that it
    is tried again only when one of them is another."""

    of: str
    tools: str
    why: Why
    #: The build's own words, for the terminal and never for the page.
    detail: str
    at: float


@dataclass(frozen=True)
class Shown:
    """A build that can be read: what of, and since when it is shown."""

    #: The commit, or a draft's files, it was built from.
    made_of: str
    #: The newest commit it is also true of: nothing under the documents
    #: changed between the two.
    of: str
    since: float


@dataclass(frozen=True)
class Record:
    """One line of ``state.json``: what is shown, and the failure after it."""

    shown: Shown | None = None
    failed: Failure | None = None

    def to_plain(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_plain(cls, raw: Any) -> Record:
        try:
            return cls(Shown(**raw["shown"]) if raw["shown"] else None,
                       Failure(**raw["failed"]) if raw["failed"] else None)
        except (KeyError, TypeError):
            return cls()


def fingerprint(key: str) -> str:
    """A project's folder name: its key in the index is a path."""
    return hashlib.sha256(key.encode("utf-8", "surrogateescape")).hexdigest()[:16]


def forget_all_but(root: Path, keys: Collection[str]) -> None:
    """Delete what is kept under ``root`` of every project but these. Only a
    folder with a fingerprint's name is one of ours."""
    known = {fingerprint(key) for key in keys}
    for folder in root.iterdir() if root.is_dir() else ():
        name = folder.name
        if len(name) == 16 and set(name) <= set("0123456789abcdef") and name not in known:
            shutil.rmtree(folder, ignore_errors=True)


class Shelf:
    """The kept builds of one project. ``session`` is ``None`` for the landed
    documents, or whose draft is meant."""

    def __init__(self, root: Path, key: str) -> None:
        self.folder = root / fingerprint(key)
        self._store = JsonStore(self.folder, mode=PRIVATE_FILE_MODE)

    def record(self, session: str | None = None) -> Record:
        """What is said of the landed documents, or of a draft."""
        state = self._state()
        return Record.from_plain(state["landed"] if session is None
                                 else state["drafts"].get(session))

    def edition(self, session: str | None = None) -> Edition | None:
        """The build to read, ``None`` where there is none."""
        shown = self.record(session).shown
        edition = Edition(self._place(session, shown.made_of)) if shown else None
        return edition if edition is not None and edition.is_whole() else None

    def put(self, made: Path, of: str, now: float, session: str | None = None) -> None:
        """Show the build in the folder ``made``, which becomes ours."""
        place = self._place(session, of)
        private_dir(place.parent)
        if place.exists():
            # A draft built again, or what a crash left before it was named.
            old = place.with_name(f".old-{place.name}")
            shutil.rmtree(old, ignore_errors=True)
            os.replace(place, old)
        os.replace(made, place)
        self._say(Record(Shown(of, of, now)), session)
        for other in place.parent.iterdir():
            if other != place and (session is None or other.name.startswith(".old-")):
                shutil.rmtree(other, ignore_errors=True)

    def still(self, of: str) -> None:
        """Say the landed build is of the commit ``of`` too, and so is the
        failure after it: nothing they are made from changed."""
        record = self.record()
        shown = record.shown and Shown(record.shown.made_of, of, record.shown.since)
        failed = record.failed and Failure(**{**asdict(record.failed), "of": of})
        self._say(Record(shown, failed), None)

    @property
    def drawings(self) -> Path:
        """The drawings the landed build made, which the next need not make."""
        return self.folder / "drawings"

    def keep_drawings(self, images: Path) -> None:
        """Keep those the driver may take again, in place of the ones before."""
        new = self.folder / ".drawings"
        shutil.rmtree(new, ignore_errors=True)
        private_dir(new)
        for picture in images.glob("drawn-*.png"):
            shutil.copyfile(picture, new / picture.name)
        shutil.rmtree(self.drawings, ignore_errors=True)
        os.replace(new, self.drawings)

    def failed(self, failure: Failure, session: str | None = None) -> None:
        """Keep why nothing newer is shown, beside what is shown."""
        self._say(Record(self.record(session).shown, failure), session)

    def keep_drafts(self, sessions: Collection[str]) -> None:
        """Forget the drafts of every session but these."""
        state = self._state()
        over = set(state["drafts"]) - set(sessions)
        if over:
            for session in over:
                del state["drafts"][session]
            self._store.write(STATE, state)
        for session in over:
            shutil.rmtree(self._place(session, ""), ignore_errors=True)

    # -- the files -------------------------------------------------------------

    def _place(self, session: str | None, of: str) -> Path:
        if session is None:
            return self.folder / "landed" / of
        return self.folder / "draft" / fingerprint(session)

    def _state(self) -> dict[str, Any]:
        try:
            state = self._store.read(STATE)
        except StateError:
            state = None
        if not isinstance(state, dict) or state.get("format") != KEPT \
                or not isinstance(state.get("drafts"), dict):
            return {"format": KEPT, "landed": None, "drafts": {}}
        return state

    def _say(self, record: Record, session: str | None) -> None:
        state = self._state()
        if session is None:
            state["landed"] = record.to_plain()
        else:
            state["drafts"][session] = record.to_plain()
        private_dir(self.folder)
        self._store.write(STATE, state)
