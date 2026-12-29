"""The work-item model and its pluggable storage backends.

The model is fixed; storage is not. A project keeps whatever format it already
renders — a directory of markdown files, a JSON document, or directives inside
a reStructuredText page or a folder of such pages (ADR-047 D7) — and the
lifecycle semantics stay identical across all of them, because the machine
lives above the backend rather than inside it.

``residue`` is a first-class field, separate from ``status``. What a status
claims and what is still owed are different facts, and a store that can only
express the first produces documents that claim more than was proven.
"""

from __future__ import annotations

import json
import os
import re
import textwrap
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, NamedTuple, Protocol

import yaml

from . import git, yamlread
from .errors import UsageError
from .kept import Kept
from .numbers import Kind
from .pages import is_signpost, length, limit_of, pack, sections, signpost_targets


@dataclass
class Item:
    id: str
    type: str
    title: str
    status: str
    fields: dict[str, Any] = field(default_factory=dict)
    residue: list[str] = field(default_factory=list)
    history: list[dict] = field(default_factory=list)
    body: str = ""

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, raw: dict) -> Item:
        known = set(cls.__dataclass_fields__)
        return cls(**{k: v for k, v in raw.items() if k in known})


class Backend(Protocol):
    def load_all(self) -> list[Item]: ...
    def get(self, item_id: str) -> Item | None: ...
    def save(self, item: Item) -> None: ...
    def add(
        self, item: Item, section: str | None = None, after: str | None = None
    ) -> None: ...
    def taken_ids(self) -> dict[str, Path]: ...
    def next_id(self, item_type: str, title: str = "") -> str: ...
    def field_refusal(self, name: str) -> str | None: ...
    def store_paths(self) -> list[Path]: ...


#: The markup an item body is written in: what ``item migrate`` compares to
#: decide whether a body is converted (ADR-018 ruling 20).
BODY_MARKDOWN = "markdown"
BODY_RST = "rst"


@dataclass(frozen=True)
class Written:
    """Items as they are written where they come from: each one's own lines by
    its id, and ``beside``, what their page says besides them. A move takes
    them along to a store that keeps an entry's lines (ADR-047 D7)."""

    items: Mapping[str, str] = field(default_factory=dict)
    beside: str = ""


class _Store:
    """What every file-backed store shares: the id scan and adding a new item.

    The ids a store has spent are the ones in its open file and, when the
    manifest declares one, in its closed store (``items.closed_path``) — a
    file or directory of the same format, read by the same backend, holding
    entries retired out of the open one. Minting reads both, so a retired id
    is never handed out again (BUG_074 (c)).
    """

    #: The placement option a caller named, if this format has none to offer.
    _no_placement = ""
    #: The markup of a body this store holds (:data:`BODY_MARKDOWN`,
    #: :data:`BODY_RST`).
    body_format = BODY_MARKDOWN

    def __init__(
        self,
        path: Path,
        id_prefix: str = "",
        id_strategy: str = "numeric",
        closed_path: Path | None = None,
    ) -> None:
        self.path = Path(path)
        self.id_prefix = id_prefix
        self.id_strategy = id_strategy
        self.closed_path = Path(closed_path) if closed_path is not None else None

    @classmethod
    def at(
        cls,
        path: Path,
        id_prefix: str = "",
        id_strategy: str = "numeric",
        closed_path: Path | None = None,
        limit: int | None = None,
    ) -> _Store:
        """The store of this format at ``path`` (``gof.factory-method``). A
        format with more than one shape picks it by the path; ``limit``, the
        most lines a page may have, is for one that keeps items on pages."""
        return cls(path, id_prefix, id_strategy, closed_path)

    def store_paths(self) -> list[Path]:
        """What a write of this store changes (ADR-036 D2): its path, a file or
        a folder, whose every changed file is then one commit. The closed store
        is never written."""
        return [self.path]

    def load_all(self) -> list[Item]:  # pragma: no cover - every store overrides
        raise NotImplementedError

    def get(self, item_id: str) -> Item | None:  # pragma: no cover - overridden
        raise NotImplementedError

    def save(self, item: Item) -> None:  # pragma: no cover - overridden
        raise NotImplementedError

    def field_refusal(self, name: str) -> str | None:
        """Why this store cannot hold ``name`` as an item field, if it cannot.

        ``item set`` asks before it writes (DEC_ADR_023_D1). A file store holds
        any plain name; a format with names of its own says so.
        """
        return None

    def taken_ids(self) -> dict[str, Path]:
        """Every id already spent, and the store that holds it.

        A declared closed store that does not exist is an error rather than an
        empty store: read as empty, a mistyped path would let minting hand out
        a retired id with nothing anywhere saying the scan saw nothing.
        """
        taken: dict[str, Path] = {}
        if self.closed_path is not None:
            if not self.closed_path.exists():
                raise UsageError(
                    f"items.closed_path names {self.closed_path}, which does not "
                    "exist; the ids retired there cannot be read, so none is "
                    "minted. Create it or unset the key."
                )
            closed = self.at(self.closed_path, self.id_prefix, self.id_strategy)
            taken.update(closed._held())
        taken.update(self._held())
        return taken

    def _held(self) -> dict[str, Path]:
        """Each id this store itself holds, and the file or folder it is in."""
        return {i.id: self.path for i in self.load_all()}

    def next_id(self, item_type: str, title: str = "") -> str:
        return _next_id(
            set(self.taken_ids()), item_type, self.id_prefix, self.id_strategy, title
        )

    def add(
        self, item: Item, section: str | None = None, after: str | None = None
    ) -> None:
        """Save a NEW item; refuse a placement this format cannot express."""
        _refuse_placement(self._no_placement, section, after)
        if self.get(item.id) is not None:
            raise UsageError(f"{item.id} already exists in {self.path.name}; nothing was filed")
        self.save(item)

    def add_all(self, items: Iterable[Item], written: Written | None = None) -> None:
        """Save NEW items, in the order they are given. ``written`` is how they
        stand where they come from; a store that renders its entries, as this
        one does, has no use for it."""
        for item in items:
            self.add(item)

    def written(self) -> Written:
        """The items' own lines, for a move into a store of the same markup:
        none for a store that does not hold its items as lines of a page."""
        return Written()


def _refuse_placement(why: str, section: str | None, after: str | None) -> None:
    """A placement a store has no structure for is refused, never ignored."""
    named = "--section" if section is not None else "--after" if after is not None else None
    if named:
        raise UsageError(
            f"{named} places an entry inside a document's sections; {why}, so "
            "there is nowhere to place it. Nothing was filed."
        )


# -- markdown ----------------------------------------------------------


class MarkdownBackend(_Store):
    """One file per item, frontmatter for fields. Git-native, no tooling."""

    _no_placement = "the markdown backend stores one file per item"

    def __init__(
        self,
        path: Path,
        id_prefix: str = "",
        id_strategy: str = "numeric",
        closed_path: Path | None = None,
    ) -> None:
        super().__init__(path, id_prefix, id_strategy, closed_path)
        self.root = self.path

    def _path(self, item_id: str) -> Path:
        return self.root / f"{item_id}.md"

    def load_all(self) -> list[Item]:
        if not self.root.is_dir():
            return []
        items = []
        for path in sorted(self.root.glob("*.md")):
            try:
                items.append(self._parse(path))
            except UsageError:
                continue
        return items

    def get(self, item_id: str) -> Item | None:
        path = self._path(item_id)
        return self._parse(path) if path.is_file() else None

    def save(self, item: Item) -> None:
        self.root.mkdir(parents=True, exist_ok=True)
        meta = {
            "id": item.id,
            "type": item.type,
            "title": item.title,
            "status": item.status,
            "residue": item.residue,
            "history": item.history,
            **item.fields,
        }
        front = yaml.safe_dump(meta, sort_keys=False, allow_unicode=True).strip()
        self._path(item.id).write_text(
            f"---\n{front}\n---\n\n{item.body.strip()}\n", encoding="utf-8"
        )

    def _parse(self, path: Path) -> Item:
        text = path.read_text(encoding="utf-8")
        match = re.match(r"\A---\s*\n(.*?)\n---\s*\n?(.*)\Z", text, re.DOTALL)
        if not match:
            raise UsageError(f"{path.name}: no frontmatter")
        meta = yamlread.safe_load(match.group(1)) or {}
        reserved = {"id", "type", "title", "status", "residue", "history"}
        return Item(
            id=str(meta.get("id") or path.stem),
            type=str(meta.get("type") or "idea"),
            title=str(meta.get("title") or ""),
            status=str(meta.get("status") or ""),
            residue=list(meta.get("residue") or []),
            history=list(meta.get("history") or []),
            fields={k: v for k, v in meta.items() if k not in reserved},
            body=match.group(2).strip(),
        )


# -- json --------------------------------------------------------------


class JsonBackend(_Store):
    """One document. For machine consumption rather than human editing.

    Its bodies are Markdown, the text ``item new --body`` is given, as the
    markdown backend's are, so a move between the two is byte for byte.
    """

    _no_placement = "a JSON document has no sections"

    def load_all(self) -> list[Item]:
        if not self.path.is_file():
            return []
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise UsageError(f"{self.path.name} is not valid JSON: {exc}") from exc
        return [Item.from_dict(r) for r in raw.get("items", [])]

    def get(self, item_id: str) -> Item | None:
        return next((i for i in self.load_all() if i.id == item_id), None)

    def save(self, item: Item) -> None:
        items = {i.id: i for i in self.load_all()}
        items[item.id] = item
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(
            json.dumps(
                {"items": [i.to_dict() for i in items.values()]}, indent=2, sort_keys=True
            )
            + "\n",
            encoding="utf-8",
        )


# -- sphinx-needs ------------------------------------------------------

DIRECTIVE_RE = re.compile(r"^\.\.\s+(?P<type>idea|bug)::\s*(?P<title>.*)$")

#: An option line: a name between colons standing at the option column. The
#: value may follow after whitespace or, as hand-written backlogs spell it,
#: directly (``:area:value``) — this backend has always read that leniently.
OPTION_RE = re.compile(r"^:(?P<name>[\w-]+):(?P<value>.*)$")

#: An inline role — :doc:`x`, :ref:`y`, :py:func:`z` — opening a line. Its
#: closing colon is followed by a backtick, which no option's is; that is what
#: tells a role from an option when one opens a line (BUG_065).
ROLE_RE = re.compile(r"^:[\w.+-]+(?::[\w.+-]+)*:`")

_RESERVED = ("id", "status", "residue")
_INDENT = "   "

#: The options the need directive itself owns. Written as an item field, one
#: would not be a field: ``hide`` hides the need, ``delete`` drops it, ``tags``
#: and ``links`` are sphinx-needs' own. The docs project's ``conf.py`` never
#: declares them as fields for the same reason.
_DIRECTIVE_OPTIONS = frozenset(
    {
        "tags", "links", "collapse", "delete", "hide", "jinja_content", "layout",
        "style", "template", "pre_template", "post_template", "constraints",
        "title_from_content",
    }
)

#: The line that opens an entry's history: a reStructuredText comment inside
#: the directive body, its rows the indented YAML under it (BUG_073). It must
#: stay a comment, so it carries ONE colon: ``name::`` is directive syntax, and
#: an unknown directive is an error a strict Sphinx build fails on. A comment
#: renders nothing and needs no ``conf.py`` registration.
HISTORY_MARKER = ".. invariant-history:"

#: No wrapping: a row's value stays on its own line, so a re-dump of an
#: unchanged row is the same bytes.
_NO_WRAP = 2**31 - 1

#: The line breaks a backlog is split on: CRLF, a lone CR, LF. ``str.splitlines``
#: also breaks on a form feed, ``\x85`` and the Unicode line separators, which
#: would cut a title holding one in two and write it back joined by a newline
#: that was never in the file.
_BREAK = r"\r\n|\r|\n"


def _split_lines(text: str) -> list[str]:
    """Lines with their own terminators: ``\\r\\n``, ``\\r`` or ``\\n``."""
    return re.findall(rf"[^\r\n]*(?:{_BREAK})|[^\r\n]+\Z", text)


def _one_line(value: str) -> str:
    """A value as one line, its own breaks folded the way a re-read joins them.

    An option or a title cannot span lines; writing one that did would put its
    tail outside the entry.
    """
    parts = [part.strip() for part in re.split(_BREAK, value)]
    return " ".join(part for part in parts if part)


def _marker(stripped: str) -> re.Match | None:
    return None if ROLE_RE.match(stripped) else OPTION_RE.match(stripped)


def _content(line: str) -> str:
    return line.removesuffix("\n").removesuffix("\r")


def _ending(line: str) -> str:
    return line[len(_content(line)) :]


def _eol(lines: list[str]) -> str:
    """The line ending a page is written with: that of its first line."""
    return next((_ending(line) for line in lines if _ending(line)), "\n")


def _terminated(text: str, eol: str) -> str:
    """``text`` with its last line ended, as every line before another is."""
    return text if not text or text.endswith(("\n", "\r")) else text + eol


def _leading(line: str) -> str:
    content = _content(line)
    return content[: len(content) - len(content.lstrip())]


def _width(content: str) -> int:
    expanded = content.expandtabs(8)
    return len(expanded) - len(expanded.lstrip())


@dataclass
class _Option:
    name: str
    value: str
    start: int
    end: int


@dataclass
class _Entry:
    """One directive, and where each of its parts sits among the file's lines.

    The parse and the write read the same structure, so the lines a save
    rewrites are exactly the lines the parse said held the field.
    """

    type: str
    title: str
    title_at: int  # where the title starts on the directive line
    start: int
    options: list[_Option]
    head_end: int  # one past the option block's last line
    body: str
    content_end: int  # one past the last non-blank line of the entry
    end: int  # one past the block, trailing blank lines included
    history: list[dict] = field(default_factory=list)
    history_start: int | None = None  # the marker line, when there is a block
    history_end: int = 0  # one past the block's last non-blank line

    @property
    def last(self) -> int:
        """One past the entry's last line that is not blank."""
        return max(self.content_end, self.head_end)

    def value(self, name: str) -> str | None:
        return _value(self.options, name) or None

    @property
    def id(self) -> str:
        return self.value("id") or ""

    def item(self) -> Item:
        return Item(
            id=self.id,
            type=self.type,
            title=self.title,
            status=self.value("status") or "",
            residue=_residue_list(self.value("residue") or ""),
            fields={o.name: o.value for o in self.options if o.name not in _RESERVED},
            history=[dict(row) for row in self.history],
            body=self.body,
        )


class _BadHistory(ValueError):
    """A history block that does not read as rows. Never read as empty: the
    next save would write the item's empty history over it."""


def _history_rows(block: list[str], entry_id: str, line: int) -> list[dict]:
    """The rows of a history block, from its lines under the marker."""
    text = textwrap.dedent("\n".join(block))
    where = f"the history block of {entry_id or 'an entry'} at line {line}"
    try:
        rows = yamlread.safe_load(text) if text.strip() else []
    except yaml.YAMLError as exc:
        raise _BadHistory(f"{where} is not valid YAML ({exc})") from exc
    if not isinstance(rows, list) or not all(isinstance(r, dict) for r in rows):
        raise _BadHistory(f"{where} is not a list of rows")
    return rows


def _scan(lines: list[str]) -> list[_Entry]:
    entries: list[_Entry] = []
    index = 0
    while index < len(lines):
        match = DIRECTIVE_RE.match(_content(lines[index]))
        if not match:
            index += 1
            continue
        entry = _read_entry(lines, index, match)
        entries.append(entry)
        index = entry.end
    return entries


def _keeper() -> Kept[list[_Entry]]:
    return Kept(lambda text: _scan(_split_lines(text)))


#: The entries of a page, by its text (DEC_ADR_050_D7): they follow from nothing else, so a page
#: that says the same is not taken apart again, whoever asks. Each gets entries of its own.
_ON_A_PAGE = _keeper()


def _read_entry(lines: list[str], start: int, match: re.Match) -> _Entry:
    """Read one directive's option block and body.

    The option block runs until the first blank line, which is what ends it in
    reStructuredText (BUG_007); everything after that is body. Inside it, a
    line is classified by where it stands, not by how it opens:

    * at the option column, an option marker (``:name: value``, or leniently
      ``:name:value``) starts a new option — unless the closing colon is
      followed by a backtick, which makes it an inline role (BUG_065);
    * indented deeper, it continues whatever line is above it, so a wrapped
      value whose next line opens with :doc:`...` stays in that value;
    * at the option column but not an option, it is nothing this backend
      understands. It joins no value and belongs to no option's lines, so no
      save rewrites or removes it.

    In the body, the first :data:`HISTORY_MARKER` line opens the history
    block: it and every line after it that is blank or indented deeper are the
    entry's history rows, and none of them is body (BUG_073).
    """
    options: list[_Option] = []
    body: list[str] = []
    column: int | None = None
    in_options = True
    continues: _Option | None = None  # what a deeper line continues, if anything
    block: list[str] | None = None  # the history block's lines, while in it
    block_width = 0
    rows: list[dict] = []
    history_start: int | None = None
    history_end = 0
    head_end = start + 1
    content_end = start + 1
    index = start + 1
    while index < len(lines):
        content = _content(lines[index])
        stripped = content.strip()
        if stripped and not content.startswith((" ", "\t")):
            break
        if stripped:
            content_end = index + 1

        if in_options:
            if not stripped:
                # A blank line ends the options only once one has been seen; a
                # directive may be padded before its first.
                if options:
                    in_options = False
                index += 1
                continue
            width = _width(content)
            marker = _marker(stripped)
            deeper = column is not None and width > column
            if marker and not deeper:
                if column is None:
                    column = width
                option = _Option(
                    marker.group("name"), marker.group("value").strip(), index, index + 1
                )
                options.append(option)
                continues = option
            elif deeper and continues is not None:
                continues.value = (
                    f"{continues.value} {stripped}" if continues.value else stripped
                )
                continues.end = index + 1
            elif options:
                continues = None  # unclassified; a deeper line now continues it
            else:
                in_options = False
            if in_options:
                head_end = index + 1
                index += 1
                continue

        if block is not None:
            if not stripped or _width(content) > block_width:
                block.append(content)
                if stripped:
                    history_end = index + 1
                index += 1
                continue
            rows = _history_rows(block, _value(options, "id"), history_start + 1)
            block = None
        if stripped == HISTORY_MARKER and history_start is None:
            history_start, history_end = index, index + 1
            block, block_width = [], _width(content)
            index += 1
            continue

        if stripped or body:
            body.append(content[3:] if content.startswith("   ") else stripped)
        index += 1
    if block is not None:
        rows = _history_rows(block, _value(options, "id"), history_start + 1)
    return _Entry(
        type=match.group("type"),
        title=match.group("title").strip(),
        title_at=match.start("title"),
        start=start,
        options=options,
        head_end=head_end,
        body="\n".join(body).strip(),
        content_end=content_end,
        end=index,
        history=rows,
        history_start=history_start,
        history_end=history_end,
    )


def _value(options: list[_Option], name: str) -> str:
    found = [o.value for o in options if o.name == name]
    return found[-1] if found else ""


#: A section adornment: one punctuation character repeated, nothing else.
ADORNMENT_RE = re.compile(r"^([!-/:-@\[-`{-~])\1*$")


@dataclass
class _Heading:
    title: str
    start: int  # the overline, or the title line when there is none
    end: int  # one past the underline


def _headings(lines: list[str]) -> list[_Heading]:
    """The section titles in the file, of every level, in order.

    A title is a line of text standing at column 0, underlined — and
    optionally overlined with the same line — by one punctuation character
    repeated at least as long as the title. That is docutils' own condition
    for a title it accepts without complaint; a shorter underline is not read
    as a heading here, so a caller naming it is refused rather than guessed
    at. An indented line is never a title, which keeps every directive body
    out of the scan.
    """
    found: list[_Heading] = []
    index = 0
    while index < len(lines):
        text = _content(lines[index]).rstrip()
        if ADORNMENT_RE.match(text) and index + 2 < len(lines):
            title = _content(lines[index + 1]).strip()
            under = _content(lines[index + 2]).rstrip()
            if (
                title
                and not ADORNMENT_RE.match(title)
                and under == text
                and len(text) >= len(title)
            ):
                found.append(_Heading(title, index, index + 3))
                index += 3
                continue
        if (
            text
            and index + 1 < len(lines)
            and not text[0].isspace()
            and not text.startswith("..")
            and not ADORNMENT_RE.match(text)
        ):
            under = _content(lines[index + 1]).rstrip()
            if ADORNMENT_RE.match(under) and len(under) >= len(text):
                found.append(_Heading(text, index, index + 2))
                index += 2
                continue
        index += 1
    return found


def _section_end(lines: list[str], section: str, name: str) -> int:
    """Where an entry placed at the end of ``section`` goes.

    The end of the section's OWN content: after its last non-blank line and
    before the next title of any level. In reStructuredText everything after a
    subsection's title belongs to that subsection, so "the end of the section"
    in the wider sense would file the entry under whichever subsection came
    last — the misplacement this option exists to prevent.
    """
    headings = _headings(lines)
    wanted = _one_line(section)
    at = [n for n, h in enumerate(headings) if h.title == wanted]
    if not at:
        titles = ", ".join(repr(h.title) for h in headings) or "none"
        raise UsageError(
            f"{name}: no section titled {wanted!r} (sections here: {titles}); "
            "nothing was filed"
        )
    if len(at) > 1:
        rows = ", ".join(str(headings[n].start + 1) for n in at)
        raise UsageError(
            f"{name}: {len(at)} sections are titled {wanted!r} (lines {rows}); "
            "name an entry to follow with --after instead. Nothing was filed."
        )
    heading = headings[at[0]]
    stop = headings[at[0] + 1].start if at[0] + 1 < len(headings) else len(lines)
    position = heading.end
    for index in range(heading.end, stop):
        if _content(lines[index]).strip():
            position = index + 1
    return position


def _insert_at(lines: list[str], position: int, rendered: list[str], eol: str) -> str:
    """Insert an entry after a non-blank line, one blank line either side."""
    follows = position < len(lines) and bool(_content(lines[position]).strip())
    insert = [eol] + rendered + ([eol] if follows else [])
    return _apply(lines, [(position, position, insert)], eol)


def _option_line(indent: str, name: str, value: str, ending: str) -> str:
    return f"{indent}:{name}:" + (f" {value}" if value else "") + ending


def _wanted_options(item: Item) -> dict[str, str | None]:
    """What each option should hold, in the form the file spells it."""
    wanted: dict[str, str | None] = {"status": _one_line(item.status) or None}
    for key, value in item.fields.items():
        if key not in _RESERVED:
            wanted[key] = _one_line(str(value))
    wanted["residue"] = _one_line(_residue_text(item.residue)) or None
    return wanted


def _residue_text(residue: list[str]) -> str:
    """The residue as one option: entries joined by ``; ``, each escaped.

    An entry's own ``;`` is written ``\\;`` and its ``\\`` as ``\\\\``, so an
    entry holding a semicolon reads back as one entry, not two (ADR-018
    increment 6: eleven items of this repository's backlog carry one).
    """
    return "; ".join(r.replace("\\", "\\\\").replace(";", "\\;") for r in residue)


def _residue_list(text: str) -> list[str]:
    """The entries of a residue option: split on each unescaped ``;``.

    ``\\;`` and ``\\\\`` are the only escapes; any other backslash is kept as
    written, so a residue written before the escape existed reads as it
    always has.
    """
    entries: list[str] = []
    current: list[str] = []
    index = 0
    while index < len(text):
        char = text[index]
        if char == "\\" and text[index + 1 : index + 2] in ("\\", ";"):
            current.append(text[index + 1])
            index += 2
            continue
        if char == ";":
            entries.append("".join(current))
            current = []
        else:
            current.append(char)
        index += 1
    entries.append("".join(current))
    return [entry.strip() for entry in entries if entry.strip()]


def _apply(lines: list[str], edits: list[tuple[int, int, list[str]]], eol: str) -> str:
    """Splice ``(start, end, replacement)`` edits into the lines.

    Edits are non-overlapping. At one position an insertion (``start == end``)
    lands before a replacement, and insertions keep the order they were made.
    A file that ended without a terminator still does.
    """
    unterminated = bool(lines) and not _ending(lines[-1])
    ordered = sorted(
        enumerate(edits), key=lambda e: (e[1][0], e[1][1] != e[1][0], e[0])
    )
    out: list[str] = []
    cursor = 0
    for _, (start, end, replacement) in ordered:
        out.extend(lines[cursor:start])
        if replacement and out and not _ending(out[-1]):
            out[-1] += eol
        out.extend(replacement)
        cursor = max(cursor, end)
    out.extend(lines[cursor:])
    text = "".join(out)
    if unterminated and text.endswith(eol):
        text = text[: -len(eol)]
    return text


class SphinxNeedsBackend(_Store):
    """Directives inside a reStructuredText page.

    For projects already rendering a needs graph. The parser is deliberately
    tolerant: it round-trips the fields it understands and preserves any option
    it does not, so a project's own directive options survive an edit made
    through this library.

    A save is a patch, not a re-render. Only the lines holding a value that
    changed are rewritten; every other byte — a wrapped option, its
    continuation indentation, an inline role, the blank lines around the
    entry, the file's line endings — is the file's own and stays put. Writing
    an entry back from its parsed fields is what reflowed hand-wrapped values
    and dropped the blank line before the next heading (BUG_065).

    ``history`` is persisted as an RST comment at the end of the directive
    body — :data:`HISTORY_MARKER` with the rows as indented YAML under it
    (BUG_073). A comment renders nothing and needs no ``conf.py`` change; the
    body read excludes it, so the body round-trips. A transition rewrites the
    block's span, and a re-dump of unchanged rows is the same bytes, so the
    diff of a transition is its status line plus the rows it added.

    A body is reStructuredText, the directive's content (ADR-018 ruling 20).

    A page whose items were moved to a folder is a signpost (ADR-047 D7) and no
    store any more. It is refused rather than read as an empty backlog, which
    would mint the first id again.
    """

    body_format = BODY_RST

    @classmethod
    def at(
        cls,
        path: Path,
        id_prefix: str = "",
        id_strategy: str = "numeric",
        closed_path: Path | None = None,
        limit: int | None = None,
    ) -> _Store:
        """One page, or a folder of them where ``path`` names a folder."""
        if names_folder(path):
            return SphinxNeedsPages(path, id_prefix, id_strategy, closed_path, limit)
        return SphinxNeedsBackend(path, id_prefix, id_strategy, closed_path)

    def _read(self) -> str:
        text = self._text()
        if is_signpost(text):
            raise UsageError(
                f"{self.path.name} is a signpost: its items are on the pages it leads to "
                f"({', '.join(sorted(signpost_targets(text)))}). Set items.path to their "
                "folder. Nothing was read or written."
            )
        return text

    def _text(self) -> str:
        if not self.path.is_file():
            return ""
        # newline="" keeps CRLF as written, so a save can hand it back.
        with self.path.open(encoding="utf-8", newline="") as handle:
            return handle.read()

    def load_all(self) -> list[Item]:
        return [entry.item() for entry in self._entries(self._read())]

    def _entries(self, text: str) -> list[_Entry]:
        try:
            return _ON_A_PAGE.of(text)
        except _BadHistory as exc:
            raise UsageError(
                f"{self.path.name}: {exc}. Read as empty, the next save would "
                "overwrite the history, so nothing is read; repair the block."
            ) from exc

    def get(self, item_id: str) -> Item | None:
        return next((i for i in self.load_all() if i.id == item_id), None)

    def save(self, item: Item) -> None:
        self._store(item)

    def field_refusal(self, name: str) -> str | None:
        if name in _DIRECTIVE_OPTIONS:
            return (
                f":{name}: is an option of the need directive itself, not an item "
                "field; sphinx-needs would act on it"
            )
        return None

    def add(
        self, item: Item, section: str | None = None, after: str | None = None
    ) -> None:
        """Save a NEW entry, at the end of ``section`` or after entry ``after``.

        With neither, the entry goes where :meth:`save` puts one (BUG_006).
        A placement that names nothing in the file is an error, never a fall
        back to that default: an entry filed in the wrong section is the
        commit-shaped repair job the option exists to remove (BUG_074).
        """
        if section is not None and after is not None:
            raise UsageError(
                "--section and --after are two placements for one entry; give "
                "one. Nothing was filed."
            )
        self._store(item, new=True, section=section, after=after)

    def written(self) -> Written:
        return self._written(self._read())

    def _written(self, text: str) -> Written:
        """Each entry's own lines, and the rest of the page: its title, its
        headings and what stands between the entries, a blank line apart."""
        lines = _split_lines(text)
        entries = [entry for entry in self._entries(text) if entry.id]
        edges = [0, *(edge for entry in entries for edge in (entry.start, entry.last))]
        beside = [
            "".join(lines[start:end]).strip("\r\n")
            for start, end in zip(edges[::2], [*edges[1::2], len(lines)], strict=True)
        ]
        eol = _eol(lines)
        return Written(
            {entry.id: "".join(lines[entry.start : entry.last]) for entry in entries},
            "".join(part + eol * 2 for part in beside if part.strip()),
        )

    def _store(
        self,
        item: Item,
        new: bool = False,
        section: str | None = None,
        after: str | None = None,
    ) -> None:
        text = self._changed(self._read(), item, new, section, after)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("w", encoding="utf-8", newline="") as handle:
            handle.write(text)

    def _changed(
        self,
        text: str,
        item: Item,
        new: bool = False,
        section: str | None = None,
        after: str | None = None,
        as_written: str | None = None,
    ) -> str:
        """``text`` with ``item`` saved in it: what a save writes, read back
        before it is handed out. ``as_written`` is a new entry's own lines,
        taken as they are where given."""
        if not _one_line(item.id):
            raise UsageError(
                f"{self.path.name}: an item needs an id to be saved; nothing written"
            )
        lines = _split_lines(text)
        eol = _eol(lines)
        entries = self._entries(text)
        entry = next((e for e in entries if e.id == item.id), None)
        if entry is not None and new:
            raise UsageError(
                f"{item.id} already exists in {self.path.name}; nothing was filed"
            )
        if entry is None:
            rendered = (
                self._render(item, eol)
                if as_written is None
                else _split_lines(_terminated(as_written, eol))
            )
            text = self._insert_new(lines, entries, item, rendered, eol, section, after)
        else:
            text = _apply(lines, self._patch(lines, entry, item, eol), eol)
        self._check(text, item, len(entries) + (entry is None))
        return text

    def _check(self, text: str, item: Item, count: int) -> None:
        """Refuse a save whose result would not read back as the item saved.

        A patch edits the lines the scan located. If the scan located the wrong
        ones, the result reads back differently from what was meant — a status
        that did not land, an option that is not there, an entry too many — and
        writing it would leave a stray line for a person to find. Nothing is
        written instead.
        """
        entries = self._entries(text)
        entry = next((e for e in entries if e.id == item.id), None)
        problem = None
        if len(entries) != count:
            problem = f"{len(entries)} entries where {count} were expected"
        elif entry is None:
            problem = "the entry is not found again"
        else:
            had = _wanted_options(entry.item())
            wanted = _wanted_options(item)
            # A field the item no longer holds must read back absent too: a
            # removal is a change like any other (DEC_ADR_023_D2).
            gone = [n for n in had if n not in wanted and n not in _RESERVED]
            wrong = [
                name
                for name in ["status", *item.fields]
                if name in wanted and had.get(name) != wanted[name]
            ] + gone
            if entry.title != _one_line(item.title):
                wrong.insert(0, "title")
            if entry.history != item.history:
                wrong.append("history")
            if wrong:
                problem = "it would read back with a different " + ", ".join(wrong)
        if problem:
            raise UsageError(
                f"{self.path.name}: refusing to save {item.id}: {problem}. "
                "The file is unchanged."
            )

    def _insert_new(
        self,
        lines: list[str],
        entries: list[_Entry],
        item: Item,
        rendered: list[str],
        eol: str,
        section: str | None = None,
        after: str | None = None,
    ) -> str:
        """Place a new entry where the caller named, or beside its own kind.

        A named placement — the end of a section, or right after a named entry
        — is honoured or refused. What follows is the rule with none named.

        Place a new entry beside its own kind, not at the end of the file.

        Appending to the end put an entry outside whatever section it belonged
        to — after the closing prose, past any summary table — so a human then
        had to move it. A file the tool writes and a person must repair is
        worse than one it declines to write, because the broken state is
        commit-shaped.

        This does not parse the document's structure, and does not pretend to:
        it inserts after the LAST directive of the same type, which keeps the
        entry inside whichever section that type already lives in. With no
        entry of that type to anchor to, it falls back to the end and says
        nothing clever. Either way the new entry is separated from what comes
        before and after it by a blank line, and nothing already in the file
        is rewritten.
        """
        if section is not None:
            position = _section_end(lines, section, self.path.name)
            return _insert_at(lines, position, rendered, eol)
        if after is not None:
            anchor = next((e for e in entries if e.id == after), None)
            if anchor is None:
                raise UsageError(
                    f"{self.path.name}: --after {after!r} names no entry in this "
                    "file; nothing was filed"
                )
            return _insert_at(lines, anchor.content_end, rendered, eol)
        if not "".join(lines).strip():
            return "".join(rendered)
        anchors = [e for e in entries if e.type == item.type]
        if not anchors:
            last_blank = not _content(lines[-1]).strip()
            lead = [] if last_blank else [eol]
            return _apply(lines, [(len(lines), len(lines), lead + rendered)], eol)
        return _insert_at(lines, anchors[-1].content_end, rendered, eol)

    def _patch(
        self, lines: list[str], entry: _Entry, item: Item, eol: str
    ) -> list[tuple[int, int, list[str]]]:
        """The line edits that turn ``entry`` into ``item``, and no others."""
        edits: list[tuple[int, int, list[str]]] = []

        title = _one_line(item.title)
        if entry.title != title:
            line = lines[entry.start]
            prefix = _content(line)[: entry.title_at]
            if not prefix.endswith((" ", "\t")):
                prefix += " "
            edits.append(
                (entry.start, entry.start + 1, [prefix + title + _ending(line)])
            )

        indent = _leading(lines[entry.options[0].start]) if entry.options else _INDENT
        last_option = entry.options[-1].end if entry.options else entry.start + 1
        id_spans = [o for o in entry.options if o.name == "id"]
        status_at = id_spans[-1].end if id_spans else last_option

        had = _wanted_options(entry.item())
        wanted = _wanted_options(item)
        present = [o.name for o in entry.options if o.name != "id"]
        for name in dict.fromkeys(present + list(wanted)):
            old, new = had.get(name), wanted.get(name)
            if old == new:
                continue
            spans = [o for o in entry.options if o.name == name]
            if new is None:
                edits.extend((o.start, o.end, []) for o in spans)
            elif spans:
                span = spans[-1]
                own = _leading(lines[span.start])
                ending = _ending(lines[span.end - 1])
                edits.append(
                    (span.start, span.end, [_option_line(own, name, new, ending)])
                )
            else:
                at = status_at if name == "status" else last_option
                edits.append((at, at, [_option_line(indent, name, new, eol)]))

        body = (item.body or "").strip()
        if entry.body != body:
            # The block, if any, is inside the span replaced, so it is put
            # back after the new body.
            history = self._render_history(item.history, indent, eol)
            edits.append(
                (entry.head_end, entry.last, self._render_body(body, eol) + history)
            )
        elif entry.history != item.history:
            edits.append(self._history_edit(lines, entry, item.history, indent, eol))
        return edits

    def _history_edit(
        self, lines: list[str], entry: _Entry, history: list[dict], indent: str, eol: str
    ) -> tuple[int, int, list[str]]:
        """The one edit that turns the entry's history block into ``history``."""
        start = entry.history_start
        if start is None:
            return (entry.last, entry.last, self._render_history(history, indent, eol))
        if history:
            own = _leading(lines[start])
            rendered = self._render_history(history, own, eol)[1:]
            return (start, entry.history_end, rendered)
        while start > entry.start + 1 and not _content(lines[start - 1]).strip():
            start -= 1  # the blank line that separated the block goes with it
        return (start, entry.history_end, [])

    def _render_history(self, history: list[dict], indent: str, eol: str) -> list[str]:
        """A blank line, the marker, and the rows as YAML under it."""
        if not history:
            return []
        try:
            text = yaml.safe_dump(
                history,
                sort_keys=False,
                allow_unicode=True,
                default_flow_style=False,
                width=_NO_WRAP,
            )
        except yaml.YAMLError as exc:
            raise UsageError(
                f"{self.path.name}: a history row cannot be written ({exc}). "
                "The file is unchanged."
            ) from exc
        rows = [
            f"{indent}{_INDENT}{line}{eol}" if line.strip() else eol
            for line in re.split(_BREAK, text.rstrip("\n"))
        ]
        return [eol, f"{indent}{HISTORY_MARKER}{eol}", *rows]

    @staticmethod
    def _render_body(body: str, eol: str) -> list[str]:
        if not body:
            return []
        return [eol] + [
            f"{_INDENT}{line}{eol}" if line.strip() else eol
            for line in re.split(_BREAK, body)
        ]

    def _render(self, item: Item, eol: str = "\n") -> list[str]:
        lines = [
            f".. {item.type}:: {_one_line(item.title)}{eol}",
            _option_line(_INDENT, "id", _one_line(item.id), eol),
        ]
        for name, value in _wanted_options(item).items():
            if value is not None:
                lines.append(_option_line(_INDENT, name, value, eol))
        body = self._render_body((item.body or "").strip(), eol)
        return lines + body + self._render_history(item.history, _INDENT, eol)


# -- sphinx-needs, a folder of pages -----------------------------------

#: The page that leads to a folder's other pages. It holds no item, so no
#: command that writes an item changes it.
INDEX_PAGE = "index.rst"
_PAGE = ".rst"

#: What lists the pages of a folder: a glob, so a page is listed by being there.
_LISTED = (".. toctree::", "   :maxdepth: 1", "   :glob:", "", "   *")

#: An id that can be the name of a page, and so begin one.
_PAGE_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]*$")

#: How many lines the head of a page takes: its title, the underline and the
#: blank line after them.
_HEAD = 3

#: How many ids a refusal names before it counts the rest.
_NAMED = 5


def names_folder(path: Path) -> bool:
    """Whether ``path`` names a folder of item pages (ADR-047 D7): a folder
    that is there or, where nothing is, a path that does not end as a page."""
    path = Path(path)
    return path.is_dir() or (not path.is_file() and path.suffix != _PAGE)


def index_page(beside: str = "", title: str = "Backlog") -> str:
    """The page that leads to a folder's pages: ``beside``, what a backlog says
    besides its items, with ``title`` above it where it has no title of its
    own, and the list of the pages under its first words."""
    eol = _eol(_split_lines(beside))
    said = beside.strip("\r\n")
    tops = [section.title for section in sections(said) if section.depth == 0]
    if len(tops) != 1 and tops[:1] != [title]:
        said = eol.join([title, "=" * len(title), "", said]).rstrip("\r\n")
    lines = said.splitlines(keepends=True)
    under = sections(said)[0].own_end
    first, rest = "".join(lines[:under]).rstrip("\r\n"), "".join(lines[under:])
    return eol.join([first, "", *_LISTED, *(["", rest] if rest else [])]) + eol


def _order(item_id: str) -> tuple[tuple[str | int, ...], str]:
    """Where an id stands among those of its type: its digits count by their
    value and the rest goes by letter, so ``BUG_99`` is before ``BUG_100`` and
    a number before a word. The id itself settles a tie."""
    parts = re.split(r"([0-9]+)", item_id)
    return tuple(int(part) if n % 2 else part for n, part in enumerate(parts)), item_id


def _names_page(item_id: str) -> bool:
    return bool(_PAGE_ID.match(item_id)) and f"{item_id.casefold()}{_PAGE}" != INDEX_PAGE


@dataclass(frozen=True)
class _Page:
    """One page of a folder, as it is or as it would be written: the store
    that reads and patches it, its text, and the entries read from that."""

    store: SphinxNeedsBackend
    text: str
    entries: tuple[_Entry, ...]

    @classmethod
    def of(cls, path: Path, text: str | None = None) -> _Page:
        store = SphinxNeedsBackend(path)
        text = store._text() if text is None else text
        return cls(store, text, tuple(store._entries(text)))

    @property
    def path(self) -> Path:
        return self.store.path

    @property
    def shown(self) -> str:
        """The page as a message names it: in its folder."""
        return f"{self.path.parent.name}/{self.path.name}"

    def said(self) -> list[str]:
        """Every line that is not blank, without its ending."""
        return [_content(line) for line in _split_lines(self.text) if line.strip()]


class _Piece(NamedTuple):
    """An item with what goes along when its page is cut: ``start`` and
    ``end`` are lines of the page, as in a slice."""

    entry: _Entry
    start: int
    end: int


def _pieces(lines: list[str], entries: Sequence[_Entry]) -> list[_Piece]:
    """A page as the pieces it can be cut into, each beginning with an item
    that can name a page; an entry that cannot stays with the one before it.
    The page's head belongs to the first piece, what a person wrote between
    two items to the second of them, and no blank line at an edge to either."""
    found: list[_Piece] = []
    for entry in entries:
        if found and not _names_page(entry.id):
            found[-1] = found[-1]._replace(end=entry.last)
            continue
        start = found[-1].end if found else 0
        while found and not lines[start].strip():
            start += 1
        found.append(_Piece(entry, start, entry.last))
    written = max(number for number, line in enumerate(lines) if line.strip())
    return [*found[:-1], found[-1]._replace(end=written + 1)]


def _sizes(lines: list[str], pieces: Sequence[_Piece]) -> list[int]:
    """How many lines each piece takes on a page, the blank line after it
    included. The first brings its page's own head, so the head that
    ``core/pages.pack`` counts for every page is taken off it."""
    starts = [*(piece.start for piece in pieces[1:]), pieces[-1].end]
    sizes = [
        length("".join(lines[piece.start : piece.end]))
        + max(1, length("".join(lines[piece.end : after])))
        for piece, after in zip(pieces, starts, strict=True)
    ]
    return [sizes[0] - _HEAD, *sizes[1:]]


class SphinxNeedsPages(_Store):
    """A folder of pages, several items on each (ADR-047 D7, ruling 6).

    A ``gof.composite``: many :class:`SphinxNeedsBackend` pages answered as one
    store, so nothing above the :class:`Backend` protocol knows how many there
    are. Each page is read and patched by that backend, so an item in the
    middle changes its own lines on its own page.

    **Where an item is.** Ideas and bugs are on pages of their own, each in the
    order of their ids (:func:`_order`). A page is named after its first item
    and is never renamed: an id that stands before every page's first begins a
    page, and any other belongs on the page with the highest first id that is
    not above it. The title says the first item only, so it stays true too.

    **How long a page gets.** One longer than ``limit`` lines is cut by the
    write that made it so, or by the next write on it: as many of its items as
    fit stay, the rest go to new pages, and an item too long for any page is
    alone on one. ``None`` is no limit, and then a type has one page.

    **What is written, and in which order.** Every page a write changes is read
    back before the first is written, and each is replaced whole. New pages
    come before the shortened one, so a command stopped in between leaves an
    item on two pages, which the next read refuses by name, and never on none.

    **Two commands at once.** What keeps one write from another is the guard
    ``domains/workitem`` holds over a save and its commit: the items lock, one
    for the whole store, since a write reads every page and may change two. A
    lock for each page would not do. Where no guard is handed in (a session's
    worktree, ``items.commit_on_write`` off) nothing holds two writers apart,
    as on one page. A reader takes no lock.

    ``index.rst`` leads to the pages and holds no item: a store that begins its
    folder writes one, and from then on it is the project's own.
    """

    body_format = BODY_RST
    _no_placement = "a folder of pages keeps its items in the order of their ids"

    def __init__(
        self,
        path: Path,
        id_prefix: str = "",
        id_strategy: str = "numeric",
        closed_path: Path | None = None,
        limit: int | None = None,
    ) -> None:
        super().__init__(path, id_prefix, id_strategy, closed_path)
        self.limit = limit

    @classmethod
    def at(
        cls,
        path: Path,
        id_prefix: str = "",
        id_strategy: str = "numeric",
        closed_path: Path | None = None,
        limit: int | None = None,
    ) -> _Store:
        return SphinxNeedsBackend.at(path, id_prefix, id_strategy, closed_path, limit)

    # -- reading -------------------------------------------------------

    def load_all(self) -> list[Item]:
        entries = [entry for page in self._pages() for entry in page.entries]
        return [e.item() for e in sorted(entries, key=lambda e: (e.type, _order(e.id)))]

    def get(self, item_id: str) -> Item | None:
        found = (e for page in self._pages() for e in page.entries if e.id == item_id)
        return next((entry.item() for entry in found), None)

    def _held(self) -> dict[str, Path]:
        return {entry.id: page.path for page in self._pages() for entry in page.entries}

    def field_refusal(self, name: str) -> str | None:
        """As each of its pages answers: the names are the directive's."""
        return SphinxNeedsBackend(self.path / INDEX_PAGE).field_refusal(name)

    def written(self) -> Written:
        """Each entry's own lines. What the pages say besides stays on them."""
        found: dict[str, str] = {}
        for page in self._pages():
            found.update(page.store._written(page.text).items)
        return Written(found)

    def _look(self) -> list[_Page]:
        return [_Page.of(path) for path in self._files()]

    def _files(self) -> list[Path]:
        """The folder's pages, by name: every page but the index and, where it
        lies in the folder, the closed store."""
        if not self.path.is_dir():
            return []
        return [
            path
            for path in sorted(self.path.glob(f"*{_PAGE}"))
            if path.is_file()
            and not path.name.startswith(".")
            and path.name.casefold() != INDEX_PAGE
            and path != self.closed_path
        ]

    def _pages(self) -> list[_Page]:
        """The pages, refused where an id is on two of them, or an item on the
        index, which no command would find there."""
        index = _Page.of(self.path / INDEX_PAGE)
        if index.entries:
            raise UsageError(
                f"{index.shown} holds {len(index.entries)} item(s), "
                f"{index.entries[0].id or index.entries[0].title!r} the first, and the index is "
                "no page of items. Put one item on a page named after it; put a whole backlog "
                "back on a page beside the folder and run invariant item migrate --to "
                f"sphinx_needs --path <...>/{self.path.name}. Nothing was read or written."
            )
        pages = self._look()
        if _doubled(pages) or self._files() != [page.path for page in pages]:
            # A reader takes no lock, so it may look while another command cuts
            # a page, at both copies of an item or at neither. The second look
            # is at what the cut left, so nobody is asked to delete what is
            # about to be the only copy.
            pages = self._look()
        doubled = _doubled(pages)
        if doubled:
            raise UsageError(_said_doubled(doubled, pages))
        return pages

    # -- writing -------------------------------------------------------

    def save(self, item: Item) -> None:
        pages = self._pages()
        self._write(pages, self._with(pages, item))

    def add(
        self, item: Item, section: str | None = None, after: str | None = None
    ) -> None:
        """Save a NEW item where its id belongs; a placement is refused."""
        _refuse_placement(self._no_placement, section, after)
        self.add_all([item])

    def add_all(self, items: Iterable[Item], written: Written | None = None) -> None:
        """Save NEW items in the order of their ids, whatever the order they
        are given in, and write each page once. An entry ``written`` holds the
        lines of is taken as it is written there, and what stood beside the
        entries goes on the index where the folder has none."""
        written = written or Written()
        was = pages = self._pages()
        for item in sorted(items, key=lambda i: (i.type, _order(i.id))):
            holder = next((p for p in pages if any(e.id == item.id for e in p.entries)), None)
            if holder is not None and item.id:
                raise UsageError(f"{item.id} already exists in {holder.shown}; nothing was filed")
            pages = self._with(pages, item, written.items.get(item.id))
        self._write(was, pages, written.beside)

    def _with(
        self, pages: list[_Page], item: Item, as_written: str | None = None
    ) -> list[_Page]:
        """``pages`` with ``item`` saved on the one that holds it, or else on
        the one it belongs on, and that page cut where it is too long now."""
        after = None
        page = next((p for p in pages if any(e.id == item.id for e in p.entries)), None)
        if page is None:
            page, after = self._place(pages, item, as_written or "")
        text = page.store._changed(page.text, item, after=after, as_written=as_written)
        others = [other for other in pages if other.path != page.path]
        return [*others, *self._cut(_Page.of(page.path, text), others)]

    def _place(
        self, pages: Sequence[_Page], item: Item, as_written: str
    ) -> tuple[_Page, str | None]:
        """The page a new item goes on, and the item it follows there. A page
        it begins ends its lines as the item's own do, else as another page."""
        mine = _order(item.id)
        begun = [
            page for page in pages
            if page.entries and page.entries[0].type == item.type
            and _order(page.entries[0].id) < mine
        ]
        if not begun:
            like = next((text for text in (as_written, *(p.text for p in pages)) if text), "")
            return self._begin(pages, item, _eol(_split_lines(like))), None
        page = max(begun, key=lambda p: _order(p.entries[0].id))
        below = [e.id for e in page.entries if e.type == item.type and _order(e.id) < mine]
        return page, max(below, key=_order)

    def _begin(self, pages: Sequence[_Page], first: Item | _Entry, eol: str) -> _Page:
        """The page ``first`` begins, named after it, with its title alone. A
        page of that name that says nothing else is begun again."""
        if not first.id:
            raise UsageError(
                f"{self.path.name}: an item needs an id to be saved; nothing written"
            )
        if not _names_page(first.id):
            raise UsageError(
                f"{first.id!r} cannot name a page of {self.path.name}: use letters, digits, "
                "'_', '-' and '.', starting with a letter or digit, and not 'index'. "
                "Nothing was written."
            )
        # A word that ends in an underscore would be read as a link.
        named = re.sub(r"_$", r"\\_", first.id)
        title = f"{first.type.capitalize()}s from {named}"
        name = f"{first.id}{_PAGE}"
        begun = _Page.of(self.path / name, f"{title}{eol}{'=' * len(title)}{eol}")
        there = next((p for p in pages if p.path.name.casefold() == name.casefold()), None)
        if there is None:
            return begun
        if there.said() not in ([], begun.said()):
            raise UsageError(
                f"{there.shown} is there already and does not begin with {first.id}, so no "
                "page can be named after it. Nothing was written."
            )
        return _Page.of(there.path, begun.text)

    def _cut(self, page: _Page, others: Sequence[_Page]) -> list[_Page]:
        """``page``, and after it the pages its last items go to where it is
        longer than the limit (``core/pages.pack``)."""
        if self.limit is None or length(page.text) <= self.limit:
            return [page]
        lines = _split_lines(page.text)
        eol = _eol(lines)
        pieces = _pieces(lines, page.entries)
        (_, stays), *moves = pack(_sizes(lines, pieces), self.limit, _HEAD - 1)
        cut = [_Page.of(page.path, "".join(lines[: pieces[stays - 1].end]))]
        for start, stop in moves:
            begun = self._begin([*others, *cut], pieces[start].entry, eol)
            text = "".join(lines[pieces[start].start : pieces[stop - 1].end])
            cut.append(_Page.of(begun.path, _terminated(f"{begun.text}{eol}{text}", eol)))
        self._prove(page, cut)
        return cut

    @staticmethod
    def _prove(page: _Page, cut: Sequence[_Page]) -> None:
        """Refuse a cut whose pages do not read back as the page they are cut
        from, item for item and line for line. Written, it would be a loss."""
        items = [entry.item() for piece in cut for entry in piece.entries]
        said = [*cut[0].said(), *(line for piece in cut[1:] for line in piece.said()[2:])]
        if items != [entry.item() for entry in page.entries] or said != page.said():
            raise UsageError(
                f"{page.shown}: refusing to cut it: its items would not read back as they "
                "are. Nothing was written."
            )

    def _write(self, was: Sequence[_Page], pages: Sequence[_Page], beside: str = "") -> None:
        """Write each page that is not as it was, the ones that begin here
        first. A page that only lost the blank lines at its end is left be."""
        before = {page.path: page for page in was}
        changed = [
            page for page in pages
            if page.path not in before
            or page.text.rstrip("\r\n") != before[page.path].text.rstrip("\r\n")
        ]
        new = [page for page in changed if page.path not in before]
        for page in new:
            if page.path.exists():
                raise UsageError(
                    f"{page.shown} was written by another command in the meantime. "
                    "Nothing was written; run this one again."
                )
        if not changed:
            return
        self.path.mkdir(parents=True, exist_ok=True)
        if not was and not (self.path / INDEX_PAGE).exists():
            _replace_whole(self.path / INDEX_PAGE, index_page(beside))
        shortened = {page.path for page in was if page.entries}
        for page in sorted(changed, key=lambda page: page.path in shortened):
            _replace_whole(page.path, page.text)


def _doubled(pages: Sequence[_Page]) -> dict[str, list[_Page]]:
    """Each id that stands more than once, with the pages it stands on."""
    where: dict[str, list[_Page]] = {}
    for page in pages:
        for entry in page.entries:
            if entry.id:
                where.setdefault(entry.id, []).append(page)
    return {item_id: on for item_id, on in where.items() if len(on) > 1}


def _said_doubled(doubled: Mapping[str, Sequence[_Page]], pages: Sequence[_Page]) -> str:
    """What is wrong where an id stands twice, and what puts it right. A page
    is only called spare where every item on it reads the same elsewhere: what
    a cut leaves that was stopped before the old page was shortened."""
    first = next(iter(doubled))
    names = list(dict.fromkeys(page.shown for page in doubled[first]))
    if len(names) == 1:
        return (
            f"{first} is twice on {names[0]}. Take one of them off. Nothing was read or "
            "written."
        )
    same = [i for i, on in doubled.items() if {page.shown for page in on} == set(names)]
    more = f" and {len(same) - _NAMED} more" if len(same) > _NAMED else ""
    said = (
        f"{', '.join(same[:_NAMED])}{more} {'is' if len(same) == 1 else 'are'} on "
        f"{'two' if len(names) == 2 else len(names)} pages, {' and '.join(names)}"
    )
    spare = next((page for page in doubled[first][::-1] if _spare(page, pages)), None)
    if spare is None:
        return (
            f"{said}. An item is on one page: take it off the others. Nothing was read or "
            "written."
        )
    return (
        f"{said}. Every item of {spare.shown} reads the same on another page, as after a cut "
        f"that was stopped, or was made on two branches. Delete {spare.shown} and run this "
        "command again. Nothing was read or written."
    )


def _spare(page: _Page, pages: Sequence[_Page]) -> bool:
    others = {e.id: e.item() for p in pages if p.path != page.path for e in p.entries}
    return all(others.get(entry.id) == entry.item() for entry in page.entries)


def _replace_whole(path: Path, text: str) -> None:
    """``path`` with ``text``, at once: who reads meanwhile sees the page as it
    was or as it is, never half of it."""
    beside = path.with_name(f".{path.name}.writing")
    try:
        with beside.open("w", encoding="utf-8", newline="") as handle:
            handle.write(text)
        os.replace(beside, path)
    finally:
        beside.unlink(missing_ok=True)


# -- null --------------------------------------------------------------


class NullBackend:
    def load_all(self) -> list[Item]:
        return []

    def get(self, item_id: str) -> Item | None:
        return None

    def save(self, item: Item) -> None:
        raise UsageError(
            "the work-item domain is disabled (items.backend is 'none'); set a "
            "backend in the manifest to file items"
        )

    def add(
        self, item: Item, section: str | None = None, after: str | None = None
    ) -> None:
        self.save(item)

    def taken_ids(self) -> dict[str, Path]:
        return {}

    def field_refusal(self, name: str) -> str | None:
        return None

    def store_paths(self) -> list[Path]:
        return []

    def next_id(self, item_type: str, title: str = "") -> str:
        raise UsageError("the work-item domain is disabled")


# -- selection ---------------------------------------------------------


#: The file-backed stores by ``items.backend`` name; :func:`store_at` opens one.
STORES: dict[str, type[_Store]] = {
    "markdown": MarkdownBackend,
    "json": JsonBackend,
    "sphinx_needs": SphinxNeedsBackend,
}


def differences(want: Item, got: Item | None) -> list[str]:
    """What of ``want`` would read back differently as ``got``: each part
    named (``title``, ``field <name>``, ``history``), empty when none.

    A read-back compares values exactly, so a value a store cannot hold as
    given (a number where it writes text, a line break in an option) is a
    difference, never normalised away.
    """
    if got is None:
        return ["not found"]
    named = [
        part
        for part in ("type", "title", "status", "residue")
        if getattr(want, part) != getattr(got, part)
    ]
    for key in dict.fromkeys([*want.fields, *got.fields]):
        if key not in want.fields or key not in got.fields or want.fields[key] != got.fields[key]:
            named.append(f"field {key}")
    named += [part for part in ("history", "body") if getattr(want, part) != getattr(got, part)]
    return named


def store_at(manifest, backend: str, path: Path, closed_path: Path | None = None) -> _Store:
    """The store ``backend`` keeps at ``path`` in this project: the one place a
    store is made, so its shape follows from its path and a folder of pages is
    handed the project's limit (ADR-047 D7) wherever one is opened, staged or
    read back."""
    return STORES[backend].at(
        path,
        manifest.get("items.id_prefix", "") or "",
        manifest.get("items.id_strategy", "numeric") or "numeric",
        closed_path,
        limit_of(manifest),
    )


def backend_for(manifest) -> Backend:
    name = manifest.get("items.backend", "markdown")
    if name == "none":
        return NullBackend()
    path = (manifest.root / (manifest.get("items.path") or "docs/backlog")).resolve()
    closed = manifest.get("items.closed_path")
    closed_path = (manifest.root / closed).resolve() if closed else None
    if name in STORES:
        return store_at(manifest, name, path, closed_path)
    raise UsageError(f"unknown work-item backend {name!r}")


def counted(manifest, item_type: str, own_id: str) -> Kind | None:
    """What the number of a new ``item_type`` item is counted by (ADR-046 D11).

    ``own_id`` is the id :meth:`Backend.next_id` answers from this checkout's
    stores, which has made that store's refusals. ``None`` where ids are made
    from titles: such an id is no number, and is used as it is.
    """
    if (manifest.get("items.id_strategy", "numeric") or "numeric") != "numeric":
        return None
    name = manifest.get("items.backend", "markdown")
    prefix = manifest.get("items.id_prefix", "") or ""
    stem = _stem(prefix, item_type)
    places = (manifest.get("items.path") or "docs/backlog", manifest.get("items.closed_path"))
    return Kind(
        name=stem.removesuffix("_"),
        record="backlog",
        own=int(own_id.removeprefix(stem)) - 1,
        paths=tuple((manifest.root / place).resolve() for place in places if place),
        spent=lambda path: _numbers(store_at(manifest, name, path).taken_ids(), stem),
    )


def commits_on_write(manifest) -> bool:
    """Whether this project's item writes are committed where they are made
    (ADR-036 D3): ``items.commit_on_write`` set, a backend that writes, and the
    project root the main checkout of a git repository. A session worktree's
    writes stay on its branch, and a root git cannot place commits nothing."""
    if manifest.get("items.commit_on_write") is not True:
        return False
    if manifest.get("items.backend", "markdown") == "none":
        return False
    return git.in_linked_worktree(Path(manifest.root)) is False


def _slug_id(stem: str, title: str, taken: set[str]) -> str:
    """A descriptive id derived from the title.

    For backlogs whose entries are referenced by name — as :need: targets in
    architecture docs, say — where a numeric id is both inconsistent with every
    neighbour and unlinkable.
    """
    words = re.findall(r"[A-Za-z0-9]+", title.upper())[:8]
    base = f"{stem}{'_'.join(words)}" if words else stem.rstrip("_")
    candidate, suffix = base, 2
    while candidate in taken:
        candidate = f"{base}_{suffix}"
        suffix += 1
    return candidate


def _stem(prefix: str, item_type: str) -> str:
    """What every id of a type begins with, the project's prefix first."""
    return f"{prefix}{item_type.upper()}_"


def _numbers(ids: Iterable[str], stem: str) -> list[int]:
    """The numbers among ``ids`` that begin with ``stem``."""
    found = (re.match(rf"^{re.escape(stem)}(\d+)$", spent) for spent in ids)
    return [int(match.group(1)) for match in found if match]


def _next_id(
    taken: set[str],
    item_type: str,
    prefix: str,
    strategy: str = "numeric",
    title: str = "",
) -> str:
    """The next id for ``item_type``, given every id already spent."""
    stem = _stem(prefix, item_type)
    if strategy == "slug":
        return _slug_id(stem, title, taken)
    if strategy != "numeric":
        raise UsageError(
            f"unknown items.id_strategy {strategy!r}; expected 'numeric' or 'slug'"
        )
    return f"{stem}{max([0, *_numbers(taken, stem)]) + 1:03d}"
