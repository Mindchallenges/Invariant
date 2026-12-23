"""The look of a project's documents, as files in the project (ADR-047 D5).

The theme invariant ships is one page template, one style sheet and the
Overpass font with its licence. It is written into the docs project, at
``_theme/invariant/`` of its source directory, and not installed: the docs
environment is pinned and knows nothing of invariant, and it must build on a
machine without it (DEC_ADR_045_D13).

The files stay invariant's. :func:`write_theme` keeps a list beside them of
what it wrote, with a digest of each, so a later look can tell a file it may
replace from one the project changed: :func:`theme_state` says absent,
current, older or changed, and a changed file is written over only when told
to. Nothing outside ``_theme/invariant/`` is ever written. ``conf.py`` is the
project's: :func:`conf_lines` says which lines it needs and
:func:`missing_conf_lines` which of them it lacks, read without running it.
Which extensions it loads is the sphinx adapter's to say, so the caller hands
that in.

No colour is chosen here. The style sheet holds the tokens of ``design/`` and
a test holds it to them; what the need types are drawn with is read from that
sheet (:func:`need_look`).
"""

from __future__ import annotations

import ast
import hashlib
import json
import re
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path, PurePosixPath
from typing import Any

from ..core.levels import DEFAULT_LEVELS, Level
from ..core.manifest import DATA_DIR, Manifest
from ..core.needs import NeedType, srcdir_of

#: The theme's name, as ``html_theme`` gives it.
THEME = "invariant"
#: The folder ``html_theme_path`` names, and the theme's own in it, under the
#: docs project's source directory.
THEMES = "_theme"
HOME = f"{THEMES}/{THEME}"
#: The theme as shipped.
SHIPPED = DATA_DIR / "scaffold" / "sphinx" / THEMES / THEME
#: The list of what was written, each file with its digest.
LIST = "written.json"
_SHEET = "static/invariant.css"

ABSENT, CURRENT, OLDER, CHANGED = "absent", "current", "older", "changed"

_COMMAND = "invariant docs theme"
_LIST_NOTE = (
    f"What '{_COMMAND}' wrote here. A file whose digest is another one was changed in "
    f"this project, and is kept."
)


# -- the files ------------------------------------------------------------------


def theme_files() -> tuple[tuple[str, bytes], ...]:
    """Every file of the shipped theme, by its path under the theme's folder."""
    return tuple(
        (path.relative_to(SHIPPED).as_posix(), path.read_bytes())
        for path in sorted(SHIPPED.rglob("*"))
        if path.is_file() and not any(
            part.startswith(".") for part in path.relative_to(SHIPPED).parts
        )
    )


def theme_paths() -> tuple[str, ...]:
    """What :func:`write_theme` writes into a project that has none of it, by
    its path under the source directory: the theme's files and the list."""
    return tuple(f"{HOME}/{name}" for name, _data in theme_files()) + (f"{HOME}/{LIST}",)


@dataclass(frozen=True)
class ThemeState:
    """How a project's theme stands (a ``domain.value-object``).

    ``state`` is one of the four words. ``changed`` names each file the
    project changed, ``behind`` each one that is missing, older than the
    shipped one or no longer shipped, which the next write puts right.
    """

    state: str
    changed: tuple[str, ...] = ()
    behind: tuple[str, ...] = ()

    @property
    def current(self) -> bool:
        return self.state == CURRENT

    def describe(self) -> str:
        """The state in words, with what to run."""
        if self.state == ABSENT:
            return f"absent: '{_COMMAND}' writes it to {HOME}/"
        if self.state == CURRENT:
            return f"current: {HOME}/ is as this invariant ships it"
        if self.state == OLDER:
            return f"older: {', '.join(self.behind)}; '{_COMMAND}' writes the new version"
        also = f"; also behind: {', '.join(self.behind)}" if self.behind else ""
        return (
            f"changed: {', '.join(self.changed)} {'is' if len(self.changed) == 1 else 'are'} "
            f"this project's own version and kept{also}; '{_COMMAND} --force' writes "
            f"invariant's over {'it' if len(self.changed) == 1 else 'them'}"
        )


@dataclass(frozen=True)
class ThemeWritten:
    """What one write did, each file by its path under the theme's folder
    (a ``domain.value-object``)."""

    place: Path
    written: tuple[str, ...]
    kept: tuple[str, ...]
    removed: tuple[str, ...]


def theme_state(srcdir: Path) -> ThemeState:
    """How the theme in the docs project at ``srcdir`` stands."""
    return _Copy.read(srcdir).state()


def write_theme(srcdir: Path, *, force: bool = False) -> ThemeWritten:
    """Write the shipped theme into the docs project at ``srcdir``.

    A file the project changed is kept and named, unless ``force``. A file an
    earlier version wrote and this one no longer ships is removed when it is
    still as it was written. A file that is current is not touched, so a
    second run changes nothing.
    """
    copy = _Copy.read(srcdir)
    changed = () if force else copy.changed()
    shipped = dict(theme_files())
    written, removed = [], []
    for name, data in shipped.items():
        if name in changed or copy.here.get(name) == copy.shipped[name]:
            continue
        path = copy.place / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        written.append(name)
    for name in copy.leftover():
        (copy.place / name).unlink()
        removed.append(name)
    held = {
        name: copy.listed.get(name) if name in changed else digest
        for name, digest in copy.shipped.items()
    }
    _write_list(copy.place / LIST, {name: digest for name, digest in held.items() if digest})
    return ThemeWritten(copy.place, tuple(written), tuple(changed), tuple(removed))


@dataclass(frozen=True)
class _Copy:
    """A project's copy of the theme beside the shipped one: the digest of
    each file as shipped, as listed when it was written, and as it is here."""

    place: Path
    shipped: Mapping[str, str]
    listed: Mapping[str, str]
    here: Mapping[str, str]

    @classmethod
    def read(cls, srcdir: Path) -> _Copy:
        place = Path(srcdir) / HOME
        shipped = {name: _digest(data) for name, data in theme_files()}
        listed = _read_list(place / LIST)
        here = {
            name: _digest((place / name).read_bytes())
            for name in {*shipped, *listed}
            if (place / name).is_file()
        }
        return cls(place, shipped, listed, here)

    def changed(self) -> tuple[str, ...]:
        """Each shipped file that is here in a version invariant did not write."""
        return tuple(
            name for name, digest in self.shipped.items()
            if self.here.get(name) not in (None, digest, self.listed.get(name))
        )

    def leftover(self) -> tuple[str, ...]:
        """Each file an earlier version wrote, still as written, that is no
        longer shipped. One the project changed since is its own now."""
        return tuple(
            name for name, digest in sorted(self.listed.items())
            if name not in self.shipped and self.here.get(name) == digest
        )

    def state(self) -> ThemeState:
        if not self.here:
            return ThemeState(ABSENT)
        changed = self.changed()
        behind = tuple(
            name for name, digest in self.shipped.items()
            if name not in changed and self.here.get(name) != digest
        ) + self.leftover()
        word = CHANGED if changed else OLDER if behind else CURRENT
        return ThemeState(word, changed, behind)


def _digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _read_list(path: Path) -> dict[str, str]:
    """The list at ``path``: empty where there is none or it cannot be read,
    so every file that is not the shipped one counts as the project's. A name
    that leads out of the theme's folder is no file of the theme's."""
    try:
        files = json.loads(path.read_text(encoding="utf-8"))["files"]
        return {
            str(name): str(digest) for name, digest in files.items()
            if not PurePosixPath(name).is_absolute() and ".." not in PurePosixPath(name).parts
        }
    except (OSError, UnicodeDecodeError, ValueError, KeyError, TypeError, AttributeError):
        return {}


def _write_list(path: Path, files: Mapping[str, str]) -> None:
    text = json.dumps({"note": _LIST_NOTE, "files": dict(sorted(files.items()))}, indent=1) + "\n"
    if not path.is_file() or path.read_text(encoding="utf-8", errors="replace") != text:
        path.write_text(text, encoding="utf-8")


# -- conf.py ----------------------------------------------------------------------

#: The extension Mermaid's lines are for.
_MERMAID = "sphinxcontrib.mermaid"

_CONF_LINES = (
    f'html_theme = "{THEME}"',
    f'html_theme_path = ["{THEMES}"]',
    'mermaid_light_theme = "neutral"',
    'mermaid_dark_theme = "dark"',
    """\
mermaid_init_config = {
    "startOnLoad": False,
    "fontFamily": "Overpass, system-ui, sans-serif",
    "flowchart": {"useMaxWidth": False},
    "sequence": {"useMaxWidth": False},
    "state": {"useMaxWidth": False},
    "class": {"useMaxWidth": False},
    "er": {"useMaxWidth": False},
}""",
)


def conf_lines() -> tuple[str, ...]:
    """The lines ``conf.py`` needs, each one assignment: the theme and where it
    lies, and for the drawings what only Mermaid's own configuration can give,
    its built-in palettes, the font it measures labels in and a drawing's own
    size. Their colours are the style sheet's: ``mermaid_init_config`` is one
    value for light and dark, and invariant never edits it."""
    return _CONF_LINES


def missing_conf_lines(conf: Path, extensions: Sequence[str] | None) -> tuple[str, ...]:
    """The lines ``conf`` lacks, read from its literals without running it.

    A list has the line when it holds what the line holds, and a mapping when
    it gives the line's keys the same values, so a project adds its own beside
    them. Mermaid's lines are asked for only where the drawings' extension is
    among the ``extensions`` ``conf`` loads, or these cannot be told (``None``).
    A value built at run time cannot be read, so its line is named.
    """
    found = _literals(conf)
    drawings = extensions is None or _MERMAID in extensions
    missing = []
    for line in _CONF_LINES:
        ((name, wanted),) = _assigned(ast.parse(line)).items()
        if name.startswith("mermaid_") and not drawings:
            continue
        if not _holds(found.get(name), wanted):
            missing.append(line)
    return tuple(missing)


def _holds(have: Any, wanted: Any) -> bool:
    if isinstance(wanted, dict):
        return isinstance(have, dict) and all(have.get(key) == wanted[key] for key in wanted)
    if isinstance(wanted, list):
        return isinstance(have, (list, tuple)) and all(entry in have for entry in wanted)
    return have == wanted


def _literals(conf: Path) -> dict[str, Any]:
    """What ``conf`` assigns, by name; nothing where it cannot be read."""
    try:
        return _assigned(ast.parse(conf.read_text(encoding="utf-8")))
    except (OSError, UnicodeDecodeError, SyntaxError, ValueError):
        return {}


def _assigned(tree: ast.Module) -> dict[str, Any]:
    """The last literal each name is given at the top of a module; ``None``
    for a name whose value is built at run time."""
    found: dict[str, Any] = {}
    for node in tree.body:
        if not isinstance(node, ast.Assign):
            continue
        try:
            value = ast.literal_eval(node.value)
        except (ValueError, TypeError):
            value = None
        found.update({t.id: value for t in node.targets if isinstance(t, ast.Name)})
    return found


# -- how a need type is drawn ----------------------------------------------------------


@dataclass(frozen=True)
class NeedLook:
    """How sphinx-needs shows one need type: its ``title`` in the head of a
    need, and its ``colour`` and ``shape`` in a drawing made from the needs
    (a ``domain.value-object``)."""

    title: str
    colour: str
    shape: str


#: Each level's Archviz role and shape, by the level's id. A shape is one both
#: of sphinx-needs' drawing engines know.
_LEVEL_LOOK = {
    "system": ("primary", "rectangle"),
    "subsystem": ("primary", "frame"),
    "component": ("secondary", "component"),
    "domain": ("tertiary", "card"),
    "function": ("primary", "usecase"),
    "interface": ("accent", "hexagon"),
    "hardware": ("tertiary", "node"),
    "deployment": ("secondary", "node"),
}
#: The same for a type that is no level's, by what it is for (its role).
_ROLE_LOOK = {
    "requirement": ("neutral", "rectangle"),
    "decision": ("accent", "file"),
    "element": ("secondary", "component"),
    "ui": ("accent", "frame"),
    "rule": ("neutral", "rectangle"),
    "idea": ("neutral", "card"),
    "bug": ("neutral", "card"),
    None: ("neutral", "rectangle"),
}
#: What the default directives are called where a need is shown.
_TITLES = {
    "req": "Requirement", "dec": "Decision", "sys": "System", "sub": "Subsystem",
    "comp": "Component", "dom": "Domain", "func": "Function", "iface": "Interface",
    "hw": "Hardware", "node": "Node", "ui": "UI", "rule": "Guideline rule",
}


def need_look(kind: NeedType, levels: Sequence[Level]) -> NeedLook:
    """How ``kind`` is drawn: as its level where one of ``levels``, or else of
    the default ones, is written as it, and by its role otherwise."""
    level = next((lv for lv in (*levels, *DEFAULT_LEVELS) if lv.type == kind.directive), None)
    look = _LEVEL_LOOK.get(level.id) if level is not None else None
    tone, shape = look or _ROLE_LOOK[kind.role]
    title = _TITLES.get(kind.directive, kind.directive.capitalize())
    return NeedLook(title, _sheet_colours()[f"av-{tone}-fill"], shape)


@lru_cache(maxsize=1)
def _sheet_colours() -> Mapping[str, str]:
    """The light palette, from the first block of the shipped style sheet: the
    one copy of the tokens invariant carries."""
    sheet = (SHIPPED / _SHEET).read_text(encoding="utf-8")
    block = sheet[sheet.index(":root {"):].split("}", 1)[0]
    return dict(re.findall(r"--([\w-]+):\s*(#[0-9A-Fa-f]{6});", block))


# -- doctor's row -------------------------------------------------------------------------


def theme_row(
    manifest: Manifest, extensions: Callable[[Path], Sequence[str] | None]
) -> tuple[str, bool, str] | None:
    """`docs theme` for `doctor`: how the theme stands and which lines
    ``conf.py`` lacks, or ``None`` where there is no docs project to carry it.
    ``extensions`` reads the ones a ``conf.py`` loads.

    It passes when the theme is current or changed by the project, and
    ``conf.py`` has its lines. The look stops nothing, so the composition root
    shows a row that does not pass as a warning.
    """
    srcdir = srcdir_of(manifest) if manifest.get("docs.format") == "sphinx" else None
    if srcdir is None or not (srcdir / "conf.py").is_file():
        return None
    found = theme_state(srcdir)
    if found.state == ABSENT:
        return ("docs theme", False, found.describe())
    conf = srcdir / "conf.py"
    missing = missing_conf_lines(conf, extensions(conf))
    said = found.describe()
    if missing:
        said += "; conf.py lacks " + ", ".join(line.split(" = ", 1)[0] for line in missing)
    return ("docs theme", found.state in (CURRENT, CHANGED) and not missing, said)
