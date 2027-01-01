"""The watcher's chain step: keep the ledger, follow, watch and say (ADR-027, ADR-038).

Each tick, after the alerts, :meth:`ChainStep.step` takes the ``assess``
document the tick made and, for every project it read:

1. **follows** each chained start the ledger holds: binds it to the invariant
   session its window started (by the window's launched name, else the pid the
   launch returned), marks its entry ``done`` once that session is torn down
   with its plan complete, and every other ending as its record says; while
   its session is live it **keeps the job in a window**, or says why it has
   none (ADR-038 ruling 15, below);
2. **follows the landed window** of a start that ended done until it ends
   itself or is kept;
3. **checks the health** of every live session (ADR-038 D9), and settles each
   ``started`` entry nobody follows by its session's record (D20);
4. when nothing is live and the user has not paused it: **mirrors** the
   backlog, **decides** what is runnable, says the proposals, the
   stranded entries and, once, a loop of waits that holds the chain (ADR-038
   ruling 14, D13), **tells the waiting window** of a runnable entry
   (D8). A chain that has had nothing running for ten minutes **starts its
   next work** (ruling 16, D21), the one thing the step starts.

**ADR-038 increment 2.** The oracle only keeps the queue: sessions hand over
to each other (``cli/session_next``). The step's auto start, its report pause
(a stuck report raises the ``stuck`` status in ``oracle/signals``; only the
user pauses, ruling 8), the stall's nudge and its Continue, Retry and Close,
ruling 21's ask with its consent and Close or Leave open, the timer failures
of a start and the daily, machine and hours limits are withdrawn. A start no
launcher owns any more (a stale reservation, or an unbound window whose
launcher's process is gone) is let go: its entry is queued again at its
place, and nothing is marked failed. Every line typed (the waiting window's,
the health check's) is reserved under the lock and typed outside it through
the hands' ``nudge`` under the tab's typist lock; a reopened window is the
hands' ``resume``. The oracle writes no record: every queue write goes
through the :class:`ChainHands` the CLI injects.

**Several starts (ADR-046 D8, I4).** The ledger is version 2: ``current``
lists the followed starts and ``landed`` the landed windows, and what follows,
binds, reopens, settles, lets go, fails, yields or lands one takes the start it
is about. A version 1 ledger, which held one of each, is read as lists of one
or none (:func:`_lists`). Nothing starts while a start is followed.

**The ledger**, ``<oracle home>/oracle/chain.json``, is machine-local derived
state under ``locks/chain.lock``, as the alert ledger is. Unlike that one, a
ledger that cannot be read is never replaced: replacing it would lift every
pause, so the step does nothing until it is mended and says so once. A start
is reserved under the lock before its launch, which runs outside it, so the
hand-over and ``oracle chain start`` never start one piece of work twice.

**The user's own settings (ADR-045 D7, I17).** A looser value in the user's file
that nobody allowed holds the chain as the weekly usage does, before it and with
one notice, until it is put back or allowed (:attr:`ChainStep.unallowed`): no
greenlight lifts it, a hand-over's claim is refused, a user's start is not.

**The free space (ADR-051 D8).** Under the user's limit nothing starts by itself: one
more hold, asked after their settings and before the weekly usage. The watcher's own
step says it (``oracle/spacestep``), so there is no notice here. No greenlight lifts it. A
session's own continuation, a reopened window and a user's start are no new task or
the user's word, and are not held; a space nobody can read holds nothing.

**Kept from ADR-027.** The plan's weekly usage, read through the seam the CLI
injects (``oracle/usage``), holds the waiting window's line and every
proposal while it is at or over ``chain.weekly_usage_max`` or cannot be read,
with one notice per hold, until a greenlight (:func:`greenlight`) lifts the
unknown-reading hold (ruling 10). A chained session the chain has finished
with is released and no longer holds its project (ruling 13). The backlog is
mirrored at most once a minute (ruling 18); a reproduce-first start's verdict
is routed by the hands (ruling 20); a stranded entry is marked failed
(ruling 24, D78); a work-free abandon yields (ruling 23, :meth:`ChainStep.yield_start`,
:meth:`ChainStep.drop_done`). The landing record of ADR-031 is read onto
``landed.exit``: ``ending`` ends ``ended_itself``, ``ongoing`` is kept once
its work is over, and the user's window and every landing that did not end
itself are kept, holding nothing.

**ADR-038 increment 1.** A finished session launches its successor itself
and records the start here, under the same lock, so one at a time holds:
:meth:`ChainStep.session_start` follows the finished session's own chained
start to its end first, then reserves the successor with ``by: session``;
:meth:`ChainStep.session_launched`, :meth:`ChainStep.session_bound` and
:meth:`ChainStep.session_failed` record the rest.

**ADR-038 ruling 15 (BUG_201).** A followed job whose window is gone, however
it ended, is reopened on its own conversation: :func:`~.startsession.job_window`
answers for that one job, three tries come further apart each time
(:data:`REOPEN_DELAYS`), a window that lasted renews them, and a fresh look
(``ChainHands.look``) stands before each opening. What is not reopened is kept
as ``current.lost`` and said once: the chain is then *stuck*, which is
reported (:func:`standing`, :func:`lost_jobs`) and holds nothing. No window is
ended, no entry failed and nothing paused for it.

**BUG_196 (ADR-038 D15).** The hand-over chooses before it claims, so what it
chooses over is :meth:`ChainStep.settled_inputs`: the project's inputs with
the queue as the finished session's own start, followed to its end, leaves it.
The rules are the claim's own, run over a copy of the ledger and the queue in
memory (:func:`_in_memory`); nothing is written.

**ADR-046 increment 7.** While a project has a batch on, what its running tasks share
is written through :class:`SharedFiles`, which the CLI hands in: a start notes its
parts, each tick says which starts are followed, and a quiet window that has a change
to answer gets one typed line. It is always the last of the three locks (D13).

**ADR-045 increment 5 (D3, I5).** The ledger keeps a hundred starts, a task's
line shows more, so every end is told once more through :attr:`ChainStep.ended`
where it is recorded (:meth:`ChainStep._record_start`, and a continuation's own
failure), under the ledger's lock and before the ledger is written. An end may
so be told twice, when that write fails; whoever listens counts it once
(``oracle/history``). The look ahead above tells nothing.

**ADR-046 increment 8.** What a batch makes of a tick, of a finished session and of a
start by hand is ``oracle/batchstep``'s (:attr:`ChainStep.beside`), which is handed the
reservation, the launch and the rules here. With no ``batch`` on the ledger nothing of
it is asked.
"""

from __future__ import annotations

import os
import sys
import time
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field, replace
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any, ClassVar, Protocol

from ..core import suggestions
from ..core.errors import InvariantError, StateError
from ..core.queue import FAILED, STARTED, Queue, carried_reason
from ..core.room import Reading
from ..core.space import Space, why_nothing_starts
from . import batchstep, chain
from .appaddress import FRONT, Addresses
from .chain import AUTO, PROPOSE, START, Candidate, ChainSettings
from .index import HomeStore
from .notify import Notification, Notifier
from .scan import ROW_HOST, ROW_SESSION
from .signals import TURN_IDLE, TURN_WAITING, reported_stuck
from .startpolicy import (
    BY_ORACLE,
    BY_SESSION,
    BY_USER,
    INTERRUPTED,
    LAUNCH_FAILED,
    NEVER_BOUND,
    UNBOUND,
    policy_of,
)
from .startsession import (
    WINDOW_BESIDE,
    WINDOW_GONE,
    WINDOW_OPEN,
    WINDOW_UNKNOWN,
    holding_window,
    is_started,
    job_window,
    open_windows,
)
from .talk import TYPED_SETTLE, typist
from .usage import DEFAULT_WEEKLY_MAX, OVER, Hold, PlanUsage, hold, spent, weekly_max

LEDGER_FILE = "oracle/chain.json"
LEDGER_VERSION = 2
#: The first version, one start and one landed window a project: read as lists of
#: one, and what a ledger that names no version is (ADR-046 D8, I4).
_SINGLE_VERSION = 1

#: A chained window never seen alive this long after it appeared, its
#: launcher gone, is let go (ADR-038 D7; D72 before it).
UNBOUND_SECONDS = 600
#: A window seen gone this long is gone: an unbound one is let go, a bound
#: session's is reopened (ADR-038 D10), a landed one ends.
GONE_SECONDS = 60
#: The seconds after a loss each try to reopen the job's window waits, one per
#: try of a series (ADR-038 D19), and how long a window must be seen open for
#: the next loss to begin a new series.
REOPEN_DELAYS = (GONE_SECONDS, 300, 900)
REOPEN_LASTED_SECONDS = 1800
#: What nobody can settle but the user is said once it has stood this long: a
#: window that cannot be told or that is beside its job (D22).
SAID_SECONDS = 600
#: The kind of the hold a looser setting of the user's own puts on the chain,
#: beside the weekly usage's two, and the ``limit`` an idle chain names for it.
UNALLOWED = chain.UNALLOWED
#: The kind of the hold too little free space puts on it (ADR-051 D8).
SPACE = chain.SPACE
#: How long an unpaused chain has nothing to follow and nothing open before the
#: oracle starts its next work (ADR-038 ruling 16).
IDLE_SECONDS = 600
#: The least time between two looks at the ``started`` entries nobody follows
#: (ADR-038 D20), one project's.
SETTLE_SECONDS = 600
#: A reservation older than this was never finished: the successor watch
#: gives up after 15 s and its grace is 3 s. A typed line or a reopen still
#: in flight this long is taken for lost.
STALE_RESERVATION_SECONDS = 120
#: The starts the ledger keeps per project, newest last.
STARTS_KEPT = 100
#: The notices kept owed while none can be delivered.
NOTICES_KEPT = 50

#: A health check waits this long past a usage limit's reset (ADR-038 D9).
RESET_MARGIN_SECONDS = 60
#: The sessions the ledger remembers as released, per project (ruling 13).
RELEASED_KEPT = 100
#: The least time between two mirrors of one project's backlog (ruling 18).
MIRROR_SECONDS = 60
#: The health checks the ledger keeps per session, and the told entries per
#: waiting window (ADR-038 D8, D9).
CHECKS_KEPT = 20

LAUNCHING = "launching"
RUNNING = "running"

#: The landed windows the ledger keeps once they ended, per project (ruling 21).
LANDINGS_KEPT = 20
#: A landed window's states (ADR-031 D6, D8): an exit the teardown scheduled,
#: no outcome acted on yet; and other work still running in the window.
ENDING = "ending"
ONGOING = "ongoing"
#: Why a landed window is kept: the user typed in it, its work finished, it
#: did not end itself and stays open for the user (ADR-038 D7).
USERS = "users"
KEPT_OPEN = "open"
#: The landing record's exit that ends a window, and the closer's outcomes
#: the step acts on (ADR-031 D2, D5).
EXIT_SCHEDULED = "scheduled"
LANDING_ENDED = "ended"
LANDING_USERS = "users"
LANDING_ONGOING = "ongoing"
LANDING_FALLBACK = ("unread", "failed")
#: The hand-over's outcomes that keep its window open, holding nothing
#: (ADR-038 rulings 4, 9, 10): nothing was handed over, the successor never
#: bound, or the person typed and the window asks.
LANDING_KEPT = ("withheld", "unbound", "asked")
#: The kept window that waits for work: its hand-over was withheld (D8).
WAITING = "withheld"
#: A hand-over's start mode in ``starts``, and a continuation's outcome there.
SESSION_MODE = "session"
#: An ``ending`` window with no end this long past its landing's ``wait`` is
#: kept: the closer died, or the Mac slept (ADR-031 D6).
ENDING_GRACE_SECONDS = 120
#: The keys of the landing record the step keeps on ``landed.exit``.
_EXIT_KEYS = ("exit", "wait", "at", "prompts", "outcome", "outcome_at")
#: How an ended landing ended.
OUT_GONE = "gone"
OUT_ENDED_ITSELF = "ended_itself"
#: The chain in one word (ADR-038 D22, :func:`standing`), but for ``paused``
#: and ``idle``, which are ``chain``'s. Stuck is reported and holds nothing.
STARTING = "starting"
STUCK = "stuck"
#: A reopen's states on ``current.resume`` (ADR-038 D10).
OPENING = "opening"
OPENED = "opened"
#: The landed states an earlier build kept the user's window in (ruling 21),
#: kept by that name when a ledger still holds one.
_OLDER_KEPT = ("users", "left_open")
#: What a typed line was for.
_HEALTH = "health"
_WAITING = "waiting"
_SHARED = "shared"
#: Why the last look before a line holds it back: a word, and what the user is told.
_WAITS = ("waits", "it waits on you by now, so nothing was typed into its window")
_UNSEEN = ("unseen", "its window could not be looked at again, so nothing was typed into it")

#: A start's ledger outcome once it was let go.
OUTCOME_LET_GO = "let_go"
#: Why a start was yielded (ADR-027 ruling 23, D73, D74); in the ledger only,
#: since a yielded entry is queued again and carries no reason.
YIELDED = "the session was set aside before any work"
YIELDED_BY_USER = "yielded to the queue by the user"
#: A start's ledger outcome once it yielded.
OUTCOME_YIELDED = "yielded"
#: A chained session that landed without accounting for its whole brief
#: (ADR-031 D18): failed.
PARTIAL = "the session landed part of its brief and nothing carries the rest"
ENDED = {
    chain.END_OPEN: "the session was torn down with deliverables open",
    chain.END_ABANDONED: "the session was abandoned",
    chain.END_MISSING: "the session's record cannot be found",
}

_SOUND = "Glass"


class LedgerError(StateError):
    """The chain ledger cannot be read; the chain does nothing until it can."""


class TypedLine(Protocol):
    """One line for a quiet window, and what it is about."""

    text: str
    about: str


class SharedFiles(Protocol):
    """What the step asks of a project's shared files while a batch is on (ADR-046 D13).

    * ``start(entry, place)`` notes an entry's start with its parts, which it returns, ``None``
      for one that has not said them; it raises :class:`InvariantError` when one is taken.
      ``place`` is where the walk of the batch has it, its place on the queue without one.
    * ``follow(starts)`` is told the starts the ledger follows, by entry, each with its
      session or ``None``; it returns the parts each has now.
    * ``line_for(session)`` is what a quiet window of ``session`` is to be told, once.
    """

    def start(self, entry_id: str, place: float | None = None) -> list[str] | None: ...

    def follow(self, starts: Mapping[str, str | None]) -> Mapping[str, list[str] | None]: ...

    def line_for(self, session_id: str) -> TypedLine | None: ...


@dataclass(frozen=True)
class ChainHands:
    """What the CLI hands the step: the launch, the queue's writes, the typer.

    * ``start(key, label, prompt, entry)`` opens the window through ``oracle
      start-session``'s path and returns ``{"name", "pid"}``; it raises
      :class:`InvariantError` when no window opened in the main checkout.
      Only the user's start (``oracle chain start``) launches through it.
      ``entry`` is the started entry's id, so the window runs on the entry's
      model (ADR-037 D26); the step never reads or names a model.
    * ``begin(key, entry, ref)`` marks the entry ``started`` (a backlog start,
      ``entry`` ``None``, is minted as one) and returns its id.
    * ``mark(key, entry, state, session, reason)`` moves an entry.
    * ``fail(key, entry, reason)`` marks it failed with the reason; nothing
      else is queued (ADR-038 ruling 5).
    * ``nudge(tty, text)`` types ``text`` into the window on ``tty``, only
      where it saw an empty input line there, and returns ``(code, detail)``:
      ``typed`` when it did, else a word and the reason as the user reads it
      (DEC_ADR_038_B198). The waiting window's line, the health check and the
      line about shared files go through it (ADR-038 D8, D9, ADR-046 D14).
    * ``close(host)`` ends a chained window and its tab, through close-host's
      seams (the user's yield); the lines it did, or :class:`InvariantError`.
    * ``requeue(key, entry, to)`` puts an entry back ``queued`` with no
      session, at position ``to``, or where it stands when ``to`` is ``None``
      (ADR-027 D75); it returns the entry.
    * ``mirror(key)`` reconciles the queue with the backlog and returns
      ``{"added": [(entry, ref)], "removed": [(entry, ref)]}`` (increment 5).
    * ``reproduced(key, entry, outcome)`` routes a reproduce-first session's
      verdict (``red``, ``closed``, ``owed`` or ``blind``).
    * ``strand(key, entry, reason)`` marks a queued entry whose wait can
      never finish failed with the reason (ruling 24, D78).
    * ``resume(key, cwd, host, label, line, entry)`` opens a window in ``cwd``
      resuming the host session ``host``'s conversation, its first message
      ``line``, under the window model's guard, on the model of ``entry``,
      the start's entry (ADR-037 D26), and returns ``{"name", "pid"}``; it
      raises :class:`InvariantError` when none opened (D10).
    * ``look(key)`` scans that one project afresh and returns its entry of the
      ``assess`` document, ``None`` when it cannot be read: the last look
      before a window is reopened (ADR-038 D18) or typed into
      (DEC_ADR_038_B198).
    * ``sharing(key)`` is what the running tasks of a project share
      (:class:`SharedFiles`, and to a batch ``oracle/batchstep``'s ``HeldFiles``), or
      ``None`` while it has no batch on (ADR-046 D13).
    * ``share(key)`` begins what the running tasks of a project share, with a batch.
    * ``room()`` reads this machine, for whether one more of a batch may start (D19).

    The optional ones are ``None`` in hands built without them: nothing is
    typed (a health check and a waiting window are then said, not asked),
    nothing is mirrored, a reproduce-first entry is marked done as any other,
    a stranded entry stays passed over, and a crashed window is said, not
    reopened; without ``look`` it is reopened on the tick's own read; without
    ``sharing`` no part is noted and no task is told of another's change; without
    ``share`` and ``room`` a batch starts nothing, or one task at a time. A yield
    or a let-go with no ``requeue`` marks the entry
    ``queued`` where it stands.
    """

    start: Callable[[str, str, str, str | None], dict[str, Any]]
    begin: Callable[[str, str | None, str], str]
    mark: Callable[..., Any]
    fail: Callable[[str, str, str], Any]
    nudge: Callable[[str, str], tuple[str, str]] | None = None
    close: Callable[[dict[str, Any]], list[str]] | None = None
    requeue: Callable[[str, str, int | None], Any] | None = None
    mirror: Callable[[str], dict[str, Any]] | None = None
    reproduced: Callable[[str, str, str], Any] | None = None
    strand: Callable[[str, str, str], Any] | None = None
    resume: Callable[[str, str, str, str, str, str | None], dict[str, Any]] | None = None
    look: Callable[[str], dict[str, Any] | None] | None = None
    sharing: Callable[[str], Any] | None = None
    share: Callable[[str], Any] | None = None
    room: Callable[[], Reading] | None = None


def machine_cap(user_config) -> int | None:
    """``chain.machine_cap`` of the user config; ``None``, no cap, when unset
    (ADR-038 ruling 13)."""
    cap = (user_config.chain or {}).get("machine_cap")
    return int(cap) if cap else None


@dataclass(frozen=True)
class UserLimits:
    """The two limits of the user's own file, out of one read of it
    (``patterns.rst#domain.value-object``): the share of the week at which nothing more starts by
    itself, and the most tasks at once, ``None`` for as many as there are."""

    weekly_max: float = DEFAULT_WEEKLY_MAX
    machine_cap: int | None = None


def limits_of(user_config) -> UserLimits:
    """The limits a user config names, and what is so where it names none."""
    return UserLimits(weekly_max(user_config), machine_cap(user_config))


def own_settings(limits: Callable[[], UserLimits], look: Callable[[], Sequence[str]] | None
                 ) -> tuple[UserLimits | None, Hold | None]:
    """The user's limits, and the hold of what stands in their own settings: a file that cannot be
    read, which leaves no limit, or :func:`unallowed_hold`. The limits come first, so one that is
    loosened meanwhile is found by the look and not used."""
    try:
        found = limits()
    except _UNREADABLE as exc:
        return None, _unallowed([_unchecked(exc)])
    return found, unallowed_hold(look)


#: What a file that cannot be read raises.
_UNREADABLE = (InvariantError, OSError, ValueError)


def _unchecked(exc: Exception) -> str:
    return f"Your own settings on this Mac cannot be checked: {exc}."


def _unallowed(said: Sequence[str]) -> Hold:
    return Hold(UNALLOWED, " ".join(
        [*said, "Nothing starts by itself until you put it back, or sign it at the Mac."]),
                limit=UNALLOWED)


def unallowed_hold(look: Callable[[], Sequence[str]] | None) -> Hold | None:
    """The hold of what nobody allowed in the user's own settings, each of
    ``look``'s in one sentence (ADR-045 D7); ``None`` with nothing found or
    nobody looking. A list that cannot be read holds too: it is no yes."""
    try:
        said = list(look()) if look is not None else []
    except _UNREADABLE as exc:
        said = [_unchecked(exc)]
    return _unallowed(said) if said else None


def space_hold(space: Space) -> Hold | None:
    """The hold of too little free space (ADR-051 D8), ``None`` with enough or where nobody knows. The
    watcher's own step tells the user of it (``oracle/spacestep``)."""
    return (Hold(SPACE, why_nothing_starts(space), limit=SPACE, noticed=False)
            if space.holds_starts else None)


def limit_named(limit: str | None, held: Hold | None) -> str | None:
    """``limit`` by what holds: what holds in the week's allowance's place names its own
    (ADR-045 I17, ADR-051 D8)."""
    own = held.limit if held is not None else None
    return own if limit == chain.WEEKLY_USAGE and own is not None else limit


def _iso(epoch: float) -> str:
    return datetime.fromtimestamp(epoch, timezone.utc).isoformat(timespec="seconds")


def local_day(epoch: float) -> str:
    """The machine's local calendar day of ``epoch``: the daily cap's unit."""
    return time.strftime("%Y-%m-%d", time.localtime(epoch))


def _pid_alive(pid: int | None) -> bool:
    if not isinstance(pid, int) or pid <= 0:
        return False
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    except OSError:
        return False
    return True


# -- the ledger ------------------------------------------------------------------


def _read(store: HomeStore) -> dict[str, Any]:
    """The ledger, or :class:`LedgerError` naming why it cannot be used."""
    try:
        document = store.read(LEDGER_FILE)
    except StateError as exc:
        raise LedgerError(f"the chain ledger {store.root / LEDGER_FILE} cannot be read: "
                          f"{exc}") from exc
    if document is None:
        return {"version": LEDGER_VERSION, "projects": {}, "notices": []}
    if not isinstance(document, dict) or not isinstance(document.get("projects", {}), dict):
        raise LedgerError(f"the chain ledger {store.root / LEDGER_FILE} is not a ledger "
                          f"document; fix or delete it (deleting lifts every pause)")
    version = document.get("version", _SINGLE_VERSION)
    if type(version) is not int or version not in (_SINGLE_VERSION, LEDGER_VERSION):
        raise LedgerError(f"the chain ledger {store.root / LEDGER_FILE} is version "
                          f"{version!r}; this build reads version "
                          f"{LEDGER_VERSION} and does not rewrite a newer one")
    document["version"] = LEDGER_VERSION
    for state in document.setdefault("projects", {}).values():
        if isinstance(state, dict):
            _lists(state)
    if not isinstance(document.get("notices"), list):
        document["notices"] = []
    _usage_state(document)
    return document


def _lists(state: dict[str, Any]) -> None:
    """A project's ``current`` and ``landed`` as lists and its ``tried`` by entry,
    whatever shape they were written in: version 1's one start is a list of one,
    a list stays as it is (ADR-046 D8, I4)."""
    for name in ("current", "landed"):
        held = state.get(name)
        held = held if isinstance(held, list) else [held]
        state[name] = [one for one in held if isinstance(one, dict)]
    tried = state.get("tried")
    if isinstance(tried, dict) and "entries" not in tried:
        entry = tried.get("entry")
        state["tried"] = {"entries": {entry: tried.get("tries") or 0} if entry else {},
                          "failed": tried.get("failed") or 0}


def _usage_state(ledger: dict[str, Any]) -> dict[str, Any]:
    """The ledger's machine-wide usage block: the hold said, the greenlight given."""
    block = ledger.get("usage")
    if not isinstance(block, dict):
        block = ledger["usage"] = {}
    for name in ("held", "greenlight"):
        if not isinstance(block.get(name), dict):
            block[name] = None
    return block


def greenlit(ledger: dict[str, Any]) -> float | None:
    given = _usage_state(ledger)["greenlight"]
    value = given.get("at_epoch") if given else None
    return float(value) if isinstance(value, (int, float)) else None


def _project(ledger: dict[str, Any], key: str) -> dict[str, Any]:
    state = ledger["projects"].setdefault(key, {})
    _lists(state)
    for name in ("paused", "resumed"):
        state.setdefault(name, None)
    for name in ("proposed", "held"):
        if not isinstance(state.get(name), dict):
            state[name] = {}
    if not isinstance(state.get("starts"), list):
        state["starts"] = []
    if not isinstance(state.get("released"), list):
        state["released"] = []
    if not isinstance(state.get("landings"), list):
        state["landings"] = []
    if not isinstance(state.get("kept"), list):
        state["kept"] = []
    if not isinstance(state.get("health"), dict):
        state["health"] = {}
    return state


def kept_hosts(state: dict[str, Any]) -> list[str]:
    """The host session ids of the windows a project's ledger keeps (ADR-031 D7)."""
    return [k["host"] for k in state.get("kept") or []
            if isinstance(k, dict) and isinstance(k.get("host"), str) and k["host"]]


def _start_with(state: Mapping[str, Any], name: str, value: Any) -> dict[str, Any] | None:
    """The followed start whose ``name`` (its ``id``, ``session`` or ``entry``) is
    ``value``, else ``None``."""
    if value is None:
        return None
    return next((start for start in state["current"] if start.get(name) == value), None)


def _claimed(state: Mapping[str, Any], claim: Mapping[str, Any]) -> dict[str, Any] | None:
    """The start a hand-over's ``claim`` reserved, while it is followed."""
    return _start_with(state, "id", claim.get("id")) if claim.get("reserved") else None


def _drop(state: dict[str, Any], current: dict[str, Any]) -> None:
    """``current`` is followed no longer; the other starts stay."""
    state["current"] = [start for start in state["current"] if start is not current]


def _has_starts(starts: list[dict[str, Any]], what: Callable[[dict[str, Any]], str]) -> str:
    """The followed starts a refusal names: "a chained start, demo-x (running)", or
    how many there are and each of them; ``what`` words one."""
    said = ", ".join(f"{what(start)} ({start.get('state')})" for start in starts)
    return (f"a chained start, {said}" if len(starts) == 1
            else f"{len(starts)} chained starts, {said}")


def second_start(project: str, starts: list[dict[str, Any]]) -> str:
    """Why a start by hand is refused while the chain follows ``starts``."""
    return (f"{project} already has "
            f"{_has_starts(starts, lambda s: s.get('name') or s.get('ref'))}; the chain "
            f"follows one at a time. `invariant oracle start-session {project}` opens "
            f"another window by hand")


def _work(start: Mapping[str, Any]) -> str:
    return f"{start.get('entry')} {start.get('ref')}"


def _in_memory(hands: ChainHands, queue: Queue) -> ChainHands:
    """``hands`` whose writes on a settled entry are made on ``queue`` alone
    (ADR-038 D15): the queue record's own edits, no file, no window ended. A
    hand ``hands`` was built without stays missing, so an entry settles as it
    would for real."""
    return replace(
        hands,
        mark=lambda _key, entry, state, session=None, reason=None: queue.mark(
            entry, state, session=session, reason=reason),
        fail=lambda _key, entry, reason: queue.mark(entry, FAILED, reason=reason),
        requeue=(None if hands.requeue is None
                 else lambda _key, entry, to: queue.requeue(entry, to)),
        reproduced=(None if hands.reproduced is None
                    else lambda _key, entry, outcome: queue.after_reproduce(entry, outcome)),
        close=None,
        sharing=None,
    )


def _release(state: dict[str, Any], current: dict[str, Any]) -> None:
    """Ruling 13: the chain is finished with this start's session; it holds nothing."""
    session = current.get("session")
    if session and session not in state["released"]:
        state["released"].append(session)
        del state["released"][:-RELEASED_KEPT]


def _end_landed(state: dict[str, Any], landed: dict[str, Any], outcome: str, now: float,
                release: bool = True) -> None:
    """A landed window's watch is over: kept in ``landings``, its session released."""
    state["landed"] = [window for window in state["landed"] if window is not landed]
    landed = dict(landed, outcome=outcome, ended=_iso(now))
    state.setdefault("landings", []).append(landed)
    del state["landings"][:-LANDINGS_KEPT]
    if release:
        _release(state, landed)


def _keep(state: dict[str, Any], landed: dict[str, Any], why: str, now: float) -> None:
    """A landed window the user keeps: listed in ``kept``, its landing ended ``why``.

    It holds nothing from now on (ADR-031 D7): one at a time passes over its
    host, and no cap counts it.
    """
    state["kept"].append({
        "session": landed.get("session"), "host": landed.get("host"),
        "name": landed.get("name"), "pid": landed.get("pid"), "since": _iso(now),
        "why": why, "tty": landed.get("tty"), "gone_since_epoch": None, "told": [],
    })
    _end_landed(state, landed, why, now)


def _exit_of(record: Any) -> dict[str, Any] | None:
    """The part of a session's landing record ``landed.exit`` keeps, or ``None``."""
    if not isinstance(record, dict) or not record.get("exit"):
        return None
    return {name: record.get(name) for name in _EXIT_KEYS}


def started_today(state: Mapping[str, Any], now: float) -> int:
    """A project's chained starts on ``now``'s local day: the number the daily cap counts.

    The one count the step, ``oracle chain status`` and the phone's read share
    (ADR-031 D12, :need:`DEC_ADR_031_I4`).
    """
    today = local_day(now)
    return sum(1 for s in state.get("starts") or [] if isinstance(s, dict)
               and s.get("day") == today)


def _set_aside_since(state: Mapping[str, Any], since: str) -> dict[str, int]:
    """How often each entry's session was set aside before any work since ``since``, but by
    the user (ADR-046 I8)."""
    entries = [str(s.get("entry")) for s in state["starts"] if isinstance(s, dict)
               and s.get("outcome") == OUTCOME_YIELDED and s.get("detail") == YIELDED
               and str(s.get("at")) >= since]
    return {entry: entries.count(entry) for entry in entries}


def _machine_live(ledger: dict[str, Any]) -> int:
    """Every start followed on this Mac: what the machine's cap counts."""
    return sum(len(state["current"]) for state in ledger["projects"].values()
               if isinstance(state, dict))


def _resumed_epoch(state: dict[str, Any]) -> float | None:
    value = state.get("resumed_epoch")
    return float(value) if isinstance(value, (int, float)) else None


def pause(home: Path, key: str, reason: str, now: float, by: str = "user") -> dict[str, Any]:
    """Pause ``key``'s chain by hand, the only pause (ADR-038 ruling 8). A chain
    already paused keeps its first reason."""
    store = HomeStore(home)
    with store.lock(LEDGER_FILE):
        ledger = _read(store)
        state = _project(ledger, key)
        if not state["paused"]:
            state["paused"] = {"reason": reason, "by": by, "since": _iso(now)}
        for current in state["current"]:
            lost = current.get("lost") or {}
            if lost.get("why") == chain.LOST_AGAIN:
                # what was said of its next try no longer holds (BUG_209)
                lost.update(why=chain.LOST_PAUSED, next_epoch=None)
        store.write(LEDGER_FILE, ledger)
        return {"paused": state["paused"]}


def resume(home: Path, key: str, now: float) -> dict[str, Any]:
    """Lift ``key``'s pause, the user's (ADR-038 ruling 8), and renew the tries
    to reopen each followed job's window (D19) and to start an idle chain
    (D21), paused or not.

    No failed entry is retried. ``was`` is the pause lifted, ``None`` when the
    chain was not paused; ``renewed`` whether a try had been spent.
    """
    store = HomeStore(home)
    with store.lock(LEDGER_FILE):
        ledger = _read(store)
        state = _project(ledger, key)
        was = state["paused"]
        state["paused"] = None
        state["resumed"] = _iso(now)
        state["resumed_epoch"] = now
        renewed = _forget_tries(state) is not None
        for current in state["current"]:
            renewed = _renew(current) or renewed
        store.write(LEDGER_FILE, ledger)
        return {"was": was, "renewed": renewed}


def _renew(current: dict[str, Any]) -> bool:
    """Give ``current``'s job its tries anew; whether it had spent one."""
    reopens = bool(current.get("reopens"))
    if reopens:
        current["reopens"] = []
    if reopens or (current.get("lost") or {}).get("why") == chain.LOST_PAUSED:
        # what was said of the job no longer holds; any other reason does
        current.pop("lost", None)
    return reopens


def status(home: Path, now: float) -> dict[str, Any]:
    """The ledger as ``oracle chain status`` shows it; raises :class:`LedgerError`."""
    ledger = _read(HomeStore(home))
    projects = {}
    for key in ledger["projects"]:
        state = _project(ledger, key)
        projects[key] = {
            "paused": state["paused"],
            "resumed": state["resumed"],
            "current": state["current"],
            "proposed": sorted(state["proposed"]),
            "started_today": started_today(state, now),
            "starts": state["starts"][-5:],
            "landed": state["landed"],
            "kept": state["kept"],
            "idle": state.get("idle"),
            "batch": state.get("batch"),
            "batches": state.get("batches") or [],
        }
    return {"projects": projects, "machine_live": _machine_live(ledger),
            "notices_owed": len(ledger["notices"]), "usage": _usage_state(ledger)}


def start_standing(start: Mapping[str, Any]) -> str:
    """One followed start in one word: ``stuck`` (its job has no window),
    ``starting`` or ``running``."""
    if start.get("lost"):
        return STUCK
    return STARTING if start.get("state") == LAUNCHING else RUNNING


def _standings(state: Mapping[str, Any]) -> dict[str, int]:
    """How many followed starts are in each standing, the one that asks for the
    user first (ADR-046 D8)."""
    said = [start_standing(start) for start in state.get("current") or []]
    return {word: said.count(word) for word in (STUCK, RUNNING, STARTING) if word in said}


def standing(state: Mapping[str, Any]) -> str:
    """One project's chain in one word (ADR-038 D22): ``paused``, ``idle``
    (it follows nothing), ``stuck`` (a job of it has no window), ``running``
    or ``starting``. What the CLI and the phone both say."""
    if state.get("paused"):
        return chain.PAUSED
    return next(iter(_standings(state)), chain.IDLE)


def tally(state: Mapping[str, Any]) -> str:
    """:func:`standing`, and over several starts each standing with its count:
    "1 stuck, 2 running" (ADR-046 D8)."""
    if state.get("paused") or len(state.get("current") or []) < 2:
        return standing(state)
    return ", ".join(f"{n} {word}" for word, n in _standings(state).items())


def following(starts: list[dict[str, Any]]) -> tuple[str, list[str]]:
    """What ``oracle chain status`` says is followed: the words for the project's
    line, and with several starts a line for each."""
    if not starts:
        return "following nothing", []
    if len(starts) == 1:
        return _following(starts[0], starts[0].get("state")), []
    return (f"following {len(starts)} starts",
            [f"  {_following(start, start_standing(start))}" for start in starts])


def _following(start: Mapping[str, Any], state: Any) -> str:
    return (f"following {_work(start)} as {start.get('name') or 'a window not yet open'} "
            f"({state})")


def lost_lines(state: Mapping[str, Any]) -> str | None:
    """Why each job with no window has none, else ``None``."""
    return "; ".join(chain.lost_line(start) for start in state.get("current") or []
                     if start.get("lost")) or None


def lost_jobs(home: Path) -> dict[tuple[str, str], dict[str, Any]]:
    """The followed jobs with no window that nothing reopens on its own, by
    ``(project key, session)``: what ``assess`` marks on their rows (D22).
    None for a ledger that cannot be read, which the step says itself."""
    try:
        projects = _read(HomeStore(home))["projects"]
    except LedgerError:
        return {}
    found = {}
    for key, state in projects.items():
        for current in state["current"] if isinstance(state, dict) else ():
            lost = current.get("lost")
            if (lost and current.get("session") and lost.get("next_epoch") is None
                    and lost.get("why") != chain.LOST_PAUSED):
                found[key, current["session"]] = {
                    "why": lost.get("why"), "since_epoch": lost.get("since_epoch"),
                    "line": chain.lost_line(current)}
    return found


def read_ledger(home: Path) -> dict[str, Any]:
    """The whole ledger, read without its lock, every project filled in.

    What the phone's chain view reads (``oracle/chainview``, ADR-027
    increment 3): nothing is written. Raises :class:`LedgerError` when the
    ledger cannot be read, as :func:`status` does.
    """
    ledger = _read(HomeStore(home))
    _usage_state(ledger)
    for key in list(ledger["projects"]):
        _project(ledger, key)
    return ledger


def limits(home: Path, key: str, now: float, reading: PlanUsage | None = None,
           cap: float | None = None) -> dict[str, Any]:
    """What ``oracle next`` hands ``decide`` from the ledger, read without a lock.

    An unreadable ledger reads as a pause, as the step treats it. ``usage``
    is the weekly-usage hold's reason for ``reading`` against ``cap`` and the
    ledger's greenlight (``None`` without a ``cap``); ``released`` the
    sessions the chain has finished with (ruling 13); ``kept`` the hosts of
    the windows the user keeps, which one at a time passes over (ADR-031 D7).
    """
    try:
        ledger = _read(HomeStore(home))
    except LedgerError as exc:
        return {"paused": f"the chain ledger cannot be read: {exc}", "resumed": None,
                "started_today": 0, "machine_live": 0, "current": [], "usage": None,
                "released": [], "kept": []}
    state = _project(ledger, key)
    paused = state["paused"]
    held = hold(reading, now, cap, greenlit(ledger)) if cap is not None else None
    return {
        "paused": paused.get("reason") if isinstance(paused, dict) else None,
        "resumed": _resumed_epoch(state),
        "started_today": started_today(state, now),
        "machine_live": _machine_live(ledger),
        "current": state["current"],
        "usage": held.reason if held else None,
        "released": list(state["released"]),
        "kept": kept_hosts(state),
    }


def greenlight(home: Path, now: float, reading: PlanUsage | None, cap: float) -> dict[str, Any]:
    """Let the chain go ahead while the plan's weekly usage cannot be read (ruling 10).

    Recorded in the ledger, and spent once a reading newer than it arrives.
    Refused (an :class:`InvariantError` that exits 2) while a fresh reading is
    at or over ``cap``: the greenlight lifts only the unknown-reading hold.
    With nothing held, nothing is recorded: ``greenlit`` is ``False``.
    """
    store = HomeStore(home)
    with store.lock(LEDGER_FILE):
        ledger = _read(store)
        held = hold(reading, now, cap, None)
        if held is not None and held.kind == OVER:
            raise _Busy(f"{held.reason}. A greenlight lifts only an unknown reading; "
                        f"`invariant oracle chain start <project>` starts one by hand")
        if held is None:
            return {"greenlit": False, "why": "nothing is held: the weekly usage reads "
                                              "under the cap"}
        block = _usage_state(ledger)
        block["greenlight"] = {"at": _iso(now), "at_epoch": now}
        store.write(LEDGER_FILE, ledger)
        return {"greenlit": True, "was": held.reason}


def type_line(home: Path, nudge: Callable[[str, str], tuple[str, str]], tty: str, text: str,
              pause: Callable[[float], None] = time.sleep) -> tuple[str, str]:
    """Type ``text`` under the tab's typist lock, which the page's talk path
    takes too (ADR-029 D6): one typist per tab. A tab whose lock another
    typist holds past :data:`talk.TYPIST_WAIT` is not typed into. The one way
    the watcher's steps type: the chain's, and the questions'
    (``oracle/questionstep``)."""
    try:
        with typist(home, tty):
            code, detail = nudge(tty, text)
            if code == "typed":
                pause(TYPED_SETTLE)
            return code, detail
    except StateError as exc:
        return "busy", str(exc)
    except Exception as exc:  # noqa: BLE001 - a line that fails is said
        return "failed", str(exc) or type(exc).__name__


# -- the step --------------------------------------------------------------------


@dataclass
class _Launch:
    key: str
    name: str
    root: str
    candidate: Candidate
    settings: ChainSettings
    mode: str
    reservation: dict[str, Any]
    #: Why the oracle started it, for the one notice (ADR-038 D21).
    why: str | None = None


@dataclass
class _Line:
    """A line reserved under the lock, typed outside it (ADR-038 D8, D9)."""

    kind: str
    key: str
    name: str
    tty: str
    #: The session the line is for: the checked one, or the waiting window's.
    session: str
    text: str
    #: The reservation the record is matched by: the ask's epoch, or the entry.
    token: Any
    what: str
    #: The window's name, where what is said of the line names it.
    window: str = ""
    #: The session's row as it was scanned, for what is said of it.
    row: Mapping[str, Any] = field(default_factory=dict)


@dataclass
class _Reopen:
    """A gone window's resume, reserved under the lock (ADR-038 D10)."""

    key: str
    name: str
    #: The followed start as it was reserved, which the last look judges by.
    start: dict[str, Any]
    cwd: str
    host: str
    label: str
    line: str
    what: str
    #: The start's entry, whose model the reopened window runs on (ADR-037 D26).
    entry: str | None = None


@dataclass
class ChainStep:
    """Follow, watch and say, one project at a time, under the chain lock."""

    home: Path
    hands: ChainHands
    notifier: Notifier | None
    reader: Callable[[str], Any] = chain.read_inputs
    session_end: Callable[[str, str], str] = chain.session_end
    pid_alive: Callable[[int | None], bool] = _pid_alive
    log: Callable[[str], None] = field(
        default=lambda message: print(message, file=sys.stderr, flush=True))
    #: The plan's last usage reading, the seam the CLI injects (ruling 10).
    #: ``None`` is a step built without one, whose chain is never held by usage;
    #: the CLI always injects it, and its missing reading holds.
    usage: Callable[[], PlanUsage | None] | None = None
    #: The user's own two limits, asked anew at each step and once in it, so that a step
    #: judges every project by the same (ADR-050 D3).
    user_limits: Callable[[], UserLimits] = lambda: UserLimits()
    #: What a reproduce-first session left on its bug (increment 5).
    outcome: Callable[[str, str, int | None], str] = chain.reproduce_outcome
    #: When a landed session was torn down (ruling 21).
    landed_at: Callable[[str, str], float | None] = chain.session_landed
    #: A landed session's final landing record (ADR-031 D6).
    landing: Callable[[str, str], dict | None] = chain.session_landing
    #: A landed session's account of its brief (ADR-031 D17, D18).
    brief: Callable[[str, str], dict | None] = chain.session_brief
    #: Whether a session has done no work yet (ADR-027 ruling 23, D74).
    work_free: Callable[[str, str], bool] = chain.work_free
    #: The session a host's conversation had, live or over: asked in a batch of a window
    #: whose session no tick has seen (ADR-046 I8).
    session_of: Callable[[str, str], str | None] = chain.session_of_host
    #: A project's ``oracle.chain`` settings by its root: the health check's
    #: two numbers (ADR-038 D9).
    settings: Callable[[str], ChainSettings] = chain.read_settings
    #: The half second the typist's lock is kept after a line (ADR-029 D6).
    pause: Callable[[float], None] = time.sleep
    #: The time of an end no caller dates: the user's yield and done.
    clock: Callable[[], float] = time.time
    #: What is looser in the user's own settings than they allowed, each in one
    #: sentence (``domains/macsettings``, ADR-045 I17), asked at each tick and
    #: before a hand-over's claim. ``None`` is a step built without the watch.
    unallowed: Callable[[], Sequence[str]] | None = None
    #: How the free space stands: the watcher's reading of this tick, and asked anew by
    #: whoever starts something outside one (ADR-051 D8). The default knows of none.
    space: Callable[[], Space] = Space
    #: Told when a start has ended: ``(project, start, how, now)``, ``how`` the
    #: ledger's outcome (``oracle/history.History.note``). ``None`` tells nobody.
    ended: Callable[[str, Mapping[str, Any], str, float], None] | None = None
    #: Where a notice leads in the app (ADR-045 I14); a step built without them leads to
    #: the front.
    addresses: Addresses = field(default_factory=lambda: Addresses(frozenset))

    def __post_init__(self) -> None:
        self.store = HomeStore(self.home)
        self._unreadable_said = False
        self._hold = None
        self._held_by_usage = False
        #: The most tasks at once: the step's own answer while one goes on, else asked.
        self._machine_cap: Callable[[], int | None] = self._asked_cap
        #: Each project's root by key, as the last document named it.
        self._roots: dict[str, str] = {}
        #: Each project's name by key, as the last document or a hand-over named it (ADR-038).
        self._names: dict[str, str] = {}
        self._lines: list[_Line] = []
        self._reopens: list[_Reopen] = []
        #: The projects whose idle chain starts its next work this tick (D21).
        self._starts: list[dict[str, Any]] = []
        #: The projects whose batch has a free place to fill this tick (ADR-046 D7).
        self._fills: list[dict[str, Any]] = []

    # -- one tick ------------------------------------------------------

    def step(self, document: dict[str, Any], now: float) -> list[dict[str, Any]]:
        """Act on one tick's ``assess`` document; the actions taken, in order."""
        try:
            return self._step(document, now)
        finally:
            self._machine_cap = self._asked_cap

    def _step(self, document: dict[str, Any], now: float) -> list[dict[str, Any]]:
        actions: list[dict[str, Any]] = []
        self._lines, self._reopens, self._starts, self._fills = [], [], [], []
        try:
            with self.store.lock(LEDGER_FILE):
                ledger = _read(self.store)
                self._unreadable_said = False
                self._usage_hold(ledger, now)
                for project in document.get("projects") or []:
                    self._project(project, ledger, now, actions)
                self._usage_notice(ledger, now, actions)
                self.store.write(LEDGER_FILE, ledger)
        except LedgerError as exc:
            self.log(f"oracle watch: the chain does nothing this tick: {exc}")
            if not self._unreadable_said and self.notifier is not None:
                self._unreadable_said = True
                try:
                    self.notifier.notify(Notification(
                        title="invariant: chain", subtitle="the chain is halted",
                        message=str(exc), sound=_SOUND))
                except Exception as error:  # noqa: BLE001 - said in the log
                    self.log(f"oracle watch: could not notify: {error}")
            return []
        for line in self._lines:
            self._send_line(line, now, actions)
        for reopen in self._reopens:
            self._send_reopen(reopen, now, actions)
        for project in self._starts:
            self._start_idle(project, now, actions)
        for project in self._fills:
            self.beside.fill(project, now, actions)
        self._deliver()
        return actions

    # -- the weekly usage (ruling 10) -------------------------------------

    def _usage_hold(self, ledger: dict[str, Any], now: float) -> None:
        """This tick's hold, once for the machine: the user's own settings first,
        then the free space, then the weekly usage; a greenlight a newer reading spent goes."""
        self._held_by_usage = False
        limits, self._hold = own_settings(self.user_limits, self.unallowed)
        cap = limits.machine_cap if limits is not None else None
        self._machine_cap = lambda: cap
        self._hold = self._hold or space_hold(self.space())
        if self.usage is None or limits is None or self._hold is not None:
            return
        reading = self.usage()
        block = _usage_state(ledger)
        if spent(reading, greenlit(ledger)):
            block["greenlight"] = None
        self._hold = hold(reading, now, limits.weekly_max, greenlit(ledger))

    def _asked_cap(self) -> int | None:
        """The most tasks at once as the file has it now, for who asks outside a step. ``None`` where
        it cannot be read too: a hand-over's claim asks :func:`own_settings` itself and starts
        nothing then, and a start by the user is never held."""
        limits, _held = own_settings(self.user_limits, None)
        return limits.machine_cap if limits is not None else None

    def _usage_notice(self, ledger: dict[str, Any], now: float, actions) -> None:
        """One notice per hold that has one, said when it first holds something; cleared when it
        lifts."""
        block = _usage_state(ledger)
        if self._hold is not None and not self._hold.noticed:
            return
        if self._hold is None:
            block["held"] = None
            return
        if not self._held_by_usage:
            return
        said = block["held"]
        if said and said.get("kind") == self._hold.kind:
            return
        block["held"] = {"kind": self._hold.kind, "since": _iso(now)}
        actions.append(self._action("chain", "held", self._hold.reason))
        self._notice(ledger, "chain", "held", self._hold.reason, sound=_SOUND)

    # -- one project -------------------------------------------------------

    def _project(self, project: dict[str, Any], ledger: dict[str, Any], now: float,
                 actions: list[dict[str, Any]]) -> None:
        entry = project.get("project") or {}
        key, name, root = entry.get("key"), entry.get("name") or "?", entry.get("root")
        if not key or not root or project.get("unread") is not None:
            return
        self._roots[key], self._names[key] = root, name
        state = _project(ledger, key)
        for current in list(state["current"]):
            self._follow(project, ledger, state, current, now, actions)
        self._share(project, state)
        for landed in list(state["landed"]):
            self._landed(project, ledger, state, landed, now, actions)
        self._kept(project, state, now)
        self._health(project, ledger, state, now, actions)
        self._settle(name, key, root, ledger, state, now, actions)
        if state.get("batch"):
            if self.beside.tick(project, ledger, state, now, actions):
                self._fills.append(project)
            held = ((state.get("batch") or {}).get("hold") or {}).get("kind")
            self._held_by_usage |= self._hold is not None and held == self._limit_named(
                chain.WEEKLY_USAGE)
            return
        if not state["current"]:
            self._close_left_over(key)
        if state["paused"] or state["current"]:
            state.pop("idle", None)
            return
        window = open_windows(project, kept_hosts(state))
        beside = bool(window or _unattended(project, state))
        if window and state.get("idle"):
            state["idle"]["since_epoch"] = None
        if not beside:
            self._mirror(name, key, state, now, actions)
        inputs = self._read(name, root)
        if inputs is None:
            return
        # Why the line waits is judged at each step, so it is never an older step's (ADR-050 D3).
        self._idle(project, ledger, state, inputs, now, actions)
        if beside:
            return                                      # one at a time: nothing is offered beside it
        # D7: what is offered and told judges no daily, machine or hours limit;
        # ``session next`` applies them where they are set, as an idle chain's
        # start does (:meth:`_next`).
        settings = replace(inputs.settings, daily_cap=None, hours=None)
        verdict = chain.decide(
            queue=inputs.queue, ready=inputs.ready, settings=settings, live=[], windows=0,
            now=datetime.fromtimestamp(now, timezone.utc).astimezone(),
            usage_hold=self._hold.reason if self._hold else None,
            unreproduced=getattr(inputs, "unreproduced", None),
            items=getattr(inputs, "items", None),
        )
        if verdict.limit == chain.WEEKLY_USAGE:
            self._held_by_usage = True
            return
        self._proposals(name, key, state, verdict, now, actions, ledger)
        self._strand(name, key, state, verdict, now, actions, ledger)
        self._loop_held(name, state, verdict, actions, ledger)
        if verdict.verdict == START and verdict.mode == AUTO and verdict.candidate:
            self._tell_waiting(name, key, state, verdict.candidate, now, actions)

    def _read(self, name: str, root: str) -> Any:
        """The project's inputs, or ``None``, logged, when they cannot be read."""
        try:
            return self.reader(root)
        except (InvariantError, OSError, ValueError) as exc:
            self.log(f"oracle watch: the chain cannot read {name}: {exc}")
            return None

    # -- an idle chain (ADR-038 ruling 16, D21) --------------------------------

    def _idle(self, project, ledger, state, inputs, now: float, actions) -> None:
        """What a chain that follows nothing waits for, on ``state["idle"]``; its
        start is planned once it has been idle for :data:`IDLE_SECONDS`.

        The one place that is decided. What would start is a hand-over's own
        choice (:meth:`_next`). An open window or a limit holds it and starts
        the wait over; a waiting window hands over itself (D8); and starts
        that did not come up stop it (:meth:`_not_up`), which is said once.
        """
        entry = project["project"]
        name = entry.get("name") or "?"
        choice = self._next(ledger, state, inputs, now)
        candidate = choice.candidate if choice.verdict in (START, chain.WAIT) else None
        if candidate is None or state["landed"] or _waiting_window(state) is not None:
            state.pop("idle", None)
            return
        window = holding_window(project, kept_hosts(state))
        withheld = choice.reasons[-1] if choice.verdict == chain.WAIT else None
        failed = (state.get("tried") or {}).get("failed", 0)
        spent = failed > inputs.settings.failover
        limit = self._limit_named(choice.limit)
        sole = (choice.limit == chain.WEEKLY_USAGE and not window and not spent
                and self._withheld_beside(ledger, state, inputs, now) is None)
        idle = state.setdefault("idle", {"since_epoch": None, "said": False})
        if window or withheld or spent:
            idle["since_epoch"] = None
        elif idle.get("since_epoch") is None:
            idle["since_epoch"] = now
        since = idle["since_epoch"]
        idle.update(
            project=name, window=window, withheld=withheld, limit=limit, sole=sole,
            failed=failed if spent else 0,
            work=f"{candidate.entry} {candidate.ref}" if candidate.entry else candidate.ref,
            session=_unattended(project, state),
            due_epoch=None if since is None else since + IDLE_SECONDS)
        if since is not None and now >= idle["due_epoch"]:
            self._starts.append(project)
        if spent and not idle["said"]:
            idle["said"] = True
            text = chain.idle_line(idle)
            actions.append(self._action(name, "idle", text))
            self._notice(ledger, name, "idle", text, sound=_SOUND)

    def _limit_named(self, limit: str | None) -> str | None:
        """``limit`` by what holds this tick (:func:`limit_named`)."""
        return limit_named(limit, self._hold)

    def _withheld_beside(self, ledger, state, inputs, now: float) -> tuple[str, str] | None:
        """What would keep the next task from starting if this step's hold did not: a cap or the
        hours, which nobody asks while a hold stands before them."""
        return chain.withheld(
            inputs.settings, datetime.fromtimestamp(now, timezone.utc).astimezone(),
            started_today=started_today(state, now), machine_live=_machine_live(ledger),
            machine_cap=self._machine_cap())

    def _next(self, ledger, state, inputs, now: float):
        """What a hand-over would start now, and why or why not (``chain.successor``):
        the walk, the weekly usage, and the caps and hours the project set."""
        return chain.successor(
            queue=inputs.queue, ready=inputs.ready, settings=inputs.settings,
            now=datetime.fromtimestamp(now, timezone.utc).astimezone(),
            paused=(state["paused"] or {}).get("reason"),
            started_today=started_today(state, now), machine_live=_machine_live(ledger),
            machine_cap=self._machine_cap(),
            usage_hold=self._hold.reason if self._hold else None,
            unreproduced=getattr(inputs, "unreproduced", None),
            items=getattr(inputs, "items", None))

    def _start_idle(self, project, now: float, actions) -> None:
        """Start an idle chain's next work, outside the tick's own lock.

        The project is scanned afresh, then everything is judged again under
        the lock and the start reserved, so a hand-over's claim, a user's
        start or a window just opened is never raced (D21). Where anything
        holds it now, nothing starts and the wait starts over.
        """
        entry = project["project"]
        name, key, root = entry.get("name") or "?", entry["key"], entry["root"]
        try:
            fresh = self._look(key, project)
        except Exception as exc:  # noqa: BLE001 - nothing starts on a look that fails
            self.log(f"oracle watch: the chain cannot look at {name} before a start: {exc}")
            fresh = None
        with self.store.lock(LEDGER_FILE):
            ledger = _read(self.store)
            state = _project(ledger, key)
            launch = None
            if fresh is not None and not (
                    state["paused"] or state["current"] or state["landed"]
                    or _waiting_window(state) or open_windows(fresh, kept_hosts(state))):
                inputs = self._read(name, root)
                choice = self._next(ledger, state, inputs, now) if inputs is not None else None
                if choice is not None and choice.verdict == START:
                    try:
                        launch = self._reserve(ledger, state, key, name, root, choice.candidate,
                                               inputs.settings, AUTO, now, actions)
                    except _Busy as exc:
                        self.log(f"oracle watch: nothing starts in {name}: {exc}")
            idle = state.get("idle") or {}
            if launch is not None:
                state.pop("idle", None)
            elif idle:
                idle.update(since_epoch=now, due_epoch=now + IDLE_SECONDS)
            self.store.write(LEDGER_FILE, ledger)
        if launch is not None:
            launch.why = (f"nothing had run for {IDLE_SECONDS // 60} minutes"
                          + chain.unattended_words(idle.get("session")))
            self._launch(launch, now, actions)

    def _not_up(self, name, key, ledger, state, current, why: str, now: float, actions,
                detail: str | None = None) -> None:
        """A start that did not come up for ``why`` (ADR-038 D7, D21), as its
        maker's policy has it: let go, its entry queued again, until the
        entry was given its starts, then failed.

        ``tried`` counts the starts of each entry given more than one, by the
        entry, and for the project the entries failed in a row where the policy
        counts them, which :meth:`_idle` stops at.
        """
        policy = policy_of(current)
        given = policy.starts.get(why)
        beside = batchstep.tries_again(ledger, state, now) if state.get("batch") else None
        tried = state.get("tried") or {"entries": {}, "failed": 0}
        entry = str(current.get("entry"))
        tries = tried["entries"].get(entry, 0) + 1
        said = why if detail is None else f"{why}: {detail}"
        if given is None or tries < given:
            then = ""
            if given is not None:
                state["tried"] = {**tried, "entries": {**tried["entries"], entry: tries}}
                then = beside or f"; it is started again after {IDLE_SECONDS // 60} quiet minutes"
            self._let_go(name, key, ledger, state, current, said, actions, now, then)
            return
        if policy.counts:
            state["tried"] = {
                "entries": {e: n for e, n in tried["entries"].items() if e != entry},
                "failed": tried["failed"] + 1}
        self._record_start(key, state, current, now, detail=detail or why)
        self._fail(name, key, ledger, state, current, policy.why_failed(why), now, actions,
                   detail=detail)

    # -- the entries nobody follows (ADR-038 D20) ----------------------------

    def _settle(self, name, key, root, ledger, state, now: float, actions) -> None:
        """Settle each ``started`` entry nobody follows by its session's record,
        every :data:`SETTLE_SECONDS`, with the rules a followed one ends by.

        Each is followed to its end over a copy of the project's state whose
        ``current`` is that entry alone, so the starts this ledger follows and
        their landed windows are not touched; the starts and the released
        sessions are the project's own. A live session is left alone.
        """
        if not _due(state, "settled_epoch", SETTLE_SECONDS, now):
            return
        inputs = self._read(name, root)
        if inputs is None:
            return
        said = state.get("adrift") or []
        adrift = []
        for entry in [e for e in inputs.queue.entries if e.state == STARTED]:
            session = entry.session or entry.resumes
            if (_start_with(state, "entry", entry.id)
                    or _start_with(state, "session", session or None)):
                continue
            if session is None:
                adrift.append(entry.id)
                if entry.id not in said:
                    self._adrift(name, ledger, entry, actions)
                continue
            start = _start_of(state, entry, session)
            try:
                self._session_ended(name, key, ledger, dict(state, current=[start], landed=[]),
                                    start, root, now, actions)
            except (InvariantError, OSError, ValueError) as exc:
                self.log(f"oracle watch: the chain cannot read session {session}: {exc}")
        state["adrift"] = adrift

    def _adrift(self, name, ledger, entry, actions) -> None:
        text = (f"{entry.id} {entry.ref} is marked started, but no session is recorded for it "
                f"and the chain does not follow it. If its work is done: invariant queue done "
                f"{entry.id}; else take it off: invariant queue remove {entry.id}")
        actions.append(self._action(name, "adrift", text))
        self._notice(ledger, name, "adrift", text, sound=_SOUND)

    # -- the backlog mirror (increment 5) --------------------------------

    def _mirror(self, name: str, key: str, state: dict[str, Any], now: float,
                actions: list[dict[str, Any]]) -> None:
        """Have the hands mirror the backlog onto the queue, once a minute at most.

        A mirror that fails is logged and the step goes on: the queue as it is
        still decides. What it changed is an action, with no notice: an item
        reaching the queue is not news the user has to act on.
        """
        if self.hands.mirror is None:
            return
        if not _due(state, "mirrored_epoch", MIRROR_SECONDS, now):
            return
        try:
            out = self.hands.mirror(key) or {}
        except (InvariantError, OSError, ValueError) as exc:
            self.log(f"oracle watch: the chain cannot mirror {name}'s backlog: {exc}")
            return
        parts = []
        if out.get("added"):
            parts.append("added " + ", ".join(f"{e} {r}" for e, r in out["added"]))
        if out.get("removed"):
            parts.append("removed " + ", ".join(f"{e} {r}" for e, r in out["removed"]))
        if parts:
            actions.append(self._action(name, "mirrored", "; ".join(parts)))

    # -- proposals -----------------------------------------------------

    def _proposals(self, name: str, key: str, state: dict[str, Any], verdict, now: float,
                   actions: list[dict[str, Any]], ledger: dict[str, Any]) -> None:
        offered: dict[str, Candidate] = {f"entry:{p.entry}": p for p in verdict.proposals}
        if verdict.verdict == START and verdict.mode == PROPOSE and verdict.candidate:
            c = verdict.candidate
            offered[f"{c.source}:{c.entry or c.ref}"] = c
        kept = {}
        for token, candidate in offered.items():
            kept[token] = state["proposed"].get(token) or {"since": _iso(now)}
            if token in state["proposed"] or suggestions.until(
                    candidate.put_off, date.fromisoformat(local_day(now))):
                continue  # one put off is noted, and nobody is told of it now or on its day
            what = f"{candidate.entry} {candidate.ref}" if candidate.entry else candidate.ref
            detail = (f"proposes {what}; start it with: invariant oracle chain start {name}"
                      + (f" --entry {candidate.entry}" if candidate.entry else ""))
            actions.append(self._action(name, "proposed", detail))
            self._notice(ledger, name, "proposed", detail, sound=_SOUND)
        state["proposed"] = kept

    def _strand(self, name: str, key: str, state: dict[str, Any], verdict, now: float,
                actions: list[dict[str, Any]], ledger: dict[str, Any]) -> None:
        """Have the hands mark each stranded entry failed, with one notice.

        ADR-027 ruling 24 (D78, superseding D65): invariant writes no
        proposal. A failed entry is no longer queued, so the next tick does not
        strand it again. A strand that fails is logged and tried again next
        tick; without the hand nothing is stranded.
        """
        if self.hands.strand is None:
            return
        for stranded in verdict.stranded:
            entry = stranded["entry"]
            try:
                self.hands.strand(key, entry, stranded["reason"])
            except (InvariantError, OSError, ValueError) as exc:
                self.log(f"oracle watch: the chain cannot fail {entry} in {name}: {exc}")
                continue
            detail = (f"{entry} {stranded['ref']} can never start: {stranded['reason']}. "
                      f"It is marked failed; its work item, if any, stays on the backlog")
            actions.append(self._action(name, "stranded", detail))
            self._notice(ledger, name, "stranded", detail, sound=_SOUND)

    def _loop_held(self, name: str, state: dict[str, Any], verdict,
                   actions: list[dict[str, Any]], ledger: dict[str, Any]) -> None:
        """Say a loop that holds the chain once, in one notice (ADR-038 D13).

        The hold is not a pause: nothing is written and nothing is offered;
        the loop's words are kept in ``loop_said`` until no loop holds the
        chain, so a mended queue and a new loop are each said afresh.
        """
        hold = verdict.hold if verdict.verdict == chain.HELD else None
        if hold is None:
            state.pop("loop_said", None)
            return
        if state.get("loop_said") == hold["loop"]:
            return
        state["loop_said"] = hold["loop"]
        detail = (f"{chain.hold_line(hold)}. The chain stops here for you; nothing is "
                  f"paused, and the head starts once the loop is gone")
        actions.append(self._action(name, "held", detail))
        self._notice(ledger, name, "held by a loop", detail, sound=_SOUND)

    # -- starting --------------------------------------------------------

    def _reserve(self, ledger, state, key, name, root, candidate: Candidate,
                 settings: ChainSettings, mode: str, now: float,
                 actions: list[dict[str, Any]], by: str = BY_ORACLE) -> _Launch | None:
        """Mark the entry started and follow the start reserved for it, under the lock.

        In a batch its parts are noted first, so a start whose part is taken changes
        nothing (:class:`_Busy`). Should the entry then not be marked, the next tick, which
        does not follow it, lets the parts go. A continuation is the task its session runs
        already, with its parts and what others sent it (ADR-046 D7).
        """
        shared = self._shared(key) if not candidate.resumes else None
        parts = None
        if shared is not None and candidate.entry is not None:
            try:
                parts = shared.start(candidate.entry, candidate.place)
            except InvariantError as exc:
                raise _Busy(str(exc)) from exc
        try:
            entry = self.hands.begin(key, candidate.entry, candidate.ref)
        except InvariantError as exc:
            self.log(f"oracle watch: the chain cannot start {candidate.ref} in {name}: {exc}")
            return None
        ledger["next"] = int(ledger.get("next") or 1) + 1
        reservation = {
            "id": f"C{ledger['next'] - 1}", "state": LAUNCHING, "source": candidate.source,
            "ref": candidate.ref, "entry": entry, "mode": mode, "name": None, "pid": None,
            "by_pid": os.getpid(), "at": _iso(now), "at_epoch": now, "appeared_epoch": None,
            "session": None, "gone_since_epoch": None, "seen_alive_epoch": None,
            "triage_of": candidate.triage_of, "retry_of": candidate.retry_of,
            "reproduce": candidate.reproduce, "residue": candidate.residue, "by": by,
            **({"parts": parts} if shared is not None else {}),
            **({"looks": True} if candidate.looks else {}),
        }
        state["current"].append(reservation)
        state["starts"].append({"id": reservation["id"], "ref": candidate.ref, "entry": entry,
                                "at": _iso(now), "day": local_day(now), "mode": mode,
                                "session": None, "by": by, "outcome": None,
                                "reproduce": candidate.reproduce, "residue": candidate.residue})
        del state["starts"][:-STARTS_KEPT]
        resolved = replace(candidate, entry=entry)
        return _Launch(key, name, root, resolved, settings, mode, reservation)

    def _launch(self, launch: _Launch, now: float, actions: list[dict[str, Any]]) -> dict | None:
        """Open the window outside the lock, then record what happened under it."""
        candidate = launch.candidate
        error: str | None = None
        opened: dict[str, Any] | None = None
        try:
            opened = self.hands.start(launch.key, chain.label_for(candidate),
                                      chain.render_prompt(launch.settings, candidate),
                                      candidate.entry)
        except Exception as exc:  # noqa: BLE001 - any launch failure is triaged
            error = str(exc) or type(exc).__name__
        with self.store.lock(LEDGER_FILE):
            ledger = _read(self.store)
            state = _project(ledger, launch.key)
            current = _start_with(state, "id", launch.reservation["id"])
            if current is None:
                current = dict(launch.reservation)
                state["current"].append(current)
            if opened is None:
                self._not_up(launch.name, launch.key, ledger, state, current, LAUNCH_FAILED,
                             now, actions, detail=error)
            else:
                current.update(state=RUNNING, name=opened.get("name"), pid=opened.get("pid"),
                               appeared_epoch=now)
                what = f"{candidate.entry} {candidate.ref}"
                verb = "to reproduce" if candidate.reproduce else "for"
                detail = f"started {opened.get('name')} {verb} {what}" + (
                    f": {launch.why}" if launch.why else "")
                actions.append(self._action(launch.name, "started", detail))
                self._notice(ledger, launch.name, "started", detail, sound=None)
            self.store.write(LEDGER_FILE, ledger)
        return opened

    def start_now(self, key: str, name: str, root: str, candidate: Candidate,
                  settings: ChainSettings, now: float) -> tuple[list[dict], dict | None]:
        """A user's start (``oracle chain start``): recorded as chained, by the
        user, never held (ADR-038 ruling 1).

        Refused (an :class:`InvariantError` that exits 2) while the project
        has a live chained window: a chained start the ledger follows, or a
        waiting window, which is told of queued work and hands over itself;
        and when its entry cannot be marked started. Returns the actions and
        what opened: ``None`` when the launch failed, which is then marked
        failed as any failure is.
        """
        actions: list[dict[str, Any]] = []
        self._roots[key] = root
        with self.store.lock(LEDGER_FILE):
            ledger = _read(self.store)
            state = _project(ledger, key)
            if state.get("batch"):
                candidate = self.beside.by_hand(state, key, name, root, candidate, now)
            elif state["current"]:
                raise _Busy(second_start(name, state["current"]))
            waiting = _waiting_window(state) if not state.get("batch") else None
            if waiting is not None:
                raise _Busy(
                    f"{name} has a window waiting for work, {waiting.get('name')}; the chain "
                    f"goes on from it: run `invariant session next` there, or the oracle tells "
                    f"it once an entry is runnable. `invariant oracle start-session {name}` "
                    f"opens another window by hand"
                )
            launch = self._reserve(ledger, state, key, name, root, candidate, settings,
                                   "accepted", now, actions, by=BY_USER)
            _forget_tries(state)
            if state.get("batch"):
                self.beside.taken(state)
            self.store.write(LEDGER_FILE, ledger)
        if launch is None:
            raise _Busy(f"{candidate.ref} could not be marked started in {name}'s queue")
        opened = self._launch(launch, now, actions)
        self._deliver()
        return actions, opened

    @property
    def beside(self) -> batchstep.BatchStep:
        """The batch of a project whose tasks run side by side (ADR-046 D7), handed what it
        needs of this step."""
        return batchstep.BatchStep(batchstep.Around(
            store=self.store, ledger_file=LEDGER_FILE, read=lambda: _read(self.store),
            project=_project, inputs=self._read, settled=self._settled, settle=self._settle_own,
            reserve=self._reserve, launch=self._launch, look=self._look, mirror=self._mirror,
            strand=self._strand_queue, say=self._say,
            counts=lambda ledger, state, now: (started_today(state, now), _machine_live(ledger)),
            set_aside=_set_aside_since,
            usage=lambda: self._hold.reason if self._hold else None,
            limit_named=self._limit_named, files=self._batch_files,
            measure=self.hands.room or Reading, machine_cap=lambda: self._machine_cap(), log=self.log))

    def _batch_files(self, key: str) -> Any:
        """What the running tasks of a batch share, begun where there is no record of it."""
        found = self._shared(key)
        if found is None and self.hands.share is not None:
            self.hands.share(key)
            found = self._shared(key)
        return found

    def begin_files(self, key: str) -> Any:
        """The record of a batch that is switched on: what one before it left is closed."""
        left = self._shared(key)
        if left is not None:
            left.close()
        return self._batch_files(key)

    def _close_left_over(self, key: str) -> None:
        """End a record of shared files no batch on the ledger has, once no task in it runs:
        somebody deleted the ledger, which means one task at a time (ADR-046 D4)."""
        left = self._shared(key)
        try:
            shared = left.look() if left is not None else None
            if shared is not None and not shared.tasks:
                left.close()
        except (InvariantError, OSError, ValueError) as exc:
            self.log(f"oracle watch: the shared files of {key} cannot be read or closed: {exc}")

    def _strand_queue(self, name, key, state, inputs, now: float, actions, ledger) -> bool:
        """Have each entry whose wait can never finish failed; whether there was one."""
        found = chain.stranded(inputs.queue, inputs.items)
        if found:
            self._strand(name, key, state, chain.Verdict(chain.IDLE, stranded=found), now, actions,
                         ledger)
        return bool(found)

    def _say(self, ledger, name: str, action: str, text: str, sound: str | None,
             actions: list[dict[str, Any]]) -> None:
        actions.append(self._action(name, action, text))
        self._notice(ledger, name, action, text, sound=sound)

    def current(self, key: str) -> list[dict[str, Any]]:
        """The chained starts the ledger follows in ``key``, read without a lock."""
        try:
            return _project(_read(self.store), key)["current"]
        except LedgerError:
            return []

    # -- a finished session's hand-over (ADR-038 increment 1) ---------------

    def settled_inputs(self, key: str, name: str, root: str, session: str,
                       now: float) -> Any:
        """What ``session``'s hand-over chooses over (ADR-038 D15): the inputs
        ``reader`` reads, the queue as it will be once ``session``'s own start is
        settled.

        That start, when the ledger follows it, is followed to its end by the
        rules :meth:`session_start` applies in the claim, on the ledger and the
        queue just read, in memory: nothing is written, no lock is taken and no
        notice is owed. A live session settles nothing, nor does a ledger that
        cannot be read, which :func:`limits` reads as a pause.

        The ledger is read before the queue. A start is settled on the queue
        before it leaves the ledger, so an entry no longer ``started`` was
        settled between the two reads, and is not settled again.
        """
        try:
            return self._settled(key, name, root, session, now)[2]
        except LedgerError:
            return self.reader(root)

    def _settled(self, key: str, name: str, root: str, session: str,
                 now: float) -> tuple[dict[str, Any], dict[str, Any], Any]:
        """The ledger, the project's part of it and its inputs, with ``session``'s own start
        followed to its end on them in memory (:meth:`settled_inputs`)."""
        ledger = _read(self.store)
        inputs = self.reader(root)
        state = _project(ledger, key)
        own = _start_with(state, "session", session)
        if own is not None and any(e.id == own.get("entry") and e.state == STARTED
                                   for e in inputs.queue.entries):
            settling = replace(self, hands=_in_memory(self.hands, inputs.queue), notifier=None,
                               ended=None)
            settling._session_ended(name, key, ledger, state, own, root, now, [])
        return ledger, state, inputs

    def _settle_own(self, key, name, root, ledger, state, session: str, now: float,
                    actions) -> None:
        """Follow finished ``session``'s own start, if the ledger has one, to its end."""
        self._roots[key], self._names[key] = root, name
        own = _start_with(state, "session", session)
        if own is not None:
            self._session_ended(name, key, ledger, state, own, root, now, actions)

    def session_start(self, key: str, name: str, root: str, candidate: Candidate,
                      settings: ChainSettings, session: str, now: float) -> dict[str, Any]:
        """Claim a start for ``session``'s successor (ADR-038 D1, D4).

        Under the lock: the ``current`` start whose session is ``session`` is
        followed to its end first, by the tick's own rules (done, partial,
        failed, yielded), unless ``candidate`` continues it. Another start
        still in the project refuses the claim (an :class:`InvariantError`
        that exits 2), writing nothing. The successor is then reserved as the
        step reserves one, its entry marked ``started`` through the hands,
        with ``by: session``. A continuation (``candidate.resumes``) of the
        start this ledger follows keeps that start and only adds a ``starts``
        row; with none followed, it is reserved like any other. Returns the
        claim: ``{"id", "entry", "reserved"}``.
        """
        _limits, held = own_settings(self.user_limits, self.unallowed)
        if held is None and candidate.resumes is None:
            held = space_hold(self.space())
        if held is not None:
            raise _Busy(held.reason)
        actions: list[dict[str, Any]] = []
        self._roots[key] = root
        self._names[key] = name
        with self.store.lock(LEDGER_FILE):
            ledger = _read(self.store)
            state = _project(ledger, key)
            own = _start_with(state, "session", session)
            if own is not None and candidate.resumes == session:
                claim = self._continued(key, ledger, state, candidate, now)
                self.store.write(LEDGER_FILE, ledger)
                return claim
            if own is not None:
                self._session_ended(name, key, ledger, state, own, root, now, actions)
            choice = None
            if state.get("batch") and not candidate.resumes:
                choice = self.beside.claimed(ledger, state, key, name, root, candidate, now,
                                             actions)
            if state["current"] and choice is None:
                raise _Busy(f"{name} already has {_has_starts(state['current'], _work)}; "
                            f"nothing was handed over")
            launch = self._reserve(ledger, state, key, name, root, candidate, settings,
                                   SESSION_MODE, now, actions, by=BY_SESSION)
            if launch is None:
                raise _Busy(f"{candidate.ref} could not be marked started in {name}'s queue")
            if candidate.resumes:
                launch.reservation["session"] = candidate.resumes
            if choice is not None:
                self.beside.taken(state, choice)
            self.store.write(LEDGER_FILE, ledger)
        self._deliver()
        reservation = launch.reservation
        return {"id": reservation["id"], "entry": reservation["entry"], "reserved": True}

    def _continued(self, key: str, ledger, state, candidate: Candidate,
                   now: float) -> dict[str, Any]:
        """A continuation of the start this ledger follows: its entry started, a
        ``starts`` row, the followed start kept."""
        entry = self.hands.begin(key, candidate.entry, candidate.ref)
        ledger["next"] = int(ledger.get("next") or 1) + 1
        start_id = f"C{ledger['next'] - 1}"
        state["starts"].append({"id": start_id, "ref": candidate.ref, "entry": entry,
                                "at": _iso(now), "day": local_day(now),
                                "mode": SESSION_MODE, "session": candidate.resumes,
                                "by": BY_SESSION, "outcome": None})
        del state["starts"][:-STARTS_KEPT]
        return {"id": start_id, "entry": entry, "reserved": False}

    def session_launched(self, key: str, claim: dict[str, Any], opened: dict | None,
                         now: float, error: str | None = None) -> None:
        """Record a hand-over's launch: the window that opened, or why none did.

        A reserved start goes ``running`` with the window's name and pid, its
        timers reset for the relaunch's new window, with one notice; a launch
        that raised keeps it ``launching`` with the reason, renewed so the
        tick does not take it for an interrupted one. A continuation's row
        names the window.
        """
        with self.store.lock(LEDGER_FILE):
            ledger = _read(self.store)
            state = _project(ledger, key)
            current = _claimed(state, claim)
            if current is not None:
                if opened is None:
                    current.update(launch_error=error, at=_iso(now), at_epoch=now,
                                   by_pid=os.getpid())
                else:
                    current.update(state=RUNNING, name=opened.get("name"),
                                   pid=opened.get("pid"), appeared_epoch=now,
                                   seen_alive_epoch=None, gone_since_epoch=None)
            for start in state["starts"]:
                if isinstance(start, dict) and start.get("id") == claim.get("id") and opened:
                    start["name"] = opened.get("name")
            if opened is not None:
                detail = (f"started {opened.get('name')} for {claim.get('entry')}, "
                          f"handed over by its finished session")
                self._notice(ledger, self._name_of(key), "started", detail, sound=None)
            self.store.write(LEDGER_FILE, ledger)
        self._deliver()

    def session_bound(self, key: str, claim: dict[str, Any], session: str) -> None:
        """A hand-over's successor is bound: the reserved start names its session."""
        with self.store.lock(LEDGER_FILE):
            ledger = _read(self.store)
            state = _project(ledger, key)
            current = _claimed(state, claim)
            if current is not None:
                current["session"] = session
                _came_up(state, current)
            for start in state["starts"]:
                if isinstance(start, dict) and start.get("id") == claim.get("id"):
                    start["session"] = session
            self.store.write(LEDGER_FILE, ledger)

    def session_failed(self, key: str, claim: dict[str, Any], reason: str, now: float,
                       detail: str | None = None) -> None:
        """A hand-over's second failure (ADR-038 D3): the entry failed, one notice.

        A reserved start fails as the step fails one (:meth:`_fail`); a
        continuation's row is marked failed and its entry failed through the
        hands, the start it continues left as it is. Nothing is queued and
        nothing pauses.
        """
        actions: list[dict[str, Any]] = []
        name = self._name_of(key)
        with self.store.lock(LEDGER_FILE):
            ledger = _read(self.store)
            state = _project(ledger, key)
            current = _claimed(state, claim)
            if current is not None:
                self._record_start(key, state, current, now, detail=detail)
                self._fail(name, key, ledger, state, current, reason, now, actions,
                           detail=detail)
            else:
                self._continuation_failed(name, key, ledger, state, claim, reason, now,
                                          actions, detail)
            self.store.write(LEDGER_FILE, ledger)
        self._deliver()

    def _continuation_failed(self, name, key, ledger, state, claim, reason: str, now: float,
                             actions, detail: str | None) -> None:
        """A continuation that never bound: its row and entry failed, one notice."""
        entry = claim.get("entry")
        for start in state["starts"]:
            if isinstance(start, dict) and start.get("id") == claim.get("id"):
                start["outcome"] = "failed"
                if detail:
                    start["detail"] = detail
                self._tell_end(key, start, start, "failed", now)
        if entry is not None:
            try:
                self.hands.fail(key, entry, reason)
            except InvariantError as exc:
                self.log(f"oracle watch: the chain could not mark {entry} failed: {exc}")
        text = f"{entry} failed: {reason}" + (f" ({detail})" if detail else "")
        actions.append(self._action(name, "failed", text))
        self._notice(ledger, name, "failed", text, sound=_SOUND)

    def _name_of(self, key: str) -> str:
        """The project's name for a notice, as the hand-over named it."""
        return self._names.get(key) or Path(str(self._roots.get(key) or key)).name

    # -- following -------------------------------------------------------

    def _follow(self, project, ledger, state, current, now: float, actions) -> None:
        """Follow ``current``: bind it, follow its session to its end, retrieve
        its lost window, or let go a start no launcher owns (ADR-038 D7)."""
        name = (project.get("project") or {}).get("name") or "?"
        key = (project.get("project") or {}).get("key")
        root = (project.get("project") or {}).get("root")
        if current.get("state") == LAUNCHING:
            at = current.get("at_epoch")
            age = now - at if isinstance(at, (int, float)) else STALE_RESERVATION_SECONDS
            mine = current.get("by_pid") == os.getpid()
            if age >= STALE_RESERVATION_SECONDS or (
                    not mine and not self.pid_alive(current.get("by_pid"))):
                self._not_up(name, key, ledger, state, current, INTERRUPTED, now, actions)
            return
        rows = project.get("rows") or []
        bound = self._bound(rows, current)
        if bound is None and not current.get("session") and state.get("batch"):
            bound = self._was_bound(root, rows, current)
        if bound is not None and bound != current.get("session"):
            current["session"] = bound
            self._mark(key, current.get("entry"), "started", session=bound)
            actions.append(self._action(
                name, "bound", f"{current.get('entry')} {current.get('ref')} is session {bound}"))
        session = current.get("session")
        if session:
            _came_up(state, current)
            row = next((r for r in rows if r.get("kind") == ROW_SESSION
                        and r.get("session_id") == session), None)
            if row is None:
                self._session_ended(name, key, ledger, state, current, root, now, actions)
                return
            self._window(project, ledger, state, current, row, now, actions)
            return
        hosts = self._hosts_of(rows, current)
        if current.get("seen_alive_epoch") is None and any(
                h.get("alive") is True for h in hosts):
            current["seen_alive_epoch"] = now
        policy = policy_of(current)
        if policy.waits_for_launcher and self.pid_alive(current.get("by_pid")):
            # the hand-over that launched it waits for the bind (ADR-038 D2)
            current["gone_since_epoch"] = None
            return
        appeared = current.get("appeared_epoch")
        if (current.get("seen_alive_epoch") is None and isinstance(appeared, (int, float))
                and now - appeared >= UNBOUND_SECONDS):
            self._not_up(name, key, ledger, state, current, NEVER_BOUND, now, actions)
            return
        window = job_window(project, None, current)
        if window == WINDOW_UNKNOWN and not hosts and current.get("seen_alive_epoch") \
                and current.get("pid") and not self.pid_alive(current["pid"]):
            # a window that ended cleanly before it bound leaves no row (D17)
            window = WINDOW_GONE
        away = self._away(current, window, now)
        if window == WINDOW_GONE and away >= GONE_SECONDS:
            self._not_up(name, key, ledger, state, current, NEVER_BOUND, now, actions)
        elif (policy.bind_waits is not None and window == WINDOW_OPEN
                and isinstance(appeared, (int, float))
                and now - appeared >= policy.bind_waits * self._chain_settings(root).bind_wait):
            self._not_up(name, key, ledger, state, current, UNBOUND, now, actions)
        elif window == WINDOW_UNKNOWN and away >= SAID_SECONDS:
            self._lost(name, ledger, current, chain.LOST_UNSTARTED, None, None, actions)

    def _let_go(self, name, key, ledger, state, current, why: str, actions, now: float,
                then: str = "") -> None:
        """A start no launcher owns any more (ADR-038 D7): its entry queued again
        at its place, the start recorded ``let_go``, one notice. No failure."""
        entry = current.get("entry")
        if entry is not None:
            if self.hands.requeue is not None:
                try:
                    self.hands.requeue(key, entry, None)
                except InvariantError as exc:
                    self.log(f"oracle watch: the chain could not requeue {entry}: {exc}")
            else:
                self._mark(key, entry, "queued")
        self._record_start(key, state, current, now, outcome=OUTCOME_LET_GO, detail=why)
        _drop(state, current)
        _release(state, current)
        text = (f"{entry} {current.get('ref')} was let go ({why}): back on the queue at its "
                f"place; nothing is marked failed{then}")
        actions.append(self._action(name, "let go", text))
        self._notice(ledger, name, "let go", text, sound=None)

    def _session_ended(self, name, key, ledger, state, current, root, now: float,
                       actions) -> bool:
        """Follow ``current``'s session to its end, by its record: ``False`` while
        it is live. Done, partial, a work-free abandon's yield, or a failure."""
        session = current.get("session")
        end = self.session_end(root, session)
        if end == chain.END_LIVE:
            return False
        if end == chain.END_PARTIAL and current.get("reproduce"):
            # D51: a reproduce-first start is routed by its item
            end = chain.END_DONE
        if end == chain.END_PARTIAL:
            self._partial(name, key, ledger, state, current, actions, root, now)
        elif end == chain.END_DONE:
            self._done(name, key, state, current, actions, root, ledger, now)
        elif end == chain.END_ABANDONED and self._set_aside(root, session):
            self._yield(name, key, ledger, state, current, None, YIELDED, actions, now)
        else:
            self._record_start(key, state, current, now, detail=ENDED[end])
            self._fail(name, key, ledger, state, current, ENDED[end], now, actions)
        return True

    @staticmethod
    def _hosts_of(rows, current) -> list[dict[str, Any]]:
        found = []
        for row in rows:
            if row.get("kind") not in (ROW_SESSION, ROW_HOST):
                continue
            for host in row.get("hosts") or []:
                if is_started(host, current):
                    found.append(host)
        return found

    @staticmethod
    def _bound(rows, current) -> str | None:
        for row in rows:
            if row.get("kind") != ROW_SESSION:
                continue
            if any(is_started(h, current) for h in row.get("hosts") or []):
                return row.get("session_id")
        return None

    def _was_bound(self, root: str, rows, current) -> str | None:
        """The session ``current``'s window had, where it was over before a tick saw it: a look
        that was put back at once, or the watcher was down (ADR-046 I8)."""
        hosts = [h["host_session_id"] for h in self._hosts_of(rows, current)
                 if h.get("host_session_id")]
        try:
            return next(filter(None, (self.session_of(root, host) for host in hosts)), None)
        except (InvariantError, OSError, ValueError) as exc:
            self.log(f"oracle watch: the chain cannot read whose window that is: {exc}")
            return None

    # -- the job's window (ADR-038 D10, D17 to D19, D22) ---------------------

    @staticmethod
    def _away(current, window: str, now: float) -> float:
        """How long ``current``'s window has been as ``window`` says; 0 while it is
        open, which clears what was lost. The clock restarts with the answer, so
        a window is gone only once it was *known* gone that long."""
        if window == WINDOW_OPEN:
            current.update(gone_since_epoch=None, window=window)
            current.pop("lost", None)
            return 0.0
        since = current.get("gone_since_epoch")
        if not isinstance(since, (int, float)) or current.get("window") not in (None, window):
            since = now
        current.update(gone_since_epoch=since, window=window, open_since_epoch=None)
        return now - since

    def _window(self, project, ledger, state, current, row, now: float, actions) -> None:
        """Keep a bound job in a window: reserve its reopen when a try is due, or
        record and say why it has none. Nothing is ended, failed or paused."""
        entry = project.get("project") or {}
        name, key, root = entry.get("name") or "?", entry.get("key"), entry.get("root")
        window = job_window(project, current.get("session"), current)
        away = self._away(current, window, now)
        tries = current.setdefault("reopens", [])
        if window == WINDOW_OPEN:
            since = current.get("open_since_epoch")
            if not isinstance(since, (int, float)):
                current["open_since_epoch"] = now
            elif now - since >= REOPEN_LASTED_SECONDS:
                tries.clear()
            return
        reopen = current.get("resume") if isinstance(current.get("resume"), dict) else {}
        if reopen.get("state") == OPENING and now - float(
                reopen.get("at_epoch") or 0) < STALE_RESERVATION_SECONDS:
            return
        host = (_current_host(row) or {}).get("host_session_id")
        why, due = self._why_lost(state, current, window, host, away, now)
        if why is None:
            return
        if why != chain.LOST_AGAIN or now < due:
            self._lost(name, ledger, current, why, due, row, actions)
            return
        tries.append({"at_epoch": now, "host": host, "opened": None})
        current["resume"] = {"host": host, "state": OPENING, "at_epoch": now, "detail": None}
        worktree = row.get("worktree")
        self._reopens.append(_Reopen(
            key, name, dict(current), str(worktree if worktree and not row.get("stranded")
                                          else root), host,
            chain.label_for(Candidate("queue", current.get("ref") or "chain",
                                      current.get("entry"))),
            chain.crash_line(row.get("name") or current.get("session")),
            f"{current.get('entry')} {current.get('ref')}", current.get("entry")))

    def _why_lost(self, state, current, window: str, host: str | None, away: float,
                  now: float) -> tuple[str | None, float | None]:
        """Why the job has no window, and when the next try is due: ``again``
        with a time, or a reason nothing will reopen it with ``None``. No
        reason yet while it has not stood long enough."""
        if window != WINDOW_GONE:
            why = chain.LOST_BESIDE if window == WINDOW_BESIDE else chain.LOST_UNKNOWN
            return (why if away >= SAID_SECONDS else None), None
        if away < GONE_SECONDS:
            return None, None
        tried = len(current["reopens"])
        never = next((why for why, holds in (
            (chain.LOST_SUCCEEDED, self._succeeded(state, current)),
            (chain.LOST_NO_CONVERSATION, not host),
            (chain.LOST_NO_HAND, self.hands.resume is None),
            (chain.LOST_SPENT, tried >= len(REOPEN_DELAYS)),
            (chain.LOST_PAUSED, state["paused"]),
        ) if holds), None)
        if never is not None:
            return never, None
        return chain.LOST_AGAIN, now - away + REOPEN_DELAYS[tried]

    def _lost(self, name, ledger, current, why: str, due: float | None, row, actions) -> None:
        """Record why the job has no window and what comes next; each reason is
        said once per loss, but the user's own pause."""
        lost = current.setdefault("lost", {"said": []})
        lost.update(why=why, next_epoch=due, since_epoch=current.get("gone_since_epoch"),
                    project=name, label=(row or {}).get("name") or current.get("session"))
        if why == chain.LOST_PAUSED or why in lost["said"]:
            return
        lost["said"].append(why)
        action = "not reopened" if current.get("window") == WINDOW_GONE else "stuck"
        text = chain.lost_line(current)
        actions.append(self._action(name, action, text))
        self._notice(ledger, name, action, text, sound=None if due is not None else _SOUND,
                     session=current.get("session"))

    @staticmethod
    def _succeeded(state, current) -> bool:
        """Whether ``current``'s own entry was started again after it and runs in
        another session (ADR-046 D8); a start of another entry replaces nothing."""
        starts = [s for s in state["starts"] if isinstance(s, dict)]
        ids = [s.get("id") for s in starts]
        if current.get("id") not in ids:
            return False
        return any(s.get("entry") == current.get("entry")
                   and s.get("session") not in (None, current.get("session"))
                   for s in starts[ids.index(current.get("id")) + 1:])

    def _still_gone(self, reopen: _Reopen) -> bool:
        """The last look before a window opens (ADR-038 D18): the project scanned
        afresh. A look that cannot be made raises, and is a try that failed."""
        project = self._look(reopen.key, None)
        return project is None or job_window(
            project, reopen.start.get("session"), reopen.start) == WINDOW_GONE

    def _look(self, key: str, seen: dict[str, Any] | None) -> dict[str, Any] | None:
        """The project scanned afresh before a window opens; what the tick saw,
        ``seen``, with hands that cannot look. One that cannot be read raises."""
        if self.hands.look is None:
            return seen
        project = self.hands.look(key)
        if project is None:
            raise InvariantError("the project could not be read before opening it")
        return project

    def _send_reopen(self, reopen: _Reopen, now: float, actions) -> None:
        """Open the reserved window outside the lock, then record what happened;
        a window that is back by then withdraws the try."""
        opened, error, gone = None, None, True
        try:
            gone = self._still_gone(reopen)
            if gone:
                opened = self.hands.resume(reopen.key, reopen.cwd, reopen.host, reopen.label,
                                           reopen.line, reopen.entry)
        except Exception as exc:  # noqa: BLE001 - a reopen that fails is said
            error = str(exc) or type(exc).__name__
        with self.store.lock(LEDGER_FILE):
            ledger = _read(self.store)
            state = _project(ledger, reopen.key)
            current = _start_with(state, "id", reopen.start.get("id"))
            if current is None:
                return
            tries = current.get("reopens") or []
            if not gone:
                del tries[-1:]
                current.update(resume=None, gone_since_epoch=None)
                current.pop("lost", None)
            elif opened:
                tries[-1:] = [{**(tries[-1] if tries else {}), "opened": True}]
                current.update(name=opened.get("name"), pid=opened.get("pid"),
                               appeared_epoch=now, gone_since_epoch=None, window=None)
                current["resume"].update(state=OPENED)
                current.pop("lost", None)
                text = (f"the window of {reopen.what} was gone; reopened {opened.get('name')} "
                        f"on its own conversation")
                actions.append(self._action(reopen.name, "reopened", text))
                self._notice(ledger, reopen.name, "reopened", text, sound=None)
            else:
                tries[-1:] = [{**(tries[-1] if tries else {}), "opened": False}]
                current["resume"].update(state="failed", detail=error)
                self._opening_failed(reopen, ledger, current, error, now, actions)
            self.store.write(LEDGER_FILE, ledger)

    def _opening_failed(self, reopen: _Reopen, ledger, current, error: str | None,
                        now: float, actions) -> None:
        """A try whose window did not open: the next one counts from now, and the
        launcher's words are said here, so the loss is not said again for it."""
        current["gone_since_epoch"] = now
        lost = current.setdefault("lost", {"said": [], "since_epoch": now})
        lost.update(why=chain.LOST_AGAIN, next_epoch=None, project=reopen.name,
                    label=current.get("session"))
        tries = len(current["reopens"])
        text = f"the window of {reopen.what} is gone and could not be reopened ({error})"
        if tries < len(REOPEN_DELAYS):
            lost["next_epoch"] = now + REOPEN_DELAYS[tries]
            lost["said"].append(chain.LOST_AGAIN)
            text += f"; it is tried again in {REOPEN_DELAYS[tries] // 60} minutes"
        else:
            # nothing reopens it by itself any more, from this moment on (BUG_209)
            lost["why"] = chain.LOST_SPENT
        actions.append(self._action(reopen.name, "not reopened", text))
        self._notice(ledger, reopen.name, "not reopened", text, sound=_SOUND,
                     session=current.get("session"))

    # -- the health check (ADR-038 D9) --------------------------------------

    def _health(self, project, ledger, state, now: float, actions) -> None:
        """Check each live session once ``health_after`` has passed since its
        window started or its last check: reserve the line, read the answer,
        notify the user on a stuck or missing one. Nothing is closed. A session
        that waits on the user is not asked, and its hours begin anew."""
        entry = project.get("project") or {}
        name, key, root = entry.get("name") or "?", entry.get("key"), entry.get("root")
        records = state["health"]
        live: set[str] = set()
        settings: ChainSettings | None = None
        for row in project.get("rows") or []:
            sid = row.get("session_id")
            host = _current_host(row) if row.get("kind") == ROW_SESSION else None
            if not sid or not host or host.get("alive") is not True:
                continue
            live.add(sid)
            hid = host.get("host_session_id") or ""
            record = records.get(sid)
            if not isinstance(record, dict) or record.get("host") != hid:
                started = host.get("started")
                record = records[sid] = {
                    "host": hid, "asked_epoch": None, "code": None, "checks": [],
                    "since_epoch": float(started) if isinstance(started, (int, float))
                    else now}
            if settings is None:
                settings = self._chain_settings(root)
            label = row.get("name") or sid
            if _waits(row):
                # It waits on a question it filed (ADR-045 I8) or shows a dialog
                # (DEC_ADR_038_B198): its silence is no news, and its hours begin
                # again with the answer.
                record.update(since_epoch=now, asked_epoch=None, code=None)
                continue
            if record.get("asked_epoch") is not None:
                self._health_answer(name, ledger, record, row, label, settings, now, actions)
                continue
            if reported_stuck(row.get("report")):
                record["since_epoch"] = now     # it said so, and nothing newer
                continue
            if now - float(record.get("since_epoch") or now) < settings.health_after:
                continue
            stop = host.get("turn_end") or {}
            resets = stop.get("resets_at")
            if (stop.get("limit") and isinstance(resets, (int, float))
                    and now < resets + RESET_MARGIN_SECONDS):
                continue
            tty = host.get("tty")
            if not tty or self.hands.nudge is None:
                self._health_said(name, ledger, record, row, label, "not_typed", now, actions,
                                  "the oracle could not ask it: its Terminal tab was not found")
                continue
            record.update(asked_epoch=now, code="sending")
            self._lines.append(_Line(_HEALTH, key, name, tty, sid, chain.HEALTH_LINE, now,
                                     label, row=row))
        for sid in [s for s in records if s not in live]:
            del records[sid]

    def _health_answer(self, name, ledger, record, row, label, settings, now: float,
                       actions) -> None:
        """Read the session's answer to the ask, or notice none came in time."""
        asked = float(record["asked_epoch"])
        report = row.get("report") or {}
        at = report.get("at")
        if isinstance(at, (int, float)) and at > asked:
            outcome, note = report.get("outcome"), report.get("note")
            if reported_stuck(report):
                said = f"it says it is {outcome}" + (f": {note}" if note else "")
                self._health_said(name, ledger, record, row, label, outcome, now, actions,
                                  said, note)
                return
            self._close_check(record, outcome or "none", note, now)
            actions.append(self._action(name, "health answer", f"{label} answered {outcome}"
                                        + (f": {note}" if note else "")))
            return
        if record.get("code") == "sending":
            return
        if now - asked >= settings.health_reply:
            self._health_said(name, ledger, record, row, label, "none", now, actions,
                              f"it did not answer within {settings.health_reply / 60:g} minutes")

    def _health_said(self, name, ledger, record, row, label, answer, now: float, actions,
                     why: str, note: str | None = None) -> None:
        """Close the check and notify the user with the answer and the last activity."""
        self._close_check(record, answer, note, now)
        last = row.get("last_activity")
        seen = (f"; its last activity was {_iso(last)}" if isinstance(last, (int, float))
                else "; its last activity is not known")
        text = f"health check of {label}: {why}{seen}. The chain waits; nothing was closed"
        actions.append(self._action(name, "health", text))
        self._notice(ledger, name, "health", text, sound=_SOUND, session=row.get("session_id"))

    @staticmethod
    def _close_check(record, answer: str, note: str | None, now: float) -> None:
        record.setdefault("checks", []).append({"at": _iso(now), "answer": answer,
                                                "note": note})
        del record["checks"][:-CHECKS_KEPT]
        record.update(since_epoch=now, asked_epoch=None, code=None)

    def _chain_settings(self, root) -> ChainSettings:
        """The project's chain settings, the defaults when they cannot be read."""
        try:
            return self.settings(root)
        except (InvariantError, OSError, ValueError) as exc:
            self.log(f"oracle watch: the chain cannot read {root}'s settings: {exc}")
            return ChainSettings()

    # -- the waiting window (ADR-038 D8) --------------------------------------

    def _tell_waiting(self, name, key, state, candidate: Candidate, now: float,
                      actions) -> None:
        """Reserve the line telling the waiting window of ``candidate``, once."""
        window = _waiting_window(state)
        if window is None or not window.get("tty") or self.hands.nudge is None:
            return
        token = candidate.entry or candidate.ref
        told = window.setdefault("told", [])
        if any(isinstance(t, dict) and t.get("entry") == token for t in told):
            return
        told.append({"entry": token, "at": _iso(now), "code": "sending"})
        del told[:-CHECKS_KEPT]
        what = f"{candidate.entry} {candidate.ref}" if candidate.entry else candidate.ref
        self._lines.append(_Line(_WAITING, key, name, window["tty"], window.get("session"),
                                 chain.waiting_line(candidate), token, what))

    # -- what running tasks share (ADR-046 D13, D14) ---------------------------

    def _shared(self, key: str) -> SharedFiles | None:
        """The project's shared files; ``None`` with no batch on, or when they cannot be
        read, which the landing refuses on."""
        if self.hands.sharing is None:
            return None
        try:
            return self.hands.sharing(key)
        except (InvariantError, OSError, ValueError) as exc:
            self.log(f"oracle watch: the shared files of {key} cannot be read: {exc}")
            return None

    def _share(self, project, state) -> None:
        """Say which starts are followed, keep the parts each has now, and reserve one line
        for each quiet window that is to hear of a change (D14)."""
        entry = project.get("project") or {}
        name, key = entry.get("name") or "?", entry["key"]
        shared = self._shared(key)
        if shared is None:
            return
        try:
            parts = shared.follow({str(s["entry"]): s.get("session") for s in state["current"]
                                   if s.get("entry") is not None})
            for start in state["current"]:
                if start.get("entry") in parts:
                    start["parts"] = parts[start["entry"]]
            for row in project.get("rows") or []:
                tty = _quiet_tty(row) if self.hands.nudge is not None else None
                line = shared.line_for(row["session_id"]) if tty else None
                if line is not None:
                    self._lines.append(_Line(_SHARED, key, name, tty, row["session_id"],
                                             line.text, line.about, line.about,
                                             window=row.get("name") or row["session_id"]))
        except InvariantError as exc:
            self.log(f"oracle watch: the shared files of {name} cannot be written: {exc}")

    # -- typing a line ----------------------------------------------------------

    def _type(self, line: _Line) -> tuple[str, str]:
        if self.hands.nudge is None:
            return "failed", "this chain cannot type into a window"
        return self._held_back(line) or type_line(self.home, self.hands.nudge, line.tty,
                                                  line.text, self.pause)

    def _held_back(self, line: _Line) -> tuple[str, str] | None:
        """Why nothing may be typed, by a last look at the project (DEC_ADR_038_B198): the
        window waits on the user by now, or it cannot be found again, which counts as that.
        A second sign beside the screen the hand itself reads; none with hands that cannot
        look."""
        if self.hands.look is None:
            return None
        try:
            project = self.hands.look(line.key) or {}
        except Exception as exc:  # noqa: BLE001 - a look that fails is a doubt
            return _UNSEEN[0], f"{_UNSEEN[1]} ({exc})"
        rows = [row for row in project.get("rows") or []
                if (host := _current_host(row)) and host.get("tty") == line.tty
                and host.get("alive") is True]
        if not rows:
            return _UNSEEN
        return _WAITS if any(map(_waits, rows)) else None

    def _send_line(self, line: _Line, now: float, actions) -> None:
        """Type a reserved line outside the lock, then record what happened."""
        code, detail = self._type(line)
        failed = detail or code
        with self.store.lock(LEDGER_FILE):
            ledger = _read(self.store)
            state = _project(ledger, line.key)
            if self._TYPED[line.kind](self, line, ledger, state, code, failed, now, actions):
                self.store.write(LEDGER_FILE, ledger)

    def _health_typed(self, line: _Line, ledger, state, code: str, failed: str, now: float,
                      actions) -> bool:
        record = state["health"].get(line.session)
        if not isinstance(record, dict) or record.get("asked_epoch") != line.token:
            return False
        record["code"] = code
        if code == _WAITS[0]:
            record.update(since_epoch=now, asked_epoch=None, code=None)
        elif code == "typed":
            actions.append(self._action(line.name, "health check", f"asked {line.what} whether "
                                        f"it is still making progress"))
        else:
            self._health_said(line.name, ledger, record, line.row, line.what, "not_typed", now,
                              actions,
                              f"the oracle could not ask it: {failed}")
        return True

    def _waiting_typed(self, line: _Line, ledger, state, code: str, failed: str, now: float,
                       actions) -> bool:
        window = _waiting_window(state)
        told = [t for t in (window or {}).get("told") or []
                if isinstance(t, dict) and t.get("entry") == line.token]
        if not told:
            return False
        told[-1]["code"] = code
        if code == "typed":
            actions.append(self._action(
                line.name, "told", f"told {window.get('name')} the queue has {line.what}"))
        else:
            text = (f"could not tell the waiting window {window.get('name')} that the queue has "
                    f"{line.what} ({failed}); run invariant session next there")
            actions.append(self._action(line.name, "not told", text))
            self._notice(ledger, line.name, "not told", text, sound=_SOUND)
        return True

    def _shared_typed(self, line: _Line, ledger, state, code: str, failed: str, now: float,
                      actions) -> bool:
        """It is typed once, whatever became of it: the turn and the landing say it too."""
        if code == "typed":
            actions.append(self._action(
                line.name, "told", f"told {line.window} there is news about {line.what}"))
        else:
            actions.append(self._action(
                line.name, "not told", f"could not tell {line.window} that there is news about "
                                       f"{line.what} ({failed}); it hears of it at its next turn"))
        return False

    #: What is recorded once a line was typed or could not be, by what it was for; whether
    #: the ledger changed.
    _TYPED: ClassVar[dict[str, Callable[..., bool]]] = {
        _HEALTH: _health_typed, _WAITING: _waiting_typed, _SHARED: _shared_typed,
    }

    # -- yields and a user's done (ruling 23) ---------------------------------

    def _set_aside(self, root, session: str) -> bool:
        """Whether abandoned ``session`` did no work (D73); a record that cannot
        be read is not work-free, so the abandon stays ruling 9's failure."""
        try:
            return bool(root) and self.work_free(root, session)
        except (InvariantError, OSError, ValueError) as exc:
            self.log(f"oracle watch: the chain cannot read {session}'s record: {exc}")
            return False

    def _yield(self, name, key, ledger, state, current, to: int | None, why: str,
               actions, now: float) -> str:
        """Put a work-free start's entry back on the queue: no failure (D73).

        The same entry, ``queued`` at ``to`` or where it stands, through the
        hands' ``requeue`` (a mark to ``queued`` with hands built without
        it); the start recorded ``yielded``, its session released, one quiet
        notice. Nothing pauses, a triage's yield included. The words said.
        """
        entry = current.get("entry")
        if entry is not None:
            if self.hands.requeue is not None:
                try:
                    self.hands.requeue(key, entry, to)
                except InvariantError as exc:
                    self.log(f"oracle watch: the chain could not requeue {entry}: {exc}")
            else:
                self._mark(key, entry, "queued")
        self._record_start(key, state, current, now, outcome=OUTCOME_YIELDED, detail=why)
        _drop(state, current)
        _release(state, current)
        where = "at its place" if to is None else f"at position {to}"
        text = (f"{entry} {current.get('ref')} yielded ({why}): back on the queue {where}; "
                f"no triage, no retry spent")
        actions.append(self._action(name, OUTCOME_YIELDED, text))
        self._notice(ledger, name, OUTCOME_YIELDED, text, sound=None)
        return text

    def to_yield(self, key: str, name: str, entry: str | None = None) -> dict[str, Any]:
        """The followed start a yield is about: ``entry``'s, or the only one.

        Refused (exit 2) without a chained start, without an ``entry`` while
        several are followed, and for an ``entry`` none is of; the last two
        list them (ADR-046 D8).
        """
        state = {"current": self.current(key)}
        starts = state["current"]
        if not starts:
            raise _Busy(f"{name} has no chained start to yield")
        if entry is None and len(starts) == 1:
            return starts[0]
        found = _start_with(state, "entry", entry)
        if found is not None:
            return found
        listed = _has_starts(starts, _work)
        if entry is None:
            raise _Busy(f"{name} has {listed}: name the one to yield with --entry Q<n>; "
                        f"nothing was done")
        raise _Busy(f"{entry} is not a start the chain follows: {name} has {listed}; "
                    f"nothing was done")

    def yield_start(self, key: str, name: str, root: str, host: dict[str, Any] | None,
                    to: int | None, entry: str | None = None) -> list[dict[str, Any]]:
        """The user's yield of a work-free chained start (ADR-027 ruling 23, D74):
        ``entry``'s, or the only one (:meth:`to_yield`).

        Refused (exit 2), changing nothing, without a chained start, without a
        session bound to it, or when that session did work (the words name
        its abandon, which the chain triages, and Close). The window is
        closed through the hands' ``close`` (close-host's path; ``host``
        ``None`` is a window already gone), then, under the lock, the entry
        goes back at ``to`` (its place for ``None``), the start is recorded
        ``yielded`` and its session released. Abandoning the session is the
        caller's: the oracle writes no record (D18).
        """
        current = self.to_yield(key, name, entry)
        what = _work(current)
        session = current.get("session")
        if not session:
            raise _Busy(f"{what} has no session bound yet, so nothing shows it did no work; "
                        f"nothing was done")
        if not self.work_free(root, session):
            raise _Busy(
                f"session {session} of {what} did work, so it is not yielded: land it, or "
                f"abandon it with invariant session transition --id {session} abandoned")
        lines = (self.hands.close(host) if host and self.hands.close is not None
                 else ["its window had already closed"])
        actions: list[dict[str, Any]] = []
        with self.store.lock(LEDGER_FILE):
            ledger = _read(self.store)
            state = _project(ledger, key)
            mine = _start_with(state, "id", current.get("id"))
            if mine is None:
                raise _Busy(f"{name}'s chained start moved on while its window closed")
            said = self._yield(name, key, ledger, state, mine, to, YIELDED_BY_USER, [],
                               self.clock())
            self.store.write(LEDGER_FILE, ledger)
        actions.append(self._action(name, OUTCOME_YIELDED, "; ".join([*lines, said])))
        return actions

    def drop_done(self, key: str, entry: str, reason: str) -> dict[str, Any] | None:
        """Let go of the chained start of an entry the user closed done (D76).

        When a followed start is ``entry``'s, it is recorded ``done`` with the
        user's ruling, dropped, and its session released; its window is left
        open. The dropped start, else ``None``.
        """
        with self.store.lock(LEDGER_FILE):
            ledger = _read(self.store)
            state = _project(ledger, key)
            mine = _start_with(state, "entry", entry)
            if mine is None:
                return None
            self._record_start(key, state, mine, self.clock(), outcome="done", detail=reason)
            _drop(state, mine)
            _release(state, mine)
            self.store.write(LEDGER_FILE, ledger)
            return {"entry": entry, "ref": mine.get("ref"), "session": mine.get("session")}

    def _done(self, name, key, state, current, actions, root=None, ledger=None,
              now: float | None = None) -> None:
        if not (current.get("reproduce") and self._reproduced(name, key, current, actions,
                                                               root, ledger)):
            self._mark(key, current.get("entry"), "done",
                       reason=self._carried(root, current.get("session")))
        self._record_start(key, state, current, self.clock() if now is None else now,
                           outcome="done")
        _drop(state, current)
        if self.hands.close is not None and now is not None:
            state["landed"].append(self._landing(key, current, root, now))
        actions.append(self._action(
            name, "done", f"{current.get('entry')} {current.get('ref')} landed "
                          f"(session {current.get('session')} torn down)"))

    def _carried(self, root, session) -> str | None:
        """The reason a done entry carries when its session left part of the
        brief to other work (ADR-031 D18), else ``None``."""
        root = root or None
        if not root or not session:
            return None
        try:
            brief = self.brief(root, session)
        except (InvariantError, OSError, ValueError) as exc:
            self.log(f"oracle watch: the chain cannot read {session}'s brief: {exc}")
            return None
        carriers = (brief or {}).get("carried_by") or []
        if (brief or {}).get("state") != "left" or not carriers:
            return None
        return carried_reason(carriers)

    def _partial(self, name, key, ledger, state, current, actions, root,
                 now: float) -> None:
        """A landing that left part of its brief carried by nothing (ADR-031 D18):
        the entry fails; its window is followed as a landed one's is."""
        landed = (self._landing(key, current, root, now)
                  if self.hands.close is not None else None)
        self._record_start(key, state, current, now, detail=PARTIAL)
        self._fail(name, key, ledger, state, current, PARTIAL, now, actions)
        if landed is not None:
            state["landed"].append(landed)

    # -- the landed window (ruling 21) -----------------------------------------

    def _landing(self, key, current, root, now: float) -> dict[str, Any]:
        """The landed window's record: ``ending`` when its exit was scheduled,
        else ``open``, which the next look keeps (ADR-038 D7)."""
        root = root or self._roots.get(key)
        ended = None
        if root and current.get("session"):
            try:
                ended = self.landed_at(root, current["session"])
            except (InvariantError, OSError, ValueError) as exc:
                self.log(f"oracle watch: the chain cannot read when "
                         f"{current.get('session')} landed: {exc}")
        exit_ = _exit_of(self._read_landing(root, current.get("session")))
        at = (exit_ or {}).get("at")
        if isinstance(at, (int, float)) and not isinstance(at, bool) and at:
            ended = at
        landed_epoch = float(ended) if isinstance(ended, (int, float)) else now
        scheduled = exit_ is not None and exit_.get("exit") == EXIT_SCHEDULED
        return {
            "id": current.get("id"), "entry": current.get("entry"), "ref": current.get("ref"),
            "session": current.get("session"), "name": current.get("name"),
            "pid": current.get("pid"), "landed_epoch": landed_epoch,
            "landed": _iso(landed_epoch), "state": ENDING if scheduled else KEPT_OPEN,
            "exit": exit_, "host": None, "tty": None, "gone_since_epoch": None,
        }

    @staticmethod
    def _landed_window(rows, landed) -> tuple[dict | None, dict | None]:
        """The landed window's host as the tick saw it, and the row it is on."""
        found: tuple[dict | None, dict | None] = (None, None)
        for row in rows:
            if row.get("kind") not in (ROW_SESSION, ROW_HOST):
                continue
            for host in row.get("hosts") or []:
                if is_started(host, landed):
                    if host.get("alive") is True:
                        return host, row
                    found = (host, row)
        return found

    def _read_landing(self, root: str | None, session: str | None) -> dict | None:
        """The session's landing record through the seam; a read that fails is none."""
        if not root or not session:
            return None
        try:
            record = self.landing(root, session)
        except (InvariantError, OSError, ValueError) as exc:
            self.log(f"oracle watch: the chain cannot read how {session} landed: {exc}")
            return None
        return record if isinstance(record, dict) else None

    def _landed(self, project, ledger, state, landed, now: float, actions) -> None:
        """Follow a landed window: ending, ongoing, else kept for the user (ADR-038 D7)."""
        entry = project.get("project") or {}
        name, key = entry.get("name") or "?", entry.get("key")
        what = _work(landed)
        host, row = self._landed_window(project.get("rows") or [], landed)
        phase = landed.get("state")
        if phase == ENDING:
            self._refresh_exit(entry.get("root") or self._roots.get(key), landed)
        if host is None or host.get("alive") is not True:
            self._landed_gone(name, ledger, state, landed, what, now, actions)
            return
        landed.update(gone_since_epoch=None, host=host.get("host_session_id"),
                      tty=host.get("tty"))
        if phase in _OLDER_KEPT:
            # left by an earlier build, where these states held the project
            _keep(state, landed, phase, now)
            actions.append(self._action(name, "kept", f"the window of {what} is kept "
                                                      f"open; the chain goes on beside it"))
            return
        record = host.get("attention")
        if phase == ENDING:
            phase = self._ending(name, ledger, state, landed, row, record, what, now, actions)
            if phase is None:
                return
        if phase == ONGOING:
            self._ongoing(name, ledger, state, landed, row, record, what, now, actions)
            return
        if self._users(landed, row, record):
            self._yours(name, ledger, state, landed, what, now, actions)
            return
        # no exit scheduled, the closer's unread or failed, no end in time, or
        # a state an older build left: the window stays open for the user
        _keep(state, landed, KEPT_OPEN, now)
        text = (f"{landed.get('name')}, the window of {what}, did not end itself after its "
                f"landing; it stays open for you, and the chain goes on beside it")
        actions.append(self._action(name, "kept", text))
        self._notice(ledger, name, "kept", text, sound=None)

    def _refresh_exit(self, root: str | None, landed: dict[str, Any]) -> None:
        """Read an ``ending`` landing's record again until the closer's outcome is on it."""
        exit_ = landed.get("exit")
        if not isinstance(exit_, dict) or exit_.get("outcome") is not None:
            return
        fresh = _exit_of(self._read_landing(root, landed.get("session")))
        if fresh is not None:
            landed["exit"] = fresh

    def _landed_gone(self, name, ledger, state, landed, what, now: float, actions) -> None:
        """A landed window not seen alive: ended itself, or gone after ``GONE_SECONDS``."""
        ending = landed.get("state") == ENDING
        outcome = (landed.get("exit") or {}).get("outcome")
        if ending and outcome == LANDING_ENDED:
            self._ended_itself(name, ledger, state, landed, what, now, actions)
            return
        since = landed.get("gone_since_epoch")
        if not isinstance(since, (int, float)):
            landed["gone_since_epoch"] = now
        elif now - since >= GONE_SECONDS:
            if ending and outcome is None:
                self._ended_itself(name, ledger, state, landed, what, now, actions)
                return
            _end_landed(state, landed, OUT_GONE, now)
            actions.append(self._action(name, "window closed", f"the window of {what} closed"))

    def _ended_itself(self, name, ledger, state, landed, what, now: float, actions) -> None:
        _end_landed(state, landed, OUT_ENDED_ITSELF, now)
        text = (f"{landed.get('name')}, the window of {what}, ended itself after its "
                f"landing; the chain goes on")
        actions.append(self._action(name, "ended itself", text))
        self._notice(ledger, name, "ended itself", text, sound=None)

    def _ending(self, name, ledger, state, landed, row, record, what, now: float,
                actions) -> str | None:
        """An exit scheduled, its window alive: what the closer's outcome says now.

        The state to go on with this tick (``ongoing``, or ``open`` to be
        kept), or ``None`` when the window was kept or still waits for its end.
        """
        exit_ = landed.get("exit") or {}
        outcome = exit_.get("outcome")
        if outcome == LANDING_USERS or self._users(landed, row, record):
            self._yours(name, ledger, state, landed, what, now, actions)
            return None
        if outcome == LANDING_ONGOING:
            landed["state"] = ONGOING
            return ONGOING
        if outcome in LANDING_KEPT:
            _keep(state, landed, outcome, now)
            actions.append(self._action(name, "kept", f"the window of {what} stays open "
                                                      f"({outcome}); it holds nothing"))
            return None
        if outcome in LANDING_FALLBACK:
            return KEPT_OPEN
        wait = exit_.get("wait")
        wait = float(wait) if isinstance(wait, (int, float)) else 0.0
        if now >= float(landed.get("landed_epoch") or now) + wait + ENDING_GRACE_SECONDS:
            return KEPT_OPEN
        return None

    def _ongoing(self, name, ledger, state, landed, row, record, what, now: float,
                 actions) -> None:
        """Other work runs in the landed window: it holds until the turn is idle (D8);
        a record that cannot be read keeps it open for the user."""
        if isinstance(record, dict) and row.get("turn_state") != TURN_IDLE:
            return
        _keep(state, landed, ONGOING, now)
        text = (f"the work still running in {landed.get('name')}, the window of {what}, has "
                f"finished; the window stays open, and the chain goes on beside it")
        actions.append(self._action(name, "work finished", text))
        self._notice(ledger, name, "work finished", text, sound=None)

    def _yours(self, name, ledger, state, landed, what, now: float, actions) -> None:
        """The user's window (D54, ruling 2): kept, never closed, holding nothing."""
        _keep(state, landed, USERS, now)
        text = (f"{what} landed, and you typed in its window {landed.get('name')} since, so "
                f"the window is yours: the oracle will not close it, and the chain goes on "
                f"beside it")
        actions.append(self._action(name, "your window", text))
        self._notice(ledger, name, "your window", text, sound=_SOUND)

    def _kept(self, project, state, now: float) -> None:
        """Follow each kept window by name or pid; one not seen alive for 60 s leaves."""
        rows = project.get("rows") or []
        left = []
        for kept in state["kept"]:
            if not isinstance(kept, dict):
                continue
            host, _ = self._landed_window(rows, kept)
            if host is not None and host.get("alive") is True:
                kept["gone_since_epoch"] = None
                if host.get("host_session_id"):
                    kept["host"] = host["host_session_id"]
                if host.get("tty"):
                    kept["tty"] = host["tty"]
                left.append(kept)
                continue
            since = kept.get("gone_since_epoch")
            if not isinstance(since, (int, float)):
                kept["gone_since_epoch"] = now
            elif now - since >= GONE_SECONDS:
                continue
            left.append(kept)
        state["kept"] = left

    @staticmethod
    def _users(landed, row, record) -> bool:
        """Whether a turn the user typed since the teardown makes the window theirs.

        A live session using the window is someone's turn; so is a person's
        prompt after the teardown. A record that cannot be read is not proof.
        """
        if row is not None and row.get("kind") == ROW_SESSION:
            return True
        if not isinstance(record, dict):
            return False
        prompted = _epoch(record.get("prompted"))
        landed_epoch = landed.get("landed_epoch")
        return (prompted is not None and isinstance(landed_epoch, (int, float))
                and prompted > landed_epoch)

    #: What each reproduce verdict says, after "<entry> <ref>".
    _VERDICT_WORDS: ClassVar[dict[str, str]] = {
        "red": "is reproduced red; its fix is at the head of the queue",
        "closed": "was closed by its reproduction; its entry is done",
        "owed": "owes a live-environment repro; its entry is off the queue and the bug "
                "stays on the backlog",
        "blind": "was not seen by its reproduction; it runs once more, or leaves the queue "
                 "for the backlog after a second such run",
    }

    def _reproduced(self, name, key, current, actions, root, ledger) -> bool:
        """Read a landed reproduce-first session's verdict and have the hands route it.

        ``False`` when it cannot be read or routed: the entry is then marked
        done as any other, and the mirror's own rules say what comes back.
        """
        if self.hands.reproduced is None:
            return False
        entry, ref = current.get("entry"), current.get("ref")
        try:
            outcome = self.outcome(root or self._roots.get(key) or "", ref,
                                   current.get("residue"))
            self.hands.reproduced(key, entry, outcome)
        except (InvariantError, OSError, ValueError) as exc:
            self.log(f"oracle watch: the chain cannot read {ref}'s reproduction in {name}: "
                     f"{exc}")
            return False
        detail = f"{entry} {ref} {self._VERDICT_WORDS.get(outcome, outcome)}"
        actions.append(self._action(name, "reproduced", detail))
        if ledger is not None:
            self._notice(ledger, name, "reproduced", detail, sound=None)
        return True

    def _fail(self, name, key, ledger, state, current, reason: str, now: float,
              actions, detail: str | None = None) -> None:
        """Mark the entry failed and say so (ADR-038 ruling 5); nothing is queued.

        The session it started, if any, is released (ruling 13). Nothing
        pauses: only the user pauses (ADR-038 ruling 8). An entry that cannot
        be marked is logged, and the notice still goes.
        """
        _drop(state, current)
        _release(state, current)
        entry = current.get("entry")
        what = f"{entry} {current.get('ref')}"
        if entry is not None:
            try:
                self.hands.fail(key, entry, reason)
            except InvariantError as exc:
                self.log(f"oracle watch: the chain could not mark {entry} failed: {exc}")
        text = f"{what} failed: {reason}" + (f" ({detail})" if detail else "")
        actions.append(self._action(name, "failed", text))
        self._notice(ledger, name, "failed", text, sound=_SOUND)

    def _mark(self, key, entry, state, session=None, reason=None) -> None:
        if entry is None:
            return
        try:
            self.hands.mark(key, entry, state, session, reason)
        except InvariantError as exc:
            self.log(f"oracle watch: the chain could not mark {entry} {state}: {exc}")

    def _record_start(self, key: str, state, current, now: float, outcome: str = "failed",
                      detail: str | None = None) -> None:
        """How ``current`` ended, on its ``starts`` row and to who listens: the one
        place every followed start's end passes."""
        row = next((start for start in reversed(state["starts"])
                    if isinstance(start, dict) and start.get("id") == current.get("id")), None)
        if row is not None:
            row["outcome"] = outcome
            row["session"] = current.get("session")
            if detail:
                row["detail"] = detail
        self._tell_end(key, current, row, outcome, now)

    def _tell_end(self, key: str, start: Mapping[str, Any], row: Mapping[str, Any] | None,
                  how: str, now: float) -> None:
        """Tell :attr:`ended`; what it raises is logged, never the step's.

        ``row``, the start's own in the ledger, says when it began where
        ``start`` does not: one nobody followed, or a continuation. A start the
        ledger has forgotten goes by its session, so that two are never one.
        """
        if self.ended is None:
            return
        began = start.get("at_epoch")
        told = {**start, "id": start.get("id") or start.get("session"),
                "at_epoch": _epoch((row or {}).get("at")) if began is None else began}
        try:
            self.ended(key, told, how, now)
        except Exception as exc:  # noqa: BLE001 - a time is lost, never the chain's step
            self.log(f"oracle watch: when {told.get('entry')} ended could not be kept: {exc}")

    # -- notices -----------------------------------------------------------

    @staticmethod
    def _action(project: str, action: str, detail: str) -> dict[str, Any]:
        return {"project": project, "action": action, "detail": detail}

    def _notice(self, ledger, project: str, action: str, message: str, sound: str | None,
                session: str | None = None) -> None:
        """Owe the user a notice. It opens the task of ``session``, else the project."""
        notices = ledger.setdefault("notices", [])
        notices.append({"title": f"invariant: {project}", "subtitle": f"chain {action}",
                        "message": message, "sound": sound,
                        "opens": self._opens(project, session)})
        del notices[:-NOTICES_KEPT]

    def _opens(self, name: str, session: str | None) -> str:
        """The front, where nobody or more than one project goes by ``name``."""
        keys = [key for key, known in self._names.items() if known == name]
        if len(keys) != 1:
            return FRONT
        return (self.addresses.project(keys[0]) if session is None
                else self.addresses.task(keys[0], session))

    def _deliver(self) -> None:
        """Send every owed notice; what fails stays owed for the next tick."""
        if self.notifier is None:
            return
        with self.store.lock(LEDGER_FILE):
            try:
                ledger = _read(self.store)
            except LedgerError:
                return
            owed = ledger.get("notices") or []
            left = []
            delivering = True
            for notice in owed:
                if delivering:
                    try:
                        self.notifier.notify(Notification(
                            title=notice.get("title", "invariant"),
                            message=notice.get("message", ""),
                            subtitle=notice.get("subtitle", ""),
                            sound=notice.get("sound"),
                            opens=notice.get("opens", FRONT)))
                        continue
                    except Exception as exc:  # noqa: BLE001 - owed, retried next tick
                        self.log(f"oracle watch: could not notify: {exc}")
                        delivering = False
                left.append(notice)
            if len(left) != len(owed):
                ledger["notices"] = left
                self.store.write(LEDGER_FILE, ledger)


class _Busy(InvariantError):
    """A user's chained start refused: the project already has one to follow."""

    exit_code = 2


def _came_up(state: dict[str, Any], current: dict[str, Any]) -> None:
    """``current`` has its session, whichever way it got it: its entry's own tries are
    over, and so is the row of entries that failed; what other entries tried stays
    (ADR-046 D8). Once for each start: one that came up long ago says nothing of a
    launcher that is broken now (ADR-046 I8)."""
    if current.get("came_up"):
        return
    current["came_up"] = True
    tried = _forget_tries(state) or {}
    others = {entry: tries for entry, tries in (tried.get("entries") or {}).items()
              if entry != str(current.get("entry"))}
    if others:
        state["tried"] = {"entries": others, "failed": 0}


def _forget_tries(state: dict[str, Any]) -> dict[str, Any] | None:
    """Drop the row of starts that did not come up, with the hold a batch that gave up
    has for it, in one write, so that no reader asks for a resume that is done. What
    was dropped."""
    found = state.get("batch") or {}
    if (found.get("hold") or {}).get("kind") == batchstep.FAILURES:
        found["hold"] = None
    return state.pop("tried", None)


def _unattended(project: Mapping[str, Any], state: Mapping[str, Any]) -> str | None:
    """The name of a live session here that the chain neither follows nor has
    finished with, else ``None``."""
    row = next((r for r in project.get("rows") or [] if r.get("kind") == ROW_SESSION
                and r.get("session_id") not in state["released"]), None)
    return None if row is None else row.get("name") or row.get("session_id") or "?"


def _quiet_tty(row: Mapping[str, Any]) -> str | None:
    """The tab of a session's window that has gone quiet: neither at work, nor waiting for
    a permission or an answer, its last report's question included; else ``None``."""
    host = _current_host(row) if row.get("kind") == ROW_SESSION else None
    if (not host or host.get("alive") is not True or row.get("turn_state") != TURN_IDLE
            or reported_stuck(row.get("report") or {})):
        return None
    return host.get("tty") or None


def _due(state: dict[str, Any], stamp: str, every: float, now: float) -> bool:
    """Whether ``every`` seconds have passed since ``stamp``, which is then now."""
    last = state.get(stamp)
    if isinstance(last, (int, float)) and now - last < every:
        return False
    state[stamp] = now
    return True


def _start_of(state: Mapping[str, Any], entry: Any, session: str) -> dict[str, Any]:
    """The start of an entry nobody follows, as the ledger's ``starts`` row of
    its session recorded it, or what the entry alone says (ADR-038 D20)."""
    row = next((s for s in reversed(state["starts"]) if isinstance(s, dict)
                and s.get("entry") == entry.id and s.get("session") == session), {})
    return {"id": row.get("id"), "entry": entry.id, "ref": entry.ref, "session": session,
            "name": row.get("name"), "pid": None, "state": RUNNING,
            "reproduce": bool(row.get("reproduce")), "residue": row.get("residue")}


def _waiting_window(state: dict[str, Any]) -> dict[str, Any] | None:
    """The project's waiting window (ADR-038 D8): the newest kept window whose
    hand-over was withheld and that is not seen gone; ``None`` without one."""
    found = [k for k in state.get("kept") or [] if isinstance(k, dict)
             and k.get("why") == WAITING and k.get("gone_since_epoch") is None]
    return found[-1] if found else None


def _epoch(value: Any) -> float | None:
    """An ISO 8601 time as an epoch; ``None`` for anything else."""
    if not isinstance(value, str):
        return None
    try:
        return datetime.fromisoformat(value).timestamp()
    except ValueError:
        return None


def _waits(row: Mapping[str, Any]) -> bool:
    """Whether a row's window waits on the user: a question it filed, or a dialog."""
    return bool(row.get("asks")) or row.get("turn_state") == TURN_WAITING


def _current_host(row: dict[str, Any]) -> dict[str, Any] | None:
    """A session row's current host, as the ``assess`` document carries it."""
    hosts = row.get("hosts") or []
    return next((h for h in hosts if h.get("current", True)), None)
