"""``invariant queue parts``: what an entry's work changes (ADR-046 D2).

It reads the arguments together, asks the use case it is handed to write them, and
prints what the entry says now with what the check said of each part. ``queue add``
reads ``--parts``, ``--unknown`` and ``--why`` through :func:`said_changes` too, and
``queue list`` shows them in :func:`changes_words`. The composition root injects the
use case, the error to refuse with and the output function
(``patterns.rst#enterprise.dependency-injection``), so this module imports no host code.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from typing import Any, Protocol


class Queue(Protocol):
    """What this command asks of the queue's use case."""

    #: What the last edit said besides its result.
    told: list[str]

    def declare(self, entry_id: str, parts: Sequence[str] | None = None,
                unknown: str | None = None) -> Any: ...


def said_changes(args: Any, refuse: Callable[[str], Exception]) -> tuple[Any, Any]:
    """``(parts, why)`` as the arguments give them: the parts, or why nobody can say
    them, or neither. Two at once, or one half of ``--unknown --why``, is refused."""
    if args.unknown and args.why is None:
        raise refuse("--unknown takes --why \"<one line>\": why nobody can say what it changes")
    if args.why is not None and not args.unknown:
        raise refuse("--why goes with --unknown: it says why nobody can say the parts")
    if args.parts and args.unknown:
        raise refuse("name one of the two, the parts or --unknown --why; not both")
    return args.parts or None, args.why


def parts_command(args: Any, *, queue: Queue, refuse: Callable[[str], Exception],
                  after: Callable[[], None], emit: Callable[[Any, Any, str], int]) -> int:
    """Replace what entry ``args.entry`` says it changes, or forget it with ``--clear``."""
    if sum((bool(args.parts), bool(args.unknown), bool(args.clear))) > 1:
        raise refuse("name only one of the three: the parts, --unknown --why, or --clear")
    parts, why = said_changes(args, refuse)
    if not (parts or why is not None or args.clear):
        raise refuse("name what the entry changes, or give --unknown --why, or --clear")
    entry = queue.declare(args.entry, parts=parts, unknown=why)
    after()
    if entry.parts:
        said = f"{entry.id} changes {', '.join(entry.parts)}"
    elif entry.looked:
        said = f"{entry.id}: nobody can say what it changes: {entry.looked}"
    else:
        said = f"{entry.id} has not said what it changes"
    return emit(args, {"entry": entry.to_dict(), "told": list(queue.told)},
                "\n".join([said, *queue.told]))


def changes_words(entry: Any) -> str:
    """`` (parts a, b)`` or `` (parts not known: why)``; nothing where nothing was said."""
    if entry.parts:
        return f" (parts {', '.join(entry.parts)})"
    return f" (parts not known: {entry.looked})" if entry.looked else ""
