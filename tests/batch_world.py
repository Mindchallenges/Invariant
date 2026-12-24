"""One project's batch on the chain ledger, played with recorders: what ADR-046 increment 8's tests of
the step, the hand-over and the page share. The queue and the shared files are the real records, in
memory; no window opens and no process starts.
"""

from __future__ import annotations

import dataclasses
import json

from test_adr_038_inc2 import KEY, NOON, Hands, Inputs, _doc, _host, _row, _step

from invariant.core.errors import UsageError
from invariant.core.parts import Common
from invariant.core.queue import (
    BACKLOG,
    FAILED,
    OPEN_STATES,
    QUEUED,
    STARTED,
    Queue,
    taken_up,
)
from invariant.core.room import NORMAL, Reading
from invariant.core.sharing import Sharing, Sign, TakenUp
from invariant.oracle import batch, batchstep
from invariant.oracle.chain import ChainSettings
from invariant.oracle.notify import RecordingNotifier

QUIET = Reading(0.3, NORMAL)


class Files:
    """The record of the shared files, in memory: what ``domains/sharing`` answers the step."""

    def __init__(self, world) -> None:
        self.world, self.shared = world, None

    def begin(self, _key: str) -> None:
        self.shared = Sharing.begun(self.world.now, "", Common())
        for start in self.world.state().get("current") or []:
            entry = self.world.queue.find(start["entry"])
            self.shared.start(entry.id, name=entry.ref, parts=entry.parts, looking=False,
                              place=self.world.at(entry.id), now=self.world.now, running=True)

    def answer(self, _key: str):
        return self if self.shared is not None else None

    def look(self):
        for key in self.shared.tasks:
            self.shared.signs[key] = Sign(waits=self.world.waits.get(key, ""))
        return self.shared

    def taken_up(self) -> dict:
        found = {}
        for row in self.world.others:
            entry = taken_up(self.world.queue, row["session_id"], row["name"], OPEN_STATES)
            if entry is not None and entry.state == QUEUED:
                found[entry.id] = TakenUp(row["session_id"], row["name"],
                                          gone=not row["hosts"][0]["alive"])
        return found

    def start(self, entry_id: str, place=None):
        if entry_id in self.world.refuses:
            raise UsageError(self.world.refuses[entry_id])
        entry = self.world.queue.find(entry_id)
        self.shared.start(entry_id, name=entry.ref, parts=entry.parts, now=self.world.now,
                          place=self.world.at(entry_id) if place is None else place,
                          looking=not entry.parts and not entry.looked)
        return list(entry.parts) if entry.parts else None

    def keep(self, places) -> None:
        self.shared.keep({e: batch.kept_task(self.world.queue, e, at) for e, at in places.items()})

    def follow(self, starts):
        for entry, session in starts.items():
            if session:
                self.shared.bound(entry, session)
        self.shared.unfollowed(starts)
        return {k: list(t.parts) if t.parts is not None else None
                for k, t in self.shared.tasks.items() if k in starts}

    def line_for(self, _session):
        return None

    def close(self) -> None:
        self.shared = None


class World:
    """A project, its queue and the oracle's step over them."""

    def __init__(self, home, settings: ChainSettings | None = None, **step) -> None:
        self.home, self.now = home, NOON
        self.queue, self.settings = Queue(), settings or ChainSettings()
        self.waits: dict[str, str] = {}
        self.ends: dict[str, str] = {}
        self.gone: set[str] = set()
        #: The entries whose session began and was over before any tick saw it.
        self.unseen_ends: set[str] = set()
        self.reading, self.others, self.unseen = QUIET, [], False
        self.no_window: set[str] = set()
        self.refuses: dict[str, str] = {}
        self.files, self.recorded, self.notifier = Files(self), Hands(), RecordingNotifier()
        self.step, held = _step(home, self.recorded, notifier=self.notifier, ends=self.ends, **step)
        held["inputs"] = Inputs(self.queue, self.settings)
        self.inputs = held["inputs"]
        self.inputs.items, self.inputs.unreproduced = {}, {}
        self.step.session_of = lambda _root, host: (
            f"s{host[1:]}" if host[1:] in self.unseen_ends else None)
        self.step.work_free = lambda _root, sid: self.ends.get(sid) == "abandoned"
        self.step.hands = dataclasses.replace(
            self.step.hands, start=self._opens, begin=self._begin, mark=self._mark,
            fail=lambda key, e, reason: self.queue.mark(e, FAILED, reason=reason),
            requeue=lambda key, e, to: self.queue.requeue(e, to), look=self._look,
            sharing=self.files.answer, share=self.files.begin, room=lambda: self.reading)

    # -- the hands -----------------------------------------------------------------------

    def _opens(self, key, label, prompt, entry=None):
        if entry in self.no_window:
            raise OSError("no window opened")
        self.recorded.calls.append(("start", entry, prompt))
        return {"name": f"demo-{entry}", "pid": 5000 + int(entry[1:])}

    def _begin(self, key, entry, ref):
        self.queue.mark(entry, STARTED)
        return entry

    def _mark(self, key, entry, state, session=None, reason=None):
        self.queue.mark(entry, state, session=session, reason=reason)

    def _look(self, _key):
        return None if self.unseen else self.document()["projects"][0]

    # -- the project ----------------------------------------------------------------------

    def add(self, ref: str, *parts: str, backlog=False, unknown=None, **more) -> str:
        return self.queue.add(ref, added_by=BACKLOG if backlog else "user", looked=unknown,
                              parts=list(parts) or None, **more).id

    def at(self, entry: str) -> int:
        found = self.state().get("batch") or {"entries": [entry]}
        return batch.place(self.queue, entry, found["entries"])

    def state(self) -> dict:
        path = self.home / "oracle" / "chain.json"
        if not path.exists():
            return {}
        return json.loads(path.read_text())["projects"].get(KEY) or {}

    def batch_on(self, limit: int = 3, entries=None) -> None:
        """Put a batch on the ledger, as ``oracle chain parallel`` does."""
        found = batch.members(self.queue, entries, None)
        with self.step.store.lock("oracle/chain.json"):
            around = self.step.beside.around
            ledger = around.read()
            state = around.project(ledger, KEY)
            state["batch"] = batchstep.begun(found.entries, limit, {"how": "mac"}, self.now)
            self.step.store.write("oracle/chain.json", ledger)

    def document(self) -> dict:
        rows = []
        for start in self.state().get("current") or []:
            sid = f"s{start['entry']}"
            if start["entry"] in self.unseen_ends:
                rows.append({"kind": "host", "session_id": None, "hosts": [_host(
                    name=start.get("name"), pid=start.get("pid"), hid=f"h{start['entry']}")]})
                continue
            if start["entry"] in self.gone or self.ends.get(sid, "live") != "live":
                continue
            rows.append(_row(sid, name=f"job-{start['entry']}", hosts=[_host(
                name=start.get("name"), pid=start.get("pid"), hid=f"h{start['entry']}")]))
        return _doc([*rows, *self.others])

    def tick(self, after: float = 5.0) -> list[tuple[str, str]]:
        self.now += after
        return [(a["action"], a["detail"]) for a in self.step.step(self.document(), self.now)]

    def minutes(self, n: int) -> list[tuple[str, str]]:
        """``n`` minutes of ticks, a minute apart."""
        return [said for _ in range(n) for said in self.tick(61)]

    # -- what is seen ------------------------------------------------------------------------

    @property
    def runs(self) -> list[str]:
        return [s["entry"] for s in self.state().get("current") or []]

    @property
    def started(self) -> list[str]:
        return [c[1] for c in self.recorded.calls if c[0] == "start"]

    def prompt(self, entry: str) -> str:
        return next(c[2] for c in self.recorded.calls if c[0] == "start" and c[1] == entry)

    def why(self, entry: str) -> str:
        return self.state()["batch"]["passed"][entry]["why"]

    def bound(self, entry: str) -> None:
        """Its window is up and its session there: the tick after its start sees both."""
        if any(s["entry"] == entry and not s["session"] for s in self.state()["current"]):
            self.tick(1)

    def by_hand(self, entry: str, alive: bool = True) -> str:
        """Somebody starts a session for ``entry``. Its name as ``session start`` keeps it."""
        name = f"{self.queue.find(entry).ref}-{entry}-1a2b3c4d".lower()
        self.others = [_row("1a2b3c4d", name=name, hosts=[_host(name="mine", hid="hh", alive=alive)])]
        return name

    def lands(self, entry: str) -> None:
        """Its session was torn down, its work merged."""
        self.bound(entry)
        self.ends[f"s{entry}"] = "done"
        if self.files.shared is not None:
            self.files.shared.over(entry, landed=True)

    def says(self, entry: str, *parts: str, unknown: str | None = None) -> str:
        """The look of ``entry`` answers, as ``session parts`` writes it."""
        self.bound(entry)
        self.files.look()
        found = self.files.shared.answer(entry, list(parts) or None, self.now)
        self.queue.declare(entry, list(parts) or None, unknown)
        if found.kind == "put back":
            self.ends[f"s{entry}"] = "abandoned"
            self.files.shared.over(entry, landed=False)
        return found.kind

    def said(self) -> list[str]:
        return [n.message for n in self.notifier.sent]
