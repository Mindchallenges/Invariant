"""A page as it is kept and sent: blocks in reading order, in parts (ADR-045 D10,
I20).

**A block** is what stands directly under a section: a heading, a paragraph, a
list, a need. It is what can be marked as changed, noted on or jumped to, so
the sections of the tree are said beside the blocks (:attr:`Block.section`,
:attr:`Page.contents`) and not around them. Its :attr:`~Block.mark` is a
fingerprint of its words and the kinds in it, so a picture's name, an address
or a place that moved is no change of words, and a need's status is one.

**Its marks go inward** (:class:`Mark`): a need, a list and a point of one that
holds blocks of its own are looked into, as deep as they go, so that what
changed in a long decision is one point of it. They lie in a file beside the
parts, since whoever compares two builds of a page reads all its marks and not
its words.

**A part** is a run of blocks of some :data:`PART_BYTES`, a file of its own. A
page of several megabytes is thus opened by its first part, and
:attr:`Page.places` says which block a place is, so the part it is in.
"""

from __future__ import annotations

import hashlib
import json
import re
import zlib
from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass, replace
from functools import lru_cache
from typing import Any

from .needs import NeedHead
from .tree import INLINE, Body, Node

#: How large a part grows before the next one starts. A block is never cut.
PART_BYTES = 64_000
#: The kinds whose own nodes have marks. Anything else changes as a whole.
LOOKED_INTO = frozenset({"need", "list", "item"})
#: How many words of a node its sketch keeps, and the digits of each: enough to
#: tell a changed paragraph from another, in fewer letters than most have.
SKETCH = 16
DIGITS = 3
_WORD = re.compile(r"\w+")
#: The most entries of one page's table of contents.
MAX_CONTENTS = 2000


@dataclass(frozen=True)
class Block:
    """One block of a page."""

    #: The same for the same words and kinds; two blocks of a page may share it.
    mark: str
    #: The first place it can be reached by, if it has one.
    place: str | None
    #: The place of the section it stands in, if that has one.
    section: str | None
    node: Node

    def to_plain(self) -> dict[str, Any]:
        return {"mark": self.mark, "place": self.place, "section": self.section,
                "node": self.node.to_plain()}

    @classmethod
    def from_plain(cls, raw: Mapping[str, Any]) -> Block:
        return cls(raw["mark"], raw["place"], raw["section"], Node.from_plain(raw["node"]))


@dataclass(frozen=True)
class Mark:
    """The mark of a block or of a node in it, with those further in.

    ``points`` are one for each of the node's own nodes, in their order, so the
    way to a point is the way to its node; there are none where the node is
    not looked into. ``like`` is a sketch of its words, by which a changed node
    is told from another that took its place. ``own`` is the mark of what is said above a need's text,
    its title and how it stands, and ``None`` for anything else.
    """

    kind: str
    mark: str
    place: str | None
    own: str | None = None
    points: tuple[Mark, ...] = ()
    #: What two nodes are told alike by (:func:`like_of`).
    like: str = ""

    def to_plain(self) -> dict[str, Any]:
        """It recurses, no deeper than the tree does."""
        return {"kind": self.kind, "mark": self.mark, "place": self.place, "own": self.own,
                "points": [point.to_plain() for point in self.points], "like": self.like}

    @classmethod
    def from_plain(cls, raw: Mapping[str, Any]) -> Mark:
        return cls(raw["kind"], raw["mark"], raw["place"], raw["own"],
                   tuple(map(cls.from_plain, raw["points"])), raw["like"])


@dataclass(frozen=True)
class Entry:
    """A line of a page's table of contents."""

    title: str
    #: 1 for the page's own title.
    depth: int
    place: str | None
    #: The block it leads to, counted over the whole page.
    block: int


@dataclass(frozen=True)
class Part:
    """A run of a page's blocks: the first, how many, and their size."""

    first: int
    blocks: int
    bytes: int


@dataclass(frozen=True)
class Page:
    """A page without its blocks."""

    name: str
    title: str
    before: str | None
    after: str | None
    contents: tuple[Entry, ...]
    places: Mapping[str, int]
    parts: tuple[Part, ...]
    #: What cannot be shown of it, counted by ``tree.DROPPED``'s words.
    dropped: Mapping[str, int]

    def part_of(self, block: int) -> int:
        """The number of the part that holds ``block``."""
        return next((number for number, part in enumerate(self.parts)
                     if part.first <= block < part.first + part.blocks), 0)

    def to_plain(self) -> dict[str, Any]:
        return {"name": self.name, "title": self.title, "before": self.before,
                "after": self.after, "contents": [vars(entry) for entry in self.contents],
                "places": dict(self.places), "parts": [vars(part) for part in self.parts],
                "dropped": dict(self.dropped)}

    @classmethod
    def from_plain(cls, raw: Mapping[str, Any]) -> Page:
        return cls(raw["name"], raw["title"], raw["before"], raw["after"],
                   tuple(Entry(**entry) for entry in raw["contents"]), raw["places"],
                   tuple(Part(**part) for part in raw["parts"]), raw["dropped"])


@dataclass(frozen=True)
class PartBody:
    """The blocks of one part, and the heads of the needs drawn in it."""

    blocks: tuple[Block, ...]
    needs: Mapping[str, NeedHead]

    def to_plain(self) -> dict[str, Any]:
        return {"blocks": [block.to_plain() for block in self.blocks],
                "needs": {name: need.to_plain() for name, need in self.needs.items()}}

    @classmethod
    def from_plain(cls, raw: Mapping[str, Any]) -> PartBody:
        return cls(tuple(Block.from_plain(block) for block in raw["blocks"]),
                   {name: NeedHead.from_plain(need) for name, need in raw["needs"].items()})


def written(value: Any) -> str:
    """JSON as short as it gets, the same for the same value."""
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def _drawn(node: Node, heads: Mapping[str, NeedHead]) -> dict[str, NeedHead]:
    return {need: heads[need] for part in node.walk()
            if (need := part.has.get("need")) in heads and part.kind == "need"}


def mark_of(node: Node, heads: Mapping[str, NeedHead]) -> str:
    """The fingerprint of what ``node`` says and the kinds it says it in."""
    digest = hashlib.sha256()
    for part in node.walk():
        said = [part.kind, part.text or ""]
        if part.kind == "need" and part.has["need"] in heads:
            said.append(heads[part.has["need"]].words())
        digest.update("\x1f".join(said).encode("utf-8") + b"\x1e")
    return digest.hexdigest()[:16]


@lru_cache(maxsize=20_000)
def _sign(word: str) -> str:
    """A word's fingerprint. A project uses the same few thousand again and again."""
    return f"{zlib.crc32(word.encode('utf-8')) >> (32 - 4 * DIGITS):0{DIGITS}x}"


def like_of(node: Node) -> str:
    """A sketch of the words in ``node``: the least :data:`SKETCH` of their
    fingerprints, :data:`DIGITS` digits each. As many of them are shared by two
    nodes as of their words (a MinHash), so how alike two are can be told
    without the words. Short words stand in every sentence and say nothing,
    unless there are no others."""
    words = {word for part in node.walk() for word in _WORD.findall((part.text or "").lower())}
    said = {word for word in words if len(word) > 3} or words
    return "".join(sorted(set(map(_sign, said)))[:SKETCH])


def marks_of(node: Node, heads: Mapping[str, NeedHead]) -> Mark:
    """``node``'s mark and those in it. An item that is one line has none in it:
    a line changes as a whole."""
    inward = node.kind in LOOKED_INTO and not any(n.kind in INLINE for n in node.nodes)
    points = tuple(marks_of(point, heads) for point in node.nodes) if inward else ()
    # A need is reached by its id, whatever other names it has.
    place, own = node.has.get("need") or next(iter(node.places), None), None
    if node.kind == "need" and place in heads:
        own = hashlib.sha256(heads[place].words().encode("utf-8")).hexdigest()[:16]
    return Mark(node.kind, mark_of(node, heads), place, own, points, like_of(node))


def whole_of(title: str, marks: Sequence[Mark]) -> str:
    """One mark for a whole page: the same as long as every block's is."""
    said = "\x1e".join((title, *(mark.mark for mark in marks)))
    return hashlib.sha256(said.encode("utf-8")).hexdigest()[:16]


def _blocks(tree: Node) -> Iterator[tuple[Node, str | None]]:
    """The blocks under every section, each with its section's place. A
    section's own places go to its first block: that is where it begins."""
    waiting: list[tuple[Node, str | None]] = [(tree, None)]
    ahead: tuple[str, ...] = ()
    while waiting:
        node, section = waiting.pop()
        if node.kind == "section":
            ahead += node.places
            section = node.places[0] if node.places else section
            waiting.extend((child, section) for child in reversed(node.nodes))
            continue
        if ahead:
            places = " ".join(dict.fromkeys((*ahead, *node.places)))
            node, ahead = replace(node, has={**node.has, "places": places}), ()
        yield node, section


def _contents(tree: Node, name: str, places: Mapping[str, int]) -> tuple[Entry, ...]:
    """The table of contents, from the list of links Sphinx makes of it. An
    entry that leads to another page is that page's, not this one's."""
    entries: list[Entry] = []
    waiting = [(node, 0) for node in reversed(tree.nodes)]
    while waiting and len(entries) < MAX_CONTENTS:
        node, depth = waiting.pop()
        if node.kind == "link":
            place = node.has.get("place")
            if node.has.get("page") == name and (place is None or place in places):
                entries.append(Entry(node.words(), depth, place, places.get(place or "", 0)))
            continue
        depth += node.kind == "list"
        waiting.extend((child, depth) for child in reversed(node.nodes))
    return tuple(entries)


def _parts(blocks: Sequence[Block],
           heads: Mapping[str, NeedHead]) -> Iterator[tuple[Part, PartBody]]:
    first = 0
    while first < len(blocks):
        size, last, needs = 0, first, {}
        while last < len(blocks) and size < PART_BYTES:
            drawn = _drawn(blocks[last].node, heads)
            size += len(written(blocks[last].to_plain()).encode("utf-8"))
            size += sum(len(written(need.to_plain()).encode("utf-8")) for need in drawn.values())
            needs |= drawn
            last += 1
        yield Part(first, last - first, size), PartBody(tuple(blocks[first:last]), needs)
        first = last


def cut(name: str, title: str, before: str | None, after: str | None, body: Body,
        contents: Body, heads: Mapping[str, NeedHead],
        ) -> tuple[Page, tuple[PartBody, ...], tuple[Mark, ...]]:
    """A page's body and its table of contents as what is kept of it: the page,
    its parts, and the marks of its blocks."""
    blocks, marks = [], []
    for node, section in _blocks(body.tree):
        marks.append(marks_of(node, heads))
        blocks.append(Block(marks[-1].mark, marks[-1].place, section, node))
    places: dict[str, int] = {}
    for number, block in enumerate(blocks):
        for node in block.node.walk():
            for place in node.places:
                places.setdefault(place, number)
    parts = list(_parts(blocks, heads))
    page = Page(name, title or name, before, after, _contents(contents.tree, name, places), places,
                tuple(part for part, _ in parts), body.dropped)
    return page, tuple(held for _, held in parts), tuple(marks)
