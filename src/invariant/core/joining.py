"""Which queued entries could be one session, and joining them (ADR-046 D23).

Entries that share most of what they change would run one after the other in a batch, each
reading the documents, being judged and landing for itself. :func:`offers` names them;
:func:`join` makes them one entry, whose session does the work of all, one after the other in one
worktree. It is never done without the user's yes, which whoever calls asks for.

Pure: a queue in memory, no file and no question. Which files are common is handed in.
"""

from __future__ import annotations

from collections.abc import Container, Sequence
from dataclasses import dataclass
from typing import Any

from .errors import UsageError
from .parts import Common, overlap
from .queue import (
    DONE,
    PROPOSE,
    QUEUED,
    WAITS_ON,
    Entry,
    Link,
    Queue,
    carried_reason,
    is_entry_id,
    loop_through,
    loop_words,
)


@dataclass(frozen=True)
class Offer:
    """Entries that could be one session, the uppermost first, and what they share
    (``patterns.rst#domain.value-object``)."""

    entries: tuple[str, ...]
    refs: tuple[str, ...]
    shared: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        return {"entries": list(self.entries), "refs": list(self.refs),
                "shared": list(self.shared)}


def offers(queue: Queue, common: Common, unproven: Container[str] = ()) -> list[Offer]:
    """The queued entries that share most of their parts with an upper one: more than half of
    what the one that names fewer changes. Each entry is in one offer at most."""
    free = [e for e in queue.entries if e.parts and not why_apart(e, unproven)]
    found = []
    while free:
        first = free.pop(0)
        shares = [(e, shared) for e in free if (shared := _mostly(first, e, common))
                  and not _loop(queue, [first, e])]
        if shares:
            free = [e for e in free if all(e is not taken for taken, _ in shares)]
            found.append(Offer(
                (first.id, *(e.id for e, _ in shares)), (first.ref, *(e.ref for e, _ in shares)),
                tuple(dict.fromkeys(part for _, shared in shares for part in shared))))
    return found


def _mostly(one: Entry, other: Entry, common: Common) -> tuple[str, ...]:
    shared = overlap(one.parts or (), other.parts or (), common)
    fewer = min(len(one.parts or ()), len(other.parts or ()))
    return shared if len(shared) * 2 > fewer else ()


def why_apart(entry: Entry, unproven: Container[str] = ()) -> str | None:
    """Why ``entry`` cannot be joined with any other, or ``None``."""
    return next((why for why, holds in (
        (f"is {entry.state}: only queued entries are joined", entry.state != QUEUED),
        ("is a proposal, which only you start", entry.mode == PROPOSE),
        ("continues a session", bool(entry.resumes)),
        ("has a model of its own", bool(entry.model)),
        ("has an effort of its own", bool(entry.effort)),
        ("has a route of its own", bool(entry.methodology)),
        ("is a bug that is proven first, in a session of its own", entry.ref in unproven),
    ) if holds), None)


def join(queue: Queue, ids: Sequence[str], unproven: Container[str] = ()) -> Entry:
    """Make the entries ``ids`` one: the uppermost, with the parts and the waits of all and a
    line for each other one. Those are done, their rest carried by it, so a wait on one follows
    to it. A refusal changes nothing."""
    wanted = {queue.find(e).id for e in ids}
    if len(wanted) < 2:
        raise UsageError("name at least two entries to join; nothing was written")
    entries = [e for e in queue.entries if e.id in wanted]
    for entry in entries:
        why = why_apart(entry, unproven)
        if why is not None:
            raise UsageError(f"{entry.id} {entry.ref} {why}. Nothing was written")
    closes = _loop(queue, entries)
    if closes:
        raise UsageError(f"joining {', '.join(e.id for e in entries)} {closes}. "
                         f"Nothing was written")
    first, *others = entries
    first.waits_on = _waits(entries) or None
    if all(e.parts for e in entries):
        first.parts = list(dict.fromkeys(p for e in entries for p in e.parts or ()))
    else:
        # What one of them did not say, or cannot, is not said of the whole.
        first.parts, first.looked = None, next((e.looked for e in entries if e.looked), None)
    for entry in others:
        first.joined = [*(first.joined or ()), *(
            {k: v for k, v in (("entry", entry.id), ("ref", entry.ref), ("brief", entry.brief))
             if v},), *(entry.joined or ())]
        entry.joined = None
        queue.mark(entry.id, DONE, reason=carried_reason([first.id]))
    return first


def _waits(entries: Sequence[Entry]) -> list[str]:
    """What all of them wait for beside each other."""
    own = {e.id for e in entries} | {e.ref for e in entries} | {e.serves for e in entries}
    return [w for w in dict.fromkeys(w for e in entries for w in e.waits_on or ())
            if w not in own]


def _loop(queue: Queue, entries: Sequence[Entry]) -> str | None:
    """The loop of waits joining ``entries`` would close, in words, or ``None``."""
    first, *others = entries
    trial = Queue(entries=[Entry.from_dict(e.to_dict()) for e in queue.entries], next=queue.next)
    for entry in others:
        trial.mark(entry.id, DONE, reason=carried_reason([first.id]))
    links = [Link(first.id, WAITS_ON, w) for w in _waits(entries) if is_entry_id(w)]
    trial.find(first.id).waits_on = [link.target for link in links] or None
    found = loop_through(trial, first.id)
    return loop_words(trial, found, first.id) if found else None
