"""``invariant docs theme``'s handler (ADR-047 D5).

It writes the look of the documents into the docs project, or with ``--check``
says how the copy there stands and writes nothing, and either way names the
lines ``conf.py`` lacks, which it never edits. It answers the exit status: 1
where the copy is not current, else 0. The composition root injects the docs
project's source directory, what knows the theme (``domains/doctheme``), what
reads the extensions of a ``conf.py`` and the output function
(``patterns.rst#enterprise.dependency-injection``), so this module imports no
host code.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any, Protocol

#: The exit status where the theme in the project is not the one shipped.
EXIT_NOT_CURRENT = 1


class Theme(Protocol):
    """What this command asks of the theme."""

    def theme_state(self, srcdir: Path) -> Any: ...
    def write_theme(self, srcdir: Path, *, force: bool = False) -> Any: ...
    def missing_conf_lines(
        self, conf: Path, extensions: Sequence[str] | None
    ) -> tuple[str, ...]: ...


def theme_command(
    args: Any,
    *,
    srcdir: Path,
    theme: Theme,
    extensions: Callable[[Path], Sequence[str] | None],
    out: Callable[[Any, Any, str], int],
) -> int:
    """Write the theme into ``srcdir``, or with ``args.check`` only say how it
    stands. A file the project changed is kept and named, and is not current,
    until ``args.force`` writes invariant's version over it."""
    done = None
    if not getattr(args, "check", False):
        done = theme.write_theme(srcdir, force=bool(getattr(args, "force", False)))
    state = theme.theme_state(srcdir)
    conf = srcdir / "conf.py"
    missing = theme.missing_conf_lines(conf, extensions(conf))
    payload = {
        "state": state.state,
        "changed": list(state.changed),
        "behind": list(state.behind),
        "written": [] if done is None else list(done.written),
        "kept": [] if done is None else list(done.kept),
        "removed": [] if done is None else list(done.removed),
        "conf_lines_missing": list(missing),
    }
    out(args, payload, theme_text(state, done, missing))
    return 0 if state.current else EXIT_NOT_CURRENT


def theme_text(state: Any, done: Any, missing: tuple[str, ...]) -> str:
    """What was written, how the theme stands, and the lines to add by hand."""
    lines = []
    for word, names in (
        () if done is None else (("wrote", done.written), ("removed", done.removed))
    ):
        lines += [f"{word}  {name}" for name in names]
    lines.append(f"the theme is {state.describe()}")
    if missing:
        lines += ["conf.py is yours and lacks these lines; add them:", "", *missing]
    return "\n".join(lines)
