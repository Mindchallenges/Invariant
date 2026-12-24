"""What a refusal of a locked change says (ADR-045 D7, I17).

The landing (``core/settings_landing``) and the edit hook
(``core/settings_edit``) name a loosened setting the same way, with both
values, and give the same line that settles it with the user's word. Both ask
here. An :class:`Answer` is what the rule registry turns into its verdict.

Values in, text out: this module reads nothing and decides nothing.
"""

from __future__ import annotations

import shlex
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from . import settings
from .settings import Facts, Found
from .settings_values import typed
from .settings_walk import Change

#: What a refusal says beside what it names.
LOCKED = (
    "A locked setting gets looser only with the user's word, kept beside the change: their "
    "passkey, or at a terminal of their own a typed yes, with --by <who> and --reason <why> in "
    "place of --to (ADR-045 rulings 4 and 27)."
)


@dataclass(frozen=True)
class Answer:
    """Whether what was asked about may go on, and in which words (Value
    Object, ``patterns.rst#domain.value-object``)."""

    ok: bool
    message: str
    detail: str = ""
    fixes: tuple[str, ...] = ()
    #: False where there was nothing to ask about.
    applies: bool = True


def in_words(change: Change, facts: Facts) -> str:
    """A change in the user's words: the setting and both values."""
    was, becomes = (settings.in_words(change.key, value, facts)
                    for value in (change.was, change.becomes))
    return f"{change.found.name}: {was} -> {becomes}"


def lines_for(changes: Sequence[Change], own: Mapping[str, Any], more: str = "") -> list[str]:
    """The lines that settle ``changes``, one for each; several parts of one
    block share one line, so the user is asked once for them. ``own`` is what
    the level they are written in sets."""
    by_base: dict[str, list[Change]] = {}
    for change in changes:
        entry = change.found.entry
        by_base.setdefault(entry.base if entry.family else change.key, []).append(change)
    lines = []
    for base, parts in by_base.items():
        found = settings.find(base) if len(parts) > 1 else parts[0].found
        lines.append(line_for(found, _at_way(own, found.way), more))
    return list(dict.fromkeys(lines))


def line_for(found: Found, value: Any, more: str = "", to: str = " --to <signer>") -> str:
    """The one line that gives a setting ``value``, with the user's word."""
    entry = found.entry
    if entry.changed_by is not None:
        return entry.changed_by
    said = "--unset" if value is None else shlex.quote(typed(found, value))
    if entry.moves and to:
        to = " --files-moved --by <who> --reason <why>"
    return f"invariant config set {found.key} {said}{more}{to}"


def _at_way(level: Any, way: Sequence[str]) -> Any:
    for step in way:
        level = level.get(step) if isinstance(level, Mapping) else None
    return level
