"""Text moved from old pages to new ones (ADR-047 D6).

A move is a plan: which piece of which old page stands on which new page. A
piece is a section, alone or with all that is under it, a need, or a run of a
section's blocks; where two pieces cover a line, the narrower has it. This
module reads the plan (:func:`parse_plan`, :func:`expand`), cuts the old pages
by it (:func:`cut`), puts the new ones together (:func:`compose`) and says
where the text of each old heading is now (:func:`moved`). Whether nothing was
lost is not for it to say: ``core/moveproof`` reads the result back.

Pure: pages come in and go out as text, by their name from the root of the
docs project, without a suffix (``architecture/system/index``). ``core/pages``
reads sections, needs, labels and length, and nothing here reads them a second
way. A piece, a page and a plan are value objects (``domain.value-object``).
"""

from __future__ import annotations

import fnmatch
import posixpath
import re
import unicodedata
from bisect import bisect_right
from collections import Counter
from collections.abc import Collection, Iterator, Mapping, Sequence
from dataclasses import dataclass, field, replace
from typing import Any

from . import pages
from .docformat import _SCHEME, _rst_prose, normalise_heading

#: What a title of each depth is underlined with, whatever the old page used.
UNDERLINES = "=-~^\""
#: The one version of the plan's shape.
VERSION = 1
#: Where a need's name goes in the name of the page it gets.
NAME = "{name}"
#: How many lines a refusal names before it counts the rest.
MOST_NAMED = 10

#: A piece's place in the plan: its page and where on it, or a dropped heading's.
Key = tuple[int, int]
DROPPED = -1


# -- the plan -------------------------------------------------------------------


@dataclass(frozen=True)
class Piece:
    """What a plan names on an old page (``source``).

    ``section`` with nothing more is that section's own text, its heading
    included, ``nth`` choosing between two of one name; with ``whole`` it is
    everything under it too; with ``text`` it is the run of its blocks from
    the first that starts so up to the one that starts with ``until``.
    ``need`` is one need at the left edge, or a pattern of ids. ``lines`` are
    stretches a command found itself (0-based, ends exclusive), never a plan's.
    """

    source: str
    section: str | None = None
    nth: int = 1
    whole: bool = False
    text: str | None = None
    until: str | None = None
    need: str | None = None
    lines: tuple[tuple[int, int], ...] | None = None

    def __str__(self) -> str:
        if self.need is not None:
            return f"{self.source}: need {self.need}"
        if self.lines is not None:
            return f"{self.source}: lines {self.lines[0][0] + 1} to {self.lines[-1][1]}"
        said = f'{self.source}: section "{self.section}"'
        if self.nth > 1:
            said += f" ({self.nth})"
        if self.text is not None:
            return f'{said}, from "{self.text}"'
        return f"{said} with all under it" if self.whole else said


@dataclass(frozen=True)
class Words:
    """What the command itself adds to a page: the list of a folder's pages,
    or of a record's decisions, under a heading where it needs one."""

    text: str
    heading: str | None = None


@dataclass(frozen=True)
class Page:
    """A new page and what stands on it, in order.

    ``title`` takes the place of the first piece's heading, or stands over a
    piece that has none. With ``above`` it stands over every piece and each
    keeps its heading.
    """

    name: str
    items: tuple[Piece | Words, ...]
    title: str | None = None
    above: bool = False


@dataclass(frozen=True)
class Each:
    """A page for every need of ``source`` whose id matches one of ``ids``;
    :data:`NAME` in ``name`` stands for the need's own (:func:`page_name`)."""

    name: str
    source: str
    ids: tuple[str, ...]


@dataclass(frozen=True)
class Group:
    """How the index of a folder is titled, and the sentence under it."""

    title: str
    says: str = ""


@dataclass(frozen=True)
class Plan:
    """A plan as it is written: ``pages`` in the order their indexes list
    them, ``drop`` the headings that only stood over what went elsewhere,
    ``indexes`` by folder, and ``watch`` the globs a rule naming an old page
    watches from now on."""

    pages: tuple[Page | Each, ...]
    drop: tuple[Piece, ...] = ()
    indexes: Mapping[str, Group] = field(default_factory=dict)
    watch: Mapping[str, tuple[str, ...]] = field(default_factory=dict)

    def sources(self) -> tuple[str, ...]:
        """Every old page the plan names, in its order, once."""
        named = [
            source
            for page in self.pages
            for source in (
                [page.source] if isinstance(page, Each)
                else [item.source for item in page.items if isinstance(item, Piece)]
            )
        ]
        return tuple(dict.fromkeys([*named, *(piece.source for piece in self.drop)]))


_PLAN_KEYS = ("version", "pages", "drop", "indexes", "watch")
_PAGE_KEYS = ("page", "title", "pieces")
_EACH_KEYS = ("page", "needs")
_PIECE_KEYS = ("from", "section", "nth", "whole", "text", "until", "need")
_PAGE_NAME = re.compile(r"^[A-Za-z0-9{][\w.{}-]*(?:/[A-Za-z0-9{][\w.{}-]*)*$")


def plan_problems(raw: Any) -> list[str]:
    """Every reason ``raw``, a plan as YAML gave it, is no plan, by name.

    Only its shape is read here: whether an old page holds what the plan
    names is :func:`expand`'s and :func:`cut`'s to say.
    """
    if not isinstance(raw, Mapping):
        return [f"a plan is a mapping of {', '.join(_PLAN_KEYS)}, got {type(raw).__name__}"]
    problems = _unknown("the plan", raw, _PLAN_KEYS)
    if raw.get("version") != VERSION:
        problems.append(f"version must be {VERSION}, got {raw.get('version')!r}")
    entries = raw.get("pages")
    if not isinstance(entries, list) or not entries:
        problems.append("pages must be a list of the new pages, in the order they are listed")
        entries = []
    for number, entry in enumerate(entries, start=1):
        problems += _page_problems(f"pages[{number}]", entry)
    dropped = raw.get("drop") or []
    if not isinstance(dropped, list):
        problems.append("drop must be a list of sections")
        dropped = []
    for number, entry in enumerate(dropped, start=1):
        where = f"drop[{number}]"
        problems += _piece_problems(where, entry)
        if isinstance(entry, Mapping) and set(entry) - {"from", "section", "nth"}:
            problems.append(f"{where}: a heading is dropped by from, section and nth alone")
    problems += _index_problems(raw.get("indexes") or {})
    problems += _watch_problems(raw.get("watch") or {})
    return problems


def _unknown(where: str, entry: Mapping, keys: Sequence[str]) -> list[str]:
    return [
        f"{where}: {key!r} is not one of {', '.join(keys)}" for key in entry if key not in keys
    ]


def _one_line(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip()) and "\n" not in value.strip()


def _name_problem(where: str, value: Any, *, named: bool = False) -> list[str]:
    """Why ``value`` cannot name a page; ``named`` where it may hold ``{name}``."""
    if not isinstance(value, str) or not _PAGE_NAME.match(value):
        return [f"{where}: {value!r} is no page: write its path under paths.docs, no suffix"]
    if value.endswith(pages.SUFFIXES):
        return [f"{where}: {value} is written without its suffix"]
    if ("{" in value.replace(NAME, "") or "}" in value.replace(NAME, "")
            or (NAME in value) is not named):
        return [f"{where}: {value}: {NAME} stands in a page given for needs, and only there"]
    return []


def _page_problems(where: str, entry: Any) -> list[str]:
    if not isinstance(entry, Mapping):
        return [f"{where} must be a mapping of {', '.join(_PAGE_KEYS)}"]
    needs = entry.get("needs")
    keys = _EACH_KEYS if "needs" in entry else _PAGE_KEYS
    problems = _unknown(where, entry, keys)
    problems += _name_problem(where, entry.get("page"), named="needs" in entry)
    if "needs" in entry:
        ids = needs.get("ids") if isinstance(needs, Mapping) else None
        if not isinstance(needs, Mapping) or set(needs) != {"from", "ids"} or not (
            _one_line(ids) or (isinstance(ids, list) and ids and all(map(_one_line, ids)))
        ):
            problems.append(f"{where}: needs is {{from: <page>, ids: <pattern of ids>}}")
        else:
            problems += _name_problem(where, needs["from"])
        return problems
    if "title" in entry and not _one_line(entry["title"]):
        problems.append(f"{where}: title must be one line of text")
    pieces = entry.get("pieces")
    if not isinstance(pieces, list) or not pieces:
        return [*problems, f"{where}: pieces must be a list of what stands on the page"]
    for number, piece in enumerate(pieces, start=1):
        problems += _piece_problems(f"{where} ({entry.get('page')}), piece {number}", piece)
    return problems


def _piece_problems(where: str, entry: Any) -> list[str]:
    if not isinstance(entry, Mapping):
        return [f"{where} must be a mapping of {', '.join(_PIECE_KEYS)}"]
    problems = _unknown(where, entry, _PIECE_KEYS) + _name_problem(where, entry.get("from"))
    if ("section" in entry) == ("need" in entry):
        return [*problems, f"{where} names one thing: a section or a need"]
    problems += [
        f"{where}: {key} must be one line of text"
        for key in ("section", "need", "text", "until")
        if key in entry and not _one_line(entry[key])
    ]
    if "need" in entry and set(entry) - {"from", "need"}:
        problems.append(f"{where}: a need is named by from and need alone")
    nth = entry.get("nth", 1)
    if not isinstance(nth, int) or isinstance(nth, bool) or nth < 1:
        problems.append(f"{where}: nth counts the headings of that name from 1, got {nth!r}")
    if not isinstance(entry.get("whole", False), bool):
        problems.append(f"{where}: whole must be true or false")
    if "until" in entry and "text" not in entry:
        problems.append(f"{where}: until ends a run that text begins")
    if entry.get("whole") and "text" in entry:
        problems.append(f"{where}: a run of blocks is of the section's own text, never whole")
    return problems


def _index_problems(raw: Any) -> list[str]:
    if not isinstance(raw, Mapping):
        return ["indexes must map a folder to its title and what it says"]
    problems = []
    for folder, entry in raw.items():
        where = f"indexes: {folder}"
        problems += _name_problem("indexes", folder)
        if not isinstance(entry, Mapping) or not _one_line(entry.get("title")):
            problems.append(f"{where} needs a title of one line")
            continue
        problems += _unknown(where, entry, ("title", "says"))
        if "says" in entry and not isinstance(entry["says"], str):
            problems.append(f"{where}: says must be text")
    return problems


def _watch_problems(raw: Any) -> list[str]:
    if not isinstance(raw, Mapping):
        return ["watch must map an old page to the globs that are watched from now on"]
    problems = []
    for page, globs in raw.items():
        problems += _name_problem("watch", page)
        if not isinstance(globs, list) or not globs or not all(
            _one_line(glob) and not glob.startswith("/") and ".." not in glob.split("/")
            for glob in globs
        ):
            problems.append(f"watch: {page} needs a list of globs under paths.docs")
    return problems


def parse_plan(raw: Mapping[str, Any], home: str = "") -> Plan:
    """``raw`` as a plan, every page named from the docs project's root;
    ``home`` is where ``paths.docs`` lies under it. :func:`plan_problems` has
    already refused a bad one."""
    def named(page: str) -> str:
        return posixpath.join(home, page)

    def piece(entry: Mapping[str, Any]) -> Piece:
        return Piece(
            source=named(entry["from"]), section=entry.get("section"), nth=entry.get("nth", 1),
            whole=entry.get("whole", False), text=entry.get("text"), until=entry.get("until"),
            need=entry.get("need"),
        )

    def page(entry: Mapping[str, Any]) -> Page | Each:
        needs = entry.get("needs")
        if needs is not None:
            ids = needs["ids"]
            return Each(named(entry["page"]), named(needs["from"]),
                        (ids,) if isinstance(ids, str) else tuple(ids))
        title = entry.get("title")
        return Page(named(entry["page"]), tuple(map(piece, entry["pieces"])),
                    None if title is None else title.strip())

    return Plan(
        pages=tuple(map(page, raw["pages"])),
        drop=tuple(map(piece, raw.get("drop") or [])),
        indexes={
            named(folder): Group(entry["title"].strip(), (entry.get("says") or "").strip())
            for folder, entry in (raw.get("indexes") or {}).items()
        },
        watch={named(old): tuple(globs) for old, globs in (raw.get("watch") or {}).items()},
    )


_LITERAL_TITLE = re.compile(r"^``([^`]+)``(.*)$")
_NAME_LENGTH = 60


def slug(text: str) -> str:
    """``text`` as a file name: its words in small letters, joined by hyphens."""
    plain = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii")
    return re.sub(r"[^a-z0-9]+", "-", plain.lower()).strip("-")[:_NAME_LENGTH].strip("-")


def page_name(title: str) -> str:
    """The file name a page with this title gets: its slug, and of a title that
    is a path (```` ``core/rules`` ````) the last part's. ``index`` is the page
    that lists the others, so such a part keeps the parts before it."""
    text = " ".join(title.split())
    literal = _LITERAL_TITLE.match(text)
    path, rest = (literal.group(1), literal.group(2)) if literal else (text, "")
    if literal is None and " " in path:
        return slug(text)
    last = slug(path.rstrip("/").rsplit("/", 1)[-1] + rest)
    return last if last != "index" else slug(path + rest)


def expand(
    plan: Plan, sources: Mapping[str, str], directives: Collection[str]
) -> tuple[tuple[Page, ...], tuple[str, ...]]:
    """The plan's pages one by one, and what stops that: a page for each need
    a pattern names, in the order they stand on the old page, and a piece for
    each. A need another piece names by its id is that piece's."""
    needs = {name: pages.need_blocks(text, directives) for name, text in sources.items()}
    by_id = {
        (item.source, item.need)
        for page in plan.pages if isinstance(page, Page)
        for item in page.items if isinstance(item, Piece) and item.need and not _pattern(item.need)
    }
    problems: list[str] = []

    def matching(source: str, ids: Sequence[str]) -> list[pages.NeedBlock]:
        found = [
            need for need in needs[source]
            if (source, need.id) not in by_id
            and any(fnmatch.fnmatchcase(need.id, wanted) for wanted in ids)
        ]
        if not found:
            problems.append(f"{source}: no need is left for {', '.join(ids)}")
        return found

    made: list[Page] = []
    for page in plan.pages:
        if isinstance(page, Each):
            for need in matching(page.source, page.ids):
                name = page_name(need.title)
                if not name or name == "index":
                    problems.append(f"{page.source}: {need.id}'s title gives no page name; "
                                    f"name its page in the plan")
                    continue
                piece = Piece(page.source, need=need.id)
                made.append(Page(page.name.replace(NAME, name), (piece,)))
            continue
        items: list[Piece | Words] = []
        for item in page.items:
            if isinstance(item, Piece) and item.need and _pattern(item.need):
                items += [replace(item, need=n.id) for n in matching(item.source, (item.need,))]
            else:
                items.append(item)
        made.append(replace(page, items=tuple(items)))
    # Two names that differ by case alone are one file on many machines.
    seen = Counter(page.name.casefold() for page in made)
    for page in made:
        if seen.pop(page.name.casefold(), 1) > 1:
            problems.append(f"{page.name} is named more than once in the plan")
    return tuple(made), tuple(problems)


def _pattern(text: str) -> bool:
    return any(sign in text for sign in "*?[")


# -- an old page, read once -------------------------------------------------------


EXPLICIT = re.compile(r"^\.\.(?:[ \t]+(.*))?$")
_TABLE_EDGE = re.compile(r"^=+(?: +=+)+[ \t]*$")
_FIELD = re.compile(r"^:[A-Za-z][\w -]*:")


def only_marks(line: str) -> bool:
    """Whether a block that begins so only marks the one after it: a label, a
    comment (the privacy marker is one) or an index entry."""
    if pages.labels(line):
        return True
    explicit = EXPLICIT.match(line)
    if explicit is None:
        return False
    body = explicit.group(1) or ""
    return body.startswith("index::") or ("::" not in body and body[:1] not in ("_", "[", "|"))


def _blocks(lines: Sequence[str], start: int, end: int) -> list[tuple[int, int]]:
    """The blocks at the left edge between two lines: a paragraph, a list, a
    table or a directive, each with all that is indented under it."""
    found: list[tuple[int, int]] = []
    for index in range(start, end):
        if not lines[index].strip():
            continue
        if found and not _opens(lines, *found[-1], index):
            found[-1] = (found[-1][0], index + 1)
        else:
            found.append((index, index + 1))
    return found


def _opens(lines: Sequence[str], first: int, stop: int, index: int) -> bool:
    """Whether the line ``index`` begins a block of its own after the one
    whose lines so far are ``first`` up to ``stop``."""
    if lines[index][:1] in (" ", "\t"):
        return False
    if EXPLICIT.match(lines[first]):
        return True
    if stop == index:
        return False
    # A simple table may hold blank lines: it ends at an edge with one after it.
    inside = _TABLE_EDGE.match(lines[first]) and (
        stop - 1 == first or not _TABLE_EDGE.match(lines[stop - 1])
    )
    return not inside


def words_at(lines: Sequence[str], start: int, end: int) -> str:
    """The words at a line up to the next blank one, however they are wrapped."""
    stop = next((n for n in range(start, end) if not lines[n].strip()), end)
    return " ".join(" ".join(lines[start:stop]).split())


@dataclass(frozen=True)
class Stand:
    """A block with what marks it: ``top`` is its first label's or comment's
    line, ``first`` its own first line, ``end`` the one after its last."""

    top: int
    first: int
    end: int


def _stands(lines: Sequence[str], start: int, end: int) -> tuple[list[Stand], int | None]:
    """The blocks between two lines, each with its marks, and where the marks
    begin that no block follows (they are the next heading's)."""
    found: list[Stand] = []
    top: int | None = None
    for first, stop in _blocks(lines, start, end):
        if only_marks(lines[first]):
            top = first if top is None else top
            continue
        found.append(Stand(first if top is None else top, first, stop))
        top = None
    return found, top


def heading_lines(sections: Sequence[pages.Section]) -> dict[int, int]:
    """Which section's heading a line is part of, for each line of one."""
    return {line: at for at, section in enumerate(sections)
            for line in range(section.start, section.body)}


@dataclass(frozen=True)
class OldPage:
    """An old page: the section each line of a heading is of (``heads``),
    where each section begins (``tops``, what marks its heading included), the
    blocks of its own text, and its links that are relative to it, by line."""

    name: str
    lines: tuple[str, ...]
    sections: tuple[pages.Section, ...]
    heads: Mapping[int, int]
    needs: tuple[pages.NeedBlock, ...]
    tops: tuple[int, ...]
    stands: tuple[tuple[Stand, ...], ...]
    links: Mapping[int, tuple[_Link, ...]]

    @classmethod
    def read(cls, name: str, text: str, directives: Collection[str]) -> OldPage:
        lines = tuple(text.splitlines())
        sections = pages.sections(text)
        begins = next((n for n, line in enumerate(lines) if line.strip()), 0)
        tops, stands = [begins] if sections else [], []
        for number, section in enumerate(sections):
            here, above = _stands(lines, section.body, section.own_end)
            if number + 1 < len(sections):
                tops.append(section.own_end if above is None else above)
            elif above is not None:
                here.append(Stand(above, above, len(lines)))
            stands.append(tuple(here))
        links: dict[int, list[_Link]] = {}
        for link in relative_links(text):
            links.setdefault(link.line, []).append(link)
        return cls(name, lines, sections, heading_lines(sections),
                   pages.need_blocks(text, directives), tuple(tops), tuple(stands),
                   {line: tuple(found) for line, found in links.items()})

    def own(self, at: int) -> tuple[int, int]:
        """The lines of a section's own text, its heading and marks included."""
        after = self.tops[at + 1] if at + 1 < len(self.tops) else len(self.lines)
        return self.tops[at], after

    def under(self, at: int) -> tuple[int, int]:
        """The lines of a section with all that is under it."""
        depth = self.sections[at].depth
        after = next((n for n in range(at + 1, len(self.sections))
                      if self.sections[n].depth <= depth), None)
        return self.tops[at], len(self.lines) if after is None else self.tops[after]

    def enclosing(self, at: int) -> Iterator[int]:
        """The sections around one, the nearest first."""
        depth = self.sections[at].depth
        for number in range(at - 1, -1, -1):
            if self.sections[number].depth < depth:
                depth = self.sections[number].depth
                yield number

    def find(self, piece: Piece) -> int:
        """Which section a piece names; :class:`LookupError` says why none."""
        wanted = normalise_heading(piece.section or "")
        found = [n for n, section in enumerate(self.sections)
                 if normalise_heading(section.title) == wanted]
        if not found:
            raise LookupError(f'{self.name} has no heading "{piece.section}"')
        if piece.nth > len(found):
            raise LookupError(f'{self.name} has {len(found)} heading(s) "{piece.section}", '
                              f"and the plan names number {piece.nth}")
        return found[piece.nth - 1]

    def spans(self, piece: Piece) -> list[tuple[int, int]]:
        """The lines a piece names, without the blank ones after them;
        :class:`LookupError` says why it names none."""
        named = [self._lines_of(piece)] if piece.lines is None else piece.lines
        return [(first, self.trimmed(first, end)) for first, end in named]

    def trimmed(self, first: int, end: int) -> int:
        """The end of a stretch without the blank lines it ends in."""
        while end > first and not self.lines[end - 1].strip():
            end -= 1
        return end

    def _lines_of(self, piece: Piece) -> tuple[int, int]:
        if piece.need is not None:
            return self._need(piece.need)
        at = self.find(piece)
        if piece.text is not None:
            return self._run(piece, at)
        return self.under(at) if piece.whole else self.own(at)

    def _need(self, need_id: str) -> tuple[int, int]:
        found = [need for need in self.needs if need.id == need_id]
        if len(found) != 1:
            why = "more than once" if found else (
                "not at the left edge, or not at all: inside a list or another need it goes "
                "with the text around it"
            )
            raise LookupError(f"{self.name} holds {need_id} {why}")
        tops = {stand.first: stand.top for section in self.stands for stand in section}
        return tops.get(found[0].start, found[0].start), found[0].end

    def _run(self, piece: Piece, at: int) -> tuple[int, int]:
        stands = self.stands[at]
        first = next((n for n, stand in enumerate(stands)
                      if self._begins(stand, piece.text or "")), None)
        if first is None:
            raise LookupError(f'{self.name}, "{piece.section}": no block of its own text starts '
                              f'with "{piece.text}"')
        if piece.until is None:
            return stands[first].top, self.own(at)[1]
        end = next((stand.top for stand in stands[first + 1:]
                    if self._begins(stand, piece.until)), None)
        if end is None:
            raise LookupError(f'{self.name}, "{piece.section}": after "{piece.text}" no block '
                              f'starts with "{piece.until}"')
        return stands[first].top, end

    def _begins(self, stand: Stand, words: str) -> bool:
        """Whether a block starts with ``words``, however they are wrapped; its
        first mark may be named as well as itself."""
        wanted = " ".join(words.split())
        return any(words_at(self.lines, at, stand.end).startswith(wanted)
                   for at in range(stand.top, stand.first + 1))

    def leads(self, piece: Piece) -> int | None:
        """The section whose heading a piece begins with, if it does."""
        if piece.lines is not None:
            first = piece.lines[0][0]
            return self.tops.index(first) if first in self.tops else None
        return self.find(piece) if piece.section is not None and piece.text is None else None


# -- links written relative to a page -----------------------------------------------


@dataclass(frozen=True)
class _Link:
    """The target of a link as it stands on a line. ``rooted`` where it names a
    page or a download, which may be written from the docs project's root; else
    it is the path a directive or a browser needs, and stays relative."""

    line: int
    start: int
    end: int
    target: str
    rooted: bool


_ROLE = re.compile(r"(?<![\w`]):(?:std:)?(?:doc|download):`([^`]+)`")
_HYPERLINK = re.compile(r"(?<![:\w])`[^`]*?<([^<>`]+)>`__?(?!\w)")
_LITERAL = re.compile(r"``(?!\s)(?:(?!\n[ \t]*\n).)*?(?<!\s)``(?!`)", re.DOTALL)
_TITLED = re.compile(r"<([^<>]+)>\s*$")
_TOCTREE = re.compile(r"^([ \t]*)\.\.[ \t]+toctree::")
_FILE = re.compile(
    r"^[ \t]*\.\.[ \t]+(?:\|[^|]+\|[ \t]+)?(?:include|literalinclude|image|figure)::[ \t]+(\S.*)$"
)
_DEFINED = re.compile(r"^[ \t]*\.\.[ \t]+_(?:`[^`]+`|[^:`]+):[ \t]+(\S.*)$")


def relative_links(text: str) -> list[_Link]:
    """Every link of a page written relative to it, in order. A role or a
    hyperlink may be wrapped over two lines, which is why this reads the text
    and not each line; what is code or a comment holds no link."""
    kept = _rst_prose(text)
    found: list[_Link] = []
    prose: list[str] = []
    toctree: int | None = None

    def add(line: int, start: int, target: str, rooted: bool) -> None:
        plain = target.strip()
        start += len(target) - len(target.lstrip())
        if (plain and plain != "self" and "\n" not in plain and plain[0] not in "/<"
                and not _SCHEME.match(plain) and not plain.endswith("_")):
            found.append(_Link(line, start, start + len(plain), plain, rooted))

    for number, line in enumerate(kept):
        prose.append(" " * len(line or ""))
        if line is None:
            continue
        indent = len(line) - len(line.lstrip(" \t"))
        if toctree is not None and line.strip():
            if indent > toctree:
                if line.strip()[0] != ":":
                    titled = _TITLED.search(line)
                    start = titled.start(1) if titled else 0
                    add(number, start, titled.group(1) if titled else line, True)
                continue
            toctree = None
        opened = _TOCTREE.match(line)
        if opened:
            toctree = len(opened.group(1))
            continue
        named = _FILE.match(line) or _DEFINED.match(line)
        if named:
            add(number, named.start(1), named.group(1), False)
            continue
        prose[-1] = line
    joined = "\n".join(prose)
    joined = _LITERAL.sub(lambda match: re.sub(r"[^\n]", " ", match.group()), joined)
    starts = [0]
    for line in prose:
        starts.append(starts[-1] + len(line) + 1)
    for pattern, rooted in ((_ROLE, True), (_HYPERLINK, False)):
        for match in pattern.finditer(joined):
            if re.search(r"\n[ \t]*\n", match.group()):
                continue
            titled = _TITLED.search(match.group(1)) if rooted else None
            at = match.start(1) + (titled.start(1) if titled else 0)
            target = titled.group(1) if titled else match.group(1)
            bare = target.lstrip("~! \t\n") if rooted else target
            at += len(target) - len(bare)
            line = bisect_right(starts, at) - 1
            add(line, at - starts[line], bare, rooted)
    return sorted(found, key=lambda link: (link.line, link.start))


def resolved(page: str, target: str) -> str:
    """What a link on ``page`` names, from the docs project's root; an address
    elsewhere, and a place on the page itself, as they are."""
    if _SCHEME.match(target) or target[:1] in ("#", "?", ""):
        return target
    path, tail = re.match(r"([^#?]*)(.*)", target, re.DOTALL).groups()  # type: ignore[union-attr]
    joined = path.lstrip("/") if path.startswith("/") else posixpath.join(
        posixpath.dirname(page), path
    )
    slash = "/" if path.endswith("/") else ""
    return posixpath.normpath(joined) + slash + tail


#: A folder deep enough that no path climbs out of it: relative paths are
#: worked out inside it, on names alone.
_DEEP = "/" + "x/" * 40


def _spelled(page: str, link: _Link, old: str) -> str:
    """The target of a link moved from ``old`` as ``page`` writes it: as it
    was where it still names the same."""
    named = resolved(old, link.target)
    if resolved(page, link.target) == named:
        return link.target
    if link.rooted and not named.startswith("../"):
        return "/" + named
    path, tail = re.match(r"([^#?]*)(.*)", named, re.DOTALL).groups()  # type: ignore[union-attr]
    slash = "/" if path.endswith("/") else ""
    return posixpath.relpath(_DEEP + path, _DEEP + posixpath.dirname(page)) + slash + tail


# -- cutting ----------------------------------------------------------------------


def pieces_of(plan: Sequence[Page], drop: Sequence[Piece]) -> Iterator[tuple[Key, Piece]]:
    """Every piece with its place in the plan."""
    for number, page in enumerate(plan):
        for at, item in enumerate(page.items):
            if isinstance(item, Piece):
                yield (number, at), item
    for number, piece in enumerate(drop):
        yield (DROPPED, number), piece


@dataclass(frozen=True)
class Cut:
    """The old pages and, for each line of each, the piece it belongs to;
    ``problems`` is why the plan does not place every line once."""

    olds: Mapping[str, OldPage]
    owners: Mapping[str, tuple[Key | None, ...]]
    problems: tuple[str, ...] = ()

    def runs(self, source: str, key: Key) -> list[list[int]]:
        """The lines of a piece in the stretches a narrower one left of it,
        the blank lines inside a stretch included."""
        lines, owner = self.olds[source].lines, self.owners[source]
        found: list[list[int]] = []
        for index, line in enumerate(lines):
            if not line.strip() or owner[index] != key:
                continue
            between = range(found[-1][-1] + 1, index) if found else range(0)
            if found and not any(lines[n].strip() for n in between):
                found[-1] += [*between, index]
            else:
                found.append([index])
        return found


def cut(
    plan: Sequence[Page], drop: Sequence[Piece], sources: Mapping[str, str],
    directives: Collection[str],
) -> Cut:
    """The old pages cut by the plan: each piece painted over the lines it
    names, the widest first, so that the narrowest one has a line."""
    olds = {name: OldPage.read(name, text, directives) for name, text in sources.items()}
    spans: dict[str, list[tuple[int, int, Key]]] = {name: [] for name in olds}
    problems: list[str] = []
    named = dict(pieces_of(plan, drop))
    for key, piece in named.items():
        try:
            spans[piece.source] += [
                (first, end, key) for first, end in olds[piece.source].spans(piece)
            ]
        except LookupError as exc:
            problems.append(str(exc.args[0]))
    twice: list[tuple[str, int]] = []
    unplaced: list[tuple[str, int]] = []
    owners: dict[str, tuple[Key | None, ...]] = {}
    for name, old in olds.items():
        owner: list[Key | None] = [None] * len(old.lines)
        painted: list[tuple[int, int]] = []
        for first, end, key in sorted(spans[name], key=lambda span: (span[0] - span[1], span[0])):
            for left, right in painted:
                inside = left <= first and end <= right and (left, right) != (first, end)
                if not inside:
                    twice += [(name, n) for n in range(max(left, first), min(right, end))
                              if old.lines[n].strip()]
            painted.append((first, end))
            owner[first:end] = [key] * (end - first)
        owners[name] = tuple(owner)
        unplaced += [(name, n) for n, line in enumerate(old.lines)
                     if line.strip() and owner[n] is None]
    if not problems:
        problems += _left_over(olds, owners, named)
        problems += _at_lines("go to no page", unplaced, olds)
        problems += _at_lines("are placed twice", sorted(set(twice)), olds)
    return Cut(olds, owners, tuple(problems))


def _left_over(
    olds: Mapping[str, OldPage], owners: Mapping[str, tuple[Key | None, ...]],
    named: Mapping[Key, Piece],
) -> list[str]:
    """The pieces nothing is left of, and the dropped headings something is."""
    held: dict[Key, list[int]] = {key: [] for key in named}
    for name, owner in owners.items():
        for index, key in enumerate(owner):
            if key is not None and olds[name].lines[index].strip():
                held[key].append(index)
    problems = []
    for key, piece in named.items():
        old = olds[piece.source]
        if not held[key]:
            problems.append(f"{piece}: everything it names is named more closely elsewhere")
        elif key[0] == DROPPED:
            rest = [n for n in held[key] if n not in old.heads]
            if rest:
                problems.append(
                    f"{piece} is dropped, but {len(rest)} line(s) still belong to it, the first "
                    f"at {piece.source}:{rest[0] + 1}: {excerpt(old.lines[rest[0]])}"
                )
    return problems


def _at_lines(
    what: str, found: Sequence[tuple[str, int]], olds: Mapping[str, OldPage]
) -> list[str]:
    """One problem that names the first lines it is about and counts the rest."""
    if not found:
        return []
    shown = [f"    {name}:{n + 1}: {excerpt(olds[name].lines[n])}"
             for name, n in found[:MOST_NAMED]]
    more = len(found) - len(shown)
    return ["\n".join([f"{len(found)} line(s) {what}:", *shown,
                       *([f"    and {more} more"] if more else [])])]


def excerpt(line: str) -> str:
    text = line.strip()
    return text if len(text) <= 80 else text[:77] + "..."


# -- composing --------------------------------------------------------------------


@dataclass(frozen=True)
class Relinked:
    """A link the composer wrote anew: where it stands on the new page, and
    its target before and after. The proof takes none of it on trust."""

    line: int
    start: int
    old: str
    new: str


@dataclass(frozen=True)
class Composed:
    """A new page as it will be written."""

    name: str
    text: str
    relinked: tuple[Relinked, ...] = ()


def width(text: str) -> int:
    """How many columns a title takes: its underline is that long."""
    return sum(
        0 if unicodedata.combining(sign)
        else 2 if unicodedata.east_asian_width(sign) in "WF" else 1
        for sign in text
    )


def heading(title: str, depth: int = 0) -> list[str]:
    """A title of that depth and its underline."""
    return [title, UNDERLINES[depth] * width(title)]


def compose(cut: Cut, plan: Sequence[Page]) -> tuple[tuple[Composed, ...], tuple[str, ...]]:
    """The new pages of a cut without problems, and what stops one: a page
    with no title to take, a heading too deep, a link that cannot be moved."""
    made, problems = [], []
    for number, page in enumerate(plan):
        writer = _Writer(cut, number, page)
        made.append(writer.write())
        problems += [f"{page.name}: {problem}" for problem in writer.problems]
    return tuple(made), tuple(problems)


def default_title(page: Page, old: OldPage | None) -> str | None:
    """A page's title where the plan gives none: the heading its first piece
    is of, or its first need's title."""
    first = page.items[0] if page.items else None
    if page.title is not None or old is None or not isinstance(first, Piece):
        return page.title
    if first.section is not None:
        return old.sections[old.find(first)].title
    if first.need is not None:
        return next((need.title for need in old.needs if need.id == first.need), None)
    at = old.leads(first)
    return None if at is None else old.sections[at].title


class _Writer:
    """One new page being put together, line by line."""

    def __init__(self, cut: Cut, number: int, page: Page) -> None:
        self.cut, self.number, self.page = cut, number, page
        self.lines: list[str] = []
        self.relinked: list[Relinked] = []
        self.problems: list[str] = []

    def write(self) -> Composed:
        first = self.page.items[0] if self.page.items else None
        old = self.cut.olds[first.source] if isinstance(first, Piece) else None
        title = default_title(self.page, old)
        led = self._led_by(first, old)
        if title is None:
            self.problems.append("say its title: its first piece has no heading to take")
            return Composed(self.page.name, "")
        if led is None:
            self.lines += heading(title)
        for at, item in enumerate(self.page.items):
            if isinstance(item, Words):
                self._gap()
                self.lines += [*heading(item.heading, 1), ""] if item.heading else []
                self.lines += item.text.splitlines()
                continue
            self._piece(item, (self.number, at), led if at == 0 else None)
        return Composed(self.page.name, "\n".join(self.lines) + "\n", tuple(self.relinked))

    def _led_by(self, first: Piece | Words | None, old: OldPage | None) -> int | None:
        """The old section whose heading becomes this page's title, if any."""
        if self.page.above or old is None or not isinstance(first, Piece):
            return None
        at = old.leads(first)
        if at is None or self.cut.owners[old.name][old.sections[at].start] != (self.number, 0):
            return None
        return at

    def _gap(self) -> None:
        if self.lines:
            self.lines.append("")

    def _piece(self, piece: Piece, key: Key, led: int | None) -> None:
        old = self.cut.olds[piece.source]
        depths: dict[int, int] = {}
        for run in self.cut.runs(piece.source, key):
            self._gap()
            for index in run:
                at = old.heads.get(index)
                if at is None:
                    if led is None:
                        self._setting(old, index)
                    self.lines.append(self._linked(old, index))
                elif index == old.sections[at].start:
                    around = next((depths[n] for n in old.enclosing(at) if n in depths), None)
                    depths[at] = (0 if led is not None else 1) if around is None else around + 1
                    self._heading(old, at, depths[at], self.page.title if at == led else None)

    def _heading(self, old: OldPage, at: int, depth: int, title: str | None) -> None:
        section = old.sections[at]
        if depth >= len(UNDERLINES):
            self.problems.append(
                f'"{section.title}" ({old.name}:{section.start + 1}) would stand '
                f"{depth + 1} headings deep, and {len(UNDERLINES)} is the most: give it a page"
            )
            return
        self.lines += heading(self._linked(old, section.body - 2).strip()
                              if title is None else title, depth)

    def _setting(self, old: OldPage, index: int) -> None:
        line = old.lines[index]
        if old.sections and index < old.sections[0].start and _FIELD.match(line):
            self.problems.append(
                f"{old.name}:{index + 1} ({line.strip()}) is a setting of its page and can only "
                f"stand at the top of one: let the page's title lead the page it goes to"
            )

    def _linked(self, old: OldPage, index: int) -> str:
        """A line with each link of it that is relative written for this page."""
        line, made, at = old.lines[index], "", 0
        for link in old.links.get(index, ()):
            target = _spelled(self.page.name, link, old.name)
            if link.target.startswith("#") or (target != link.target and _in_table(old, index)):
                self.problems.append(_unmoved(old, link, target))
                continue
            made += line[at:link.start]
            if target != link.target:
                self.relinked.append(Relinked(len(self.lines), len(made), link.target, target))
            made, at = made + target, link.end
        return made + line[at:]


def _unmoved(old: OldPage, link: _Link, target: str) -> str:
    where = f"{old.name}:{link.line + 1}"
    if link.target.startswith("#"):
        return (f"{where} links to a place on its own page ({link.target}); write it as a :ref: "
                f"to a label there first")
    return (f"{where} links to {link.target} inside a table, whose columns a longer target would "
            f"break; write it as {target} there first")


def _in_table(old: OldPage, index: int) -> bool:
    """Whether a line is in a grid table or a simple one."""
    first = index
    while first and old.lines[first - 1].strip():
        first -= 1
    edge = old.lines[first].strip()
    return bool(re.match(r"^\+[-=+]+\+$", edge) or _TABLE_EDGE.match(edge))


# -- where the text of an old heading is now --------------------------------------------


def moved(cut: Cut, plan: Sequence[Page]) -> dict[str, tuple[pages.Moved, ...]]:
    """For each old page its headings in order, each with the pages its own
    text went to; a heading that had none, with those of what stood under it."""
    found = {}
    for name, old in cut.olds.items():
        entries = []
        for at, section in enumerate(old.sections):
            went = _went(cut, plan, name, old.own(at)) or _went(cut, plan, name, old.under(at))
            entries.append(pages.Moved(section.title, went, section.depth))
        found[name] = tuple(entries)
    return found


def _went(
    cut: Cut, plan: Sequence[Page], name: str, span: tuple[int, int]
) -> tuple[str, ...]:
    keys = dict.fromkeys(cut.owners[name][slice(*span)])
    return tuple(dict.fromkeys(
        plan[key[0]].name for key in keys if key is not None and key[0] != DROPPED
    ))
