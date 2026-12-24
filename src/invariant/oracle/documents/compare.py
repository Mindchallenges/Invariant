"""What changed between two builds of a page (ADR-045 D10, I22).

One comparison serves both that ask: "new since you last looked", where the
older page is only marks any more, and a draft beside what has landed. So it
reads marks (:class:`~.pages.Mark`) and never a word.

Two lists of nodes are **paired** first: by their place, then by an equal mark
wherever it stands, so what only moved is no change; then, of what is left inside
the gap between two that are paired, by how alike their words are, and only one
kind with the same kind. What has no pair is new or gone. A pair whose marks differ is a
change, and where it is a need or a list it is **looked into**, its points
compared the same way: one new point in a decision of forty is one change. How
a need stands and what it is called is a change of the need itself, beside
those of its points.

A paragraph where another was taken away has none of its words, so it is new and
the other gone; one that keeps about a third of them was changed.

A page of more than :data:`ORDERED` blocks is paired by place and mark alone.
Every step reads each list once and compares a node with a few others at most,
so a long page costs its length.

Pure functions; no pattern is named.
"""

from __future__ import annotations

from collections import Counter, defaultdict, deque
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Literal

from .pages import DIGITS, SKETCH, Mark

#: The longest list whose changed nodes are told from new ones by their words.
ORDERED = 6000
#: The least part of their words two nodes share where one is the other, changed.
ALIKE = 0.3
#: A word that so many in one gap have tells none of them from the others.
COMMON = 32
#: How far from its own number in the gap a node is looked for whatever it says.
NEAR = 2

#: The way to a node: the number of the block, then of a node in it, and so on.
Way = tuple[int, ...]


@dataclass(frozen=True)
class Change:
    """One change.

    ``at`` is the way to the node in the newer page. For what is ``gone`` it is
    the way to where it stood: it is shown before the node that is there now,
    or after the last. ``was`` is the way in the older page, ``None`` for what
    is new.
    """

    at: Way
    kind: Literal["new", "changed", "gone"]
    was: Way | None


def _by_place(old: Sequence[Mark], new: Sequence[Mark], pairs: dict[int, int]) -> None:
    there: dict[str, int] = {}
    for number, mark in enumerate(old):
        if mark.place is not None:
            there.setdefault(mark.place, number)
    for number, mark in enumerate(new):
        if mark.place is not None and mark.place in there:
            pairs[number] = there.pop(mark.place)


def _by_mark(old: Sequence[Mark], new: Sequence[Mark], pairs: dict[int, int]) -> None:
    taken = set(pairs.values())
    there: dict[str, deque[int]] = defaultdict(deque)
    for number, mark in enumerate(old):
        if number not in taken:
            there[mark.mark].append(number)
    for number, mark in enumerate(new):
        if number not in pairs and there.get(mark.mark):
            pairs[number] = there[mark.mark].popleft()


@dataclass(frozen=True)
class _Said:
    """What tells a node from others of its kind: its words, as its sketch has
    them, and the marks of its points."""

    words: frozenset[str]
    points: frozenset[str]

    @classmethod
    def of(cls, mark: Mark) -> _Said:
        return cls(frozenset(mark.like[at:at + DIGITS] for at in range(0, len(mark.like), DIGITS)),
                   frozenset(point.mark for point in mark.points))


def _alike(old: _Said, new: _Said) -> float:
    """How much of their words two nodes share. Two that hold one and the same
    point are one, however many others came or went; and two without a word, such
    as pictures, cannot be told apart."""
    if not old.words and not new.words:
        return 1.0
    both = old.words & new.words
    least = sorted(old.words | new.words)[:SKETCH] if both else ()
    share = sum(word in both for word in least) / len(least) if least else 0.0
    return max(share, ALIKE) if old.points & new.points else share


def _by_words(old: Sequence[Mark], new: Sequence[Mark], pairs: dict[int, int]) -> None:
    """Pair what is most alike in each gap. A gap is told by the pair before it:
    what stood after the same node stands in the same."""
    taken = set(pairs.values())
    gaps: dict[tuple[int, str], tuple[list[int], list[int]]] = defaultdict(lambda: ([], []))
    before = -1
    for number, mark in enumerate(old):
        if number in taken:
            before = number
        else:
            gaps[before, mark.kind][0].append(number)
    before = -1
    for number, mark in enumerate(new):
        if number in pairs:
            before = pairs[number]
        else:
            gaps[before, mark.kind][1].append(number)
    for were, are in gaps.values():
        if were and are:
            _in_gap(old, new, were, are, pairs)


def _in_gap(old: Sequence[Mark], new: Sequence[Mark], were: Sequence[int], are: Sequence[int],
            pairs: dict[int, int]) -> None:
    """The most alike first; of those as alike, the nearest in order."""
    said = [_Said.of(old[number]) for number in were]
    having: dict[str, list[int]] = defaultdict(list)
    for rank, one in enumerate(said):
        for word in one.words | one.points:
            having[word].append(rank)
    found = []
    for rank, number in enumerate(are):
        this = _Said.of(new[number])
        others = set(range(max(0, rank - NEAR), min(len(were), rank + NEAR + 1)))
        shared: Counter[int] = Counter()
        common = 0
        for word in this.words:
            ranks = having.get(word, ())
            if len(ranks) > COMMON:
                common += 1
            else:
                shared.update(ranks)
        # Fewer cannot be enough, so most that have a word or two of it are not looked at.
        others.update(other for other, count in shared.items()
                      if count + common >= ALIKE * len(this.words))
        for point in this.points:
            if len(having.get(point, ())) <= COMMON:
                others.update(having.get(point, ()))
        for other in others:
            share = _alike(said[other], this)
            if share >= ALIKE:
                found.append((-share, abs(rank - other), number, were[other]))
    taken: set[int] = set()
    for _, _, number, was in sorted(found):
        if number not in pairs and was not in taken:
            pairs[number] = was
            taken.add(was)


def _compared(old: Sequence[Mark], new: Sequence[Mark], at: Way, was: Way) -> list[Change]:
    """The changes in two lists; ``at`` and ``was`` lead to them. It recurses as
    deep as marks nest, which is no deeper than the tree of a page."""
    pairs: dict[int, int] = {}
    _by_place(old, new, pairs)
    _by_mark(old, new, pairs)
    if max(len(old), len(new)) <= ORDERED:
        _by_words(old, new, pairs)
    found = []
    for number, mark in enumerate(new):
        if number not in pairs:
            found.append(Change((*at, number), "new", None))
            continue
        other = old[pairs[number]]
        if other.mark != mark.mark:
            found += _changed(other, mark, (*at, number), (*was, pairs[number]))
    back = {there: here for here, there in pairs.items()}
    stood = 0
    for number in range(len(old)):
        if number in back:
            stood = back[number] + 1
        else:
            found.append(Change((*at, stood), "gone", (*was, number)))
    return found


def _changed(old: Mark, new: Mark, at: Way, was: Way) -> list[Change]:
    """A pair that differs. One that is looked into and whose points only moved
    has no change in it."""
    inward = old.kind == new.kind and (old.kind == "need" or (old.points and new.points))
    if not inward:
        return [Change(at, "changed", was)]
    own = [Change(at, "changed", was)] if old.own != new.own else []
    return own + _compared(old.points, new.points, at, was)


def compare(old: Sequence[Mark], new: Sequence[Mark]) -> tuple[Change, ...]:
    """What is new, changed and gone in ``new``, in the order of the page; what
    is gone stands before what is there now."""
    return tuple(sorted(_compared(old, new, (), ()),
                        key=lambda c: (c.at, c.kind != "gone", c.was or ())))
