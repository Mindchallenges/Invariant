"""What runs next in a project: the oracle's pure decision (ADR-027 D3, D12).

``decide`` takes one project's queue, its ready backlog items, its chain
settings, the live sessions and Claude windows the scan saw, a pause and a
clock, and returns one :class:`Verdict`: ``start`` (with ``auto`` or
``propose``), ``wait``, ``paused`` or ``idle``, and every reason behind it. It
reads nothing and starts nothing; ``invariant oracle next`` prints it, and the
watcher's chain step (increment 2) acts on it.

The readers beside it (:func:`ready_items`, :func:`live_sessions`,
:func:`read_inputs`, :func:`session_end`) gather those inputs read-only: the
backlog through ``domains/workitem``, the session rows from the scan's
``assess`` document, an ended session's record through ``domains/session``
over an inert store. The queue itself is read through ``core/queue``.

Increment 2 adds what the watcher's chain step (``oracle/chainstep``) needs
to act without deciding anything twice: the caps and the resume time in
``decide``, an entry's own ``propose`` mode, the first prompt and the window's
label (:func:`render_prompt`, :func:`label_for`). Nothing here imports
``hosts/`` (D9).

Increment 5 (rulings 18 to 20): an entry the backlog mirror wrote
(``added_by: backlog``) starts under ``oracle.chain.backlog``, not
``oracle.chain.queue``; a queued entry whose ref is a bug in a ``reproduce``
state starts reproduce-first, with ``oracle.chain.reproduce_prompt``
(:func:`reproducing`); and :func:`reproduce_outcome` reads that session's
verdict back from the item once it has landed.

Ruling 21 (IDEA_062) asked a landed session's window whether it may close;
ADR-038 increment 2 withdrew the ask and its ``oracle.chain.close_*``
settings. :func:`session_landed` still reads when the session was torn down,
against which a turn the user typed since is told.

Ruling 22 (IDEA_082): a queued entry with a dependency not yet finished is
passed over, judged by ``core/queue.waiting`` against the work items' standing
:func:`read_inputs` reads (only when some open entry waits); the verdict names each
as ``waiting``, and each whose wait can never finish as ``stranded``, which the
step has the hands mark failed (ruling 24, D78). :func:`by_hand` skips a waiting
entry too.

ADR-038 increment 1: :func:`successor`, what a finished session hands over to
(D4, D5): its continuation, else the first runnable entry, withheld by the
user's pause, the weekly-usage hold, a daily or machine cap that is set, or a
set ``oracle.chain.hours`` window that is closed. The caps are off unless set
(ruling 13), in :func:`decide` too; ruling 9's ``on_failure`` and the triage
prompt are gone (ruling 5).

ADR-038 ruling 14 (BUG_195, D11 to D14): :func:`walk` is the one walk of the
queued entries in rank that :func:`decide`, :func:`successor` and
:func:`by_hand` share. An entry held by a loop of waits (``core/queue.held_by``)
ends it, and the verdict is :data:`HELD`: the chain stops for the user,
nothing pauses; a wait only lower entries can meet chooses its dependency out
of rank; every entry skipped above the one chosen is a reason, and, on the
candidate, a ``note`` :func:`render_prompt` ends the first prompt with.
:func:`out_of_rank_warning` words ``session start``'s warning.

ADR-038 increment 2 (D7 to D10): :func:`decide` no longer answers ``paused``
for a session's report (only the user pauses, ruling 8); the lines the
watcher's chain step types are here, pure: :data:`HEALTH_LINE` (D9),
:func:`waiting_line` (D8) and :func:`crash_line` (D10); and the health
check's two settings, ``oracle.chain.health_after`` and ``health_reply``,
read through :func:`read_settings`.
"""

from __future__ import annotations

import string
from collections.abc import Mapping, Sequence
from dataclasses import asdict, dataclass, field, replace
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from ..core.manifest import DEFAULT_CHAIN_PROMPT, DEFAULT_REPRODUCE_PROMPT
from ..core.queue import (
    BACKLOG,
    NEVER,
    OPEN_STATES,
    QUEUED,
    REPRO_BLIND,
    REPRO_CLOSED,
    REPRO_OWED,
    REPRO_RED,
    Entry,
    Queue,
    Wait,
    held_by,
    item_standings,
    loop_document,
    loops,
    needs_of,
    queue_path,
    rank_key,
    read_queue,
    waiting,
)
from ..core.queue import PROPOSE as ENTRY_PROPOSE
from .scan import ROW_SESSION
from .signals import STUCK_REPORTS

START = "start"
WAIT = "wait"
PAUSED = "paused"
IDLE = "idle"
#: A finished session has nothing to start and others of its batch run, so it
#: ends its window (ADR-046 D7).
LEAVES = "leaves"
#: An entry above what would start is held by a loop of waits (ADR-038
#: ruling 14, D11): nothing below it starts, and nothing is paused.
HELD = "held"
#: Why the walk skipped a queued entry above the one it chose (ADR-038 D14):
#: a proposal, a mirrored entry under ``oracle.chain.backlog``, a wait.
SKIP_PROPOSAL = "proposal"
SKIP_MIRRORED = "mirrored"
SKIP_WAITS = "waits"

AUTO = "auto"
PROPOSE = "propose"
OFF = "off"

#: The state role an item machine marks ready work with (D12).
READY_ROLE = "ready"
#: The state role marking an item that is reproduced before it is fixed
#: (ruling 20): the shipped bug machine's ``filed``.
REPRODUCE_ROLE = "reproduce"
#: The caps a wait may name (D5).
DAILY_CAP = "daily_cap"
MACHINE_CAP = "machine_cap"
#: A set ``oracle.chain.hours`` window that is closed, which withholds a
#: hand-over (ADR-038 D4).
HOURS = "hours"
#: The seconds a hand-over waits for its successor to bind (ADR-038 D2).
BIND_WAIT = 600
#: The seconds the hand-over's end waits for the finished window's ``claude``
#: after its SIGTERM before it sends SIGKILL (``oracle.chain.kill_after``,
#: ADR-042 D2).
KILL_AFTER = 10
#: The further runnable entries a failed hand-over tries
#: (``oracle.chain.failover``, ADR-042 D10).
FAILOVER = 1
#: The plan's weekly usage, which holds a proposal too (ruling 10).
WEEKLY_USAGE = "weekly_usage"
#: A looser setting of the user's own that nobody allowed (ADR-045 I17).
UNALLOWED = "unallowed"
#: Too little free space on this machine (ADR-051 D8).
SPACE = "space"
#: A chained window's label is the work's ref, cut to this many characters.
LABEL_MAX = 40
#: How an ended session ended, as :func:`session_end` answers.
END_LIVE = "live"
END_DONE = "done"
END_OPEN = "open"
END_ABANDONED = "abandoned"
END_MISSING = "missing"
#: Torn down with no deliverable open, and no account of the brief, or a
#: remainder nothing carries (ADR-031 D18).
END_PARTIAL = "partial"

#: The seconds a live session runs before its health check, and the seconds
#: the check waits for the session's report (ADR-038 D9).
HEALTH_AFTER = 14400
HEALTH_REPLY = 900
#: What the health check types into a session's window (ADR-038 D9).
HEALTH_LINE = (
    "Health check from the oracle: are you still making progress, and are all "
    "running tasks working? Reply with invariant session report --outcome "
    "working|stuck --note '<one line>'."
)
#: What a waiting window is told once per runnable entry (ADR-038 D8).
WAITING_LINE = "The queue has {work}. Run invariant session next."
#: What stands before the first prompt of a task that says its files first (ADR-046 D22):
#: the ordinary prompt follows it, for when the task is kept.
LOOK_PROMPT = (
    "Several tasks of this project run at the same time, so this one says first which files "
    "it will change. Do this, in this order. 1. Start the session: the invariant session "
    "start line of the task below, or invariant session start {ref}-{entry} where it has "
    "none, as a command of its own. 2. Make no worktree, no plan and no change yet. 3. Read "
    "the item, the documents and the code the task concerns. Ask the user nothing. 4. Run "
    "once: invariant session parts <file or folder>... with all that this task will change, "
    "its tests among it; or invariant session parts --unknown --why '<one line>' where "
    "nobody can tell before the work begins. 5. Do what it answers. Keep, or by itself: go "
    "on with the task below, whose session you have started already. Put back: stop, this "
    "session is over. Not yet: run the same command again. The task:"
)
#: The end of a first prompt whose session does the work of further entries too
#: (ADR-046 D23), and each of them in it.
JOINED_PROMPT = (
    "This session does {n} more of the queue's tasks, one after the other, in the same "
    "worktree, as if each were the only one: {tasks}. Each keeps its own acceptance, and the "
    "work is done when every one's is met."
)
JOINED_TASK = "{entry} {ref}"
#: What stands before the user's own words in a first prompt, on a line of its own (ADR-045 I26C).
OWN_WORDS = "What your user asks for, in their own words:"
#: How a first prompt names the route its entry is held to.
ROUTE_LINE = "Your user chose the route {lane}: invariant pipeline start --methodology {lane}."
#: The first line of a window reopened on a crashed session's conversation
#: (ADR-038 D10), naming the invariant session to resume when it is unbound.
CRASH_LINE = (
    "The oracle reopened this conversation: its window crashed or was closed before "
    "the session landed. Carry on where you stopped; if invariant says this window is "
    "not bound, run invariant session resume {session} first."
)


#: Why a followed job has no window (ADR-038 D22). ``again`` waits for the next
#: try, ``paused`` for the user's resume; every other waits for the user.
LOST_AGAIN = "again"
LOST_PAUSED = "paused"
LOST_SPENT = "spent"
LOST_NO_CONVERSATION = "no_conversation"
LOST_NO_HAND = "no_hand"
LOST_SUCCEEDED = "succeeded"
LOST_BESIDE = "beside"
LOST_UNKNOWN = "unknown"
LOST_UNSTARTED = "unstarted"
_GONE = "the window of {what} has been gone since {since}"
_BY_HAND = "In a new window, run invariant session resume {label}"
#: Each reason in words, for the step's notice and ``oracle chain status``: a
#: new reason is a new entry here.
LOST_WORDS: dict[str, str] = {
    LOST_AGAIN: _GONE + ("; the next try to reopen it, number {next}, is at {at}. Pause the "
                         "chain to keep it closed"),
    LOST_PAUSED: _GONE + "; it is reopened once the chain is resumed",
    LOST_SPENT: _GONE + ("; it was tried {tries} times and is not reopened on its own again. "
                         + _BY_HAND + ", or have it tried again: invariant oracle chain resume "
                         "{project}"),
    LOST_NO_CONVERSATION: _GONE + "; no conversation is known to reopen. " + _BY_HAND,
    LOST_NO_HAND: _GONE + "; this chain cannot open a window. " + _BY_HAND,
    LOST_SUCCEEDED: _GONE + ("; its entry was started again after it, so it was not reopened. "
                             + _BY_HAND),
    LOST_BESIDE: ("{what} has had no window of its own since {since}: its window is on another "
                  "conversation, or another window is open in its worktree, so none was opened "
                  "beside it. Run invariant session resume {label} there, or close that window"),
    LOST_UNKNOWN: ("whether the window of {what} is still open cannot be told since {since}, so "
                   "none was opened. If it is closed: in a new window, run invariant session "
                   "resume {label}"),
    LOST_UNSTARTED: ("whether the window of {what} is still open cannot be told since {since}, "
                     "and its session never started. Once that window is closed, its entry goes "
                     "back on the queue"),
}


#: What an idle chain waits for (ADR-038 D21), as :func:`idle_line` says it.
IDLE_DUE = "{work} is next, and starts by itself at {at}"
IDLE_WINDOW = ("{work} is next, and waits while {window} is open here; it starts by itself ten "
               "minutes after that window closes")
IDLE_WITHHELD = "{work} is next, and waits: {why}"
IDLE_SPENT = ("{work} is next, but {not_started}, so nothing more is "
              "started by itself. Start it on the oracle page's Chain screen or with invariant "
              "oracle chain start {project}, or have it try again: invariant oracle chain "
              "resume {project}")


#: What holds an idle chain, the ``idle`` record's own names, in the order one is
#: said: once its starts stopped, nothing starts by itself whatever else lifts.
_IDLE_SAID = (("failed", IDLE_SPENT), ("window", IDLE_WINDOW), ("withheld", IDLE_WITHHELD))


def _whole(value: Any, default: int) -> int:
    """A setting that may be 0: ``default`` only when it is unset."""
    return default if value is None or isinstance(value, bool) else int(value)


@dataclass(frozen=True)
class ChainSettings:
    """``oracle.chain``: what may start from the queue and from the backlog."""

    queue: str = AUTO
    #: Work from the backlog: the mirror's entries and the fallback (ruling 19).
    backlog: str = AUTO
    #: ``None`` for always, else ``(start, end)`` whole local hours.
    hours: tuple[int, int] | None = None
    #: The most chained starts one local day may make (D5); ``None``, the
    #: default since ADR-038 ruling 13, is no cap.
    daily_cap: int | None = None
    #: A start's first prompt when its entry carries no brief.
    prompt: str = DEFAULT_CHAIN_PROMPT
    #: The seconds a hand-over waits for its successor to bind (ADR-038 D2).
    bind_wait: int = BIND_WAIT
    #: The seconds its end waits after SIGTERM before SIGKILL (ADR-042 D2).
    kill_after: int = KILL_AFTER
    #: The further entries a failed hand-over tries (ADR-042 D10).
    failover: int = FAILOVER
    #: Whether open backlog items are mirrored onto the queue (ruling 18).
    mirror: bool = True
    #: Whether a filed bug's entry starts reproduce-first (ruling 20).
    reproduce_first: bool = True
    #: The first prompt of a reproduce-first start.
    reproduce_prompt: str = DEFAULT_REPRODUCE_PROMPT
    #: The health check's seconds (ADR-038 D9): a live session's run before
    #: it is asked, and the wait for its report.
    health_after: int = HEALTH_AFTER
    health_reply: int = HEALTH_REPLY

    @classmethod
    def from_manifest(cls, manifest) -> ChainSettings:
        hours = manifest.get("oracle.chain.hours")
        cap = manifest.get("oracle.chain.daily_cap")
        return cls(
            queue=str(manifest.get("oracle.chain.queue") or AUTO),
            backlog=str(manifest.get("oracle.chain.backlog") or AUTO),
            hours=tuple(hours) if hours else None,
            daily_cap=int(cap) if cap else None,
            prompt=manifest.get("oracle.chain.prompt") or DEFAULT_CHAIN_PROMPT,
            bind_wait=int(manifest.get("oracle.chain.bind_wait") or BIND_WAIT),
            kill_after=int(manifest.get("oracle.chain.kill_after") or KILL_AFTER),
            failover=_whole(manifest.get("oracle.chain.failover"), FAILOVER),
            mirror=manifest.get("oracle.chain.mirror") is not False,
            reproduce_first=manifest.get("oracle.chain.reproduce_first") is not False,
            reproduce_prompt=(manifest.get("oracle.chain.reproduce_prompt")
                              or DEFAULT_REPRODUCE_PROMPT),
            health_after=int(manifest.get("oracle.chain.health_after") or HEALTH_AFTER),
            health_reply=int(manifest.get("oracle.chain.health_reply") or HEALTH_REPLY),
        )


@dataclass(frozen=True)
class Live:
    """A live session the scan saw: its id, name, state and latest report."""

    session_id: str
    name: str | None
    state: str | None
    report: dict[str, Any] | None = None


@dataclass(frozen=True)
class Ready:
    """A backlog item in a ready state, with what it is ranked by."""

    id: str
    title: str
    status: str
    tier: Any = None
    priority: Any = None
    #: A bug comes after the ideas of its priority (ADR-045 ruling 46).
    bug: bool = False


@dataclass(frozen=True)
class Candidate:
    """The work a verdict is about."""

    source: str  # "queue" or "backlog"
    ref: str
    entry: str | None = None
    brief: str | None = None
    title: str | None = None
    #: On a triage entry, the failed entry it triages; on a retry, the entry
    #: whose work it tries again (ruling 9).
    triage_of: str | None = None
    retry_of: str | None = None
    #: A reproduce-first start (ruling 20), and the residue its item owed
    #: then, against which a live leg recorded by the session is told.
    reproduce: bool = False
    residue: int | None = None
    #: The entry's reproduce runs that recorded nothing so far.
    blind: int = 0
    #: A session's continuation (ADR-038 D5): the session it resumes.
    resumes: str | None = None
    #: It says which files it changes before anything else (ADR-046 D22).
    looks: bool = False
    #: The entries whose work this one's session does too, each as the queue
    #: keeps it (ADR-046 D23).
    joined: tuple[Mapping[str, Any], ...] = ()
    #: Where it stands in the walk of a batch (ADR-046 I8); ``None`` outside one.
    place: int | None = None
    #: Why it starts anywhere but the queue's first queued entry, one line
    #: the first prompt ends with (ADR-038 D14); ``None`` in rank.
    note: str | None = None
    #: Its ``brief`` is the user's own words (ADR-045 I26C).
    words: bool = False
    #: Until when a suggestion is put off, as its entry has it (BUG_287).
    put_off: str | None = None


@dataclass
class Verdict:
    """What ``decide`` answered: the verdict, the mode of a start or a wait,
    the work it is about, and every reason, in the order they were judged."""

    verdict: str
    mode: str | None = None
    candidate: Candidate | None = None
    reasons: list[str] = field(default_factory=list)
    #: The limit a ``wait`` is held by, ``daily_cap``, ``machine_cap``,
    #: ``weekly_usage`` or, for a hand-over, ``hours``; else ``None``.
    limit: str | None = None
    #: Queued entries whose own mode is ``propose``: offered, never auto-started.
    proposals: list[Candidate] = field(default_factory=list)
    #: Queued entries passed over for a dependency not yet finished (ruling 22):
    #: ``{"entry", "ref", "waits": [{"on", "state", "why"}]}``.
    waiting: list[dict[str, Any]] = field(default_factory=list)
    #: Of those, the ones of no propose mode whose wait can never finish:
    #: ``{"entry", "ref", "reason"}``, to be marked failed (D78).
    stranded: list[dict[str, Any]] = field(default_factory=list)
    #: The loop that holds a ``held`` verdict (ADR-038 D11): ``{"entry",
    #: "ref", "entries", "loop", "drop", "command"}``; else ``None``.
    hold: dict[str, Any] | None = None
    #: The queued entries skipped above the candidate, ``{"entry", "ref",
    #: "kind", "why"}`` (ADR-038 D14).
    skipped: list[dict[str, Any]] = field(default_factory=list)
    #: The waiting entry a dependency is started for, out of rank (ADR-038
    #: D12): ``{"entry", "ref"}``; else ``None``.
    out_of_rank: dict[str, Any] | None = None
    #: The project's tasks run side by side, and this is about one place of
    #: several (ADR-046 D7).
    beside: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {
            "verdict": self.verdict,
            "mode": self.mode,
            "candidate": asdict(self.candidate) if self.candidate else None,
            "reasons": list(self.reasons),
            "limit": self.limit,
            "proposals": [asdict(p) for p in self.proposals],
            "waiting": [dict(w) for w in self.waiting],
            "stranded": [dict(s) for s in self.stranded],
            "hold": dict(self.hold) if self.hold else None,
            "skipped": [dict(s) for s in self.skipped],
            "out_of_rank": dict(self.out_of_rank) if self.out_of_rank else None,
        }


# -- the decision ---------------------------------------------------------------


def decide(
    *,
    queue: Queue,
    ready: Sequence[Ready],
    settings: ChainSettings,
    live: Sequence[Live],
    windows: int,
    now: datetime,
    paused: str | None = None,
    started_today: int = 0,
    machine_live: int = 0,
    machine_cap: int | None = None,
    usage_hold: str | None = None,
    unreproduced: Mapping[str, int] | None = None,
    items: Mapping[str, tuple[str, str]] | None = None,
) -> Verdict:
    """One verdict for one project, and why.

    In order: the user's pause (a session's report pauses nothing since
    ADR-038 increment 2, ruling 8); the candidate (the
    first queued entry whose own mode is not ``propose``, else the
    highest-ranked ready item no queue entry names) and whether its setting is
    ``off``; one at a time (a live session or window holds it); the caps,
    which hold an ``auto`` start (``started_today`` against the daily cap,
    ``machine_live`` against ``machine_cap``); then the active hours, which
    hold an ``auto`` start too, never propose it (ADR-027 ruling 24, D78).
    Entries of mode ``propose``, which only the user sets, ride every verdict
    as ``proposals``.

    ``usage_hold`` is why the plan's weekly usage holds the chain (ruling 10,
    ``oracle/usage.hold``). Judged after one at a time and before the caps,
    it holds an ``auto`` start and a proposal alike, as a ``wait`` naming
    ``weekly_usage``, even with only proposals to make; with nothing to start
    or propose it changes nothing.

    An entry the backlog mirror wrote takes ``oracle.chain.backlog``: under
    ``propose`` the first such entry rides ``proposals`` and the walk goes on,
    under ``off`` it is passed over; hand-queued work behind it runs either
    way (ruling 19). ``unreproduced`` maps each bug that is reproduced first
    to the residue it owes now: an entry naming one starts reproduce-first
    (ruling 20).

    ``items`` is each work item's ``(standing, status)``
    (``core/queue.item_standings``). A queued entry with a dependency not yet
    finished is passed over as a propose entry is, named in ``waiting`` and
    its reasons; one of no propose mode whose wait can never finish is named
    in ``stranded`` (ruling 22). Every verdict carries both.

    The candidate is :func:`walk`'s (ADR-038 ruling 14): an entry held by a
    loop above it answers :data:`HELD`, a wait only lower entries can meet
    starts its dependency, and each entry skipped is a reason.
    """
    waits = waiting(queue, items)
    proposals = [entry_candidate(e) for e in queue.entries
                 if e.state == QUEUED and e.mode == ENTRY_PROPOSE]
    offer = _mirror_offer(queue, settings, waits)
    if offer is not None:
        proposals.append(offer)
    held, stranded = _waits_said(queue, waits)

    def verdict(kind: str, **rest) -> Verdict:
        return Verdict(kind, proposals=proposals, waiting=held, stranded=stranded, **rest)

    if paused:
        return verdict(PAUSED, reasons=[f"the chain is paused: {paused}"])

    candidate, mode, reasons, walked = _candidate(queue, ready, settings, waits, items)
    reasons[:0] = [f"{w['entry']} waits on " + ", ".join(x["why"] for x in w["waits"])
                   for w in held]
    if walked.hold is not None:
        return verdict(HELD, reasons=reasons, **_walked(walked))
    if candidate is not None:
        marked = reproducing(candidate, unreproduced or {}, settings)
        if marked.reproduce:
            reasons.append(f"{candidate.ref} is not reproduced yet, so it starts "
                           f"reproduce-first (oracle.chain.reproduce_first)")
        candidate = marked
    if proposals:
        reasons.append(
            "proposed, started only by hand: " + ", ".join(f"{p.entry} {p.ref}" for p in proposals)
        )
    startable = candidate if mode != OFF else None
    if usage_hold and startable is None and proposals:
        return verdict(WAIT, reasons=reasons + [usage_hold], limit=WEEKLY_USAGE)
    walked_said = _walked(walked)
    if candidate is None:
        return verdict(IDLE, reasons=reasons, **walked_said)
    if mode == OFF:
        return verdict(IDLE, candidate=candidate, reasons=reasons, **walked_said)

    holding = _one_at_a_time(live, windows)
    if holding:
        return verdict(WAIT, mode=mode, candidate=candidate, reasons=reasons + holding,
                       **walked_said)

    if usage_hold:
        return verdict(WAIT, mode=mode, candidate=candidate, reasons=reasons + [usage_hold],
                       limit=WEEKLY_USAGE, **walked_said)

    if mode == AUTO:
        capped = _caps(settings, started_today, machine_live, machine_cap)
        if capped is not None:
            limit, why = capped
            return verdict(WAIT, mode=mode, candidate=candidate, reasons=reasons + [why],
                           limit=limit, **walked_said)

    if mode == AUTO and not in_hours(settings.hours, now):
        start, end = settings.hours or (0, 24)
        why = f"outside oracle.chain.hours ({start}-{end}), so it waits"
        return verdict(WAIT, mode=mode, candidate=candidate, reasons=reasons + [why],
                       limit=HOURS, **walked_said)
    return verdict(START, mode=mode, candidate=candidate, reasons=reasons, **walked_said)


def _caps(settings: ChainSettings, started_today: int, machine_live: int,
          machine_cap: int | None) -> tuple[str, str] | None:
    """The cap that holds a start, ``(limit, why)``, or ``None``. A cap that is
    ``None`` is off and holds nothing (ADR-038 ruling 13)."""
    if settings.daily_cap is not None and started_today >= settings.daily_cap:
        return DAILY_CAP, (f"the daily cap holds it: {started_today} chained starts today, "
                           f"oracle.chain.daily_cap is {settings.daily_cap}")
    if machine_cap is not None and machine_live >= machine_cap:
        return MACHINE_CAP, (f"the machine cap holds it: {machine_live} chained sessions "
                             f"live on this machine, chain.machine_cap is {machine_cap}")
    return None


def successor(
    *,
    queue: Queue,
    ready: Sequence[Ready],
    settings: ChainSettings,
    now: datetime,
    paused: str | None = None,
    started_today: int = 0,
    machine_live: int = 0,
    machine_cap: int | None = None,
    usage_hold: str | None = None,
    unreproduced: Mapping[str, int] | None = None,
    items: Mapping[str, tuple[str, str]] | None = None,
    continuation: Candidate | None = None,
) -> Verdict:
    """What a finished session hands over to, and why (ADR-038 D4, D5).

    ``continuation``, a session's own continuation, comes first; else the
    candidate :func:`decide` would name (the first queued entry of no
    ``propose`` mode that waits on nothing, the mirror's entries under
    ``oracle.chain.backlog``, else the first ready backlog item), reproduce-
    first for a filed bug. Only an ``auto`` candidate is runnable: a
    proposal, or a source set to ``propose`` or ``off``, is ``idle``. Then
    what withholds it: the user's pause (``paused``), the weekly-usage hold,
    the daily and machine caps where set, and a set ``hours`` window that is
    closed, each a ``wait`` naming its limit; ``hours`` withholds rather
    than proposes. ``start`` with mode ``auto`` otherwise. Pure.

    The candidate is :func:`walk`'s (ADR-038 ruling 14): an entry held by a
    loop above it answers :data:`HELD` and nothing is handed over (D11, D13);
    a wait only lower entries can meet starts its dependency out of rank
    (D12); each entry skipped is a reason, and the candidate's ``note`` (D14).
    """
    waits = waiting(queue, items)
    held, stranded = _waits_said(queue, waits)
    walked_said: dict[str, Any] = {}

    def verdict(kind: str, **rest) -> Verdict:
        return Verdict(kind, waiting=held, stranded=stranded, **walked_said, **rest)

    if paused:
        return verdict(PAUSED, reasons=[f"the chain is paused: {paused}"])
    if continuation is not None:
        candidate, mode = continuation, AUTO
        reasons = [f"this session continues in a new window: {continuation.ref}"]
    else:
        candidate, mode, reasons, walked = _candidate(queue, ready, settings, waits, items)
        walked_said.update(_walked(walked))
        if walked.hold is not None:
            return verdict(HELD, reasons=reasons)
        if candidate is not None:
            candidate = reproducing(candidate, unreproduced or {}, settings)
    if candidate is None:
        return verdict(IDLE, reasons=reasons)
    if mode != AUTO:
        by_hand = f"only {AUTO} work is handed over; this is {mode}, started by hand"
        return verdict(IDLE, candidate=candidate, reasons=reasons + [by_hand])
    held = withheld(settings, now, started_today=started_today, machine_live=machine_live,
                    machine_cap=machine_cap, usage_hold=usage_hold)
    if held is not None:
        return verdict(WAIT, mode=mode, candidate=candidate, reasons=reasons + [held[1]],
                       limit=held[0])
    return verdict(START, mode=mode, candidate=candidate, reasons=reasons)


def withheld(settings: ChainSettings, now: datetime, *, started_today: int = 0,
             machine_live: int = 0, machine_cap: int | None = None,
             usage_hold: str | None = None) -> tuple[str, str] | None:
    """What holds every start but the user's own, beside a pause: ``(limit, why)``, or
    ``None``. The plan's weekly usage, a cap that is set, and closed ``hours``, in this
    order (ADR-038 D4): a hand-over, an idle chain and a batch ask it alike."""
    if usage_hold:
        return WEEKLY_USAGE, usage_hold
    capped = _caps(settings, started_today, machine_live, machine_cap)
    if capped is not None:
        return capped
    if not in_hours(settings.hours, now):
        start, end = settings.hours or (0, 24)
        return HOURS, (f"outside oracle.chain.hours ({start}-{end}), so nothing is handed over "
                       f"until it opens")
    return None


def starts_by_itself(entry, settings: ChainSettings) -> bool:
    """Whether the project starts ``entry`` by itself once its turn comes: by the setting of where it
    came from, the line's own or the backlog's. A proposal only the user starts."""
    source = settings.backlog if entry.added_by == BACKLOG else settings.queue
    return entry.mode != ENTRY_PROPOSE and source == AUTO


def entry_candidate(entry) -> Candidate:
    """A queue entry as the work a verdict, or a start by hand, is about."""
    return Candidate("queue", entry.ref, entry=entry.id, brief=entry.brief,
                     triage_of=entry.triage_of, retry_of=entry.retry_of,
                     blind=entry.blind or 0, resumes=entry.resumes,
                     joined=tuple(entry.joined or ()), words=bool(entry.words),
                     put_off=entry.put_off)


def reproducing(candidate: Candidate, unreproduced: Mapping[str, int],
                settings: ChainSettings) -> Candidate:
    """``candidate`` as a reproduce-first start when its ref is a bug not yet
    reproduced and ``oracle.chain.reproduce_first`` is on (ruling 20).

    Only a queue entry naming the item itself is: a backlog start is of a
    ready item, which is reproduced already. The decision and ``oracle chain
    start`` both mark through here, so a start the user asks for reproduces
    first too.
    """
    if (not settings.reproduce_first or candidate.source != "queue"
            or candidate.ref not in unreproduced):
        return candidate
    return replace(candidate, reproduce=True, residue=int(unreproduced[candidate.ref]))


def _waits_said(queue: Queue, waits: Mapping[str, list[Wait]]
                ) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """``waiting`` and ``stranded`` as a verdict carries them (ruling 22)."""
    held: list[dict[str, Any]] = []
    stranded: list[dict[str, Any]] = []
    for entry in queue.entries:
        unmet = waits.get(entry.id)
        if not unmet:
            continue
        held.append({"entry": entry.id, "ref": entry.ref,
                     "waits": [w.to_dict() for w in unmet]})
        never = [w.why for w in unmet if w.state == NEVER]
        if never and entry.mode != ENTRY_PROPOSE:
            stranded.append({"entry": entry.id, "ref": entry.ref,
                             "reason": "waits on " + "; ".join(never)})
    return held, stranded


def stranded(queue: Queue, items: Mapping[str, tuple[str, str]] | None
             ) -> list[dict[str, Any]]:
    """The queued entries whose wait can never finish, as a verdict names them (D78)."""
    return _waits_said(queue, waiting(queue, items))[1]


def _mirror_offer(queue: Queue, settings: ChainSettings,
                  waits: Mapping[str, Any] = ()) -> Candidate | None:
    """Under ``oracle.chain.backlog: propose``, the first queued mirrored entry
    that waits on nothing unfinished."""
    if settings.backlog != PROPOSE:
        return None
    first = next((e for e in queue.entries if e.state == QUEUED and e.id not in waits
                  and e.mode != ENTRY_PROPOSE and e.added_by == BACKLOG), None)
    return entry_candidate(first) if first is not None else None


@dataclass(frozen=True)
class Walk:
    """One walk of the queued entries in rank (ADR-038 D11, D12, D14): a value.

    ``head`` is the entry chosen; ``skipped`` the queued entries above it it
    passed, each ``{"entry", "ref", "kind", "why"}``; ``hold`` the loop that ended
    the walk, ``{"entry", "ref", "entries", "loop", "drop", "command"}``;
    ``serves`` the waiting entry ``head`` was chosen for, out of rank;
    ``mirrored`` the mirrored entries passed under ``oracle.chain.backlog``.
    """

    head: Entry | None = None
    skipped: tuple[dict[str, Any], ...] = ()
    hold: dict[str, Any] | None = None
    serves: Entry | None = None
    mirrored: int = 0


def walk(queue: Queue, settings: ChainSettings, waits: Mapping[str, Any],
         items: Mapping[str, tuple[str, str]] | None = None, by_hand: bool = False) -> Walk:
    """The queued entries walked in rank, to the one that runs (ADR-038 ruling 14).

    A proposal, and a mirrored entry while ``oracle.chain.backlog`` is not
    ``auto``, is skipped; ``by_hand`` (the user's start) takes both. An entry
    ``waits`` names (its dependencies not yet finished) ends the walk when a
    loop holds it (``core/queue.held_by``, D11); else its first runnable
    dependency, when only lower queued entries can meet its wait, is chosen
    out of rank (``core/queue.needs_of``, D12); else it is skipped, saying
    what it waits on (ADR-027 D63). The first entry that waits on nothing is
    chosen. Pure.
    """
    found = loops(queue) if waits else []
    skipped: list[dict[str, Any]] = []
    mirrored = 0
    for entry in queue.entries:
        if entry.state != QUEUED:
            continue
        if entry.mode == ENTRY_PROPOSE and not by_hand:
            skipped.append(_skip(entry, SKIP_PROPOSAL, "a proposal, started only by hand"))
            continue
        if entry.added_by == BACKLOG and settings.backlog != AUTO and not by_hand:
            mirrored += 1
            skipped.append(_skip(entry, SKIP_MIRRORED, f"mirrored from the backlog, and "
                                                       f"oracle.chain.backlog is "
                                                       f"{settings.backlog}"))
            continue
        if entry.id not in waits:
            return Walk(entry, tuple(skipped), mirrored=mirrored)
        loop = held_by(queue, entry.id, found)
        if loop is not None:
            hold = {"entry": entry.id, "ref": entry.ref, **loop_document(queue, loop)}
            return Walk(None, tuple(skipped), hold=hold, mirrored=mirrored)
        dependency = dependency_of(queue, entry, settings, items, by_hand)
        if dependency is not None:
            return Walk(dependency, tuple(skipped), serves=entry, mirrored=mirrored)
        skipped.append(_skip(entry, SKIP_WAITS, "it waits on "
                             + ", ".join(w.why for w in waits[entry.id])))
    return Walk(None, tuple(skipped), mirrored=mirrored)


def _skip(entry: Entry, kind: str, why: str) -> dict[str, Any]:
    return {"entry": entry.id, "ref": entry.ref, "kind": kind, "why": why}


def dependency_of(queue: Queue, waiter: Entry, settings: ChainSettings,
                  items: Mapping[str, tuple[str, str]] | None,
                  by_hand: bool = False) -> Entry | None:
    """The first runnable entry ``waiter``'s wait needs, when only queued entries
    can meet it (ADR-038 D12); ``None`` when outside work is needed too, or none
    of them runs without a start by hand."""
    needed = needs_of(queue, waiter.id, items)
    if needed.outside:
        return None
    for entry_id in needed.entries:
        entry = queue.find(entry_id)
        if by_hand or (entry.mode != ENTRY_PROPOSE
                       and not (entry.added_by == BACKLOG and settings.backlog != AUTO)):
            return entry
    return None


def hold_line(hold: Mapping[str, Any]) -> str:
    """What a ``held`` verdict says (ADR-038 D11): the entry, the loop, the
    wait to drop and the command that drops it."""
    return (f"{hold['entry']} {hold['ref']} is held by a loop: {hold['loop']}; nothing "
            f"below it starts until one wait in it is dropped: {hold['drop']} "
            f"({hold['command']})")


def _walked(walked: Walk) -> dict[str, Any]:
    """What a verdict carries of ``walked``: its hold, skips and out-of-rank."""
    serves = walked.serves
    return {"hold": walked.hold, "skipped": [dict(s) for s in walked.skipped],
            "out_of_rank": {"entry": serves.id, "ref": serves.ref} if serves else None}


def _skipped_said(walked: Walk, mirrored_too: bool = True) -> list[str]:
    """One reason per entry skipped, the mirrored ones counted in one (D14),
    or left out without ``mirrored_too`` where a count already says them."""
    lines = [f"{s['entry']} {s['ref']} is skipped: {s['why']}" for s in walked.skipped
             if s["kind"] != SKIP_MIRRORED]
    mirrored = [s for s in walked.skipped if s["kind"] == SKIP_MIRRORED and mirrored_too]
    if mirrored:
        named = ", ".join(s["entry"] for s in mirrored[:3])
        more = f" and {len(mirrored) - 3} more" if len(mirrored) > 3 else ""
        lines.append(f"{named}{more} {'is' if len(mirrored) == 1 else 'are'} skipped: "
                     f"{mirrored[0]['why']}")
    return lines


def _candidate(
    queue: Queue, ready: Sequence[Ready], settings: ChainSettings,
    waits: Mapping[str, Any] = (), items: Mapping[str, tuple[str, str]] | None = None,
) -> tuple[Candidate | None, str | None, list[str], Walk]:
    walked = walk(queue, settings, waits, items)
    skips = _skipped_said(walked)
    if walked.hold is not None:
        return None, None, [*skips, hold_line(walked.hold)], walked
    head = walked.head
    if head is not None:
        candidate = entry_candidate(head)
        if walked.serves is not None:
            serves = walked.serves
            first = [(f"{head.id} {head.ref} starts out of rank: {serves.id} {serves.ref}, "
                      f"above it, waits on it")]
        elif skips:
            first = [f"the first runnable entry is {head.id}, {head.ref}"]
        else:
            first = [f"the queue's head is {head.id}, {head.ref}"]
        if skips or walked.serves is not None:
            candidate = replace(candidate, note="Started out of rank: "
                                + "; ".join([*skips, *first[:1]]) + ".")
        if head.added_by == BACKLOG:
            first[0] += ", mirrored from the backlog"
            return candidate, AUTO, [*skips, *first, "oracle.chain.backlog is auto"], walked
        reasons = [*skips, *first]
        if settings.queue == OFF:
            reasons.append(
                "oracle.chain.queue is off: the queue is started by hand, and the "
                "backlog is not consulted ahead of it"
            )
        else:
            reasons.append(f"oracle.chain.queue is {settings.queue}")
        return candidate, settings.queue, reasons, walked

    passed = walked.mirrored
    held = _held(queue)
    free = [item for item in rank(ready) if item.id not in held]
    ranked = [item for item in free if item.id not in queue.dismissed]
    noun = "entry" if passed == 1 else "entries"
    said = (f"{passed} {noun} mirrored from the backlog wait: oracle.chain.backlog is "
            f"{settings.backlog}")
    passed_over = [*([said] if passed else []),
                   *(f"{item.id} was dismissed, so it is passed over"
                     for item in free if item.id in queue.dismissed)]
    waiting_skips = _skipped_said(walked, mirrored_too=False)
    empty = "every queued entry waits" if waits else "the queue is empty"
    if not ranked:
        nothing = "every queued entry waits" if waits else "nothing is queued"
        return None, None, [*waiting_skips, *passed_over,
                            f"{nothing}, and no backlog item is ready to work"], walked
    item = ranked[0]
    candidate = Candidate("backlog", item.id, title=item.title)
    reasons = [*waiting_skips, *passed_over,
               empty,
               (
                   f"the backlog's first ready item is {item.id} ({item.status}; tier "
                   f"{_shown(item.tier)}, priority {_shown(item.priority)})"
               )]
    if settings.backlog == OFF:
        reasons.append("oracle.chain.backlog is off: backlog work is started by hand")
    else:
        reasons.append(f"oracle.chain.backlog is {settings.backlog}")
    return candidate, settings.backlog, reasons, walked


def _one_at_a_time(live: Sequence[Live], windows: int) -> list[str]:
    reasons: list[str] = []
    for session in live:
        report = session.report or {}
        if report.get("outcome") == "done":
            reasons.append(
                f"one at a time: session {_label(session)} reported done and waits "
                f"for its teardown"
            )
        elif report.get("outcome") in STUCK_REPORTS:
            note = f": {report['note']}" if report.get("note") else ""
            reasons.append(
                f"one at a time: session {_label(session)} is live and reported "
                f"{report['outcome']}{note}; the chain waits on it, nothing is paused"
            )
        else:
            reasons.append(
                f"one at a time: session {_label(session)} is live ({session.state})"
            )
    if windows:
        plural = "s" if windows != 1 else ""
        reasons.append(f"one at a time: {windows} Claude window{plural} open in the project")
    return reasons


def _label(session: Live) -> str:
    return session.name or session.session_id


def _shown(value: Any) -> str:
    return "none" if value is None else str(value)


def by_hand(queue: Queue, ready: Sequence[Ready],
            waits: Mapping[str, Any] = (),
            items: Mapping[str, tuple[str, str]] | None = None) -> Candidate | None:
    """What ``oracle chain start`` starts with no entry named: the user's start.

    :func:`walk`'s entry taken by hand (a proposal is what the user accepts,
    a mirrored entry starts whatever the setting): the first queued entry
    that ``waits`` does not name (ruling 22), or a waiting entry's dependency
    out of rank (ADR-038 D12), with its ``note``; else the backlog's first
    ready item no entry names. ``None`` when a loop holds an entry above it
    (ADR-038 D11): the chain is the user's to mend, or ``--entry`` names
    one. No setting and no limit is consulted otherwise (D5).
    """
    walked = walk(queue, ChainSettings(), waits, items, by_hand=True)
    if walked.hold is not None:
        return None
    if walked.head is not None:
        candidate = entry_candidate(walked.head)
        skips = _skipped_said(walked)
        if walked.serves is not None:
            skips.append(f"{walked.head.id} starts out of rank: {walked.serves.id} "
                         f"{walked.serves.ref}, above it, waits on it")
        return (replace(candidate, note="Started out of rank: " + "; ".join(skips) + ".")
                if skips else candidate)
    return backlog_candidate(queue, ready)


def out_of_rank_warning(queue: Queue, entry_id: str, settings: ChainSettings,
                        items: Mapping[str, tuple[str, str]] | None = None) -> str | None:
    """Why queued entry ``entry_id`` is not the one the hand-over would start by
    rank, for ``session start`` to warn (ADR-038 D14); ``None`` when it is, or
    when the entry is not queued."""
    entry = next((e for e in queue.entries if e.id == entry_id), None)
    if entry is None or entry.state != QUEUED:
        return None
    waits = waiting(queue, items)
    walked = walk(queue, settings, waits, items)
    if walked.head is not None and walked.head.id == entry_id:
        return None
    if walked.hold is not None:
        first = hold_line(walked.hold)
    elif walked.head is not None:
        first = f"{walked.head.id} {walked.head.ref} is the first runnable entry by rank"
    else:
        first = "no queued entry is runnable by rank"
    own = (f"; {entry_id} waits on " + ", ".join(w.why for w in waits[entry_id])
           if entry_id in waits else "")
    return (f"{entry_id} {entry.ref} is not the queue's next work: {first}{own}. It "
            f"starts all the same")


def backlog_candidate(queue: Queue, ready: Sequence[Ready],
                      item: str | None = None) -> Candidate | None:
    """A ready backlog item no queue entry names, in any state (D18).

    The first by rank, or the one named ``item`` (``oracle chain start
    --item``, a backlog proposal accepted from the phone); ``None`` when there
    is none, or ``item`` is not ready or is named by an entry. One the user dismissed is
    only taken by its name (BUG_287).
    """
    held = _held(queue) | (set(queue.dismissed) if item is None else set())
    ranked = [i for i in rank(ready) if i.id not in held and (item is None or i.id == item)]
    if not ranked:
        return None
    return Candidate("backlog", ranked[0].id, title=ranked[0].title)


def _held(queue: Queue) -> set[str]:
    """The items the backlog fallback passes over: any entry names it, in any
    state (D18), or a live entry serves it (ruling 18)."""
    return ({e.ref for e in queue.entries}
            | {e.serves for e in queue.entries if e.state in OPEN_STATES and e.serves})


# -- the rank and the hours -------------------------------------------------------


def rank(items: Sequence[Ready]) -> list[Ready]:
    """The priority, then the tier, a bug after the ideas of its priority, then the id in natural
    order (D12, ADR-045 ruling 46)."""
    return sorted(items, key=lambda i: rank_key(i.id, i.tier, i.priority, bug=i.bug))


def in_hours(hours: tuple[int, int] | None, now: datetime) -> bool:
    """Is ``now`` inside ``[start, end)``, wrapping past midnight? ``None`` is always."""
    if hours is None:
        return True
    start, end = hours
    hour = now.hour
    if start < end:
        return start <= hour < end
    return hour >= start or hour < end


# -- the inputs, read ---------------------------------------------------------------


def live_sessions(project: dict[str, Any]) -> list[Live]:
    """The live sessions of one project of the ``assess`` document."""
    return [
        Live(row.get("session_id") or "", row.get("name"), row.get("state"), row.get("report"))
        for row in project.get("rows") or []
        if row.get("kind") == ROW_SESSION
    ]


def ready_items(items, item_list) -> list[Ready]:
    """``item_list``'s open items in a ready state of their machine (D12).

    ``items`` is the project's ``WorkItemDomain``, asked for each type's
    machine; the list is read once by the caller.
    """
    ready: dict[str, tuple[str, ...]] = {}
    out: list[Ready] = []
    for item in item_list:
        if item.type not in ready:
            ready[item.type] = items.machine(item.type).states_with_role(READY_ROLE)
        if item.status in ready[item.type]:
            fields = item.fields or {}
            out.append(
                Ready(item.id, item.title, item.status, fields.get("tier"),
                      fields.get("priority"), bug=item.type == "bug")
            )
    return out


def unreproduced_items(items, item_list) -> dict[str, int]:
    """``item_list``'s items in a ``reproduce`` state, with the residue each owes."""
    roles: dict[str, tuple[str, ...]] = {}
    out: dict[str, int] = {}
    for item in item_list:
        if item.type not in roles:
            roles[item.type] = items.machine(item.type).states_with_role(REPRODUCE_ROLE)
        if item.status in roles[item.type]:
            out[item.id] = len(item.residue or [])
    return out


def read_inputs(root: str | Path) -> Inputs:
    """One project's queue, ready backlog items and chain settings, read-only.

    What ``oracle next`` and the watcher's chain step both decide over: the
    queue from the main checkout (or the store, D10), the backlog through
    ``domains/workitem`` with each type's ``ready`` states, ``oracle.chain``
    from the manifest at ``root``. The work items' standing is read when an
    open entry waits: a started one brings its waits back when it is queued
    again (ADR-038 D15).
    """
    from ..core.manifest import Manifest
    from ..domains.workitem import WorkItemDomain

    manifest = Manifest.locate(Path(root))
    items = WorkItemDomain(manifest)
    every = items.list()
    listed = items.still_open(every)
    settings = ChainSettings.from_manifest(manifest)
    queue = read_queue(queue_path(manifest))
    waits = any(e.waits_on for e in queue.entries if e.state in OPEN_STATES)
    return Inputs(
        queue=queue,
        ready=ready_items(items, listed),
        settings=settings,
        unreproduced=unreproduced_items(items, listed) if settings.reproduce_first else {},
        items=item_standings(every, items.machine, manifest.get("oracle.chain.delivered_states"))
        if waits else None,
    )


@dataclass(frozen=True)
class Inputs:
    """What :func:`decide` needs from one project's own records."""

    queue: Queue
    ready: list[Ready]
    settings: ChainSettings
    #: The bugs reproduced first, with the residue each owes (ruling 20).
    unreproduced: dict[str, int] = field(default_factory=dict)
    #: Each work item's ``(standing, status)``, read only when an open entry waits
    #: (ruling 22); ``None`` otherwise.
    items: dict[str, tuple[str, str]] | None = None


def reproduce_outcome(root: str | Path, item_id: str, residue: int | None) -> str:
    """What a reproduce-first session left on its bug, read once it has landed.

    ``red`` when the item is in a ``ready`` state (the bug machine's
    ``reproduced``: RED-CONFIRMED); ``closed`` when it is in no ``reproduce``
    state any more (ALREADY-FIXED or not reproducible closed it), or cannot
    be found; ``owed`` when it is still unreproduced and owes more residue
    than ``residue``, what it owed when the session started (DEVICE-ONLY
    records its live leg so); else ``blind`` (HARNESS-BLIND records only a
    note). Read-only, through ``domains/workitem``.
    """
    from ..core.errors import UsageError
    from ..core.manifest import Manifest
    from ..domains.workitem import WorkItemDomain

    items = WorkItemDomain(Manifest.locate(Path(root)))
    try:
        item = items.get(item_id)
    except UsageError:
        return REPRO_CLOSED
    machine = items.machine(item.type)
    if item.status in machine.states_with_role(READY_ROLE):
        return REPRO_RED
    if item.status not in machine.states_with_role(REPRODUCE_ROLE):
        return REPRO_CLOSED
    if len(item.residue or []) > (residue or 0):
        return REPRO_OWED
    return REPRO_BLIND


def session_end(root: str | Path, session_id: str) -> str:
    """How session ``session_id`` of the project at ``root`` stands, read-only.

    ``live`` while its machine has not ended it; ``done`` once it is in a
    terminal state that is not the abandon one (``torn_down``: merged) with
    no deliverable open (D1: a complete plan, or none); ``open`` torn down
    with a deliverable still open, which only a forced merge reaches;
    ``abandoned``; ``missing`` when no record is there. Read through an inert
    store, as the scan reads, so nothing is written.

    Since ADR-031 D18 ``done`` also asks the session's account of its brief:
    ``met``, or ``left`` naming carriers. Torn down with no deliverable open
    and no such account is ``partial``.

    Whether an ``abandoned`` session was set aside before any work is
    :func:`work_free`'s question (ADR-027 ruling 23, D73), which the chain
    step asks of that answer.
    """
    from ..core.manifest import Manifest
    from ..core.store import InertStore
    from ..domains.session import SessionDomain

    manifest = Manifest.locate(Path(root))
    sessions = SessionDomain(manifest, store=InertStore(Path(manifest.state_root)))
    session = sessions.get(session_id)
    if session is None:
        return END_MISSING
    machine = sessions.machine
    if session.state in machine.states_with_role("abandon"):
        return END_ABANDONED
    if session.state not in machine.terminal:
        return END_LIVE
    if session.plan_open:
        return END_OPEN
    return END_DONE if _accounted(session.brief) else END_PARTIAL


def session_of_host(root: str | Path, host_id: str) -> str | None:
    """The session the host conversation ``host_id`` had last in the project at ``root``,
    live or over (ADR-046 I8), read-only; ``None`` for none."""
    from ..core.manifest import Manifest
    from ..core.store import InertStore
    from ..domains.session import SessionDomain

    manifest = Manifest.locate(Path(root))
    sessions = SessionDomain(manifest, store=InertStore(Path(manifest.state_root)))
    had = [s for s in sessions.list() if s.host_session_id == host_id]
    return max(had, key=lambda s: s.created or 0.0).id if had else None


def work_free(root: str | Path, session_id: str) -> bool:
    """Whether session ``session_id`` was set aside, or stands, before any work.

    ADR-027 ruling 23 (D73), read from the record alone through an inert
    store: no worktree, no branch, no plan and no files, and either still in
    the machine's initial state (registered) or abandoned from it. ``False``
    when the record is gone.
    """
    from ..core.manifest import Manifest
    from ..core.store import InertStore
    from ..domains.session import SessionDomain

    manifest = Manifest.locate(Path(root))
    sessions = SessionDomain(manifest, store=InertStore(Path(manifest.state_root)))
    session = sessions.get(session_id)
    return session is not None and _work_free(session, sessions.machine)


def _work_free(session, machine) -> bool:
    """The record's own reading of :func:`work_free`."""
    if session.worktree or session.branch or session.plan or session.files:
        return False
    if session.state == machine.initial:
        return True
    if session.state not in machine.states_with_role("abandon"):
        return False
    into = [row for row in session.history
            if isinstance(row, dict) and row.get("to") == session.state
            and row.get("from") != session.state]
    return bool(into) and into[-1].get("from") == machine.initial


def _accounted(brief: Any) -> bool:
    """Whether a session's ``brief`` says the brief was met or names its carriers."""
    if not isinstance(brief, dict):
        return False
    if brief.get("state") == "met":
        return True
    return brief.get("state") == "left" and bool(brief.get("carried_by"))


def session_brief(root: str | Path, session_id: str) -> dict | None:
    """Session ``session_id``'s account of its brief (ADR-031 D17), read-only.

    Read through an inert store as :func:`session_end` reads. ``None`` when the
    record is gone or carries no account.
    """
    from ..core.manifest import Manifest
    from ..core.store import InertStore
    from ..domains.session import SessionDomain

    manifest = Manifest.locate(Path(root))
    sessions = SessionDomain(manifest, store=InertStore(Path(manifest.state_root)))
    session = sessions.get(session_id)
    brief = session.brief if session is not None else None
    return brief if isinstance(brief, dict) else None


def session_landed(root: str | Path, session_id: str) -> float | None:
    """When session ``session_id`` was last stamped: for a torn-down one, its teardown.

    The session record's ``heartbeat``, which every transition stamps, read
    through an inert store as :func:`session_end` reads. ``None`` when the
    record is gone or carries none (ruling 21: a turn typed after it is the
    user's).
    """
    from ..core.manifest import Manifest
    from ..core.store import InertStore
    from ..domains.session import SessionDomain

    manifest = Manifest.locate(Path(root))
    sessions = SessionDomain(manifest, store=InertStore(Path(manifest.state_root)))
    session = sessions.get(session_id)
    beat = session.heartbeat if session is not None else None
    return float(beat) if isinstance(beat, (int, float)) and beat else None


def session_landing(root: str | Path, session_id: str) -> dict | None:
    """Session ``session_id``'s final landing record (ADR-031 D2), read-only.

    The record a final ``session teardown`` wrote and its closer completes
    (``exit``, ``wait``, ``at``, ``outcome``...), read through an inert store
    as :func:`session_landed` reads the heartbeat (ADR-031 D6). ``None`` when
    the session record is gone or carries no final landing.
    """
    from ..core.manifest import Manifest
    from ..core.store import InertStore
    from ..domains.session import SessionDomain

    manifest = Manifest.locate(Path(root))
    sessions = SessionDomain(manifest, store=InertStore(Path(manifest.state_root)))
    session = sessions.get(session_id)
    landing = session.final_landing if session is not None else None
    return dict(landing) if landing is not None else None


def read_settings(root: str | Path) -> ChainSettings:
    """``oracle.chain`` of the project at ``root``, and nothing else: what the
    health check reads on each check (ADR-038 D9)."""
    from ..core.manifest import Manifest

    return ChainSettings.from_manifest(Manifest.locate(Path(root)))


def waiting_line(candidate: Candidate) -> str:
    """What the waiting window is told of ``candidate`` (ADR-038 D8)."""
    work = f"{candidate.entry} {candidate.ref}" if candidate.entry else candidate.ref
    return WAITING_LINE.format(work=work)


def not_started(n: int) -> str:
    """How many entries, one after the other, did not come up."""
    return "1 entry did not start" if n == 1 else f"{n} entries in a row did not start"


def idle_line(idle: Mapping[str, Any]) -> str:
    """What an idle chain waits for (ADR-038 D21), from the ledger's ``idle``
    record: that its starts did not come up, the window or the limit that
    holds it, or when it starts by itself. Times are local."""
    said = next((words for name, words in _IDLE_SAID if idle.get(name)), IDLE_DUE)
    window = (idle.get("window") or {}).get("name")
    return said.format(
        work=idle.get("work"), project=idle.get("project"), why=idle.get("withheld"),
        window=f"the window {window}" if window else "a Claude window with no name",
        not_started=not_started(idle.get("failed") or 0), at=_local_time(idle.get("due_epoch"))
    ) + unattended_words(idle.get("session") if not idle.get("window") else None)


def unattended_words(session: str | None) -> str:
    """The words that name a live session left with no window, or none."""
    return "" if not session else (
        f". The session {session} is unfinished and has no window; to go on with it, run "
        f"invariant session resume {session} in a new window")


def lost_line(current: Mapping[str, Any]) -> str:
    """Why the followed start ``current`` has no window, and what
    happens next (ADR-038 D22), from its ``lost`` record; times are local."""
    lost = current["lost"]
    tries = len(current.get("reopens") or [])
    return LOST_WORDS.get(lost.get("why"), LOST_WORDS[LOST_UNKNOWN]).format(
        what=f"{current.get('entry')} {current.get('ref')}", project=lost.get("project"),
        label=lost.get("label") or current.get("session"), tries=tries, next=tries + 1,
        since=_local_time(lost.get("since_epoch")), at=_local_time(lost.get("next_epoch")))


def _local_time(epoch: Any) -> str:
    return (f"{datetime.fromtimestamp(epoch, timezone.utc).astimezone():%H:%M}" if isinstance(epoch, (int, float))
            else "a time not recorded")


def crash_line(session: str) -> str:
    """The first line of the window reopened on ``session``'s conversation (D10)."""
    return CRASH_LINE.format(session=session)


# -- what a start says ----------------------------------------------------------------


def render_prompt(settings: ChainSettings, candidate: Candidate) -> str:
    """A chained start's first prompt: its entry's brief, else ``oracle.chain.prompt``.

    The template is filled with ``{ref}``, ``{title}`` (the ref when there is
    no title) and ``{entry}`` (``new`` for a backlog start, whose entry is
    minted at the start). A reproduce-first start takes
    ``oracle.chain.reproduce_prompt`` instead, whatever its brief (which is
    the fix's), with ``{attempt}`` too (ruling 20). A candidate started out of
    rank ends it with its ``note`` (ADR-038 D14). One that ``looks`` has
    :data:`LOOK_PROMPT` before it, and one whose session does further entries'
    work names them after it (:data:`JOINED_PROMPT`, ADR-046 D22, D23). The
    user's own words are no first prompt: they come after the template and all of
    this, on lines of their own, so nothing is read into them (ADR-045 I26C).
    """
    own = candidate.words and not candidate.reproduce
    if candidate.reproduce:
        prompt = string.Formatter().vformat(settings.reproduce_prompt, (), {
            "ref": candidate.ref,
            "title": candidate.title or candidate.ref,
            "entry": candidate.entry or "new",
            "attempt": candidate.blind + 1,
        })
    elif candidate.brief and not own:
        prompt = candidate.brief
    else:
        prompt = string.Formatter().vformat(settings.prompt, (), {
            "ref": candidate.ref,
            "title": candidate.title or candidate.ref,
            "entry": candidate.entry or "new",
        })
    if candidate.looks:
        look = LOOK_PROMPT.format(ref=candidate.ref, entry=candidate.entry or "new")
        prompt = f"{look} {prompt}"
    if candidate.joined:
        prompt += " " + JOINED_PROMPT.format(
            n=len(candidate.joined), tasks="; ".join(map(_joined_task, candidate.joined)))
    if candidate.note:
        prompt = f"{prompt} {candidate.note}"
    return f"{prompt}{_BEFORE_WORDS}{candidate.brief}" if own and candidate.brief else prompt


_BEFORE_WORDS = f"\n\n{OWN_WORDS}\n"


def routed(prompt: str, lane: str) -> str:
    """A first prompt that names the route ``lane``: at its end, and before the user's own
    words where it has any. Whoever opens the window calls it, since only there is it known
    whether the user's yes to that route holds."""
    said, before, words = prompt.partition(_BEFORE_WORDS)
    return f"{said} {ROUTE_LINE.format(lane=lane)}{before}{words}"


def _joined_task(joined: Mapping[str, Any]) -> str:
    said = JOINED_TASK.format(entry=joined.get("entry"), ref=joined.get("ref"))
    return f"{said}: {str(joined['brief']).rstrip('.')}" if joined.get("brief") else said


def label_for(candidate: Candidate) -> str:
    """The label a chained window is named by: its ref, cut to :data:`LABEL_MAX`.

    A ref with no letter or digit would be refused as a name, so its entry id
    stands in.
    """
    label = candidate.ref[:LABEL_MAX]
    if not any(ch.isalnum() for ch in label):
        return candidate.entry or "chain"
    return label
