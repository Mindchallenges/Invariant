"""``invariant queue join``: entries that share most of what they change, as one session (ADR-046 D23).

Without an entry it names the offers and writes nothing. With entries it says what joining them comes
to, has the user asked and joins them. The composition root injects the use case, the confirmation and
the output function (``patterns.rst#enterprise.dependency-injection``), so this module imports no host
code.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from typing import Any, Protocol

#: The command as a signed plan names it, and the page's card for it.
COMMAND = "queue join"


class Joins(Protocol):
    """What this command asks of the queue's use case."""

    def offers(self) -> Sequence[Any]: ...

    def join(self, entry_ids: Sequence[str], *, check: bool = False) -> Any: ...


def join_command(
    args: Any, *, queue: Joins,
    confirm: Callable[[list[str], dict[str, Any], str], Mapping[str, Any] | None],
    after: Callable[[], None], emit: Callable[[Any, Any, str], int],
) -> int:
    """Name what could be joined, or join ``args.entries`` once the user said yes."""
    if not args.entries:
        found = [offer.to_dict() for offer in queue.offers()]
        return emit(args, {"offers": found}, "\n".join(map(_offer_words, found)) or (
            "no queued entries share most of what they change"))
    would = queue.join(args.entries, check=True)
    others = [f"{j['entry']} {j['ref']}" for j in would.joined]
    by = confirm(
        [f"{COMMAND}: one session does {would.id} {would.ref} and then, in the same worktree:",
         *(f"  {other}" for other in others),
         "  each keeps its own acceptance; what waits for one of them waits for the session"],
        {"entry": would.id, "joined": [j["entry"] for j in would.joined]},
        f"Make these {len(others) + 1} entries one session?")
    if by is None:
        return 1
    entry = queue.join(args.entries)
    after()
    return emit(args, {"entry": entry.to_dict(), "joined": [j["entry"] for j in entry.joined],
                       "written": True, "signed": by.get("record")},
                f"{entry.id} {entry.ref} is one session with {', '.join(others)}")


def _offer_words(offer: Mapping[str, Any]) -> str:
    named = ", ".join(f"{e} {r}" for e, r in zip(offer["entries"], offer["refs"], strict=True))
    return (f"{named} share most of what they change ({', '.join(offer['shared'])}). One session "
            f"could do them one after the other: invariant queue join {' '.join(offer['entries'])}")


def joined_words(entry: Any) -> str:
    """`` (with Q7 Parts, Q8 Rules)``: whose work the entry's session does too."""
    named = ", ".join(f"{j['entry']} {j['ref']}" for j in entry.joined or ())
    return f" (with {named})" if named else ""
