"""The docs domain: the architecture docs assessed (ADR-016 D1, D2) and adopted (D7, D8).

Not an FSM, like ``stats`` and ``guidelines``. :func:`assess` reads the docs
at the resolved ``paths.docs`` (joined onto the store root when
``records.docs: store``) and returns their gaps, grouped by check, never one
pass or fail (ruling A):

- ``sections``: each required heading (``docs.assess.sections``) found in no
  doc, compared after whitespace normalisation and case folding, counted once
  across the docs;
- ``areas``: each source area no doc names as a whole word, the areas coming
  from the adapter, from globs or from a declared list (D2);
- ``links``: each relative link whose target file does not exist, by file and
  line. Anchors are stripped and external URLs never fetched;
- ``size``: each page of the docs project over ``docs.pages.max_lines``, the
  longest first (ADR-047 D3);
- ``levels``: a required level with no page, an architecture page on no level
  and a level folder with no index, or one line where the project uses no
  level yet (ADR-047 D3).

The last two judge a page as ``docs.page_size`` and ``docs.page_level`` do at a
landing, through ``core/pagecheck``: a project that has not been split hears of
it here without being stopped.

Deterministic by construction (ruling B): files are read in sorted order, and
the result carries a digest of every input, so two runs over an unchanged tree
print byte-identical output. The assessment is read-only: it writes nothing.

The incremental rule, ``docs.area_documented`` (D6), asks the same
assessment which touched areas no doc names: :func:`owning_area` places a
changed file in its area, and :meth:`Assessment.unnamed` and
:meth:`Assessment.doc_for` answer the rest.

Headings and links are read through ``core/docformat``'s reader for
``docs.format``. A format with no reader makes every check but ``areas``
report "not assessable", never pass; ``areas`` still reads every file's text.

Adoption (D7, D8) is the one part that writes: :func:`plan_adoption` says
what `docs adopt` would do, in place or by copy, and refuses what it must;
:func:`copy_adoption` copies into the docs location and writes the receipt,
never touching the original; :func:`adoption_drift` names every original
file changed, added or removed since. The configuration itself is written by
the CLI, at the project's own level.

The docs project (ADR-018 D4, D5) is the other part that runs anything:
:func:`sync_venv` creates or re-syncs ``<srcdir>/.venv`` with ``uv`` from the
pinned ``requirements.txt`` and records the file's hash there;
:func:`build_docs` runs the environment's own ``sphinx-build`` strictly, HTML
with ``needs_build_json`` forced, and records the result under the state root
for the source tree's digest, which ``docs.builds_strict`` and
``docs.needs_traceable`` read (``core/needs`` holds the record's shape).
``doctor``'s ``docs venv``, ``plantuml`` and ``docs mandate`` rows are
answered here too.

The migration (ADR-018 D14) writes too: :func:`migrate_adr` and
:func:`migrate_prose` convert Markdown into record pages and rST pages
through ``core/mdconvert``, with the pandoc ``pypandoc_binary`` installs in
the docs environment (:func:`pandoc_of`), refusing before anything is
written, and never deleting the Markdown. ``item migrate`` converts item
bodies by the same converter (:func:`item_body_converter`, ruling 20).
"""

from __future__ import annotations

import hashlib
import json
import re
import shlex
import shutil
import subprocess
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, replace
from datetime import date, datetime, timezone
from pathlib import Path, PurePosixPath
from typing import Any
from urllib.parse import unquote

import yaml

from ..adapters import get_adapter
from ..adapters.sphinx import HOMES as SPHINX_HOMES
from ..adapters.sphinx import conf_facts, diagnostics
from ..core import git, mdconvert, pagecheck, pagemoves
from ..core import guidelines as guidelines_reader
from ..core import levels as levels_reader
from ..core import needs as needs_reader
from ..core import pages as pages_reader
from ..core import queue as queue_reader
from ..core.docformat import (
    Link,
    Reader,
    detect_format,
    normalise_heading,
    reader_for,
    rst_directives,
)
from ..core.errors import InvariantError, LockTimeout, StateError, UsageError
from ..core.levels import Level
from ..core.machines import load_item_machine
from ..core.manifest import (
    ADOPT_MODES,
    ASSESS_CHECKS,
    DATA_DIR,
    Manifest,
    glob_matches,
    project_relative,
)
from ..core.numbers import Kind, following, take
from ..core.store import JsonStore
from . import doctheme

#: A link target naming a scheme (``https:``, ``mailto:``) or a network path.
_EXTERNAL = re.compile(r"^(?:[A-Za-z][A-Za-z0-9+.-]*:|//)")


@dataclass(frozen=True)
class Gap:
    check: str
    subject: str
    detail: str = ""

    def render(self) -> str:
        return f"{self.subject}: {self.detail}" if self.detail else self.subject


@dataclass(frozen=True)
class Area:
    """A source area: a directory, spelled from the project root, and its name."""

    name: str
    path: str


#: The checks whose gaps the doctor row names only the first of, and how many:
#: a project that has not been split has one for nearly every page (ADR-047 D3).
_COUNTED_CHECKS = ("size", "levels")
_ROW_NAMES = 3


@dataclass(frozen=True)
class Assessment:
    location: str
    format: str
    present: bool
    documents: int
    checks: tuple[str, ...]
    off: tuple[str, ...]
    areas: tuple[Area, ...]
    gaps: tuple[Gap, ...]
    digest: str

    def by_check(self, check: str) -> list[Gap]:
        return [gap for gap in self.gaps if gap.check == check]

    def to_write(self) -> bool:
        """Whether a gap is left that writing a document closes, which is what
        the onboarding offers are about (ADR-016 D4). A long page or one on no
        level is not written but moved (ADR-047 D3)."""
        return any(gap.check not in _COUNTED_CHECKS for gap in self.gaps)

    def unnamed(self) -> frozenset[str]:
        """The path of each area no doc names."""
        paths = {area.path for area in self.areas}
        return frozenset(
            gap.subject for gap in self.by_check("areas") if gap.subject in paths
        )

    def underivable(self) -> list[Gap]:
        """Each ``areas`` gap that is not an area: an ecosystem whose areas
        cannot be derived."""
        paths = {area.path for area in self.areas}
        return [gap for gap in self.by_check("areas") if gap.subject not in paths]

    def doc_for(self, area: Area) -> str:
        """The doc an unnamed ``area`` could be written in, in this format."""
        reader = reader_for(self.format)
        suffix = reader.suffixes[0] if reader is not None else ".md"
        return f"{self.location}/{area.name}{suffix}"

    def summary(self) -> str:
        counts = ", ".join(f"{c} {len(self.by_check(c))}" for c in self.checks)
        return f"{len(self.gaps)} gap(s): {counts}" if self.checks else "every check is off"

    def row_detail(self) -> str:
        """The gaps on one line, grouped by check: the doctor row's detail.
        Every gap is named, but of ``size`` and ``levels`` the first three,
        with the rest counted."""
        parts = []
        for check in self.checks:
            found = [gap.render() for gap in self.by_check(check)]
            shown = found[:_ROW_NAMES] if check in _COUNTED_CHECKS else found
            rest = len(found) - len(shown)
            if found:
                parts.append(
                    f"{check}: " + ", ".join(shown) + (f" and {rest} more" if rest else "")
                )
        return "; ".join(parts)

    def render(self) -> str:
        where = f"{self.location} ({self.format}, {self.documents} document(s))"
        if not self.present:
            where = f"{self.location} ({self.format}, absent)"
        lines = [f"docs assessment: {where}"]
        for check in ASSESS_CHECKS:
            if check in self.off:
                lines.append(f"{check}: off")
                continue
            found = self.by_check(check)
            lines.append(f"{check}: {len(found)} gap(s)")
            lines.extend(f"  - {gap.render()}" for gap in found)
        lines.append(f"summary: {self.summary()}")
        lines.append(f"digest {self.digest}")
        return "\n".join(lines)

    def to_dict(self) -> dict[str, Any]:
        return {
            "location": self.location,
            "format": self.format,
            "present": self.present,
            "documents": self.documents,
            "checks": {
                check: [
                    {"subject": gap.subject, "detail": gap.detail}
                    for gap in self.by_check(check)
                ]
                for check in self.checks
            },
            "off": list(self.off),
            "areas": [{"name": area.name, "path": area.path} for area in self.areas],
            "gaps": len(self.gaps),
            "summary": self.summary(),
            "digest": self.digest,
        }


def assess(manifest: Manifest) -> Assessment:
    """The assessment of ``manifest``'s architecture docs, as the tree stands."""
    settings = manifest.get("docs.assess")
    checks = tuple(c for c in ASSESS_CHECKS if c in settings["checks"])
    fmt = str(manifest.get("docs.format") or "markdown")
    reader = reader_for(fmt)
    docs_root = manifest.path_for("docs")
    files = _documents(docs_root, reader)
    texts = {
        rel: path.read_bytes().decode("utf-8", errors="replace")
        for rel, path in files
    }
    gaps: list[Gap] = []
    areas: tuple[Area, ...] = ()
    targets: list[tuple[str, bool]] = []
    if "sections" in checks:
        gaps.extend(_sections(settings["sections"], texts, reader, fmt))
    if "areas" in checks:
        areas, area_gaps = _areas(manifest, settings["areas"], _naming_texts(manifest, texts))
        gaps.extend(area_gaps)
    if "links" in checks:
        link_gaps, targets = _links(docs_root, texts, reader, fmt)
        gaps.extend(link_gaps)
    pages = _Pages.read(manifest, docs_root, checks)
    if "size" in checks:
        gaps.extend(_size(pages, reader, fmt))
    if "levels" in checks:
        gaps.extend(_levels(pages, reader, fmt))
    inputs = {
        "settings": settings,
        "checks": checks,
        "format": fmt,
        "documents": [
            [rel, hashlib.sha256(text.encode("utf-8")).hexdigest()]
            for rel, text in texts.items()
        ],
        "areas": [[area.name, area.path] for area in areas],
        "targets": targets,
        "pages": pages.inputs(),
    }
    digest = hashlib.sha256(
        json.dumps(inputs, sort_keys=True, default=str).encode("utf-8")
    ).hexdigest()[:12]
    return Assessment(
        location=spelled_from(manifest.root, docs_root),
        format=fmt,
        present=docs_root.is_dir(),
        documents=len(texts),
        checks=checks,
        off=tuple(c for c in ASSESS_CHECKS if c not in checks),
        areas=areas,
        gaps=tuple(gaps),
        digest=digest,
    )


def spelled_from(root: Path, path: Path) -> str:
    try:
        return path.relative_to(root.resolve()).as_posix()
    except ValueError:
        return str(path)


def _documents(docs_root: Path, reader: Reader | None) -> list[tuple[str, Path]]:
    """The docs, sorted by their path under ``docs_root``.

    A reader's suffixes decide what a doc is; with no reader, every file is
    read for the areas check. Anything under a directory or file whose name
    starts with a dot is held out.
    """
    if not docs_root.is_dir():
        return []
    found = []
    for path in docs_root.rglob("*"):
        rel = path.relative_to(docs_root)
        if not path.is_file() or any(part.startswith(".") for part in rel.parts):
            continue
        if reader is not None and path.suffix.lower() not in reader.suffixes:
            continue
        found.append((rel.as_posix(), path))
    return sorted(found)


#: The subject of a check that has no reader for the format.
_NOT_ASSESSABLE = "not assessable"


def _not_assessable(check: str, fmt: str) -> Gap:
    return Gap(check, _NOT_ASSESSABLE, f"no reader for {fmt}")


def _sections(
    required: Sequence[str], texts: dict[str, str], reader: Reader | None, fmt: str
) -> list[Gap]:
    if reader is None:
        return [_not_assessable("sections", fmt)]
    present = {
        normalise_heading(heading.text)
        for text in texts.values()
        for heading in reader.headings(text)
    }
    return [
        Gap("sections", heading, "found in no doc")
        for heading in required
        if normalise_heading(heading) not in present
    ]


def _links(
    docs_root: Path, texts: dict[str, str], reader: Reader | None, fmt: str
) -> tuple[list[Gap], list[tuple[str, bool]]]:
    """Every relative link whose target does not exist, and what was checked."""
    if reader is None:
        return [_not_assessable("links", fmt)], []
    gaps: list[Gap] = []
    checked: list[tuple[str, bool]] = []
    for rel, text in texts.items():
        for link in reader.links(text):
            target = unquote(link.target.split("#", 1)[0].split("?", 1)[0])
            if not target or target.startswith("/") or _EXTERNAL.match(target):
                continue
            exists = _resolves((docs_root / rel).parent / target, link, reader)
            checked.append((f"{rel}:{link.line}:{target}", exists))
            if not exists:
                gaps.append(
                    Gap("links", f"{rel}:{link.line}", f"{link.target} does not exist")
                )
    return gaps, checked


def _resolves(path: Path, link: Link, reader: Reader) -> bool:
    """Whether a link's target exists. A Sphinx document name carries no
    suffix, so it resolves to the file with any suffix the reader reads."""
    if path.exists():
        return True
    return link.document and any(
        path.with_name(path.name + suffix).is_file() for suffix in reader.suffixes
    )


@dataclass(frozen=True)
class _Pages:
    """What the ``size`` and ``levels`` checks read, once (ADR-047 D3): the
    pages with their text, where each kind lies, and the settings they are held
    to. A check that is off adds nothing."""

    homes: pagecheck.DocsHomes
    texts: Mapping[Path, str]
    limit: int | None
    levels: tuple[Level, ...]
    #: The directives one of whose needs may stand alone at any length.
    alone: frozenset[str]
    #: What a page is spelled from: the project's root, or its docs' store.
    base: Path

    @classmethod
    def read(cls, manifest: Manifest, docs_root: Path, checks: Sequence[str]) -> _Pages:
        size, levels = "size" in checks, "levels" in checks
        homes = pagecheck.homes_of(manifest, docs_root)
        found = {*(homes.pages() if size else ()),
                 *(homes.architecture_pages() if levels else ())}
        return cls(
            homes=homes,
            texts={page: pagecheck.read_page(page) for page in sorted(found)},
            limit=pages_reader.limit_of(manifest) if size else None,
            levels=levels_reader.levels_of(manifest) if levels else (),
            alone=pagecheck.alone_directives(manifest),
            base=needs_reader.docs_store_root(manifest) or manifest.root,
        )

    def spell(self, path: Path) -> str:
        return spelled_from(self.base, path)

    def inputs(self) -> list[Any]:
        """What the digest holds of them."""
        return [
            self.limit,
            [[level.id, level.folder, level.title, level.required] for level in self.levels],
            [[self.spell(page), hashlib.sha256(text.encode("utf-8")).hexdigest()]
             for page, text in self.texts.items()],
        ]


def _size(pages: _Pages, reader: Reader | None, fmt: str) -> list[Gap]:
    """Each page over the limit but those that may have any length, the longest
    first. Named in every project, also where ``docs.page_size`` has not
    started yet (ruling 9): until then a project hears of them only here."""
    if reader is None:
        return [_not_assessable("size", fmt)]
    long = []
    for page, text in pages.texts.items():
        lines = pages_reader.length(text)
        if pages.limit is None or lines <= pages.limit:
            continue
        if pagecheck.any_length(text, page.suffix, pages.alone) is None:
            long.append((-lines, pages.spell(page)))
    return [
        Gap("size", page, f"{-lines} lines, the limit is {pages.limit}")
        for lines, page in sorted(long)
    ]


def _levels(pages: _Pages, reader: Reader | None, fmt: str) -> list[Gap]:
    """What does not fit the project's levels: a required one with no page, a
    page on none, a folder with no index; one gap where none holds a page."""
    if reader is None:
        return [_not_assessable("levels", fmt)]
    homes, levels = pages.homes, pages.levels
    held = pagecheck.levels_held(homes, levels)
    if not held:
        return [Gap(
            "levels", pages.spell(homes.docs),
            "holds no level folder: the documentation template is not in use yet",
        )]

    def folder(level: Level) -> str:
        return f"{pages.spell(homes.docs / level.folder)}/"

    def indexed(level: Level) -> bool:
        index = homes.docs / level.folder / levels_reader.INDEX
        return any(index.with_suffix(suffix).is_file() for suffix in pages_reader.SUFFIXES)

    return [
        *(Gap("levels", folder(level), f"the {level.title} level is required and has no page")
          for level in pagecheck.levels_owed(homes, levels)),
        *(Gap("levels", pages.spell(page), "lies on no level")
          for page in pages.texts if pagecheck.off_level(homes, levels, page)),
        *(Gap("levels", folder(level), "has pages and no index page")
          for level in levels if level.id in held and not indexed(level)),
    ]


def _naming_texts(manifest: Manifest, texts: dict[str, str]) -> dict[str, str]:
    """The text an area may be named in (D2's whole-word rule).

    Every doc's text, unless the docs are a sphinx-needs project: then only
    the title and content of each ``element`` need, since an area is
    documented when an element need names it (ADR-018 D11). "A sphinx-needs
    project" is ``docs.format: sphinx`` with a ``conf.py`` at the docs
    project's source directory that lists ``sphinx_needs``; one whose
    extensions cannot be read is read as before.
    """
    if manifest.get("docs.format") != "sphinx":
        return texts
    srcdir = needs_reader.srcdir_of(manifest)
    if srcdir is None:
        return texts
    extensions = conf_facts(srcdir / "conf.py").extensions
    if extensions is None or "sphinx_needs" not in extensions:
        return texts
    elements = {
        kind.directive for kind in needs_reader.types_of(manifest) if kind.role == "element"
    }
    return {
        rel: "\n".join(
            f"{need.argument}\n{need.content}"
            for need in rst_directives(text)
            if need.name in elements
        )
        for rel, text in texts.items()
    }


def _areas(
    manifest: Manifest, settings: dict[str, Any], texts: dict[str, str]
) -> tuple[tuple[Area, ...], list[Gap]]:
    areas, gaps = _assessed_areas(manifest, settings)
    corpus = "\n".join(texts.values())
    for area in areas:
        if not re.search(rf"(?<!\w){re.escape(area.name)}(?!\w)", corpus):
            gaps.append(Gap("areas", area.path, f"{area.name} is named in no doc"))
    return areas, gaps


def _assessed_areas(
    manifest: Manifest, settings: dict[str, Any]
) -> tuple[tuple[Area, ...], list[Gap]]:
    """The areas the assessment holds the docs to, sorted, the excluded ones
    left out, and a gap where they cannot be derived."""
    found, gaps = _derive_areas(manifest, settings)
    exclude = [project_relative(glob) for glob in settings["exclude"]]
    areas = tuple(
        sorted(
            (
                area
                for area in found
                if not any(glob and glob_matches(area.path, glob) for glob in exclude)
            ),
            key=lambda area: (area.path, area.name),
        )
    )
    return areas, gaps


def _derive_areas(
    manifest: Manifest, settings: dict[str, Any]
) -> tuple[list[Area], list[Gap]]:
    """The areas from ``docs.assess.areas.from``, and a gap where they cannot be."""
    root = manifest.root
    source = settings["from"]
    if source == "declared":
        areas = []
        for entry in settings["declared"]:
            path = project_relative(entry["path"])
            areas.append(Area(str(entry.get("name") or path.rsplit("/", 1)[-1]), path))
        return _unique(areas), []
    if source == "globs":
        directories = {
            path
            for pattern in settings["globs"]
            for path in root.glob(project_relative(pattern))
            if path.is_dir()
        }
        return _unique(_area_of(root, path) for path in sorted(directories)), []
    tracked_names = git.tracked_files(root)
    tracked = None if tracked_names is None else [Path(name) for name in tracked_names]
    areas: list[Area] = []
    gaps: list[Gap] = []
    for ecosystem in manifest.ecosystems:
        answer = get_adapter(ecosystem).source_areas(root, tracked)
        if answer is None:
            gaps.append(
                Gap(
                    "areas",
                    ecosystem,
                    "areas cannot be derived; set docs.assess.areas.from to "
                    "globs or declared",
                )
            )
            continue
        areas.extend(_area_of(root, path) for path in answer)
    return _unique(areas), gaps


def _area_of(root: Path, path: Path) -> Area:
    rel = Path(path).relative_to(root).as_posix()
    return Area(rel.rsplit("/", 1)[-1], rel)


def _unique(areas) -> list[Area]:
    seen: dict[str, Area] = {}
    for area in areas:
        seen.setdefault(area.path, area)
    return list(seen.values())


def owning_area(areas: Sequence[Area], path: str) -> Area | None:
    """The area ``path`` (project-relative) lies in: the most specific one
    when areas nest, ``None`` when it lies in none (ADR-016 D6)."""
    inside = [
        area for area in areas if path == area.path or path.startswith(area.path + "/")
    ]
    return max(inside, key=lambda area: len(area.path), default=None)


def plan_deliverables(assessment: Assessment) -> list[str]:
    """The all-at-once plan for ``assessment``'s gaps (ADR-016 D5, ruling 4).

    First, when the ``sections`` check has gaps, one ``Write the missing
    sections: <list>`` line; then one ``Document <area>`` line per area no
    doc names, in the assessment's order. A gap no document can close, a
    check that is not assessable or areas that cannot be derived, is not
    planned: it is a configuration to fix, not a doc to write. A broken link
    is not planned either; it is an edit to a doc that exists.
    """
    lines: list[str] = []
    missing = [
        gap.subject for gap in assessment.by_check("sections")
        if gap.subject != _NOT_ASSESSABLE
    ]
    if missing:
        lines.append("Write the missing sections: " + ", ".join(missing))
    unnamed = assessment.unnamed()
    lines.extend(
        f"Document {gap.subject}"
        for gap in assessment.by_check("areas")
        if gap.subject in unnamed
    )
    return lines


# -- the starter (ADR-018 D11) ----------------------------------------------------

#: The starter's shipped text: templates read by eye, as the agents and the
#: machines are, with ``{{name}}`` placeholders this module fills.
STARTER_DIR = DATA_DIR / "scaffold" / "sphinx"


#: A new project's docs project: its source directory, a folder only invariant
#: owns, and ``paths.docs`` inside it (ADR-020 D8). The same relative name is
#: used at the repository root and at a store's root. ``init`` writes both keys
#: explicitly, so the load-time default, ``docs/architecture``, does not move.
STARTER_SRCDIR = "invariant-docs"
STARTER_DOCS = f"{STARTER_SRCDIR}/architecture"


def refused_srcdir(docs: str) -> str | None:
    """The content folder the starter's source directory would be for
    ``docs`` (``paths.docs``), or ``None``.

    A documentation repository's content lives in these folders, the sphinx
    adapter's homes below the root (``docs/``, ``doc/``, ``source/`` and their
    ``source/`` subfolders), so a new project's docs project never takes one
    (ADR-020 D8). Refused at ``init`` only, never at load: an existing
    project, invariant among them, keeps its ``docs/``.
    """
    parts = PurePosixPath(project_relative(docs) or docs).parts
    srcdir = PurePosixPath(*parts[:-1]).as_posix() if len(parts) > 1 else ""
    return srcdir if srcdir and srcdir in SPHINX_HOMES else None


class StarterNotWritten(InvariantError):
    """Why `init` writes no starter where the docs would go: never over a
    file that is there, and never with the root as the docs project."""


@dataclass(frozen=True)
class Starter:
    """The docs project `init` writes (D11) and the settings it owes.

    ``files`` are ``(path, text)`` with the path relative to ``srcdir``;
    ``settings`` are the manifest keys that make the project enforced on it
    (D10), relative to ``base``, the root ``records.docs`` names. Beside them
    stands the theme (ADR-047 D5), whose files ``domains/doctheme`` writes and
    keeps: they are named by :meth:`paths` and are no part of ``files``.
    """

    base: Path
    srcdir: Path
    files: tuple[tuple[str, str], ...]
    settings: dict[str, Any]
    #: The guidelines ruleset the starter writes, ``(path relative to base,
    #: text)``, carrying the default set (ADR-032) and the mandate's two
    #: judgement rules (ADR-018 D8, D9); ``None`` where the project has a
    #: ruleset, which is never rewritten.
    ruleset: tuple[str, str] | None = None
    #: Why no ruleset is written, with what to add by hand, or ``None``.
    note: str | None = None
    #: The pattern catalogue copied beside the ruleset (ADR-032 D5),
    #: ``(path relative to base, text)``; ``None`` with no ruleset written.
    catalogue: tuple[str, str] | None = None

    def paths(self) -> list[Path]:
        names = [rel for rel, _text in self.files] + list(doctheme.theme_paths())
        written = [self.srcdir / rel for rel in names]
        for extra in (self.ruleset, self.catalogue):
            if extra is not None:
                written.append(self.base / extra[0])
        return written


#: Where a ``conf.py`` is the repository's own content (ADR-018 D13).
_CONTENT_NOTE = (
    "If it is the repository's own content, its docs project is ADR-018 "
    "D13's (increment 8): point paths.docs at a directory whose parent holds "
    "no conf.py, then run 'invariant init --force'."
)


def _vocabulary_note(manifest: Manifest, facts: Any) -> str:
    """How a hand-built sphinx-needs project is adopted: as it stands, its
    vocabulary described in the three ``docs.needs`` settings, with the
    directives ``conf.py`` declares beyond the configured types.

    None of the three is derived from ``conf.py`` (DEC_ADR_018_B128): which
    role a directive plays, which statuses are a decision's and which links
    a decision owes are the project's judgement.
    """
    if facts.needs_directives is None:
        declared = "; its conf.py builds needs_types at run time, so read it there"
    else:
        known = {kind.directive for kind in needs_reader.types_of(manifest)}
        extra = [d for d in facts.needs_directives if d not in known]
        declared = (
            f"; its conf.py declares {', '.join(extra)} beyond the configured types"
            if extra
            else ""
        )
    return (
        "If it is this project's docs project, it is adopted as it stands: set "
        "docs.format: sphinx, and the project stays migrating, so the docs gates "
        "warn. Its vocabulary is described in the manifest, never derived from "
        f"conf.py: docs.needs.types maps its directives to roles{declared}; "
        "docs.needs.decision_statuses lists its decisions' statuses; "
        "docs.needs.require_links names the links its decisions and bugs owe. "
        "Then 'invariant docs build', and docs.needs_traceable names each need "
        "the three do not hold, by the setting that settles it."
    )


def _existing_project(manifest: Manifest, srcdir: Path, spelled: str) -> str:
    """Why no starter is written over ``srcdir``'s ``conf.py``, and what then:
    a sphinx-needs project there may be this project's docs project, built by
    hand before it adopted invariant (:func:`_vocabulary_note`)."""
    facts = conf_facts(srcdir / "conf.py")
    if facts.extensions is None or "sphinx_needs" not in facts.extensions:
        return (
            f"{spelled}/conf.py exists, so {spelled}/ is a Sphinx project already and "
            f"the docs starter was not written over it. " + _CONTENT_NOTE
        )
    return (
        f"{spelled}/conf.py loads sphinx_needs, so {spelled}/ is a sphinx-needs "
        f"project already and the docs starter was not written over it. "
        + _vocabulary_note(manifest, facts)
        + " "
        + _CONTENT_NOTE
    )


def conf_extensions(conf: Path) -> tuple[str, ...] | None:
    """The extensions ``conf`` loads, ``None`` where they cannot be told: the
    sphinx adapter's one reading of them, for whoever may not ask an adapter
    (``domains/doctheme``, which is handed this)."""
    return conf_facts(conf).extensions


def adoption_note(manifest: Manifest, *, base: Path, docs: str) -> str | None:
    """What `init` says where ``docs`` (``paths.docs``) already exists inside a
    hand-built sphinx-needs project and the configuration being written does
    not read it as one (BUG_128); ``None`` otherwise.

    The project is the nearest ``conf.py`` at or above ``docs`` strictly below
    ``base`` (D3's default rule) that loads ``sphinx_needs``. A configuration
    with ``docs.format: sphinx`` already has its docs gates, which name each
    setting themselves, so it is told nothing here.
    """
    if manifest.get("docs.format") == "sphinx":
        return None
    srcdir = needs_reader.default_srcdir(Path(base), project_relative(docs) or docs)
    if srcdir is None:
        return None
    facts = conf_facts(srcdir / "conf.py")
    if facts.extensions is None or "sphinx_needs" not in facts.extensions:
        return None
    spelled = srcdir.relative_to(Path(base)).as_posix()
    return (
        f"{spelled}/conf.py loads sphinx_needs, so {spelled}/ is a sphinx-needs "
        f"project already, and {docs} is read inside it. "
        + _vocabulary_note(manifest, facts)
        + " "
        + _CONTENT_NOTE
    )


def plan_starter(manifest: Manifest, *, project: str, base: Path, docs: str) -> Starter:
    """The starter for ``docs`` (``paths.docs``, relative to ``base``).

    The source directory is the directory above ``docs`` (D3: the starter's
    ``docs/`` around ``docs/architecture``). ``manifest`` is the
    configuration being written, read for the need types, the levels, the
    assessment's sections and the source areas, a page and an ``element`` need
    each (ADR-047 D4). Nothing is written here. Raises
    :class:`StarterNotWritten` where the source directory would be ``base``
    itself, already holds a ``conf.py``, or holds any page the starter would
    write.
    """
    rel = project_relative(docs)
    parts = PurePosixPath(rel).parts
    if len(parts) < 2:
        raise StarterNotWritten(
            f"paths.docs {docs} has no directory above it but the root, and the "
            f"root is never the docs project (ADR-018 D3), so the docs starter was "
            f"not written. Set paths.docs to <dir>/{rel}, then run 'invariant init "
            f"--force'."
        )
    srcdir = Path(base) / PurePosixPath(*parts[:-1])
    spelled = PurePosixPath(*parts[:-1]).as_posix()
    if (srcdir / "conf.py").exists():
        raise StarterNotWritten(_existing_project(manifest, srcdir, spelled))
    types = needs_reader.types_of(manifest)
    backlog = f"{spelled}/{_BACKLOG}"
    ruleset, parsed, note, catalogue = _starter_ruleset(
        manifest, Path(base), spelled, backlog
    )
    fill = {
        "project": json.dumps(project),
        "title": project,
        "types": _types_literal(types, levels_reader.levels_of(manifest)),
        "item_files": json.dumps([_BACKLOG]),
        "architecture": parts[-1],
        "finished": json.dumps(_finished_statuses(manifest)),
    }
    files = [
        ("conf.py", scaffold_page("conf.py", fill)),
        ("index.rst", scaffold_page("index.rst", fill, f"{project} docs")),
        ("requirements.txt", scaffold_page("requirements.txt", fill)),
        (".gitignore", scaffold_page("gitignore", fill)),
        *(
            (f"{parts[-1]}/{name}", text)
            for name, text in _architecture_pages(manifest, project, types)
        ),
        ("requirements.rst", scaffold_page("requirements.rst", fill)),
        ("decisions/index.rst", scaffold_page("decisions/index.rst", fill)),
        ("ui.rst", scaffold_page("ui.rst", fill)),
        *_generated_pages(
            manifest, types, parsed,
            source=None if ruleset is None else ruleset[0],
            catalogue=None if catalogue is None else catalogue[0],
        ),
        *((name, scaffold_page(name, fill)) for name in _BACKLOG_PAGES),
        (queue_reader.PLAN_PAGE, _starter_plan(manifest)),
    ]
    there = [name for name, _text in files if (srcdir / name).exists()]
    if there:
        raise StarterNotWritten(
            f"{', '.join(f'{spelled}/{name}' for name in there)} already "
            f"exist{'s' if len(there) == 1 else ''}, so the docs starter was not "
            f"written over {'it' if len(there) == 1 else 'them'}. Move "
            f"{'it' if len(there) == 1 else 'them'}, then run 'invariant init --force'."
        )
    settings = {
        "docs": {"format": "sphinx", "needs": {"state": "enforced", "srcdir": spelled}},
        "items": {"backend": "sphinx_needs", "path": backlog},
    }
    if ruleset is not None:
        settings["guidelines"] = {"ruleset": ruleset[0]}
    return Starter(
        base=Path(base),
        srcdir=srcdir,
        files=tuple(files),
        settings=settings,
        ruleset=ruleset,
        note=note,
        catalogue=catalogue,
    )


def _generated_pages(
    manifest: Manifest,
    types: Sequence[needs_reader.NeedType],
    ruleset: Any,
    *,
    source: str | None,
    catalogue: str | None,
) -> list[tuple[str, str]]:
    """The rules, the checklist and the patterns as ``guidelines render``
    writes them: one page each, or an index with a page per section where one
    would pass the page limit (ADR-047 D8)."""
    rule = needs_reader.type_of_role(types, "rule")
    limit = pages_reader.limit_of(manifest)
    generated = (
        *guidelines_reader.rule_pages(
            ruleset, source=source, limit=limit, directive=rule.directive, prefix=rule.prefix
        ),
        *guidelines_reader.checklist_pages(ruleset, "sphinx", source=source, limit=limit),
        *guidelines_reader.pattern_pages(
            None if ruleset is None else ruleset.catalogue, source=catalogue, limit=limit
        ),
    )
    return [(page.path, page.text) for page in generated]


def _finished_statuses(manifest: Manifest) -> list[str]:
    """Every status an idea or a bug is finished in, by the project's machines:
    where it ends, and where its work is delivered and only waits to be closed,
    as a fixed bug's is."""
    machines = [load_item_machine(item_type, manifest) for item_type in needs_reader.ITEM_ROLES]
    return sorted({
        status for machine in machines
        for status in (*machine.terminal, *machine.states_with_role(queue_reader.DELIVERED_ROLE))
    })


def _starter_plan(manifest: Manifest) -> str:
    """The plan page from the empty queue a new project has (ADR-032 D11,
    increment 6), with no session part: the toctree names it before anything
    is queued, and the first queue edit renders it again."""
    configured = manifest.get("paths.queue") or queue_reader.DEFAULT_PATH
    source = PurePosixPath(configured).name if Path(configured).is_absolute() else configured
    return queue_reader.render_page(
        queue_reader.Queue(), source=source, needs=frozenset(), is_item=lambda _ref: False
    )


#: The mandate's two judgement rules (ADR-018 D8, D9), as the starter writes them.
MANDATE_GUIDELINES = ("docs.items-carry-no-design", "docs.decisions-are-declared")

#: The catalogue the starter copies beside its ruleset (ADR-032 D5).
STARTER_CATALOGUE = "patterns.yaml"


def default_source_globs(ecosystems: Sequence[str]) -> tuple[str, ...]:
    """What the default rules apply to (ADR-032 D4): each configured
    ecosystem's adapter's source globs, in order and once each, or ``**``
    where none of them knows a suffix."""
    globs = [glob for ecosystem in ecosystems for glob in get_adapter(ecosystem).source_globs()]
    return tuple(dict.fromkeys(globs)) or ("**",)


def default_test_globs(ecosystems: Sequence[str]) -> tuple[str, ...]:
    """What the plugins block's kit ``tests`` part names (ADR-033 D6,
    DEC_ADR_033_I1): each configured ecosystem's adapter's test globs, in
    order and once each. Empty where none names any: ``**`` would call every
    file a test."""
    globs = [glob for ecosystem in ecosystems for glob in get_adapter(ecosystem).test_globs()]
    return tuple(dict.fromkeys(globs))


def default_catalogue() -> str:
    """The shipped pattern catalogue's text (ADR-032 D5), the one copy the
    starter and ``guidelines adopt`` copy beside a ruleset."""
    return (DATA_DIR / "scaffold" / "guidelines" / STARTER_CATALOGUE).read_text(encoding="utf-8")


#: The ecosystem sets the scaffold ships beside the default set (ADR-041 D7,
#: DEC_ADR_041_I6): one file each, naming the ecosystems it serves.
SETS_DIR = DATA_DIR / "scaffold" / "guidelines" / "sets"


@dataclass(frozen=True)
class EcosystemSet:
    """One shipped ecosystem set, read as data (no pattern: a lookup of text).

    ``sections`` and ``rules`` are its list entries as written, each line
    ending in a newline, for the default set's text to take in place.
    """

    name: str
    ecosystems: tuple[str, ...]
    sections: str
    rules: str
    rule_ids: tuple[str, ...]


def ecosystem_sets(ecosystems: Sequence[str]) -> tuple[EcosystemSet, ...]:
    """The shipped sets serving any of ``ecosystems``, by file name."""
    wanted = set(ecosystems)
    found = []
    for path in sorted(SETS_DIR.glob("*.yaml")):
        text = path.read_text(encoding="utf-8")
        data = yaml.safe_load(text)
        served = tuple(data["ecosystems"])
        if not wanted & set(served):
            continue
        head, rules = text.split("\nrules:\n", 1)
        sections = head.split("\nsections:\n", 1)[1] + "\n"
        found.append(EcosystemSet(
            name=path.stem, ecosystems=served, sections=sections, rules=rules,
            rule_ids=tuple(str(rule["id"]) for rule in data["rules"]),
        ))
    return tuple(found)


def ecosystem_set_rules(ecosystems: Sequence[str]) -> tuple[str, ...]:
    """The rule ids of every shipped set serving any of ``ecosystems``: the
    rules a project declaring them is offered, and not judged without a
    ruleset (ADR-041 D7)."""
    return tuple(rule for found in ecosystem_sets(ecosystems) for rule in found.rule_ids)


def default_ruleset(manifest: Manifest, backlog: str) -> str:
    """The default set's text (ADR-032 D8): the shipped template filled with
    the configured ecosystems' source globs, their test globs (the plugins
    block's kit, ADR-033 D6), the backlog's path, a page or every page of a
    folder (ADR-047 D7), and the sections and rules of each ecosystem set they
    bring (ADR-041 D7, :func:`ecosystem_sets`), its ``origin`` digests not yet
    stamped.

    The one fill: the starter writes from it, and it is the text the
    defaults merge is handed (``domains/guidelines``' ``merge_defaults``,
    DEC_ADR_032_I1B).
    """
    sources = "\n".join(
        f"      - {json.dumps(glob)}" for glob in default_source_globs(manifest.ecosystems)
    )
    tests = json.dumps(list(default_test_globs(manifest.ecosystems)))
    sets = ecosystem_sets(manifest.ecosystems)
    place = PurePosixPath(backlog)
    items = backlog if place.suffix else f"{place}/**"
    return scaffold_page(
        "../guidelines/ruleset.yaml",
        {"items": f"      - {items}", "sources": sources, "tests": tests,
         "set_sections": "".join(found.sections for found in sets),
         "set_rules": "".join(found.rules for found in sets)},
    )


def _mandate_rules(text: str) -> str:
    """The mandate's two rules as the template writes them, for adding by
    hand to a ruleset the project keeps: no ``origin``, which only a
    version-2 ruleset reads and only a copy the engine made carries."""
    body = text.split("\nrules:\n", 1)[1]
    chunks = re.split(r"(?m)^(?=  - id: )", body)
    kept = [
        chunk for chunk in chunks
        if any(chunk.startswith(f"  - id: {rule_id}\n") for rule_id in MANDATE_GUIDELINES)
    ]
    return "".join(
        line
        for chunk in kept
        for line in chunk.splitlines(keepends=True)
        if not line.lstrip().startswith("origin:")
    )


def _starter_ruleset(
    manifest: Manifest, base: Path, srcdir: str, backlog: str
) -> tuple[tuple[str, str] | None, Any, str | None, tuple[str, str] | None]:
    """The ruleset the starter writes, its parse, a note where it writes
    none, and the catalogue copied beside it.

    Written inside the docs project it starts, ``<srcdir>/guidelines/
    ruleset.yaml`` (ADR-020 D10; ``docs/guidelines/ruleset.yaml``, ADR-012
    D3's path, where the docs project is ``docs/``), where the project
    configures no ruleset and nothing is there; the starter's settings name
    it as ``guidelines.ruleset``, so every reader reads that key. A
    configured ruleset is the project's and is never rewritten: unless it
    holds both rules already, the note gives them to add by hand. In a store
    project the place is the store's (``base``), where ``records.docs``
    resolves, and the starter's caller keeps the guidelines records there
    too (ADR-014 D9, increment 4c-2; ADR-020 D10).
    """
    text = default_ruleset(manifest, backlog)
    configured = manifest.get("guidelines.ruleset")
    by_hand = (
        "\n  add the docs mandate's two judgement rules to it by hand (ADR-018 "
        "D8, D9), with a `docs` section:\n"
        + "\n".join(f"    {line}" for line in _mandate_rules(text).splitlines())
    )
    if configured is not None:
        path = manifest.root / str(configured)
        held = path.read_text(encoding="utf-8") if path.is_file() else ""
        if all(rule_id in held for rule_id in MANDATE_GUIDELINES):
            return None, None, None, None
        note = f"The guidelines ruleset {configured} is the project's own" + by_hand
        return None, None, note, None
    location = guidelines_reader.ruleset_location(srcdir)
    if (base / location).exists():
        return None, None, (
            f"{location} exists and guidelines.ruleset is not set, so no "
            f"ruleset was written; set guidelines.ruleset to it" + by_hand
        ), None
    # The adopt writer's text (ADR-032 D8, ``DOCSD --> GDOM``), imported at
    # call time: at load this domain imports no other but the theme it writes.
    from .guidelines import fresh_defaults

    fresh = fresh_defaults(text, default_catalogue(), location=location)
    catalogue = (
        None if fresh.catalogue_rel is None
        else (fresh.catalogue_rel, str(fresh.catalogue_text))
    )
    return (location, fresh.text), fresh.parsed, None, catalogue


def write_starter(starter: Starter) -> list[Path]:
    """Write the starter's files and the theme beside them; the paths written."""
    entries = [(starter.srcdir / rel, text) for rel, text in starter.files]
    for extra in (starter.ruleset, starter.catalogue):
        if extra is not None:
            entries.append((starter.base / extra[0], extra[1]))
    for path, text in entries:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    doctheme.write_theme(starter.srcdir)
    return starter.paths()


#: The items store's folder in the source directory (``items.path``), and the
#: two pages a new project has there: what is open, and what is finished. The
#: second is also why the first may list the folder's pages by a pattern before
#: any item is filed: a strict build refuses a pattern that matches nothing.
_BACKLOG = PurePosixPath(needs_reader.ITEMS_PAGE).with_suffix("").as_posix()
_BACKLOG_PAGES = (f"{_BACKLOG}/index.rst", f"{_BACKLOG}/finished.rst")


def _shipped(name: str) -> str:
    return (STARTER_DIR / name).read_text(encoding="utf-8")


def fill_pattern(text: str, fill: Mapping[str, str], heading: str | None = None) -> str:
    values = dict(fill)
    if heading is not None:
        values["heading"] = f"{heading}\n{'=' * len(heading)}"
    for key, value in values.items():
        text = text.replace("{{" + key + "}}", value)
    return text


def scaffold_page(name: str, fill: Mapping[str, str], heading: str | None = None) -> str:
    """A shipped page, filled. The template of a Python page is Python itself:
    it holds each placeholder as a string, and the value, a literal, takes the
    string's place."""
    text = _shipped(name)
    if name.endswith(".py"):
        text = re.sub(r'"(\{\{\w+\}\})"', r"\1", text)
    return fill_pattern(text, fill, heading)


def level_pattern(level: Level) -> str:
    """The pattern a page of ``level`` is written from (ADR-047 D4), its
    ``{{heading}}``, ``{{directive}}``, ``{{id}}``, ``{{title}}`` and
    ``{{question}}`` still to be filled: the template's own for one of the
    eight levels, and a plain page for a level the project invented."""
    known = levels_reader.by_id(levels_reader.DEFAULT_LEVELS, level.id)
    return _shipped(f"levels/{'page' if known is None else known.id}.rst")


def index_pattern() -> str:
    """The pattern of the page that leads into a level's folder or a group in
    it, its ``{{heading}}``, ``{{question}}`` and ``{{entries}}``, the lines of
    its toctree, still to be filled."""
    return _shipped("levels/index.rst")


def level_type(level: Level, types: Sequence[needs_reader.NeedType]) -> needs_reader.NeedType:
    """The need type a page of ``level`` is written as: the level's own where
    the project declares it, else its first element type (ADR-047 D1)."""
    own = next((kind for kind in types if kind.directive == level.type), None)
    return own or needs_reader.type_of_role(types, "element")


def _types_literal(types: Sequence[needs_reader.NeedType], levels: Sequence[Level]) -> str:
    """``needs_types`` as Python, one type per line, drawn as its level is."""
    lines = ["["]
    for kind in types:
        look = doctheme.need_look(kind, levels)
        entry = {
            "directive": kind.directive,
            "title": look.title,
            "prefix": kind.prefix,
            "color": look.colour,
            "style": look.shape,
        }
        lines.append(f"    {json.dumps(entry)},")
    lines.append("]")
    return "\n".join(lines)


def _architecture_pages(
    manifest: Manifest, project: str, types: Sequence[needs_reader.NeedType]
) -> list[tuple[str, str]]:
    """The architecture pages a new project starts with, each by its path under
    ``paths.docs`` (ADR-047 D4): the way in, the system's page, and for the
    source areas found the components' index with a page each.

    A level is there only with a page on it, so the others are not. Where no
    area was found, or the project has no level of components, the system's
    page keeps the section on their responsibilities.
    """
    levels = levels_reader.levels_of(manifest)
    areas, _gaps = _assessed_areas(manifest, manifest.get("docs.assess")["areas"])
    home = levels_reader.by_id(levels, "system") or next(
        (level for level in levels if level.required), levels[0]
    )
    component = levels_reader.by_id(levels, "component")
    parts = component if areas and component not in (None, home) else None
    element = (
        needs_reader.type_of_role(types, "element") if component is None
        else level_type(component, types)
    )
    ids = _element_ids(areas, element.prefix)
    pages = [
        ("index.rst", way_in_page(project, [home] if parts is None else [home, parts])),
        (f"{home.folder}/index.rst", _system_page(
            manifest, project, home, types, component,
            diagram=_diagram(project, home, zip(ids, areas), component),
            responsibilities=(
                "" if parts else _responsibilities(zip(ids, areas), element, component)
            ),
            taken=ids,
        )),
    ]
    if parts is not None:
        names = _page_names(areas)
        pages.append((f"{parts.folder}/index.rst", scaffold_page(
            "architecture/components/index.rst",
            {"question": parts.question, "directive": element.directive,
             "entries": "\n".join(f"   {name}" for name in names)},
            parts.title,
        )))
        pages += [
            (f"{parts.folder}/{name}.rst", _area_page(area, parts, element, need))
            for name, need, area in zip(names, ids, areas)
        ]
    return pages


def _level_row(level: Level) -> str:
    return f"   * - {level.title}\n     - ``{level.folder}/``\n     - {level.question}".rstrip()


def with_level_rows(text: str, levels: Sequence[Level], there: Sequence[Level]) -> str:
    """The way in with a row for each level that has pages now and had none:
    before the row of the first level after it, else at the table's end. A
    page a project wrote anew, with no such table, is returned as it is."""
    for level in there:
        at = {
            other.id: text.find(f"\n   * - {other.title}\n     - ``{other.folder}/``")
            for other in levels
        }
        if at[level.id] >= 0 or all(found < 0 for found in at.values()):
            continue
        order = [other.id for other in levels]
        later = [at[other] for other in order[order.index(level.id) + 1:] if at[other] >= 0]
        if later:
            text = f"{text[:min(later)]}\n{_level_row(level)}{text[min(later):]}"
            continue
        last = max(at.values())
        end = text.find("\n\n", last)
        end = len(text) if end < 0 else end
        text = f"{text[:end]}\n{_level_row(level)}{text[end:]}"
    return text


def way_in_page(project: str, there: Sequence[Level]) -> str:
    """The page that leads into the architecture: each level that has pages,
    with its question and its index. One without any is left out (ruling 2)."""
    rows = [_level_row(level) for level in there]
    entries = [f"   {level.folder}/index" for level in there]
    return scaffold_page(
        "architecture/index.rst",
        {"title": project, "levels": "\n".join(rows), "entries": "\n".join(entries)},
        f"{project} architecture",
    )


def _system_page(
    manifest: Manifest,
    project: str,
    home: Level,
    types: Sequence[needs_reader.NeedType],
    component: Level | None,
    *,
    diagram: str,
    responsibilities: str,
    taken: Sequence[str],
) -> str:
    kind = level_type(home, types)
    need = kind.prefix + needs_reader.id_stem(project)
    (own,) = _numbered("_", [f"{need}_SYSTEM" if need in taken else need], taken)
    command = (
        "" if component in (None, home)
        else f'; ``invariant docs page new {component.id} "<name>"`` writes it'
    )
    fill = {
        "question": home.question,
        "directive": kind.directive,
        "id": own,
        "diagram": diagram,
        "responsibilities": responsibilities,
        "page_command": command,
        "sections": _extra_sections(manifest.get("docs.assess.sections")),
        "title": project,
    }
    return scaffold_page("architecture/system/index.rst", fill, home.title)


def _area_page(
    area: Area, level: Level, kind: needs_reader.NeedType, need: str
) -> str:
    """The page of one source area: its level's pattern, which names the area."""
    page = fill_pattern(
        level_pattern(level),
        {"question": level.question, "directive": kind.directive, "id": need, "title": area.name},
        area.name,
    )
    option = f"   :id: {need}\n"
    return page.replace(option, f"{option}\n   The ``{area.path}`` source area.\n", 1)


def _page_names(areas: Sequence[Area]) -> list[str]:
    """One file name per area, from its name as a new page gets one from its
    title; from its path where two names would give one page, or the folder's
    index; numbered where two paths would."""
    stems = [pagemoves.slug(area.name) for area in areas]
    return _numbered("-", (
        stem if stem not in ("", levels_reader.INDEX) and stems.count(stem) == 1
        else pagemoves.slug(area.path) or "area"
        for stem, area in zip(stems, areas)
    ), taken=(levels_reader.INDEX,))


def _element_ids(areas: Sequence[Area], prefix: str) -> list[str]:
    """One need id per area, from its name; from its path where two names
    would give one id, numbered where two paths would."""
    stems = [needs_reader.id_stem(area.name) for area in areas]
    return _numbered("_", (
        prefix + (stem if stems.count(stem) == 1 else needs_reader.id_stem(area.path))
        for stem, area in zip(stems, areas)
    ))


def _numbered(join: str, wanted: Iterable[str], taken: Sequence[str] = ()) -> list[str]:
    """``wanted``, each name once: one that is there or ``taken`` already gets
    the first number that makes it its own."""
    names: list[str] = []
    for name in wanted:
        own, number = name, 1
        while own in (*names, *taken):
            number += 1
            own = f"{name}{join}{number}"
        names.append(own)
    return names


def _diagram(
    project: str, home: Level, needs: Iterable[tuple[str, Area]], component: Level | None
) -> str:
    """The first drawing of the layers: a box per area, or one for the whole
    project, in its level's class, which the theme colours."""

    def box(need: str, text: str, level: Level | None) -> str:
        label = text.replace('"', "#quot;")
        return f'       {need}["{label}"]' + ("" if level is None else f":::{level.id}")

    boxes = [box(need, area.name, component) for need, area in needs]
    return "\n".join(boxes or [box("PROJECT", project, home)])


def _responsibilities(
    needs: Iterable[tuple[str, Area]], element: needs_reader.NeedType, component: Level | None
) -> str:
    """The section on the components' responsibilities where they have no
    pages: an element need per area, or how each gets its place later."""
    blocks = [
        f".. {element.directive}:: {area.name}\n"
        f"   :id: {need}\n"
        f"\n"
        f"   The ``{area.path}`` source area. Say what it owns, what it never\n"
        f"   does, and which elements it uses."
        for need, area in needs
    ]
    later = (
        "Add an element\nneed for each component as it appears." if component is None
        else "Each component\ngets a page of its own as it appears."
    )
    text = "\n\n".join(blocks) or (
        f"No source area was found when this page was written. {later}"
    )
    title = "Component responsibilities"
    return f"\n{title}\n{'-' * len(title)}\n\n{text}\n"


#: The sections the starter's pages already hold, as the assessment compares
#: them.
_TEMPLATE_SECTIONS = ("layers", "component responsibilities", "compliance checklist")


def _extra_sections(required: Sequence[str]) -> str:
    """A section for each heading ``docs.assess.sections`` requires beyond
    the template's three, so the starter has no gap on its own."""
    extra = [h for h in required if normalise_heading(h) not in _TEMPLATE_SECTIONS]
    return "".join(
        f"\n{heading}\n{'-' * len(heading)}\n\nWrite this section.\n" for heading in extra
    )


# -- a decision record (ADR-018 D7) -------------------------------------------

#: A record page's file name: ``ADR-<n>`` then a slug, or nothing.
_RECORD_FILE = re.compile(r"^ADR-(\d+)(?:-.*)?\.rst$")
#: How long a record page's slug may be.
_SLUG_MAX = 60


@dataclass(frozen=True)
class DecisionPage:
    """What ``docs decision new`` writes (or would): the record page, its
    need, and the index whose toctree lists it (``None`` when that toctree
    globs, and lists it already)."""

    path: Path
    rel: str
    need_id: str
    number: int
    status: str
    index: Path | None
    text: str


def new_decision(
    manifest: Manifest,
    title: str,
    *,
    today: date | None = None,
    dry_run: bool = False,
) -> DecisionPage:
    """Mint the next decision record page under ``<srcdir>/decisions/`` (D7).

    The number comes from the counter every worktree shares (ADR-046 D11),
    past every record page already there, read by the rST reader so a page
    written since the last build counts: the highest ``ADR-<n>`` file name or
    ``<prefix>ADR_<n>`` need id of a decision type. ``dry_run`` says it and
    takes none. The record is a need of the ``decision`` role's first type,
    in ``docs.needs.decision_statuses``' first status, and the page is
    appended to ``decisions/index.rst``'s toctree. Refused, writing nothing,
    for a title that is not one line, no docs project, or no index page.
    """
    if not isinstance(title, str) or not title.strip() or "\n" in title or "\r" in title:
        raise UsageError(
            f"a decision record's title is one line of text, got {title!r}"
        )
    title = title.strip()
    srcdir = docs_project(manifest)
    decisions = srcdir / "decisions"
    index = decisions / "index.rst"
    spelled = spelled_from(manifest.root, srcdir)
    _require_index(index, spelled)
    types = needs_reader.types_of(manifest)
    kind = needs_reader.type_of_role(types, "decision")
    prefixes = needs_reader.prefixes_of(types, ("decision",))
    counted = Kind(
        name=f"{kind.prefix}ADR",
        record="docs",
        own=_next_record(decisions, prefixes) - 1,
        paths=(decisions,),
        spent=lambda copy: _spent_records(copy, prefixes),
    )
    number = (following if dry_run else take)(manifest, counted)
    need_id = counted.id(number)
    status = str((manifest.get("docs.needs.decision_statuses") or ["proposed"])[0])
    stem = _record_stem(number, title)
    path = decisions / f"{stem}.rst"
    text = _record_page(
        number, title, kind.directive, need_id, status,
        today or datetime.now().astimezone().date(),
    )
    listed = _listed(index.read_text(encoding="utf-8"), stem)
    if not dry_run:
        path.write_text(text, encoding="utf-8")
        if listed is not None:
            index.write_text(listed, encoding="utf-8")
    return DecisionPage(
        path=path,
        rel=spelled_from(manifest.root, path),
        need_id=need_id,
        number=number,
        status=status,
        index=index if listed is not None else None,
        text=text,
    )


def _record_stem(number: int, title: str) -> str:
    """A record page's file name without its suffix: ``ADR-<nnn>-<slug>``."""
    slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:_SLUG_MAX].strip("-")
    return f"ADR-{number:03d}" + (f"-{slug}" if slug else "")


def _next_record(decisions: Path, prefixes: Sequence[str]) -> int:
    """One past the highest record number any page under ``decisions`` spends."""
    return max(_spent_records(decisions, prefixes) | {0}) + 1


def _spent_records(decisions: Path, prefixes: Sequence[str]) -> set[int]:
    """Every record number a page under ``decisions`` spends, by its file
    name or by a decision type's ``<prefix>ADR_<n>`` need id."""
    numbers: set[int] = set()
    ids = re.compile(
        r"^(?:" + "|".join(re.escape(p) for p in prefixes) + r")ADR_(\d+)$"
    ) if prefixes else None
    for page in sorted(decisions.rglob("*.rst")):
        named = _RECORD_FILE.match(page.name)
        if named:
            numbers.add(int(named.group(1)))
        if ids is None:
            continue
        try:
            text = page.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        for directive in rst_directives(text):
            found = ids.match(directive.options.get("id", "").strip())
            if found:
                numbers.add(int(found.group(1)))
    return numbers


def _require_index(index: Path, spelled: str) -> None:
    if not index.is_file():
        raise UsageError(
            f"no {spelled}/decisions/index.rst: the record pages are listed in its "
            f"toctree. Create it, with a title, and list decisions/index in the "
            f"root toctree; then run this again."
        )


def _record_page(
    number: int, title: str, directive: str, need_id: str, status: str, day: date
) -> str:
    heading = f"ADR-{number:03d} — {title}"
    return (
        f".. _adr-{number:03d}:\n"
        f"\n"
        f"{heading}\n"
        f"{'=' * len(heading)}\n"
        f"\n"
        f".. {directive}:: {title}\n"
        f"   :id: {need_id}\n"
        f"   :status: {status}\n"
        f"\n"
        f"   {status.capitalize()} on {day.isoformat()}. Write the context, then the\n"
        f"   rulings in the user's words, each under its own label\n"
        f"   (``.. _adr-{number:03d}-ruling-1:``). Each decision is its own\n"
        f"   ``{directive}`` need, ``{need_id}_D1`` onward, ``part_of`` this\n"
        f"   record and linked to the elements it shapes.\n"
    )


def _listed(index: str, entry: str) -> str | None:
    """``index`` with ``entry`` appended to its last toctree, or a toctree
    added; ``None`` when a toctree globs, which lists the page already."""
    lines = index.splitlines()
    starts = [n for n, line in enumerate(lines) if line.strip() == ".. toctree::"]
    if not starts:
        tail = "" if index.endswith("\n") or not index else "\n"
        return f"{index}{tail}\n.. toctree::\n   :maxdepth: 1\n\n   {entry}\n"
    for start in starts:
        indent = len(lines[start]) - len(lines[start].lstrip())
        for line in lines[start + 1:]:
            if line.strip() and len(line) - len(line.lstrip()) <= indent:
                break
            if line.strip() == ":glob:":
                return None
    start = starts[-1]
    indent = len(lines[start]) - len(lines[start].lstrip())
    last, inner = start, None
    for n in range(start + 1, len(lines)):
        line = lines[n]
        if line.strip() and len(line) - len(line.lstrip()) <= indent:
            break
        if line.strip():
            last = n
            if inner is None:
                inner = len(line) - len(line.lstrip())
    pad = " " * (inner if inner is not None else indent + 3)
    added = [f"{pad}{entry}"]
    if last == start or lines[last].strip().startswith(":"):
        added.insert(0, "")
    lines[last + 1:last + 1] = added
    return "\n".join(lines) + "\n"


# -- migration: Markdown to the docs project (ADR-018 D14) ------------------------

#: The converter's pin, the line a docs environment's requirements.txt gains
#: for the migration: pandoc in the environment, never in the engine (D14).
PANDOC_PIN = "pypandoc_binary==1.17"
#: Where ``pypandoc_binary`` puts its pandoc, under the environment.
_PANDOC_GLOBS = (
    "lib/python*/site-packages/pypandoc/files/pandoc",
    "Lib/site-packages/pypandoc/files/pandoc.exe",
)


def pandoc_of(srcdir: Path) -> Path:
    """The pandoc ``pypandoc_binary`` installed in ``<srcdir>/.venv``.

    The environment must be in sync with ``requirements.txt``, as for a
    build; with no pandoc in it, the refusal names the pin to add.
    """
    env = venv_state(srcdir)
    if not env.in_sync:
        raise UsageError(f"the migration runs the docs environment's pandoc: {env.describe()}")
    for pattern in _PANDOC_GLOBS:
        found = sorted(env.venv.glob(pattern))
        if found:
            return found[0]
    raise UsageError(
        f"no pandoc in {env.venv}: the migration converts with the pandoc "
        f"pypandoc_binary installs. Add the line '{PANDOC_PIN}' to "
        f"{srcdir / REQUIREMENTS}, run 'invariant docs venv', then run this again."
    )


def pandoc_call(binary: Path) -> mdconvert.Pandoc:
    """``pandoc(args, text)``: the binary run on ``text``, its output, or a
    refusal naming the exit status and what pandoc said. A seam: the suite
    replaces it."""

    def call(args: Sequence[str], text: str) -> str:
        done = subprocess.run(
            [str(binary), *args],
            input=text,
            capture_output=True,
            text=True,
            check=False,
        )
        if done.returncode != 0:
            said = (done.stderr or done.stdout or "").strip()
            raise UsageError(f"pandoc {' '.join(args)} failed (exit {done.returncode}): {said}")
        return done.stdout

    return call


@dataclass(frozen=True)
class MigratedPage:
    """One page ``docs migrate`` wrote (or would): its Markdown source, the
    page, the needs it holds, each construct left unconverted, the notes,
    the index whose toctree lists it, and whether its element needs are owed
    (a page under ``paths.docs``: the converter never invents one, D14)."""

    source: str
    path: Path
    rel: str
    text: str
    needs: tuple[str, ...]
    unconverted: tuple[str, ...]
    notes: tuple[str, ...]
    index: Path | None
    element_owed: bool


def _sources(files: Sequence[Path]) -> list[Path]:
    sources = []
    for file in files:
        path = Path(file).resolve()
        if not path.is_file():
            raise UsageError(f"{file}: no such file; nothing was written")
        sources.append(path)
    return sources


def _under(path: Path, root: Path) -> bool:
    try:
        path.relative_to(root)
    except ValueError:
        return False
    return True


def _linker(
    base: Path,
    srcdir: Path,
    prefix: str,
    batch: Mapping[Path, str],
    items: Mapping[Path, str] | None = None,
) -> mdconvert.Link:
    """How a link written in the directory ``base`` is converted (D14):
    another record becomes its record need, an item's own file (``items``,
    by path) its item need (ruling 20), a page of the docs project
    (converted in this batch, or there already) a document reference; an
    external URL stays. Anything else is not converted: an in-page anchor (a
    Markdown heading's anchor has no Sphinx label), a file that is no page, a
    page outside the docs project or not written yet."""
    items = items or {}

    def link(url: str) -> mdconvert.Target:
        if not url or _EXTERNAL.match(url):
            return mdconvert.Target()
        path, _, anchor = url.partition("#")
        if not path:
            return mdconvert.Target(
                problem=f"an in-page anchor ({url}): a Markdown heading's anchor has "
                "no Sphinx label; write a :ref: to a label"
            )
        target = (base / unquote(path)).resolve()
        note = f"the anchor #{anchor} of {path} was dropped" if anchor else None
        record = re.match(r"^ADR-0*(\d+)\b", target.name)
        if record and target.suffix in (".md", ".rst"):
            return mdconvert.Target("need", f"{prefix}ADR_{int(record.group(1)):03d}", note=note)
        if target in items:
            return mdconvert.Target("need", items[target], note=note)
        if target in batch:
            return mdconvert.Target("doc", batch[target], note=note)
        page = target.with_suffix(".rst").is_file() or target.is_file()
        if target.suffix in (".md", ".rst") and _under(target, srcdir) and page:
            docname = target.relative_to(srcdir).with_suffix("").as_posix()
            return mdconvert.Target("doc", f"/{docname}", note=note)
        return mdconvert.Target(
            problem=f"a link to {path}, which is not a page of the docs project"
        )

    return link


def migrate_adr(
    manifest: Manifest,
    files: Sequence[Path],
    *,
    dry_run: bool = False,
    pandoc: mdconvert.Pandoc | None = None,
    reader: str = mdconvert.READER,
) -> list[MigratedPage]:
    """Convert Markdown ADRs into record pages under ``<srcdir>/decisions/`` (D7, D14).

    Each keeps its number: the page is ``ADR-<nnn>-<slug>.rst``, the record
    the ``decision`` role's first type, and every ``D<k>`` heading a need
    ``part_of`` it. A number any page there spends already, or one two files
    of the batch carry, is refused; so is a record ``core/mdconvert``
    refuses. Every file is converted before anything is written, so a
    refusal writes nothing. The pages are listed in ``decisions/index.rst``
    in number order. The Markdown is never deleted: the session does that.
    """
    srcdir = docs_project(manifest)
    decisions = srcdir / "decisions"
    index = decisions / "index.rst"
    root = Path(manifest.root).resolve()
    _require_index(index, spelled_from(manifest.root, srcdir))
    sources = _sources(files)
    types = needs_reader.types_of(manifest)
    kind = needs_reader.type_of_role(types, "decision")
    statuses = tuple(
        manifest.get("docs.needs.decision_statuses") or needs_reader.DEFAULT_DECISION_STATUSES
    )
    spent = _spent_records(decisions, needs_reader.prefixes_of(types, ("decision",)))
    call = pandoc or pandoc_call(pandoc_of(srcdir))
    converted: list[tuple[Path, mdconvert.Converted]] = []
    for source in sources:
        named = re.match(r"^ADR-0*(\d+)", source.name)
        converted.append(
            (
                source,
                mdconvert.convert_adr(
                    source.read_text(encoding="utf-8"),
                    number=int(named.group(1)) if named else None,
                    directive=kind.directive,
                    prefix=kind.prefix,
                    statuses=statuses,
                    pandoc=call,
                    link=_linker(source.parent, srcdir, kind.prefix, {}),
                    reader=reader,
                ),
            )
        )
    seen: dict[int, Path] = {}
    for source, done in converted:
        if done.number in spent:
            raise UsageError(
                f"ADR-{done.number:03d} ({spelled_from(root, source)}): the number is spent "
                f"already under {spelled_from(root, decisions)}; a record is never renumbered "
                "or written over. Nothing was written."
            )
        if done.number in seen:
            raise UsageError(
                f"ADR-{done.number:03d} is in the batch twice ({spelled_from(root, seen[done.number])} "
                f"and {spelled_from(root, source)}). Nothing was written."
            )
        seen[done.number] = source
    pages = []
    listing = index.read_text(encoding="utf-8")
    listed_any = False
    for source, done in sorted(converted, key=lambda pair: pair[1].number):
        stem = _record_stem(done.number, done.title)
        path = decisions / f"{stem}.rst"
        listed = _listed(listing, stem)
        if listed is not None:
            listing, listed_any = listed, True
        pages.append(
            MigratedPage(
                source=spelled_from(root, source),
                path=path,
                rel=spelled_from(root, path),
                text=done.text,
                needs=done.needs,
                unconverted=done.unconverted,
                notes=done.notes,
                index=index if listed is not None else None,
                element_owed=False,
            )
        )
    if not dry_run:
        for page in pages:
            page.path.write_text(page.text, encoding="utf-8")
        if listed_any:
            index.write_text(listing, encoding="utf-8")
    return pages


def _nearest_index(page: Path, srcdir: Path) -> Path | None:
    """The ``index.rst`` at or above ``page``'s directory, inside the docs project."""
    directory = page.parent
    while True:
        candidate = directory / "index.rst"
        if candidate.is_file() and candidate != page:
            return candidate
        if directory == srcdir or directory == directory.parent:
            return None
        directory = directory.parent


def migrate_prose(
    manifest: Manifest,
    files: Sequence[Path],
    *,
    into: Path | None = None,
    dry_run: bool = False,
    pandoc: mdconvert.Pandoc | None = None,
    reader: str = mdconvert.READER,
) -> list[MigratedPage]:
    """Convert Markdown pages to rST pages of the docs project (D14).

    Each page is written beside its source with the suffix ``.rst``, or
    under ``into`` by its name, and must lie in the docs project; an
    existing page is never written over. Links between the pages of the
    batch become document references. Each page is listed in the toctree of
    the nearest ``index.rst`` at or above it; with none, a note says to list
    it. Element needs are not invented: a page under ``paths.docs`` owes
    them, written as a deliverable (D14).
    """
    srcdir = docs_project(manifest)
    root = Path(manifest.root).resolve()
    sources = _sources(files)
    target_dir = Path(into).resolve() if into is not None else None
    plan: dict[Path, Path] = {}
    for source in sources:
        out = (target_dir / f"{source.stem}.rst") if target_dir else source.with_suffix(".rst")
        if not _under(out, srcdir):
            raise UsageError(
                f"{spelled_from(root, out)} would lie outside the docs project "
                f"({spelled_from(root, srcdir)}); name a directory in it with --into. "
                "Nothing was written."
            )
        if out in plan.values():
            raise UsageError(
                f"{spelled_from(root, out)} would be written twice, from two sources in "
                "the batch; convert them apart. Nothing was written."
            )
        if out.exists():
            raise UsageError(
                f"{spelled_from(root, out)} exists; a page is never written over. "
                "Nothing was written."
            )
        plan[source] = out
    batch = {
        source: "/" + out.relative_to(srcdir).with_suffix("").as_posix()
        for source, out in plan.items()
    }
    call = pandoc or pandoc_call(pandoc_of(srcdir))
    prefix = needs_reader.type_of_role(needs_reader.types_of(manifest), "decision").prefix
    try:
        architecture = manifest.path_for("docs")
    except InvariantError:
        architecture = None
    indexes: dict[Path, str] = {}
    pages = []
    for source, out in plan.items():
        done = mdconvert.convert_prose(
            source.read_text(encoding="utf-8"),
            pandoc=call,
            link=_linker(source.parent, srcdir, prefix, batch),
            reader=reader,
        )
        notes = list(done.notes)
        index = _nearest_index(out, srcdir)
        if index is None:
            notes.append(
                f"no index.rst at or above it: list {batch[source].lstrip('/')} in a "
                "toctree, or the strict build fails on it"
            )
        else:
            entry = out.relative_to(index.parent).with_suffix("").as_posix()
            text = indexes.get(index) or index.read_text(encoding="utf-8")
            listed = _listed(text, entry)
            if listed is None:
                index = None
            else:
                indexes[index] = listed
        pages.append(
            MigratedPage(
                source=spelled_from(root, source),
                path=out,
                rel=spelled_from(root, out),
                text=done.text,
                needs=(),
                unconverted=done.unconverted,
                notes=tuple(notes),
                index=index,
                element_owed=architecture is not None and _under(out, architecture),
            )
        )
    if not dry_run:
        for page in pages:
            page.path.parent.mkdir(parents=True, exist_ok=True)
            page.path.write_text(page.text, encoding="utf-8")
        for index, text in indexes.items():
            index.write_text(text, encoding="utf-8")
    return pages


# -- item bodies: Markdown to rST for item migrate (ADR-018 ruling 20) --------------

#: A body and the directory its links are read against, converted.
BodyConverter = Callable[[str, Path], mdconvert.Converted]


def item_body_converter(
    manifest: Manifest,
    *,
    items: Mapping[Path, str] | None = None,
    pandoc: mdconvert.Pandoc | None = None,
    reader: str = mdconvert.READER,
) -> BodyConverter:
    """``convert(body, base)``: a Markdown item body as rST, by the converter
    ``docs migrate`` uses (ruling 20).

    The pandoc is the docs environment's, refused here, before anything is
    written, when the project has no docs project, or its environment is out
    of sync or lacks ``pypandoc_binary`` (:func:`pandoc_of`). A link is
    mapped as a page's is (:func:`_linker`), read against ``base``, the
    directory the item's store sits in; a link to an item's own file
    (``items``, by path) becomes its need.
    """
    srcdir = docs_project(manifest)
    call = pandoc or pandoc_call(pandoc_of(srcdir))
    prefix = needs_reader.type_of_role(needs_reader.types_of(manifest), "decision").prefix

    def convert(body: str, base: Path) -> mdconvert.Converted:
        return mdconvert.convert_prose(
            body,
            pandoc=call,
            link=_linker(base, srcdir, prefix, {}, items),
            reader=reader,
            nested=True,
        )

    return convert


#: A construct left unconverted, opening its line or a list item on it.
_UNCONVERTED_LINE = re.compile(
    r"^\s*(?:(?:[-*+]|\d+[.)]|#\.)\s+)*\.\.\s+" + re.escape(mdconvert.UNCONVERTED) + r"::(.*)$"
)


def unconverted_in(text: str) -> list[tuple[str, int, str]]:
    """Each ``.. invariant-unconverted::`` in an rST items store, a list
    item's included: the id of the need above it, its 1-based line, and its
    reason. One above every need is named with an empty id."""
    owners = sorted(
        (directive.line, directive.options["id"])
        for directive in rst_directives(text)
        if "id" in directive.options
    )
    found = []
    for number, line in enumerate(text.splitlines(), start=1):
        match = _UNCONVERTED_LINE.match(line)
        if match:
            owner = next((oid for at, oid in reversed(owners) if at < number), "")
            found.append((owner, number, match.group(1).strip()))
    return found


# -- adoption: in place or by copy (ADR-016 D7, D8) --------------------------

#: The copy receipt, written in the docs location (D8). Its name starts with a
#: dot, so the assessment holds it out like anything else dot-named.
RECEIPT = ".invariant-adoption.yaml"
_RECEIPT_VERSION = 1


@dataclass(frozen=True)
class Adoption:
    """What `docs adopt` would do: :func:`plan_adoption`'s answer.

    ``location`` is the docs location from then on: the source itself in
    place, the resolved docs location the files are copied into by copy.
    ``spelled`` is the source as the configuration and the receipt record it.
    ``overwrites`` are the copies a forced re-copy writes over, and ``kept``
    the copies whose original the source no longer has, left as they are.
    """

    mode: str
    source: Path
    spelled: str
    location: Path
    format: str
    assessable: bool
    files: tuple[str, ...]
    settings: dict[str, Any]
    overwrites: tuple[str, ...] = ()
    kept: tuple[str, ...] = ()

    def setting_lines(self) -> list[str]:
        """Each setting as ``dotted.key: value``."""
        return setting_lines(self.settings)

    def to_dict(self) -> dict[str, Any]:
        return {
            "mode": self.mode,
            "source": self.spelled,
            "location": str(self.location),
            "format": self.format,
            "assessable": self.assessable,
            "files": list(self.files),
            "overwrites": list(self.overwrites),
            "kept": list(self.kept),
            "settings": self.settings,
        }


def setting_lines(settings: Mapping[str, Any], prefix: str = "") -> list[str]:
    """Nested ``settings`` as ``dotted.key: value`` phrases, in their order:
    how `docs adopt` and `init` name what they write."""
    out: list[str] = []
    for key, value in settings.items():
        if isinstance(value, Mapping):
            out += setting_lines(value, f"{prefix}{key}.")
        else:
            out.append(f"{prefix}{key}: {value}")
    return out


def plan_adoption(
    manifest: Manifest, source: str, mode: str, *, cwd: Path, force: bool = False
) -> Adoption:
    """What adopting ``source`` in ``mode`` would write; nothing is written.

    ``source`` is read against ``cwd`` when relative. Refused, with the
    reason and the way on, as a :class:`UsageError`: a mode outside the two,
    a source that is no directory or holds no file, and each refusal of
    :func:`_plan_in_place` and :func:`_plan_copy`.
    """
    if mode not in ADOPT_MODES:
        raise UsageError(f"--mode is {mode!r}; it is one of {', '.join(ADOPT_MODES)}")
    given = Path(source).expanduser()
    path = (given if given.is_absolute() else Path(cwd) / given).resolve()
    if not path.is_dir():
        raise UsageError(f"{source} is not a directory: there is nothing to adopt")
    files = tuple(rel for rel, _path in _source_files(path))
    if not files:
        raise UsageError(f"{source} holds no file to adopt (dot-named files are held out)")
    fmt = detect_format(files)
    if mode == "in_place":
        return _plan_in_place(manifest, source, path, files, fmt)
    return _plan_copy(manifest, source, path, files, fmt, force)


def _refuse_under_the_mandate(manifest: Manifest, source: str, mode: str, fmt: str) -> None:
    """ADR-018 D11: Markdown is adopted by copy only, into a migrating
    project, whose migration converts it (D14); an enforced project's docs
    are a sphinx-needs project, so it adopts only rST."""
    if manifest.get("docs.needs.state") == "enforced" and fmt != "sphinx":
        raise UsageError(
            f"{source} is written in {fmt}, and this project is enforced "
            f"(docs.needs.state: enforced): its docs are a sphinx-needs project "
            f"(ADR-018 D1, D11). Adopt it by copy into a migrating project, whose "
            f"migration converts it, or convert it to rST first."
        )
    if fmt == "markdown" and mode == "in_place":
        raise UsageError(
            f"{source} is written in Markdown, which is adopted by copy only, "
            f"into a migrating project whose migration converts it (ADR-018 D11): "
            f"in place, the Markdown would stay the design record. Adopt it by "
            f"copy instead: invariant docs adopt {source} --mode copy"
        )


def _source_files(root: Path) -> list[tuple[str, Path]]:
    """Every file under ``root``, sorted, anything dot-named held out."""
    found = []
    for path in root.rglob("*"):
        rel = path.relative_to(root)
        if path.is_file() and not any(part.startswith(".") for part in rel.parts):
            found.append((rel.as_posix(), path))
    return sorted(found)


def _roots(manifest: Manifest) -> dict[str, Path]:
    """The roots a docs path key is read against: the repo's, and the store's."""
    roots = {"repo": manifest.root.resolve()}
    if manifest.store_root is not None:
        roots["store"] = Path(manifest.store_root).resolve()
    return roots


def _docs_base(manifest: Manifest) -> Path:
    """The root `records.docs` names, which a relative source is read against."""
    roots = _roots(manifest)
    return roots.get(str(manifest.get("records.docs")), roots["repo"])


def _plan_in_place(
    manifest: Manifest, source: str, path: Path, files: tuple[str, ...], fmt: str
) -> Adoption:
    """In place (D7): `paths.docs` and `records.docs` point at the source,
    which must lie under the repo root or the store root, in a format with a
    reader (ruling 5)."""
    roots = _roots(manifest)
    inside = {
        record: root for record, root in roots.items() if root == path or root in path.parents
    }
    if not inside:
        named = " or the store root " + str(roots["store"]) if "store" in roots else ""
        raise UsageError(
            f"{source} lies under neither the repo root {roots['repo']}{named}. In "
            f"place, paths.docs points at it, and a path key cannot be absolute "
            f"(ADR-014 D1). Adopt it by copy instead: invariant docs adopt "
            f"{source} --mode copy"
        )
    record = max(inside, key=lambda name: len(inside[name].parts))
    rel = path.relative_to(inside[record]).as_posix()
    if rel == ".":
        raise UsageError(
            f"{source} is the {record} root itself: in place, paths.docs would "
            f"name every file there. Name the directory the docs are in."
        )
    _refuse_under_the_mandate(manifest, source, "in_place", fmt)
    if reader_for(fmt) is None:
        raise UsageError(
            f"{source} is written in {fmt}, and this build has no reader for "
            f"{fmt} (ADR-016 ruling 5): in place, the docs-first gate would read "
            f"docs the assessment cannot. Adopt it by copy instead, where its "
            f"sections and links report not assessable: invariant docs adopt "
            f"{source} --mode copy"
        )
    settings: dict[str, Any] = {}
    if manifest.store is not None:
        settings["records"] = {"docs": record}
    settings["paths"] = {"docs": rel}
    settings["docs"] = {"format": fmt, "adopt": {"mode": "in_place", "source": rel}}
    return Adoption(
        mode="in_place",
        source=path,
        spelled=rel,
        location=path,
        format=fmt,
        assessable=True,
        files=files,
        settings=settings,
    )


def _plan_copy(
    manifest: Manifest,
    source: str,
    path: Path,
    files: tuple[str, ...],
    fmt: str,
    force: bool,
) -> Adoption:
    """By copy (D7, D8): into the resolved docs location, never writing the
    original. Refused, unless ``force``, when it would write over a copy
    edited since the receipt or a file no earlier copy wrote."""
    _refuse_under_the_mandate(manifest, source, "copy", fmt)
    dest = manifest.path_for("docs")
    if path == dest or dest in path.parents or path in dest.parents:
        raise UsageError(
            f"{source} and the docs location {dest} lie one inside the other: "
            f"the copy would be written inside what it copies"
        )
    base = _docs_base(manifest)
    spelled = path.relative_to(base).as_posix() if base in path.parents else str(path)
    recorded: dict[str, dict[str, str]] = {}
    if (dest / RECEIPT).exists():
        receipt, problem = _read_receipt(dest / RECEIPT)
        if problem:
            raise UsageError(f"{problem}; fix or remove it, then adopt again")
        recorded = receipt["files"]
    edited = [
        rel for rel in files
        if rel in recorded
        and (dest / rel).is_file()
        and _sha(dest / rel) != recorded[rel]["copy"]
    ]
    foreign = [
        rel for rel in files
        if rel not in recorded
        and (dest / rel).is_file()
        and _sha(dest / rel) != _sha(path / rel)
    ]
    if (edited or foreign) and not force:
        said = []
        if edited:
            said.append(f"edited since the receipt: {', '.join(edited)}")
        if foreign:
            said.append(f"not written by an earlier copy: {', '.join(foreign)}")
        raise UsageError(
            f"the copy would write over files in {dest} ({'; '.join(said)}). "
            f"Re-copying would lose them; pass --force to overwrite them."
        )
    return Adoption(
        mode="copy",
        source=path,
        spelled=spelled,
        location=dest,
        format=fmt,
        assessable=reader_for(fmt) is not None,
        files=files,
        settings={"docs": {"format": fmt, "adopt": {"mode": "copy", "source": spelled}}},
        overwrites=tuple(sorted(edited + foreign)),
        kept=tuple(
            sorted(rel for rel in recorded if rel not in files and (dest / rel).exists())
        ),
    )


def copy_adoption(adoption: Adoption, *, now: datetime | None = None) -> Path:
    """Copy ``adoption``'s files and write the receipt (D8); the receipt's path.

    Reads the original and writes only the docs location. The receipt holds
    the source as recorded, the time, and per file the SHA-256 of the
    original and of the copy. A copy whose original is gone stays where it is.
    """
    stamp = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
    entries: dict[str, dict[str, str]] = {}
    for rel in adoption.files:
        data = (adoption.source / rel).read_bytes()
        target = adoption.location / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        entries[rel] = {"original": _sha_bytes(data), "copy": _sha(target)}
    receipt = adoption.location / RECEIPT
    body = {
        "version": _RECEIPT_VERSION,
        "source": adoption.spelled,
        "copied_at": stamp.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "files": entries,
    }
    temporary = receipt.with_name(receipt.name + ".tmp")
    temporary.write_text(yaml.safe_dump(body, sort_keys=True), encoding="utf-8")
    temporary.replace(receipt)
    return receipt


def _sha_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _sha(path: Path) -> str:
    return _sha_bytes(path.read_bytes())


def _read_receipt(path: Path) -> tuple[dict[str, Any], str]:
    """The receipt at ``path``, or a problem naming what is wrong with it."""
    where = f"the adoption receipt {path}"
    try:
        body = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (yaml.YAMLError, OSError) as exc:
        return {}, f"{where} cannot be read: {exc}"
    if not isinstance(body, dict):
        return {}, f"{where} is not a mapping"
    if body.get("version") != _RECEIPT_VERSION:
        return {}, (
            f"{where} is version {body.get('version')!r}; this build reads "
            f"version {_RECEIPT_VERSION}"
        )
    if not isinstance(body.get("source"), str) or not body["source"].strip():
        return {}, f"{where} names no source"
    files = body.get("files")
    if not isinstance(files, dict):
        return {}, f"{where}: files must map each copied file to its hashes"
    for rel, hashes in files.items():
        if not (
            isinstance(hashes, dict)
            and isinstance(hashes.get("original"), str)
            and isinstance(hashes.get("copy"), str)
        ):
            return {}, f"{where}: {rel} lacks its original and copy hashes"
    return body, ""


@dataclass(frozen=True)
class Drift:
    """How a copy's original has moved since the receipt (D8, ruling 3).

    Reported, never re-synced: re-running `docs adopt --mode copy` is the
    one way the copy follows its original.
    """

    receipt: str
    source: str
    copied_at: str = ""
    reachable: bool = True
    changed: tuple[str, ...] = ()
    added: tuple[str, ...] = ()
    removed: tuple[str, ...] = ()
    problem: str = ""

    @property
    def clean(self) -> bool:
        return (
            not self.problem
            and self.reachable
            and not (self.changed or self.added or self.removed)
        )

    def _moved(self) -> list[tuple[str, tuple[str, ...]]]:
        return [
            (kind, files)
            for kind, files in (
                ("changed", self.changed),
                ("added", self.added),
                ("removed", self.removed),
            )
            if files
        ]

    def detail(self) -> str:
        """One line: `doctor`'s `docs adoption` row."""
        if self.problem:
            return self.problem
        if not self.reachable:
            return f"original not reachable: {self.source} (copied {self.copied_at})"
        if self.clean:
            return f"the original {self.source} is unchanged since the copy of {self.copied_at}"
        moved = "; ".join(f"{kind} {', '.join(files)}" for kind, files in self._moved())
        return (
            f"the original {self.source} moved since the copy of {self.copied_at}: "
            f"{moved}; nothing re-syncs. try: invariant docs adopt {self.source} "
            f"--mode copy"
        )

    def render(self) -> str:
        """The drift heading `docs assess` prints under the assessment."""
        if self.problem:
            return f"adoption drift: {self.problem}"
        if not self.reachable:
            return f"adoption drift: original not reachable: {self.source}"
        if self.clean:
            return f"adoption drift: none (copy of {self.source}, {self.copied_at})"
        head = (
            f"adoption drift: the original {self.source} moved since the copy of "
            f"{self.copied_at}; nothing re-syncs"
        )
        lines = [head]
        lines += [
            f"  - {kind}: {rel}" for kind, files in self._moved() for rel in files
        ]
        return "\n".join(lines)

    def to_dict(self) -> dict[str, Any]:
        return {
            "receipt": self.receipt,
            "source": self.source,
            "copied_at": self.copied_at,
            "reachable": self.reachable,
            "changed": list(self.changed),
            "added": list(self.added),
            "removed": list(self.removed),
            "problem": self.problem,
            "clean": self.clean,
        }


def adoption_drift(manifest: Manifest) -> Drift | None:
    """Every original file changed, added or removed since the copy (D8);
    ``None`` unless `docs.adopt.mode` is `copy`, so a project that adopted
    nothing reads exactly as before."""
    if manifest.get("docs.adopt.mode") != "copy":
        return None
    path = manifest.path_for("docs") / RECEIPT
    spelled = spelled_from(manifest.root, path)
    configured = str(manifest.get("docs.adopt.source"))
    if not path.is_file():
        return Drift(
            receipt=spelled,
            source=configured,
            problem=(
                f"no receipt at {spelled}, so what the copy was taken from is "
                f"unknown; re-run 'invariant docs adopt {configured} --mode copy'"
            ),
        )
    receipt, problem = _read_receipt(path)
    if problem:
        return Drift(receipt=spelled, source=configured, problem=problem)
    recorded = {rel: hashes["original"] for rel, hashes in receipt["files"].items()}
    given = Path(receipt["source"])
    original = given if given.is_absolute() else _docs_base(manifest) / given
    base = Drift(
        receipt=spelled, source=receipt["source"], copied_at=str(receipt.get("copied_at", ""))
    )
    if not original.is_dir():
        return replace(base, reachable=False)
    current = {rel: _sha(file) for rel, file in _source_files(original)}
    return replace(
        base,
        changed=tuple(
            sorted(rel for rel in recorded if rel in current and current[rel] != recorded[rel])
        ),
        added=tuple(sorted(set(current) - set(recorded))),
        removed=tuple(sorted(set(recorded) - set(current))),
    )


# -- the docs project: environment and strict build (ADR-018 D4, D5) -----------

#: The environment's directory under the source directory, and the file in it
#: holding the hash of the requirements it was synced from.
VENV = ".venv"
VENV_HASH = "invariant-requirements.sha256"
REQUIREMENTS = "requirements.txt"
#: Where a requirements file that is not fully pinned is resolved to, inside
#: the environment, before the sync (BUG_124, DEC_ADR_018_B124).
VENV_LOCK = "invariant-requirements.lock.txt"
#: How many of ``uv pip check``'s lines a refusal quotes.
_CHECK_LINES = 5
#: Option lines that pull requirements from elsewhere: a file holding one is
#: not a complete pinned set on its own. The short forms also take their
#: argument joined (``-rmore.txt``, ``-e.``).
_INCLUDES = ("-r", "--requirement", "-c", "--constraint", "-e", "--editable")
#: ``name [extras] == version`` (or ``===``), the only pinned form.
_PINNED = re.compile(
    r"[A-Za-z0-9][A-Za-z0-9._-]*(\s*\[[^\]]*\])?\s*===?\s*[A-Za-z0-9.+!_-]+"
)
#: Where the strict build writes its HTML, under the state root (D3, D5).
BUILD_OUTPUT = Path("docs") / "build" / "html"
#: How long a second build waits for one already running before refusing.
_BUILD_LOCK_SECONDS = 1.0


def _run(argv: Sequence[str], cwd: Path) -> subprocess.CompletedProcess:
    """Run one tool, captured. A seam: the suite replaces it."""
    return subprocess.run(
        list(argv), cwd=str(cwd), capture_output=True, text=True, check=False
    )


def _uv() -> str | None:
    """The ``uv`` this process would run. A seam: the suite replaces it."""
    return shutil.which("uv")


def docs_project(manifest: Manifest) -> Path:
    """The docs project's source directory, or a refusal naming the fix."""
    srcdir = needs_reader.srcdir_of(manifest)
    if srcdir is None or not srcdir.is_dir():
        raise UsageError(
            "no docs project: no conf.py at or above paths.docs "
            f"({manifest.get('paths.docs')}). Set docs.needs.srcdir to the docs "
            "project's source directory, or create one there."
        )
    return srcdir


def _sha_file(path: Path) -> str | None:
    try:
        return hashlib.sha256(path.read_bytes()).hexdigest()
    except OSError:
        return None


@dataclass(frozen=True)
class VenvState:
    """Whether ``<srcdir>/.venv`` is there and matches ``requirements.txt``."""

    srcdir: Path
    present: bool
    expected: str | None
    recorded: str | None

    @property
    def venv(self) -> Path:
        return self.srcdir / VENV

    @property
    def sphinx_build(self) -> Path:
        return self.venv / "bin" / "sphinx-build"

    @property
    def in_sync(self) -> bool:
        return self.present and self.expected is not None and self.expected == self.recorded

    def describe(self) -> str:
        if self.expected is None:
            return (
                f"no {REQUIREMENTS} in {self.srcdir}: the environment has no pins; "
                "write one pinning every package with ==, then run 'invariant docs venv'"
            )
        if not self.present:
            return f"no environment at {self.venv}; run 'invariant docs venv'"
        if not self.in_sync:
            return (
                f"{self.venv} does not match {REQUIREMENTS} (synced from "
                f"{(self.recorded or 'nothing recorded')[:12]}, the file is now "
                f"{self.expected[:12]}); run 'invariant docs venv'"
            )
        return f"{self.venv} in sync with {REQUIREMENTS} ({self.expected[:12]})"


def venv_state(srcdir: Path) -> VenvState:
    srcdir = Path(srcdir)
    venv = srcdir / VENV
    recorded = None
    try:
        recorded = (venv / VENV_HASH).read_text(encoding="utf-8").strip() or None
    except OSError:
        pass
    return VenvState(
        srcdir=srcdir,
        present=(venv / "bin" / "sphinx-build").is_file() or (venv / "bin" / "python").is_file(),
        expected=_sha_file(srcdir / REQUIREMENTS),
        recorded=recorded,
    )


def fully_pinned(text: str) -> bool:
    """Whether a requirements file pins every package it names with ``==``.

    Such a file is synced exactly as written (D4). Ranges, unpinned names,
    URLs and includes (``-r``, ``-c``, ``-e``) are not; other option lines
    (an index, ``--hash``) are neither. A file naming nothing is not pinned.
    """
    named = False
    for raw in text.replace("\\\n", " ").splitlines():
        line = re.sub(r"(^|\s)#.*", "", raw).strip()
        if not line:
            continue
        if line.startswith("-"):
            option = line.split()[0].split("=", 1)[0]
            if option in _INCLUDES or option[:2] in _INCLUDES:
                return False
            continue
        line = re.sub(r"\s--hash[=\s]\S+", "", line).split(";", 1)[0].strip()
        if not _PINNED.fullmatch(line):
            return False
        named = True
    return named


def _said(done: subprocess.CompletedProcess) -> str:
    return (done.stderr or done.stdout or "").strip()


def _check_venv(srcdir: Path, venv: Path, uv: str, run, pinned: bool) -> None:
    """Refuse an environment that cannot build: a package missing what it
    depends on (``uv pip check``), or ``sphinx-build`` that does not run."""
    done = run([uv, "pip", "check", "--python", str(venv / "bin" / "python")], srcdir)
    if done.returncode != 0:
        lines = [
            ln for ln in f"{done.stdout or ''}\n{done.stderr or ''}".splitlines()
            if ln.strip() and not ln.startswith(("Using ", "Checked ", "Found "))
        ]
        quoted = "; ".join(lines[:_CHECK_LINES])
        more = f" (and {len(lines) - _CHECK_LINES} more)" if len(lines) > _CHECK_LINES else ""
        if pinned:
            fix = (
                f"{REQUIREMENTS} pins every package with == and is synced exactly "
                "as written, so it must pin what they depend on too: add them "
                "(uv pip compile writes such a file), or write ranges and let "
                "'invariant docs venv' resolve them"
            )
        else:
            fix = f"what {REQUIREMENTS} resolved to does not install cleanly; fix the file"
        raise UsageError(
            f"the environment built from {srcdir / REQUIREMENTS} is missing what "
            f"its packages need: {quoted}{more}. {fix}, then run 'invariant docs venv' again."
        )
    sphinx_build = venv / "bin" / "sphinx-build"
    if not sphinx_build.is_file():
        raise UsageError(
            f"the environment built from {srcdir / REQUIREMENTS} has no sphinx-build: "
            f"the file does not install Sphinx. Add sphinx to it, then run "
            "'invariant docs venv' again."
        )
    done = run([str(sphinx_build), "--version"], srcdir)
    if done.returncode != 0:
        raise UsageError(
            f"the environment built from {srcdir / REQUIREMENTS} cannot run "
            f"sphinx-build (exit {done.returncode}): {_said(done)}. Fix the file, "
            "then run 'invariant docs venv' again."
        )


def sync_venv(srcdir: Path, *, run=None, uv: str | None = "") -> VenvState:
    """Create ``<srcdir>/.venv`` if absent, sync it to ``requirements.txt``,
    check it can build, and record the file's hash there (D4, B124).

    A fully pinned file is ``uv pip sync``-ed exactly as written; any other is
    first resolved with ``uv pip compile`` into ``.venv``'s lock, which is
    synced. Then ``uv pip check`` and ``sphinx-build --version`` must pass.
    The hash is removed before the first step and written only after the
    last, so a failed or refused sync leaves the environment out of sync.
    """
    run = run or _run
    uv = _uv() if uv == "" else uv
    srcdir = Path(srcdir)
    requirements = srcdir / REQUIREMENTS
    if not requirements.is_file():
        raise UsageError(
            f"no {REQUIREMENTS} in {srcdir}: the docs environment is built from "
            f"its pins (ADR-018 D4). Write one, preferably pinning every package "
            "with == (ranges are resolved first, B124)."
        )
    if not uv:
        raise UsageError(
            "uv is not on PATH: the docs environment is created with uv "
            "(https://docs.astral.sh/uv/). Install it, then run "
            "'invariant docs venv' again."
        )
    venv = srcdir / VENV
    python = str(venv / "bin" / "python")
    (venv / VENV_HASH).unlink(missing_ok=True)
    expected = _sha_file(requirements)
    pinned = fully_pinned(requirements.read_text(encoding="utf-8", errors="replace"))
    synced = requirements if pinned else venv / VENV_LOCK
    steps = []
    if not (venv / "bin" / "python").is_file():
        steps.append([uv, "venv", str(venv)])
    if not pinned:
        steps.append([uv, "pip", "compile", "--python", python, str(requirements),
                      "-o", str(synced)])
    steps.append([uv, "pip", "sync", "--python", python, str(synced)])
    for argv in steps:
        done = run(argv, srcdir)
        if done.returncode != 0:
            raise UsageError(
                f"{' '.join(argv[1:3])} failed (exit {done.returncode}): {_said(done)}"
            )
    _check_venv(srcdir, venv, uv, run, pinned)
    (venv / VENV_HASH).write_text(f"{expected}\n", encoding="utf-8")
    return venv_state(srcdir)


def _build_argv(sphinx_build: Path, srcdir: Path, outdir: Path) -> list[str]:
    """D5's command: strict, HTML, needs.json forced through ``-D``."""
    return [
        str(sphinx_build),
        "-E", "-W", "--keep-going", "-n", "-b", "html",
        "-D", "needs_build_json=1",
        str(srcdir), str(outdir),
    ]


def build_docs(
    manifest: Manifest, *, force: bool = False, run=None, now: datetime | None = None
) -> tuple[needs_reader.BuildRecord, bool]:
    """Build the docs project strictly and record it for its tree's digest.

    Answers the record and whether it was built now: a digest already
    recorded green is not built again unless ``force``. An absent or stale
    environment is refused naming ``invariant docs venv`` and records
    nothing, so the gate has no green record (D5).
    """
    run = run or _run
    srcdir = docs_project(manifest)
    digest = needs_reader.tree_digest(srcdir)
    state_root = manifest.state_root
    known = needs_reader.read_record(state_root, digest)
    if known is not None and known.passed and not force:
        return known, False
    env = venv_state(srcdir)
    if not env.in_sync or not env.sphinx_build.is_file():
        said = (
            env.describe()
            if not env.in_sync
            else f"no {env.sphinx_build}; run 'invariant docs venv'"
        )
        raise UsageError(f"the docs build runs the environment's own sphinx-build: {said}")
    store = JsonStore(state_root)
    outdir = state_root / BUILD_OUTPUT
    argv = _build_argv(env.sphinx_build, srcdir, outdir)
    try:
        with store.lock("docs/build", timeout=_BUILD_LOCK_SECONDS):
            done = run(argv, srcdir)
            built = outdir / "needs.json"
            kept = None
            if built.is_file():
                kept = state_root / needs_reader.needs_copy_relpath(digest)
                kept.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(built, kept)
                built.unlink()
    except LockTimeout as exc:
        raise UsageError(
            "another docs build is running on this repository; run "
            "'invariant docs build' again when it finishes"
        ) from exc
    except StateError as exc:
        raise UsageError(str(exc)) from exc
    # Spelled from the tree the docs project lives in: the store's main
    # checkout for a docs project kept there (BUG_123), else the project.
    home = needs_reader.docs_store_root(manifest) or Path(manifest.root)
    project = home.resolve()
    found = [
        _spelled_diagnostic(d.render(), home)
        for d in diagnostics(done.stderr or "") + diagnostics(done.stdout or "")
    ]
    counts = [
        int(a) + int(c)
        for a, c in re.findall(
            r"updating environment: (?:\[[^\]]*\] )?(\d+) added, (\d+) changed",
            f"{done.stdout}\n{done.stderr}",
        )
    ]
    record = needs_reader.BuildRecord(
        digest=digest,
        passed=done.returncode == 0 and not found,
        exit_code=done.returncode,
        diagnostics=tuple(found),
        needs_json=None if kept is None else str(kept),
        srcdir=spelled_from(project, srcdir),
        sphinx_build=str(env.sphinx_build),
        command=shlex.join(argv),
        documents=sum(counts) if counts else None,
        at=(now or datetime.now(timezone.utc)).isoformat(timespec="seconds"),
    )
    store.write(needs_reader.record_relpath(digest), record.to_dict())
    return record, True


def _spelled_diagnostic(text: str, project: Path) -> str:
    """A diagnostic's file spelled from the project, never the machine."""
    for base in sorted({f"{project}/", f"{project.resolve()}/"}, key=len, reverse=True):
        text = text.replace(base, "")
    return text


# -- doctor's rows (D4, D10) --------------------------------------------------


def mandate_row(manifest: Manifest) -> tuple[str, bool, str]:
    """`docs mandate`: passes when enforced, fails while migrating (D10)."""
    state = manifest.get("docs.needs.state")
    if state == "enforced":
        return ("docs mandate", True, "enforced: the docs are a strict-building sphinx-needs project")
    return (
        "docs mandate",
        False,
        (
            f"migrating (docs.format {manifest.get('docs.format')}, items.backend "
            f"{manifest.get('items.backend')}): the migration to a sphinx-needs docs "
            "project is owed (ADR-018 D14); its last step sets docs.needs.state: enforced"
        ),
    )


def venv_row(manifest: Manifest, *, run=None) -> tuple[str, bool, str]:
    """`docs venv`: present, in sync with ``requirements.txt``, and its
    ``sphinx-build`` runs (D4). Not required while a project migrates on
    another docs format."""
    run = run or _run
    if manifest.get("docs.needs.state") != "enforced" and manifest.get("docs.format") != "sphinx":
        return (
            "docs venv",
            True,
            f"not required until the migration (docs.format {manifest.get('docs.format')})",
        )
    try:
        srcdir = docs_project(manifest)
    except UsageError as exc:
        return ("docs venv", False, str(exc))
    env = venv_state(srcdir)
    if not env.in_sync:
        return ("docs venv", False, env.describe())
    try:
        done = run([str(env.sphinx_build), "--version"], srcdir)
    except OSError as exc:
        return ("docs venv", False, f"{env.sphinx_build} does not run: {exc}")
    if done.returncode != 0:
        return (
            "docs venv",
            False,
            (
                f"{env.sphinx_build} does not run (exit {done.returncode}); "
                "run 'invariant docs venv'"
            ),
        )
    version = (done.stdout or done.stderr or "").strip().splitlines()
    return ("docs venv", True, env.describe() + (f"; {version[0]}" if version else ""))


def plantuml_row(manifest: Manifest) -> tuple[str, bool, str] | None:
    """`plantuml`, when ``docs.diagrams`` lists it: the command ``conf.py``
    names (``plantuml``, the extension's default, when it names none) is
    found. PlantUML needs Java, outside the environment (D4)."""
    if "plantuml" not in manifest.diagram_formats():
        return None
    srcdir = needs_reader.srcdir_of(manifest)
    command = "plantuml"
    if srcdir is not None:
        command = _conf_string(srcdir / "conf.py", "plantuml") or command
    try:
        program = shlex.split(command)[0]
    except (ValueError, IndexError):
        return ("plantuml", False, f"conf.py's plantuml command {command!r} cannot be read")
    found = shutil.which(program)
    if found is None:
        return (
            "plantuml",
            False,
            (
                f"{program!r} (conf.py's plantuml command: {command!r}) is not found; "
                "PlantUML needs Java and a plantuml launcher outside the docs environment"
            ),
        )
    return ("plantuml", True, f"{command!r} found at {found}")


def _conf_string(conf: Path, name: str) -> str | None:
    """A string literal ``conf.py`` assigns to ``name``, read without running it."""
    import ast

    try:
        tree = ast.parse(conf.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, SyntaxError, ValueError):
        return None
    value = None
    for node in ast.walk(tree):
        if (
            isinstance(node, ast.Assign)
            and any(isinstance(t, ast.Name) and t.id == name for t in node.targets)
            and isinstance(node.value, ast.Constant)
            and isinstance(node.value.value, str)
        ):
            value = node.value.value
    return value
