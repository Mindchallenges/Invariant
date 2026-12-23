"""The proof that a move of text lost nothing (ADR-047 D6).

It is handed the old pages, the plan and the new pages, and nothing the
composer worked out. The cut (``core/pagemoves``) paints the pieces over an old
page, widest first; the proof asks each line which piece it stands in, builds
the page it expects from that and compares it with the one it reads back. A
fault in cutting or composing is then a difference, never a line that went
quietly.

Pure, as ``core/pagemoves`` is. The two share how a page is read (the lines a
heading takes, what only marks the block after it, which links are relative)
and nothing of what either works out.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass, replace

from . import pages
from .docformat import RstReader, normalise_heading, rst_directives
from .pagemoves import (
    DROPPED,
    EXPLICIT,
    MOST_NAMED,
    Composed,
    Key,
    Page,
    Piece,
    Words,
    excerpt,
    heading_lines,
    only_marks,
    pieces_of,
    relative_links,
    resolved,
    width,
    words_at,
)


@dataclass(frozen=True)
class _Entry:
    """One line of a page as the proof compares it: a heading by its title
    and depth, a blank line, or a line of text, and the old line it is."""

    kind: str
    text: str = ""
    depth: int = 0
    source: str | None = None
    line: int = 0

    def same(self, other: _Entry) -> bool:
        return (self.kind, self.text, self.depth) == (other.kind, other.text, other.depth)

    def said(self) -> str:
        if self.kind == "blank":
            return "a blank line"
        text = f'"{excerpt(self.text)}"'
        return f"the heading {text}, {self.depth + 1} deep" if self.kind == "head" else text


_GAP = _Entry("blank")


def proof(
    plan: Sequence[Page], drop: Sequence[Piece], sources: Mapping[str, str],
    composed: Sequence[Composed], *, directives: Collection[str],
    limit: int | None = None, alone: Collection[str] = (),
) -> tuple[str, ...]:
    """Every way the new pages, read back, are not the old ones moved by the
    plan; empty when nothing was lost, doubled or changed.

    Compared: each line of each piece in order, with only a heading's
    underline and a link's spelling free to differ; the needs with their
    title, options and content; the labels and what each stands over; every
    link's target; each page's length against ``limit``, which a page that
    holds one need of ``alone`` and nothing else may pass.
    """
    olds = {name: _Reading(name, text, directives) for name, text in sources.items()}
    whose = {name: _whose(old, plan, drop) for name, old in olds.items()}
    differences = [
        f"{name}:{n + 1} is on no new page: {excerpt(old.lines[n])}"
        for name, old in olds.items() for n, line in enumerate(old.lines)
        if line.strip() and _gone(whose[name][n], n in old.heads)
    ][:MOST_NAMED]
    by_name = {page.name: page for page in composed}
    if len(by_name) != len(composed) or set(by_name) != {page.name for page in plan}:
        return (*differences, "the new pages are not the ones the plan names")
    restored = []
    for number, page in enumerate(plan):
        new = by_name[page.name]
        text, wrong = _with_old_links(new)
        differences += wrong
        restored.append(text)
        expected = _expected(number, page, olds, whose)
        differences += _page_differences(new, text, expected, olds)
        if limit is not None and pages.length(new.text) > limit and not pages.holds_one(
            new.text, alone
        ):
            differences.append(
                f"{page.name} has {pages.length(new.text)} lines, and {limit} is the most "
                f"({pages.LIMIT_SETTING}): give part of it a page of its own"
            )
    differences += _needs_differ(sources.values(), restored, directives)
    differences += _labels_differ(
        [label for name, text in sources.items()
         for label in _labelled(text, _retitled(name, plan, olds, whose))],
        [label for text in restored for label in _labelled(text, {})],
    )
    return tuple(differences)


def _gone(key: Key | None, heading: bool) -> bool:
    """Whether a line of an old page goes nowhere: only a heading may."""
    return key is None or (key[0] == DROPPED and not heading)


class _Reading:
    """An old page as the proof reads it: for each line the sections around
    it, the need it is in and the block of its section's text it belongs to."""

    def __init__(self, name: str, text: str, directives: Collection[str]) -> None:
        self.name = name
        self.lines = text.splitlines()
        self.sections = pages.sections(text)
        self.heads = heading_lines(self.sections)
        self.around: list[tuple[int, ...]] = []
        path: tuple[int, ...] = ()
        starts = {section.start: at for at, section in enumerate(self.sections)}
        for line in range(len(self.lines)):
            at = starts.get(line)
            if at is not None:
                depth = self.sections[at].depth
                path = (*(n for n in path if self.sections[n].depth < depth), at)
            self.around.append(path)
        self.need: list[str | None] = [None] * len(self.lines)
        for block in pages.need_blocks(text, directives):
            self.need[block.start:block.end] = [block.id] * (block.end - block.start)
        self.follow = self._followed()
        self.links: dict[int, list[tuple[bool, str]]] = {}
        for link in RstReader().links(text):
            self.links.setdefault(link.line - 1, []).append(
                (link.document, resolved(name, link.target))
            )

    def _followed(self) -> list[int]:
        """For each line the one it belongs with: itself, or, for a label or a
        comment, the first line after it that is neither. Read from the end."""
        first: list[int] = []
        start = 0
        for index, line in enumerate(self.lines):
            edge = line[:1] not in ("", " ", "\t")
            start = index if edge or not index else start
            first.append(start)
        follow = list(range(len(self.lines)))
        after: int | None = None
        for index in range(len(self.lines) - 1, -1, -1):
            if not self.lines[index].strip():
                continue
            mark = index not in self.heads and only_marks(self.lines[first[index]])
            above_title = bool(self.sections) and index < self.sections[0].start
            if (mark or above_title) and after is not None:
                follow[index] = self.sections[0].start if above_title else after
            else:
                after = index
        return follow


def _whose(
    old: _Reading, plan: Sequence[Page], drop: Sequence[Piece]
) -> list[Key | None]:
    """For each line of an old page the piece it belongs to: the need it is
    in, else the shortest run of blocks around it, else its section's own
    text, else the nearest section that goes whole. Written apart from
    :func:`cut`, line by line where that one works piece by piece."""
    needs: dict[str, Key] = {}
    runs: dict[int, list[tuple[int, int, int, Key]]] = {}
    own: dict[int, Key] = {}
    whole: dict[int, Key] = {}
    for key, piece in pieces_of(plan, drop):
        if piece.source != old.name:
            continue
        if piece.need is not None:
            needs.setdefault(piece.need, key)
            continue
        for first, end in piece.lines or ():
            runs.setdefault(_ANYWHERE, []).append((end - first, first, end, key))
        stretch = _stretch(old, piece) if piece.section is not None else None
        if stretch is None:
            continue
        at, first, end = stretch
        if piece.text is not None:
            runs.setdefault(at, []).append((end - first, first, end, key))
        else:
            (whole if piece.whole else own).setdefault(at, key)
    found: list[Key | None] = []
    for index, line in enumerate(old.lines):
        if not line.strip():
            found.append(None)
            continue
        at = old.follow[index]
        around = old.around[at] or (_ANYWHERE,)
        here = [(size, key) for size, first, end, key in runs.get(_ANYWHERE, ())
                if first <= index < end]
        here += [(size, key) for size, first, end, key in runs.get(around[-1], ())
                 if first <= at < end]
        found.append(
            needs.get(old.need[at] or "")
            or (min(here)[1] if here else None)
            or own.get(around[-1])
            or next((whole[n] for n in reversed(around) if n in whole), None)
        )
    return found


#: The section of a run a command named by its lines: any.
_ANYWHERE = -1


def _stretch(old: _Reading, piece: Piece) -> tuple[int, int, int] | None:
    """The section a piece names, its first line and the one after its last;
    ``None`` where the page has no such place."""
    named = [n for n, section in enumerate(old.sections)
             if normalise_heading(section.title) == normalise_heading(piece.section or "")]
    if len(named) < piece.nth:
        return None
    at = named[piece.nth - 1]
    if piece.text is None:
        return (at, 0, len(old.lines))
    section = old.sections[at]
    begun = ended = None
    for index in range(section.body, section.own_end):
        previous = old.lines[index - 1]
        if (old.lines[index][:1] in ("", " ", "\t")
                or (previous.strip() and index != section.body and not EXPLICIT.match(previous))):
            continue
        said = words_at(old.lines, index, section.own_end)
        if begun is None:
            begun = index if said.startswith(" ".join(piece.text.split())) else None
        elif piece.until and said.startswith(" ".join(piece.until.split())):
            ended = index
            break
    if begun is None or (piece.until and ended is None):
        return None
    return (at, begun, section.own_end if ended is None else ended)


def _expected(
    number: int, page: Page, olds: Mapping[str, _Reading],
    whose: Mapping[str, Sequence[Key | None]],
) -> list[_Entry]:
    """The page the plan asks for, from the old pages' own lines."""
    entries: list[_Entry] = []
    led = _leading(number, page, olds, whose)
    if led is None:
        entries.append(_Entry("head", _titled(page, olds), 0))
    for at, item in enumerate(page.items):
        if isinstance(item, Words):
            entries += [_GAP] if entries else []
            entries += [_Entry("head", item.heading, 1), _GAP] if item.heading else []
            entries += [_Entry("line", line) if line.strip() else _GAP
                        for line in item.text.splitlines()]
            continue
        old = olds[item.source]
        mine = [n for n, key in enumerate(whose[item.source]) if key == (number, at)]
        held = {old.heads[n] for n in mine if n in old.heads}
        base = 0 if at == 0 and led is not None else 1
        last: int | None = None
        for index in mine:
            head = old.heads.get(index)
            if head is not None and index != old.sections[head].start:
                last = index
                continue
            blank = 0 if last is None else index - last - 1
            joined = last is not None and not any(
                old.lines[n].strip() for n in range(last + 1, index)
            )
            entries += [_GAP] * blank if joined else ([_GAP] if entries else [])
            last = index
            if head is None:
                entries.append(_Entry("line", old.lines[index], 0, item.source, index))
                continue
            title = old.sections[head].title
            if at == 0 and head == led and page.title is not None:
                title = page.title
            depth = base + sum(n in held for n in old.around[index][:-1])
            entries.append(
                _Entry("head", title, depth, item.source, old.sections[head].body - 2)
            )
    return entries


def _leading(
    number: int, page: Page, olds: Mapping[str, _Reading],
    whose: Mapping[str, Sequence[Key | None]],
) -> int | None:
    """The section whose heading is this page's title, as the plan has it."""
    first = page.items[0] if page.items else None
    if page.above or not isinstance(first, Piece) or first.text is not None:
        return None
    old = olds[first.source]
    if first.lines is not None:
        named = old.heads.get(old.follow[first.lines[0][0]])
    else:
        stretch = _stretch(old, first) if first.section is not None else None
        named = stretch[0] if stretch else None
    if named is None or whose[first.source][old.sections[named].start] != (number, 0):
        return None
    return named


def _titled(page: Page, olds: Mapping[str, _Reading]) -> str:
    """The title a page gets where no heading leads it."""
    first = page.items[0] if page.items else None
    if page.title is not None or not isinstance(first, Piece):
        return page.title or ""
    old = olds[first.source]
    if first.need is not None:
        line = next((old.lines[n] for n, need in enumerate(old.need) if need == first.need), "")
        return line.split("::", 1)[-1].strip()
    named = _stretch(old, first) if first.section is not None else None
    if named is not None:
        return old.sections[named[0]].title
    at = old.heads.get(old.follow[first.lines[0][0]]) if first.lines else None
    return "" if at is None else old.sections[at].title


def _retitled(
    name: str, plan: Sequence[Page], olds: Mapping[str, _Reading],
    whose: Mapping[str, Sequence[Key | None]],
) -> dict[int, str]:
    """The headings of an old page that a title of the plan took the place of,
    by the line each begins at."""
    found = {}
    for number, page in enumerate(plan):
        at = _leading(number, page, olds, whose)
        first = page.items[0] if page.items else None
        if (at is not None and page.title is not None and isinstance(first, Piece)
                and first.source == name):
            found[olds[name].sections[at].start] = page.title
    return found


def _with_old_links(new: Composed) -> tuple[str, list[str]]:
    """A new page with every link spelled as it was, and each claim of the
    composer's that its text does not bear out."""
    lines = new.text.splitlines()
    wrong = []
    for link in sorted(new.relinked, key=lambda link: (link.line, -link.start)):
        line = lines[link.line] if link.line < len(lines) else ""
        end = link.start + len(link.new)
        if line[link.start:end] != link.new:
            wrong.append(f"{new.name}:{link.line + 1} does not hold the link {link.new}")
            continue
        lines[link.line] = line[:link.start] + link.old + line[end:]
    return "\n".join(lines) + "\n", wrong


def _page_differences(
    new: Composed, text: str, expected: Sequence[_Entry], olds: Mapping[str, _Reading]
) -> list[str]:
    """How a new page read back differs from the one the plan asks for: its
    lines first, and only where they agree its links."""
    heads = {section.start: section for section in pages.sections(new.text)}
    under = {line for section in heads.values() for line in range(section.start, section.body)}
    entries: list[_Entry] = []
    for index, line in enumerate(text.splitlines()):
        section = heads.get(index)
        if section is not None:
            entries.append(_Entry("head", line.strip(), section.depth, line=index))
        elif index not in under:
            entries.append(_Entry("line", line, line=index) if line.strip()
                           else replace(_GAP, line=index))
    lines = new.text.splitlines()
    for section in heads.values():
        if len(lines[section.body - 1].rstrip()) < width(section.title):
            return [f'{new.name}:{section.body}: the underline of "{section.title}" is too short']
    for want, got in zip(expected, entries):
        if not want.same(got):
            was = f" ({want.source}:{want.line + 1})" if want.source else ""
            wanted = f"expected {want.said()}{was}"
            return [f"{new.name}:{got.line + 1}: {wanted}, found {got.said()}"]
    if len(expected) != len(entries):
        rest = expected[len(entries):] or entries[len(expected):]
        rest = [entry for entry in rest if entry.kind != "blank"] or rest
        what = "is missing" if len(expected) > len(entries) else "is there and not in the plan"
        was = f" ({rest[0].source}:{rest[0].line + 1})" if rest[0].source else ""
        return [f"{new.name}: {rest[0].said()}{was} {what}, and {len(rest) - 1} line(s) after it"]
    return _links_differ(new, text, expected, entries, olds)


def _links_differ(
    new: Composed, text: str, expected: Sequence[_Entry], entries: Sequence[_Entry],
    olds: Mapping[str, _Reading],
) -> list[str]:
    """The links that do not lead where they led: each the composer wrote
    anew, each it should have, and each the format's own reader finds."""
    here: dict[int, list[tuple[bool, str]]] = {}
    for link in RstReader().links(new.text):
        here.setdefault(link.line - 1, []).append(
            (link.document, resolved(new.name, link.target))
        )
    source = {got.line: want for want, got in zip(expected, entries) if want.source}
    wrong = [
        f"{new.name}:{link.line + 1}: {link.new} is not what {link.old} was"
        for link in new.relinked
        if link.line not in source or resolved(new.name, link.new) != resolved(
            str(source[link.line].source), link.old
        )
    ]
    claimed = {(link.line, link.old) for link in new.relinked}
    wrong += [
        f"{new.name}:{link.line + 1}: {link.target} still names a page beside the old one"
        for link in relative_links(text)
        if link.line in source and (link.line, link.target) not in claimed
        and resolved(new.name, link.target) != resolved(
            str(source[link.line].source), link.target
        )
    ]
    for line, want in source.items():
        there = olds[str(want.source)].links.get(want.line, [])
        if here.get(line, []) != there:
            wrong.append(f"{new.name}:{line + 1}: its links lead elsewhere than on "
                         f"{want.source}:{want.line + 1}")
    return wrong


def _needs_differ(
    sources: Collection[str], composed: Collection[str], directives: Collection[str]
) -> list[str]:
    """The needs that are on the old pages and not on the new, doubled, or not
    as they were; those inside a list or another need too."""
    before = Counter(need for text in sources for need in _needs_of(text, directives))
    after = Counter(need for text in composed for need in _needs_of(text, directives))
    lost, extra = before - after, after - before
    found = []
    for need in lost:
        same = any(other[0] == need[0] for other in extra)
        found.append(f"need {need[0] or need[2]} {'was changed' if same else 'was lost'}")
    found += [f"need {need[0] or need[2]} is there and was not" for need in extra
              if not any(other[0] == need[0] for other in lost)]
    return found


def _needs_of(text: str, directives: Collection[str]) -> list[tuple]:
    """Each need with its directive, title, options and lines as written."""
    lines = text.splitlines()
    found = []
    for need in rst_directives(text):
        if need.name not in directives:
            continue
        start = need.line - 1
        margin = len(lines[start]) - len(lines[start].lstrip())
        body = [lines[start][margin:]]
        for line in lines[start + 1:]:
            if line.strip() and len(line) - len(line.lstrip()) <= margin:
                break
            body.append(line[margin:] if line.strip() else "")
        while not body[-1]:
            body.pop()
        found.append((need.options.get("id", ""), need.name, need.argument,
                      tuple(sorted(need.options.items())), tuple(body)))
    return found


def _labels_differ(
    old: Sequence[tuple[str, str]], new: Sequence[tuple[str, str]]
) -> list[str]:
    """The labels that were lost or doubled, or that stand over something
    else than they did."""
    was, now = (Counter(label for label, _over in pairs) for pairs in (old, new))
    found = [f"label {label} was lost" for label in was if label not in now]
    found += [f"label {label} is there and was not" for label in now if label not in was]
    found += [f"label {label} is on the new pages {now[label]} times" for label in was
              if now[label] > was[label]]
    found += [f'label {label} no longer stands over "{excerpt(over)}"'
              for label, over in Counter(old) - Counter(new) if now[label] == was[label]]
    return found


def _labelled(text: str, titles: Mapping[int, str]) -> list[tuple[str, str]]:
    """Each label at the left edge with what it stands over: the title that
    ``titles`` has for a heading's line, else the heading or the line itself."""
    over = {section.start: section.title for section in pages.sections(text)} | dict(titles)
    waiting: list[str] = []
    found: list[tuple[str, str]] = []
    mark = False
    for index, line in enumerate(text.splitlines()):
        if not line.strip() or (mark and line[:1] in (" ", "\t")):
            continue
        mark = index not in over and only_marks(line)
        if mark:
            waiting += pages.labels(line)
            continue
        found += [(label, over.get(index, line.strip())) for label in waiting]
        waiting = []
    return found + [(label, "") for label in waiting]
