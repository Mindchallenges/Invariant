"""The words of every project's landed documents, kept to be searched (ADR-045
D10, I22).

One SQLite file, ``<oracle home>/oracle/documents/search.sqlite``, derived like
all beside it: gone, broken or of another shape, it is made again. It is filled
by a program of its own after a landed build::

    python -m invariant.oracle.documents.index <edition> <file> <project> <commit>

at low priority and inside the build's time limit. One project's rows are
replaced in one transaction, and the file keeps its changes beside it until
then (``WAL``), so whoever searches meanwhile reads the old rows.

**A row** is a place with something to say: a block of a page, or a point of a
list in a need, which would else be lost in a decision of forty points. It
has three texts that count differently: the ``title`` of the need or of the
page, the nearest ``heading``, and its own ``text``. The table ``row`` holds
them as the page has them, ``words`` only finds them; ``spelling`` holds every
word by its :func:`~.words.key`, and ``name`` what a need and a page are called.

:class:`Index` is a Repository (``patterns.rst#enterprise.repository``); how it
is asked is :mod:`.search`'s.
"""

from __future__ import annotations

import contextlib
import os
import sqlite3
import sys
from collections.abc import Collection, Iterator
from dataclasses import astuple, dataclass
from pathlib import Path

from ..home import PRIVATE_FILE_MODE, private_dir
from .kept import Edition
from .needs import NeedHead
from .pages import Page
from .tree import Node
from .words import key, plain, tokens

FILE = "search.sqlite"
#: The shape of the file and of what its words are made by. Another is made again.
SHAPE = 1
#: How long one waits for another that writes.
_PATIENCE = 30.0

_SCHEMA = """
CREATE TABLE row(id INTEGER PRIMARY KEY, project TEXT, page TEXT, part INTEGER, block INTEGER,
                 place TEXT, need TEXT, title TEXT, heading TEXT, text TEXT);
CREATE INDEX row_of ON row(project, page);
CREATE VIRTUAL TABLE words USING fts5(title, heading, text, content='',
                                      tokenize="unicode61 remove_diacritics 2");
CREATE VIRTUAL TABLE vocabulary USING fts5vocab(words, 'row');
CREATE TABLE spelling(key TEXT, word TEXT, PRIMARY KEY(key, word)) WITHOUT ROWID;
CREATE TABLE page(project TEXT, page TEXT, title TEXT, PRIMARY KEY(project, page)) WITHOUT ROWID;
CREATE TABLE name(name TEXT, project TEXT, page TEXT, part INTEGER, block INTEGER, place TEXT,
                  need TEXT);
CREATE INDEX name_of ON name(name);
CREATE TABLE filled(project TEXT PRIMARY KEY, made_of TEXT) WITHOUT ROWID;
"""


@dataclass(frozen=True)
class Row:
    """A place with something to say."""

    page: str
    part: int
    block: int
    place: str | None
    need: str | None
    title: str
    heading: str
    text: str


def possible() -> bool:
    """Whether this Python's SQLite can search texts at all."""
    with contextlib.closing(sqlite3.connect(":memory:")) as memory:
        try:
            memory.execute("CREATE VIRTUAL TABLE t USING fts5(x)")
        except sqlite3.OperationalError:
            return False
    return True


def named(text: str) -> str:
    """``text`` as a need or a page is looked up by its name."""
    return " ".join(key(token.folded) for token in tokens(text))


def _need_rows(node: Node, head: NeedHead) -> Iterator[tuple[str, str]]:
    """A need as rows: what is said above it with its text, then each point of
    a list in it; each with the place it can be reached by."""
    points = [item for part in node.nodes if part.kind == "list" for item in part.nodes]
    rest = " ".join(part.words() for part in node.nodes if part.kind != "list")
    said = [head.word, head.id, head.status or "", *head.fields.values(), rest]
    yield head.id, " ".join(part for part in said if part)
    for point in points:
        yield next(iter(point.places), head.id), point.words()


def rows_of(edition: Edition, page: Page) -> Iterator[Row]:
    """The rows of one page, in its order."""
    heading, titles = "", {}
    for number in range(len(page.parts)):
        part = edition.part(page.name, number)
        for block, held in enumerate(part.blocks, page.parts[number].first):
            node = held.node
            if node.kind == "heading":
                heading = node.words()
                titles[held.section] = heading
            head = part.needs.get(node.has.get("need", "")) if node.kind == "need" else None
            above = titles.get(held.section, heading)
            if head is not None:
                for place, text in _need_rows(node, head):
                    yield Row(page.name, number, block, place, head.id, head.title, above, text)
                continue
            text = "" if node.kind == "heading" else node.words()
            if text or node.kind == "heading":
                yield Row(page.name, number, block, held.place or held.section, None, page.title,
                          above, text)


class Index:
    """The index as it is kept. Nothing it does raises for a file that cannot be
    read: such a one is empty, and filling it makes it again."""

    def __init__(self, path: Path) -> None:
        self.path = path

    def filled(self) -> dict[str, str]:
        """Each project in it, and the commit its rows are of."""
        try:
            with contextlib.closing(self.read()) as opened:
                return dict(opened.execute("SELECT project, made_of FROM filled"))
        except (sqlite3.Error, FileNotFoundError):
            return {}

    def read(self) -> sqlite3.Connection:
        """The index to be asked and not written. Raises ``FileNotFoundError``
        where there is none of this shape."""
        if not self.path.is_file():
            raise FileNotFoundError(self.path.name)
        opened = sqlite3.connect(f"{self.path.absolute().as_uri()}?mode=ro", uri=True, timeout=2)
        try:
            shape, = opened.execute("PRAGMA user_version").fetchone()
        except sqlite3.Error:
            opened.close()
            raise
        if shape != SHAPE:
            opened.close()
            raise FileNotFoundError(self.path.name)
        return opened

    def fill(self, project: str, made_of: str, edition: Edition) -> None:
        """Put ``edition``'s rows in the place of the project's, all or none."""
        with self._write() as opened:
            self._forget(opened, project)
            for leaf in edition.book().pages:
                page = edition.page(leaf.name)
                opened.execute("INSERT INTO page VALUES(?, ?, ?)", (project, page.name, page.title))
                names = {named(page.title): None, named(page.name): None}
                opened.executemany("INSERT INTO name VALUES(?, ?, ?, 0, 0, NULL, NULL)",
                                   [(name, project, page.name) for name in names if name])
                self._put(opened, project, rows_of(edition, page))
            opened.execute("INSERT INTO filled VALUES(?, ?)", (project, made_of))
            self._spell(opened)

    def forget_all_but(self, projects: Collection[str]) -> None:
        """Drop the rows of every project but these."""
        over = set(self.filled()) - set(projects)
        if over:
            with self._write() as opened:
                for project in over:
                    self._forget(opened, project)
                self._spell(opened)

    # -- rows ------------------------------------------------------------------

    @staticmethod
    def _put(opened: sqlite3.Connection, project: str, rows: Iterator[Row]) -> None:
        seen = set()
        for row in rows:
            at = opened.execute(
                "INSERT INTO row(project, page, part, block, place, need, title, heading, text)"
                " VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?)", (project, *astuple(row))).lastrowid
            opened.execute("INSERT INTO words(rowid, title, heading, text) VALUES(?, ?, ?, ?)",
                           (at, plain(row.title), plain(row.heading), plain(row.text)))
            if row.need is not None and row.need not in seen:
                seen.add(row.need)
                opened.executemany(
                    "INSERT INTO name VALUES(?, ?, ?, ?, ?, ?, ?)",
                    [(name, project, row.page, row.part, row.block, row.need, row.need)
                     for name in {named(row.need), named(row.title)} if name])

    @staticmethod
    def _forget(opened: sqlite3.Connection, project: str) -> None:
        # The words are told what they held: they keep no text of their own.
        for at, *texts in opened.execute(
                "SELECT id, title, heading, text FROM row WHERE project = ?", (project,)).fetchall():
            opened.execute("INSERT INTO words(words, rowid, title, heading, text)"
                           " VALUES('delete', ?, ?, ?, ?)", (at, *map(plain, texts)))
        for table in ("row", "page", "name", "filled"):
            opened.execute(f"DELETE FROM {table} WHERE project = ?", (project,))

    @staticmethod
    def _spell(opened: sqlite3.Connection) -> None:
        words = [word for word, in opened.execute("SELECT term FROM vocabulary")]
        opened.execute("DELETE FROM spelling")
        opened.executemany("INSERT INTO spelling VALUES(?, ?)", [(key(word), word) for word in words])

    # -- the file --------------------------------------------------------------

    @contextlib.contextmanager
    def _write(self) -> Iterator[sqlite3.Connection]:
        with contextlib.closing(self._opened()) as opened:
            opened.execute("BEGIN IMMEDIATE")
            try:
                yield opened
            except BaseException:
                opened.rollback()
                raise
            opened.commit()

    def _opened(self) -> sqlite3.Connection:
        """The file, made where it is not there or cannot be used."""
        private_dir(self.path.parent)
        try:
            return self._as_ours()
        except sqlite3.OperationalError:
            # Another writes, or the disk is full: nothing is wrong with the file.
            raise
        except sqlite3.DatabaseError:
            for end in ("", "-wal", "-shm"):
                self.path.with_name(self.path.name + end).unlink(missing_ok=True)
            return self._as_ours()

    def _as_ours(self) -> sqlite3.Connection:
        # Made owner-only before SQLite opens it; what it lays beside it is as this.
        os.close(os.open(self.path, os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW, PRIVATE_FILE_MODE))
        opened = sqlite3.connect(self.path, timeout=_PATIENCE, isolation_level=None)
        try:
            shape, = opened.execute("PRAGMA user_version").fetchone()
            tables, = opened.execute("SELECT count(*) FROM sqlite_master").fetchone()
            if tables and shape != SHAPE:
                raise sqlite3.DatabaseError("another shape")
            if not tables:
                opened.execute("PRAGMA journal_mode = WAL")
                opened.executescript(f"BEGIN; {_SCHEMA} PRAGMA user_version = {SHAPE}; COMMIT;")
        except BaseException:
            opened.close()
            raise
        return opened


def main(argv: list[str]) -> int:
    folder, path, project, made_of = argv
    Index(Path(path)).fill(project, made_of, Edition(Path(folder)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
