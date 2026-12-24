"""A project's pages, added, moved and cut, as files (ADR-047 D4, D6, D7).

Three use cases, each all or nothing:

- :func:`new_page` writes a page from its level's pattern and lists it;
- :func:`move_pages` moves the text of old pages to new ones by a plan. It
  writes the new pages, the index of every folder they lie in and, at each old
  address, a signpost; and it has every rule that watched an old page watch
  the new ones too;
- :func:`split_records` cuts a decision record over the page limit into its
  page and a folder beside it.

Everything is worked out in memory first (``core/pagemoves``, and
``core/recordcut`` for a record) and proved there (``core/moveproof``), so a
refusal has written nothing. ``admit`` is asked with every path before the
first is written: in a store the composition root hands in the docs lock
(``enterprise.dependency-injection``); this module takes no lock itself.

:func:`page_text` reads one: a page by its name, whole or one section of it.
"""

from __future__ import annotations

import posixpath
import re
from collections.abc import Callable, Collection, Iterable, Mapping, Sequence
from dataclasses import dataclass, field, replace
from functools import partial
from pathlib import Path
from typing import Any

import yaml

from ..core import guidelines, moveproof, needs, pagecheck, pagemoves, pages, recordcut
from ..core.docformat import _rst_prose, _toctree_entry, rst_directives, rst_increments
from ..core.errors import UsageError
from ..core.levels import INDEX, Level, by_id, level_of, levels_of
from ..core.manifest import Manifest, glob_matches, project_relative
from ..core.pagemoves import Composed, Cut, Group, Page, Piece, Words
from . import docs

#: What a written file is.
PAGE, LIST, SIGNPOST, RECORD, RULESET = "page", "index", "signpost", "record", "ruleset"

#: Asked with every path before the first is written; it raises to refuse.
Admit = Callable[[Sequence[Path]], None]

#: Where a heading's text is on more pages than this, its signpost names the
#: index they share instead.
MOST_NAMED = 3
_WHY = (
    "The text of this page was sorted by level. Each heading it had is below, with\n"
    "the page its text is on now."
)
#: What a command puts over the list of a folder's pages, and over the list of
#: headings that left a page that stays.
_MORE = "Pages below this one"
_AWAY = "On pages of their own"
#: What the strict build answers and nothing here does.
BUILD = "invariant docs build"
RENDER = "invariant guidelines render"


@dataclass(frozen=True)
class Written:
    """One file a command wrote, or would: its path as the project spells it,
    what it is and how many lines it has."""

    path: Path
    rel: str
    kind: str
    lines: int

    def to_dict(self) -> dict[str, Any]:
        return {"path": self.rel, "kind": self.kind, "lines": self.lines}


@dataclass(frozen=True)
class Changes:
    """What a command wrote, or with ``dry_run`` would write, and what is owed
    next. ``need_id`` is the need of a page written from its pattern."""

    written: tuple[Written, ...]
    owed: tuple[str, ...] = (BUILD,)
    notes: tuple[str, ...] = ()
    need_id: str | None = None
    dry_run: bool = False

    @property
    def longest(self) -> Written | None:
        """The longest page of text among them, a list or a signpost aside."""
        held = [file for file in self.written if file.kind in (PAGE, RECORD)]
        return max(held, key=lambda file: file.lines, default=None)

    def of(self, kind: str) -> tuple[Written, ...]:
        return tuple(file for file in self.written if file.kind == kind)

    def to_dict(self) -> dict[str, Any]:
        longest = self.longest
        return {
            "written": [file.to_dict() for file in self.written],
            "longest": None if longest is None else longest.to_dict(),
            "owed": list(self.owed),
            "notes": list(self.notes),
            "need_id": self.need_id,
            "dry_run": self.dry_run,
        }


def _refused(what: str, problems: Iterable[str]) -> UsageError:
    return UsageError(
        "\n".join([f"{what}. Nothing was written.", *(f"  - {problem}" for problem in problems)])
    )


# -- one page as it stands --------------------------------------------------------


def page_text(srcdir: Path, name: str, section: str | None) -> bytes:
    """The source of a page of the project's documents, or of one section of it.

    ``name`` is the page's own, from the documents' folder and without an
    ending. ``ValueError``, in words, where there is no such page or section.
    """
    parts = name.strip("/").split("/")
    if any(part in ("", ".", "..") or "\\" in part for part in parts):
        raise ValueError("it is not the name of a page")
    found = next((path for ending in pages.SUFFIXES
                  if (path := srcdir.joinpath(*parts[:-1], parts[-1] + ending)).is_file()), None)
    if found is None or not found.resolve().is_relative_to(srcdir.resolve()):
        raise ValueError("the documents have no page of this name")
    text = found.read_text(encoding="utf-8")
    if section is not None:
        cut = pages.section_text(text, section, markdown=found.suffix == ".md")
        if cut is None:
            raise ValueError("the page has no section of this name")
        text = cut
    return text.encode("utf-8")


# -- the project's pages ---------------------------------------------------------


@dataclass(frozen=True)
class _Text:
    """A page with plain line ends, and whether its file has Windows' own."""

    text: str
    crlf: bool = False


@dataclass(frozen=True)
class _Project:
    """Where a project's pages lie. A page is named from the docs project's
    source directory without its suffix; ``home`` is where ``paths.docs`` lies
    under it."""

    manifest: Manifest
    srcdir: Path
    home: str
    levels: tuple[Level, ...]

    @classmethod
    def of(cls, manifest: Manifest) -> _Project:
        srcdir = docs.docs_project(manifest)
        folder = manifest.path_for("docs")
        try:
            home = folder.relative_to(srcdir).as_posix()
        except ValueError:
            raise UsageError(
                f"paths.docs ({manifest.get('paths.docs')}) lies outside the docs project "
                f"({docs.spelled_from(manifest.root, srcdir)}), so its pages cannot be listed there"
            ) from None
        return cls(manifest, srcdir, "" if home == "." else home, levels_of(manifest))

    def named(self, page: str) -> str:
        return posixpath.join(self.home, page)

    def under_docs(self, name: str) -> str:
        """A page's name under ``paths.docs``."""
        return name[len(self.home) + 1:] if self.home else name

    def path(self, name: str) -> Path:
        return self.srcdir / f"{name}.rst"

    def there(self, name: str) -> Path | None:
        """The file of a page, in either format, where it is one."""
        found = (self.srcdir / f"{name}{suffix}" for suffix in pages.SUFFIXES)
        return next((path for path in found if path.exists()), None)

    def spelled(self, path: Path) -> str:
        return docs.spelled_from(self.manifest.root, path)

    def level(self, name: str) -> Level | None:
        """The level a page lies on."""
        return level_of(self.levels, f"{self.under_docs(name)}.rst")

    def level_index(self, level: Level) -> str:
        return self.named(f"{level.folder}/{INDEX}")

    @property
    def way_in(self) -> str:
        """The architecture's own index, which lists the levels'."""
        return self.named(INDEX)

    def directives(self) -> frozenset[str]:
        return frozenset(kind.directive for kind in needs.types_of(self.manifest))


def _read(path: Path, spelled: str) -> _Text:
    """A page's text, or a refusal: it must be UTF-8 and end every line in
    one way, or it could not be put together again as it was."""
    try:
        raw = path.read_bytes().decode("utf-8-sig")
    except (OSError, UnicodeDecodeError) as exc:
        raise UsageError(f"{spelled} cannot be read: {exc}") from exc
    text = raw.replace("\r\n", "\n")
    crlf = "\r\n" in raw
    if crlf and raw.count("\n") != raw.count("\r\n"):
        raise UsageError(f"{spelled} ends some lines the Windows way and some not; make them one")
    lines = text.split("\n")
    odd = next((n for n, line in enumerate(lines, start=1) if len(line.splitlines()) > 1
                or line.splitlines() not in ([line], [])), None)
    if odd is not None:
        raise UsageError(f"{spelled}:{odd} holds a line break that is no new line; take it out")
    return _Text(text, crlf)


@dataclass
class _Files:
    """The files a command will write, gathered before the first is written."""

    project: _Project
    found: dict[Path, tuple[str, _Text]] = field(default_factory=dict)

    def add(self, path: Path, kind: str, text: str, crlf: bool = False) -> None:
        self.found[path] = (kind, _Text(text, crlf))

    def change(self, path: Path, text: str) -> None:
        """Another text for a file that is there or will be, where it is one."""
        held = self.text(path)
        if held is not None and held.text != text:
            kind = self.found[path][0] if path in self.found else LIST
            self.add(path, kind, text, held.crlf)

    def text(self, path: Path) -> _Text | None:
        """What a file will hold, or holds."""
        if path in self.found:
            return self.found[path][1]
        return _read(path, self.project.spelled(path)) if path.is_file() else None

    def changes(self, *, dry_run: bool, admit: Admit | None, **said: Any) -> Changes:
        """Write them all, or none, unless ``dry_run``; what was written."""
        written = tuple(
            Written(path, self.project.spelled(path), kind, pages.length(page.text))
            for path, (kind, page) in self.found.items()
        )
        if not dry_run:
            if admit is not None:
                admit(list(self.found))
            self._write()
        return Changes(written, dry_run=dry_run, **said)

    def _write(self) -> None:
        before = {path: path.read_bytes() if path.is_file() else None for path in self.found}
        try:
            for path, (_kind, page) in self.found.items():
                text = page.text.replace("\n", "\r\n") if page.crlf else page.text
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(text.encode("utf-8"))
        except OSError as exc:
            for path, data in before.items():
                if data is None:
                    path.unlink(missing_ok=True)
                else:
                    path.write_bytes(data)
            raise UsageError(f"{exc}. What was there before is back.") from exc


# -- the lists of pages --------------------------------------------------------------


@dataclass(frozen=True)
class _Toctree:
    """One toctree of an index: its lines, how far its entries stand in, and
    each entry's line with the page it names from the root; a pattern is one."""

    start: int
    end: int
    indent: int
    entries: tuple[tuple[int, str], ...]

    def names(self, page: str) -> bool:
        return any(name == page or _globs(name, page) for _line, name in self.entries)


_GLOB_SIGNS = {"**": ".*", "*": "[^/]*", "?": "[^/]"}


def _globs(pattern: str, page: str) -> bool:
    """Whether a toctree's pattern names a page; ``*`` stops at a folder."""
    if not any(sign in pattern for sign in "*?"):
        return False
    parts = re.split(r"(\*\*|\*|\?)", pattern)
    return bool(re.fullmatch("".join(_GLOB_SIGNS.get(p) or re.escape(p) for p in parts), page))


def _indent(line: str) -> int:
    return len(line) - len(line.lstrip(" \t"))


def _toctrees(text: str, index: str) -> list[_Toctree]:
    """Every toctree of a page, so that no list of it is overlooked (BUG_120)."""
    lines = text.splitlines()
    found = []
    for directive in rst_directives(text):
        if directive.name != "toctree":
            continue
        start = directive.line - 1
        end, indent = start + 1, None
        entries: list[tuple[int, str]] = []
        for number in range(start + 1, len(lines)):
            word = lines[number].strip()
            if not word:
                continue
            if _indent(lines[number]) <= _indent(lines[start]):
                break
            end = number + 1
            indent = _indent(lines[number]) if indent is None else indent
            if word.startswith(":"):
                continue
            entry = _toctree_entry(word)
            if entry is None and word != "self":
                entries.append((number, pagemoves.resolved(index, word)))
            elif entry is not None and entry[1]:
                entries.append((number, _page_of(index, entry[0])))
        found.append(_Toctree(start, end, indent or _indent(lines[start]) + 3, tuple(entries)))
    return found


def _page_of(index: str, target: str) -> str:
    """The page an entry of an index names, which may carry its suffix."""
    return pagemoves.resolved(index, target).removesuffix(".rst").removesuffix(".md")


def _entry(index: str, page: str) -> str:
    """How a page's index names it: by its path under the index's folder, or
    from the root of the docs project."""
    folder = posixpath.dirname(index)
    if not folder:
        return page
    return page[len(folder) + 1:] if page.startswith(f"{folder}/") else f"/{page}"


def _toctree(index: str, names: Iterable[str]) -> str:
    entries = "\n".join(f"   {_entry(index, name)}" for name in names)
    return f".. toctree::\n   :maxdepth: 1\n\n{entries}\n"


def _listed(text: str, index: str, names: Sequence[str]) -> str:
    """An index with each of ``names`` in a list of it: after the nearest one
    before it in ``names`` that is there, else before the nearest one after
    it, else last. One that a list names already stays where it is."""
    for at, name in enumerate(names):
        toctrees = _toctrees(text, index)
        if any(toctree.names(name) for toctree in toctrees):
            continue
        lines = text.splitlines()
        there = {entry: (toctree, line) for toctree in toctrees for line, entry in toctree.entries}
        before = next((n for n in reversed(names[:at]) if n in there), None)
        after = next((n for n in names[at + 1:] if n in there), None)
        written = _entry(index, name)
        if before is not None or after is not None:
            toctree, line = there[before or after or ""]
            lines.insert(line + 1 if before else line, " " * toctree.indent + written)
        elif toctrees:
            last = toctrees[-1]
            lines[last.end:last.end] = [
                *([] if last.entries else [""]), " " * last.indent + written
            ]
        else:
            lines += ["", *_toctree(index, [name]).splitlines()]
        text = "\n".join(lines) + "\n"
    return text


def _unlisted(text: str, index: str, gone: Mapping[str, str | None]) -> str:
    """An index without the entries that name a page of ``gone``. Each gives
    its place to the page ``gone`` has for it, unless a list of the index names
    that one already."""
    lines = text.splitlines()
    toctrees = _toctrees(text, index)
    placed: set[str] = set()
    dropped: set[int] = set()
    for toctree in toctrees:
        kept = len(toctree.entries)
        for line, name in toctree.entries:
            if name not in gone:
                continue
            instead = gone[name]
            if instead is not None and instead not in placed and not any(
                other.names(instead) for other in toctrees
            ):
                lines[line] = " " * toctree.indent + _entry(index, instead)
                placed.add(instead)
                continue
            dropped.add(line)
            kept -= 1
        if toctree.entries and not kept:
            end = toctree.end
            while end < len(lines) and not lines[end].strip():
                end += 1
            dropped |= set(range(toctree.start, end))
    if not placed and not dropped:
        return text
    return "\n".join(line for n, line in enumerate(lines) if n not in dropped) + "\n"


def _children(project: _Project, names: Sequence[str]) -> dict[str, tuple[str, ...]]:
    """For each folder from a page's own up to its level's, what its index
    lists: its pages and the indexes of its folders, in the order of ``names``."""
    found: dict[str, dict[str, None]] = {}
    for name in names:
        folder, leaf = posixpath.split(name)
        child = None if leaf == INDEX else name
        while folder != project.home:
            listed = found.setdefault(folder, {})
            if child is not None:
                listed[child] = None
            child, folder = f"{folder}/{INDEX}", posixpath.dirname(folder)
    return {folder: tuple(listed) for folder, listed in found.items()}


def _held(project: _Project, folder: str) -> list[str]:
    """What a folder without an index holds already: a new index lists it."""
    place = project.srcdir / folder
    if not place.is_dir():
        return []
    files = [path for path in sorted(place.iterdir())
             if path.is_file() and path.suffix in pages.SUFFIXES and path.stem != INDEX]
    folders = [path for path in sorted(place.iterdir()) if project.there(
        f"{folder}/{path.name}/{INDEX}") is not None]
    return [*(f"{folder}/{path.stem}" for path in files),
            *(f"{folder}/{path.name}/{INDEX}" for path in folders)]


def _index_page(title: str, says: str, index: str, names: Iterable[str]) -> str:
    entries = "\n".join(f"   {_entry(index, name)}" for name in names)
    text = docs.fill_pattern(docs.index_pattern(), {"question": says, "entries": entries}, title)
    return re.sub(r"\n{3,}", "\n\n", text)


def _folder_page(
    project: _Project, folder: str, group: Group | None, names: Sequence[str]
) -> str:
    """The first index of a folder: as the plan says it, or for a level as the
    template has it, and for a group by the folder's name. The components' own
    says what the need on each page holds, under the heading the assessment
    asks every project for (ADR-047 D4)."""
    index = f"{folder}/{INDEX}"
    if group is not None:
        return _index_page(group.title, group.says, index, names)
    level = next((lv for lv in project.levels if project.named(lv.folder) == folder), None)
    if level is None:
        words = re.sub(r"[-_]+", " ", posixpath.basename(folder))
        return _index_page(words.capitalize(), "", index, names)
    if level != by_id(project.levels, "component"):
        return _index_page(level.title, level.question, index, names)
    return docs.scaffold_page("architecture/components/index.rst", {
        "question": level.question,
        "directive": docs.level_type(level, needs.types_of(project.manifest)).directive,
        "entries": "\n".join(f"   {_entry(index, name)}" for name in names),
    }, level.title)


@dataclass(frozen=True)
class _Lists:
    """What the indexes over some new pages will list: ``children`` by folder,
    and the levels that then have an index, in their order."""

    children: Mapping[str, tuple[str, ...]]
    levels: tuple[Level, ...]

    @classmethod
    def over(
        cls, project: _Project, names: Sequence[str], gone: Collection[str] = ()
    ) -> _Lists:
        children = {
            folder: tuple(dict.fromkeys([*listed, *(
                [name for name in _held(project, folder) if name not in gone]
                if project.there(f"{folder}/{INDEX}") is None else []
            )]))
            for folder, listed in _children(project, names).items()
        }
        there = [level for level in project.levels
                 if project.named(level.folder) in children
                 or project.there(project.level_index(level)) is not None]
        return cls(children, tuple(there))


@dataclass(frozen=True)
class _Lead:
    """One index over new pages: what it lists, in order, how it reads where
    it is not there yet, and what takes the place of a page that is gone."""

    name: str
    entries: tuple[str, ...]
    fresh: Callable[[], str] | None = None
    instead: Mapping[str, str | None] = field(default_factory=dict)


def _leads(
    project: _Project, lists: _Lists, groups: Mapping[str, Group],
    gone: Mapping[str, Sequence[str]],
) -> list[_Lead]:
    """The index of every folder new pages lie in, the architecture's own and
    the docs project's. ``gone`` are the pages that left their place, each with
    the pages its text is on."""
    found = []
    for folder, names in lists.children.items():
        index = f"{folder}/{INDEX}"
        found.append(_Lead(
            index, names, partial(_folder_page, project, folder, groups.get(folder), names),
            {old: next((name for name in names if any(_leads_to(name, p) for p in went)), None)
             for old, went in gone.items()},
        ))
    levels = tuple(project.level_index(level) for level in lists.levels)
    title = str(project.manifest.get("project.name") or project.manifest.root.name)
    found.append(_Lead(
        project.way_in, levels, partial(docs.way_in_page, title, lists.levels)))
    if project.way_in != INDEX:
        found.append(_Lead(INDEX, (project.way_in,), None, dict.fromkeys(gone, project.way_in)))
    return found


def _leads_to(name: str, page: str) -> bool:
    """Whether an entry of an index is a page or the index over it."""
    folder, leaf = posixpath.split(name)
    return name == page or (leaf == INDEX and page.startswith(f"{folder}/"))


def _add_indexes(
    files: _Files, lists: _Lists, groups: Mapping[str, Group],
    gone: Mapping[str, Sequence[str]],
) -> tuple[str, ...]:
    """Add every index over the new pages, and take each page that is gone out
    of every list of the docs project; what a person has to do is said."""
    project = files.project
    notes = []
    for lead in _leads(project, lists, groups, gone):
        path, there = project.path(lead.name), project.there(lead.name)
        page = files.text(path)
        if page is not None:
            text = _listed(_unlisted(page.text, lead.name, lead.instead), lead.name, lead.entries)
            if lead.name == project.way_in:
                text = docs.with_level_rows(text, project.levels, lists.levels)
            files.change(path, text)
        elif there is None and lead.fresh is not None:
            files.add(path, LIST, lead.fresh())
        else:
            where = f"{lead.name}.rst is not there" if there is None else (
                f"{project.spelled(there)} is Markdown")
            notes.append(f"{where}: list {', '.join(lead.entries)} in it yourself")
    return (*notes, *(_take_out(files, gone) if gone else ()))


def _take_out(files: _Files, gone: Collection[str]) -> list[str]:
    """Take pages that became signposts out of every list that names them, one
    on a page that moved too: a signpost is no part of the chapters (ADR-047
    D6). What names one by a pattern or in Markdown is said, since only a
    person can change that."""
    project = files.project
    notes = []
    for path in dict.fromkeys([*needs.tree_files(project.srcdir), *files.found]):
        if path.suffix not in pages.SUFFIXES:
            continue
        name = path.relative_to(project.srcdir).with_suffix("").as_posix()
        held = files.found[path][1].text if path in files.found else path.read_text(
            encoding="utf-8", errors="replace")
        if name in gone or "toctree" not in held or pagecheck.is_generated(held, path.suffix):
            continue
        if path.suffix == ".md":
            named = (_toctree_entry(line.strip()) for line in held.splitlines() if line.strip())
            listed = {_page_of(name, entry[0]) for entry in named if entry}
        else:
            toctrees = _toctrees(held, name)
            entries = {entry for toctree in toctrees for _line, entry in toctree.entries}
            if entries & set(gone):
                files.change(path, _unlisted(held, name, dict.fromkeys(gone)))
            listed = {old for old in gone if any(toctree.names(old) for toctree in toctrees)}
            listed -= entries
        notes += [f"{project.spelled(path)} still lists {old}, a signpost now: take it out yourself"
                  for old in sorted(listed & set(gone))]
    return notes


# -- moving --------------------------------------------------------------------------


def read_plan(path: Path) -> Any:
    """A plan file's content; its shape is judged where it is used."""
    try:
        return yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, yaml.YAMLError) as exc:
        raise UsageError(f"the plan {path.name} cannot be read: {exc}") from exc


def move_pages(
    manifest: Manifest, plan: Any, *, dry_run: bool = False, admit: Admit | None = None
) -> Changes:
    """Move the text of the pages a plan names (ADR-047 D6), all or nothing.

    An old page becomes a signpost, unless the plan has it among the new ones
    too: then it stays, with what the plan leaves on it and, for each heading
    that went, where its text is now.

    Refused with every reason named: a plan that is none; a source that is not
    there, is a signpost or is written by invariant; a page that is there or
    lies on no level; a line that goes nowhere or twice; a new page over the
    limit; anything lost, doubled or changed; and a rule that watched an old
    page and would miss a new one.
    """
    problems = pagemoves.plan_problems(plan)
    if problems:
        raise _refused("the plan cannot be used", problems)
    project = _Project.of(manifest)
    asked = pagemoves.parse_plan(plan, project.home)
    sources = _sources(project, asked.sources())
    texts = {name: page.text for name, page in sources.items()}
    moves, wrong = pagemoves.expand(asked, texts, project.directives())
    lists = _Lists.over(project, [page.name for page in moves], gone={
        name for name in sources if name not in {page.name for page in moves}})
    problems = [*wrong, *_places_refused(project, moves, asked.indexes, lists, set(sources))]
    if problems:
        raise _refused("the plan cannot be carried out", problems)
    cut = _cut(project, moves, asked.drop, texts)
    went = pagemoves.moved(cut, moves)
    moves = _with_lists(project, moves, lists, went)
    composed = _composed(project, cut, moves, asked.drop, texts)
    ruleset = _widened(project, asked.watch, went)
    files = _Files(project)
    for page in composed:
        files.add(project.path(page.name), PAGE, page.text, _crlf(page.name, moves, sources))
    gone = {name: tuple(dict.fromkeys(page for entry in headings for page in entry.pages))
            for name, headings in went.items() if name not in {page.name for page in moves}}
    notes = _add_indexes(files, lists, asked.indexes, gone)
    _still_fit(files, composed)
    for name in gone:
        text = pages.render_signpost(went[name][0].heading, _folded(went[name]), why=_WHY)
        files.add(project.path(name), SIGNPOST, text, sources[name].crlf)
    owed = (BUILD,)
    if ruleset is not None:
        path, text = ruleset
        files.add(path, RULESET, text.text, text.crlf)
        owed = (RENDER, BUILD)
    return files.changes(dry_run=dry_run, admit=admit, owed=owed, notes=notes)


def _sources(project: _Project, names: Iterable[str]) -> dict[str, _Text]:
    """The old pages, or every reason one cannot be moved."""
    found: dict[str, _Text] = {}
    problems = []
    for name in names:
        path = project.there(name)
        if path is None:
            problems.append(f"{name}: there is no such page in the docs project")
        elif path.suffix != ".rst":
            problems.append(f"{name} is Markdown, which is cut by hand or converted first "
                            f"(invariant docs migrate prose)")
        else:
            page = _read(path, project.spelled(path))
            if pages.is_signpost(page.text):
                problems.append(f"{name} is a signpost: its text was moved already")
            elif pagecheck.is_generated(page.text, path.suffix):
                problems.append(f"{name} is written by invariant and is never moved")
            found[name] = page
    if problems:
        raise _refused("the plan names pages that cannot be moved", problems)
    return found


def _places_refused(
    project: _Project, moves: Sequence[Page], groups: Mapping[str, Group], lists: _Lists,
    sources: Collection[str],
) -> list[str]:
    """Why the new pages cannot lie where the plan puts them."""
    problems = []
    folders = ", ".join(f"{level.folder}/" for level in project.levels)
    planned = {page.name for page in moves}
    for name in planned - set(sources):
        there = project.there(name)
        if there is not None:
            problems.append(
                f"{project.spelled(there)} is there already, and a page is never written over; "
                f"where the plan moves its own text too, it stays"
            )
        if project.level(name) is None and name != project.way_in:
            problems.append(f"{name} lies on no level; the levels' folders are {folders}")
    for name in sorted(set(sources) - planned):
        folder, leaf = posixpath.split(name)
        if leaf == INDEX and (name == project.way_in or folder in lists.children
                              or set(_held(project, folder)) - set(sources)):
            problems.append(f"{name} leads into its folder: name it as a page of the plan too, "
                            f"with what stays on it")
    for folder in groups:
        if folder not in lists.children:
            problems.append(f"indexes: no page of the plan lies in {folder}")
        elif f"{folder}/{INDEX}" in planned:
            problems.append(
                f"indexes: {folder}/{INDEX} is a page of the plan itself, so it would be "
                f"titled twice; name that page after its subject, or leave {folder} out here"
            )
    return sorted(problems)


def _with_lists(
    project: _Project, moves: Sequence[Page], lists: _Lists,
    went: Mapping[str, Sequence[pages.Moved]],
) -> tuple[Page, ...]:
    """The plan's pages with what the command adds to them: a new index the
    list of its folder, a page that stays where the text of each heading went
    that is not on it any more."""
    made = []
    for page in moves:
        folder, leaf = posixpath.split(page.name)
        names = lists.children.get(folder, ())
        if page.name == project.way_in:
            names = tuple(project.level_index(level) for level in lists.levels)
        away = [entry for entry in went.get(page.name, ()) if page.name not in entry.pages]
        words = []
        if page.name in went:
            text = "\n".join(pages.moved_lines(_folded(away)))
            words = [Words(text, heading=_AWAY)] if away else []
        elif leaf == INDEX and names:
            words = [Words(_toctree(page.name, names), heading=_MORE)]
        made.append(replace(page, items=(*page.items, *words)))
    return tuple(made)


def _cut(
    project: _Project, moves: Sequence[Page], drop: Sequence[Piece], texts: Mapping[str, str]
) -> Cut:
    """The old pages cut by the plan, or a refusal."""
    cut = pagemoves.cut(moves, drop, texts, project.directives())
    if cut.problems:
        raise _refused("the old pages cannot be cut so", cut.problems)
    return cut


def _composed(
    project: _Project, cut: Cut, moves: Sequence[Page], drop: Sequence[Piece],
    texts: Mapping[str, str],
) -> tuple[Composed, ...]:
    """The new pages, proved against the old ones, or a refusal."""
    composed, problems = pagemoves.compose(cut, moves)
    if problems:
        raise _refused("the new pages cannot be put together", problems)
    differences = moveproof.proof(
        moves, drop, texts, composed, directives=project.directives(),
        limit=pages.limit_of(project.manifest),
        alone=pagecheck.alone_directives(project.manifest),
    )
    if differences:
        raise _refused("the new pages are not the old ones moved", differences)
    return composed


def _still_fit(files: _Files, composed: Iterable[Composed]) -> None:
    """Refuse where the list of its folder made a page of the plan too long."""
    limit = pages.limit_of(files.project.manifest)
    problems = []
    for page in composed:
        held = files.text(files.project.path(page.name))
        long = pages.length(held.text) if held else 0
        if limit is not None and held and held.text != page.text and long > limit:
            problems.append(f"{page.name} has {long} lines with the pages it lists, and {limit} is "
                            f"the most ({pages.LIMIT_SETTING}): move more of it")
    if problems:
        raise _refused("the plan cannot be carried out", problems)


def _crlf(name: str, moves: Sequence[Page], sources: Mapping[str, _Text]) -> bool:
    """A new page ends its lines as its first piece's page does."""
    page = next(page for page in moves if page.name == name)
    first = next((item for item in page.items if isinstance(item, Piece)), None)
    return first is not None and sources[first.source].crlf


def _folded(headings: Iterable[pages.Moved]) -> list[pages.Moved]:
    """Each heading with the pages it names, from the root, where they are too
    many folded into the indexes over them."""
    return [replace(entry, pages=tuple(f"/{name}" for name in _fold(entry.pages)))
            for entry in headings]


def _fold(names: Sequence[str]) -> tuple[str, ...]:
    """At most :data:`MOST_NAMED` pages that lead to all of ``names``: those
    that share a folder become its index, the deepest folders first."""
    folders = {name: posixpath.dirname(name).split("/") for name in names}
    found = tuple(names)
    for depth in range(max(map(len, folders.values()), default=0), 0, -1):
        if len(found) <= MOST_NAMED:
            break
        shared = {name: "/".join(folders[name][:depth])
                  for name in names if len(folders[name]) >= depth}
        many = [folder for folder in shared.values()]
        found = tuple(dict.fromkeys(
            f"{shared[name]}/{INDEX}" if many.count(shared.get(name, "")) > 1 else name
            for name in names
        ))
    return found


# -- the rules that watch a page -----------------------------------------------------------


def _widened(
    project: _Project, watch: Mapping[str, Sequence[str]],
    went: Mapping[str, Sequence[pages.Moved]],
) -> tuple[Path, _Text] | None:
    """The ruleset with every rule that names an old page naming the new
    places too, or ``None`` where none does.

    A rule *watches* a page through ``applies_to``: there the plan's globs must
    cover every page that got text of the old one, or the rule would quietly
    judge less than before. A page in ``links`` is one to read: there the plan
    says which of the new ones are worth it.
    """
    configured = project.manifest.get("guidelines.ruleset")
    path = None if configured is None else Path(project.manifest.root) / str(configured)
    if path is None or not path.is_file():
        return None
    ruleset = _read(path, project.spelled(path))
    base = needs.docs_store_root(project.manifest) or project.manifest.root
    prefix = docs.spelled_from(base, project.srcdir / project.home)
    places = {
        docs.spelled_from(base, project.path(old)): (old, [
            docs.spelled_from(base, project.path(page))
            for page in dict.fromkeys(page for entry in headings for page in entry.pages)
        ])
        for old, headings in went.items()
    }
    problems: list[str] = []
    widened = ruleset.text
    for rule in _rules_of(ruleset.text, project.spelled(path)):
        added: dict[str, list[str]] = {"applies_to": [], "links": []}
        for key, wanted in added.items():
            held = [glob for entry in rule.get(key) or []
                    if (glob := project_relative(entry)) is not None]
            for rel, (old, new) in places.items():
                if not _covered(rel, held) or all(_covered(page, held) for page in new):
                    continue
                globs = [f"{prefix}/{glob}" for glob in watch.get(old, ())]
                problems += _unwatched(str(rule["id"]), key, old, new, globs, held)
                wanted += globs
        if any(added.values()) and not problems:
            widened = guidelines.widen_rule(widened, rule["id"], **added)
    if problems:
        raise _refused("rules of the project watch pages that move", dict.fromkeys(problems))
    return None if widened == ruleset.text else (path, replace(ruleset, text=widened))


def _rules_of(text: str, spelled: str) -> list[Mapping[str, Any]]:
    """The rules a ruleset writes; what is wrong with one is its own gate's to say."""
    try:
        read = yaml.safe_load(text)
    except yaml.YAMLError as exc:
        raise UsageError(f"{spelled} cannot be read: {exc}. Nothing was written.") from exc
    rules = read.get("rules") if isinstance(read, Mapping) else None
    return [rule for rule in rules or [] if isinstance(rule, Mapping) and rule.get("id")]


def _covered(page: str, globs: Iterable[str]) -> bool:
    return any(glob_matches(page, glob) for glob in globs)


def _unwatched(
    rule: str, key: str, old: str, new: Sequence[str], globs: Sequence[str], held: Sequence[str]
) -> list[str]:
    """Why a rule that names an old page would not know its new places."""
    if not globs:
        return [f"{rule} names {old} in {key}: say under watch what it names from now on"]
    idle = [glob for glob in globs if not any(_covered(page, [glob]) for page in new)]
    problems = [f"watch: {glob} is no page that got text of {old}" for glob in idle]
    missed = [page for page in new if not _covered(page, [*globs, *held])]
    if missed and key == "applies_to":
        shown = ", ".join(missed[:10])
        more = f" and {len(missed) - 10} more" if len(missed) > 10 else ""
        problems.append(f"{rule} watches {old}, and its watch misses {shown}{more}")
    return problems


# -- a new page ------------------------------------------------------------------------


_GROUP = re.compile(r"^[A-Za-z0-9][\w-]*(?:/[A-Za-z0-9][\w-]*)*$")


def new_page(
    manifest: Manifest, level_id: str, title: str, *, group: str | None = None,
    dry_run: bool = False, admit: Admit | None = None,
) -> Changes:
    """Write a page of a level from its pattern and list it (ADR-047 D4).

    The page holds one need of the level's type, or of the project's first
    element type where it does not declare that one, and the indexes that lead
    to it are written with the first page of a level or a group. Refused for a
    level the project does not have, a title that is not one line or gives no
    name, a page that is there and an id a page of the docs project holds.
    """
    project = _Project.of(manifest)
    level = by_id(project.levels, level_id)
    if level is None:
        raise UsageError(
            f"this project has no level {level_id!r}; its levels are "
            f"{', '.join(lv.id for lv in project.levels)} (docs.levels)"
        )
    if not isinstance(title, str) or not title.strip() or len(title.splitlines()) > 1:
        raise UsageError(f"a page's title is one line of text, got {title!r}")
    title = title.strip()
    if group is not None and (not _GROUP.match(group) or INDEX in group.split("/")):
        raise UsageError(f"--in names a folder of the level by plain words, got {group!r}")
    leaf = pagemoves.page_name(title)
    kind = docs.level_type(level, needs.types_of(manifest))
    stem = needs.id_stem(re.sub(r"[^A-Za-z0-9]+", " ", title).strip())
    if not leaf or leaf == INDEX or not stem:
        raise UsageError(f"the title {title!r} gives the page no name; it needs a word of plain "
                         f"letters or digits that is not {INDEX!r}")
    name = project.named(posixpath.join(level.folder, group or "", leaf))
    there = project.there(name)
    if there is not None:
        raise UsageError(f"{project.spelled(there)} is there already; a page is never written over")
    need_id = f"{kind.prefix}{stem}"
    holder = _holder_of(project, need_id)
    if holder is not None:
        raise UsageError(f"{need_id} is a need on {project.spelled(holder)} already; "
                         f"give the page another title")
    text = docs.fill_pattern(docs.level_pattern(level), {
        "directive": kind.directive, "id": need_id, "title": title,
        "question": level.question, "level": level.id,
    }, title)
    files = _Files(project)
    files.add(project.path(name), PAGE, text)
    notes = _add_indexes(files, _Lists.over(project, [name]), {}, {})
    return files.changes(dry_run=dry_run, admit=admit, notes=notes, need_id=need_id)


def _holder_of(project: _Project, need_id: str) -> Path | None:
    """The page of the docs project that holds a need of this id; one that is
    only shown, in code, holds none."""
    option = re.compile(rf"\s*:id:\s*{re.escape(need_id)}\s*")
    for path in needs.tree_files(project.srcdir):
        if path.suffix != ".rst":
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        if need_id in text and any(option.fullmatch(line or "") for line in _rst_prose(text)):
            return path
    return None


# -- a long decision record -------------------------------------------------------------


_RECORD_NAME = re.compile(r"^(?:ADR-)?0*(\d+)$", re.IGNORECASE)


def split_records(
    manifest: Manifest, names: Sequence[str] = (), *, everything: bool = False,
    dry_run: bool = False, admit: Admit | None = None,
) -> Changes:
    """Cut decision records over the page limit, each into its page and a
    folder beside it (ADR-047 D7), all or none.

    ``names`` are records (``ADR-012``); ``everything`` is every one that is
    too long. A record keeps its page, its number, its ids and its labels, and
    stays the one entry of the records' index. Refused: a record that is not
    there or fits, a project without a limit, and whatever the proof finds.
    """
    project = _Project.of(manifest)
    limit = pages.limit_of(manifest)
    if limit is None:
        raise UsageError(f"{pages.LIMIT_SETTING} is null, so no record is too long")
    if bool(names) is everything:
        raise UsageError("name the records to cut, or every one that is too long with --all")
    chosen = _chosen(project, names, limit, everything=everything)
    if not chosen:
        return Changes((), owed=(), notes=("no decision record is over the limit",),
                       dry_run=dry_run)
    moves: list[Page] = []
    problems = []
    for name, page in chosen.items():
        try:
            moves += _split(project, name, page.text, limit)
        except LookupError as exc:
            problems.append(str(exc.args[0]))
    if problems:
        raise _refused("the records cannot be cut", problems)
    texts = {name: page.text for name, page in chosen.items()}
    composed = _composed(project, _cut(project, moves, (), texts), moves, (), texts)
    files = _Files(project)
    for page in composed:
        kind = PAGE
        if page.name in texts:
            kind = RECORD
            if _increments(page.text) != _increments(texts[page.name]):
                problems.append(f"{page.name}: its increments would not read as before")
        files.add(project.path(page.name), kind, page.text, _crlf(page.name, moves, chosen))
    if problems:
        raise _refused("the records cannot be cut", problems)
    return files.changes(dry_run=dry_run, admit=admit)


def _split(project: _Project, name: str, text: str, limit: int) -> tuple[Page, ...]:
    """The plan that cuts one record, or a :class:`LookupError` saying why
    there is none."""
    types = needs.types_of(project.manifest)
    decision = needs.directives_of(types, ("decision",))
    number = _number_of(posixpath.basename(name))
    ids = [rf"{re.escape(prefix)}ADR_0*{number}"
           for prefix in needs.prefixes_of(types, ("decision",))]
    record = next((need.id for need in pages.need_blocks(text, decision)
                   if any(re.fullmatch(wanted, need.id) for wanted in ids)), None)
    if record is None:
        raise LookupError(f"{name} holds no need of the record itself, such as "
                          f"{needs.type_of_role(types, 'decision').prefix}ADR_{number:03d}")
    label = re.match(r"ADR-\d+", posixpath.basename(name))
    folder = project.srcdir / pagecheck.RECORDS_DIR / (label.group() if label else "")
    return recordcut.split_record(
        name, text, record=record, directives=decision, limit=limit,
        taken=[path.stem for path in folder.glob("*")],
    )


def _increments(text: str) -> list[tuple]:
    """A record's increments, wherever on the page they stand."""
    return [(row.id, row.text, row.built, row.dropped, row.ruling, row.ruled_out)
            for row in rst_increments(text)]


def _number_of(stem: str) -> int:
    """The number in a record page's name, ``-1`` for a page of no record."""
    found = re.match(r"ADR-(\d+)(?:-|$)", stem)
    return int(found.group(1)) if found else -1


def _chosen(
    project: _Project, names: Sequence[str], limit: int, *, everything: bool
) -> dict[str, _Text]:
    """The records to cut, by page name, in order of number."""
    home = project.srcdir / pagecheck.RECORDS_DIR
    there = {_number_of(path.stem): path for path in sorted(home.glob("ADR-*.rst"))}
    problems = []
    wanted = []
    for name in names:
        found = _RECORD_NAME.match(name.strip())
        path = there.get(int(found.group(1))) if found else None
        if path is None:
            problems.append(f"{name}: no such record page in {project.spelled(home)}")
        else:
            wanted.append(path)
    chosen = {}
    for path in dict.fromkeys(sorted(there.values()) if everything else sorted(wanted)):
        page = _read(path, project.spelled(path))
        long = pages.length(page.text)
        if long > limit:
            chosen[f"{pagecheck.RECORDS_DIR}/{path.stem}"] = page
        elif not everything:
            problems.append(f"{project.spelled(path)} has {long} lines, and {limit} fit on a page "
                            f"({pages.LIMIT_SETTING}): nothing to cut")
    if problems:
        raise _refused("the records cannot be cut", problems)
    return chosen
