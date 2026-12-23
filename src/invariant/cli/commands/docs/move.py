"""``invariant docs move``'s handler (ADR-047 D6, D11).

It hands the plan's path to the runner it is given, prints what was written
and what is owed next, and answers the exit status. A plan that cannot be
carried out is refused by the runner, with nothing written. The composition
root injects the runner (the pages domain's ``move_pages``) and the output
function (``patterns.rst#enterprise.dependency-injection``), so this module
imports no host code.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Any

from .written import written_lines


def move_command(
    args: Any,
    *,
    run: Callable[[str, bool], Mapping[str, Any]],
    emit: Callable[[Any, Any, str], int],
) -> int:
    """Move the pages ``args.plan`` names, or with ``--dry-run`` say what that
    would write."""
    changes = run(args.plan, bool(args.dry_run))
    lines = written_lines(changes, verbose=bool(getattr(args, "verbose", False)))
    return emit(args, changes, "\n".join(lines))
