"""``invariant docs decision split``'s handler (ADR-047 D7, D11).

It hands the records it is given, or every one over the page limit, to the
runner, prints what was written and what is owed next, and answers the exit
status. The composition root injects the runner (the pages domain's
``split_records``) and the output function
(``patterns.rst#enterprise.dependency-injection``), so this module imports no
host code.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from typing import Any

from .written import written_lines


def split_command(
    args: Any,
    *,
    run: Callable[[Sequence[str], bool, bool], Mapping[str, Any]],
    emit: Callable[[Any, Any, str], int],
) -> int:
    """Cut the records ``args.records`` names, or with ``--all`` every record
    that is too long, each into its page and a folder beside it."""
    changes = run(tuple(args.records), bool(args.all), bool(args.dry_run))
    lines = written_lines(changes, verbose=bool(getattr(args, "verbose", False)))
    return emit(args, changes, "\n".join(lines))
