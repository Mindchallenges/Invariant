"""The watcher: a tick every few seconds, and one alert per rising edge.

Each tick does these things in order, after it asked once how much is free on this
machine (:class:`~invariant.oracle.spacestep.SpaceStep`, ADR-051 D8), when it was given
that step:

1. **scan** every registered project (:func:`scan_all`, read-only);
2. **assess** it (:func:`assess`) — the ``oracle list --json`` document, with
   the chain's lost jobs (``chainstep.lost_jobs``, ADR-038 D22) and with
   the gate cache's answers as recommendation detail when a
   :class:`~invariant.oracle.gates.GateCache` is given. The cache lives across
   ticks and evaluates in its own threads; a tick waits ``gate_wait`` seconds
   for it at most (none, by default), so a slow rule cannot stretch the tick;
3. **write the snapshot**, ``<oracle home>/oracle/snapshot.json``: that
   document plus ``version``, ``generated``, ``watcher_pid`` and ``interval``,
   atomically replaced, so a reader never sees half of one;
4. **de-duplicate and notify** through the ledger,
   ``<oracle home>/oracle/alerts.json``, and with them the two alerts on the
   free space, whose own block of that ledger is written in the same writing;
5. **the chain step**, when the watcher was given one
   (:class:`~invariant.oracle.chainstep.ChainStep`, ADR-027 increment 2):
   follow, decide and start the next session in each project. It runs after
   the alerts, so a launch never delays one;
6. **the reaper**, when the watcher was given one
   (:class:`~invariant.oracle.reaper.Reaper`, ADR-042 increment 6): end
   invariant's own launched Claude whose session has ended and that nothing
   keeps. It runs after the chain step;
7. **the questions**, when the watcher was given their step
   (:class:`~invariant.oracle.questionstep.QuestionStep`, ADR-045 I8): the
   notice of a new one, a reminder, the line that tells an agent it is
   answered, and the end of what is over. It has nothing to do with a chain,
   so it runs with ``--no-chain`` too.

**The ledger is what makes "once" true.** It maps each alert's signal key to
``{since, notified}``. A key already there is not news. A key the tick no
longer sees is dropped, so the same condition coming back is a new edge and
alerts again; a condition that recurs as a new occurrence has a new
discriminator, so a new key, and alerts again too. There is no repeat timer.
``notified: false`` means the edge is owed: it was seen with no notifier
(``--no-notify``) or delivery failed, and the next tick that can deliver it
does. One exception to dropping: a project that could not be read this tick
keeps its keys, because "cannot read" is not "cleared", and a parse error
must not re-alert everything in the project once it is fixed.

**It restarts itself when invariant changes under it** (BUG_089). The scan
cache's :class:`~invariant.oracle.build.BuildWatch` holds the installed tree
this process started from, and every tick's scan compares it again. Once the
tree has moved and held still, :meth:`Watcher.run` returns between two ticks
with :attr:`Watcher.restarting` set, and the command runs itself again from
the installed code. Nothing is lost: the snapshot and the ledger are on disk,
written whole inside a tick, and the gate cache is evaluated again, as after
any restart. The snapshot names the tree it was made by, under ``build``, so
``oracle status`` and ``doctor`` can say when a watcher is behind.

Only alerts notify; markers never do. The read-modify-write runs under the
home's lock, so two watchers — the daemon and a ``watch --once`` — cannot both
announce one edge. Both files are derived: deleting them costs at most one
repeat of each live alert, and an unreadable ledger is replaced.
"""

from __future__ import annotations

import json
import os
import sys
import time
from collections.abc import Callable, Collection
from dataclasses import dataclass, field
from datetime import datetime, timezone
from functools import partial
from pathlib import Path
from typing import Any

from ..core.errors import StateError
from .appaddress import FRONT, Addresses
from .chainstep import ChainStep, lost_jobs
from .gates import GateCache
from .index import HomeStore, ProjectIndex
from .notify import Notification, Notifier
from .questionstep import QuestionStep
from .reaper import Reaper
from .recommend import assess, row_label
from .scan import ROW_ERROR, ROW_SESSION, ScanCache, row_key, scan_all
from .signals import HIGH, MEDIUM, WAITING, Thresholds
from .spacestep import SpaceStep

SNAPSHOT_FILE = "oracle/snapshot.json"
LEDGER_FILE = "oracle/alerts.json"
SNAPSHOT_VERSION = 1
LEDGER_VERSION = 1
#: What the free space's alert is tried and logged under, beside the projects' own keys.
SPACE_KEY = "the free space"

#: Seconds between ticks. A prompt is seen within one interval plus one tick.
DEFAULT_INTERVAL = 5.0

#: A snapshot older than this many intervals has no watcher behind it.
STALE_INTERVALS = 3

#: The sound a high or medium alert plays. A low one is a silent banner.
ALERT_SOUND = "Glass"
_AUDIBLE = (HIGH, MEDIUM)

#: How long the tries of a tick that fail may take together before what is left waits for the next
#: tick, in seconds. A notifier that is down can take longer to say so than a whole tick may.
FAILING_SECONDS = 2.0


def snapshot_status(home: Path, now: float) -> dict[str, Any]:
    """How old the last tick's snapshot is, and whether a watcher is behind it.

    The age is the file's modification time, which the atomic replace sets on
    every tick. A snapshot older than :data:`STALE_INTERVALS` of its own
    ``interval`` is stale: the watcher that wrote it has stopped, or is stuck.
    No snapshot at all is stale too. A body that cannot be read still has an
    age; its interval falls back to :data:`DEFAULT_INTERVAL`. ``build`` is the
    installed tree the watcher was started from, and ``skew`` its own word on
    being older than the install (BUG_089); each ``None`` when not written.
    """
    path = home / SNAPSHOT_FILE
    try:
        written = path.stat().st_mtime
    except OSError:
        return {"path": str(path), "exists": False, "age": None, "interval": None,
                "stale": True, "watcher_pid": None, "build": None, "skew": None}
    interval, pid, build, skew = DEFAULT_INTERVAL, None, None, None
    try:
        document = json.loads(path.read_text("utf-8"))
    except (OSError, ValueError):
        document = None
    if isinstance(document, dict):
        recorded = document.get("interval")
        if isinstance(recorded, (int, float)) and not isinstance(recorded, bool) and recorded > 0:
            interval = float(recorded)
        pid = document.get("watcher_pid")
        build = document.get("build")
        oracle = document.get("oracle")
        skew = oracle.get("skew") if isinstance(oracle, dict) else None
    age = max(0.0, now - written)
    return {"path": str(path), "exists": True, "age": age, "interval": interval,
            "stale": age > STALE_INTERVALS * interval, "watcher_pid": pid,
            "build": build, "skew": skew}


def _stderr(message: str) -> None:
    print(message, file=sys.stderr, flush=True)


def _iso(epoch: float) -> str:
    """UTC, to the second, ISO 8601 — the attention sidecar's spelling (ADR-007 D9)."""
    return datetime.fromtimestamp(epoch, timezone.utc).isoformat(timespec="seconds")


@dataclass
class TickResult:
    """What one tick saw and did."""

    document: dict[str, Any]
    #: The alerts this tick announced: each new edge, and each owed one it
    #: delivered. ``notified`` says whether a notification went out.
    alerts: list[dict[str, Any]] = field(default_factory=list)
    elapsed: float = 0.0
    snapshot_path: Path | None = None
    ledger_path: Path | None = None
    #: What the chain step did this tick, ``{project, action, detail}`` each.
    chain: list[dict[str, Any]] = field(default_factory=list)
    #: What the reaper did this tick, ``{project, action, detail}`` each.
    reaped: list[dict[str, Any]] = field(default_factory=list)
    #: What was done for the questions this tick, ``{project, action, detail}`` each.
    questions: list[dict[str, Any]] = field(default_factory=list)

    @property
    def rows(self) -> int:
        return sum(len(p["rows"]) for p in self.document["projects"])

    def to_dict(self) -> dict[str, Any]:
        return {
            "snapshot": str(self.snapshot_path),
            "ledger": str(self.ledger_path),
            "rows": self.rows,
            "alerts": self.alerts,
            "chain": self.chain,
            "reaped": self.reaped,
            "questions": self.questions,
            "elapsed": self.elapsed,
        }


class _Sending:
    """What a watcher remembers of its tries to send, so that each alert is tried on its own and one
    that cannot be sent keeps no other back.

    A try that fails can take long: the notifier waits for a program and for a server. So once the
    tries of a tick that failed took :data:`FAILING_SECONDS` together, the tick tries no more, and
    the next one begins with what was not tried, then with what failed longest ago
    (:meth:`in_turn`)."""

    def __init__(self, log: Callable[[str], None],
                 clock: Callable[[], float] = time.monotonic) -> None:
        self._log, self._clock = log, clock
        self._notifier: Notifier | None = None
        self._lost = 0.0
        #: What failed when it was last tried, the longest ago first.
        self._failed: list[str] = []
        #: What this tick was asked to send, also what it did not come to.
        self._asked: set[str] = set()

    def begin(self, notifier: Notifier | None) -> None:
        """A tick begins. Without a notifier nothing is sent, and all of it stays owed. A failure is
        over once nobody asked to send it for a tick: the next one of that key is said again."""
        self._failed = [key for key in self._failed if key in self._asked]
        self._notifier, self._lost, self._asked = notifier, 0.0, set()

    def in_turn(self, keys: Collection[str]) -> list[str]:
        """``keys`` in the order they are tried in. One that is not among them is forgotten."""
        self._failed = [key for key in self._failed if key in keys]
        return [*(key for key in keys if key not in self._failed), *self._failed]

    def sent(self, key: str, notification: Notification) -> bool:
        """Whether ``notification`` went out. Why it did not is said once, until it does
        or is owed no more."""
        self._asked.add(key)
        if self._notifier is None or self._lost >= FAILING_SECONDS:
            return False
        known = key in self._failed
        if known:
            self._failed.remove(key)
        began = self._clock()
        try:
            self._notifier.notify(notification)
        except Exception as exc:  # noqa: BLE001 - owed, tried again in its turn
            self._lost += self._clock() - began
            self._failed.append(key)
            if not known:
                self._log(f"oracle watch: could not notify {key}: {exc}")
            return False
        return True


class Watcher:
    """Scan, assess, write the snapshot, alert once per rising edge."""

    def __init__(
        self,
        index: ProjectIndex,
        notifier: Notifier | None,
        clock: Callable[[], float] = time.time,
        interval: float = DEFAULT_INTERVAL,
        cache: ScanCache | None = None,
        thresholds: Thresholds | None = None,
        sleep: Callable[[float], None] | None = None,
        log: Callable[[str], None] | None = None,
        gates: GateCache | None = None,
        gate_wait: float = 0.0,
        chain: ChainStep | None = None,
        reaper: Reaper | None = None,
        questions: QuestionStep | None = None,
        addresses: Addresses | None = None,
        space: SpaceStep | None = None,
    ) -> None:
        if not interval > 0:
            raise ValueError(f"the interval must be positive, not {interval!r}")
        if gate_wait < 0:
            raise ValueError(f"the gate wait cannot be negative, not {gate_wait!r}")
        self.index = index
        self.notifier = notifier
        self.clock = clock
        self.interval = interval
        self.cache = cache if cache is not None else ScanCache()
        self.thresholds = thresholds or Thresholds()
        self._sleep = sleep
        self.log = log or _stderr
        self.gates = gates
        self.gate_wait = gate_wait
        self.chain = chain
        self.reaper = reaper
        self.questions = questions
        self.space = space
        self._sending = _Sending(self.log)
        #: Where an alert leads in the app; the front alone without them.
        self.addresses = addresses or Addresses(frozenset)
        self.store = HomeStore(index.home)
        #: Set when :meth:`run` returned because invariant changed under it.
        self.restarting = False

    @property
    def snapshot_path(self) -> Path:
        return self.index.home / SNAPSHOT_FILE

    @property
    def ledger_path(self) -> Path:
        return self.index.home / LEDGER_FILE

    # -- one tick -------------------------------------------------------

    def tick(self) -> TickResult:
        started = time.perf_counter()
        now = self.clock()
        if self.space is not None:
            self.space.begin(now)
        snapshots = scan_all(self.index, clock=lambda: now, cache=self.cache)
        reports = (
            self.gates.refresh(snapshots, now, wait=self.gate_wait)
            if self.gates is not None
            else None
        )
        document = assess(snapshots, now, self.thresholds, gates=reports,
                          lost=lost_jobs(self.index.home))
        document.update(
            home=str(self.index.home),
            version=SNAPSHOT_VERSION,
            generated=_iso(now),
            watcher_pid=os.getpid(),
            interval=self.interval,
            build=self.cache.build.started.to_dict(),
        )
        self.store.write(SNAPSHOT_FILE, document)
        alerts = self._announce(document, now)
        chained = self.chain.step(document, now) if self.chain is not None else []
        reaped = self.reaper.step(document, now) if self.reaper is not None else []
        asked = self.questions.step(document, now) if self.questions is not None else []
        return TickResult(
            document=document,
            alerts=alerts,
            chain=chained,
            reaped=reaped,
            questions=asked,
            elapsed=time.perf_counter() - started,
            snapshot_path=self.snapshot_path,
            ledger_path=self.ledger_path,
        )

    def _announce(self, document: dict[str, Any], now: float) -> list[dict[str, Any]]:
        current, unreadable = _alerts_in(document)
        self._replace_if_unreadable()
        announced: list[dict[str, Any]] = []
        with self.store.locked(LEDGER_FILE) as ledger:
            entries = _entries(ledger)
            for key in list(entries):
                kept = any(key.startswith(f"{project}|") for project in unreadable)
                if key not in current and not kept:
                    del entries[key]
            self._sending.begin(self.notifier)
            told = {key: partial(self._tell, entries, key, *seen, now) for key, seen in current.items()}
            if self.space is not None:
                told[SPACE_KEY] = partial(self.space.announce, ledger, now,
                                          partial(self._sending.sent, SPACE_KEY))
            for key in self._sending.in_turn(told):
                announced += told[key]()
        return announced

    def _tell(self, entries: dict[str, dict[str, Any]], key: str, project_name: str, row: dict,
              signal: dict, now: float) -> list[dict[str, Any]]:
        """Send one alert that is owed, and note it in ``entries``: what is new of it, if anything."""
        entry = entries.get(key)
        rising = entry is None
        if entry is None:
            entry = entries[key] = {"since": _iso(now), "notified": False}
        elif entry.get("notified") is not False:
            return []
        if self._sending.sent(key, _notification(project_name, row, signal, self.addresses)):
            entry["notified"] = True
        return [_alert(key, project_name, row, signal, entry)] if rising or entry["notified"] else []

    def _replace_if_unreadable(self) -> None:
        """A ledger that is not a JSON object is derived state: start it again."""
        try:
            document = self.store.read(LEDGER_FILE)
            problem = None if document is None or isinstance(document, dict) else (
                "it is not a JSON object"
            )
        except StateError as exc:
            problem = str(exc)
        if problem:
            self.log(f"oracle watch: replacing an unreadable ledger: {problem}")
            self.store.write(LEDGER_FILE, {"version": LEDGER_VERSION, "alerts": {}})

    # -- the loop -------------------------------------------------------

    def run(
        self,
        once: bool = False,
        max_ticks: int | None = None,
        on_tick: Callable[[TickResult], None] | None = None,
    ) -> None:
        """Tick until stopped. A tick that raises is logged and the loop goes on.

        Returns early, with :attr:`restarting` set, once invariant has changed
        under this process and held still (BUG_089): between ticks, never
        inside one.
        """
        ticks = 0
        while True:
            started = time.monotonic()
            try:
                result = self.tick()
            except Exception as exc:  # noqa: BLE001 - one bad tick must not end the watch
                self.log(f"oracle watch: tick failed: {type(exc).__name__}: {exc}")
            else:
                if on_tick is not None:
                    on_tick(result)
            ticks += 1
            if once or (max_ticks is not None and ticks >= max_ticks):
                return
            if self.cache.build.restart_due():
                self.log("oracle watch: invariant changed under this watcher; restarting "
                         "to run the installed code")
                self.restarting = True
                return
            pause = max(0.0, self.interval - (time.monotonic() - started))
            (self._sleep or time.sleep)(pause)


def _alerts_in(document: dict[str, Any]) -> tuple[dict[str, tuple], set[str]]:
    """Every alert in ``document`` by key, and the projects that could not be read.

    A project left unread by an older oracle (BUG_089) is one that could not be
    read: its keys are kept, not cleared.
    """
    current: dict[str, tuple] = {}
    unreadable: set[str] = set()
    for project in document["projects"]:
        name = project["project"]["name"]
        if project.get("unread") is not None:
            unreadable.add(project["project"]["key"])
        for row in project["rows"]:
            if row["kind"] == ROW_ERROR and not row.get("session_id"):
                unreadable.add(row["project"])
            for signal in row["signals"]:
                if signal["alert"]:
                    current[signal["key"]] = (name, row, signal)
    return current, unreadable


def _entries(ledger: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """The ledger's entries, made readable in place.

    A ledger of another version or shape is started again: it is derived, and
    the cost is one repeat of each live alert. An entry that is not an object
    is dropped.
    """
    alerts = ledger.get("alerts")
    if ledger.get("version") != LEDGER_VERSION or not isinstance(alerts, dict):
        ledger.clear()
        ledger.update(version=LEDGER_VERSION, alerts={})
        return ledger["alerts"]
    for key in [k for k, v in alerts.items() if not isinstance(v, dict)]:
        del alerts[key]
    return alerts


def _opens(row: dict, signal: dict, addresses: Addresses) -> str:
    """Where a tap on the alert leads: to the conversation where it is answered in one, else
    to the task."""
    if signal["kind"] == WAITING:
        return addresses.conversation(row_key(row))
    if row["kind"] == ROW_SESSION and row.get("session_id"):
        return addresses.task(row["project"], row["session_id"])
    return addresses.project(row["project"]) if row["kind"] == ROW_ERROR else FRONT


def _notification(project_name: str, row: dict, signal: dict,
                  addresses: Addresses) -> Notification:
    return Notification(
        title=f"invariant: {project_name}",
        subtitle=row_label(row),
        message=signal["detail"],
        sound=ALERT_SOUND if signal["severity"] in _AUDIBLE else None,
        opens=_opens(row, signal, addresses),
    )


def _alert(key: str, project_name: str, row: dict, signal: dict, entry: dict) -> dict:
    return {
        "key": key,
        "project": project_name,
        "subject": row_label(row),
        "kind": signal["kind"],
        "severity": signal["severity"],
        "detail": signal["detail"],
        "since": entry["since"],
        "notified": entry["notified"],
    }
