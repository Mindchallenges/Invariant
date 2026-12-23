"""``invariant docs page new``'s handler (ADR-047 D4, D11).

It hands the level, the title and the group to the runner, prints the page and
the lists it was put in, and says what to write on it. The composition root
injects the runner (the pages domain's ``new_page``) and the output function
(``patterns.rst#enterprise.dependency-injection``), so this module imports no
host code.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Any

from .written import written_lines


def new_command(
    args: Any,
    *,
    run: Callable[[str, str, str | None, bool], Mapping[str, Any]],
    emit: Callable[[Any, Any, str], int],
) -> int:
    """Write a page of the level ``args.level`` titled ``args.title``, in the
    group ``args.group`` where one is given."""
    changes = run(args.level, args.title, args.group, bool(args.dry_run))
    page = next(file for file in changes["written"] if file["kind"] == "page")
    lines = written_lines(changes)
    lines.insert(-1, f"fill in {page['path']}: say what {changes['need_id']} is, and replace "
                     f"its drawing with the real one")
    return emit(args, changes, "\n".join(lines))
