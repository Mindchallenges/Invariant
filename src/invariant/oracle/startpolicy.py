"""What follows from who made a chained start (ADR-038 D21).

The chain ledger's ``by`` names a start's maker. What differs between makers
is one entry of :data:`STARTERS`, which ``oracle/chainstep`` reads where it
follows a start, launches one, and settles one that did not come up; it never
asks which maker it holds. A new maker is a new entry. A ``by`` that is
missing or unknown, from an older or a newer ledger, reads as
:data:`UNKNOWN_STARTER`: left to its launcher, let go, never failed.

Pure data: no ledger, clock or setting is read here.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any

#: Who made a start (ADR-038 D4): the watcher, the user, a finished session.
BY_ORACLE = "oracle"
BY_USER = "user"
BY_SESSION = "session"

#: Why a start did not come up. A failed entry carries one in a committed
#: record, so none quotes a path or a launcher's message: that detail is in the
#: ledger, which is machine-local.
LAUNCH_FAILED = "the launch failed"
INTERRUPTED = "the launch was interrupted"
NEVER_BOUND = "its window never bound an invariant session, and its launcher is gone"
#: A window left open that never bound (ADR-042 D9's words).
UNBOUND = "unbound, needs attention: its window is open and never started its session"


@dataclass(frozen=True)
class StartPolicy:
    """One maker's entry; the defaults are the cautious ones."""

    #: Whether an unbound start is left to the process that launched it, while
    #: that process lives.
    waits_for_launcher: bool = True
    #: After how many bind waits (``oracle.chain.bind_wait``) a window that is
    #: open and unbound ends the start; ``None`` never does.
    bind_waits: int | None = None
    #: The starts an entry is given before it fails, by the reason they did not
    #: come up. A reason not named lets the start go and fails nothing (D7).
    starts: Mapping[str, int] = field(default_factory=dict)
    #: Whether an entry failed so counts towards the bound an idle chain's own
    #: starts stop at.
    counts: bool = False

    def why_failed(self, why: str) -> str:
        """The reason an entry failed for ``why`` carries: its own words, or how
        many starts it was given."""
        given = self.starts.get(why, 1)
        return why if given == 1 else f"{given} starts of it did not come up"


UNKNOWN_STARTER = StartPolicy()
STARTERS: Mapping[str, StartPolicy] = {
    # ADR-038 ruling 1: the user sees the launch fail, and starts it again
    BY_USER: StartPolicy(starts={LAUNCH_FAILED: 1}),
    # the hand-over makes its own second launch and fails the entry (D3)
    BY_SESSION: StartPolicy(),
    # ruling 16: its launcher is the watcher, which waits for nothing and
    # always lives; a second window beside an open one would do the work twice
    BY_ORACLE: StartPolicy(
        waits_for_launcher=False, bind_waits=2, counts=True,
        starts={LAUNCH_FAILED: 2, INTERRUPTED: 2, NEVER_BOUND: 2, UNBOUND: 1}),
}


def policy_of(start: Mapping[str, Any]) -> StartPolicy:
    """The entry of the maker ``start`` names, else the cautious one."""
    by = start.get("by")
    return STARTERS.get(by, UNKNOWN_STARTER) if isinstance(by, str) else UNKNOWN_STARTER
