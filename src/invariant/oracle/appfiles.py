"""The app's built files, and how each may be served (ADR-045 D1, I4, I27C).

``npm run build`` in ``oracle-app/`` leaves plain files in the package,
``data/oracle_app/``, with a ``build.json`` that lists them: the digest of
what they were made from, the plug-ins built in, each page with its security
policy, and each file with its type and whether its name changes with its
content. :class:`AppFiles` is that list with the files' bytes.

**Everything is read once, when the web agent starts.** A path is then looked
up among the names in the list and never opened, so nothing outside it can be
asked for, however the path is written; and a build made while the agent runs
cannot mix with the one it serves (the agent starts again on it: the stamp of
``oracle/build`` covers ``data/``). The whole app is a few megabytes. A listed name that
leads out of the folder, through ``..`` or a link, makes the build unreadable.

**A file goes out compressed to whoever takes that.** It is the same bytes for
everybody and holds nothing of the Mac's, so its length gives nothing away; an
answer that is made for one device is another matter, and none of this module's.
The shorter form is made when the file is first asked for, and kept
(:attr:`AppFile.packed`, DEC_ADR_050_I6).

A page is served under its own policy. Everything else, a page's scripts and
styles too, carries :data:`NOTHING`: a policy is only read where the file is
opened by itself, and there it should do nothing.
"""

from __future__ import annotations

import json
import sys
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from ..core.errors import InvariantError
from ..core.manifest import DATA_DIR
from .exchange import PACKED_FROM, gzipped
from .routes import decoded

#: Where the build is kept in the package.
FOLDER = DATA_DIR / "oracle_app"
RECORD = "build.json"

#: The one layout of ``build.json`` this module reads, and the address its
#: pages were built for: the front, so nothing stands before a path (ADR-045 I27C).
FORMAT = 2
BASE = ""

#: The page the build has for an address that is none.
MISSING = "404.html"

#: The policy of what is no page: it may load, run and be framed by nothing.
NOTHING = "default-src 'none'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'"

#: The most a compressed file may keep of its length to be worth it. A picture or a typeface is
#: compressed already and keeps nearly all, so no list of types has to say which are.
WORTH = 0.9


class AppFilesError(InvariantError):
    """The build in the package is not one this version can serve."""


@dataclass(frozen=True)
class AppFile:
    """One file as it is served. ``keep``: its name changes with its content,
    so a browser may keep it for good. ``framed``: a page of the app's own may
    show it in a frame, which its policy then says too (ADR-045 I21)."""

    body: bytes
    type: str
    policy: str
    keep: bool
    framed: bool = False

    @property
    def packed(self) -> bytes | None:
        """The same content compressed, or ``None`` where that would bring too little. Kept from the
        first asking on. Two that ask first at once both make it, and the same, and one of them stays.
        Nobody waits for another: up to Python 3.11 ``cached_property`` has one lock for all files."""
        kept = vars(self)
        if "_packed" not in kept:
            kept.setdefault("_packed", self._made_shorter())
        return kept["_packed"]

    def _made_shorter(self) -> bytes | None:
        if len(self.body) < PACKED_FROM:
            return None
        shorter = gzipped(self.body)
        return shorter if len(shorter) <= WORTH * len(self.body) else None


class AppFiles:
    """One build of the app: its digest, its plug-ins, and its files by name."""

    def __init__(self, digest: str, plugins: tuple[str, ...], files: Mapping[str, AppFile],
                 pages: Mapping[str, str]) -> None:
        self.digest = digest
        self.plugins = plugins
        self._files = dict(files)
        #: Each page's address below the front and the file it is.
        self._pages = dict(pages)

    @classmethod
    def read(cls, folder: Path) -> AppFiles:
        """The build in ``folder``; :class:`AppFilesError` when it is not whole."""
        try:
            return cls._read(folder)
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
            raise AppFilesError(f"the app's build cannot be read: {type(exc).__name__}: "
                                f"{exc}") from exc

    @classmethod
    def _read(cls, folder: Path) -> AppFiles:
        record = json.loads((folder / RECORD).read_text("utf-8"))
        if record["format"] != FORMAT or record["base"] != BASE:
            raise ValueError(f"format {record['format']!r} at {record['base']!r}")
        pages = {_name(name) if name else "": (_name(page["file"]), _header(page["policy"]))
                 for name, page in record["pages"].items()}
        policies = dict(pages.values())
        framed = {page["file"] for page in record["pages"].values() if page.get("framed") is True}
        files = {_name(name): _file(folder, name, row, policies.get(name), name in framed)
                 for name, row in record["files"].items()}
        for file, _ in pages.values():
            if file not in files:
                raise ValueError(f"the page {file} is not among the files")
        return cls(_header(record["digest"]), tuple(_header(p) for p in record["plugins"]),
                   files, {name: file for name, (file, _) in pages.items()})

    def at(self, path: str) -> AppFile | None:
        """What is at ``path``, an address without its first stroke, or
        ``None``. A page answers with and without a slash at its end."""
        if path == "":
            return self._page("")
        parts = decoded(path.removesuffix("/"))
        if parts is None:
            return None
        name = "/".join(parts)
        return self._page(name) or (None if path.endswith("/") else self._files.get(name))

    def _page(self, name: str) -> AppFile | None:
        file = self._pages.get(name)
        return self._files[file] if file is not None else None

    @property
    def missing(self) -> AppFile | None:
        """The build's own page for an address that is none, if it has one."""
        return self._files.get(MISSING)


def built_in(folder: Path = FOLDER) -> tuple[str, ...]:
    """The plug-ins of the built app by its record alone, for who serves none of its files;
    empty where there is no app or its record cannot be read."""
    try:
        return tuple(map(str, json.loads((folder / RECORD).read_text("utf-8"))["plugins"]))
    except (OSError, ValueError, KeyError, TypeError):
        return ()


def _name(name: str) -> str:
    """A listed file's name, which is a plain path below the folder."""
    if "%" in name or decoded(name) != tuple(name.split("/")):
        raise ValueError(f"{name!r} is no name of a file")
    return name


def _header(value: Any) -> str:
    """A text that may stand in a header: printable, on one line."""
    if not isinstance(value, str) or not value.isascii() or not value.isprintable() or not value:
        raise ValueError(f"{value!r} is no header's value")
    return value


def _file(folder: Path, name: str, row: Mapping[str, Any], policy: str | None,
          framed: bool) -> AppFile:
    path = folder / name
    if path.resolve() != folder.resolve() / name:
        raise ValueError(f"{name} leads somewhere else")
    # A page is never kept: it names the files that are. A frame names none, and
    # its own name comes from its content.
    keep = row["keep"] is True and (policy is None or framed)
    return AppFile(path.read_bytes(), _header(row["type"]), policy or NOTHING, keep, framed)


def _say(text: str) -> None:
    print(text, file=sys.stderr, flush=True)


def shipped(folder: Path = FOLDER, say: Callable[[str], None] = _say) -> AppFiles | None:
    """The build in the package, or ``None`` where there is none to serve.

    Why there is none is said to the web agent's log. The old page, which needs no
    build, then stands at the front in the app's place.
    """
    if not (folder / RECORD).is_file():
        say("the app was never built here, so the old page stands in its place")
        return None
    try:
        return AppFiles.read(folder)
    except AppFilesError as exc:
        say(f"{exc}; the old page stands in its place until the app is built again")
        return None
