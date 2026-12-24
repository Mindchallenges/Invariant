"""Which entry of a batch starts next, and why not the others (ADR-046 D5, D22, I8).

While a project's tasks run side by side, :func:`choose` walks the batch's own queued entries in
the queue's order and answers the first that can start, a reason for each one passed over, and
whose parts are kept from what stands below. Where none of them can take a free place, a task that
came from the backlog by itself may. :func:`members` says which entries a batch has.

All of it is pure. Whether a part is free is ``core/sharing``'s to say, over a copy of the record:
the walk keeps parts in that copy as it goes, so the next entry is asked against those above it.
It stands beside ``chain.successor`` and is asked in its place while the ledger has a batch.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, field, replace

from ..core.parts import overlap
from ..core.queue import (
    BACKLOG,
    DONE,
    OPEN_STATES,
    PROPOSE,
    QUEUED,
    STARTED,
    Entry,
    Loop,
    Queue,
    Wait,
    carriers_of,
    held_by,
    is_entry_id,
    live_retry,
    loop_document,
    loops,
    waiting,
)
from ..core.sharing import BACKLOG_PLACE, NEEDED_PLACE, Sharing, Taken, TakenUp, Task
from .chain import AUTO, Candidate, ChainSettings, entry_candidate, reproducing

#: Why an entry does not start, the kinds a reader tells apart.
LOOP, WAITS, ALONE, AFTER, LOOKS, TAKEN, KEPT, NEXT = (
    "loop", "waits", "alone", "after", "looks", "taken", "kept", "next")
#: Somebody works on it by hand; did, and that window is gone; its start was refused; it was set
#: aside too often.
BY_HAND, LEFT, REFUSED, SET_ASIDE = "by_hand", "left", "refused", "set_aside"
#: The kinds no start of the batch's own can end: only the user, or work outside it.
STANDING = frozenset({LOOP, WAITS, LEFT, SET_ASIDE})
#: The kinds that keep an entry off for longer than what runs: even one that cannot say its files
#: does not stop the walk then.
_ELSEWHERE = frozenset({LOOP, WAITS, BY_HAND, LEFT, SET_ASIDE, REFUSED})
#: The kinds that end as the batch goes on, by themselves.
PASSING = frozenset({ALONE, AFTER, LOOKS, TAKEN, KEPT, REFUSED, NEXT})
#: The sessions of an entry that may end before they said its files, in one batch.
SILENT_LOOKS = 2

#: The entries a first prompt names that were passed over, before it counts the rest.
NAMED = 3

A_PROPOSAL = "a proposal, which only you start"


@dataclass(frozen=True)
class Board:
    """What the walk looks at (a value)."""

    queue: Queue
    #: The batch's own entries, by id.
    entries: tuple[str, ...]
    #: What the running tasks share, settled, with what their sessions say.
    shared: Sharing
    #: How many places are free.
    places: int
    settings: ChainSettings = field(default_factory=ChainSettings)
    #: Each work item's standing and status, for a wait on one.
    items: Mapping[str, tuple[str, str]] | None = None
    #: The bugs that are proven before they are fixed, with the residue each owes.
    unreproduced: Mapping[str, int] = field(default_factory=dict)
    #: The entries somebody works on in a session of their own (``core/sharing.TakenUp``).
    taken_up: Mapping[str, TakenUp] = field(default_factory=dict)
    #: What refused the start of an entry since the queue was last looked at.
    refused: Mapping[str, str] = field(default_factory=dict)
    #: How many of an entry's looks were set aside without an answer.
    set_aside: Mapping[str, int] = field(default_factory=dict)
    now: float = 0.0


@dataclass(frozen=True)
class Held:
    """Why one entry does not start (a value)."""

    kind: str
    why: str
    #: What the user can do about it, for the user's eyes only: no agent is told it.
    do: str = ""
    #: Whether its parts are kept from the entries below it.
    keeps: bool = True
    #: The parts somebody else has.
    parts: tuple[str, ...] = ()


@dataclass(frozen=True)
class Passed:
    """An entry that does not start now, and why (a value)."""

    entry: str
    ref: str
    kind: str
    #: Why, with what the user can do about it.
    why: str
    parts: tuple[str, ...] = ()
    #: The reason alone, as the first prompt of an entry that goes ahead has it.
    reason: str = ""


@dataclass(frozen=True)
class Choice:
    """What a walk came to (a value)."""

    candidate: Candidate | None = None
    #: The batch's own that do not start now, in the queue's order.
    passed: tuple[Passed, ...] = ()
    #: Whose parts are kept, each with its place in the walk.
    kept: Mapping[str, int] = field(default_factory=dict)
    #: Whether the candidate came from the backlog, to fill a free place.
    fills: bool = False


@dataclass(frozen=True)
class Members:
    """What a batch has (a value): its entries in the queue's order, those of them that joined
    because another waits for them, and what was left out, ``(entry, ref, why)``."""

    entries: tuple[str, ...] = ()
    joined: tuple[str, ...] = ()
    left_out: tuple[tuple[str, str, str], ...] = ()


# -- a place in the walk ----------------------------------------------------------------


def place(queue: Queue, entry_id: str, own: Iterable[str]) -> int:
    """Where ``entry_id`` stands in the walk: the batch's own at their place on the queue,
    everything else, the backlog's, behind them in the same order."""
    at = queue.entries.index(queue.find(entry_id)) + 1
    return at if entry_id in own else BACKLOG_PLACE + at


def kept_task(queue: Queue, entry_id: str, at: float) -> Task:
    """What is kept for an entry, as the record of the shared files holds it."""
    entry = queue.find(entry_id)
    return Task(name=entry.ref, entry=entry_id, place=at,
                parts=tuple(entry.parts) if entry.parts else None)


# -- the walk ------------------------------------------------------------------------------


class _Walk:
    """One walk, over its own copy of what is shared."""

    def __init__(self, board: Board) -> None:
        self.board = board
        self.shared = Sharing(board.shared.to_dict())
        self.shared.signs = dict(board.shared.signs)
        self.shared.kept = {}
        self.unmet = waiting(board.queue, board.items)
        self.loops: list[Loop] = loops(board.queue) if self.unmet else []
        #: The entry that cannot say its files at which the walk stopped, and the first that is
        #: still to say them.
        self.stopped: str | None = None
        self.to_look: str | None = None

    def held(self, entry: Entry, at: int) -> Held | None:
        """The first reason that holds ``entry``, or ``None`` when it is ready."""
        return next(filter(None, (check(self, entry, at) for check in CHECKS)), None)

    def passes(self, entry: Entry, at: int) -> Held | None:
        """Ask of ``entry``, and keep what those below it may not take."""
        held = self.held(entry, at)
        silent = not entry.parts and not entry.looked
        if entry.looked and (held is None or held.kind not in _ELSEWHERE):
            self.stopped = self.stopped or entry.ref
        elif silent and held is None:
            self.to_look = self.to_look or entry.ref
        standing = held is not None and not held.keeps
        if silent or (standing and at >= BACKLOG_PLACE):
            # Of the backlog's nobody waits for one that cannot run (I8).
            return held
        if entry.parts or not (standing or (held and held.kind in _ELSEWHERE)):
            self.shared.kept[entry.id] = replace(
                kept_task(self.board.queue, entry.id, NEEDED_PLACE + at if standing else at),
                key=entry.id)
        return held


def by_hand_held(entry_id: str, by: TakenUp) -> Held:
    """What an entry a session by hand took up is held by."""
    if by.gone:
        return Held(
            LEFT, f"was taken up by the session {by.name}, started by hand, whose window is gone",
            do=(f": go on with it, invariant session resume {by.name}, or end it, invariant session "
                f"transition abandoned --id {by.session} --reason \"<line>\""), keeps=False)
    return Held(
        BY_HAND, f"is taken up by the session {by.name}, which was started by hand",
        do=(f"; if that lands its work, close the entry: invariant queue done {entry_id} --reason "
            f"\"<line>\""))


def _taken_up(walk: _Walk, entry: Entry, _at: int) -> Held | None:
    by = walk.board.taken_up.get(entry.id)
    return by_hand_held(entry.id, by) if by else None


def _set_aside(walk: _Walk, entry: Entry, _at: int) -> Held | None:
    if entry.parts or entry.looked or walk.board.set_aside.get(entry.id, 0) < SILENT_LOOKS:
        return None
    return Held(SET_ASIDE, "was set aside twice before it said its files",
                do=(f"; say them for it, invariant queue parts {entry.id} <file or folder>..., or take "
                    f"it off the queue"))


def _refused(walk: _Walk, entry: Entry, _at: int) -> Held | None:
    why = walk.board.refused.get(entry.id)
    return Held(REFUSED, f"could not start just now: {why}") if why else None


def _in_a_loop(walk: _Walk, entry: Entry, _at: int) -> Held | None:
    loop = held_by(walk.board.queue, entry.id, walk.loops) if entry.id in walk.unmet else None
    if loop is None:
        return None
    said = loop_document(walk.board.queue, loop)
    return Held(LOOP, f"is held by a loop, {said['loop']}",
                do=f": drop {said['drop']} ({said['command']})", keeps=False)


def _waits(walk: _Walk, entry: Entry, _at: int) -> Held | None:
    unmet = walk.unmet.get(entry.id)
    if not unmet:
        return None
    return Held(WAITS, "waits on " + " and ".join(
        _standing(walk.board, wait) for wait in unmet), keeps=False)


def _standing(board: Board, wait: Wait) -> str:
    """What an entry waits on, by its name, and how that stands."""
    entry = next((e for e in board.queue.entries if e.id == wait.on), None)
    if entry is not None and entry.state in OPEN_STATES:
        return f"{entry.ref}, which {'is running' if entry.state == STARTED else 'has not started'}"
    if (board.items or {}).get(wait.on) and wait.state == "pending":
        return f"{wait.on}, which is {board.items[wait.on][1]}"
    return wait.why


_WAITS_ALONE = "waits for {}, which runs by itself"


def _alone(shared: Sharing) -> Task | None:
    """The task of the queue that runs by itself and works."""
    return next((t for t in shared.tasks.values()
                 if t.by_itself and t.entry is not None and not shared.halted(t.key)), None)


def _beside_one_alone(walk: _Walk, _entry: Entry, _at: int) -> Held | None:
    alone = _alone(walk.shared)
    return Held(ALONE, _WAITS_ALONE.format(alone.name)) if alone else None


def _below_one_alone(walk: _Walk, _entry: Entry, _at: int) -> Held | None:
    return Held(AFTER, f"next, after {walk.stopped}, which runs by itself first") \
        if walk.stopped else None


def _below_a_look(walk: _Walk, entry: Entry, at: int) -> Held | None:
    if not entry.parts and not entry.looked:
        return None
    names = [t.name for t in walk.shared.looks_above(entry.id, at, walk.board.now)]
    names += [walk.to_look] if walk.to_look else []
    return Held(LOOKS, f"next, after {names[0]}, which says its files first") if names else None


def _by_itself(walk: _Walk, entry: Entry, at: int) -> Held | None:
    if not entry.looked:
        return None
    names = [t.by for t in walk.shared.taken(entry.id, None, at)]
    return Held(ALONE, f"next, by itself, once {' and '.join(names)} "
                       f"{'has' if len(names) == 1 else 'have'} landed") if names else None


def _files_taken(walk: _Walk, entry: Entry, at: int) -> Held | None:
    if not entry.parts:
        return None
    taken = walk.shared.taken(entry.id, entry.parts, at)
    held = [t for t in taken if not t.kept]
    if held:
        return Held(TAKEN, "; ".join(_changing(held)), keeps=not any(t.waits for t in held),
                    parts=tuple(dict.fromkeys(t.part for t in held)))
    if not taken:
        return None
    # A file kept for an entry that itself waits for something unfinished: as long a wait. Only
    # the backlog's stand below such an entry.
    needed = any(NEEDED_PLACE <= (kept.place or 0) < min(at, BACKLOG_PLACE)
                 and overlap(entry.parts, kept.parts or (), walk.shared.common)
                 for kept in walk.shared.kept.values())
    return Held(KEPT, taken[0].words(), parts=(taken[0].part,), keeps=not needed)


def _changing(taken: Sequence[Taken]) -> list[str]:
    """"waits for A, which is changing a.py and b.py", once for each task."""
    by: dict[str, list[Taken]] = {}
    for one in taken:
        by.setdefault(one.by, []).append(one)
    return [f"waits for {name}, which is changing "
            f"{' and '.join(dict.fromkeys(t.part for t in parts))}"
            + (f" and {parts[0].waits}" if parts[0].waits else "") for name, parts in by.items()]


#: Why an entry does not start, asked in this order: the first that holds decides. Each is a
#: *Specification* (``patterns.rst#domain.specification``); a further reason is a further line.
CHECKS: tuple[Callable[[_Walk, Entry, int], Held | None], ...] = (
    _taken_up, _in_a_loop, _waits, _set_aside, _refused, _beside_one_alone, _below_one_alone,
    _below_a_look, _by_itself, _files_taken,
)

_READY = Held(NEXT, "next, as soon as there is a place and room")
_READY_TO_LOOK = Held(NEXT, "next: it says which files it changes first")


def is_next(candidate: Candidate) -> Passed:
    """What is said of the entry that starts next, until it does."""
    said = _READY_TO_LOOK if candidate.looks else _READY
    return Passed(candidate.entry or "", candidate.ref, said.kind, said.why)


def choose(board: Board) -> Choice:
    """The entry that starts next, why each own one before it does not, and what is kept."""
    walk = _Walk(board)
    own = set(board.entries)
    candidate, ready = None, False
    passed: list[Passed] = []
    for entry in board.queue.entries:
        if entry.id not in own or entry.state != QUEUED:
            continue
        if entry.mode == PROPOSE:
            passed.append(Passed(entry.id, entry.ref, WAITS, A_PROPOSAL))
            continue
        held = walk.passes(entry, place(board.queue, entry.id, own))
        if held is None and board.places > 0 and not ready:
            candidate, ready = _candidate(board, entry, passed, own), True
            continue
        ready = ready or held is None
        said = held or (_READY if entry.parts or entry.looked else _READY_TO_LOOK)
        passed.append(Passed(entry.id, entry.ref, said.kind, said.why + said.do, said.parts,
                             reason=said.why))
    filler = _filler(board, walk, own, passed, not ready)
    return Choice(candidate or filler, tuple(passed),
                  {key: int(task.place or 0) for key, task in walk.shared.kept.items()},
                  fills=candidate is None and filler is not None)


def _filler(board: Board, walk: _Walk, own: set[str], passed: Sequence[Passed],
            wanted: bool) -> Candidate | None:
    """The backlog's task that fills a free place, where one may (D22). The backlog's are walked
    whether or not one starts: what is kept for them holds for a look of theirs that runs."""
    if board.settings.backlog != AUTO or walk.stopped:
        return None
    tasks = [walk.shared.tasks[e] for e in own if e in walk.shared.tasks]
    wanted = (wanted and board.places > 0
              and any(t.runs and not walk.shared.halted(t.key) for t in tasks)
              and not any(t.looking and not walk.shared.late(t, board.now) for t in tasks))
    found = None
    for entry in board.queue.entries:
        if (entry.id in own or entry.state != QUEUED or entry.added_by != BACKLOG
                or entry.mode == PROPOSE or entry.looked):
            continue
        held = walk.passes(entry, place(board.queue, entry.id, own))
        if held is None and wanted and found is None:
            found = _candidate(board, entry, passed, own)
    return found


def _candidate(board: Board, entry: Entry, passed: Sequence[Passed],
               own: set[str]) -> Candidate:
    """``entry`` as the work a start is about, told of whom it goes ahead."""
    said = [f"{p.entry} {p.ref} {p.reason or p.why}" for p in passed]
    more = [f"and {len(said) - NAMED} more"] if len(said) > NAMED else []
    note = f"Started ahead of others: {'; '.join([*said[:NAMED], *more])}." if said else None
    found = replace(entry_candidate(entry), note=note, place=place(board.queue, entry.id, own),
                    looks=not entry.parts and not entry.looked)
    return reproducing(found, board.unreproduced, board.settings)


def by_hand(shared: Sharing, entry: Entry, at: int, now: float) -> str | None:
    """What holds an entry the user starts by hand (D7), beside a session that has taken it up:
    one that runs by itself, one above that still says its files, or who has its own. One that has
    not said them looks first."""
    alone = _alone(shared)
    if alone is not None:
        return _WAITS_ALONE.format(alone.name)
    if not entry.parts and not entry.looked:
        return None
    above = shared.looks_above(entry.id, at, now)
    if above:
        return f"{above[0].name}, which stands above, says its files first"
    taken = shared.taken(entry.id, entry.parts, at)
    return "; ".join(dict.fromkeys(t.words() for t in taken)) or None


def started_by_hand(candidate: Candidate, entry: Entry, at: int) -> Candidate:
    """``candidate`` as a start in the batch: its place, and whether it looks first."""
    return replace(candidate, place=at, looks=not entry.parts and not entry.looked)


# -- what is in a batch --------------------------------------------------------------------------


def members(queue: Queue, named: Iterable[str] | None,
            items: Mapping[str, tuple[str, str]] | None = None, *,
            still: bool = False) -> Members:
    """The entries of a batch: those ``named``, or every one queued but the backlog's own; what
    already runs; and what one of them waits for, with what that waits for (ruling 7).

    ``still`` asks it of a batch that is on: what of its entries is left on the queue, and what
    came to belong to it since.
    """
    chosen = [queue.find(e) for e in named] if named is not None and not still else [
        e for e in queue.entries
        if (e.id in set(named or ()) if still else e.added_by != BACKLOG)]
    left_out: dict[str, Entry] = {}
    found: dict[str, Entry] = {}
    asked = {e.id for e in chosen}
    todo = [e for e in chosen]
    if still:
        todo += [e for e in queue.entries
                 if any(j.get("entry") in asked for j in e.joined or ())]
    else:
        todo += [e for e in queue.entries if e.state == STARTED]
    while todo:
        entry = todo.pop()
        if entry.id in found or entry.state not in OPEN_STATES:
            continue
        if entry.mode == PROPOSE and entry.state == QUEUED:
            left_out[entry.id] = entry
            continue
        found[entry.id] = entry
        todo += [e for dep in entry.waits_on or () for e in _brought(queue, dep, set())]
    in_order = [e.id for e in queue.entries if e.id in found]
    joined = [e for e in in_order if e not in asked and queue.find(e).state == QUEUED]
    return Members(tuple(in_order), () if still else tuple(joined),
                   tuple((e.id, e.ref, A_PROPOSAL) for e in queue.entries if e.id in left_out))


def _brought(queue: Queue, dep: str, seen: set[str]) -> list[Entry]:
    """The entries a wait on ``dep`` needs: the entry itself, what carries the rest of a
    finished one, the retry of a failed one, or the entry that serves a work item."""
    if dep in seen:
        return []
    seen.add(dep)
    if not is_entry_id(dep):
        served = queue.serving(dep)
        return [served] if served else []
    entry = next((e for e in queue.entries if e.id == dep), None)
    if entry is None or entry.state in OPEN_STATES:
        return [entry] if entry else []
    if entry.state == DONE:
        return [e for c in carriers_of(entry) for e in _brought(queue, c, seen)]
    retry = live_retry(queue, dep)
    return [retry] if retry else []
