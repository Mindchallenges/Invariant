"""A batch as it stands on the chain ledger (ADR-046 D4, D6, D7, I8).

``oracle/chainstep`` follows a project's starts one by one, whether several run or one does. While
the ledger has a ``batch`` for the project it hands four things to :class:`BatchStep`: what a tick
makes of the batch, the start that fills a free place, what a finished session is handed, and a
start by hand. ``oracle/batch`` chooses; the reservation, the launch and the ledger's other rules are
the step's own, handed in as :class:`Around`.

The record, under the project in ``oracle/chain.json``::

    "batch": {"entries": ["Q3", "Q5"], "limit": 4, "since": "<iso>", "by": {"how", "who", "record"},
              "winding": "finished"|"off"|None, "filled": [...], "landed": [...], "failed": [...],
              "most": 3, "passed": {"Q5": {"ref", "kind", "why"}}, "waited": {"a.py": ["Q5"]},
              "refused": {"Q6": "<what refused its start>"},
              "hold": {"kind", "why"}|None, "next": "Q3"|None, "seen", "read_epoch", "said": [...]}

A finished batch goes to ``batches``, the last ten. ``batch_start_epoch``, one for the machine, is when
the step last started a task of any batch, or gave one up.

Locks (D13): a function that takes the ``ledger`` or the ``state`` is called with its lock held;
:meth:`BatchStep.fill`, :meth:`BatchStep.leaves` and :meth:`BatchStep.changing` take it themselves. The queue's and the shared files' are taken inside it.
"""

from __future__ import annotations

import json
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Protocol

from ..core.errors import InvariantError, StateError, UsageError
from ..core.queue import DONE, FAILED, QUEUED, Queue
from ..core.room import Reading, Room, room_for
from ..core.sharing import Sharing, TakenUp
from . import batch, chain
from .chain import AUTO, Candidate, ChainSettings, Verdict
from .index import HomeStore
from .startpolicy import BY_ORACLE

#: The finished batches the ledger keeps.
BATCHES_KEPT = 10
#: The least time between two starts the step makes for a batch, on the whole machine, so that
#: the measurement before the second can see the first (D7).
START_GAP_SECONDS = 60
#: An entry whose start was refused is asked for again when what runs has changed, else this often.
READ_SECONDS = 60

#: Why nothing new starts in a batch any more.
FINISHED, OFF = "finished", "off"
#: What holds every start, beside the limits ``chain.withheld`` names.
ROOM, SCAN, FAILURES, SHARED = "room", "scan", "failures", "shared"
#: Those that only a start's own look can end. Each is asked for again in the same step, and is the
#: reason until that has answered.
_LOOKED_AT = (ROOM, SCAN)
#: What is said once in a batch, until it is no longer so.
_WAITING, _UNMEASURED = "waiting", "unmeasured"

_SOUND = "Glass"


class HeldFiles(Protocol):
    """What a batch asks of what its tasks share (D13): to look, which queued entries a session by
    hand has taken up, to keep the parts of the entries that do not start, each at its place in the
    walk, and to end the record."""

    def look(self) -> Sharing | None: ...

    def taken_up(self) -> Mapping[str, TakenUp]: ...

    def keep(self, places: Mapping[str, float]) -> None: ...

    def close(self) -> None: ...


@dataclass(frozen=True)
class Around:
    """What the chain step hands a batch (``patterns.rst#enterprise.dependency-injection``).

    ``store`` and ``ledger_file`` are where the ledger is; ``read`` reads it whole; ``project`` is a
    project's part of it. ``inputs`` reads a project's queue and settings, ``None`` where it cannot; ``settled``
    does so with the ledger, the start of a finished session followed to its end in memory, and
    ``settle`` follows it for real. ``reserve`` and ``launch`` are a start, ``look`` a fresh scan.
    ``mirror`` and ``strand`` are what the step does to a queue it reads. ``say`` is one notice and one
    action. ``counts`` is the day's starts and the machine's, ``set_aside`` how often each
    entry's session was set aside since a time; ``usage`` why the week's allowance
    holds, or a loosened setting in its place, and ``limit_named`` which of the two a limit is.
    ``files`` answers :class:`HeldFiles`, beginning the record where a batch has none; ``measure``
    reads the machine, ``machine_cap`` answers the most sessions it may run now, and ``log`` the watcher's.
    """

    store: HomeStore
    ledger_file: str
    read: Callable[[], dict[str, Any]]
    project: Callable[[dict[str, Any], str], dict[str, Any]]
    inputs: Callable[[str, str], Any]
    settled: Callable[..., tuple[dict[str, Any], dict[str, Any], Any]]
    settle: Callable[..., None]
    reserve: Callable[..., Any]
    launch: Callable[..., Any]
    look: Callable[[str, dict[str, Any] | None], dict[str, Any] | None]
    mirror: Callable[..., None]
    strand: Callable[..., bool]
    say: Callable[..., None]
    counts: Callable[[dict[str, Any], dict[str, Any], float], tuple[int, int]]
    set_aside: Callable[[Mapping[str, Any], str], Mapping[str, int]]
    usage: Callable[[], str | None]
    limit_named: Callable[[str], str | None]
    files: Callable[[str], HeldFiles | None]
    measure: Callable[[], Reading]
    machine_cap: Callable[[], int | None]
    log: Callable[[str], None]


# -- the record -----------------------------------------------------------------------------


def begun(entries: Iterable[str], limit: int, by: Mapping[str, Any], now: float) -> dict[str, Any]:
    """The record of a batch that was just switched on."""
    return {"entries": list(entries), "limit": limit, "since": _iso(now), "by": dict(by),
            "winding": None, "filled": [], "landed": [], "failed": [], "most": 0, "passed": {},
            "waited": {}, "refused": {}, "hold": None, "next": None, "seen": None, "read_epoch": None, "said": []}


def places(state: Mapping[str, Any]) -> int:
    """How many places are free: the limit is the batch's, a session by hand takes none (D9)."""
    return max(0, state["batch"]["limit"] - len(state["current"]))


def follow_queue(state: dict[str, Any], queue: Queue, items: Any) -> None:
    """Bring the batch up to what the queue says: who left it and how, and who came to belong
    to it because one of its own waits for it (ruling 7)."""
    found = state["batch"]
    now = batch.members(queue, found["entries"], items, still=True).entries
    states = {e.id: e.state for e in queue.entries}
    for entry in dict.fromkeys([*found["entries"], *found["filled"]]):
        ended = {DONE: "landed", FAILED: "failed"}.get(states.get(entry, ""))
        if ended and entry not in found[ended] and entry not in now:
            found[ended].append(entry)
    found["entries"] = list(now)


def over(state: Mapping[str, Any], choice: batch.Choice, shared: Sharing) -> bool:
    """Whether the batch has ended: nothing runs, and none of its own is left or could ever
    start (D4)."""
    found = state["batch"]
    if state["current"] or any(e in shared.tasks for e in found["entries"]):
        return False
    if found["winding"] or not found["entries"]:
        return True
    return choice.candidate is None and all(p.kind in batch.STANDING for p in choice.passed)


class BatchStep:
    """What the chain step asks of a project's batch."""

    def __init__(self, around: Around) -> None:
        self.around = around

    # -- a tick -----------------------------------------------------------------------------

    def tick(self, project: Mapping[str, Any], ledger: dict[str, Any], state: dict[str, Any],
             now: float, actions: list[dict[str, Any]]) -> bool:
        """Bring the batch up to date; whether a free place is to be filled in this tick."""
        entry = project["project"]
        name, key, root = entry.get("name") or "?", entry["key"], entry["root"]
        found = state["batch"]
        state.pop("idle", None)
        files, shared = self._shared(key, name, found)
        if files is None or shared is None:
            return False
        self._all_wait(ledger, state, shared, name, actions)
        self.around.mirror(name, key, state, now, actions)
        inputs = self.around.inputs(name, root)
        if inputs is not None and self.around.strand(name, key, state, inputs, now, actions,
                                                     ledger):
            inputs = self.around.inputs(name, root)
        if inputs is None:
            return False
        seen = _seen(state, shared)
        if found.get("seen") != seen or now - (found.get("read_epoch") or 0) >= READ_SECONDS:
            found.update(seen=seen, read_epoch=now, refused={})
        follow_queue(state, inputs.queue, inputs.items)
        choice = self._walk(state, inputs, files, shared, now)
        if over(state, choice, shared):
            self.end(ledger, state, files, name, now, actions, inputs.queue)
            return False
        if not found["entries"] and not found["winding"]:
            found["winding"] = FINISHED
        self._note(state, choice, files)
        to_start = bool(found["next"] or found["passed"]) and not found["winding"]
        may_start = _gap_over(ledger, now)
        looked = (found["hold"] if may_start and (found["hold"] or {}).get("kind") in _LOOKED_AT
                  else None)
        found["hold"] = (
            to_start and self._failures(ledger, state, inputs.settings, name, actions)
            or found["next"] and self._limits(ledger, state, inputs.settings, now,
                                              self.around.usage()) or looked)
        wanted = bool(found["next"] and not state["paused"] and places(state))
        if not wanted and (found["hold"] or {}).get("kind") != FAILURES:
            # That it gave up stands until a resume; what else holds a start is asked of the next.
            found["hold"] = None
        return wanted and found["hold"] in (None, looked) and may_start

    def _shared(self, key: str, name: str,
                found: dict[str, Any]) -> tuple[HeldFiles | None, Sharing | None]:
        """What the running tasks share; without it nothing starts, and the batch says so."""
        try:
            files = self.around.files(key)
            shared = files.look() if files is not None else None
        except (InvariantError, OSError, ValueError) as exc:
            self.around.log(f"oracle watch: the shared files of {name} cannot be read: {exc}")
            files, shared = None, None
        if shared is None:
            found["hold"] = {"kind": SHARED, "why": "waits until the record of what the tasks "
                                                    "share can be read"}
        elif (found.get("hold") or {}).get("kind") == SHARED:
            found["hold"] = None
        return files, shared

    def _walk(self, state: Mapping[str, Any], inputs: Any, files: HeldFiles, shared: Sharing,
              now: float) -> batch.Choice:
        found = state["batch"]
        free = 0 if found["winding"] else places(state)
        try:
            taken_up = files.taken_up()
        except (InvariantError, OSError, ValueError) as exc:
            # Who works by hand is not known, so nothing starts that somebody may be at.
            self.around.log(f"oracle watch: the sessions of a batch cannot be read: {exc}")
            taken_up, free = {}, 0
        return batch.choose(batch.Board(
            queue=inputs.queue, entries=tuple(found["entries"]), shared=shared, places=free,
            settings=inputs.settings, items=inputs.items, unreproduced=inputs.unreproduced,
            taken_up=taken_up, refused=found["refused"],
            set_aside=self.around.set_aside(state, found["since"]), now=now))

    def _note(self, state: dict[str, Any], choice: batch.Choice, files: HeldFiles) -> None:
        """Keep on the ledger why each entry does not run and which file made it wait, and in the
        shared files whose parts are kept."""
        found = state["batch"]
        found["next"] = choice.candidate.entry if choice.candidate else None
        first = [batch.is_next(choice.candidate)] if found["next"] and not choice.fills else []
        found["passed"] = {p.entry: {"ref": p.ref, "kind": p.kind, "why": p.why}
                           for p in [*first, *choice.passed]}
        for passed in choice.passed:
            for part in passed.parts if passed.kind == batch.TAKEN else ():
                waited = found["waited"].setdefault(part, [])
                if passed.entry not in waited:
                    waited.append(passed.entry)
        try:
            files.keep(choice.kept)
        except InvariantError as exc:
            self.around.log(f"oracle watch: the shared files cannot be written: {exc}")

    def _all_wait(self, ledger, state, shared: Sharing, name: str, actions) -> None:
        """Say once, with a sound, that every place is taken by a task nobody but the user can
        help on (D6). It is no pause."""
        starts = state["current"]
        waiting = places(state) == 0 and all(shared.halted(str(s.get("entry"))) for s in starts)
        then = "" if state["batch"]["winding"] else (
            ". Nothing else starts here until one of them goes on")
        self._once(ledger, state, name, _WAITING, waiting,
                   f"All {len(starts)} tasks of {name} wait for you{then}", actions)

    def _once(self, ledger, state, name: str, what: str, holds: bool, text: str,
              actions) -> None:
        said = state["batch"]["said"]
        if holds and what not in said:
            said.append(what)
            self.around.say(ledger, name, what, text, _SOUND, actions)
        elif not holds and what in said:
            said.remove(what)

    # -- what a switch asks (``oracle/batchswitch.Keeper``) -----------------------------------------

    def part(self, key: str) -> dict[str, Any]:
        """The project's part of the ledger as it stands, to read."""
        return self.around.project(self.around.read(), key)

    def changing(self, key: str, change: Callable[[dict[str, Any], dict[str, Any]], Any]) -> Any:
        """``change(ledger, state)`` under the ledger's lock; what it raises writes nothing."""
        around = self.around
        with around.store.lock(around.ledger_file):
            ledger = around.read()
            out = change(ledger, around.project(ledger, key))
            around.store.write(around.ledger_file, ledger)
            return out

    def inputs(self, name: str, root: str) -> Any:
        """The project's queue and settings; ``None`` where they cannot be read."""
        return self.around.inputs(name, root)

    def noted(self, state: dict[str, Any], key: str, name: str, root: str, now: float) -> None:
        """Walk the queue at once, as the next tick will, so that every entry of a batch that was
        just switched on or added to has its reason."""
        files, shared = self._shared(key, name, state["batch"])
        inputs = self.around.inputs(name, root)
        if files is not None and shared is not None and inputs is not None:
            self._note(state, self._walk(state, inputs, files, shared, now), files)

    def finish(self, ledger, state: dict[str, Any], key: str, name: str, root: str, now: float,
               actions) -> bool:
        """End a batch in which nothing runs; whether it could be ended now."""
        files, _shared = self._shared(key, name, state["batch"])
        inputs = self.around.inputs(name, root)
        return files is not None and inputs is not None and self.end(
            ledger, state, files, name, now, actions, inputs.queue)

    # -- what holds every start ------------------------------------------------------------------

    def _limits(self, ledger, state, settings: ChainSettings, now: float,
                usage: str | None) -> dict[str, str | None] | None:
        """The limit that holds every start of the oracle and every hand-over, or ``None``."""
        today, live = self.around.counts(ledger, state, now)
        held = chain.withheld(settings, datetime.fromtimestamp(now, timezone.utc).astimezone(),
                              started_today=today, machine_live=live,
                              machine_cap=self.around.machine_cap(), usage_hold=usage)
        return {"kind": self.around.limit_named(held[0]), "why": held[1]} if held else None

    def _failures(self, ledger, state, settings: ChainSettings, name: str,
                  actions) -> dict[str, str] | None:
        """Too many entries in a row did not come up: the oracle starts no more, said once. What
        runs goes on, and a resume or a start that comes up lifts it (D7)."""
        failed = gave_up(state, settings)
        said, again = chain.not_started(failed), (
            f"have it try again: invariant oracle chain resume {name}")
        why = f"{said}; {again}"
        self._once(ledger, state, name, FAILURES, bool(failed),
                   f"{said}, so the oracle fills no free place any more; {again}. What runs goes on",
                   actions)
        return {"kind": FAILURES, "why": why} if failed else None

    # -- filling a free place ----------------------------------------------------------------------

    def fill(self, project: dict[str, Any], now: float, actions: list[dict[str, Any]]) -> None:
        """Start the next entry in a free place (D7): the machine measured and the project scanned
        first, then everything judged again under the lock, where the start is reserved."""
        entry = project["project"]
        name, key, root = entry.get("name") or "?", entry["key"], entry["root"]
        around = self.around
        running = len(around.project(around.read(), key)["current"])
        room = room_for(around.measure(), running)
        fresh = None
        if room.free:
            try:
                fresh = around.look(key, project)
            except Exception as exc:  # noqa: BLE001 - nothing starts on a look that fails
                around.log(f"oracle watch: {name} cannot be looked at before a start: {exc}")
        launch = None
        with around.store.lock(around.ledger_file):
            ledger = around.read()
            state = around.project(ledger, key)
            if state.get("batch"):
                launch = self._reserved(fresh, room, ledger, state, (name, key, root), now, actions)
                around.store.write(around.ledger_file, ledger)
        if launch is not None:
            around.launch(launch, now, actions)

    def _reserved(self, fresh, room: Room, ledger, state, where: tuple[str, str, str],
                  now: float, actions) -> Any:
        """The start that was reserved, or ``None`` with what holds it kept on the batch."""
        name, key, root = where
        found = state["batch"]
        self._once(ledger, state, name, _UNMEASURED, not room.measured,
                   f"{room.why} in {name}", actions)
        if not room.free:
            found["hold"] = {"kind": ROOM, "why": room.why}
            return None
        if fresh is None:
            found["hold"] = {"kind": SCAN, "why": "waits until the project's sessions can be "
                                                  "looked at"}
            return None
        if state["paused"] or found["winding"] or not places(state) \
                or not _gap_over(ledger, now):
            return None
        inputs = self.around.inputs(name, root)
        if inputs is None:
            return None
        found["hold"] = (self._failures(ledger, state, inputs.settings, name, actions)
                         or self._limits(ledger, state, inputs.settings, now, self.around.usage()))
        files, shared = self._shared(key, name, found) if not found["hold"] else (None, None)
        if files is None or shared is None:
            return None
        follow_queue(state, inputs.queue, inputs.items)
        choice = self._walk(state, inputs, files, shared, now)
        # First what is kept, or the start would be judged by an older walk.
        self._note(state, choice, files)
        candidate = choice.candidate
        if candidate is None or candidate.entry is None:
            return None
        launch, why = None, "it could not be marked on the queue"
        try:
            launch = self.around.reserve(ledger, state, key, name, root, candidate,
                                         inputs.settings, AUTO, now, actions, by=BY_ORACLE)
        except InvariantError as exc:
            why = str(exc)
        if launch is None:
            # It is passed over until the next look at the queue, so it holds nobody below it.
            self.around.log(f"oracle watch: {candidate.entry} does not start in {name}: {why}")
            found["refused"][candidate.entry] = why
            self._note(state, self._walk(state, inputs, files, shared, now), files)
            return None
        ledger["batch_start_epoch"] = now
        self.taken(state, choice)
        launch.why = f"{len(state['current'])} of {found['limit']} places are taken now"
        return launch

    @staticmethod
    def taken(state: dict[str, Any], choice: batch.Choice | None = None) -> None:
        """A place was taken: how many ran at once, and whether the backlog filled it."""
        found = state["batch"]
        found["most"] = max(found["most"], len(state["current"]))
        found["seen"] = None
        for start in state["current"]:
            found["passed"].pop(start.get("entry"), None)
        if choice is not None and choice.fills and choice.candidate is not None:
            found["filled"] = list(dict.fromkeys([*found["filled"], choice.candidate.entry]))

    # -- a finished session (D7) ---------------------------------------------------------------------

    def next_for(self, key: str, name: str, root: str, session: str, now: float,
                 usage: str | None) -> Verdict | None:
        """What finished ``session`` starts in its own place, or that it leaves because others
        run; ``None`` where no batch is on, or it was the last of one. Writes nothing."""
        try:
            if not self.around.project(self.around.read(), key).get("batch"):
                return None
            ledger, state, inputs = self.around.settled(key, name, root, session, now)
        except StateError:
            return None  # a ledger that cannot be read holds the chain as a pause does
        found = state.get("batch")
        if not found:
            return None
        files, shared = self._shared(key, name, found)
        if files is None or shared is None:
            return self._stays(state, found["hold"]["why"])
        follow_queue(state, inputs.queue, inputs.items)
        choice = self._walk(state, inputs, files, shared, now)
        if over(state, choice, shared):
            return None
        why = self._why_not(ledger, state, inputs.settings, now, usage)
        if why is not None:
            return self._stays(state, why)
        if choice.candidate is None:
            return self._stays(state, "nothing of the batch can start in this place now")
        return Verdict(chain.START, mode=AUTO, candidate=choice.candidate, beside=True,
                       reasons=[(f"side by side: {choice.candidate.entry} {choice.candidate.ref} is "
                                 f"the next that can run")])

    def _why_not(self, ledger, state, settings: ChainSettings, now: float,
                 usage: str | None) -> str | None:
        found = state["batch"]
        if state["paused"]:
            return f"the chain is paused: {state['paused'].get('reason')}"
        if found["winding"]:
            return "nothing new starts in this batch any more"
        if not places(state):
            return f"all {found['limit']} places are taken"
        held = self._limits(ledger, state, settings, now, usage)
        if held is not None:
            return held["why"]
        room = room_for(self.around.measure(), len(state["current"]))
        return None if room.free else room.why

    @staticmethod
    def _stays(state: Mapping[str, Any], why: str) -> Verdict:
        """Nothing for it to start: it leaves while others run, else its window waits."""
        return Verdict(chain.LEAVES if state["current"] else chain.WAIT, reasons=[why],
                       beside=True)

    def claimed(self, ledger, state, key: str, name: str, root: str, candidate: Candidate,
                now: float, actions) -> batch.Choice | None:
        """The choice made once more under the lock, for a finished session whose own start is
        settled: the same entry, or a refusal where somebody was quicker. ``None`` once the batch
        is over, which is ended here: the session then goes on as with no batch, also where the
        end has to be tried again."""
        choice, files, shared, inputs = self._now(state, key, name, root, now)
        if over(state, choice, shared):
            self.end(ledger, state, files, name, now, actions, inputs.queue)
            return None
        if (state["paused"] or choice.candidate is None
                or choice.candidate.entry != candidate.entry):
            raise UsageError(f"{candidate.entry} {candidate.ref} is no longer the next of the batch "
                             f"in {name}; nothing was handed over")
        return choice

    def _now(self, state, key: str, name: str, root: str, now: float):
        """The walk over the queue as it is now, or a refusal where something cannot be read."""
        inputs = self.around.inputs(name, root)
        files, shared = self._shared(key, name, state["batch"])
        if inputs is None or files is None or shared is None:
            raise UsageError(f"the batch of {name} cannot be read now; nothing was started")
        follow_queue(state, inputs.queue, inputs.items)
        return self._walk(state, inputs, files, shared, now), files, shared, inputs

    def leaves(self, key: str, name: str, root: str, session: str, now: float) -> bool:
        """Settle finished ``session``'s own start and say whether others of the batch run, in
        one write: of two that finish together the second finds itself the last, and ends the
        batch."""
        actions: list[dict[str, Any]] = []
        around = self.around
        with around.store.lock(around.ledger_file):
            ledger = around.read()
            state = around.project(ledger, key)
            around.settle(key, name, root, ledger, state, session, now, actions)
            if state.get("batch"):
                try:
                    choice, files, shared, inputs = self._now(state, key, name, root, now)
                    if over(state, choice, shared):
                        self.end(ledger, state, files, name, now, actions, inputs.queue)
                except InvariantError as exc:
                    around.log(f"oracle watch: {exc}")
            around.store.write(around.ledger_file, ledger)
            return bool(state["current"])

    # -- a start by hand -------------------------------------------------------------------------------

    def by_hand(self, state, key: str, name: str, root: str, candidate: Candidate,
                now: float) -> Candidate:
        """``candidate`` as the user starts it in the batch, or a refusal that says what holds it:
        a place, another entry's files, or one that runs by itself. Its waits are the user's to
        pass over, as with no batch."""
        found = state["batch"]
        if found["winding"]:
            raise UsageError(f"the batch of {name} is ending: nothing new starts until what runs "
                             f"has landed")
        _choice, files, shared, inputs = self._now(state, key, name, root, now)
        if candidate.entry not in found["entries"]:
            raise UsageError(f"{candidate.entry or candidate.ref} is not in the batch of {name}. Add "
                             f"it first: invariant oracle chain parallel {name} --add "
                             f"{candidate.entry or 'Q<n>'}")
        if not places(state):
            raise UsageError(f"all {found['limit']} places of the batch in {name} are taken; "
                             f"nothing was started")
        entry = inputs.queue.find(candidate.entry)
        at = batch.place(inputs.queue, entry.id, found["entries"])
        by = files.taken_up().get(entry.id)
        if by is not None:
            why = batch.by_hand_held(entry.id, by)
            raise UsageError(f"{entry.id} {entry.ref} {why.why}{why.do}. Nothing was started")
        held = batch.by_hand(shared, entry, at, now)
        if held is not None:
            raise UsageError(f"{entry.id} {entry.ref} cannot start now: {held}. Nothing was started")
        return batch.started_by_hand(candidate, entry, at)

    # -- the end (D4) --------------------------------------------------------------------------------------

    def end(self, ledger, state: dict[str, Any], files: HeldFiles, name: str, now: float, actions,
            queue: Queue) -> bool:
        """The batch is over: the shared files closed, the record kept among the finished ones, and
        one notice. The project is at one task at a time. Where they cannot be closed nothing is
        lost: the batch stays, starts nothing, and is ended at the next look (I8)."""
        found = state["batch"]
        try:
            files.close()
        except (InvariantError, OSError) as exc:
            self.around.log(f"oracle watch: the batch of {name} is over and cannot be ended now, so "
                            f"it is tried again: {exc}")
            found.update(winding=found["winding"] or FINISHED, next=None, hold=None, seen=None)
            return False
        left = [e.id for e in queue.entries
                if e.id in found["entries"] and e.state == QUEUED]
        keep = ("limit", "since", "by", "winding", "filled", "landed", "failed", "most", "waited")
        state["batches"] = [*(state.get("batches") or []), {
            **{k: found[k] for k in keep}, "left": left, "ended": _iso(now)}][-BATCHES_KEPT:]
        del state["batch"]
        self.around.say(ledger, name, "batch over", _over_words(name, found, left, queue), _SOUND,
                        actions)
        return True


# -- words and small questions ------------------------------------------------------------------------------


def _over_words(name: str, found: Mapping[str, Any], left: list[str], queue: Queue) -> str:
    landed, failed = len(found["landed"]), len(found["failed"])
    said = [f"The batch is over: {_tasks(landed)} landed"
            + (f" and {failed} failed" if failed else "")]
    waited = sorted(found["waited"].items(), key=lambda pair: (-len(pair[1]), pair[0]))
    if waited:
        said.append("; ".join(f"{part} made {_tasks(len(who))} wait" for part, who in waited[:3]))
    if left:
        said.append("Still on the queue: " + "; ".join(
            f"{e} {queue.find(e).ref}"
            + (f", which {found['passed'][e]['why']}"
               if (found["passed"].get(e) or {}).get("kind") in batch.STANDING else "")
            for e in left))
    return ". ".join([*said, f"{name} runs one task at a time again"])


def _tasks(n: int) -> str:
    return f"{n} task{'' if n == 1 else 's'}"


def gave_up(state: Mapping[str, Any], settings: ChainSettings) -> int:
    """How many entries in a row did not come up, once they are more than the project lets pass;
    else 0 (ADR-038 D21)."""
    failed = (state.get("tried") or {}).get("failed", 0)
    return failed if failed > settings.failover else 0


def _gap_over(ledger: Mapping[str, Any], now: float) -> bool:
    last = ledger.get("batch_start_epoch")
    return not isinstance(last, (int, float)) or not 0 <= now - last < START_GAP_SECONDS


def tries_again(ledger: dict[str, Any], state: Mapping[str, Any], now: float) -> str:
    """A start of a batch did not come up: when it is tried again, in words (D7)."""
    ledger["batch_start_epoch"] = now
    return ("; it runs in its turn once the batch is over" if state["batch"]["winding"] else
            "; it is tried again after a minute at the earliest")


def _seen(state: Mapping[str, Any], shared: Sharing) -> str:
    """What runs, in one line: whether it changed says whether a refused entry is asked for again."""
    return json.dumps([[s.get("entry") for s in state["current"]], sorted(
        [t.key, t.looking, t.put_back, list(t.parts or ()), shared.halted(t.key)]
        for t in shared.tasks.values()), sorted(shared.files), bool(state["paused"]),
        (state.get("tried") or {}).get("failed", 0)])




def _iso(epoch: float) -> str:
    return datetime.fromtimestamp(epoch, timezone.utc).isoformat(timespec="seconds")
