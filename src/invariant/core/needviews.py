"""Views asked of the needs: which parts, which links, what beside what
(ADR-045 D11, I23).

A view is a question about one need, answered from the links the documents
state, so nobody draws a box and nothing is shown that no document says. Two
questions have answers in every project's documents today:

- *what a decision changes*: the elements its points link to, each with how
  many of the points do;
- *what shaped a part*: the records whose points link to an element, each with
  how many.

:func:`ask` takes the first question of :data:`QUESTIONS` that is for the role
of the need; each is a Strategy (``patterns.rst#gof.strategy``) behind one
table, so a third is a line in it. A role comes from the project's own
``docs.needs.types``, so no name of a type and none of a link stands here but
:data:`PART_OF`, which is how a point says whose it is.

A :class:`View` is a value (``patterns.rst#domain.value-object``): it says
where nothing stands and how nothing looks. At most :data:`LIMIT`
parts of it are drawn; a larger one is its groups with their counts, each to be
asked for alone, and a group that is larger by itself says which are drawn, the
heaviest, and holds them all for the list beside the drawing. An external need, a link to nothing and what an item links to are left
out, and where nothing is linked there is no view.
"""

from __future__ import annotations

from collections import Counter, defaultdict
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, replace
from typing import Protocol

from .needs import NeedType

#: The link by which a point says which decision it is a point of.
PART_OF = "part_of"
#: The most parts drawn at once (Archviz's own limit), and how many colours a
#: view's groups go round in.
LIMIT = 40
TINTS = 3
#: The shape of a need by its role, in the words of Archviz's table. Any other
#: is a plain box.
SHAPES: Mapping[str, str] = {"element": "component", "decision": "decision",
                             "requirement": "requirement", "ui": "screen"}
PLAIN = "box"

_NUMBERS = ("no", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten",
            "eleven", "twelve")


class Described(Protocol):
    """What is read of a need: :class:`~.needs.Need`, with its title and the
    section it is described in. It names no pattern: it is what this module reads
    of a value, and neither translates nor varies anything."""

    @property
    def id(self) -> str: ...
    @property
    def type(self) -> str: ...
    @property
    def docname(self) -> str: ...
    @property
    def lineno(self) -> int | None: ...
    @property
    def links(self) -> Mapping[str, Sequence[str]]: ...
    @property
    def external(self) -> bool: ...
    @property
    def title(self) -> str: ...
    @property
    def section(self) -> str: ...


@dataclass(frozen=True)
class Where:
    """A page as a reader knows it: its title, and the part of the book it
    stands in."""

    title: str
    part: str | None = None


@dataclass(frozen=True)
class Subject:
    """The need a view is about."""

    id: str
    title: str
    shape: str
    page: str
    place: str


@dataclass(frozen=True)
class Group:
    """Parts the documents describe in one place. ``tint`` is 1 to 3."""

    id: str
    title: str
    tint: int


@dataclass(frozen=True)
class Part:
    """One part. ``weight`` is how many points it is about, ``near`` the parts of
    this view it is linked with, in either direction."""

    id: str
    title: str
    shape: str
    group: str
    says: str
    weight: int
    page: str
    place: str
    near: tuple[str, ...]
    #: Whether it has a box in the drawing, or stands in the list alone.
    drawn: bool = True


@dataclass(frozen=True)
class Folded:
    """A group shown as one box, since all the parts together are too many."""

    group: str
    count: int
    says: str


@dataclass(frozen=True)
class View:
    """The answer to one question about one need."""

    question: str
    title: str
    says: str
    subject: Subject
    #: Every group, those not opened too.
    groups: tuple[Group, ...]
    parts: tuple[Part, ...]
    folded: tuple[Folded, ...]
    #: How many of ``parts`` are not drawn.
    more: int


@dataclass(frozen=True)
class _Found:
    """A box before it has a group: the need, its weight and its sentence."""

    need: Described
    weight: int
    says: str


class _Needs:
    """The needs by id, with the role of each."""

    def __init__(self, needs: Iterable[Described], types: Sequence[NeedType]) -> None:
        roles = {t.directive: t.role for t in types}
        self.by_id = {need.id: need for need in needs if not need.external}
        self.roles = {id_: roles.get(need.type) for id_, need in self.by_id.items()}
        self._points: dict[str, list[str]] = defaultdict(list)
        for need in self.by_id.values():
            if self.roles[need.id] == "decision":
                for whole in need.links.get(PART_OF, ()):
                    self._points[whole].append(need.id)

    def points(self, decision: str) -> tuple[str, ...]:
        """The decisions that are part of this one, to any depth, or itself."""
        found: dict[str, None] = {}
        waiting = list(self._points[decision])
        while waiting:
            point = waiting.pop()
            if point not in found:
                found[point] = None
                waiting += self._points[point]
        return tuple(found) or (decision,)

    def record(self, point: str) -> str:
        """The decision a point belongs to in the end. Where two are part of
        each other, the first of them by name."""
        way = [point]
        while True:
            whole = next((w for w in self.by_id[way[-1]].links.get(PART_OF, ())
                          if self.roles.get(w) == "decision"), None)
            if whole is None:
                return way[-1]
            if whole in way:
                return min(way[way.index(whole):])
            way.append(whole)

    def linked(self, need: str, role: str) -> set[str]:
        """What ``need`` links to that has ``role``, by whatever link."""
        return {target for ids in self.by_id[need].links.values() for target in ids
                if self.roles.get(target) == role}


# -- the questions -------------------------------------------------------------


def _changes(needs: _Needs, subject: str) -> list[_Found]:
    points = needs.points(subject)
    weights = Counter(part for point in points for part in needs.linked(point, "element"))

    def says(weight: int) -> str:
        if len(points) == 1:
            return "This decision touches it."
        verb = "touches" if weight == 1 else "touch"
        return f"{weight} of the {len(points)} points in this decision {verb} it."

    return [_Found(needs.by_id[part], weight, says(weight)) for part, weight in weights.items()]


def _shaped(needs: _Needs, subject: str) -> list[_Found]:
    points = [need for need, role in needs.roles.items()
              if role == "decision" and subject in needs.linked(need, "element")]
    weights = Counter(needs.record(point) for point in points)

    def says(record: str, weight: int) -> str:
        if weight == 1:
            return ("This decision is about it." if record in points
                    else "1 point of this decision is about it.")
        return f"{weight} points of this decision are about it."

    return [_Found(needs.by_id[record], weight, says(record, weight))
            for record, weight in weights.items()]


@dataclass(frozen=True)
class Question:
    """A question that can be asked of a need with ``role``."""

    id: str
    role: str
    title: str
    #: What the boxes are called, one and many, and the rest of the sentence.
    one: str
    many: str
    rest: str
    answer: Callable[[_Needs, str], list[_Found]]


QUESTIONS: tuple[Question, ...] = (
    Question("what-a-decision-changes", "decision", "What this decision changes",
             "part", "parts", "this decision changes", _changes),
    Question("what-shaped-a-part", "element", "What shaped this part",
             "decision", "decisions", "that shaped this part", _shaped),
)


# -- the view ------------------------------------------------------------------


def _places(found: Sequence[_Found],
            pages: Mapping[str, Where]) -> tuple[list[Group], dict[str, str]]:
    """The groups, in the order the documents have them, and each box's.

    A group is a page; where all boxes are on one page, a section of it; and
    where no page has two of them, the part of the book they stand in, since a
    frame around each box alone would say nothing.
    """
    def page_of(need: Described) -> tuple[str, str]:
        return need.docname, pages[need.docname].title if need.docname in pages else need.docname

    def section_of(need: Described) -> tuple[str, str]:
        return (f"{need.docname}#{need.section}", need.section) if need.section else page_of(need)

    def part_of(need: Described) -> tuple[str, str]:
        part = pages[need.docname].part if need.docname in pages else None
        return f"part:{part or ''}", part or "Documents"

    names = [f.need.docname for f in found]
    placed = page_of
    if len(set(names)) == 1:
        placed = section_of
    elif len(set(names)) == len(names):
        placed = part_of
    order = {name: number for number, name in enumerate(pages)}
    found = sorted(found, key=lambda f: (order.get(f.need.docname, len(order)), f.need.docname,
                                         f.need.lineno or 0, f.need.id))
    titles = dict(placed(f.need) for f in found)
    groups = [Group(id_, title, number % TINTS + 1)
              for number, (id_, title) in enumerate(titles.items())]
    return groups, {f.need.id: placed(f.need)[0] for f in found}


def _near(found: Sequence[_Found]) -> dict[str, tuple[str, ...]]:
    ids = {f.need.id for f in found}
    near: dict[str, set[str]] = {id_: set() for id_ in ids}
    for f in found:
        for target in {t for targets in f.need.links.values() for t in targets} & ids - {f.need.id}:
            near[f.need.id].add(target)
            near[target].add(f.need.id)
    return {id_: tuple(sorted(others)) for id_, others in near.items()}


def _said(question: Question, count: int, tap: str, group: str = "") -> str:
    number = _NUMBERS[count] if count < len(_NUMBERS) else str(count)
    return (f"The {number} {question.one if count == 1 else question.many}{group} "
            f"{question.rest}. Tap {'it' if count == 1 else tap}.")


def ask(needs: Iterable[Described], types: Sequence[NeedType], subject: str,
        group: str | None = None, pages: Mapping[str, Where] | None = None) -> View | None:
    """The view of ``subject``, or ``None`` where there is nothing to draw.

    ``group`` opens one group of a view that has too many parts. ``pages`` are
    the book's, in reading order: they name the groups and give them an order.
    """
    pages = pages or {}
    known = _Needs(needs, types)
    question = next((q for q in QUESTIONS if q.role == known.roles.get(subject)), None)
    found = question.answer(known, subject) if question is not None else []
    if question is None or not found:
        return None
    groups, placed = _places(found, pages)
    titles = {g.id: g.title for g in groups}
    if group is not None and group not in titles:
        return None
    order = list(titles)
    near = _near(found)
    parts = sorted(
        (Part(f.need.id, f.need.title or f.need.id, SHAPES.get(known.roles[f.need.id] or "", PLAIN),
              placed[f.need.id], f.says, f.weight, f.need.docname, f.need.id, near[f.need.id])
         for f in found),
        key=lambda part: (order.index(part.group), -part.weight, part.title, part.id))
    about = known.by_id[subject]
    view = View(question.id, question.title, _said(question, len(parts), "one"),
                Subject(subject, about.title or subject,
                        SHAPES.get(known.roles[subject] or "", PLAIN), about.docname, subject),
                tuple(groups), tuple(parts), (), 0)
    if group is not None:
        parts = [part for part in parts if part.group == group]
        view = replace(view, says=_said(question, len(parts), "one", f" of {titles[group]}"))
    if len(parts) <= LIMIT:
        return replace(view, parts=tuple(parts))
    if group is None and len(groups) > 1:
        counts = Counter(part.group for part in parts)
        folded = tuple(Folded(g.id, counts[g.id], f"{g.title}, {counts[g.id]}") for g in groups)
        return replace(view, says=_said(question, len(parts), "a group"), parts=(), folded=folded)
    return replace(view, parts=tuple(replace(part, drawn=number < LIMIT)
                                     for number, part in enumerate(parts)),
                   more=len(parts) - LIMIT)
