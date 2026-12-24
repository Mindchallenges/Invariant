"""Two resolved configurations in, each setting that changed out (ADR-045 I17).

The landing asks it of a change, and the hook of the text an edit would leave:
which settings are others than before, and which of those are locked. Both
values are the resolved ones, since what counts is what holds: taking a tight
value out of a project lets the looser one below it show.

**A value that only follows another is not named.** A check's level that comes
out of the profile, a command that comes out of the language, the queue that
lies where the backlog does: none is set by a level of the configuration, so
the change is the profile's, the language's, the backlog's. Every key that a
level sets on either side is named, the user's own file among them.

A pure function of what it is handed, so no pattern is named. It reads no file;
the caller resolves both sides, over the same lower levels.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, Protocol

from . import settings
from .errors import ManifestError
from .settings import Comparison, Direction, Facts, Found


class Resolved(Protocol):
    """What the walk needs of a configuration; ``Manifest`` is one. It names no
    pattern: it is a view of that value, and neither translates nor varies it."""

    data: dict[str, Any]
    provenance: dict[str, str]

    def set_by_configuration(self, dotted: str) -> bool: ...


@dataclass(frozen=True)
class Change:
    """One setting that is another than before (Value Object)."""

    #: The setting's key, a family's with its part.
    key: str
    found: Found
    was: Any
    becomes: Any
    comparison: Comparison
    #: Does it need the user's word?
    locked: bool


def changed(before: Resolved, after: Resolved, facts: Facts) -> list[Change]:
    """Every setting that changes from ``before`` to ``after``, in the order
    the screen shows them. A key nobody describes is one nothing reads."""
    for side in (before, after):
        _refuse_escapes(side)
    changes = []
    for key, found in _set_keys(before, after).items():
        was, becomes = value_of(before, found), value_of(after, found)
        comparison = settings.compare(key, was, becomes, facts)
        if comparison.direction is not Direction.SAME:
            changes.append(Change(key, found, was, becomes, comparison,
                                  settings.locked(key, was, becomes, facts)))
    order = {entry.key: place for place, entry in enumerate(settings.catalogue())}
    return sorted(changes, key=lambda change: order[change.found.entry.key])


def locked(before: Resolved, after: Resolved, facts: Facts) -> list[Change]:
    """Those of :func:`changed` that need the user's word."""
    return [change for change in changed(before, after, facts) if change.locked]


def _refuse_escapes(side: Resolved) -> None:
    """A value from the environment stands in front of the configured one, so
    a change under it would not be seen."""
    if any(source.startswith("env:") for source in side.provenance.values()):
        raise ManifestError(
            "a configuration resolved with the environment's own values cannot be compared: "
            "they stand in front of what is configured. Resolve it without them")


def _set_keys(before: Resolved, after: Resolved) -> dict[str, Found]:
    """The settings a level of the configuration sets on either side.

    Asked of the provenance and not of the values: an empty block that was set
    has no value of its own to walk, and taking it out can change what holds.
    """
    found: dict[str, Found] = {}
    for side, other in ((before, after), (after, before)):
        for dotted in side.provenance:
            if not side.set_by_configuration(dotted):
                continue
            hit = settings.catalogue().find(dotted)
            if hit is None:
                continue
            if hit.entry.family:
                if hit.part is None or any(
                        isinstance(value_of(one, hit), Mapping) for one in (side, other)):
                    continue  # the block around its parts, each of which is here itself
                found.setdefault(dotted, hit)
            else:
                found.setdefault(hit.entry.key, settings.find(hit.entry.key))
    return found


def value_of(side: Resolved, found: Found) -> Any:
    """What holds for a setting in a resolved configuration."""
    node: Any = side.data
    for step in found.entry.base.split("."):
        node = node.get(step) if isinstance(node, Mapping) else None
    if not found.entry.family or found.part is None:
        return node
    if not isinstance(node, Mapping):
        return None
    if found.part in node:  # a check's own name has a dot in it
        return node[found.part]
    for step in found.part.split("."):
        node = node.get(step) if isinstance(node, Mapping) else None
    return node
