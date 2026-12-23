"""The plan that cuts a long decision record (ADR-047 D7).

A record over the page limit becomes its page and a folder beside it. The page
keeps the record's need, the list of its decisions and the table of its
increments. The decisions leave first, as many on a page as fit (ruling 7),
then the notes, then the context and the rest, and the rulings last. This
module works out the plan and no more (:func:`split_record`):
``core/pagemoves`` moves the text by it and ``core/moveproof`` proves the
result, as for any other move.

Pure: the record comes in as text and the plan goes out.
"""

from __future__ import annotations

import posixpath
import re
from collections.abc import Collection, Sequence
from dataclasses import dataclass

from . import pages
from .docformat import INCREMENTS_HEADING, normalise_heading
from .pagemoves import OldPage, Page, Piece, Stand, Words, compose, cut, slug

#: What leaves a long record's page, in this order, until the page fits (D7):
#: its decisions, always; the notes added later; its context and the rest; the
#: rulings last.
_DECIDED, _NOTED, _REST, _RULED = range(4)
#: What shares pages (ruling 7): decisions with decisions, so that a page of
#: them keeps its name whatever leaves later, and rulings with rulings.
_SHELVES = ((_DECIDED,), (_NOTED, _REST), (_RULED,))
_NOTES = re.compile(r"^(?:as (?:built|fixed)|built|fixed|notes?|planned|what was run)\b")
_GRID = re.compile(r"^\s*\+[-=+]+\+\s*$")
#: The heading over the list of decisions where the record has none of its own,
#: and over the list of pages of a record without decisions.
DECISIONS = "Decisions"
_THE_REST = "The rest of this record"


@dataclass(frozen=True)
class _Part:
    """What stays together when a record is cut: a decision, a section, or some
    blocks of one that is too long for a page. ``at`` is the section it is of,
    ``opens`` whether that one's heading begins it, ``whole`` whether it is all
    of its own text, ``decisions`` the short names of those on it and ``mark``
    the first label on it."""

    kind: int
    at: int
    first: int
    end: int
    opens: bool = False
    whole: bool = False
    decisions: tuple[str, ...] = ()
    mark: str = ""

    @property
    def size(self) -> int:
        return self.end - self.first


def split_record(
    name: str, text: str, *, record: str, directives: Collection[str], limit: int,
    taken: Collection[str] = (),
) -> tuple[Page, ...]:
    """The plan that cuts a decision record: its own page first, then the pages
    of the folder beside it (``ADR-012/D4``), which must not be in ``taken``.

    On the record's page stay its need ``record``, the list of its decisions
    and the table under ``Increments``; what else leaves is said by
    :data:`_DECIDED` and its kin, each whole, so that no reader finds half the
    notes in one place and half in the other. :class:`LookupError` where the
    page does not hold the need.
    """
    old = OldPage.read(name, text, directives)
    cutter = _Record(old, record, limit, taken)
    plan: tuple[Page, ...] = ()
    for stage in (_DECIDED, _NOTED, _REST, _RULED):
        plan = cutter.plan(stage)
        composed, _problems = compose(cut(plan, (), {name: text}, directives), plan)
        if pages.length(composed[0].text) <= limit:
            break
    return plan


class _Record:
    """A decision record about to be cut: its parts, when each leaves and what
    the pages they go to are called."""

    def __init__(self, old: OldPage, record: str, limit: int, taken: Collection[str]) -> None:
        self.old, self.record, self.limit = old, record, limit
        folder, page = posixpath.split(old.name)
        number = re.match(r"ADR-\d+", page)
        self.label = number.group() if number else page
        self.folder = posixpath.join(folder, self.label)
        self.taken = {name.casefold() for name in taken}
        if record not in [need.id for need in self._needs(0)]:
            raise LookupError(f"{old.name} does not hold {record} under its title")
        self.tops = {stand.first: stand.top for stands in old.stands for stand in stands}
        titles = [normalise_heading(section.title) for section in old.sections]
        #: The heading the list of the decisions goes under: the record's own.
        self.listed = next((n for n, title in enumerate(titles)
                            if n and re.match(r"decisions\b", title)), None)
        self.table = self._table(titles)
        self.kinds: list[int | None] = []
        for at, title in enumerate(titles):
            self.kinds.append(self._kind(at, title))
        self.parts = sorted(
            (part for at in range(len(titles)) for part in self._parts(at)),
            key=lambda part: part.first,
        )

    def _needs(self, at: int) -> list[pages.NeedBlock]:
        first, end = self.old.own(at)
        return [need for need in self.old.needs if first <= need.start < end]

    def _decided(self, at: int) -> list[pages.NeedBlock]:
        """The decisions of a section's own text, the record itself aside."""
        return [need for need in self._needs(at) if need.id != self.record]

    def _table(self, titles: Sequence[str]) -> tuple[int, Stand] | None:
        """The section with the increments' table, and the table: what
        :func:`~invariant.core.docformat.rst_increments` reads stays."""
        at = next((n for n, title in enumerate(titles) if title == INCREMENTS_HEADING), None)
        if at is None:
            return None
        stands = self.old.stands[at]
        drawn = [stand for stand in stands
                 if self.old.lines[stand.first].startswith(".. list-table::")] or [
                 stand for stand in stands
                 if any(_GRID.match(line) for line in self.old.lines[stand.first:stand.end])]
        return (at, drawn[0]) if drawn else None

    def _kind(self, at: int, title: str) -> int | None:
        """When a section leaves; ``None`` for one whose heading never does."""
        if at == 0 or at == self.listed or (self.table and at == self.table[0]):
            return None
        if title.startswith("ruling"):
            return _RULED
        if self._decided(at):
            return _DECIDED
        around = next(self.old.enclosing(at), 0)
        if self.table and around == self.table[0]:
            return _NOTED
        inherited = self.kinds[around]
        if inherited in (_DECIDED, _NOTED, _RULED):
            return inherited
        return _NOTED if _NOTES.match(title) else _REST

    def _parts(self, at: int) -> list[_Part]:
        """What of a section leaves, in order. A decision has the text after it
        up to the next one; under a heading that stays, what follows the last
        stays too, and so does everything up to the increments' table."""
        first, end = self.old.own(at)
        kind, needs = self.kinds[at], self._decided(at)
        if kind is not None and (kind == _RULED or not needs):
            return [self._part(kind, at, first, end)]
        table = self.table[1] if self.table and at == self.table[0] else None
        tops = [self.tops.get(need.start, need.start) for need in needs]
        found = []
        for number, need in enumerate(needs):
            after = tops[number + 1] if number + 1 < len(needs) else (
                need.end if kind is None else end
            )
            if table and need.start < table.top <= after:
                after = need.end
            begins = first if number == 0 and kind is not None else tops[number]
            found.append(self._part(_DECIDED, at, begins, after))
        if table:
            later = [n for n, need in enumerate(needs) if need.start >= table.end]
            noted = [(table.end, tops[later[0]] if later else end)]
            noted += [(needs[-1].end, end)] if later else []
            found += [self._part(_NOTED, at, *lines) for lines in noted
                      if any(line.strip() for line in self.old.lines[slice(*lines)])]
        return found

    def _part(self, kind: int, at: int, first: int, end: int) -> _Part:
        """The part between two lines, without the blank ones around it."""
        lines = self.old.lines
        while first < end and not lines[first].strip():
            first += 1
        end = self.old.trimmed(first, end)
        own = self.old.own(at)
        marks = [label for line in lines[first:end] for label in pages.labels(line)]
        return _Part(
            kind, at, first, end, opens=first == own[0],
            whole=first == own[0] and end == self.old.trimmed(*own),
            decisions=tuple(
                need.id.removeprefix(f"{self.record}_") for need in self.old.needs
                if first <= need.start < end and need.id != self.record
            ),
            mark=marks[0] if marks else "",
        )

    # -- the pages -------------------------------------------------------------------

    def plan(self, stage: int) -> tuple[Page, ...]:
        """The record's page and the new ones, with everything up to ``stage``
        gone from the first."""
        leaving = [part for part in self.parts if part.kind <= stage]
        packed = [group for shelf in _SHELVES
                  for run in self._runs([part for part in leaving if part.kind in shelf])
                  for group in self._packed(run)]
        packed.sort(key=lambda group: group[0].first)
        used = {*self.taken, "index"}  # the page that would lead the folder
        made = [self._page(group, used) for group in packed]
        return (self._own_page(leaving, made), *made)

    def _runs(self, parts: Sequence[_Part]) -> list[list[_Part]]:
        """The parts that may share pages: a decision whose heading stayed
        behind never follows, on one page, a heading that is not its own."""
        found: list[list[_Part]] = []
        for part in parts:
            headed = found and any(other.opens for other in found[-1])
            if not found or (headed and not part.opens and part.at != found[-1][-1].at):
                found.append([])
            found[-1].append(part)
        return found

    def _packed(self, parts: Sequence[_Part]) -> list[list[_Part]]:
        """Parts on pages in order, as many as fit on each (ruling 7)."""
        over = 2  # a title and its underline; each part brings the blank line above it
        fitting = [finer for part in parts for finer in (
            [part] if part.size + 1 + over <= self.limit else self._finer(part, over)
        )]
        sizes = [part.size + 1 for part in fitting]
        return [fitting[slice(*held)] for held in pages.pack(sizes, self.limit, over)]

    def _finer(self, part: _Part, over: int) -> list[_Part]:
        """A part too long for a page in smaller ones: cut where a label or a
        decision begins, and where that is not enough, at every block."""
        stands = [stand for stand in self.old.stands[part.at]
                  if part.first <= stand.top and stand.end <= part.end]
        needs = {need.start for need in self.old.needs}
        groups: list[list[Stand]] = []
        for stand in stands:
            marked = any(pages.labels(line) for line in self.old.lines[stand.top:stand.first])
            alone = stand.first in needs or (groups and groups[-1][-1].first in needs)
            if marked or alone or not groups:
                groups.append([])
            groups[-1].append(stand)
        cut_at = [group for whole in groups for group in (
            [whole] if whole[-1].end - whole[0].top + 1 + over <= self.limit
            else [[stand] for stand in whole]
        )]
        firsts = [part.first, *(group[0].top for group in cut_at[1:])]
        return [self._part(part.kind, part.at, first, group[-1].end)
                for first, group in zip(firsts, cut_at)] or [part]

    def _page(self, parts: Sequence[_Part], used: set[str]) -> Page:
        said, name = self._called(parts)
        free = name = name or "part"
        number = 1
        while free.casefold() in used:
            number += 1
            free = f"{name}-{number}"
        used.add(free.casefold())
        lines = tuple((part.first, part.end) for part in parts)
        title = self.old.sections[parts[0].at].title
        # A decision too long to share its page shares it with no heading either.
        alone = len(parts) == 1 and parts[0].opens and parts[0].size + 3 > self.limit
        if alone:
            said = title
        return Page(
            posixpath.join(self.folder, free), (Piece(self.old.name, lines=lines),),
            title=f"{self.label}: {said}", above=not (parts[0].opens and said == title),
        )

    def _called(self, parts: Sequence[_Part]) -> tuple[str, str]:
        """What is on a page, for its title, and the page's name: that of its
        first decision, or of its first heading."""
        decisions = [short for part in parts for short in part.decisions]
        if decisions:
            return _joined(decisions), decisions[0]
        first = parts[0]
        sections = list(dict.fromkeys(part.at for part in parts))
        titles = {at: self.old.sections[at].title for at in sections}
        begin, end = self.old.under(first.at)
        if first.opens and first.whole and all(
            begin <= self.old.tops[at] < end for at in sections
        ):
            return titles[first.at], slug(titles[first.at])
        said = []
        for at in sections:
            of = [part for part in parts if part.at == at]
            if not of[0].opens:
                mark = self._mark(of[0])
                said.append(f"{titles[at]} (" + (f"from {mark})" if mark else "continued)"))
            elif not of[-1].whole and self.old.trimmed(*self.old.own(at)) != of[-1].end:
                mark = self._mark(of[-1])
                said.append(f"{titles[at]} (" + (f"up to {mark})" if mark else "first part)"))
            else:
                said.append(titles[at])
        return _joined(said), slug(titles[first.at] if first.opens or not first.mark
                                   else self._mark(first))

    def _mark(self, part: _Part) -> str:
        """A part's label in words, without the record's own name."""
        return slug(part.mark).removeprefix(f"{slug(self.label)}-").replace("-", " ")

    def _own_page(self, leaving: Sequence[_Part], made: Sequence[Page]) -> Page:
        """The record's page: what stays, with the list of what left."""
        gone = {line for part in leaving for line in range(part.first, part.end)}
        decided = [need for part in leaving for need in self.old.needs
                   if part.first <= need.start < part.end]
        at = self._list_at(leaving)
        lines = [f"- :need:`{need.id.removeprefix(self.record + '_')} <{need.id}>`"
                 + (f": {_escaped(need.title)}" if need.title else "") for need in decided]
        lines += [""] if lines else []
        lines += [".. toctree::", "   :maxdepth: 1", ""]
        lines += [f"   {posixpath.relpath(page.name, posixpath.dirname(self.old.name))}"
                  for page in made]
        title = None if self.listed is not None else DECISIONS if decided else _THE_REST
        items: list[Piece | Words] = [Piece(self.old.name, lines=self._stays(0, at, gone))]
        items.append(Words("\n".join(lines), title))
        after = self._stays(at, len(self.old.lines), gone)
        if after:
            items.append(Piece(self.old.name, lines=after))
        return Page(self.old.name, tuple(items))

    def _list_at(self, leaving: Sequence[_Part]) -> int:
        """The line the list goes before: under the heading it has, else where
        the first decision was, else at the end."""
        if self.listed is not None:
            needs = self._decided(self.listed)
            return self.tops[needs[0].start] if needs else self.old.own(self.listed)[1]
        first = next((part for part in leaving if part.kind == _DECIDED), None)
        if first is None:
            return len(self.old.lines)
        return first.first if first.opens else self.old.own(first.at)[1]

    def _stays(self, first: int, end: int, gone: Collection[int]) -> tuple[tuple[int, int], ...]:
        """The stretches between two lines that nothing of has left."""
        found: list[tuple[int, int]] = []
        for index in range(first, end):
            if index in gone or not self.old.lines[index].strip():
                continue
            if found and not any(n in gone for n in range(found[-1][1], index)):
                found[-1] = (found[-1][0], index + 1)
            else:
                found.append((index, index + 1))
        return tuple(found)


def _joined(said: Sequence[str]) -> str:
    """What a title calls several things: both of two, else from first to last."""
    if len(said) < 3:
        return " and ".join(said)
    return f"{said[0]} to {said[-1]}"


def _escaped(title: str) -> str:
    """A need's title as text on another page: its literals stay, and nothing
    else in it is read as markup."""
    parts = re.split(r"(``[^`]+``)", title)
    for number in range(0, len(parts), 2):
        plain = re.sub(r"([\\*|`])", r"\\\1", parts[number])
        parts[number] = re.sub(r"(?<=\w)_(?=\W|$)", r"\\_", plain)
    return "".join(parts)
