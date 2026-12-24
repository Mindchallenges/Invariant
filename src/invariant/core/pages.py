"""A page of the documentation as text (ADR-047 D2, D6, D7).

What the size gate, the assessment, the item store and the page moves ask of
a page: how long it is, where its sections and its needs begin and end,
whether it holds one need alone, how pieces are packed into pages, and the
signpost an old page becomes. The text is reStructuredText; of a Markdown
page it is asked only how long it is and for one section by name.

Pure: everything takes text and returns what it found. Lines are 0-based and
ends are exclusive, as in a Python slice.
"""

from __future__ import annotations

import re
from collections.abc import Collection, Iterable, Sequence
from dataclasses import dataclass
from typing import Any

from .docformat import MarkdownReader, RstReader, rst_directives

#: The suffixes of a page, in either format a project's documents have.
SUFFIXES = (".rst", ".md")
#: The setting that says how long a page may be (ruling 3); null is no limit.
LIMIT_SETTING = "docs.pages.max_lines"
DEFAULT_LIMIT = 500

_HASHES = re.compile(r"^ {0,3}(#{1,6})(?:[ \t]|$)")
_ADORNED = re.compile(r"^([!-/:-@\[-`{-~])\1*[ \t]*$")
_LABEL = re.compile(r"^\.\. _(`[^`]+`|[^:`]+):[ \t]*$")
_FIELD = re.compile(r"^:[A-Za-z][\w -]*:")


def length(text: str) -> int:
    """How long a page is, in lines, as an editor counts them."""
    return len(text.splitlines())


def limit_of(manifest: Any) -> int | None:
    """The most lines a page of this project may have, ``None`` for no limit."""
    return manifest.get(LIMIT_SETTING, DEFAULT_LIMIT)


# -- sections -------------------------------------------------------------------


@dataclass(frozen=True)
class Section:
    """One section: ``start`` is its first line (an overline when it has one),
    ``body`` the line after its underline, ``own_end`` where the first section
    under it begins, ``end`` where the next one beside or above it does.
    ``depth`` is 0 for the page's title."""

    title: str
    depth: int
    start: int
    body: int
    own_end: int
    end: int


def sections(text: str) -> tuple[Section, ...]:
    """Every section of an rST page in order. Its depth is read as docutils
    reads it: by the order in which the underline styles first appear."""
    lines = text.splitlines()
    styles: list[tuple[str, bool]] = []
    heads: list[tuple[str, int, int, int]] = []
    for heading in RstReader().headings(text):
        title = heading.line - 1
        under = lines[title + 1].strip()
        over = title > 0 and lines[title - 1].strip() == under and bool(_ADORNED.match(under))
        style = (under[0], over)
        if style not in styles:
            styles.append(style)
        heads.append((heading.text, styles.index(style), title - over, title + 2))
    found = []
    for index, (title, depth, start, body) in enumerate(heads):
        after = heads[index + 1:]
        own_end = after[0][2] if after else len(lines)
        end = next((h[2] for h in after if h[1] <= depth), len(lines))
        found.append(Section(title, depth, start, body, own_end, end))
    return tuple(found)


def section_text(text: str, title: str, *, markdown: bool = False) -> str | None:
    """The first section called ``title``, with those under it, as it stands;
    ``None`` where the page has none."""
    lines = text.splitlines()
    spans = _markdown_spans(text) if markdown else (
        (section.title, section.start, section.end) for section in sections(text))
    found = next(((start, end) for name, start, end in spans if name == title), None)
    return None if found is None else "\n".join(lines[found[0]:found[1]]).rstrip() + "\n"


def _markdown_spans(text: str) -> list[tuple[str, int, int]]:
    """Each heading of a Markdown page with its first line and where the next
    one that is not under it begins."""
    lines = text.splitlines()
    heads = []
    for heading in MarkdownReader().headings(text):
        at = heading.line - 1
        hashes = _HASHES.match(lines[at])
        heads.append((heading.text, at, len(hashes[1]) if hashes is not None
                      else 1 if lines[at + 1].lstrip().startswith("=") else 2))
    return [(name, at, next((later for _name, later, other in heads[index + 1:]
                             if other <= depth), len(lines)))
            for index, (name, at, depth) in enumerate(heads)]


# -- needs and labels -----------------------------------------------------------


@dataclass(frozen=True)
class NeedBlock:
    """One need at the left edge of a page, with all that is indented under
    it; the blank lines after it are not its own."""

    id: str
    directive: str
    title: str
    start: int
    end: int


def need_blocks(text: str, directives: Collection[str]) -> tuple[NeedBlock, ...]:
    """The needs at the left edge written with one of ``directives``."""
    lines = text.splitlines()
    found = []
    for need in rst_directives(text):
        start = need.line - 1
        if need.name not in directives or lines[start][:1] in (" ", "\t"):
            continue
        found.append(NeedBlock(
            id=need.options.get("id", "").strip(), directive=need.name,
            title=need.argument, start=start, end=_block_end(lines, start),
        ))
    return tuple(found)


def _block_end(lines: Sequence[str], start: int) -> int:
    """The line after the last one indented under ``start``."""
    end = start + 1
    for index in range(start + 1, len(lines)):
        if not lines[index].strip():
            continue
        if lines[index][:1] not in (" ", "\t"):
            break
        end = index + 1
    return end


def labels(text: str) -> tuple[str, ...]:
    """The labels at the left edge (``.. _name:``), in order."""
    found = (_LABEL.match(line) for line in text.splitlines())
    return tuple(match.group(1).strip("`") for match in found if match)


def holds_one(text: str, directives: Collection[str]) -> bool:
    """Whether the page holds exactly one need of ``directives`` and nothing
    else: its title, labels, comments and fields (``:orphan:``) aside."""
    needs = need_blocks(text, directives)
    if len(needs) != 1:
        return False
    lines = text.splitlines()
    titles = sections(text)
    if len(titles) > 1:
        return False
    skipped = set(range(needs[0].start, needs[0].end))
    for section in titles:
        skipped |= set(range(section.start, section.body))
    index = 0
    while index < len(lines):
        line = lines[index]
        if index in skipped or not line.strip() or _LABEL.match(line) or _FIELD.match(line):
            index += 1
        elif line.startswith(".. ") and "::" not in line:
            index = _block_end(lines, index)  # a comment, with its body
        else:
            return False
    return True


# -- packing --------------------------------------------------------------------


def pack(sizes: Sequence[int], limit: int, overhead: int = 0) -> list[tuple[int, int]]:
    """Pieces of ``sizes`` lines packed into pages in order (rulings 6 and 7):
    as many as fit in ``limit`` with a page's ``overhead``, a new page when
    the next does not fit, and a piece too long for any page on one alone.
    Each page is the range of its pieces."""
    found: list[tuple[int, int]] = []
    start, held = 0, 0
    for index, size in enumerate(sizes):
        if index > start and held + size + overhead > limit:
            found.append((start, index))
            start, held = index, 0
        held += size
    if sizes:
        found.append((start, len(sizes)))
    return found


# -- signposts ------------------------------------------------------------------

#: The comment that says a page is a signpost, first after ``:orphan:``.
SIGNPOST = ".. invariant-signpost:"
_TARGET = re.compile(r":doc:`([^`<>]+)`")


@dataclass(frozen=True)
class Moved:
    """A heading of an old page and the documents its text is on now, written
    from the root of the docs project (``/architecture/system/index``)."""

    heading: str
    pages: tuple[str, ...]
    depth: int = 0


def render_signpost(title: str, moved: Iterable[Moved], *, why: str) -> str:
    """The page left at an old address: each heading it had, still an anchor
    where its name was the page's first, and where its text is now."""
    lines = [":orphan:", "", f"{SIGNPOST} the text of this page is on the pages below", "",
             title, "=" * len(title), "", why, "", *moved_lines(moved)]
    return "\n".join(lines) + "\n"


def moved_lines(moved: Iterable[Moved]) -> list[str]:
    """The list a signpost is made of. A page that only gave some of its
    sections away carries it for those (ADR-047 D6)."""
    lines: list[str] = []
    named: set[str] = set()
    for entry in moved:
        plain = entry.heading.replace("`", "")
        key = " ".join(plain.split()).casefold()
        shown = plain if key in named else f"_`{plain}`"
        named.add(key)
        first, *rest = [f":doc:`{page}`" for page in entry.pages]
        lines.append(f"- {shown}: {first}" + ("," if rest else ""))
        lines += [f"  {page}" + ("," if n < len(rest) else "") for n, page in enumerate(rest, 1)]
    return lines


def is_signpost(text: str) -> bool:
    return any(line.startswith(SIGNPOST) for line in text.splitlines()[:5])


def signpost_targets(text: str) -> set[str]:
    """The documents a signpost points to."""
    return set(_TARGET.findall(text)) if is_signpost(text) else set()
