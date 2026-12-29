"""Asking the index (ADR-045 D10, I22).

**What is typed** becomes :func:`terms`. Words apart must all be in one row;
if no row has them, in one page. Words in quotation marks are one phrase, and
so are the pieces of code: ``oracle.chain.hours`` is three words in that order,
as the text holds it. The last word also finds longer ones, from three letters
on. Nothing typed reaches SQLite as its query language: a query is made of our
own words and quotation marks around letters and digits.

**The order.** First what was named: the need or page whose id or whole title
was typed. Then ``bm25``, the title counted eight times and the heading three;
a page stands by its best row, a tie by more places. A **place** is what a tap
leads to, so several points of one need are one place.

**A book is one row** where more than :data:`APART` of its pages have the words
(guideline 3): they are counted, and lie in the row for whoever opens it.

What a row shows is the page's own words with what was found told apart, as
pieces and never as markup. Nothing here writes; no pattern is named.
"""

from __future__ import annotations

import contextlib
import sqlite3
import time
from collections.abc import Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass, field, replace
from itertools import islice
from pathlib import Path
from typing import Literal

from ...core.errors import InvariantError
from . import index
from .index import Index, named
from .words import Token, key, tokens

#: The most that is read of what is typed, in letters and in words, and the
#: fewest letters from which the last word finds longer ones.
MAX_TYPED = 200
MAX_WORDS = 12
LONGER = 3
#: The most pages of one book that are a row each, and the most rows held.
APART = 3
MAX_ROWS = 50
#: How long a search may take, in seconds, and an excerpt be, in letters.
SECONDS = 2.0
EXCERPT = 160
#: How many ways to spell a phrase, or a word that is begun, are asked for.
_SPELLINGS = 60

_QUOTES = {'"': '"', "“": "”", "„": "“", "«": "»", "»": "«"}
#: How much a word counts in the title, in the heading and in the text.
_WEIGHTS = "8.0, 3.0, 1.0"


class NotPossible(InvariantError):
    """There is no answer, and which reason it is."""

    def __init__(self, why: Literal["no-module", "no-index", "too-long"]) -> None:
        super().__init__(why)
        self.why = why


@dataclass(frozen=True)
class Term:
    """Words that must stand together, in this order. ``longer`` lets the last
    be the beginning of one."""

    words: tuple[str, ...]
    longer: bool = False


@dataclass(frozen=True)
class Piece:
    """A run of a page's own words, found or around what was found."""

    text: str
    found: bool


@dataclass(frozen=True)
class Hit:
    """A page with what was typed, by its best place."""

    project: str
    page: str
    title: str
    need: str | None
    place: str | None
    heading: str
    part: int
    block: int
    #: How many places of the page have it.
    places: int
    #: It is what was typed: its id, its name or its whole title.
    named: bool
    pieces: tuple[Piece, ...]


@dataclass(frozen=True)
class FoundRow:
    """A row of the answer: one page, or a book with more than a few."""

    project: str
    places: int
    pages: int
    hits: tuple[Hit, ...]


@dataclass(frozen=True)
class Found:
    """The answer: its rows, and how many pages and places there are in all."""

    rows: tuple[FoundRow, ...] = ()
    pages: int = 0
    places: int = 0


# -- what is typed -------------------------------------------------------------


def _pieces_typed(typed: str) -> Iterator[tuple[str, bool]]:
    """What is in quotation marks, and what stands apart, in order."""
    at = 0
    while at < len(typed):
        close = _QUOTES.get(typed[at])
        end = typed.find(close, at + 1) if close is not None else -1
        if end > 0:
            yield typed[at + 1:end], True
            at = end + 1
            continue
        start = at
        at += 1
        while at < len(typed) and not typed[at].isspace() and typed[at] not in _QUOTES:
            at += 1
        yield typed[start:at], False


def terms(typed: str) -> tuple[Term, ...]:
    """``typed`` as what must be found."""
    found: list[Term] = []
    count, last = 0, False
    for piece, quoted in _pieces_typed(typed[:MAX_TYPED]):
        words = tuple(token.folded for token in tokens(piece))[:MAX_WORDS - count]
        if words:
            found.append(Term(words))
            count, last = count + len(words), quoted
    if found and not last and len(found[-1].words[-1]) >= LONGER:
        found[-1] = replace(found[-1], longer=True)
    return tuple(found)


@dataclass(frozen=True)
class _Asked:
    """A term with the spellings the index has of each word of it."""

    term: Term
    spelled: tuple[frozenset[str], ...]

    def fits(self, at: int, word: str) -> bool:
        return word in self.spelled[at] or (
            self.term.longer and at == len(self.spelled) - 1 and word.startswith(self.term.words[at]))

    def query(self) -> str:
        """The term in SQLite's words: each way to spell it, quoted."""
        ways: list[tuple[str, ...]] = [()]
        for spellings in self.spelled[:-1]:
            ways = [(*way, word) for way in ways for word in sorted(spellings)][:_SPELLINGS]
        last = self.term.words[-1]
        # What begins as it was typed is asked for once: a word asked for twice
        # would count twice.
        ends = [f'{word}"' for word in sorted(self.spelled[-1])
                if not (self.term.longer and word.startswith(last))]
        ends += [f'{last}" *'] if self.term.longer else []
        asked = [f'"{" ".join((*way, end))}' for way in ways for end in ends]
        return f"({' OR '.join(asked[:_SPELLINGS * 2])})"


def _asked(opened: sqlite3.Connection, term: Term) -> _Asked:
    spelled = []
    for at, word in enumerate(term.words):
        spellings = {word, *(other for other, in opened.execute(
            "SELECT word FROM spelling WHERE key = ? LIMIT ?", (key(word), _SPELLINGS)))}
        if term.longer and at == len(term.words) - 1 and not word.endswith(("ae", "oe", "ue")):
            # "pruf" is begun like "pruefung" too. After "ue" it is not known
            # yet whether that is one letter: "true" is no beginning of "trust".
            begun = key(word)
            spellings |= {other for other, in opened.execute(
                "SELECT word FROM spelling WHERE key >= ? AND key < ? LIMIT ?",
                (begun, begun + "\U0010ffff", _SPELLINGS))}
        spelled.append(frozenset(spellings))
    return _Asked(term, tuple(spelled))


# -- what is found -------------------------------------------------------------


@dataclass
class _Page:
    """A page while its rows are gathered: the best of them, and its places."""

    best: int
    rank: float
    places: set[str | None] = field(default_factory=set)


_SELECT = f"""SELECT row.id, bm25(words, {_WEIGHTS}), row.project, row.page, row.place, row.need
FROM words JOIN row ON row.id = words.rowid WHERE words MATCH ?"""


def _scope(project: str | None, page: str | None) -> tuple[str, list[str]]:
    """What narrows a query to a project, or to one of its pages."""
    given = [(name, value) for name, value in (("project", project), ("page", page))
             if value is not None]
    return "".join(f" AND row.{name} = ?" for name, _ in given), [value for _, value in given]


def _rows(opened: sqlite3.Connection, asked: Sequence[_Asked], scope: tuple[str, list[str]],
          ) -> list[tuple]:
    """The rows that have every term; where there are none, those that have any
    of them on the pages that have them all."""
    where, given = scope
    queries = [a.query() for a in asked]
    rows = opened.execute(_SELECT + where, [" AND ".join(queries), *given]).fetchall()
    if rows or len(queries) == 1:
        return rows
    pages: set[tuple[str, str]] | None = None
    for query in queries:
        has = {(row[2], row[3]) for row in opened.execute(_SELECT + where, [query, *given])}
        pages = has if pages is None else pages & has
        if not pages:
            return []
    return [row for row in opened.execute(_SELECT + where, [" OR ".join(queries), *given])
            if (row[2], row[3]) in (pages or ())]


def _by_page(rows: Iterable[tuple]) -> dict[tuple[str, str], _Page]:
    pages: dict[tuple[str, str], _Page] = {}
    for row, rank, project, page, place, need in rows:
        held = pages.setdefault((project, page), _Page(row, rank))
        held.places.add(need or place)
        # SQLite's rank is the smaller the better.
        if rank < held.rank:
            held.best, held.rank = row, rank
    return pages


def _spans(text: str, asked: Sequence[_Asked]) -> list[tuple[int, int]]:
    """Where in ``text`` a term stands: the first place, and as many after it as
    an excerpt can show. The rest of a long text is not read."""
    held: list[Token] = []
    found: set[tuple[int, int]] = set()
    last = len(text)
    for token in tokens(text):
        if token.start > last:
            break
        held.append(token)
        for a in asked:
            size = len(a.spelled)
            # The last word first: of most words it is known at once.
            if len(held) >= size and all(a.fits(n, held[n - size].folded)
                                         for n in range(size - 1, -1, -1)):
                found.add((held[-size].start, token.end))
                last = min(last, token.end + EXCERPT)
    spans: list[tuple[int, int]] = []
    for start, end in sorted(found):
        if spans and start < spans[-1][1]:
            spans[-1] = (spans[-1][0], max(end, spans[-1][1]))
        else:
            spans.append((start, end))
    return spans


def excerpt(text: str, spans: Sequence[tuple[int, int]]) -> tuple[Piece, ...]:
    """The words around the first of ``spans``, with every one of them in there
    told apart."""
    start = 0
    if spans and spans[0][1] > EXCERPT:
        start = text.rfind(" ", 0, max(spans[0][0] - EXCERPT // 3, 0)) + 1
    end = len(text)
    if end - start > EXCERPT:
        end = max(text.rfind(" ", start, start + EXCERPT), start)
        # What was found is never cut away, whatever its length.
        end = end if end > start and (not spans or end >= spans[0][1]) else min(
            max(start + EXCERPT, spans[0][1] if spans else 0), len(text))
    pieces, at = [], start
    if start > 0:
        pieces.append(Piece("…", False))
    for first, last in spans:
        if first >= end:
            break
        pieces += [Piece(text[at:first], False), Piece(text[first:min(last, end)], True)]
        at = min(last, end)
    pieces += [Piece(text[at:end], False), Piece("…" if end < len(text) else "", False)]
    return tuple(piece for piece in pieces if piece.text)


class _Asking:
    """One search: the index it is put to and what was asked."""

    def __init__(self, opened: sqlite3.Connection, asked: Sequence[_Asked]) -> None:
        self.opened = opened
        self.asked = asked

    def hit(self, row: int, places: int, exact: bool = False) -> Hit:
        project, page, title, need, place, heading, part, block, text, called = (
            self.opened.execute(
                "SELECT row.project, row.page, page.title, need, place, heading, part, block, text,"
                " row.title FROM row JOIN page USING(project, page) WHERE row.id = ?",
                (row,)).fetchone())
        # What only its title or its heading says is shown from there.
        shown, spans = text or called, []
        for said in (text, called, heading):
            if found := _spans(said, self.asked):
                shown, spans = said, found
                break
        return Hit(project, page, title, need, place, heading, part, block, places, exact,
                   excerpt(shown, spans))

    def exact(self, typed: str, scope: tuple[str, list[str]]) -> dict[tuple[str, str], int]:
        """The pages that are what was typed or describe the need that is, each
        with the row it begins at."""
        where, given = scope
        found: dict[tuple[str, str], int] = {}
        for project, page, row in self.opened.execute(
                "SELECT name.project, name.page, min(row.id) FROM name JOIN row"
                " ON row.project = name.project AND row.page = name.page"
                " AND (name.need IS NULL OR row.need = name.need)"
                f" WHERE name.name = ?{where} GROUP BY name.rowid ORDER BY name.need IS NULL,"
                " name.rowid", [named(typed), *given]):
            found.setdefault((project, page), row)
        return found


def _booked(asking: _Asking, order: Sequence[tuple[str, str]],
            pages: Mapping[tuple[str, str], _Page]) -> Iterator[FoundRow]:
    """The pages in their ``order`` as rows, each book with more than a few of them as one,
    where its first stands. All are counted, and only those a row holds are read."""
    def hit(at: tuple[str, str]) -> Hit:
        return asking.hit(pages[at].best, len(pages[at].places))

    books: dict[str, list[tuple[str, str]]] = {}
    for at in order:
        books.setdefault(at[0], []).append(at)
    for at in order:
        own = books[at[0]]
        if len(own) <= APART:
            yield FoundRow(at[0], len(pages[at].places), 1, (hit(at),))
        elif at == own[0]:
            yield FoundRow(at[0], sum(len(pages[other].places) for other in own), len(own),
                           tuple(map(hit, own[:MAX_ROWS])))


def _found(asking: _Asking, typed: str, project: str | None, page: str | None) -> Found:
    scope = _scope(project, page)
    rows = _rows(asking.opened, asking.asked, scope)
    if page is not None:
        return _on_page(asking, rows)
    pages = _by_page(rows)
    exact = asking.exact(typed, scope)
    first = [asking.hit(row, len(pages[at].places) if at in pages else 1, True)
             for at, row in islice(exact.items(), MAX_ROWS)]
    order = sorted((at for at in pages if at not in exact),
                   key=lambda at: (pages[at].rank, -len(pages[at].places), at))
    booked = [FoundRow(hit.project, hit.places, 1, (hit,)) for hit in first]
    booked += _booked(asking, order, pages)
    return Found(tuple(booked[:MAX_ROWS]), len(first) + len(order),
                 sum(row.places for row in booked))


def _on_page(asking: _Asking, rows: Iterable[tuple]) -> Found:
    """In one page every place is a row, in the page's own order."""
    best: dict[str | None, tuple[float, int]] = {}
    for row, rank, _, _, place, need in rows:
        at = need or place
        best[at] = min(best.get(at, (rank, row)), (rank, row))
    shown = [asking.hit(row, 1) for row in sorted(row for _, row in best.values())[:MAX_ROWS]]
    return Found(tuple(FoundRow(hit.project, 1, 1, (hit,)) for hit in shown),
                 min(len(best), 1), len(best))


def find(path: Path, typed: str, *, project: str | None = None, page: str | None = None,
         seconds: float = SECONDS) -> Found:
    """What the index at ``path`` has of ``typed``, in all projects, in one, or
    on one page of it."""
    if not index.possible():
        raise NotPossible("no-module")
    asked_for = terms(typed)
    try:
        with contextlib.closing(Index(path).read()) as opened:
            until = time.monotonic() + seconds
            opened.set_progress_handler(lambda: time.monotonic() > until, 1000)
            if not asked_for:
                return Found()
            asked = [_asked(opened, term) for term in asked_for]
            found = _found(_Asking(opened, asked), typed, project, page)
            if time.monotonic() > until:
                raise NotPossible("too-long")
            return found
    except FileNotFoundError as exc:
        raise NotPossible("no-index") from exc
    except sqlite3.OperationalError as exc:
        raise NotPossible("too-long") from exc
    except sqlite3.DatabaseError as exc:
        raise NotPossible("no-index") from exc
