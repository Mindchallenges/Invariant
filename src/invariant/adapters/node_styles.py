"""The files a style sheet brings in, for the ``imports`` engine
(DEC_ADR_045_I4B).

CSS has three ways to name another file: ``@import``, CSS Modules' ``from
"..."`` (``composes`` and ``@value``) and ``url(...)``. :func:`style_references`
reads a sheet far enough to tell those from a comment and from a string that
only says something, and looks for each beside the sheet, as CSS does, before
it asks the nearest ``tsconfig.json`` and then takes a bare name for a
package's.

It fails closed: a sheet with a comment, a string or a ``url(`` that never
ends, and one that names a file that is not there, is unanswerable. SCSS and
Less are other languages and are not read.
"""

from __future__ import annotations

import posixpath
import re
from collections.abc import Iterator
from pathlib import Path

from .base import Reference
from .node_imports import SCHEME, Resolver, package_of

STYLE_SUFFIX = ".css"

_STRING = r"""(?:"(?:\\.|[^"\\\n\r\f])*"|'(?:\\.|[^'\\\n\r\f])*')"""
_TOKEN = re.compile(rf"""
    (?P<passed>/\*.*?\*/|\s+)
  | url\(\s*(?:(?P<quoted>{_STRING})|(?P<bare>(?:\\.|[^\s"'()\\])*))\s*\)
  | (?P<unread>/\*|url\()
  | (?P<string>{_STRING})
  | (?P<torn>["'])
  | (?P<word>@?[\w-]+)
  | .
""", re.VERBOSE | re.DOTALL | re.IGNORECASE)


def style_references(path: Path, relative: Path, root: Path) -> list[Reference] | None:
    """Every project file the sheet ``relative`` brings in, and every package;
    ``None`` where that cannot be told."""
    try:
        text = Path(path).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError, ValueError):
        return None
    lines = text.splitlines()
    folder = Path(relative).parent.as_posix()
    resolver = Resolver(Path(root), folder)
    found: list[Reference] = []
    for named, at, sheet in _named(text):
        if named is None or "\\" in named:
            return None
        named = re.split(r"[?#]", named, maxsplit=1)[0].removeprefix("~")
        if not named or named.startswith("/") or SCHEME.match(named):
            continue
        line = text.count("\n", 0, at) + 1
        beside = posixpath.normpath(posixpath.join(folder, named))
        target = beside if (Path(root) / beside).is_file() else resolver.resolve(named)
        package = package_of(named) if target == "" else None
        if target is None or (package is not None and not sheet):
            return None
        if target:
            found.append(Reference(target, line, lines[line - 1]))
        elif package is not None:
            found.append(Reference.external(package, line, lines[line - 1]))
    return found


def _named(text: str) -> Iterator[tuple[str | None, int, bool]]:
    """Each file the sheet names, where, and whether as a sheet, which alone may
    be a package's; ``None`` for a place that cannot be read to its end."""
    before = ""
    for token in _TOKEN.finditer(text):
        kind = token.lastgroup
        if kind == "passed":
            continue
        if kind in ("unread", "torn"):
            yield None, token.start(), False
        elif kind == "quoted":
            yield token["quoted"][1:-1].strip(), token.start(), before == "@import"
        elif kind == "bare":
            yield token["bare"], token.start(), before == "@import"
        elif kind == "string" and before in ("@import", "from"):
            yield token["string"][1:-1].strip(), token.start(), True
        before = (token["word"] or "").lower()
