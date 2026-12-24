"""A batch planned, switched on and off, added to, and its limit (ADR-046 D10, I8).

What ``invariant oracle chain parallel`` does to the chain ledger. The command line asks the user
first, at the terminal or by signature, over the :class:`Plan` made here; the switch is then made
under the ledger's lock, where the entries are looked up once more and another set of them is
refused. What runs meanwhile is ``oracle/batchstep``'s.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, replace
from typing import Any, Protocol

from ..core.errors import UsageError
from ..core.queue import BACKLOG, PROPOSE, QUEUED, STARTED, Queue, expand_waits, parse
from ..core.sharing import Sharing, TakenUp
from . import batch, batchstep
from .chain import AUTO, Inputs

#: How an entry of the plan begins: it runs already, starts first, says its files first, runs by
#: itself first, or comes later.
RUNS, STARTS, LOOKS, ALONE, LATER = "runs", "starts", "looks", "alone", "later"


@dataclass(frozen=True)
class Planned:
    """One entry of a plan: how it begins, and why it does not at once (a value)."""

    entry: str
    ref: str
    how: str
    why: str = ""

    def to_dict(self) -> dict[str, str]:
        return {"entry": self.entry, "ref": self.ref, "how": self.how, "why": self.why}


@dataclass(frozen=True)
class Plan:
    """What a batch switched on now would be (``patterns.rst#domain.value-object``)."""

    entries: tuple[Planned, ...]
    #: Those that joined because another one waits for them.
    joined: tuple[str, ...]
    left_out: tuple[tuple[str, str, str], ...]
    limit: int
    #: How many tasks from the backlog may fill a free place.
    backlog: int = 0
    #: The sessions running by hand, each with how many files it holds.
    by_hand: tuple[tuple[str, int], ...] = ()

    @property
    def ids(self) -> tuple[str, ...]:
        return tuple(p.entry for p in self.entries)

    def to_dict(self) -> dict[str, Any]:
        return {"entries": [p.to_dict() for p in self.entries], "joined": list(self.joined),
                "left_out": [{"entry": e, "ref": r, "why": w} for e, r, w in self.left_out],
                "limit": self.limit, "backlog": self.backlog,
                "by_hand": [{"name": n, "files": files} for n, files in self.by_hand]}


class FilesBefore(Protocol):
    """What a plan asks of the shared files of a project that has no batch yet: the record as one
    would begin it, and which queued entries a session by hand has taken up."""

    def begun(self) -> Sharing: ...

    def taken_up(self) -> Mapping[str, TakenUp]: ...


class Keeper(Protocol):
    """What a switch asks of who keeps the batch on the ledger (``oracle/batchstep.BatchStep``): the
    project's part of the ledger, a change of it under the lock, the queue, the walk noted at once,
    and the end of a batch in which nothing runs."""

    def part(self, key: str) -> dict[str, Any]: ...

    def changing(self, key: str, change: Callable[[dict[str, Any], dict[str, Any]], Any]) -> Any: ...

    def inputs(self, name: str, root: str) -> Inputs | None: ...

    def noted(self, state: dict[str, Any], key: str, name: str, root: str, now: float) -> None: ...

    def finish(self, ledger: dict[str, Any], state: dict[str, Any], key: str, name: str, root: str,
               now: float, actions: list[dict[str, Any]]) -> bool: ...


def planned(inputs: Inputs, found: batch.Members, files: FilesBefore, limit: int,
            now: float) -> Plan:
    """The batch of ``found`` as it would begin: the walk asked again and again over a copy of
    what would be shared, each answer taken as started, until the places are full."""
    shared, taken_up = files.begun(), files.taken_up()
    queue: Queue = parse(inputs.queue.to_dict())
    signs, shared = shared.signs, Sharing(shared.to_dict())
    shared.signs = dict(signs)
    how = {e: RUNS for e in found.entries if queue.find(e).state == STARTED}
    while True:
        choice = batch.choose(batch.Board(
            queue=queue, entries=found.entries, shared=shared, items=inputs.items, now=now,
            places=max(0, limit - sum(h != LATER for h in how.values())),
            settings=inputs.settings, unreproduced=inputs.unreproduced, taken_up=taken_up))
        first = choice.candidate
        if first is None or first.entry is None or choice.fills:
            break
        entry = queue.find(first.entry)
        how[entry.id] = LOOKS if first.looks else ALONE if entry.looked else STARTS
        queue.mark(entry.id, STARTED)
        shared.start(entry.id, name=entry.ref, parts=entry.parts, place=first.place,
                     looking=first.looks, now=now, running=True)
    why = {p.entry: p.why for p in choice.passed}
    backlog = [e for e in queue.entries if e.state == QUEUED and e.added_by == BACKLOG
               and e.id not in found.entries and e.mode != PROPOSE and not e.looked]
    return Plan(
        tuple(Planned(e, queue.find(e).ref, how.get(e, LATER), why.get(e, ""))
              for e in found.entries),
        found.joined, found.left_out, limit,
        backlog=len(backlog) if inputs.settings.backlog == AUTO else 0,
        by_hand=tuple((t.name, sum(whose == t.key for whose in shared.files.values()))
                      for t in shared.tasks.values() if t.entry is None))


class Switches:
    """The verbs of ``oracle chain parallel``, over one project's batch on the ledger. ``begin``
    begins the record of the shared files, by the project's key, and answers whether it could."""

    def __init__(self, keeper: Keeper, begin: Callable[[str], Any], key: str, name: str,
                 root: str, cores: int | None) -> None:
        self.keeper, self.begin = keeper, begin
        self.key, self.name, self.root, self.cores = key, name, root, cores

    # -- reading ---------------------------------------------------------------------------------

    def batch(self) -> dict[str, Any] | None:
        """The batch that is on, else ``None``; a ledger that cannot be read raises."""
        return self.keeper.part(self.key).get("batch")

    def paused(self) -> bool:
        """Whether the user's pause keeps the batch from starting anything."""
        return bool(self.keeper.part(self.key)["paused"])

    def runs(self) -> bool:
        """Whether a task of the project runs."""
        return bool(self.keeper.part(self.key)["current"])

    def plan(self, named: Sequence[str] | None, limit: int, files: FilesBefore,
             now: float) -> Plan:
        """What switching on now would come to, or why it is refused."""
        self._off_now()
        self._vetted(limit)
        inputs = self._inputs()
        found = self._members(inputs, named)
        return planned(inputs, found, files, limit, now)

    def added(self, named: Sequence[str]) -> batch.Members:
        """The entries ``--add`` would take in, with what they wait for."""
        inputs = self._inputs()
        found, on = self._members(inputs, named), self._on_now()
        fresh = tuple(e for e in found.entries if e not in on["entries"]
                      and inputs.queue.find(e).state == QUEUED)
        if not fresh:
            raise UsageError(f"{', '.join(named)}: in the batch of {self.name} already; nothing was "
                             f"written")
        return replace(found, entries=fresh)

    # -- writing: the user said yes ---------------------------------------------------------------

    def switch_on(self, plan: Plan, named: Sequence[str] | None, by: Mapping[str, Any],
                  now: float) -> dict[str, Any]:
        """Begin the batch of ``plan``, if its entries are still the same."""
        def begun(_ledger: dict[str, Any], state: dict[str, Any]) -> dict[str, Any]:
            self._refuse(state.get("batch"), "a batch is on already")
            inputs = self._inputs()
            if self._members(inputs, named).entries != plan.ids:
                raise UsageError(f"the queue of {self.name} changed since the plan was made, and the "
                                 f"batch would be another one. Nothing was written; run the command "
                                 f"again")
            state["batch"] = batchstep.begun(plan.ids, plan.limit, by, now)
            state["batch"]["most"] = len(state["current"])
            if self.begin(self.key) is None:
                raise UsageError(f"what the running tasks of {self.name} share cannot be recorded, "
                                 f"so no batch was switched on")
            self.keeper.noted(state, self.key, self.name, self.root, now)
            return state["batch"]

        return self.keeper.changing(self.key, begun)

    def add(self, found: batch.Members, by: Mapping[str, Any], now: float) -> dict[str, Any]:
        def take_in(_ledger: dict[str, Any], state: dict[str, Any]) -> dict[str, Any]:
            on = self._running(state)
            queue = self._inputs().queue
            gone = [e for e in found.entries if queue.find(e).state != QUEUED]
            if gone:
                raise UsageError(f"{', '.join(gone)}: not queued any more; nothing was written")
            on["entries"] = [e.id for e in queue.entries
                             if e.id in {*on["entries"], *found.entries}]
            on.update(seen=None, by=dict(on["by"], added=[*on["by"].get("added", []), {
                **by, "entries": list(found.entries)}]))
            self.keeper.noted(state, self.key, self.name, self.root, now)
            return on

        return self.keeper.changing(self.key, take_in)

    def set_limit(self, limit: int, by: Mapping[str, Any] | None) -> dict[str, Any]:
        """Another limit: a lower one at once, a higher one with ``by``, the user's yes."""
        self._vetted(limit)

        def change(_ledger: dict[str, Any], state: dict[str, Any]) -> dict[str, Any]:
            on = self._running(state)
            if limit > on["limit"] and by is None:
                raise UsageError(f"the limit was lowered to {on['limit']} meanwhile; nothing was "
                                 f"written; run the command again")
            on.update(limit=limit, seen=None)
            if by is not None:
                on["by"] = dict(on["by"], limit=dict(by, to=limit))
            return on

        return self.keeper.changing(self.key, change)

    def switch_off(self, now: float) -> dict[str, Any] | None:
        """Start nothing new. The batch, or ``None`` where nothing ran and it is over."""
        actions: list[dict[str, Any]] = []

        def off(ledger: dict[str, Any], state: dict[str, Any]) -> dict[str, Any] | None:
            on = self._on(state)
            on.update(winding=batchstep.OFF, next=None, hold=None)
            # Where it cannot be ended now the step does it, at its next look.
            over = not state["current"] and self.keeper.finish(
                ledger, state, self.key, self.name, self.root, now, actions)
            return None if over else on

        return self.keeper.changing(self.key, off)

    # -- what is refused ------------------------------------------------------------------------------

    def _inputs(self) -> Inputs:
        found = self.keeper.inputs(self.name, self.root)
        if found is None:
            raise UsageError(f"the queue of {self.name} cannot be read; nothing was written")
        return found

    def _members(self, inputs: Inputs, named: Sequence[str] | None) -> batch.Members:
        """The entries a batch of ``named``, or of everything queued, has; refused where none
        could be in it, or a named one is not queued."""
        ids = None if named is None else expand_waits(inputs.queue, named)
        for entry in map(inputs.queue.find, ids or ()):
            if entry.state != QUEUED:
                raise UsageError(f"{entry.id} is {entry.state}; only a queued entry is taken into a "
                                 f"batch. Nothing was written")
        found = batch.members(inputs.queue, ids, inputs.items)
        if not any(inputs.queue.find(e).state == QUEUED for e in found.entries):
            raise UsageError(f"no entry of {self.name}'s queue could be in a batch; nothing was "
                             f"written")
        return found

    def _vetted(self, limit: int) -> None:
        if limit < 2:
            raise UsageError("a limit is a whole number of at least 2: one at a time is what a "
                             "project does with no batch")
        if self.cores is not None and limit > self.cores:
            raise UsageError(f"a limit of {limit} is more than the {self.cores} cores of this "
                             f"machine; nothing was written")

    def _off_now(self) -> None:
        self._refuse(self.batch(), "a batch is on already")

    def _refuse(self, on: Any, why: str) -> None:
        if on:
            raise UsageError(f"{why} in {self.name}. Take in more with --add, change its limit with "
                             f"--limit, or end it with --off. Nothing was written")

    def _on_now(self) -> dict[str, Any]:
        return self._running({"batch": self.batch()})

    def _running(self, state: Mapping[str, Any]) -> dict[str, Any]:
        on = self._on(state)
        if on["winding"]:
            raise UsageError(f"the batch of {self.name} is ending: nothing new starts in it. Nothing "
                             f"was written")
        return on

    def _on(self, state: Mapping[str, Any]) -> dict[str, Any]:
        on = state.get("batch")
        if not on:
            raise UsageError(f"no batch is on in {self.name}: it runs one task at a time. Switch one "
                             f"on with invariant oracle chain parallel {self.name}")
        return on
