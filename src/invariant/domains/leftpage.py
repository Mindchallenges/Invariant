"""What becomes of a page its work items left (ADR-047 D7).

``item migrate`` moves a backlog's one page into a folder of the same docs
project (``domains/workitem``). An id may not stand twice in one build, so the
page cannot stay as it was, and whoever looked at it has to look at the folder
too. Worked out here, before the move writes anything:

- :func:`leave`: the signpost the page becomes, once every line of it is shown
  to be on a new page;
- :func:`widen`: the ruleset in which each guideline that watched the page
  watches the new place as well, by ``core/guidelines.widen_rule``;
- :func:`owed`: what is left for a person, each thing named: a setting that
  names the old page, the list that leads to it, a link written relative to it.

It writes nothing. The move writes it all in one step, or none of it.
"""

from __future__ import annotations

import re
from collections import Counter
from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from ..core import guidelines
from ..core.docformat import RstReader
from ..core.errors import UsageError
from ..core.items import INDEX_PAGE
from ..core.manifest import project_relative
from ..core.needs import ITEM_ROLES
from ..core.pages import Moved, need_blocks, render_signpost, sections
from ..core.rules import (
    RuleContext,
    guidelines_in_store,
    guidelines_tree,
    load_ruleset,
    policy_relpath,
)

#: How many lines, links or ids a message names before it counts the rest.
_NAMED = 10

#: What a signpost says above its list.
_WHY = (
    "The work items are on pages of their own, several on each. A page is named after "
    "the first item on it."
)

#: The settings the move itself says to change.
_SWITCHED = ("items.path", "items.closed_path")

#: A link target that does not depend on the page it is written on: from the
#: root of the docs project, a place on the page itself, or another address.
_ANYWHERE = re.compile(r"^(?:[/#]|[A-Za-z][A-Za-z0-9+.-]*:)")


@dataclass(frozen=True)
class Now:
    """Where the items are now (``domain.value-object``): the ``homes``, each a
    folder of pages or one page, ``where`` each item is by its id, and
    ``pages``, the text of every page of the homes."""

    homes: tuple[Path, ...]
    where: Mapping[str, Path]
    pages: Mapping[Path, str]

    def home_of(self, page: Path) -> Path:
        """The home a page belongs to: the nearest, since a closed store may be
        one page inside the open store's folder."""
        around = (home for home in self.homes if page == home or home in page.parents)
        return max(around, key=lambda home: len(home.parts))

    def index_of(self, home: Path) -> Path:
        """The page that leads to a home: its index, the first of its pages
        where it has none, and a home that is one page itself."""
        index = home / INDEX_PAGE
        return index if index in self.pages else min(
            page for page in self.pages if self.home_of(page) == home
        )


@dataclass(frozen=True)
class Left:
    """A page the items left (``domain.value-object``): its ``text`` from now
    on, a signpost, the ``homes`` its items are in, the one its title leads to
    first, and the ``strays``, each link that was written relative to it."""

    page: Path
    text: str
    homes: tuple[Path, ...]
    strays: tuple[str, ...] = ()


@dataclass(frozen=True)
class Widened:
    """The ruleset's file with its new text, and the rules that gained a place
    (``domain.value-object``). ``path`` is ``None`` where nothing is to be
    written, and ``notes`` say what is to be added or run by hand."""

    path: Path | None = None
    text: str = ""
    rules: tuple[str, ...] = ()
    notes: tuple[str, ...] = ()


def leave(leads: Mapping[Path, Path], now: Now, srcdir: Path) -> tuple[Left, ...]:
    """The signpost each old page becomes. ``leads`` maps an old page to the
    home its title leads to, and ``srcdir`` is the source directory of the
    docs project the old pages and that home lie in.

    Refused, with the lines named, where one of an old page would be on no
    page any more. Its headings are the signpost's.
    """
    there = Counter(line for text in now.pages.values() for line in text.splitlines())
    found = []
    for page, home in leads.items():
        text = page.read_text(encoding="utf-8")
        _refuse_loss(page, _lost(text, there), home)
        mine = [now.where[e.id] for e in need_blocks(text, ITEM_ROLES) if e.id in now.where]
        found.append(Left(
            page, _signpost(text, now.index_of(home), now.where, srcdir),
            tuple(dict.fromkeys([home, *map(now.home_of, mine)])), _strays(text),
        ))
    return tuple(found)


def _signpost(text: str, index: Path, where: Mapping[str, Path], srcdir: Path) -> str:
    """Each heading of the old page with the pages the items under it are on
    now; the title and a heading with no item lead to the ``index``."""

    def document(page: Path) -> str:
        return f"/{page.relative_to(srcdir).with_suffix('').as_posix()}"

    entries = need_blocks(text, ITEM_ROLES)
    heads = sections(text)
    moved = [Moved(heads[0].title if heads else "Backlog", (document(index),))]
    for head in heads[1:]:
        under = (entry.id for entry in entries if head.start <= entry.start < head.own_end)
        on = (where[item_id] for item_id in under if item_id in where)
        linked = [document(page) for page in on if page.is_relative_to(srcdir)]
        named = tuple(dict.fromkeys(linked or [document(index)]))
        moved.append(Moved(head.title, named, head.depth))
    return render_signpost(moved[0].heading, moved, why=_WHY)


def _lost(text: str, there: Counter[str]) -> list[str]:
    """Each line of an old page that no new page holds, with its number.
    ``there`` counts the new pages' lines; each one found is taken off it, so
    a line that stood twice has to be there twice."""
    heads = {number for head in sections(text) for number in range(head.start, head.body)}
    lost = []
    for number, line in enumerate(text.splitlines()):
        if not line.strip() or number in heads:
            continue
        if there[line] < 1:
            lost.append(f"line {number + 1} {line.strip()!r}")
        there[line] -= 1
    return lost


def _refuse_loss(page: Path, lost: Sequence[str], home: Path) -> None:
    if lost:
        raise UsageError(
            f"{page.name} would become a signpost, and {len(lost)} line(s) of it would be on "
            f"no page: {_some(lost)}. Put them on {home.name}/{INDEX_PAGE}, or take them off "
            f"{page.name}, then run this again. Nothing was written."
        )


def _strays(text: str) -> tuple[str, ...]:
    """Each link of an old page that is written relative to it, by the item it
    is in, and what it names. Its items lie deeper now, so it leads elsewhere."""
    entries = need_blocks(text, ITEM_ROLES)
    found = []
    for link in RstReader().links(text):
        if _ANYWHERE.match(link.target):
            continue
        holder = next((e.id for e in entries if e.start < link.line <= e.end), "the index")
        found.append(f"{holder} ({link.target})")
    return tuple(found)


# -- who watched the page -------------------------------------------------------


def widen(manifest: Any, left: Sequence[Left], *, admitted: bool) -> Widened:
    """The ruleset with the new place of each old page in every guideline that
    watches the page and not the place. ``admitted`` says that the caller asks
    for the docs lock before it writes a ruleset kept in a store; where nobody
    does, and where a list cannot be edited in place, what to add is said."""
    if not left:
        return Widened()
    ctx = RuleContext(manifest=manifest, cwd=Path(manifest.root))
    ruleset, failure = load_ruleset(ctx)
    if failure is not None:
        raise UsageError(
            f"{failure.message}, so it cannot be told which guideline watches the page the "
            f"items leave. Nothing was written.\n  {failure.detail}"
        )
    if ruleset is None:
        return Widened()
    spelled = str(policy_relpath(ctx, manifest.get("guidelines.ruleset")))
    path = guidelines_tree(ctx) / spelled
    text = path.read_bytes().decode("utf-8")
    rules: list[str] = []
    by_hand: list[str] = []
    for rule, globs in _unwatched(manifest, ruleset, left).items():
        try:
            if guidelines_in_store(manifest) and not admitted:
                raise guidelines.RulesetError(["it is kept in the project's store"])
            text = guidelines.widen_rule(text, rule, applies_to=globs)
        except guidelines.RulesetError as exc:
            by_hand.append(
                f"add {', '.join(globs)} to the applies_to of {rule} by hand: {spelled} cannot "
                f"be edited here ({'; '.join(exc.problems)})"
            )
        else:
            rules.append(rule)
    if not rules:
        return Widened(notes=tuple(by_hand))
    said = (
        f"{', '.join(rules)} in {spelled} watch{'es' if len(rules) == 1 else ''} the new place "
        "too: run invariant guidelines render"
    )
    return Widened(path, text, tuple(rules), (*by_hand, said))


def _unwatched(
    manifest: Any, ruleset: guidelines.Ruleset, left: Sequence[Left]
) -> dict[str, list[str]]:
    """By guideline, the globs of the new places it lacks of the old pages it
    watches."""
    found: dict[str, list[str]] = {}
    for signpost in left:
        old, places = _as_watched(manifest, signpost)
        for rule in ruleset.rules:
            if old is None or not _covers(rule.applies_to, old):
                continue
            missing = [glob for glob, page in places if not _covers(rule.applies_to, page)]
            if missing:
                held = found.get(rule.id, [])
                found[rule.id] = list(dict.fromkeys([*held, *missing]))
    return found


def _covers(globs: Sequence[str], page: str) -> bool:
    return any(guidelines.matches(page, glob) for glob in globs)


def _as_watched(manifest: Any, signpost: Left) -> tuple[str | None, list[tuple[str, str]]]:
    """An old page as a rule or a setting names it, and each new place as the
    glob that covers it, with a page of it. ``None`` outside the project."""
    roots = [manifest.root, Path(manifest.root).resolve()]
    places = []
    for home in signpost.homes:
        rel = project_relative(str(home), roots)
        if rel is not None and home.suffix == Path(INDEX_PAGE).suffix and not home.is_dir():
            places.append((rel, rel))
        elif rel is not None:
            places.append((f"{rel}/**", f"{rel}/{INDEX_PAGE}"))
    return project_relative(str(signpost.page), roots), places


# -- what is left for a person ----------------------------------------------------


def owed(manifest: Any, left: Sequence[Left]) -> tuple[str, ...]:
    """What the move does not do, a line for each thing."""
    said = []
    for signpost in left:
        old, places = _as_watched(manifest, signpost)
        page, home = signpost.page, signpost.homes[0]
        keys = [] if old is None or not places else [
            key for key in dict.fromkeys(_settings_naming(manifest.data, old, places[0][1]))
            if key not in _SWITCHED
        ]
        if keys:
            said.append(
                f"{', '.join(keys)} name{'s' if len(keys) == 1 else ''} {old}: name "
                f"{places[0][1].removesuffix(f'/{INDEX_PAGE}')} there too"
            )
        said.append(
            f"{old or page.name} is a signpost: in the toctree that lists {page.stem}, list "
            f"{home.name}/{Path(INDEX_PAGE).stem} in its place"
        )
        if signpost.strays:
            said.append(
                f"{len(signpost.strays)} link(s) were written relative to {signpost.page.name} "
                f"and lead elsewhere now: {_some(signpost.strays)}. Write them from the root "
                "of the docs project, with a / in front"
            )
    return tuple(said)


def _settings_naming(value: Any, old: str, new: str, key: str = "") -> Iterator[str]:
    """The dotted key of each setting with a path that covers ``old`` and not
    ``new``: what was scanned, allowed or left out there would not be here."""
    if isinstance(value, Mapping):
        for name, inner in value.items():
            yield from _settings_naming(inner, old, new, f"{key}.{name}".lstrip("."))
    elif isinstance(value, (list, tuple)):
        for inner in value:
            yield from _settings_naming(inner, old, new, key)
    elif isinstance(value, str) and _covers([value], old) and not _covers([value], new):
        yield key


def _some(named: Sequence[str]) -> str:
    more = f" and {len(named) - _NAMED} more" if len(named) > _NAMED else ""
    return "; ".join(named[:_NAMED]) + more
