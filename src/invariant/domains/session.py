"""The session domain.

The only domain with genuine cross-process concurrency: several sessions run
against one repository at once, which is the situation the whole isolation
protocol exists for. The registry that indexes them is written by everyone, so
it is locked. A session's own record is written by one session and many
processes, its parallel hooks and its commands among them, so every
read-modify-write of it goes through :func:`_changing`, which holds the record's
lock across the load and the save, and holds it for nothing slower (BUG_108).
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import time
import uuid
from collections.abc import Callable, Iterator, Mapping, Sequence
from contextlib import contextmanager, suppress
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, TypeVar

from ..core import blocked, doclock, git, routes, storemigrate
from ..core import plan as plan_reader
from ..core import steps as steps_reader
from ..core.errors import (
    GateFailure,
    LockTimeout,
    ManifestError,
    StateError,
    TransitionError,
    UsageError,
)
from ..core.fsm import Machine
from ..core.machines import ABANDON_ROLE, load_session_machine
from ..core.manifest import MANIFEST_RELPATH, manifest_tracking
from ..core.routes import Choices, Step
from ..core.rules import (
    Evaluated,
    RuleContext,
    check_override_refusal,
    evaluate,
    get_rule,
    guideline_gate_of,
    guideline_override_refusal,
    is_exempt_path,
)
from ..core.stats import Usage, WatermarkSource
from ..core.store import LOCK_TIMEOUT_SECONDS, JsonStore, PreservesUnknownKeys
from .steps import StepsDomain

T = TypeVar("T")

REGISTRY = "registry.json"

#: The two states a session does not come back from. The registry indexes
#: sessions in flight, so a write to a finished record must not re-register it.
_FINISHED = frozenset({"torn_down", "abandoned"})

#: The edge an edit fires, ``isolated --> working: first edit``. Named once so
#: that :meth:`SessionDomain.advance_on_edit` and its documentation cannot
#: disagree about which edge it is.
_FIRST_EDIT_FROM = "isolated"
_FIRST_EDIT_TO = "working"

#: The states that free every docs-lock unit a session holds: it landed, it
#: was torn down, or it was abandoned (ADR-014 D5).
_RELEASES_DOCS_LOCK = frozenset({"merged", "torn_down", "abandoned"})

#: The landing states whose docs are landed and whose code is not: held out of
#: ``abandoned`` unless forced (ADR-014 D6).
_DOCS_ONLY_LANDED = frozenset({"docs_landed", "half_landed"})

#: The gate on ``isolated`` that is asked before there is a worktree (ADR-046 D22).
PARTS_RULE = "session.parts_declared"

#: The rule id a landing override is recorded under: a forced abandon of a
#: session whose docs landed, and a finish forced past a store that no longer
#: holds them (ADR-014 D6).
LANDING_RULE = "session.landing"

#: What a final landing decided about the window that ran it (ADR-031 D2, D3):
#: an exit scheduled, kept open by ``--keep-open``, no host the closer can
#: end, ``oracle.chain.end_window: off``, or not a chained session under
#: ``chained``.
LANDING_EXITS = ("scheduled", "kept_open", "no_closer", "off", "not_chained")

#: What the landing closer found, written once (ADR-031 D5): the person typed
#: after the landing, other work was open, nothing could be read, the window
#: was ended, or the end failed. Since ADR-038 increment 1 the hand-over writes
#: it, and adds three that keep the window: nothing was handed over (withheld,
#: or nothing runnable), the successor never bound, or the person typed and
#: the window was asked to close.
LANDING_OUTCOMES = ("users", "ongoing", "unread", "ended", "failed", "withheld",
                    "unbound", "asked")

#: The work that ran a final teardown (ADR-031 D5): the window's own turn, or
#: a background task, named by the id its background ledger entry carries.
CARRIER_MAIN = "main"
CARRIER_TASK = "task"

#: A carrier's task id is a key of the host's background ledger: a plain name.
_TASK_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")

#: How often a transition judges a record that changed while it was judged,
#: before it is refused with nothing written.
ADVANCE_ATTEMPTS = 5

#: Context a gate needs to know which question it is being asked, derived from
#: the state being ENTERED. ``session.ff_merge_target`` and
#: ``session.push_barrier`` serve double duty — they also fire from the
#: pre-tool-use hook on raw ``git merge`` / ``git push`` commands — so without
#: these flags they would read an empty command string on a machine
#: transition and abstain, which is exactly the inertness AUD-05 describes.
#: ``landing`` says that the session lands: ``guidelines.blocking_verdicts``
#: is a pipeline's gate too, and is asked a little less there (ADR-046 I6).
_GATE_EXTRA_BY_TARGET: dict[str, dict[str, Any]] = {
    "reviewed": {"landing": True},
    "merged": {"merging": True, "landing": True},
    "pushed": {"pushing": True},
}


#: Routes that IDENTIFIED the session, as against merely nominating one.
#:
#: Every member names the session from something the call itself carried: an
#: explicit id, the host identifier, the path the call is aimed at, the
#: worktree the brief names, or the worktree the call is standing in. ``origin``
#: is deliberately absent — it is the last-resort guess, "the only session
#: registered at or above here", and it is the route by which a FOREIGN
#: session's agent was recorded as evidence on a pipeline that never dispatched
#: it (BUG_028). A guess is fine for deciding what to *display*; it is not fine
#: for writing evidence a block-level gate will then read as fact.
PROVEN_ROUTES = frozenset({"explicit", "host", "target", "prompt", "cwd"})


@dataclass(frozen=True)
class LandingStamp:
    """What the CLI read and decided at a final teardown (ADR-031 D2, D3).

    A value (``patterns.rst#domain.value-object``): the person's prompt count
    and the open background entries of the host's attention record, each
    ``None`` when it could not be read, the exit decided, and the closer's
    bound in seconds. The domain names no host and reads no record; it writes
    the stamp onto the session in the save that tears it down, and only when
    no deliverable is open.
    """

    prompts: int | None
    background: tuple[str, ...] | None
    exit: str
    wait: int

    def __post_init__(self) -> None:
        if self.exit not in LANDING_EXITS:
            raise ValueError(f"{self.exit!r} is not a landing exit; one of "
                             f"{', '.join(LANDING_EXITS)}")


@dataclass(frozen=True)
class Resolution:
    """Which session, and on what evidence.

    ``how`` is not decoration. A caller that wants to *record* an attribution —
    binding a host identifier to a session so later calls resolve cheaply, or
    writing pipeline evidence — may only do so when the evidence actually
    identified the session. Learning the wrong mapping from a weak signal would
    be worse than not learning one.
    """

    session: Session | None
    #: explicit | host | target | prompt | cwd | origin | ambiguous | none
    how: str
    candidates: tuple[Session, ...] = ()

    @property
    def proven(self) -> bool:
        """Did the call name this session, or did we pick the only one left?

        The distinction the evidence writers turn on. ``session is not None``
        is not the same question: ``origin`` returns a real session and is
        still a guess.
        """
        return self.session is not None and self.how in PROVEN_ROUTES


@dataclass
class Session(PreservesUnknownKeys):
    """One session's whole record.

    ``to_dict`` and ``from_dict`` come from `core.store.PreservesUnknownKeys`
    and carry the round trip in BOTH directions: a field written before it
    existed loads at its default, and a field this build has never heard of is
    written back rather than deleted (BUG_061).
    """

    id: str
    name: str
    state: str = "registered"
    branch: str | None = None
    worktree: str | None = None
    #: Where the session was registered. A session that has not isolated yet
    #: has no worktree, and without this it would be unfindable — which would
    #: make the very next step, isolating it, impossible.
    origin: str | None = None
    #: The agent host's own session identifier. The only attribution signal
    #: that survives a host resetting the working directory between calls.
    host_session_id: str | None = None
    #: Set when the host session that owned this one ended. The record stays —
    #: it is the evidence of what happened — but a session whose host is gone
    #: is nobody's current session and must stop competing for attribution.
    #:
    #: Spent, not final. A spent binding is exactly the state
    #: :meth:`SessionDomain.resume` picks up from, and replacing it is not the
    #: hand-over ADR-001 D19 forbids: nobody is on the other end to have a
    #: pipeline taken away from them.
    host_ended: bool = False
    #: How many times a host session picked this one up. The count of
    #: :meth:`SessionDomain.resume` calls that succeeded, which is how many
    #: agent-host sessions this one has outlived.
    resumed_count: int = 0
    #: Every host session this one was bound to BEFORE the current one, oldest
    #: first. Provenance, so that a record spanning four Claude sessions can
    #: say which four.
    #:
    #: The *current* binding is ``host_session_id`` and is deliberately not
    #: repeated here: one fact in two places makes "which one is live" a
    #: question about list position. A legacy record seeds this list from the
    #: scalar the first time the binding moves, so nothing has to be migrated
    #: for a session to acquire its own history.
    hosts: list[str] = field(default_factory=list)
    #: The branch this session's worktree was cut from and will merge back
    #: into. Chosen ONCE, in :meth:`SessionDomain.start` — derived from the
    #: main checkout or passed explicitly — and never guessed after that. The
    #: default here is the loader's, for a document missing the key; every
    #: document this library writes carries one.
    base: str = "master"
    files: list[str] = field(default_factory=list)
    #: The deliverable set this session owes, in the order it was recorded.
    #: ``[{"n": int, "title": str, "done": bool, "done_at": float | None}]``.
    #:
    #: A field rather than a file. It is per-session, it is read on the same
    #: turn as the state it qualifies, and it is small — so a second document
    #: would buy a second thing to keep consistent and a second thing to lose.
    #: ``core/plan`` holds every question asked of it; this domain holds the
    #: mutations.
    plan: list[dict] = field(default_factory=list)
    #: When the plan last MOVED. Deliberately **not** ``heartbeat``: that field
    #: anchors the per-transition ``elapsed`` telemetry (ADR-002 D3), so
    #: stamping it on a checklist edit would silently shorten the next
    #: transition's recorded duration — an edit to the record of what a state
    #: cost, made by an operation that is not a transition at all.
    plan_touched: float = 0.0
    #: The decisions this session made (ADR-018 D9), in the order declared:
    #: ``[{"n": int, "id": str | None, "draft": str | None}]``. An entry with
    #: no ``id`` is a draft, which ``docs.decisions_recorded`` holds at the
    #: landing until ``session decisions resolve`` names the need it became.
    #: A field for the reasons ``plan`` is one.
    decisions: list[dict] = field(default_factory=list)
    push_count: int = 0
    history: list[dict] = field(default_factory=list)
    #: Overrides that have been SPENT — a forced transition, a structural edge
    #: walked deliberately, or a one-shot token consumed at a hook. The audit
    #: trail. Silent is not an option the API has.
    overrides: list[dict] = field(default_factory=list)
    #: Overrides the operator has GRANTED and nothing has spent yet: one entry
    #: per rule, carrying the reason and how many calls are left on it.
    #:
    #: This is the appeal that reaches the delivery surface. Every gate the
    #: CLI evaluates could already be passed with `--force --reason`, and the
    #: gates that actually stop an agent are not evaluated by the CLI — twelve
    #: rules fire from hooks, where a blocking verdict was final: no flag, no
    #: marker, no prompt, no recorded exception (BUG_049). A grant here is
    #: consumed by the next evaluation of that rule at a hook, and consuming it
    #: moves a record into `overrides` above.
    pending_overrides: list[dict] = field(default_factory=list)
    #: Enforcement held for an INTERVAL rather than for a call, or ``None``.
    #:
    #: The other half of the position. `pending_overrides` above answers "let
    #: this call through"; this answers "stop asking for the next while", and
    #: they are different wants even though they share a seam. Carries the
    #: reason, the scope that ends it, and the ids explicitly folded in — see
    #: `core.rules.standdown_in_force`, which derives whether it still holds
    #: rather than trusting a flag somebody has to remember to clear.
    standdown: dict | None = None
    heartbeat: float = 0.0
    #: The usage watermark at registration (ADR-002 D3). The earlier reading
    #: the first state's spend is subtracted from; ``None`` where it could not
    #: be observed, which the report renders as such rather than as zero.
    #:
    #: Written and not yet read: the session-side breakdown is forward-looking,
    #: kept in step with the pipeline's rather than removed, and recorded as
    #: such in ADR-002's Consequences (BUG_016 F4).
    usage_at_start: dict | None = None
    #: The host session that baseline was counted against, so a later reader
    #: can tell whether it is commensurable with the readings that follow it.
    #: A rebind moves the binding and leaves this pointing at the old counter,
    #: which is exactly what makes the crossing visible instead of plausible.
    usage_at_start_host: str | None = None
    #: What this session told the NEXT one, oldest first:
    #: ``{"note", "name", "at", "state"}`` per ``invariant session handoff``,
    #: plus ``"consumed": {"at", "how", "session", "host"}`` once a session
    #: claimed the note or somebody dismissed it (IDEA_008). An entry without
    #: that key is unconsumed, so a record written before it existed reads
    #: exactly as it did.
    #:
    #: A field rather than a store, for the reasons ``plan`` is one. And kept
    #: on a record that may already be torn down: a handoff is normally the
    #: LAST thing a session does, after its merge and teardown, so the record
    #: that outlives the worktree is the only place it can live. ``at`` is the
    #: same epoch reading ``heartbeat`` holds, in the machine-local state root.
    handoffs: list[dict] = field(default_factory=list)
    #: How the session said it ended, oldest first (ADR-027 D1, D11):
    #: ``{"outcome", "note", "at", "state"}`` per ``invariant session report``,
    #: ``outcome`` one of :data:`REPORT_OUTCOMES`. An event, like a handoff,
    #: so it is kept on a record that may already be torn down; the oracle's
    #: scan reads the latest one.
    reports: list[dict] = field(default_factory=list)
    #: The session's account of the brief of the queue entry that names it
    #: (ADR-031 D17): ``{"state", "left", "carried_by", "entry", "at"}``,
    #: ``state`` one of :data:`BRIEF_STATES`. ``None`` until ``session
    #: brief`` records one; a later account replaces it. Kept on a record
    #: that may already be torn down, as a report is, since the chain reads
    #: it after the teardown.
    brief: dict | None = None
    #: The account of each ``session sync`` that took in the base branch,
    #: oldest first (ADR-046 D17): ``{"at", "from", "onto", "came_in",
    #: "same", "changed", "gone"}``: the commits of the base branch the change
    #: stood on, the files that differ between them, and the session's own
    #: files whose change is the same, is another, or is no longer there. Only
    #: the newest keeps its lists of files.
    syncs: list[dict] = field(default_factory=list)
    #: The session's legs beyond its repository (ADR-014 D5). The repository
    #: leg is the record's own ``worktree``, ``branch`` and ``base``, so a
    #: record written before legs existed is already a one-repo session and
    #: loads unchanged. A store project adds one store leg,
    #: ``{"kind": "store", "root", "started_at_sha", "lock_spans": [...]}``.
    #: ``started_at_sha`` is the store's HEAD when the session started
    #: (DEC_ADR_014_B142), absent on a session started before it was
    #: recorded or in a store with no commit. The spans say
    #: when the session held each docs-lock unit: ``lease``, ``unit``,
    #: ``acquired_at``, ``acquired_at_sha``, then at release ``released_at``,
    #: ``released_at_sha`` and ``changed`` (the unit's paths that differ
    #: across the span, empty when nothing was written). A span closed by a
    #: back-off carries ``backed_off``; one taken from the session carries
    #: ``taken_over``, ``taken_by`` and ``reason``.
    legs: list[dict] = field(default_factory=list)
    #: How the store's last pull went, for a store project (ADR-014 D7):
    #: ``stale`` when session start, resume or ``docs lock`` could not reach
    #: the store's remote and carried on with the local copy, ``current``
    #: once a pull reached it; ``None`` when no pull ran.
    store_pull: str | None = None
    #: Where each leg landed, for a store project (ADR-014 D6): ``store``, the
    #: store's sha once a release left the session holding no docs-lock unit
    #: (cleared when it takes one again); ``repo``, the base's sha after the
    #: repo merge; ``failed``, the last repo merge that failed
    #: (``{"at", "detail", "head", "base"}``), cleared when the merge lands.
    #: ``None`` for an in-repo project, whose landing is the merge alone.
    #: The final landing joins the same record (ADR-031 D2): ``at``, ``host``,
    #: ``prompts``, ``background``, ``carrier``, ``exit``, ``wait``,
    #: ``outcome`` and ``outcome_at``, written by a teardown with no
    #: deliverable open; :attr:`final_landing` is that part.
    landing: dict | None = None
    #: When ``session start`` registered this session (ADR-031 D12), the
    #: epoch ``oracle chain status`` counts the day's starts by. ``0.0`` for
    #: a record written before the field existed, which is not counted.
    created: float = 0.0
    #: The move this session carries, for one ``store migrate`` started
    #: (ADR-014 D12, increment 7a): ``to``, ``store`` (the store's main
    #: checkout), ``identity``, ``wiring`` (which committed wiring becomes
    #: local after the merge), ``roots`` and ``finished`` (when the move
    #: completed after its repository leg landed). A migrate session keeps its
    #: landing record whichever home its tree resolves to. ``None`` otherwise.
    migrate: dict | None = None
    #: Keys a document carried that this build does not declare, kept verbatim
    #: so that saving the record cannot delete them. Never written under this
    #: name — `to_dict` merges it back at the top level. See
    #: `core.store.PreservesUnknownKeys`.
    _extra: dict[str, Any] = field(default_factory=dict)

    @property
    def is_stranded(self) -> bool:
        """Recorded a worktree that is no longer on disk.

        Touches the filesystem, deliberately: git prunes worktree metadata
        lazily, so ``git worktree list`` still names a directory somebody
        deleted by hand. The directory's existence is the signal that does not
        lag. A session that never isolated is not stranded — it has nothing to
        be missing.
        """
        if not self.worktree:
            return False
        try:
            return not Path(self.worktree).exists()
        except OSError:
            return False

    # -- the plan, read through the one module that owns the questions --
    #
    # Four one-line properties rather than four call sites doing the
    # arithmetic. `plan_complete` is the reason: an empty plan is *unplanned*
    # rather than finished, a later increment switches an entire mode on that,
    # and the obvious inline spelling (`done == total`) gets it backwards for
    # exactly the case that matters.

    @property
    def plan_total(self) -> int:
        return plan_reader.progress(self.plan).total

    @property
    def plan_open(self) -> list[dict]:
        """The deliverables still owed, in the order they were recorded."""
        return list(plan_reader.progress(self.plan).remaining)

    @property
    def plan_done_count(self) -> int:
        return plan_reader.progress(self.plan).done

    @property
    def plan_complete(self) -> bool:
        """Every recorded deliverable is done, and there is at least one."""
        return plan_reader.progress(self.plan).complete

    @property
    def landing_state(self) -> str | None:
        """How far the session has landed (ADR-014 D6), or ``None``.

        ``docs_landed``: the store leg landed and the repo has not, the normal
        state during implementation. ``half_landed``: the same, after a repo
        merge failed. ``landed``: the repo merge landed too. ``None`` when no
        store leg landed and no merge did (every in-repo session).
        """
        landing = self.landing or {}
        if landing.get("repo"):
            return "landed"
        if not landing.get("store"):
            return None
        return "half_landed" if landing.get("failed") else "docs_landed"

    @property
    def final_landing(self) -> dict | None:
        """The landing record of a final teardown (ADR-031 D2), or ``None``.

        The part of :attr:`landing` that carries ``exit``: a store landing
        alone (ADR-014 D6) is not one.
        """
        landing = self.landing
        return landing if isinstance(landing, dict) and landing.get("exit") else None


#: The command that takes a session into a state, where one does more than write it.
_STEP_INTO = {"reviewed": routes.REVIEWING, "merged": routes.MERGING, "pushed": routes.PUSHING,
              "isolated": routes.HELD, "torn_down": routes.HELD}


def step_into(target: str) -> Step:
    """The step of a session's own into ``target``, and what pushes it through."""
    return _STEP_INTO.get(target) or routes.task_moves_to(target)


class SessionDomain:
    def __init__(
        self,
        manifest,
        store: JsonStore | None = None,
        watermarks: WatermarkSource | None = None,
        clock=time.time,
        host_alive=None,
        lock_timeout: float = LOCK_TIMEOUT_SECONDS,
        setting_facts=None,
        mac_settings=None,
    ) -> None:
        self.manifest = manifest
        self.store = store or JsonStore(manifest.state_root)
        #: Whether a docs-lease holder's host process runs (ADR-014 D5):
        #: ``lease -> True | False | None``. Injected by the CLI, which may read
        #: the oracle's attention sidecar; ``None`` here means nobody can tell,
        #: so a lease goes stale on its heartbeat alone.
        self.host_alive = host_alive
        self.machine: Machine = load_session_machine(manifest)
        #: Injected by the CLI (ADR-002 D2). ``None`` is normal: transitions
        #: then record ``usage: None``, which the report reads as "not
        #: observed" and never as "cost nothing".
        self.watermarks = watermarks
        self.clock = clock
        #: How long a writer waits for the record's lock. A person's command
        #: waits the store's time; a hook passes its host's budget.
        self.lock_timeout = lock_timeout
        #: What ``config.changes_signed`` asks at a merge (ADR-045 I17), as
        #: ``RuleContext`` takes them. Injected by the CLI; ``None`` is a merge
        #: judged without them, which the verdict says.
        self.setting_facts = setting_facts
        self.mac_settings = mac_settings

    def _reading(self, host_session_id: str | None) -> tuple[dict | None, str | None]:
        """Read the watermark and the counter it came from, or give up quietly.

        A transition is the record that something happened. Letting a
        telemetry read fail it would make measurement a reason for the engine
        to refuse — the trade ADR-002 declines everywhere else too.

        The host session travels with the reading for the reason
        ``domains/pipeline`` records it too: a cumulative count is
        commensurable only with another taken from the same transcript, and
        :meth:`adopt_host_session` can move the binding underneath a session
        that has already recorded some.
        """
        if self.watermarks is None or not host_session_id:
            return None, None
        try:
            usage = self.watermarks.watermark(host_session_id)
        except Exception:  # noqa: BLE001 - see the docstring
            return None, None
        if not isinstance(usage, Usage):
            return None, None
        return usage.to_dict(), host_session_id

    # -- lookup --------------------------------------------------------

    def _path(self, session_id: str) -> str:
        return _session_path(session_id)

    def get(self, session_id: str) -> Session | None:
        raw = self.store.read(self._path(session_id))
        return Session.from_dict(raw) if raw else None

    def told(self, session_id: str, what: str, make: Callable[[Session], T]) -> T | None:
        """What ``make`` makes of the session, ``None`` where there is none. ``what`` names it for a
        store that keeps it (``core/store.JsonStore.made``), for a reader of every record that needs
        little of each."""
        return self.store.made(self._path(session_id), what,
                               lambda raw: make(Session.from_dict(raw)) if raw else None)

    def require(self, session_id: str) -> Session:
        session = self.get(session_id)
        if session is None:
            raise UsageError(
                f"no session {session_id!r}; 'invariant session list' shows the "
                f"registered ones"
            )
        return session

    def list(self) -> list[Session]:
        return [
            s
            for s in (self.get(sid) for sid in self.store.list_ids("sessions"))
            if s is not None
        ]

    def current(
        self,
        cwd: Path | None = None,
        *,
        strict: bool = True,
        target: Path | str | None = None,
        host_session_id: str | None = None,
    ) -> Session | None:
        """The session this invocation belongs to.

        Resolution order, most reliable first:

        1. An explicit ``INVARIANT_SESSION_ID``.
        2. The **host's** session identifier, when the caller supplies one.
        3. The session whose worktree contains the **file the call names** —
           written to, or read.
        4. The session whose worktree contains the working directory.
        5. The single session registered at or above the working directory.

        Orders 2 and 3 exist because order 4 cannot be relied on. A host may
        reset the working directory to the project root between tool calls, and
        when it does, every concurrent session looks identical from the main
        checkout — so cwd-based attribution fails precisely when more than one
        session is live, which is the case the isolation rules exist for.

        Order 3 is what unblocks an edit. The host identifier is only present
        on a hook payload, and a session registered before it was recorded has
        none, so order 2 can be silently unavailable — and the documented
        remedy, ``INVARIANT_SESSION_ID``, is an environment variable that an
        Edit tool call has no way to carry. The destination path does not
        depend on the caller's environment at all. It is not only for edits:
        recording a docs read resolves through the same order, because a read
        names its path in the same payload key and for the same reason
        (BUG_010).

        ``target`` ranks below the host identifier deliberately: who is writing
        beats where the bytes land, so a session writing into a peer's worktree
        stays attributed to the writer and remains a detectable violation
        rather than a silent reattribution.

        ``strict=False`` turns an unresolvable origin into ``None`` rather than
        an error. Ambiguity is a normal state for an advisory caller — a hook
        firing in the main checkout while several sessions are live — and one
        that must not be reported by failing, because a hook that fails denies
        the tool call that would have resolved it.
        """
        resolution = self.resolve(cwd, target=target, host_session_id=host_session_id)
        if resolution.how == "ambiguous" and strict:
            raise UsageError(ambiguity_message(list(resolution.candidates)))
        return resolution.session

    def resolve(
        self,
        cwd: Path | None = None,
        *,
        target: Path | str | None = None,
        host_session_id: str | None = None,
    ) -> Resolution:
        """:meth:`current`, plus *how* it decided.

        Callers that only need the answer use ``current``. The ``how`` matters
        to one caller: a hook that has just learned which session a host
        identifier belongs to, which may only record that mapping when the
        evidence actually identified the editor.
        """
        explicit = os.environ.get("INVARIANT_SESSION_ID")
        if explicit:
            return Resolution(self.get(explicit), "explicit")

        matched = self.by_host_session(host_session_id)
        if matched is not None:
            return Resolution(matched, "host")

        # The edit's destination, not the caller's location. A host runs hooks
        # from the project root and resets the working directory between tool
        # calls, so with several sessions live, cwd names nobody — which is
        # exactly when the isolation rules need an answer. The path being
        # written to is inside one session's worktree and no other's.
        if target is not None:
            owner = self.by_worktree_containing(target)
            if owner is not None:
                return Resolution(owner, "target")

        cwd = Path(cwd or Path.cwd()).resolve()
        here = self.by_worktree_containing(cwd)
        if here is not None:
            return Resolution(here, "cwd")

        # No worktree contains the working directory. Fall back to where the
        # session was registered: a session that has not isolated yet has no
        # worktree at all, and one that just isolated leaves the caller
        # standing in the origin. Both need to stay addressable.
        candidates = self.origin_candidates(cwd, host_session_id=host_session_id)
        if len(candidates) == 1:
            return Resolution(candidates[0], "origin")
        if len(candidates) > 1:
            return Resolution(None, "ambiguous", tuple(candidates))
        return Resolution(None, "none")

    def resolve_name(self, query: str) -> tuple[Session | None, list[Session]]:
        """Find a session by the thing a human would type.

        A ladder, first hit wins, and each rung is narrower than the one below
        so that an exact answer is never beaten by a fuzzy one:

        1. an exact session **id**;
        2. an exact **name** — which carries the id, so it is unique;
        3. a **bare slug** — the name without its id, which is what somebody
           reading a task list would type;
        4. a unique **name prefix**.

        Rungs 2 to 4 are :func:`name_rank`'s, which is where their order is
        written down. ``domains/stats`` climbs the same three over telemetry
        records, and a second spelling of this precedence would drift without
        either copy ever looking wrong.

        Returns ``(session, [])`` on a hit, ``(None, candidates)`` when a rung
        matched more than one, and ``(None, [])`` when nothing matched.
        Ambiguity is handed back rather than raised because this is also the
        lookup a *display* caller uses, and it must be able to describe the
        situation without failing; the caller that needs a refusal builds one
        from :func:`name_ambiguity_message`.

        Rungs 2 to 4 are scoped to :meth:`live`, because a torn-down session is
        not something to resume by name. Rung 1 is **not**, deliberately: an id
        that names a finished session should be told it is finished, and "no
        session 'abcd1234'" is a worse answer than "that one was torn down".
        """
        if not query:
            return None, []

        by_id = self.get(query)
        if by_id is not None:
            return by_id, []

        ranked = [(name_rank(s.name, s.id, query), s) for s in self.live()]
        for rung in (RANK_FULL_NAME, RANK_BARE_SLUG, RANK_NAME_PREFIX):
            hits = [s for rank, s in ranked if rank == rung]
            if len(hits) == 1:
                return hits[0], []
            if len(hits) > 1:
                return None, hits
        return None, []

    def by_worktree_containing(self, path: Path | str) -> Session | None:
        """The live session whose worktree contains ``path``, deepest first."""
        try:
            resolved = Path(path).resolve()
        except OSError:
            return None
        best: Session | None = None
        best_len = -1
        for session in self.list():
            if session.state in {"torn_down", "abandoned"}:
                continue
            if not session.worktree or session.is_stranded:
                continue
            try:
                worktree = Path(session.worktree).resolve()
            except OSError:
                continue
            # Deepest match wins, so a nested worktree beats its parent.
            inside = resolved == worktree or worktree in resolved.parents
            if inside and len(str(worktree)) > best_len:
                best, best_len = session, len(str(worktree))
        return best

    def live(self) -> list[Session]:
        return [s for s in self.list() if s.state not in {"torn_down", "abandoned"}]

    def attributable(self, host_session_id: str | None = None) -> list[Session]:
        """Live sessions that could plausibly be the caller.

        Three kinds are excluded, and each exclusion removes a candidate that
        was never a real answer:

        * **Stranded** — a worktree was recorded and is no longer on disk. The
          session cannot be worked in, and left in the list it pads every
          ambiguity report forever.
        * **Host ended** — the host session that owned it is gone. Whoever is
          asking, it is not them.
        * **Bound elsewhere** — owned by a different host session. Under a 1:1
          binding that is a definite no, not an unknown.

        A session with no worktree at all is *not* excluded: registering
        without isolating is legitimate — a device soak owns no code — and the
        binding is host-to-session, never host-to-worktree.
        """
        out = []
        for session in self.live():
            if session.host_ended or session.is_stranded:
                continue
            if (
                host_session_id
                and session.host_session_id
                and session.host_session_id != host_session_id
            ):
                continue
            out.append(session)
        return out

    def origin_candidates(
        self, cwd: Path | None = None, host_session_id: str | None = None
    ) -> list[Session]:
        """Attributable sessions registered at or above ``cwd``.

        Split out from :meth:`current` so that a caller which must not fail on
        ambiguity can still describe it.
        """
        cwd = Path(cwd or Path.cwd()).resolve()
        return [
            s
            for s in self.attributable(host_session_id)
            if s.origin and _contains(Path(s.origin), cwd)
        ]

    def by_host_session(self, host_session_id: str | None) -> Session | None:
        """Find the session belonging to a host session identifier.

        Matches a recorded identifier exactly, and otherwise falls back to the
        derived short form. The fallback is what makes this work for sessions
        registered before the identifier was recorded at all — no migration,
        no re-registration.
        """
        if not host_session_id:
            return None

        # A session whose host ended is not a match for anyone, including the
        # host id it used to carry: a new host session reusing the record would
        # inherit somebody else's pipeline and file set.
        live = [s for s in self.live() if not s.host_ended]

        for session in live:
            if session.host_session_id and session.host_session_id == host_session_id:
                return session

        slug = host_slug(host_session_id)
        if not slug:
            return None
        for session in live:
            # Only an *unbound* session may be claimed by the derived short
            # form. One already bound to a different host is a coincidence of
            # naming, not a match.
            if session.id == slug and not session.host_session_id:
                return session
        return None

    def adopt_host_session(
        self, session_id: str, host_session_id: str, force: bool = False
    ) -> Session:
        """Bind a host session to this session, 1:1 in both directions.

        Rebinding is refused rather than silently allowed. A session that
        changes hands keeps its pipeline, its evidence and its declared file
        set, so the new owner would inherit work it never did — and the old
        owner would keep editing a session that no longer answers to it.

        What a forced rebind deliberately does **not** do is touch the usage
        watermarks already recorded. They were counted against the outgoing
        host session's transcript and re-baselining them would invent readings
        nobody took. Each is stored with the counter it came from, so the one
        state that spans the rebind is declined by ``core/stats`` and named as
        unattributable instead of rendering as a measured spend (BUG_014).
        """
        other = None if force else self.by_host_session(host_session_id)
        with self._changing(session_id) as session:
            if not force:
                self._refuse_live_binding(session, host_session_id)
            if other is not None and other.id != session.id:
                raise UsageError(
                    f"this host session already owns session {other.id} "
                    f"({other.name}). One host session, one invariant session."
                )
            self._bind_host(session, host_session_id)
        self._register(session)
        return session

    @staticmethod
    def _refuse_live_binding(session: Session, host_session_id: str) -> None:
        """Refuse to take a session from a host that is still there."""
        # `and not session.host_ended` narrows this by one clause, and the
        # clause is the whole session-outlives-its-host feature. A binding
        # whose host has ENDED is spent: there is nobody on the other end to
        # have a pipeline, an evidence trail or a file set taken away from
        # them, so replacing it is not the hand-over this refusal exists to
        # prevent. Only a LIVE binding is.
        if (
            session.host_session_id
            and not session.host_ended
            and session.host_session_id != host_session_id
        ):
            raise UsageError(
                f"session {session.id} is bound to a LIVE host session. "
                f"Rebinding would hand over its pipeline and file set to an "
                f"owner that never did the work; pass force to do it "
                f"deliberately.\n"
                f"  A binding whose host has ENDED is spent, and picking the "
                f"session up again is not that hand-over:\n"
                f"    invariant session resume {session.name}"
            )

    @staticmethod
    def _bind_host(session: Session, host_session_id: str) -> None:
        """Set the binding on a record being changed. The one place any route does it.

        Extracted so that :meth:`adopt_host_session` and :meth:`resume` cannot
        disagree about what binding a host *means*, because two of the three
        things it does are easy to leave out and expensive to leave out:

        * **``host_ended`` is cleared.** :meth:`by_host_session` filters on it,
          so a session whose binding was replaced while the flag was still set
          resolves to nobody for every subsequent hook in the new host — the
          session would be picked up and instantly unaddressable.
        * **The outgoing id is kept.** A record spanning several host sessions
          should be able to say which ones. The list seeds itself from the
          scalar the first time the binding moves, so a legacy record acquires
          its own history without a migration, and an id already in the list is
          not appended twice: how *many* times the session was picked up is
          ``resumed_count``'s question, not this list's.
        """
        outgoing = session.host_session_id
        if outgoing and outgoing != host_session_id and outgoing not in session.hosts:
            session.hosts.append(outgoing)
        session.host_session_id = host_session_id
        session.host_ended = False

    def end_host_session(self, host_session_id: str) -> Session | None:
        """Note that the host session owning a session has ended.

        The session is *not* abandoned. It may hold unmerged work in a live
        worktree, and destroying that because a terminal closed would be the
        library doing the one thing it exists to prevent. It stops being an
        attribution candidate, which is the part that was causing harm, and
        ``doctor`` reports it as needing a decision.
        """
        found = self.by_host_session(host_session_id)
        if found is None:
            return None
        with self._changing(found.id) as session:
            # Bound to another host since, which has not ended, or finished.
            if session.host_session_id != found.host_session_id or session.state in _FINISHED:
                return None
            session.host_ended = True
        self._register(session)
        return session

    # -- outliving a host session --------------------------------------

    def resumable(self, cwd: Path | None = None) -> list[Session]:
        """Sessions waiting to be picked up by a new host session.

        The **exact complement** of :meth:`attributable`'s host-ended
        exclusion. That method answers "who could be calling right now", and a
        session whose host is gone is definitely not the caller; this one
        answers "what did somebody put down here", and only a session whose
        host is gone qualifies. The two lists are disjoint by construction and
        that is the point of writing this from :meth:`live` rather than
        widening ``attributable`` with a flag: widening it would make every
        caller of the attribution path — the hooks that decide whether an edit
        is allowed — start seeing candidates that are provably not them, which
        is the ambiguity the 1:1 binding exists to remove.

        The other two filters remove candidates that are not really on offer.
        A **stranded** session has no worktree to work in. A session registered
        somewhere else is somebody else's; ``origin`` is compared the same way
        :meth:`origin_candidates` compares it, so "here" means the same thing
        in both.

        Ordered by when the session last MOVED — the later of the plan's last
        edit and the last transition — because the useful default when a list
        is offered is the thing most recently put down.
        """
        cwd = Path(cwd or Path.cwd()).resolve()
        out = [
            s
            for s in self.live()
            if s.host_ended
            and not s.is_stranded
            and s.origin
            and _contains(Path(s.origin), cwd)
        ]
        out.sort(key=lambda s: max(s.plan_touched, s.heartbeat), reverse=True)
        return out

    def resume(
        self,
        session_id: str,
        host_session_id: str | None = None,
        force: bool = False,
    ) -> Session:
        """Bind a new host session to work that is already under way.

        The operation this whole increment exists for: a plan needing several
        agent-host sessions runs on ONE invariant session, and merges once, at
        the end. Without it the second host session starts a second session,
        the plan forks, and two branches hold half the work each.

        Resumption is never automatic. A host session that finds a resumable
        session has not thereby claimed it — picking up somebody's unfinished
        work is a decision with consequences (its pipeline state, its declared
        file set and its branch all come along), so it is a command somebody
        runs.

        What it refuses, and why each refusal is a refusal rather than a
        warning:

        * **Torn down or abandoned.** There is nothing to resume. The record is
          kept as evidence and the work, if any, is elsewhere.
        * **Merged or pushed**, without ``force``. The deliverable set already
          landed. Accumulating new commits onto a merged branch puts them
          behind a spent ``push_barrier``, so they would be finished work with
          no route out of the session that holds them.
        * **Stranded.** The worktree is gone. The branch may still hold the
          commits, so this says so rather than offering a cleanup that would
          discard them.
        * **Bound to a live host.** That is the hand-over ADR-001 D19 forbids,
          and resume must not become a back door to it.
        * **The resuming host already owns a live session.** One host session,
          one invariant session — the same rule :meth:`start` enforces, in the
          same shape, because arriving at it by a different command does not
          make it a different rule.
        """
        host_session_id = host_session_id or os.environ.get("INVARIANT_HOST_SESSION_ID")
        seen = self.require(session_id)
        other = self.by_host_session(host_session_id) if not force else None
        # Read for the NEW host, so the row's `usage` watermark is counted from
        # it: the seam where the counter changes identity sits on a row that
        # says it is a seam (ADR-002 D3, BUG_014).
        reading = self._reading(host_session_id or seen.host_session_id)
        with self._changing(session_id) as session:
            self._refuse_resume(session, host_session_id, force)
            if other is not None and other.id != session.id:
                raise UsageError(
                    f"this host session already owns session {other.id} "
                    f"({other.name}, {other.state}).\n"
                    f"  Finish it first: invariant session teardown --id "
                    f"{other.id}\n"
                    f"  Or end it deliberately: invariant session transition "
                    f"abandoned --id {other.id} --force --reason '<why>'"
                )
            previous_host = session.host_session_id
            if host_session_id:
                self._bind_host(session, host_session_id)
            # No host identifier to bind to: the record keeps its spent binding
            # untouched. Clearing `host_ended` with a stale id would hand the
            # session straight back to the host that ended, through
            # `by_host_session`, and put it back into `attributable` for everyone
            # else — the widening this method is careful not to do.

            session.resumed_count += 1
            session.plan_touched = self._note(
                session,
                "resumed",
                reading,
                extra={
                    "resumed": True,
                    "host": host_session_id,
                    "previous_host": previous_host,
                },
            )
        self._register(session)
        return session

    @staticmethod
    def _refuse_resume(session: Session, host_session_id: str | None, force: bool) -> None:
        """Why the session as it stands cannot be picked up; see :meth:`resume`."""
        if session.state in {"torn_down", "abandoned"}:
            raise UsageError(
                f"session {session.name} is {session.state}; there is nothing "
                f"to resume — start a new one with "
                f"'invariant session start <task-name>'"
            )
        if session.state in {"merged", "pushed"} and not force:
            raise UsageError(
                f"session {session.name} is {session.state}: its deliverable "
                f"set already landed.\n"
                f"  Accumulating onto a merged branch puts those commits "
                f"behind a spent push_barrier, with no route out of this "
                f"session.\n"
                f"  Start a new session for the next piece of work, or pass "
                f"force if this really is the same one."
            )
        if session.is_stranded:
            raise UsageError(
                f"session {session.name} recorded a worktree that is no longer "
                f"on disk:\n"
                f"  {session.worktree}\n"
                f"  The branch {session.branch or '(none recorded)'} may still "
                f"hold the work; 'invariant session reap' abandons the session "
                f"only once the branch is gone too."
            )
        if (
            not force
            and session.host_session_id
            and not session.host_ended
            and session.host_session_id != host_session_id
        ):
            raise UsageError(
                f"session {session.name} is bound to a LIVE host session. "
                f"Resuming it would hand its pipeline and file set to an "
                f"owner that never did the work — the hand-over the binding "
                f"refuses everywhere else, and this must not be a back door "
                f"to it. Wait for that host to end, or pass force to take it "
                f"over deliberately."
            )

    def reap_stranded(self, dry_run: bool = False) -> list[Session]:
        """Abandon sessions whose worktree *and* branch are both gone.

        Deliberately narrow. A missing worktree alone is not enough — a
        worktree can be removed while its branch still holds unmerged commits,
        and that work is recoverable. Once the branch is gone too there is
        nothing left to protect, and the record is kept as evidence rather than
        deleted.
        """
        existing = {
            b.strip().lstrip("+* ")
            for b in _branch_names(self.manifest.root)
        }

        def gone(session: Session) -> bool:
            return session.is_stranded and session.branch not in existing

        reaped: list[Session] = []
        for session in self.live():
            if not gone(session) or session.landing_state in _DOCS_ONLY_LANDED:
                continue
            if not dry_run:
                session = self._abandon_lost(session.id, gone, lambda s: {
                    "from": s.state, "reason": "worktree and branch both gone"})
            if session is not None:
                reaped.append(session)
        return reaped

    def _abandon_lost(
        self, session_id: str, gone: Callable[[Session], bool],
        row: Callable[[Session], dict],
    ) -> Session | None:
        """Abandon a session that is still ``gone`` as its record stands now.

        ``None`` with nothing written when it finished, its docs landed (held
        out of abandoned unless forced, ADR-014 D6), or its worktree came
        back, since the caller looked.
        """
        with self._changing(session_id) as session:
            if (session.state in _FINISHED or session.landing_state in _DOCS_ONLY_LANDED
                    or not gone(session)):
                return None
            session.history.append({"to": "abandoned", **row(session)})
            session.state = "abandoned"
        self.release_docs_lock(session)
        self._deregister(session.id)
        return session

    # -- lifecycle -----------------------------------------------------

    def start(
        self,
        name: str,
        session_id: str | None = None,
        base: str | None = None,
        host_session_id: str | None = None,
        force: bool = False,
        parked: bool = False,
    ) -> Session:
        """Register a session.

        ``parked`` registers one for a later host to pick up rather than for
        the caller: no host is bound, whatever the environment says, its
        identifier is fresh rather than the caller's, and it is recorded as
        put down, so :meth:`resumable` offers it and ``session resume`` binds
        it. The plan `docs assess --plan` records sits on one (ADR-016
        ruling 9); the command that records it is not the one that does the
        work.
        """
        if parked:
            host_session_id = None
            if session_id is None:
                session_id = uuid.uuid4().hex[:8]
                while self.get(session_id) is not None:
                    session_id = uuid.uuid4().hex[:8]
        else:
            host_session_id = host_session_id or os.environ.get("INVARIANT_HOST_SESSION_ID")
        slug = _slug(name)

        # Checked before the identifier is settled, so the refusal explains the
        # real problem. Deriving the id from the host means a second attempt
        # collides on the id too, and "session 'aaaa1111' already exists" tells
        # nobody that the rule they hit was one-session-per-host.
        #
        # One host session owns at most one LIVE invariant session. Two would
        # reintroduce the ambiguity the binding exists to remove, and the
        # second would be indistinguishable from the first for the rest of its
        # life. Owning a *worktree* stays optional — a device soak with no code
        # is a legitimate session — so this is a check on the binding, never on
        # isolation.
        if host_session_id:
            existing = self.by_host_session(host_session_id)
            if existing is not None:
                raise UsageError(
                    f"this host session already owns session {existing.id} "
                    f"({existing.name}, {existing.state}).\n"
                    f"  Finish it first: invariant session teardown --id "
                    f"{existing.id}\n"
                    f"  Or end it deliberately: invariant session transition "
                    f"abandoned --id {existing.id} --force --reason '<why>'"
                )

        origin = str(git.toplevel(self.manifest.root) or self.manifest.root)

        # The base is the branch the main checkout is on, unless the caller
        # named one. It used to default to a literal `master`, and a
        # repository whose default branch is `main` found out at
        # `isolate --execute` — `fatal: invalid reference: master` — because a
        # base is read by nothing before the step that cannot proceed without
        # it. A checkout that cannot name its branch (detached, or not a
        # repository) REFUSES rather than falling back: a wrong base is
        # discovered at isolate or merge time, which is the worst place.
        if base is None:
            base = git.current_branch(Path(origin))
            if not base:
                raise UsageError(
                    f"cannot derive a base branch: {origin} has no branch "
                    f"checked out (detached HEAD, or not a git repository).\n"
                    f"  Name one: invariant session start {name} --base <branch>"
                )

        # The failure this whole feature exists to prevent: a plan silently
        # forking into two sessions because the second Claude session started
        # a fresh one under the same task name. A warning printed above a
        # successful `start` is prose-as-control-flow — it does not stop the
        # fork, and by the time anyone reads it there are two branches holding
        # half the work each. So it refuses, in the same shape as the
        # one-session-per-host refusal above: name the address, say what state
        # it is in and how far along, give the command that picks it up, and
        # offer the escape for a genuinely separate session.
        #
        # Scoped to RESUMABLE sessions, not to live ones. A name in use by a
        # session somebody is currently working in is not a plan waiting to be
        # picked up, and refusing there would block a second concurrent
        # session on a related task for no reason.
        if not force:
            for candidate in self.resumable(cwd=Path(origin)):
                if candidate.name == qualified_name(slug, candidate.id):
                    raise UsageError(self._would_fork_a_plan_message(candidate))

        # Prefer the host's own short form as the identifier, so a session
        # registered by hand and one seen by a hook agree without being told.
        requested = session_id or os.environ.get("INVARIANT_SESSION_ID")
        if requested:
            if self.get(requested) is not None:
                raise UsageError(f"session {requested!r} already exists")
            session_id = requested
        else:
            # A DERIVED identifier that is taken is not an error: a host
            # session that finished one session and starts another derives the
            # same slug from the same host id, and the record of the finished
            # one is deliberately kept. Falling back keeps that legal.
            session_id = host_slug(host_session_id) or uuid.uuid4().hex[:8]
            if self.get(session_id) is not None:
                session_id = uuid.uuid4().hex[:8]

        baseline, baseline_host = self._reading(host_session_id)
        now = self.clock()
        session = Session(
            id=session_id,
            # Qualified HERE, after the identifier is settled — including on
            # the uuid4 fallback path, where until this line there is no id to
            # append.
            name=qualified_name(slug, session_id),
            base=base,
            origin=origin,
            host_session_id=host_session_id,
            heartbeat=now,
            created=now,
            usage_at_start=baseline,
            usage_at_start_host=baseline_host,
            host_ended=parked,
        )
        self._record_store_start(session)
        with self.store.lock(self._path(session.id), timeout=self.lock_timeout):
            # Asked again where it holds: a second start of the same id would
            # write over the first one's record.
            if self.get(session.id) is not None:
                raise UsageError(f"session {session.id!r} already exists")
            self._save(session)
        self._register(session)
        return session

    def _record_store_start(self, session: Session) -> None:
        """Open the store leg with ``started_at_sha``, the store's HEAD now
        (DEC_ADR_014_B142), so the store files the session's change touches can
        be told from the store's history. Nothing for an in-repo project, and
        no sha for a store with no commit yet."""
        if self.manifest.store is None:
            return
        sha = git.resolve_commit(Path(self.manifest.store.root), "HEAD")
        if sha:
            self._store_leg(session)["started_at_sha"] = sha

    def _would_fork_a_plan_message(self, candidate: Session) -> str:
        """What to do instead of starting a second session for one plan."""
        lines = [
            (
                "a session for this task is already open and waiting for a "
                "host session:"
            ),
            (
                f"  {candidate.name}  [{candidate.state}]  "
                f"{plan_reader.progress(candidate.plan).describe()}"
            ),
        ]
        lines += [f"    {line}" for line in plan_reader.render_lines(candidate.plan)]
        lines += [
            (
                "Its plan is the one this work belongs to. Pick it up rather "
                "than forking it:"
            ),
            f"  invariant session resume {candidate.name}",
            (
                "If this really is a separate piece of work that happens to "
                "share a name, add --force."
            ),
        ]
        return "\n".join(lines)

    def isolation_plan(self, session: Session) -> dict[str, str]:
        """Where this session's worktree and branch would go.

        Derived from the session identifier so that two sessions never collide.
        Placed beside the repository by default, so that the worktree is not
        itself a tracked path; ``session.worktree_dir`` moves it, including to a
        directory inside the repository, for hosts that trust one location and
        confirm every other.
        """
        root = git.toplevel(self.manifest.root) or self.manifest.root
        prefix = self.manifest.get("session.worktree_prefix") or f"{root.name}-wt"
        parent = root.parent
        configured = self.manifest.get("session.worktree_dir")
        if configured:
            configured = Path(str(configured)).expanduser()
            parent = configured if configured.is_absolute() else root / configured
        return {
            "worktree": str(parent / f"{prefix}-{session.id}"),
            "branch": f"session/{session.id}",
            "base": session.base,
        }

    def _refuse_before_isolating(self, session: Session) -> None:
        """Ask what would hold ``isolated`` before a worktree is made: the edge's gates are
        asked after it, and this one is about whether there may be one (ADR-046 D22)."""
        blocking = [v for v in self.pending_gates(session, "isolated")
                    if v.rule_id == PARTS_RULE and v.blocks]
        if blocking:
            raise GateFailure("this task says first which files it changes, so no worktree "
                              "was made", verdicts=blocking)

    def set_aside(self, session_id: str, reason: str) -> Session:
        """End a session that did no work, so that it reads as such (ADR-027 D73): a plan or
        a file list it wrote down all the same goes into its history. Done twice, it is done."""
        with self._changing(session_id) as session:
            if session.state == "abandoned":
                return session
            if session.plan or session.files:
                self._note(session, "nothing of this was begun", (None, None),
                           extra={"plan": session.plan, "files": session.files})
                session.plan, session.files = [], []
        return self.transition(session_id, "abandoned", reason=reason)

    def isolate(self, session_id: str, execute: bool = False) -> dict[str, Any]:
        session = self.require(session_id)
        plan = self.isolation_plan(session)
        if not execute:
            plan["command"] = (
                f"git worktree add {plan['worktree']} -b {plan['branch']} {plan['base']}"
            )
            return plan

        self._refuse_before_isolating(session)
        if Path(plan["worktree"]).exists():
            raise UsageError(
                f"{plan['worktree']} already exists; remove it or pick another "
                f"session identifier"
            )
        proc = subprocess.run(
            ["git", "worktree", "add", plan["worktree"], "-b", plan["branch"], plan["base"]],
            cwd=str(self.manifest.root),
            capture_output=True,
            text=True,
            check=False,
            env=git.repository_env(self.manifest.root),
        )
        if proc.returncode != 0:
            raise StateError(f"worktree creation failed: {proc.stderr.strip()}")

        plan["manifest_copied"] = self._copy_local_manifest(Path(plan["worktree"]))
        try:
            self._advance(
                session.id, "isolated", reason="worktree created",
                place={"worktree": plan["worktree"], "branch": plan["branch"]},
            )
        except StateError:
            # The record could not take it. A worktree nobody's record names
            # would refuse the next try, so what was just made is taken back.
            self._take_back(plan)
            raise
        return plan

    def _take_back(self, plan: Mapping[str, Any]) -> None:
        """Remove the worktree and branch :meth:`isolate` made a moment ago."""
        for command in (["worktree", "remove", "--force", plan["worktree"]],
                        ["branch", "-D", plan["branch"]]):
            subprocess.run(
                ["git", *command], cwd=str(self.manifest.root), capture_output=True,
                text=True, check=False, env=git.repository_env(self.manifest.root),
            )

    def _copy_local_manifest(self, worktree: Path) -> bool:
        """Copy a manifest kept out of git into a new worktree (ADR-020 D11).

        A worktree holds only committed files, so a manifest hidden through
        ``.git/info/exclude`` would leave the worktree with no project. The
        exclude file is shared by every worktree of the clone, so the copy is
        ignored there too and can never be committed. A manifest the base
        carries is never overwritten.
        """
        target = worktree / MANIFEST_RELPATH
        if manifest_tracking(self.manifest.root) != "local" or target.exists():
            return False
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(self.manifest.root / MANIFEST_RELPATH, target)
        return True

    def transition(
        self,
        session_id: str,
        target: str,
        reason: str | None = None,
        force: bool = False,
        cwd: Path | None = None,
        run_steps: bool = False,
    ) -> Session:
        """Walk one edge. ``run_steps`` runs the project's steps due on it
        first (ADR-021 D3), unless forced: `session transition` asks for it,
        and `session merge`'s own transition after the merge does not, having
        run them before it."""
        if run_steps and not force:
            self.run_steps(self.require(session_id), target, cwd=cwd)
        return self._advance(session_id, target, reason=reason, force=force, cwd=cwd)

    def run_steps(self, session: Session, target: str, cwd: Path | None = None) -> list[dict]:
        """Run the project's steps due on the edge into ``target`` and record
        them (ADR-021 D2, D3): ``session.before_merge`` into ``merged`` and
        ``session.before_teardown`` into ``torn_down``. Nothing runs on an
        edge the machine does not have; the gates then read the records."""
        at = next(
            (point for point, state in steps_reader.SESSION_STATES.items() if state == target),
            None,
        )
        if at is None or not self.machine.can(session.state, target):
            return []
        return StepsDomain(self.manifest, self.store).run_due(
            at, session=session.to_dict(), cwd=Path(cwd or self.manifest.root)
        )

    def run_after_merge(self, session: Session, cwd: Path | None = None) -> list[dict]:
        """Run the project's ``session.after_merge`` steps and record them
        (ADR-021 D2, D5). `session merge` calls it once the fast-forward has
        happened and the session is ``merged``: the merge stands whatever
        they do, and a failing ``block`` one holds ``torn_down`` and the
        handoff through its rule, which reads the record."""
        return StepsDomain(self.manifest, self.store).run_due(
            steps_reader.AFTER_MERGE,
            session=session.to_dict(),
            cwd=Path(cwd or self.manifest.root),
        )

    def advance_on_edit(
        self,
        target: Path | str,
        *,
        cwd: Path | None = None,
        host_session_id: str | None = None,
    ) -> Session | None:
        """Fire ``isolated --> working: first edit`` for an edit that landed.

        The state model drew this edge from the start and nothing fired it, so
        a session sat in ``isolated`` through every commit it made and
        ``session review`` refused it until somebody named the edge by hand
        (BUG_062). The caller is a host hook that has watched an edit tool
        complete; it reports WHERE the bytes landed and WHO it is, and every
        judgement about whether that was this session's first edit is made
        here, where the transition lives.

        Advances only when all of these hold, and otherwise returns ``None``
        having written nothing:

        * the writer is IDENTIFIED (:attr:`Resolution.proven`) — the ``origin``
          route names the only session left standing, which is a guess;
        * that session is in ``isolated``. Any other state is left alone: a
          ``working`` session's next edit is not an event the machine records
          (``working --> working`` is the commit loop), and an edit after
          ``reviewed`` must not quietly retreat the session;
        * the edit landed in THAT session's own worktree. An edit into a peer's
          worktree is nobody's first edit — the writer did not edit its own
          tree and the owner did not edit at all;
        * the path is not exempt from isolation. The work-item store and
          ``session.exempt_paths`` are exempt because writing them is not work
          on the branch, so writing them is not the session starting its work.

        Never forced, and a refusal is not an error: a blocking gate or a
        machine without the edge leaves the session where it was, because the
        caller is a hook and a hook must never fail a tool call that has
        already run. A store that cannot be read or written still raises, as
        it does everywhere in this domain; the hook absorbs that one.
        """
        cwd = Path(cwd or Path.cwd())
        path = Path(target)
        if not path.is_absolute():
            path = cwd / path

        resolution = self.resolve(cwd, target=path, host_session_id=host_session_id)
        session = resolution.session
        if not resolution.proven or session.state != _FIRST_EDIT_FROM:
            return None
        owner = self.by_worktree_containing(path)
        if owner is None or owner.id != session.id:
            return None
        worktree = Path(session.worktree).resolve()
        if is_exempt_path(self.manifest, worktree, path):
            return None

        relative = path.resolve().relative_to(worktree)
        try:
            return self._advance(
                session.id, _FIRST_EDIT_TO, reason=f"first edit: {relative}", cwd=cwd,
                only_from=_FIRST_EDIT_FROM,
            )
        except (GateFailure, TransitionError):
            return None

    #: Longer than any path this could name. macOS caps a path at 1024 bytes
    #: and Linux at 4096, so a string past the larger bound is not a path that
    #: was mistyped — it is not a path at all.
    _PATH_MAX = 4096

    def add_files(self, session_id: str, paths: list[str]) -> Session:
        with self._changing(session_id) as session:
            for path in paths:
                self._reject_if_not_a_path(path)
                if path not in session.files:
                    session.files.append(path)
        return session

    def _reject_if_not_a_path(self, path: str) -> None:
        """Refuse a string that cannot name a file, before it is written down.

        A declared set is only useful if every entry can be opened, and an
        entry that cannot is worse than a missing one: `privacy.clean` unions
        this list in at the review boundary, fails to scan the impossible
        entry, and blocks the merge on a path nobody can delete — the CLI
        offering `add` and, until now, no way back.

        The observed cause was shell word-splitting: `session files add $FILES`
        unquoted under zsh, which does NOT split on whitespace, so 48 paths
        arrived as ONE argument. That is why the length bound is the check and
        a space is not — a filename may legitimately contain spaces, while
        nothing on any supported platform may exceed PATH_MAX.
        """
        if not path or not path.strip():
            raise UsageError(
                "a declared path cannot be empty. An empty entry scans as "
                "nothing and blocks as something."
            )
        if "\n" in path or "\r" in path:
            raise UsageError(
                f"a declared path cannot contain a newline (got {len(path)} "
                "characters). This is usually a command substitution that "
                "produced a list where one path was expected."
            )
        if len(path) > self._PATH_MAX:
            raise UsageError(
                f"a declared path cannot exceed {self._PATH_MAX} characters "
                f"(got {len(path)}). Under zsh an unquoted $VAR does NOT "
                "word-split, so a whole file list arrives as a single "
                "argument. Quote the expansion, or pass the paths as "
                "separate arguments: invariant session files add a.py b.py"
            )

    # -- the deliverables plan -----------------------------------------
    #
    # `plan_reopen` and `plan_remove` exist from day one, and that is a
    # decision rather than completeness for its own sake. `session files add`
    # shipped without a `remove`, and the result was a declared set with no way
    # back: a path nobody could delete blocked the review boundary until the
    # missing command was written (BUG_057). A `done` that cannot be undone is
    # that bug one field over, against a gate that blocks a turn.
    #
    # Each stamps ``plan_touched``, the plan's own clock, and never the
    # heartbeat: that anchors the per-transition ``elapsed`` telemetry, so a
    # checklist edit would silently rewrite the record of what a *state* cost.
    # Each takes exactly one reading of the clock, since two readings are two
    # times, and an entry whose ``done_at`` and whose ``plan_touched`` disagree
    # is a record with two answers to one question.

    def plan_add(self, session_id: str, title: str) -> Session:
        """Record a deliverable this session owes."""
        with self._changing(session_id) as session:
            self._reject_if_not_a_deliverable(title)
            session.plan.append(
                {
                    "n": plan_reader.next_n(session.plan),
                    "title": title.strip(),
                    "done": False,
                    "done_at": None,
                }
            )
            session.plan_touched = self.clock()
        return session

    def plan_done(self, session_id: str, n: int) -> Session:
        """Mark deliverable ``n`` done."""
        with self._changing(session_id) as session:
            entry = self._plan_entry(session, n)
            now = self.clock()
            # The moment it was FIRST finished. Marking a done entry done again is
            # not an event, and re-stamping would quietly move the record of when
            # the work actually landed.
            if not entry.get("done"):
                entry["done_at"] = now
            entry["done"] = True
            session.plan_touched = now
        return session

    def plan_reopen(self, session_id: str, n: int) -> Session:
        """Undo a `plan done`. The way back from marking the wrong number."""
        with self._changing(session_id) as session:
            entry = self._plan_entry(session, n)
            entry["done"] = False
            entry["done_at"] = None
            session.plan_touched = self.clock()
        return session

    def plan_remove(self, session_id: str, n: int) -> Session:
        """Drop a deliverable. Its number is retired, never reissued."""
        with self._changing(session_id) as session:
            self._plan_entry(session, n)
            session.plan = [e for e in session.plan if e.get("n") != n]
            session.plan_touched = self.clock()
        return session

    # -- the declared decisions (ADR-018 D9) ------------------------------

    def decisions_add(
        self, session_id: str, need_id: str | None = None, draft: str | None = None
    ) -> Session:
        """Declare a decision: the id of its need, or a one-line draft."""
        with self._changing(session_id) as session:
            if (need_id is None) == (draft is None):
                raise UsageError(
                    "declare a decision by the id of its need or by --draft \"<one "
                    "line>\", one of the two"
                )
            entry = {"n": self._next_decision(session), "id": None, "draft": None}
            if need_id is not None:
                entry["id"] = self._decision_id(need_id)
            else:
                self._reject_if_not_a_deliverable(draft)
                entry["draft"] = draft.strip()
            session.decisions.append(entry)
        return session

    def decisions_resolve(self, session_id: str, n: int, need_id: str) -> Session:
        """Name the need draft ``n`` became; the draft's text is kept."""
        with self._changing(session_id) as session:
            entry = self._decision_entry(session, n)
            entry["id"] = self._decision_id(need_id)
        return session

    def decisions_remove(self, session_id: str, n: int) -> Session:
        """Drop a declared decision. Its number is retired, never reissued."""
        with self._changing(session_id) as session:
            self._decision_entry(session, n)
            session.decisions = [e for e in session.decisions if e.get("n") != n]
        return session

    def _decision_id(self, need_id: str) -> str:
        """``need_id``, refused unless it is a need id of a decision type."""
        from ..core import needs

        need_id = need_id.strip()
        prefixes = needs.prefixes_of(needs.types_of(self.manifest), ("decision",))
        if not needs.is_need_id(need_id) or not need_id.startswith(prefixes):
            raise UsageError(
                f"{need_id!r} is not the id of a decision need: one starts with "
                f"{', '.join(prefixes)} (docs.needs.types). Mint one with "
                f"'invariant docs decision new \"<title>\"', or declare a draft "
                f"with --draft."
            )
        return need_id

    @staticmethod
    def _next_decision(session: Session) -> int:
        """``max + 1``, as a plan numbers its deliverables (``core/plan.next_n``)."""
        numbers = [e.get("n") for e in session.decisions if isinstance(e, dict)]
        return max([n for n in numbers if isinstance(n, int)], default=0) + 1

    def _decision_entry(self, session: Session, n: int) -> dict:
        for entry in session.decisions:
            if isinstance(entry, dict) and entry.get("n") == n:
                return entry
        known = ", ".join(
            str(e.get("n")) for e in session.decisions if isinstance(e, dict)
        )
        raise UsageError(
            f"no decision {n} in session {session.name}; this session has "
            f"{known or 'no decision declared'}"
        )

    def _plan_entry(self, session: Session, n: int) -> dict:
        """The RAW stored entry, so a caller can change it.

        Deliberately not routed through ``core.plan.entries``, which hands back
        copies: a mutation applied to a copy saves nothing and reports success.
        """
        for entry in session.plan:
            if isinstance(entry, dict) and entry.get("n") == n:
                return entry
        known = ", ".join(str(e["n"]) for e in plan_reader.entries(session.plan))
        raise UsageError(
            f"no deliverable {n} in session {session.name}; this session has "
            f"{known or 'no deliverables recorded'}"
        )

    def _reject_if_not_a_deliverable(self, title: str) -> None:
        """Refuse a string that cannot name a deliverable.

        The same three guards as :meth:`_reject_if_not_a_path`, and the same
        bound, because the failure they catch belongs to the SHELL rather than
        to the field: `session plan add $TITLES` unquoted under zsh does not
        word-split, so a whole list arrives as one argument. A length bound
        catches that where a space cannot — a deliverable may legitimately
        contain spaces, and does.
        """
        if not title or not title.strip():
            raise UsageError(
                "a deliverable cannot be empty. An unnamed entry is a thing "
                "the plan is waiting for that nobody can do."
            )
        if "\n" in title or "\r" in title:
            raise UsageError(
                f"a deliverable cannot contain a newline (got {len(title)} "
                "characters). This is usually a command substitution that "
                "produced a list where one title was expected."
            )
        if len(title) > self._PATH_MAX:
            raise UsageError(
                f"a deliverable cannot exceed {self._PATH_MAX} characters "
                f"(got {len(title)}). Under zsh an unquoted $VAR does NOT "
                "word-split, so a whole list arrives as a single argument. "
                "Quote the expansion, or add the deliverables one at a time."
            )

    def remove_files(self, session_id: str, paths: list[str]) -> Session:
        """Drop declared paths. The way back from a bad `add`.

        `add` without `remove` meant a session could record a path it could
        never un-record, and the only routes left were editing the state file
        by hand — which the engine correctly refuses — or an override, which
        spends a gate's credibility on a typo.
        """
        with self._changing(session_id) as session:
            wanted = set(paths)
            session.files = [f for f in session.files if f not in wanted]
        return session

    # -- one-shot overrides -------------------------------------------
    #
    # The appeal that reaches a hook. Everything the CLI evaluates already had
    # one — `session transition --force`, `pipeline advance --force`, `item
    # transition --force`, each appending an override to the record. The gates
    # that actually stop an agent are not evaluated by the CLI: seven rules
    # fire at `pre-tool-use` and five at `stop`, and a blocking verdict there
    # was final, with the only relief a permanent edit to project policy made
    # mid-task to get past a single call (BUG_049).
    #
    # Deliberately a GRANT and not a flag. A tool call carries no arguments the
    # operator can add and no environment a running host will re-read, so the
    # override has to be written down before the call and found by it — which
    # also means it cannot be spent without leaving a record, and that is the
    # property that makes it an override rather than a hole.

    def grant_override(
        self,
        session_id: str,
        rule_id: str,
        reason: str,
        calls: int = 1,
        cwd: Path | None = None,
        by: str | None = None,
        signed: str | None = None,
        over: str | None = None,
    ) -> Session:
        """Let the next ``calls`` evaluations of ``rule_id`` at a hook through.

        ``by`` names who granted it, recorded on the grant when given: the
        CLI asks for it, at a terminal, for a guideline marked ``owner:
        user`` (ADR-032 D7, increment 2). ``signed`` is the signed record's
        id when the user signed the grant on the oracle page instead
        (ADR-037 D4), recorded beside ``by``. ``over`` names the user's
        overturn the user was shown when giving it, recorded when given: only
        such a grant passes that overturn (DEC_ADR_040_B203).

        ``rule_id`` may name a guideline instead (ADR-012 ruling 4, D12): the
        grant then passes that guideline in one evaluation of its family
        gate, and the pipeline advance it lets through spends it. For a
        pattern, boundary or cochange guideline that is its new blocker
        findings at ``guidelines.mechanical_clean``; for a judgement
        guideline, its missing, stale or failing verdict at
        ``guidelines.verdicts_complete`` (A4.5, DN-9). The id is checked
        against the ruleset of the tree in hand, read from ``cwd`` as the
        gates read it, and no guideline id is a rule id (DN-15), so the grant
        is held in the same shape either way.
        """
        if not reason or not reason.strip():
            raise UsageError(
                "an override requires --reason. An override with no stated "
                "reason is indistinguishable from the gate never having run, "
                "which is the thing this library exists to remove."
            )
        refused = check_override_refusal(rule_id)
        if refused is not None:
            raise UsageError(refused.text)
        seen = self.require(session_id)
        if get_rule(rule_id) is None:
            # The same loudness `core.rules.evaluate` already applies to a gate
            # naming a rule that does not exist, for the same reason: a typo
            # here is an authority the operator believes they exercised and did
            # not (BUG_050 is this fault at the configuration layer). An id
            # naming no rule is held only when it names a guideline a gate can
            # be stopped by.
            here = RuleContext(
                manifest=self.manifest,
                cwd=Path(cwd or self.manifest.root),
                session=seen.to_dict(),
                pipeline=self._pipeline_record(seen.id),
                earlier_pipelines=self._earlier_pipelines(seen.id),
            )
            refusal = guideline_override_refusal(here, rule_id)
            if refusal is not None:
                raise UsageError(refusal.text)
            if calls != 1:
                raise UsageError(
                    f"a grant naming the guideline {rule_id!r} is good for one "
                    f"evaluation of {guideline_gate_of(here, rule_id)} (ADR-012 "
                    f"ruling 4); drop --calls"
                )
        if calls < 1:
            raise UsageError("--calls must be at least 1")

        grant: dict[str, Any] = {
            "rule": rule_id,
            "reason": reason.strip(),
            "calls": int(calls),
            "granted": self.clock(),
        }
        if by:
            grant["by"] = by
        if signed:
            grant["signed"] = signed
        if over:
            grant["over"] = over
        with self._changing(session_id) as session:
            session.pending_overrides = [
                o for o in session.pending_overrides if o.get("rule") != rule_id
            ]
            session.pending_overrides.append(grant)
        return session

    def clear_override(self, session_id: str, rule_id: str | None = None) -> Session:
        """Withdraw an unspent grant, or all of them."""
        with self._changing(session_id) as session:
            session.pending_overrides = (
                []
                if rule_id is None
                else [o for o in session.pending_overrides if o.get("rule") != rule_id]
            )
        return session

    def consume_override(
        self, session_id: str, rule_id: str, surface: str
    ) -> dict | None:
        """Spend one call of a grant for ``rule_id``, or answer ``None``.

        Spending it appends to ``overrides`` — the same list a forced
        transition writes to — so the compliance record shows a gate that was
        passed deliberately rather than a gate that quietly did not fire.
        A hook asks this of every verdict that stops a call, and nearly always
        nothing is granted, so that answer is taken from a plain read.
        """
        def held(session: Session | None) -> dict | None:
            grants = session.pending_overrides if session is not None else []
            return next((o for o in grants if o.get("rule") == rule_id), None)

        if held(self.get(session_id)) is None:
            return None
        with self._changing(session_id) as session:
            grant = held(session)
            if grant is None:  # another process spent its last call
                return None
            remaining = int(grant.get("calls", 1)) - 1
            if remaining > 0:
                grant["calls"] = remaining
            else:
                session.pending_overrides.remove(grant)

            spent = {
                "rule": rule_id,
                "reason": grant.get("reason", "overridden"),
                "surface": surface,
                "one_shot": True,
                "remaining": max(0, remaining),
            }
            session.overrides.append(spent)
        return spent

    # -- the store's docs lock (ADR-014 D5) -----------------------------

    def _docs_lock(self, config: doclock.DocsLockConfig | None = None) -> doclock.DocsLock:
        return doclock.DocsLock(
            self.manifest, clock=self.clock, alive=self.host_alive, config=config
        )

    def _docs_unit(self, path: str | Path) -> tuple[doclock.DocsLockConfig, str | None]:
        """The lock's config and the unit ``path`` falls under, if governed.

        Classified before any :class:`doclock.DocsLock` is built, so a tool
        call on a path the lock does not govern costs no lock at all.
        """
        config = doclock.read_config(doclock.store_of(self.manifest))
        _, unit = doclock.classify(self.manifest, config, path)
        return config, unit

    def _holder(self, session: Session) -> doclock.Holder:
        link = self.manifest.store
        return doclock.Holder(
            session=session.id,
            identity=link.key if link is not None else None,
            host=session.host_session_id,
            state_root=str(self.manifest.state_root),
        )

    def docs_lock(self, session_id: str, units: Sequence[str] = ()) -> doclock.Outcome:
        """Take the named units in key order, or report where the lease stands.

        Grants or queues and returns at once; it never loops. An argument is
        an area's name, a unit key, or a store path (:func:`doclock.resolve_unit`).
        """
        session = self.require(session_id)
        lock = self._docs_lock()
        keys = [doclock.resolve_unit(self.manifest, lock.config, u) for u in units]
        out = lock.acquire(self._holder(session), keys) if keys else lock.outcome(session.id)
        lock.touch(session.id)
        out.unwritten = not self._deliver(lock, session.id)
        return out

    def docs_releasable(self, session_id: str, units: Sequence[str] = ()) -> list[str]:
        """The held units ``docs unlock`` would release, refused while one is dirty.

        Asked before the release's fetch and replay (ADR-014 D6), so a dirty
        unit stops the command before anything reaches the store's remote.
        """
        session = self.require(session_id)
        lock = self._docs_lock()
        keys = [doclock.resolve_unit(self.manifest, lock.config, u) for u in units] or None
        return lock.releasable(session.id, keys)

    def docs_unlock(self, session_id: str, units: Sequence[str] = ()) -> doclock.Outcome:
        """Release the named units, or every one; refused while one is dirty.

        A release that leaves the session holding no unit lands the store
        leg (ADR-014 D6): ``landing.store`` is the store's sha it released at.
        """
        self.require(session_id)
        lock = self._docs_lock()
        keys = [doclock.resolve_unit(self.manifest, lock.config, u) for u in units] or None
        out = lock.release(session_id, keys)
        out.unwritten = not self._deliver(lock, session_id)
        return out

    # -- the landing record (ADR-014 D6) ---------------------------------

    def store_root_of(self, session: Session) -> Path | None:
        """The store a session's docs landed in: the project's, or for a
        migrate session the one its move writes, whichever home the tree in
        hand resolves to (ADR-014 D12)."""
        if self.manifest.store is not None:
            return Path(self.manifest.store.root)
        if session.migrate and session.migrate.get("store"):
            return Path(session.migrate["store"])
        return None

    def record_migrate(self, session_id: str, migrate: dict) -> Session:
        """Record the move ``session_id`` carries, and the marker that names it
        while neither home is complete (ADR-014 D12)."""
        with self._changing(session_id) as session:
            session.migrate = {**migrate, "finished": None}
        storemigrate.write_marker(
            self.manifest.state_root,
            {
                "session": session.id,
                "to": migrate.get("to"),
                "store": migrate.get("store"),
                "identity": migrate.get("identity"),
                "worktree": session.worktree,
                # A records move (ADR-035 D10) leaves the configuration where it
                # is; the marker says which records move.
                **({"records": migrate["records"]} if migrate.get("records") else {}),
            },
        )
        return session

    def record_store_landed(self, session_id: str) -> Session:
        """A migrate session's store leg landed (ADR-014 D6): ``landing.store``
        is the store's HEAD when the release left it unset, which is a move
        that wrote no policy path and so took no docs-lock unit."""
        root = self.store_root_of(self.require(session_id))
        head = git.resolve_commit(root, "HEAD") if root is not None else None
        with self._changing(session_id) as session:
            if head is not None and self._landing(session).get("store") is None:
                session.landing["store"] = head
        return session

    def finish_migrate(self, session_id: str) -> Session:
        """The move is complete: its repository leg landed and what follows
        the landing ran. The marker goes with it; a record that is busy keeps
        its move undated, since the landing this follows is done."""
        session = self.require(session_id)
        with suppress(LockTimeout), self._changing(session_id) as record:
            if record.migrate is not None and record.migrate.get("finished") is None:
                record.migrate["finished"] = self.clock()
            session = record
        storemigrate.clear_marker(self.manifest.state_root, session.id)
        return session

    @staticmethod
    def _landing(session: Session) -> dict:
        if session.landing is None:
            session.landing = {"store": None, "repo": None, "failed": None}
        return session.landing

    @staticmethod
    def open_spans(session: Session) -> list[dict]:
        """The docs-lock spans still open on the session's store leg."""
        return [
            span
            for leg in session.legs if leg.get("kind") == "store"
            for span in leg.get("lock_spans") or []
            if not span.get("released_at")
        ]

    def record_repo_failure(
        self, session_id: str, detail: str, head: str | None
    ) -> Session:
        """Record a repo merge that failed (D6), in a store project only.

        The session stays where it was; with its docs landed it is
        half-landed, and ``session merge`` or ``session resume`` finishes it.
        An in-repo session records nothing, exactly as before.
        """
        with self._changing(session_id) as session:
            if self.manifest.store is None and session.migrate is None:
                return session
            self._landing(session)["failed"] = {
                "at": self.clock(),
                "detail": detail,
                "head": head,
                "base": session.base,
            }
        return session

    def record_repo_landed(self, session_id: str, sha: str | None) -> Session:
        """Record the repo leg landed at the base's ``sha`` (D6), in a store
        project only; the failure the merge finished is cleared."""
        with self._changing(session_id) as session:
            if self.manifest.store is None and session.migrate is None:
                return session
            landing = self._landing(session)
            landing["repo"], landing["failed"] = sha, None
        return session

    def record_sync(self, session_id: str, account: Mapping[str, Any]) -> Session:
        """Keep the account of one ``session sync`` (ADR-046 D17), stamped now.
        The earlier ones keep the two commits they moved between."""
        with self._changing(session_id) as session:
            session.syncs = [
                {key: old[key] for key in ("at", "from", "onto") if key in old}
                for old in session.syncs if isinstance(old, Mapping)
            ]
            session.syncs.append({"at": self.clock(), **account})
        return session

    def store_landing_mismatch(self, session: Session) -> tuple[str, str | None] | None:
        """``(recorded, store HEAD)`` when the store no longer holds the sha
        the session's docs landed at, else ``None`` (D6: "git containment is
        checked against the record"). A store git cannot read is a mismatch,
        never a pass."""
        landed = (session.landing or {}).get("store")
        root = self.store_root_of(session)
        if not landed or root is None:
            return None
        if git.is_ancestor(root, landed, "HEAD"):
            return None
        return landed, git.resolve_commit(root, "HEAD")

    def record_landing_override(
        self, session_id: str, recorded: str, head: str | None
    ) -> Session:
        """Record a finish forced past a store that no longer holds the sha
        the session's docs landed at (D6): both values, never silent."""
        with self._changing(session_id) as session:
            session.overrides.append(
                {
                    "rule": LANDING_RULE,
                    "store": recorded,
                    "store_head": head,
                    "reason": "finished with --force past a store that no longer "
                    "contains the landed sha",
                    "at": self.clock(),
                }
            )
        return session

    def landed_store_commits(self, session: Session) -> list[str]:
        """``<sha> <subject>`` of every store commit the session's spans
        landed, newest first: what stays on the store's main line when the
        session is abandoned (D5's cost, D6)."""
        root = self.store_root_of(session)
        if root is None:
            return []
        out: list[str] = []
        for leg in session.legs:
            if leg.get("kind") != "store":
                continue
            for span in leg.get("lock_spans") or []:
                changed = span.get("changed") or []
                start, end = span.get("acquired_at_sha"), span.get("released_at_sha")
                if not changed or not start or not end:
                    continue
                for line in git.commit_lines(root, start, end, changed) or []:
                    if line not in out:
                        out.append(line)
        return out

    def _landed_abandon(
        self, session: Session, force: bool, reason: str | None
    ) -> dict | None:
        """A session whose docs landed and whose repo has not is held out of
        ``abandoned`` unless forced (D6); a forced abandon records the store
        commits that stay landed, in the override this answers with. There is
        no rollback (ruling 8). ``None``: nothing to record."""
        if session.landing_state not in _DOCS_ONLY_LANDED:
            return None
        commits = self.landed_store_commits(session)
        landed = session.landing["store"]
        if not force:
            named = "".join(f"\n    {c[:12]}{c[40:]}" for c in commits) or (
                f"\n    (store at {landed[:12]}; the spans changed nothing)"
            )
            raise UsageError(
                f"session {session.id} has its docs landed in the store and its "
                f"code not (ADR-014 D6), so it is not abandoned. These store "
                f"commits would stay landed, describing code that never lands:"
                f"{named}\n  Finish it with 'invariant session merge', or abandon "
                f"it deliberately with --force --reason '<why>'; nothing is "
                f"rolled back (ruling 8)."
            )
        return {
            "rule": LANDING_RULE,
            "from": session.state,
            "to": "abandoned",
            "reason": reason or "forced",
            "store": landed,
            "store_commits": commits,
            "at": self.clock(),
        }

    def docs_wait(self, session_id: str, timeout: float) -> doclock.Outcome:
        """Block until the session's lease waits for nothing, or ``timeout``."""
        session = self.require(session_id)
        lock = self._docs_lock()
        out = lock.wait(session.id, timeout)
        out.unwritten = not self._deliver(lock, session.id)
        return out

    def docs_take_over(self, session_id: str, unit: str, reason: str) -> doclock.Outcome:
        """Take one unit of a stale lease over, recorded in both sessions' overrides.

        The previous holder's record may live in another repository's state
        root, since a store serves several; :meth:`_deliver` writes both.
        """
        session = self.require(session_id)
        lock = self._docs_lock()
        key = doclock.resolve_unit(self.manifest, lock.config, unit)
        out, _previous = lock.take_over(self._holder(session), key, reason)
        out.unwritten = not self._deliver(lock, session.id)
        return out

    def release_docs_lock(self, session: Session) -> doclock.Outcome | None:
        """Free every unit ``session`` holds or waits for: it landed, was torn
        down or was abandoned, as its record says by now. Never refused for
        uncommitted changes, which the closed span names instead; a store that
        cannot be read leaves the units to go stale, to be taken over with a
        reason. ``session`` as handed in is brought level too."""
        if self.manifest.store is None:
            return None
        try:
            lock = self._docs_lock()
            out = lock.release(session.id, None, check=False)
            self._level(session, lock.read())
        except (StateError, ManifestError, UsageError):
            return None
        out.unwritten = not self._deliver(lock, session.id)
        return out

    def docs_units(self) -> list[dict]:
        """Every held unit of the project's store, or none for an in-repo project."""
        if self.manifest.store is None:
            return []
        return self._docs_lock().units()

    def docs_access(self, session_id: str, path: str | Path) -> doclock.Outcome | None:
        """The host's on-access grant (D5, increment 4b), before the rule reads.

        A tool call about to read or write a store policy path takes the
        path's unit when it is free (:meth:`doclock.DocsLock.grant_free`),
        refreshes the heartbeat, and brings the store leg in line with the
        lease record, so a unit passed to this session by another's release
        opens its span here. ``None`` for an in-repo project and for a path
        the lock does not govern. The caller has already proven the session
        (D5: holding the lock never turns a guess into a proof).
        """
        if self.manifest.store is None:
            return None
        config, unit = self._docs_unit(path)
        if unit is None:
            return None
        lock = self._docs_lock(config)
        session = self.require(session_id)
        out = lock.grant_free(self._holder(session), unit)
        lock.touch(session.id)
        self._bring_level(lock, self.store, session.id)
        return out

    def docs_write(
        self, session_id: str | None, paths: Sequence[str | Path], *, proven: bool = True
    ) -> None:
        """A CLI write into a store's policy (ADR-014 D5, increment 4c-2).

        ``guidelines render``, ``guidelines baseline`` and ``init``'s starter
        ask this with every path they are about to write, before the first.
        Each governed path's unit is taken through the on-access grant
        (:meth:`docs_access`'s), so the write is made under the session's
        lease and attributed to its span; a unit that cannot be granted
        refuses the whole write, naming the unit, its holder and ``docs
        lock``. A session the call only guesses (``proven`` false) is granted
        nothing and must already hold the unit, as at the host. With no
        session (``init``, a shell outside every session) there is no lease
        to write under, so the write goes ahead only into units nobody holds
        or queues for. Paths the lock does not govern, and every path of an
        in-repo project, are admitted as they are.
        """
        if self.manifest.store is None:
            return
        config = doclock.read_config(doclock.store_of(self.manifest))
        units = sorted({
            unit
            for path in paths
            if (unit := doclock.classify(self.manifest, config, path)[1]) is not None
        })
        if not units:
            return
        lock = self._docs_lock(config)
        refused: list[str] = []
        if session_id is None:
            record = lock.read()
            for unit in units:
                entry = record["units"].get(unit) or {}
                holder = (record["leases"].get(entry.get("holder") or "") or {}).get("session")
                if holder or entry.get("queue"):
                    refused.append(
                        f"{unit} is held by session {holder}" if holder
                        else f"{unit} has sessions queued for it"
                    )
            fix = "run it from the session that holds the unit, or once it is released"
        else:
            session = self.require(session_id)
            if proven:
                holder = self._holder(session)
                for unit in units:
                    lock.grant_free(holder, unit)
                lock.touch(session.id)
                self._bring_level(lock, self.store, session.id)
            for unit in units:
                standing = lock.standing(session.id, unit)
                if standing["held"]:
                    continue
                if standing["position"] is not None:
                    refused.append(
                        f"session {session.id} is queued for {unit} at position "
                        f"{standing['position']}, behind session {standing['holder']}"
                    )
                elif standing["holder"]:
                    refused.append(f"{unit} is held by session {standing['holder']}")
                else:
                    refused.append(
                        f"session {session.id} does not hold {unit}, and it was not "
                        f"taken for it here"
                    )
            fix = f"invariant docs lock {' '.join(units)} --id {session.id}"
        if refused:
            raise UsageError(
                "this write into the store's policy is refused, and nothing was "
                "written: " + "; ".join(refused) + ". A store's policy is written "
                "only under its docs lock (ADR-014 D5).\n  fix: " + fix
                + "\n  see: invariant docs lock"
            )

    def docs_read_lease(self, session_id: str, path: str | Path) -> dict | None:
        """The lease and unit a read of ``path`` is made under (D5, increment 4b).

        ``None`` when the lock does not govern the path, so the read is
        recorded as it always was; else ``{"lease", "unit"}``, the lease
        ``None`` when the session does not hold the unit.
        """
        if self.manifest.store is None:
            return None
        config, unit = self._docs_unit(path)
        if unit is None:
            return None
        lock = self._docs_lock(config)
        record = lock.read()
        lid = lock.lease_id(record, session_id)
        holder = (record["units"].get(unit) or {}).get("holder")
        return {"lease": lid if lid is not None and holder == lid else None, "unit": unit}

    def docs_heartbeat(self, session_id: str) -> bool:
        """The hooks' heartbeat (D5, increment 4b): at most once a minute."""
        if self.manifest.store is None:
            return False
        return self._docs_lock().touch(session_id)

    def docs_notice(self, session_id: str) -> dict | None:
        """What the turn context tells a session about its docs lock, read only.

        ``new`` lists the units the lease holds with no open span on the
        store leg: passed to it by another session's release since it last
        looked, so it is told before it designs on them (D5). ``held`` is
        every held unit, ``waiting`` the unit it queues for (``unit``,
        ``position``, ``holder``) and ``pending`` what follows. ``None`` with
        no lease, and for an in-repo project. Nothing is written: the span
        opens at the session's next store call or ``docs`` command.
        """
        if self.manifest.store is None:
            return None
        session = self.require(session_id)
        out = self._docs_lock().outcome(session.id)
        if out.lease is None:
            return None
        open_units = {
            span.get("unit")
            for leg in session.legs if leg.get("kind") == "store"
            for span in leg.get("lock_spans") or []
            if not span.get("released_at")
        }
        return {
            "held": list(out.held),
            "new": [u for u in out.held if u not in open_units],
            "waiting": out.waiting,
            "pending": list(out.pending),
        }

    def record_store_pull(self, session_id: str, state: str | None) -> Session:
        """Record how the store's pull went (ADR-014 D7): ``stale`` or
        ``current``. ``None`` records nothing, since no pull reached a verdict."""
        if state is None:
            return self.require(session_id)
        with self._changing(session_id) as session:
            session.store_pull = state
        return session

    def _deliver(self, lock: doclock.DocsLock, session_id: str) -> bool:
        """Bring ``session_id``'s record level with the lease, and every other
        session's the lease still owes something: a previous holder's after a
        takeover, or one that ended before its record could be written. Whether
        ``session_id``'s own is level.

        A follow-up of a step that is done, so it never fails one: a record
        that is busy takes its notes at the next docs command (BUG_108).
        """
        level = self._bring_level(lock, self.store, session_id)
        for other, notes in lock.read()["owed"].items():
            if other == session_id:
                continue
            root = Path(notes[0].get("state_root") or self.manifest.state_root)
            here = root == Path(self.manifest.state_root)
            self._bring_level(lock, self.store if here else JsonStore(root), other)
        return level

    def _bring_level(self, lock: doclock.DocsLock, store: JsonStore, session_id: str) -> bool:
        """One session's record brought level with the lease, and what it took
        struck out there. ``False``, with nothing lost, when either is busy.

        Asked of a plain read first: most tool calls in a store project move
        no span, and those take no lock and wait for nobody. A record that is
        gone takes nothing, and its notes are dropped.
        """
        try:
            record = lock.read()
            taken = record["owed"].get(session_id, [])
            seen = _load(store, session_id)
            before = seen.to_dict() if seen is not None else None
            if seen is not None:
                self._level(seen, record)
            if seen is not None and seen.to_dict() != before:
                with _changing(store, session_id, self.lock_timeout) as session:
                    taken = self._level(session, lock.read())
            lock.settle(session_id, taken)
        except StateError:
            return False
        return True

    def _store_leg(self, session: Session) -> dict:
        for leg in session.legs:
            if leg.get("kind") == "store":
                leg.setdefault("lock_spans", [])
                return leg
        root = self.manifest.store.root if self.manifest.store is not None else None
        leg = {"kind": "store", "root": str(root) if root else None, "lock_spans": []}
        session.legs.append(leg)
        return leg

    def _level(self, session: Session, record: dict) -> list[dict]:
        """Bring a session's record level with the lease record ``record``, and
        answer with the notes it took.

        What the lease owes it is entered first: closed spans, a takeover's
        override, the sha its docs landed at. Then every unit its lease holds
        and has no open span for opens one, from the record's own ``since`` and
        ``sha``, however the unit came to it. Doing it twice changes nothing,
        so a note that could not be struck out is harmless.
        """
        notes = record["owed"].get(session.id, [])
        lid = next((i for i, lease in record["leases"].items()
                    if lease.get("session") == session.id), None)
        if not notes and lid is None:
            return notes
        spans = self._store_leg(session)["lock_spans"]
        for note in notes:
            if note.get("span"):
                _close_span(spans, note["span"])
            if note.get("override") and note["override"] not in session.overrides:
                session.overrides.append(dict(note["override"]))
        open_units = {s.get("unit") for s in spans if not s.get("released_at")}
        for key, unit in sorted(record["units"].items()):
            if lid is not None and unit.get("holder") == lid and key not in open_units:
                spans.append(
                    {
                        "lease": lid,
                        "unit": key,
                        "acquired_at": unit.get("since"),
                        "acquired_at_sha": unit.get("sha"),
                    }
                )
        # The docs are landed at the release that leaves the session holding
        # none, and not landed while a unit is held again (ADR-014 D6).
        landed = next((n["landed"] for n in reversed(notes) if "landed" in n), None)
        if self.open_spans(session):
            if session.landing and session.landing.get("store"):
                session.landing["store"] = None
        elif landed is not None:
            self._landing(session)["store"] = landed
        return notes

    # -- stand-down ----------------------------------------------------

    def stand_down(
        self,
        session_id: str,
        reason: str,
        until: str = "pipeline",
        include: Sequence[str] = (),
        pipeline_started: float | None = None,
    ) -> Session:
        """Hold every gate, reversibly, without editing project policy.

        The want this exists for is not convenience. A tool that cannot be told
        to stand down for one task gets uninstalled during that task, and what
        returns afterwards is usually nothing. The README already argues the
        adjacent half — *"a gate that fights legitimate exceptions gets the
        whole tool switched off"* — and this is the supported, recorded version
        of what an operator improvises instead. Improvised it leaves no record;
        this leaves one.

        The routes that looked like this were not it. `loose` is an observation
        mode and still blocks; `INVARIANT_DISABLE` takes exact ids with no
        wildcard and does not reach a hook mid-session, because the hook
        subprocess inherits the environment the host was launched with; and a
        manifest edit is permanent by construction — a temporary policy change
        living in committed configuration either lands in a commit by accident
        or quietly becomes the project's real policy.
        """
        if not reason or not reason.strip():
            raise UsageError(
                "standing enforcement down requires --reason. This is the one "
                "state that must never be discoverable only by noticing that "
                "nothing is stopping you."
            )
        if until not in ("pipeline", "session"):
            raise UsageError(
                f"--until takes 'pipeline' or 'session', not {until!r}"
            )
        for rule_id in include:
            if get_rule(rule_id) is None:
                raise UsageError(
                    f"no rule {rule_id!r}; 'invariant rules list' shows them all"
                )

        with self._changing(session_id) as session:
            session.standdown = {
                "reason": reason.strip(),
                "until": until,
                "include": sorted(set(include)),
                "pipeline_started": pipeline_started if until == "pipeline" else None,
                "granted": self.clock(),
            }
        return session

    def stand_up(self, session_id: str) -> Session:
        """Lift a stand-down. Idempotent — lifting nothing is not an error."""
        with self._changing(session_id) as session:
            session.standdown = None
        return session

    def record_push(
        self,
        session_id: str,
        cwd: Path | None = None,
        force: bool = False,
        reason: str | None = None,
    ) -> Session:
        # Counted with the transition and after its gates: `pushed`'s entry
        # gates include the push barrier, and counting before them would make
        # the very push being recorded read as a second one. One save, so the
        # record never says `pushed` with no push counted (BUG_108).
        return self._advance(session_id, "pushed", reason=reason or "push recorded",
                             force=force, cwd=cwd, pushes=1)

    # -- handing off to the next host session --------------------------
    #
    # A handoff is an EVENT, not an edge. It changes nothing the machine
    # governs — no worktree, no branch, no gate — so it is legal in every
    # state, terminal ones included, and is recorded the way `resume` is: a
    # standstill row in `history`. Routing it through `_advance` would evaluate
    # the current state's entry gates on something that is not an entry, and
    # from `torn_down`, where the documented handoff happens, there is no edge
    # to walk at all (ADR-005 D2).

    def vet_handoff_note(self, note: str) -> str:
        """The note, stripped, or a refusal saying why it cannot be written down.

        Public so that ``--dry-run`` refuses exactly what the real run would.
        The note is written into the session record and handed to a new host
        session as its first prompt — and from there into that host's
        transcript, which this library does not own and cannot scrub. So the
        privacy patterns run here, before any of that, with the project's own
        configuration, and a finding REFUSES: the remedy is a rewritten note,
        which costs the caller one retry.

        The exemption marker is refused outright rather than honoured. In a
        document it marks a place a reviewer can see; in a one-line note it
        would exempt the whole note from the only scan it gets.
        """
        return vet_line(
            self.manifest,
            note,
            noun="handoff note",
            one_line=(
                "a handoff note is one line — a terse keyword line the next "
                "session reads as its first prompt. Join it with ' · '."
            ),
            refused="it is not recorded and no session is started",
            again="run the handoff again",
        )

    # -- reporting how the session ended (ADR-027 D1) ------------------
    #
    # An event, not an edge, for the reasons a handoff is one: legal in every
    # state, terminal ones included, recorded as a standstill row.

    def record_report(self, session_id: str, outcome: str, note: str | None = None) -> Session:
        """Write how the session ended onto its record, in any state.

        ``outcome`` is one of :data:`REPORT_OUTCOMES`. The note, when given,
        is vetted as a handoff note is, since the oracle shows it on the
        phone. A finished session is saved and not registered again.
        """
        if outcome not in REPORT_OUTCOMES:
            raise UsageError(
                f"{outcome!r} is not an outcome; report one of "
                f"{', '.join(REPORT_OUTCOMES)}"
            )
        reading = self._reading(self.require(session_id).host_session_id)
        text = None
        if note is not None:
            text = vet_line(
                self.manifest,
                note,
                noun="report note",
                one_line="a report note is one line. Join it with ' · '.",
                refused="the report is not recorded",
                again="report again",
            )
        with self._changing(session_id) as session:
            now = self._note(session, f"report {outcome}", reading, extra={"report": outcome})
            session.reports.append(
                {"outcome": outcome, "note": text, "at": now, "state": session.state}
            )
        if session.state not in _FINISHED:
            self._register(session)
        return session

    def record_brief(self, session_id: str, state: str, left: str | None = None,
                     carried_by=(), entry: str | None = None) -> Session:
        """Write the session's account of its queue entry's brief (ADR-031 D17).

        ``met``: every part of the brief landed, and nothing else is given.
        ``left``: ``left`` is the one line of what did not land, and
        ``carried_by`` names what carries it; whether each carrier holds is
        the queue's question, asked by the caller first. Legal in any state;
        a finished session is saved and not registered again.
        """
        if state not in BRIEF_STATES:
            raise UsageError(
                f"{state!r} is not an account; give one of {', '.join(BRIEF_STATES)}"
            )
        carriers = [str(c).strip() for c in carried_by or () if str(c).strip()]
        if state == BRIEF_MET and (left or carriers):
            raise UsageError(
                "met says every part of the brief landed: it takes no line and no "
                "carrier. Nothing was recorded"
            )
        text = None
        if state == BRIEF_LEFT:
            if not carriers:
                raise UsageError(
                    "left names what carries the rest: give --carried-by with an open "
                    "queue entry or work item. Nothing was recorded"
                )
            text = vet_line(
                self.manifest,
                left or "",
                noun="brief account",
                one_line="what was left of the brief is one line. Join it with ' · '.",
                refused="the account is not recorded",
                again="record it again",
            )
        reading = self._reading(self.require(session_id).host_session_id)
        with self._changing(session_id) as session:
            now = self._note(session, f"brief {state}", reading, extra={"brief": state})
            session.brief = {"state": state, "left": text, "carried_by": carriers,
                             "entry": entry, "at": now}
        if session.state not in _FINISHED:
            self._register(session)
        return session

    def record_handoff(self, session_id: str, note: str, name: str) -> Session:
        """Write the handoff onto the session record, in any state.

        A torn-down or abandoned session is saved but NOT re-registered: the
        registry indexes sessions in flight, teardown removed this one from it,
        and a handoff must not put it back.
        """
        reading = self._reading(self.require(session_id).host_session_id)
        text = self.vet_handoff_note(note)
        with self._changing(session_id) as session:
            now = self._note(session, "handoff", reading, extra={"handoff": name})
            session.handoffs.append(
                {"note": text, "name": name, "at": now, "state": session.state}
            )
        if session.state not in _FINISHED:
            self._register(session)
        return session

    def handoff_candidate(
        self, cwd: Path | None = None, host_session_id: str | None = None
    ) -> Session | None:
        """The session a handoff from here belongs to, when nothing names one.

        The most recently MOVED session registered at or above ``cwd``, in any
        state — including torn down, because handing off is normally the last
        step, after teardown has already made the session unattributable. A
        session bound to ``host_session_id``, now or earlier, wins over one
        that was not: it is the one this host was working in.

        A fallback, and the command says which session it chose, because
        "most recent here" is a guess and a guess is fine to act on only where
        the reader can see it.
        """
        cwd = Path(cwd or Path.cwd()).resolve()
        here = [
            s for s in self.list() if s.origin and _contains(Path(s.origin), cwd)
        ]
        if host_session_id:
            mine = [
                s
                for s in here
                if s.host_session_id == host_session_id or host_session_id in s.hosts
            ]
            here = mine or here
        if not here:
            return None
        return max(here, key=lambda s: max(s.heartbeat, s.plan_touched))

    def latest_handoff(
        self, cwd: Path | None = None
    ) -> tuple[Session, dict] | None:
        """The newest handoff recorded here, while it is still fresh.

        "Fresh" is ``session.plan_stale_days`` — the threshold this domain
        already uses to tell a paused piece of work from an abandoned one —
        DERIVED on every read rather than cleared by a later command, because
        an expiry that depends on something else running is one that does not
        happen. A read, and only a read: the greeting calls it on every
        ``SessionStart``.

        A CONSUMED entry is skipped — claimed by the session its launcher
        named, or dismissed by hand — and the newest entry still open answers
        instead. Skipping is per note: a handoff recorded after the one a
        session claimed is still offered.
        """
        cwd = Path(cwd or Path.cwd()).resolve()
        days = self.manifest.get("session.plan_stale_days", 7)
        try:
            horizon = float(days) * 86400.0
        except (TypeError, ValueError):
            horizon = 7 * 86400.0
        now = self.clock()
        best: tuple[Session, dict] | None = None
        for session in self.list():
            if not session.origin or not _contains(Path(session.origin), cwd):
                continue
            for entry in session.handoffs:
                if entry.get("consumed"):
                    continue
                at = entry.get("at")
                if not isinstance(at, (int, float)) or now - at > horizon:
                    continue
                if best is None or at > best[1]["at"]:
                    best = (session, entry)
        return best

    def claim_handoff(
        self, token: str, session_id: str | None, host_session_id: str | None
    ) -> dict | None:
        """Mark the note ``token`` names as claimed by the session acting on it.

        The token is what the handoff launcher put in front of ``claude``
        (:func:`handoff_token`), so it names EXACTLY one note: the one this
        host session was launched to pick up. Never "every fresh note", and
        there is deliberately no fallback that consumes by time — a note
        launched by hand carries no token and leaves only by dismissal or by
        going stale.

        Freshness is not asked. The token is proof the note was acted on, and
        an old note marked so is still the truth about it.

        Returns the consumed entry, or ``None`` when there is nothing to do: a
        token that does not parse, names no session or no note, or names a
        note already consumed. The first claim wins, so the token a host keeps
        for its whole life cannot re-claim on a later ``start``. The caller is
        a hook, and a hook must never fail a command that has already run, so
        none of these is an error.
        """
        found = self._handoff_by_token(token)
        if found is None:
            return None
        session, entry = found
        if entry.get("consumed"):
            return None
        consumed = self._consume_handoff(
            session, entry, "claimed", session_id, host_session_id
        )
        return consumed[1] if consumed is not None else None

    def dismiss_handoff(
        self,
        cwd: Path | None = None,
        session_id: str | None = None,
        host_session_id: str | None = None,
    ) -> tuple[Session, dict]:
        """Retire the latest fresh note here without acting on it.

        For a handoff somebody decided not to take up. It is recorded as
        ``dismissed``, not ``claimed``, so the history says nobody acted on
        it. One note per call — the one the greeting is showing — so a
        dismissal never silences a note the caller has not seen.
        """
        session, entry = self.dismissable_handoff(cwd)
        consumed = self._consume_handoff(
            session, entry, "dismissed", session_id, host_session_id
        )
        if consumed is None:
            raise UsageError(
                "this handoff was taken up while it was being dismissed; nothing "
                "was written"
            )
        return consumed

    def dismissable_handoff(self, cwd: Path | None = None) -> tuple[Session, dict]:
        """The note ``dismiss_handoff`` would retire, or the refusal it gives.

        Public so that ``--dry-run`` names, and refuses, exactly what the real
        run would.
        """
        found = self.latest_handoff(cwd)
        if found is None:
            raise UsageError(
                "no fresh handoff here to dismiss: nothing recorded at or above "
                "this directory is both unconsumed and younger than "
                "session.plan_stale_days"
            )
        return found

    def _handoff_by_token(self, token: str | None) -> tuple[Session, dict] | None:
        session_id, sep, at_text = (token or "").partition(":")
        if not sep or not session_id:
            return None
        try:
            at = float(at_text)
        except ValueError:
            return None
        session = self.get(session_id)
        if session is None:
            return None
        for entry in session.handoffs:
            if entry.get("at") == at:
                return session, entry
        return None

    def _consume_handoff(
        self,
        owner: Session,
        entry: dict,
        how: str,
        session_id: str | None,
        host_session_id: str | None,
    ) -> tuple[Session, dict] | None:
        """Write the marker onto the entry and a standstill row onto the record.

        The shape the handoff itself took (ADR-005 D2): an event, not an edge,
        on a record that is usually torn down — so it is saved and never
        re-registered, and it passes and forces no gate. ``None``, with nothing
        written, when somebody consumed the note since the caller read it.
        """
        reading = self._reading(owner.host_session_id)
        with self._changing(owner.id) as session:
            entry = next((e for e in session.handoffs if e.get("at") == entry["at"]), None)
            if entry is None or entry.get("consumed"):
                return None
            now = self._note(
                session,
                f"handoff {how}",
                reading,
                extra={"handoff_consumed": entry.get("name"), "how": how},
            )
            entry["consumed"] = {
                "at": now,
                "how": how,
                "session": session_id,
                "host": host_session_id,
            }
        return session, entry

    def teardown(
        self,
        session_id: str,
        remove_worktree: bool = True,
        remove_branch: bool = True,
        cwd: Path | str | None = None,
        force: bool = False,
        landing: LandingStamp | None = None,
    ) -> Session:
        """End the session: worktree gone, branch gone, registry entry gone.

        ``landing`` is the CLI's stamp of a final landing (ADR-031 D2): written
        onto the record in the save that moves it to ``torn_down``, and only
        when no deliverable is open, since a session torn down with work still
        owed did not finish and ends no window.

        The branch is deleted with ``git branch -d``, never ``-D``. A safe
        delete refuses a branch holding commits the base does not have, and
        that refusal is the whole point: reaching teardown is supposed to mean
        the work is merged, so a branch that will not delete is evidence the
        merge did not do what it appeared to. Forcing it would destroy the only
        copy of that work and report success.

        The third precondition is not a git question, and it is the one that
        was missing (BUG_009): git will happily remove a directory another
        system is standing in. When an agent host is standing in it the result
        is not an inconvenience — that host's own worktree isolation refuses
        every subsequent shell call and orders the caller back into the path
        just deleted, and the commands that would repair it sit behind that
        same refusal. The deadlock is self-sealing, which is why this refuses
        rather than warns: nobody scrolls past a wedged session back into a
        working one.

        The check is a **conjunction**, and dropping either half breaks it in
        a different direction:

        * **The binding is live** — ``host_session_id`` set and ``host_ended``
          false, which is what `docs/architecture/state_model.rst` "Host
          binding" defines as live, ``SessionEnd`` being what marks it spent.
          Alone this is far too broad: a session torn down the documented way
          is bound to the very host session running the teardown, so every
          healthy ending carries a live binding.
        * **The worktree is occupied** — the caller is standing inside it.
          Alone this is too broad the other way: with the binding already
          spent, a stranded shell recovers with one ``cd``. Occupancy is
          measured from the caller's own working directory because that is the
          only evidence available; the binding is a scalar with no notion of
          where its host stands (BUG_010), so a *different* host wedged in this
          worktree remains invisible here.
        """
        session = self.require(session_id)

        # Read BEFORE anything is removed, which is the entire point. Teardown
        # reads the binding afterwards too — for the transition's telemetry
        # watermark, and again when the record is serialised — and neither of
        # those is in time to be a precondition on the removal.
        bound_to = session.host_session_id
        binding_is_spent = session.host_ended
        binding_is_live = bool(bound_to) and not binding_is_spent

        if (
            remove_worktree
            and not force
            and binding_is_live
            and session.worktree
            and _contains(Path(session.worktree), _resolved(cwd))
        ):
            raise UsageError(self._occupied_worktree_message(session))

        # Run git from the MAIN checkout, not from wherever the manifest was
        # loaded. Those are the same directory in the ordinary case and are
        # not when teardown is invoked from inside the session's own worktree:
        # `git worktree remove` then deletes the directory the *next* git call
        # is standing in, and that call fails with an unrelated ENOENT after
        # the removal has already happened — worktree gone, branch alive, no
        # transition recorded. Reachable deliberately through ``force``, so it
        # has to be correct there rather than merely refused everywhere else.
        repo = str(git.main_checkout(self.manifest.root) or self.manifest.root)

        # `torn_down`'s gates are asked BEFORE anything is removed, as `session
        # merge` asks `merged`'s before git runs: a refusal after the removal
        # would be a report, not a gate. The project's `session.before_teardown`
        # steps run first, in the worktree about to go (ADR-021 D2, D5), and a
        # refusal removes nothing. The advance below reuses these verdicts:
        # with the worktree gone, a step's rule could no longer read its tree.
        self.run_steps(session, "torn_down", cwd=cwd)
        verdicts = self.pending_gates(session, "torn_down", cwd=_resolved(cwd))
        blocking = [v for v in verdicts if v.blocks]
        if blocking:
            raise GateFailure(
                f"{len(blocking)} gate(s) block {session.state!r} -> 'torn_down'; "
                f"nothing was removed",
                verdicts=verdicts,
            )

        if remove_worktree and session.worktree and Path(session.worktree).exists():
            proc = subprocess.run(
                ["git", "worktree", "remove", session.worktree],
                cwd=repo,
                capture_output=True,
                text=True,
                check=False,
                env=git.repository_env(repo),
            )
            if proc.returncode != 0:
                raise StateError(
                    f"could not remove {session.worktree}: {proc.stderr.strip()}"
                )

        if remove_branch and session.branch:
            proc = subprocess.run(
                ["git", "branch", "-d", session.branch],
                cwd=repo,
                capture_output=True,
                text=True,
                check=False,
                env=git.repository_env(repo),
            )
            if proc.returncode != 0 and "not found" not in proc.stderr.lower():
                raise StateError(
                    f"could not delete {session.branch}: {proc.stderr.strip()}\n"
                    f"A safe delete refuses a branch whose commits are not in "
                    f"the base — which means this session's work is not merged "
                    f"after all. Merge it, or abandon the session deliberately."
                )

        session = self._advance(session.id, "torn_down", reason="teardown", judged=verdicts,
                                landing=landing)
        self._deregister(session.id)
        return session

    # -- the final landing (ADR-031 D2, D5) ----------------------------

    def record_landing_carrier(self, session_id: str, host: str, carrier: dict) -> bool:
        """The work that ran the teardown, from the host's hook; see
        :func:`record_landing_carrier`."""
        return record_landing_carrier(
            self.store, session_id, host, carrier, lock_timeout=self.lock_timeout
        )

    def record_landing_outcome(self, session_id: str, outcome: str) -> bool:
        """The landing closer's one outcome; see :func:`record_landing_outcome`."""
        return record_landing_outcome(
            self.store, session_id, outcome, clock=self.clock, lock_timeout=self.lock_timeout
        )

    def _occupied_worktree_message(self, session: Session) -> str:
        """How to get out of the way, spelled as commands.

        A caller who hits this cannot read the source from inside the deadlock
        it is describing, and by the time the deadlock exists it cannot run
        anything at all. So the message carries the way out rather than a
        diagnosis of what went wrong.
        """
        elsewhere = (
            git.main_checkout(self.manifest.root)
            or session.origin
            or "<the main checkout>"
        )
        return (
            f"session {session.id} is bound to a LIVE host session, and this "
            f"command is running inside the worktree it would remove:\n"
            f"  {session.worktree}\n"
            f"Removing it would strand that host in a directory that no longer "
            f"exists. Its own worktree isolation then refuses every shell call "
            f"and orders the caller back into the removed path, and the "
            f"commands that would repair that sit behind the same refusal — "
            f"there is no in-band recovery, which is why this is refused "
            f"rather than warned about.\n"
            f"  Step out of it first, then tear down:\n"
            f"    cd {elsewhere} && invariant session teardown --id "
            f"{session.id}\n"
            f"  The binding is spent once the host session ends (SessionEnd); "
            f"a spent binding, or none at all, tears down from anywhere.\n"
            f"  Deliberately, knowing the host has already moved elsewhere: "
            f"add --force."
        )

    # -- maintenance ---------------------------------------------------

    def repair(self, dry_run: bool = False) -> list[str]:
        """Reconcile the registry against session files and real worktrees.

        A session whose worktree no longer exists is marked abandoned rather
        than deleted: the record of what happened is the thing that makes a
        crashed session diagnosable afterwards.
        """
        actions: list[str] = []
        # Registered with git AND present on disk. Git prunes worktree metadata
        # lazily, so a directory someone deleted by hand is still listed —
        # which is exactly the crashed-session case this has to catch. The
        # directory's existence is the signal that does not lag.
        registered = {str(w.path.resolve()) for w in git.worktrees(self.manifest.root)}
        live_worktrees = {p for p in registered if Path(p).is_dir()}

        def gone(session: Session) -> bool:
            return bool(session.worktree) and (
                str(Path(session.worktree).resolve()) not in live_worktrees
            )

        for session in self.list():
            if session.state in {"torn_down", "abandoned"}:
                continue
            if gone(session):
                if session.landing_state in _DOCS_ONLY_LANDED:
                    actions.append(
                        f"{session.id}: worktree is gone, but its docs landed in the "
                        f"store, so it is held out of abandoned (ADR-014 D6); "
                        f"'invariant session transition abandoned --force' ends it"
                    )
                    continue
                if not dry_run and self._abandon_lost(
                    session.id, gone,
                    lambda _s: {"reason": "worktree no longer exists", "repair": True},
                ) is None:
                    continue
                actions.append(
                    f"{session.id}: worktree is gone, marking abandoned "
                    f"(was {session.state})"
                )

        known = set(self.store.list_ids("sessions"))
        registry = self.store.read(REGISTRY, {"sessions": {}})
        for session_id in list(registry.get("sessions", {})):
            if session_id not in known:
                actions.append(f"{session_id}: registry entry with no session file")
                if not dry_run:
                    self._deregister(session_id)
        return actions

    # -- internals -----------------------------------------------------

    def _pipeline_record(self, session_id: str) -> dict | None:
        """The session's current pipeline, read for gate evaluation.

        Read from the shared store rather than through ``PipelineDomain`` —
        the gates want the record, not the operations, and constructing the
        sibling domain here would couple their lifecycles for one dict.
        """
        raw = self.store.read(f"pipelines/{session_id}.json", {})
        current = raw.get("current") if isinstance(raw, dict) else None
        return current if isinstance(current, dict) else None

    def _earlier_pipelines(self, session_id: str) -> list:
        """The session's finished pipelines, read as :meth:`_pipeline_record` is."""
        raw = self.store.read(f"pipelines/{session_id}.json", {})
        earlier = raw.get("completed") if isinstance(raw, dict) else None
        return earlier if isinstance(earlier, list) else []

    def pending_gates(
        self,
        session: Session,
        target: str,
        cwd: Path | None = None,
        extra: dict | None = None,
    ) -> list[Evaluated]:
        """The machine's gates for ``state -> target``, evaluated, no advance.

        Exit gates of the state being left plus entry gates of the one being
        entered — the same shape as ``PipelineDomain.gates_for``. Public so
        that a command with an irreversible step (`session merge`, `session
        push`) can ask BEFORE running it; the transition afterwards evaluates
        the same list, so the two cannot drift apart.
        """
        # A state the machine does not know has no readable gate list. On the
        # way in that is the record's own state, a hand-repaired or legacy one
        # that `_advance` lets force leave (DEC_ADR_001_B138); failing HERE
        # would wedge the one route out (AUD-01's class of harm). The known
        # side's gates still run. A target it does not know, `_advance` refuses.
        # An abandon destination takes only its OWN entry gates, matching
        # `PipelineDomain.gates_for`. The exit gates of the state being left
        # exist to protect the merge, and this is the edge that never reaches
        # it — holding it to them makes finishing the precondition of stopping
        # (BUG_037).
        gate_ids = self._gate_ids(session.state, target)
        if not gate_ids:
            return []
        return evaluate(gate_ids, self._gate_context(session, target, cwd, extra))

    def _gate_ids(self, state: str, target: str) -> list[str]:
        """The gates between two states, each once; :meth:`pending_gates` says which."""
        try:
            abandoning = ABANDON_ROLE in self.machine.state(target).roles
        except UsageError:
            abandoning = False
        sources = [] if abandoning else [(state, "exit_gates")]

        gate_ids: list[str] = []
        for state_id, which in [*sources, (target, "entry_gates")]:
            try:
                declared = getattr(self.machine.state(state_id), which)
            except UsageError:
                continue
            gate_ids += [g for g in declared if g not in gate_ids]
        return gate_ids

    def _gate_context(
        self, session: Session, target: str, cwd: Path | None, extra: dict | None = None
    ) -> RuleContext:
        merged_extra = dict(_GATE_EXTRA_BY_TARGET.get(target, {}))
        merged_extra.update(extra or {})
        return RuleContext(
            manifest=self.manifest,
            cwd=Path(cwd or Path.cwd()),
            session=session.to_dict(),
            pipeline=self._pipeline_record(session.id),
            earlier_pipelines=self._earlier_pipelines(session.id),
            extra=merged_extra,
            setting_facts=self.setting_facts,
            mac_settings=self.mac_settings,
        )

    # -- the ways past a block (ADR-044 I2) ----------------------------

    def ways_past(
        self, session: Session, verdicts: Sequence[Evaluated], target: str,
        cwd: Path | None = None, step: Step | None = None,
    ) -> tuple[Choices, ...]:
        """The ways past what refused the step into ``target``, one answer a rule.
        ``step`` is what was refused where it is another than that step's own command."""
        at = step if step is not None else step_into(target)
        return blocked.choices(self._gate_context(session, target, cwd), verdicts, lambda gate: at)

    def step_held(self, session: Session, gate: str) -> Step | None:
        """The first step from here that ``gate`` holds, or ``None``."""
        return next((step_into(target) for target in self.machine.next_states(session.state)
                     if gate in self._gate_ids(session.state, target)), None)

    def _advance(
        self,
        session_id: str,
        target: str,
        reason: str | None = None,
        force: bool = False,
        cwd: Path | None = None,
        judged: list[Evaluated] | None = None,
        landing: LandingStamp | None = None,
        place: Mapping[str, str] | None = None,
        pushes: int = 0,
        only_from: str | None = None,
    ) -> Session | None:
        """Walk the session to ``target`` through the machine's gates.

        The edge and the gates are asked outside the record's lock, because
        gates run git and read the tree. Under it the record is read again: if
        it is the one that was judged it takes the transition, and if anything
        in it changed the whole decision goes round again, since a deliverable
        added during the evaluation is exactly what a stale pass must not pass
        over (BUG_108; ``PipelineDomain.advance`` has the same shape). A record
        that never holds still is refused with nothing written.

        ``landing`` is written onto the record with the heartbeat this advance
        stamps, in the same save (ADR-031 D2), unless a deliverable is open on
        the record then. ``place`` is the worktree and branch `isolate` made,
        which its gates read; ``pushes`` is counted in the same save, and they
        do not. ``only_from`` walks the edge from that state alone, and answers
        ``None`` from any other.

        ``force`` passes a gate or a missing edge, recorded, and is the way out
        of a state the machine does not declare; it never enters one
        (DEC_ADR_001_B138).

        ``judged`` is the edge's verdicts, already asked through
        :meth:`pending_gates` by a caller whose irreversible step came between
        the asking and this advance (`teardown`); they stand in for a second
        evaluation of the same list, whatever else the record got meanwhile.
        """
        abandoning = target in self.machine.states_with_role(ABANDON_ROLE)
        for _ in range(ADVANCE_ATTEMPTS):
            seen = self.require(session_id)
            if only_from is not None and seen.state != only_from:
                return None
            recorded = seen.to_dict()
            _place(seen, place)

            structural_override = False
            if seen.state != target:
                try:
                    self.machine.require_edge(seen.state, target)
                except (TransitionError, UsageError):
                    # A missing edge, or a record in a state the machine does not
                    # declare: force is the recorded way out of both.
                    if not force:
                        raise
                    structural_override = True
            # Forced or not: past a gate or an edge, never past the machine's states.
            self.machine.state(target)

            # The machine's own gates, on EVERY route. They used to be read by
            # exactly two hardcoded call sites (`session review`, `session
            # merge`), so the generic `session transition` walked the lifecycle
            # with zero gates and `session.named_after_isolating` was evaluated by
            # no code path at all (AUD-05). ``PipelineDomain.advance`` has always
            # done it this way; this is the same shape.
            verdicts = (
                judged if judged is not None
                else self.pending_gates(seen, target, cwd=cwd)
            )
            blocking = [v for v in verdicts if v.blocks]
            if blocking and not force:
                raise GateFailure(
                    f"{len(blocking)} gate(s) block {seen.state!r} -> {target!r}",
                    verdicts=verdicts,
                )
            landed = self._landed_abandon(seen, force, reason) if abandoning else None
            reading = self._reading(seen.host_session_id)

            with self._changing(session_id) as session:
                same = (
                    session.state == seen.state if judged is not None
                    else session.to_dict() == recorded
                )
                if not same:
                    continue
                _place(session, place)
                session.push_count += pushes
                if force and (blocking or structural_override):
                    # Recorded, never silent: an override that leaves no trace is
                    # indistinguishable from the gate never having run.
                    session.overrides.append(
                        {
                            "from": session.state,
                            "to": target,
                            "reason": reason or "forced",
                            "structural": structural_override,
                            "gates": [v.rule_id for v in blocking],
                        }
                    )
                if landed is not None:
                    session.overrides.append(landed)
                now = self._note(session, reason, reading, to=target)
                if landing is not None and not session.plan_open:
                    _write_final_landing(session, landing, now)
                session.state = target

            # After the save, so a transition that was refused or judged again
            # has freed nothing. Nothing below fails the transition: it is done.
            if target in _RELEASES_DOCS_LOCK:
                self.release_docs_lock(session)
            if session.migrate is not None and abandoning:
                # An abandoned move is no move in progress: nothing is rolled
                # back (ruling 8), and the marker stops naming it.
                storemigrate.clear_marker(self.manifest.state_root, session.id)
            self._register(session)
            return session

        raise StateError(
            f"the record of session {session_id} changed during each of "
            f"{ADVANCE_ATTEMPTS} evaluations of the gates on {target!r}, so no answer "
            f"was about the record as it stood. Nothing was recorded; run it again "
            f"once the parallel work has settled."
        )

    def _note(
        self,
        session: Session,
        reason: str | None,
        reading: tuple[dict | None, str | None],
        extra: dict | None = None,
        to: str | None = None,
    ) -> float:
        """One history row and one heartbeat. Returns the moment it stamped.

        ``reading`` is :meth:`_reading`'s, taken before the record was locked:
        it reads a transcript. It names the host it was counted for, so a
        binding that moved in between is visible on the row.

        ADR-002 D3. The anchor is the heartbeat, which this domain already
        stamped on every transition — so ``elapsed`` costs no new stored field
        and no new clock time, and the entry carries a duration and a pair of
        counters rather than a time.

        ``to`` defaults to the state the session is already in, which is what a
        **standstill** row is: something happened that the machine has no edge
        for, and the record should say so where the durations are read from.
        :meth:`resume` is the case. Routing that through
        ``_advance(session, session.state)`` instead would evaluate the current
        state's entry gates on something that is not an entry — from
        ``isolated`` it would ask ``session.named_after_isolating`` about a
        session that isolated days ago.

        Two reasons a resume row is not decoration. It is where the usage
        counter **changes identity**, and where the caller supplied the new
        host id the row carries ``usage`` and ``usage_host`` read from it, so
        the seam sits on a record that says it is a seam.

        That is the bound case and not the only one. A ``session resume`` run
        from a shell that exports no host identifier cannot see the new host —
        the host adapter rebinds afterwards, from a hook — so this row's
        readings come from the OLD counter, and the change of identity lands on
        the NEXT transition instead. Nothing is mis-measured either way: this
        row subtracts two readings of one counter, and the next one is declined
        by ``core.stats._incommensurable``'s host check exactly as a rebind
        should be. What is lost is the LABEL — the seam is detected on a row
        that does not say why it is a seam. IDEA_007 is where that reading
        would acquire an owner.

        And it **absorbs the dormant interval**:
        ``elapsed`` is wall time since the last stamp, so without a row here
        the days between two host sessions land on the next real transition and
        read as "this state took three days".

        The moment is returned rather than re-read by the caller, because two
        readings of a clock are two different times and a caller that also has
        to record it must record the same one.
        """
        now = self.clock()
        usage, usage_host = reading
        _history_row(session, reason, now, usage, usage_host, extra, to)
        return now

    @contextmanager
    def _changing(self, session_id: str) -> Iterator[Session]:
        """The session's record, to change; see the module's :func:`_changing`.

        A session that is not registered is refused before a lock is taken, so
        a mistyped id leaves no lock file behind.
        """
        self.require(session_id)
        with _changing(self.store, session_id, self.lock_timeout) as session:
            yield session

    def _save(self, session: Session) -> None:
        """Write a record as given. A caller that loaded it changes it through
        :meth:`_changing` instead; this is :meth:`start`'s, under the lock."""
        _write(self.store, session)

    # The index follows a record that is saved already, so a registry that is
    # busy never fails the step it follows; the line is then as it was.

    def _register(self, session: Session) -> None:
        with suppress(LockTimeout), self.store.locked(REGISTRY, default={"sessions": {}}) as registry:
            registry.setdefault("sessions", {})[session.id] = {
                "name": session.name,
                "state": session.state,
                "worktree": session.worktree,
                "branch": session.branch,
            }

    def _deregister(self, session_id: str) -> None:
        with suppress(LockTimeout), self.store.locked(REGISTRY, default={"sessions": {}}) as registry:
            registry.setdefault("sessions", {}).pop(session_id, None)


def _history_row(
    session: Session,
    reason: str | None,
    now: float,
    usage: dict | None = None,
    usage_host: str | None = None,
    extra: dict | None = None,
    to: str | None = None,
) -> None:
    """Append one history row stamped ``now`` and move the heartbeat to it.

    :meth:`SessionDomain._note`'s row, shared with the writes made through a
    store alone (the landing closer's outcome), which read no watermark.
    """
    entry = {
        "from": session.state,
        "to": session.state if to is None else to,
        "reason": reason,
        "elapsed": max(0.0, now - session.heartbeat) if session.heartbeat else None,
        "usage": usage,
        "usage_host": usage_host,
    }
    entry.update(extra or {})
    session.history.append(entry)
    session.heartbeat = now


def _write_final_landing(session: Session, stamp: LandingStamp, at: float) -> None:
    """Join the final landing's keys to the session's landing record (ADR-031 D2)."""
    landing = dict(session.landing) if isinstance(session.landing, dict) else {}
    landing.update({
        "at": at,
        "host": session.host_session_id,
        "prompts": stamp.prompts,
        "background": list(stamp.background) if stamp.background is not None else None,
        "carrier": None,
        "exit": stamp.exit,
        "wait": stamp.wait,
        "outcome": None,
        "outcome_at": None,
    })
    session.landing = landing


def _session_path(session_id: str) -> str:
    return f"sessions/{session_id}.json"


def _load(store: JsonStore, session_id: str) -> Session | None:
    """The record, ``None`` when there is none; one that cannot be read raises."""
    raw = store.read(_session_path(session_id))
    return Session.from_dict(raw) if isinstance(raw, dict) and raw else None


def _write(store: JsonStore, session: Session) -> None:
    store.ensure_root()
    store.write(_session_path(session.id), session.to_dict())


@contextmanager
def _changing(
    store: JsonStore, session_id: str, timeout: float = LOCK_TIMEOUT_SECONDS
) -> Iterator[Session | None]:
    """The record of ``session_id``, read under its lock and saved if it changed.

    The one route to change a record that exists. The lock is held across the
    load and the save, so what another process wrote before is on the record
    handed out, and what it writes after is written onto the result (BUG_108).
    So whatever a write rests on is asked of the record handed out, not of one
    read earlier. Leaving without a change writes nothing, and an exception
    leaves the record as it was.

    Nothing slow belongs inside, and no second lock: every other writer of the
    record waits, and a hook waits for two seconds only. ``flock`` does not nest,
    so a writer never calls another one from inside.
    """
    with store.lock(_session_path(session_id), timeout=timeout):
        session = _load(store, session_id)
        before = session.to_dict() if session is not None else None
        yield session
        if session is not None and session.to_dict() != before:
            _write(store, session)


def _place(session: Session, place: Mapping[str, str] | None) -> None:
    """Set the worktree and branch `isolate` made, if any."""
    if place is not None:
        session.worktree, session.branch = place["worktree"], place["branch"]


def _close_span(spans: list[dict], closed: Mapping) -> None:
    """Enter one closed hold of a docs-lock unit, once: onto its open span, else
    as a span of its own. A lease holds a unit once at a time, so the open span
    of that lease and unit is this hold's."""
    mine = [s for s in spans if (s.get("lease"), s.get("unit"))
            == (closed["lease"], closed["unit"])]
    if any(s.get("released_at") == closed["released_at"] for s in mine):
        return
    still_open = next((s for s in mine if not s.get("released_at")), None)
    if still_open is None:
        spans.append(dict(closed))
    else:
        still_open.update(closed)


def landing_of(store: JsonStore, session_id: str) -> dict | None:
    """Session ``session_id``'s final landing as ``store`` holds it, or ``None``.

    Read through a store alone, so the detached landing closer, which holds a
    state root and no manifest, reads the record afresh at every look.
    """
    session = _load(store, session_id)
    return session.final_landing if session is not None else None


def record_landing_outcome(
    store: JsonStore, session_id: str, outcome: str, clock=time.time,
    lock_timeout: float = LOCK_TIMEOUT_SECONDS,
) -> bool:
    """Write the landing's outcome, once (ADR-031 D5; the hand-over's since
    ADR-038). Whether it was written.

    A standstill row ``landing <outcome>``, the shape a consumed handoff note
    took: an event on a record that is torn down, saved and never
    registered again. Nothing is written for a record that is gone, has no
    final landing, or already holds an outcome: exactly one outcome stands.
    """
    if outcome not in LANDING_OUTCOMES:
        raise UsageError(f"{outcome!r} is not a landing outcome; one of "
                         f"{', '.join(LANDING_OUTCOMES)}")

    def owed(landing: dict | None) -> bool:
        return landing is not None and landing.get("outcome") is None

    if not owed(landing_of(store, session_id)):
        return False
    with _changing(store, session_id, lock_timeout) as session:
        landing = session.final_landing if session is not None else None
        if not owed(landing):
            return False
        now = clock()
        _history_row(session, f"landing {outcome}", now, extra={"landing": outcome})
        landing["outcome"], landing["outcome_at"] = outcome, now
    return True


def record_landing_carrier(
    store: JsonStore, session_id: str, host: str, carrier: dict,
    lock_timeout: float = LOCK_TIMEOUT_SECONDS,
) -> bool:
    """Write the work that ran the teardown, once (ADR-031 D5). Whether it was written.

    ``carrier`` is ``{"kind": "main"}`` or ``{"kind": "task", "id": <task
    id>}``, as the host adapter names it from the hook that saw the
    teardown's shell call. Only a final landing whose ``host`` is ``host``
    and whose carrier is still unknown is written: a carrier is a fact
    about one call, and the first hook to see it is the one that knows.
    """
    kind = carrier.get("kind") if isinstance(carrier, dict) else None
    task = carrier.get("id") if isinstance(carrier, dict) else None
    if kind == CARRIER_MAIN:
        value: dict = {"kind": CARRIER_MAIN}
    elif kind == CARRIER_TASK and isinstance(task, str) and _TASK_ID.match(task):
        value = {"kind": CARRIER_TASK, "id": task}
    else:
        raise UsageError(f"{carrier!r} is not a landing carrier: "
                         f"{{'kind': 'main'}} or {{'kind': 'task', 'id': <task id>}}")

    def owed(landing: dict | None) -> bool:
        return (landing is not None and landing.get("host") == host
                and landing.get("carrier") is None)

    if not owed(landing_of(store, session_id)):
        return False
    with _changing(store, session_id, lock_timeout) as session:
        landing = session.final_landing if session is not None else None
        if not owed(landing):
            return False
        landing["carrier"] = value
    return True


def ambiguity_message(candidates: list[Session]) -> str:
    """How to name a session when the working directory cannot.

    The remedies are ordered by what actually works from inside an agent. A
    session that has not isolated yet stands in the origin by definition, so
    "run from inside the worktree" is advice it cannot take — it is listed
    last, and the command that creates that worktree is spelled out instead.
    """
    lines = [
        (
            f"{len(candidates)} live sessions were registered here and none "
            f"of their worktrees contains this directory:"
        )
    ]
    for s in candidates:
        where = s.worktree or "(not isolated yet)"
        lines.append(f"  {s.id}  {s.name}  [{s.state}]  {where}")
    lines.append("Name the one you mean:")
    lines.append("  invariant <command> --id <id>")
    lines.append(
        "  (it names a session for an `invariant` command, and does not reach"
    )
    lines.append(
        "   a HOOK, which runs as its own process. A hook identifies a session"
    )
    lines.append(
        "   by the host session bound to it, or by the path an edit is aimed at.)"
    )
    lines.append("A session with no worktree gets one with:")
    lines.append("  invariant session isolate --execute --id <id>")
    return "\n".join(lines)


def qualified_name(slug: str, session_id: str) -> str:
    """A name that is an address.

    The id is appended to the task slug, so a session can be named by the thing
    a human would type. Uniqueness then costs nothing to enforce, because it is
    **structural**: ids are unique, therefore ``slug-id`` is unique, and there
    is no collision check here because there is no collision to check for. The
    rejected alternative was to keep bare slugs and refuse a duplicate, which
    refuses the case this feature exists for — two sessions on one long task,
    started weeks apart.

    Idempotent, and that is load-bearing rather than tidy: the name people copy
    back out of a greeting already carries the id, so
    ``session resume add-widget-abcd1234`` must not produce
    ``add-widget-abcd1234-abcd1234``.

    Not folded into :func:`_slug`. That one is a pure normaliser with no access
    to an identifier, and it runs before the id is settled — including on the
    ``uuid4`` fallback path, where the id does not exist yet.
    """
    return slug if slug.endswith(f"-{session_id}") else f"{slug}-{session_id}"


#: The name rungs of :meth:`SessionDomain.resolve_name`'s ladder, narrowest
#: first, as the numbers :func:`name_rank` answers with. They are *ordering*
#: and nothing else — never stored, never printed — so a rung inserted between
#: two of these is a renumbering and not a migration.
RANK_FULL_NAME = 0
RANK_BARE_SLUG = 1
RANK_NAME_PREFIX = 2


def name_rank(session_name: str, session_id: str, query: str) -> int | None:
    """WHICH rung of the name ladder answers ``query``, or ``None`` for none.

    The ordered form of :func:`name_matches`, and the one a caller holding
    several matches needs. A predicate can only say *yes*, so a query that is
    one record's bare slug and another's prefix comes back true twice with
    nothing to choose between them — and choosing is the whole point of a
    ladder whose rungs get narrower. The rank hands the precedence back.

    It lives here rather than in the caller because it *is*
    :meth:`SessionDomain.resolve_name`'s ordering, and that method reads it —
    two spellings of one precedence is the duplication that drifts, and this
    one would drift silently, since both spellings would keep answering
    plausibly.

    ``session_id`` is what makes the middle rung possible: a name carries its
    id, so the bare slug is recovered by re-qualifying the query rather than by
    guessing where the name ends.
    """
    if not query or not session_name:
        return None
    if session_name == query:
        return RANK_FULL_NAME
    if session_id and session_name == qualified_name(query, session_id):
        return RANK_BARE_SLUG
    if session_name.startswith(query):
        return RANK_NAME_PREFIX
    return None


def name_matches(session_name: str, session_id: str, query: str) -> bool:
    """Does a session answer to ``query`` by NAME?

    :meth:`SessionDomain.resolve_name`'s ladder minus the parts that need the
    live set: the full name, the bare slug, and a name prefix. Exported at
    module level because a caller that has no session documents to scan still
    has to ask — ``domains/stats`` joins on a name it read off a telemetry
    record, and its records outlive the sessions that produced them.

    It **flattens the ladder's precedence** — which is the honest shape for a
    predicate, and the reason :func:`name_rank` exists beside it. A caller that
    only has to decide whether one session answers to one query (``session
    resume --id X <name>``, where the answer is already pinned) wants this one;
    a caller choosing *between* matches wants the rank. Both are the same
    answer, so they cannot disagree.
    """
    return name_rank(session_name, session_id, query) is not None


def name_ambiguity_message(candidates: list[Session]) -> str:
    """How to name a session when a partial name cannot.

    A sibling of :func:`ambiguity_message` rather than a reuse of it: that one
    is about worktrees and origins — where the caller is standing and which
    sessions were registered above it — and none of that transfers to a query
    that simply matched more than one name.

    Every candidate is printed with its full name, because the full name is the
    answer: a name carries its id, so it is unambiguous by construction and the
    remedy is to copy one of these lines.
    """
    lines = [f"that names {len(candidates)} sessions:"]
    for s in candidates:
        lines.append(
            f"  {s.name}  [{s.state}]  {plan_reader.progress(s.plan).describe()}"
        )
    lines.append(
        "Name one in full. A session name carries its id, so the full name "
        "cannot be ambiguous:"
    )
    if candidates:
        lines.append(f"  invariant session resume {candidates[0].name}")
    return "\n".join(lines)


def host_slug(host_session_id: str | None) -> str:
    """The short form of a host session identifier.

    The LAST eight alphanumerics, which is the form this project's own tooling
    has used for its worktree names since before the library existed. Matching
    it means sessions created by that tooling resolve here with no migration.
    Taking the first eight instead would silently match nothing.
    """
    if not host_session_id:
        return ""
    alphanumeric = "".join(c for c in str(host_session_id) if c.isalnum())
    return alphanumeric[-8:] if alphanumeric else ""


#: How long a derived handoff name may be, in words and in characters. Two
#: bounds because they fail differently: a word cap keeps a long item from
#: becoming a sentence, a character cap keeps a few long words from becoming
#: an unreadable terminal title. The name is cut at a word, never mid-word,
#: unless the first word alone is over the bound.
HANDOFF_NAME_WORDS = 6
HANDOFF_NAME_CHARS = 48

#: A handoff note is a keyword line, not a document. The bound is far above
#: any real one and far below what a shell argument or a prompt can carry.
HANDOFF_NOTE_MAX = 2000

#: How each outcome of ``session report`` reads (ADR-027 D1): the session's
#: part is finished, it is blocked, or it needs the user; and, the answers to
#: the oracle's health check (ADR-038 D9), it is still working, or stuck.
REPORT_OUTCOMES = ("done", "blocked", "needs-user", "working", "stuck")
#: A session's account of its queue entry's brief (ADR-031 D17): every part
#: landed, or some was left and is carried by other open work.
BRIEF_MET = "met"
BRIEF_LEFT = "left"
BRIEF_STATES = (BRIEF_MET, BRIEF_LEFT)


def vet_line(
    manifest,
    text: str | None,
    *,
    noun: str,
    one_line: str,
    refused: str,
    again: str,
    bound: int = HANDOFF_NOTE_MAX,
) -> str:
    """``text`` stripped, or a refusal saying why it cannot be written down.

    The one check every short line invariant records for another session or
    the oracle goes through: a handoff note, a report note, a queue entry's
    ``ref`` and ``brief`` (ADR-005 D1, ADR-027 D10). Empty, a line break, past
    ``bound`` and the exemption marker are refused; so is any privacy finding
    under the project's own patterns, redacted in the refusal. ``noun`` names
    the line in the messages; ``one_line`` is the line-break refusal;
    ``refused`` and ``again`` say what was not done and what to do instead.
    All but the line break is :func:`vet_text`'s.
    """
    value = (text or "").strip()
    if "\n" in value or "\r" in value:
        raise UsageError(one_line)
    return vet_text(manifest, value, noun=noun, refused=refused, again=again, bound=bound)


def vet_text(
    manifest,
    text: str | None,
    *,
    noun: str,
    refused: str,
    again: str,
    bound: int = HANDOFF_NOTE_MAX,
) -> str:
    """``text`` stripped, its line breaks kept, or a refusal saying why it cannot be
    written down: what :func:`vet_line` asks, of a text of several lines (ADR-045 I26C)."""
    from ..core.privacy import EXEMPTION_MARKER, PrivacyScanner

    value = (text or "").strip()
    if not value:
        raise UsageError(f"a {noun} cannot be empty")
    if len(value) > bound:
        raise UsageError(
            f"a {noun} is not a document: {len(value)} characters against a bound of {bound}"
        )
    if EXEMPTION_MARKER in value:
        raise GateFailure(
            f"a {noun} cannot carry the {EXEMPTION_MARKER!r} marker: "
            f"it would exempt the whole {noun} from the one scan it gets"
        )
    findings = PrivacyScanner.from_manifest(manifest).scan_text(value)
    if findings:
        lines = [f"the {noun} carries personal or operational data, so {refused}:"]
        lines += [f"  {finding.describe()}" for finding in findings]
        lines.append(f"  Describe it by its characteristics instead, and {again}.")
        raise GateFailure("\n".join(lines))
    return value


#: The ``next:`` label, wherever it sits in the note. The look-behind keeps it
#: from matching the tail of a longer word.
_NEXT_ITEM = re.compile(r"(?<![A-Za-z0-9_])next\s*:\s*(?P<item>.+)", re.IGNORECASE)

#: Where the next item ENDS: a list separator, an arrow, or the start of the
#: next ``label:``. What follows an arrow is a routing hint ("-> bugprep"), not
#: part of what the work is called.
_NEXT_ITEM_END = re.compile(
    r"\s*(?:·|•|\||;|->|→|=>|\s[A-Za-z][A-Za-z_-]*:\s)"
)

#: A work-item type prefix. ``BUG_X`` and ``IDEA_X`` name X; the type is noise
#: in a session name, and keeping it costs a word of a six-word budget.
_ITEM_TYPE_PREFIX = re.compile(r"\b(?:bug|idea)_", re.IGNORECASE)


def handoff_token(session_id: str, at: float) -> str:
    """The claim token naming one recorded note: ``<session-id>:<at>``.

    ``at`` is written with ``repr``, which round-trips a float exactly, and the
    record stores it through JSON, which does too — so the reader matches by
    equality rather than by a tolerance that could name a neighbour.
    """
    return f"{session_id}:{float(at)!r}"


def handoff_name(note: str, name: str | None = None) -> str | None:
    """A short kebab-case name for the session a handoff starts, or ``None``.

    ``name``, when given, wins and is only normalised — the operator chose it,
    so it is not shortened, and one with no alphanumeric character in it is
    refused the way a session name is.

    Derived from the note's ``next:`` item, because that is what the next
    session is FOR: ``next: P1.11 BUG_PERLIB_MINTED_KEY_CLOBBERED_AFTER_BINDING
    critical -> bugprep`` names ``p1-11-perlib-minted-key-clobbered``.

    Deterministic — a pure function of the note — so a dry run and the real
    run name the same session, and a reader can predict the name from the
    note. ``None`` when there is no ``next:`` item or it holds no word; the
    caller refuses rather than inventing a name, because a session named after
    nothing is one nobody can find again.
    """
    if name is not None:
        return _slug(name)
    match = _NEXT_ITEM.search(note or "")
    if match is None:
        return None
    item = match.group("item")
    end = _NEXT_ITEM_END.search(item)
    if end is not None:
        item = item[: end.start()]
    words = re.findall(r"[a-z0-9]+", _ITEM_TYPE_PREFIX.sub("", item).lower())
    if not words:
        return None
    kept = words[:HANDOFF_NAME_WORDS]
    while len(kept) > 1 and len("-".join(kept)) > HANDOFF_NAME_CHARS:
        kept.pop()
    return "-".join(kept)[:HANDOFF_NAME_CHARS]


def _branch_names(root: Path) -> list[str]:
    proc = subprocess.run(
        ["git", "branch", "--format=%(refname:short)"],
        cwd=str(root),
        capture_output=True,
        text=True,
        check=False,
        env=git.repository_env(root),
    )
    if proc.returncode != 0:
        return []
    return [line.strip() for line in proc.stdout.splitlines() if line.strip()]


def _resolved(cwd: Path | str | None) -> Path:
    """The caller's location, defaulting to where this process is standing.

    Defaulted rather than required so that every existing caller keeps
    working, and resolved here so that a symlinked path and the real one are
    the same directory — which is what a host handing over ``/tmp`` on macOS
    actually passes.
    """
    try:
        return Path(cwd or Path.cwd()).resolve()
    except OSError:
        # The working directory has already been removed. Nothing can be
        # inside a path that cannot be named, and refusing to tear down
        # because the location is unreadable would block the cleanup that
        # follows exactly this situation.
        return Path("/")


def _contains(root: Path, candidate: Path) -> bool:
    try:
        root = root.resolve()
    except OSError:
        return False
    return candidate == root or root in candidate.parents


def _slug(name: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", str(name).lower()).strip("-")
    if not slug:
        raise UsageError("a session name must contain at least one alphanumeric character")
    return slug
