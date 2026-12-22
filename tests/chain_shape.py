"""What a test reads of a chain ledger that follows one start (ADR-046 D8).

Since version 2 the ledger, the phone's read and the Chain screen hold lists. A
test written for one start reads that one through these, and a second start
where it expects one fails here.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any


def only(found: list | None) -> Any:
    """The one of a list, ``None`` for an empty one."""
    found = found or []
    assert len(found) <= 1, f"one was expected, {len(found)} are there: {found}"
    return found[0] if found else None


def as_one(state: Mapping[str, Any]) -> dict[str, Any]:
    """A project's state with its one start and its one landed window."""
    return {**state, "current": only(state.get("current")), "landed": only(state.get("landed"))}


def now_card(screen: Mapping[str, Any]) -> Any:
    """The Chain screen's one Now card, ``None`` without one."""
    return only(screen["now_cards"]["cards"])
