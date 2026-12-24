"""Every setting, described once: what the page, the command, the hook and the
landing ask (ADR-045 D5, D8, I16).

Five questions, each a pure function of values the caller gives:

- which entry a key has (:func:`find`);
- where a change of its value leads, looser or tighter (:func:`compare`);
- whether that change is locked (:func:`locked`);
- what can go wrong with it, where it is dangerous (:func:`warning`);
- how a value reads in words (:func:`in_words`).

The descriptions are data, ``data/settings/catalogue.yaml``. This module reads
no project, no user file and no host: what a comparison needs from those is
handed in as :class:`Facts`. A Facade (``patterns.rst#gof.facade``) over its
three parts, ``core/settings_catalogue``, ``core/settings_orders`` and
``core/settings_words``, each of which changes for a reason of its own; the
lock and the warning, which stand on top of a comparison, live here.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Any

from . import settings_orders, settings_words
from .errors import ManifestError
from .settings_catalogue import Catalogue, Entry, Found, load
from .settings_orders import (
    NO_FACTS,
    Comparison,
    Direction,
    Facts,
    canonical,
    checks_of,
)

__all__ = [
    "NO_FACTS", "Catalogue", "Comparison", "Direction", "Entry", "Facts", "Found",
    "canonical", "catalogue", "checks_of", "compare", "find", "in_words", "locked", "warning",
]

#: Each lock as a Specification (``patterns.rst#domain.specification``): does a
#: change that leads there ask for the passkey? ``none`` never does, because
#: what carries it is never set (:attr:`Entry.settable`).
_LOCKS: Mapping[str, Callable[[Comparison], bool]] = {
    "free": lambda change: False,
    "looser": lambda change: change.looser,
    "always": lambda change: change.direction is not Direction.SAME,
    "none": lambda change: False,
}


def catalogue() -> Catalogue:
    """Every setting, in the order the screen shows them."""
    return load()


def find(key: str) -> Found:
    """The entry ``key`` has. Refused where it has none: a key nobody
    described has no lock either, and must not pass for a free one."""
    found = catalogue().find(key)
    if found is None:
        raise ManifestError(f"{key} is not a setting the catalogue describes")
    return found


def compare(key: str, before: Any, after: Any, facts: Facts = NO_FACTS) -> Comparison:
    """Where the change of ``key`` from ``before`` to ``after`` leads."""
    return settings_orders.compare(find(key), before, after, facts)


def locked(key: str, before: Any, after: Any, facts: Facts = NO_FACTS) -> bool:
    """Does this change ask for the user's passkey, or their word at the Mac?"""
    return _asks(find(key), before, after, facts)


def _asks(found: Found, before: Any, after: Any, facts: Facts) -> bool:
    return _LOCKS[found.entry.lock](settings_orders.compare(found, before, after, facts))


def warning(key: str, before: Any, after: Any, facts: Facts = NO_FACTS) -> str | None:
    """What can go wrong with this change, in one sentence, or ``None``
    (ruling 34).

    Only a change that asks has one, since it is said above the passkey. The
    value's own warning comes before the setting's; a family changed whole
    gives that of its first part that has one.
    """
    return _warning(find(key), before, after, facts)


def _warning(found: Found, before: Any, after: Any, facts: Facts) -> str | None:
    entry = found.entry
    if entry.family and found.part is None:
        said = (_warning(*part, facts) for part in settings_orders.parts(
            found, before, after, facts))
        return next((text for text in said if text), None)
    if not _asks(found, before, after, facts):
        return None
    if after is None or after == {}:
        # Nothing set is no other value, so the setting's own does not fit it.
        return entry.unset.warns if entry.unset is not None else None
    choice = settings_orders.choice_of(found, after, facts)
    return choice.warns if choice is not None and choice.warns else entry.warns


def in_words(key: str, value: Any, facts: Facts = NO_FACTS) -> str:
    """``value`` as the user reads it."""
    return settings_words.in_words(find(key), value, facts)
