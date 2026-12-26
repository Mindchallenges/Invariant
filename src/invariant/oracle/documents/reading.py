"""An edition as the app reads it (ADR-045 I21, I22).

:class:`Reading` is one edition with what every answer about it needs, read
once: its book, its needs and where they are. It turns the kept values into the
contract's (:mod:`invariant.oracle.contract.documents`), an Adapter
(``patterns.rst#gof.adapter``) between the two: the store's shape may change
with a build of invariant, the contract's only with the app. An edition never
changes, so a reading may be kept as long as its edition is.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from functools import cached_property
from itertools import pairwise

from ...core.needs import NeedType
from ...core.needviews import PART_OF, View, Where, ask
from ..contract import documents as contract
from ..contract.shared import Detail
from . import said
from .compare import Change
from .kept import Book, Edition, Leaf
from .needs import DescribedNeed, NeedHead
from .pages import Page
from .tree import Node

#: What is left out without a word: a page's own look, and an address that is no
#: link any more but whose words are there.
_UNSAID = frozenset({"style", "address"})


def node_read(node: Node) -> contract.NodeRead:
    return contract.NodeRead(node.kind, node.text, node.has, tuple(map(node_read, node.nodes)))


class Reading:
    """One edition, whose id is ``made_of``."""

    def __init__(self, edition: Edition, made_of: str) -> None:
        self.edition = edition
        self.made_of = made_of

    @cached_property
    def book(self) -> Book:
        return self.edition.book()

    @cached_property
    def leaves(self) -> Mapping[str, Leaf]:
        return {leaf.name: leaf for leaf in self.book.pages}

    @cached_property
    def heads(self) -> Mapping[str, NeedHead]:
        return self.edition.needs()

    @cached_property
    def pages_of_needs(self) -> Mapping[str, str]:
        return self.edition.places_of_needs()

    @cached_property
    def described(self) -> tuple[DescribedNeed, ...]:
        return self.edition.described()

    @cached_property
    def lists(self) -> frozenset[str]:
        """The pages that only lead to others: some stand under each, and it describes no need."""
        pages, describing = self.book.pages, set(self.pages_of_needs.values())
        return frozenset(page.name for page, after in pairwise(pages)
                         if after.depth > page.depth and not after.loose
                         and page.name not in describing)

    # -- the book --------------------------------------------------------------

    def leaf(self, name: str | None) -> contract.Leaf | None:
        leaf = self.leaves.get(name) if name is not None else None
        return contract.Leaf(leaf.name, leaf.title, leaf.depth, leaf.part, leaf.loose) if leaf \
            else None

    def newest(self) -> Leaf | None:
        """The page that changed last."""
        dated = [leaf for leaf in self.book.pages if leaf.changed is not None]
        return max(dated, key=lambda leaf: leaf.changed or 0, default=None)

    # -- a page ----------------------------------------------------------------

    def subject(self, page: str) -> NeedHead | None:
        """The need a page is about: the one on it that is part of no other."""
        whole = [need for need in self.described if need.docname == page
                 and not any(over in self.heads for over in need.links.get(PART_OF, ()))]
        return self.heads[whole[0].id] if len(whole) == 1 else None

    def line(self, page: str, now: float) -> str:
        """How the page stands, and when it changed."""
        subject, changed = self.subject(page), self.leaves[page].changed
        stands = subject.status.capitalize() + "." if subject and subject.status else ""
        dated = f"Last changed {said.lately(changed, now)}." if changed is not None else ""
        return " ".join(part for part in (stands, dated) if part)

    def contents(self, page: Page) -> tuple[contract.Entry, ...]:
        return tuple(contract.Entry(entry.title, entry.depth, entry.place, page.part_of(entry.block))
                     for entry in page.contents)

    @staticmethod
    def missing(page: Page) -> str | None:
        count = sum(n for word, n in page.dropped.items() if word not in _UNSAID)
        return f"{said.many(count, 'part')} cannot be shown here." if count else None

    def view(self, need: str, types: Sequence[NeedType], group: str | None = None) -> View | None:
        pages = {leaf.name: Where(leaf.title, leaf.part) for leaf in self.book.pages}
        return ask(self.described, types, need, group, pages)

    # -- a part ----------------------------------------------------------------

    def need_read(self, head: NeedHead) -> contract.NeedRead:
        def link(id_: str) -> contract.NeedLink:
            known = self.heads.get(id_)
            return contract.NeedLink(id_, known.title if known else id_,
                                     self.pages_of_needs.get(id_))

        return contract.NeedRead(
            head.id, head.word, head.title, head.status,
            tuple(Detail(_worded(name), value) for name, value in head.fields.items()),
            tuple(contract.NeedLinks(_worded(name), tuple(map(link, ids)))
                  for name, ids in head.links.items()))

    def part(self, page: Page, number: int, changes: Iterable[Change] = (),
             before: Reading | None = None) -> contract.PartRead:
        """A part of ``page``, with the ``changes`` that are in it; ``before`` is
        the reading they are changes to."""
        if not page.parts:
            blocks, first, needs = (), 0, {}
        else:
            held = self.edition.part(page.name, number)
            blocks, first, needs = held.blocks, page.parts[number].first, dict(held.needs)
        marked: dict[int, list[contract.BlockChange]] = {}
        ending = []
        last = number >= len(page.parts) - 1
        for change in changes:
            block = change.at[0] - first
            here, after = 0 <= block < len(blocks), last and block == len(blocks)
            if not (here or after):
                continue
            node = None
            if change.kind == "gone" and before is not None and change.was is not None:
                node = before.node_at(page.name, change.was)
                needs.update({id_: before.heads[id_] for n in node.walk() if n.kind == "need"
                              and (id_ := n.has["need"]) in before.heads and id_ not in needs})
            if after and node is not None:
                ending.append(node_read(node))
            elif here:
                marked.setdefault(block, []).append(contract.BlockChange(
                    change.at[1:], change.kind, node_read(node) if node is not None else None))
        return contract.PartRead(
            number, tuple(contract.BlockRead(block.mark, block.place, block.section,
                                             node_read(block.node), tuple(marked.get(at, ())))
                          for at, block in enumerate(blocks)),
            {id_: self.need_read(head) for id_, head in needs.items()}, tuple(ending))

    def node_at(self, name: str, way: Sequence[int]) -> Node:
        """The node ``way`` leads to in the page ``name``."""
        page = self.edition.page(name)
        number = page.part_of(way[0])
        node = self.edition.part(name, number).blocks[way[0] - page.parts[number].first].node
        for step in way[1:]:
            node = node.nodes[step]
        return node


def _worded(name: str) -> str:
    """A field's or a link's name as words."""
    return name.replace("_", " ")
