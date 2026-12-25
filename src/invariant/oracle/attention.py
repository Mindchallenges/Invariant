"""The attention sidecar: what one host session is waiting on, and since when.

One document per host session, ``<state_root>/attention/<host-id>.json``::

    {"host_session_id": "<id>", "pid": 4242 | null,
     "waiting": {"kind": "permission|question|idle", "message", "since",
                 "filed": true?} | null,
     "blocked": {"rules": [...], "surface": "stop|cli", "since"} | null,
     "turn": "running|ended" | null, "turn_since": "<iso>" | null,
     "ended": false, "last_pid": 4242 | null, "closes_dialogs": true | null,
     "degraded": {"event", "error", "since"} | null,
     "background": {"<task id>": {"kind": "agent|command", "since"}} | null,
     "prompts": 3 | null, "prompted": "<iso>" | null,
     "received": {"kind": "message|question", "hash": "<sha256>", "at": "<iso>"} | null,
     "heard": [{"hash": "<sha256>", "at": "<iso>"}] | null}

It answers the questions the session record cannot: is this host sitting on a
permission prompt, did its last turn end on a refusal, is it still alive, is
work it started in the background still running after its turn ended. No
hook could see a permission prompt before the ``Notification`` event was
wired, and none of the rest belongs on the session record, which is per
INVARIANT session and written under the registry's discipline.

**One writer, no lock.** A file is written only by its own host's hooks, which
the host runs one at a time, so atomic replacement is enough — the same
argument as ``sessions/<sid>.json`` (state_model.md, "Concurrency"). The one
other writer is a CLI gate refusal, which writes the record of the host bound
to the refused session; that host is the caller, so the writes still come from
one process tree in sequence.

**Clock times, scoped.** ``since`` and ``turn_since`` are wall-clock times, the
first this library stores outside the stats records' bare dates. They are
machine-local and derived — under the state root, never committed, never
rendered into a document — and they exist because "how long has this been
waiting" is the oracle's whole question (ADR-007 D9).

**An ended conversation keeps its process** (BUG_201, ADR-038 D17).
``SessionEnd`` ends a conversation, not always its window: it also fires on
``/clear``, where the same process goes on. So the pid it clears is kept as
``last_pid``, which the scan asks whether the window is gone. A conversation
resumed under the same host id (``SessionStart``) takes the end back.

**A question that was filed** (DEC_ADR_045_B236B): a ``question`` whose dialog
asks what the session filed with ``invariant ask`` is marked ``filed``, so that
the reader says that wait once, with the question. ``closes_dialogs`` says that
the window's process began with the hook that can close such a dialog
(DEC_ADR_045_B236C). A process runs the hooks it began with, so it keeps what
was noted of it, also under the new host id a ``/clear`` gives it.

**The background ledger** (BUG_094) holds the work a host's main turn
started in the background and has not heard finish: a subagent, or a shell
command, keyed by the task id the host gave it. A launch opens an entry, the
task's completion notice closes it, or, for an agent, its hand-back
(BUG_164: a hand-back from a sender the ledger does not hold is the person's
prompt), and ``SessionEnd`` clears the lot. Work the host learns ended
outside a turn of its own, a task the turn stopped or a notice it absorbed
into a turn already running, closes its entry and nothing else (BUG_166).
A notice absorbed further back than the host can read still leaves its entry
open; the reader lets an entry lapse once the host has been quiet past a
threshold (``signals.background_work``), and the ledger is bounded here,
oldest out.

**The person's prompts** (ADR-027 ruling 21): ``prompts`` counts the turns
the person started (``UserPromptSubmit`` of a prompt, never a background
task's notice nor the hand-back of an agent the ledger holds), and
``prompted`` is when the last one began. The chain step reads them to tell a
turn the user typed into a landed session's window since its teardown, which
makes the window the user's. A record written
before them counts from nothing.

**The receipt** (ADR-029 D3): ``received`` is what the last prompt the host
reported hashed to, and when: the SHA-256 the host layer computes from the
prompt as Claude Code reported it, never the text. The oracle's talk path
compares it with the message it typed; a prompt typed at the Mac replaces it
as well, which is how a send overtaken there reads as not confirmed. A
question the person answered records the hash of its answers the same way,
of the kind ``question`` (ADR-029 D43).

**What was heard** (ADR-045 I8): ``heard`` is the same hash and time of the
last :data:`HEARD_LIMIT` prompts, newest last. A question answered in its
window counts only where the words the agent hands in are among them, later
than the question; ``received`` alone would forget them at the next prompt.

**Keys this build does not know are kept** (the BUG_061 contract), and a record
that cannot be read is replaced by the next write rather than wedging its host:
it is derived state, and the next event re-derives it.

**Nothing here may change a verdict.** The callers in ``cli/`` wrap every call
in a guard; this module raises freely, and they swallow (ADR-007 D10).
"""

from __future__ import annotations

import re
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

from ..core.errors import StateError
from ..core.store import JsonStore, PreservesUnknownKeys

ATTENTION_DIR = "attention"

#: What a host can be waiting on. ``permission`` and ``question`` are the two
#: the oracle alerts on; ``idle`` is "your turn", shown but not alerted.
WAITING_KINDS = ("permission", "question", "idle")

#: Where a refusal was recorded: the Stop hook's closeout, or a CLI command.
SURFACE_STOP = "stop"
SURFACE_CLI = "cli"

TURN_RUNNING = "running"
TURN_ENDED = "ended"

#: The kind of input a receipt is for (ADR-029 D3): a message (increment 3),
#: and a question's answer (increment 5, D43).
RECEIVED_MESSAGE = "message"
RECEIVED_QUESTION = "question"

#: What a background ledger entry is: a subagent, or a shell command.
BACKGROUND_AGENT = "agent"
BACKGROUND_COMMAND = "command"
BACKGROUND_KINDS = (BACKGROUND_AGENT, BACKGROUND_COMMAND)

#: The most entries a ledger keeps. A host that launches more than this
#: without hearing any finish has lost track already; the oldest go first.
BACKGROUND_LIMIT = 32

#: How many of a window's last prompts are kept as heard.
HEARD_LIMIT = 20

#: A host id becomes a file name, so only a plain name is accepted: no
#: separator, no leading dot, bounded length.
_HOST_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")

#: Answers the pid to record, given the one already recorded (or ``None``).
PidSource = Callable[[int | None], int | None]


def utc_now() -> str:
    """The wall clock, UTC, to the second, in ISO 8601."""
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


@dataclass
class AttentionRecord(PreservesUnknownKeys):
    """One host session's attention state, as this build reads it."""

    host_session_id: str = ""
    pid: int | None = None
    waiting: dict[str, Any] | None = None
    blocked: dict[str, Any] | None = None
    turn: str | None = None
    turn_since: str | None = None
    ended: bool = False
    #: The pid :meth:`AttentionStore.host_ended` cleared, read only while ``ended``.
    last_pid: int | None = None
    degraded: dict[str, Any] | None = None
    background: dict[str, Any] | None = None
    prompts: int | None = None
    prompted: str | None = None
    received: dict[str, Any] | None = None
    heard: list[dict[str, Any]] | None = None
    closes_dialogs: bool | None = None
    _extra: dict[str, Any] = field(default_factory=dict)


class AttentionStore:
    """Reads and writes the sidecar through a project's :class:`JsonStore`.

    Built on the store the caller already holds, so ``doctor``'s probe — whose
    store is the inert one — discards these writes with every other.
    """

    def __init__(self, store: JsonStore, clock: Callable[[], str] = utc_now) -> None:
        self.store = store
        self.clock = clock

    @staticmethod
    def relpath(host_id: str) -> str:
        if not isinstance(host_id, str) or not _HOST_ID.match(host_id):
            raise ValueError(f"{host_id!r} is not a host session id")
        return f"{ATTENTION_DIR}/{host_id}.json"

    def read(self, host_id: str) -> AttentionRecord | None:
        """The stored record, ``None`` when there is none; a malformed one raises."""
        raw = self.store.read(self.relpath(host_id))
        if raw is None:
            return None
        return AttentionRecord.from_dict(raw)

    # -- events --------------------------------------------------------

    def wait(
        self,
        host_id: str,
        kind: str,
        message: str | None,
        pid_source: PidSource | None = None,
        keeps: Iterable[str] = (),
    ) -> bool:
        """The host is waiting on the person: a prompt, a question, or idle.

        ``keeps`` names the kinds already waiting this wait does not replace
        (BUG_176): a host whose permission notice can be the prompt for a
        question it already reported keeps ``question``. A wait of a kept
        kind is left in place and nothing is written. Returns whether it
        wrote.
        """
        if kind not in WAITING_KINDS:
            raise ValueError(f"{kind!r} is not one of {', '.join(WAITING_KINDS)}")
        kept = frozenset(keeps)
        if kept:
            current = self._load_for_write(host_id)
            waiting = current.waiting if current is not None else None
            if isinstance(waiting, dict) and waiting.get("kind") in kept:
                return False
        now = self.clock()

        def mutate(record: AttentionRecord) -> None:
            record.waiting = {"kind": kind, "message": message, "since": now}

        return self._update(host_id, mutate, pid_source)

    def asks_filed(self, host_id: str) -> bool:
        """The question the host waits on is one its session filed. Returns
        whether it wrote: only a wait for a question is marked."""
        def mutate(record: AttentionRecord) -> None:
            record.waiting = {**(record.waiting or {}), "filed": True}

        return self._update(host_id, mutate, None, only_if=lambda r: isinstance(
            r.waiting, dict) and r.waiting.get("kind") == "question")

    def answered(self, host_id: str, pid_source: PidSource | None = None,
                 received: str | None = None) -> bool:
        """A tool finished, so whatever it waited on was answered.

        Fires after every tool call, so it reads first and writes only when
        something is waiting, or when the tool was a question the person
        answered: ``received`` is its answers' receipt hash, recorded as
        ``received`` of the kind ``question`` with the time (ADR-029 D43).
        Returns whether it wrote.
        """
        now = self.clock()

        def mutate(record: AttentionRecord) -> None:
            record.waiting = None
            if received:
                record.received = {"kind": RECEIVED_QUESTION, "hash": received, "at": now}

        return self._update(
            host_id, mutate, pid_source,
            only_if=None if received else (lambda r: r.waiting is not None)
        )

    def prompt(self, host_id: str, pid_source: PidSource | None = None,
               received: str | None = None) -> None:
        """The person spoke: a turn starts, and every earlier ask is answered.

        ``received`` is the prompt's receipt hash, recorded as ``received``
        with the time (ADR-029 D3); without one the last receipt stands.
        """
        now = self.clock()
        self._update(host_id, lambda record: _spoke(record, now, received), pid_source)

    def turn_stopped(self, host_id: str, pid_source: PidSource | None = None) -> None:
        """The host delivered a Stop; the closeout has not answered yet.

        Written before the closeout runs, so the turn reads ended even when
        the host cancels the hook at its timeout (BUG_095). ``blocked`` is left
        alone: whether the closeout refused the turn is :meth:`turn_ended`'s
        to say, and a closeout that never finished said nothing.
        """
        now = self.clock()

        def mutate(record: AttentionRecord) -> None:
            record.turn = TURN_ENDED
            record.turn_since = now
            record.waiting = None

        self._update(host_id, mutate, pid_source)

    def turn_ended(
        self,
        host_id: str,
        rules: Iterable[str],
        pid_source: PidSource | None = None,
    ) -> None:
        """The turn ended, refused by ``rules`` at the closeout, or cleanly.

        A clean stop clears only a block the Stop recorded. A CLI refusal made
        during the turn is the thing the oracle reports once the turn is over,
        so the Stop that ends the turn must not be what erases it; the next
        prompt does.
        """
        rules = list(rules)
        now = self.clock()

        def mutate(record: AttentionRecord) -> None:
            record.turn = TURN_ENDED
            record.turn_since = now
            record.waiting = None
            if rules:
                record.blocked = {"rules": rules, "surface": SURFACE_STOP, "since": now}
            elif _surface(record.blocked) == SURFACE_STOP:
                record.blocked = None

        self._update(host_id, mutate, pid_source)

    def host_started(self, host_id: str, pid_source: PidSource | None = None,
                     closes_dialogs: bool = False) -> bool:
        """The conversation began or was resumed: an end on its record is taken back.

        ``closes_dialogs`` is whether the hook that can close a question dialog
        is wired now. It is noted of a process that begins; one that was known
        before keeps what it began with. Read first: only a record that says
        ``ended``, or something else of its dialogs, is written, so a plain
        start writes nothing. Nobody has spoken, so no prompt is counted.
        Returns whether it wrote.
        """
        pid = pid_source(None) if pid_source is not None else None
        closes = pid is not None and self._began_with(pid, closes_dialogs)
        current = self._load_for_write(host_id) or AttentionRecord()
        if not current.ended and bool(current.closes_dialogs) == closes:
            return False

        def mutate(record: AttentionRecord) -> None:
            record.ended = False
            record.closes_dialogs = closes or None

        return self._update(host_id, mutate, pid_source)

    def _began_with(self, pid: int, now: bool) -> bool:
        """Whether process ``pid`` can have its dialogs closed: as it was noted
        under any host id it has had, else ``now``, since it begins."""
        for host_id in self.store.list_ids(ATTENTION_DIR):
            record = self._load_for_write(host_id)
            if record is not None and pid in (record.pid, record.last_pid):
                return bool(record.closes_dialogs)
        return now

    def host_ended(self, host_id: str, pid_source: PidSource | None = None) -> None:
        """The host session is over. Nothing it was waiting on is owed.

        The pid is cleared and kept as ``last_pid`` (ADR-038 D17): whether the
        window closed too is that process's to answer.
        """
        now = self.clock()

        def mutate(record: AttentionRecord) -> None:
            pid = pid_source(record.pid) if pid_source is not None else record.pid
            if pid is not None:
                record.last_pid = pid
            record.ended = True
            record.turn = TURN_ENDED
            record.turn_since = now
            record.waiting = None
            record.blocked = None
            record.degraded = None
            record.pid = None
            record.background = None

        self._update(host_id, mutate, None)

    def background_started(
        self,
        host_id: str,
        task: str,
        kind: str,
        pid_source: PidSource | None = None,
    ) -> None:
        """The main turn launched ``task`` in the background; it runs on.

        A launch is a tool finishing, so whatever waited is answered, as
        :meth:`answered` would. Launching an id already open keeps one entry.
        """
        if kind not in BACKGROUND_KINDS:
            raise ValueError(f"{kind!r} is not one of {', '.join(BACKGROUND_KINDS)}")
        now = self.clock()

        def mutate(record: AttentionRecord) -> None:
            ledger = _ledger(record.background)
            ledger.pop(task, None)
            ledger[task] = {"kind": kind, "since": now}
            while len(ledger) > BACKGROUND_LIMIT:
                ledger.pop(next(iter(ledger)))
            record.background = ledger
            record.waiting = None

        self._update(host_id, mutate, pid_source)

    def background_done(
        self,
        host_id: str,
        tasks: Iterable[str],
        pid_source: PidSource | None = None,
    ) -> None:
        """Background work notified the host it ended; the notice is a turn.

        Each of ``tasks`` is closed. The host answers the notice with a turn
        of its own, so the turn runs and an idle prompt is over, but the
        person has not spoken: a refusal and a failed hook stay for them,
        unlike :meth:`prompt`.
        """
        tasks = list(tasks)
        now = self.clock()
        self._update(host_id, lambda record: _notified(record, now, tasks), pid_source)

    def background_ended(
        self,
        host_id: str,
        tasks: Iterable[str],
        pid_source: PidSource | None = None,
    ) -> bool:
        """Background work ended outside a turn of its own (BUG_166).

        The host learned it from a task the turn stopped, or a completion it
        absorbed into a turn already running, so no turn starts and nothing
        but the ledger changes. Only entries the ledger holds close; holding
        none of them, nothing is written, since the host reads the same
        evidence again on later events. Returns whether it wrote.
        """
        tasks = list(tasks)

        def mutate(record: AttentionRecord) -> None:
            _close(record, tasks)

        return self._update(
            host_id, mutate, pid_source,
            only_if=lambda record: any(task in _ledger(record.background) for task in tasks),
        )

    def handed_back(
        self,
        host_id: str,
        sender: str,
        pid_source: PidSource | None = None,
        received: str | None = None,
    ) -> None:
        """A prompt in an agent's hand-back form named ``sender`` (BUG_164).

        Judged against the ledger, in the one write: a sender the ledger holds
        is background work that finished, so its entry closes as
        :meth:`background_done` closes it and no prompt is counted. Any other
        sender is the person's prompt, written as :meth:`prompt` writes it,
        ``received`` included.
        """
        now = self.clock()

        def mutate(record: AttentionRecord) -> None:
            if sender in _ledger(record.background):
                _notified(record, now, [sender])
            else:
                _spoke(record, now, received)

        self._update(host_id, mutate, pid_source)

    def refused(self, host_id: str, rules: Iterable[str]) -> None:
        """A CLI command's gates refused the session this host is bound to."""
        rules = list(rules)
        now = self.clock()

        def mutate(record: AttentionRecord) -> None:
            record.blocked = {"rules": rules, "surface": SURFACE_CLI, "since": now}

        self._update(host_id, mutate, None)

    def refusal_lifted(self, host_id: str) -> bool:
        """A CLI transition went through, so a CLI refusal no longer stands."""
        def mutate(record: AttentionRecord) -> None:
            record.blocked = None

        return self._update(
            host_id, mutate, None, only_if=lambda r: _surface(r.blocked) == SURFACE_CLI
        )

    def degraded(
        self,
        host_id: str,
        event: str,
        error: str,
        pid_source: PidSource | None = None,
    ) -> None:
        """The hook for ``event`` failed and answered with enforcement off."""
        now = self.clock()

        def mutate(record: AttentionRecord) -> None:
            record.degraded = {"event": event, "error": error, "since": now}

        self._update(host_id, mutate, pid_source)

    # -- the one write path ----------------------------------------------

    def _update(
        self,
        host_id: str,
        mutate: Callable[[AttentionRecord], None],
        pid_source: PidSource | None,
        only_if: Callable[[AttentionRecord], bool] | None = None,
    ) -> bool:
        rel = self.relpath(host_id)
        record = self._load_for_write(host_id)
        if only_if is not None and (record is None or not only_if(record)):
            return False
        if record is None:
            record = AttentionRecord(host_session_id=host_id)
        mutate(record)
        if pid_source is not None:
            pid = pid_source(record.pid)
            if pid is not None:
                record.pid = pid
        record.host_session_id = host_id
        self.store.write(rel, record.to_dict())
        return True

    def _load_for_write(self, host_id: str) -> AttentionRecord | None:
        """The stored record, or ``None`` when absent or unreadable.

        Unreadable is treated as absent here, and only here: the record is
        derived from events, so the next write starting over loses less than a
        host whose every hook trips on one bad file.
        """
        try:
            return self.read(host_id)
        except StateError:
            return None


def _spoke(record: AttentionRecord, now: str, received: str | None) -> None:
    """The person spoke: a turn starts, every earlier ask is answered, one more
    prompt is counted, and its receipt, if any, is recorded."""
    record.turn = TURN_RUNNING
    record.turn_since = now
    record.waiting = None
    record.blocked = None
    record.degraded = None
    record.ended = False
    count = record.prompts
    record.prompts = (count if isinstance(count, int) and not isinstance(count, bool)
                      else 0) + 1
    record.prompted = now
    if received:
        record.received = {"kind": RECEIVED_MESSAGE, "hash": received, "at": now}
        heard = record.heard if isinstance(record.heard, list) else []
        record.heard = [*heard, {"hash": received, "at": now}][-HEARD_LIMIT:]


def _notified(record: AttentionRecord, now: str, tasks: Iterable[str]) -> None:
    """Background work said it finished: its entries close and a turn runs, but
    the person has not spoken, so a refusal and a failed hook stay."""
    _close(record, tasks)
    record.turn = TURN_RUNNING
    record.turn_since = now
    record.waiting = None


def _close(record: AttentionRecord, tasks: Iterable[str]) -> None:
    """Close ``tasks``' ledger entries; an emptied ledger is none."""
    ledger = _ledger(record.background)
    for task in tasks:
        ledger.pop(task, None)
    record.background = ledger or None


def _ledger(background: Any) -> dict[str, Any]:
    """The ledger to write over: a copy of a readable one, else a new one."""
    return dict(background) if isinstance(background, dict) else {}


def _surface(blocked: Any) -> str | None:
    return blocked.get("surface") if isinstance(blocked, dict) else None
