"""The chain as the phone sees it, and the actions it offers (ADR-027 increment 3).

The phone panel shows each project's chain and acts on it (rulings 14 to 16).
This module is the one place that says what it shows and what may be done:

* **The read** (:class:`ChainReader`): one read of the chain ledger (without
  its lock, as ``oracle next`` reads it), each registered project's queue and
  the plan's usage hold, at the moment the page or an action asks. Nothing is
  written. The CLI builds the reader with the usage seam and the cap it hands
  the chain step (``_oracle_chain_reader``), and gives it to the page's
  ``RemoteActions``; a server without one shows no chain and offers nothing.
* **What is offered** (``offered`` on each project, and the machine's): the
  queue's up, down and remove, the proposals' start, pause or resume, and the
  greenlight only while the hold is ``unknown`` (D25). A chain that follows
  nothing and is not paused offers start on its first runnable entry too
  (ADR-042 D11, BUG_191): since ADR-038 nothing else starts an idle chain. ``oracle/panel`` words
  what is offered and draws a button for nothing else. The stall's Continue,
  Retry and Close and a landed window's Close and Leave open were withdrawn
  by ADR-038 increment 2 (D7).
* **What the user is told, and does in the session** (ADR-038 D7, D8): each
  project's ``stuck`` sessions, read from the scan's rows (the ``stuck``
  signal with cause ``reported``), and its waiting window, a kept window whose
  hand-over was withheld, with the entries it was told of.
* **Each followed start** (ADR-046 D8, D21): ``current`` lists them, each with
  its own ``standing``, whether it is still ``starting`` and its session's
  ``row`` of the scan, which the panel files as it files every row;
  ``landed`` lists the landed windows.
* **A job with no window** (ADR-038 D19, D22): a start's ``lost``, why and when
  the next try is due, the statuses ``reopening`` and ``stuck``, and, once its
  tries are spent, ``renew``, beside Pause while another task goes on and else in
  its place (BUG_210), which runs ``oracle chain
  resume``; for any other reason resuming would open nothing, so Pause stays.
* **An idle chain** (ADR-038 ruling 16, D21): ``idle``, what it waits for, and
  the statuses ``starting_soon``, ``window_held`` (the open window that holds
  the queue, by name), ``limit_held`` (hours or a cap the user set) and
  ``not_running`` (its starts did not come up).
* **What a landing left** (ADR-031 increment 4, D13): a landed window's
  ``ending`` and ``ongoing`` states and its landing's ``outcome``, the
  windows kept open beside the chain, and the day's starts: the chained
  ones from the ledger and every session started, counted by the
  ``sessions`` reader the CLI injects (D12 has the CLI count them).
* **What an entry waits on** (ADR-027 ruling 22, D70): each entry's
  dependencies not yet finished, judged by ``core/queue.waiting`` over the
  work items' standing the ``standings`` reader returns (read only when some
  queued entry waits), and no Remove offered on an entry another waits on.
* **A loop of waits** (ADR-027 ruling 25, D81; ADR-038 ruling 14, D12, D13):
  each project's ``loops`` (``core/queue.loops``, each with the wait to drop
  and its command) and the ``hold`` that stops its chain, if one does
  (``oracle/chain.walk``); on each entry, the ``loop`` it is in, whether a
  loop ``held`` it, and the dependency its wait ``needs`` started, which
  :func:`first_runnable` offers in its place. All of it is judged under the
  project's own ``oracle.chain`` settings (the ``settings`` reader), as the
  hand-over judges it, and a hold over a chain that runs nothing is the
  status ``loop_held`` (D13).
* **A proposal's three actions** (ADR-043 ruling 6, D9, I5): Add to queue…
  (``accept`` on a queued entry of the ``propose`` mode, ``add_item`` on a
  backlog proposal) and Dismiss… (``dismiss`` on every proposed entry, also where
  others wait for it, BUG_287) whatever the chain does, beside D34's start; each proposal
  carries its entry's ``mode``, so the panel can tell an entry the project's
  own chain setting proposes, which is on the queue already.
* **The step** (:func:`derive`): the ``invariant`` argv an offered action runs,
  with its folder and the facts its confirm names, derived from a fresh read,
  each action's argv one entry of a table. A move, a remove and an accept carry the
  position the read saw (``--if-queued-at``), so the queue refuses it under its lock if
  the entry moved since; a dismiss carries the queue's digest, since who waits for the
  suggestion is part of what was asked.
* **A suggestion** (BUG_287, DEC_ADR_045_B287): until when it is put off on the Mac's day of
  the read (``today``), who waits for it (``awaited``) and which suggestions stand behind it
  (``behind``), as ``core/suggestions`` judges them; and, where one serves an item, whether that
  is open and what the project does with its ``backlog``, for what a dismissal lets go.

* **A task's sheet** (ADR-045 I5, I7): what the new app's lines and sheets need
  beside today's page. Each entry's ``unmet`` waits, whole, its route (``methodology``), its
  ``model``, its ``effort`` and who ``signed`` it, and whether its work is ``closed`` on the
  backlog; each start's time and whether its session is still ``work_free``; the queue's
  ``digest``, the open ``windows`` that hold the chain, and the sessions whose
  window may be closed (``closable``). The actions the sheet adds are
  ``oracle/deeds``' table: this module offers and derives them beside its own,
  with the words of their sheet in ``Derived.plan``, and knows none by name.

An action is named by a key, ``<project key>|chain:<action>[:<entry or item>]``,
which no row of the scan can have; the greenlight's project is ``oracle``,
since it is the machine's. Nothing here imports ``hosts/`` or runs anything.
"""

from __future__ import annotations

import re
import time
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any

from ..core import onelook, suggestions
from ..core.errors import InvariantError
from ..core.queue import (
    BACKLOG,
    DELIVERED,
    FAILED,
    ITEM_CLOSED,
    ITEM_OPEN,
    QUEUED,
    Queue,
    held_by,
    loop_document,
    loops,
    queue_digest,
    waiters,
    waiting,
)
from ..core.queue import PROPOSE as ENTRY_PROPOSE
from . import batch, chain, deeds, projectreads
from .batchstep import FAILURES
from .moments import local
from .scan import ROW_SESSION, STAGE_EARLY
from .signals import STUCK, STUCK_REPORTED
from .startsession import open_windows
from .titles import titled
from .usage import DEFAULT_WEEKLY_MAX, OVER, UNCHECKED, UNKNOWN, PlanUsage, hold, spent

CLI = "invariant"
#: The subject an action key carries after the project: ``chain:<action>``.
SUBJECT = "chain"
#: The greenlight's project: it holds or lets go every project at once.
MACHINE = "oracle"

MOVE_UP = "move_up"
MOVE_DOWN = "move_down"
REMOVE = "remove"
START = "start"
START_ITEM = "start_item"
PAUSE = "pause"
RESUME = "resume"
GREENLIGHT = "greenlight"
#: Resume on a chain that is not paused: the tries to reopen its job's window
#: start over (ADR-038 D19).
RENEW = "renew"
#: A proposal's Add to queue… on its entry, and on a backlog item (ADR-043 D9).
ACCEPT = "accept"
ADD_ITEM = "add_item"
#: A proposal's Dismiss… (ADR-043 D9, BUG_287).
DISMISS = "dismiss"
_WITH_ARG = frozenset({MOVE_UP, MOVE_DOWN, REMOVE, START, START_ITEM, ACCEPT, ADD_ITEM,
                       DISMISS, *deeds.DEEDS})
_BARE = frozenset({PAUSE, RESUME, GREENLIGHT, RENEW})

#: A project's chain, in one word: what the Projects row and the screen say.
RUNNING = "running"
STARTING = "starting"
PAUSED = "paused"
HELD = "held"
#: A loop holds the chain, and nothing runs (ADR-038 D13).
LOOP_HELD = "loop_held"
WAITING = "waiting"
IDLE = "idle"
#: The followed job has no window: the chain reopens it by itself, or waits for
#: the user (ADR-038 D22). Both are ``chainstep.standing``'s ``stuck``.
REOPENING = "reopening"
STUCK_CHAIN = "stuck"
#: An idle chain with work to start (ADR-038 D21): it starts by itself soon, an
#: open window or a limit holds it, or its starts did not come up and it stopped.
STARTING_SOON = "starting_soon"
#: A batch runs nothing just now, and its next work starts as soon as it can (ADR-046 I8).
STARTING_NEXT = "starting_next"
#: It runs nothing and has no next entry: a session started by hand has what is left, or
#: another thing that ends by itself holds it.
HAND_HELD, NOT_YET = "hand_held", "not_yet"
#: It is over, and its end is tried again.
BATCH_ENDING = "batch_ending"
#: It runs nothing, and too many of its entries in a row did not start.
STOPPED = "stopped"
WINDOW_HELD = "window_held"
#: Hours or a cap the user set hold it; ``idle.limit`` says which.
LIMIT_HELD = "limit_held"
LIMIT_HOURS = chain.HOURS
LIMIT_DAILY = chain.DAILY_CAP
LIMIT_MACHINE = chain.MACHINE_CAP
#: No limit: a looser setting of the user's own that nobody allowed (ADR-045 I17).
LIMIT_UNALLOWED = chain.UNALLOWED
#: Nor is this one: too little free space on this machine (ADR-051 D8).
LIMIT_SPACE = chain.SPACE
#: The limits with words of their own, an idle chain's and a batch's.
_LIMITS = frozenset({LIMIT_HOURS, LIMIT_DAILY, LIMIT_MACHINE, LIMIT_UNALLOWED, LIMIT_SPACE})
NOT_RUNNING = "not_running"
UNREAD = "unread"

#: The weekly usage's holds a read's ``usage.hold`` names (``oracle/usage``),
#: for a reader that words a held chain by its hold (ADR-043 increment 6).
HOLD_OVER = OVER
HOLD_UNKNOWN = UNKNOWN
#: The limit cannot be read, so nothing is said of the week's share: the user's own settings hold
#: the chain then, and each project that cannot be read says so.
HOLD_UNCHECKED = UNCHECKED

#: Where an unreadable project's error came from.
FROM_LEDGER = "ledger"
FROM_QUEUE = "queue"

#: What a work item's id holds, whatever its project's prefix.
_ITEM = re.compile(r"(?:IDEA|BUG)_\w")

#: A kept window whose hand-over was withheld: the waiting window (ADR-038 D8).
_WITHHELD = "withheld"


def action_key(project: str, action: str, arg: str | None = None) -> str:
    """The key an action is confirmed and run by."""
    return f"{project}|{SUBJECT}:{action}" + (f":{arg}" if arg else "")


def parse_key(key: str) -> tuple[str, str, str | None] | None:
    """``(project, action, arg)`` for an action key; ``None`` for any other key."""
    project, sep, subject = key.rpartition("|")
    if not sep or not subject.startswith(f"{SUBJECT}:"):
        return None
    action, _, arg = subject[len(SUBJECT) + 1:].partition(":")
    if action in _WITH_ARG and arg:
        return project, action, arg
    if action in _BARE and not arg:
        return project, action, None
    return None


def job_row(key: str) -> str:
    """What a chain action's job is keyed by: one chain action per project at a time."""
    return f"{key.rpartition('|')[0]}|{SUBJECT}"


def _offer(project: str, action: str, arg: str | None = None) -> dict[str, Any]:
    return {"action": action, "arg": arg, "key": action_key(project, action, arg)}


# -- the readers the CLI's reader uses by default ---------------------------------------


def item_title(root: str, ref: str) -> str | None:
    """A backlog item's title in the project at ``root``; ``None`` when it cannot be read."""
    try:
        items = projectreads.backlog_of(root).items
    except (InvariantError, OSError, ValueError):
        return None
    return next((item.title for item in items if item.id == ref), None)


def item_standings(root: str) -> Mapping[str, tuple[str, str]]:
    """Each work item's standing for a wait in the project at ``root`` (ruling 22)."""
    return projectreads.backlog_of(root).standings


def chain_settings(root: str) -> chain.ChainSettings:
    """The ``oracle.chain`` settings of the project at ``root``."""
    return chain.ChainSettings.from_manifest(projectreads.settings_of(root))


def _read_ledger(home: Path) -> dict[str, Any]:
    from .chainstep import read_ledger

    return read_ledger(home)


def _kept_hosts(state: dict[str, Any]) -> list[str]:
    from .chainstep import kept_hosts

    return kept_hosts(state)


def _started_today(state: Mapping[str, Any], now: float) -> int:
    from .chainstep import started_today

    return started_today(state, now)


# -- the read -------------------------------------------------------------------------


@dataclass
class ChainReader:
    """Reads the chain for the phone: the ledger, the queues, the usage hold.

    ``usage`` is the plan's last reading, the seam the chain step reads it
    through; ``cap`` says what ``chain.weekly_usage_max`` is now. ``queues``, ``titles``
    and ``ledger`` replace the project readers in a test.
    """

    home: Path
    usage: Callable[[], PlanUsage | None]
    cap: Callable[[], float] = lambda: DEFAULT_WEEKLY_MAX
    #: The project's sessions started on the local day of the epoch given, by
    #: its root (ADR-031 D12); the CLI injects ``oracle chain status``'s count.
    #: ``None``: no count, and ``sessions_today`` is ``null``.
    sessions: Callable[[str, float], int | None] | None = None
    clock: Callable[[], float] = time.time
    queues: Callable[[str], Queue] | None = None
    titles: Callable[[str, str], str | None] = item_title
    ledger: Callable[[Path], dict[str, Any]] = _read_ledger
    #: Each work item's ``(standing, status)`` by the project's root, read only
    #: when a queued entry waits (ruling 22) or one failed (ADR-045 I7).
    standings: Callable[[str], Any] = item_standings
    #: The project's ``oracle.chain`` settings by its root, read only when an entry
    #: that is no suggestion is queued: whether it starts by itself; and when one
    #: waits: the walk the hand-over takes (ADR-038 D13).
    settings: Callable[[str], chain.ChainSettings] = chain_settings
    #: Whether a followed session has done no work yet, by the project's root:
    #: what ``oracle chain yield`` asks, asked only where the scan's row shows none.
    work_free: Callable[[str, str], bool] = chain.work_free

    def queue_of(self, root: str) -> Queue:
        """The queue of the project at ``root``, where it lies now."""
        if self.queues is not None:
            return self.queues(root)
        from ..core.queue import read_queue

        return read_queue(projectreads.queue_of(root))

    def title_of(self, root: str, ref: str) -> str | None:
        """Work item ``ref``'s title. It is read out of the whole backlog, so of what no
        item can be called nothing is read."""
        return self.titles(root, ref) if _ITEM.search(ref) else None

    def sessions_of(self, root: str, now: float) -> int | None:
        """The sessions started on the day of ``now`` in the project at ``root``; ``None``
        without a reader or when the count cannot be made."""
        if self.sessions is None:
            return None
        try:
            return self.sessions(root, now)
        except (InvariantError, OSError):
            return None

    def read(self, document: Mapping[str, Any], only: str | None = None) -> dict[str, Any]:
        """The chain of every project ``document`` read (or ``only`` that one).

        ``error`` is why the ledger cannot be read; then nothing is offered
        anywhere. ``usage`` is the hold and the reading behind it, ``offered``
        the machine's own action (the greenlight), ``projects`` each project's
        chain by its key. What it asks of a project it asks as part of the look it is
        made in, so each file is read once in it and none is older (DEC_ADR_050_D9).
        """
        with onelook.same_look():
            return self._read(document, only)

    def _read(self, document: Mapping[str, Any], only: str | None) -> dict[str, Any]:
        now = self.clock()
        reading = self.usage()
        try:
            ledger: dict[str, Any] | None = self.ledger(self.home)
            error = None
        except (InvariantError, OSError) as exc:
            ledger, error = None, f"the chain ledger cannot be read: {exc}"
        usage = self._usage(reading, ledger, now)
        projects: dict[str, dict[str, Any]] = {}
        for project in document.get("projects") or []:
            entry = project.get("project") or {}
            key, root = entry.get("key"), entry.get("root")
            if not key or not root or project.get("unread") is not None:
                continue
            if only is not None and key != only:
                continue
            projects[key] = self._project(entry, ledger, error, usage, now,
                                          project.get("rows") or [])
        offered = ([_offer(MACHINE, GREENLIGHT)]
                   if error is None and usage["hold"] == UNKNOWN else [])
        return {"now": now, "error": error, "usage": usage, "offered": offered,
                "projects": projects}

    def _cap(self) -> float | None:
        """The limit as it stands now; ``None`` where it cannot be read, and no other for it."""
        try:
            return self.cap()
        except (InvariantError, OSError, ValueError):
            return None

    def _usage(self, reading: PlanUsage | None, ledger: dict[str, Any] | None,
               now: float) -> dict[str, Any]:
        block = (ledger or {}).get("usage") or {}
        given = block.get("greenlight") if isinstance(block.get("greenlight"), dict) else None
        at = given.get("at_epoch") if given else None
        greenlight = (float(at) if isinstance(at, (int, float)) and not isinstance(at, bool)
                      else None)
        if spent(reading, greenlight):
            greenlight = None
        cap = self._cap()
        held = hold(reading, now, cap, greenlight) if cap is not None else None
        why = age = None
        if held is not None and held.kind == UNKNOWN:
            if reading is None:
                why = "missing"
            elif reading.weekly is None:
                why = "no_weekly"
            else:
                why, age = "stale", now - reading.read_at
        return {
            "hold": UNCHECKED if cap is None else held.kind if held else None,
            "weekly": reading.weekly if reading else None,
            "weekly_resets_at": reading.weekly_resets_at if reading else None,
            "five_hour": reading.five_hour if reading else None,
            "five_hour_resets_at": reading.five_hour_resets_at if reading else None,
            "read_at": reading.read_at if reading else None,
            "cap": cap,
            "greenlight": given.get("at") if given and greenlight is not None else None,
            "held": isinstance(block.get("held"), dict),
            "why": why,
            "age": age,
        }

    def _project(self, entry: Mapping[str, Any], ledger: dict[str, Any] | None,
                 error: str | None, usage: dict[str, Any], now: float,
                 rows: list[dict[str, Any]] | tuple = ()) -> dict[str, Any]:
        key, root = entry["key"], entry["root"]
        out: dict[str, Any] = {
            "key": key, "name": entry.get("name") or "", "root": root, "status": UNREAD,
            "error": error, "error_from": FROM_LEDGER if error else None, "entries": [],
            "queued": [], "paused": None, "current": [], "proposals": [], "offered": [],
            "landed": [], "kept": 0, "chained_today": None,
            "sessions_today": self.sessions_of(root, now), "stuck": _stuck(rows),
            "waiting_window": None, "loops": [], "hold": None, "idle": None, "beside": None,
            "digest": None, "windows": None, "closable": [],
            "today": local(now).date().isoformat(), "dismissed": [], "backlog": None,
        }
        if ledger is None:
            return out
        try:
            queue = self.queue_of(root)
        except (InvariantError, OSError, ValueError) as exc:
            out.update(error=str(exc), error_from=FROM_QUEUE)
            return out
        state = ledger["projects"].get(key) or {}
        paused = state.get("paused") if isinstance(state.get("paused"), dict) else None
        starts = state.get("current") or []
        sessions = {row["session_id"]: row for row in rows
                    if row.get("kind") == ROW_SESSION and row.get("session_id")}
        standings = self._standings_of(root, queue)
        waits = waiting(queue, standings)
        found = loops(queue) if waits else []
        entries = [_entry(e, n, waits.get(e.id), bool(waiters(queue, e.id)),
                          _is_closed(e, standings))
                   for n, e in enumerate(queue.entries, start=1)]
        settings = self._settings_of(root) if waits or any(
            e.state == QUEUED and e.mode != ENTRY_PROPOSE for e in queue.entries) else None
        _by_hand_on(queue, entries, settings)
        _loops_on(queue, entries, found, standings, settings)
        beside = _beside(state)
        # In a batch a loop holds its own entries, and the others go on (ADR-046 D5).
        hold = (chain.walk(queue, settings, waits, standings).hold
                if settings and waits and beside is None else None)
        queued = [e for e in entries if e["state"] == QUEUED]
        proposals = self._proposals(root, queue, entries, state.get("proposed") or {})
        parts = [e for e in _suggestions_on(queue, entries, proposals, local(now).date())
                 if e["serves"]]
        if parts:
            known = standings or self._items_of(root)
            for part in parts:
                part["serves_open"] = (known or {}).get(part["serves"], (ITEM_OPEN,))[0] == ITEM_OPEN
        out.update(
            entries=entries, queued=[e["id"] for e in queued], paused=paused,
            current=[_current(start, row, _is_starting(start, now),
                              self._is_work_free(root, row))
                     for start in starts for row in [sessions.get(start.get("session"))]],
            proposals=proposals,
            offered=_offers(key, queued, paused, starts, proposals, beside),
            status=_status(state, queued, usage, hold, beside), beside=beside,
            landed=[_landed(window) for window in state.get("landed") or []],
            kept=sum(1 for k in state.get("kept") or [] if isinstance(k, dict)),
            chained_today=_started_today(state, now),
            waiting_window=_waiting(state.get("kept") or []),
            loops=[loop_document(queue, loop) for loop in found], hold=hold,
            idle=state.get("idle"), digest=queue_digest(queue), dismissed=list(queue.dismissed),
            backlog=self._settings_of(root).backlog if parts else None,
            windows=open_windows({"rows": list(rows)}, _kept_hosts(state)),
        )
        # What the sheet adds is judged over the read as it now stands.
        out["closable"] = deeds.closable(out, rows)
        out["offered"] += deeds.offered(out)
        return out

    def _is_work_free(self, root: str, row: Mapping[str, Any] | None) -> bool:
        """Whether the session of ``row`` could be put back (ADR-027 D73). The
        record is asked only while the row shows no work, so a session that
        works costs nothing."""
        if (row is None or row.get("stage") != STAGE_EARLY or row.get("worktree")
                or row.get("plan_total")):
            return False
        try:
            return self.work_free(root, row["session_id"])
        except (InvariantError, OSError, ValueError):
            return False

    def _standings_of(self, root: str, queue: Queue):
        """The work items' standing when a queued entry waits or one failed, else
        ``{}``; ``None`` (an item's wait reads pending) when it cannot be read."""
        if not any(e.state == FAILED or (e.state == QUEUED and e.waits_on)
                   for e in queue.entries):
            return {}
        return self._items_of(root)

    def _items_of(self, root: str) -> Mapping[str, tuple[str, str]] | None:
        """Every work item's standing; ``None`` when the backlog cannot be read."""
        try:
            return self.standings(root)
        except (InvariantError, OSError, ValueError):
            return None

    def _settings_of(self, root: str) -> chain.ChainSettings:
        """The project's ``oracle.chain`` settings.
        Unreadable, the defaults: the queue's own read found the project, so
        only a manifest gone since then gets here, and the hand-over cannot
        run on it either."""
        try:
            return self.settings(root)
        except (InvariantError, OSError, ValueError):
            return chain.ChainSettings()

    def _proposals(self, root: str, queue: Queue, entries: list[dict[str, Any]],
                   proposed: Mapping[str, Any]) -> list[dict[str, Any]]:
        """The proposals the step made that are still open, queue order then backlog. One that
        was taken since is on the line, though the step has not looked again yet."""
        found: list[dict[str, Any]] = []
        for entry in entries:
            if entry["state"] != QUEUED:
                continue
            own = entry["mode"] == ENTRY_PROPOSE or entry["added_by"] == BACKLOG
            token = next((t for t, holds in ((f"entry:{entry['id']}", own),
                                             (f"queue:{entry['id']}", True))
                          if holds and t in proposed), None)
            if token is not None:
                found.append({"source": "queue", "entry": entry["id"], "ref": entry["ref"],
                              "title": None, "brief": entry["brief"], "mode": entry["mode"],
                              "since": _since(proposed[token])})
        named = {e.ref for e in queue.entries}
        for token in sorted(proposed):
            source, _, ref = token.partition(":")
            if source != "backlog" or not ref or ref in named:
                continue
            found.append({"source": "backlog", "entry": None, "ref": ref,
                          "title": self.title_of(root, ref), "brief": None, "mode": None,
                          "since": _since(proposed[token])})
        return found


def _since(mark: Any) -> str | None:
    return mark.get("since") if isinstance(mark, dict) else None


def _is_closed(entry, standings: Mapping[str, tuple[str, str]] | None) -> bool:
    """Whether a failed entry's work, or the item it serves, is over on the
    backlog, so that it is not tried again. What was not read is not said to be."""
    return entry.state == FAILED and any(
        (standings or {}).get(item or "", ("",))[0] in (DELIVERED, ITEM_CLOSED)
        for item in (entry.ref, entry.serves))


def _entry(entry, position: int, unmet=None, waited_on: bool = False,
           closed: bool = False) -> dict[str, Any]:
    """An entry as the phone reads it; ``waits_on`` its dependencies not yet
    finished, ``unmet`` the same with how each stands, ``waited_on`` whether a
    queued entry waits on it (ruling 22). Of a signature only who gave it: the
    record is for the launch to verify (ADR-037 D26)."""
    signed = entry.signed if isinstance(entry.signed, Mapping) else None
    return {"id": entry.id, "ref": entry.ref, "state": entry.state, "mode": entry.mode,
            "brief": entry.brief, "added_by": entry.added_by, "reason": entry.reason,
            "triage_of": entry.triage_of, "retry_of": entry.retry_of,
            "serves": entry.serves, "increment": entry.increment, "blind": entry.blind,
            "waits_on": [w.on for w in unmet or ()], "waited_on": waited_on,
            "unmet": [w.to_dict() for w in unmet or ()], "methodology": entry.methodology,
            "model": entry.model, "effort": entry.effort,
            "signed": {"by": signed.get("by")} if signed else None, "closed": closed,
            "session": entry.session, "position": position,
            "put_off": None, "awaited": [], "behind": [], "serves_open": None, "by_hand": False}


def _by_hand_on(queue: Queue, entries: list[dict[str, Any]],
                settings: chain.ChainSettings | None) -> None:
    """Each queued entry's ``by_hand``: whether only the user starts it, as the project's
    ``settings`` have it, which are ``None`` where at most suggestions are queued: only the
    user starts these, whatever is set."""
    for entry, said in zip(queue.entries, entries, strict=True):
        said["by_hand"] = entry.state == QUEUED and (
            settings is None or not chain.starts_by_itself(entry, settings))


def _suggestions_on(queue: Queue, entries: list[dict[str, Any]],
                    proposals: list[dict[str, Any]], today: date) -> list[dict[str, Any]]:
    """Each suggestion's ``put_off`` (``{"until"}``, or ``None``), and the ids of those that
    wait for it: ``awaited``, each that waits for it itself, and ``behind``, the suggestions
    that wait for it or for one of these (BUG_287). A proposal says its entry's ``put_off``.
    The suggestions among ``entries`` are what comes back."""
    found = []
    proposed = {p["entry"] for p in proposals}
    deps = {e["id"]: e["waits_on"] for e in entries}
    for entry in entries:
        if entry["state"] != QUEUED or not (
                entry["mode"] == ENTRY_PROPOSE or entry["id"] in proposed):
            continue
        found.append(entry)
        off = suggestions.standing(queue.find(entry["id"]), today)
        entry.update(
            put_off={"until": off.until} if off is not None else None,
            awaited=[e.id for e in suggestions.awaiting(queue, [entry["id"]], deps)],
            behind=[e.id for e in suggestions.behind(queue, entry["id"], deps)])
    off_of = {e["id"]: e["put_off"] for e in entries}
    for proposal in proposals:
        proposal["put_off"] = off_of.get(proposal["entry"])
    return found


def _loops_on(queue: Queue, entries: list[dict[str, Any]], found, standings,
              settings: chain.ChainSettings | None) -> None:
    """Each waiting entry's ``loop`` (the words of the loop it is in), ``held``
    (a loop holds it) and ``needs`` (the dependency a start by hand takes in
    its place, under the project's ``settings``), ADR-027 D81 and ADR-038 D12.
    ``settings`` is ``None`` only when no entry waits, so none is asked."""
    member = {e: loop.said() for loop in found for e in loop.entries}
    for entry in entries:
        entry["loop"] = member.get(entry["id"])
        entry["held"] = False
        entry["needs"] = None
        if entry["state"] != QUEUED or not entry["waits_on"] or settings is None:
            continue
        if held_by(queue, entry["id"], found) is not None:
            entry["held"] = True
            continue
        dependency = chain.dependency_of(queue, queue.find(entry["id"]),
                                         settings, standings, by_hand=True)
        entry["needs"] = dependency.id if dependency is not None else None


def _current(start: Mapping[str, Any], row: Mapping[str, Any] | None = None,
             starting: bool = False, work_free: bool = False) -> dict[str, Any]:
    """A followed start as the phone reads it, with its session's ``row`` (``None``
    without one): what that says of the task is the panel's to judge, where it
    files every row (ADR-046 D21). ``spent``: it is not tried once more to reopen its window,
    which the ledger says only a minute after that closed."""
    from .chainstep import REOPEN_DELAYS

    return {"id": start.get("id"), "entry": start.get("entry"), "ref": start.get("ref"),
            "state": start.get("state"), "name": start.get("name"),
            "session": start.get("session"), "reproduce": bool(start.get("reproduce")),
            "lost": start.get("lost"), "tries": len(start.get("reopens") or []),
            "spent": len(start.get("reopens") or []) >= len(REOPEN_DELAYS),
            "standing": _start_status(start), "starting": starting, "row": row,
            "at_epoch": start.get("at_epoch"), "work_free": work_free}


def _beside(state: Mapping[str, Any]) -> dict[str, Any] | None:
    """What the page and the app need of a batch (ADR-046 D7, I8): the entry that is next,
    what holds it, under an idle chain's names for a limit, whether too many of its
    entries in a row did not start (``failed`` of them), so that it waits for a resume,
    whether it is ending, so that nothing new starts in it, and whether all that keeps its
    entries off is a session started by hand."""
    found = state.get("batch")
    if not found:
        return None
    hold = found.get("hold") or {}
    stopped = hold.get("kind") == FAILURES
    return {"next": found.get("next"), "limit": None if stopped else hold.get("kind"),
            "withheld": hold.get("why"), "stopped": stopped,
            "failed": int((state.get("tried") or {}).get("failed") or 0) if stopped else 0,
            "winding": bool(found.get("winding")),
            "by_hand": _only_by_hand(found.get("passed") or {})}


def _only_by_hand(passed: Mapping[str, Any]) -> bool:
    """Whether a session started by hand has an entry of the batch or a file of one, and none
    of them waits for a second try. With nothing running nobody else can have a file."""
    kinds = {said["kind"] for said in passed.values()}
    return bool(kinds & {batch.BY_HAND, batch.TAKEN}) and batch.REFUSED not in kinds


def _beside_status(beside: Mapping[str, Any]) -> str:
    """What a batch that runs nothing does: a start is said to come only where one can."""
    if beside["winding"]:
        return BATCH_ENDING
    if beside["stopped"]:
        return STOPPED
    if beside["limit"] in _LIMITS:
        return LIMIT_HELD
    if beside["next"] or beside["limit"]:
        return STARTING_NEXT
    return HAND_HELD if beside["by_hand"] else NOT_YET


def _is_starting(start: Mapping[str, Any], now: float) -> bool:
    """Whether a start's window is opening, or has been open too short a time for
    its session to be there."""
    from .chainstep import LAUNCHING, UNBOUND_SECONDS

    if start.get("state") == LAUNCHING:
        return True
    appeared = start.get("appeared_epoch")
    return (not start.get("session") and not start.get("lost")
            and isinstance(appeared, (int, float)) and now - appeared < UNBOUND_SECONDS)


def _start_status(start: Mapping[str, Any]) -> str:
    """One followed start's status: ``chainstep.start_standing``, a job with no
    window told apart by whether a try to reopen it is due."""
    from .chainstep import start_standing

    said = start_standing(start)
    return REOPENING if said == STUCK_CHAIN and not _given_up(start) else said


def _given_up(start: Mapping[str, Any]) -> bool:
    """Whether the followed job has no window and nothing will reopen it."""
    lost = start.get("lost")
    return bool(lost) and lost.get("next_epoch") is None


def _renewable(start: Mapping[str, Any]) -> bool:
    """Whether resuming would reopen the job's window: only spent tries are
    renewed (ADR-038 D22); no other reason is a try that is missing."""
    return (start.get("lost") or {}).get("why") == chain.LOST_SPENT


def _landed(landed: Mapping[str, Any]) -> dict[str, Any]:
    """A landed window as the phone shows it: its state and its landing's outcome."""
    record = landed.get("exit") if isinstance(landed.get("exit"), dict) else {}
    return {"id": landed.get("id"), "entry": landed.get("entry"), "ref": landed.get("ref"),
            "name": landed.get("name"), "pid": landed.get("pid"),
            "session": landed.get("session"), "state": landed.get("state"),
            "outcome": record.get("outcome")}


def _stuck(rows) -> list[dict[str, Any]]:
    """The project's sessions that reported they are stuck (ADR-038 ruling 8):
    the rows carrying the ``stuck`` signal of cause ``reported``."""
    found = []
    for row in rows:
        if row.get("kind") != ROW_SESSION:
            continue
        if not any(s.get("kind") == STUCK and s.get("cause") == STUCK_REPORTED
                   for s in row.get("signals") or []):
            continue
        report = row.get("report") or {}
        found.append({"session": row.get("session_id"), "name": row.get("name"),
                      "outcome": report.get("outcome"), "note": report.get("note")})
    return found


def _waiting(kept) -> dict[str, Any] | None:
    """The waiting window as the phone shows it (ADR-038 D8), else ``None``."""
    found = [k for k in kept if isinstance(k, dict) and k.get("why") == _WITHHELD
             and k.get("gone_since_epoch") is None]
    if not found:
        return None
    window = found[-1]
    return {"name": window.get("name"), "session": window.get("session"),
            "told": [t.get("entry") for t in window.get("told") or [] if isinstance(t, dict)]}


#: An idle chain's status by what its ``idle`` record says, the first that holds,
#: in the order ``chain.idle_line`` says them.
_IDLE_STATUS = (("failed", NOT_RUNNING), ("window", WINDOW_HELD), ("withheld", LIMIT_HELD),
                ("due_epoch", STARTING_SOON))


def _status(state: Mapping[str, Any], queued: list[dict[str, Any]], usage: Mapping[str, Any],
            hold: Mapping[str, Any] | None = None, beside: Mapping[str, Any] | None = None) -> str:
    """The chain in one word: the ledger's own (``chainstep.standing``), and for
    a chain that follows nothing what it waits for. A loop's hold (ADR-038
    D13) goes ahead of the weekly usage's: only the user's queue edit ends it."""
    from .chainstep import standing

    said = standing(state)
    if said == STUCK_CHAIN and not any(_given_up(start) for start in state["current"]):
        return REOPENING
    if said != IDLE:
        return said
    if hold:
        return LOOP_HELD
    if usage["hold"] in (OVER, UNKNOWN) and any(e["mode"] != ENTRY_PROPOSE for e in queued):
        return HELD
    if beside is not None:
        return _beside_status(beside)
    idle = state.get("idle") or {}
    return next((status for name, status in _IDLE_STATUS if idle.get(name)),
                WAITING if queued else IDLE)


def _controls(paused, current, beside: Mapping[str, Any] | None) -> list[str]:
    """Pause and Resume, each where it does something: Resume of a pause, of a job's spent
    tries or of a batch that stopped starting, and Pause beside it while anything goes on that it
    would hold (BUG_210)."""
    if paused:
        return [RESUME]
    renewable = [_renewable(start) for start in current or ()]
    if beside is not None and beside["stopped"]:
        return [RENEW if any(renewable) else RESUME, PAUSE]
    if not any(renewable):
        return [PAUSE]
    return [RENEW] if all(renewable) and beside is None else [RENEW, PAUSE]


def _offers(key: str, queued: list[dict[str, Any]], paused, current,
            proposals: list[dict[str, Any]],
            beside: Mapping[str, Any] | None = None) -> list[dict[str, Any]]:
    offered = []
    last = len(queued) - 1
    for n, entry in enumerate(queued):
        if n > 0:
            offered.append(_offer(key, MOVE_UP, entry["id"]))
        if n < last:
            offered.append(_offer(key, MOVE_DOWN, entry["id"]))
        if not entry.get("waited_on"):
            offered.append(_offer(key, REMOVE, entry["id"]))
    offered += [_offer(key, action) for action in _controls(paused, current, beside)]
    offered += _proposal_offers(key, queued, proposals)
    if not current and beside is None:
        startable = {p["entry"] for p in proposals if p["entry"]}
        startable |= {e["id"] for e in queued if e["mode"] == ENTRY_PROPOSE}
        head = None if paused else first_runnable(queued)
        if head is not None:
            startable.add(head)
        for entry in queued:
            if entry["id"] in startable:
                offered.append(_offer(key, START, entry["id"]))
        for proposal in proposals:
            if proposal["source"] == "backlog":
                offered.append(_offer(key, START_ITEM, proposal["ref"]))
    return offered


def _proposal_offers(key: str, queued: list[dict[str, Any]],
                     proposals: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """A proposal's Add to queue… and Dismiss…, whatever the chain does (ADR-043
    D9): ``accept`` on every queued entry of the ``propose`` mode, ``dismiss`` on
    it and on every other proposed entry, whoever waits for it (BUG_287), and
    ``add_item`` on every backlog proposal. An entry the project's chain setting
    proposes is on the queue already, so ``queue accept`` would refuse it and it
    is not offered."""
    proposed = {p["entry"] for p in proposals if p["entry"]}
    offered = []
    for entry in queued:
        own = entry["mode"] == ENTRY_PROPOSE
        if own:
            offered.append(_offer(key, ACCEPT, entry["id"]))
        if own or entry["id"] in proposed:
            offered.append(_offer(key, DISMISS, entry["id"]))
    offered += [_offer(key, ADD_ITEM, p["ref"]) for p in proposals if p["source"] == "backlog"]
    return offered


def first_runnable(queued: list[dict[str, Any]]) -> str | None:
    """The first queued entry an idle chain would start (ADR-042 D11): no
    proposal, waiting on nothing unfinished, or the dependency a waiting
    entry's wait ``needs`` (ADR-038 D12); ``None`` when there is none, or when
    a loop holds an entry above it (D11)."""
    for entry in queued:
        if entry["mode"] == ENTRY_PROPOSE:
            continue
        if entry.get("held"):
            return None
        if not entry.get("waits_on"):
            return entry["id"]
        if entry.get("needs"):
            return entry["needs"]
    return None


# -- the step -------------------------------------------------------------------------


@dataclass(frozen=True)
class Derived:
    """An offered action as the step it runs, with what its confirm names."""

    action: str
    arg: str | None
    project: str
    #: The project's name; empty for the machine's greenlight.
    name: str
    argv: tuple[str, ...]
    cwd: str
    facts: dict[str, Any]
    #: The task it is about, by the name its line gives it, for the app's sheets.
    #: ``None`` where it is about none, or one without a title.
    task: str | None = None
    #: An action of ``oracle/deeds``' with its sheet's own words, else ``None``.
    plan: deeds.Plan | None = None


#: What an action's argv is built from: the project, its argument and its facts.
Argv = Callable[[str, str | None, Mapping[str, Any]], tuple[str, ...]]


def _move_argv(project: str, arg: str | None, facts: Mapping[str, Any]) -> tuple[str, ...]:
    return (CLI, "queue", "move", str(arg), "--to", str(facts["other_position"]),
            "--if-queued-at", str(facts["position"]))


def _remove_argv(project: str, arg: str | None, facts: Mapping[str, Any]) -> tuple[str, ...]:
    return (CLI, "queue", "remove", str(arg), "--if-queued-at", str(facts["position"]))


def _dismiss_argv(project: str, arg: str | None, facts: Mapping[str, Any]) -> tuple[str, ...]:
    return (CLI, "queue", "dismiss", str(arg), "--if-unchanged", str(facts["digest"]))


def _accept_argv(project: str, arg: str | None, facts: Mapping[str, Any]) -> tuple[str, ...]:
    return (CLI, "queue", "accept", str(arg), "--if-queued-at", str(facts["position"]))


def _add_item_argv(project: str, arg: str | None, facts: Mapping[str, Any]) -> tuple[str, ...]:
    return (CLI, "queue", "add", str(arg))


def _start_argv(project: str, arg: str | None, facts: Mapping[str, Any]) -> tuple[str, ...]:
    return (CLI, "oracle", "chain", START, project, "--entry", str(arg))


def _start_item_argv(project: str, arg: str | None,
                     facts: Mapping[str, Any]) -> tuple[str, ...]:
    return (CLI, "oracle", "chain", START, project, "--item", str(arg))


def _chain_verb(action: str) -> Argv:
    def argv(project: str, arg: str | None, facts: Mapping[str, Any]) -> tuple[str, ...]:
        return (CLI, "oracle", "chain", action, project)
    return argv


#: Each project action's argv, one entry per action (ADR-043 I5): a new action is
#: a new entry here, not a branch in :func:`derive`.
_ARGV: dict[str, Argv] = {
    MOVE_UP: _move_argv,
    MOVE_DOWN: _move_argv,
    REMOVE: _remove_argv,
    DISMISS: _dismiss_argv,
    ACCEPT: _accept_argv,
    ADD_ITEM: _add_item_argv,
    START: _start_argv,
    START_ITEM: _start_item_argv,
    PAUSE: _chain_verb(PAUSE),
    RESUME: _chain_verb(RESUME),
    RENEW: _chain_verb(RESUME),
}


def _no_facts(state: Mapping[str, Any], action: str, arg: str | None) -> dict[str, Any]:
    return {}


def _entry_facts(state: Mapping[str, Any], action: str, arg: str | None) -> dict[str, Any]:
    entry = _entry_of(state, arg)
    return {"entry": arg, "ref": entry["ref"], "position": entry["position"]}


def _dismiss_facts(state: Mapping[str, Any], action: str, arg: str | None) -> dict[str, Any]:
    """The suggestion, those that wait for it no longer, the queue that was asked about,
    whether it has an ``item`` in the backlog, what becomes of one it serves that nothing else
    holds (``loose``, ``deeds.let_loose``), whether the setting offers the ``next`` one in its
    place, and whether it goes ``alone``, so that nothing else changes."""
    entry = _entry_of(state, arg)
    awaited = tuple(entry.get("awaited") or ())
    loose, after = deeds.let_loose(state, {arg}), deeds.offered_next(state, {arg})
    return {**_entry_facts(state, action, arg), "digest": state["digest"], "awaited": awaited,
            "item": bool(entry["serves"] or _ITEM.search(entry["ref"])),
            "loose": loose, "next": after, "alone": not (awaited or loose or after)}


def _move_facts(state: Mapping[str, Any], action: str, arg: str | None) -> dict[str, Any]:
    """The moved entry, and the queued one it changes places with."""
    queued = state["queued"]
    other = _entry_of(state, queued[queued.index(arg) + (-1 if action == MOVE_UP else 1)])
    return {**_entry_facts(state, action, arg), "other": other["id"],
            "other_ref": other["ref"], "other_position": other["position"]}


def _item_facts(state: Mapping[str, Any], action: str, arg: str | None) -> dict[str, Any]:
    proposal = next(p for p in state["proposals"] if p["ref"] == arg)
    return {"ref": arg, "title": proposal["title"]}


def _followed_facts(state: Mapping[str, Any], action: str, arg: str | None) -> dict[str, Any]:
    """The followed jobs a renewed chain reopens."""
    jobs = [start for start in state["current"] if _renewable(start)]
    return {**{name: ", ".join(str(job[name]) for job in jobs) for name in ("entry", "ref")},
            "jobs": len(jobs)}


def _entry_of(state: Mapping[str, Any], entry: str | None) -> dict[str, Any]:
    return next(e for e in state["entries"] if e["id"] == entry)


#: What each action's sheet and argv are told of what it acts on, one entry per action.
_FACTS: dict[str, Callable[[Mapping[str, Any], str, str | None], dict[str, Any]]] = {
    MOVE_UP: _move_facts,
    MOVE_DOWN: _move_facts,
    REMOVE: _entry_facts,
    DISMISS: _dismiss_facts,
    ACCEPT: _entry_facts,
    START: _entry_facts,
    START_ITEM: _item_facts,
    ADD_ITEM: _item_facts,
    PAUSE: _no_facts,
    RESUME: _no_facts,
    RENEW: _followed_facts,
}


def _task_title(state: Mapping[str, Any], arg: str | None,
                titles: Callable[[str, str], str | None]) -> str | None:
    """What the task ``arg`` names goes by on its line, ``None`` where it names none."""
    entry = next((e for e in state["entries"] if e["id"] == arg), None)
    if entry is None:
        return next((p["title"] for p in state["proposals"]
                     if arg is not None and p["ref"] == arg), None)
    items = [item for item in (entry["ref"], entry["serves"]) if item]
    return titled(entry, {item: found for item in items
                          if (found := titles(state["root"], item))})


def _derive_deed(state: Mapping[str, Any], action: str, arg: str, note: str,
                 titles: Callable[[str, str], str | None]) -> Derived | str:
    """An action of the sheet's, planned by its own table."""
    title = _task_title(state, arg, titles)
    plan = deeds.derive(state, action, arg, note, {arg: title} if title else {})
    if isinstance(plan, str):
        return plan
    facts = {"entry": arg, "ref": None, "title": title}
    return Derived(action, arg, state["key"], state["name"], plan.argv, state["root"], facts,
                   title, plan)


def derive(read: Mapping[str, Any], document: Mapping[str, Any], key: str,
           home: Path | str, note: str = "",
           titles: Callable[[str, str], str | None] = lambda root, ref: None) -> Derived | str:
    """The step ``key`` runs now, from a fresh ``read``; a refusal's reason otherwise.

    Only an action the read offers is derived. ``document`` is the same fresh
    scan the read was made from; ``home`` is where the greenlight runs. ``note``
    is what the user wrote on the sheet, for an action that asks for it, and
    ``titles`` a work item's title by its project's root.
    """
    parsed = parse_key(key)
    if parsed is None:
        return f"{key} is not a chain action"
    project, action, arg = parsed
    if read.get("error"):
        return f"{read['error']}; nothing is offered"
    if action == GREENLIGHT:
        if project != MACHINE or not read.get("offered"):
            return ("the weekly usage is not held for an unknown reading; there is nothing "
                    "to go ahead with")
        return Derived(action, None, MACHINE, "", (CLI, "oracle", "chain", GREENLIGHT),
                       str(home), {"usage": dict(read["usage"])})
    state = read["projects"].get(project)
    if state is None:
        return "that project is not registered any more, or the oracle cannot read it now"
    if state["error"]:
        return f"{state['error']}; nothing is offered"
    if action in deeds.DEEDS:
        return _derive_deed(state, action, str(arg), note, titles)
    if (action, arg) not in {(o["action"], o["arg"]) for o in state["offered"]}:
        return _why_not(state, action, arg)
    facts = {"entry": None, "ref": None, "title": None, **_FACTS[action](state, action, arg)}
    argv = _ARGV[action](project, arg, facts)
    return Derived(action, arg, project, state["name"], argv, state["root"], facts,
                   _task_title(state, arg, titles))


def _why_not_queued(state: Mapping[str, Any], action: str, arg: str | None) -> str:
    if arg not in state["queued"]:
        return f"{arg} is not queued any more; nothing was changed"
    if action == REMOVE:
        return f"queued work waits on it, so {arg} is not removed"
    if action == MOVE_UP:
        return f"{arg} is already the first queued entry"
    return f"{arg} is already the last queued entry"


def _why_not_proposal(state: Mapping[str, Any], action: str, arg: str | None) -> str:
    if arg not in state["queued"]:
        return f"{arg} is not queued any more; nothing was changed"
    return f"{arg} is not a proposal: it is an ordinary queued entry"


def _why_not_item(state: Mapping[str, Any], action: str, arg: str | None) -> str:
    return f"{arg} is not a proposal now: an entry names it, or the chain no longer offers it"


def _why_not_start(state: Mapping[str, Any], action: str, arg: str | None) -> str:
    current = state["current"]
    if current:
        followed = ", ".join(str(s.get("entry") or s.get("ref")) for s in current)
        return f"the chain already follows {followed}; start this once that ends"
    return f"{arg} is not offered to start now"


#: Why each action is not offered now, one entry per kind of action.
_WHY_NOT: dict[str, Callable[[Mapping[str, Any], str, str | None], str]] = {
    MOVE_UP: _why_not_queued,
    MOVE_DOWN: _why_not_queued,
    REMOVE: _why_not_queued,
    ACCEPT: _why_not_proposal,
    DISMISS: _why_not_proposal,
    ADD_ITEM: _why_not_item,
    RESUME: lambda state, action, arg: "the chain is not paused",
    RENEW: lambda state, action, arg: "only a job whose tries to reopen its window are "
                                       "spent is tried again",
    PAUSE: lambda state, action, arg: (
        "the chain is already paused" if state["paused"] else
        "the one task it follows has no window and nothing reopens it, so there is nothing to "
        "pause; resume the chain to have it tried again"),
}


def _why_not(state: Mapping[str, Any], action: str, arg: str | None) -> str:
    """Why an action is not offered now, in the words a refusal shows."""
    return _WHY_NOT.get(action, _why_not_start)(state, action, arg)
