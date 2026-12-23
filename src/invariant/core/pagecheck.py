"""What a page of the docs project is held to (ADR-047 D2, D3).

Two rules judge the pages a change touches, ``docs.page_size`` and
``docs.page_level`` (``core/rules``), and the assessment names every page that
does not fit (``domains/docs``). Both ask here, so the gate and the report
cannot disagree on:

- which pages a docs project has, and what each one is by where it lies
  (:class:`DocsHomes`);
- which of them may have any length (:func:`any_length`);
- which levels hold a page (:func:`levels_held`), which still owe one before
  the two rules start in a project (:func:`levels_owed`, ruling 9), and which
  page should lie on a level and does not (:func:`off_level`).

It reads the pages it is handed and says what is so. The verdict, the base a
page is compared with and the command that cuts one are ``core/rules``'; how
long a page is and what stands on it is ``core/pages``', and what a level is
``core/levels``'.
"""

from __future__ import annotations

import re
from collections.abc import Collection, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from . import needs, pages
from .guidelines import split_managed
from .levels import INDEX, Level, level_of
from .manifest import project_relative

#: What a page is, by where it lies: an architecture page; a decision record or
#: a page of its folder; the backlog's one page; a page of a backlog kept in a
#: folder; and any other page of the docs project.
ARCHITECTURE, RECORD, BACKLOG, ITEMS, OTHER = (
    "architecture", "record", "backlog", "items", "other"
)

#: The folder of the source directory that holds the decision records (ADR-018
#: D7), and a record's name, its page's and its folder's alike.
RECORDS_DIR = "decisions"
_RECORD = re.compile(r"^ADR-\d+")

#: The roles whose needs may stand alone on a page of any length (ruling 7):
#: one decision, or one work item.
ALONE_ROLES = ("decision", *needs.ITEM_ROLES)

#: Why a page may have any length.
WRITTEN = "written by invariant"
ALONE = "one decision or item alone"


def is_page(path: Path) -> bool:
    return path.suffix.lower() in pages.SUFFIXES


def read_page(path: Path) -> str:
    """The page's text; what is not UTF-8 is replaced, since its lines count
    all the same."""
    return path.read_bytes().decode("utf-8", errors="replace")


# -- where a page lies ----------------------------------------------------------


@dataclass(frozen=True)
class DocsHomes:
    """Where each kind of page lies in one checkout (``domain.value-object``).

    ``docs`` is ``paths.docs``, the architecture pages. ``srcdir`` is the docs
    project's source directory, ``None`` where a project has none. ``items``
    are the item stores kept beside the docs, each one page or a folder.
    """

    docs: Path
    srcdir: Path | None = None
    items: tuple[Path, ...] = ()

    @property
    def root(self) -> Path:
        """Where the pages are: the docs project, or the architecture pages
        alone where there is none (D2)."""
        return self.docs if self.srcdir is None else self.srcdir

    def record(self, page: Path) -> str | None:
        """The decision record ``page`` belongs to, ``ADR-<nnn>``, by its own
        name or its folder's; ``None`` for a page of none."""
        records = None if self.srcdir is None else self.srcdir / RECORDS_DIR
        if records is None or records not in page.parents:
            return None
        found = _RECORD.match(page.relative_to(records).parts[0])
        return found.group() if found else None

    def kind(self, page: Path) -> str:
        """What ``page`` is. A record and an item stay one where the
        architecture folder is the docs project itself."""
        if self.srcdir is not None and self.srcdir / RECORDS_DIR in page.parents:
            return OTHER if self.record(page) is None else RECORD
        if page in self.items:
            return BACKLOG
        if any(store in page.parents for store in self.items):
            return ITEMS
        return ARCHITECTURE if self.docs in page.parents else OTHER

    def pages(self) -> list[Path]:
        """Every page of the docs project, in order."""
        return _pages_in(self.root)

    def architecture_pages(self) -> list[Path]:
        """Every architecture page, in order."""
        return [page for page in _pages_in(self.docs) if self.kind(page) == ARCHITECTURE]


def _pages_in(folder: Path) -> list[Path]:
    return sorted(path for path in needs.tree_files(folder) if is_page(path))


def homes_of(manifest: Any, docs: Path, tree: Path | None = None) -> DocsHomes:
    """The homes of the project whose architecture pages lie in ``docs``, the
    others read against ``tree`` as ``core/needs.srcdir_of`` reads the source
    directory. An item store kept in another place than the docs
    (``records``) is none of the docs project's pages."""
    store = needs.docs_store_root(manifest)
    base = store or Path(manifest.root if tree is None else tree)
    items = []
    if manifest.get("records.backlog") == manifest.get("records.docs"):
        for key in ("items.path", "items.closed_path"):
            relative = project_relative(manifest.get(key), [store or manifest.root])
            if relative not in (None, "."):
                items.append((base / relative).resolve())
    return DocsHomes(Path(docs).resolve(), needs.srcdir_of(manifest, tree), tuple(items))


# -- how long it may be (D2) ------------------------------------------------------


def is_generated(text: str, suffix: str) -> bool:
    """Whether invariant writes the page itself: it begins with its marker."""
    fmt = "markdown" if suffix.lower() == ".md" else "sphinx"
    return split_managed(text, fmt)[0] is not None


def alone_directives(manifest: Any) -> frozenset[str]:
    """The directives one of whose needs may stand alone at any length."""
    return needs.directives_of(needs.types_of(manifest), ALONE_ROLES)


def any_length(text: str, suffix: str, directives: Collection[str]) -> str | None:
    """Why the limit leaves this page alone, or ``None`` where it holds it:
    invariant writes the page, or it holds one need of ``directives`` and
    nothing else (ruling 7). A Markdown page is only ever measured."""
    if is_generated(text, suffix):
        return WRITTEN
    if suffix.lower() == ".rst" and pages.holds_one(text, directives):
        return ALONE
    return None


# -- which level it lies on (D1, D2) ------------------------------------------------


def levels_held(homes: DocsHomes, levels: Sequence[Level]) -> frozenset[str]:
    """The ids of the levels that hold a page. An empty folder is none yet: a
    level appears with its first page (ruling 2)."""
    return frozenset(
        level.id for level in levels
        if any(map(is_page, needs.tree_files(homes.docs / level.folder)))
    )


def levels_owed(homes: DocsHomes, levels: Sequence[Level]) -> tuple[Level, ...]:
    """The levels that still owe a page before the project has its level pages:
    each required one with none or, where none is required, every level while
    none holds a page.

    The one condition of ruling 9. ``docs.page_size`` and ``docs.page_level``
    start in a project when this names no level, and the assessment reports
    the required ones it names. A folder that happens to be called
    ``components`` is no sign of a split.
    """
    held = levels_held(homes, levels)
    required = tuple(level for level in levels if level.required)
    if required:
        return tuple(level for level in required if level.id not in held)
    return () if held else tuple(levels)


def off_level(homes: DocsHomes, levels: Sequence[Level], page: Path) -> bool:
    """Whether ``page`` is an architecture page that should lie on a level and
    does not. The architecture's own index, a signpost and a page invariant
    writes itself need none."""
    if homes.kind(page) != ARCHITECTURE:
        return False
    relative = page.relative_to(homes.docs)
    if level_of(levels, relative.as_posix()) is not None:
        return False
    if len(relative.parts) == 1 and relative.stem == INDEX:
        return False
    text = read_page(page)
    return not (pages.is_signpost(text) or is_generated(text, page.suffix))
