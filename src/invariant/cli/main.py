"""The ``invariant`` command line.

The CLI is the whole API. Hooks are shims that call it, agents are instructed
to call it, and a human debugging a wedged state calls the same commands. There
is no second path into the engine, which is what keeps "what the agent was
told" reproducible: it is this program's output.
"""

from __future__ import annotations

import argparse
import contextlib
import functools
import json
import os
import re
import shlex
import subprocess
import sys
import time
from collections.abc import Callable, Collection, Iterator, Mapping, Sequence
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any

from ..core import plan as plan_reader
from ..core.agents import AgentSource
from ..core.errors import (
    GateFailure,
    InvariantError,
    LockTimeout,
    ManifestError,
    StateError,
    UsageError,
)
from ..core.manifest import (
    DATA_STORE_RECORDS,
    DEFAULTS,
    MANIFEST_RELPATH,
    RECORD_PATH_KEYS,
    Level,
    Manifest,
    data_store_records,
    manifest_tracking,
    project_relative,
    read_in_repo,
)
from ..core.routes import AN_ACTION, HELD, Step, next_step, task_moves_to, withdraw_line
from ..core.routes import drawn as ways_drawn
from ..core.routes import lines as way_lines
from ..core.rules import (
    HELD_OUT_OF_STANDDOWN,
    RuleContext,
    always_layer_summary,
    apply_acknowledgements,
    baseline_summary,
    coverage_advisory_exception,
    design_snapshot_notice,
    evaluate,
    get_rule,
    grant_outcomes,
    grants_over_overturn,
    guideline_gate_of,
    rules_for,
    sweep_cadence_summary,
    user_overturn,
    user_owned_guideline,
)
from ..core.steps import step_name
from ..core.store import LOCK_TIMEOUT_SECONDS, InertStore, JsonStore
from ..domains.pipeline import (
    PipelineDomain,
    audit_line,
    describe_run,
    design_snapshot_taken,
    summarise,
    unchecked_agents,
)
from ..domains.session import (
    LANDING_RULE,
    REPORT_OUTCOMES,
    Session,
    SessionDomain,
    name_ambiguity_message,
    name_matches,
)

#: Absolute paths inside free text. Used only to find a session worktree an
#: agent prompt names — every hit is checked against the live session registry
#: before it means anything, so a loose match costs nothing.
_ABSOLUTE_PATH = re.compile(r"/[^\s'\"`,;]+")

EXIT_OK = 0

#: Distinguishes "not resolved yet" from "resolved to nothing". A plain None
#: default would re-run host detection on every access for a project whose
#: host has no telemetry reader.
_UNSET = object()


# -- output helpers ----------------------------------------------------


#: How the operator asks for the shipped version back. Printed wherever an
#: install leaves a file alone, because a skip the operator cannot reverse is
#: only half an improvement on a write they could not prevent.
_OVERWRITE_LOCAL_HINT = "  pass --overwrite-local to replace them with the shipped version"
#: Said beside a skipped agent (ADR-012 D8): an overlay survives an upgrade.
_OVERLAY_HINT = (
    "  to keep an agent edit, move the edit into an overlay (agents.overlays), "
    "or a model line into agents.tiers and host.tier_map, then pass --overwrite-local"
)


def _because(why: str | None) -> str:
    """The suffix naming which input a stale copy's rewrite answers to."""
    return f" — {why}" if why else ""


def emit(args, payload: dict, text: str = "") -> int:
    if getattr(args, "json", False):
        print(json.dumps(payload, indent=2, sort_keys=True, default=str))
    elif text:
        print(text)
    return EXIT_OK


def worth_reporting(verdict, verbose: bool) -> bool:
    """Does this verdict earn a line on the default (non-verbose) output?

    One predicate, because there were two and they drifted. `cmd_check` kept
    its own inline copy which read `args.verbose` directly — and the `check`
    subparser defines no such flag, so the command raised on every invocation
    until this was pulled out. The rule now lives in one place for the same
    reason `_changed_set` does: a second copy is how the two come to disagree
    while each looks right on its own.
    """
    if verdict.verdict.skipped:
        # A BLOCKING gate going inapplicable is reported on the default path:
        # the project declared it must hold, and the reader is owed the fact
        # that it did not run rather than a silence that reads exactly like a
        # pass (BUG_020). Advisory skips stay behind --verbose, where they
        # were, because there is nothing to act on.
        return verdict.skipped_blocking or verbose
    if verdict.verdict.ok:
        return verbose
    return True


def report_verdicts(verdicts, args, choices=()) -> None:
    """The verdicts a reader is owed, then the ways past what stops the work
    where ``choices`` has them (ADR-044 I1)."""
    if getattr(args, "json", False):
        return
    verbose = getattr(args, "verbose", False)
    for verdict in verdicts:
        if worth_reporting(verdict, verbose):
            print(verdict_text(verdict, choices), file=sys.stderr)
    if choices:
        print("\n".join(["", *way_lines(choices)]), file=sys.stderr)


def verdict_text(verdict, choices=()) -> str:
    """A verdict as a terminal prints it. Where ``choices`` tells how it can be
    settled its fix lines stand there; where nobody told it, one line leads to
    the command that does."""
    if any(verdict.rule_id in found.case.gates for found in choices):
        return replace(verdict, verdict=replace(verdict.verdict, fixes=())).render()
    if verdict.blocks:
        return (f"{verdict.render()}\n"
                f"        to see how it can be settled: invariant check {verdict.rule_id}")
    return verdict.render()


def verdicts_payload(verdicts, choices=()) -> list[dict]:
    return [_verdict_payload(v, choices) for v in verdicts]


def _verdict_payload(v, choices=()) -> dict:
    payload = {
        "rule": v.rule_id,
        "level": v.level.value,
        "ok": v.verdict.ok,
        "skipped": v.verdict.skipped,
        "message": v.verdict.message,
        "detail": v.verdict.detail,
        "fixes": list(v.verdict.fixes),
    }
    # Only a rule that computes findings carries them (ADR-012 D5, DN-16).
    if v.verdict.findings is not None:
        payload["findings"] = [dict(record) for record in v.verdict.findings]
    # Only a gate whose ways past were asked for carries them (ADR-044 D6).
    told = [found.to_dict() for found in choices if v.rule_id in found.case.gates]
    if told:
        payload["choices"] = told
    return payload


# -- context assembly --------------------------------------------------


@dataclass(frozen=True)
class Unplaced:
    """A call that reached into another project and could not be placed there.

    ADR-011 D7. ``reason`` is ``unowned`` (no live session worktree there
    contains the path), ``ambiguous`` (the paths the call names land on more
    than one session; ``sessions`` lists them as ``project:id``),
    ``unreadable`` (that project's manifest could not be loaded; ``detail``
    says why) or ``store`` (the path lies in another project's store, which
    has no worktree per session, so no path there names one: ADR-014 D5).
    ``manifest`` is the foreign project's, when it loaded, so the host adapter
    can ask whether a read would have been evidence there.
    """

    path: Path
    project: Path
    reason: str
    sessions: tuple[str, ...] = ()
    manifest: Manifest | None = None
    detail: str = ""


@dataclass(frozen=True)
class _Foreign:
    """Another invariant project, and a read-only view of its sessions."""

    root: Path
    manifest: Manifest | None
    sessions: SessionDomain | None
    error: str = ""
    #: ``root`` is a store, not a project: no path in it names a session.
    store: bool = False


def _paths_named_by(payload) -> list[Path]:
    """The absolute paths a tool call names: its ``file_path``, else its brief.

    The same two places :meth:`Context.resolution_for_payload` reads, in the
    same order: a call that names a destination is about that destination,
    and only a pathless one is read for the worktrees its prompt names.
    """
    tool_input = payload.get("tool_input") if isinstance(payload, Mapping) else None
    if not isinstance(tool_input, Mapping):
        return []
    raw = tool_input.get("file_path") or tool_input.get("notebook_path")
    if raw:
        path = Path(str(raw))
        return [path] if path.is_absolute() else []
    return _prompt_paths(tool_input.get("prompt"))


def _prompt_paths(prompt) -> list[Path]:
    """Every absolute path a brief mentions, trailing punctuation stripped."""
    if not isinstance(prompt, str) or "/" not in prompt:
        return []
    return [
        Path(found.rstrip(".,;:)]}'\"`")) for found in _ABSOLUTE_PATH.findall(prompt)
    ]


def _is_within(path: Path, root: Path) -> bool:
    resolved = path.resolve()
    return resolved == root or root in resolved.parents


#: The variable that names a session when no ``--id`` does: a fallback for
#: scripts that export it, never the form the engine recommends (IDEA_042).
SESSION_ENV = "INVARIANT_SESSION_ID"

#: The help of the one ``--id`` every session-resolving command inherits. The
#: parser-walk test finds the shared flag by it, and it says "session" because
#: ``--id`` and ``--rule ID`` elsewhere name items and rules.
SESSION_ID_HELP = (
    f"session id; without it, {SESSION_ENV}, then the working directory, "
    "names the session"
)


def explicit_session_id(given: str | None) -> str | None:
    """``--id``, after refusing a variable that names a different session.

    The argument outranks the variable, and the variable alone keeps working
    as before. Both given and disagreeing is a caller holding two answers to
    one question; picking either silently would act on a session somebody did
    not mean, so neither is picked.
    """
    exported = os.environ.get(SESSION_ENV)
    if given and exported and given != exported:
        raise UsageError(
            f"--id {given} and {SESSION_ENV} ({exported}) name different "
            f"sessions; nothing was done.\n"
            f"  Name one: keep --id {given} and unset {SESSION_ENV}, or drop "
            f"--id."
        )
    return given


def _heavy_turn(endless: bool = False):
    """The turn all heavy runs of this machine share (ADR-046 D18), what it
    waits for said on stderr: too little free space first (ADR-051 D8). ``endless`` is a
    sweep's: nobody's shell ends it, so it waits for its turn as long as it takes."""
    from ..core import heavyturn
    from ..core.home import heavy_turn_folder
    from . import space_wiring

    return heavyturn.HeavyTurn(
        heavy_turn_folder(), patience=None if endless else heavyturn.PATIENCE_SECONDS,
        say=lambda line: print(line, file=sys.stderr, flush=True),
        lacking=space_wiring.lacking,
    )


def _heavy_runs():
    """Which heavy run is going on this machine, and who waits for it."""
    from ..core import heavyturn
    from ..core.home import heavy_turn_folder

    return heavyturn.state(heavy_turn_folder())


def _landing_window(store):
    """What the host last wrote of the window a session runs in, as
    ``domains/landing`` asks it: whether its process is gone, and whether it is at
    work, in its turn or in its background. Read from the attention record the oracle
    owns, as the docs lock asks it; no record says nothing."""
    from ..domains.landing import Window
    from ..oracle.attention import TURN_RUNNING, AttentionStore
    from ..oracle.scan import lease_host_alive

    def window(host: str) -> Window:
        alive = lease_host_alive({"host": host, "state_root": str(store.root)})
        try:
            record = AttentionStore(store).read(host)
        except Exception:  # noqa: BLE001 - an unreadable record says nothing
            record = None
        busy = record is not None and (record.turn == TURN_RUNNING or bool(record.background))
        return Window(gone=alive is False, working=busy and alive is True)

    return window


def _sharing_of(manifest, store, sessions, lock_timeout: float = LOCK_TIMEOUT_SECONDS):
    """The one place a ``SharingDomain`` is built: a command's, the hook's, and the hand of
    the chain step (ADR-046 D13)."""
    from ..domains.sharing import SharingDomain
    from .question_desk import asks_now

    return SharingDomain(manifest, store, sessions, common=project_common_files,
                         window=_landing_window(store), lock_timeout=lock_timeout,
                         asks=lambda session: asks_now(str(store.root), session))


class Context:
    """Everything a command needs, assembled once."""

    def __init__(
        self,
        cwd: Path | None = None,
        required: bool = True,
        session_id: str | None = None,
        host_session_id: str | None = None,
        manifest_start: Path | None = None,
        probe: bool = False,
        crossed_from: Path | None = None,
        record_lock_timeout: float = LOCK_TIMEOUT_SECONDS,
        manifest: Manifest | None = None,
    ) -> None:
        self.cwd = Path(cwd or Path.cwd())
        #: How long this context's writers of a session's or a pipeline's
        #: record wait for its lock. A hook passes the host's budget; see
        #: `HOOK_LOCK_SECONDS`.
        self.record_lock_timeout = record_lock_timeout
        #: ``manifest_start`` separates "which project governs this call" from
        #: "where is this process standing". Hooks pass the host's project
        #: directory here (AUD-04): the host guarantees that to its hooks,
        #: while the process working directory can be anywhere — and resolving
        #: the manifest from a cwd outside the project used to silently disable
        #: every gate. ``cwd`` stays honest for the rules that ask git about
        #: the directory the call actually runs in.
        #: ``manifest`` is one already located from ``manifest_start``, which
        #: the hook resolves once to decide where to start and hands down
        #: rather than resolving the same project twice.
        self.manifest = manifest or Manifest.locate(
            manifest_start or self.cwd, required=required
        )
        #: A probe reads the real state and writes none of it. Every domain
        #: this context builds shares this one store, so swapping it here
        #: covers every write a hook can reach (BUG_059).
        self.store = (InertStore if probe else JsonStore)(self.manifest.state_root)
        #: An explicit --id, carried rather than exported. Writing it into
        #: os.environ would work and would also outlive the command, silently
        #: re-answering the same question for everything that ran afterwards.
        #: It outranks INVARIANT_SESSION_ID, which stays the fallback; the two
        #: naming different sessions is refused here, before any domain is
        #: built, so the refusal records nothing (IDEA_042).
        self.session_id = explicit_session_id(session_id)
        #: The agent host's session identifier, from the hook payload. The one
        #: attribution signal that survives the host resetting cwd between
        #: calls — without it, concurrent sessions are indistinguishable from
        #: the main checkout, which is exactly when attribution matters.
        #:
        #: A context re-rooted into another project carries none (ADR-011 D5):
        #: ``SessionEnd`` fires in the host's own project, so a binding learned
        #: in a foreign registry could never be marked spent.
        self.host_session_id = None if crossed_from is not None else (
            host_session_id or os.environ.get("INVARIANT_HOST_SESSION_ID")
        )
        #: The host's project root when this context was re-rooted into the
        #: project a call's path names (:meth:`for_payload`); ``None`` otherwise.
        self.crossed_from = crossed_from
        #: Set by :meth:`for_payload` when the call reached into another
        #: project and could not be placed there. Nothing may be recorded for
        #: such a call, anywhere; the host adapter says so instead (ADR-011 D7).
        self.unplaced: Unplaced | None = None
        self._probe = probe
        #: Resolved once and cached, because every transition reads a watermark
        #: through it and rebuilding the reader per property access would
        #: re-scan the transcript directory each time.
        self._sample_source: object = _UNSET

    @property
    def sample_source(self):
        """The concrete host reader, chosen here and nowhere else (ADR-002 D2).

        This is what the protocol buys: ``core`` and ``domains`` know only
        ``SampleSource``, and the one line that names a host lives in the CLI.
        A host with no reader in this release resolves to ``None``, and every
        command that *reads* the store keeps working — only ingest refuses,
        and it says why.
        """
        if self._sample_source is _UNSET:
            self._sample_source = None
            if self.manifest.get("host.kind") == "claude_code":
                from ..hosts.claude_code_telemetry import ClaudeCodeTranscripts

                self._sample_source = ClaudeCodeTranscripts(origin=self.manifest.root)
        return self._sample_source

    @property
    def watermarks(self):
        """Injected into both FSM domains so their transitions carry one (D3).

        Never a reason a transition can fail — see ``TranscriptWatermarks``.
        """
        from ..core.stats import TranscriptWatermarks

        return TranscriptWatermarks(self.sample_source)

    @property
    def stats(self):
        from ..domains.stats import StatsDomain

        return StatsDomain(self.manifest, self.store, source=self.sample_source)

    @property
    def sessions(self) -> SessionDomain:
        return SessionDomain(
            self.manifest, self.store, watermarks=self.watermarks,
            host_alive=_lease_host_alive if self.manifest.store is not None else None,
            lock_timeout=self.record_lock_timeout,
            setting_facts=_setting_facts, mac_settings=_mac_settings_watched,
        )

    @property
    def pipelines(self) -> PipelineDomain:
        return PipelineDomain(
            self.manifest, self.store, watermarks=self.watermarks,
            host_instruction_files=host_instruction_files(self.manifest),
            host_agent_plan=host_agent_plan(self.manifest),
            lock_timeout=self.record_lock_timeout,
            forbidden_models=host_forbidden_models(self.manifest),
            turn=_heavy_turn(),
        )

    @property
    def landing(self):
        """The use case of a landing: the turn, the sync, what is owed again
        (ADR-046 D16), handed the two domains and what only this layer may ask."""
        from ..domains.landing import LandingDomain
        from ..oracle.scan import pid_exists

        sharing = self.sharing
        return LandingDomain(
            self.manifest, self.store, self.sessions, self.pipelines,
            window=_landing_window(self.store), running=pid_exists,
            common=project_common_files, lands_after=sharing.lands_after,
            shared=sharing.shared_files,
        )

    @property
    def side_by_side(self) -> bool:
        """Whether this project's tasks share anything: one look whether a file is there,
        which is all a hook pays with no batch on (ADR-046 D13)."""
        from ..core.sharing import RECORD

        return self.store.exists(RECORD)

    @property
    def sharing(self):
        """What the running tasks share while a batch is on (ADR-046 D13)."""
        return _sharing_of(self.manifest, self.store, self.sessions, self.record_lock_timeout)

    @property
    def patches(self):
        """The change one task sends another (ADR-046 D14)."""
        from ..domains.patches import PatchesDomain

        return PatchesDomain(
            self.sharing, self.sessions, self.pipelines,
            landing=lambda session_id: self.landing.show(session_id).place is not None)

    @property
    def looks(self):
        """A task says which files it changes (ADR-046 D22)."""
        from ..domains.looks import LooksDomain

        return LooksDomain(self.sharing, lambda: _queue_of(self.manifest, self.store),
                           self.sessions)

    @property
    def items(self):
        return _items_of(self.manifest, self.store)

    @property
    def sweeps(self):
        from ..adapters import get_adapter
        from ..core.needs import srcdir_of
        from ..domains.sweep import SweepDomain

        # The composition root hands the sweep its adapters, as it hands
        # every domain its seams (ADR-041 D11, DEC_ADR_041_I3): a target of a
        # further ecosystem is read by the adapter this lookup returns.
        srcdir = srcdir_of(self.manifest)
        return SweepDomain(
            self.manifest, self.store,
            adapter_for=lambda ecosystem: get_adapter(ecosystem, docs_srcdir=srcdir),
            turn=_heavy_turn(endless=True),
        )

    @property
    def memory(self):
        from ..domains.memorystore import MemoryStore

        return MemoryStore.from_manifest(self.manifest)

    def folder_news(self, conversation: str | None) -> list[str]:
        """What a conversation is to be told of its large temporary folder, once (ADR-051 D8). A
        probe tells nobody: to tell is to note it as told."""
        from . import space_wiring

        return [] if self._probe else space_wiring.large_tasks().news(conversation)

    def question_lines(self, session) -> list[str]:
        """A line for each question ``session`` asked its user that is open, or
        answered and not read (ADR-045 I8)."""
        from .question_desk import standing_lines

        return standing_lines(str(self.manifest.state_root), session.id)

    def current_session(self, strict: bool = True, target=None):
        if self.session_id:
            return self.sessions.require(self.session_id)
        return self.sessions.current(
            self.cwd,
            strict=strict,
            target=target,
            host_session_id=self.host_session_id,
        )

    def require_session(self):
        session = self.current_session()
        if session is None:
            raise UsageError(
                "no session is active here. Start one with 'invariant session "
                "start <task-name>', or name one with --id <id>."
            )
        return session

    def session_for_payload(self, payload: dict):
        """Who this tool call belongs to, using the path the call itself names.

        The path a call is aimed at is the strongest attribution signal a hook
        ever gets: it is in the payload, it is absolute, and it does not depend
        on the working directory the host happens to be in or on an environment
        variable a tool call cannot carry. That is true of a *read* as much as
        of a write, which is why post-tool-use recording resolves through here
        too rather than by working directory alone (BUG_010). An agent dispatch
        carries no ``file_path``, but it is not therefore pathless: a dispatch
        whose prompt names exactly one live session's worktree is aimed at that
        session as plainly as an edit landing inside it, so that is read as the
        target too. It is one route with one precedence, not two.

        Reading it is what lets ONE host session drive several tracks at once.
        Without it a dispatch resolves by working directory and host identifier
        alone, so a parent driving two sessions records every agent against
        whichever session it happens to be bound to. The other track's pipeline
        then shows that no agent ran, and its block-level ``agents.*_ran`` gates
        become unsatisfiable by anything that track can do — the wedge shape
        this project treats as an engine defect rather than a reason to force.

        When that path identifies a session which has no host identifier
        recorded — every session registered before the identifier existed — the
        mapping is learned here, so the *next* call from the same host session
        resolves by identifier alone and works for tool calls that carry no
        path at all.
        """
        return self.resolution_for_payload(payload).session

    def resolution_for_payload(self, payload: dict):
        """:meth:`session_for_payload`, plus *how* it decided.

        Callers that only need the answer use ``session_for_payload``. The
        ``how`` matters to the evidence writers: ``origin`` returns a real
        session and is still a guess, and evidence written on a guess is what
        put a foreign session's agent into a pipeline that never dispatched it
        (BUG_028). :attr:`Resolution.proven` is the question they ask.
        """
        from ..domains.session import Resolution

        if self.session_id:
            return Resolution(self.sessions.require(self.session_id), "explicit")

        tool_input = payload.get("tool_input")
        target = None
        if isinstance(tool_input, Mapping):
            raw = tool_input.get("file_path") or tool_input.get("notebook_path")
            target = Path(str(raw)) if raw else None
            if target is None:
                named = self._worktree_named_in_prompt(tool_input.get("prompt"))
                if named is not None:
                    # A dispatch outranks the host's own binding, where a read
                    # or an edit does not. The distinction is who acts. Reading
                    # a peer's file is the host reaching across a boundary, and
                    # attributing it to the peer would hide the crossing — which
                    # is why step 2 beats step 3 there, and still does.
                    #
                    # A dispatch is the opposite shape: the host is not acting
                    # on the named worktree, it is DELEGATING into it, and the
                    # run being recorded is the delegate's. One host binding
                    # holds one session, so it cannot represent two concurrent
                    # delegations — a parent driving two tracks banks every
                    # agent on whichever session it started last. That is the
                    # wedge this route exists to close: the OTHER track's
                    # block-level ``agents.*_ran`` gates become unsatisfiable by
                    # anything that track can do, because the evidence was filed
                    # under a session it does not own. Adding the route without
                    # this precedence left it unreachable in the one case it was
                    # written for.
                    owner = self.sessions.by_worktree_containing(named)
                    if owner is not None:
                        return Resolution(owner, "prompt")
                    target = named

        resolution = self.sessions.resolve(
            self.cwd, target=target, host_session_id=self.host_session_id
        )
        # Resolution only. This used to ADOPT here — bind the resolved session
        # to the calling host — and that made ownership a side effect of asking
        # a question. Every pre-tool-use evaluation ran it, including calls that
        # were then DENIED, so a refused edit still claimed the session, and so
        # did a diagnostic that never touched a file. One stray call aimed into
        # an unowned worktree transferred a peer's session to whoever made it,
        # silently and with no way for the real owner to reclaim it.
        #
        # The binding now happens in post-tool-use, where the tool provably ran.
        # "Someone successfully edited inside this worktree" is evidence of
        # ownership; "someone asked whether they could" is not.
        return resolution

    def for_payload(self, payload) -> Context:
        """The context that governs this tool call (ADR-011).

        Itself, unless the call names a path inside ANOTHER invariant project
        and that path lies in exactly one live session worktree there. Then a
        context rooted in that project, standing in that worktree, with no host
        identifier — so enforcement and recording both happen where the work
        is, against the registry that actually holds the session (BUG_040).

        "Exactly one" is the user's ruling, applied to every path the call
        names: a ``file_path`` is one path, and a brief may name several, so
        every live-worktree match — the host project's included — must land on
        the same session. A call that reaches into another project and fails
        that test is not re-rooted and is marked :attr:`unplaced`; nothing is
        recorded for it anywhere, because recording it here by the host's
        binding is how a gate in this project went green on work done in that
        one (BUG_010).

        Which project a path belongs to is read off the path itself — the
        nearest manifest above it — rather than from the oracle's index, which
        only knows projects a host has been rooted in (ADR-011 D2). A path in
        no invariant project is ungoverned and changes nothing.
        """
        if self.session_id or os.environ.get(SESSION_ENV):
            # Step 1 outranks every path, and it names a session in the
            # project that reads it (ADR-011 D6).
            return self
        paths = _paths_named_by(payload)
        root = self.manifest.root.resolve()
        # The project's own store is home (ADR-014 D5): its docs are read in
        # the store's main checkout, attributed by the ordinary order and
        # then checked against the holder of the path's unit.
        own_store = self.manifest.store.root.resolve() if self.manifest.store else None

        def at_home(path: Path) -> bool:
            return _is_within(path, root) or (
                own_store is not None and _is_within(path, own_store)
            )

        if all(at_home(path) for path in paths):
            return self

        owners: dict[tuple[str, str], tuple[_Foreign | None, object, Path]] = {}
        reached: list[tuple[Path, _Foreign]] = []
        projects: dict[Path, _Foreign | None] = {}
        for path in paths:
            home = self.sessions.by_worktree_containing(path)
            if home is not None:
                owners[("", home.id)] = (None, home, path)
                continue
            if at_home(path):
                continue
            foreign = self._foreign_project(path, projects)
            if foreign is None:
                continue
            reached.append((path, foreign))
            if foreign.sessions is None:
                continue
            owner = foreign.sessions.by_worktree_containing(path)
            if owner is not None:
                owners[(str(foreign.root), owner.id)] = (foreign, owner, path)

        if not reached:
            return self

        stored = next(((p, f) for p, f in reached if f.store), None)
        if stored is not None:
            path, foreign = stored
            self.unplaced = Unplaced(path=path, project=foreign.root, reason="store")
            return self

        unreadable = next(((p, f) for p, f in reached if f.sessions is None), None)
        if unreadable is None and len(owners) == 1:
            foreign, owner, _ = next(iter(owners.values()))
            if foreign is None:
                # The only session the call names is this project's own: the
                # ordinary order already places it.
                return self
            return Context(
                cwd=Path(owner.worktree),
                manifest_start=foreign.root,
                probe=self._probe,
                crossed_from=root,
                record_lock_timeout=self.record_lock_timeout,
            )

        if unreadable is not None:
            path, foreign = unreadable
            self.unplaced = Unplaced(
                path=path, project=foreign.root, reason="unreadable",
                detail=foreign.error,
            )
        elif owners:
            labels = tuple(
                f"{(f.root.name if f else root.name)}:{s.id}"
                for f, s, _ in owners.values()
            )
            # Name the foreign side of the ambiguity: a foreign match if there
            # is one, else the foreign path that matched nothing.
            path, foreign = next(
                ((p, f) for f, _, p in owners.values() if f is not None), reached[0]
            )
            self.unplaced = Unplaced(
                path=path, project=foreign.root, reason="ambiguous",
                sessions=labels, manifest=foreign.manifest,
            )
        else:
            path, foreign = reached[0]
            self.unplaced = Unplaced(
                path=path, project=foreign.root, reason="unowned",
                manifest=foreign.manifest,
            )
        return self

    def _foreign_project(
        self, path: Path, seen: dict[Path, _Foreign | None]
    ) -> _Foreign | None:
        """The OTHER invariant project ``path`` lies in, or ``None``.

        ``None`` for a path in no project, and for one whose project shares
        this context's state root — that registry is the one already being
        searched. Loaded from the repository's main checkout, so a linked
        worktree's copy of the manifest cannot move a relative ``paths.state``.
        Looked up read-only: the question writes nothing (ADR-011 D2). A path
        no project claims may lie in another project's store, which answers a
        store :class:`_Foreign`: such a call is placed nowhere (ADR-014 D5).
        """
        from ..core import git
        from ..core.stores import store_root_of

        try:
            found = Manifest.locate(path, required=False)
        except ManifestError as exc:
            start = exc.project_root
        else:
            start = found.root if found.located else None
        if start is None:
            # No project claims it; another project's store may (ADR-014 D5).
            store = store_root_of(path)
            if store is None:
                return None
            if store not in seen:
                seen[store] = _Foreign(store, None, None, store=True)
            return seen[store]
        main = git.main_checkout(start)
        project = main if main and Manifest.is_project_root(main) else start
        if project in seen:
            return seen[project]
        found: _Foreign | None
        try:
            manifest = Manifest.locate(project)
            if manifest.state_root == self.manifest.state_root:
                found = None
            else:
                found = _Foreign(
                    project, manifest,
                    SessionDomain(manifest, InertStore(manifest.state_root)),
                )
        except InvariantError as exc:
            found = _Foreign(project, None, None, str(exc))
        seen[project] = found
        return found

    def _worktree_named_in_prompt(self, prompt) -> Path | None:
        """The one live session worktree an agent prompt names, if exactly one.

        Deliberately conservative. Candidate paths are matched only against
        worktrees that are already registered and live — never against
        arbitrary text — and the answer is discarded unless every match lands
        on the SAME session. A brief that names two tracks, or none, resolves
        exactly as it did before: ambiguity must fall through to the ordinary
        order rather than pick a winner, because attributing a dispatch to the
        wrong session is worse than not attributing it at all.

        It searches THIS context's registry only. A brief naming another
        project's worktree was placed before this ran: :meth:`for_payload`
        re-roots the context into that project, whose registry then answers
        here as its own (ADR-011, BUG_040).
        """
        found: dict[str, Path] = {}
        for candidate in _prompt_paths(prompt):
            owner = self.sessions.by_worktree_containing(candidate)
            if owner is None:
                continue
            found[owner.id] = candidate
            if len(found) > 1:
                return None
        return next(iter(found.values()), None)

    def rule_context(self, payload=None, extra=None, *, apart: bool = False) -> RuleContext:
        """What a rule may read of this call. ``apart`` is of no session, and then nobody looks
        for one: what the checkout in hand says, whoever asks."""
        # Non-strict on purpose. Rules are evaluated on behalf of hooks, and an
        # unidentifiable session is something the rules already model: no
        # session means the session-scoped gates abstain. Raising here would
        # convert "I do not know who you are" into "you may not act".
        session = None if apart else self.session_for_payload(payload or {})
        pipeline = self.pipelines.current(session.id) if session else None
        ambiguous = (
            []
            if session or apart
            else [
                s.to_dict()
                for s in self.sessions.origin_candidates(
                    self.cwd, host_session_id=self.host_session_id
                )
            ]
        )
        return RuleContext(
            manifest=self.manifest,
            cwd=self.cwd,
            session=session.to_dict() if session else None,
            pipeline=pipeline.to_dict() if pipeline else None,
            earlier_pipelines=self.pipelines.history(session.id) if session else (),
            payload=payload or {},
            extra=extra or {},
            ambiguous=ambiguous,
            host_instruction_files=host_instruction_files(self.manifest),
            host_agent_plan=host_agent_plan(self.manifest),
            host_attribution_trailers=host_attribution_trailers(self.manifest),
            forbidden_models=host_forbidden_models(self.manifest),
            question_tool=host_question_tool(self.manifest, self.store, self.host_session_id),
            setting_facts=_setting_facts,
            mac_settings=_mac_settings_watched,
        )


def _setting_facts(manifest):
    """What ``config.changes_signed`` compares models and lists by (ADR-045 I17)."""
    from .setting_wiring import facts_of

    return facts_of(manifest)


def _mac_settings_watched():
    """What is looser in the user's own file than they allowed (ADR-045 I17)."""
    from .setting_wiring import mac_settings

    return mac_settings().watched(_today().isoformat())


# -- init / doctor / config -------------------------------------------


#: The config levels `--level` names (ADR-017 D4), lowest first.
CONFIG_LEVELS = ("user", "store", "store-repo", "repo")


def _add_scripted_flags(p) -> None:
    """The questionnaire's scripted flags, alike on `init` and `configure`
    (ADR-017 D8)."""
    p.add_argument(
        "--level",
        choices=CONFIG_LEVELS,
        help="the level the answers go to (default repo; store-repo in a store project)",
    )
    p.add_argument(
        "--set",
        action="append",
        default=[],
        metavar="ID=VALUE",
        help="answer one question (repeatable), checked as a typed answer is",
    )
    p.add_argument(
        "--answers", metavar="FILE", help="a YAML file of answers: level, answers"
    )
    p.add_argument(
        "--yes", action="store_true", help="take every unscripted question's default; ask nothing"
    )
    p.add_argument(
        "--questions",
        action="store_true",
        help="print the questions with their defaults and provenance; write nothing",
    )


def _configure_prompter(args):
    """Who answers `invariant configure` (ADR-017 D7): a terminal, or nobody.
    A seam, as ``_questionnaire_prompter`` is for `init`."""
    from . import prompts

    return prompts.TerminalPrompter() if prompts.interactive(args) else None


def cmd_configure(args) -> int:
    """Ask the questionnaire again on an initialised project (ADR-017 D7,
    D8): the `configure` plug-in runs it and writes the plan; this emits."""
    from .commands import configure

    payload, text = configure.configure_command(
        args, Path.cwd(), _configure_prompter(args), _configure_locks())
    return emit(args, payload, text)


def _configure_locks():
    """What `configure` needs to ask before it loosens a locked setting
    (ADR-045 I17). A seam: the suites of the questionnaire's other rules
    answer locked keys without anybody's word."""
    from . import setting_wiring as wiring
    from .setting_allowing import Locks, allow

    locks = Locks(wiring.facts_of, wiring.mac_settings().keep)
    return lambda draft, plan, prompter: allow(draft, plan, prompter, locks)


def _init_prompter(args):
    """Who answers `init`'s docs offers: a terminal, or nobody (ADR-016 ruling H).

    A seam, like ``_doctor_host_environments``: the suite replaces it to
    drive the interactive path with a scripted prompter, so no test fakes a
    terminal. ``None`` is a run that may not ask, and does what `init` did
    before the offers existed.
    """
    from . import prompts

    return prompts.TerminalPrompter() if prompts.interactive(args) else None


def _questionnaire_prompter(args):
    """Who answers the questionnaire's level and core questions (ADR-017 D3):
    a terminal, or nobody.

    The seam beside ``_init_prompter``, which answers the docs step. In real
    use the two answer alike, both by ``prompts.interactive``. The suite
    replaces each on its own, so ADR-016's docs-offer tests script the docs
    step alone, and a run whose questionnaire is not asked writes the body
    `init` always wrote.
    """
    from . import prompts

    return prompts.TerminalPrompter() if prompts.interactive(args) else None


def _host_install_prompter(args):
    """Who answers `init`'s `host:install` question (ADR-020 D9): a terminal,
    or nobody. The seam beside ``_init_prompter``; ``None`` installs nothing
    unless ``--host-install`` said yes."""
    from . import prompts

    return prompts.TerminalPrompter() if prompts.interactive(args) else None


def _program_install_prompter(args):
    """Who answers `init`'s question before it installs the launch host's
    program (ADR-042 D6, ruling 2): a terminal, or nobody. The seam beside
    ``_host_install_prompter``; ``None`` installs nothing."""
    from . import prompts

    return prompts.TerminalPrompter() if prompts.interactive(args) else None


def _init_launch_program(args, candidate):
    """`init`'s offer of the program its launch host needs, asked before any
    write (DEC_ADR_042_I7): ``(program, offer)``, both ``None`` where the
    launch host needs none or is one this build does not know (``doctor``
    and every launch say so). ``--yes`` takes the default, no."""
    from . import onboarding

    launch = _launch_setting(candidate)
    try:
        program = _launch_program(launch)
    except InvariantError:
        return None, None
    prompter = None if getattr(args, "yes", False) else _program_install_prompter(args)
    return program, onboarding.offer_program(program, launch, prompter)


#: The `host:install` question, asked last (ADR-020 D4, D9), and its answers.
HOST_INSTALL_QUESTION = "Install invariant's hooks and agents in this project?"
_HOST_INSTALL_NO = (
    "install nothing now; 'invariant hooks install' and 'invariant agents "
    "install' wire it later"
)
_HOST_INSTALL_YES = (
    "wire this project's own .claude/, where records.hooks and records.agents "
    "say (repo: committed; local: kept out of git)"
)


def _init_host_install(args) -> bool:
    """Whether `init` installs the hooks and agents: ``--host-install``, else
    the user's answer, default no in every mode. Nothing is installed without
    the user saying so, and never at user level (ADR-020 ruling 8)."""
    if getattr(args, "host_install", False):
        return True
    if getattr(args, "yes", False):
        # --yes takes every default, and this one is no (ADR-017 D8).
        return False
    asker = _host_install_prompter(args)
    if asker is None:
        return False
    answer = asker.choose(
        HOST_INSTALL_QUESTION,
        [("no", _HOST_INSTALL_NO), ("yes", _HOST_INSTALL_YES)],
        "no",
    )
    return answer == "yes"


def _not_installed_line() -> str:
    from ..hosts.claude_code import INSTALL_COMMANDS

    return (
        "hooks and agents not installed (you were asked, default no); to wire "
        "this project: " + " and ".join(INSTALL_COMMANDS)
    )


def _init_body(name: str, ecosystems: list[str], settings: Mapping[str, Any]) -> str:
    """The in-repo manifest `init` writes: the project block, then each
    top-level block of ``settings`` (ADR-017 D5), then init's own comment.

    A run that asks no questionnaire passes today's settings, the profile and
    any `paths.docs` the docs step chose (ADR-016 D4.1), so its text is the
    text `init` has always written."""
    import yaml

    from ..core.stores import INIT_COMMENT

    lines = [
        "version: 1",
        "",
        "project:",
        f"  name: {name}",
        f"  ecosystems: [{', '.join(ecosystems)}]",
        "",
    ]
    for top, value in settings.items():
        lines += yaml.safe_dump({top: value}, sort_keys=False).splitlines()
        lines.append("")
    return "\n".join(lines) + "\n" + INIT_COMMENT


def _merge_setting(settings: dict[str, Any], dotted: str, value: Any) -> None:
    *parents, leaf = dotted.split(".")
    node = settings
    for part in parents:
        node = node.setdefault(part, {})
    node[leaf] = value


def _init_settings(base: Mapping[str, Any], docs: _InitDocs) -> dict[str, Any]:
    """``base`` with the docs step's in-repo choices: `paths.docs` wherever it
    is not the load-time default (another repo path, or a new project's
    `invariant-docs/architecture`, ADR-020 D8), `docs.onboarding` for a mode
    that writes one."""
    import copy

    settings = copy.deepcopy(dict(base))
    if _docs_written(docs.choice):
        _merge_setting(settings, "paths.docs", docs.choice.docs)
    if docs.mode in ONBOARDING_WRITTEN:
        _merge_setting(settings, "docs.onboarding", docs.mode)
    return settings


#: The onboarding answers that write `docs.onboarding` (ADR-016 D4.3).
ONBOARDING_WRITTEN = ("incremental", "all_at_once")


def _docs_written(choice) -> bool:
    """Whether `init` writes ``choice``'s `paths.docs` into the in-repo
    manifest: a location other than the load-time default. The store home's
    goes into its block (:class:`_PlannedStore`)."""
    return choice.docs != DEFAULTS["paths"]["docs"]


def _init_docs_home(root: Path, new: bool) -> tuple[str, Path | None]:
    """``(paths.docs, srcdir)``: where `init` puts the docs, relative to the
    home that holds them, and the docs project's source directory as it
    resolves, which the adapters skip as never the project's content
    (ADR-020 D8).

    A new project's are the starter's, ``invariant-docs/architecture`` in
    ``invariant-docs/``. An existing project's are what its manifest resolves,
    so `init --force` rewrites the configuration in place (ADR-020 D2): a
    store project's `paths.docs` is read back relative to the store when its
    docs live there. Where that manifest does not load, the default
    `paths.docs` and the default rule.
    """
    from ..core import needs
    from ..domains.docs import STARTER_DOCS, STARTER_SRCDIR

    default = DEFAULTS["paths"]["docs"]
    if new:
        return STARTER_DOCS, root / STARTER_SRCDIR
    try:
        old = Manifest.locate(root)
    except InvariantError:
        return default, needs.resolve_srcdir(root, None, default)
    if old.store is None:
        docs = project_relative(old.get("paths.docs"), [old.root])
    else:
        docs = _spelled_under(_docs_root(old), old.path_for("docs"))
    return docs or default, needs.srcdir_of(old)


def _docs_root(manifest: Manifest) -> Path:
    """The root ``manifest``'s `paths.docs` is read against: the store's,
    under ``records.docs: store`` (ADR-014 D1), else the project's."""
    if manifest.store_root is not None and manifest.get("records.docs") == "store":
        return manifest.store_root
    return manifest.root


def _init_ecosystem_settings(
    root: Path, ecosystems: Sequence[str], docs_srcdir: Path | None = None
) -> tuple[dict[str, Any], list[str]]:
    """What each declared ecosystem's adapter has init write for this project
    (`Adapter.init_settings`), with its notes.

    A primary's commands are the flat `commands.*` keys and a further
    ecosystem's are under `commands.<ecosystem>` (ADR-013 D1), so each
    adapter names its commands bare and they are placed here. Each adapter
    is told the docs project's source directory (``docs_srcdir``), never its
    content.
    """
    from ..adapters import get_adapter

    settings: dict[str, Any] = {}
    notes: list[str] = []
    for index, eco in enumerate(dict.fromkeys(ecosystems)):
        found, said = get_adapter(eco, docs_srcdir=docs_srcdir).init_settings(root)
        notes.extend(said)
        for top, value in found.items():
            if top == "commands" and index:
                settings.setdefault("commands", {}).setdefault(eco, {}).update(value)
            else:
                settings.setdefault(top, {}).update(value)
    return settings, notes


def _under(settings: dict[str, Any], defaults: Mapping[str, Any]) -> dict[str, Any]:
    """``settings`` with every key of ``defaults`` it does not already set."""
    import copy

    merged = copy.deepcopy(dict(settings))
    for key, value in defaults.items():
        if isinstance(value, Mapping) and isinstance(merged.get(key), Mapping):
            merged[key] = _under(merged[key], value)
        elif key not in merged:
            merged[key] = copy.deepcopy(value)
    return merged


def _store_refusal(root: Path) -> str | None:
    """Why `init` cannot offer a store at ``root``, or ``None`` when it can."""
    from ..core import git

    try:
        _store_repo(root)
    except UsageError as exc:
        return str(exc)
    if git.toplevel(root) != root:
        return (
            f"{root} is not the top level of its git repository, and a store is "
            f"linked from there"
        )
    return None


def _repo_refusal(root: Path) -> str | None:
    """Why `init` cannot offer the repository home at ``root``, or ``None``
    (ADR-020 D4, D8): a content ``conf.py`` at the root that does not
    exclude ``invariant-docs/`` would read invariant's docs project as its
    own. The rule is ``store migrate --to repo``'s (``conf_readers``), read
    through the ``sphinx`` adapter's ``conf_excludes``."""
    from ..adapters.sphinx import conf_excludes
    from ..core.storemigrate import conf_readers
    from ..domains.docs import STARTER_SRCDIR

    reasons: list[str] = []
    conf_readers(root, STARTER_SRCDIR, conf_excludes, reasons)
    return reasons[0] if reasons else None


def _init_candidate(root: Path, manifest_path: Path, raw: Mapping[str, Any]) -> Manifest:
    """``raw`` resolved as the manifest `init` would write, over the tree as it
    stands, with the user level below."""
    from ..core.home import load_user_config

    user = load_user_config()
    return Manifest.from_raw(
        raw,
        root=root,
        path=manifest_path,
        below=[(user.label, user.defaults)] if user.defaults else [],
    )


def _init_resolved(root: Path, manifest_path: Path, body: str | None, written: bool,
                   docs: _InitDocs | None = None):
    """The configuration `init` reports on: the project as written, or for a
    dry run the configuration it would write over the tree as it stands,
    with the user level below: the in-repo manifest, or the store home's
    levels as planned. A refusal is returned, not raised: the project is
    initialised by the time a written run asks."""
    import yaml

    try:
        if written:
            return Manifest.locate(root)
        if docs is not None and docs.planned is not None:
            return docs.planned.manifest(root)
        return _init_candidate(root, manifest_path, yaml.safe_load(body or "") or {})
    except InvariantError as exc:
        return exc


def _init_assessment(resolved):
    """The docs assessment `init` reports (ADR-016 D4.2): ``(assessment,
    payload)``, the assessment ``None`` when it could not run.

    Reported, never raised: an assessment that cannot run is not a failed
    `init`.
    """
    from ..domains import docs

    if isinstance(resolved, InvariantError):
        return None, {"error": str(resolved)}
    try:
        assessment = docs.assess(resolved)
    except InvariantError as exc:
        return None, {"error": str(exc)}
    return assessment, assessment.to_dict()


def _init_configuration(resolved, home: _InitHome, written: bool) -> tuple[str, list | dict]:
    """What a non-interactive `init` adds after its report (ADR-017 D9):
    ``(text, payload)``, the home first (ADR-020 D4), then each core
    question's resolved value and provenance, the payload `{"error"}` when it
    could not be resolved. Reported, never raised, as the assessment is."""
    from ..core import questionnaire

    error = resolved if isinstance(resolved, InvariantError) else None
    if error is None:
        try:
            rows = questionnaire.core_report(questionnaire.catalogue(resolved), resolved)
        except InvariantError as exc:
            error = exc
        else:
            rows = [home.row(resolved), *rows]
            text = questionnaire.render_report(rows, home.route_lines(written))
            return text, [row.report_dict() for row in rows]
    return f"configuration not resolved: {error}", {"error": str(error)}


@dataclass
class _InitHome:
    """Where `init` puts the configuration (ADR-020 D1, D4)."""

    #: ``store`` or ``repo``.
    location: str
    #: How it was chosen: ``default``, ``--home``, ``--store``, ``answered``,
    #: or ``kept``, an existing project's own (ADR-020 D2).
    provenance: str
    #: Why the other home was not offered, or ``None`` when both were.
    reason: str | None = None
    #: For ``store``, the store planned (``core.stores.HomeStore``).
    store: Any = None

    def payload(self) -> dict[str, Any]:
        """The `home` field under ``--json`` (ADR-020 D4)."""
        return {
            "location": self.location,
            "store": None if self.store is None else str(self.store.root),
            "reason": self.reason,
        }

    def row(self, resolved: Manifest):
        """The configuration report's first row: the home, where the
        configuration lives as it resolves, and how it was chosen."""
        from ..core import questionnaire

        question = questionnaire.home_question(resolved)
        return replace(
            question, default=questionnaire.home_of(resolved), provenance=self.provenance
        )

    def route_lines(self, written: bool) -> list[str]:
        """The lines after the rows: the other route, or why it was not
        offered (ADR-020 D4). A written run names only the route that still
        works: init has made its home by then."""
        if self.location == "store":
            if self.reason is not None:
                return [f"the repository is not offered as the home: {self.reason}"]
            if written:
                return [
                    "to commit the configuration instead: invariant store migrate --to repo"
                ]
            return [
                "to commit the configuration instead: invariant init --home repo,",
                "or later: invariant store migrate --to repo",
            ]
        if self.reason is not None:
            return [f"a store is not offered as the home: {self.reason}"]
        if written:
            return [
                "to keep the configuration out of the repository instead: invariant "
                + "store migrate --to store"
            ]
        return [
            "to keep the configuration out of the repository instead: invariant init "
            + "--home store,",
            "or later: invariant store migrate --to store",
        ]


#: The `home:location` question (ADR-020 D4) and the store step's.
HOME_QUESTION = "Where does this project's invariant configuration live?"
STORE_QUESTION = (
    "store path (empty: {default}; a path holding a store links it, an empty "
    "or absent one gets a new store)"
)


def _init_existing_store(root: Path) -> Manifest | None:
    """The store project rooted at ``root``, or ``None``: one that does not
    load is no project init can rewrite, and is reported by the store's own
    refusal when init plans its home."""
    try:
        found = Manifest.locate(root, required=False)
    except InvariantError:
        return None
    if found.located and found.store is not None and found.root == root:
        return found
    return None


def _init_home(args, root: Path, new: bool, stored: Manifest | None, asker) -> _InitHome:
    """Where the configuration lives (ADR-020 D1, D4): asked first, the store
    the default in every mode.

    ``--home`` and ``--store`` answer it as ``--profile`` answers its
    question, checked like a typed answer: one naming a home not offered,
    or a store that cannot be the home, is a usage error before anything is
    written. An existing project keeps its home (D2): ``store migrate``
    moves it. A store is not offered outside a git repository or below its
    top level, and the repository is not offered where a root ``conf.py``
    would read ``invariant-docs/`` (D8); each is said, never a silent
    fallback.
    """
    from ..core import questionnaire
    from ..core.stores import HomeStore

    if args.store is not None and args.home == "repo":
        raise UsageError(
            "--store names the store the store home lives in, and --home repo "
            "keeps the configuration in the repository: give one of them"
        )
    given = args.home or ("store" if args.store is not None else None)
    flag = "--home" if args.home is not None else "--store"
    if stored is not None:
        reasons = {
            "repo": (
                f"this project's configuration is in the store {stored.store.root}; "
                f"'invariant store migrate --to repo' moves it (ADR-020 D2)"
            ),
            "store": None,
        }
    elif not new:
        reasons = {
            "store": (
                "this project's configuration is in the repository, "
                f"{MANIFEST_RELPATH}; 'invariant store migrate --to store' moves it "
                "(ADR-020 D2)"
            ),
            "repo": None,
        }
    else:
        store_reason = _store_refusal(root)
        reasons = {
            "store": store_reason,
            # Without a store, the repository is the only home there is.
            "repo": _repo_refusal(root) if store_reason is None else None,
        }
    offered = [home for home in questionnaire.HOMES if reasons[home] is None]
    if given is not None:
        if given not in offered:
            raise UsageError(f"{flag} {args.store if flag == '--store' else given}: "
                             f"the {given} home is not offered here: {reasons[given]}")
        location, provenance = given, flag
    elif asker is not None and len(offered) == len(questionnaire.HOMES):
        location = asker.choose(
            HOME_QUESTION,
            [(home, questionnaire.HOME_DESCRIPTIONS[home]) for home in questionnaire.HOMES],
            questionnaire.HOMES[0],
        )
        provenance = "answered"
    else:
        location = offered[0]
        provenance = "default" if new else "kept"
        other = next(home for home in questionnaire.HOMES if home != location)
        if asker is not None:
            asker.say(f"The configuration lives in the {location} home: {other} is not "
                      f"offered: {reasons[other]}")
    other = next(home for home in questionnaire.HOMES if home != location)
    home = _InitHome(location=location, provenance=provenance, reason=reasons[other])
    if location == "store":
        if stored is not None:
            link = stored.store
            if args.store is not None and Path(args.store).expanduser().resolve() != link.root:
                raise UsageError(
                    f"--store {args.store}: this project's store is {link.root}; "
                    f"'invariant store migrate' moves a project, init does not"
                )
            home.store = HomeStore(root=link.root, identity=link.identity, link=True)
        else:
            home.store = _init_store_plan(root, args.store, flag, asker)
    return home


def _init_store_plan(root: Path, given: str | None, flag: str, asker):
    """The store the store home is placed in: ``--store``'s, the answer to
    the store step's question, or the default (ADR-020 D4, ADR-014 D2).
    Nothing is written; a refused flag is a usage error, a refused answer
    asked again."""
    from ..core.stores import plan_home_store

    try:
        default = plan_home_store(root, given)
    except InvariantError as exc:
        spelled = f"{flag} {given}: " if given is not None else ""
        raise UsageError(f"{spelled}the store home cannot be placed: {exc}") from exc
    if given is not None or asker is None:
        return default
    while True:
        answer = asker.ask(STORE_QUESTION.format(default=default.root), "").strip()
        if not answer:
            return default
        try:
            return plan_home_store(root, answer)
        except InvariantError as exc:
            asker.say(f"refused: {exc}")


@dataclass
class _PlannedStore:
    """The store home as `init` will leave it (ADR-020 D1), before anything
    is written: the store's own level and this repository's block. Every
    question, the starter's plan and a dry run read the configuration it
    resolves to; the writes then make it so."""

    #: The store planned (``core.stores.HomeStore``).
    home: Any
    #: What `init` writes at the store's own level when it creates the
    #: store: the project, and the profile where nothing was asked.
    project: dict[str, Any]
    #: The store's own level as it will read.
    top: dict[str, Any]
    #: This repository's block as `init` writes it.
    block: dict[str, Any]
    #: The block the store already holds for this repository, when linked.
    existing: dict[str, Any] = field(default_factory=dict)
    #: Settings answered at the store's own level.
    store_level: dict[str, Any] = field(default_factory=dict)

    def manifest(self, root: Path, block: Mapping[str, Any] | None = None) -> Manifest:
        """The configuration the store home resolves to, as
        ``Manifest.locate`` will read it once written."""
        from ..core.home import load_user_config
        from ..core.stores import POINTER, STORE_MANIFEST, StoreLink

        user = load_user_config()
        link = StoreLink(
            self.home.root, self.home.root.name, self.home.identity, self.home.key, "user"
        )
        below = [(user.label, user.defaults)] if user.defaults else []
        below += [
            (link.label, _over(self.top, self.store_level)),
            (link.repo_label, _over(_over(self.existing, self.block), block or {})),
        ]
        return Manifest.from_raw(
            {}, root=root, path=self.home.root / STORE_MANIFEST, below=below,
            store=link, label=f"repo:{POINTER}",
        )

    def lines(self) -> list[str]:
        """What a dry run says it would do in the store."""
        from ..core.stores import STORE_MANIFEST
        from ..domains.docs import setting_lines

        lines = [self.home.describe()]
        if self.home.note:
            lines.append(self.home.note)
        lines.append(
            f"store {self.home.root.name}: install its privacy hooks through its local "
            f"core.hooksPath (ADR-014 D8)"
        )
        if self.store_level:
            lines.append(
                f"write {', '.join(setting_lines(self.store_level))} to the store's own "
                f"level, {self.home.root / STORE_MANIFEST}"
            )
        lines.append(
            f"write {', '.join(setting_lines(self.block))} to "
            f"{self.home.root / STORE_MANIFEST} (uncommitted: review and commit it in "
            f"the store)"
        )
        return lines


def _plan_store(home: _InitHome, project: dict[str, Any], docs: str, new: bool) -> _PlannedStore:
    """The store home's levels before the answers (ADR-020 D1): a store init
    creates gets ``project`` at its own level; a linked one keeps its own,
    and its block for this repository is read under what init adds. A new
    project's block sets every record's location and `paths.docs`; an
    existing store project's keeps its records (D2)."""
    from ..core.storemigrate import STORE_HOME_RECORDS
    from ..core.stores import read_store_manifest, repo_name

    store = home.store
    block: dict[str, Any] = {"paths": {"docs": docs}}
    if new:
        block = {"records": dict(STORE_HOME_RECORDS), **block}
    if store.link:
        top, repos = read_store_manifest(store.root)
        return _PlannedStore(
            home=store, project={}, top=top, block=block,
            existing=dict(repos.get(store.key) or {}),
        )
    top = _over({"version": 1, "project": {"name": repo_name(store.identity, store.root)}},
                project)
    return _PlannedStore(home=store, project=project, top=top, block=block)


@dataclass
class _InitDocs:
    """What `init`'s docs step decided (ADR-016 D4, re-housed by ADR-017 D3)."""

    #: Where the docs live: a ``cli.onboarding.DocsChoice``, relative to the
    #: home that holds them (ADR-020 D4).
    choice: Any
    #: The store written, a ``cli.onboarding.StorePlacement``, once it is.
    store: Any = None
    #: How the gaps are closed; ``None`` when the offer was not made.
    mode: str | None = None
    #: A new project, with no manifest yet: its docs project is
    #: ``invariant-docs/``, and a content folder is refused for it (ADR-020 D8).
    new: bool = True
    #: The store home as planned, or ``None`` for the repository home.
    planned: _PlannedStore | None = None
    #: The root ``choice`` is relative to: the repository, or the store.
    root: Path | None = None


def _init_docs_step(prompter, docs: _InitDocs, candidate, *, location: bool = True,
                    onboarding_offer: bool = True) -> None:
    """ADR-016 D4.1 to D4.3 as the questionnaire's docs step, in their order
    and with their meaning: where the docs live, the assessment of that
    location, and how its gaps are closed.

    The location is offered within the home (ADR-020 D4): the repository, or
    the store, where an existing directory there is reused or another path
    named. The assessment reads the candidate configuration (``candidate``,
    given the location chosen), as `init --dry-run` does (ADR-017 D3), and
    the key the offer chooses is written with the rest.
    """
    from . import onboarding

    if location and (docs.root / docs.choice.docs).exists():
        docs.choice = onboarding.offer_location(
            prompter,
            docs.root,
            docs.choice.docs,
            within="the store" if docs.planned is not None else "the repository",
            new_project=docs.new,
        )
    if not onboarding_offer:
        return
    assessment, _report = _init_assessment(candidate(docs.choice))
    if assessment is not None and assessment.to_write():
        docs.mode = onboarding.offer_onboarding(prompter, assessment)


def _init_base(root: Path, manifest_path: Path, name: str, ecosystems: list[str],
               docs: _InitDocs):
    """``(base, catalogue)``: the configuration init's questions are asked
    over, the project alone or the store home as planned, and the
    catalogue."""
    from ..core import questionnaire

    try:
        if docs.planned is not None:
            base = docs.planned.manifest(root)
        else:
            base = _init_candidate(
                root,
                manifest_path,
                {"version": 1, "project": {"name": name, "ecosystems": ecosystems}},
            )
        catalogue = questionnaire.catalogue(base)
    except InvariantError as exc:
        raise UsageError(f"the questionnaire cannot be asked: {exc}") from exc
    return base, catalogue


#: The records `init`'s records section leaves to the docs step (ADR-017
#: D3, DEC_ADR_017_I4): the home and the docs step placed the docs project,
#: and the starter writes the backlog and the ruleset inside it.
INIT_DOCS_RECORDS = ("records.docs", "records.backlog", "records.guidelines")
INIT_DOCS_RECORDS_REASON = (
    "follows the docs project, which init places in the home with the docs "
    "step; 'invariant configure records' asks it once the project is initialised"
)


def _init_store_answer(args):
    """``store:location`` given to `init` (ADR-017 D3, D8), which answers the
    home's store step exactly as ``--store`` does; one naming another store
    than ``--store`` is refused: one store per project. Sets ``args.store``."""
    from ..core import questionnaire

    try:
        _level, answers = (
            questionnaire.read_answers(Path(args.answers)) if args.answers else (None, {})
        )
        given = questionnaire.step_answer(
            questionnaire.STORE_LOCATION, args.set, answers, f"--answers {args.answers}"
        )
    except ManifestError as exc:
        raise UsageError(str(exc)) from exc
    if given is None:
        return
    value = str(given.value)
    if args.store is not None and (
        Path(args.store).expanduser().resolve() != Path(value).expanduser().resolve()
    ):
        raise UsageError(
            f"--store {args.store} and {given.flag} {value} name two stores: one "
            f"store per project (ADR-017 D3); give one of them"
        )
    args.store = value


def _init_level(asker, args, base: Manifest, level: str | None, docs: _InitDocs,
                asking: bool) -> str:
    """The level init's answers go to (ADR-017 D3.1, D4): ``--level`` or the
    answers file's, checked against the levels offered, else asked, else
    the default. The store home offers no `repo`: its pointer init does not
    write (ADR-020 D4)."""
    from ..core import questionnaire
    from .commands import configure

    exclude = ("repo",) if docs.planned is not None else ()
    if level is not None:
        offered = [t for t in questionnaire.targets(base) if t not in exclude]
        if level not in offered:
            raise UsageError(
                f"--level {level}: the level {level!r} is not offered here; init "
                f"offers {', '.join(offered)}"
            )
        return level
    if not asking:
        return questionnaire.default_target(base)
    return configure.ask_level(asker, base, exclude=exclude)


def _init_ask(asker, prompter, args, root: Path, manifest_path: Path, name: str,
              ecosystems: list[str], docs: _InitDocs, *, asking: bool = True):
    """ADR-017 D3.1 and D3.2 after ADR-020 D4's home: the level, then the
    core sections in catalogue order, the docs step at its place among them.
    Returns ``(base, asked)``: the configuration the answers were asked
    over, and the answers.

    Under the store home the answers are asked over the store as planned,
    and the level question offers ``user``, ``store`` and ``store-repo``,
    the block the default: the repository's level is a pointer init does
    not write. A flag given is an answer, checked as a typed one and not
    asked: `--profile` (ADR-017 D5) and `--ecosystem`. A refused flag is a
    usage error, before anything is written.
    """
    from ..core import questionnaire
    from .commands import configure

    base, catalogue = _init_base(root, manifest_path, name, ecosystems, docs)
    level, scripted = configure.scripted_flags(args, catalogue, base)
    level = _init_level(asker, args, base, level, docs, asking)
    asked = configure.Asked(level=level, draft=questionnaire.Draft(base))
    given: dict[str, questionnaire.Scripted] = {}
    if args.ecosystem:
        given["project.ecosystems"] = questionnaire.Scripted([args.ecosystem], "--ecosystem")
    if args.profile is not None:
        given["enforcement.profile"] = questionnaire.Scripted(args.profile, "--profile")
    given.update(scripted)
    for key in INIT_DOCS_RECORDS:
        if key in given:
            raise UsageError(f"{given[key].flag}: {key} {INIT_DOCS_RECORDS_REASON}")

    def candidate(choice):
        draft = asked.draft
        if docs.planned is not None:
            draft = draft.placed("paths.docs", choice.docs, "store-repo")
        elif _docs_written(choice):
            draft = draft.placed("paths.docs", choice.docs, "repo")
        try:
            return draft.manifest()
        except InvariantError as exc:
            return exc

    def docs_step(_asked) -> None:
        _init_scripted_docs(asked, given, docs)
        if prompter is not None:
            _init_docs_step(
                prompter,
                docs,
                candidate,
                location="paths.docs" not in given,
                onboarding_offer="docs.onboarding" not in given,
            )

    store_root = docs.planned.home.root if docs.planned is not None else None
    steps = {
        # The home was asked first, before the level (ADR-020 D4), and its
        # store is the one placement the records' store step names (ADR-017 D3).
        "home": lambda _asked: None,
        "docs": docs_step,
        "store": lambda a: configure.store_step(asker, a, store_root),
    }
    try:
        configure.ask_sections(
            asker,
            catalogue,
            asked,
            catalogue.core,
            given=given,
            prefill={"project.ecosystems": (ecosystems, "detected")},
            steps=steps,
            asking=asking,
        )
        advanced = asking and configure.ask_advanced(
            asker,
            catalogue,
            asked,
            given=given,
            steps=steps,
            asking=asking,
            skip=dict.fromkeys(INIT_DOCS_RECORDS, INIT_DOCS_RECORDS_REASON),
        )
        # The docs answers are init's own (`docs`), never left to the rest.
        configure.apply_rest(asker, catalogue, asked, given)
    except questionnaire.Refused as exc:
        raise UsageError(str(exc)) from exc
    if advanced:
        # Where each answer goes (ADR-017 D3.3); the project block is init's own.
        exclude = ("repo",) if docs.planned is not None else ()
        configure.review(
            asker,
            asked,
            [t for t in questionnaire.targets(base) if t not in exclude],
            listed=lambda answer: not answer.key.startswith("project."),
        )
    return base, asked


def _init_questions(args, root: Path, manifest_path: Path, name: str,
                    ecosystems: list[str], docs: _InitDocs) -> int:
    """`init --questions` (ADR-017 D8): the questions init would ask, over
    the configuration it would write, the ecosystems pre-filled from
    detection (D10). Writes nothing."""
    from ..core import questionnaire
    from .commands import configure

    base, catalogue = _init_base(root, manifest_path, name, ecosystems, docs)
    level, _given = configure.scripted_flags(args, catalogue, base)
    level = _init_level(None, args, base, level, docs, asking=False)
    document = questionnaire.questions_document(
        catalogue, base, level, prefill={"project.ecosystems": (ecosystems, "detected")}
    )
    if docs.planned is not None:
        document["level"]["choices"].remove("repo")
    return emit(args, document, questionnaire.render_questions(document))


def _init_scripted_docs(asked, given, docs: _InitDocs) -> None:
    """A scripted `docs:location` or `docs:onboarding` at init (ADR-017 D8):
    checked as a typed answer is, and held on ``docs``, which init writes
    (ADR-016 D4). `reuse` keeps the location init chose; a new project's
    docs project may not go in a content folder (ADR-020 D8)."""
    from ..core import questionnaire
    from ..core.manifest import project_relative
    from ..domains.docs import refused_srcdir
    from . import onboarding

    level = "store-repo" if docs.planned is not None else "repo"
    location, mode = questionnaire.resolve_entry(
        asked.draft.manifest(), asked.level, "docs",
        questionnaire.Entry(id="docs", kind="step", prompt="docs"),
    )
    if "paths.docs" in given:
        scripted = given["paths.docs"]
        value = scripted.value
        if value != questionnaire.REUSE:
            reason = questionnaire.check(location, value, asked.draft, level)
            spelled = project_relative(value) if isinstance(value, str) else None
            folder = refused_srcdir(spelled) if reason is None and docs.new and spelled else None
            if folder is not None:
                reason = (
                    f"it would put invariant's docs project in {folder}/, a content "
                    f"folder (ADR-020 D8)"
                )
            if reason is not None:
                raise questionnaire.Refused(f"{scripted.flag} {value}: {reason}")
            if spelled != docs.choice.docs:
                docs.choice = onboarding.DocsChoice("path", spelled)
        asked.applied.add("paths.docs")
    if "docs.onboarding" in given:
        scripted = given["docs.onboarding"]
        reason = questionnaire.check(mode, scripted.value, asked.draft, level)
        if reason is not None:
            raise questionnaire.Refused(f"{scripted.flag} {scripted.value}: {reason}")
        docs.mode = scripted.value if scripted.value in ONBOARDING_WRITTEN else None
        asked.applied.add("docs.onboarding")


def _init_plan(asker, base: Manifest, asked, docs: _InitDocs):
    """ADR-017 D4, D5: the writes the answers make, over the configuration as
    it now stands. The project block is init's own and is not planned. Under
    the store home, the project's repo level is the pointer, which init does
    not write: an answer aimed at it goes to this repository's block in the
    store, saying so (D4)."""
    from ..core import questionnaire
    from .commands import configure

    answers = [a for a in asked.answers if not a.key.startswith("project.")]
    if docs.planned is not None:
        moved = []
        for answer in answers:
            if answer.level == "repo":
                level, note = questionnaire.route(answer.key, "repo", store_project=True)
                if note is not None:
                    asked.notes.append(note)
                    asker.say(note)
                answer = replace(answer, level=level)
            moved.append(answer)
        answers = moved
    plan = questionnaire.plan(base, answers)
    return plan, configure.say_notes(asker, plan.notes)


def cmd_init(args) -> int:
    from ..adapters import detect
    from ..hosts.claude_code import ClaudeCodeHost
    from . import onboarding
    from .commands import configure

    root = Path(args.root or Path.cwd()).resolve()
    manifest_path = root / ".claude" / "invariant.yaml"

    if manifest_path.exists() and not args.force:
        raise UsageError(
            f"{manifest_path.relative_to(root)} already exists; 'invariant configure' "
            f"changes its settings, --force rewrites it from scratch, or edit it directly"
        )
    _init_store_answer(args)
    stored = None if manifest_path.exists() else _init_existing_store(root)
    if stored is not None and not args.force:
        raise UsageError(
            f"this repository's configuration is already in the store "
            f"{stored.store.root} ({stored.store.repo_label}); pass --force to "
            f"write init's settings into its block again, or edit it there"
        )
    new = not manifest_path.exists() and stored is None
    kept = {} if new or stored is not None else _kept_on_force(root)
    docs_location, docs_srcdir = _init_docs_home(root, new)

    ecosystems = [args.ecosystem] if args.ecosystem else detect(root, docs_srcdir=docs_srcdir)
    name = args.name or root.name
    profile = args.profile or DEFAULTS["enforcement"]["profile"]

    # The home first (ADR-020 D4): the store by default in every mode, the
    # repository with --home repo or where no store can be had. Nothing is
    # written yet: the store is planned, and created or linked first among
    # the writes.
    prompter = _init_prompter(args)
    asker = _questionnaire_prompter(args)
    # A run with a terminal may ask, and may create the docs environment
    # (ADR-018 D4); `--yes` asks nothing, and a scripted run without a
    # terminal takes the unscripted defaults (ADR-017 D8).
    interactive_run = prompter is not None or asker is not None
    asking = asker is not None and not args.yes
    if args.yes:
        prompter = None
    if not asking:
        asker = configure.Defaults() if args.set or args.answers or args.yes else None
    home = _init_home(args, root, new, stored, asker if asking else None)
    # Where nothing is asked, the profile is written at the home's own level,
    # as the in-repo manifest always carried it.
    unasked = {"enforcement": {"profile": profile}} if asker is None else {}
    planned = None
    if home.location == "store":
        project = {"project": {"name": name, "ecosystems": ecosystems}, **unasked}
        try:
            planned = _plan_store(home, project, docs_location, new)
        except InvariantError as exc:
            raise UsageError(f"the store home cannot be placed: {exc}") from exc

    # The questions (ADR-017 D3). Only an interactive run is asked anything:
    # the level and the core sections, then the docs step (ADR-016 D4), which
    # offers a location only where `paths.docs` exists in the home; an absent
    # directory gets the starter as it always has, and the existing one is
    # never written. Nothing but the home's store is written until the last
    # answer. A new project's docs location is `invariant-docs/architecture`
    # (ADR-020 D8); `--force` over an existing project keeps its own.
    docs = _InitDocs(
        onboarding.DocsChoice("reuse", docs_location),
        new=new,
        planned=planned,
        root=planned.home.root if planned is not None and _docs_in_store(planned, stored)
        else root,
    )
    if args.questions:
        return _init_questions(args, root, manifest_path, name, ecosystems, docs)
    asked = None
    if asker is not None:
        base, asked = _init_ask(
            asker, prompter, args, root, manifest_path, name, ecosystems, docs,
            asking=asking,
        )
        ecosystems = list(asked.value("project.ecosystems", ecosystems))
    elif prompter is not None:

        def candidate(choice):
            if planned is not None:
                try:
                    return planned.manifest(root, {"paths": {"docs": choice.docs}})
                except InvariantError as exc:
                    return exc
            body = _init_body(
                name, ecosystems, _init_settings({"enforcement": {"profile": profile}}, docs)
            )
            return _init_resolved(root, manifest_path, body, written=False)

        _init_docs_step(prompter, docs, candidate)

    # Only answers that differ from what the levels below resolve are
    # written (ADR-017 D5); a run that asked nothing writes today's body.
    plan, notes = (None, [])
    if asked is not None:
        plan, notes = _init_plan(asker, base, asked, docs)
    # What the adapters need written that their static defaults cannot know
    # (the sphinx source directory), never over an answer given above.
    eco_settings, eco_notes = _init_ecosystem_settings(root, ecosystems, docs_srcdir)
    body = None
    if planned is None:
        repo_settings = (
            {"enforcement": {"profile": profile}} if plan is None else plan.at("repo").sets
        )
        repo_settings = _under(repo_settings, eco_settings)
        settings = _init_settings(repo_settings, docs)
        body = _init_body(name, ecosystems, settings)
    else:
        if planned.project:
            planned.project["project"]["ecosystems"] = ecosystems
            planned.top = _over(planned.top, planned.project)
        block = _over(planned.block, {"paths": {"docs": docs.choice.docs}})
        if plan is not None:
            block = _over(block, plan.at("store-repo").sets)
            planned.store_level = plan.at("store").sets
        if docs.mode in ONBOARDING_WRITTEN:
            block = _over(block, {"docs": {"onboarding": docs.mode}})
        planned.block = _under(block, eco_settings)

    docs_dir = docs.root / docs.choice.docs
    # The docs starter (ADR-018 D11), ONLY where the docs directory is absent.
    # A fresh project otherwise starts out failing its own docs-first gate with
    # nothing to read. A directory that exists, even empty, is the project's,
    # and `--force` does not change that: it rewrites the manifest, not the
    # docs. The starter makes the project enforced on it (D10).
    starter, starter_note = (
        _init_starter(root, manifest_path, body, name, docs)
        if not docs_dir.exists()
        else (None, None)
    )
    if planned is None and (starter is not None or kept):
        settings = _over(settings, starter.settings if starter is not None else kept)
        body = _init_body(name, ecosystems, settings)
    if planned is not None and starter is not None:
        # The starter's ruleset is in the store with the docs project, so the
        # guidelines records are the store's too (ADR-014 D9, increment 4c-2).
        records = {"backlog": "store"}
        if starter.ruleset is not None:
            records["guidelines"] = "store"
        planned.block = _over(planned.block, _over(starter.settings, {"records": records}))
    if docs_dir.exists():
        # Read over the configuration as it will be written, what `--force`
        # keeps included, so neither an enforced project nor an adopted one
        # is told to adopt the docs project it already has (BUG_128, BUG_147).
        starter_note = _init_adoption_note(root, manifest_path, body, docs)
    install = _init_host_install(args)
    candidate = _init_resolved(root, manifest_path, body, written=False, docs=docs)
    program, launch_offer = _init_launch_program(args, candidate)
    host = ClaudeCodeHost(
        root,
        manifest=candidate if planned is not None and isinstance(candidate, Manifest) else None,
    )
    actions = (
        planned.lines() if planned is not None else [f"write {manifest_path.relative_to(root)}"]
    )
    if install:
        actions.extend(host.plan_install())
    else:
        actions.append(_not_installed_line())
    if planned is None:
        actions.append("add the state root to .gitignore")
    actions.append(_INIT_BLOCK_PLANNED)
    actions.append("register this project in the oracle index")
    venv = None
    if starter is not None:
        actions.extend(
            f"write {_spelled_under(root, path)} (the docs project's starter)"
            for path in starter.paths()
        )
        venv = {
            "created": False,
            "srcdir": _spelled_under(root, starter.srcdir),
            "command": "invariant docs venv",
        }
        if args.dry_run or not interactive_run:
            actions.append(_venv_deferred(root, starter))
    notes_after = [starter_note] if starter_note else []
    if starter is not None and starter.note:
        notes_after.append(starter.note)
    launch_payload = launch_offer.payload() if launch_offer is not None else None

    if args.dry_run:
        assessment, report = _init_assessment(candidate)
        payload = {
            "actions": actions,
            "docs_assessment": report,
            "notes": eco_notes + notes_after,
            "docs_venv": venv,
            "host_install": _host_install_payload(install),
            "launch_program": launch_payload,
            "home": home.payload(),
        }
        if launch_offer is not None and launch_offer.line:
            notes_after.append(launch_offer.line)
        text = (
            "would:\n"
            + "\n".join(f"  - {a}" for a in actions)
            + "\n\n"
            + _assessment_text(assessment, report)
            + "".join(f"\n\n{note}" for note in eco_notes + notes_after)
        )
        if plan is not None:
            payload["writes"] = [
                {"level": w.level, "sets": w.sets, "removes": list(w.removes)}
                for w in plan.writes
            ]
            if plan.writes:
                text += "\n\nwould write, by level:\n" + "\n".join(
                    f"  - {line}" for line in configure.plan_lines(plan)
                )
        if prompter is None:
            listed, payload["configuration"] = _init_configuration(candidate, home, False)
            text += f"\n\n{listed}"
        return emit(args, payload, text)

    # The writes, all after the last answer (ADR-017 D5): the store's, then
    # the user level's, then the repository's.
    by_hand_settings: list[dict[str, str]] = []
    if planned is not None:
        planned_lines = len(planned.lines())
        store = onboarding.place_store(
            root, planned.home, planned.project, planned.block, planned.store_level
        )
        docs.store = store
        # The store's privacy screen, as `store init` and `store link` give
        # it (ADR-014 D8): a store made the default must not drop it.
        actions[:planned_lines] = [*store.lines, *_ensure_store_hooks(store.root)]
    else:
        store = None
    if plan is not None:
        user = plan.at("user")
        if user.sets or user.removes:
            applied = configure.write_user(user)
            if applied.action is not None:
                actions.append(applied.action)
            if applied.by_hand is not None:
                by_hand_settings.append(applied.by_hand)
        if store is not None and plan.at("store-repo").removes:
            actions.append(store.write({}, plan.at("store-repo").removes))
    if store is None and docs.mode in ONBOARDING_WRITTEN:
        actions.append(f"write docs.onboarding: {docs.mode} to {MANIFEST_RELPATH}")

    if store is None:
        manifest_path.parent.mkdir(parents=True, exist_ok=True)
        manifest_path.write_text(body, encoding="utf-8")

        gitignore = root / ".gitignore"
        marker = ".claude/invariant/state/"
        existing = gitignore.read_text(encoding="utf-8") if gitignore.is_file() else ""
        if marker not in existing:
            with gitignore.open("a", encoding="utf-8") as handle:
                handle.write(
                    f"\n# invariant runtime state: machine-local and session-scoped\n{marker}\n"
                )

    if starter is not None:
        from ..domains import docs as docs_domain

        docs_domain.write_starter(starter)
        # The environment needs the network, so only a run that may ask
        # creates it (ADR-018 D4); a failure is reported, never a failed init.
        if interactive_run:
            try:
                docs_domain.sync_venv(starter.srcdir)
            except InvariantError as exc:
                venv["error"] = str(exc)
                actions.append(
                    f"the docs environment was not created: {exc}\n"
                    f"    run 'invariant docs venv' once that is fixed"
                )
            else:
                venv["created"] = True
                actions.append(
                    f"created the docs environment {_spelled_under(root, starter.srcdir)}"
                    f"/.venv from its requirements.txt"
                )

    resolved = _init_resolved(root, manifest_path, body, written=True)
    if store is None:
        JsonStore(root / ".claude" / "invariant" / "state").ensure_root()
    elif isinstance(resolved, Manifest):
        # The store home writes nothing into the working tree: its runtime
        # state is in the git common directory (ADR-020 D1).
        JsonStore(resolved.state_root).ensure_root()
    if install:
        _init_install(root, resolved)
    # The launch host's program, after every other write (DEC_ADR_042_I7).
    launch_offer = onboarding.install_offered(program, launch_offer)
    if launch_offer is not None:
        launch_payload = launch_offer.payload()
        if launch_offer.installed:
            actions.append(launch_offer.line)
        elif launch_offer.line:
            notes_after.append(launch_offer.line)
    actions.remove(_INIT_BLOCK_PLANNED)
    block = _init_guidelines_block(root, resolved)
    block_lines, block_note = _init_block_lines(block)
    actions.extend(block_lines)
    registration = _register_after_init(root)
    note = (
        f"\n\nNot registered in the oracle index: {registration['error']}\n"
        f"  The project is initialised; 'invariant oracle projects add' retries."
        if "error" in registration
        else ""
    )

    assessment, report = _init_assessment(resolved)
    if docs.mode is not None:
        after = _init_onboarding(docs.mode, root, assessment, report)
    else:
        after = [_assessment_text(assessment, report)]
    if notes:
        after.append("\n".join(notes))
    if eco_notes:
        after.append("\n".join(eco_notes))
    after.extend(notes_after)
    if block_note:
        after.append(block_note)
    # A file holding comments is never rewritten (it would lose them): what
    # init would have written is printed to add by hand, and init carries on.
    by_hand = store.by_hand() if store is not None else None
    if by_hand is not None:
        after.append("\n".join(onboarding.by_hand_lines(by_hand)))
        by_hand_settings.append(by_hand)
    for held in by_hand_settings:
        if held is not by_hand:
            after.append("\n".join(configure.by_hand_lines(held)))
    payload = {
        "actions": actions,
        "ecosystems": ecosystems,
        "oracle": registration,
        "docs_assessment": report,
        "store_settings_by_hand": by_hand,
        "settings_by_hand": by_hand_settings,
        "docs_venv": venv,
        "host_install": _host_install_payload(install),
        "launch_program": launch_payload,
        "home": home.payload(),
        "guidelines_block": block,
    }
    # Each core question's resolved value and where it came from (ADR-017
    # D9), the home first, after everything else. Only where nothing was
    # asked.
    if not interactive_run:
        listed, payload["configuration"] = _init_configuration(resolved, home, True)
        after.append(listed)
    return emit(
        args,
        payload,
        "initialised:\n"
        + "\n".join(f"  - {a}" for a in actions)
        + (
            "\n\nCommit these before starting a session. A session works in a "
            "linked\nworktree, and a worktree checks out a commit — an uncommitted "
            "manifest\nis invisible from inside one."
            if store is None
            else _store_home_closing(store.root, block)
        )
        + note
        + "".join(f"\n\n{text}" for text in after if text),
    )


#: The dry run's line for the block `init` inserts (ADR-040 D3): which file
#: is the configuration's to say once it is written.
_INIT_BLOCK_PLANNED = (
    "insert the guidelines/index block into the host's instruction file, where a "
    "ruleset is configured"
)
_INIT_BLOCK_FIX = "invariant guidelines render --insert guidelines/index"


def _init_guidelines_block(root: Path, resolved) -> list[dict] | dict | None:
    """The ``guidelines/index`` block inserted into each instruction file
    (ADR-040 D3): one ``{path, status, written}`` per file, ``None`` with no
    ruleset or a configuration that does not load, or ``{refused, fix}``. A
    refusal is never a failed ``init``."""
    if not isinstance(resolved, Manifest):
        return None
    context = RuleContext(manifest=resolved, cwd=root,
                          host_instruction_files=host_instruction_files(resolved))
    try:
        blocks = _guidelines_domain_over(context).insert_index()
    except InvariantError as exc:
        return {"refused": getattr(exc, "reason", str(exc)), "fix": _INIT_BLOCK_FIX}
    if blocks is None:
        return None
    return [{"path": b.relpath, "status": b.status, "written": b.written} for b in blocks]


def _init_block_lines(block) -> tuple[list[str], str | None]:
    """``(actions, note)`` for what :func:`_init_guidelines_block` did."""
    if isinstance(block, dict):
        return [], (f"The guidelines/index block was not inserted: {block['refused']}\n"
                    f"  Once that is fixed: {block['fix']}")
    verbs = {"new": "insert the guidelines/index block into",
             "current": "render the guidelines/index block in",
             "stale": "render the guidelines/index block in"}
    lines = [f"{verbs[b['status']]} {b['path']}" for b in block or () if b["written"]]
    skipped = [b["path"] for b in block or () if b["status"] == "edited"]
    note = (f"Skipped the hand-edited guidelines/index block in {', '.join(skipped)}; "
            f"'invariant guidelines render --overwrite-local' replaces it."
            if skipped else None)
    return lines, note


def _store_home_closing(store_root: Path, block) -> str:
    """What `init` says last in a store home: nothing of invariant's is in the
    repository but the guidelines block it inserted (ADR-040 D3)."""
    files = [b["path"] for b in block if b["written"]] if isinstance(block, list) else []
    head = (f"Nothing of invariant's is in the repository but the guidelines/index "
            f"block in {', '.join(files)}; commit it there." if files
            else "Nothing of invariant's is in the repository.")
    return (f"\n\n{head} Review and commit the store's\nfiles in the store, "
            f"{store_root}: the configuration lives there, not in\nthe repository.")


def _docs_in_store(planned: _PlannedStore, stored: Manifest | None) -> bool:
    """Whether the store home's docs live in the store: always for a new
    project (ADR-020 D1), and as its ``records.docs`` says for an existing
    store project (D2)."""
    return stored is None or stored.get("records.docs") == "store"


def _host_install_payload(installed: bool) -> dict:
    from ..hosts.claude_code import INSTALL_COMMANDS

    return {"installed": installed, "commands": [] if installed else list(INSTALL_COMMANDS)}


def _init_install(root: Path, resolved) -> None:
    """The hooks and agents, once the user said yes, wired where the project
    as written says (`records.hooks` and `records.agents`), so a `local`
    project's wiring is kept out of git with its receipt (ADR-014 D11).

    ``resolved`` is the project as written, or the refusal that stopped it
    resolving; then the committed wiring of every shipped agent is
    installed, as `init` always did, since the project is initialised by
    the time it asks and the refusal is reported with the rest."""
    from ..hosts.claude_code import ClaudeCodeHost

    if isinstance(resolved, InvariantError):
        ClaudeCodeHost(root).install()
        return
    ClaudeCodeHost(resolved.root, manifest=resolved).install()


def _init_docs_configuration(root: Path, manifest_path: Path, body: str | None,
                             docs: _InitDocs):
    """``(base, configuration)``: the root the docs resolve under and the
    configuration being written, or the refusal that stopped it loading. In
    the store home that is the store as planned, under the root its docs
    are read against (ADR-016 ruling G, ADR-020 D1)."""
    return docs.root, _init_resolved(root, manifest_path, body, written=False, docs=docs)


def _init_adoption_note(root: Path, manifest_path: Path, body: str | None, docs: _InitDocs):
    """Where the docs directory exists inside a hand-built sphinx-needs
    project, the note naming the settings that describe it, else ``None``
    (BUG_128, DEC_ADR_018_B128)."""
    from ..domains import docs as docs_domain

    base, candidate = _init_docs_configuration(root, manifest_path, body, docs)
    if isinstance(candidate, InvariantError):
        return None
    return docs_domain.adoption_note(candidate, base=base, docs=docs.choice.docs)


def _init_starter(root: Path, manifest_path: Path, body: str | None, name: str,
                  docs: _InitDocs):
    """``(starter, note)``: the docs starter `init` writes (ADR-018 D11), or
    ``None`` and why not.

    Planned over the configuration being written, before the starter's own
    keys are added: its need types, its assessment sections and the source
    areas its adapters derive (:func:`_init_docs_configuration`).
    """
    from ..domains import docs as docs_domain

    base, candidate = _init_docs_configuration(root, manifest_path, body, docs)
    if isinstance(candidate, InvariantError):
        return None, f"The docs starter was not written: the configuration does not load: {candidate}"
    try:
        starter = docs_domain.plan_starter(
            candidate, project=name, base=base, docs=docs.choice.docs
        )
    except docs_domain.StarterNotWritten as exc:
        return None, str(exc)
    if docs.planned is not None and docs.planned.home.link:
        # A write into a store's policy with no session goes only into units
        # nobody holds or queues for (ADR-014 D5, increment 4c-2). A store
        # init creates has no lease yet.
        from ..domains.session import SessionDomain

        try:
            SessionDomain(candidate).docs_write(None, starter.paths())
        except InvariantError as exc:
            return None, f"The docs starter was not written into the store: {exc}"
    return starter, None


#: The keys of an in-repo manifest's own ``docs`` block that describe the
#: docs project rather than enforce anything on it: its format and source
#: directory, and the vocabulary BUG_128's adoption note tells a hand-built
#: project to set by hand (DEC_ADR_018_B128). `init --force` keeps each the
#: manifest sets (DEC_ADR_018_B147).
DESCRIBED_DOCS_KEYS = (
    ("format",),
    ("needs", "srcdir"),
    ("needs", "types"),
    ("needs", "decision_statuses"),
    ("needs", "require_links"),
)


def _kept_on_force(root: Path) -> dict[str, Any]:
    """What `init --force` keeps of the in-repo manifest it rewrites: the
    mandate of an enforced one (:func:`_kept_mandate`), then the docs
    project's description its own file sets (:func:`_kept_description`),
    whatever its state (BUG_147). ``{}`` for a manifest that does not load,
    or a store project, whose block is rewritten in place and keeps them."""
    try:
        old = Manifest.locate(root)
    except InvariantError:
        return {}
    if old.store is not None:
        return {}
    return _under(_kept_mandate(old), _kept_description(old))


def _kept_mandate(old: Manifest) -> dict[str, Any]:
    """The keys that put ``old`` under the mandate, where it is enforced
    (ADR-018 D10). Rewriting the manifest never moves a project back to
    migrating, which only the reasoned route may do; ``{}`` for a manifest
    that is not enforced."""
    if old.get("docs.needs.state") != "enforced":
        return {}
    needs = {"state": "enforced"}
    if old.get("docs.needs.srcdir") is not None:
        needs["srcdir"] = old.get("docs.needs.srcdir")
    items = {"backend": old.get("items.backend"), "path": old.get("items.path")}
    if old.get("items.closed_path") is not None:
        items["closed_path"] = old.get("items.closed_path")
    kept = {"docs": {"format": old.get("docs.format"), "needs": needs}, "items": items}
    # The ruleset carrying the mandate's two judgement rules (ADR-018 D8, D9)
    # is kept with them, so the pages rendered from it stay current.
    if old.get("guidelines.ruleset") is not None:
        kept["guidelines"] = {"ruleset": old.get("guidelines.ruleset")}
    return kept


def _kept_description(old: Manifest) -> dict[str, Any]:
    """The :data:`DESCRIBED_DOCS_KEYS` ``old``'s own file sets, as it sets
    them; never a default or another level's value, so a manifest with no
    ``docs`` block keeps nothing (DEC_ADR_018_B147). ``{}`` where the file
    cannot be read back."""
    import yaml

    try:
        raw = yaml.safe_load(Path(old.path).read_text(encoding="utf-8"))
    except (OSError, TypeError, yaml.YAMLError):
        return {}
    docs = raw.get("docs") if isinstance(raw, Mapping) else None
    if not isinstance(docs, Mapping):
        return {}
    kept: dict[str, Any] = {}
    for key in DESCRIBED_DOCS_KEYS:
        node: Any = docs
        for part in key:
            node = node.get(part) if isinstance(node, Mapping) else None
        if node is not None:
            _merge_setting(kept, ".".join(key), node)
    return {"docs": kept} if kept else {}


def _venv_deferred(root: Path, starter) -> str:
    """The action line naming the command that creates the docs environment."""
    srcdir = _spelled_under(root, starter.srcdir)
    return (
        f"create the docs environment {srcdir}/.venv: run 'invariant docs venv' "
        f"(only an interactive init creates it: it needs the network)"
    )


def _over(settings: Mapping[str, Any], extra: Mapping[str, Any]) -> dict[str, Any]:
    """``settings`` with every key of ``extra`` written over it."""
    import copy

    merged = copy.deepcopy(dict(settings))
    for key, value in extra.items():
        if isinstance(value, Mapping) and isinstance(merged.get(key), Mapping):
            merged[key] = _over(merged[key], value)
        else:
            merged[key] = copy.deepcopy(value)
    return merged


def _spelled_under(root: Path, path: Path) -> str:
    """``path`` relative to ``root`` when it lies there, else in full."""
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return str(path)


def _assessment_text(assessment, report: dict) -> str:
    if assessment is None:
        return f"docs assessment not run: {report['error']}"
    return assessment.render()


def _init_onboarding(mode: str, root: Path, assessment, report: dict) -> list[str]:
    """ADR-016 D4.3 and ruling 9, after the writes: what the onboarding
    answer says, and the all-at-once plan where the base already carries the
    manifest, recorded from the docs as written."""
    from . import onboarding

    if mode == "not_now":
        return ["Not now: nothing written. 'invariant docs assess' shows the gaps again."]
    if mode != "all_at_once":
        return []
    if assessment is None:
        return [f"All at once: the plan was not recorded: {report['error']}"]
    # Reported, never raised: the project is initialised by now, and a plan
    # refused (one already parked here, say) is not a failed `init`.
    try:
        ctx = Context(cwd=root)
        if not onboarding.carries_manifest(ctx.manifest):
            return [f"All at once: {onboarding.DEFERRED_PLAN}."]
        return onboarding.plan_lines(onboarding.record_plan(ctx, assessment))
    except InvariantError as exc:
        return [f"All at once: the plan was not recorded: {exc}"]


def _register_after_init(root: Path) -> dict:
    """Record a freshly initialised project in the oracle's index.

    Reported, never raised: by the time this runs the project IS initialised,
    and failing the command over a user-level index would tell the operator
    the opposite. The note names the command that retries it.
    """
    from ..oracle.home import oracle_home
    from ..oracle.index import ProjectIndex

    try:
        entry, added = ProjectIndex(oracle_home()).register(
            Manifest.locate(root), via="init"
        )
    except InvariantError as exc:
        return {"error": str(exc)}
    return {"added": added, "key": entry.key}


def cmd_doctor(args) -> int:
    from ..domains.docs import (
        adoption_drift,
        conf_extensions,
        mandate_row,
        plantuml_row,
        venv_row,
    )
    from ..domains.doctheme import theme_row
    from ..hosts.claude_code import ClaudeCodeHost

    checks: list[tuple[str, bool, str]] = []
    # Labels of passing rows that carry a warning: shown as `warn`, never
    # counted as a failure.
    warned: set[str] = set()

    # `doctor` is the command someone runs BECAUSE the manifest is wrong, and
    # it used to resolve the manifest before it could report anything — so a
    # manifest that refuses to load took out the one command that would explain
    # it, and the operator got a single line from the argument parser's error
    # path instead of a diagnosis. Enumerating problems is this command's whole
    # job; being stopped by the first one is the opposite of it (BUG_050).
    try:
        ctx = Context(required=False, session_id=args.id)
    except ManifestError as exc:
        checks = [
            ("manifest present", True, str(exc.manifest_path or Path.cwd() / MANIFEST_RELPATH)),
            ("manifest valid", False, str(exc)),
        ]
        return _report_checks(args, checks)

    manifest_exists = ctx.manifest.path.is_file()
    checks.append(("manifest present", manifest_exists, str(ctx.manifest.path)))

    if manifest_exists:
        checks.append(("manifest valid", True, f"version {ctx.manifest.get('version')}"))
        # Every value the user level supplied (ADR-014 ruling 19). It sits
        # below the project's own settings and applies to every project on
        # this machine, so it is named here rather than discovered. A row
        # that informs and never fails: a default is the operator's choice.
        checks.append(("user defaults", True, user_defaults_summary(ctx.manifest)))
        rulings_row = _rulings_row(ctx.manifest)
        if rulings_row is not None:
            detail, warns = rulings_row
            checks.append(("rulings", True, detail))
            if warns:
                warned.add("rulings")
        defaults_row = _guidelines_defaults_row(ctx)
        if defaults_row is not None:
            checks.append(("guidelines defaults", True, defaults_row[0]))
            warned.add("guidelines defaults")
        for home_row in (_config_home_row(ctx.manifest), _docs_folder_row(ctx.manifest)):
            if home_row is not None:
                label, detail, warns = home_row
                checks.append((label, True, detail))
                if warns:
                    warned.add(label)
        for store_row in (store_identity_row(ctx.manifest), store_privacy_row(ctx.manifest),
                          data_store_row(ctx.manifest)):
            if store_row is not None:
                label, ok, detail, warns = store_row
                checks.append((label, ok, detail))
                if warns:
                    warned.add(label)
        state_ok = True
        try:
            ctx.store.ensure_root()
        except InvariantError as exc:
            state_ok, detail = False, str(exc)
        else:
            detail = str(ctx.manifest.state_root)
        checks.append(("state root writable", state_ok, detail))

        # A failing row names the remedy. "docs-first is core policy" stated
        # the rule to an adopter whose first `pipeline advance` was about to
        # block on it, and said nothing about how to satisfy it.
        docs = ctx.manifest.path_for("docs")
        checks.append(
            (
                "architecture docs exist",
                docs.is_dir(),
                str(docs)
                + (
                    ""
                    if docs.is_dir()
                    else "  missing: create the architecture docs there (invariant "
                    "init writes the docs starter when this directory is absent), or "
                    "set enforcement.rules.docs.read_architecture: warn"
                ),
            )
        )

        # The docs assessment (ADR-016 D3), asked of its rule directly as the
        # guidelines rows are. Its level decides the row: `warn`, every
        # profile's, prints gaps as a warning; `block` fails the row; `off`
        # removes it. The row above is unchanged. The plan page's currency
        # (ADR-032 increment 6) is the second such row, absent where the
        # project has no plan page to judge.
        rule_ctx = ctx.rule_context()
        for row in (docs_assessment_row(ctx.manifest, rule_ctx),
                    plan_page_row(ctx.manifest, rule_ctx)):
            if row is not None:
                label, ok, detail, warns = row
                checks.append((label, ok, detail))
                if warns:
                    warned.add(label)
        # Copy-mode drift (ADR-016 D8, ruling 3): a row only for a project
        # that adopted by copy, and one that warns and never fails, since a
        # moved original is the user's to re-copy or not.
        drift = adoption_drift(ctx.manifest)
        if drift is not None:
            checks.append(("docs adoption", True, drift.detail()))
            if not drift.clean:
                warned.add("docs adoption")
        # The docs mandate (ADR-018 D4, D10): its state, the pinned docs
        # environment, and PlantUML's launcher when the diagrams list it.
        checks.append(mandate_row(ctx.manifest))
        checks.append(venv_row(ctx.manifest))
        plantuml = plantuml_row(ctx.manifest)
        if plantuml is not None:
            checks.append(plantuml)
        # The look stops nothing: absent or behind is a warning (ADR-047 D5).
        look = theme_row(ctx.manifest, conf_extensions)
        if look is not None:
            label, current, said = look
            checks.append((label, True, said))
            if not current:
                warned.add(label)

        # The command rows follow the lanes the project's sessions can run
        # (ADR-015 D2, ruling 5): a command is required where a selectable
        # lane carries a gate that reads its run, and each row names them.
        checks.extend(command_rows(ctx.manifest))
        # A declared adapter whose coverage is not applicable says so, by name
        # (ADR-015 D1), rather than leaving an unset coverage command to read
        # as something missing.
        from ..adapters import get_adapter

        for eco in ctx.manifest.declared_ecosystems:
            adapter = get_adapter(eco)
            if not adapter.coverage_applicable:
                checks.append(
                    (
                        "coverage",
                        True,
                        f"not applicable ({adapter.id}): {adapter.coverage_reason}",
                    )
                )
        # A command of the wrong shape still loads (ADR-017 ruling 13): this
        # row names it, and warns, never fails. It reads the questionnaire's
        # own check, so a typed and a hand-written command are judged alike.
        label, detail, warns = command_shape_row(ctx.manifest)
        checks.append((label, True, detail))
        if warns:
            warned.add(label)

        # The adapter's own tooling, resolved the way THIS process resolves it
        # rather than the way a shell with hand-exported variables would.
        for label, ok, detail in get_adapter(ctx.manifest.ecosystems[0]).self_check():
            checks.append((label, ok, detail))

        host = ClaudeCodeHost(ctx.manifest.root, manifest=ctx.manifest)
        for label, ok, detail in host.verify():
            checks.append((label, ok, detail))
        # Agent drift warns and does not fail, as `agents.rendered_current`
        # does; a refused plan stays a failing row (ADR-012, A6.4).
        warned |= host.warned_rows

        # The program the launch host needs (ADR-042 D6, DEC_ADR_042_I7):
        # tmux where host.launch is tmux. Missing, it warns and never fails.
        launch_row = _launch_program_row(_launch_setting(ctx.manifest))
        if launch_row is not None:
            label, ok, detail, warns = launch_row
            checks.append((label, ok, detail))
            if warns:
                warned.add(label)

        # Item statuses against the configured machine. A project whose backlog
        # says open/investigating/fixed while the machine says filed/triaged
        # has entries invisible to every query keyed off its own vocabulary,
        # and nothing said so — the machine is already pluggable through
        # methodology.extra_machines, so this is a mismatch nobody was told
        # about rather than a missing feature.
        try:
            unknown: dict[str, set[str]] = {}
            for item in ctx.items.backend.load_all():
                if not item.status:
                    continue
                try:
                    machine = ctx.items.machine(item.type)
                except InvariantError:
                    continue
                if item.status not in machine.states:
                    unknown.setdefault(item.type, set()).add(item.status)
            detail = (
                "; ".join(
                    f"{kind}: {', '.join(sorted(values))}"
                    for kind, values in sorted(unknown.items())
                )
                + " — not states of the configured machine; add one via "
                "methodology.extra_machines"
                if unknown
                else "every item status is a state of its machine"
            )
            checks.append(("item statuses match their machine", not unknown, detail))
        except InvariantError:
            pass

        # What `end_host_session` has promised in its docstring since it was
        # written: a spent binding is a session somebody parked, and nothing
        # told them where. Reported in the ONE command people run when they
        # suspect they have lost something.
        #
        # Informational, never a failure row. `_report_checks` turns any false
        # row into exit 1, and a parked session is this feature's designed
        # resting state — a `doctor` that goes permanently red on every project
        # adopting the plan is the gate that gets ignored and then switched
        # off. Guarded like the sibling checks: a diagnosis that cannot be made
        # must not take the diagnosis command down with it.
        try:
            parked = ctx.sessions.resumable(cwd=ctx.cwd)
            checks.append(
                (
                    "sessions parked here",
                    True,
                    "; ".join(
                        f"{s.name} ({plan_reader.progress(s.plan).describe()})"
                        for s in parked
                    )
                    + " — pick one up: invariant session resume <name>"
                    if parked
                    else "none parked here",
                )
            )
            owing = [s for s in ctx.sessions.live() if s.plan_open]
            checks.append(
                (
                    "open deliverable plans",
                    True,
                    "; ".join(
                        f"{s.name}: {s.plan_done_count}/{s.plan_total} done"
                        for s in owing
                    )
                    if owing
                    else "no live session has an open plan",
                )
            )
        except InvariantError:
            pass

        # A standing relaxation of the coverage floor, named where an operator
        # looks for a forgotten setting. Informational for the same reason the
        # parked-session row is: the list is a deliberate phase state, and a
        # doctor that stays red for a whole phase is one nobody reads.
        advisory = coverage_advisory_exception(ctx.manifest)
        checks.append(
            ("coverage advisory paths", True, advisory or "none configured")
        )

        # The sweep cadence, its gates and the last sweep's age (ADR-010 D6,
        # ruling 10). Informational like the rows above: a stale sweep is
        # `sweep.fresh`'s warning, never a failed diagnosis.
        try:
            checks.append(
                ("sweep cadence", True, sweep_cadence_summary(ctx.rule_context()))
            )
        except InvariantError as exc:
            checks.append(("sweep cadence", True, f"could not be read: {exc}"))

        # The guidelines ruleset (ADR-012 D3): a row, and a failing one when a
        # configured ruleset does not load or validate. Asked of the rule
        # itself, so `doctor` and the landing gate cannot disagree; called
        # directly rather than through `evaluate`, because a diagnosis reports
        # the ruleset as it is whatever level or stand-down holds the gate.
        ruleset = get_rule("guidelines.ruleset_valid").fn(ctx.rule_context())
        unjudged = _unjudged_sets_note(ctx.manifest)
        checks.append(
            (
                "guidelines ruleset",
                ruleset.ok,
                ruleset.message + (f": {ruleset.detail}" if not ruleset.ok else "")
                + (f"; {unjudged}" if unjudged else ""),
            )
        )
        if unjudged:
            warned.add("guidelines ruleset")
        # Drift between the ruleset and what render wrote from it (ADR-012
        # D3). The row warns, as the gate does, and never fails the diagnosis:
        # drift alone is not a broken installation (user ruling, A2 increment
        # 5). A refusal warns here too; a ruleset that does not load already
        # fails the row above.
        generated = get_rule("guidelines.generated_current").fn(ctx.rule_context())
        checks.append(
            (
                "guidelines generated",
                True,
                generated.message
                + "".join(f"; try: {fix}" for fix in generated.fixes),
            )
        )
        if not generated.ok:
            warned.add("guidelines generated")
        # Always rules no instruction file's block carries (the A5 ruling D12).
        # A row only when that is so, and one that warns: the turn index still
        # lists them on every turn. The files are the rule context's, so the
        # manifest's or the host adapter's default, never a name kept here.
        always = always_layer_summary(ctx.rule_context())
        if always is not None:
            checks.append(("guidelines always layer", True, always))
            warned.add("guidelines always layer")
        # The ratchet baseline (ADR-012 D6, A3 increment 5): its counts, or a
        # warning when it cannot be read in full. Never a failure: the gates
        # that read it fail at the landing, and a ruleset that does not load
        # is the row above's.
        baseline_ok, baseline_text = baseline_summary(ctx.rule_context())
        checks.append(("guidelines baseline", True, baseline_text))
        if not baseline_ok:
            warned.add("guidelines baseline")

        if ctx.manifest.get("memory.managed", True) and ctx.memory.root.exists():
            report = ctx.memory.check()
            checks.append(
                (
                    "memory store clean",
                    report.clean,
                    (
                        f"{report.count} memories, "
                        f"{len(report.problems())} problem(s)"
                    ),
                )
            )

    # Machine-wide, so outside the manifest block: an installed oracle agent
    # names an absolute interpreter, and an editable install can move. Reads
    # the plist only; launchd is not asked.
    checks.append(_python_dependencies_row())
    # The signers and the open signing requests, machine-wide as the signing
    # home is (ADR-037 D14). They never fail; they warn while the user owes a
    # step, or the state cannot be read.
    for label, ok, detail, warns in _signing_rows():
        checks.append((label, ok, detail))
        if warns:
            warned.add(label)
    agent = _oracle_installer().interpreter_check()
    if agent is not None:
        checks.append(("oracle agent interpreter",
                       *_with_dependencies(agent, _oracle_installer().remedy)))
        checks.extend(_oracle_watcher_build_check())
    checks.extend(_oracle_web_checks(warned))
    # Each agent's baked PATH against the programs it needs (BUG_155). It
    # warns: an agent without claude still watches and serves.
    for label, installer in (("oracle agent programs", _oracle_installer()),
                             ("oracle web programs", _oracle_web_installer())):
        programs = installer.programs_check()
        if programs is not None:
            checks.append((label, True, programs[1] if programs[0]
                           else f"MISSING: {programs[1]}"))
            if not programs[0]:
                warned.add(label)

    # Machine-wide too: a live claude whose own environment inherited a
    # marker from Terminal.app (IDEA_035). It warns and never fails: the
    # remedy is the user's, and a doctor red for it would be ignored.
    label, ok, detail, warn = _host_environment_check(_doctor_host_environments())
    checks.append((label, ok, detail))
    if warn:
        warned.add(label)

    return _report_checks(args, checks, warned)


def _launch_program_row(launch: str) -> tuple[str, bool, str, bool] | None:
    """`doctor`'s row for the program the launch host ``launch`` needs:
    (label, ok, detail, warns), ``None`` where it needs none (DEC_ADR_042_I7).

    Found, it passes naming the version and path; missing, it warns, naming the
    fix. A launch host this build does not know fails a ``host.launch`` row in
    the launch's own words.
    """
    try:
        program = _launch_program(launch)
    except InvariantError as exc:
        return "host.launch", False, str(exc), False
    if program is None:
        return None
    found = program.probe()
    if found is None:
        missing = (f"MISSING: not on PATH, and host.launch is {launch}, so a window "
                   f"invariant opens is refused; install it: {program.fix}")
        return program.name, True, missing, True
    path, version = found
    where = f"{version} ({path})" if version else f"{path}, its version unread"
    return program.name, True, f"{where}; host.launch is {launch}", False


def docs_assessment_row(
    manifest: Manifest, rule_ctx
) -> tuple[str, bool, str, bool] | None:
    """`doctor`'s `docs assessment` row: (label, ok, detail, warns), or ``None``
    when `docs.assessment` is off (ADR-016 D3)."""
    return _doctor_rule_row(manifest, rule_ctx, "docs.assessment", "docs assessment")


def _signing_rows() -> list[tuple[str, bool, str, bool]]:
    """``doctor``'s ``signers`` and ``signing requests`` rows (ADR-037 D14):
    (label, ok, detail, warns). Neither fails."""
    from ..core.home import load_user_config, revoked_of, signers_of
    from ..core.signing import Registration, SigningRefused
    from ..core.signingstore import signing_home
    from ..domains.signing import approval_refusal

    try:
        config = load_user_config()
        signers, revoked = signers_of(config), revoked_of(config)
    except InvariantError as exc:
        signers, revoked = [], {}
        rows = [("signers", True, f"could not be read: {exc}", True)]
    else:
        rows = [("signers", True, _signers_detail(signers, revoked), False)]
    now = int(time.time())
    try:
        desk = signing_home()
        requests = desk.open_requests(now)
        signed = {r.id for r in requests if desk.signature(r.id) is not None}
        parts, owed = [], False
        for request in requests:
            state = "signed" if request.id in signed else "unsigned"
            owed = owed or state == "unsigned"
            parts.append(f"request {request.id} {request.plan.get('command', '')} "
                         f"({request.plan.get('project', '')}), {state}")
        for entry in desk.registrations():
            owed = True
            try:
                approvable = approval_refusal(
                    Registration.from_dict(entry), signers, revoked=revoked, now=now,
                    spent=desk.nonce_spent) is None
            except SigningRefused:
                approvable = False
            how = ("approvable on the oracle page" if approvable
                   else f"invariant guidelines signer add {entry['id']}")
            parts.append(f"registration {entry['id']} {entry.get('name', '')}: {how}")
    except InvariantError as exc:
        rows.append(("signing requests", True, f"could not be read: {exc}", True))
        return rows
    if not parts:
        rows.append(("signing requests", True, "none open", False))
    else:
        rows.append(("signing requests", True, "; ".join(parts)
                     + ("; sign or approve on the oracle page" if owed else ""), owed))
    return rows


def _signers_detail(signers, revoked: Mapping[str, str]) -> str:
    gone = (f"; {len(revoked)} key{'s' if len(revoked) != 1 else ''} revoked"
            if revoked else "")
    if not signers:
        return ("none registered: a ruling with no terminal is refused until a passkey is "
                "registered on the oracle page and added at a terminal" + gone)
    names: dict[str, list] = {}
    for signer in signers:
        names.setdefault(signer.name, []).append(signer)
    each = ", ".join(
        f"{name} ({len(keys)} key{'s' if len(keys) != 1 else ''}, bound to "
        f"{', '.join(sorted({k.rp_id for k in keys}))})" for name, keys in names.items())
    return f"{each}{gone}; invariant guidelines signer list"


def plan_page_row(manifest: Manifest, rule_ctx) -> tuple[str, bool, str, bool] | None:
    """`doctor`'s `plan page` row (ADR-032 increment 6): ``docs.plan_current``
    as its level decides, or ``None`` when it is off or has no page to judge."""
    return _doctor_rule_row(manifest, rule_ctx, "docs.plan_current", "plan page",
                            skip_na=True)


def _doctor_rule_row(
    manifest: Manifest, rule_ctx, rule_id: str, label: str, *, skip_na: bool = False
) -> tuple[str, bool, str, bool] | None:
    """One ``DOCTOR_ROW_RULES`` rule as a row: (label, ok, detail, warns), or
    ``None`` when the rule is off, or N/A with ``skip_na``."""
    level = manifest.rule_level(rule_id)
    if level is Level.OFF:
        return None
    verdict = get_rule(rule_id).fn(rule_ctx)
    if verdict.skipped and skip_na:
        return None
    gapped = not verdict.ok and not verdict.skipped
    fails = gapped and level in (Level.BLOCK, Level.ASK)
    detail = verdict.message + (f": {verdict.detail}" if gapped else "")
    if gapped:
        detail += "".join(f"; try: {fix}" for fix in verdict.fixes)
    return (label, not fails, detail, gapped and not fails)


def _lease_host_alive(lease: dict) -> bool | None:
    """Is a docs-lease holder's host process running? (ADR-014 D5)

    The oracle's answer, read from the attention sidecar it owns, handed to
    the session domain as a callable: neither ``core`` nor ``domains`` imports
    the oracle.
    """
    from ..oracle.scan import lease_host_alive

    return lease_host_alive(lease)


def _docs_lock_session(ctx: Context) -> Session:
    session = ctx.current_session()
    if session is None:
        raise UsageError(
            "the docs lock is a session's; no session is active here. Pass --id, "
            "or start one with 'invariant session start <name>'."
        )
    return session


def _lock_lines(out) -> list[str]:
    lines = []
    if out.granted:
        lines.append(f"granted   {', '.join(out.granted)}")
    for unit in [s["unit"] for s in out.closed if s.get("backed_off")]:
        lines.append(f"backed off {unit} (ruling 21): it is queued again after the late unit")
    for unit, who in sorted(out.handed.items()):
        lines.append(f"passed    {unit} to session {who}")
    for unit in [s["unit"] for s in out.closed if not s.get("backed_off")]:
        lines.append(f"released  {unit}")
    lines.append(f"held      {', '.join(out.held) or 'nothing'}")
    if out.waiting:
        w = out.waiting
        lines.append(
            f"queued    {w['unit']} at position {w['position']}, held by session "
            f"{w['holder']}; 'invariant docs lock --wait' blocks until it passes to you"
        )
    if out.pending:
        lines.append(f"then      {', '.join(out.pending)}")
    if out.unwritten:
        lines.append("unwritten the session's record is busy; it takes this at the next "
                     "docs command")
    return lines


def cmd_docs_lock(args) -> int:
    """Take docs-lock units in key order, or report the lease (ADR-014 D5)."""
    ctx = Context(session_id=args.id)
    session = _docs_lock_session(ctx)
    domain = ctx.sessions
    # Taking units reads the docs next, so the store is pulled first (ADR-014
    # D7); a report of where the lease stands reads nothing and pulls nothing.
    pull = (
        _pull_first(ctx, "docs lock stopped: no unit was taken")
        if args.units or args.take_over
        else None
    )
    _record_pull(ctx, session.id, pull)
    if args.take_over:
        if args.units:
            raise UsageError("--take-over names its one unit; drop the other arguments")
        out = domain.docs_take_over(session.id, args.take_over, args.reason or "")
    else:
        out = domain.docs_lock(session.id, args.units)
    if args.wait and out.waiting:
        out = domain.docs_wait(session.id, args.timeout)
        if out.waiting:
            emit(
                args,
                {**out.to_dict(), "timed_out": True},
                "\n".join(
                    [
                        *_lock_lines(out),
                        (
                            f"still queued for {out.waiting['unit']} after "
                            f"{args.timeout:g}s; the queue keeps your place"
                        ),
                    ]
                ),
            )
            return 1
    return emit(
        args,
        {**out.to_dict(), "store_pull": pull.to_dict() if pull is not None else None},
        "\n".join([*(pull.lines() if pull is not None else []), *_lock_lines(out)]),
    )


def cmd_docs_unlock(args) -> int:
    """Release docs-lock units, or all of them; never waits (ADR-014 D5).

    The release lands the store leg (D6): it fetches first, stops on a file
    changed on both sides, and otherwise replays the span's commits on top.
    """
    ctx = Context(session_id=args.id)
    session = _docs_lock_session(ctx)
    pull, out = _release_docs(
        ctx,
        session.id,
        args.units,
        "docs unlock stopped: nothing was released, and every unit is still "
        "held. Resolve it in the store's main checkout, then run "
        "'invariant docs unlock' again.",
    )
    landing = ctx.sessions.require(session.id).landing
    return emit(
        args,
        {
            **out.to_dict(),
            "store_pull": pull.to_dict() if pull is not None else None,
            "landing": landing,
        },
        "\n".join([*(pull.lines() if pull is not None else []), *_lock_lines(out)]),
    )


def _release_docs(ctx: Context, session_id: str, units: Sequence[str], stopped: str):
    """Release the session's docs-lock units as D6 lands them: ``(pull, outcome)``.

    The units it would release are checked for uncommitted changes first.
    Then, when it releases any and the store has a remote with pull on, the
    store is fetched and, past a remote that moved, the session's commits
    are replayed on top (5a's replay, which stops on a file changed on both
    sides and shows both diffs, ruling 9). A stop raises with ``stopped``
    and every unit still held; a release never waits on another session's
    units (D5), so a held unit elsewhere does not hold the replay. ``pull``
    is ``None`` when nothing was pulled.
    """
    pull = None
    if ctx.sessions.docs_releasable(session_id, units):
        pull = _pull_store(ctx.manifest, replay=True)
        if pull is not None and pull.stops:
            raise UsageError("\n".join([*pull.lines(), stopped]))
        _record_pull(ctx, session_id, pull)
    return pull, ctx.sessions.docs_unlock(session_id, units)


def _docs_lock_table(ctx: Context) -> list[str]:
    """Each held unit of the store: holder, how long, the queue (ADR-014 D5)."""
    if ctx.manifest.store is None:
        return []
    try:
        rows = ctx.sessions.docs_units()
    except InvariantError:
        return []
    if not rows:
        return [f"  docs lock  store {ctx.manifest.store.name}: no unit held"]
    lines = [f"  docs lock  store {ctx.manifest.store.name}"]
    for row in rows:
        queue = ", ".join(q or "?" for q in row["queue"]) or "empty"
        stale = f"  STALE: {row['stale']}" if row.get("stale") else ""
        lines.append(
            f"    {row['unit']}  held by {row['holder']} for "
            f"{_held_for(row['held_seconds'])}; queue: {queue}{stale}"
        )
    return lines


def _held_for(seconds: int) -> str:
    if seconds < 60:
        return f"{seconds}s"
    if seconds < 3600:
        return f"{seconds // 60}m"
    return f"{seconds // 3600}h{(seconds % 3600) // 60:02d}m"


def cmd_docs_assess(args) -> int:
    """The architecture docs assessment (ADR-016 D3). Read-only; exit 0
    whatever the gaps, 2 on a configuration that does not load.

    ``--plan`` records the all-at-once plan (D5, ruling 9): a parked
    `docs`-lane session with one deliverable per undocumented area, refused
    until the base carries the manifest.
    """
    from ..domains.docs import adoption_drift, assess
    from . import onboarding

    ctx = Context()
    assessment = assess(ctx.manifest)
    payload = assessment.to_dict()
    text = assessment.render()
    # Copy-mode drift under its own heading (D3, D8): absent, in text and in
    # JSON, for a project that adopted nothing.
    drift = adoption_drift(ctx.manifest)
    if drift is not None:
        payload["adoption"] = drift.to_dict()
        text += "\n\n" + drift.render()
    if not args.plan:
        return emit(args, payload, text)
    if not onboarding.carries_manifest(ctx.manifest):
        raise UsageError(
            f"the base does not carry the manifest: {ctx.manifest.location.relpath} is not "
            f"committed, and a session's worktree checks out a commit. Commit "
            f"init's files, then run 'invariant docs assess --plan' again."
        )
    session = onboarding.record_plan(ctx, assessment)
    payload["plan"] = onboarding.plan_payload(session)
    return emit(args, payload, "\n".join([text, "", *onboarding.plan_lines(session)]))


def cmd_docs_venv(args) -> int:
    """Create or re-sync the docs project's pinned environment (ADR-018 D4).

    ``--check`` reports whether it matches ``requirements.txt`` and exits 1
    when it does not; it creates nothing.
    """
    from ..domains.docs import docs_project, sync_venv, venv_state

    ctx = Context()
    srcdir = docs_project(ctx.manifest)
    state = venv_state(srcdir) if args.check else sync_venv(srcdir)
    payload = {
        "srcdir": str(srcdir),
        "venv": str(state.venv),
        "present": state.present,
        "in_sync": state.in_sync,
        "requirements_sha256": state.expected,
        "recorded_sha256": state.recorded,
    }
    emit(args, payload, state.describe())
    return EXIT_OK if state.in_sync else 1


def cmd_docs_build(args) -> int:
    """The docs project's strict build, recorded for its tree (ADR-018 D5).

    Exit 0 on a green build (or one already recorded green for this tree,
    not built again), 1 on a failed one; the record is what
    ``docs.builds_strict`` and ``docs.needs_traceable`` read.
    """
    from ..domains.docs import build_docs

    ctx = Context()
    record, built = build_docs(ctx.manifest, force=args.force)
    payload = {**record.to_dict(), "built": built}
    short = record.digest[:12]
    if record.passed:
        text = (
            f"strict build of {record.srcdir}/ green at {short}"
            + ("" if built else " (already recorded green; not built again)")
        )
    else:
        text = "\n".join(
            [
                (
                    f"strict build of {record.srcdir}/ failed at {short}: exit "
                    f"{record.exit_code}, {len(record.diagnostics)} warning(s) or error(s)"
                ),
                *(f"  {line}" for line in record.diagnostics),
            ]
        )
    emit(args, payload, text)
    return EXIT_OK if record.passed else 1


def cmd_docs_decision_new(args) -> int:
    """Mint the next decision record page (ADR-018 D7).

    The page holds one need, the record, in the first decision status; the
    decisions it records are written on it as needs, each linked to what it
    shapes, and the strict build is what checks them.
    """
    from ..domains.docs import new_decision

    ctx = Context()
    page = new_decision(ctx.manifest, args.title, dry_run=args.dry_run)
    index = None if page.index is None else _spelled_under(ctx.manifest.root, page.index)
    payload = {
        "id": page.need_id,
        "number": page.number,
        "status": page.status,
        "path": page.rel,
        "index": index,
        "dry_run": bool(args.dry_run),
    }
    verb = "would write" if args.dry_run else "wrote"
    links = ctx.manifest.get("docs.needs.require_links") or []
    owed = ", ".join(f"{r.get('from')} -> {r.get('to')}" for r in links) or "none"
    text = "\n".join(
        [
            f"{verb} {page.rel}: {page.need_id} ({page.status})",
            (
                f"  {'would list' if args.dry_run else 'listed'} it in {index}"
                if index
                else "  its index's toctree globs, and lists it already"
            ),
            (
                f"  next: write each decision on it as a need, {page.need_id}_D1 "
                f"onward, linked as docs.needs.require_links asks ({owed}); then "
                f"'invariant docs build', and declare it: 'invariant session "
                f"decisions add {page.need_id}'"
            ),
        ]
    )
    return emit(args, payload, text)


def cmd_docs_page_new(args) -> int:
    """``invariant docs page new`` (ADR-047 D4): the ``docs`` plug-in's
    handler, its entry imported only here, handed the pages domain's runner,
    whose writes into a store the docs lock admits, and ``emit``."""
    from ..domains import docpages
    from .commands import docs as docs_plugin

    ctx = Context(session_id=args.id)
    return docs_plugin.new_command(
        args,
        run=lambda level, title, group, dry_run: docpages.new_page(
            ctx.manifest, level, title, group=group, dry_run=dry_run,
            admit=_store_policy_writes(ctx),
        ).to_dict(),
        emit=emit,
    )


def cmd_docs_decision_split(args) -> int:
    """``invariant docs decision split`` (ADR-047 D7): the ``docs`` plug-in's
    handler, handed the pages domain's runner and ``emit``."""
    from ..domains import docpages
    from .commands import docs as docs_plugin

    ctx = Context(session_id=args.id)
    return docs_plugin.split_command(
        args,
        run=lambda records, everything, dry_run: docpages.split_records(
            ctx.manifest, records, everything=everything, dry_run=dry_run,
            admit=_store_policy_writes(ctx),
        ).to_dict(),
        emit=emit,
    )


def cmd_docs_move(args) -> int:
    """``invariant docs move`` (ADR-047 D6): the ``docs`` plug-in's handler,
    handed the pages domain's runner, which reads the plan from where the
    command runs, and ``emit``."""
    from ..domains import docpages
    from .commands import docs as docs_plugin

    ctx = Context(session_id=args.id)
    return docs_plugin.move_command(
        args,
        run=lambda plan, dry_run: docpages.move_pages(
            ctx.manifest, docpages.read_plan(ctx.cwd / plan), dry_run=dry_run,
            admit=_store_policy_writes(ctx),
        ).to_dict(),
        emit=emit,
    )


def cmd_docs_theme(args) -> int:
    """``invariant docs theme`` (ADR-047 D5): the ``docs`` plug-in's handler,
    handed the docs project, what knows the theme, what reads ``conf.py``'s
    extensions and ``emit``; a write into a store asks the docs lock first."""
    from ..domains import doctheme
    from ..domains.docs import conf_extensions, docs_project
    from .commands import docs as docs_plugin

    ctx = Context(session_id=args.id)
    srcdir = docs_project(ctx.manifest)
    if not args.check:
        _store_policy_writes(ctx)([srcdir / name for name in doctheme.theme_paths()])
    return docs_plugin.theme_command(
        args, srcdir=srcdir, theme=doctheme, extensions=conf_extensions, out=emit
    )


def cmd_docs_migrate(args) -> int:
    """Convert Markdown ADRs to record pages, or Markdown prose to rST pages,
    through the docs environment's pandoc (ADR-018 D14). Each page names
    what it still owes: its unconverted constructs, which fail the strict
    build, and the needs the converter does not invent."""
    from ..domains.docs import migrate_adr, migrate_prose

    ctx = Context()
    root = Path(ctx.manifest.root).resolve()
    files = [(ctx.cwd / f).resolve() for f in args.files]
    if args.migrate_kind == "adr":
        pages = migrate_adr(ctx.manifest, files, dry_run=args.dry_run, reader=args.reader)
    else:
        into = None if args.into is None else (ctx.cwd / args.into).resolve()
        pages = migrate_prose(
            ctx.manifest, files, into=into, dry_run=args.dry_run, reader=args.reader
        )
    verb = "would write" if args.dry_run else "wrote"
    lines = []
    for page in pages:
        index = None if page.index is None else _spelled_under(root, page.index)
        held = (
            f": {page.needs[0]} and {len(page.needs) - 1} decision need(s)"
            if page.needs
            else ""
        )
        lines.append(f"{verb} {page.rel}{held} (from {page.source})")
        if page.unconverted:
            lines.append(
                f"  {len(page.unconverted)} construct(s) left as .. invariant-unconverted::"
                " — the strict build fails on each until it is rewritten:"
            )
            lines += [f"    {reason}" for reason in page.unconverted]
        if index:
            lines.append(f"  {'would list' if args.dry_run else 'listed'} it in {index}")
        lines += [f"  note: {note}" for note in page.notes]
        if page.element_owed:
            lines.append(
                "  its element needs are a deliverable: the converter invents none, "
                "because what is an element is a design judgement"
            )
    links = ctx.manifest.get("docs.needs.require_links") or []
    owed = ", ".join(f"{r.get('from')} -> {r.get('to')}" for r in links) or "none"
    lines.append(
        f"next: link the needs as docs.needs.require_links asks ({owed}), run "
        "'invariant docs build', and delete each Markdown source in the same session"
    )
    payload = {
        "pages": [
            {
                "source": page.source,
                "path": page.rel,
                "needs": list(page.needs),
                "unconverted": list(page.unconverted),
                "notes": list(page.notes),
                "index": None if page.index is None else _spelled_under(root, page.index),
                "element_owed": page.element_owed,
            }
            for page in pages
        ],
        "dry_run": bool(args.dry_run),
    }
    return emit(args, payload, "\n".join(lines))


def cmd_session_decisions(args) -> int:
    """The decisions this session made (ADR-018 D9): add, resolve, remove, show.

    Shaped as ``session plan`` is: nested actions, every one printing the
    whole list and the same JSON document.
    """
    ctx = Context(session_id=args.id)
    session = ctx.require_session()
    action = args.decisions_action
    if action == "add":
        if args.need_id is None and args.draft is None:
            raise UsageError(
                "name the decision's need id, or give --draft \"<one line>\""
            )
        session = ctx.sessions.decisions_add(
            session.id, need_id=args.need_id, draft=args.draft
        )
    elif action == "resolve":
        session = ctx.sessions.decisions_resolve(session.id, args.n, args.need_id)
    elif action == "remove":
        session = ctx.sessions.decisions_remove(session.id, args.n)
    entries = [dict(e) for e in session.decisions if isinstance(e, dict)]
    drafts = sum(1 for e in entries if not e.get("id"))
    lines = [
        (
            f"decisions for session {session.id} ({session.name}) — "
            f"{len(entries)} declared, {drafts} draft(s)"
        )
    ]
    for entry in entries:
        if entry.get("id"):
            was = f"  (was: {entry['draft']})" if entry.get("draft") else ""
            lines.append(f"  {entry.get('n')}  {entry['id']}{was}")
        else:
            lines.append(f"  {entry.get('n')}  draft: {entry.get('draft')}")
    if drafts:
        lines.append(
            "  a draft holds the landing (docs.decisions_recorded): mint its record "
            "with 'invariant docs decision new', then 'invariant session decisions "
            "resolve <n> <DEC_id>'"
        )
    elif not entries:
        lines.append(
            "  declare one: invariant session decisions add <DEC_id> | --draft \"<one line>\""
        )
    payload = {
        "session": session.id,
        "name": session.name,
        "decisions": entries,
        "drafts": drafts,
    }
    return emit(args, payload, "\n".join(lines))


def cmd_docs_adopt(args) -> int:
    """Adopt existing documentation in place or by copy (ADR-016 D7, D8).

    Plans first (`domains/docs.plan_adoption`), so a refusal writes nothing.
    By copy, the files and the receipt are written into the docs location;
    then, either way, the settings go to the project's own level: the
    in-repo manifest, or this repository's block in its store. A file that
    holds comments a rewrite would drop gets the block printed to add by hand.
    `--dry-run` says what it would write and writes nothing.
    """
    from ..domains.docs import RECEIPT, copy_adoption, plan_adoption

    ctx = Context()
    manifest = ctx.manifest
    adoption = plan_adoption(
        manifest, args.source, args.mode, cwd=ctx.cwd, force=args.force
    )
    _refuse_a_higher_level(manifest, adoption.setting_lines())
    lines: list[str] = []
    if adoption.mode == "copy":
        lines.append(
            f"copy {len(adoption.files)} file(s) from {adoption.source} to "
            f"{adoption.location}; the original is never written"
        )
        if adoption.overwrites:
            lines.append(f"overwrite, as --force asks: {', '.join(adoption.overwrites)}")
        if adoption.kept:
            lines.append(
                "keep, though the original no longer has them: "
                + ", ".join(adoption.kept)
            )
        lines.append(f"write the receipt {adoption.location / RECEIPT}")
    settings = ", ".join(adoption.setting_lines())
    notes = []
    if not adoption.assessable:
        notes.append(
            f"{adoption.format} has no reader in this build: the sections and links "
            f"checks report not assessable (ADR-016 ruling 10); the areas check "
            f"still reads every file."
        )
    payload = {**adoption.to_dict(), "dry_run": args.dry_run}
    if args.dry_run:
        lines.append(f"write {settings} to {_adoption_target(manifest)}")
        payload.update(written=None, settings_by_hand=None)
        return emit(
            args,
            payload,
            "\n".join(["would:", *(f"  - {line}" for line in lines), *notes]),
        )
    if adoption.mode == "copy":
        copy_adoption(adoption)
    result = _write_adoption_settings(manifest, adoption.settings)
    by_hand = None
    if result.written:
        lines.append(f"write {settings} to {result.path}")
    else:
        by_hand = {"path": str(result.path), "reason": result.reason, "yaml": result.by_hand}
        lines.append(f"not written, to add by hand: {settings} (see below)")
        notes += [
            f"The settings were not written: {result.reason}.",
            f"Add these by hand to {result.path}:",
            "",
            str(result.by_hand).rstrip("\n"),
        ]
    payload.update(written=str(result.path) if result.written else None,
                   settings_by_hand=by_hand)
    return emit(
        args,
        payload,
        "\n".join(["adopted:", *(f"  - {line}" for line in lines), *notes]),
    )


def _adoption_target(manifest: Manifest) -> Path:
    """The file `docs adopt` writes its settings to: the project's own level."""
    from ..core.stores import STORE_MANIFEST

    if manifest.store is not None:
        return manifest.store.root / STORE_MANIFEST
    return manifest.path


def _write_adoption_settings(manifest: Manifest, settings: dict):
    """Write ``settings`` at the project's own level: this repository's block
    in its store, or the in-repo manifest."""
    from ..core.stores import write_repo_settings, write_store_settings

    if manifest.store is not None:
        return write_store_settings(manifest.store.root, manifest.store.key, repo=settings)
    return write_repo_settings(manifest.path, settings)


def _refuse_a_higher_level(manifest: Manifest, setting_lines: list[str]) -> None:
    """In a store project the pointer is read above the store's block for
    this repository, so a key it sets would silently win over what `docs
    adopt` writes there. Refused, naming the key, before anything is written."""
    if manifest.store is None:
        return
    for line in setting_lines:
        key = line.split(":", 1)[0]
        label = manifest.source_of(key)
        if label.startswith("repo:"):
            raise UsageError(
                f"{key} is set by {label.removeprefix('repo:')}, which is read above "
                f"the store's block for this repository, so what docs adopt "
                f"writes there would not take effect. Remove it from that file "
                f"first."
            )


def command_rows(manifest: Manifest) -> list[tuple[str, bool, str]]:
    """`doctor`'s command rows (ADR-015 D2, ruling 5): ``commands.build``,
    ``commands.lint``, ``commands.test`` and ``commands.coverage``, each
    judged by the lanes the project's sessions can run
    (``core/machines.command_needs``).

    A command is required where a selectable lane carries a gate that reads
    its run, and the row names each such lane and gate, so a failure says
    which gate would have nothing to run. ``commands.coverage`` is required
    only while some declared adapter's coverage applies (ADR-015 D1). The
    test and coverage rows are the flat keys, the primary ecosystem's, which
    a whole run uses (ADR-013). ``commands.build`` and ``commands.lint`` are
    never required: each row names what arms its gate, ``build.passes`` or
    ``lint.clean``, and the lanes whose landing reads it (ADR-041 D1, D5,
    :func:`armed_command_row`).
    """
    from ..adapters import get_adapter
    from ..core.machines import command_needs

    try:
        needs = command_needs(manifest)
    except InvariantError as exc:
        return [("commands", False, f"the lanes could not be read: {exc}")]
    configured_lane = str(manifest.get("methodology.pipeline") or "tdd")

    def lanes_text(found: list[tuple[str, list[str]]]) -> str:
        return "; ".join(
            f"{lane}{' (methodology.pipeline)' if lane == configured_lane else ''}: "
            + ", ".join(gates)
            for lane, gates in found
        )

    def landing_lanes(name: str) -> str:
        return ", ".join(
            f"{lane}{' (methodology.pipeline)' if lane == configured_lane else ''}"
            for lane, _gates in needs[name]
        )

    rows: list[tuple[str, bool, str]] = [
        armed_command_row(manifest, "build", "build.passes", landing_lanes("build")),
        armed_command_row(manifest, "lint", "lint.clean", landing_lanes("lint")),
    ]
    inapplicable = [
        eco for eco in manifest.declared_ecosystems if not get_adapter(eco).coverage_applicable
    ]
    applies = len(inapplicable) < len(manifest.declared_ecosystems)
    for name in ("test", "coverage"):
        key = f"commands.{name}"
        value = manifest.get(key)
        shown = value or "unset"
        found = needs[name]
        if name == "coverage" and found and not applies:
            detail = (
                f"{shown}; not required: every declared adapter declares coverage "
                f"not applicable ({', '.join(inapplicable)}), so the gates that "
                f"read it have nothing to measure: {lanes_text(found)}"
            )
            rows.append((key, True, detail))
        elif not found:
            detail = f"{shown}; required by nothing: no lane carries a gate that reads its run"
            rows.append((key, True, detail))
        elif value:
            rows.append((key, True, f"{value}; required by {lanes_text(found)}"))
        else:
            detail = (
                f"unset; required by {lanes_text(found)}: those gates would have "
                f"nothing to run. Set {key}"
            )
            rows.append((key, False, detail))
    return rows


def armed_command_row(
    manifest: Manifest, name: str, gate: str, lanes: str
) -> tuple[str, bool, str]:
    """`doctor`'s row for a command its configuration arms (ADR-041 D1, D5):
    ``commands.build`` for ``build.passes``, ``commands.lint`` for
    ``lint.clean``. It names what arms ``gate`` and ``lanes``, the lanes whose
    landing reads it, and passes, set or not: an unarmed command is its
    gate's N/A."""
    from ..core.builds import arming

    rows = arming(manifest, name)
    primary = rows[0]
    shown = (
        f"{primary.command} ({primary.source})" if primary.command else "unset"
    )
    armed = [row.ecosystem for row in rows if row.armed]
    if armed:
        what = f"arms {gate} for {', '.join(armed)}"
    else:
        what = (
            f"arms nothing: {gate} runs a {name} only where commands.{name} "
            f"(commands.<ecosystem>.{name} for a further ecosystem) is set at the "
            f"repository, store or user level, never by an adapter default"
        )
    read = (
        f"read at the landing of {lanes}" if lanes
        else f"read by no lane: {gate} is off in every lane"
    )
    return (f"commands.{name}", True, f"{shown}; {what}; {read}")


def command_shape_row(manifest: Manifest) -> tuple[str, str, bool]:
    """`doctor`'s `command shape` row (ADR-017 ruling 13): ``(label, detail,
    warns)``, each misshapen command named with its key and what is wrong."""
    from ..core.questionnaire import command_problems

    problems = command_problems(manifest)
    if not problems:
        return "command shape", "every configured command is one line with its placeholders", False
    return (
        "command shape",
        "; ".join(f"{key} {problem}" for key, problem in problems),
        True,
    )


def user_defaults_summary(manifest: Manifest) -> str:
    """`doctor`'s row for the user level: each value it set, or that none did."""
    values = manifest.user_level_values()
    if not values:
        return "none: no value resolves from the user level"
    label = values[0][2].removeprefix("user:")
    return f"from {label}: " + "; ".join(f"{key} = {value!r}" for key, value, _ in values)


def _real_host_environments() -> list[dict] | None:
    """Every running ``claude``, its terminal and what it inherited; ``None``
    when the process table cannot be read."""
    from ..hosts import claude_code_launch as launch

    running = launch.running_claude_processes()
    if running is None:
        return None
    return [{"pid": pid, "tty": tty, "markers": launch.inherited_markers(pid)}
            for pid, tty in running]


def _doctor_host_environments() -> list[dict] | None:
    """What ``doctor``'s environment row judges: each live ``claude``'s own
    environment, never ``doctor``'s (IDEA_035). A seam, like
    ``_oracle_names_in_use``: the suite replaces it everywhere, so no test
    reads the process table or a real process's environment."""
    return _real_host_environments()


def _host_environment_check(found: list[dict] | None) -> tuple[str, bool, str, bool]:
    """``doctor``'s ``claude window environment`` row: ``(label, ok, detail, warn)``.

    It warns, naming each host by pid and terminal and the remedy, when a
    live ``claude`` inherited ``CLAUDE_CODE_CHILD_SESSION`` or
    ``COLORTERM=truecolor`` from Terminal.app; otherwise it passes. It never
    fails, so it never sets the exit code. A host whose environment could not
    be read is counted, not guessed.
    """
    from ..hosts.claude_code_launch import INHERITED_MARKERS, TRUECOLOR
    from ..oracle.signals import INHERITED_REMEDY

    label = "claude window environment"
    if found is None:
        return label, True, "the process table could not be read", False
    if not found:
        return label, True, "no live claude window", False

    def spelled(name: str) -> str:
        return f"{name}={TRUECOLOR}" if name == INHERITED_MARKERS[1] else name

    unread = sum(1 for host in found if host.get("markers") is None)
    tail = f"; {unread} could not be read" if unread else ""
    polluted = [host for host in found if host.get("markers")]
    if not polluted:
        names = " or ".join(spelled(name) for name in INHERITED_MARKERS)
        detail = (f"{_plural(len(found), 'live claude window')}; none inherited {names} "
                  f"from Terminal.app{tail}")
        return label, True, detail, False
    parts = [
        f"claude {host['pid']}" + (f" on {host['tty']}" if host.get("tty") else "")
        + " inherited " + ", ".join(spelled(name) for name in host["markers"])
        for host in polluted
    ]
    return (label, True,
            "; ".join(parts) + f" from Terminal.app: {INHERITED_REMEDY}{tail}", True)


def _oracle_watcher_build_check() -> list[tuple[str, bool, str]]:
    """``doctor``'s ``oracle watcher build`` row, while a watcher is writing.

    Fails when the watcher behind a fresh snapshot runs an older invariant
    than the installed one (BUG_089). Reads the snapshot; asks launchd nothing.
    """
    from ..oracle.build import stamp
    from ..oracle.home import oracle_home
    from ..oracle.watcher import snapshot_status

    build = _watcher_build(snapshot_status(oracle_home(), time.time()), stamp())
    if build["text"] is None:
        return []
    return [("oracle watcher build", not build["older"], build["text"])]


def _oracle_web_checks(warned: set[str]) -> list[tuple[str, bool, str]]:
    """``doctor``'s web rows, when the web page's agent is installed.

    Like the watcher's row, it reads files and asks launchd nothing: the
    plist, and the report the serving loop keeps, whose pid is checked alive.
    While that page runs, its ``oracle talk`` row names what it could not
    read with the Claude Code version (ADR-029 D59); it never fails, and its
    label joins ``warned`` when it has something to name.
    """
    from ..oracle.build import stamp
    from ..oracle.home import oracle_home
    from ..oracle.webservice import (
        cert_ok,
        cert_text,
        last_action_text,
        page_ok,
        page_text,
        talk_text,
        web_status,
    )
    from . import alerts_wiring

    interpreter = _oracle_web_installer().interpreter_check()
    if interpreter is None:
        return []
    status = web_status(oracle_home())
    devices = (
        _plural(status["devices"], "paired device") if status["devices"] is not None
        else f"devices unreadable: {status['devices_error']}"
    )
    detail = (f"{page_text(status)}; {devices}; "
              f"last action {last_action_text(status['last_action'])}")
    rows = [("oracle web interpreter",
             *_with_dependencies(interpreter, _oracle_web_installer().remedy)),
            ("oracle web page", page_ok(status), detail)]
    said = alerts_wiring.check(oracle_home())
    if said is not None:
        rows.append((alerts_wiring.ROW, True, said[0]))
        if said[1]:
            warned.add(alerts_wiring.ROW)
    build = _web_build(status, stamp())
    if build["text"] is not None:
        rows.append(("oracle web build", not build["older"], build["text"]))
    if status["certificate"] is not None:
        now = time.time()
        rows.append(("oracle web certificate", cert_ok(status, now), cert_text(status, now)))
    if status["running"]:
        detail, warn = talk_text(status)
        rows.append(("oracle talk", True, detail))
        if warn:
            warned.add("oracle talk")
    return [*rows, *_oracle_app_checks()]


def _oracle_app_checks() -> list[tuple[str, bool, str]]:
    """``doctor``'s rows for what the new app can do beyond being read (ADR-045):
    each registered feature's own, and writing a spoken answer down, an extra.
    None fails, since the app says itself what it cannot do; but a feature that
    is there and cannot be looked at is broken, and its row says so."""
    rows = []
    for name, feature in _ORACLE_FEATURES.items():
        if feature.checks is None:
            continue
        try:
            rows += feature.checks()
        except Exception as exc:  # noqa: BLE001 - said here, and the other rows are read
            rows.append((name, False, f"cannot be looked at: {type(exc).__name__}: {exc}"))
    return [*rows, ("oracle speech", True, _oracle_speech().status_text())]


def _config_home_row(manifest) -> tuple[str, str, bool] | None:
    """``config home`` (ADR-020 D5, as D11 amends it): where the
    configuration lives. It informs and never fails.

    In-repo, it reads committed (shared through the repository) or local
    (kept out of git, copied into each worktree), and warns on a manifest git
    neither tracks nor ignores, and on two homes: an in-repo manifest beside
    a store the user level or a pointer names for this repository. A store
    project's row names the store, that nothing of invariant's is committed,
    the route to share it, and "this machine only" with no store remote.
    """
    from ..core import git

    location = manifest.location
    if location.kind == "store":
        store = manifest.store
        detail = (
            f"store {store.name} at {store.root}: nothing of invariant's is "
            f"committed in the repository; a fresh clone or CI is unconfigured "
            f"until it links the store (invariant store clone); to share the "
            f"configuration: invariant store migrate --to repo"
        )
        if not git.remotes(store.root):
            detail += "; this machine only: the store has no remote"
        return "config home", detail, False
    if location.kind != "repo":
        return None
    tracking = manifest_tracking(location.tree, location.relpath)
    if tracking is None:
        return None
    rel = location.relpath
    second = _second_home(manifest)
    if second is not None:
        return "config home", (
            f"two homes: {rel} in the repository, and {second}; "
            f"Manifest.locate uses {rel}"
        ), True
    if tracking == "committed":
        return "config home", f"repo: {rel}, committed (shared through the repository)", False
    if tracking == "local":
        local = (
            f"repo: {rel}, local (kept out of git through .git/info/exclude; "
            f"session isolate copies it into each worktree)"
        )
        return "config home", local, False
    loose = (
        f"repo: {rel} is untracked and not ignored, so no session worktree holds "
        f"it; share it: git add {rel} and commit, or keep it on this machine: "
        f"echo {rel} >> .git/info/exclude"
    )
    return "config home", loose, True


def _second_home(manifest) -> str | None:
    """The other home of an in-repo project, said with how to retire it, or
    ``None`` (ADR-020 D5): a store the repository's pointer or the user
    level's link names for it. A half-landed ``store migrate`` is named as
    the cause when it is one."""
    from ..core.home import display_path, load_user_config
    from ..core.identity import repo_identity
    from ..core.storemigrate import marker_note
    from ..core.stores import find_store, read_pointer

    top = Path(manifest.root)
    try:
        user = load_user_config()
        link = find_store(top, repo_identity(top), read_pointer(top), user)
    except InvariantError as exc:
        return f"a store named for this repository that does not resolve ({exc})"
    if link is None or _is_data_store(manifest, link.root):
        return None
    named = (
        f"the repository's pointer, {link.root}" if link.via == "pointer"
        else f"repos.{link.key} in {display_path(user.path)}"
    )
    note = marker_note(manifest.state_root)
    if note is not None:
        return f"the store {link.root}, named by {named}; {note}"
    return (
        f"the store {link.root}, named by {named}; retire the one not in use: "
        f"remove that entry and this repository's block from the store, or "
        f"git rm {MANIFEST_RELPATH} once the store holds the configuration"
    )


def _is_data_store(manifest, root: Path) -> bool:
    """Whether the store at ``root`` is the in-repo project's data store, or
    the one a queue move under way is moving into (ADR-035 D5, D10): it holds
    data records, not the configuration, so it is no second home."""
    from ..core.storemigrate import read_marker

    def same(path) -> bool:
        return path is not None and Path(path).resolve() == Path(root).resolve()

    data = getattr(manifest, "data_store", None)
    if data is not None and same(data.root):
        return True
    marker = read_marker(manifest.state_root) or {}
    return bool(marker.get("records")) and same(marker.get("store"))


def _docs_folder_row(manifest) -> tuple[str, str, bool] | None:
    """``docs folder`` (ADR-020 D5, D8): present only where a ``conf.py`` in
    the repository, at or above the docs project's folder, would read it.
    It passes when every such ``conf.py`` excludes the folder, and warns,
    naming the ``exclude_patterns`` line to add, when one does not:
    invariant never edits it, and a store project's docs stay in the store
    until it is added (``store migrate --to repo`` refuses)."""
    from ..adapters.sphinx import conf_excludes
    from ..core.needs import docs_store_root, srcdir_of
    from ..core.storemigrate import conf_readers, confs_above

    srcdir = srcdir_of(manifest)
    if srcdir is None:
        return None
    base = docs_store_root(manifest) or Path(manifest.root)
    try:
        folder = Path(srcdir).resolve().relative_to(Path(base).resolve()).as_posix()
    except ValueError:
        return None
    if folder in ("", ".") or not confs_above(Path(manifest.root), folder):
        return None
    reasons: list[str] = []
    conf_readers(Path(manifest.root), folder, conf_excludes, reasons)
    if not reasons:
        return "docs folder", f"{folder}/ is excluded by every conf.py above it", False
    stays = (
        " Until then the docs stay in the store ('store migrate --to repo' refuses)."
        if manifest.store is not None
        else " Until then the content's build reads invariant's docs project."
    )
    return "docs folder", " ".join(reasons) + stays, True


def _report_checks(
    args, checks: list[tuple[str, bool, str]], warned: Collection[str] = ()
) -> int:
    """Print the rows; exit 1 if any fails. A warned row passes, shown as ``warn``."""

    def status(label: str, ok: bool) -> str:
        if not ok:
            return "FAIL"
        return "warn" if label in warned else "ok "

    lines = [f"  {status(label, ok)}  {label:<28} {detail}" for label, ok, detail in checks]
    failed = [c for c in checks if not c[1]]
    emit(
        args,
        {
            "checks": [
                {"check": c, "ok": o, "warn": o and c in warned, "detail": d}
                for c, o, d in checks
            ]
        },
        "\n".join(lines),
    )
    return 1 if failed else EXIT_OK


# -- agents ------------------------------------------------------------


#: The status line ``hooks statusline`` installs (ADR-027 ruling 10).
STATUSLINE_COMMAND = "invariant hook statusline"


def cmd_hooks_statusline(args) -> int:
    """Install the status line that records the plan's usage: opt-in, never a replace.

    Writes ``statusLine`` into the user's Claude Code ``settings.json``; one
    that is already there and is not this one is refused (exit 2), so the
    user's own status line is never lost. Nothing installs it otherwise.
    """
    from ..hosts.claude_code_telemetry import claude_home
    from ..hosts.claude_code_usage import install_statusline

    settings = claude_home() / "settings.json"
    try:
        outcome = install_statusline(settings, STATUSLINE_COMMAND)
    except InvariantError as exc:
        raise UsageError(str(exc)) from exc
    text = (f"status line installed in {settings}: `{STATUSLINE_COMMAND}` records the plan's "
            f"usage for the oracle's chain" if outcome == "installed"
            else f"the status line in {settings} is already `{STATUSLINE_COMMAND}`")
    return emit(args, {"outcome": outcome, "settings": str(settings),
                       "command": STATUSLINE_COMMAND}, text)


def _hook_statusline() -> int:
    """``invariant hook statusline``: record the plan's usage, print the status line.

    Claude Code runs it with its status-line JSON on stdin, anywhere, in a
    project or not, so no manifest is asked for. The reading is recorded in
    the oracle home as the host-neutral ``plan_usage`` fact; anything that
    goes wrong prints the line without a reading and exits 0, because a
    status line that fails shows the user an error on every refresh.
    """
    from ..hosts.claude_code_usage import reading_from_statusline, statusline_text
    from ..oracle.home import oracle_home
    from ..oracle.usage import record_usage

    fact = None
    try:
        raw = sys.stdin.read() if not sys.stdin.isatty() else ""
        payload = json.loads(raw) if raw.strip() else None
        fact = reading_from_statusline(payload, time.time())
        if fact is not None:
            record_usage(oracle_home(), fact, fact["read_at"])
    except (ValueError, InvariantError, OSError):
        pass
    print(statusline_text(fact))
    return EXIT_OK


def cmd_hooks_install(args) -> int:
    """Install and wire the hook shims, touching nothing else.

    Exists because the library gaining an event used to be unshippable to a
    project that already had one: the shim was absent, enforcement for that
    event was silently off, and `doctor`'s only repair was `init --force`,
    which rewrites the manifest and discards every considered downgrade the
    project had recorded.
    """
    from ..hosts.claude_code import ClaudeCodeHost

    ctx = Context()
    host = ClaudeCodeHost(ctx.manifest.root, manifest=ctx.manifest)
    written = host.install_hooks()
    plan = host.wiring_plan(host.hooks_location)
    settings = plan.settings.relative_to(plan.root).as_posix()
    return emit(
        args,
        {"installed": written, "location": plan.location, "settings": settings},
        "hook shims: " + (", ".join(written) if written else "all already current")
        + f"\n  wired in {settings} (records.hooks: {plan.location})"
        + (
            ""
            if plan.committed
            else "\n  each path listed in .git/info/exclude; 'invariant uninstall' "
            "takes exactly this back out"
        )
        + "\n  verify they actually RUN: invariant doctor",
    )


def cmd_uninstall(args) -> int:
    """Remove what `init` installed, and say what is being left behind.

    The right to stop using a tool is part of the operator's authority over
    their own project, and it was the part this library made hardest: adoption
    is one command, withdrawal was hand surgery over a settings file the
    library had merged itself into. A tool that is easy to adopt and awkward to
    remove is asking for a trust it has not earned yet (IDEA_004).
    """
    from ..hosts.claude_code import ClaudeCodeHost

    ctx = Context(required=False)
    loaded = ctx.manifest.path.is_file() or ctx.manifest.store is not None
    root = ctx.manifest.root if loaded else ctx.cwd
    host = ClaudeCodeHost(root, manifest=ctx.manifest if loaded else None)

    plan = host.plan_uninstall(
        remove_assets=args.remove_assets, remove_manifest=args.remove_manifest
    )
    if not args.dry_run:
        host.uninstall(
            remove_assets=args.remove_assets, remove_manifest=args.remove_manifest
        )

    verb = "would remove" if args.dry_run else "removed"
    lines = [f"{verb} {len(plan['shims'])} hook shim(s) from .claude/hooks/"]
    lines += [f"    {p.name}" for p in plan["shims"]]
    lines.append(
        f"{verb} invariant's entries from .claude/settings.json"
        + (f"  ({', '.join(plan['wired'])})" if plan["wired"] else "")
        + "  — yours are untouched"
    )
    if plan["assets"]:
        lines.append(f"{verb} {len(plan['assets'])} library asset(s)")
    for label in plan["protected"]:
        lines.append(f"  kept    {label} (edited locally — your work, not ours)")
    if plan["manifest"] is not None:
        lines.append(f"{verb} {plan['manifest'].name}")
    local = plan["local"]
    if local is not None:
        # The local wiring's receipt (ADR-014 D11): exactly what it added.
        if local["settings"]:
            lines.append(
                f"{verb} invariant's entries from {local['settings']}"
                + (f"  ({', '.join(local['wired'])})" if local["wired"] else "")
                + "  — yours are untouched"
            )
        lines.append(f"{verb} {len(local['files'])} local file(s) invariant wrote")
        lines += [f"    {rel}" for rel in local["files"]]
        if local["exclude"]:
            lines.append(
                f"{verb} invariant's {len(local['exclude'])} line(s) from .git/info/exclude"
            )
        for rel in local["edited"]:
            lines.append(
                f"  kept    {rel} (edited since it was installed — your work; its "
                f"exclude line stays)"
            )

    # Named, always. What survives is the operator's data, and a removal that
    # does not say what it left behind invites the reader to assume it took
    # everything — which is the opposite of the guarantee being made.
    lines.append("leaves")
    if plan["manifest"] is None:
        lines.append("    .claude/invariant.yaml            (--remove-manifest to drop it)")
    if not args.remove_assets:
        local_agents = local is not None and any(
            rel.startswith(".claude/agents/") for rel in local["files"]
        )
        lines.append(
            "    .claude/commands/, skills/ and any committed agents  (--remove-assets "
            "to drop them)"
            if local_agents
            else "    .claude/agents/, commands/, skills/  (--remove-assets to drop them)"
        )
    lines.append("    the state directory, with its session records")
    lines.append("    work items, memories and architecture docs")
    if not args.dry_run:
        lines.append("run 'invariant init' to come back; nothing above was destroyed")

    return emit(
        args,
        {
            "dry_run": args.dry_run,
            "shims": [str(p) for p in plan["shims"]],
            "wired": plan["wired"],
            "assets": [str(p) for p in plan["assets"]],
            "kept": plan["protected"],
            "manifest": str(plan["manifest"]) if plan["manifest"] else None,
            "local": plan["local"],
        },
        "\n".join(lines),
    )


def _asset_host(ctx: Context, verb: str):
    """The host adapter the project's ``host.kind`` names, for an asset command.

    Asset files are a host's own format and live where that host reads them,
    so the commands that write and list them ask the manifest which host that
    is rather than assuming one. Claude Code is the only adapter in this
    release; any other kind is refused by name, before anything is read or
    written.
    """
    from ..hosts.claude_code import ClaudeCodeHost

    kind = ctx.manifest.get("host.kind")
    if kind == "claude_code":
        return ClaudeCodeHost(ctx.manifest.root, manifest=ctx.manifest)
    raise UsageError(
        f"{verb} works through a host adapter, and this project's host.kind is "
        f"{kind!r}, which has none in this release; 'claude_code' is the only one"
    )


def cmd_assets_list(args) -> int:
    """Every host asset, what kind it is, whether it loads, and who owns it."""
    from ..hosts import assets as A

    ctx = Context()
    host = _asset_host(ctx, "assets list")
    roles = ctx.manifest.get("agents.roles") or {}
    role_of = {a: role for role, agents in roles.items() for a in (agents or [])}

    rows = []
    for kind in A.KINDS:
        if args.kind and kind.name != args.kind:
            continue
        for path in kind.paths(host.claude_dir):
            identity = kind.identity(path)
            text = path.read_text(encoding="utf-8")
            problem = A.loadability_problem(kind, text, identity)
            rows.append(
                {
                    "kind": kind.name,
                    "name": identity,
                    "status": f"UNLOADABLE — {problem}" if problem else "loadable",
                    # Ownership, because a project's own file is not drift and
                    # must never be reported as such.
                    "owner": "library" if A.is_managed(text) else "project",
                    "role": role_of.get(identity, ""),
                }
            )

    width = max((len(r["name"]) for r in rows), default=1)
    text = "\n".join(
        f"  {r['kind']:<8} {r['name']:<{width}}  {r['status']:<12} [{r['owner']}]"
        + (f"  ({r['role']} role)" if r["role"] else "")
        for r in rows
    )
    return emit(args, {"assets": rows}, text or "  (none installed)")


def cmd_assets_install(args) -> int:
    """Reinstall library-shipped assets and nothing else.

    Separate from ``init`` deliberately: ``init --force`` rewrites the manifest,
    so routing a repair through it would trade a broken asset file for a
    discarded enforcement configuration.
    """
    ctx = Context()
    host = _asset_host(ctx, "assets install")

    if args.dry_run:
        plan = host.plan_assets(only=args.kind, overwrite_local=args.overwrite_local)
        lines = [f"would install into {host.claude_dir}:"]
        for step in plan:
            verb = "install" if step.write else "SKIP   "
            lines.append(
                f"  {verb} {step.kind}:{step.identity} ({step.state})" + _because(step.why)
            )
        if any(not step.write for step in plan):
            lines.append(_OVERWRITE_LOCAL_HINT)
        if any(not step.write and step.kind == "agent" for step in plan):
            lines.append(_OVERLAY_HINT)
        return emit(
            args,
            {
                "dry_run": True,
                "plan": [
                    {
                        "kind": s.kind,
                        "identity": s.identity,
                        "state": s.state,
                        "write": s.write,
                        "target": str(s.target),
                        "changed": s.why,
                    }
                    for s in plan
                ],
            },
            "\n".join(lines),
        )

    result = host.install_assets(only=args.kind, overwrite_local=args.overwrite_local)
    failures = [
        (label, detail)
        for label, ok, detail in host.asset_checks()
        if not ok and "loadable" in label
    ]
    changed = dict(result.changed)
    lines = [f"installed {len(result.installed)} asset(s)"]
    lines += [f"  {i}" + _because(changed.get(i)) for i in result.installed]
    # Named, never counted. The whole defect was an install that reported a
    # tidy total while a file it had flattened went unmentioned; a skip nobody
    # can see is the same fault with the opposite sign.
    for label, why in result.skipped:
        lines.append(f"  skipped {label} ({why})")
    if result.skipped:
        lines.append(_OVERWRITE_LOCAL_HINT)
    if any(label.startswith("agent:") for label, _ in result.skipped):
        lines.append(_OVERLAY_HINT)
    for label, detail in failures:
        lines.append(f"  STILL BROKEN — {label}: {detail}")
    if not failures:
        lines.append("  reload the host's configuration for it to pick them up")
    emit(
        args,
        {
            "installed": result.installed,
            "changed": changed,
            "skipped": [{"asset": a, "why": w} for a, w in result.skipped],
            "loadable": not failures,
        },
        "\n".join(lines),
    )
    return EXIT_OK if not failures else 1


def cmd_agents_list(args) -> int:
    """What is installed, whether the host can load it, and who owns which role."""
    from ..hosts import assets as A

    ctx = Context()
    host = _asset_host(ctx, "agents list")
    roles = ctx.manifest.get("agents.roles") or {}
    role_of = {a: role for role, agents in roles.items() for a in (agents or [])}

    rows = []
    for step in host.plan_assets(only="agent"):
        if step.state == A.ABSENT:
            status = "NOT INSTALLED"
        else:
            problem = A.loadability_problem(
                A.BY_NAME["agent"],
                step.target.read_text(encoding="utf-8"),
                step.identity,
            )
            status = f"UNLOADABLE — {problem}" if problem else "loadable"
        hint = host.tier_hint(host.agent_source(step.identity))
        rows.append(
            {
                "agent": step.identity,
                "status": status,
                "role": role_of.get(step.identity, ""),
                "tier": hint.tier,
                "tier_from": hint.origin,
                "mapped": hint.value,
            }
        )

    width = max((len(r["agent"]) for r in rows), default=1)
    text = "\n".join(
        f"  {r['agent']:<{width}}  {r['status']}"
        + (f"   [{r['role']} role]" if r["role"] else "")
        + f"   {_tier_text(r)}"
        for r in rows
    )
    return emit(args, {"agents": rows}, text or "  (none shipped)")


def _tier_text(row: dict) -> str:
    """An `agents list` row's tier, where it came from and what it maps to."""
    if not row["tier"]:
        return "no tier"
    named = f"tier {row['tier']} ({row['tier_from']})"
    return f"{named} -> {row['mapped']}" if row["mapped"] else f"{named}, not mapped"


def cmd_agents_show(args) -> int:
    """One library agent as the host would install it, and nothing written.

    The text is the renderer's, from the neutral source and the tier hint this
    project resolves, without the marker an install adds. ``--sections`` lists
    the source's section anchors instead, the ids an overlay can target (ADR-012 D8).
    """
    ctx = Context()
    host = _asset_host(ctx, "agents show")
    source: AgentSource = host.agent_source(args.name)
    if args.sections:
        ids = list(source.section_ids())
        return emit(args, {"agent": args.name, "sections": ids}, "\n".join(ids))
    text = host.render(source)
    # `emit` ends what it prints with a newline, so the text's own last one is
    # left to it: the output is the rendered bytes, fit to redirect and diff.
    return emit(args, {"agent": args.name, "text": text}, text.removesuffix("\n"))


def cmd_agents_install(args) -> int:
    """Reinstall the library agents and nothing else.

    Kept separate from ``init`` deliberately. ``init --force`` rewrites the
    manifest, so pointing an agent repair at it would trade a broken agent file
    for a discarded enforcement configuration — a worse loss than the fault
    being repaired.

    It reads the same install plan as ``assets install``, narrowed to agents.
    It once classified each target itself and wrote through a second writer,
    so the two commands could only agree by keeping two copies in step.
    """
    from ..hosts.claude_code import CHECK_AGENTS_LOADABLE

    ctx = Context()
    host = _asset_host(ctx, "agents install")
    agents_dir = host.claude_dir / "agents"

    if args.dry_run:
        plan = host.plan_assets(only="agent", overwrite_local=args.overwrite_local)
        lines = [f"would install into {agents_dir}:"]
        for step in plan:
            verb = "install  " if step.write else "SKIP     "
            lines.append(f"  {verb} {step.identity} ({step.state})" + _because(step.why))
        if any(not step.write for step in plan):
            lines.append(_OVERWRITE_LOCAL_HINT)
            lines.append(_OVERLAY_HINT)
        return emit(
            args,
            {
                "would_install": [s.identity for s in plan if s.write],
                "would_skip": [s.identity for s in plan if not s.write],
                "into": str(agents_dir),
                # Each agent's state and the input that moved, as `assets
                # install --dry-run` carries them: the plan
                # `agents.rendered_current` reads.
                "plan": [
                    {
                        "identity": s.identity,
                        "state": s.state,
                        "write": s.write,
                        "changed": s.why,
                    }
                    for s in plan
                ],
            },
            "\n".join(lines),
        )

    result = host.install_assets(only="agent", overwrite_local=args.overwrite_local)
    installed = [label.partition(":")[2] for label in result.installed]
    skipped = [(label.partition(":")[2], why) for label, why in result.skipped]

    checks = {
        label: (ok, detail)
        for label, ok, detail in host.asset_checks(
            only="agent", repair="invariant agents install"
        )
    }
    ok, detail = checks[CHECK_AGENTS_LOADABLE]
    changed = {label.partition(":")[2]: why for label, why in result.changed}
    lines = [f"installed {len(installed)} agent(s) into {agents_dir}"]
    # Which input moved, for each stale copy rewritten: the library, the
    # overlay or the renderer (the A6 ruling 1).
    lines += [f"  updated {name}" + _because(why) for name, why in changed.items()]
    lines += [f"  skipped {name} ({why})" for name, why in skipped]
    if skipped:
        lines.append(_OVERWRITE_LOCAL_HINT)
        lines.append(_OVERLAY_HINT)
    lines.append(f"  {detail}")
    if ok:
        lines.append("  reload the host's configuration for it to pick them up")
    emit(
        args,
        {
            "installed": installed,
            "changed": changed,
            "skipped": [name for name, _ in skipped],
            "loadable": ok,
        },
        "\n".join(lines),
    )
    return EXIT_OK if ok else 1


def cmd_config_show(args) -> int:
    from ..core import settings
    from .commands import config as config_plugin
    from .setting_wiring import standing_of

    ctx = Context()
    manifest = ctx.manifest
    link = manifest.data_store
    return config_plugin.show_command(
        args, manifest, lambda: standing_of(manifest), emit, {
            "config": manifest.data,
            "provenance": manifest.provenance,
            "data_store": None if link is None else str(link.root),
            "unavailable_records": dict(manifest.unavailable_records),
        }, data_store_line(manifest),
        known=lambda key: settings.catalogue().find(key) is not None, usage=UsageError)


def cmd_config_set(args) -> int:
    """Change one setting (ADR-045 I17): the `config` plug-in plans, asks and
    writes; this hands it the projects, the terminal and the passkey's way."""
    from ..core import settings
    from ..core.settings_values import read
    from ..domains.settings import Granted, NotAllowed, Settings, Wanted, today
    from . import setting_wiring as wiring
    from .commands import config as config_plugin

    def places(args, mac):
        return wiring.places_for(
            args, mac, committer=CheckoutCommitter, registered=lambda: _project_index().list(),
            admit=None if mac or args.project or args.all_projects or args.level == "user"
            else _store_policy_writes(Context()))

    return config_plugin.set_command(args, config_plugin.Ports(
        places=places, use=Settings(), find=settings.find,
        read=lambda found, text: read(found, text, wiring.facts_of(None)), wanted=Wanted,
        granted=lambda by, reason: Granted(by, today(), reason), refused=NotAllowed,
        usage=UsageError,
        terminal=lambda args: not getattr(args, "json", False) and _stdin_is_terminal(),
        ask=lambda question: input(question),
        signed=lambda to, reason: wiring.by_signature(
            to, reason, announce=_signing_announce, clock=_signing_clock, sleep=_signing_sleep),
        emit=emit, colours=lambda: sys.stdout.isatty() and "NO_COLOR" not in os.environ))


def data_store_line(manifest: Manifest) -> str | None:
    """``config show``'s line for an in-repo project's data store (ADR-035
    D5): its path and the link that named it, or why it is not on this
    machine; ``None`` when the manifest names no data store."""
    link = manifest.data_store
    if link is not None:
        return f"data store: {link.root} (linked for {link.key} from the user level)"
    if not manifest.unavailable_records:
        return None
    return "data store: not on this machine: " + _unavailable_text(manifest)


def _unavailable_text(manifest: Manifest) -> str:
    return "; ".join(
        f"{record}: {reason}" for record, reason in manifest.unavailable_records.items()
    )


# -- store (ADR-014 D2, D4) ---------------------------------------------


def _store_repo(start: Path | None = None, *, data_store: bool = False) -> Path:
    """The main checkout of the repository ``start`` (the working directory
    by default) lies in.

    A store is linked to a repository's identity, which every worktree
    shares, so the main checkout names it: its directory is the repo form of
    a store's name when there is no remote (ruling 14). An in-repo project is
    refused, except, with ``data_store``, one whose manifest places a record
    in a data store, read as written so a wrong link can be replaced
    (ADR-035 D5, D12).
    """
    from ..core import git

    cwd = Path(start or Path.cwd())
    top = git.toplevel(cwd)
    if top is None:
        raise UsageError(
            "not inside a git repository: a store is linked to a git "
            "repository's identity"
        )
    main = git.main_checkout(cwd) or top
    for root in {top, main}:
        path = root / MANIFEST_RELPATH
        if not path.is_file():
            continue
        if data_store and data_store_records(read_in_repo(path)):
            continue
        raise UsageError(
            f"{root} is an in-repo project ({MANIFEST_RELPATH}). Moving its "
            f"records to a store is 'invariant store migrate --to store'; 'invariant "
            f"store link' links an in-repo project's data store only when its "
            f"manifest places a record of DATA_STORE_RECORDS "
            f"({', '.join(DATA_STORE_RECORDS)}) in one (ADR-035 D4)."
        )
    return main


def _linked_lines(linked) -> list[str]:
    from ..core.home import display_path, user_config_path

    identity = linked.identity
    return [
        f"linked {linked.key} ({identity.source}) -> {linked.store}",
        f"  invariant.id {identity.local_id} in the repository's local git config",
        f"  repos entry in {display_path(user_config_path())}",
    ]


def cmd_store_init(args) -> int:
    from ..core.stores import init_store
    from .setting_wiring import wrote_in_mac_file

    created = init_store(_store_repo(), Path(args.path) if args.path else None)
    wrote_in_mac_file("repos")
    lines = [f"created store {created.store}"]
    if created.note:
        lines.append(f"  {created.note}")
    lines += _linked_lines(created.linked)
    lines += _indented(_ensure_store_hooks(created.store))
    lines.append(
        "The store's invariant.yaml is not committed: review it and commit it "
        "in the store."
    )
    return emit(
        args,
        {
            "store": str(created.store),
            "note": created.note,
            "identity": created.linked.key,
            "local_id": created.linked.identity.local_id,
        },
        "\n".join(lines),
    )


def cmd_store_link(args) -> int:
    from ..core.stores import link_repo, update_link
    from .setting_wiring import wrote_in_mac_file

    repo = _store_repo(data_store=True)
    if args.update:
        linked = update_link(repo)
        wrote_in_mac_file("repos")
        lines = [f"re-keyed the link onto the origin {linked.key} -> {linked.store}"]
    elif not args.path:
        raise UsageError("store link needs the store's path, or --update")
    else:
        linked = link_repo(repo, Path(args.path))
        wrote_in_mac_file("repos")
        lines = _linked_lines(linked)
        if not linked.added:
            lines.insert(0, "already linked; the entry, ID and index are current")
    lines += _indented(_ensure_store_hooks(linked.store))
    return emit(
        args,
        {"store": str(linked.store), "identity": linked.key, "added": linked.added},
        "\n".join(lines),
    )


def cmd_store_status(args) -> int:
    """Is this a repository linked to a store? Exit 0 when it is, else 1.

    ``--quiet`` prints nothing and only answers, for a guard to run first
    (ADR-014 D11: a user-level agent stops unless this passes).
    """
    try:
        manifest = Manifest.locate(Path.cwd(), required=False)
    except ManifestError as exc:
        reason = f"not linked: {exc}"
        manifest = None
    else:
        reason = None
        if not manifest.located:
            reason = "not linked: no invariant project here"
        elif manifest.store is None:
            reason = (
                "not linked: an in-repo project, whose records live in the repository"
                if manifest.path.name == MANIFEST_RELPATH.name
                and manifest.path.parent.name == MANIFEST_RELPATH.parent.name
                else f"not linked: {manifest.path} names no store"
            )
    if reason is not None or manifest is None or manifest.store is None:
        if not args.quiet:
            if getattr(args, "json", False):
                print(json.dumps({"linked": False, "reason": reason}, indent=2, sort_keys=True))
            else:
                print(reason)
        return 1
    if args.quiet:
        return EXIT_OK
    link = manifest.store
    identity = link.identity
    stored = sorted(k for k, v in manifest.data["records"].items() if v == "store")
    lines = [
        f"repository  {manifest.root}",
        (
            f"identity    {identity.key} ({identity.source})"
            + (f", local ID {identity.local_id}" if identity.local_id else "")
        ),
        f"store       {link.name} at {link.root} (named by the {link.via} level)",
        f"listed as   {link.key} under store.repos",
        "records     "
        + (", ".join(stored) + " in the store" if stored else "all in the repository"),
    ]
    if link.mismatch:
        lines.append(
            f"note        the origin {identity.origin} is not the linked key; "
            f"run 'invariant store link --update'"
        )
    return emit(
        args,
        {
            "linked": True,
            "repository": str(manifest.root),
            "identity": identity.key,
            "source": identity.source,
            "store": str(link.root),
            "via": link.via,
            "key": link.key,
            "records": stored,
            "mismatch": link.mismatch,
        },
        "\n".join(lines),
    )


def data_store_row(manifest: Manifest) -> tuple[str, bool, str, bool] | None:
    """`doctor`'s `data store` row (ADR-035 D5, D11, D12): (label, ok, detail,
    warns), or ``None`` when the manifest names no data store.

    It never fails, since a store that does not load is `manifest valid`'s.
    It warns on a store not on this machine, a privacy hook missing and a
    record path git reports changed; with no remote it says the records live
    on this machine only, which ruling 3 chose, without warning.
    """
    label = "data store"
    link = manifest.data_store
    if link is None:
        if not manifest.unavailable_records:
            return None
        return label, True, "not on this machine: " + _unavailable_text(manifest), True
    from ..core import git, storescan

    held = [r for r in DATA_STORE_RECORDS if manifest.get(f"records.{r}") == "store"]
    names = ", ".join(held)
    parts = [f"{link.root}, listing {link.key}"]
    warns = False
    hooks = storescan.hooks_state(link.root)
    if hooks is None:
        parts.append("hooks installed")
    else:
        parts.append(f"{hooks}; 'invariant store link {link.root}' installs them")
        warns = True
    rels = [
        Path(str(value)).relative_to(link.root).as_posix()
        for record in held
        for key in RECORD_PATH_KEYS[record]
        if (value := manifest.get(key))
    ]
    changed = git.changed_under(link.root, rels)
    if changed is None:
        parts.append(f"git cannot read the status of the {names} path")
        warns = True
    elif changed:
        parts.append(f"uncommitted: {', '.join(changed)}")
        warns = True
    else:
        parts.append(f"{names} path clean")
    remotes = git.remotes(link.root)
    if remotes:
        parts.append(f"remote {', '.join(remotes)}")
    else:
        parts.append(f"no remote: the {names} lives on this machine only")
    return label, True, "; ".join(parts), warns


def store_identity_row(manifest: Manifest) -> tuple[str, bool, str, bool] | None:
    """`doctor`'s row for a store project's identity (ADR-014 D4), with
    whether it warns; ``None`` for a project with no store."""
    link = manifest.store
    if link is None:
        return None
    identity = link.identity
    if link.mismatch:
        return (
            "repo identity",
            True,
            (
                f"the origin {identity.origin} is not linked; this repository is "
                f"linked as {link.key}, so a remote was added after the link. Run "
                f"'invariant store link --update' to key the link on the origin"
            ),
            True,
        )
    return (
        "repo identity",
        True,
        (
            f"{identity.key} ({identity.source}), store {link.name} at {link.root}, "
            f"named by the {link.via} level"
        ),
        False,
    )


# -- a store's sync (ADR-014 D7) ------------------------------------------


def _pull_store(
    manifest: Manifest,
    *,
    explicit: bool = False,
    replay: bool = False,
    held: Sequence[str] = (),
):
    """Pull the project's store as ``sync`` says, or ``None`` when nothing ran.

    Never from a hook: a hook must never wait on the network (D7). An
    in-repo project has no store, and a store with pull at start off is not
    pulled implicitly.
    """
    if manifest.store is None:
        return None
    from ..core import storesync

    out = storesync.pull(
        manifest.store.root,
        storesync.settings(manifest),
        explicit=explicit,
        replay=replay,
        held=held,
    )
    return None if out.state == "off" else out


def _pull_first(ctx: Context, stopped: str):
    """The pull session start, resume and ``docs lock`` run before anything
    else (D7). A pull that must stop (diverged, offline under ``sync.offline:
    stop``, a fast-forward over uncommitted changes) refuses the command with
    ``stopped`` saying what did not happen."""
    pull = _pull_store(ctx.manifest)
    if pull is not None and pull.stops:
        raise UsageError("\n".join([*pull.lines(), stopped]))
    return pull


def _pull_lines(pull) -> list[str]:
    return [] if pull is None else [f"  {line}" for line in pull.lines()]


def _record_pull(ctx: Context, session_id: str, pull) -> None:
    """Note how the store's pull went. A note beside a step that is done or about
    to be taken, so a session record that is busy stops neither (BUG_108)."""
    if pull is not None:
        with contextlib.suppress(LockTimeout):
            ctx.sessions.record_store_pull(session_id, pull.record)


def _stdin_is_terminal() -> bool:
    try:
        return sys.stdin.isatty()
    except (AttributeError, ValueError):
        return False


def cmd_store_pull(args) -> int:
    """Pull the project's store now, ``--replay`` replaying past a divergence (D7)."""
    ctx = Context(session_id=args.id)
    if ctx.manifest.store is None:
        raise UsageError(
            "this project keeps its records in its repository (an in-repo "
            "project), so it has no store to pull"
        )
    held = []
    if args.replay:
        held = [f"{row['unit']} (session {row['holder']})" for row in ctx.sessions.docs_units()]
    pull = _pull_store(ctx.manifest, explicit=True, replay=args.replay, held=held)
    session = ctx.current_session()
    if session is not None:
        _record_pull(ctx, session.id, pull)
    emit(args, pull.to_dict(), "\n".join(pull.lines()))
    return 1 if pull.stops else EXIT_OK


def cmd_store_clone(args) -> int:
    """The first clone of a store on this machine (D7, ruling 18).

    Cloned into a staging directory, shown (every command the store declares,
    with its provenance label, the lanes and the repos it serves), and moved
    into place and registered only once the operator confirms. Declined, the
    staging copy is removed and nothing is registered.
    """
    import secrets
    import shutil

    from ..core import git as gitq
    from ..core import storesync
    from ..core.home import invariant_home, load_user_config
    from ..core.stores import STORES_DIR, register_repos
    from .setting_wiring import wrote_in_mac_file

    remote = args.remote.strip()
    if args.path:
        target = Path(args.path).expanduser().resolve()
        if target.exists() and (not target.is_dir() or any(target.iterdir())):
            raise UsageError(f"{target} already exists and is not empty; nothing was cloned")
    else:
        parent = invariant_home() / STORES_DIR
        naming = load_user_config().store_naming
        names = [storesync.clone_name(remote, naming)]
        if naming == "repo":
            names.append(storesync.clone_name(remote, "url"))
        free = [parent / name for name in dict.fromkeys(names) if not (parent / name).exists()]
        if not free:
            raise UsageError(
                f"{', '.join(str(parent / n) for n in dict.fromkeys(names))} already "
                f"exist; pass --path to clone the store elsewhere. Nothing was cloned."
            )
        target = free[0]
    target.parent.mkdir(parents=True, exist_ok=True)
    staging = target.parent / f".clone-{secrets.token_hex(4)}"
    try:
        cloned, said = gitq.clone(remote, staging, args.timeout)
        if not cloned:
            raise UsageError(f"could not clone {remote}: {said}. Nothing was registered.")
        try:
            found = storesync.declared(staging, target.name)
            register_repos(found.repos, target, dry_run=True)
        except ManifestError as exc:
            raise UsageError(f"{exc}. Nothing was registered.") from exc
        lines = [f"store {remote}, to be cloned into {target}", "  commands it declares:"]
        lines += [f"    {key} = {value}  ({label})" for key, value, label in found.commands] or [
            "    none"
        ]
        lines.append("  lanes it names (methodology.extra_machines):")
        lines += [f"    {lane}  ({label})" for lane, label in found.lanes] or ["    none"]
        lines.append("  repositories it serves, to be registered in the user config:")
        lines += [f"    {key}" for key in found.repos] or ["    none"]
        payload = {
            "remote": remote,
            "store": str(target),
            "commands": [
                {"key": k, "command": v, "label": label} for k, v, label in found.commands
            ],
            "lanes": [{"lane": lane, "label": label} for lane, label in found.lanes],
            "repos": found.repos,
        }
        asked = False
        if args.yes:
            confirmed = True
        elif _stdin_is_terminal() and not getattr(args, "json", False):
            asked = True
            print("\n".join(lines))
            lines = []
            answer = input("Clone it into place and register these repositories? [y/N] ")
            confirmed = answer.strip().lower() in ("y", "yes")
        else:
            confirmed = False
        if not confirmed:
            lines.append(
                "declined: the staging copy is removed and nothing is registered"
                + ("" if asked else " (pass --yes to confirm without a terminal)")
            )
            emit(args, {**payload, "registered": [], "cloned": False}, "\n".join(lines))
            return 1
        staging.rename(target)
        added = register_repos(found.repos, target)
        wrote_in_mac_file("repos")
        lines += _ensure_store_hooks(target)
    finally:
        if staging.exists():
            shutil.rmtree(staging, ignore_errors=True)
    lines.append(f"cloned into {target}; registered {', '.join(added) or 'nothing new'}")
    lines.append("Later pulls are automatic at session start, resume and docs lock (sync).")
    return emit(args, {**payload, "registered": added, "cloned": True}, "\n".join(lines))


# -- a store's privacy screen (ADR-014 D8) ---------------------------------


def _screen_build() -> tuple[str, str]:
    """The interpreter, and the directory holding this build's package, that
    a store's hooks run: the build that installed them."""
    import invariant

    return os.path.abspath(sys.executable), str(Path(invariant.__file__).resolve().parent.parent)


def _ensure_store_hooks(root: Path) -> list[str]:
    """Install or repair the store's privacy hooks; what changed, or why not."""
    from ..core import storescan

    python, source = _screen_build()
    done = storescan.install_hooks(Path(root), python, source)
    name = Path(root).name
    lines = []
    if done.written:
        lines.append(f"store {name}: privacy hooks installed ({', '.join(done.written)})")
    if done.problem:
        lines.append(f"store {name}: privacy hooks not installed: {done.problem}")
    return lines


def cmd_store_push(args) -> int:
    """Publish the store once every outgoing commit passes its screen (D8).

    Run from a repository linked to a store, or from inside the store itself,
    where no repository's configuration resolves and the store's own level
    gives the ``sync`` settings.
    """
    from ..core import storesync
    from ..core.stores import read_store_manifest, store_root_of

    root = store_root_of(Path.cwd())
    if root is not None:
        top, _repos = read_store_manifest(root)
        sync = storesync.settings_of(top.get("sync") or {})
    else:
        ctx = Context()
        if ctx.manifest.store is None:
            raise UsageError(
                "this project keeps its records in its repository (an in-repo "
                "project), so it has no store to push"
            )
        root, sync = ctx.manifest.store.root, storesync.settings(ctx.manifest)
    notes = _ensure_store_hooks(root)
    out = storesync.push(root, sync, store_attribution_trailers(root))
    emit(args, out.to_dict(), "\n".join([*notes, *out.lines()]))
    return EXIT_OK if out.published else 1


def cmd_store_migrate(args) -> int:
    """Move a project between its repository and a store (ADR-014 D12,
    increments 7a and 7b; ADR-020 D3). Refused, exit 2, with nothing written."""
    from . import migrate

    migrate.refuse_records(args)
    if args.records:
        payload, text = migrate.queue_to_store(args)
    elif args.to == "repo":
        payload, text = migrate.to_repo(args)
    else:
        payload, text = migrate.to_store(args)
    return emit(args, payload, text)


def cmd_store_hook(args) -> int:
    """The store's privacy screen as its git hooks run it (D8).

    Quiet when clean. A finding, or anything in scope it cannot read, exits 1
    naming each finding redacted on stderr, which refuses the commit or push.
    """
    from ..core import git as gitq
    from ..core import storescan

    root = gitq.toplevel(Path.cwd())
    if root is None:
        print("invariant: the store's privacy screen ran outside a git repository",
              file=sys.stderr)
        return 1
    trailers = store_attribution_trailers(root)
    if args.name == "pre-push":
        remote = args.args[0] if args.args else "origin"
        commits, screened = storescan.pre_push(root, remote, sys.stdin.read(), trailers)
        what = f"push of {len(commits)} commit(s)"
    elif storescan.relaxation(root).honoured:
        return EXIT_OK
    elif args.name == "pre-commit":
        screened, what = storescan.scan_staged(root), "commit"
    else:
        what = "commit message"
        try:
            # Bytes, so no newline translation turns a lone carriage return
            # into a line break git does not make (ADR-024 D2).
            raw = Path(args.args[0]).read_bytes()
        except (IndexError, OSError) as exc:
            screened = storescan.Screened(problem=f"the message could not be read ({exc})")
        else:
            text = raw.decode("utf-8", errors="replace")
            screened = storescan.scan_message(root, text, trailers=trailers)
    if screened.clean:
        return EXIT_OK
    head = (
        f"invariant: the store's privacy screen refused this {what} (ADR-014 D8). "
        f"Read with the store's own privacy block:"
    )
    lines = [head, *screened.lines()]
    if args.name != "pre-push":
        lines.append(
            "  Remove it and commit again. --no-verify skips the commit hooks; "
            "every push screens each commit anyway."
        )
    print("\n".join(lines), file=sys.stderr)
    return 1


def store_privacy_row(manifest: Manifest) -> tuple[str, bool, str, bool] | None:
    """`doctor`'s row for a store's privacy screen (D8), with whether it
    warns; ``None`` for a project with no store."""
    link = manifest.store
    if link is None:
        return None
    from ..core import storescan
    from ..core.stores import STORE_MANIFEST

    label = "store privacy"
    relax = storescan.relaxation(link.root)
    if relax.declared and relax.remotes:
        detail = (
            f"privacy.store.scan: false is ignored: the store has a remote "
            f"({', '.join(relax.remotes)}), so every commit is screened and every "
            f"push scans the whole history: remove the key from "
            f"{link.root / STORE_MANIFEST}"
        )
        return label, False, detail, False
    problem = storescan.hooks_state(link.root)
    if problem is not None:
        detail = (
            f"{problem}; 'invariant session start' or 'invariant store link "
            f"{link.root}' installs them"
        )
        return label, False, detail, False
    if relax.honoured:
        detail = (
            "active exception: privacy.store.scan: false, honoured while the store "
            "has no remote, so its commits are not screened when made. Adding a "
            "remote ends it, and the first push scans the whole history"
        )
        return label, True, detail, True
    detail = (
        f"hooks {', '.join(storescan.SCREEN_HOOKS)} reached through the store's "
        f"core.hooksPath; every push is screened with the store's privacy block"
    )
    return label, True, detail, False


# -- session -----------------------------------------------------------


def cmd_session_start(args) -> int:
    ctx = Context()
    # The store is pulled before anything is registered, so a diverged store
    # registers no session and moves no branch (ADR-014 D7).
    commands = _command_values(ctx.manifest)
    pull = _pull_first(ctx, "session start stopped: no session was registered")
    changed = _commands_changed(commands, pull)
    if pull is not None and pull.moved:
        ctx = Context()
    session = ctx.sessions.start(
        args.name,
        session_id=args.id,
        base=args.base,
        host_session_id=args.host_session_id or ctx.host_session_id,
        # The escape from the refusal that stops a plan forking. The domain
        # refuses a task name whose parked session is sitting right there and
        # ends "add --force" — which, until this argument was passed through,
        # named a flag the CLI did not have. A refusal whose remedy cannot be
        # run is the same dead end as a `fixes` line naming an unwritten
        # command, one layer up.
        force=args.force,
    )
    _record_pull(ctx, session.id, pull)
    # The store's privacy hooks kept current (ADR-014 D8): a store created or
    # cloned by an earlier build, or a hook removed, is repaired here.
    hooks = _ensure_store_hooks(ctx.manifest.store.root) if ctx.manifest.store else []
    session = ctx.sessions.require(session.id)
    plan = ctx.sessions.isolation_plan(session)
    rank = _start_rank_warning(ctx, args.name)
    task = _task_lines(ctx, session, args.name)
    space = _space_line()
    return emit(
        args,
        {
            "session": session.to_dict(),
            "plan": plan,
            "store_pull": pull.to_dict() if pull is not None else None,
            "commands_changed": changed,
            "warning": rank,
            "space": space,
        },
        # Line one is a CONTRACT with `hosts/claude_code`: it binds a session
        # by parsing this command's own stdout for `session <id> (`, which is
        # how a registration made through a shell — carrying no hook payload —
        # gets attributed at all. Anything added here goes BELOW it.
        f"session {session.id} ({session.name}) registered\n"
        # The base is shown because it is CHOSEN here and read nowhere before
        # `isolate`, where a wrong one used to surface as git's "invalid
        # reference" on every repository whose default branch is not master.
        f"  base: {session.base}"
        + ("" if args.base else "  (the main checkout's branch; --base overrides)")
        + "\n"
        f"  next: invariant session isolate --execute\n"
        f"        worktree {plan['worktree']}  branch {plan['branch']}\n"
        # The name carries the id, so it is an address. Printed at the one
        # moment the operator is looking, because the alternative route to it
        # is remembering that `session list` exists a week later.
        f"  resume it later with: invariant session resume {session.name}"
        + "".join(
            f"\n{line}"
            for line in [*_pull_lines(pull), *_command_lines(changed), *_indented(hooks),
                         *([f"  warning: {rank}"] if rank else []),
                         *([f"  space: {space}"] if space else []),
                         *_indented(task)]
        ),
    )


def _space_line() -> str | None:
    """How much is free while that is little, and what waits for more (ADR-051 D8): on a Mac
    without the watcher nothing else says it."""
    from ..core.space import at_the_start
    from . import space_wiring

    return at_the_start(space_wiring.standing())


def _start_rank_warning(ctx: Context, name: str) -> str | None:
    """Why the queued entry a session's name names is not the one the
    hand-over would start by rank (ADR-038 ruling 14, D14), else ``None``.

    The name names an entry by a last ``-Q<n>`` (the chain prompt's
    ``{ref}-{entry}``) or by a part equal to a queued entry's ref. A warning,
    never a refusal: a queue that cannot be read warns nothing.
    """
    from ..core.queue import QUEUED, entry_named, queue_path, read_queue
    from ..oracle import chain

    try:
        entry = entry_named(read_queue(queue_path(ctx.manifest)), name, QUEUED)
    except (InvariantError, OSError, ValueError):
        return None
    if entry is None:
        return None
    try:
        inputs = chain.read_inputs(ctx.manifest.root)
    except (InvariantError, OSError, ValueError):
        return None
    return chain.out_of_rank_warning(inputs.queue, entry.id, inputs.settings, inputs.items)


def _task_lines(ctx: Context, session, name: str) -> list[str]:
    """What a session does first that took up a task of a batch, which its ``name`` names
    (ADR-046 D22). The session is registered by now, so nothing here may fail it: what
    cannot be read is said, and the step notes the task when it sees the window."""
    if not ctx.side_by_side:
        return []
    try:
        task = ctx.sharing.take_up(session, name)
        return ctx.sharing.turn_lines(session.id) if task is not None else []
    except InvariantError as exc:
        return [f"warning: which task of the batch this is could not be noted: {exc}"]


def _indented(lines: Sequence[str]) -> list[str]:
    return [f"  {line}" for line in lines]


def cmd_session_isolate(args) -> int:
    ctx = Context(session_id=args.id)
    session = ctx.require_session()
    try:
        plan = ctx.sessions.isolate(session.id, execute=args.execute)
    except GateFailure as exc:
        _report_refusal(exc.verdicts, args,
                        ctx.sessions.ways_past(session, exc.verdicts, "isolated", cwd=ctx.cwd))
        raise
    if args.execute:
        rendered = _render_local_wiring(ctx, Path(plan["worktree"]))
        plan["rendered"] = rendered
        text = f"isolated into {plan['worktree']} on {plan['branch']}"
        if plan.get("manifest_copied"):
            text += (
                f"\n  copied this clone's local {MANIFEST_RELPATH.as_posix()} into it "
                f"(kept out of git through .git/info/exclude)"
            )
        if rendered:
            text += (
                f"\n  rendered this clone's local {' and '.join(rendered)} into it "
                f"(records.hooks/agents: local)"
            )
        return emit(args, plan, text)
    return emit(args, plan, plan.get("command", ""))


def _render_local_wiring(ctx: Context, worktree: Path) -> list[str]:
    """Render the main checkout's `local` wiring into a new worktree.

    A worktree holds only committed files, so a project wired `local` would
    have no hooks and no agents there (ADR-020 D9). Only `hosts/` writes host
    files, so the domain creates the worktree and the CLI asks the host to
    render into it. Nothing when the clone has no local install on record.
    """
    if ctx.manifest.get("host.kind") != "claude_code":
        return []
    from ..hosts.claude_code import ClaudeCodeHost

    host = ClaudeCodeHost(ctx.manifest.root, manifest=ctx.manifest)
    if not host.local_installed():
        return []
    return host.render_into(worktree)


def cmd_session_status(args) -> int:
    ctx = Context(session_id=args.id)
    session = ctx.current_session()
    if session is None:
        return emit(args, {"session": None}, "no session is active in this directory")
    pipeline = ctx.pipelines.current(session.id)
    text = [
        f"session {session.id}  {session.name}",
        f"  state      {session.state}",
        f"  worktree   {session.worktree or '(none)'}",
        f"  branch     {session.branch or '(none)'}",
        f"  files      {len(session.files)} declared",
        f"  pushes     {session.push_count}",
    ]
    if pipeline:
        text.append(f"  pipeline   {pipeline.methodology} in {pipeline.state}")
    heavy_runs = _heavy_runs()
    waits = heavy_runs.of_session(session.id)
    if waits:
        text.append(f"  heavy run  {waits}")
    landing_turn = None
    try:
        turn = ctx.landing.show(session.id)
        landing_turn = turn.to_dict()
        if turn.place is not None:
            text.append(f"  landing turn  {turn.own_words()}")
    except StateError as exc:  # a damaged record stops a landing, not a status
        text.append(f"  landing turn  {exc}")
    shared = None
    try:
        shared = ctx.sharing.status(session.id)
    except StateError as exc:
        text.append(f"  shared files  {exc}")
    for ahead in shared["waits"] if shared else ():
        text.append(f"  lands after  {ahead}")
    if shared and shared["to_answer"]:
        text.append(f"  to answer    {', '.join(shared['to_answer'])}: invariant session patch list")
    # The plan, where somebody picking the session up will look for it. Only
    # when there IS one: an unplanned session is a legitimate resting state —
    # the same judgement `session.deliverables_complete` makes when it skips
    # rather than fails — and a permanent "plan (none)" line on every one-line
    # chore is a nag, which is how a line stops being read.
    progress = plan_reader.progress(session.plan)
    if progress.total:
        tail = (
            f"next: {progress.remaining[0]['title']}"
            if progress.remaining
            else "complete"
        )
        text.append(
            f"  plan       {progress.done}/{progress.total} done — {tail}"
        )
    if session.resumed_count:
        text.append(
            f"  resumed    {session.resumed_count} host session(s) picked "
            f"this up"
        )
    if session.store_pull == "stale":
        text.append(
            "  store pull  stale: the last pull could not reach the store's "
            "remote, so the docs are as this machine last had them; "
            "'invariant store pull' tries again"
        )
    text += _landing_lines(ctx, session)
    # Loud, and above the fold. A held override is enforcement the operator
    # turned off and may well have forgotten; the whole reason it is a recorded
    # grant rather than a flag is that it can be seen and withdrawn.
    if session.standdown:
        held = session.standdown
        text.append(
            f"  STOOD DOWN  {held['reason']} "
            f"(until this {held['until']} ends; invariant standdown --clear)"
        )
    for grant in session.pending_overrides:
        reach = (
            f"({grant.get('calls', 1)} call(s) left)"
            if get_rule(grant["rule"]) is not None
            else _guideline_grant_reach(ctx.rule_context(), grant["rule"])
        )
        text.append(f"  override   {grant['rule']} — {grant['reason']} {reach}")
    text.extend(_docs_lock_table(ctx))
    text.extend(_debt_lines(ctx))
    return emit(
        args,
        {"session": session.to_dict(), "pipeline": pipeline.to_dict() if pipeline else None,
         "heavy_runs": heavy_runs.to_dict(), "landing_turn": landing_turn,
         "sharing": shared},
        "\n".join(text),
    )


def _debt_lines(ctx: Context) -> list[str]:
    """The project's open step debts (ADR-021 D4), one line per step; none
    when nothing is owed, so a project with no steps prints nothing new."""
    from ..core import steps as steps_reader

    return [
        f"  owed       {row['step']}: {row['count']} debt(s) since "
        f"{steps_reader.short(row['since'])}; a pass clears them: "
        f"invariant step run {row['step']}"
        for row in steps_reader.debt_summary(steps_reader.open_debts(ctx.store))
    ]


def cmd_override(args) -> int:
    """Grant, or withdraw, a one-shot pass for a rule that fires at a hook,
    or for one guideline in the next evaluation of its family gate.

    Deliberately a top-level command rather than a flag on something. There is
    nothing for it to be a flag ON: the call it covers is a tool call the agent
    host makes, which carries no arguments the operator can add and no
    environment a running host will re-read. The grant has to exist before the
    call and be found by it (BUG_049).
    """
    ctx = Context(session_id=args.id)
    session = ctx.require_session()

    if args.clear:
        updated = ctx.sessions.clear_override(session.id, args.rule)
        return emit(
            args,
            updated.to_dict(),
            f"withdrew any unspent override for {args.rule}",
        )

    by = signed = over = None
    rc = ctx.rule_context()
    if get_rule(args.rule) is None and user_owned_guideline(rc, args.rule):
        # ADR-032 D7: only the user passes a guideline marked owner: user; the
        # name is the person's at a terminal, the signer's otherwise (ADR-040 D4).
        go, name = _ruler(args)
        if not go:
            return 1
        shown = [
            f"override {args.rule}: a guideline only the user rules on",
            f"  reason: {args.reason}",
            f"  by: {name}",
            f"  session: {session.id}",
        ]
        overturn = user_overturn(rc, args.rule)
        if overturn is not None:
            # Read before the question: the grant names the overturn the user
            # was shown, never one made while they were asked (BUG_203).
            shown.append(f"  over your overturn of its verdict: {overturn.note}")
            over = overturn.name
        from ..core.rules import load_ruleset

        ruleset, _failed = load_ruleset(rc)
        rule = ruleset.any_rule(args.rule) if ruleset is not None else None
        # What is signed says what it is on, a finding of the user's own among it.
        about = {"rule": args.rule, "title": rule.title if rule is not None else "",
                 **({"over": overturn.note} if overturn is not None else {})}
        payload = {"rule": args.rule, "reason": args.reason, "by": name, "session": session.id,
                   "about": about}
        confirmed = _confirmed(args, shown, payload, "Grant this override?", ctx=ctx,
                               command="override", by=name, log=lambda: _ruling_log(ctx),
                               choices=_ways_about(ctx, args.rule, "once"))
        if confirmed is None:
            return 1
        by = confirmed.who or name
        signed = confirmed.signed
    updated = ctx.sessions.grant_override(
        session.id, args.rule, args.reason, calls=args.calls, cwd=ctx.cwd, by=by,
        signed=signed, over=over,
    )
    if get_rule(args.rule) is None:
        gate = guideline_gate_of(rc, args.rule) or MECHANICAL_RULE
        level = ctx.manifest.rule_level(gate).value
        what = "overturned" if over else "missing, stale or failing"
        passes = (
            f"{args.rule}'s {what} verdict is passed there, "
            f"and every other guideline stands"
            if gate == VERDICTS_RULE
            else f"{args.rule}'s new blocker findings are passed there, and "
            f"every other finding stands"
        )
        return emit(
            args,
            updated.to_dict(),
            f"override granted for guideline {args.rule}\n"
            f"  reason: {args.reason}\n"
            f"  good for one evaluation of {gate} ({level} in this "
            f"project): {passes}\n"
            f"  spent by the pipeline advance it lets through, and recorded on "
            f"this session; withdraw it with --clear",
        )
    level = ctx.manifest.rule_level(args.rule).value
    return emit(
        args,
        updated.to_dict(),
        f"override granted for {args.rule} ({level} in this project)\n"
        f"  reason: {args.reason}\n"
        f"  good for {args.calls} call(s) at a hook, then it is spent\n"
        f"  spending it is recorded on this session; withdraw it with "
        f"--clear",
    )


def cmd_standdown(args) -> int:
    """Hold every gate for an interval, reversibly, with the hold recorded.

    The per-call sibling is `invariant override`. They share a seam and are not
    the same want: one is "let this call through", the other is "stop asking
    for the next while".
    """
    ctx = Context(session_id=args.id)
    session = ctx.require_session()

    if args.clear:
        updated = ctx.sessions.stand_up(session.id)
        return emit(args, updated.to_dict(), "enforcement is back on")

    pipeline = ctx.pipelines.current(session.id)
    updated = ctx.sessions.stand_down(
        session.id,
        args.reason,
        until=args.until,
        include=args.include or (),
        pipeline_started=pipeline.started if pipeline else None,
    )
    record = updated.standdown
    ends = (
        "when this session ends"
        if record["until"] == "session"
        else (
            "when this pipeline finishes"
            if pipeline
            else "when a pipeline starts and finishes"
        )
    )
    held_out = sorted(HELD_OUT_OF_STANDDOWN - set(record["include"]))
    lines = [
        f"enforcement STOOD DOWN — {record['reason']}",
        f"  lifts {ends}, or on: invariant standdown --clear",
    ]
    if held_out:
        lines.append(
            "  still enforced: "
            + ", ".join(held_out)
            + "  (name it with --include to fold it in)"
        )
    lines.append("  every turn will say so until it lifts")
    return emit(args, updated.to_dict(), "\n".join(lines))


def _report_refusal(verdicts, args, choices) -> None:
    """The gates that refused a step, with the ways past them: on stderr or,
    under ``--json``, as the document a script reads them from."""
    report_verdicts(verdicts, args, choices)
    if getattr(args, "json", False):
        print(json.dumps(
            {"advanced": False, "gates": verdicts_payload(verdicts, choices)}, indent=2))


def cmd_session_transition(args) -> int:
    ctx = Context(session_id=args.id)
    session = ctx.require_session()
    try:
        updated = ctx.sessions.transition(
            session.id, args.state, reason=args.reason, force=args.force, cwd=ctx.cwd,
            run_steps=True,
        )
    except GateFailure as exc:
        # The domain evaluates the machine's gates on EVERY route (AUD-05);
        # this command's job is only to show the verdicts it was refused on.
        _report_refusal(exc.verdicts, args, ctx.sessions.ways_past(
            session, exc.verdicts, args.state, cwd=ctx.cwd, step=task_moves_to(args.state)))
        _record_cli_refusal(ctx, session, exc.verdicts)
        raise
    _lift_cli_refusal(ctx, session)
    return emit(
        args,
        updated.to_dict(),
        "\n".join([f"session {updated.id} -> {updated.state}", *_stays_landed(ctx, updated)]),
    )


def _stays_landed(ctx: Context, session) -> list[str]:
    """The store commits a forced abandon leaves landed (ADR-014 D6): there
    is no rollback (ruling 8), so they are named and the operator decides."""
    if session.state != "abandoned" or not session.overrides:
        return []
    last = session.overrides[-1]
    if last.get("rule") != LANDING_RULE or last.get("to") != "abandoned":
        return []
    store = ctx.manifest.store.name if ctx.manifest.store is not None else "?"
    commits = last.get("store_commits") or []
    return [
        (
            f"  its docs stay landed in store {store} at {str(last.get('store'))[:12]} "
            f"(no rollback, ruling 8):"
        ),
        *[f"    {c[:12]}{c[40:]}" for c in commits],
        *([] if commits else ["    (its spans changed nothing)"]),
    ]


def cmd_session_files(args) -> int:
    ctx = Context(session_id=args.id)
    session = ctx.require_session()
    if args.action == "remove":
        before = len(session.files)
        updated = ctx.sessions.remove_files(session.id, args.paths)
        dropped = before - len(updated.files)
        return emit(
            args,
            updated.to_dict(),
            f"dropped {dropped} entry(ies); {len(updated.files)} file(s) "
            f"declared for session {updated.id}",
        )
    updated = ctx.sessions.add_files(session.id, args.paths)
    return emit(
        args,
        updated.to_dict(),
        f"{len(updated.files)} file(s) declared for session {updated.id}",
    )


def cmd_session_list(args) -> int:
    ctx = Context()
    sessions = ctx.sessions.list()
    if not sessions:
        return emit(args, {"sessions": []}, "no registered sessions")
    # The fraction, not the checklist. This is the list somebody scans to find
    # the session they parked, and "how far along" is the one thing that
    # distinguishes two sessions on the same task. A session with no plan reads
    # `-` rather than `0/0`, because those are different facts.
    text = "\n".join(
        [
            f"  {s.id}  {s.state:<12} {s.name:<24} {_plan_fraction(s):<7} "
            f"{s.worktree or ''}"
            for s in sessions
        ]
        + _docs_lock_table(ctx)
    )
    return emit(args, {"sessions": [s.to_dict() for s in sessions]}, text)


def cmd_session_adopt(args) -> int:
    ctx = Context(session_id=args.id)
    session_id = args.id
    if not session_id:
        current = ctx.current_session(strict=False)
        if current is None:
            raise UsageError(
                "cannot tell which session to adopt from here; pass --id. "
                "'invariant session list' shows the registered ones."
            )
        session_id = current.id
    updated = ctx.sessions.adopt_host_session(
        session_id, args.host_session_id, force=args.force
    )
    return emit(
        args,
        updated.to_dict(),
        f"session {updated.id} now answers to this host session",
    )


def _landing_lines(ctx: Context, session) -> list[str]:
    """Where the session's legs landed (ADR-014 D6), for ``session status``.

    Silent for an in-repo session, which has no landing record, and for a
    store session before anything landed or failed.
    """
    landing = session.landing or {}
    state = session.landing_state
    store = ctx.manifest.store.name if ctx.manifest.store is not None else "?"
    failed = landing.get("failed") or {}
    why = " ".join(str(failed.get("detail") or "").split())
    if len(why) > 240:
        why = why[:237] + "..."
    finish = (
        f"'invariant session merge' or 'invariant session resume {session.name}' "
        f"finishes it"
    )
    if state == "docs_landed":
        return [
            (
                f"  landing    docs landed, code pending: store {store} at "
                f"{landing['store'][:12]}; the code lands at 'invariant session merge'"
            )
        ]
    if state == "half_landed":
        return [
            (
                f"  landing    half-landed: docs landed in store {store} at "
                f"{landing['store'][:12]}; the repo merge into "
                f"{failed.get('base') or session.base} failed: {why}"
            ),
            f"             {finish}; nothing is rolled back (ruling 8)",
        ]
    if failed and state is None:
        return [
            (
                f"  landing    the repo merge into {failed.get('base') or session.base} "
                f"failed: {why}"
            ),
            f"             {finish}",
        ]
    return []


def cmd_session_resume(args) -> int:
    """Pick up work a previous host session put down.

    The sibling of :func:`cmd_session_adopt`, and the distinction between them
    is which binding they replace. `adopt` claims a session that has NO owner;
    this one replaces a **spent** binding — a host session that ended, leaving
    a worktree, a branch, a pipeline and a plan behind. Neither may replace a
    LIVE binding without --force, because that is the hand-over ADR-001 D19
    forbids: work changing owner behind its owner's back.

    Two properties of the OUTPUT are contracts rather than presentation.

    **The success line is parsed.** `hosts/claude_code` binds a host session to
    an invariant session by reading `session <id> (` out of the stdout of the
    command that claimed it — a command run through a shell carries no hook
    payload, so this text is the only evidence of which session was claimed.

    **The refusals must not be parseable that way.** The same reader searches
    the WHOLE tool response, and a host that merges streams puts stderr in it.
    A refusal carrying `session <id> (` would bind the caller to a session it
    just refused to give them — silently, and to the wrong one. So every
    refusal below names sessions in the `<name>  [<state>]` shape the ambiguity
    messages already use, which has no such sequence in it.
    """
    ctx = Context(manifest_start=_move_back_start())
    session = _resume_target(ctx, args)
    # Pulled before the binding moves, so a diverged store resumes nothing
    # (ADR-014 D7). The refusal names no session in the binding's shape.
    commands = _command_values(ctx.manifest)
    pull = _pull_first(ctx, "resume stopped: nothing was resumed")
    changed = _commands_changed(commands, pull)
    updated = ctx.sessions.resume(
        session.id, host_session_id=ctx.host_session_id, force=args.force
    )
    _record_pull(ctx, updated.id, pull)
    # A session whose repo merge failed is finished here (ADR-014 D6), after
    # the binding moved: the line above is the host's binding contract.
    finish, finished = _finish_landing(ctx, updated, args)
    if finish:
        updated = ctx.sessions.require(updated.id)

    progress = plan_reader.progress(updated.plan)
    if not progress.total:
        headline = "no deliverables recorded"
        # An unplanned session resumed is the moment the plan is worth
        # recording: whatever is left is in somebody's head right now, and this
        # is the last point before it is in a commit instead.
        second = 'record what is left: invariant session plan add "<deliverable>"'
    else:
        headline = f"{progress.done}/{progress.total} deliverables done"
        second = (
            f"next: {progress.remaining[0]['title']}"
            if progress.remaining
            else "every deliverable is done; land it: invariant session review"
        )
    emit(
        args,
        {
            "session": updated.to_dict(),
            "plan": _plan_payload(updated),
            "commands_changed": changed,
            "finished": finished if finish else None,
        },
        "\n".join(
            [
                f"session {updated.id} ({updated.name}) resumed — {headline}",
                f"  {second}",
                (
                    f"  worktree {updated.worktree or '(not isolated yet)'}"
                    f"   branch {updated.branch or '(none)'}"
                ),
                (
                    "  it binds to this host session on the next tool call; "
                    "confirm with: invariant session status"
                ),
                *_pull_lines(pull),
                *_command_lines(changed),
                *(f"  {line}" for line in ctx.question_lines(updated)),
                *finish,
            ]
        ),
    )
    return 1 if finish and not finished else EXIT_OK


def _finish_landing(ctx: Context, session, args) -> tuple[list[str], bool]:
    """Finish a session whose repo merge failed (ADR-014 D6): ``(lines, done)``.

    Nothing to finish gives no lines. A finish refused, or failing again,
    leaves the record as it was and says why, so the resumed session stays
    half-landed and ``session merge`` can be run once the cause is fixed.
    """
    if not (session.landing or {}).get("failed"):
        return [], False
    try:
        text, _performed, after = _land_repo(ctx, session, args, force=False)
    except InvariantError as exc:
        reason = str(exc).splitlines()
        state = (
            "still half-landed"
            if ctx.sessions.require(session.id).landing_state == "half_landed"
            else "its repo merge is still not landed"
        )
        return [
            f"  {state}: the finish of its failed merge stopped:",
            *[f"    {line}" for line in reason if line.strip()],
        ], False
    return [
        f"  finished the half-landed merge: {text.splitlines()[-1]}",
        *[f"  {line}" for line in _after_merge_lines(ctx, after)],
    ], True


# -- ruling 22: a pulled store that changes a command (ADR-014 D7) -------------


def _command_values(manifest) -> dict[str, Any]:
    """Every resolved ``commands.*`` value: what the gates would run now."""
    return {
        key: value
        for key, value, _source in manifest.iter_provenance()
        if key.startswith("commands.")
    }


def _commands_changed(before: dict[str, Any], pull) -> list[dict[str, Any]]:
    """Each ``commands.*`` value a pull that moved the store changed, old and
    new (ruling 22). Read from the configuration resolved again after the
    pull, so a store value the repository's own level overrides changes
    nothing that runs, and is not named."""
    if pull is None or not pull.moved:
        return []
    after = _command_values(Context().manifest)
    return [
        {"key": key, "old": before.get(key), "new": after.get(key)}
        for key in sorted(set(before) | set(after))
        if before.get(key) != after.get(key)
    ]


def _command_lines(changed: list[dict[str, Any]]) -> list[str]:
    """Ruling 22's lines: it names the change, and never blocks."""
    if not changed:
        return []

    def shown(value: Any) -> str:
        return "(unset)" if value is None else repr(value)

    return [
        "  the store's pull changed a command the gates run (ruling 22); now in force:",
        *[
            f"    {c['key']}: {shown(c['old'])} -> {shown(c['new'])}"
            for c in changed
        ],
    ]


def _resume_target(ctx, args):
    """Which session `resume` was asked for, or a refusal that says why not.

    `--id` is accepted alongside the name because every ambiguity message in
    this library tells the caller to pass it, and a subcommand that then
    rejected it would make that advice a dead end. When both are given they
    must AGREE: silently preferring one would let a copied-and-half-edited
    command resume a session the caller did not name.
    """
    if args.id:
        session = ctx.sessions.require(args.id)
        if args.name and not name_matches(session.name, session.id, args.name):
            raise UsageError(
                f"--id names {session.name}, which does not answer to "
                f"{args.name!r}.\n"
                f"  Name it one way or the other, not two ways that disagree."
            )
        return session

    if not args.name:
        raise UsageError(
            "name the session to resume.\n"
            "  invariant session list   shows what is registered here\n"
            "  invariant session resume <name>   takes a name, a bare task "
            "slug, or an id"
        )

    session, candidates = ctx.sessions.resolve_name(args.name)
    if session is not None:
        return session
    if candidates:
        raise UsageError(f"{args.name!r} — {name_ambiguity_message(candidates)}")
    raise UsageError(
        f"no session answers to {args.name!r}.\n"
        "  invariant session list   shows what is registered here\n"
        "  invariant session start <task-name>   begins a new one"
    )


@dataclass(frozen=True)
class LaunchHost:
    """One value of ``host.launch`` (DEC_ADR_042_D3): where a window runs.

    ``launcher`` makes the ``Launcher`` that opens it; ``tabs`` makes the
    terminal-app port its plan ends with, ``None`` for none; ``self_closing``
    marks a window whose host ends it with the launch file, with nothing
    armed; ``where`` says where a plan's window runs, for the lines a start
    prints; ``program`` makes the program it needs on this machine, as
    ``doctor``'s row and ``init``'s offer ask after it (``cli/onboarding``'s
    ``ProgramInstall``), ``None`` for none (DEC_ADR_042_I7). The family one
    launch host makes (``patterns.rst#gof.abstract-factory``); a launch host is
    an entry of :data:`LAUNCH_HOSTS`, not a branch.
    """

    launcher: Callable[[], Any]
    tabs: Callable[[], Any]
    self_closing: bool
    where: Callable[[Any], str]
    program: Callable[[], Any] | None = None

    def plan_options(self) -> dict:
        """What ``plan_launch`` is given for this host's window."""
        return {"tabs": self.tabs(), "self_closing": self.self_closing}


def _tmux_launch_host() -> LaunchHost:
    from ..hosts import homebrew, tmux

    return LaunchHost(launcher=tmux.TmuxLauncher, tabs=lambda: None, self_closing=True,
                      where=tmux.where,
                      program=lambda: tmux.TmuxProgram(homebrew.Homebrew()))


def _terminal_launch_host() -> LaunchHost:
    from ..hosts.claude_code_launch import TerminalLauncher
    from ..hosts.terminal_tabs import TerminalAppTabs

    return LaunchHost(launcher=TerminalLauncher, tabs=TerminalAppTabs, self_closing=False,
                      where=lambda plan: "a new Terminal window")


#: The launch hosts this build knows, by the name ``host.launch`` gives them
#: (DEC_ADR_042_D3, DEC_ADR_042_I4): a detached tmux session, the default, and
#: a Terminal window whose tab closes itself (ADR-031 D16).
LAUNCH_HOSTS: dict[str, Callable[[], LaunchHost]] = {
    "tmux": _tmux_launch_host,
    "terminal": _terminal_launch_host,
}


def _launch_host(root) -> LaunchHost:
    """The launch host ``host.launch`` names at ``root``, over the user level.

    A root whose configuration does not load takes the default, as
    ``_window_model`` does, so a window still opens; a name this build does
    not know is refused, naming the ones it does, before anything is written.
    """
    try:
        manifest = Manifest.locate(Path(root), required=False)
    except (InvariantError, OSError):
        manifest = None
    return _launch_host_named(_launch_setting(manifest))


def _launch_setting(manifest) -> str:
    """The ``host.launch`` a configuration resolves, the default where it sets
    none or did not load."""
    name = manifest.get("host.launch") if isinstance(manifest, Manifest) else None
    return name or DEFAULTS["host"]["launch"]


def _launch_host_named(name: str) -> LaunchHost:
    """The launch host ``name`` names; a name this build does not know is
    refused, naming the ones it does."""
    host = LAUNCH_HOSTS.get(name)
    if host is None:
        raise InvariantError(
            f"host.launch is {name!r}, and this build opens a window with "
            f"{' or '.join(LAUNCH_HOSTS)}; set host.launch to one of them. "
            f"Nothing was launched"
        )
    return host()


def _real_launch_program(name: str):
    """The program the launch host ``name`` needs on this machine, or ``None``
    (DEC_ADR_042_I7). An unknown name is refused as a launch refuses it."""
    host = _launch_host_named(name)
    return host.program() if host.program is not None else None


def _launch_program(name: str):
    """The program ``doctor`` and ``init`` ask after for ``host.launch`` ``name``.
    A seam: the suite replaces it with a program already found, so no test
    runs tmux or brew."""
    return _real_launch_program(name)


class ConfiguredLauncher:
    """The real launcher behind ``_handoff_launcher`` (DEC_ADR_042_I4), a
    stand-in (``patterns.rst#gof.proxy``): each plan is launched by the
    launcher of the launch host its root's ``host.launch`` names, the root
    ``_open_claude_window`` planned it for."""

    def launch(self, plan) -> None:
        _launch_host(plan.cwd).launcher().launch(plan)


def _real_handoff_launcher():
    return ConfiguredLauncher()


def _handoff_launcher():
    """The launcher every window invariant opens goes through. The one seam a
    test replaces."""
    return _real_handoff_launcher()


def _real_handoff_closer():
    from .host_close import DetachedCloser

    return DetachedCloser()


def _handoff_closer():
    """The closer that ends the launching host after a handoff. A seam, like
    `_handoff_launcher`: the suite replaces it everywhere, so no test signals
    a process (IDEA_009)."""
    return _real_handoff_closer()


def _landing_closer(kind: str | None):
    """The host kind's landing closer, or ``None`` (ADR-031 D4). A seam.

    Its one effect, starting the detached closer, goes through
    ``_handoff_closer``, which the suite replaces for every test, so no test
    ends a process; a test about the landing replaces this seam itself.
    """
    from .host_close import landing_closer

    return landing_closer(kind, _handoff_closer())


def _real_handoff_watch():
    from ..hosts.claude_code_launch import ProcessTableWatch

    return ProcessTableWatch()


def _handoff_successor():
    """The watch that proves a handoff started a live successor (BUG_075). A
    seam, like `_handoff_launcher`: the suite replaces it everywhere, so no
    test waits on the process table, and a test that wants a launch to count
    says so."""
    return _real_handoff_watch()


def _launch_successor(launch, plan, after: str = "") -> int:
    """Launch ``plan`` and return the pid of the live successor it started.

    Terminal accepting the script is not a launch: the window's shell can
    still run nothing, as a tty-cut line did (BUG_075), or run ``claude``
    somewhere else (BUG_129), so the successor counts only once the watch
    proves it runs in ``plan.cwd``. Sessions of the same name already running
    are read first and never counted. On any failure the launch file is
    removed, so a window that opens late runs nothing rather than
    contradicting the failure just reported, and the error carries the
    command to run by hand. The caller signals nothing either way; a
    successor found outside the main checkout is named by its pid and left
    running (DEC_ADR_005_D8). ``after`` is the caller's own sentence about
    what the failure leaves, such as the handoff's "the note is recorded".
    """
    watch = _handoff_successor()
    before = watch.running(plan.name)
    try:
        _handoff_launcher().launch(plan)
        pid = watch.wait_for(plan.name, exclude=before, cwd=plan.cwd)
    except launch.SuccessorNotPlaced as misplaced:
        plan.discard()
        raise InvariantError(
            f"the launch did not start a successor in the main checkout: "
            f"{misplaced} {after + ' ' if after else ''}"
            f"Once no claude named {plan.name} is left running, run it by hand:\n"
            f"    {plan.by_hand}"
        ) from misplaced
    except BaseException:
        plan.discard()
        raise
    if pid is None:
        plan.discard()
        raise InvariantError(
            f"the launch did not start a successor: no claude with "
            f"--name {plan.name} --remote-control {plan.name} is running "
            f"{launch.SUCCESSOR_GRACE_SECONDS}s after it appeared, or it never "
            f"appeared within {launch.SUCCESSOR_TIMEOUT_SECONDS}s. "
            f"{after + ' ' if after else ''}Run it by hand:\n"
            f"    {plan.by_hand}"
        )
    return pid


def _window_model(root, chosen: str | None = None) -> tuple[str, tuple[str, ...]]:
    """``(model, forbidden list)`` for a window opened in ``root`` (DEC_ADR_030_D6).

    ``chosen`` is the person's choice at a start; blank or ``None`` takes the
    project's ``host.window_model``, resolved at ``root`` over the user level,
    else the host adapter's default. The forbidden list is resolved the same
    way, and the launch refuses a model it holds. A root whose configuration
    does not load takes the adapter's defaults, so a window is never opened
    unchecked. The host is joined here because the oracle may not import it.
    """
    from ..hosts.claude_code import forbidden_models, window_model

    try:
        manifest = Manifest.locate(Path(root), required=False)
    except (InvariantError, OSError):
        manifest = None
    chosen = chosen.strip() if chosen else ""
    return chosen or window_model(manifest), forbidden_models(manifest)


def _window_effort(root, chosen: str | None = None) -> str:
    """The effort level a window opened in ``root`` runs at (DEC_ADR_039_D4).

    ``chosen`` is the person's choice at a start; blank or ``None`` takes the
    project's ``host.window_effort``, resolved at ``root`` over the user level,
    else the host adapter's default, as ``_window_model`` resolves the model.
    A level the host does not know is refused, naming its levels. A root whose
    configuration does not load takes the adapter's level. The host is joined
    here because the oracle may not import it.
    """
    from ..hosts.claude_code import window_effort
    from ..hosts.claude_code_launch import require_known_effort

    chosen = chosen.strip() if chosen else ""
    if chosen:
        return require_known_effort(chosen, "the chosen effort")
    try:
        manifest = Manifest.locate(Path(root), required=False)
    except (InvariantError, OSError):
        manifest = None
    return window_effort(manifest)


def _open_claude_window(name: str, prompt: str | None, cwd, token: str | None = None,
                        after: str = "", model: str | None = None, resume: str | None = None,
                        effort: str | None = None):
    """The one way invariant opens a new Claude window: ``(plan, successor pid)``.

    A new window where ``host.launch`` says at ``cwd`` (a detached tmux
    session by default, or a macOS Terminal window, DEC_ADR_042_D3), in
    ``cwd``, running ``claude --name <name>
    --remote-control <name> [prompt]``, with the prompt carried in the launch
    file as one argument, the host markers and any inherited claim token
    unset, and ``token`` set when the caller recorded a note to claim. It
    counts once a successor is seen alive (BUG_075). ``session handoff``, the
    dashboard's terminal step and ``oracle start-session`` all come through
    here, and IDEA_029's hand-off will too, with a prepared prompt. Refused,
    with the line to run by hand, off macOS; refused without ``claude`` on
    PATH. Nothing here records or ends anything. Every window runs on
    ``--model``: ``model`` when the person chose one, else the configured
    window model (``_window_model``, DEC_ADR_030_D6), and at ``--effort``:
    ``effort`` when the person chose one, else the configured window level
    (``_window_effort``, DEC_ADR_039_D4). ``resume`` names a host session
    whose conversation the window resumes (ADR-038 D10).
    """
    from ..hosts import claude_code_launch as launch

    model, forbidden = _window_model(cwd, model)
    effort = _window_effort(cwd, effort)
    if launch.host_platform() != "darwin":
        preview = launch.plan_launch(launch.CLAUDE_BINARY, name, prompt, cwd, token,
                                     stage=False, model=model, forbidden=forbidden,
                                     effort=effort, resume=resume)
        raise InvariantError(
            "opening a Claude window needs macOS. Run it by hand:\n"
            f"    {preview.by_hand}"
        )
    host = _launch_host(cwd)
    claude = launch.resolve_claude()
    if claude is None:
        raise InvariantError(f"no claude on PATH to start; {launch.CLAUDE_BINARY} was not found")
    plan = launch.plan_launch(claude, name, prompt, cwd, token, model=model,
                              forbidden=forbidden, effort=effort, resume=resume,
                              **host.plan_options())
    _note_first_message(prompt)
    return plan, _launch_successor(launch, plan, after)


def _close_launching_host(launch, keep_open: bool) -> tuple[dict, str]:
    """After a successful launch, schedule the end of the host that ran it.

    Returns the JSON `close` document and the one line the output carries.
    Every route that does not schedule says why and leaves the session open:
    `--keep-open`, no usable `CLAUDE_PID`, or a pid that does not name a
    `claude` process now. The closer checks the name again at kill time.
    """
    close = {"scheduled": False, "pid": None, "delay": None}
    if keep_open:
        return close, "  left this session open (--keep-open)"
    raw = os.environ.get(launch.HOST_PID_ENV)
    pid = launch.host_pid(os.environ)
    if pid is None:
        why = (
            f"{launch.HOST_PID_ENV} is not set"
            if not (raw or "").strip()
            else f"{launch.HOST_PID_ENV}={raw!r} names no process"
        )
        return close, f"  leaving this session open: {why}, so there is no claude to end"
    close["pid"] = pid
    closer = _handoff_closer()
    name = closer.process_name(pid)
    if not launch.is_claude_process_name(name):
        what = name or "no running process"
        return close, (
            f"  leaving this session open: {launch.HOST_PID_ENV} {pid} names "
            f"{what}, not claude"
        )
    delay = launch.CLOSE_DELAY_SECONDS
    closer.close(pid, delay)
    close.update({"scheduled": True, "delay": delay})
    return close, (
        f"  this session ends in {delay}s: SIGTERM to claude (pid {pid}), then its "
        f"Terminal tab closes if only its shell is left; --keep-open keeps it next time"
    )


def _dismiss_handoff(args) -> int:
    """`session handoff --dismiss`: retire the note the greeting is showing.

    Takes no note, name or id — it acts on what an unbound greeting here
    offers, which is the latest fresh note, and naming anything else would be
    a second selector over the same list. Like the handoff, it never prints
    ``session <id> (``: it claims nothing.
    """
    stray = [
        flag
        for flag, value in (
            ("--note", args.note),
            ("--name", args.name),
            ("--id", args.id),
            ("--keep-open", args.keep_open),
        )
        if value
    ]
    if stray:
        raise UsageError(
            f"--dismiss retires the latest fresh note here and takes no "
            f"{', '.join(stray)}"
        )
    ctx = Context()
    if args.dry_run:
        session, entry = ctx.sessions.dismissable_handoff(ctx.cwd)
        verb = "would dismiss"
    else:
        resolution = ctx.sessions.resolve(ctx.cwd, host_session_id=ctx.host_session_id)
        by = resolution.session.id if resolution.proven and resolution.session else None
        session, entry = ctx.sessions.dismiss_handoff(
            ctx.cwd, session_id=by, host_session_id=ctx.host_session_id
        )
        verb = "dismissed"
    result = {
        "dismissed": not args.dry_run,
        "dry_run": bool(args.dry_run),
        "session": session.id,
        "session_name": session.name,
        "name": entry.get("name"),
        "note": entry.get("note"),
    }
    return emit(
        args,
        result,
        "\n".join(
            [
                f"{verb} handoff {entry.get('name')} from {session.name}:",
                f"    {entry.get('note')}",
            ]
        ),
    )


#: What every run of ``session handoff`` says first, on stderr (ADR-031 ruling
#: 10, D11): it keeps working for the user's own context resets, and no shipped
#: text names it.
HANDOFF_DEPRECATED = (
    "invariant session handoff is deprecated (ADR-031 ruling 10): a successor goes "
    "on the queue with invariant queue add, and the finished session's hand-over "
    "(invariant session next) starts it."
)


def cmd_session_handoff(args) -> int:
    """Hand the work to a fresh host session, in one command.

    Records the note on the session, then opens a new Terminal window in the
    MAIN checkout running ``claude --name <slug> --remote-control <slug>
    "<note>"``. The order of the steps is the design:

    1. **Vet the note and settle the name first.** Both are refusals that must
       happen before anything is written or launched — a note with personal
       data in it is not recorded, and a session nobody can name is not
       started. `--dry-run` runs exactly these, so it refuses what the real run
       would.
    2. **Refuse what cannot launch**, still before writing: another host kind,
       a platform without Terminal, no `claude` on PATH. A refusal leaves no
       trace; the non-macOS one prints the command to run by hand.
    3. **Record, then launch.** If the launch fails the note is already on
       the record, and the greeting of whatever session starts next shows it —
       which is the fallback for a lost prompt argument, too.
    4. **A launch succeeds only once a successor is seen alive** (BUG_075):
       a new process whose argv carries ``--name <slug> --remote-control
       <slug>``, still running after a grace period. Without one the launch
       failed, whatever Terminal answered: exit non-zero, nothing signalled.
    5. **End the old host, last, and only after a launch that succeeded**
       (IDEA_009). The output is printed first; the launching `claude`
       (`CLAUDE_PID`) is sent SIGTERM `CLOSE_DELAY_SECONDS` later, by a
       detached closer that checks the pid is still the same `claude` before
       it signals, and once Claude has exited closes its Terminal tab under
       the panel Close's rules (BUG_100). `--keep-open` opts out; a dry run, a refusal and a failed
       launch never get here, and a missing or foreign pid is reported and
       left alone.

    The launched line carries the claim token naming the note just recorded,
    so the new host's first `session start` / `session resume` consumes that
    note (IDEA_008). A dry run and the by-hand line on another platform carry
    none: nothing was recorded, so there is no note to name.

    The output never prints ``session <id> (``: that sequence is the binding
    contract `session start` and `session resume` own (see their docstrings),
    and a handoff claims nothing.
    """
    from ..core import git
    from ..domains.session import handoff_name, handoff_token
    from ..hosts import claude_code_launch as launch

    print(HANDOFF_DEPRECATED, file=sys.stderr)
    if args.dismiss:
        return _dismiss_handoff(args)
    if not args.note:
        raise UsageError(
            "session handoff needs --note \"<line>\" to hand off, or --dismiss "
            "to retire the latest fresh note without acting on it"
        )

    ctx = Context(session_id=args.id)
    session = _event_session(ctx, args.id)
    if session is None:
        raise UsageError(
            "no session to record a handoff on: none is registered at or above "
            "this directory.\n"
            "  Name one: invariant session handoff --note \"...\" --id <id>"
        )

    vetted = ctx.sessions.vet_handoff_note(args.note)
    name = handoff_name(vetted, name=args.name)
    if not name:
        raise UsageError(
            "the note has no 'next:' item to name the new session after.\n"
            "  Add one — next: <what the next session is for> — or name it: "
            "--name <slug>"
        )

    main_checkout = git.main_checkout(ctx.manifest.root) or ctx.manifest.root
    claude = launch.resolve_claude()
    note = _with_debts(ctx, vetted)
    model, forbidden = _window_model(main_checkout)
    effort = _window_effort(main_checkout)
    plan = launch.plan_launch(
        claude or launch.CLAUDE_BINARY, name, note, main_checkout, stage=False,
        model=model, forbidden=forbidden, effort=effort,
        **_launch_host(main_checkout).plan_options(),
    )
    result = {
        "session": session.id,
        "session_name": session.name,
        "name": name,
        "note": note,
        "argv": list(plan.argv),
        "cwd": plan.cwd,
        "shell_line": plan.shell_line,
        "by_hand": plan.by_hand,
        "launch_file": None,
        "applescript": plan.applescript,
        "token": None,
        "dry_run": bool(args.dry_run),
        "successor": None,
        "close": {"scheduled": False, "pid": None, "delay": None},
    }

    if args.dry_run:
        lines = [
            (
                f"handoff {name} from {session.name} [{session.state}] — dry run, "
                "nothing recorded or launched"
            ),
            f"  command:     {plan.by_hand}",
            f"  typed:       {plan.shell_line}",
            (
                f"  a real run writes the command to a private launch file "
                f"(mode 0600, under {launch.launch_dir()}), which removes "
                f"itself as claude starts"
            ),
            "  applescript:",
            *[f"    {line}" for line in plan.applescript.splitlines()],
            (
                f"  a real run sets {launch.HANDOFF_ENV}=<session>:<recorded-at> "
                f"before claude, so the new session claims this note"
            ),
            (
                "  --keep-open: a real run leaves this session open"
                if args.keep_open
                else (
                    f"  a real run then ends this session: SIGTERM to "
                    f"{launch.HOST_PID_ENV} after {launch.CLOSE_DELAY_SECONDS}s, "
                    f"then its Terminal tab, unless --keep-open"
                )
            ),
        ]
        if claude is None:
            lines.append(
                f"  note: {launch.CLAUDE_BINARY} is not on PATH; a real run "
                f"refuses until it is"
            )
        return emit(args, result, "\n".join(lines))

    kind = ctx.manifest.get("host.kind")
    if kind != "claude_code":
        raise UsageError(
            f"session handoff starts a Claude Code session, and this project's "
            f"host.kind is {kind!r}, not 'claude_code'"
        )
    if claude is None:
        raise UsageError(
            f"{launch.CLAUDE_BINARY} is not on PATH, so there is nothing to "
            f"launch. Install Claude Code, or put it on PATH, and run the "
            f"handoff again; nothing was recorded."
        )
    if launch.host_platform() != "darwin":
        raise UsageError(
            "session handoff opens a new window through macOS Terminal, and "
            "this is not macOS; nothing was recorded. Run it by hand:\n"
            f"  {plan.by_hand}"
        )

    # The project's `session.before_handoff` steps run last of the refusals,
    # in the main checkout, before the note is recorded (ADR-021 D2), and a
    # failing `session.after_merge` step holds a merged session's handoff
    # (ruling 2, D5): either refuses with nothing recorded or launched. A
    # step owed here is a debt, so the debts the note carries are read again.
    _handoff_steps(ctx, session, main_checkout, args)
    note = _with_debts(ctx, vetted)
    result["note"] = note
    result["argv"] = list(launch.plan_launch(claude, name, note, main_checkout, stage=False,
                                             model=model, forbidden=forbidden,
                                             effort=effort).argv)

    updated = ctx.sessions.record_handoff(session.id, note, name)
    token = handoff_token(updated.id, updated.handoffs[-1]["at"])
    plan, successor = _open_claude_window(
        name, note, main_checkout, token=token,
        after="This session stays open, and the note is recorded.",
    )
    result.update(
        {
            "token": token,
            "shell_line": plan.shell_line,
            "by_hand": plan.by_hand,
            "launch_file": plan.launch_file,
            "applescript": plan.applescript,
        }
    )
    result["successor"] = {"pid": successor}
    close, close_line = _close_launching_host(launch, args.keep_open)
    result["close"] = close
    return emit(
        args,
        result,
        "\n".join(
            [
                f"handed off as {name}",
                f"  recorded on {updated.name} [{updated.state}]",
                f"  opened a new Terminal window in {plan.cwd}:",
                f"    {plan.shell_line}",
                f"  successor claude is running as {name} (pid {successor})",
                close_line,
            ]
        ),
    )


def _event_session(ctx: Context, explicit: str | None):
    """The session an event command records on, as ``session handoff`` finds it.

    ``--id`` or ``INVARIANT_SESSION_ID``, else a session the call proves, else
    the most recently moved one at or above here, in any state (ADR-005,
    ADR-027 D11). ``None`` when there is none.
    """
    explicit = explicit or os.environ.get(SESSION_ENV)
    if explicit:
        return ctx.sessions.require(explicit)
    resolution = ctx.sessions.resolve(ctx.cwd, host_session_id=ctx.host_session_id)
    if resolution.proven:
        return resolution.session
    return ctx.sessions.handoff_candidate(ctx.cwd, ctx.host_session_id)


def cmd_session_report(args) -> int:
    """Record how this session stands: done, working, stuck, blocked or needs-user
    (ADR-027 D1, ADR-038 D9).

    An event, as a handoff is: legal in every state, a ``reports`` entry and a
    standstill row. The oracle reads it; nothing is started or stopped here.
    The text never spells ``session <id> (``, the binding contract.
    """
    ctx = Context(session_id=args.id)
    session = _event_session(ctx, args.id)
    if session is None:
        raise UsageError(
            "no session to report on: none is registered at or above this "
            "directory.\n"
            "  Name one: invariant session report --outcome <outcome> --id <id>"
        )
    updated = ctx.sessions.record_report(session.id, args.outcome, args.note)
    report = updated.reports[-1]
    lines = [f"reported {args.outcome} for {updated.name} [{updated.id}], in {updated.state}"]
    if report.get("note"):
        lines.append(f"  note: {report['note']}")
    return emit(
        args,
        {"session": updated.id, "session_name": updated.name, "report": report},
        "\n".join(lines),
    )


def cmd_session_next(args) -> int:
    """Hand this window over to the next session (ADR-038 D1 to D6).

    The session is the one ``session report`` resolves. Live with
    deliverables open it hands over to its own continuation; torn down, to the
    queue's first runnable entry; live with nothing open it is refused (exit
    2). ``--dry-run`` prints the choice and changes nothing; ``--wait`` runs the
    hand-over here; by default it is started detached and this returns. Never
    prints ``session <id> (``.
    """
    from .session_next import kind_of

    ctx = Context(session_id=args.id)
    session = _event_session(ctx, args.id)
    if session is None:
        raise UsageError(
            "no session to hand over: none is registered at or above this directory.\n"
            "  Name one: invariant session next --id <id>"
        )
    kind_of(session, ctx.sessions.machine)
    window = _this_window(ctx, session)
    exit_, why = _window_ends(ctx, session, window, args.keep_open)
    final = session.final_landing is not None
    order = _hand_over_order(ctx, session, window, end=exit_ == "scheduled", final=final)
    document = {"session": session.id, "verdict": None, "candidate": None, "reasons": [],
                "order": order.to_dict(), "started": False, "outcome": None}
    if args.dry_run:
        hands, _wait = _hand_over_hands(order)
        verdict = hands.choose(order)
        candidate = verdict.candidate
        document.update(verdict=verdict.verdict, reasons=list(verdict.reasons),
                        candidate=({"ref": candidate.ref, "entry": candidate.entry,
                                    "resumes": candidate.resumes, "note": candidate.note}
                                   if candidate else None),
                        hold=verdict.hold, skipped=list(verdict.skipped),
                        out_of_rank=verdict.out_of_rank)
        named = f"{candidate.entry or 'new'} {candidate.ref}" if candidate else "nothing"
        lines = [f"would hand {session.name} over to {named} ({verdict.verdict})", "  why:"]
        lines += [f"    - {reason}" for reason in verdict.reasons]
        lines.append("  nothing was started (--dry-run)")
        return emit(args, document, "\n".join(lines))
    if args.wait:
        result = run_hand_over(order)
        document.update(result.to_dict(), started=True)
        return emit(args, document, "\n".join(result.lines))
    _handoff_closer().hand_over(order)
    document["started"] = True
    ends = ("this window ends once it is running" if exit_ == "scheduled"
            else f"this window stays open: {why}")
    return emit(args, document, f"handing {session.name} over to the next session, "
                                f"detached; {ends}")


def run_hand_over(order):
    """Run one hand-over here, with the real hands (ADR-038 D1): its result."""
    from .session_next import HandOver

    hands, bind_wait = _hand_over_hands(order)
    result = HandOver(order, hands, bind_wait, failover=hands.parts.failover).run()
    result.lines += hands.parts.said
    return result


def _hand_over_limits(manifest, session_id: str) -> dict:
    """What withholds a hand-over, from the chain ledger (ADR-038 D4): the
    user's pause, the weekly-usage hold, the day's starts and the machine's
    live chains (this session's own start not counted), and the machine cap.
    A seam: the suite replaces it where a test asks the real choice."""
    from ..oracle import chainstep
    from . import space_wiring
    from .setting_wiring import unallowed

    index = _project_index()
    # Where the user's own file cannot be read ``held`` says so, in the place of the week's share.
    asked, held = chainstep.own_settings(_user_limits, unallowed)
    asked = asked or chainstep.UserLimits()
    limits = chainstep.limits(index.home, str(manifest.state_root), time.time(),
                              reading=_oracle_plan_usage(index)(), cap=asked.weekly_max)
    own = any(start.get("session") == session_id for start in limits["current"])
    # A loosened setting comes before the space, and holds the session's own continuation too.
    short = None if held else chainstep.space_hold(space_wiring.standing())
    return {"paused": limits["paused"], "usage": held.reason if held else limits["usage"],
            "space": short.reason if short else None,
            "started_today": limits["started_today"],
            "machine_live": max(0, limits["machine_live"] - (1 if own else 0)),
            "machine_cap": asked.machine_cap}


def _real_hand_over_probe():
    from ..hosts.claude_code_launch import ClaudeCodeProbe

    def host_of(pid: int) -> str | None:
        for record in ClaudeCodeProbe().host_processes():
            if record.pid == pid:
                return record.session_id
        return None

    return host_of


def _hand_over_probe():
    """The host session id a process runs, from the host's per-process records
    (ADR-038 D2). A seam: no test reads the real ``~/.claude``."""
    return _real_hand_over_probe()


def _hand_over_hands(order):
    """The real hands of a hand-over and its bind wait (ADR-038 D1): the
    composition root's join of the project's records, the ledger and the host.
    Its end is forced after ``oracle.chain.kill_after`` (ADR-042 D2); a
    successor's activity is its host's attention record (ADR-042 D9)."""
    from ..core.manifest import DEFAULT_CONTINUE_PROMPT
    from ..domains.session import record_landing_outcome
    from ..oracle import chain
    from ..oracle.closehost import end_then_close_tab
    from ..oracle.notify import Notification
    from ..oracle.scan import pid_exists
    from ..oracle.talk import typist
    from . import host_close
    from .session_next import CliHandOverHands, HandOverParts

    manifest = Manifest.locate(Path(order.root))
    index = _project_index()
    key = str(manifest.state_root)
    entry = index.get(key)
    if entry is None:
        raise UsageError(
            f"{order.root} is not registered with the oracle, whose ledger a hand-over "
            f"records in; register it with invariant oracle projects add {order.root}"
        )
    store = JsonStore(manifest.state_root)
    sessions = SessionDomain(manifest, store)
    settings = chain.ChainSettings.from_manifest(manifest)
    step = _oracle_chain_step(index, _oracle_notifier())
    seams = _oracle_host_seams()
    attention = host_close.window_seams(manifest.state_root).attention

    def session():
        found = sessions.get(order.session_id)
        if found is None:
            raise UsageError(f"session {order.session_id} is not on record here")
        return found

    def end_process(pid: int) -> list[str]:
        facts = seams.facts(pid)
        if facts is None or not facts.is_host:
            return [f"process {pid} is not Claude; nothing was ended"]
        return end_then_close_tab(pid, facts.tty, seams)

    def facts(pid: int):
        found = seams.facts(pid)
        return (found.start, found.tty) if found is not None else (None, None)

    def type_line(tty: str, line: str):
        with typist(index.home, tty):
            return _chain_typer()(tty, line)

    def notify(line: str) -> None:
        _oracle_notifier().notify(Notification(title=f"invariant: {entry.name}",
                                               subtitle="hand-over", message=line,
                                               sound="Glass"))

    parts = HandOverParts(
        key=key, name=entry.name, root=order.root, session=session,
        machine=sessions.machine, sessions=lambda: sessions,
        queue=lambda: _queue_of(manifest), step=step,
        limits=lambda: _hand_over_limits(manifest, order.session_id),
        inputs=lambda: step.settled_inputs(key, entry.name, order.root, order.session_id,
                                           time.time()),
        start=step.hands.start,
        host_of=_hand_over_probe(), alive=pid_exists, end_process=end_process,
        end_window=lambda o: host_close.end_landed_window(
            o.pid, o.host, o.prompts, host_close.WindowSeams(host=seams, attention=attention),
            force_after=settings.kill_after),
        facts=facts, type=type_line, notify=notify,
        record=lambda outcome: record_landing_outcome(store, order.session_id, outcome),
        continue_prompt=DEFAULT_CONTINUE_PROMPT, activity=attention,
        failover=settings.failover, beside=step.beside,
    )
    return CliHandOverHands(parts), settings.bind_wait


def cmd_session_brief(args) -> int:
    """Record this session's account of its queue entry's brief (ADR-031 D17).

    ``met``, or ``left "<line>" --carried-by <id>...``: the entry is the
    started one naming this session, and each carrier must be an open entry
    other than it or an open work item; ``session.brief_accounted`` holds the
    merge until this is recorded. A refusal writes nothing.
    """
    ctx = Context(session_id=args.id)
    session = _event_session(ctx, args.id)
    if session is None:
        raise UsageError(
            "no session to account for: none is registered at or above this "
            "directory.\n"
            "  Name one: invariant session brief met --id <id>"
        )
    queue = _queue_domain(ctx)
    entry = queue.serving_session(session.id)
    if entry is None:
        raise UsageError(
            f"no started queue entry names session {session.id}: only a session the "
            f"queue started owes an account of its brief. Nothing was recorded"
        )
    carriers = [c for c in (args.carried_by or []) if c]
    if args.state == "left":
        problems = queue.carrier_problems(carriers, entry.id)
        if problems:
            raise UsageError(
                f"{'; '.join(problems)}. Queue the rest first (invariant queue add "
                f"<ref> --brief ... --priority ...), then name it with --carried-by. "
                f"Nothing was recorded"
            )
    updated = ctx.sessions.record_brief(session.id, args.state, args.left, carriers,
                                        entry=entry.id)
    brief = updated.brief or {}
    text = f"{entry.id}'s brief: {args.state}"
    if brief.get("carried_by"):
        text += f"; the rest is carried by {', '.join(brief['carried_by'])}"
    return emit(args, {"session": updated.id, "entry": entry.id, "brief": brief}, text)


def _with_debts(ctx: Context, note: str) -> str:
    """``note`` with the project's open step debts after it, on the same line
    (ADR-021 D4), so the next session starts knowing them. Only the step,
    the count and the commit ride it, never a run's output."""
    from ..core import steps as steps_reader

    owed = steps_reader.debts_line(steps_reader.open_debts(ctx.store))
    return f"{note} · {owed}" if owed else note


def _handoff_steps(ctx: Context, session, main_checkout, args) -> None:
    """Run the steps due at ``session.before_handoff``, then judge them and
    the ``session.after_merge`` steps' hold, which are never run here; a
    blocking verdict refuses the handoff before anything is recorded."""
    from ..core import steps as steps_reader
    from ..domains.steps import StepsDomain

    before = steps_reader.due(ctx.manifest, steps_reader.BEFORE_HANDOFF)
    held = steps_reader.due(ctx.manifest, steps_reader.AFTER_MERGE)
    if not before and not held:
        return
    if before:
        StepsDomain(ctx.manifest, ctx.store).run_due(
            steps_reader.BEFORE_HANDOFF, session=session.to_dict(), cwd=Path(main_checkout)
        )
    due = [*before, *held]
    rule_ctx = RuleContext(
        manifest=ctx.manifest, cwd=Path(main_checkout), session=session.to_dict(),
        pipeline=_pipeline_dict(ctx, session.id),
    )
    verdicts = evaluate([step.rule_id for step in due], rule_ctx)
    blocked = any(v.blocks for v in verdicts)
    report_verdicts(verdicts, args, _ways_past(rule_ctx, verdicts, HELD) if blocked else ())
    if blocked:
        _record_cli_refusal(ctx, session, verdicts)
        raise GateFailure(
            "a project step refused the handoff — nothing was recorded or "
            "launched",
            verdicts=verdicts,
        )


def _pipeline_dict(ctx: Context, session_id: str) -> dict | None:
    pipeline = ctx.pipelines.current(session_id)
    return pipeline.to_dict() if pipeline else None


def cmd_session_plan(args) -> int:
    """The deliverable set this session owes: add, tick, untick, drop, show.

    **Nested subparsers rather than `session files`' flat `action` + positional
    shape**, because the argument shapes genuinely differ where that command's
    do not: `files` takes a list of paths for both of its actions, while `add`
    takes one free-text title, three actions take an integer, and `show` takes
    nothing. Flattened, the parser could only accept a string and the command
    would hand-roll the type check — so `plan done abc` would reach the domain
    and come back as "no deliverable 'abc' in session …", a report about the
    plan for what is a malformed command. One function still serves all five,
    so the dispatch stays in one place.

    `add` takes exactly ONE positional, so a lost quote is a usage error rather
    than a truncated title. That is the same failure the domain's own length
    bound catches from the other direction — a shell handing a whole list over
    as one argument — and both refusals are cheaper than a plan entry that
    silently says half of what was meant.

    Every action prints the WHOLE plan, and the same JSON document. A mutation
    that reported only itself would leave the caller re-running `show` to see
    the numbering it just changed, and two output shapes for one subcommand is
    two things for a consumer to parse.
    """
    ctx = Context(session_id=args.id)
    session = ctx.require_session()
    action = args.plan_action
    if action == "add":
        session = ctx.sessions.plan_add(session.id, args.title)
    elif action == "done":
        session = ctx.sessions.plan_done(session.id, args.n)
    elif action == "reopen":
        session = ctx.sessions.plan_reopen(session.id, args.n)
    elif action == "remove":
        session = ctx.sessions.plan_remove(session.id, args.n)
    return emit(args, _plan_payload(session), _plan_text(session))


def _plan_payload(session) -> dict:
    """The plan as a machine reads it.

    ``planned`` and ``complete`` are SEPARATE keys and neither is derivable
    from the other by a consumer that only has one. ``planned`` is "a checklist
    exists"; ``complete`` is "and nothing on it is open". Collapsed into a
    single flag, a session that never recorded a plan is indistinguishable from
    one that finished its plan — so a reviewer switching mode on it either
    defers the merge forever on every project that does not keep checklists, or
    passes every unplanned session as finished. ``core.plan.progress`` is where
    the distinction is computed, once, for exactly this reason.
    """
    progress = plan_reader.progress(session.plan)
    return {
        "session": session.id,
        "name": session.name,
        "plan": plan_reader.entries(session.plan),
        "total": progress.total,
        "done": progress.done,
        "next": progress.remaining[0]["title"] if progress.remaining else None,
        "planned": progress.total > 0,
        "complete": progress.complete,
    }


def _plan_text(session) -> str:
    """The plan as a person reads it.

    The entries come from ``core.plan.render_lines`` rather than from a second
    renderer here. There will be another caller — the state a host injects at
    the top of a turn — and two renderings of one list is two chances for the
    numbers printed to disagree with the numbers the commands take.
    """
    progress = plan_reader.progress(session.plan)
    lines = [
        (
            f"plan for session {session.id} ({session.name}) — "
            f"{progress.done}/{progress.total} done"
        )
    ]
    lines += [f"  {line}" for line in plan_reader.render_lines(session.plan)]
    if progress.remaining:
        lines.append(f"  next: {progress.remaining[0]['title']}")
    elif not progress.total:
        lines.append(
            '  record what is owed: invariant session plan add "<deliverable>"'
        )
    return "\n".join(lines)


def _plan_fraction(session) -> str:
    """`2/5`, or `-` where no plan was ever recorded."""
    total = session.plan_total
    return f"{session.plan_done_count}/{total}" if total else "-"


def cmd_session_turn(args) -> int:
    """``session turn``: the plug-in's handler over ``domains/landing`` (ADR-046 D16)."""
    from .commands.session import turn_command

    ctx = Context(session_id=args.id)
    # Who lands is asked from anywhere, the main checkout included.
    session = ctx.current_session(strict=False) if args.show else ctx.require_session()
    return turn_command(
        args, session=session, landing=ctx.landing, emit=emit,
        say=lambda line: print(line, file=sys.stderr), refuse=UsageError)


def cmd_session_patch(args) -> int:
    """``session patch``: the plug-in's handler over ``domains/patches`` (ADR-046 D14)."""
    from ..domains.telling import standing
    from .commands.session import patch_command

    ctx = Context(session_id=args.id)
    # What was asked for is looked at from anywhere, the main checkout included.
    reads = args.verb in ("list", "show")
    session = ctx.current_session(strict=False) if reads else ctx.require_session()
    return patch_command(args, session=session, patches=ctx.patches, emit=emit, standing=standing)


def cmd_session_parts(args) -> int:
    """``session parts``: the plug-in's handler over ``domains/looks`` (ADR-046 D22)."""
    from .commands.session import parts_command

    ctx = Context(session_id=args.id)
    return parts_command(args, session=ctx.require_session(), looks=ctx.looks, emit=emit,
                         refuse=UsageError)


def cmd_session_sync(args) -> int:
    """``session sync``: the plug-in's handler over ``domains/landing`` (ADR-046 D17)."""
    from .commands.session import sync_command

    ctx = Context(session_id=args.id)
    return sync_command(args, session=ctx.require_session(), landing=ctx.landing, cwd=ctx.cwd,
                        emit=emit)


def cmd_session_reap(args) -> int:
    ctx = Context()
    reaped = ctx.sessions.reap_stranded(dry_run=args.dry_run)
    verb = "would abandon" if args.dry_run else "abandoned"
    text = (
        "\n".join(f"  {verb} {s.id} ({s.name}) — worktree and branch both gone"
                   for s in reaped)
        or "  nothing to reap"
    )
    return emit(args, {"reaped": [s.id for s in reaped]}, text)


def cmd_session_review(args) -> int:
    """Evaluate the review gates, and advance if they hold.

    Documented in two places and implemented in none — the CLI rejected it as
    an unknown subcommand while `CLAUDE.md` and the CLI reference both told
    people to run it. A doc-promised check that was never written is the exact
    thing this library exists to make impossible, so it is written rather than
    deleted from the docs.

    The gates themselves live in the domain's ``_advance`` now, where every
    route — including the generic ``session transition`` — runs them. This
    command used to carry its own copy of the gate list, which is exactly how
    the generic path came to have none (AUD-05).
    """
    ctx = Context(session_id=args.id)
    session = ctx.require_session()

    machine = ctx.sessions.machine
    if not machine.can(session.state, "reviewed"):
        legal = ", ".join(machine.next_states(session.state)) or "(none)"
        raise UsageError(
            f"session {session.id} is {session.state!r}; review is not legal "
            f"from there.\n  Legal from {session.state!r}: {legal}"
        )

    try:
        ctx.sessions.transition(
            session.id, "reviewed", reason=args.reason or "review gates evaluated",
            force=args.force, cwd=ctx.cwd,
        )
    except GateFailure as exc:
        _report_refusal(exc.verdicts, args,
                        ctx.sessions.ways_past(session, exc.verdicts, "reviewed", cwd=ctx.cwd))
        _record_cli_refusal(ctx, session, exc.verdicts)
        raise GateFailure(
            "the review gates refused this session", verdicts=exc.verdicts
        ) from None
    _lift_cli_refusal(ctx, session)
    return emit(
        args,
        {"session": session.id},
        f"session {session.id} reviewed",
    )


def _move_back_start() -> Path | None:
    """Where ``session merge`` and ``session resume`` resolve the project from
    while ``store migrate --to repo`` is under way (ADR-020 D3).

    Mid-move the main checkout finds neither home: its store no longer lists
    the repository and its ``.claude/invariant.yaml`` lands with the merge.
    It refuses everything else, naming the session, but the two commands that
    finish the move run there, the merge from the main checkout as ever, the
    project read from the session's worktree, which the marker names. ``None``
    when no such move is under way or the checkout resolves.
    """
    from ..core import git as gitq
    from ..core import storemigrate

    cwd = Path.cwd()
    common = gitq.common_dir(cwd)
    marker = storemigrate.read_marker(common / "invariant" / "state") if common else None
    if not marker or marker.get("to") != "repo" or not marker.get("worktree"):
        return None
    worktree = Path(marker["worktree"])
    if not worktree.is_dir():
        return None
    try:
        Manifest.locate(cwd)
    except ManifestError:
        return worktree
    return None


def cmd_session_merge(args) -> int:
    ctx = Context(session_id=args.id, manifest_start=_move_back_start())
    session = ctx.require_session()
    text, performed, after = _land_repo(ctx, session, args, force=args.force)
    lines = [text, *_after_merge_lines(ctx, after)]
    if args.force:
        lines += _unrun_after_merge_lines(ctx)
    return emit(
        args,
        {"steps": performed, "verified": True, "after_merge": after},
        "\n".join(lines),
    )


def _unrun_after_merge_lines(ctx: Context) -> list[str]:
    """A forced merge runs no ``session.after_merge`` step, and each one
    that blocks then holds teardown and handoff until it runs (fail closed,
    ADR-001 D25): say so, naming the run that releases it."""
    from ..core import steps as steps_reader

    return [
        f"forced: step {step.name} did not run after the merge; teardown and "
        f"handoff wait until 'invariant step run {step.name}' passes or exits owed"
        for step in steps_reader.due(ctx.manifest, steps_reader.AFTER_MERGE)
        if ctx.manifest.rule_level(step.rule_id).value == "block"
    ]


def _after_merge_lines(ctx: Context, runs: list[dict]) -> list[str]:
    """What each ``session.after_merge`` run did, and what a failing one
    holds (ADR-021 ruling 2, D5). The merge stands whichever it did."""
    from ..core import steps as steps_reader

    lines = []
    for record in runs:
        code = record["exit_code"]
        how = f"exit {code}" if code is not None else "no exit"
        last = steps_reader.last_line(record["tail"])
        lines.append(
            f"after merge, step {record['name']}: {record['outcome']} at "
            f"{steps_reader.short(record['commit'])} ({how})" + (f": {last}" if last else "")
        )
        if record["outcome"] == steps_reader.OWED:
            lines.append("  owed: recorded as a debt, which the next pass of this step clears")
        elif record["outcome"] == steps_reader.FAIL:
            level = ctx.manifest.rule_level(steps_reader.rule_id(record["name"])).value
            lines.append(
                f"  the merge stands; teardown and handoff wait until "
                f"'invariant step run {record['name']}' passes or exits owed"
                if level == "block"
                else f"  the merge stands, and a {level} step holds nothing"
            )
    return lines


def _land_repo(
    ctx: Context, session, args, *, force: bool
) -> tuple[str, list[str], list[dict]]:
    """Land the session: its store leg first, then its repo leg (ADR-014 D6).

    Run in the session's turn to land (ADR-046 D16): a free turn is taken for it,
    one another session has refuses it before anything runs, and it is handed on
    once the steps after the merge are done.
    """
    with ctx.landing.merging(session):
        return _land_in_turn(ctx, session, args, force=force)


def _land_in_turn(
    ctx: Context, session, args, *, force: bool
) -> tuple[str, list[str], list[dict]]:
    """:func:`_land_repo`, the turn held.

    ``session merge`` runs it, and ``session resume`` runs it to finish a
    session whose repo merge failed. Returns the line to print, the git
    steps performed and the ``session.after_merge`` runs, which an unforced
    landing runs once the session is ``merged`` (ADR-021 D2). Raises, having merged nothing, on a refusal before git
    runs; a repo merge that fails is recorded first (a store project only),
    so the session is half-landed and finished by running this again.
    """
    import subprocess

    from ..core import git

    if not session.branch:
        raise UsageError(f"session {session.id} has no branch to merge")
    from . import migrate

    # A queue move's session is told before anything runs: one its marker does
    # not name is refused, whatever --force says (ADR-035 D10, increment 4).
    migrate.queue_move_of(ctx, session)

    main = git.main_checkout(ctx.cwd)
    if main is None:
        raise UsageError("not inside a git repository")

    # Checked BEFORE the merge runs, not after. This used to advance git and
    # then refuse the transition, leaving the branch merged and the record
    # still reading `isolated` — git and the registry disagreeing, which is the
    # phantom-session class arrived at from the other end. A validation that
    # runs after the irreversible step is not a gate, it is a report.
    if not ctx.sessions.machine.can(session.state, "merged"):
        legal = ", ".join(ctx.sessions.machine.next_states(session.state)) or "(none)"
        raise UsageError(
            f"session {session.id} is {session.state!r}; a merge is not legal "
            f"from there, and nothing has been merged.\n"
            f"  Legal from {session.state!r}: {legal}\n"
            f"  Walk it forward first: invariant session transition <state> "
            f"--id {session.id}"
        )

    # The gates the machine declares for this edge, evaluated BEFORE the merge.
    #
    # They were declared and never read: this command checked only that the
    # edge existed, so `merged`'s entry gates were decoration. The merge runs
    # git through a subprocess rather than a tool call, so the pre-tool-use
    # hook never sees it either — between the two, the irreversible step was
    # the least guarded one in the lifecycle.
    #
    # The list comes from the domain (`pending_gates`), not from a copy here:
    # the transition after the merge evaluates the same list inside
    # `_advance`, so what is asked before the irreversible step and what the
    # machine holds every other route to cannot drift apart (AUD-05).
    # The project's `session.before_merge` steps run first, in the worktree,
    # and are recorded, so the gates below read their runs (ADR-021 D3). A
    # forced merge runs none: it passes their gates as it passes any.
    if not force:
        ctx.sessions.run_steps(session, "merged", cwd=ctx.cwd)
    verdicts = ctx.sessions.pending_gates(session, "merged", cwd=ctx.cwd)
    blocking = [v for v in verdicts if v.blocks]
    if blocking and not force:
        _report_refusal(verdicts, args,
                        ctx.sessions.ways_past(session, verdicts, "merged", cwd=ctx.cwd))
        _record_cli_refusal(ctx, session, verdicts)
        raise GateFailure(
            "the merge gates refused this session — nothing has been merged",
            verdicts=verdicts,
        )

    # Finishing a half-landed session: the store must still hold what the
    # record says landed (D6), else the two values are shown and nothing moves.
    finishing = bool((session.landing or {}).get("failed"))
    if finishing:
        _check_store_landing(ctx, session, force)

    # The store leg lands first (ruling 8): units still held are released as
    # `docs unlock` releases them, and a stop there merges nothing.
    lines: list[str] = []
    if ctx.manifest.store is not None and ctx.sessions.open_spans(session):
        pull, out = _release_docs(
            ctx,
            session.id,
            (),
            f"session merge stopped: nothing was merged, and every unit is still "
            f"held. Resolve it in the store's main checkout, then run "
            f"'invariant session merge --id {session.id}' again.",
        )
        if out.closed:
            lines += [*(pull.lines() if pull is not None else []), *_lock_lines(out)]
        session = ctx.sessions.require(session.id)

    head = git.resolve_commit(main, session.branch)
    already = finishing and git.branch_is_merged_into(main, session.branch, session.base)
    performed: list[str] = []
    if not already:
        # A queue move's carry holds the queue's lock from here through the
        # fast-forward (ADR-035 D10, increment 4); any other session's is a
        # no-op. Run from the main checkout, never from the branch's own
        # worktree: that merges the branch into itself and the follow-up push
        # pushes an unchanged target, with both commands exiting zero.
        steps = [
            (["git", "switch", session.base], main),
            (["git", "merge", "--ff-only", session.branch], main),
        ]
        with migrate.carrying(ctx, session, main) as carried:
            for command, cwd in steps:
                proc = subprocess.run(
                    command, cwd=str(cwd), capture_output=True, text=True, check=False,
                    env=git.repository_env(cwd),
                )
                performed.append(" ".join(command))
                if proc.returncode != 0:
                    detail = f"{' '.join(command)} failed: {proc.stderr.strip()}"
                    raise UsageError(
                        "\n".join(
                            [
                                *lines,
                                *carried,
                                detail,
                                (
                                    f"Take in {session.base} first, then merge again: "
                                    f"invariant session sync   # in the session's worktree"
                                ),
                                *_merge_failed_lines(ctx, session, detail, head),
                            ]
                        )
                    )
        lines += carried

    if not git.branch_is_merged_into(main, session.branch, session.base):
        raise UsageError(
            f"{session.branch} still is not contained in {session.base} after a "
            f"merge that reported success — verify with 'git branch --contains'"
        )

    landed = git.resolve_commit(main, session.base)
    ctx.sessions.record_repo_landed(session.id, landed)
    lines += _record_landed(ctx, session, landed)
    # Force travels through: the pre-flight above was forced past these same
    # gates, and the domain records the override rather than re-refusing a
    # merge that has already happened.
    merged = ctx.sessions.transition(
        session.id, "merged", reason="ff-merge verified", force=force,
        cwd=ctx.cwd,
    )
    _lift_cli_refusal(ctx, session)
    if not force:
        # A guideline grant given for this landing passed the review and the merge;
        # it is spent where the work has landed (ADR-012 ruling 4).
        _spend_guideline_overrides(ctx, session, verdicts)
    # Asked before the move is recorded finished: a whole move carries the
    # plan page as it stands, so its landing renders none (BUG_173).
    carried_page = migrate.page_carried(merged)
    # A `store migrate` session completes its move once its repository leg
    # has landed: the committed wiring is wired locally only now (ADR-020 D3).
    moved = migrate.finish(ctx, merged, main)
    # The project's `session.after_merge` steps run now, in the main checkout
    # at the merged commit (ADR-021 D2). The merge stands whatever they do: a
    # failing `block` one holds teardown and the handoff through its rule
    # (ruling 2, D5). A forced landing runs none, as a forced edge runs none.
    after = [] if force else ctx.sessions.run_after_merge(merged, cwd=main)
    # The landing's last docs write: the plan page, from the queue as the
    # main checkout holds it once the branch is merged (ADR-032 increment 6).
    planned = [carried_page] if carried_page else _plan_page_lines(ctx)
    verb = "already merged" if already else "merged"
    return (
        "\n".join(
            [
                *lines,
                f"{verb} {session.branch} into {session.base} (containment verified)",
                *moved,
                *planned,
                *_push_after_landing(ctx),
            ]
        ),
        performed,
        after,
    )


def _push_after_landing(ctx: Context) -> list[str]:
    """Push the store after the landing when ``sync.push_after_landing`` is on
    (ADR-014 D7), once its privacy screen passed every outgoing commit (D8).

    Not part of the landing: the session is merged whatever the push does,
    and a push that did not publish is named with the command that retries it.
    """
    if ctx.manifest.store is None:
        return []
    from ..core import storesync

    sync = storesync.settings(ctx.manifest)
    if not sync.push_after_landing:
        return []
    root = ctx.manifest.store.root
    notes = _ensure_store_hooks(root)
    out = storesync.push(root, sync, store_attribution_trailers(root))
    lines = [*notes, *out.lines()]
    if not out.published:
        lines.append(
            "the session is merged; push after landing did not publish the store. "
            "'invariant store push' retries it."
        )
    return lines


def _merge_failed_lines(ctx: Context, session, detail: str, head: str | None) -> list[str]:
    """Record a failed repo merge (D6) and say what the session now is.

    A store project records it on the landing record; with its docs landed
    the session is half-landed. An in-repo project records nothing.
    """
    updated = ctx.sessions.record_repo_failure(session.id, detail, head)
    if updated.landing is None:
        return []
    finish = (
        f"'invariant session merge --id {session.id}' or 'invariant session "
        f"resume {session.name}' finishes it once the cause is fixed; nothing "
        f"is rolled back (ruling 8)."
    )
    if updated.landing_state == "half_landed":
        return [
            (
                f"session {session.id} is half-landed: its docs landed in store "
                f"{_landing_store_name(ctx, updated)} at {updated.landing['store'][:12]}, and its "
                f"code did not. {finish}"
            )
        ]
    return [f"the failed merge is recorded on session {session.id}. {finish}"]


def _landing_store_name(ctx: Context, session) -> str:
    """The store a session's docs landed in, by name: the project's, or the
    one a ``store migrate`` session writes (ADR-014 D12)."""
    root = ctx.sessions.store_root_of(session)
    return root.name if root is not None else "?"


def _check_store_landing(ctx: Context, session, force: bool) -> None:
    """Before finishing a half-landed session, check the store still holds the
    sha its docs landed at (D6). A mismatch stops with both values, or, forced,
    is recorded as an override and the finish goes on."""
    mismatch = ctx.sessions.store_landing_mismatch(session)
    if mismatch is None:
        return
    recorded, now = mismatch
    if not force:
        raise UsageError(
            f"session {session.id}'s record says its docs landed in store "
            f"{_landing_store_name(ctx, session)} at {recorded}, and the store's main line "
            f"(HEAD {now or 'unreadable'}) does not contain it: its history was "
            f"rewritten since, by a replay or by hand. Nothing was merged.\n"
            f"  Check the docs are on the store's main line, then finish it "
            f"anyway with 'invariant session merge --force --id {session.id}', "
            f"which records the override."
        )
    ctx.sessions.record_landing_override(session.id, recorded, now)


def cmd_session_push(args) -> int:
    import subprocess

    ctx = Context(session_id=args.id)
    session = ctx.require_session()

    # `pushed`'s entry gates, read from the machine. `session.push_enabled`
    # used to be duplicated here as a hardcoded `if`, so the policy lived
    # twice and only the copy the machine did not own ever ran (AUD-05).
    # Evaluated BEFORE the push, because a push is a remote event: refusing
    # the transition after it would leave the remote changed and the record
    # not. The gates first, then the structural check — the policy verdict
    # ("publishing is not a session step here") is the useful refusal, and
    # the barrier already refuses any state the edge would.
    verdicts = ctx.sessions.pending_gates(session, "pushed", cwd=ctx.cwd)
    blocking = [v for v in verdicts if v.blocks]
    if blocking and not args.force:
        _report_refusal(verdicts, args,
                        ctx.sessions.ways_past(session, verdicts, "pushed", cwd=ctx.cwd))
        raise GateFailure("the push gates refused this push", verdicts=verdicts)

    if not ctx.sessions.machine.can(session.state, "pushed") and not args.force:
        legal = ", ".join(ctx.sessions.machine.next_states(session.state)) or "(none)"
        raise UsageError(
            f"session {session.id} is {session.state!r}; a push is not legal "
            f"from there, and nothing has been pushed.\n"
            f"  Legal from {session.state!r}: {legal}"
        )

    from ..core import git

    proc = subprocess.run(
        ["git", "push", args.remote, session.base],
        cwd=str(ctx.cwd),
        capture_output=True,
        text=True,
        check=False,
        env=git.repository_env(ctx.cwd),
    )
    if proc.returncode != 0:
        raise UsageError(f"push failed: {proc.stderr.strip()}")
    ctx.sessions.record_push(session.id, cwd=ctx.cwd, force=args.force)
    return emit(args, {"pushed": True}, f"pushed {session.base} to {args.remote}")


def _session_chained(manifest, session_id: str) -> bool:
    """Whether ``session_id`` was started from a queue entry (ADR-038 D6).

    An entry of the project's queue whose ``session`` is the session, in any
    state. A queue that cannot be read is not chained: the window stays.
    """
    try:
        queue = _queue_of(manifest).list()
    except Exception:  # noqa: BLE001 - an unreadable queue errs toward an open window
        return False
    return any(entry.session == session_id for entry in queue.entries)


def _landing_attention(ctx, host_id: str | None):
    """The host's attention record at the landing: ``(prompts, background, pid)``.

    No record, or one that cannot be read, stamps ``None`` for both counts:
    nothing then proves the window free. A record with no ``prompts`` counts
    from nothing.
    """
    from ..oracle.attention import AttentionStore

    if not host_id:
        return None, None, None
    try:
        record = AttentionStore(ctx.store).read(host_id)
    except Exception:  # noqa: BLE001 - an unreadable record is a null stamp
        return None, None, None
    if record is None:
        return None, None, None
    ledger = record.background if isinstance(record.background, dict) else {}
    prompts = record.prompts if isinstance(record.prompts, int) else 0
    return prompts, tuple(sorted(ledger)), record.pid


@dataclass(frozen=True)
class _Window:
    """The window a landing or a hand-over is about: its host session, the
    closer of its host kind, the pid that closer names (``None`` and why
    when none), and the prompt stamp read from its attention record."""

    host: str | None
    closer: Any
    pid: int | None
    why: str
    prompts: int | None
    background: tuple[str, ...] | None


def _this_window(ctx, session) -> _Window:
    """The window that runs ``session``'s host (ADR-031 D4, ADR-038 D1)."""
    host = session.host_session_id
    prompts, background, recorded_pid = _landing_attention(ctx, host)
    kind = ctx.manifest.get("host.kind")
    closer = _landing_closer(kind) if host else None
    why = "no host session is bound to it" if not host else f"host.kind {kind} has no closer"
    pid = None
    if closer is not None:
        pid, why = closer.host_to_end(host, recorded_pid)
    return _Window(host, closer, pid, why, prompts, background)


def _window_ends(ctx, session, window: _Window, keep_open: bool) -> tuple[str, str]:
    """``(exit, why)``: whether ``window`` ends once a successor runs (ADR-031 D3).

    The order: ``--keep-open``, ``end_window: off``, not chained under
    ``chained`` (no queue entry names the session, ADR-038 D6), no window the
    closer will end; else ``scheduled``.
    """
    mode = ctx.manifest.get("oracle.chain.end_window")
    if keep_open:
        return "kept_open", "--keep-open"
    if mode == "off":
        return "off", "oracle.chain.end_window: off"
    if mode == "chained" and not _session_chained(ctx.manifest, session.id):
        return "not_chained", "not a chained session (oracle.chain.end_window: chained)"
    if window.pid is None:
        return "no_closer", window.why
    return "scheduled", ""


def _landing_decision(ctx, session, keep_open: bool):
    """The stamp of a final landing, and the window it names (ADR-031 D2, D3).

    The landing's ``wait`` covers the hand-over: ``end_window_wait`` or two
    bind waits and the close delay, whichever is longer (DEC_ADR_038_I1), so
    the chain step does not fall back while the hand-over still waits.
    """
    from ..domains.session import LandingStamp
    from ..hosts.claude_code_launch import CLOSE_DELAY_SECONDS

    minutes = ctx.manifest.get("oracle.chain.end_window_wait")
    bind = ctx.manifest.get("oracle.chain.bind_wait") or 600
    wait = max(1, round(float(minutes) * 60), 2 * int(bind) + CLOSE_DELAY_SECONDS)
    window = _this_window(ctx, session)
    exit_, why = _window_ends(ctx, session, window, keep_open)
    stamp = LandingStamp(prompts=window.prompts, background=window.background, exit=exit_,
                         wait=wait)
    return stamp, window, why


def _hand_over_order(ctx, session, window: _Window, end: bool, final: bool):
    """The order a hand-over is started with (ADR-038 D1)."""
    from ..core.queue import main_root
    from .session_next import HandOverOrder

    return HandOverOrder(root=str(main_root(Path(ctx.manifest.root))), session_id=session.id,
                         pid=window.pid, host=window.host, prompts=window.prompts, end=end,
                         final=final)


def _start_landing_hand_over(ctx, session, stamp, window: _Window, why: str) -> list[str]:
    """Start the hand-over after a final teardown; the lines to print (ADR-038 D1).

    It starts only for a window the closer names: the window hands over.
    One that cannot be started records the outcome ``failed``.
    """
    kept = f"this window stays open: {why}"
    if window.pid is None or window.closer is None:
        none = (f"no next session is started from here: {window.why}; "
                f"invariant session next starts one")
        return [kept, none]
    order = _hand_over_order(ctx, session, window, end=stamp.exit == "scheduled", final=True)
    try:
        window.closer.schedule(order)
    except Exception as exc:  # noqa: BLE001 - the teardown stands; the window stays
        ctx.sessions.record_landing_outcome(session.id, "failed")
        return [f"this window stays open: the hand-over could not start ({exc})"]
    started = ("the next session starts from the queue once this teardown returns "
               "(invariant session next)")
    if stamp.exit == "scheduled":
        ends = "this window ends once it is running, unless a prompt was typed in it"
        return [f"{started}; {ends}"]
    return [f"{started}; {kept}"]


def cmd_session_teardown(args) -> int:
    ctx = Context(session_id=args.id)
    session = ctx.require_session()
    stamp = window = why = None
    if not session.plan_open:
        stamp, window, why = _landing_decision(ctx, session, args.keep_open)
    try:
        updated = ctx.sessions.teardown(
            session.id,
            remove_worktree=not args.keep_worktree,
            remove_branch=not args.keep_branch,
            # Where the caller is standing, which is the evidence the occupancy
            # precondition is built from (BUG_009). Passed rather than left to
            # default so that the domain reads the *caller's* directory and never
            # this process's, and so that the check is testable without a chdir.
            cwd=ctx.cwd,
            force=args.force,
            landing=stamp,
        )
    except GateFailure as exc:
        # `torn_down`'s gates, asked before anything was removed (ADR-021 D2):
        # a project's `session.before_teardown` step among them.
        _report_refusal(exc.verdicts, args,
                        ctx.sessions.ways_past(session, exc.verdicts, "torn_down", cwd=ctx.cwd))
        _record_cli_refusal(ctx, session, exc.verdicts)
        raise
    removed = []
    if not args.keep_worktree and session.worktree:
        removed.append("worktree")
    if not args.keep_branch and session.branch:
        removed.append(f"branch {session.branch}")
    detail = f" ({', '.join(removed)} removed)" if removed else ""
    lines = [f"session {updated.id} torn down{detail}"]
    if updated.final_landing is not None:
        said = _start_landing_hand_over(ctx, updated, stamp, window, why)
        updated = ctx.sessions.get(updated.id) or updated
        lines += [f"  {line}" for line in said]
    return emit(args, updated.to_dict(), "\n".join(lines))


# -- pipeline ----------------------------------------------------------


def _task_lane(ctx, session, asked: str | None) -> tuple[str | None, str | None]:
    """The route a session's pipeline runs on, and what is said of it: ``asked``, unless the
    queue started the session for an entry with a route of its own (``QueueDomain.lane_for``,
    ADR-045 I26C). A queue that cannot be read has no such entry; a refusal stands."""
    try:
        choice = _queue_domain(ctx).lane_for(session.id, session.name or "", asked)
    except GateFailure:
        raise
    except (InvariantError, OSError):
        return asked, None
    return choice.lane, choice.said


def cmd_pipeline_start(args) -> int:
    ctx = Context(session_id=args.id)
    session = ctx.require_session()
    lane, said = _task_lane(ctx, session, args.methodology)
    pipeline = ctx.pipelines.start(
        session.id,
        methodology=lane,
        task=args.task or "",
        # The baseline watermark every later per-state spend is subtracted
        # from (ADR-002 D3). Without it the first state would have a duration
        # and no spend, because there would be no earlier reading.
        host_session_id=session.host_session_id,
        # The ruleset is pinned from the tree in hand, as its gate reads it.
        session=session.to_dict(),
        cwd=ctx.cwd,
    )
    lines = [f"pipeline {pipeline.methodology} started in {pipeline.state}"]
    if said:
        lines.append(f"  {said}")
    pin = pipeline.ruleset
    if pin is not None and pin.get("digest"):
        lines.append(f"  ruleset {pin['path']} pinned at {pin['digest']}")
    elif pin is not None:
        lines.append(
            f"  ruleset {pin['path']} could not be loaded: {pin.get('error')}\n"
            f"  the landing refuses it until it loads: "
            f"invariant check guidelines.ruleset_valid"
        )
    lines.append("  gates here: invariant pipeline gates")
    return emit(args, pipeline.to_dict(), "\n".join(lines))


def cmd_pipeline_ack(args) -> int:
    ctx = Context(session_id=args.id)
    session = ctx.require_session()
    pipeline = ctx.pipelines.acknowledge(
        session.id, args.rule, args.reason, session=session.to_dict(), cwd=ctx.cwd)
    return emit(
        args,
        pipeline.to_dict(),
        f"acknowledged {args.rule} for this pipeline\n"
        f"  reason: {args.reason}\n"
        f"  it will report as skipped, with that reason, until this pipeline ends",
    )


#: The rule a full run on a change answers to under a sweep cadence.
FULL_RUN_RULE = "sweep.no_full_run"


def _ask_before_a_full_run(ctx, session, kind: str) -> None:
    """The CLI surface of ``sweep.no_full_run``, asked before anything spawns.

    ``pipeline test`` and ``pipeline coverage`` with no ``--selector`` are the
    configured whole-suite and whole-scheme commands by construction, so this
    surface is exact and host-neutral (ADR-010 D5). A verdict that stops the
    work refuses the command having run and recorded nothing — unless an
    ``invariant override`` grant is held, which is spent here, at the delivery
    surface, and recorded with surface ``cli`` like any other spend. A warning
    is printed and the run goes ahead. ``ask`` stops it: there is nobody here
    to ask.

    ``pipeline run`` may have no session to give, and then no grant to spend.
    """
    pipeline = ctx.pipelines.current(session.id) if session else None
    rule_ctx = RuleContext(
        manifest=ctx.manifest,
        cwd=ctx.cwd,
        session=session.to_dict() if session else None,
        pipeline=pipeline.to_dict() if pipeline else None,
        extra={"full_run": kind},
    )
    verdicts = apply_acknowledgements(
        rule_ctx.pipeline, evaluate([FULL_RUN_RULE], rule_ctx)
    )
    for verdict in verdicts:
        if verdict.blocks:
            spent = session and ctx.sessions.consume_override(
                session.id, FULL_RUN_RULE, surface="cli")
            if spent is None:
                choices = _ways_past(rule_ctx, [verdict], AN_ACTION)
                print("\n".join([verdict_text(verdict, choices), "", *way_lines(choices)]),
                      file=sys.stderr)
                raise GateFailure(
                    f"{FULL_RUN_RULE} refused this run; nothing was run or recorded",
                    verdicts=verdicts,
                )
            print(
                f"[override] {FULL_RUN_RULE}: passed deliberately — "
                f"{spent.get('reason', 'overridden')}\n"
                f"        it would have said: {verdict.verdict.message}",
                file=sys.stderr,
            )
        elif verdict.warns:
            print(verdict.render(), file=sys.stderr)


def cmd_pipeline_coverage(args) -> int:
    ctx = Context(session_id=args.id)
    session = ctx.require_session()
    selectors = [s for s in (args.selector or []) if s]
    if not selectors:
        _ask_before_a_full_run(ctx, session, "coverage")
    results = ctx.pipelines.run_coverage_suites(
        session.id, cwd=ctx.cwd, selectors=selectors, ecosystem=args.ecosystem
    )
    return _emit_suites(args, ctx, results, _coverage_lines)


def _emit_suites(args, ctx, records, told) -> int:
    """What each suite just run showed: one as it always was, and each under
    its ecosystem's name where the project declares several (DEC_ADR_045_I3)."""
    if len(ctx.manifest.declared_ecosystems) == 1:
        return emit(args, records[0], told(records[0]))
    text = "\n".join(f"{record['ecosystem']}: {told(record)}" for record in records)
    return emit(args, {"runs": records}, text)


def _coverage_lines(result) -> str:
    lines = [
        # Echo what was actually run. Discovery substitutes values nobody typed
        # — a simulator id most of all — and a wrong one produces a plausible
        # result with no sign of where it came from.
        f"ran: {result['command']}",
        f"suite: {describe_run(result)}",
        f"recorded coverage for {result['files']} file(s)",
    ]
    for path, pct in sorted(result["coverage"].items())[:10]:
        lines.append(f"  {path}  {pct:g}%")
    return "\n".join(lines)


def cmd_pipeline_receipt(args) -> int:
    """The gate receipt, read off the coverage record (ADR-026 D2).

    Exit 0 on a match, 1 otherwise: the reviewer's fast path turns on it, so
    a shell can branch on the status. Writes nothing.
    """
    ctx = Context(session_id=args.id)
    session = ctx.require_session()
    doc = ctx.pipelines.gate_receipt(session.id, session=session.to_dict(), cwd=ctx.cwd)
    if doc["match"]:
        lines = [
            (
                f"receipt: MATCH — the coverage run recorded at "
                f"{str(doc.get('commit'))[:12]} measured this tree"
            ),
        ]
        # With several ecosystems declared, each run on record is vouched for.
        several = len(ctx.manifest.declared_ecosystems) > 1
        floor = f"  coverage.meets_floor: {doc['floor']['message'] or 'passed'}"
        for ecosystem, run in doc["runs"].items():
            coverage = run.get("coverage") or {}
            lines += [f"  {ecosystem}"] if several else []
            lines += [
                f"  ran: {run.get('command')} ({run.get('scope')})",
                f"  suite: {describe_run(run)}",
                *([] if several else [floor]),
                f"  coverage for {len(coverage)} file(s):",
            ]
            lines += [f"    {path}  {pct:g}%" for path, pct in sorted(coverage.items())]
        lines += [floor] if several else []
    else:
        lines = ["receipt: NO MATCH — run the full gates"]
        lines += [f"  - {reason}" for reason in doc["reasons"]]
    emit(args, doc, "\n".join(lines))
    return EXIT_OK if doc["match"] else 1


def cmd_pipeline_status(args) -> int:
    ctx = Context(session_id=args.id)
    session = ctx.require_session()
    pipeline = ctx.pipelines.current(session.id)
    if pipeline is None:
        return emit(args, {"pipeline": None}, "no pipeline is running")
    machine = ctx.pipelines.machine_for(pipeline)
    text = [
        f"pipeline {pipeline.methodology}  task: {pipeline.task or '(unnamed)'}",
        f"  state   {pipeline.state}",
        f"  legal   {', '.join(machine.next_states(pipeline.state)) or '(terminal)'}",
    ]
    pin = pipeline.ruleset
    if pin is not None and pin.get("digest"):
        text.append(f"  ruleset  {pin['path']} @ {pin['digest']}")
    elif pin is not None:
        text.append(f"  ruleset  {pin['path']} could not be loaded at start: {pin.get('error')}")
    if pipeline.overrides:
        text.append(f"  forced  {len(pipeline.overrides)} override(s) recorded")
    audit = audit_line(pipeline.evidence)
    if audit is not None:
        text.append(f"  audit   {audit}")
    unchecked = unchecked_agents(pipeline.evidence)
    forbidden = host_forbidden_models(ctx.manifest)
    if unchecked and forbidden:
        text.append(
            f"  models  not checked against the forbidden list ({', '.join(forbidden)}): "
            f"{', '.join(unchecked)} ran with no model known"
        )
    return emit(args, pipeline.to_dict(), "\n".join(text))


def cmd_pipeline_gates(args) -> int:
    ctx = Context(session_id=args.id)
    session = ctx.require_session()
    if args.state:
        verdicts = ctx.pipelines.evaluate_gates(
            session.id, target=args.state, session=session.to_dict(), cwd=ctx.cwd
        )
        text = "\n".join(verdict_text(v) for v in verdicts) or "no gates on this transition"
        text += f"\n\n{summarise(verdicts)}"
        return emit(args, {"gates": verdicts_payload(verdicts)}, text)

    # No target named: report per destination rather than as one list. Since
    # the gates moved onto the outcomes they protect (BUG_037) the edges out of
    # a state no longer owe the same things, and a flat list would say a review
    # state owes the ship gates while hiding that the retreats owe none of
    # them — which is the misreading the bug was reported as.
    by_target = ctx.pipelines.evaluate_gates_by_destination(
        session.id, session=session.to_dict(), cwd=ctx.cwd
    )
    blocks = []
    for target, verdicts in by_target.items():
        told = "\n".join("  " + verdict_text(v) for v in verdicts) or "  (ungated)"
        blocks.append(f"to {target}:\n{told}")
    flat = [v for verdicts in by_target.values() for v in verdicts]
    seen: dict[str, object] = {}
    for verdict in flat:
        seen.setdefault(verdict.rule_id, verdict)
    text = "\n".join(blocks) or "no transitions from here"
    text += f"\n\n{summarise(list(seen.values()))}"
    return emit(
        args,
        {
            "by_destination": {
                target: verdicts_payload(verdicts)
                for target, verdicts in by_target.items()
            },
            "gates": verdicts_payload(list(seen.values())),
        },
        text,
    )


def cmd_pipeline_advance(args) -> int:
    ctx = Context(session_id=args.id)
    session = ctx.require_session()
    try:
        pipeline, verdicts = ctx.pipelines.advance(
            session.id,
            args.state,
            force=args.force,
            reason=args.reason,
            session=session.to_dict(),
            cwd=ctx.cwd,
        )
    except GateFailure as exc:
        choices = ctx.pipelines.ways_past(
            session.id, exc.verdicts, args.state, session=session.to_dict(), cwd=ctx.cwd)
        _report_refusal(exc.verdicts, args, choices)
        _record_cli_refusal(ctx, session, exc.verdicts)
        raise
    _lift_cli_refusal(ctx, session)
    report_verdicts(verdicts, args)
    _spend_guideline_overrides(ctx, session, verdicts)
    # Said at the advance that begins the build, where a missing doc is still cheap
    # to write (ADR-032 D6).
    snapshot = design_snapshot_taken(pipeline)
    if snapshot is not None and not getattr(args, "json", False):
        for line in design_snapshot_notice(snapshot):
            print(line)
    return emit(
        args,
        {
            "advanced": True,
            "pipeline": pipeline.to_dict(),
            "gates": verdicts_payload(verdicts),
            "design_snapshot": snapshot,
        },
        f"pipeline -> {pipeline.state}  ({summarise(verdicts)})",
    )


#: The family gate a grant naming a pattern, boundary or cochange guideline
#: passes for one evaluation (ADR-012 ruling 4, D12); a judgement guideline's
#: is ``VERDICTS_RULE`` (A4.5).
MECHANICAL_RULE = "guidelines.mechanical_clean"
VERDICTS_RULE = "guidelines.verdicts_complete"


def _spend_guideline_overrides(ctx, session, verdicts) -> None:
    """Spend each guideline grant the advance that just succeeded relied on.

    ADR-012 ruling 4, and manifest.md's four properties of the token. Both
    family gates, ``guidelines.mechanical_clean`` and
    ``guidelines.verdicts_complete``, read a live grant and name what it
    passed in ``Verdict.overridden``; neither spends one, because asking a
    rule must not change the world. This is the delivery surface, so the
    grant is spent HERE, after the advance succeeded, and recorded in
    ``session.overrides`` with surface ``cli``. One path for both gates.

    Only where it decided something. At ``warn`` the gate would not have
    stopped the advance, and a gate still failing on another guideline was
    not passed by the grant (a forced advance went past it); in both the
    grant is held, and said to be. Which is which is
    ``core.rules.grant_outcomes``, the decision a landing records too
    (A4.6), so the record and the spend cannot disagree. ``pipeline
    gates``, ``check``, ``doctor`` and the oracle evaluate the same gates
    and never reach this.
    """
    for evaluated in verdicts:
        for outcome in grant_outcomes(evaluated):
            if outcome.passed is None:
                continue  # passed nothing; the gate's detail names it as unused
            guideline = outcome.guideline
            if not outcome.spent:
                print(
                    f"[override] {guideline}: held, not spent — {outcome.why}",
                    file=sys.stderr,
                )
                continue
            try:
                spent = ctx.sessions.consume_override(session.id, guideline, surface="cli")
            except LockTimeout:
                # The advance is recorded; only the grant is not.
                print(
                    f"[override] {guideline}: passed deliberately, and still held: the "
                    f"session's record is busy, so it could not be marked spent; withdraw "
                    f"it with {withdraw_line(guideline)}",
                    file=sys.stderr,
                )
                continue
            if spent is None:
                continue
            print(
                f"[override] {guideline}: passed deliberately — "
                f"{spent.get('reason', 'overridden')} (spent)\n"
                f"        it would have blocked {outcome.gate}: {outcome.passed}",
                file=sys.stderr,
            )


def _guideline_grant_reach(rc, guideline_id: str) -> str:
    """What the held grant naming ``guideline_id`` still passes, for ``session
    status``: nothing, where the user overturned the verdict and did not give
    the grant over that (BUG_203)."""
    overturn = user_overturn(rc, guideline_id)
    if overturn is not None and guideline_id not in grants_over_overturn(rc):
        return (f"(guideline; passes nothing: the user overturned its verdict "
                f"({overturn.note}), so it is reworked and judged again first)")
    return (f"(guideline; one evaluation of {_family_gate(rc, guideline_id)}, spent by the "
            f"pipeline advance it lets through)")


def _family_gate(rc, guideline_id: str) -> str:
    """The gate a grant naming ``guideline_id`` passes, as the ruleset in the
    tree in hand says; "its family gate" when no ruleset loads there."""
    return guideline_gate_of(rc, guideline_id) or "its family gate"


def cmd_pipeline_build(args) -> int:
    """``invariant pipeline build`` (ADR-041 D1): the ``pipeline`` plug-in's
    handler, its entry imported only here, handed the domain's runner, the
    reason nothing is armed and ``emit`` (ADR-041 D11)."""
    from ..core.builds import arming, unarmed_reason
    from .commands import pipeline as pipeline_plugin

    ctx = Context(session_id=args.id)
    session = ctx.require_session()
    return pipeline_plugin.build_command(
        args,
        run=lambda ecosystem: ctx.pipelines.run_builds(
            session.id, ecosystem=ecosystem, cwd=ctx.cwd
        ),
        unarmed=lambda: unarmed_reason(arming(ctx.manifest, "build")),
        emit=emit,
    )


def cmd_pipeline_lint(args) -> int:
    """``invariant pipeline lint`` (ADR-041 D5): the ``pipeline`` plug-in's
    handler, its entry imported only here, handed the domain's runner, the
    reason nothing is armed and ``emit`` (ADR-041 D11)."""
    from ..core.builds import arming, unarmed_reason
    from .commands import pipeline as pipeline_plugin

    ctx = Context(session_id=args.id)
    session = ctx.require_session()
    return pipeline_plugin.lint_command(
        args,
        run=lambda ecosystem: ctx.pipelines.run_lints(
            session.id, ecosystem=ecosystem, cwd=ctx.cwd
        ),
        unarmed=lambda: unarmed_reason(arming(ctx.manifest, "lint"), "lint"),
        emit=emit,
    )


def cmd_pipeline_run(args) -> int:
    """``invariant pipeline run`` (ADR-046 D18): the ``pipeline`` plug-in's
    handler, its entry imported only here, handed the turn's own runner."""
    from .commands import pipeline as pipeline_plugin

    return pipeline_plugin.run_command(
        args, run=lambda words: _run_in_turn(words, args.id), refuse=UsageError)


def _run_in_turn(words, session_id: str | None) -> int:
    """``words`` run as they are, once the turn is theirs; the exit code.

    A session names the run to whoever waits for it, and neither one nor a
    managed project is needed. ``sweep.no_full_run`` is asked first: this is
    the way named to a refused command, and must not be a way round that rule.
    """
    from ..core.heavyturn import Run
    from ..domains import heavyrun

    ctx = Context(session_id=session_id, required=False)
    session = ctx.current_session(strict=False)
    kind = _full_run_among(ctx, words)
    if kind is not None:
        _ask_before_a_full_run(ctx, session, kind)
    run = Run("a command", of=session.name if session else ctx.cwd.name,
              session=session.id if session else "", project=str(ctx.manifest.root))
    with _heavy_turn().taken(run) as held:
        return heavyrun.as_it_is(words, ctx.cwd, held)


def _full_run_among(ctx, words) -> str | None:
    """The kind of the first whole run among all that ``words`` run: the words
    themselves, every program in them behind its wrappers, and every script
    handed to a shell. Each is read by the rule's own reader, which reads a
    typed call only as far as its first words."""
    from ..core import shell
    from ..core.rules import full_run_in

    line = shlex.join(words)
    programs = [p for script in shell.program_lines(line) for p in script]
    texts = [line, *(shlex.join((p.name, *p.args)) for p in programs),
             *(text for p in programs for text in shell.scripts_of(p))]
    rule_ctx = RuleContext(manifest=ctx.manifest, cwd=ctx.cwd)
    return next(filter(None, (full_run_in(rule_ctx, text) for text in texts)), None)


def cmd_pipeline_test(args) -> int:
    ctx = Context(session_id=args.id)
    session = ctx.require_session()
    if not [s for s in (args.selector or []) if s]:
        _ask_before_a_full_run(ctx, session, "test")
    records = ctx.pipelines.run_test_suites(
        session.id, phase=args.phase, selectors=args.selector, cwd=ctx.cwd,
        ecosystem=args.ecosystem,
    )
    return _emit_suites(args, ctx, records, _test_lines)


def _test_lines(record) -> str:
    status = "passed" if record["passed"] else "FAILED"
    note = f"\n  note: {record['note']}" if record["note"] else ""
    hazards = (
        "\n  hazards: " + ", ".join(record["hazards"]) if record["hazards"] else ""
    )
    return f"{status}  {describe_run(record)}{note}{hazards}"


# -- items -------------------------------------------------------------


def _queue_domain(ctx: Context):
    return _queue_of(ctx.manifest, ctx.store)


class StoreRecordCommitter:
    """The record committer for a queue in an in-repo project's data store
    (ADR-035 D3, D6): ``core/stores.commit_paths`` in the store's main
    checkout, behind ``domains/queue.RecordCommitter``."""

    def __init__(self, root: Path) -> None:
        self.root = Path(root)

    def commit(self, paths, message: str) -> str | None:
        from ..core.stores import commit_paths

        return commit_paths(self.root, paths, message)


class CheckoutCommitter:
    """The record committer for a backlog write in the main checkout (ADR-036
    D2, D4): ``core/git.commit_changed`` at the project root, behind
    ``domains/recordcommit.RecordCommitter``. The paths are made relative to
    the root; one outside it is refused as a value, never committed."""

    def __init__(self, root: Path) -> None:
        self.root = Path(root).resolve()

    def commit(self, paths, message: str) -> str | None:
        from ..core import git

        relative: list[str] = []
        for path in paths:
            try:
                relative.append(Path(path).resolve().relative_to(self.root).as_posix())
            except ValueError:
                return f"{path} is outside the project {self.root}; nothing was committed"
        return git.commit_changed(self.root, relative, message)


#: The lock held over each committed item write (ADR-036 D4), in the state root.
ITEMS_LOCK = "items.lock"


def _items_of(manifest, store: JsonStore | None = None):
    """The one place the CLI builds a ``WorkItemDomain`` for the item commands:
    where ``core/items.commits_on_write`` says so, with the checkout's
    committer and the items lock injected (ADR-036 D2 to D4); otherwise with
    neither, so nothing is committed and no lock is taken."""
    from ..core.items import commits_on_write
    from ..domains.workitem import WorkItemDomain

    if not commits_on_write(manifest):
        return WorkItemDomain(manifest)
    held = store if store is not None else JsonStore(manifest.state_root)
    return WorkItemDomain(manifest, committer=CheckoutCommitter(manifest.root),
                          guard=lambda: held.lock(ITEMS_LOCK))


def _queue_committer(manifest):
    """The committer a ``QueueDomain`` for ``manifest`` is built with: the
    store's, only for a queue in a data store (``Manifest.data_store`` set,
    ``Manifest.store`` ``None``); the Null Object for a repository queue and
    a home store's, which this record leaves as they were (ADR-035 D6)."""
    from ..domains.queue import NoCommit

    link = getattr(manifest, "data_store", None)
    if link is not None and getattr(manifest, "store", None) is None:
        return StoreRecordCommitter(link.root)
    return NoCommit()


def _queue_home(manifest):
    """The ``QueueHome`` a ``QueueDomain`` for ``manifest`` asks under the lock
    (ADR-035 D7, increment 4): the project located again from its root, with
    the committer for that manifest, so a writer that waited out a queue
    move's landing writes and commits in the new home. A project that no
    longer resolves keeps ``manifest`` and its committer, and so does one whose
    configuration changed home (``store migrate`` without ``--records``): that
    landing is ADR-014's, and a home store's queue is left as it was (D6)."""
    root = Path(manifest.root)

    def home():
        try:
            fresh = Manifest.locate(root)
        except (InvariantError, OSError):
            fresh = manifest
        if (fresh.store is None) != (manifest.store is None):
            fresh = manifest
        return fresh, _queue_committer(fresh)

    return home


def _queue_of(manifest, store: JsonStore | None = None):
    """The one place the CLI builds a ``QueueDomain``: the queue commands,
    ``ChainHands``, the landing's re-render. A queue not on this machine is
    refused first, exit 2, naming the link (ADR-035 D12); the committer and
    the home asked under the lock are injected here, the composition root,
    with the gate on an entry's model (ADR-037 D28), ``CliEntryModels``, and the
    project's own route, which another is measured by (ADR-045 I26C)."""
    from ..core.queue import refuse_unavailable
    from ..domains.queue import QueueDomain
    from .signed_entries import CliEntryModels, own_route

    refuse_unavailable(manifest)
    return QueueDomain(manifest, store if store is not None else JsonStore(manifest.state_root),
                       committer=_queue_committer(manifest), home=_queue_home(manifest),
                       models=CliEntryModels(manifest), common=project_common_files,
                       route=lambda: own_route(manifest))


def _registered_queue(selector: str):
    """The queue of a registered project, named as ``oracle projects remove`` names one.

    ``queue add --project`` and ``queue list --project``: a session queues its
    successor in another project (ADR-027 D8). The project's own manifest and
    state root are used, wherever the command runs.
    """
    entry = _project_index().match(selector)
    if not entry.has_manifest:
        raise UsageError(
            f"{entry.name} is registered, but {entry.root or 'its root'} no longer "
            f"carries a manifest. `invariant oracle projects prune` drops it"
        )
    return _queue_of(Manifest.locate(Path(entry.root)))


def _queue_adder(args) -> str:
    """The session ``queue add`` names as the adder, else ``user``.

    With ``--project`` the command may run outside any project, and then no
    session here can be resolved: the adder is ``user``.
    """
    try:
        ctx = Context(session_id=args.id)
    except InvariantError:
        if getattr(args, "project", None) and not args.id:
            return "user"
        raise
    explicit = args.id or os.environ.get(SESSION_ENV)
    if explicit:
        return ctx.sessions.require(explicit).id
    resolution = ctx.sessions.resolve(ctx.cwd, host_session_id=ctx.host_session_id)
    return resolution.session.id if resolution.proven and resolution.session else "user"


def _beside_words(manifest) -> dict[str, str]:
    """Why each queued entry of the project's batch does not run yet, by its id (ADR-046 D5);
    none with no batch on, or where the ledger cannot be read, which its own commands say."""
    from ..oracle import batchview, chainstep

    try:
        projects = chainstep.read_ledger(_project_index().home)["projects"]
    except InvariantError:
        return {}
    state = projects.get(str(manifest.state_root)) or {}
    return ({entry: said["why"] for entry, said in batchview.reasons(state).items()}
            if state.get("batch") else {})


def _queue_lines(queue, in_loop: Collection[str] = (),
                 beside: Mapping[str, str] | None = None) -> list[str]:
    """One row per entry, its brief below it; an entry ``in_loop`` names is
    marked ``[in a loop]`` (ADR-027 D81)."""
    from .commands import queue as queue_plugin

    if not queue.entries:
        return ["the queue is empty"]
    lines = []
    for position, entry in enumerate(queue.entries, start=1):
        extra = f" ({entry.session})" if entry.session else ""
        extra += f" ({entry.reason})" if entry.reason else ""
        extra += " [proposed]" if entry.mode else ""
        extra += queue_plugin.off_words(entry)
        extra += f" (serves {entry.serves})" if entry.serves else ""
        extra += f" (increment {entry.increment})" if entry.increment else ""
        extra += f" (waits on {', '.join(entry.waits_on)})" if entry.waits_on else ""
        extra += queue_plugin.changes_words(entry) + queue_plugin.joined_words(entry)
        extra += f" (retry of {entry.retry_of})" if entry.retry_of else ""
        extra += f" (triage of {entry.triage_of})" if entry.triage_of else ""
        extra += f" (resumes {entry.resumes})" if entry.resumes else ""
        extra += queue_plugin.runs_words(entry)
        extra += {"rank": " (by rank)", "hand": " (by hand)"}.get(entry.placed, "")
        extra += " [in a loop]" if entry.id in in_loop else ""
        lines.append(
            f"  {position}. {entry.id}  {entry.state:<8} {entry.ref}{extra}  "
            f"[{entry.added_by}]"
        )
        if entry.brief:
            first, *more = entry.brief.splitlines()
            lines.append(f"       brief: {first}{' …' if more else ''}")
        if beside and entry.id in beside:
            lines.append(f"       {beside[entry.id]}")
    return lines


def _queue_document(domain, queue) -> dict:
    return {
        "path": str(domain.path),
        "next": queue.next,
        "entries": [entry.to_dict() for entry in queue.entries],
    }


def _page_notes(domain) -> None:
    """Why an edit's render of the plan page wrote nothing, or its commit made
    none, on stderr, so ``--json`` output stays one document (ADR-032
    increment 6, ADR-035 D6)."""
    for note in domain.notes:
        print(note, file=sys.stderr)


def cmd_queue_render(args) -> int:
    """Render the plan page beside the queue now (ADR-032 D11, increment 6)."""
    domain = (_registered_queue(args.project) if args.project
              else _queue_domain(Context()))
    out = domain.render()
    _page_notes(domain)
    if out.path is None:
        return emit(args, {"path": None, "reason": out.reason}, f"no plan page: {out.reason}")
    document = {"path": out.relpath, "status": out.status, "written": out.written}
    said = {"new": "new", "current": "current, not written", "stale": "stale, written",
            "edited": "edited by hand, written over"}
    return emit(args, document, f"{out.relpath}: {said.get(out.status, out.status)}")


def _plan_page_lines(ctx) -> list[str]:
    """The landing's last docs write: the plan page rendered again from the
    main checkout's queue once the branch is merged (ADR-032 increment 6).
    It never fails the landing; a project with no page home says nothing."""
    try:
        domain = _queue_domain(ctx)
        out = domain.render()
    except (InvariantError, OSError) as exc:
        return [f"plan page not rendered: {exc}"]
    if out.path is None:
        return list(domain.notes)
    return [f"plan page {out.relpath}: {out.status}", *domain.notes]


def _own_words(source: str | None) -> str | None:
    """A task's words from ``--brief-file``, line ends as they are; ``-`` is what comes in."""
    if source is None:
        return None
    try:
        raw = sys.stdin.buffer.read() if source == "-" else Path(source).read_bytes()
        return raw.decode("utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise UsageError(f"the task's words cannot be read from {source}: "
                         f"{getattr(exc, 'strerror', None) or 'they are no text'}; nothing was "
                         f"queued") from exc


def _typed_yes(args) -> Callable[[list[str], dict, str], str | None] | None:
    """What asks the user at a terminal for a yes to an entry's route, and answers who gave it
    (ADR-045 I26C); ``None`` where nobody is there to ask."""
    if getattr(args, "json", False) or not _stdin_is_terminal():
        return None

    def yes(shown: list[str], _payload: dict, question: str) -> str | None:
        if not _asked_here(shown, question):
            return None
        return (args.by or "").strip() or os.environ.get("USER") or "the user"

    return yes


def cmd_queue_add(args) -> int:
    """Put work on the project's queue (ADR-027 D2): an item id or a label.

    The adder is the session the call resolves (``--id``, the variable, or a
    proven session), else ``user``. A session's entry with no ``--at`` is
    placed by rank, and a session's free label names ``--priority`` (ADR-031
    D10); a user's is appended. ``--project`` queues in another registered
    project; ``--propose`` makes the entry one the oracle offers and never
    starts on its own (ADR-027 ruling 9). ``--waits-on`` names the entries and
    work items it waits on (ruling 22, D67); what the check said is printed.
    ``--retry-of`` adds a retry of a failed entry, linked to it (ruling 23, D77).
    ``--model`` names the model the entry's window runs on; at or above the
    user's minimum model the add waits for the user's signature (ADR-037
    D23), and a refused or unsigned one writes nothing, exit 1. ``--effort``
    names how long its agent thinks, and ``--sign`` has both signed where the
    model line would not ask (ADR-045 I18B). ``--parts``
    says what the work changes, ``--unknown --why`` that nobody can (ADR-046 D2).

    ``--brief-file`` is a task in the user's own words, which name it too where
    ``REF`` is left out; ``--next`` and ``--after`` say its place in words; and
    ``--methodology`` is its route, one with fewer checkpoints than the project's
    own only with the user's yes (ADR-045 I26C). The file is read before anything
    waits: whoever wrote it may take it away meanwhile.
    """
    from ..core.signing import SigningRefused
    from .commands import queue as queue_plugin
    from .signed_entries import refusal

    parts, unknown = queue_plugin.said_changes(args, UsageError)
    words = _own_words(args.brief_file)
    adder = _queue_adder(args)
    domain = (_registered_queue(args.project) if args.project
              else _queue_domain(Context(session_id=args.id)))
    try:
        entry = domain.add(args.ref, brief=args.brief, added_by=adder, at=args.at,
                           mode="propose" if args.propose else None, serves=args.serves,
                           priority=args.priority, tier=args.tier, increment=args.increment,
                           waits_on=args.waits_on, retry_of=args.retry_of,
                           model=args.model, effort=args.effort, sign=args.sign, by=args.by,
                           parts=parts, unknown=unknown, words=words, next_up=args.next,
                           after=args.after, methodology=args.methodology,
                           yes=_typed_yes(args))
    except SigningRefused as exc:
        return refusal(args, exc)
    _page_notes(domain)
    queue = domain.list()
    position = next(n for n, e in enumerate(queue.entries, start=1) if e.id == entry.id)
    how = ("by rank" if entry.placed else "next" if args.next
           else f"behind {args.after}" if args.after is not None
           else "appended" if args.at is None else f"at position {args.at}")
    document = {"entry": entry.to_dict(), "written": True, "told": list(domain.told),
                **_queue_document(domain, queue)}
    head = f"queued {entry.id}: {entry.ref} ({how}, position {position})"
    return emit(args, document, "\n".join([head, *domain.told, *_queue_lines(queue)]))


def cmd_queue_wait_on(args) -> int:
    """Replace what a queued entry waits on, or ``--clear`` it (ADR-027 ruling 22, D67)."""
    if bool(args.refs) == bool(args.clear):
        raise UsageError("name what the entry waits on, or give --clear; not both")
    domain = _queue_domain(Context())
    entry = domain.wait_on(args.entry, None if args.clear else args.refs)
    _page_notes(domain)
    if not entry.waits_on:
        return emit(args, {"entry": entry.to_dict(), "told": []},
                    f"{entry.id} waits on nothing")
    from ..core.queue import is_entry_id
    from ..core.queue import waits as judge

    queue = domain.list()
    standings = (domain.standings() if not all(map(is_entry_id, entry.waits_on)) else {})
    said = ", ".join(w.why for w in judge(queue, entry, standings))
    return emit(args, {"entry": entry.to_dict(), "told": list(domain.told)},
                "\n".join([f"{entry.id} waits on {said}", *domain.told]))


def cmd_queue_link(args) -> int:
    """Say which work item an entry serves (ADR-027 ruling 18), or ``--clear`` it.

    The backlog mirror skips an item a queued or started entry serves, so a
    label such as ``ADR-029 inc 1`` keeps ``IDEA_060`` from being queued twice.
    """
    if (args.item is None) == (not args.clear):
        raise UsageError("name the work item the entry serves, or give --clear; not both")
    domain = _queue_domain(Context())
    entry = domain.link(args.entry, None if args.clear else args.item)
    _page_notes(domain)
    text = (f"{entry.id} serves {entry.serves}" if entry.serves
            else f"{entry.id} no longer serves a work item")
    return emit(args, {"entry": entry.to_dict()}, text)


def cmd_queue_increment(args) -> int:
    """Say which decision record's increment an entry carries (ADR-031 D20),
    or ``--clear`` it."""
    if (args.ref is None) == (not args.clear):
        raise UsageError("name the increment the entry carries, or give --clear; not both")
    domain = _queue_domain(Context())
    entry = domain.name_increment(args.entry, None if args.clear else args.ref)
    _page_notes(domain)
    text = (f"{entry.id} carries {entry.increment}" if entry.increment
            else f"{entry.id} carries no increment")
    return emit(args, {"entry": entry.to_dict()}, text)


def cmd_queue_join(args) -> int:
    """Name entries that could be one session, or join them once the user says yes
    (ADR-046 D23): the ``queue`` plug-in's handler."""
    from .commands import queue as queue_plugin

    domain = _registered_queue(args.project) if args.project else _queue_domain(Context())
    return queue_plugin.join_command(
        args, queue=domain, after=lambda: _page_notes(domain), emit=emit,
        confirm=_the_users_yes(args, domain.manifest.root, "queue join"))


def cmd_queue_parts(args) -> int:
    """Say what a queued entry's work changes (ADR-046 D2): the ``queue`` plug-in's
    handler, its entry imported only here, handed the queue and ``emit``."""
    from .commands import queue as queue_plugin

    domain = _queue_domain(Context())
    return queue_plugin.parts_command(
        args, queue=domain, refuse=UsageError, after=lambda: _page_notes(domain), emit=emit)


def cmd_queue_mirror(args) -> int:
    """Mirror the backlog onto the queue now (ADR-027 ruling 18).

    What the oracle's chain step does on its own once a minute while the
    project is idle: every open item in a mirrored state goes on the queue
    once, by backlog rank, and a queued mirrored entry leaves when its item
    closes or another live entry serves it. Reads the main checkout's backlog.
    """
    domain = (_registered_queue(args.project) if args.project
              else _queue_domain(Context()))
    out = domain.mirror()
    _page_notes(domain)
    document = {
        "off": bool(out.get("off")),
        "added": [{"entry": e, "ref": r} for e, r in out["added"]],
        "removed": [{"entry": e, "ref": r} for e, r in out["removed"]],
    }
    if out.get("off"):
        return emit(args, document, "oracle.chain.mirror is off: nothing was mirrored")
    lines = [f"added {e} {r}" for e, r in out["added"]]
    lines += [f"removed {e} {r}" for e, r in out["removed"]]
    return emit(args, document, "\n".join(lines) or "nothing to mirror: the queue already "
                                                    "holds the backlog")


def cmd_queue_list(args) -> int:
    """The queue in order; a loop of waits standing on it is an error on each
    entry in it and a line of its own (ADR-027 ruling 25, D81). Exit 0."""
    from ..core.queue import loop_document, loops

    domain = _registered_queue(args.project) if args.project else _queue_domain(Context())
    queue = domain.list()
    found = [loop_document(queue, loop) for loop in loops(queue)]
    beside = _beside_words(domain.manifest)
    lines = _queue_lines(queue, in_loop={e for loop in found for e in loop["entries"]},
                         beside=beside)
    lines += [f"error: a loop holds {', '.join(loop['entries'])}: {loop['loop']}; drop "
              f"{loop['drop']}: {loop['command']}" for loop in found]
    lines += [f"dismissed: {', '.join(queue.dismissed)}"] if queue.dismissed else []
    return emit(args, {**_queue_document(domain, queue), "loops": found,
                       **({"dismissed": queue.dismissed} if queue.dismissed else {}),
                       **({"beside": beside} if beside else {})}, "\n".join(lines))



def _queue_ports(args):
    """What the ``queue`` plug-in's verbs are handed (ADR-045 I7): this project's
    queue, or that of the registered one ``--project`` names, and how every queue
    command prints."""
    from ..core.signing import SigningRefused
    from .commands import queue as queue_plugin
    from .signed_entries import refusal

    project = getattr(args, "project", None)
    domain = _registered_queue(project) if project else _queue_domain(Context())

    def after() -> dict:
        _page_notes(domain)
        return _queue_document(domain, domain.list())

    return queue_plugin.Ports(
        domain, emit=emit, after=after, lines=lambda: _queue_lines(domain.list()),
        unsigned=lambda exc: refusal(args, exc), refused=(SigningRefused,),
        usage=UsageError)


def cmd_queue_verb(args) -> int:
    """``queue unwait``, ``queue remove``, ``queue model``, ``queue put-off`` and ``queue
    dismiss``: the ``queue`` plug-in's (ADR-045 I7, I18B, BUG_287)."""
    from .commands import queue as queue_plugin

    return queue_plugin.queue_command(args, _queue_ports)


def cmd_queue_retry(args) -> int:
    """``queue retry``, the plug-in's too: it adds an entry, so it is handed who adds it, the
    session ``--id`` names or this call resolves (IDEA_042)."""
    from .commands import queue as queue_plugin

    return queue_plugin.retry_command(args, _queue_ports, adder=lambda: _queue_adder(args))


def cmd_queue_accept(args) -> int:
    """Turn a queued proposal into an ordinary entry where it stands: the oracle
    page's Add to queue… (ADR-043 ruling 6, D9, I5). ``--if-queued-at N`` refuses,
    writing nothing, unless it is still queued at position N."""
    domain = _queue_domain(Context())
    accepted = domain.accept(args.entry, expect_at=args.if_queued_at)
    _page_notes(domain)
    queue = domain.list()
    position = next(n for n, e in enumerate(queue.entries, start=1) if e.id == accepted.id)
    document = {"accepted": accepted.to_dict(), **_queue_document(domain, queue)}
    head = (f"accepted {accepted.id}: {accepted.ref}, an ordinary entry at position "
            f"{position}; the chain runs it in its turn")
    return emit(args, document, "\n".join([head, *_queue_lines(queue)]))


def cmd_queue_done(args) -> int:
    """Close a queued or started entry as done by the user's ruling (ADR-027 D76).

    No failed mark, no triage, no retry. A started entry the oracle's chain
    follows also leaves its ledger, its session released; its window is left
    open. Refused (exit 2) for an entry already done or failed, and with
    ``--if-unchanged`` once the queue is another (ADR-045 I7).
    """
    domain = (_registered_queue(args.project) if args.project
              else _queue_domain(Context()))
    was = domain.list().find(args.entry).state
    entry = domain.done(args.entry, args.reason, unchanged=args.if_unchanged)
    _page_notes(domain)
    dropped = _chain_drop_done(domain.manifest, entry) if was == "started" else None
    queue = domain.list()
    document = {"done": entry.to_dict(), "dropped": dropped, **_queue_document(domain, queue)}
    lines = [f"done {entry.id}: {entry.ref} ({entry.reason})"]
    if dropped is not None:
        lines.append(f"the chain let go of {entry.id}: session {dropped.get('session')} is "
                     f"released; its window is left open")
    return emit(args, document, "\n".join([*lines, *_queue_lines(queue)]))


def cmd_queue_prune(args) -> int:
    """The user's one-time removal of ruling 9's triage entries (ADR-038 D3).

    Every entry with ``triage_of`` set is taken off, in any state; one a
    queued entry waits on is kept and named. Nothing runs this on its own.
    """
    if not args.triage:
        raise UsageError("queue prune removes the triage entries ruling 9 left: name "
                         "--triage")
    domain = (_registered_queue(args.project) if args.project
              else _queue_domain(Context()))
    out = domain.prune_triage()
    _page_notes(domain)
    queue = domain.list()
    document = {"removed": [{"entry": e.id, "ref": e.ref} for e in out["removed"]],
                "kept": [{"entry": e.id, "ref": e.ref, "waiters": waiters}
                         for e, waiters in out["kept"]],
                **_queue_document(domain, queue)}
    if not out["removed"] and not out["kept"]:
        lines = ["nothing to prune: no entry is a triage"]
    else:
        lines = [f"removed {e.id}: {e.ref}" for e in out["removed"]]
        lines += [f"kept {e.id}: {e.ref}, which {', '.join(w)} wait on"
                  for e, w in out["kept"]]
    return emit(args, document, "\n".join([*lines, *_queue_lines(queue)]))


def _chain_drop_done(manifest, entry) -> dict | None:
    """The chain ledger's side of ``queue done`` on a started entry: the start the
    oracle follows for it let go, else ``None`` (a project the index does not hold
    has no ledger to drop from)."""
    from ..oracle.chainstep import ChainStep

    index = _project_index()
    try:
        project = index.match(str(manifest.state_root))
    except UsageError:
        return None
    step = ChainStep(index.home, _chain_hands(index), None, ended=_oracle_history(index).note)
    return step.drop_done(project.key, entry.id, entry.reason or "")


def cmd_queue_move(args) -> int:
    """Put an entry at another position. ``--if-queued-at N`` refuses, writing
    nothing, unless it is still queued at position N (ADR-027 increment 3)."""
    ctx = Context()
    domain = _queue_domain(ctx)
    queue = domain.move(args.entry, args.to, expect_at=args.if_queued_at)
    _page_notes(domain)
    return emit(
        args, _queue_document(domain, queue),
        "\n".join([f"moved {args.entry} to {args.to}", *_queue_lines(queue)]),
    )


def _item_fields(pairs: list[str]) -> dict[str, str]:
    """``--field k=v`` pairs, each one honoured or refused — never dropped.

    A pair without ``=`` and a key given twice used to vanish (the first) or
    lose to its last spelling (the second) with the command exiting 0, which
    is the silent drop BUG_074 (a) is about one layer down.
    """
    fields: dict[str, str] = {}
    for pair in pairs:
        key, sep, value = pair.partition("=")
        key = key.strip()
        if not sep or not key:
            raise UsageError(f"--field {pair!r} is not key=value; nothing was filed")
        if key in fields:
            raise UsageError(f"--field {key} is given twice; nothing was filed")
        fields[key] = value
    return fields


def cmd_item_new(args) -> int:
    ctx = Context()
    fields = _item_fields(args.field or [])
    items = ctx.items
    try:
        item = items.new(
            args.type,
            args.title,
            fields=fields,
            body=args.body or "",
            section=args.section,
            after=args.after,
        )
    except GateFailure as exc:
        _report_refusal(exc.verdicts, args, items.ways_past(exc.verdicts))
        raise
    _item_warnings(items)
    return emit(args, item.to_dict(), f"{item.id}  {item.status}  {item.title}")


def _item_warnings(items) -> None:
    """What ``items.decisions_linked`` warned of an item write (ADR-018 D8),
    and why its commit was not made (ADR-036 D4), on stderr, so ``--json``
    output stays one document."""
    for verdict in items.warnings:
        print(verdict.render(), file=sys.stderr)
    for note in items.notes:
        print(note, file=sys.stderr)


def cmd_item_list(args) -> int:
    ctx = Context()
    items = ctx.items.list(item_type=args.type, status=args.status, open_only=args.open)
    if not items:
        return emit(args, {"items": []}, "no matching items")
    return emit(args, {"items": [i.to_dict() for i in items]}, ctx.items.open_table()
                if args.open else "\n".join(
                    f"  {i.id}  {i.status:<16} {i.title}" for i in items))


def cmd_item_show(args) -> int:
    ctx = Context()
    item = ctx.items.get(args.id)
    text = [
        f"{item.id}  [{item.type}]  {item.title}",
        f"  status   {item.status}",
    ]
    if item.fields:
        text.append("  fields   " + ", ".join(f"{k}={v}" for k, v in item.fields.items()))
    if item.residue:
        text.append("  owed     " + "; ".join(item.residue))
    for n, row in enumerate(item.history):
        text.append(("  history  " if n == 0 else " " * 11) + _history_line(row))
    if item.body:
        text.extend(["", item.body])
    return emit(args, item.to_dict(), "\n".join(text))


def cmd_item_transition(args) -> int:
    ctx = Context()
    items = ctx.items
    try:
        # The verdicts are reported by the failure path below; a clean
        # transition has nothing to say about them.
        item, _verdicts = items.transition(
            args.id,
            args.status,
            reason=args.reason,
            force=args.force,
            cwd=ctx.cwd,
            ruling=args.ruling,
            evidence=args.evidence,
        )
    except GateFailure as exc:
        _report_refusal(exc.verdicts, args, items.ways_past(
            exc.verdicts, cwd=ctx.cwd, moving=(args.id, args.status)))
        raise
    _item_warnings(items)
    text = f"{item.id} -> {item.status}"
    if len(item.history) > 1 and item.history[-2].get("intermediate"):
        text += f"  (through {item.history[-2]['to']}, recorded on the ruling)"
    return emit(args, item.to_dict(), text)


def cmd_item_set(args) -> int:
    """Change an item's fields, one history row per field (DEC_ADR_023)."""
    ctx = Context()
    changes = [
        *(("set", *_item_pair("--field", p)) for p in args.field or []),
        *(("add", *_item_pair("--add", p)) for p in args.add or []),
        *(("remove", *_item_pair("--remove", p)) for p in args.remove or []),
        *(("unset", key, None) for key in args.unset or []),
    ]
    items = ctx.items
    try:
        item, rows = items.set_fields(
            args.id, changes, reason=args.reason, evidence=args.evidence, cwd=ctx.cwd
        )
    except GateFailure as exc:
        _report_refusal(exc.verdicts, args, items.ways_past(exc.verdicts, cwd=ctx.cwd))
        raise
    _item_warnings(items)
    text = "\n".join(f"{item.id}  {_field_change(row)}" for row in rows) or (
        f"{item.id}: nothing changed; every field already holds what was asked"
    )
    return emit(args, {**item.to_dict(), "changed": rows}, text)


def _item_pair(flag: str, pair: str) -> tuple[str, str]:
    key, sep, value = pair.partition("=")
    if not sep or not key.strip():
        raise UsageError(f"{flag} {pair!r} is not key=value; nothing was written")
    return key.strip(), value


def _field_change(row: dict) -> str:
    """A field row's change: the field, what it held and what it holds now."""

    def shown(value) -> str:
        if value is None:
            return "(unset)"
        return ", ".join(map(str, value)) if isinstance(value, list) else str(value)

    return f"{row.get('field')}: {shown(row.get('was'))} -> {shown(row.get('now'))}"


def _history_line(row: dict) -> str:
    """One history row as ``item show`` prints it: a status move, or a field
    change (DEC_ADR_023_D2), which names no ``from`` and ``to``."""
    if "field" in row:
        notes = [str(row[k]) for k in ("reason", "date") if row.get(k)]
        if row.get("evidence"):
            notes.append(f"evidence {str(row['evidence'])[:12]}")
        return _field_change(row) + (f"  ({'; '.join(notes)})" if notes else "")
    line = f"{row.get('from')} -> {row.get('to')}"
    notes = []
    if row.get("reason"):
        notes.append(str(row["reason"]))
    if row.get("forced"):
        notes.append("forced")
    if row.get("ruling"):
        notes.append(f"ruled by {row['ruling']}")
    if row.get("evidence"):
        notes.append(f"evidence {str(row['evidence'])[:12]}")
    if row.get("intermediate"):
        notes.append("recorded on the ruling, not walked")
    return line + (f"  ({'; '.join(notes)})" if notes else "")


def cmd_item_residue(args) -> int:
    ctx = Context()
    items = ctx.items
    if args.add:
        try:
            item = items.add_residue(args.id, args.add)
        except GateFailure as exc:
            _report_refusal(exc.verdicts, args, items.ways_past(exc.verdicts, cwd=ctx.cwd))
            raise
        _item_warnings(items)
    elif args.clear:
        item = items.clear_residue(args.id, args.clear)
        _item_warnings(items)
    else:
        item = items.get(args.id)
    text = "\n".join(f"  - {r}" for r in item.residue) or "  (nothing owed)"
    return emit(args, item.to_dict(), f"{item.id} residue:\n{text}")


def cmd_item_migrate(args) -> int:
    """Move every item into another backend, read back before it is written
    (ADR-018 D14). The manifest is left as it is, and so is the source store
    but for a page whose items went to a folder of the same docs project: it is
    a signpost from then on (ADR-047 D7). The output names the settings the
    migration session switches last."""
    ctx = Context(session_id=args.id)
    root = Path(ctx.manifest.root).resolve()

    def given(value):
        return None if value is None else (ctx.cwd / value).resolve()

    done = ctx.items.migrate(
        args.to,
        given(args.path),
        closed_path=given(args.closed_path),
        dry_run=args.dry_run,
        reader=args.reader,
        admit=_store_policy_writes(ctx),
    )
    path = _spelled_under(root, done.path)
    closed = None if done.closed_path is None else _spelled_under(root, done.closed_path)
    settings = {"items.backend": done.backend, "items.path": path}
    if closed is not None and done.closed:
        settings["items.closed_path"] = closed
    source = ctx.manifest.get("items.path") or "docs/backlog"
    count = len(done.open) + len(done.closed)
    stores = f"{len(done.open)} into {path}"
    if done.closed:
        stores += f", {len(done.closed)} closed into {closed}"
    elif closed is not None:
        stores += f"; no item is closed, so {closed} is not written"
    lines = [
        (
            f"{'would migrate' if args.dry_run else 'migrated'} {count} item(s) from "
            f"{ctx.manifest.get('items.backend', 'markdown')} ({source}) to "
            f"{done.backend}: {stores}; every one read back field for field and "
            f"history row for row"
        )
    ]
    unconverted = [
        {"id": u.id, "path": _spelled_under(root, u.path), "line": u.line, "reason": u.reason}
        for u in done.unconverted
    ]
    if done.converted:
        lines.append(
            f"  {len(done.converted)} body(ies) converted from Markdown to rST "
            "(ADR-018 ruling 20), read back as converted; "
            + (
                f"{len(unconverted)} construct(s) left as .. invariant-unconverted::, "
                "which fail the strict build until rewritten:"
                if unconverted
                else "no construct left unconverted"
            )
        )
        lines += [f"    {u['path']}:{u['line']}  {u['id']}  {u['reason']}" for u in unconverted]
    if done.kept:
        lines.append(f"  the target held {done.kept} item(s) already, kept as they were")
    left = [_spelled_under(root, page) for page in done.signposts]
    if left:
        lines.append(
            f"  {', '.join(left)}: a signpost to the new pages "
            f"{'then' if args.dry_run else 'now'}, since an id may not stand twice in one build"
        )
    lines += [f"    note: {note}" for note in done.notes]
    if left and not args.dry_run:
        lines.append(
            "  the manifest is unchanged. Switch it in this session, since the old page "
            "holds no item any more:"
        )
    else:
        lines.append(
            "  the source store and the manifest are unchanged. The switch, when the "
            "migration session makes it (delete the source store in the same session):"
        )
    lines += [f"    {key}: {value}" for key, value in settings.items()]
    payload = {
        "backend": done.backend,
        "path": path,
        "closed_path": closed,
        "open": list(done.open),
        "closed": list(done.closed),
        "kept": done.kept,
        "settings": settings,
        "dry_run": done.dry_run,
        "converted": list(done.converted),
        "unconverted": unconverted,
        "signposts": left,
        "widened": list(done.widened),
        "notes": list(done.notes),
    }
    return emit(args, payload, "\n".join(lines))


# -- memory ------------------------------------------------------------


def cmd_memory_check(args) -> int:
    ctx = Context()
    report = ctx.memory.check()
    text = "\n".join(f"  {p}" for p in report.problems()) or "  clean"
    emit(args, {"count": report.count, "problems": report.problems(),
                "clean": report.clean},
         f"{report.count} memories\n{text}")
    return EXIT_OK if report.clean else 1


def cmd_memory_index(args) -> int:
    ctx = Context()
    ctx.memory.regenerate_index()
    return emit(args, {"index": str(ctx.memory.index_path)},
                f"regenerated {ctx.memory.index_path}")


def cmd_memory_write(args) -> int:
    ctx = Context()
    body = Path(args.body_file).read_text(encoding="utf-8") if args.body_file else (args.body or "")
    path = ctx.memory.write(args.name, args.description, args.type, body)
    if ctx.manifest.get("memory.index_generated", True):
        ctx.memory.regenerate_index()
    return emit(args, {"path": str(path)}, f"wrote {path.name} and regenerated the index")


# -- stats -------------------------------------------------------------


def cmd_stats_refresh(args) -> int:
    ctx = Context()
    result = ctx.stats.refresh(force=args.force)
    return emit(
        args,
        result,
        f"{result['scanned']} host session(s): {result['rebuilt']} rebuilt, "
        f"{result['unchanged']} unchanged",
    )


def cmd_stats_report(args) -> int:
    ctx = Context()
    stats = ctx.stats
    text = stats.render()
    if args.write:
        path = stats.write_report()
        return emit(
            args,
            {"path": str(path), "fingerprint": stats.fingerprint()},
            f"wrote {path}",
        )
    return emit(args, {"report": text, "fingerprint": stats.fingerprint()}, text)


def cmd_stats_show(args) -> int:
    ctx = Context()
    stats = ctx.stats
    record = stats.require(args.session)
    return emit(args, record.to_dict(), stats.render_session(args.session))


def cmd_stats_archive(args) -> int:
    ctx = Context()
    record = ctx.stats.archive(args.session)
    return emit(
        args,
        record.to_dict(),
        f"{record.label} is archived — it now survives the host pruning its "
        f"transcripts, and state collection will not drop it",
    )


def cmd_stats_check(args) -> int:
    ctx = Context()
    report = ctx.stats.check()
    text = "\n".join(f"  {p}" for p in report.problems()) or "  clean"
    emit(
        args,
        {
            "records": report.records,
            "problems": report.problems(),
            "clean": report.clean,
        },
        f"{report.records} record(s)\n{text}",
    )
    return EXIT_OK if report.clean else 1


# -- sweep -------------------------------------------------------------


def _sweep_lines(report) -> list[str]:
    """The text form of one sweep: what ran, what is new, what was filed."""
    rec = report.record
    executed = rec.executed if rec.executed is not None else "?"
    failed = rec.failed if rec.failed is not None else "?"
    lines = [
        f"sweep {rec.seq} on {rec.branch} at {rec.head[:12]} ({rec.ran_on}), "
        + f"commands.{rec.command}: {executed} executed, {failed} failing"
    ]
    lines += _further_suites(rec)
    if report.dry_run:
        lines.append("dry run: nothing written, filed or committed")
    if report.baseline:
        lines.append(
            "first sweep on this branch: a baseline only, nothing filed "
            f"({len(report.current)} finding(s) recorded)"
        )
        lines += [f"  {key}" for key in report.current]
    for entry in report.filed:
        verb = f"filed {entry['item']}" if entry["item"] else "would file"
        lines.append(f"  {verb}  {entry['key']}  {entry['title']}")
    for entry in report.still_broken:
        held = f" ({entry['item']}, {entry['status']})" if entry["item"] else ""
        flag = "  REGRESSION: its item says fixed" if entry.get("regression") else ""
        lines.append(f"  still broken  {entry['key']}{held}{flag}")
    lines += [f"  recovered  {key}" for key in report.recovered]
    lines += [
        f"  below the floor, no previous figure  {key}" if key.startswith("floor:")
        else f"  red, no previous matrix  {key}"
        for key in report.unbaselined
    ]
    if rec.removal is not None:
        outcomes = [entry["outcome"] for entry in rec.removal]
        lines.append(
            f"  removal matrix: {len(outcomes)} run(s), {outcomes.count('pass')} passed, "
            f"{outcomes.count('fail')} red, {outcomes.count('unfilled')} unfilled"
        )
    if rec.builds is not None:
        # The target matrix (ADR-041 D3, D4): counted by outcome, and every owed
        # leg named on every sweep that records it, since it files nothing.
        outcomes = [entry["outcome"] for entry in rec.builds]
        lines.append(
            f"  target matrix: {len(outcomes)} leg(s), {outcomes.count('pass')} passed, "
            f"{outcomes.count('fail')} red, {outcomes.count('owed')} owed, "
            f"{outcomes.count('unfilled')} unfilled"
        )
        lines += [
            f"  owed  {entry['leg']}:{entry['target']}"
            for entry in rec.builds
            if entry["outcome"] == "owed"
        ]
    if report.over_cap:
        lines.append("  more new reds than the re-run cap: filed as one suite:red")
    if report.outside_project:
        lines.append(f"  {report.outside_project} coverage row(s) outside the project dropped")
    lines += [f"  note: {note}" for note in report.notes]
    if report.privacy:
        lines.append("NOT committed: the privacy scan found personal data")
        lines += [f"  {finding}" for finding in report.privacy]
    elif report.committed:
        lines.append(f"committed {report.record_path} as {str(report.commit)[:12]}")
    elif not report.dry_run:
        lines.append(f"NOT committed: {report.commit_error}")
    return lines


def _further_suites(record) -> list[str]:
    """A line for each further ecosystem's suite in a record: its figures, or
    why it was not run (DEC_ADR_045_I3)."""
    lines = []
    for ecosystem, suite in (record.suites or {}).items():
        if not suite.ran:
            lines.append(f"  {ecosystem}: not run, {suite.why}")
            continue
        executed = suite.executed if suite.executed is not None else "?"
        failed = suite.failed if suite.failed is not None else "?"
        why = f" ({suite.why})" if suite.why else ""
        lines.append(
            f"  {ecosystem}: commands.{ecosystem}.{suite.command}: {executed} executed, "
            f"{failed} failing, {'green' if suite.passed else 'red'}, "
            f"{len(suite.files)} file(s) measured{why}"
        )
    return lines


def cmd_sweep_run(args) -> int:
    ctx = Context()
    report = ctx.sweeps.run(dry_run=args.dry_run)
    emit(args, report.to_dict(), "\n".join(_sweep_lines(report)))
    if report.dry_run or report.committed:
        return EXIT_OK
    return 1


def cmd_sweep_status(args) -> int:
    ctx = Context()
    status = ctx.sweeps.status(branch=args.branch)
    last = status["last"]
    if last is None:
        text = f"no sweep recorded on {status['branch'] or 'a detached HEAD'}"
    else:
        text = (
            f"last sweep: {last['seq']} on {last['branch']} at {last['head'][:12]}, "
            f"{status['age_days']} day(s) ago ({last['ran_on']})"
        )
    if status["cadence_days"] is None:
        text += "\nno sweep cadence configured"
    else:
        text += (
            f"\ncadence {status['cadence_days']} day(s) + {status['grace_days']} "
            f"grace: {'OVERDUE' if status['overdue'] else 'current'}"
        )
        # The rule's own verdict, so `status` and every gate say one thing.
        # Asked of the branch `status` reads, which is the one a sweep runs on.
        fresh = evaluate(
            ["sweep.fresh"],
            RuleContext(
                manifest=ctx.manifest,
                cwd=ctx.cwd,
                session={"base": status["branch"]} if status["branch"] else None,
            ),
        )[0]
        status["fresh"] = {"ok": fresh.verdict.ok, "message": fresh.verdict.message}
        text += "\n" + fresh.render()
    return emit(args, status, text)


def cmd_sweep_show(args) -> int:
    ctx = Context()
    record = ctx.sweeps.show(args.record, branch=args.branch)
    if record.failing is None:
        failing = "unreadable"
    else:
        failing = ", ".join(record.failing) or "none"
    outcome = "green" if record.passed else "red"
    lines = [
        f"sweep {record.seq} on {record.branch} at {record.head} ({record.ran_on})",
        f"  previous: {record.previous or '(none: a baseline)'}",
        f"  commands.{record.command}: {record.executed} executed, "
        + f"{record.failed} failing, {outcome}",
        f"  failing: {failing}",
        f"  flaky: {', '.join(record.flaky) or 'none'}",
        f"  files measured: {len(record.files)} (floor {record.floor:g}%)",
        *_further_suites(record),
        f"  filed: {', '.join(f['key'] + ' ' + str(f['item']) for f in record.filed) or 'none'}",
        f"  still broken: {', '.join(s['key'] for s in record.still_broken) or 'none'}",
        f"  recovered: {', '.join(record.recovered) or 'none'}",
    ]
    return emit(args, record.to_dict(), "\n".join(lines))


# -- guidelines (ADR-012) ---------------------------------------------


_RENDER_STATUS = {
    "new": "{verb} {rel}",
    "current": "{verb} {rel}: it is current",
    "stale": "{verb} {rel}: it was rendered from an older ruleset",
    "edited": "{verb} {rel}: its hand edits were replaced; change the ruleset instead",
}

#: The parts of a page cut to the limit (ADR-047 D8): how those written are
#: counted, and what is said of one somebody should look at, in the past and
#: for a dry run.
_PARTS_COUNTED = {
    "new": "new",
    "stale": "from an older ruleset",
    "edited": "edited by hand",
    "current": "current",
}
_PART_STATUS = {
    "edited": (
        "wrote", "would write", "its hand edits were replaced; change the ruleset instead",
    ),
    "removed": ("removed", "would remove", "no rule or pattern is on it any more"),
    "kept": (
        "kept", "would keep",
        (
            "no rule or pattern is on it any more, and it was edited by hand; move the "
            "edit into the ruleset, then delete it"
        ),
    ),
}


_BLOCK_STATUS = {
    "new": "{verb} the {name} block into {rel}",
    "current": "{verb} the {name} block in {rel}: it is current",
    "stale": "{verb} the {name} block in {rel}: it was rendered from an older ruleset",
    "edited": "{verb} the {name} block in {rel}: its hand edits were replaced; "
    "change the ruleset instead",
}


def host_instruction_files(manifest) -> tuple[str, ...]:
    """The host adapter's instruction files for ``manifest``'s ``host.kind``.

    The default of ``guidelines.instruction_files`` (ADR-012 D3). Nothing
    below the CLI may import a host, so the CLI supplies it on every rule
    context it builds, to the pipeline domain whose gates read it, and to the
    oracle's gate cache. A host kind with no adapter has no default, and then
    only configured files carry a block.
    """
    from ..hosts.claude_code import ClaudeCodeHost

    # Under `records.agents: local` nothing of invariant's is committed, so no
    # managed block goes into a tracked instruction file; the always rules
    # reach the agent through the hook context (ADR-014 D11). A project that
    # names its files in `guidelines.instruction_files` still gets them.
    if manifest.get("records.agents") == "local":
        return ()
    if manifest.get("host.kind") == "claude_code":
        return ClaudeCodeHost.INSTRUCTION_FILES
    return ()


def project_common_files(manifest):
    """The files two tasks of ``manifest``'s project may both change (ADR-046 D3):
    ``core/commonfiles``' answer with the host's own files, which nothing below the
    CLI can name. A host kind with no adapter adds none."""
    from ..core.commonfiles import common_files
    from ..hosts.claude_code import ClaudeCodeHost

    agents = (ClaudeCodeHost(manifest.root, manifest=manifest).agent_files()
              if manifest.get("host.kind") == "claude_code" else ())
    return common_files(manifest, instruction_files=host_instruction_files(manifest),
                        agent_files=agents)


def host_attribution_trailers(manifest) -> tuple:
    """The commit trailers the host adapter for ``manifest``'s ``host.kind``
    asks agents to append (DEC_ADR_024_D1).

    ``privacy.clean`` lets each through in a commit message's trailer block.
    Nothing below the CLI may import a host, so the CLI supplies them on the
    rule context it builds, the one the commit hook and ``check`` evaluate.
    A transition hands the rule no commit message, so the pipeline domain and
    the oracle's gate cache need none. A host kind with no adapter declares
    none, and then a message is read line by line alike.
    """
    return _attribution_trailers_of(manifest.get("host.kind"))


def _attribution_trailers_of(kind: Any) -> tuple:
    """The attribution trailers the adapter for host kind ``kind`` declares."""
    from ..hosts.claude_code import ClaudeCodeHost

    if kind == "claude_code":
        return ClaudeCodeHost.ATTRIBUTION_TRAILERS
    return ()


def store_attribution_trailers(root: Path) -> tuple:
    """The host's attribution trailers for the store at ``root``'s own screen:
    its commit hooks, its ``pre-push`` hook and the push (ADR-024 D5).

    A git hook runs with no project, so the host is the one the store's own
    level names in ``host.kind``, over the user level and the defaults, as
    ``store push`` run in the store reads ``sync``. A repository block in the
    store, or a pointer, naming another host is not read: the store serves
    every repository it registers, and the screen admits only what its own
    level declares. A level that does not load declares none, and then every
    line of a message is read alike: the noisy side.
    """
    from ..core.home import load_user_config
    from ..core.stores import read_store_manifest

    try:
        top, _repos = read_store_manifest(root)
        user = load_user_config().defaults
    except ManifestError:
        return ()
    kind = DEFAULTS["host"]["kind"]
    for level in (user, top):
        host = level.get("host")
        if isinstance(host, Mapping) and "kind" in host:
            kind = host["kind"]
    return _attribution_trailers_of(kind)


def host_forbidden_models(manifest) -> tuple[str, ...]:
    """The forbidden-model list in force for ``manifest`` (DEC_ADR_030_D2).

    ``host.forbidden_models`` as configured, else the host adapter's default
    for ``host.kind``. Nothing below the CLI may import a host, so the CLI
    supplies it as it supplies ``host_instruction_files``: on every rule
    context it builds, to the pipeline domain, and to the oracle's gate cache.
    A host kind with no adapter has no default, and then only a configured
    list forbids anything.
    """
    from ..hosts.claude_code import forbidden_models

    if manifest.get("host.kind") == "claude_code":
        return forbidden_models(manifest)
    return tuple(str(entry) for entry in manifest.get("host.forbidden_models") or ())


def host_question_tool(manifest, store=None, window=None):
    """The host's own question tool, for ``questions.filed`` (DEC_ADR_045_I8), with
    whether a filed question reaches the user on a paired device too, whether Oracle
    can close a dialog of ``window``, and whether another window asks a question now;
    ``None`` for a host that names none. All are asked only of a call of the tool."""
    from ..core.rules import question_tool_of
    from ..hosts.claude_code import ClaudeCodeHost

    def closes() -> bool:
        from .dialog_desk import window_closes

        return window_closes(store, window)

    def elsewhere(question) -> bool:
        from ..core.dialogs import elsewhere as asked_elsewhere
        from ..oracle.scan import pid_exists

        return asked_elsewhere(question, window or "", pid_exists)

    def reaches() -> bool:
        from ..oracle.devices import DeviceStore
        from ..oracle.home import oracle_home
        from . import alerts_wiring
        from .question_desk import shown_on_the_page

        home = oracle_home()
        return shown_on_the_page(DeviceStore(home).devices) and alerts_wiring.reached(home)

    host = ClaudeCodeHost if manifest.get("host.kind") == "claude_code" else None
    return question_tool_of(host, reaches, closes, elsewhere)


def host_model_line(manifest) -> tuple[tuple[str, ...], str | None]:
    """The host adapter's model line for ``manifest``'s ``host.kind``: its
    ladder, lowest first, and the minimum model a queue entry needs the
    user's signature at (DEC_ADR_037_D22). The user config's
    ``signing.model_ladder`` and ``signing.minimum_model`` replace them
    (``cli/signed_entries``). A host kind with no adapter has neither, and
    then only the user config draws a line."""
    from ..hosts.claude_code import ClaudeCodeHost

    if manifest.get("host.kind") == "claude_code":
        return tuple(ClaudeCodeHost.MODEL_LADDER), ClaudeCodeHost.SIGNED_MINIMUM_MODEL
    return (), None


def host_agent_plan(manifest):
    """The host adapter's agent install plan for ``manifest``'s ``host.kind``.

    A callable answering one ``AgentCopy`` per library agent, which is what
    ``agents.rendered_current`` reads (ADR-012 D8, the A6 ruling 10). It is
    ``ClaudeCodeHost.agent_copies``, read off the plan ``agents install
    --dry-run`` prints. Nothing below the CLI may import a host, so the CLI
    supplies it as it supplies ``host_instruction_files``: on every rule
    context it builds, to the pipeline domain, and to the oracle's gate cache.
    ``None`` for a host kind with no adapter, and then the rule is N/A and no
    landing carries it.
    """
    from ..hosts.claude_code import ClaudeCodeHost

    if manifest.get("host.kind") == "claude_code":
        return ClaudeCodeHost(manifest.root, manifest=manifest).agent_copies
    return None


def _guidelines_domain(ctx: Context):
    """The guidelines domain over the CLI's rule context, host default included,
    its writes into a store's policy admitted by the docs lock."""
    return _guidelines_domain_over(ctx.rule_context(), admit=_store_policy_writes(ctx))


def _guidelines_domain_over(rule_context, admit=None):
    from ..domains.guidelines import GuidelinesDomain

    return GuidelinesDomain(rule_context, admit=admit)


def _store_policy_writes(ctx: Context):
    """What admits a CLI write into a store's policy (ADR-014 D5, increment
    4c-2): the session domain's ``docs_write`` for the session this call
    resolves to, proven or guessed, or for none."""

    def admit(paths) -> None:
        if ctx.manifest.store is None:
            return
        resolution = ctx.resolution_for_payload({})
        session = resolution.session
        ctx.sessions.docs_write(
            session.id if session is not None else None, paths, proven=resolution.proven
        )

    return admit


def _part_lines(parts, dry_run: bool) -> list[str]:
    """What a render says of the parts of one page (ADR-047 D8): how many it
    wrote and how they stood, then a line for each somebody should look at."""
    statuses = [part.status for part in parts if part.status in _PARTS_COUNTED]
    lines = []
    if statuses:
        pages = f"{len(statuses)} page{'' if len(statuses) == 1 else 's'}"
        said = ", ".join(
            f"{statuses.count(status)} {words}"
            for status, words in _PARTS_COUNTED.items() if status in statuses
        )
        lines.append(
            f"{'would write' if dry_run else 'wrote'} {pages} in "
            f"{os.path.dirname(parts[0].relpath)}/: {said}"
        )
    for part in parts:
        if part.status in _PART_STATUS:
            done, would, why = _PART_STATUS[part.status]
            lines.append(f"{would if dry_run else done} {part.relpath}: {why}")
    return lines


def _block_line(block, verb: str, overwrite_local: bool) -> str:
    if block.status == "absent":
        return (
            f"no {block.name} block in {block.relpath}; render --insert "
            f"{block.name} appends one"
        )
    if block.status == "edited" and not overwrite_local:
        skip = "would skip" if verb == "would write" else "skipped"
        return (
            f"{skip} the {block.name} block in {block.relpath}: it was edited by "
            f"hand; move the edit into the ruleset, or render --overwrite-local "
            f"to replace it"
        )
    return _BLOCK_STATUS[block.status].format(verb=verb, name=block.name, rel=block.relpath)


def cmd_guidelines_render(args) -> int:
    ctx = Context(session_id=args.id)
    result = _guidelines_domain(ctx).render(
        dry_run=args.dry_run,
        insert=tuple(args.insert or ()),
        overwrite_local=args.overwrite_local,
    )
    if result.status == "no-ruleset":
        text = "no guidelines ruleset configured; nothing to render"
    else:
        verb = "would write" if args.dry_run else "wrote"
        lines = []
        for rel, status, note in (
            (result.relpath, result.status, f"ruleset {result.ruleset}"),
            (result.rules_relpath, result.rules_status, "the rules as needs"),
            (result.patterns_relpath, result.patterns_status, "the pattern catalogue"),
        ):
            if rel is not None:
                lines.append(f"{_RENDER_STATUS[status].format(verb=verb, rel=rel)} ({note})")
                lines += _part_lines([p for p in result.parts if p.of == rel], args.dry_run)
        lines += [_block_line(b, verb, args.overwrite_local) for b in result.blocks]
        text = "\n".join(lines)
    return emit(args, {
        "status": result.status,
        "written": result.written,
        "dry_run": args.dry_run,
        "path": result.relpath,
        "ruleset": result.ruleset,
        "rules": None if result.rules_relpath is None else {
            "path": result.rules_relpath,
            "status": result.rules_status,
            "written": result.written,
        },
        "patterns": None if result.patterns_relpath is None else {
            "path": result.patterns_relpath,
            "status": result.patterns_status,
            "written": result.written,
        },
        "parts": [
            {"path": p.relpath, "of": p.of, "status": p.status} for p in result.parts
        ],
        "blocks": [
            {"path": b.relpath, "block": b.name, "status": b.status, "written": b.written}
            for b in result.blocks
        ],
    }, text)


def cmd_guidelines_show(args) -> int:
    if args.phase is not None:
        return _guidelines_show_phase(args)
    if args.files or args.touched:
        from ..domains.guidelines import SelectionRefused

        raise SelectionRefused(
            "--files and --touched select within a phase, and no phase was named",
            "add --phase design or --phase review",
        )
    shown = _guidelines_domain(Context(session_id=args.id)).show()
    text = shown.text.rstrip("\n") if shown.text is not None else (
        "no guidelines ruleset configured; nothing to show"
    )
    return emit(args, {"ruleset": shown.ruleset, "text": shown.text}, text)


def _guidelines_show_phase(args) -> int:
    """`guidelines show --phase`: the selected rules' full text (ADR-012 D7, A5.1)."""
    shown = _guidelines_domain(Context(session_id=args.id)).select(
        args.phase, files=tuple(args.files or ()), touched=args.touched
    )
    text = shown.text.rstrip("\n") if shown.text is not None else (
        "no guidelines ruleset configured; nothing to show"
    )
    return emit(args, {
        "phase": shown.phase,
        "phases": list(shown.phases),
        "ruleset": shown.ruleset,
        "rules": list(shown.rules),
        "files": list(shown.files),
        "text": shown.text,
    }, text)


_BASELINE_STATUS = {
    "new": "{verb} {rel}",
    "current": "{verb} {rel}: it is current",
    "changed": "{verb} {rel}",
}


def cmd_guidelines_baseline(args) -> int:
    mode = "record" if args.record else "prune"
    result = _guidelines_domain(Context(session_id=args.id)).baseline(
        mode=mode, rules=tuple(args.rule or ()), dry_run=args.dry_run
    )
    if result.status == "no-ruleset":
        text = f"no guidelines ruleset configured; nothing to {mode}"
    else:
        verb = "would write" if args.dry_run else "wrote"
        noun = "entry" if result.entries == 1 else "entries"
        text = _BASELINE_STATUS[result.status].format(verb=verb, rel=result.relpath)
        text += f": {result.entries} {noun} (ruleset {result.ruleset})"
        text = "\n".join([text, *(f"  {c.describe()}" for c in result.changes)])
    return emit(args, {
        "mode": mode,
        "status": result.status,
        "written": result.written,
        "dry_run": args.dry_run,
        "path": result.relpath,
        "ruleset": result.ruleset,
        "entries": result.entries,
        "changes": [
            {"rule": c.rule, "path": c.path, "fingerprint": c.fingerprint,
             "before": c.before, "after": c.after, "reason": c.reason,
             "moved_to": c.moved_to}
            for c in result.changes
        ],
    }, text)


def _cited_line(text: str):
    """A ``--cite`` line number as an int, or as written so the plan names it.

    Not converted by argparse: a usage error would exit 2 with argparse's
    words, and a citation that is not two integers is a shape the plan
    refuses like any other, exit 1, naming the entry.
    """
    try:
        return int(text)
    except ValueError:
        return text


@contextlib.contextmanager
def _refusal_as_json(args):
    """Under ``--json``, a refused submission still prints a document.

    It names each problem's entry, rule and predicate apart from the prose
    (A4 increment 7), so a host, a script or the conformance harness can
    tell which predicate failed, as ``pipeline advance`` prints the gates it
    was refused on. The refusal is raised on, so the exit is still 1.
    """
    from ..core.rules import VerdictRefused

    try:
        yield
    except VerdictRefused as exc:
        if getattr(args, "json", False):
            print(json.dumps(
                {"recorded": [], "refused": [r.record() for r in exc.refusals]}, indent=2
            ))
        raise


def _submit_verdicts(args, submission) -> int:
    """Check and record a submission through the guidelines domain (ADR-012 D5).

    The session is resolved by working directory, like every command an
    agent calls (BUG_082 is why it is not by hook payload); the domain
    refuses without one, and the plan without a running pipeline.

    Both forms print the submission's token, ``token <hex>`` in the text
    and ``token`` under ``--json``. That output is the link a host reads to
    stamp the acting agent on these records (A4.8, ruling c), so its
    spelling is a contract with ``hosts/claude_code._submission_tokens``.
    """
    from ..domains.guidelines import GuidelinesDomain

    ctx = Context(session_id=args.id)
    with _refusal_as_json(args):
        result = GuidelinesDomain(ctx.rule_context(), pipelines=ctx.pipelines).submit_verdicts(
            submission
        )
    from ..core.rules import oversight_on_submit

    noun = "verdict" if len(result.records) == 1 else "verdicts"
    # The oversight paragraph's verdicts line closes the output (ADR-040 D2);
    # the first line stays the one a host reads the token from.
    oversight = oversight_on_submit(ctx.manifest)
    lines = [
        (
            f"recorded {len(result.records)} {noun} (ruleset {result.ruleset}, "
            f"state {result.state}, token {result.token})"
        ),
        *(f"  {r['rule']} {r['status']}" for r in result.records),
        *([oversight] if oversight else []),
    ]
    return emit(args, {
        "recorded": list(result.records),
        "ruleset": result.ruleset,
        "state": result.state,
        "token": result.token,
        "oversight": oversight,
    }, "\n".join(lines))


# -- the user's rulings on a guideline, and adopt (ADR-032 D7, D8) ------------------------


#: What a ruling command says when it may not ask (ADR-021 ruling 3, ADR-032 D7).
_NOT_AT_A_TERMINAL = (
    "refused: a ruling on a guideline is the user's to record (ADR-032 D7), and "
    "this command confirms it at a terminal. Nothing was written. Run it "
    "yourself, in a terminal of your own."
)


#: What the signing route says to --by (ADR-040 D4): the name of whoever
#: gives a ruling is theirs to type at a terminal, never an agent's.
_BY_ON_THE_SIGNING_ROUTE = (
    "--by is the ruler's own name at a terminal; to ask a signer, add --to <signer>, "
    "or nothing when one signer is registered"
)


@dataclass(frozen=True)
class _Confirmed:
    """The user's yes: at a terminal (``signed`` ``None``), or the signed
    record's id and its signer (ADR-037 ruling 1, ADR-040 D4)."""

    signed: str | None = None
    who: str | None = None
    #: The signed record itself, for whoever keeps it with something else.
    record: Any = None


def _at_a_terminal(args) -> bool:
    """Whether a ruling is confirmed at a terminal rather than signed."""
    return not getattr(args, "json", False) and _stdin_is_terminal()


def _ruler(args, *, needs_name: bool = True) -> tuple[bool, str | None]:
    """``(go, name)``: the name a ruling records, by route (ADR-040 D4).

    At a terminal it is ``--by``, the person's own (required where
    ``needs_name``), and ``--to`` is refused. On the signing route it is the
    signer asked: ``--to``'s, else the only one; ``--by`` is refused, and with
    no signer registered the no-terminal refusal stands. A refusal on that
    route is printed here and answers ``go`` false."""
    by = (getattr(args, "by", None) or "").strip() or None
    to = (getattr(args, "signer", None) or "").strip() or None
    if _at_a_terminal(args):
        if to is not None:
            raise UsageError(
                "--to asks a signer on the oracle page; at a terminal, give your own "
                "name with --by")
        if needs_name and by is None:
            raise UsageError("--by is required at a terminal: your own name, as the one "
                             "giving this ruling")
        return True, by
    from ..core.home import load_user_config, signers_of
    from ..core.signing import SigningRefused
    from ..domains.signing import pick_signer

    refused = {"written": False, "signed": None}
    signers = signers_of(load_user_config())
    if not signers:
        emit(args, {**refused, "refused": "no terminal"}, _NOT_AT_A_TERMINAL)
        return False, None
    if by is not None:
        why = _BY_ON_THE_SIGNING_ROUTE
        emit(args, {**refused, "refused": why}, f"refused: {why}. Nothing was written.")
        return False, None
    try:
        name, _keys = pick_signer(signers, to)
    except SigningRefused as exc:
        emit(args, {**refused, "refused": str(exc)}, f"refused: {exc}. Nothing was written.")
        return False, None
    return True, name


def _signing_clock() -> float:
    """The signed route's clock; a seam the suite replaces (ADR-037 I1)."""
    return time.time()


def _signing_sleep(seconds: float) -> None:
    """The signed route's wait between two reads; a seam the suite replaces."""
    time.sleep(seconds)


def _asked_here(shown: list[str], question: str) -> bool:
    """The user's yes at this terminal: ``shown``, then ``question``, which nothing answers for
    them."""
    print("\n".join(shown))
    try:
        answer = input(f"{question} [y/N] ")
    except EOFError:
        answer = ""
    return answer.strip().lower() in ("y", "yes")


def _confirmed(
    args, shown: list[str], payload: dict, question: str, *, ctx: Context, command: str,
    files: Sequence = (), by: str | None = None, log: Callable[[], Any],
    refused: str | None = None, choices: Callable[[], dict | None] | None = None,
    ready: Callable[[], Mapping[str, str] | None] | None = None,
) -> _Confirmed | None:
    """The user's confirmation of a ruling (ADR-032 D7, ADR-037 ruling 1).

    At a terminal, and not under --json: print ``shown`` and ask ``question``.
    Otherwise, with no signer registered, the refusal stands; with one, the
    planned confirmation is signed on the oracle page (:func:`_signed`).
    ``None`` (the refusal or the decline printed) when there is no yes. ``log`` gives what
    keeps the signed record, asked once it comes to that: a ruling's is the project's own
    (:func:`_ruling_log`), a yes that rules on no guideline is kept in hand, and says its own
    ``refused`` where nobody can be asked (ADR-046 D10).
    ``choices`` answers the ways of the case ruled on (:func:`_ways_about`). ``ready`` is
    asked once a signature is there and before it is spent: why nothing can be written
    now, as it is answered, or ``None``."""
    if not getattr(args, "json", False) and _stdin_is_terminal():
        if not _asked_here(shown, question):
            print("declined: nothing was written")
            return None
        return _Confirmed()
    from ..core.home import load_user_config, signers_of

    config = load_user_config()
    if not signers_of(config):
        emit(args, {**payload, "written": False, "refused": "no terminal"},
             "\n".join([*shown, refused or _NOT_AT_A_TERMINAL]))
        return None
    return _signed(args, shown, payload, question, config, ctx=ctx, command=command,
                   files=files, by=by, log=log, choices=choices, ready=ready)


def _ways_about(ctx: Context, target: str, way: str | None,
                **on: str | None) -> Callable[[], dict | None]:
    """What a signing request for a ruling on ``target`` carries beside its plan
    (ADR-044 D7): the ways past what stops the work on it, judged as ``check``
    judges it, when it is asked. ``on`` is what a pass is for, its path and its
    fingerprint: the way is named only where it offers that. It answers ``None``,
    and says so, where that cannot be judged: what the user signs does not rest on it."""
    from ..core.blocked import asked_about
    from ..core.rules import RULING_GATES

    def ways() -> dict | None:
        try:
            rule_ctx = ctx.rule_context()
            found = _choices_here(ctx, rule_ctx, evaluate(RULING_GATES, rule_ctx))
        except InvariantError as exc:
            print(f"the other ways cannot be shown: {exc}", file=sys.stderr)
            return None
        return asked_about(found, target, way, **on)

    return ways


def _ways_shown(request) -> list[str]:
    """The ways a signing request carries, as a refused step prints them, and
    which of them it asks for."""
    if request.choices is None:
        return []
    asked = [f"This request asks for: {way['title']} [{way['id']}]"
             for way in request.choices["offers"] if way["id"] == request.choices["way"]]
    return ["", *ways_drawn([request.choices]), "", *asked]


def _signed(args, shown, payload, question, config, *, ctx, command, files, by, log,
            choices=None, ready=None):
    """The signed route (ADR-037 D1): the request filed or found, announced,
    waited for, verified and logged by ``domains/signing``; declined on the
    oracle page, nothing is written (D31). A run of the oracle's own page puts its number
    on the request, which is then not announced: its user looks at it (ADR-045 I18)."""
    from ..core.home import signers_of, wait_minutes
    from ..core.signing import Confirmation, SigningDeclined, SigningRefused
    from ..core.signingstore import signing_home
    from ..domains.signing import Declined, Held, RulingSigning, Waiting
    from .setting_wiring import RUN_ENV

    minutes = wait_minutes(config)
    run = os.environ.get(RUN_ENV) or None
    # Each of the page's runs is a plan of its own: a "Go back" answers for one of them.
    confirmation = Confirmation(
        command=command, project=_project_identity(ctx), files=tuple(files),
        shown=tuple(shown), question=question,
        payload={**payload, "run": run} if run is not None else payload)
    held: dict[str, str] = {}

    def holds() -> str | None:
        held.update((ready() if ready is not None else None) or {})
        return held.get("refused")

    def waiting(request) -> None:
        print("\n".join([
            *shown, *_ways_shown(request),
            (f"waiting for a signature: request {request.id} asks {request.who} to sign "
             f"it on the oracle page (up to {minutes:g} min)"),
        ]), file=sys.stderr, flush=True)

    flow = RulingSigning(signing_home(), signers_of(config), _signing_announce,
                         clock=_signing_clock, sleep=_signing_sleep,
                         wait_seconds=minutes * 60, waiting=waiting)
    try:
        outcome = flow.confirm(confirmation, by=by, log=log(),
                               run=run, ready=holds, choices=choices)
    except SigningRefused as exc:
        emit(args, {**payload, "written": False, "refused": str(exc), "signed": None},
             "\n".join([*shown, f"refused: {exc}. Nothing was written."]))
        return None
    if isinstance(outcome, Waiting):
        note = f" ({outcome.note})" if outcome.note else ""
        emit(args, {**payload, "written": False, "refused": "not signed yet",
                    "request": outcome.request.id, "signed": None},
             f"not signed: request {outcome.request.id} still waits on the oracle page"
             f"{note}. Sign it on the oracle page, then run the same command again; "
             f"nothing was written.")
        return None
    if isinstance(outcome, Declined):
        declined = SigningDeclined(outcome.request.id, outcome.note, outcome.route)
        emit(args, {**payload, **declined_document(declined)}, declined_text(declined))
        return None
    if isinstance(outcome, Held):
        emit(args, {**payload, "written": False, **held, "request": outcome.request.id,
                    "signed": None},
             f"refused: {outcome.why.rstrip('.')}. Nothing was written, and the signature is "
             f"not used up: run the same command again.")
        return None
    print(f"signed by {outcome.record.who}: record {outcome.record.id}", file=sys.stderr)
    return _Confirmed(outcome.record.id, outcome.record.who, outcome.record)


_ONLY_YOU_SAY_SO = (
    "refused: only you say yes to this (ADR-046 D10, D23), at a terminal of your own or with a "
    "passkey on the oracle page, and no signer is registered here. Nothing was written."
)


def _the_users_yes(args, root: str, command: str):
    """What asks the user for a yes that writes no file of a project: ``[y/N]`` at a terminal,
    else signed on the oracle page as a ruling is, its record handed back instead of logged
    (ADR-046 D10, D23). It answers who said yes and how, or ``None`` with the refusal printed."""
    from .signed_entries import KeptInHand

    def confirm(shown: list[str], payload: dict, question: str) -> dict | None:
        kept = KeptInHand()
        confirmed = _confirmed(args, shown, payload, question, ctx=Context(cwd=Path(root)),
                               command=command, by=args.to, log=lambda: kept,
                               refused=_ONLY_YOU_SAY_SO)
        if confirmed is None:
            return None
        if confirmed.signed is None:
            return {"how": "mac", "who": None, "record": None}
        return {"how": "signed", "who": confirmed.who, "record": confirmed.signed,
                "signed": kept.records[-1].to_dict()}

    return confirm


def declined_document(declined) -> dict:
    """What a command declined on the oracle page prints under --json
    (ADR-037 ruling 28, D31): nothing written, the request, the note and the
    way the user wants instead (ADR-044 D8)."""
    return {"written": False, "refused": "declined", "request": declined.request,
            "declined": {"note": declined.note, "route": declined.route}, "signed": None}


def declined_text(declined) -> str:
    """The same as a sentence, ending with the next step where there is one."""
    said = f"{declined}. Nothing was written."
    return said if declined.route is None else f"{said} {next_step(declined.route)}"


def _app_addresses():
    """Where a notice leads in the app (ADR-045 I14): to the screens of the features that
    have a line in :data:`_ORACLE_FEATURES` and are in the built app."""
    from ..oracle.appaddress import Addresses
    from ..oracle.appfiles import built_in
    from .task_wiring import screens

    return Addresses(lambda: screens(_ORACLE_FEATURES, built_in))


def _signing_announce(request) -> None:
    """Tell the phone a signature is wanted (ADR-037 D1), through the
    oracle's notifier: the Mac banner and web push, never a path."""
    from ..oracle.notify import Notification

    plan = request.plan
    _oracle_notifier().notify(Notification(
        title=f"invariant: {plan.get('project', '')}",
        subtitle="signature wanted",
        message=f"{plan.get('command', '')}: {plan.get('question', '')}",
        opens=_app_addresses().of("signoff", id=request.id)))


def _project_identity(ctx: Context) -> str:
    """The project's identity for a signed plan: the repository's, else its
    folder's name."""
    from ..core.identity import repo_identity

    identity = repo_identity(Path(ctx.manifest.root))
    return identity.key if identity is not None else Path(ctx.manifest.root).name


def _file_change(ctx: Context, path: Path, before: str | None, after: str | None):
    from ..core.signing import file_change

    spelled = os.path.relpath(Path(path).resolve(), Path(ctx.cwd).resolve())
    return file_change(Path(spelled).as_posix(), before, after)


def _ruling_log(ctx: Context, relpath: str | None = None):
    """The project's ``signed-rulings.jsonl`` beside ``relpath``, the ruleset
    (ADR-037 D4), written under the docs lock as the ruleset is."""
    from ..core.rules import guidelines_tree, policy_relpath
    from ..core.signingstore import LOG_NAME, RulingLog

    rc = ctx.rule_context()
    rel = relpath or policy_relpath(rc, ctx.manifest.get("guidelines.ruleset")) or "."
    return RulingLog(guidelines_tree(rc) / Path(str(rel)).parent / LOG_NAME,
                     admit=_store_policy_writes(ctx))


def _today():
    import datetime

    return datetime.datetime.now().astimezone().date()


def _task_here(ctx: Context) -> str | None:
    """The task a ruling is asked in, or ``None``: its tree is the one it is written
    in, so a plan names it and the same ruling can be typed anywhere."""
    session = ctx.current_session(strict=False)
    return session.id if session is not None else None


def _rules_apart(ctx: Context):
    """A project's rules as the checkout in hand has them, whoever asks: a change from
    outside of a task reads no task's own copy (ADR-045 I19B)."""
    return ctx.rule_context(apart=True)


def _nobody_holds(ctx: Context) -> Callable[[Sequence[Path]], None]:
    """What refuses paths in a store's documents that some task holds or waits for."""
    return lambda paths: ctx.sessions.docs_write(None, paths)


def _ruling_ports(args):
    """What the ``guidelines`` plug-in's commands are handed (ADR-045 I19B): the rules of
    the project ``--project`` names, else of the one in hand, in this session's own copy
    unless they are committed or the project was named."""
    from ..domains.guidelines import EditRefused
    from . import ruling_commit
    from .commands import guidelines as guidelines_plugin
    from .setting_wiring import registered_as
    from .signed_entries import KeptInHand

    named = getattr(args, "project", None)
    apart = named is not None or getattr(args, "commit", False)
    ctx = (Context(session_id=args.id) if named is None
           else Context(cwd=Path(registered_as(named, _project_index().list()).root)))
    rules = _rules_apart(ctx) if apart else ctx.rule_context()
    nobody_holds = _nobody_holds(ctx)
    admit = nobody_holds if apart else _store_policy_writes(ctx)

    def confirm(args, edit, shown, payload, question, *, command, by, choices, ready):
        from ..core.signingstore import LOG_NAME, RulingLog

        return _confirmed(
            args, shown, payload, question, ctx=ctx, command=command, by=by,
            files=(_file_change(ctx, edit.path, edit.before, edit.after),), choices=choices,
            # What is committed is written with the rest, once it is signed.
            log=lambda: KeptInHand() if ready is not None else RulingLog(
                edit.path.parent / LOG_NAME, admit=admit),
            ready=ready)

    return guidelines_plugin.Ports(
        rules=_guidelines_domain_over(rules, admit=admit), today=_today, ruler=_ruler,
        confirm=confirm,
        # Outside of a task nothing stops the work, so there is no way past it.
        ways=lambda target, way, on: None if apart else _ways_about(ctx, target, way, **on),
        task=lambda: None if apart else _task_here(ctx), shown=ruling_commit.shown,
        blocked=lambda edit: ruling_commit.not_now(rules, edit, nobody_holds),
        commit=lambda edit, record: ruling_commit.commit(
            rules, edit, record, nobody_holds, CheckoutCommitter),
        emit=emit, refuse=EditRefused, usage=UsageError)


def cmd_guidelines_ruling(args) -> int:
    """The user's word on a house rule: ``except``, ``loosen``, ``tighten``, ``retire``,
    ``amend`` and ``add``, by the ``guidelines`` plug-in."""
    from .commands import guidelines as guidelines_plugin

    return guidelines_plugin.ruling_command(args, _ruling_ports)


def _plugin_ruling(args, plan, question: str, way: str) -> int:
    """One of the user's two rulings on a plug-in, asked and written as those on a rule."""
    from .commands import guidelines as guidelines_plugin

    ports = _ruling_ports(args)
    return guidelines_plugin.record(
        args, ports, lambda by, signed: plan(ports.rules)(
            args.plugin, by=by, reason=args.reason, today=_today(), signed=signed),
        question=question, command=f"guidelines plugins {way}",
        way=lambda args: (args.plugin, way, {}))


def cmd_guidelines_plugins_essential(args) -> int:
    """Mark a plug-in essential with the user's ruling, confirmed at a
    terminal (ADR-033 D21): an agent proposes this line, the user runs it."""
    return _plugin_ruling(args, lambda rules: rules.plan_essential,
                          "Mark this plug-in essential?", "essential")


def cmd_guidelines_plugins_approve(args) -> int:
    """Approve an external plug-in's declared capabilities with the user's
    ruling, confirmed at a terminal (ADR-033 D23)."""
    return _plugin_ruling(args, lambda rules: rules.plan_approve,
                          "Approve these capabilities?", "approve")


#: What ``guidelines signer add`` says when it may not ask (ADR-037 ruling 2).
_SIGNER_NOT_AT_A_TERMINAL = (
    "refused: a signer is the user's to add (ADR-037 ruling 2), and this command "
    "confirms it at a terminal. Nothing was written. Run it yourself, in a terminal "
    "of your own."
)


def _signer_writer(signer) -> None:
    """Write ``signer`` into the user config, or refuse naming the block to
    add by hand."""
    from ..core.home import add_signer
    from ..core.signing import SigningRefused
    from .setting_wiring import wrote_in_mac_file

    written = add_signer(signer)
    if not written.written:
        raise SigningRefused(f"{written.reason}. Add it by hand:\n{written.by_hand}")
    wrote_in_mac_file("signing.signers", by=signer.name)


def cmd_guidelines_signer_add(args) -> int:
    """Add the signer a registration on the oracle page filed, confirmed at a
    terminal only (ADR-037 ruling 2, D2)."""
    from ..core.home import load_user_config, revoked_of, signers_of
    from ..core.signing import SigningRefused
    from ..core.signingstore import signing_home
    from ..domains.signing import SignerEnrolment

    if getattr(args, "json", False) or not _stdin_is_terminal():
        print(_SIGNER_NOT_AT_A_TERMINAL)
        return 1
    enrol = SignerEnrolment(signing_home(), _signer_writer)
    try:
        pending = enrol.pending(args.pending)
        print("\n".join([
            f"guidelines signer add: {pending.get('name')}",
            f"  key: {pending.get('key_id')}",
            f"  bound to: {pending.get('rp_id')}",
            "  written under signing.signers in the user config",
        ]))
        try:
            answer = input("Add this signer? [y/N] ")
        except EOFError:
            answer = ""
        if answer.strip().lower() not in ("y", "yes"):
            print("declined: nothing was written")
            return 1
        config = load_user_config()
        enrolled = enrol.add(args.pending, existing=signers_of(config),
                             today=_today().isoformat(), revoked=revoked_of(config))
    except SigningRefused as exc:
        print(f"refused: {exc}")
        return 2
    print(f"written: signer {enrolled.signer.name}, key {enrolled.signer.key_id}. Rulings "
          f"may now be signed on the oracle page.")
    return EXIT_OK


def cmd_guidelines_signer_list(args) -> int:
    """The registered signers and the pending registrations (ADR-037 D2)."""
    from ..core.home import load_user_config, revoked_of, signers_of
    from ..core.signingstore import signing_home

    config = load_user_config()
    signers = signers_of(config)
    revoked = revoked_of(config)
    pending = signing_home().registrations()
    lines = [f"signer   {s.name}  key {s.key_id}  bound to {s.rp_id}  added {s.added}"
             for s in signers] or ["no signer registered"]
    lines += [f"revoked  {key}  on {date}" for key, date in revoked.items()]
    lines += [f"pending  {p['id']}  {p.get('name')}: invariant guidelines signer add {p['id']}"
              for p in pending]
    return emit(args, {"signers": [s.to_dict() for s in signers],
                       "revoked": [{"key_id": k, "revoked": d} for k, d in revoked.items()],
                       "pending": [{k: p.get(k) for k in ("id", "name", "key_id", "rp_id")}
                                   for p in pending]}, "\n".join(lines))


#: What ``guidelines signer revoke`` says when it may not ask (ADR-037 ruling 7).
_REVOKE_NOT_AT_A_TERMINAL = (
    "refused: revoking a signer's key is the user's (ADR-037 ruling 7), and this "
    "command confirms it at a terminal. Nothing was written. Run it yourself, in a "
    "terminal of your own."
)


def cmd_guidelines_signer_revoke(args) -> int:
    """Revoke a signer's key and remember it (ADR-037 ruling 7, D13): it
    verifies nothing from then on. Confirmed at a terminal, or with ``--to``
    signed on the oracle page by a key that stays (ADR-045 I19)."""
    from ..core.home import load_user_config, revoke_signer, revoked_of, signers_of
    from ..core.signing import SigningRefused
    from ..domains.signing import revocable
    from .setting_wiring import RUN_ENV, wrote_in_mac_file

    if args.to is not None:
        from . import signer_removal

        done = signer_removal.remove(args.key, args.to, announce=_signing_announce,
                                     clock=_signing_clock, sleep=_signing_sleep,
                                     run=os.environ.get(RUN_ENV) or None)
        emit(args, done, (
            f"written: key {args.key} revoked; it verifies nothing from now on (signed: "
            f"{done['signed']})" if done["written"] else
            f"refused: {done['refused']}. Nothing was written."))
        return EXIT_OK if done["written"] else 1
    if getattr(args, "json", False) or not _stdin_is_terminal():
        print(_REVOKE_NOT_AT_A_TERMINAL)
        return 1
    config = load_user_config()
    signers = signers_of(config)
    try:
        signer = revocable(args.key, signers, revoked_of(config))
    except SigningRefused as exc:
        print(f"refused: {exc}")
        return 2
    others = [s for s in signers if s.key_id != signer.key_id]
    shown = [
        f"guidelines signer revoke: {signer.name}",
        f"  key: {signer.key_id}",
        f"  bound to: {signer.rp_id}",
        f"  added: {signer.added}",
        ("  removed from signing.signers and recorded under signing.revoked in the user "
         "config; it verifies nothing from then on"),
    ]
    if not others:
        shown.append("  this is the last registered key: a ruling with no terminal is "
                     "refused until a signer is added again")
    elif not any(s.name == signer.name for s in others):
        shown.append(f"  this is {signer.name}'s last key")
    print("\n".join(shown))
    try:
        answer = input("Revoke this key? [y/N] ")
    except EOFError:
        answer = ""
    if answer.strip().lower() not in ("y", "yes"):
        print("declined: nothing was written")
        return 1
    try:
        written = revoke_signer(signer.key_id, _today().isoformat())
    except SigningRefused as exc:
        print(f"refused: {exc}")
        return 2
    if not written.written:
        print(f"refused: {written.reason}. Add this by hand:\n{written.by_hand}")
        return 2
    wrote_in_mac_file("signing.signers", "signing.revoked", by=signer.name)
    print(f"written: key {signer.key_id} of {signer.name} revoked; it verifies nothing "
          f"from now on.")
    return EXIT_OK


def _layer_map_arg(values) -> dict[str, list[str]]:
    """``--layer <id>=<glob>``, repeatable, as the map's paths by layer id."""
    layers: dict[str, list[str]] = {}
    for value in values or ():
        layer, sep, glob = value.partition("=")
        if not sep or not layer.strip() or not glob.strip():
            raise UsageError(f"--layer {value!r}: write it as <layer id>=<glob>")
        layers.setdefault(layer.strip(), []).append(glob.strip())
    return layers


def _adopt_defaults(manifest) -> tuple[str, str]:
    """The default set filled for this project, and the shipped catalogue."""
    from ..core import needs as needs_reader
    from ..domains import docs as docs_domain

    backlog = manifest.get("items.path") or (
        f"{needs_reader.docs_folder(manifest)}/{needs_reader.ITEMS_PAGE}"
    )
    return docs_domain.default_ruleset(manifest, str(backlog)), docs_domain.default_catalogue()


def _adoption_lines(plan) -> list[str]:
    head = {
        "new": f"guidelines adopt: write the default set at {plan.relpath}",
        "merge": f"guidelines adopt: add the defaults {plan.relpath} lacks",
        "nothing": f"guidelines adopt: {plan.relpath}",
    }[plan.status]
    lines = [head]
    if plan.rules:
        lines.append(f"  rules added: {', '.join(plan.rules)}")
    if plan.sections:
        lines.append(f"  sections added: {', '.join(plan.sections)}")
    if plan.layers:
        lines.append("  the layer map added")
    if plan.unmapped:
        lines.append(
            "  the layer map maps no files yet: --layer <id>=<glob> fills it, or map "
            "the folders in the ruleset"
        )
    if plan.plugins:
        lines.append(
            "  the plugins block added; the plugins map names no plug-in yet: fill it in "
            "the ruleset"
        )
    if plan.catalogue_rel:
        lines.append(f"  the catalogue copied to {plan.catalogue_rel}")
    for standing in plan.standings:
        fix = (
            f" (invariant guidelines adopt --update {standing.id})"
            if standing.standing == "updatable" and standing.id not in ("layers", "plugins")
            else ""
        )
        lines.append(f"  {standing.id}: {standing.standing}{fix}")
    if plan.updated:
        lines.append(f"  updated: {', '.join(plan.updated)}")
    for key, value in (plan.settings.get("guidelines") or {}).items():
        lines.append(f"  sets guidelines.{key}: {value}")
    if plan.status == "nothing":
        lines.append("  nothing to adopt: every default is here")
    return lines


def cmd_guidelines_adopt(args) -> int:
    """Copy the default guidelines into this project (ADR-032 D8), confirmed at
    a terminal; ``--dry-run`` prints the plan anywhere."""
    ctx = Context(session_id=args.id)
    defaults, catalogue = _adopt_defaults(ctx.manifest)
    plan = _guidelines_domain(ctx).plan_adopt(
        defaults, catalogue, layers=_layer_map_arg(args.layer), update=tuple(args.update or ())
    )
    lines = _adoption_lines(plan)
    payload = {
        "status": plan.status, "ruleset": plan.relpath,
        "added": {"sections": list(plan.sections), "rules": list(plan.rules),
                  "layers": plan.layers, "plugins": plan.plugins,
                  "catalogue": plan.catalogue_rel},
        "standings": [{"rule": s.id, "standing": s.standing} for s in plan.standings],
        "updated": list(plan.updated), "settings": dict(plan.settings),
        "asked": {"layer": list(args.layer or ()), "update": list(args.update or ())},
        "session": _task_here(ctx),
    }
    if plan.status == "nothing" or args.dry_run:
        return emit(args, {**payload, "written": False}, "\n".join(lines))
    from ..core.rules import guidelines_tree

    tree = guidelines_tree(ctx.rule_context())
    files = [_file_change(ctx, tree / plan.relpath, plan.before, plan.text)]
    if plan.catalogue_rel is not None and plan.catalogue_text is not None:
        files.append(_file_change(ctx, tree / plan.catalogue_rel, None, plan.catalogue_text))
    go, signer = _ruler(args, needs_name=False)
    if not go:
        return 1
    confirmed = _confirmed(args, lines, payload, "Adopt the defaults?", ctx=ctx,
                           command="guidelines adopt", files=files, by=signer,
                           log=lambda: _ruling_log(ctx, plan.relpath))
    if confirmed is None:
        return 1
    written = _guidelines_domain(ctx).write_adoption(plan)
    if plan.settings:
        _write_adoption_settings(ctx.manifest, dict(plan.settings))
    after = Context(session_id=args.id)
    domain = _guidelines_domain(after)
    if plan.baseline_rules is None or plan.baseline_rules:
        domain.baseline(mode="record", rules=plan.baseline_rules or ())
    domain.render()
    print("\n".join(
        [f"written: {path}" for path in written]
        + ["  baseline recorded and rendered. Review and commit it."]
    ))
    return EXIT_OK


def _unjudged_sets_note(manifest) -> str | None:
    """What ``doctor``'s ``guidelines ruleset`` row adds for a project with no
    ruleset whose declared ecosystems bring an ecosystem set (ADR-041 D7,
    DEC_ADR_041_I6): those rules are not judged. ``None`` otherwise."""
    from ..domains import docs as docs_domain

    if manifest.get("guidelines.ruleset"):
        return None
    rules = docs_domain.ecosystem_set_rules(manifest.ecosystems)
    if not rules:
        return None
    return (
        f"so {', '.join(rules)} are not judged in this "
        f"{'/'.join(manifest.ecosystems)} project; invariant guidelines adopt adds them"
    )


def _guidelines_defaults_row(ctx: Context) -> tuple[str, bool] | None:
    """``doctor``'s ``guidelines defaults`` row (ADR-032 D8): ``None`` unless
    the configured ruleset holds a copied default and the shipped default
    set's origin version is newer than the newest there; then the updatable
    defaults, warning."""
    import yaml as _yaml

    from ..core.rules import guidelines_tree, policy_relpath

    manifest = ctx.manifest
    if not manifest.get("guidelines.ruleset"):
        return None
    try:
        defaults, _catalogue = _adopt_defaults(manifest)
        standings = _guidelines_domain(ctx).default_standings(defaults)
        rc = ctx.rule_context()
        path = guidelines_tree(rc) / str(policy_relpath(rc, manifest.get("guidelines.ruleset")))
        ours = _yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        theirs = _yaml.safe_load(defaults) or {}
    except (InvariantError, OSError, UnicodeDecodeError, _yaml.YAMLError):
        return None
    held = _newest_origin(ours)
    if held == 0 or _newest_origin(theirs) <= held:
        # A ruleset holding no copied default has adopted nothing to update.
        return None
    updatable = [s.id for s in standings if s.standing == "updatable"]
    return (
        f"{len(updatable)} default rule(s) updatable"
        + (f": {', '.join(updatable)}; invariant guidelines adopt --update <id>" if updatable
           else "; invariant guidelines adopt adds what is new"),
        True,
    )


def _newest_origin(data) -> int:
    entries = (
        [*(data.get("rules") or []), data.get("layers"), data.get("plugins")]
        if isinstance(data, dict) else []
    )
    versions = [
        entry["origin"].get("version") for entry in entries
        if isinstance(entry, dict) and isinstance(entry.get("origin"), dict)
    ]
    return max((v for v in versions if isinstance(v, int)), default=0)


def cmd_guidelines_verdict(args) -> int:
    """One verdict, built into a list of one so it takes the bulk path's checks."""
    entry: dict = {"rule": args.rule, "status": args.status}
    if args.cite:
        entry["citations"] = [
            {"path": path, "lines": [_cited_line(first), _cited_line(last)]}
            for path, first, last in args.cite
        ]
    if args.test:
        entry["tests"] = list(args.test)
    if args.na_condition is not None:
        entry["na_condition"] = args.na_condition
    if args.note is not None:
        entry["note"] = args.note
    return _submit_verdicts(args, [entry])


def cmd_guidelines_verdicts_submit(args) -> int:
    """A JSON list of D5 objects, recorded whole or refused whole (DN-11)."""
    with _refusal_as_json(args):
        submission = _submission_file(args.file)
    return _submit_verdicts(args, submission)


def _submission_file(name: str):
    """A submission file's decoded JSON; :class:`VerdictRefused` for one
    that cannot be read or is not JSON."""
    from ..core.rules import VerdictRefused

    try:
        text = Path(name).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise VerdictRefused.unreadable(
            f"submission: {name} could not be read ({exc.__class__.__name__}); "
            f"fix: name a UTF-8 JSON file"
        ) from exc
    try:
        return json.loads(text)
    except json.JSONDecodeError as exc:
        raise VerdictRefused.unreadable(
            f"submission: {name} is not JSON (line {exc.lineno}: {exc.msg}); "
            f"fix: write a JSON list of verdict objects"
        ) from exc


class BacklogFollowUp:
    """``domains/overturn.FollowUp`` over the project's work-item and queue
    domains (ADR-040 D9, increment 4): a Facade the composition root injects.

    Each domain is built when first asked, through the CLI's own builders, so
    an overturn before the merge never touches the backlog or the queue, and
    the item and the entry are written and committed as ``item new`` and
    ``queue add`` write them.
    """

    def __init__(self, items: Callable[[], Any], queue: Callable[[], Any]) -> None:
        self._items = items
        self._queue = queue
        self.notes: list[str] = []

    def filed(self, title: str) -> str | None:
        return next((item.id for item in self._items().list(open_only=True)
                     if item.title == title), None)

    def file(self, title: str, body: str) -> str:
        return self._items().new("idea", title, body=body).id

    def queue(self, item: str, brief: str) -> str:
        from ..core.queue import USER

        domain = self._queue()
        entry = domain.add(item, brief=brief, added_by=USER, at=1)
        self.notes += list(domain.notes)
        return entry.id


def cmd_guidelines_verdicts_overturn(args) -> int:
    """The user's overturn of the latest verdict on a rule in a session
    (ADR-040 D9): before its merge the user's fail, after its landing a
    follow-up queued at the head. The project is the working directory's,
    as a Chain screen action's is; the body is ``domains/overturn``'s."""
    from ..core.privacy import PrivacyScanner
    from ..core.verdicts import CHANGE_KEY
    from ..domains.overturn import RECORDED, OverturnDomain

    ctx = Context()
    manifest, store = ctx.manifest, ctx.store
    scanner = PrivacyScanner.from_manifest(manifest)
    follow_up = BacklogFollowUp(lambda: _items_of(manifest, store),
                                lambda: _queue_of(manifest, store))
    domain = OverturnDomain(
        ctx.sessions, ctx.pipelines, follow_up,
        scan=lambda text: [f"{f.pattern} ({f.redacted})" for f in scanner.scan_text(text)])
    done = domain.overturn(args.session, args.rule, args.note)
    for note in follow_up.notes:
        print(note, file=sys.stderr)
    if done.route == RECORDED:
        text = (f"recorded the user's fail on {done.rule} in session {done.session} "
                f"(state {done.state}); guidelines.blocking_verdicts holds its landing until "
                f"the change differs from the one overturned and the rule passes again")
        if CHANGE_KEY not in (done.record or {}):
            text += ("\nthe change could not be read, so nothing clears this overturn until "
                     "you make it again")
    else:
        text = (f'filed {done.item} "{done.title}" and queued it as {done.entry} at the head '
                f"of the queue")
    return emit(args, done.to_dict(), text)


def cmd_guidelines_verdicts_show(args) -> int:
    """How each owed judgement guideline stands, as the gate sees it. Writes nothing.

    One read, ``core.rules.read_standings``, and the gate's verdict over it,
    so the command and ``guidelines.verdicts_complete`` cannot disagree. It
    exits 0 whenever it can show the standings, whatever the gate would
    say, as ``pipeline gates`` does; ``invariant check`` is the gate's exit.
    """
    from ..core.rules import Evaluated, standings_verdict

    rc = Context(session_id=args.id).rule_context()
    read = _guidelines_domain_over(rc).verdict_standings()
    gate = Evaluated(VERDICTS_RULE, rc.manifest.rule_level(VERDICTS_RULE),
                     standings_verdict(read))
    if read.status == "no-ruleset":
        text = "no guidelines ruleset configured; no verdict is owed"
    elif read.status == "no-pipeline":
        text = "no pipeline is running for this session, so no verdict is owed"
    else:
        where = f"(ruleset {read.ruleset}, state {read.state})"
        lines = [
            f"{len(read.standings)} judgement guideline(s) owed a verdict by this "
            f"change {where}" if read.standings
            else f"no judgement guideline is owed a verdict by this change {where}",
            *(f"  {s.standing:<8} {s.describe()}" for s in read.standings),
        ]
        if read.unowed:
            lines.append("recorded on guidelines the change no longer owes:")
            lines.extend(f"  {u.describe()}" for u in read.unowed)
        if read.unused:
            lines.append("grants on judgement guidelines that pass nothing here:")
            lines.extend(f"  {u.describe()}" for u in read.unused)
        lines.append(verdict_text(gate))
        text = "\n".join(lines)
    return emit(args, {
        "status": read.status,
        "ruleset": read.ruleset,
        "state": read.state,
        "owed": [s.record() for s in read.standings],
        "not_owed": [
            {"rule": u.rule, "status": u.status, "recorded": u.recorded, "reason": u.reason}
            for u in read.unowed
        ],
        "unused_grants": [
            {"rule": u.rule, "reason": u.reason, "why": u.why} for u in read.unused
        ],
        "gate": _verdict_payload(gate),
    }, text)


# -- rules, checks, privacy -------------------------------------------


def cmd_step_run(args) -> int:
    """Run one of the project's steps by hand, and record it (ADR-021 D3).

    The way a step is run again once whatever stopped it is fixed. It runs in
    the tree its point names: the session's worktree, or the main checkout
    for ``session.before_handoff``; with no session, the checkout here. Exits
    0 on a pass or an owed run, 1 on a fail.
    """
    from ..core import steps as steps_reader
    from ..domains.steps import StepsDomain

    ctx = Context(session_id=args.id)
    session = ctx.current_session(strict=False)
    domain = StepsDomain(ctx.manifest, ctx.store)
    record = domain.run(
        args.name, session=session.to_dict() if session else None, cwd=ctx.cwd
    )
    line = steps_reader.last_line(record["tail"])
    code = record["exit_code"]
    how = f"exit {code}" if code is not None else "no exit"
    text = [(
        f"step {args.name}: {record['outcome']} at {steps_reader.short(record['commit'])} "
        f"({how}, {record['duration']:.1f}s) in {record['cwd']}"
    )]
    if line:
        text.append(f"  {line}")
    if record["outcome"] == steps_reader.OWED:
        text.append("  owed: recorded as a debt, which the next pass of this step clears")
    if record["cleared"]:
        text.append(f"  cleared {record['cleared']} debt(s)")
    emit(args, {"run": record}, "\n".join(text))
    return 1 if record["outcome"] == steps_reader.FAIL else EXIT_OK


def cmd_step_list(args) -> int:
    """Each declared step: its point, its level, its last outcome and debts."""
    from ..core import steps as steps_reader
    from ..domains.steps import StepsDomain

    ctx = Context()
    rows = StepsDomain(ctx.manifest, ctx.store).listing()
    if not rows:
        return emit(args, {"steps": []}, "  no steps are declared under steps")
    width = max(len(row["name"]) for row in rows)
    lines = []
    for row in rows:
        last = row["last"]
        how = (
            f"last {last['outcome']} at {steps_reader.short(last.get('commit'))}"
            if last else "never run"
        )
        owed = f", {row['debts']} debt(s) open" if row["debts"] else ""
        lines.append(f"  {row['name']:<{width}}  {row['level']:<5}  {row['at']}  {how}{owed}")
    return emit(args, {"steps": rows}, "\n".join(lines))


def cmd_rules_list(args) -> int:
    ctx = Context()
    rows = [
        (spec.id, ctx.manifest.rule_level(spec.id).value, ",".join(spec.events) or "-", spec.summary)
        for spec in rules_for(ctx.manifest)
    ]
    width = max(len(r[0]) for r in rows)
    # A project's own step names where it was declared (ADR-021 D3); a
    # registered rule's line is as it was.
    declared = {
        i: ctx.manifest.rule_source(i) for i, *_ in rows if step_name(i) is not None
    }
    text = "\n".join(
        f"  {i:<{width}}  {lvl:<6} {ev:<14} {s}"
        + (f"  [{declared[i]}]" if i in declared else "")
        + _ruling_note(ctx.manifest, i)
        for i, lvl, ev, s in rows
    )
    # What the configuration loosens, and each one's ruling (ADR-021 D6), with
    # the one-release warning for those that carry none (D8).
    from ..core import rulings

    recorded = rulings.recorded(ctx.manifest)
    loosened = [
        {"key": item.key, "value": item.value, "source": item.source,
         "ruling": recorded.get(item.key)}
        for item in rulings.loosenings(ctx.manifest)
    ]
    said = rulings.warning(ctx.manifest)
    if said:
        text += f"\n  {said}"
    return emit(args, {"rules": [
        {"id": i, "level": lvl, "events": ev, "summary": s,
         **({"provenance": declared[i]} if i in declared else {})}
        for i, lvl, ev, s in rows], "loosenings": loosened}, text)


def _rulings_row(manifest) -> tuple[str, bool] | None:
    """``doctor``'s rulings row (ADR-021 D6, D8): ``None`` when the project
    loosens nothing and records nothing, else the detail and whether it warns.

    A loosening with no ruling loads for one release, and this row is where
    that is said: a warning printed at every load would be read by nobody.
    """
    from ..core import rulings

    said = rulings.warning(manifest)
    if said is not None:
        return said, True
    recorded = rulings.recorded(manifest)
    if not recorded:
        return None
    return (
        f"{len(recorded)} ruling(s) recorded: "
        + ", ".join(
            f"{key} (by {entry.get('by')}, {entry.get('date')})"
            for key, entry in recorded.items()
        ),
        False,
    )


def _ruling_note(manifest, rule_id: str) -> str:
    """What ``rules list`` adds to a loosened rule's row (ADR-021 D6)."""
    from ..core import rulings

    entry = rulings.recorded(manifest).get(rule_id)
    if entry is not None:
        return f"  [ruling: by {entry.get('by')}, {entry.get('date')}]"
    if any(loosening.key == rule_id for loosening in manifest.unruled):
        return "  [loosened with no ruling: invariant rules carry-over]"
    return ""


def cmd_rules_loosen(args) -> int:
    """Lower a built-in rule and record the user's ruling for it (ADR-021 D7).

    Writes the level and the ruling, dated today, in the project's own level,
    once confirmed at a terminal. Without one it writes nothing: a ruling the
    agent could write would be the agent ruling for the user (ruling 3).
    """
    import datetime

    from ..core import rulings

    with rulings.collecting():
        manifest = Manifest.locate(Path.cwd())
    try:
        plan = rulings.plan_loosen(
            manifest, args.key, to=args.to, by=args.by, reason=args.reason,
            today=datetime.datetime.now().astimezone().date(),
        )
    except rulings.RulingRefused as exc:
        raise UsageError(str(exc)) from exc
    what = f"loosen {args.key}" + (f" to {args.to}" if args.to else "")
    return _write_ruling_plan(args, manifest, plan, what, [])


def cmd_rules_carry_over(args) -> int:
    """Record a ruling for each loosening the configuration already has
    (ADR-021 D8), once confirmed at a terminal."""
    import datetime

    from ..core import rulings

    with rulings.collecting():
        manifest = Manifest.locate(Path.cwd())
    plan, carried = rulings.plan_carry_over(
        manifest, datetime.datetime.now().astimezone().date()
    )
    if plan is None:
        return emit(
            args,
            {"written": False, "carried": []},
            "  nothing to carry over: every loosening here carries a ruling",
        )
    lines = [f"  {loosening.key}: {reason}" for loosening, reason in carried] or [
        (
            "  nothing is loosened; enforcement.rulings is written empty, so a "
            "loosening added later is refused without a ruling"
        )
    ]
    return _write_ruling_plan(args, manifest, plan, "carry over", lines)


def _write_ruling_plan(args, manifest, plan, what: str, lines: list[str]) -> int:
    """Show ``plan``, ask at the terminal, and write it only on a yes."""
    from ..core import rulings

    target = plan.target
    shown = [
        f"rules {what}: in {target.path} ({target.label})",
        *lines,
        "  the entries written:",
        *(f"    {line}" for line in plan.by_hand.splitlines()),
    ]
    payload = {
        "file": str(target.path),
        "level": target.label,
        "entries": plan.by_hand,
        "written": False,
    }
    if getattr(args, "json", False) or not _stdin_is_terminal():
        shown.append(
            "refused: a ruling is the user's to record (ADR-021 ruling 3), and this "
            "command confirms it at a terminal. Nothing was written. Run it "
            "yourself, in a terminal of your own."
        )
        emit(args, {**payload, "refused": "no terminal"}, "\n".join(shown))
        return 1
    print("\n".join(shown))
    try:
        answer = input("Record this ruling? [y/N] ")
    except EOFError:
        answer = ""
    if answer.strip().lower() not in ("y", "yes"):
        print("declined: nothing was written")
        return 1
    if plan.after is None:
        print(
            f"not written: {plan.reason}. Add these entries to {target.path} by hand:\n"
            + plan.by_hand
        )
        return 1
    try:
        rulings.write(plan, lambda: Manifest.locate(manifest.root))
    except ManifestError as exc:
        print(f"not written: the configuration would not load with it: {exc}")
        return 1
    print(f"written: {target.path}. Review and commit it.")
    return EXIT_OK


def _ways_past(rule_ctx: RuleContext, verdicts, step: Step) -> tuple:
    """The ways past what stopped ``step``, where no domain owns it."""
    from ..core import blocked

    return blocked.choices(rule_ctx, verdicts, lambda gate: step)


def _choices_here(ctx: Context, rule_ctx: RuleContext, verdicts) -> tuple:
    """The ways past what ``check`` found to stop the work. Each gate is of the
    first step from here that it holds, a pipeline's or the session's own, else of
    the actions a host asks it about."""
    from ..core import blocked

    sid = str((rule_ctx.session or {}).get("id") or "")
    session = ctx.sessions.get(sid) if sid else None

    def step_of(gate: str) -> Step | None:
        held = None if session is None else (
            ctx.pipelines.step_held(sid, gate) or ctx.sessions.step_held(session, gate))
        return held or blocked.at_an_action(gate)

    return blocked.choices(rule_ctx, verdicts, step_of)


def cmd_check(args) -> int:
    ctx = Context(session_id=args.id)
    rule_ids = args.rules or [spec.id for spec in rules_for(ctx.manifest)]
    rule_ctx = ctx.rule_context()
    verdicts = evaluate(rule_ids, rule_ctx)
    # Every way past is told for a gate named on the line; a list of all of
    # them leads there (ADR-044 D6).
    choices = _choices_here(ctx, rule_ctx, verdicts) if args.rules else ()
    verbose = getattr(args, "verbose", False)
    told = [verdict_text(v, choices) for v in verdicts if worth_reporting(v, verbose)]
    if choices:
        told += ["", *way_lines(choices)]
    emit(args, {"verdicts": verdicts_payload(verdicts, choices)},
         "\n".join(told) or "  nothing to report")
    return 1 if any(v.blocks for v in verdicts) else EXIT_OK


def cmd_privacy_scan(args) -> int:
    from ..core.privacy import PrivacyScanner

    ctx = Context()
    scanner = PrivacyScanner.from_manifest(ctx.manifest)
    findings = []
    for typed in (Path(p) for p in args.paths):
        # Scanned absolute, so a path-scoped allow entry compares the place
        # the file is in the project, not the spelling relative to wherever
        # the command was typed; reported in the spelling it was asked by.
        absolute = typed.absolute()
        findings += [
            replace(f, path=typed / f.path.relative_to(absolute))
            for f in scanner.scan_paths([absolute])
        ]
    text = "\n".join(f"  {f.describe(reveal=args.reveal)}" for f in findings) or "  clean"
    emit(args, {"findings": [
        {"pattern": f.pattern, "path": str(f.path), "line": f.line,
         "column": f.column, "match": f.raw if args.reveal else f.redacted}
        for f in findings]}, text)
    return 1 if findings else EXIT_OK


# -- state maintenance -------------------------------------------------


def cmd_state_show(args) -> int:
    ctx = Context()
    if args.session:
        session = ctx.sessions.require(args.session)
        pipeline = ctx.pipelines.current(session.id)
        payload = {"session": session.to_dict(),
                   "pipeline": pipeline.to_dict() if pipeline else None}
    else:
        payload = {
            "state_root": str(ctx.manifest.state_root),
            "registry": ctx.store.read("registry.json", {"sessions": {}}),
            "sessions": [s.to_dict() for s in ctx.sessions.list()],
        }
    return emit(args, payload, json.dumps(payload, indent=2, sort_keys=True, default=str))


def cmd_state_repair(args) -> int:
    ctx = Context()
    actions = ctx.sessions.repair(dry_run=args.dry_run)
    text = "\n".join(f"  {a}" for a in actions) or "  nothing to repair"
    prefix = "would repair:\n" if args.dry_run else "repaired:\n"
    return emit(args, {"actions": actions, "dry_run": args.dry_run}, prefix + text)


# -- oracle ------------------------------------------------------------
#
# The oracle's commands read and write the user-level index, not a project's
# state, so none of them builds a Context: they work from any directory,
# including one no manifest governs.


def _project_index():
    from ..oracle.home import oracle_home
    from ..oracle.index import ProjectIndex

    return ProjectIndex(oracle_home())


def _project_line(entry) -> str:
    return f"  {entry.name}  {entry.root}  (via {entry.via})\n      state root {entry.key}"


def cmd_oracle_projects_list(args) -> int:
    index = _project_index()
    entries = index.list()
    text = "\n".join(_project_line(e) for e in entries) or (
        f"  no projects registered in {index.home}"
    )
    return emit(
        args,
        {"home": str(index.home), "projects": [e.to_dict() for e in entries]},
        text,
    )


def cmd_oracle_projects_add(args) -> int:
    manifest = Manifest.locate(Path(args.path) if args.path else Path.cwd())
    entry, added = _project_index().register(manifest, via="manual")
    verb = "registered" if added else "already registered:"
    return emit(
        args,
        {"added": added, "project": entry.to_dict()},
        f"{verb} {entry.name}\n{_project_line(entry)}",
    )


def cmd_oracle_projects_remove(args) -> int:
    entry = _project_index().remove(args.key)
    return emit(
        args,
        {"removed": entry.to_dict()},
        f"removed {entry.name} from the oracle index; nothing in the project "
        f"was touched\n{_project_line(entry)}",
    )


def cmd_oracle_projects_prune(args) -> int:
    pruned = _project_index().prune(dry_run=args.dry_run)
    verb = "would prune" if args.dry_run else "pruned"
    text = "\n".join(
        f"  {verb} {e.name} — no manifest at {e.root or '(no root recorded)'}"
        for e in pruned
    ) or "  nothing to prune"
    return emit(
        args,
        {"pruned": [e.to_dict() for e in pruned], "dry_run": args.dry_run},
        text,
    )


def _oracle_cache():
    """The scan cache, with Claude Code's answers about hosts injected.

    A seam, like ``_handoff_closer``: the suite replaces it, so no test reads
    the real transcripts or asks ``ps`` about a real ``claude``. The oracle
    defines the probe's shape and imports nothing from ``hosts/``; this is
    where the two meet (ADR-007 D11). The attachable windows arrive the same
    way, through ``_oracle_windows`` (ADR-042 increment 5).
    """
    from ..hosts.claude_code_launch import ClaudeCodeProbe
    from ..oracle.scan import ScanCache
    from .question_desk import dialogs_shown, waiting_counts

    return ScanCache(probe=ClaudeCodeProbe(), windows=_oracle_windows(), asked=waiting_counts,
                     dialogs=dialogs_shown)


def _real_oracle_windows():
    from ..hosts.tmux import TmuxPanes

    return TmuxPanes()


def _oracle_windows():
    """The windows a terminal can be attached to (ADR-042 D4, increment 5).

    ``hosts/tmux``'s ``TmuxPanes``: the scan's ``WindowProbe``, each live pane
    of a tmux session named ``invariant-`` by its tty, and ``oracle attach``'s
    lookup of such a session by name (``named``). A seam, like
    ``_oracle_cache``: a test hands its own, so none lists real tmux panes.
    """
    return _real_oracle_windows()


def _real_oracle_attach(name: str) -> str:
    from ..hosts import terminal_tabs, tmux

    return tmux.attach(name, terminal_tabs.open_window)


def _oracle_attach(name: str) -> str:
    """Open a Terminal window attached to ``name``, one of invariant's own tmux
    sessions: the line it ran (ADR-042 D4, increment 5).

    ``hosts/tmux.attach`` with Terminal's ``open_window`` handed in, so
    ``hosts/tmux`` imports nothing of Terminal. A seam: the suite replaces it,
    so no test asks tmux or opens a window.
    """
    return _real_oracle_attach(name)


def _oracle_attach_read() -> dict:
    """What ``oracle attach`` looks its target up in: every registered project
    read once and assessed, as ``oracle list`` reads them, without the gates.
    A seam, so a test hands a document."""
    from ..oracle.recommend import assess
    from ..oracle.scan import scan_all

    return assess(scan_all(_project_index(), cache=_oracle_cache()), time.time())


def cmd_oracle_attach(args) -> int:
    """Open a Terminal window attached to a window invariant launched in tmux (ADR-042 D4).

    The page's "Open in Terminal…" runs this with the window's host id. The
    target is looked up among the live rows of every registered project
    (``oracle/attach.find``), else as one of invariant's own tmux sessions by
    its name, for a failed start whose Claude never ran. A window in no tmux
    session invariant named is refused, naming it (ruling 4); nothing opens
    on a refusal. Closing the window only detaches it.
    """
    from ..oracle import attach

    target = args.target
    found = attach.find(_oracle_attach_read(), target)
    if isinstance(found, str):
        raise InvariantError(found)
    if found is None:
        name = _oracle_windows().named(target)
        if name is None:
            raise UsageError(
                f"nothing to attach is named {target!r}: no live session or Claude window "
                f"in a registered project, and no tmux session invariant launched. Nothing "
                f"was opened"
            )
        found = attach.Window(name=name, host=None, project=None, label=f"tmux session {name}")
    line = _oracle_attach(found.name)
    lines = [
        f"opened a Terminal window attached to {found.name} ({found.label}):",
        f"  {line}",
        "closing that window only detaches it; Claude keeps running",
    ]
    payload = {"target": target, "name": found.name, "project": found.project,
               "host_id": found.host, "lines": lines}
    return emit(args, payload, "\n".join(lines))


def _oracle_gates():
    """The gate cache ``oracle list`` and ``oracle watch`` add detail from.

    A seam beside ``_oracle_cache``, so a test can count or stall the
    evaluations. The real one evaluates over an inert store and writes nothing.
    """
    from functools import partial

    from ..oracle.gates import GateCache, evaluate_row

    return GateCache(
        evaluate=partial(
            evaluate_row,
            instruction_files_for=host_instruction_files,
            agent_plan_for=host_agent_plan,
            forbidden_for=host_forbidden_models,
        )
    )


def _oracle_row_lines(row: dict) -> list[str]:
    from ..oracle.dashboard import status_flag
    from ..oracle.recommend import row_label

    signals = row["signals"]
    # The flag column: an alert, a marker only, or nothing. One spelling with
    # the dashboard's status column.
    flag = status_flag(row).ljust(5)
    said = "; ".join(f"{s['kind']}: {s['detail']}" for s in signals) or "-"
    lines = [f"  {flag}  {row_label(row):<40} {said}"]
    lines += _oracle_docs_lock_lines(row.get("docs_lock"))
    advice = row["recommendation"]
    if advice:
        command = " ".join(advice["argv"])
        where = f"  (in {advice['cwd']})" if advice["cwd"] else ""
        lines.append(f"         next  {advice['label']}" + (f": {command}{where}" if command else ""))
        if advice.get("detail"):
            lines.append(f"               {advice['detail']}")
    return lines


def _oracle_docs_lock_lines(docs: dict | None) -> list[str]:
    """A session row's docs-lock units and queue (ADR-014 D5, increment 4b)."""
    if not docs:
        return []
    lines = []
    for held in docs.get("held") or []:
        queue = [q for q in held.get("queue") or [] if q]
        line = f"         docs  holds {held['unit']} for {_held_for(held.get('held_seconds') or 0)}"
        if queue:
            line += f"; queue: {', '.join(queue)}"
        if held.get("new"):
            line += " (passed to it; not yet seen)"
        if held.get("stale"):
            line += f"; STALE: {held['stale']}"
        lines.append(line)
    waiting = docs.get("waiting")
    if waiting:
        lines.append(
            f"         docs  queued for {waiting['unit']} at position {waiting['position']} "
            f"behind {waiting['holder']}"
        )
    return lines


def cmd_oracle_list(args) -> int:
    """Every live session in every registered project, with its next step.

    A one-shot scan: read-only over each project's state root, one error row
    per project that cannot be read, and no Context, so it runs from anywhere.
    The idle sessions' gates are evaluated once, for the recommendation's
    detail, and the wait for them is bounded by the gate cache's timeout.
    """
    from ..oracle.chainstep import lost_jobs
    from ..oracle.recommend import assess
    from ..oracle.scan import scan_all

    index = _project_index()
    snapshots = scan_all(index, cache=_oracle_cache(), select=args.project)
    now = time.time()
    gates = _oracle_gates()
    document = assess(snapshots, now, gates=gates.refresh(snapshots, now, wait=gates.timeout),
                      lost=lost_jobs(index.home))
    document["home"] = str(index.home)

    lines: list[str] = []
    for project in document["projects"]:
        entry = project["project"]
        lines.append(f"{entry['name']}  {entry['root']}  ({project['elapsed']:.2f}s)")
        rows = project["rows"]
        if not rows:
            lines.append("  nothing live")
        for row in rows:
            lines.extend(_oracle_row_lines(row))
    source = next((p.get("host_processes") for p in document["projects"]), None)
    if source and not source.get("used"):
        lines.append(f"host process records: {source.get('detail')}")
    skew = document["oracle"]["skew"]
    if skew is not None:
        unread = ", ".join(document["oracle"]["unread"]) or "none"
        lines.append(f"oracle OLDER than the installed invariant: {skew['detail']}; "
                     f"not read: {unread}")
    text = "\n".join(lines) or f"  no projects registered in {index.home}"
    return emit(args, document, text)


def _oracle_scan_document(index, cache, gates, key: str | None = None) -> dict:
    """One in-process read of the machine: the ``oracle list --json`` document, or
    with an action's ``key`` the part of it that is its project's (DEC_ADR_050_I5).

    The gates are asked without waiting: a dashboard refreshes, so what
    finishes after this read is the next one's detail.
    """
    from ..oracle.chainstep import lost_jobs
    from ..oracle.recommend import assess
    from ..oracle.scan import scan_all, scan_of

    snapshots = scan_all(index, cache=cache) if key is None else scan_of(index, key, cache=cache)
    now = time.time()
    document = assess(snapshots, now, gates=gates.refresh(snapshots, now, wait=0.0),
                      lost=lost_jobs(index.home))
    document["home"] = str(index.home)
    return document


def _real_oracle_runner():
    from ..oracle.actions import run_subprocess

    return run_subprocess


def _oracle_runner():
    """What a confirmed ``run`` step of the dashboard runs through.

    A seam, like ``_oracle_notifier``: the suite replaces it with a recorder,
    so no test runs a recommended command.
    """
    return _real_oracle_runner()


def _oracle_launch_plan(step, stage: bool):
    """The ``session handoff`` launch plan for a dashboard step that resumes."""
    from ..hosts import claude_code_launch as launch
    from ..oracle.actions import terminal_request

    name, note = terminal_request(step)
    claude = launch.resolve_claude() or launch.CLAUDE_BINARY
    model, forbidden = _window_model(step.cwd)
    return launch.plan_launch(claude, name, note, step.cwd, stage=stage, model=model,
                              forbidden=forbidden, effort=_window_effort(step.cwd))


def _oracle_terminal(step) -> str:
    """Open a new host session for a dashboard ``terminal`` step.

    The same launch as ``session handoff``, through ``_open_claude_window``.
    Unlike a handoff it ends no host and records no note; the first prompt
    asks the new session to run the step's command.
    """
    from ..oracle.actions import terminal_request

    name, note = terminal_request(step)
    plan, pid = _open_claude_window(name, note, step.cwd)
    where = _launch_host(step.cwd).where(plan)
    return f"opened {where}: claude (pid {pid}) is running {plan.name} in {plan.cwd}"


def _oracle_actions():
    """The dashboard's actions, with the host facts they need injected.

    The oracle names the shapes; the host markers to strip and the terminal
    launcher are Claude Code's, joined here (ADR-007 D18).
    """
    from ..hosts.claude_code_launch import without_host_markers
    from ..oracle.actions import Actions

    return Actions(
        runner=_oracle_runner(),
        environ=lambda: os.environ,
        strip=without_host_markers,
        terminal=_oracle_terminal,
        preview=lambda step: _oracle_launch_plan(step, stage=False).by_hand,
    )


def _real_oracle_host_seams():
    from .host_close import claude_code_seams

    return claude_code_seams()


def _oracle_host_seams():
    """What ``oracle close-host`` reads and does to a real Claude process.

    Claude Code's per-process records and ``ps`` through its probe, ``kill
    0``, SIGTERM, SIGKILL for the forced end (ADR-042 D2), the parent chain that says whether Terminal owns the window,
    and the AppleScript that closes its tab. A seam, like ``_handoff_closer``:
    the suite replaces it everywhere, so no test signals a process or runs
    ``osascript`` (IDEA_027 increment 6).
    """
    return _real_oracle_host_seams()


def cmd_oracle_close_host(args) -> int:
    """End a leftover Claude window, then close its Terminal tab, after checking again.

    The panel's "Close…" runs this (ADR-009 D15). Every fact the confirm
    showed is checked again here, and a live session listing the host in any
    registered project refuses it. One SIGTERM, a wait of
    ``oracle.chain.kill_after`` seconds, then SIGKILL to that one pid if
    Claude is still running (ADR-042 D2, ruling 9); the bound is the project
    the command runs in, which the page runs it in, or the default outside
    one. The tab is closed only once Claude has gone and only its shell is
    left. ``--session`` names a session that is still open instead, and closes
    its window by the same path (ADR-045 I7, ``closehost.close_session``).
    """
    from ..oracle.chain import ChainSettings
    from ..oracle.chainstep import read_ledger
    from ..oracle.closehost import (
        CloseRequest,
        attention_refusal,
        binding_refusal,
        close_host,
        close_session,
    )
    from ..oracle.recommend import assess
    from ..oracle.scan import scan_all

    window = (args.host_id, args.pid, args.start)
    if (args.session is None and None in window) or (
            args.session is not None and (*window, args.tty) != (None,) * 4):
        raise UsageError("name the window with its id, --pid and --start, or a session with "
                         "--session; not both")
    read: list[dict] = []

    def fresh() -> dict:
        if not read:
            snapshots = scan_all(_project_index(), cache=_oracle_cache())
            read.append(assess(snapshots, time.time()))
        return read[0]

    def bound() -> str | None:
        return binding_refusal(fresh(), args.host_id)

    def vouched() -> str | None:
        return attention_refusal(fresh(), args.host_id, args.pid, args.start)

    force_after = ChainSettings.from_manifest(
        Manifest.locate(Path.cwd(), required=False)).kill_after
    if args.session is not None:
        followed = {start.get("session")
                    for state in read_ledger(_project_index().home)["projects"].values()
                    for start in state["current"]}
        lines = close_session(fresh(), args.session, _oracle_host_seams(), followed=followed,
                              force_after=force_after)
        return emit(args, {"session": args.session, "lines": lines}, "\n".join(lines))
    request = CloseRequest(args.host_id, args.pid, args.start, args.tty)
    lines = close_host(request, _oracle_host_seams(), bound, vouched, force_after=force_after)
    payload = {"host_id": args.host_id, "pid": args.pid, "tty": args.tty, "lines": lines}
    return emit(args, payload, "\n".join(lines))


def _real_oracle_names_in_use() -> set[str]:
    from ..hosts import claude_code_launch as launch
    from ..oracle.scan import pid_exists

    try:
        records = launch.ClaudeCodeProbe().host_processes()
    except (OSError, ValueError):
        records = []
    return launch.names_in_use(records, launch.ProcessTableWatch().table(), pid_exists)


def _oracle_names_in_use() -> set[str]:
    """The session names live Claude windows hold now, for ``start-session``.

    Claude Code's per-process records whose process is alive, and the
    ``--name`` and Remote Control values in the process table. A seam, like
    ``_handoff_successor``: the suite replaces it everywhere, so no test reads
    the real ``~/.claude`` or the process table.
    """
    return _real_oracle_names_in_use()


def _can_start(root: Path) -> bool:
    """Whether ``oracle start-session`` starts the program the agents of the project at
    ``root`` work in; the app asks it before it offers one (ADR-045 I26D)."""
    return Manifest.locate(root).get("host.kind") == "claude_code"


def _start_prepare(index, selector: str, label: str | None, prompt: str | None, now: float,
                   project: dict | None = None, model: str | None = None,
                   effort: str | None = None):
    """What ``oracle start-session`` would start: ``(entry, result)``, nothing launched.

    The one place a start is decided, for the command and the page alike
    (ADR-009 D16). ``selector`` is matched as ``projects remove`` matches it,
    so a path the index does not name is refused; so is a root that lost its
    manifest and a project whose host is not Claude Code. ``label`` ``None``
    takes the time; a blank ``prompt`` is none, and one that reads as a flag
    is refused when the plan is built. The facts come from ``project``, one
    project of the ``assess`` document, else from a scan of this project now.
    ``model`` is the person's choice of window model; blank takes the
    project's configured one, and one the forbidden list holds is refused
    (DEC_ADR_030_D6). ``effort`` is the person's choice of level; blank takes
    the project's ``host.window_effort``, and one the host does not know is
    refused (DEC_ADR_039_D4).
    """
    from ..hosts import claude_code_launch as launch
    from ..oracle import startsession
    from ..oracle.recommend import assess
    from ..oracle.scan import scan_all

    entry = index.match(selector)
    if not entry.has_manifest:
        raise UsageError(
            f"{entry.name} is registered, but {entry.root or 'its root'} no longer "
            f"carries a manifest; nothing was launched. `invariant oracle projects "
            f"prune` drops it"
        )
    if not _can_start(Path(entry.root)):
        kind = Manifest.locate(Path(entry.root)).get("host.kind")
        raise UsageError(
            f"oracle start-session starts a Claude Code session, and {entry.name}'s "
            f"host.kind is {kind!r}, not 'claude_code'"
        )
    label = label if label is not None else startsession.default_label(now)
    name = startsession.session_name(entry.name, label, _oracle_names_in_use())
    prompt = prompt if prompt and prompt.strip() else None
    if project is None:
        snapshots = scan_all(index, cache=_oracle_cache(), select=entry.key)
        projects = assess(snapshots, now)["projects"]
        project = projects[0] if projects else {}
    facts = startsession.start_facts(project, startsession.checkout_changes(entry.root))
    model, forbidden = _window_model(entry.root, model)
    effort = _window_effort(entry.root, effort)
    preview = launch.plan_launch(
        launch.resolve_claude() or launch.CLAUDE_BINARY, name, prompt, entry.root, stage=False,
        model=model, forbidden=forbidden, effort=effort,
    )
    return entry, {
        "project": entry.to_dict(),
        "name": name,
        "label": label,
        "model": model,
        "effort": effort,
        "cwd": preview.cwd,
        "argv": list(preview.argv),
        "prompt": prompt,
        "by_hand": preview.by_hand,
        "facts": facts,
        "dry_run": False,
        "successor": None,
    }


def _start_launch(result: dict) -> tuple[dict, list[str]]:
    """Open the window ``_start_prepare`` described: ``(result, lines)``.

    Through ``_open_claude_window``, the one launcher, in the entry's recorded
    root. Raises when the window did not open, with the line to run by hand.
    """
    name = result["name"]
    root = result["project"]["root"]
    plan, pid = _open_claude_window(name, result["prompt"], root,
                                    model=result.get("model"), effort=result.get("effort"))
    lines = [
        f"  opened {_launch_host(root).where(plan)} in {plan.cwd}:",
        f"    {shlex.join(plan.argv)}",
        f"  claude is running as {name} (pid {pid}); Remote Control lists it by that name",
    ]
    return {**result, "argv": list(plan.argv), "successor": {"pid": pid}}, lines


def _oracle_starter(index):
    """The page's and the dashboard's way into ``oracle start-session``'s own path.

    ``prepare`` and ``launch`` are ``_start_prepare`` and ``_start_launch``,
    so a start from the phone or the TUI's ``n`` is decided, refused and
    launched exactly as one from a terminal, through the same seams the suite
    replaces (ADR-009 D16).
    """
    from ..oracle.startsession import Starter

    def prepare(selector: str, label: str | None, prompt: str | None, project: dict,
                model: str | None = None, effort: str | None = None) -> dict:
        return _start_prepare(index, selector, label, prompt, time.time(), project, model,
                              effort)[1]

    def launch(prepared: dict) -> str:
        return "\n".join(_start_launch(prepared)[1])

    return Starter(prepare=prepare, launch=launch)


def _first_message(index, args) -> str | None:
    """The first prompt of ``oracle start-session``: ``--prompt`` as it is, or what
    ``--prompt-file`` holds, vetted by the project's own patterns (ADR-045 I26D)."""
    from ..domains.session import vet_text
    from ..oracle.startsession import MAX_PROMPT

    source = args.prompt_file
    if source is None:
        return args.prompt
    if args.prompt is not None:
        raise UsageError("give --prompt or --prompt-file, not both; nothing was launched")
    try:
        words = Path(source).read_bytes().decode("utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise UsageError(f"the first message cannot be read from {source}: "
                         f"{getattr(exc, 'strerror', None) or 'it is no text'}; nothing was "
                         f"launched") from None
    if "\0" in words:
        raise UsageError("a first message is text; this one holds a character that is none, so "
                         "nothing was launched")
    manifest = Manifest.locate(Path(_chain_entry(index, args.project).root))
    return vet_text(manifest, words, noun="first message", refused="nothing was launched",
                    again="start it again", bound=MAX_PROMPT)


@contextlib.contextmanager
def _unsaid(prompt: str | None, source: str | None) -> Iterator[None]:
    """An error in here names the file a first message came from and never its words. The line
    to run by hand would hold them all, as its last argument and the error's end, and nothing
    else of an error is the message, whatever words it has in common with it."""
    try:
        yield
    except InvariantError as exc:
        if source is not None and prompt:
            held, named = f" {shlex.quote(prompt)}", f' "$(cat {shlex.quote(source)})"'
            exc.args = tuple(f"{said.removesuffix(held)}{named}"
                             if "by hand:\n" in said and said.endswith(held) else said
                             for said in map(str, exc.args))
        raise


def cmd_oracle_start_session(args) -> int:
    """Open a new Claude window, Remote Control on, in a registered project (ADR-009 D16).

    The project is one the oracle's index names, by key, root or name; nothing
    else is launchable. The window runs ``claude --name <name>
    --remote-control <name> [prompt]`` in the project's recorded root, its
    main checkout, in Claude's default permission mode. No invariant session
    is created: Claude starts one itself, as it does in any window. Before the
    launch it reports the two facts the confirm shows, the Claude windows
    already open in the project and the main checkout's uncommitted changes;
    neither blocks the start. The panel's "New session" sheet runs the same
    two steps (``_oracle_starter``).

    The app begins the command itself (ADR-045 I26D), with ``--prompt-file``, ``--if-named``
    and, where it asks for the passkey, ``--sign``. The file is read before anything waits:
    a start of the oracle takes it away. And the number of the page's run goes out of the
    environment before the window opens: an agent that inherited it would ask for signatures
    nobody is told of.
    """
    from ..core.signing import SigningRefused
    from ..hosts import claude_code_launch as launch
    from ..oracle import startsession
    from .setting_wiring import RUN_ENV
    from .signed_entries import refusal
    from .signed_start import signed

    if args.by is not None and not args.sign:
        raise UsageError("--by names who signs, so it goes with --sign; nothing was launched")
    index = _project_index()
    prompt = _first_message(index, args)
    with _unsaid(prompt, args.prompt_file):
        entry, result = _start_prepare(index, args.project, args.name, prompt,
                                       time.time(), model=args.model, effort=args.effort)
    if args.if_named is not None and result["name"] != args.if_named:
        raise InvariantError(f"the window would be named {result['name']}, not "
                             f"{args.if_named}; nothing was launched")
    result["dry_run"] = bool(args.dry_run)
    head = [
        f"start {result['name']} in {entry.name} on {result['model']} at {result['effort']}"
        + (" — dry run, nothing launched" if args.dry_run else ""),
        *(f"  {line}" for line in startsession.fact_lines(result["facts"])),
    ]
    if args.dry_run:
        lines = [*head, f"  command: {result['by_hand']}"]
        if launch.resolve_claude() is None:
            lines.append(
                f"  note: {launch.CLAUDE_BINARY} is not on PATH; a real run refuses until it is"
            )
        return emit(args, result, "\n".join(lines))

    def free() -> str | None:
        """Why the window would not get its name any more."""
        now = startsession.session_name(entry.name, result["label"], _oracle_names_in_use())
        return None if now == result["name"] else (
            f"another window took the name {result['name']} meanwhile")

    record = None
    if args.sign:
        try:
            record = signed(Manifest.locate(Path(entry.root)), result, by=args.by, free=free)
        except SigningRefused as exc:
            return refusal(args, exc)
    os.environ.pop(RUN_ENV, None)
    with _unsaid(prompt, args.prompt_file):
        result, opened = _start_launch(result)
    result |= {"written": True, "signed": record.id if record is not None else None}
    return emit(args, result, "\n".join([*head, *opened]))


def _chain_entry(index, selector: str):
    """The registered project ``selector`` names, refused when its manifest is gone."""
    entry = index.match(selector)
    if not entry.has_manifest:
        raise UsageError(
            f"{entry.name} is registered, but {entry.root or 'its root'} no longer "
            f"carries a manifest. `invariant oracle projects prune` drops it"
        )
    return entry


def cmd_oracle_next(args) -> int:
    """What the oracle would start next in one project, and why (ADR-027 D3).

    Reads the project's queue, its backlog and its chain settings
    (``chain.read_inputs``), the chain ledger's pause and counts, and one scan
    of its sessions and windows, then asks ``oracle/chain.decide``. Starts
    nothing: the watcher's chain step acts on the same verdict. Exit 0
    whatever it decides; an unknown project or a lost manifest exits 2.
    """
    from datetime import datetime, timezone

    from ..core.home import load_user_config
    from ..core.queue import QUEUED
    from ..oracle import chain, chainstep, startsession, usage
    from ..oracle.recommend import assess
    from ..oracle.scan import scan_all
    from . import space_wiring
    from .setting_wiring import unallowed

    index = _project_index()
    entry = _chain_entry(index, args.project)
    beside = _batch_of(index, entry.key)
    if beside is not None:
        from .commands import oracle as oracle_plugin

        return emit(args, {"project": entry.to_dict(), "verdict": "side_by_side", "batch": beside},
                    "\n".join([f"{entry.name}: {oracle_plugin.batch_head(beside)}",
                               *oracle_plugin.batch_lines(beside)]))
    inputs = chain.read_inputs(entry.root)
    queue, ready = inputs.queue, inputs.ready
    now = time.time()
    snapshots = scan_all(index, cache=_oracle_cache(), select=entry.key)
    projects = assess(snapshots, now)["projects"]
    project = projects[0] if projects else {}
    live = chain.live_sessions(project)
    config = load_user_config()
    reading = _oracle_plan_usage(index)()
    ledger = chainstep.limits(index.home, entry.key, now, reading, usage.weekly_max(config))
    live = [s for s in live if s.session_id not in ledger["released"]]
    windows = startsession.open_windows(project, ledger["kept"])
    cap = chainstep.machine_cap(config)
    space = space_wiring.standing()
    first = chainstep.unallowed_hold(unallowed) or chainstep.space_hold(space)
    verdict = chain.decide(
        queue=queue,
        ready=ready,
        settings=inputs.settings,
        live=live,
        windows=windows,
        now=datetime.fromtimestamp(now, timezone.utc).astimezone(),
        paused=ledger["paused"],
        started_today=ledger["started_today"],
        machine_live=ledger["machine_live"],
        machine_cap=cap,
        usage_hold=first.reason if first else ledger["usage"],
        unreproduced=inputs.unreproduced,
        items=inputs.items,
    )
    verdict.limit = chainstep.limit_named(verdict.limit, first)
    held = {e.ref for e in queue.entries}
    document = {
        "project": entry.to_dict(),
        **verdict.to_dict(),
        "facts": {
            "live_sessions": [
                {"session_id": s.session_id, "name": s.name, "state": s.state,
                 "report": s.report}
                for s in live
            ],
            "open_windows": windows,
            "queued": sum(1 for e in queue.entries if e.state == QUEUED),
            "ready": sum(1 for item in ready if item.id not in held),
            "paused": ledger["paused"],
            "started_today": ledger["started_today"],
            "daily_cap": inputs.settings.daily_cap,
            "machine_live": ledger["machine_live"],
            "machine_cap": cap,
            "usage": _usage_facts(reading, usage.weekly_max(config), ledger["usage"]),
            "space": space.to_dict(),
            "released": ledger["released"],
            "kept": ledger["kept"],
        },
    }
    head = verdict.verdict + (f" ({verdict.mode})" if verdict.mode else "")
    candidate = verdict.candidate
    if candidate is not None:
        named = f"{candidate.entry} {candidate.ref}" if candidate.entry else candidate.ref
        head += f": {named}"
        if candidate.title:
            head += f" — {candidate.title}"
        if candidate.reproduce:
            head += " (reproduce first)"
    lines = [f"{entry.name}: {head}"]
    if candidate is not None and candidate.brief:
        lines.append(f"  brief: {candidate.brief}")
    lines.append("  why:")
    lines += [f"    - {reason}" for reason in verdict.reasons]
    lines.append("  nothing was started: oracle next only decides; a finished session's "
                 "`invariant session next` acts on it, and `invariant oracle chain start` "
                 "starts it by hand")
    return emit(args, document, "\n".join(lines))


def _project_sharing(index, key: str):
    """What the running tasks of the registered project ``key`` share, whether a batch is on or
    not: what begins with one, and what its plan is made over (ADR-046 D10)."""
    manifest = Manifest.locate(Path(index.match(key).root))
    store = JsonStore(manifest.state_root)
    return _sharing_of(manifest, store, SessionDomain(manifest, store))


def _machine_reading():
    """How busy this machine is (ADR-046 D19). A seam: a test says it."""
    from ..hosts.machine import Machine

    return Machine().read()


def _chain_sharing(index, key: str):
    """The hand the chain step writes a project's shared files through, or ``None`` with no
    batch on there (ADR-046 D13): the oracle writes no record of a project. ``key`` is the
    project's state root, so a project with no batch costs one look at one folder."""
    from ..core.sharing import RECORD

    if not (Path(key) / RECORD).is_file():
        return None
    return _project_sharing(index, key) if index.get(key) is not None else None


def _real_chain_hands(index):
    """The launch and the queue's writes, for the chain step (ADR-027 D9).

    The launch is ``oracle start-session``'s own two steps, so a chained
    window is named, placed and refused exactly as one the user starts; the
    queue's writes go through ``domains/queue`` in the project the index
    names. The oracle imports neither.
    """
    from ..domains.queue import QueueDomain
    from ..oracle.chain import routed
    from ..oracle.chainstep import ChainHands

    def queue_of(key: str) -> QueueDomain:
        return _queue_of(Manifest.locate(Path(index.match(key).root)))

    def start(key: str, label: str, prompt: str, entry: str | None) -> dict:
        chosen = _entry_runs_on(index.match(key), entry)
        if chosen.route:
            prompt = routed(prompt, chosen.route)
        _, prepared = _start_prepare(index, key, label, prompt, time.time(), model=chosen.model,
                                     effort=chosen.effort)
        result, _lines = _start_launch(prepared)
        return {"name": result["name"], "pid": (result.get("successor") or {}).get("pid")}

    def begin(key: str, entry: str | None, ref: str) -> str:
        return queue_of(key).begin(entry, ref)

    def mark(key: str, entry: str, state: str, session=None, reason=None):
        return queue_of(key).mark(entry, state, session, reason)

    def fail(key: str, entry: str, reason: str):
        return queue_of(key).fail(entry, reason)

    def requeue(key: str, entry: str, to: int | None = None):
        return queue_of(key).requeue(entry, to)

    def mirror(key: str) -> dict:
        return queue_of(key).mirror()

    def reproduced(key: str, entry: str, outcome: str):
        return queue_of(key).after_reproduce(entry, outcome)

    def strand(key: str, entry: str, reason: str):
        return queue_of(key).strand(entry, reason)

    return ChainHands(start=start, begin=begin, mark=mark, fail=fail, nudge=_chain_typer(),
                      close=_chain_closer(index), requeue=requeue, mirror=mirror,
                      reproduced=reproduced, strand=strand, resume=_chain_resumer(index),
                      look=_chain_looker(index), sharing=lambda key: _chain_sharing(index, key),
                      share=lambda key: _project_sharing(index, key).switch_on(),
                      room=lambda: _machine_reading())


def _real_chain_typer():
    """It types only into an empty input line it has seen (DEC_ADR_038_B198)."""
    from ..hosts.claude_code_launch import TerminalReader, TerminalTyper
    from ..hosts.claude_code_line import LineTyper
    from ..hosts.tmux import TmuxReader, TmuxTyper

    return LineTyper(TmuxTyper(fallback=TerminalTyper()),
                     TmuxReader(fallback=TerminalReader())).type


def _chain_typer():
    """What types a line into a window for the chain step: the waiting
    window's line and the health check (ADR-038 D8, D9), and the hand-over's
    lines and nudge. A pane of one of invariant's tmux sessions is typed
    into with tmux (DEC_ADR_042_I4), where its input line was seen empty; a
    Terminal tab is not (DEC_ADR_038_B198).

    A seam, like ``_oracle_host_seams``: the suite replaces it where a test
    types, so no test types into a terminal. Every line of the oracle's own
    goes this way, and is noted first as none of a person's (ADR-045 I8).
    """
    return _oracle_typed().noting(_real_chain_typer())


def _oracle_typed():
    """The lines the oracle typed by itself (``oracle/typed``), by Claude Code's
    own fingerprint of a prompt."""
    from ..hosts.claude_code_talk import prompt_digest
    from ..oracle.home import oracle_home
    from ..oracle.typed import TypedLines

    return TypedLines(oracle_home(), prompt_digest)


def _note_first_message(prompt: str | None) -> None:
    """A new window's first message is typed by no person, so it answers no
    question asked before it. One that cannot be noted is said, and the
    window opens."""
    if not prompt:
        return
    try:
        _oracle_typed().note(prompt)
    except InvariantError as exc:
        print(f"invariant: the window's first message was not noted: {exc}", file=sys.stderr)


def _real_chain_resumer(index):
    from ..oracle import startsession

    def resume(key: str, cwd: str, host: str, label: str, line: str,
               entry: str | None) -> dict:
        project = index.match(key)
        name = startsession.session_name(project.name, label, _oracle_names_in_use())
        chosen = _entry_runs_on(project, entry)
        plan, pid = _open_claude_window(name, line, cwd, resume=host, model=chosen.model,
                                        effort=chosen.effort)
        return {"name": plan.name, "pid": pid}

    return resume


def _entry_runs_on(project, entry: str | None):
    """The model, the effort and the route a window launched for queue entry ``entry`` of the
    registered ``project`` goes by (DEC_ADR_037_D26, DEC_ADR_045_I18B, I26C): the entry's own, where
    ``QueueDomain.launch_model`` finds they hold; ``None`` for each that is the
    project's. Why the entry's own were not used is sent to the user through the
    oracle's notifier, never raised: the window still opens."""
    from ..domains.queue import LaunchModel

    if not entry:
        return LaunchModel(None)
    try:
        chosen = _queue_of(Manifest.locate(Path(project.root))).launch_model(entry)
    except (InvariantError, OSError) as exc:
        chosen = LaunchModel(None, f"what {entry} runs on could not be read ({exc}), so it runs "
                                   f"on the default model and effort", why="that could not be read")
    if chosen.note:
        _entry_model_said(project, entry, chosen)
    return chosen


def _entry_model_said(project, entry: str, chosen) -> None:
    """Tell the user why an entry runs on the project's model and effort, or takes its route: in
    plain words, the task by its title, with its line a tap away. One notice, whatever does not
    hold. The ids are said on stderr, with a notice that fails, since the launch goes on either
    way."""
    from ..oracle.notify import Notification

    print(f"invariant: {chosen.note}", file=sys.stderr)
    try:
        title = _entry_title(project.root, entry)
        about, message = _not_as_picked(f"“{title}”" if title else "A task", chosen.why,
                                        chosen.route_why)
        _oracle_notifier().notify(Notification(
            title=f"invariant: {project.name}", subtitle=about, message=message,
            opens=_app_addresses().project(project.key)))
    except Exception as exc:  # noqa: BLE001 - the window opens on the default whatever the notice
        print(f"invariant: the notice was not sent: {exc}", file=sys.stderr)


def _not_as_picked(task: str, why: str | None, route_why: str | None) -> tuple[str, str]:
    """What a notice is about and says, where the model and effort (``why``) or the route
    (``route_why``) picked for ``task`` are not taken: one reason is said once."""
    works = "works with the project’s own {}, and not with what was picked for it: {}."
    takes = "takes the project’s own route, and not the one that was picked for it: {}."
    if route_why is None:
        return "Model and effort", f"{task} {works.format('model and effort', why)}"
    if why is None:
        return "Route", f"{task} {takes.format(route_why)}"
    both = "Route, model and effort"
    if why == route_why:
        return both, f"{task} {works.format('route, model and effort', why)}"
    return both, (f"{task} {works.format('model and effort', why)} "
                  f"It {takes.format(route_why)}")


def _entry_title(root, entry: str) -> str | None:
    """What a queue entry goes by, as its stop on the line does, or ``None``."""
    from ..oracle.reads import item_titles
    from ..oracle.titles import titled

    try:
        found = _queue_of(Manifest.locate(Path(root))).list().find(entry)
    except (InvariantError, OSError):
        return None
    return titled(found.to_dict(), item_titles(str(root)))


def _chain_resumer(index):
    """What reopens a crashed chained window on its own conversation (ADR-038 D10).

    ``_open_claude_window`` with ``resume``: a new Terminal window in the
    session's worktree running ``claude --resume <host session id>``, named as
    an ``oracle start-session`` window is and under the window model's guard
    (ADR-030 D6). A seam: the suite replaces it, so no test opens a window.
    """
    return _real_chain_resumer(index)


def _real_chain_looker(index):
    from ..oracle.recommend import assess
    from ..oracle.scan import scan_all

    def look(key: str) -> dict | None:
        snapshots = scan_all(index, cache=_oracle_cache(), select=key)
        found = assess(snapshots, time.time())["projects"]
        return next((p for p in found if p.get("unread") is None), None)

    return look


def _chain_looker(index):
    """The chain step's last look before it reopens a window (ADR-038 D18): that
    one project scanned afresh, with a cache of its own, so nothing a tick read
    earlier answers for it. ``None`` when it cannot be read. A seam."""
    return _real_chain_looker(index)


def _chain_closer(index):
    """What ends a stalled chained window and its tab: close-host's own path.

    The window's facts are checked again at the moment of the close
    (``closehost.close_host``); the session it serves is the one being given
    up, so its binding does not refuse it. A window already gone is said, not
    refused. A seam: the close goes through ``_oracle_host_seams``.
    """
    from ..oracle.closehost import CloseRequest, close_host

    def close(host: dict) -> list[str]:
        pid = host.get("pid")
        seams = _oracle_host_seams()
        if not isinstance(pid, int) or not seams.alive(pid):
            return ["its window had already closed"]
        request = CloseRequest(str(host.get("host_session_id") or ""), pid,
                               str(host.get("process_start") or ""), host.get("tty"))
        return close_host(request, seams, lambda: None)

    return close


def _chain_hands(index):
    """What the chain step launches and writes through. A seam, like
    ``_handoff_launcher``: the start below it reaches the suite's inert
    launcher and successor watch, so no test opens a window."""
    return _real_chain_hands(index)


def _oracle_history(index):
    """When each chained start ended, kept beyond the ledger's hundred (ADR-045 I5)."""
    from ..oracle.history import History

    return History(index.home)


def _user_limits():
    """The user's own two limits, the week's share and the most tasks at once, as their file has
    them now; what a file that cannot be read raises is for whoever asks to judge."""
    from ..core.home import load_user_config
    from ..oracle.chainstep import limits_of

    return limits_of(load_user_config())


def _oracle_chain_step(index, notifier, space=None):
    """The watcher's chain step, with how much is free as ``space`` says, asked anew each time without it, with the usage seam and the user's own two limits, which it asks
    for at each step: the week's, and the machine cap, which holds an idle chain's start as it
    holds a hand-over (ADR-038 D21)."""
    from ..oracle.chainstep import ChainStep
    from . import space_wiring
    from .setting_wiring import unallowed

    return ChainStep(index.home, _chain_hands(index), notifier,
                     usage=_oracle_plan_usage(index), user_limits=_user_limits,
                     unallowed=unallowed, space=space or space_wiring.standing,
                     ended=_oracle_history(index).note,
                     addresses=_app_addresses())


def _real_oracle_reaper(index):
    from ..hosts.tmux import TmuxSessions
    from ..oracle.reaper import Reaper
    from ..oracle.webactions import AuditLog
    from .host_close import ReapEnder

    return Reaper(TmuxSessions(), ReapEnder(_oracle_host_seams()),
                  AuditLog(index.home).record)


def _oracle_reaper(index):
    """The watcher's reaper (ADR-042 D5, increment 6).

    ``hosts/tmux``'s ``TmuxSessions`` as its ``ReapWindows``,
    ``host_close.ReapEnder`` over ``_oracle_host_seams`` as its
    ``WindowEnder``, and the actions audit log's ``record``; the oracle
    imports none of them. A seam, like ``_oracle_cache``: a test hands its
    own, so none lists or ends a real tmux session.
    """
    return _real_oracle_reaper(index)


def _oracle_audit(home: Path, write: Callable[[dict[str, Any]], None] | None = None
                  ) -> Callable[[Mapping[str, Any]], None]:
    """What writes a line in the audit for the page, through ``write`` where the page has a log of its
    own. One that has only a device's id gets its
    name, so that a device removed later is still named (DEC_ADR_045_I27B)."""
    from ..oracle.devices import DeviceStore
    from ..oracle.webactions import AuditLog

    def record(line: Mapping[str, Any]) -> None:
        said = dict(line)
        if said.get("device") and said.get("device_name") is None:
            try:
                said["device_name"] = next((one.name for one in DeviceStore(home).devices()
                                            if one.id == said["device"]), None)
            except InvariantError:
                said["device_name"] = None      # the line itself is worth more than the name
        (write or AuditLog(home).record)(said)

    return record


def _question_steps(index, paired=None, store=None):
    """The use case of a question as this machine has it (ADR-045 I8):
    ``cli/question_desk`` with Claude Code's fingerprint of a prompt, the audit
    log and each registered project's settings. ``paired`` is the web agent's."""
    from ..hosts.claude_code_talk import prompt_digest
    from . import question_desk as desk

    return desk.steps(
        words=desk.HeardInWindow(prompt_digest, _oracle_typed().has),
        settings=desk.ProjectSettings(lambda project: _question_root(index, project)),
        audit=_oracle_audit(index.home), paired=paired, store=store)


def _question_root(index, project: str) -> str:
    """Where the project with a key has its configuration: as it is registered,
    else where this command runs, if that is it."""
    entry = next((e for e in index.list() if e.key == project), None)
    if entry is not None:
        return entry.root
    here = Manifest.locate(Path.cwd())
    if str(here.state_root) != project:
        raise UsageError(f"{project} is no project this Mac knows")
    return str(here.root)


def _oracle_question_step(index, notifier):
    """The watcher's step for the questions (``oracle/questionstep``): it types
    through the chain's own typer, so each line is noted first."""
    from ..oracle.chainstep import type_line
    from ..oracle.devices import DeviceStore
    from ..oracle.questionstep import QuestionStep
    from . import alerts_wiring
    from .question_desk import shown_on_the_page

    return QuestionStep(
        _question_steps(index), notifier,
        type=lambda tty, line: type_line(index.home, _chain_typer(), tty, line),
        shown=lambda: shown_on_the_page(DeviceStore(index.home).devices),
        speaks=lambda: _oracle_transcriber().ready() is None,
        paired=lambda: alerts_wiring.paired(index.home),
        reaches=lambda: alerts_wiring.reached(index.home))


def _oracle_plan_usage(index):
    """The plan's last usage reading, as the status line recorded it (ADR-027 ruling 10).

    The host-neutral ``plan_usage`` fact in the oracle home, read afresh on
    every call; the oracle reads it through this seam and nothing else.
    """
    from ..oracle.usage import read_usage

    return lambda: read_usage(index.home)


def _record_landed(ctx: Context, session, commit: str | None) -> list[str]:
    """The landed commit, set on the session's pipeline for the oracle's Recent
    reviews (DEC_ADR_040_I3). The merge has happened: a record that cannot be
    written costs it nothing and is said."""
    if not commit:
        return []
    try:
        ctx.pipelines.record_landed(session.id, commit)
    except InvariantError as exc:
        return [f"the landed commit was not recorded for the Recent reviews: {exc}"]
    return []


def _oracle_review_reader(index, load=None):
    """The Recent reviews feed's read (ADR-040 increment 3): each registered
    project's landings and their verdicts, read from its state root, its
    window from its own ``oracle.reviews.days``. The page reads it through
    the ``Reviews`` port it is handed. ``load`` reads a ruleset, as a page that reads
    them for its other screens too hands it."""
    from functools import partial

    from ..oracle.reviews import ReviewReader, project_settings

    return ReviewReader(settings=partial(project_settings, load=load or _kept_rules().load))


def _kept_rules():
    """What a long-lived page reads house rules through: again only where they changed
    (DEC_ADR_050_D7)."""
    from ..oracle.keptrules import KeptRules

    return KeptRules()


def _weekly_limit() -> float:
    """What the user's file has as the week's limit now. A page is served for days, and that file
    may be changed on it. One that cannot be read raises, for no other limit is true then."""
    return _user_limits().weekly_max


def _oracle_chain_reader(index, records=None):
    """The chain as the phone reads it (ADR-027 increment 3): the ledger, each
    project's queue and the weekly-usage hold, through the same usage seam and
    cap the chain step is given, and each project's sessions started today,
    counted as ``oracle chain status`` counts them (ADR-031 increment 4), over ``records``
    where a page's scan keeps them already (``core/kept``)."""
    from ..core.kept import KeptStores
    from ..oracle.chainview import ChainReader

    records = KeptStores() if records is None else records
    return ChainReader(index.home, usage=_oracle_plan_usage(index),
                       cap=_weekly_limit,
                       sessions=lambda root, now: _sessions_started_at(root, now, records))


def _chain_line(action: dict) -> str:
    return f"  CHAIN  {action['project']}  {action['action']}: {action['detail']}"


def cmd_oracle_chain_pause(args) -> int:
    """Pause a project's chain by hand (ADR-027 D6): nothing starts until resume."""
    from ..oracle import chainstep

    index = _project_index()
    entry = _chain_entry(index, args.project)
    reason = (args.reason or "").strip() or "paused by hand"
    if "\n" in reason or "\r" in reason:
        raise UsageError("a pause reason is one line")
    out = chainstep.pause(index.home, entry.key, reason, time.time())
    return emit(args, {"project": entry.to_dict(), **out},
                f"{entry.name}: the chain is paused: {out['paused']['reason']}")


def cmd_oracle_chain_resume(args) -> int:
    """Lift a project's pause, and renew the tries to reopen its job's window,
    paused or not (ADR-038 D19). No failed entry is retried."""
    from ..oracle import chainstep

    index = _project_index()
    entry = _chain_entry(index, args.project)
    out = chainstep.resume(index.home, entry.key, time.time())
    was = out["was"]
    text = (f"{entry.name}: resumed; it was paused: {was.get('reason')}" if was
            else f"{entry.name}: not paused"
                 + ("" if out["renewed"] else "; nothing to resume"))
    if out["renewed"]:
        text += "; its tries to open a window start over"
    return emit(args, {"project": entry.to_dict(), **out}, text)


def cmd_oracle_chain_status(args) -> int:
    """Each project's chain: paused, stuck and why, or running (ADR-038 D22), the
    start it follows, today's starts, the caps, and the plan's weekly usage with
    its hold (ADR-027 ruling 10)."""
    from ..core.home import load_user_config
    from ..oracle import chain, chainstep, usage
    from ..oracle.watcher import snapshot_status
    from . import space_wiring

    index = _project_index()
    entries = [_chain_entry(index, args.project)] if args.project else index.list()
    now = time.time()
    ledger = chainstep.status(index.home, now)
    rows, lines = [], []
    for entry in entries:
        state = ledger["projects"].get(entry.key) or {}
        try:
            cap = chain.ChainSettings.from_manifest(Manifest.locate(Path(entry.root))).daily_cap
        except InvariantError:
            cap = None
        current = state.get("current") or []
        chained = state.get("started_today", 0)
        try:
            sessions_today = _sessions_started_on(Manifest.locate(Path(entry.root)), now)
        except (InvariantError, OSError):
            sessions_today = None
        waits, unread = _chain_waiting(entry.root)
        row = {"key": entry.key, "name": entry.name, "paused": state.get("paused"),
               "resumed": state.get("resumed"), "current": current,
               "proposed": state.get("proposed") or [],
               "started_today": chained, "sessions_today": sessions_today,
               "chained_today": chained, "daily_cap": cap,
               "starts": state.get("starts") or [], "waiting": waits}
        rows.append(row)
        said, why = _chain_said(state)
        row.update(status=said, why=why)
        following, each = chainstep.following(current)
        shown = "PAUSED" if said == chain.PAUSED else chainstep.tally(state)
        beside = _batch_of(index, entry.key)
        if beside is not None:
            from .commands import oracle as oracle_plugin

            row.update(batch=beside)
            shown = shown if said == chain.PAUSED else oracle_plugin.batch_head(beside)
            following = oracle_plugin.batch_head(beside) if said == chain.PAUSED else None
            each, why = oracle_plugin.batch_lines(beside), why if said == chain.PAUSED else None
            waits = [w for w in waits if w["entry"] not in {p["entry"] for p in beside["passed"]}]
        row["batches"] = state.get("batches") or []
        lines.append(f"{entry.name}: " + (shown if why is None else f"{shown}: {why}")
                     + (f"; {following}; " if following else "; ")
                     + f"{'?' if sessions_today is None else sessions_today} started today "
                     + f"({chained} chained), daily cap {'none' if cap is None else cap}")
        lines += each
        if unread:
            lines.append(f"  queue not read: {unread}")
        lines += [f"  {w['entry']} waits on " + ", ".join(x["why"] for x in w["waits"])
                  for w in waits]
        row["landed"] = state.get("landed") or []
        row["kept"] = state.get("kept") or []
        if row["kept"]:
            count = len(row["kept"])
            lines.append(f"  {count} window{'' if count == 1 else 's'} kept open beside "
                         f"the chain")
        for landed in row["landed"]:
            lines.append(f"  window of {landed.get('entry')} {landed.get('ref')} landed: "
                         f"{landed.get('state')}"
                         + (f" ({(landed.get('notice') or {}).get('why')})"
                            if landed.get("notice") else ""))
    watcher = snapshot_status(index.home, now)
    if watcher["stale"]:
        lines.append("no watcher is keeping this true: "
                     + ("none has run" if watcher["age"] is None else
                        f"the last one wrote {int(watcher['age'] // 60)} minutes ago")
                     + "; see invariant oracle status")
    heavy_runs = _heavy_runs()
    lines += heavy_runs.lines()
    config = load_user_config()
    cap = chainstep.machine_cap(config)
    lines.append(f"machine: {ledger['machine_live']} of "
                 f"{'no cap' if cap is None else cap} chained sessions live"
                 + (f"; {ledger['notices_owed']} notices owed" if ledger["notices_owed"] else ""))
    space = space_wiring.standing()
    short = chainstep.space_hold(space)
    if short is not None:
        lines.append(f"space: {short.reason}")
    most = usage.weekly_max(config)
    reading = _oracle_plan_usage(index)()
    held = usage.hold(reading, now, most, chainstep.greenlit(ledger))
    facts = _usage_facts(reading, most, held.reason if held else None)
    facts["greenlight"] = (ledger["usage"].get("greenlight") or {}).get("at")
    shown = "?" if facts["weekly"] is None else f"{facts['weekly']:g}%"
    lines.append(f"weekly usage: {shown} of {most:g}%"
                 + (f"; HELD: {held.reason}" if held else "; not held")
                 + (f"; greenlight given {facts['greenlight']}" if facts["greenlight"] else ""))
    return emit(args, {"projects": rows, "machine_live": ledger["machine_live"],
                       "machine_cap": cap, "notices_owed": ledger["notices_owed"],
                       "usage": facts, "weekly_usage_max": most,
                       "heavy_runs": heavy_runs.to_dict(), "space": space.to_dict(),
                       "watcher": {"stale": watcher["stale"], "age": watcher["age"]}},
                "\n".join(lines))


def _chain_said(state: dict) -> tuple[str, str | None]:
    """A chain in one word and why (ADR-038 D22): a pause's reason, with the
    lost window's when its job has none, or the lost window's alone."""
    from ..oracle import chain, chainstep

    lost = chainstep.lost_lines(state)
    said = chainstep.standing(state)
    if said != chain.PAUSED:
        idle = state.get("idle") or {}
        return said, chain.idle_line(idle) if idle else lost
    reason = str((state.get("paused") or {}).get("reason"))
    return said, reason if lost is None else f"{reason}; {lost}"


def _chain_waiting(root: str) -> tuple[list[dict], str | None]:
    """A project's queued entries that wait, as ``oracle next`` names them, and
    why the queue could not be read, if it could not (ADR-027 ruling 22, D69)."""
    from ..core.queue import waiting
    from ..oracle import chain

    try:
        inputs = chain.read_inputs(root)
    except (InvariantError, OSError, ValueError) as exc:
        return [], str(exc)
    waits = waiting(inputs.queue, inputs.items)
    return [{"entry": e.id, "ref": e.ref, "waits": [w.to_dict() for w in waits[e.id]]}
            for e in inputs.queue.entries if e.id in waits], None


def _sessions_started_on(manifest, now: float, store=None) -> int:
    """The project's sessions whose record was created on ``now``'s local day.

    ADR-031 D12: read through an inert store from the project's state root,
    torn-down and abandoned records included. A record written before
    ``created`` existed is not counted. ``store`` is one over that state root
    that somebody keeps.
    """
    from ..core.store import InertStore
    from ..domains.session import SessionDomain
    from ..oracle.chainstep import local_day

    today = local_day(now)
    if store is None:
        store = InertStore(Path(manifest.state_root))
    sessions = SessionDomain(manifest, store=store)
    began = (sessions.told(one, "created", lambda session: session.created)
             for one in store.list_ids("sessions"))
    return sum(1 for created in began if created and local_day(created) == today)


def _sessions_started_at(root: str, now: float, records) -> int:
    """The phone's count of a project's sessions started today, by its root
    (ADR-031 D12, :need:`DEC_ADR_031_I4`): ``oracle chain status``'s own count, over
    ``records``, which reads a session's again only where it changed (DEC_ADR_050_D7)."""
    from ..oracle.projectreads import settings_of

    manifest = settings_of(root)
    return _sessions_started_on(manifest, now, records.of(Path(manifest.state_root)))


def _batch_of(index, key: str) -> dict | None:
    """The batch of the project ``key``, as who asks sees it (ADR-046 D21); ``None`` with none."""
    from ..oracle import batchview, chainstep

    state = chainstep.read_ledger(index.home)["projects"].get(key) or {}
    if not state.get("batch"):
        return None
    try:
        files = _chain_sharing(index, key)
        shared = files.look() if files is not None else None
    except InvariantError:
        shared = None
    return batchview.view(state, shared, time.time(), _heavy_runs().of_session)


def cmd_oracle_chain_parallel(args) -> int:
    """Run a project's queued entries side by side for one batch (ADR-046 D10): the ``oracle``
    plug-in's handler, handed the ledger's switches, the user's yes and the machine's reading."""
    from ..core.room import room_for
    from ..oracle.batchswitch import Switches
    from .commands import oracle as oracle_plugin

    index = _project_index()
    entry = _chain_entry(index, args.project)
    step = _oracle_chain_step(index, _oracle_notifier())

    def machine() -> dict:
        reading = _machine_reading()
        room = room_for(reading, len(step.current(entry.key)))
        return {"per_core": reading.per_core, "memory": reading.memory, "why": room.why}

    return oracle_plugin.parallel_command(args, oracle_plugin.Hands(
        switches=Switches(step.beside, step.begin_files, entry.key, entry.name, entry.root,
                          os.cpu_count()),
        files=_project_sharing(index, entry.key), machine=machine,
        offers=lambda: [o.to_dict() for o in _queue_of(
            Manifest.locate(Path(entry.root))).offers()],
        confirm=_the_users_yes(args, entry.root, "oracle chain parallel"), emit=emit,
        refuse=UsageError, now=time.time, project=entry.to_dict()))


def _usage_facts(reading, most, held: str | None) -> dict:
    """The plan's usage as ``oracle next`` and ``chain status`` show it."""
    return {
        "weekly": reading.weekly if reading else None,
        "five_hour": reading.five_hour if reading else None,
        "read_at": reading.read_at if reading else None,
        "weekly_usage_max": most,
        "hold": held,
    }


def cmd_oracle_chain_greenlight(args) -> int:
    """Let the chain go ahead while the plan's weekly usage cannot be read (ruling 10).

    Machine-wide, as the usage is the plan's. It lasts until a fresh reading
    arrives, which judges again. Refused (exit 2) while a fresh reading is at
    or over ``chain.weekly_usage_max``; with nothing held, nothing is recorded.
    """
    from ..core.home import load_user_config
    from ..oracle import chainstep, usage

    index = _project_index()
    out = chainstep.greenlight(index.home, time.time(), _oracle_plan_usage(index)(),
                               usage.weekly_max(load_user_config()))
    text = ("greenlight given: the chain goes ahead until a fresh usage reading arrives"
            if out["greenlit"] else f"no greenlight recorded: {out['why']}")
    return emit(args, out, text)


def _real_chain_session_host(index, entry, current: dict) -> dict | None:
    from ..oracle.recommend import assess
    from ..oracle.scan import ROW_SESSION, scan_all

    snapshots = scan_all(index, cache=_oracle_cache(), select=entry.key)
    for project in assess(snapshots, time.time())["projects"]:
        for row in project.get("rows") or []:
            if row.get("kind") == ROW_SESSION and row.get("session_id") == current.get("session"):
                hosts = [h for h in row.get("hosts") or [] if h.get("current")]
                if hosts and hosts[0].get("alive") is True:
                    return hosts[0]
    return None


def _chain_session_host(index, entry, current: dict) -> dict | None:
    """The live window of a chained start's session, from a fresh scan; ``None``
    when gone. What a yield closes (ADR-027 D74)."""
    return _real_chain_session_host(index, entry, current)


def cmd_oracle_chain_yield(args) -> int:
    """Put a work-free chained start back on the queue (ADR-027 ruling 23, D74).

    Its bound session must have done no work. The step closes the window and
    requeues the entry at ``--to``, else where it stands, recording the start
    ``yielded``; the session is then abandoned here, since the oracle writes no
    record. Refused (exit 2) without a chained start, a bound session, or for
    a session that did work; and without ``--entry`` while the chain follows
    more than one start (ADR-046 D8).
    """
    index = _project_index()
    entry = _chain_entry(index, args.project)
    step = _oracle_chain_step(index, _oracle_notifier())
    current = step.to_yield(entry.key, entry.name, args.entry)
    manifest = Manifest.locate(Path(entry.root))
    if args.to is not None:
        size = len(_queue_of(manifest).list().entries)
        if not 1 <= args.to <= size:
            raise UsageError(f"position {args.to} is outside the queue: use 1 to {size}; "
                             f"nothing was done")
    host = _chain_session_host(index, entry, current) if current.get("session") else None
    actions = step.yield_start(entry.key, entry.name, entry.root, host, args.to,
                               current.get("entry"))
    session = current["session"]
    sessions = SessionDomain(
        manifest, JsonStore(manifest.state_root),
        host_alive=_lease_host_alive if manifest.store is not None else None)
    try:
        sessions.transition(session, "abandoned", reason=_YIELD_REASON)
    except LockTimeout as exc:
        raise LockTimeout(
            f"{exc}\n  the start was yielded and its window closed; what is left is the "
            f"session: invariant session transition abandoned --id {session} --reason "
            f"{_YIELD_REASON!r}"
        ) from exc
    return emit(args, {"project": entry.to_dict(), "actions": actions, "abandoned": session},
                "\n".join([*(_chain_line(a) for a in actions),
                           f"  session {session} is abandoned ({_YIELD_REASON})"]))


#: The reason a yielded session's abandon carries (ADR-027 D74).
_YIELD_REASON = "yielded to the queue by the user"


def cmd_oracle_chain_start(args) -> int:
    """Start one session of a project's chain, as the user (ADR-038 ruling 1).

    Accepts a proposal: the named ``--entry``, or the named ready backlog
    ``--item`` no entry names (a backlog proposal, ADR-027 increment 3), else
    the queue's first queued entry whatever its mode, else the backlog's first
    ready item. No limit holds it (D5); it is recorded as a chained start by
    the user, and from then on sessions hand over to each other. Refused (exit
    2) with nothing to start, or while the project has a live chained window:
    a chained start the ledger follows, or a waiting window (``start_now``).
    A launch that fails exits 1 and is marked failed.
    """
    from ..oracle import chain, chainstep

    index = _project_index()
    entry = _chain_entry(index, args.project)
    step = _oracle_chain_step(index, _oracle_notifier())
    following = step.current(entry.key)
    beside = _batch_of(index, entry.key)
    if beside is not None and not args.entry:
        raise UsageError(
            f"a batch is on in {entry.name} and starts its entries by itself; name one to start "
            f"it now: --entry Q<n>. Nothing was started")
    if following and beside is None:
        raise UsageError(chainstep.second_start(entry.name, following))
    from ..core.queue import waiting

    inputs = chain.read_inputs(entry.root)
    waits = waiting(inputs.queue, inputs.items)
    overridden: list[str] = []
    if args.entry:
        found = inputs.queue.find(args.entry)
        if found.state != "queued":
            raise UsageError(f"{found.id} is {found.state}; only a queued entry starts")
        candidate = chain.entry_candidate(found)
        if found.id in waits:
            overridden.append(f"{found.id} starts by hand over its waits on "
                              + ", ".join(w.why for w in waits[found.id]))
    elif args.item:
        candidate = chain.backlog_candidate(inputs.queue, inputs.ready, args.item)
        if candidate is None:
            raise UsageError(
                f"{args.item} is not a ready backlog item that no queue entry names in "
                f"{entry.name}; nothing was started"
            )
    else:
        candidate = chain.by_hand(inputs.queue, inputs.ready, waits, inputs.items)
        walked = chain.walk(inputs.queue, inputs.settings, waits, inputs.items, by_hand=True)
        if walked.hold is not None:
            raise UsageError(
                f"nothing was started in {entry.name}: {chain.hold_line(walked.hold)}. "
                f"Start an entry by name with --entry Q<n>"
            )
    if candidate is None:
        raise UsageError(
            f"nothing to start in {entry.name}: no entry is queued and no backlog item is "
            f"ready"
        )
    if candidate.note:
        overridden.append(candidate.note)
    candidate = chain.reproducing(candidate, inputs.unreproduced, inputs.settings)
    actions, opened = step.start_now(entry.key, entry.name, entry.root, candidate,
                                     inputs.settings, time.time())
    lines = [*overridden, *(_chain_line(a) for a in actions)]
    if opened is None:
        raise InvariantError("\n".join(["the start failed:", *lines]))
    started = {"entry": candidate.entry if candidate.entry else None, "ref": candidate.ref,
               "name": opened.get("name"), "pid": opened.get("pid")}
    for current in step.current(entry.key):
        if current.get("name") == opened.get("name"):
            started["entry"] = current.get("entry")
    return emit(args, {"project": entry.to_dict(), "started": started, "actions": actions,
                       "overridden": overridden},
                "\n".join(lines))


def cmd_oracle_tui(args) -> int:
    """The live dashboard. Needs the ``invariant[oracle]`` extra (Textual).

    Reads the watcher's snapshot while it is fresh, else scans in-process
    behind a banner. Every action is confirmed first. ``n`` starts a new
    Claude window through ``oracle start-session``'s own two steps
    (``_oracle_starter``), as the phone's "New session" sheet does.
    """
    try:
        from ..oracle import tui
    except ImportError as exc:
        # Textual, or the rich it brings with it; any other failure is a bug
        # and is not disguised as a missing extra.
        if (exc.name or "").split(".")[0] not in ("textual", "rich"):
            raise
        raise UsageError(
            "the oracle dashboard needs Textual, which ships as the [oracle] extra:\n"
            "    pip install 'invariant[oracle]'\n"
            "  Installed as a uv tool, add it to that environment instead:\n"
            "    uv tool install --with textual <how invariant was installed>"
        ) from exc
    from ..oracle.dashboard import load

    index = _project_index()
    cache = _oracle_cache()
    gates = _oracle_gates()
    app = tui.OracleApp(
        lambda: load(index.home, time.time(), lambda: _oracle_scan_document(index, cache, gates)),
        _oracle_actions(),
        starter=_oracle_starter(index),
    )
    app.run()
    return EXIT_OK


def _real_oracle_notifier():
    from ..hosts.claude_code_launch import applescript_string
    from ..oracle import push
    from ..oracle.devices import DeviceStore
    from ..oracle.home import oracle_home
    from ..oracle.notify import MAC, PUSH, FanOutNotifier, OsascriptNotifier
    from . import alerts_wiring

    channels = [(MAC, OsascriptNotifier(quote=applescript_string))]
    if push.unavailable() is None:
        home = oracle_home()
        channels.append((PUSH, push.PushNotifier(alerts_wiring.book(home), DeviceStore(home),
                                                 _oracle_push_post())))
    return FanOutNotifier(channels)


def _oracle_notifier():
    """The notifier ``oracle watch`` and ``notify-test`` post through.

    A seam, like ``_oracle_cache``: the suite replaces it with a recorder, so
    no test posts a real notification. The oracle defines the notifier and
    imports nothing from ``hosts/``; the AppleScript quoting it needs is the
    host launcher's, handed in here (ADR-007 D13). It fans out to the Mac
    banner and, where ``cryptography`` is installed, web push to every device
    that turned it on (ADR-027 increment 4, ruling 17).
    """
    return _real_oracle_notifier()


def _real_oracle_push_post():
    from ..oracle.push import urllib_post

    return urllib_post


def _oracle_push_post():
    """How web push reaches a push service: ``(url, body, headers, timeout) -> status``.

    A seam: the suite replaces it with one that refuses, so no test reaches
    the network; a test of the channel hands ``PushNotifier`` a recorder.
    """
    return _real_oracle_push_post()


def _plural(count: int, noun: str) -> str:
    return f"{count} {noun}" + ("" if count == 1 else "s")


def _oracle_tick_lines(result) -> list[str]:
    lines = [
        f"  ALERT  {a['project']}  {a['subject']}  {a['kind']}: {a['detail']}"
        + ("" if a["notified"] else "  (not notified)")
        for a in result.alerts
    ]
    lines += [_chain_line(a) for a in result.chain]
    lines += [f"  REAP  {a['project']}  {a['action']}: {a['detail']}" for a in result.reaped]
    lines += [f"  ASK  {a['project']}  {a['detail']}" for a in result.questions]
    lines.append(
        f"tick: {_plural(result.rows, 'row')}, {_plural(len(result.alerts), 'new alert')}, "
        f"{result.elapsed:.2f}s; snapshot {result.snapshot_path}"
    )
    return lines


def cmd_oracle_watch(args) -> int:
    """Tick: scan, write the snapshot, alert once per rising edge.

    ``--once`` runs one tick and lets a failure surface as this command's
    error. Without it the loop runs until interrupted, a failed tick is logged
    to stderr and the next one runs, and a tick prints only when it has news
    (with ``--json``, one line per tick).
    """
    from ..oracle.signals import Thresholds
    from ..oracle.watcher import Watcher
    from . import space_wiring

    # Before anything is begun here: it takes the number of a look that goes on out of the environment.
    look = space_wiring.FolderLook()
    if not args.interval > 0:
        raise UsageError(f"--interval must be positive, not {args.interval:g}")
    if not args.stuck_minutes > 0:
        raise UsageError(f"--stuck-minutes must be positive, not {args.stuck_minutes:g}")
    from ..oracle.notify import FanOutNotifier

    gates = _oracle_gates()
    index = _project_index()
    notifier = None if args.no_notify else _oracle_notifier()
    if isinstance(notifier, FanOutNotifier):
        # A channel that failed while another delivered is not owed: it is
        # said here, in the watch's own output (ruling 17, IDEA_013).
        notifier.log = lambda message: print(f"oracle watch: {message}", file=sys.stderr,
                                             flush=True)
    # A tick that ends the command begins no look at the folders, which nobody would follow.
    space = space_wiring.step(None if args.once else look)
    watcher = Watcher(
        index,
        notifier,
        interval=args.interval,
        cache=_oracle_cache(),
        thresholds=Thresholds(stuck_minutes=args.stuck_minutes),
        gates=gates,
        # One tick that exits is a one-shot like `oracle list`: it waits for
        # the gates. The loop never does; what finishes late is the next
        # tick's.
        gate_wait=gates.timeout if args.once else 0.0,
        chain=None if args.no_chain else _oracle_chain_step(index, notifier, space.standing),
        reaper=_oracle_reaper(index),
        questions=_oracle_question_step(index, notifier),
        addresses=_app_addresses(),
        space=space,
    )
    if args.once:
        result = watcher.tick()
        return emit(args, result.to_dict(), "\n".join(_oracle_tick_lines(result)))

    def report(result) -> None:
        if getattr(args, "json", False):
            print(json.dumps(result.to_dict(), sort_keys=True, default=str), flush=True)
        elif result.alerts or result.chain or result.reaped or result.questions:
            print("\n".join(_oracle_tick_lines(result)), flush=True)

    try:
        watcher.run(on_tick=report)
    except KeyboardInterrupt:
        return EXIT_OK
    if watcher.restarting:
        look.hand_on()
        return _oracle_restart()()
    return EXIT_OK


def _real_oracle_restart():
    from ..oracle.build import reexec

    return reexec


def _oracle_restart():
    """How ``oracle watch`` and ``oracle web --wait`` run themselves again.

    ``() -> exit status``: the real one replaces this process with the same
    command from the installed code, and returns only when it could not, with
    the status that has launchd's ``KeepAlive`` start the agent again
    (BUG_089). A seam: the suite replaces it with a recorder, so no test
    replaces the test runner.
    """
    return _real_oracle_restart()


def _real_oracle_installer():
    from ..oracle.launchd import LaunchdInstaller, agents_dir

    return LaunchdInstaller(agents_dir(), os.getuid())


def _oracle_installer():
    """The LaunchAgent installer ``oracle install``, ``uninstall``, ``status`` and
    ``doctor`` reach launchd through.

    A seam, like ``_oracle_notifier``: the suite replaces it with an installer
    over a temporary directory and a recording launchctl, so no test loads or
    writes a real agent.
    """
    return _real_oracle_installer()


def _real_oracle_web_installer():
    from ..oracle.launchd import WEB_LABEL, LaunchdInstaller, agents_dir

    return LaunchdInstaller(agents_dir(), os.getuid(), label=WEB_LABEL)


def _oracle_web_installer():
    """The installer for the web page's LaunchAgent, ``dev.invariant.oracle.web``.

    A seam, like ``_oracle_installer``: the suite replaces it with one over
    the same temporary directory and recording launchctl.
    """
    return _real_oracle_web_installer()


def _argv_line(argv: list[str]) -> str:
    return " ".join(argv)


def cmd_oracle_install(args) -> int:
    """Install the LaunchAgent that keeps ``oracle watch`` running.

    ``--web`` installs the web page's agent instead (ADR-008 D15).
    ``--dry-run`` prints the plist and the launchctl calls and changes nothing.
    """
    from ..oracle.home import HOME_ENV, oracle_home
    from ..oracle.launchd import REMEDIES, plist_for, search_path

    if args.web:
        return _install_web(args)
    if args.port is not None:
        raise UsageError("--port is the web page's; use it with --web")
    interval = 5.0 if args.interval is None else args.interval
    if not interval > 0:
        raise UsageError(f"--interval must be positive, not {interval:g}")
    found = search_path()
    plist = plist_for(
        os.path.abspath(sys.executable),
        oracle_home(),
        interval,
        path=found.path,
        pin_home=bool(os.environ.get(HOME_ENV)),
    )
    result = _oracle_installer().install(plist, dry_run=args.dry_run)
    steps = "\n".join(f"  {_argv_line(step)}" for step in result.steps)
    notes = _agent_path_notes(found, REMEDIES[plist["Label"]])
    if args.dry_run:
        text = (
            f"would write {result.plist_path}:\n{result.xml.decode()}\n"
            f"would run:\n{steps}"
        )
    else:
        verb = "replaced" if result.was_loaded else "installed"
        text = (
            f"{verb} the oracle agent: {result.plist_path}\n{steps}\n"
            f"  watcher log: {plist['StandardOutPath']}"
        )
    return emit(args, {**result.to_dict(), "programs": found.to_dict()},
                "\n".join([text, *notes]))


def _agent_path_notes(found, remedy: str) -> list[str]:
    """What ``install`` says about the agent's PATH: programs found only in a
    well-known directory, and programs found nowhere (BUG_155)."""
    from ..oracle.launchd import missing_text

    lines = [f"  note: {program} is not on this PATH; the agent finds it in "
             f"{os.path.dirname(where)}"
             for program, where in found.fallback.items()]
    if found.missing:
        lines.append(f"  warning: the agent cannot run what needs it: "
                     f"{missing_text(found.missing, remedy)}")
    return lines


def _install_web(args) -> int:
    """``oracle install --web``: the agent that keeps ``oracle web --wait`` running."""
    from ..oracle.home import HOME_ENV, oracle_home
    from ..oracle.launchd import (
        REMEDIES,
        WEB_LABEL,
        WEB_PROGRAMS,
        search_path,
        web_plist_for,
    )
    from ..oracle.web import DEFAULT_PORT

    if args.interval is not None:
        raise UsageError("--interval is the watcher's; the web page has none")
    port = _web_port(DEFAULT_PORT if args.port is None else args.port)
    python = os.path.abspath(sys.executable)
    # The interpreter's own directory holds the console script an action runs.
    found = search_path(programs=WEB_PROGRAMS, extra=(os.path.dirname(python),))
    plist = web_plist_for(
        python,
        oracle_home(),
        port,
        path=found.path,
        pin_home=bool(os.environ.get(HOME_ENV)),
    )
    result = _oracle_web_installer().install(plist, dry_run=args.dry_run)
    steps = "\n".join(f"  {_argv_line(step)}" for step in result.steps)
    notes = _agent_path_notes(found, REMEDIES[WEB_LABEL])
    body = {**result.to_dict(), "programs": found.to_dict()}
    if args.dry_run:
        dry = f"would write {result.plist_path}:\n{result.xml.decode()}\nwould run:\n{steps}"
        return emit(args, body, "\n".join([dry, *notes]))
    verb = "replaced" if result.was_loaded else "installed"
    lines = [
        f"{verb} the oracle web page agent: {result.plist_path}",
        steps,
        (f"  it serves on this Mac's Tailscale address, port {port}, and waits for "
         f"Tailscale when it is not up"),
        f"  web log: {plist['StandardOutPath']}",
        "  pair a device: invariant oracle web pair --name phone",
        *notes,
    ]
    if not _oracle_installer().plist_path.exists():
        lines.append("  note: the watcher agent is not installed, so the page scans on each "
                     "refresh and nothing notifies; 'invariant oracle install' adds it")
    return emit(args, body, "\n".join(lines))


def _uninstall_text(name: str, result, dry_run: bool) -> str:
    steps = "\n".join(f"  {_argv_line(step)}" for step in result.steps)
    present = result.plist_path.exists()
    if not result.steps and not present and not result.removed:
        return f"the {name} is not installed; nothing to do ({result.plist_path})"
    if dry_run:
        return "would run:\n" + (steps or "  nothing (not loaded)") + (
            f"\nwould remove {result.plist_path}" if present else ""
        )
    return "\n".join(
        filter(None, [steps, f"  removed {result.plist_path}" if result.removed else ""])
    )


def _uninstall_web(dry_run: bool):
    """Boot the web agent out, remove its plist and the serving loop's report."""
    from ..oracle.home import oracle_home
    from ..oracle.index import HomeStore
    from ..oracle.webservice import WEB_STATE_FILE

    result = _oracle_web_installer().uninstall(dry_run=dry_run)
    if not dry_run:
        # launchd's SIGTERM ends the loop before it can take its report down.
        HomeStore(oracle_home()).delete(WEB_STATE_FILE)
    return result


def cmd_oracle_uninstall(args) -> int:
    """Boot the LaunchAgents out and remove their plists; ``--web`` the page's only."""
    web = _uninstall_web(args.dry_run)
    web_text = _uninstall_text("oracle web page agent", web, args.dry_run)
    if args.web:
        return emit(args, web.to_dict(), web_text)
    result = _oracle_installer().uninstall(dry_run=args.dry_run)
    text = _uninstall_text("oracle agent", result, args.dry_run)
    return emit(args, {**result.to_dict(), "web": web.to_dict()}, f"{text}\n{web_text}")


def cmd_oracle_status(args) -> int:
    """Whether the agent is installed and loaded, and how old the snapshot is."""
    from ..oracle.build import stamp
    from ..oracle.home import oracle_home
    from ..oracle.watcher import STALE_INTERVALS, snapshot_status

    agent = _oracle_installer().status()
    snapshot = snapshot_status(oracle_home(), time.time())
    if not agent.installed:
        agent_line = f"not installed ({agent.plist_path})"
    else:
        agent_line = (
            f"installed, {'loaded' if agent.loaded else 'NOT loaded'} ({agent.plist_path})"
        )
    agent_lines, dependencies = _agent_lines(agent, "interpreter", "programs")
    lines = [f"  agent        {agent_line}", *agent_lines]
    if not snapshot["exists"]:
        lines.append(f"  snapshot     no snapshot yet ({snapshot['path']})")
    else:
        freshness = (
            f"STALE: older than {STALE_INTERVALS} intervals" if snapshot["stale"] else "fresh"
        )
        lines.append(
            f"  snapshot     {freshness}; written {snapshot['age']:.0f}s ago, "
            f"interval {snapshot['interval']:g}s ({snapshot['path']})"
        )
    installed = stamp()
    watcher_build = _watcher_build(snapshot, installed)
    if watcher_build["text"] is not None:
        lines.append(f"  build        {watcher_build['text']}")
    web, web_lines = _oracle_web_status(installed)
    build = {"installed": installed.to_dict(), "watcher": watcher_build, "web": web.pop("build")}
    return emit(args, {"agent": {**agent.to_dict(), "dependencies": dependencies},
                       "snapshot": snapshot, "web": web, "build": build},
                "\n".join(lines + web_lines))


def _watcher_build(snapshot: dict, installed) -> dict:
    """Whether the watcher behind a fresh snapshot runs the installed invariant.

    ``older`` is ``None`` when no watcher is behind the snapshot: a stale one
    says nothing about a running process. A fresh snapshot with no stamp was
    written by a build older than stamps, so it is older (BUG_089).
    """
    from ..oracle.build import behind, build_text

    if not snapshot["exists"] or snapshot["stale"]:
        return {"older": None, "text": None}
    reported = snapshot["build"] if snapshot["build"] is not None else {}
    skew = snapshot["skew"]
    if behind(reported, installed) or not isinstance(skew, dict):
        return {"older": bool(behind(reported, installed)),
                "text": build_text(reported, installed, "the watcher")}
    return {"older": True, "text": (f"OLDER than the installed invariant: {skew.get('detail')}; "
                                    f"'invariant oracle install' restarts it")}


def _web_build(page: dict, installed) -> dict:
    """Whether the process serving the page runs the installed invariant."""
    from ..oracle.build import behind, build_text

    if not page["running"]:
        return {"older": None, "text": None}
    reported = page["build"] if page["build"] is not None else {}
    return {"older": bool(behind(reported, installed)),
            "text": build_text(reported, installed, "the page")}


def _agent_lines(agent, label: str, programs: str) -> tuple[list[str], dict | None]:
    """The interpreter line, and a programs line when the agent's PATH misses one.

    An interpreter that exists is judged against what the installed invariant
    declares (ADR-007 D20); the check comes back beside the lines for
    ``--json``, ``None`` when there was no interpreter to probe.
    """
    from ..oracle.launchd import REMEDIES, missing_text

    lines, dependencies = [], None
    if agent.error:
        lines.append(f"  {label:<12} {agent.error}")
    elif agent.interpreter is not None and not agent.interpreter_exists:
        lines.append(f"  {label:<12} MISSING  {agent.interpreter}")
    elif agent.interpreter is not None:
        ok, tail, dependencies = _interpreter_dependencies(agent.interpreter,
                                                           REMEDIES[agent.label])
        lines.append(f"  {label:<12} {'ok' if ok else 'INCOMPLETE'}  {agent.interpreter}{tail}")
    if agent.missing_programs:
        lines.append(f"  {programs:<12} MISSING  "
                     f"{missing_text(agent.missing_programs, REMEDIES[agent.label])}")
    return lines, dependencies


#: Seconds another interpreter has to answer the dependency probe.
PROBE_SECONDS = 30.0


def _python_probe(python: str) -> dict:
    """What ``python``'s environment holds, as ``core/pydeps`` reads it (ADR-007 D20).

    The seam the dependency rows and lines reach it through. The interpreter
    running this process answers in process; another runs the probe isolated.
    Raises ``ProbeError`` when it does not run or does not answer in shape.
    """
    from ..core import pydeps

    if python == sys.executable:
        return pydeps.probe_here()
    try:
        done = subprocess.run(pydeps.probe_argv(python), capture_output=True, text=True,
                              timeout=PROBE_SECONDS, check=False)
    except (OSError, subprocess.SubprocessError) as exc:
        raise pydeps.ProbeError(f"{python} did not run: {exc}") from exc
    if done.returncode != 0:
        last = (done.stderr or "").strip().splitlines()
        raise pydeps.ProbeError(f"{python} exited {done.returncode}"
                                + (f": {last[-1]}" if last else ""))
    return pydeps.read_probe(done.stdout)


def _interpreter_dependencies(python: str, remedy: str) -> tuple[bool, str, dict]:
    """An agent's interpreter judged against invariant's requirements: whether it
    holds them, the text that follows its path, and the check for ``--json``.

    A probe that cannot run passes, saying so: the existence check already
    passed, and an unread environment is no evidence of a broken one.
    """
    from ..core import pydeps

    try:
        result = pydeps.check(_python_probe(python))
    except pydeps.ProbeError as exc:
        return True, f" (dependencies not checked: {exc})", {"ok": None, "error": str(exc)}
    if result.ok:
        return True, "", result.to_dict()
    return (False, f": {result.problem_text()}, then '{remedy}' to restart the agent",
            result.to_dict())


def _with_dependencies(check: tuple[bool, str], remedy: str) -> tuple[bool, str]:
    """``doctor``'s interpreter row with the environment judged: a row that
    passed (its detail is the interpreter) fails when a dependency is missing."""
    ok, detail = check
    if not ok:
        return check
    holds, tail, _ = _interpreter_dependencies(detail, remedy)
    return holds, detail + tail


def _python_dependencies_row() -> tuple[str, bool, str]:
    """``doctor``'s ``python dependencies`` row: the interpreter running it,
    judged against what the installed invariant declares (ADR-007 D20)."""
    from ..core import pydeps

    label, python = "python dependencies", sys.executable
    try:
        result = pydeps.check(_python_probe(python))
    except pydeps.ProbeError as exc:
        return label, True, f"{python}: not checked: {exc}"
    if result.ok:
        return label, True, f"{python}: {result.summary()}"
    return label, False, f"{python}: {result.problem_text()}"


def _oracle_web_status(installed) -> tuple[dict, list[str]]:
    """``oracle status``'s web half: the agent, the page, the devices, the last action.

    The body's ``build`` is the page's build line; the caller moves it out.
    """
    from ..oracle.home import oracle_home
    from ..oracle.webservice import cert_text, last_action_text, page_text, web_status

    agent = _oracle_web_installer().status()
    page = web_status(oracle_home())
    web_build = _web_build(page, installed)
    body = {"agent": {**agent.to_dict(), "dependencies": None}, "page": page,
            "build": web_build}
    if not agent.installed and not page["exists"]:
        return body, [(f"  web agent    not installed ({agent.plist_path}); "
                       f"'invariant oracle install --web' serves the page on the tailnet")]
    loaded = "loaded" if agent.loaded else "NOT loaded"
    state = f"installed, {loaded}" if agent.installed else "not installed"
    port = f", port {agent.port}" if agent.port is not None else ""
    lines = [f"  web agent    {state}{port} ({agent.plist_path})"]
    agent_lines, body["agent"]["dependencies"] = _agent_lines(agent, "web python",
                                                               "web programs")
    lines += agent_lines
    devices = (
        _plural(page["devices"], "paired device") if page["devices"] is not None
        else f"cannot read: {page['devices_error']}"
    )
    lines.append(f"  web page     {page_text(page)}")
    if web_build["text"] is not None:
        lines.append(f"  web build    {web_build['text']}")
    if page["certificate"] is not None:
        lines.append(f"  certificate  {cert_text(page, time.time())}")
    lines += [
        f"  devices      {devices}",
        f"  last action  {last_action_text(page['last_action'])}",
    ]
    return body, lines


def _outcome_line(outcome) -> str:
    """One channel's result for ``notify-test``: ``Mac banner: sent``, ``push to iPhone: …``."""
    where = "Mac banner" if outcome.channel == "mac" else (
        f"{outcome.channel} to {outcome.target}" if outcome.target else outcome.channel)
    detail = outcome.detail if outcome.ok is not False else f"FAILED: {outcome.detail}"
    return f"  {where}: {detail}"


def cmd_oracle_notify_test(args) -> int:
    """Post one notification through the same seam the watcher uses.

    Every channel behind it is tried and reported: the Mac banner and each
    device with web push on (ADR-027 increment 4). Any channel that failed
    exits 1, naming it, even when another delivered.
    """
    from ..oracle import push
    from ..oracle.notify import Notification, NotifyError

    notifier = _oracle_notifier()
    try:
        notifier.notify(
            Notification(
                title="invariant oracle",
                message="notify-test: oracle alerts will reach you here",
            )
        )
    except NotifyError as exc:
        raise NotifyError(
            f"the test notification was not delivered: {exc}\n"
            f"  On macOS, check that notifications are allowed for the app "
            f"osascript posts as (System Settings > Notifications)."
        ) from exc
    outcomes = list(getattr(notifier, "last", None) or [])
    lines = ["sent one notification", *(_outcome_line(o) for o in outcomes)]
    why = push.unavailable()
    if outcomes and why is not None:
        lines.append(f"  push: not available: {why}")
    body: dict = {"sent": True}
    if outcomes:
        body["channels"] = [{"channel": o.channel, "target": o.target, "ok": o.ok,
                             "detail": o.detail} for o in outcomes]
    code = emit(args, body, "\n".join(lines))
    failed = [o for o in outcomes if o.ok is False]
    if failed:
        print("invariant: not every channel delivered: " + "; ".join(
            _outcome_line(o).strip() for o in failed), file=sys.stderr)
        return 1
    return code


def _real_oracle_web_addresses():
    from ..oracle import web

    return lambda: web.discover_addresses(web.run_program)


def _oracle_web_addresses():
    """How ``oracle web`` finds this Mac's Tailscale addresses.

    A seam, like ``_oracle_installer``: the suite replaces it with one that
    finds no tailnet until a test names one, so no test asks the real
    ``tailscale`` or binds a real tailnet address (ADR-008).
    """
    return _real_oracle_web_addresses()


def _real_oracle_web_server():
    from ..oracle.web import WebServer

    return WebServer


def _oracle_web_server():
    """What ``oracle web`` listens through: ``WebServer``'s constructor.

    ``(app, addresses, port, *, served=None)`` to a server. A seam: the suite
    replaces it with ``RecordingWeb``, which binds nothing and takes the same
    signature, so a call the real constructor would misread fails there too.
    """
    return _real_oracle_web_server()


def _real_oracle_web_certificates():
    import functools

    from ..oracle import tls, web

    run = functools.partial(web.run_program, timeout=tls.CERT_TIMEOUT)
    return lambda: tls.issue(run)


def _oracle_web_certificates():
    """How ``oracle web`` gets its HTTPS certificate: ``() -> Issued``.

    A seam, beside ``_oracle_web_addresses``: the real one asks Tailscale's
    CLI, through stdout. The suite replaces it with a recorder that hands back
    a test certificate or refuses, so no test asks Tailscale (IDEA_026).
    """
    return _real_oracle_web_certificates()


def _real_oracle_web_wait():
    def wait(seconds: float) -> bool:
        time.sleep(seconds)
        return False

    return wait


def _oracle_web_wait():
    """How ``oracle web --wait`` pauses between looks at the tailnet.

    ``(seconds) -> stop``. A seam: the suite's recorder runs a test's script
    and then stops the loop, so no test sleeps.
    """
    return _real_oracle_web_wait()


def _real_oracle_talk():
    from ..hosts.claude_code_launch import TerminalReader, TerminalTyper
    from ..hosts.claude_code_talk import ClaudeCodeTalk, as_typed
    from ..hosts.tmux import TmuxReader, TmuxTyper

    return ClaudeCodeTalk(typer=TmuxTyper(fallback=TerminalTyper()),
                          reader=TmuxReader(fallback=TerminalReader(), styled=as_typed))


def _oracle_talk():
    """How the page reads a live Claude window's text and types into it (ADR-029 D4).

    The oracle names the seam, ``SessionTalk``, and imports nothing from
    ``hosts/``; this is where the two meet, as ``_oracle_cache`` joins the
    probe (ADR-007 D11). Since increment 3 it also looks at a window's tab
    and types a message into it, so the suite replaces it for every test with
    ``oracle/talk``'s ``RecordingTalk``, which types nothing; the
    ``osascript`` guard is the backstop.
    """
    return _real_oracle_talk()


def _oracle_talker(index, talk, scan, notifier, audit=None):
    """The page's talk path (ADR-029 increment 3): ``talk`` the host's seam,
    ``scan`` the fresh read, the audit log and the typist's lock in the
    oracle home, the not-confirmed alert through ``notifier``, whether a
    device is still paired from its store, and since increment 6 the
    phone-rule list an always's rule is added to."""
    from ..oracle.devices import DeviceStore
    from ..oracle.notify import Notification
    from ..oracle.phonerules import PhoneRules
    from ..oracle.talk import UNCONFIRMED, Talker, typist
    from ..oracle.webactions import AuditLog

    devices = DeviceStore(index.home)

    def alert(project: str, title: str, row: str) -> None:
        notifier.notify(Notification(title=f"invariant: {project}" if project else "invariant",
                                     subtitle=title, message=UNCONFIRMED,
                                     opens=_app_addresses().conversation(row)))

    def paired(device: str) -> bool:
        return any(d.id == device for d in devices.devices())

    return Talker(talk, scan, (audit or AuditLog(index.home)).record,
                  typist=lambda tty: typist(index.home, tty), alert=alert, paired=paired,
                  rules_book=PhoneRules(index.home).add)


def _web_port(port: int) -> int:
    if not 1 <= port <= 65535:
        raise UsageError(f"--port must be between 1 and 65535, not {port}")
    return port


def _oracle_remote(index, scan_of, reviews, audit=None):
    """The page's confirm-first actions: the row steps, the start, the chain's
    actions and, through the same ``Reviews`` port the page reads, the
    overturn (ADR-040 increment 4), whose note is looked through for private text
    before it is confirmed (ADR-045 I26B). ``scan_of`` scans the project an action's key
    is of (DEC_ADR_050_I5)."""
    from ..oracle.webactions import AuditLog, RemoteActions
    from .note_wiring import private

    return RemoteActions(_oracle_actions(), scan_of, audit or AuditLog(index.home),
                         starter=_oracle_starter(index), chains=_oracle_chain_reader(index),
                         reviews=reviews, private=private)


@dataclass
class _OracleDoor:
    """How the page is served now, which changes with the network while its features stay."""

    #: Whether it has a secure connection, which a browser asks for before it takes alerts.
    secure: bool = False


@dataclass(frozen=True)
class _OracleParts:
    """What the features of the new app are made of, once for the process: the
    web agent makes its pages again when the network moves, and a question's
    turn, a recording and a build outlive that."""

    index: Any
    #: Scans the machine anew, as whatever decides something needs it.
    scan: Callable[[], dict]
    #: The machine's reads, made ahead (``oracle/ahead``).
    reader: Any
    #: The talk seam for a read of many windows, which waits for none of them long.
    glances: Any
    reviews: Any
    talk: Any
    sender: Any
    signing: Any
    devices: Any
    remote: Any
    #: The page's audit, which tells ``reader`` that something was done.
    audit: Any
    #: Reads a ruleset, again only where it would be another (``oracle/keptrules``).
    load_rules: Callable[..., Any]
    door: _OracleDoor = field(default_factory=_OracleDoor)
    #: Every contribution, filled once all are made: the first screen asks each.
    features: list = field(default_factory=list)


def _questions_feature(parts: _OracleParts):
    from ..core.questionstore import question_store
    from ..oracle import questions
    from ..oracle.speech import Listener

    store = question_store()
    steps = _question_steps(
        parts.index, store=store,
        paired=lambda device: any(d.id == device for d in parts.devices.devices()))
    return questions.contribution(questions.QuestionPage(
        steps, file=store.file, reads=parts.reader.read, listener=Listener(_oracle_transcriber())))


def _lines_feature(parts: _OracleParts):
    from ..oracle import lineroutes
    from . import adding_wiring

    return lineroutes.contribution(
        parts.reader.read, lambda: parts.features,
        lineroutes.Lent(**adding_wiring.lent(
            parts.index.home, signing=parts.signing,
            audit=_oracle_audit(parts.index.home, parts.audit.record), clock=time.time,
            fresh=parts.reader.drop, queue_of=_queue_at,
            root_of=lambda key: _root_or_none(parts.index, key))),
        once=parts.reader.screen)


def _documents_feature(parts: _OracleParts):
    from ..oracle.documents.feature import Course, Lent, Library
    from . import note_wiring

    def course(root: Path) -> Course | None:
        said = note_wiring.course(root)
        return None if said is None else Course(**said)

    return Library(
        parts.index.home, _oracle_builds(parts.index, parts.reader),
        lambda: _library_projects(parts.index), _library_tasks(parts.reader),
        sorter=note_wiring.LineSorter(lambda key: _library_root(parts.index, key), _queue_at),
        lent=Lent(reads=parts.reader.read, document=parts.scan, talk=parts.talk,
                  talker=parts.sender, course=course, private=note_wiring.private),
    ).contribution()


def _queue_at(root: Path):
    return _queue_of(Manifest.locate(root))


def _root_or_none(index, key: str) -> Path | None:
    """The folder of the registered project with this key, or ``None``."""
    entry = index.get(key)
    return None if entry is None else Path(entry.root)


def _library_root(index, key: str) -> Path:
    """The folder of the registered project with this key; refused where there is none."""
    entry = index.get(key)
    if entry is None:
        raise UsageError(f"no registered project has the key {key}")
    return Path(entry.root)


def _documents_notes():
    """The user's notes, for ``invariant oracle notes``: the Library's own, by its line."""
    from ..oracle.documents.feature import Notebook

    return Notebook(_project_index().home)


def _documents_checks() -> list[tuple[str, bool, str]]:
    """``doctor``'s row about the Library: whether this Python's SQLite can search."""
    from ..oracle.documents.feature import possible

    return [("oracle library search", True,
             "the documents can be searched" if possible() else
             "off: this Python's SQLite was built without its text search (FTS5), so the "
             "documents can be read and not searched")]


def _sessions_feature(parts: _OracleParts):
    """One task's screen, its conversation, and a new one (ADR-045 I14, I15, I26D)."""
    from ..oracle import tasks
    from . import talk_wiring
    from .task_wiring import task_page

    return task_page(
        tasks, document=parts.scan, last=parts.reader.document, reads=parts.reader.read,
        talk=parts.talk, glance=parts.glances, sender=parts.sender, remote=parts.remote,
        features=lambda: parts.features, once=functools.partial(parts.reader.screen, while_open=True),
        opening=tasks.OpeningLent(**talk_wiring.lent(
            parts.index.home, signing=parts.signing,
            audit=_oracle_audit(parts.index.home, parts.audit.record), clock=time.time,
            fresh=parts.reader.drop, starter=_oracle_starter(parts.index), talk=parts.talk,
            can_start=_can_start,
            scanned=parts.reader.document,
            root_of=lambda key: _root_or_none(parts.index, key))))


def _tasks_under_way(reader) -> Callable[[str], int | None]:
    """How many tasks are under way in a project, for the warning of a change of its
    rules (ADR-045 ruling 44): those that have not landed, but for one its agent has left
    for good. ``None`` where nobody can tell."""
    def counted(key: str) -> int | None:
        project = reader.read().project(key)
        if project is None or project.unread is not None:
            return None
        return sum(not (one.landed or one.left) for one in project.sessions)

    return counted


def _settings_feature(parts: _OracleParts):
    from ..core.rules import load_ruleset
    from ..oracle import settings
    from ..oracle.phonerules import PhoneRuleDesk, PhoneRules
    from .alerts_wiring import DeviceAlerts
    from .device_wiring import PairedDevices
    from .model_choices import EntryChoices
    from .rule_wiring import HouseRules
    from .setting_wiring import settings_page

    def door(row: str, _device: str, project) -> str | None:
        """What stands beside a row that is no setting: a count, or nothing."""
        if row == "devices":
            return str(len(parts.devices.devices()))
        if row != "rules":
            return None
        try:
            ruleset, _failed = load_ruleset(_rules_apart(Context(project.root)), parts.load_rules)
        except (InvariantError, OSError):
            return None
        return "0" if ruleset is None else str(len(ruleset.rules))

    return settings_page(
        settings, registered=parts.index.list, committer=CheckoutCommitter, signing=parts.signing,
        audit=_oracle_audit(parts.index.home, parts.audit.record), clock=time.time,
        door=door, entry_of=lambda key: parts.reader.read().entry_of(key),
        entries=EntryChoices(_queue_at),
        alerts=DeviceAlerts(parts.index.home, _oracle_push_post()),
        rules=HouseRules(
            parts.index.home, rules=lambda root: _rules_apart(Context(root)),
            admit=lambda root: _nobody_holds(Context(root)), today=_today, load=parts.load_rules),
        phones=PairedDevices(parts.devices, PhoneRuleDesk(
            PhoneRules(parts.index.home),
            lambda path, rule: parts.talk.remove_rule(path, rule),
            parts.audit.record)),
        under_way=_tasks_under_way(parts.reader)).contribution()


def _signoffs_feature(parts: _OracleParts):
    """What an agent asks the user to sign, and who can sign (ADR-045 I13)."""
    from ..oracle import signoffs
    from .signoff_wiring import signoff_page

    return signoff_page(
        signoffs, signing=parts.signing, devices=parts.devices,
        audit=_oracle_audit(parts.index.home, parts.audit.record), clock=time.time,
        reads=parts.reader.read, registered=parts.index.list).contribution()


def _host_feature(parts: _OracleParts):
    """What is wrong with the Mac or a project, and with no task (ADR-045 I14, I27)."""
    from ..oracle.hostcards import HostCards
    from ..oracle.watcher import snapshot_status
    from .alerts_wiring import unheard

    def watched() -> bool:
        status = snapshot_status(parts.index.home, time.time())
        return bool(status["exists"]) and not status["stale"]

    return HostCards(parts.reader.document, watched=watched,
                     unheard=lambda: unheard(parts.index.home, parts.door.secure)).contribution()


def _reviews_feature(parts: _OracleParts):
    """What the agents found on work that has landed (ADR-045 I26B)."""
    from ..oracle import inspections
    from . import review_wiring

    return inspections.contribution(parts.reader.read, inspections.Lent(
        **review_wiring.lent(parts.reviews, parts.reader.document)))


@dataclass(frozen=True)
class _OracleFeature:
    """A feature as it is registered: what makes its half here, ``doctor``'s rows about
    it, where it has any, which of its screens a notice may open, and the notes
    ``invariant oracle notes`` works on, where it keeps them."""

    made: Callable[[_OracleParts], Any]
    checks: Callable[[], list[tuple[str, bool, str]]] | None = None
    opened: tuple[str, ...] = ()
    notes: Callable[[], Any] | None = None


#: Each feature of the new app under its id (ADR-045 I5), and all that leads to
#: its modules: without its line nothing here asks for them (DEC_ADR_045_I4B).
#: The order is that of a task's one card, where two features speak of it.
_ORACLE_FEATURES = {
    "oracle-questions": _OracleFeature(_questions_feature),
    "oracle-queues": _OracleFeature(_lines_feature, opened=("project",)),
    "oracle-sessions": _OracleFeature(_sessions_feature, opened=("task", "conversation")),
    "host": _OracleFeature(_host_feature),
    "oracle-reviews": _OracleFeature(_reviews_feature),
    "oracle-documents": _OracleFeature(_documents_feature, checks=_documents_checks,
                                       notes=_documents_notes),
    "oracle-settings": _OracleFeature(_settings_feature),
    # After the settings: each says which requests its own page is looking at.
    "oracle-signing": _OracleFeature(_signoffs_feature, opened=("signoff",)),
}


def _feature_failed(name: str, what: str, exc: Exception) -> None:
    """Say it in the web agent's log. A part of the new app costs neither today's
    page nor another part anything."""
    print(f"invariant: {name} {what}: {type(exc).__name__}: {exc}", file=sys.stderr, flush=True)


def _oracle_features(parts: _OracleParts) -> list:
    """Every registered feature, made. One that cannot be is said and left out."""
    for name, feature in _ORACLE_FEATURES.items():
        try:
            parts.features.append(feature.made(parts))
        except Exception as exc:  # noqa: BLE001 - said, and the others are made
            _feature_failed(name, "is not served", exc)
    return parts.features


@contextlib.contextmanager
def _working(features):
    """What the features do in the background, begun when the page is served and
    ended after it. One that cannot begin or end is said, and the rest goes on."""
    begun = []
    for feature in features:
        if feature.background is None:
            continue
        try:
            feature.background.start()
            begun.append(feature)
        except Exception as exc:  # noqa: BLE001 - said, and the page is served
            _feature_failed(feature.id, "does nothing in the background", exc)
    try:
        yield
    finally:
        for feature in reversed(begun):
            try:
                feature.background.close()
            except Exception as exc:  # noqa: BLE001 - said, and the others are ended
                _feature_failed(feature.id, "did not end what it does in the background", exc)


def _library_projects(index) -> list:
    """Every registered project as the library shows it, in the order and with the
    colour of its line; one whose configuration is gone says so itself."""
    from ..oracle.documents.feature import Registered
    from ..oracle.reads import TINTS

    return [Registered(entry.key, entry.name, n % TINTS, Path(entry.root))
            for n, entry in enumerate(index.list())]


def _library_tasks(reader):
    """The tasks under way in a project, whose drafts may be read; ``None`` where
    the project cannot be read, so that no draft is thrown away for it."""
    from ..oracle.documents.feature import LiveTask

    def tasks(key: str) -> list | None:
        reads = reader.read()
        project = reads.project(key)
        if project is None or project.unread is not None:
            return None
        return [LiveTask(session.id, session.title, Path(facts.folder))
                for session in project.sessions
                if (facts := reads.about(session)) is not None and facts.folder]

    return tasks


def _real_oracle_builds(index, reader):
    from ..oracle.documents.feature import Builds, LowPriority

    return Builds(index.home, lambda: [p.project for p in _library_projects(index)],
                  LowPriority(), tasks=_library_tasks(reader))


def _oracle_builds(index, reader):
    """What builds every registered project's documents while the page is served
    (ADR-045 I20). A seam, like ``_oracle_cache``: the suite's never starts, so
    no test runs git or Sphinx on a thread of its own."""
    return _real_oracle_builds(index, reader)


def _oracle_ahead(index, scan, reviews, *, build: str, **more):
    """The app's reads, made ahead of who asks for them (ADR-050): from the watcher's last look
    where one of the same ``build`` will do, else from ``scan``."""
    from ..oracle.ahead import ReadAhead
    from ..oracle.lastlook import LastLook

    return ReadAhead(LastLook(index.home, scan, build=build),
                     _oracle_reader(index, reviews, **more).read)


def _oracle_reader(index, reviews, *, records=None, **more):
    """What a document of the machine says, as the new app's features are given it
    (ADR-045 I5); ``more`` is what is known of it beside the scan (``task_wiring.reads_more``),
    ``records`` the projects' records as the page's scan keeps them."""
    from ..oracle.reads import Reader
    from . import space_wiring
    from .model_choices import effort_words
    from .setting_facts import route_words
    from .setting_wiring import mac_settings

    def of_each(field: str) -> Callable[[Any], dict[str, Any]]:
        def read(document) -> dict[str, Any]:
            try:
                return {landing["id"]: landing[field]
                        for landing in reviews.read(document)["landings"]}
            except InvariantError:
                return {}                               # a stop then only lacks "See what changed"
        return read

    return Reader(_oracle_chain_reader(index, records).read, space=space_wiring.standing,
                  ended=_oracle_history(index).of,
                  landings=of_each("commit"), landed=of_each("at"),
                  loosened=lambda: [one.key for one in mac_settings().problems()],
                  effort_words=effort_words, route_words=route_words, **more)


def cmd_oracle_web(args) -> int:
    """Serve the dashboard on this Mac's Tailscale address, in the foreground.

    The page and its JSON, to paired devices only, and the TUI's confirm-first
    actions, each confirmed on the page and audited. Refuses to start with no
    Tailscale address unless ``--allow-loopback``. ``--wait``, the agent's
    mode, waits for one instead and follows the tailnet (ADR-008 D16).
    """
    import threading

    from ..oracle import actionroutes, appfiles, frontdoor, push
    from ..oracle.ahead import over
    from ..oracle.dashboard import load
    from ..oracle.devices import DeviceStore
    from ..oracle.glances import Glances
    from ..oracle.phonerules import PhoneRuleDesk, PhoneRules
    from ..oracle.reviews import OnceALook
    from ..oracle.talkdrift import NotingTalk, TalkDrift
    from ..oracle.tls import Certificates
    from ..oracle.web import LOOPBACK, WebApp, choose_bind
    from ..oracle.webactions import AuditLog
    from . import alerts_wiring
    from .question_desk import filed_questions
    from .task_wiring import reads_more

    port = _web_port(args.port)
    if args.wait and args.allow_loopback:
        raise UsageError("--wait waits for a Tailscale address; --allow-loopback is for a "
                         "test in the foreground, without it")
    addresses = (
        [] if args.wait
        else choose_bind(_oracle_web_addresses()(), allow_loopback=args.allow_loopback)
    )
    index = _project_index()
    cache = _oracle_cache()
    gates = _oracle_gates()
    devices = DeviceStore(index.home)
    # The page's reads and an action's fresh read share one scan cache.
    reading = threading.Lock()

    def scan() -> dict:
        with reading:
            return _oracle_scan_document(index, cache, gates)

    def scan_of(key: str) -> dict:
        with reading:
            return _oracle_scan_document(index, cache, gates, key)

    load_rules = _kept_rules().load
    reviews = OnceALook(_oracle_review_reader(index, load_rules))
    # Whatever is done from either page writes a line when it happens, and what was read goes with it.
    audit = AuditLog(index.home, told=lambda: reader.drop())
    remote = _oracle_remote(index, scan_of, reviews, audit)
    certificates = Certificates(index.home, _oracle_web_certificates())
    # What the page's reads could not read, noted for doctor (ADR-029 D57).
    drift = TalkDrift()
    talk = NotingTalk(_oracle_talk(), drift.note)
    sender = _oracle_talker(index, talk, scan, _oracle_notifier(), audit)
    # The host's removal, looked up when a rule is removed, not before.
    rules = PhoneRuleDesk(PhoneRules(index.home),
                          lambda settings, rule: talk.remove_rule(settings, rule), audit.record)
    # Web push (ADR-027 increment 4): the book where cryptography is installed,
    # else the reason the page gives for offering none.
    book = alerts_wiring.book(index.home) if push.unavailable() is None else None
    signing = _oracle_signing_page(audit.record)
    # The new app (ADR-045): its built files, read once, None where there are none,
    # and the features' halves, which answer the app and add nothing to today's page.
    files = appfiles.shipped()
    glances = Glances(talk)
    reader = _oracle_ahead(index, scan, reviews, build=cache.build.started.digest,
                           records=cache.records,
                           **reads_more(glances, sender, signing))
    door = _OracleDoor()
    features = _oracle_features(_OracleParts(
        index=index, scan=scan, reader=reader, glances=glances, reviews=reviews, talk=talk,
        sender=sender, signing=signing, devices=devices, remote=remote, audit=audit, door=door,
        load_rules=load_rules))
    # Each request gets one read, and what was read is dropped once something was changed,
    # whichever feature changed it.
    groups = over((actionroutes.group(remote, reader.drop, reader.latest),
                   *(feature.routes for feature in features if feature.routes is not None)), reader)

    def listener(bound: list[str], served=None):
        insecure, door.secure = None, served is not None
        if served is None and bound != [LOOPBACK]:
            # The pages say what it means for whoever reads them; the terminal has the cause.
            insecure = frontdoor.INSECURE
        app = WebApp(devices, lambda: load(index.home, time.time(), scan), bound,
                     remote=remote, served=served, insecure=insecure, push=book,
                     push_why=None if book is not None else "extra", talk=talk,
                     sender=sender, rules=rules, signing=signing, reviews=reviews,
                     app=files, groups=groups, opened=reader.opened,
                     asked=lambda: filed_questions(files.plugins if files is not None else ()))
        return _oracle_web_server()(app, bound, port, served=served)

    if args.wait:
        with reader.running(), _working(features):
            return _serve_always(listener, index.home, port, certificates, cache.build, remote,
                                 drift.report)
    served = None if addresses == [LOOPBACK] else _served_once(certificates)
    server = listener(addresses, served)
    urls = server.start()
    paired = len(devices.devices())
    lines = [f"serving the oracle on {url}" for url in urls]
    if addresses == [LOOPBACK]:
        lines.append("  loopback only: no Tailscale address was found; this Mac alone can open it")
    elif served is not None:
        lines.append(f"  over HTTPS as {served.name}; its certificate expires "
                     f"{_expires(served.not_after)}")
    else:
        lines.append(f"  {_plain_http_warning(certificates.error)}")
    lines.append(
        f"  {_plural(paired, 'paired device')}; pair one with 'invariant oracle web pair'. "
        f"Ctrl-C stops it."
    )
    print("\n".join(lines), flush=True)
    try:
        with reader.running(), _working(features):
            server.serve()
    finally:
        server.close()
    return EXIT_OK


def _real_oracle_speech():
    import platform

    from ..hosts.homebrew import Homebrew
    from .speech_install import Speech, program_for, speech_folder, timed

    folder, machine = speech_folder(), platform.machine()
    return Speech(folder, program=program_for(machine, folder, brew=Homebrew().install),
                  trial=lambda: timed(_oracle_transcriber().write_down))


def _oracle_speech():
    """What writes a spoken answer down on this Mac, and how it is installed
    (ADR-045 I11). A seam: the suite's has no program and fetches nothing."""
    return _real_oracle_speech()


def _oracle_transcriber():
    """whisper.cpp behind the page's port, by where its program and its model are
    at each use: either may come or go while the page is served."""
    from ..hosts.whisper_cpp import WhisperCpp

    speech = _oracle_speech()
    return WhisperCpp(program=speech.program_path, model=speech.model_path)


def cmd_oracle_notes(args) -> int:
    """The user's notes on the documents, for the agent that sorts them (ADR-045 I24B): which
    are not sorted, and what came of one. The ``oracle`` plug-in's handler, handed the notes by
    their feature's own line, so without the Library there are none."""
    from . import note_wiring
    from .commands import oracle as oracle_plugin

    notes = next((feature.notes for feature in _ORACLE_FEATURES.values()
                  if feature.notes is not None), None)
    if notes is None:
        raise UsageError("This Oracle keeps no notes.")
    index = _project_index()
    entry = _chain_entry(index, args.project or str(Context().manifest.state_root))
    return oracle_plugin.notes_command(args, oracle_plugin.NotePorts(
        **note_wiring.command_ports(notes(), entry, _queue_at), emit=emit, refuse=UsageError))


def cmd_oracle_speech_install(args) -> int:
    """Fetch and keep what writes a spoken answer down, after a yes at a terminal."""
    import platform

    from . import prompts
    from .speech_install import model_for

    said = _oracle_speech().install(
        args.model or model_for(platform.machine()),
        prompts.TerminalPrompter() if prompts.interactive(args) else None)
    return emit(args, {"said": said, **_oracle_speech().status()}, said)


def cmd_oracle_speech_status(args) -> int:
    """Whether a spoken answer can be written down on this Mac."""
    speech = _oracle_speech()
    return emit(args, speech.status(), speech.status_text())


def cmd_oracle_speech_remove(args) -> int:
    """Delete what ``speech install`` kept, after a yes at a terminal."""
    from . import prompts

    said = _oracle_speech().remove(
        prompts.TerminalPrompter() if prompts.interactive(args) else None)
    return emit(args, {"said": said, **_oracle_speech().status()}, said)


def _oracle_signing_page(audit=None):
    """The page's side of signed rulings (ADR-037 D9): the signing home, and
    the signers and the revoked keys read from the user config at each use,
    so ``guidelines signer add`` and ``revoke`` take effect without a restart.
    An approved key is written with ``core/home.add_signer`` and audited
    (ADR-037 D12)."""
    from ..core.home import load_user_config, revoked_of, signers_of
    from ..core.signingstore import signing_home
    from ..oracle.signing import SigningPage

    return SigningPage(signing_home(), lambda: signers_of(load_user_config()),
                       revoked=lambda: revoked_of(load_user_config()),
                       write=_signer_writer, audit=audit)


def _plain_http_warning(error: str | None) -> str:
    return (f"PLAIN HTTP: no HTTPS certificate from Tailscale ({error or 'none yet'}). "
            f"See 'invariant oracle status' and the guide, 'The oracle on your phone'.")


def _expires(not_after: float) -> str:
    from ..oracle.tls import expires_text

    return expires_text(not_after)


def _served_once(certificates):
    """The foreground's certificate, asked for once; ``None`` means plain HTTP."""
    from ..oracle.tls import CertError, Served

    certificate = certificates.ensure()
    if certificate is None:
        return None
    try:
        return Served(certificate, certificates.context(certificate))
    except CertError:
        return None


def _serve_always(listener, home, port: int, certificates, build, remote,
                  talk_report) -> int:
    """``oracle web --wait``: serve whenever there is a tailnet, under the agent.

    It runs itself again once invariant changes under it and the page's
    running actions have finished (BUG_089). Its report carries
    ``talk_report``'s answer, what the page could not read (ADR-029 D58).
    """
    from ..oracle.webservice import WebService

    service = WebService(_oracle_web_addresses(), listener, home, port=port,
                         wait=_oracle_web_wait(), certificates=certificates,
                         build=build, remote=remote, talk_report=talk_report)
    try:
        service.run()
    except KeyboardInterrupt:
        return EXIT_OK
    if service.restarting:
        return _oracle_restart()()
    return EXIT_OK


def cmd_oracle_web_pair(args) -> int:
    """Issue a one-time pairing code, and the link a phone opens to use it: with ``--to``
    once a signer said yes on the oracle page (ADR-045 I19B)."""
    from ..oracle.devices import DeviceStore
    from ..oracle.home import oracle_home
    from . import device_pairing
    from .setting_wiring import RUN_ENV

    port = _web_port(args.port if args.port is not None else _serving_port())
    done = device_pairing.pair(
        DeviceStore(oracle_home()), args.name, args.ttl,
        device_pairing.links_of(_oracle_web_addresses(), port, loopback=args.allow_loopback),
        args.to, announce=_signing_announce, clock=_signing_clock, sleep=_signing_sleep,
        run=os.environ.get(RUN_ENV) or None)
    emit(args, done, device_pairing.said(done, args.ttl))
    return EXIT_OK if done.get("written", True) else 1


def _serving_port() -> int:
    """The port the page serves on: the loop's report, else the agent's, else the default."""
    from ..oracle.home import oracle_home
    from ..oracle.web import DEFAULT_PORT
    from ..oracle.webservice import web_status

    reported = web_status(oracle_home())["port"]
    if isinstance(reported, int) and not isinstance(reported, bool):
        return reported
    installed = _oracle_web_installer().status().port
    return installed if installed is not None else DEFAULT_PORT


def _moment(epoch: float) -> str:
    """A time as the devices' other one is written, "2026-12-02T08:00:00+00:00"."""
    from datetime import datetime, timezone

    return datetime.fromtimestamp(epoch, timezone.utc).isoformat(timespec="seconds")


def cmd_oracle_web_devices(args) -> int:
    """The paired devices, and how many codes are still pending."""
    from ..core.errors import StateError
    from ..oracle.devices import DeviceStore
    from ..oracle.home import oracle_home
    from ..oracle.push import PushBook

    store = DeviceStore(oracle_home())
    devices = store.devices()
    pending = store.pending()
    try:
        subscriptions = PushBook(oracle_home()).subscriptions()
    except StateError:
        subscriptions = None
    counts = {d.id: (None if subscriptions is None else
                     sum(1 for s in subscriptions if s.get("device") == d.id))
              for d in devices}
    text = "\n".join(
        f"  {d.id}  {d.name}  paired {d.paired}"
        + (f"  · last here {_moment(d.seen)}" if d.seen is not None else "")
        + ("  · notifications on" if counts[d.id] else "")
        for d in devices) or "  no paired devices"
    if pending:
        text += f"\n  {_plural(pending, 'pairing code')} not yet used"
    return emit(args, {"devices": [{**d.to_dict(), "push": counts[d.id]} for d in devices],
                       "pending": pending}, text)


def cmd_oracle_web_revoke(args) -> int:
    """Forget one paired device; the others keep working."""
    from ..core.errors import StateError
    from ..oracle.devices import DeviceStore
    from ..oracle.home import oracle_home
    from ..oracle.phonerules import PhoneRules
    from . import alerts_wiring

    device = DeviceStore(oracle_home()).revoke(args.id)
    # Its push subscriptions go with it; a send skips an unpaired device anyway.
    try:
        dropped = alerts_wiring.book(oracle_home(), known=device).drop_device(device.id)
    except StateError:
        dropped = 0
    # Its phone rules are listed, never removed: a rule the person relies on is
    # theirs to drop (ADR-029 D9, D54).
    try:
        rules = PhoneRules(oracle_home()).for_device(device.id)
        unread = None
    except StateError as exc:
        rules, unread = [], str(exc)
    lines = [(f"revoked {device.id} ({device.name}); its next request gets nothing, "
              f"and its notifications stop")]
    if rules:
        lines.append(f"  it added {_plural(len(rules), 'phone rule')}, kept until you "
                     f"remove them:")
        lines.extend(f"    {r.rule}  ({r.project})  invariant oracle web rules remove {r.id}"
                     for r in rules)
    if unread:
        lines.append(f"  its phone rules could not be read: {unread}")
    return emit(
        args,
        {"written": True, "revoked": device.to_dict(), "push_dropped": dropped,
         "phone_rules": [r.to_dict() for r in rules]},
        "\n".join(lines),
    )


def cmd_oracle_web_rules(args) -> int:
    """Every "always allow" given from a phone, each with its removal line (ADR-029 D54)."""
    from ..oracle.home import oracle_home
    from ..oracle.phonerules import PhoneRules

    rules = PhoneRules(oracle_home()).rules()
    text = "\n".join(
        f"  {r.id}  {r.rule}\n      {r.project} · from {r.device_name} · {r.at} · in "
        f"{r.settings}\n      invariant oracle web rules remove {r.id}"
        for r in rules) or "  no rules were added from a phone"
    return emit(args, {"rules": [r.to_dict() for r in rules]}, text)


def cmd_oracle_web_rules_remove(args) -> int:
    """Take one phone rule out of the Claude settings it is in, then off the list."""
    from ..core.errors import StateError
    from ..oracle.home import oracle_home
    from ..oracle.phonerules import GONE, REMOVED, UNKNOWN, PhoneRules, remove

    done = remove(PhoneRules(oracle_home()), args.id, _oracle_talk().remove_rule)
    rule = done.rule
    if done.outcome == UNKNOWN or rule is None:
        raise UsageError(f"no phone rule has the id {args.id!r}; "
                         f"'invariant oracle web rules' lists them")
    if done.outcome not in (GONE, REMOVED):
        raise StateError(f"the rule {rule.rule} could not be removed from {rule.settings}: "
                         f"{done.detail}")
    said = ("was already gone from the Mac's settings; its entry is dropped"
            if done.outcome == GONE else f"removed from {rule.settings}")
    return emit(args, {"outcome": done.outcome, "rule": rule.to_dict()}, f"{rule.rule} {said}")


# -- the questions of agents -------------------------------------------


def _ask_ports(session_id: str | None):
    """What the ``ask`` plug-in's verbs are handed (ADR-045 I8). The project and
    the session are looked up by the verbs that need one, so that a question
    is waited for and shown from anywhere."""
    from ..core.dialogs import still_asked
    from ..core.questiondraft import entries
    from ..core.questions import ANSWERED_WHERE, Asker
    from ..core.questionstore import question_store
    from ..domains.docpages import page_text
    from ..domains.docs import docs_project
    from ..oracle.devices import DeviceStore
    from . import question_desk as desk
    from .commands.ask import Ports

    index, store = _project_index(), question_store()
    steps = _question_steps(index, store=store)
    shown = desk.shown_on_the_page(DeviceStore(index.home).devices)
    path_of = desk.path_in(store)

    def asker() -> Asker:
        ctx = Context(session_id=session_id)
        session, key = ctx.require_session(), str(ctx.manifest.state_root)
        entry = next((e for e in index.list() if e.key == key), None)
        name = entry.name if entry is not None else str(
            ctx.manifest.get("project.name") or Path(ctx.manifest.root).name)
        return Asker(key, name, session.id, session.name or "",
                     session.host_session_id or ctx.host_session_id or "")

    def page(name: str, section: str | None) -> bytes:
        try:
            return page_text(docs_project(Context().manifest), name, section)
        except InvariantError as exc:
            raise ValueError(str(exc)) from exc

    def dialogs(questions):
        from .dialog_desk import dialogs_for

        first, asks, tool = questions[0], None, None
        # A question is shown from anywhere, and asked from its own project alone.
        with contextlib.suppress(InvariantError):
            ctx = Context(session_id=session_id)
            if str(ctx.manifest.state_root) == first.project:
                asks = _host_dialog(ctx.manifest)
                tool = host_question_tool(ctx.manifest, ctx.store, first.host)
        return dialogs_for(
            asks, questions, shown=shown, where=steps.settings(first.project).where,
            reaches=lambda: tool is not None and tool.reaches(),
            closes=lambda: tool is not None and tool.closes())

    return Ports(
        steps=steps, asker=asker, dialogs=dialogs, get=store.get,
        again=lambda one: still_asked(one, store.shelf().questions),
        every=lambda: store.shelf().questions, entries=entries,
        form=lambda one: desk.window_form(one, shown=shown, path_of=path_of,
                                          where=steps.settings(one.project).where),
        whole=lambda one: desk.window_form(one, shown=False, path_of=path_of, where=""),
        page=page, path_of=path_of, where=ANSWERED_WHERE, emit=emit)


def cmd_ask(args) -> int:
    """``invariant ask``: the ``ask`` plug-in's (ADR-045 I8)."""
    from .commands.ask import ask_command

    return ask_command(args, _ask_ports(args.id))


def _host_dialog(manifest):
    """The host's own question dialog, spelled both ways, or ``None``."""
    from ..hosts.claude_code import ClaudeCodeHost

    return ClaudeCodeHost.question_dialog if manifest.get("host.kind") == "claude_code" else None


def _dialog_desk(ctx: Context, work: Context, event: str, body: object):
    """What a hook does with the open dialog of a filed question (``cli/dialog_desk``,
    DEC_ADR_045_B236B); ``None`` for a call that has none, which most are, and
    where it cannot be put together, which is recorded: a hook that fails is a denial.
    ``work`` is where the call is handled, and ``ctx`` the window's own project."""
    dialog = _host_dialog(work.manifest)
    window = body.get("session_id") if isinstance(body, dict) else None
    if dialog is None or not window or (
            event in {*_TOOL_EVENTS, "permission-request"}
            and body.get("tool_name") != dialog.name):
        return None
    def failed(at: str, exc: Exception) -> None:
        _record_attention(ctx, window, lambda store, host, pid: store.degraded(
            host, at, f"{type(exc).__name__}: {exc}", pid_source=pid))

    try:
        return _made_dialog_desk(ctx, work, dialog, window, failed)
    except Exception as exc:  # noqa: BLE001 - see the docstring
        failed(event, exc)
        return None


def _made_dialog_desk(ctx: Context, work: Context, dialog, window: str, failed):
    from ..core.questions import ANSWERED_WHERE
    from ..core.questionstore import question_store
    from ..core.rules import filed_here
    from ..hosts.claude_code_launch import host_pid
    from ..oracle.scan import pid_exists
    from .commands.ask import news_lines
    from .dialog_desk import DialogDesk
    from .question_desk import path_in

    pid = host_pid(os.environ)

    return DialogDesk(
        dialog, window, steps=lambda: _question_steps(_project_index()),
        mine=lambda: filed_here(work.rule_context(), question_store().shelf().questions),
        record=lambda write: _record_attention(ctx, window, write),
        words=lambda news: news_lines(news, path_in(question_store()), ANSWERED_WHERE),
        failed=failed, runs=lambda: pid is None or pid_exists(pid))


# -- host bridge -------------------------------------------------------


#: The hook events whose payload names a tool call, and so possibly a path.
_TOOL_EVENTS = frozenset({"pre-tool-use", "post-tool-use"})


def cmd_hook(args) -> int:
    if args.event == "statusline":
        return _hook_statusline()
    from ..hosts.claude_code import (
        DEGRADED_KEY,
        HOOK_LOCK_SECONDS,
        ClaudeCodeHost,
        is_probe,
    )

    raw = sys.stdin.read() if not sys.stdin.isatty() else ""
    body: object = None
    try:
        body = json.loads(raw) if raw.strip() else None
    except json.JSONDecodeError:
        pass
    host_session_id = body.get("session_id") if isinstance(body, dict) else None
    # The manifest is resolved from the project the HOST is working in, not
    # from wherever this process happens to be standing (AUD-04). The host
    # guarantees CLAUDE_PROJECT_DIR to its hooks; the working directory it
    # does not, and a hook firing with cwd outside the project used to find
    # no manifest and return an empty verdict — every gate silently off, with
    # evidence recording into whichever repository the cwd resolved to.
    manifest_start: Path | None = None
    located: Manifest | None = None
    project_dir = os.environ.get("CLAUDE_PROJECT_DIR")
    if project_dir:
        try:
            found = Manifest.locate(Path(project_dir), required=False)
        except ManifestError:
            # A project is there and does not load: resolving from it again
            # below raises the same refusal, which the degraded answer names.
            manifest_start = Path(project_dir)
        else:
            if found.located:
                manifest_start, located = Path(project_dir), found
    try:
        ctx = Context(
            required=True,
            host_session_id=host_session_id,
            manifest_start=manifest_start,
            manifest=located,
            probe=is_probe(body),
            record_lock_timeout=HOOK_LOCK_SECONDS,
        )
    except InvariantError as exc:
        # No manifest found anywhere. A shim only exists where `init` put it,
        # so this is a misconfiguration, not an ungoverned repository — but a
        # hook must still exit zero with valid JSON, because a pre-tool-use
        # hook that fails is a *deny* and a missing manifest must never wedge
        # the host. What it may not do is stay silent: an empty verdict here
        # read as "the gate passed", and enforcement was off with no marker.
        print(json.dumps(_hook_degraded(args.event, exc)))
        return EXIT_OK
    host = ClaudeCodeHost(ctx.manifest.root)
    # The probe writes nothing anywhere (BUG_059): not the index, and not the
    # attention sidecar, whose pid fallback would also read the process table.
    probe = isinstance(ctx.store, InertStore)
    try:
        # A tool call is handled in the project its path names, when that is
        # a live session worktree of another project (ADR-011). Everything
        # else here — the attention sidecar, the SessionStart registration —
        # stays with `ctx`, the host's own project, because it describes the
        # host and the host lives where it is rooted.
        work = (
            ctx.for_payload(body)
            if args.event in _TOOL_EVENTS and isinstance(body, dict)
            else ctx
        )
        # What the event says before any work runs is recorded before the
        # work: the host cancels a hook at its timeout, and a slow Stop
        # closeout must not take the turn's end down with it (BUG_095).
        arrival = None if probe else host.arrival_attention(args.event)
        if arrival is not None:
            _record_attention(
                ctx,
                host_session_id,
                lambda store, hid, pid: _apply_signal(store, hid, pid, arrival),
            )
        response = host.handle(args.event, raw, work)
    except Exception as exc:  # noqa: BLE001 - see below
        # The same reasoning as the guard above, extended to the part that does
        # the work. A pre-tool-use hook that exits non-zero is a *deny*, so any
        # unhandled failure in here does not merely lose enforcement — it
        # refuses every tool call in the project, including the ones that would
        # diagnose and repair the cause. That is a deadlock, and it is strictly
        # worse than the unenforced gate it was trying to protect.
        #
        # A block is a verdict, and verdicts come back as a return value. An
        # exception is this library breaking, and this library breaking must
        # never be spelled "the agent may not act".
        degraded = _hook_degraded(args.event, exc)
        if not probe:
            error = degraded[DEGRADED_KEY]
            _record_attention(
                ctx,
                host_session_id,
                lambda store, hid, pid: store.degraded(
                    hid, args.event, error, pid_source=pid
                ),
            )
        print(json.dumps(degraded))
        return EXIT_OK
    if not probe:
        if args.event == "session-start":
            _register_on_session_start(ctx)
        else:
            _docs_heartbeat(work)
        for signal in host.signals():
            _record_attention(
                ctx,
                host_session_id,
                lambda store, hid, pid, signal=signal: _apply_signal(store, hid, pid, signal),
            )
        desk = _dialog_desk(ctx, work, args.event, body)
        if desk is not None:
            print(json.dumps(desk.heard(args.event, body, response)), flush=True)
            desk.printed()
            return EXIT_OK
    print(json.dumps(response))
    return EXIT_OK


def _docs_heartbeat(ctx: Context) -> None:
    """The hooks' heartbeat on a store's docs lease (ADR-014 D5, increment 4b).

    Every hook call of a session that holds a lease refreshes it, at most once
    a minute, so a holder whose host is working is never stale. SessionStart
    is left out, as every write is on that path. An in-repo project costs one
    attribute read; nothing here can change a response, and a failure is
    swallowed: a missed heartbeat is one the next call writes.
    """
    if ctx.manifest.store is None:
        return
    try:
        session = ctx.current_session(strict=False)
        if session is not None:
            ctx.sessions.docs_heartbeat(session.id)
    except Exception:  # noqa: BLE001, S110 - see the docstring
        pass


# -- the attention sidecar ---------------------------------------------
#
# The host says what an event means for its person's attention; the oracle
# owns the record; this is where the two meet, so the host adapter never
# imports the oracle (ADR-007 D6). Every write goes through
# `_record_attention`, and nothing it does can change a response.


def _attention_process_lookup():
    """The ``(ppid, comm)`` reader the pid fallback walks with.

    A seam, like ``_handoff_closer``: the suite replaces it everywhere, so no
    hook a test runs reads the real process table.
    """
    from ..hosts.claude_code_launch import parent_process

    return parent_process


def _attention_pid_source():
    """The host pid to record, given the one already recorded (ADR-007 D7).

    ``CLAUDE_PID`` when the hook inherited it — it costs nothing and is right
    even when a resumed host kept its session id under a new process. Without
    it, a pid already recorded stands, and only a host with none is found by
    walking the parent chain to a ``claude`` process: one ``ps`` per hop, once
    per host.
    """
    from ..hosts.claude_code_launch import find_host_pid, host_pid

    def source(current: int | None) -> int | None:
        return (
            host_pid(os.environ)
            or current
            or find_host_pid(os.getppid(), _attention_process_lookup())
        )

    return source


def _write_background_started(store, host_id: str, pid_source, signal) -> None:
    for task in signal.tasks:
        store.background_started(host_id, task, signal.kind, pid_source=pid_source)


def _write_handed_back(store, host_id: str, pid_source, signal) -> None:
    for sender in signal.tasks:
        store.handed_back(host_id, sender, pid_source=pid_source, received=signal.received)


@functools.cache
def _signal_writes() -> dict:
    """The sidecar write each :class:`AttentionSignal` op calls for, keyed by the
    host adapter's ``ATTENTION_*`` op. A new signal is a new entry; an op with
    none writes nothing. Built on first use, as the host module is imported
    only by the commands that need it."""
    from ..hosts import claude_code as host

    return {
        host.ATTENTION_WAITING: lambda store, hid, pid, s: store.wait(
            hid, s.kind, s.message, pid_source=pid, keeps=s.keeps),
        host.ATTENTION_ANSWERED: lambda store, hid, pid, s: store.answered(
            hid, pid_source=pid, received=s.received),
        host.ATTENTION_PROMPT: lambda store, hid, pid, s: store.prompt(
            hid, pid_source=pid, received=s.received),
        host.ATTENTION_TURN_STOPPED: lambda store, hid, pid, s: store.turn_stopped(
            hid, pid_source=pid),
        host.ATTENTION_TURN_ENDED: lambda store, hid, pid, s: store.turn_ended(
            hid, s.rules, pid_source=pid),
        host.ATTENTION_HOST_ENDED: lambda store, hid, pid, s: store.host_ended(
            hid, pid_source=pid),
        host.ATTENTION_HOST_STARTED: lambda store, hid, pid, s: store.host_started(
            hid, pid_source=pid, closes_dialogs=s.closes_dialogs),
        host.ATTENTION_BACKGROUND_STARTED: _write_background_started,
        host.ATTENTION_BACKGROUND_DONE: lambda store, hid, pid, s: store.background_done(
            hid, s.tasks, pid_source=pid),
        host.ATTENTION_HANDED_BACK: _write_handed_back,
        host.ATTENTION_BACKGROUND_ENDED: lambda store, hid, pid, s: store.background_ended(
            hid, s.tasks, pid_source=pid),
    }


def _apply_signal(store, host_id: str, pid_source, signal) -> None:
    """Apply the sidecar write an :class:`AttentionSignal` calls for."""
    write = _signal_writes().get(signal.op)
    if write is not None:
        write(store, host_id, pid_source, signal)


def _record_attention(ctx: Context, host_session_id, write) -> None:
    """Apply one sidecar write for ``host_session_id``, swallowing any failure.

    The one guarded path every attention write takes (ADR-007 D10). Nothing
    here reads or returns the hook's response — the one write made before it
    is computed, a Stop's arrival, cannot see it either — so a sidecar that
    cannot be written costs the oracle one event and never costs the host a
    verdict, an exit status or a degraded marker. A payload with no host id
    has no record to write.
    """
    if not host_session_id:
        return
    try:
        from ..oracle.attention import AttentionStore

        write(AttentionStore(ctx.store), host_session_id, _attention_pid_source())
    except Exception:  # noqa: BLE001, S110 - see the docstring
        pass


def _bound_host(session) -> str | None:
    """The live host session bound to ``session``, if it has one."""
    if session is None or getattr(session, "host_ended", False):
        return None
    return getattr(session, "host_session_id", None) or None


def _record_cli_refusal(ctx: Context, session, verdicts) -> None:
    """Record a gate refusal on the sidecar of the host the session is bound to.

    "Gate blocked" in the oracle means a refusal somebody actually met, never
    a fresh evaluation by the watcher (ADR-007 D8). No pid is recorded: the
    command may have been run by somebody other than the bound host.
    """
    _record_attention(
        ctx,
        _bound_host(session),
        lambda store, hid, pid: store.refused(
            hid, [v.rule_id for v in verdicts if v.blocks]
        ),
    )


def _lift_cli_refusal(ctx: Context, session) -> None:
    """A gated CLI transition went through, so its earlier refusal no longer stands."""
    _record_attention(
        ctx, _bound_host(session), lambda store, hid, pid: store.refusal_lifted(hid)
    )


def _register_on_session_start(ctx: Context) -> None:
    """Record the project in the oracle's index the first time a host starts here.

    Read first: a known project is answered by one small read and takes no
    lock, so the common case writes nothing. Never raised and never reported:
    the response is already computed, and this is bookkeeping for a different
    program — a user-level index that cannot be read or written must not turn
    a session start into a degraded one. Skipped for ``doctor``'s probe, which
    writes nothing anywhere (BUG_059); the caller checks the inert store.
    """
    from ..oracle.home import oracle_home
    from ..oracle.index import ProjectIndex

    try:
        ProjectIndex(oracle_home()).register(ctx.manifest, via="session-start")
    except Exception:  # noqa: BLE001, S110 - see the docstring
        pass


def _hook_degraded(event: str, exc: Exception) -> dict:
    """Report a broken hook as context, never as a decision."""
    from ..hosts.claude_code import DEGRADED_KEY, EVENTS, _context_response

    text = (
        f"invariant: the {event} hook could not evaluate and was skipped — "
        f"enforcement is OFF for this call.\n"
        f"  {type(exc).__name__}: {exc}\n"
        f"  Diagnose with 'invariant doctor'. Gates are not being checked "
        f"until this is fixed."
    )
    response = _context_response(EVENTS.get(event, "PreToolUse"), text)
    # A machine-readable marker, because this path exits zero with valid JSON
    # by design — it must, or a broken library would deny every tool call in
    # the project. That makes "the hook ran" indistinguishable from "the hook
    # worked" to anything checking from outside, and an entire session went
    # unenforced behind exactly that gap.
    response[DEGRADED_KEY] = f"{type(exc).__name__}: {exc}"
    return response


def cmd_context(args) -> int:
    # --id is not a convenience here. Every ambiguity message tells the caller
    # to pass it, and 'context' is the first command they reach for after
    # reading one; without it the advice is a dead end.
    ctx = Context(session_id=args.id)
    from ..hosts.claude_code import build_context

    text = build_context(ctx)
    return emit(args, {"context": text}, text)


# -- parser ------------------------------------------------------------


class _LeftOut:
    """The top-level subparsers with some command groups left out (ADR-033
    D15, DEC_ADR_033_I7), a Proxy (``patterns.rst#gof.proxy``) for the
    subparsers action: a left-out group's ``add_parser`` gets a detached
    parser, so everything its registration adds goes nowhere and the parser
    the composition root builds never names it. ``unregistered`` is each
    name asked to be left out that no group registered."""

    def __init__(self, action: argparse._SubParsersAction, names: Collection[str]) -> None:
        self._action = action
        self._names = frozenset(names)
        self._seen: set[str] = set()

    def add_parser(self, name: str, **kwargs: Any) -> argparse.ArgumentParser:
        if name not in self._names:
            return self._action.add_parser(name, **kwargs)
        self._seen.add(name)
        return argparse.ArgumentParser(prog=f"invariant {name}", add_help=False)

    def unregistered(self) -> list[str]:
        return sorted(self._names - self._seen)


def build_parser(without: Collection[str] = ()) -> argparse.ArgumentParser:
    """The ``invariant`` parser, every top-level command group registered on
    it but those ``without`` names: the composition root building a build
    without them, which only the removal harness asks for
    (``tests/test_plugin_removal.py``, DEC_ADR_033_I7); :func:`main` builds
    every group. A name no group registers is refused (``ValueError``)."""
    # A parent carrying the global flags, attached to every leaf command as
    # well as the root, so that `--json` works in the position a person
    # naturally types it rather than only before the subcommand.
    # SUPPRESS rather than a False default: the same flag is attached at every
    # level, and a plain default would have the subparser overwrite a value the
    # root parser already set — so `invariant --json init` would silently print
    # text. With SUPPRESS the attribute is written only where the flag actually
    # appeared, and the root's set_defaults survives.
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument(
        "--json", action="store_true", default=argparse.SUPPRESS,
        help="machine-readable output",
    )
    common.add_argument(
        "--verbose", "-v", action="store_true", default=argparse.SUPPRESS
    )

    parser = argparse.ArgumentParser(
        prog="invariant",
        description="Deterministic, scripted state for agent workflows.",
        parents=[common],
    )
    # One `--id` for every command that resolves a session, inherited rather
    # than declared per command, so the spelling and the help cannot drift and
    # the parser-walk test can tell the shared flag from an item's or a new
    # session's id. Per subcommand, not global: `invariant <command> --id <id>`
    # is the form every message already gives, and `Bash(invariant:*)` covers
    # it where a `INVARIANT_SESSION_ID` prefix is not (IDEA_042).
    session_arg = argparse.ArgumentParser(add_help=False)
    session_arg.add_argument("--id", help=SESSION_ID_HELP)
    # Deliberately NO set_defaults(json=False) here. `parents=` copies action
    # objects by reference, and set_defaults reaches into every action with a
    # matching dest — so setting a default on the root would overwrite SUPPRESS
    # on every subparser's copy of the same action, reinstating the bug above.
    # Readers use getattr(args, "json", False) instead.
    class _Sub(argparse._SubParsersAction):
        """Attaches the common flags to every subparser, at every depth."""

        def add_parser(self, name, **kwargs):  # type: ignore[override]
            parents = list(kwargs.pop("parents", []))
            if common not in parents:
                parents.append(common)
            created = super().add_parser(name, parents=parents, **kwargs)
            # Register on the child too, so nested groups (`config show`) also
            # inherit rather than silently losing the flags one level down.
            created.register("action", "parsers", _Sub)
            return created

    parser.register("action", "parsers", _Sub)
    registered = parser.add_subparsers(dest="command", required=True)
    sub: Any = _LeftOut(registered, without) if without else registered

    # init / doctor / config
    p = sub.add_parser(
        "init", help="write a manifest; install host hooks and agents only when asked"
    )
    p.add_argument("--root")
    p.add_argument("--name")
    p.add_argument("--ecosystem")
    p.add_argument("--profile")
    p.add_argument("--force", action="store_true")
    p.add_argument("--dry-run", action="store_true")
    p.add_argument(
        "--host-install",
        action="store_true",
        help="install invariant's hooks and agents in this project (asked, default no)",
    )
    p.add_argument(
        "--home",
        choices=("store", "repo"),
        help="where the configuration lives: a store outside the repository "
        "(the default) or committed in the repository (ADR-020 D4)",
    )
    p.add_argument(
        "--store",
        metavar="PATH",
        help="the store the store home lives in: a store there is linked, an "
        "empty or absent directory gets a new one (default: a new store under "
        "the invariant home)",
    )
    _add_scripted_flags(p)
    p.set_defaults(func=cmd_init)

    p = sub.add_parser(
        "configure",
        help="ask the configuration questionnaire again, whole or by section (ADR-017)",
    )
    p.add_argument("sections", nargs="*", metavar="section")
    _add_scripted_flags(p)
    p.add_argument("--dry-run", action="store_true")
    p.set_defaults(func=cmd_configure)

    sub.add_parser(
        "doctor", help="check the installation", parents=[session_arg]
    ).set_defaults(func=cmd_doctor)

    p = sub.add_parser(
        "uninstall", help="remove the shims and settings entries init installed"
    )
    p.add_argument("--remove-assets", action="store_true",
                   help="also remove library agents, commands and skills")
    p.add_argument("--remove-manifest", action="store_true",
                   help="also remove .claude/invariant.yaml")
    p.add_argument("--dry-run", action="store_true")
    p.set_defaults(func=cmd_uninstall)

    # agents — repair without touching the manifest, which is why this is not
    # a flag on `init`.
    kinds = [k.name for k in __import__(
        "invariant.hosts.assets", fromlist=["KINDS"]
    ).KINDS]
    aset = sub.add_parser(
        "assets", help="host assets: agents, commands, skills"
    ).add_subparsers(dest="sub", required=True)
    q = aset.add_parser("list", help="every asset, whether it loads, and who owns it")
    q.add_argument("--kind", choices=kinds)
    q.set_defaults(func=cmd_assets_list)
    q = aset.add_parser("install", help="reinstall library-shipped assets")
    q.add_argument(
        "--overwrite-local",
        action="store_true",
        help="replace assets you have edited; without it they are skipped and named",
    )
    q.add_argument("--kind", choices=kinds)
    q.add_argument("--dry-run", action="store_true")
    q.set_defaults(func=cmd_assets_install)

    agents = sub.add_parser("agents").add_subparsers(dest="sub", required=True)
    agents.add_parser("list", help="installed agents and whether the host can load them"
                      ).set_defaults(func=cmd_agents_list)
    q = agents.add_parser(
        "show", help="print a library agent as the host would install it; writes nothing"
    )
    q.add_argument("name")
    q.add_argument(
        "--sections", action="store_true", help="list the section anchors an overlay can target"
    )
    q.set_defaults(func=cmd_agents_show)
    q = agents.add_parser("install", help="reinstall the library agents")
    q.add_argument(
        "--overwrite-local",
        action="store_true",
        help="replace agents you have edited; without it they are skipped and named",
    )
    q.add_argument("--dry-run", action="store_true")
    q.set_defaults(func=cmd_agents_install)

    p = sub.add_parser("docs").add_subparsers(dest="sub", required=True)
    q = p.add_parser(
        "assess", help="report the architecture docs' gaps by check (read-only)"
    )
    q.add_argument(
        "--plan",
        action="store_true",
        help="record a parked docs-lane session planning one deliverable per gap",
    )
    q.set_defaults(func=cmd_docs_assess)
    q = p.add_parser(
        "adopt",
        help="adopt existing documentation as the architecture docs, in place or by copy",
    )
    q.add_argument("source", help="the directory holding the documentation")
    q.add_argument(
        "--mode",
        required=True,
        choices=("in_place", "copy"),
        help="in_place points paths.docs at it; copy copies it into the docs location",
    )
    q.add_argument(
        "--force",
        action="store_true",
        help="re-copy over a copy edited since the receipt, or over files no copy wrote",
    )
    q.add_argument("--dry-run", action="store_true")
    q.set_defaults(func=cmd_docs_adopt)
    q = p.add_parser(
        "venv",
        help="create or re-sync the docs project's pinned environment with uv",
    )
    q.add_argument(
        "--check",
        action="store_true",
        help="report whether it matches requirements.txt; create nothing",
    )
    q.set_defaults(func=cmd_docs_venv)
    q = p.add_parser(
        "build",
        help="the docs project's strict build, recorded for its tree's digest",
    )
    q.add_argument(
        "--force",
        action="store_true",
        help="build again even when this tree is already recorded green",
    )
    q.set_defaults(func=cmd_docs_build)
    q = p.add_parser(
        "lock",
        parents=[session_arg],
        help="take the store's docs-lock units in key order, or show the lease (ADR-014 D5)",
    )
    q.add_argument(
        "units", nargs="*",
        help="an area's name, area:<name>, file:<path>, or a store path; none shows the lease",
    )
    q.add_argument("--wait", action="store_true", help="block until every unit is granted")
    q.add_argument(
        "--timeout", type=float, default=600.0,
        help="seconds --wait blocks before giving up, keeping the place (default 600)",
    )
    q.add_argument("--take-over", metavar="UNIT", help="take one unit of a stale lease over")
    q.add_argument("--reason", help="why, for --take-over: recorded in both sessions")
    q.set_defaults(func=cmd_docs_lock)
    q = p.add_parser(
        "unlock",
        parents=[session_arg],
        help="release docs-lock units, or all of them; refused while one has uncommitted changes",
    )
    q.add_argument("units", nargs="*", help="the units to release; none releases every one")
    q.set_defaults(func=cmd_docs_unlock)
    decision = p.add_parser(
        "decision", help="the docs project's decision records (ADR-018 D7)"
    ).add_subparsers(dest="decision_action", required=True)
    q = decision.add_parser(
        "new", help="mint the next decision record page under <srcdir>/decisions/"
    )
    q.add_argument("title", help="the record's title, one line")
    q.add_argument("--dry-run", action="store_true", help="say what it would write")
    q.set_defaults(func=cmd_docs_decision_new)
    q = decision.add_parser(
        "split",
        parents=[session_arg],
        help="cut a long decision record into its page and a folder beside it (ADR-047 D7)",
    )
    q.add_argument("records", nargs="*", metavar="ADR-nnn", help="the records to cut")
    q.add_argument("--all", action="store_true", help="every record over the page limit")
    q.add_argument("--dry-run", action="store_true", help="prove it; write nothing")
    q.set_defaults(func=cmd_docs_decision_split)
    page = p.add_parser(
        "page", help="the pages of the documentation, by level (ADR-047 D4)"
    ).add_subparsers(dest="page_action", required=True)
    q = page.add_parser(
        "new", parents=[session_arg], help="write a page from its level's pattern, and list it"
    )
    q.add_argument("level", help="the level's id: system, component, function, ...")
    q.add_argument("title", help="what the page is about, one line")
    q.add_argument("--in", dest="group", metavar="GROUP",
                   help="a folder of the level to put it in, made with its first page")
    q.add_argument("--dry-run", action="store_true", help="say what it would write")
    q.set_defaults(func=cmd_docs_page_new)
    q = p.add_parser(
        "move",
        parents=[session_arg],
        help="move the text of pages to new ones by a plan, proving nothing is lost (ADR-047 D6)",
    )
    q.add_argument("plan", help="the plan: which piece of which page goes where (YAML)")
    q.add_argument("--dry-run", action="store_true", help="prove it; write nothing")
    q.set_defaults(func=cmd_docs_move)
    q = p.add_parser(
        "theme",
        parents=[session_arg],
        help="write the look of the documentation into the docs project (ADR-047 D5)",
    )
    q.add_argument("--check", action="store_true",
                   help="say how the copy there stands; write nothing")
    q.add_argument("--force", action="store_true",
                   help="write over files this project changed")
    q.set_defaults(func=cmd_docs_theme)
    migrate = p.add_parser(
        "migrate", help="convert Markdown into the docs project through pandoc (ADR-018 D14)"
    ).add_subparsers(dest="migrate_kind", required=True)
    for kind, said in (
        ("adr", "Markdown ADRs to record pages of decision needs under <srcdir>/decisions/"),
        ("prose", "Markdown pages to rST pages, beside each source or under --into"),
    ):
        q = migrate.add_parser(kind, help=said)
        q.add_argument("files", nargs="+", help="the Markdown files")
        if kind == "prose":
            q.add_argument("--into", help="a directory in the docs project to write the pages in")
        q.add_argument(
            "--from",
            dest="reader",
            default="gfm",
            help="pandoc's reader for the Markdown (default gfm)",
        )
        q.add_argument("--dry-run", action="store_true", help="convert; write nothing")
        q.set_defaults(func=cmd_docs_migrate)

    p = sub.add_parser("store").add_subparsers(dest="sub", required=True)
    q = p.add_parser("init", help="create a store for this repository and link it")
    q.add_argument("path", nargs="?", help="where; default ~/.invariant/stores/<name>")
    q.set_defaults(func=cmd_store_init)
    q = p.add_parser("link", help="link this repository to an existing store")
    q.add_argument("path", nargs="?", help="the store's path")
    q.add_argument(
        "--update", action="store_true",
        help="re-key a link made by local ID onto the repository's origin",
    )
    q.set_defaults(func=cmd_store_link)
    q = p.add_parser("status", help="is this repository linked to a store")
    q.add_argument("--quiet", action="store_true", help="print nothing; exit 0 if linked")
    q.set_defaults(func=cmd_store_status)
    q = p.add_parser(
        "pull", parents=[session_arg],
        help="bring the store in step with its remote now (ADR-014 D7)",
    )
    q.add_argument(
        "--replay", action="store_true",
        help="past a divergence, replay the unpublished commits on top of the remote; "
        "stops if a file changed on both sides",
    )
    q.set_defaults(func=cmd_store_pull)
    q = p.add_parser(
        "clone",
        help="the first clone of a store on this machine: shown, then registered "
        "once confirmed (ADR-014 D7)",
    )
    q.add_argument("remote", help="the store's remote")
    q.add_argument("--path", help="where; default ~/.invariant/stores/<name>")
    q.add_argument(
        "--yes", action="store_true",
        help="confirm without asking; without it and without a terminal the clone is declined",
    )
    q.add_argument(
        "--timeout", type=float, default=600.0,
        help="seconds the clone may take before it counts as unreachable (default 600)",
    )
    q.set_defaults(func=cmd_store_clone)
    q = p.add_parser(
        "push",
        help="publish the store to its remote once every outgoing commit passes "
        "its privacy screen (ADR-014 D8)",
    )
    q.set_defaults(func=cmd_store_push)
    q = p.add_parser(
        "hook",
        help="the store's privacy screen, as its git hooks run it (ADR-014 D8)",
    )
    q.add_argument("name", choices=("pre-commit", "commit-msg", "pre-push"))
    q.add_argument("args", nargs="*", help="what git hands the hook")
    q.set_defaults(func=cmd_store_hook)
    q = p.add_parser(
        "migrate",
        help="move the configuration and records between the repository and a "
        "store, with their history, as a session of their own (ADR-014 D12)",
    )
    q.add_argument("--to", required=True, choices=("store", "repo"), help="the home to move to")
    q.add_argument("--store", help="--to store: the store, or where a new one goes")
    q.add_argument(
        "--records",
        help="--to store: move only these records of an in-repo project into a data "
        "store (ADR-035 D10; queue)",
    )
    q.add_argument(
        "--dry-run", action="store_true",
        help="--records: print the plan and write nothing",
    )
    q.set_defaults(func=cmd_store_migrate)

    p = sub.add_parser("config").add_subparsers(dest="sub", required=True)
    if "config" not in without:
        from .commands import config as config_plugin

        q = p.add_parser("show", help="how every setting stands, or one of them told whole")
        config_plugin.add_show_arguments(q)
        q.set_defaults(func=cmd_config_show)
        q = p.add_parser("set", parents=[session_arg],
                         help="change one setting, here, in other projects or on this Mac")
        config_plugin.add_set_arguments(q)
        q.set_defaults(func=cmd_config_set)

    # session
    session = sub.add_parser("session").add_subparsers(dest="sub", required=True)

    q = session.add_parser("start")
    q.add_argument("name")
    q.add_argument("--id", help="the id to register the new session under")
    q.add_argument(
        "--base",
        help="the branch to cut the worktree from and merge back into; "
        "defaults to the branch the main checkout has checked out",
    )
    q.add_argument(
        "--force",
        action="store_true",
        help="start a second session for a task that already has a parked one",
    )
    q.add_argument(
        "--host-session-id",
        help="the agent host's session identifier; attribution survives a cwd reset with it",
    )
    q.set_defaults(func=cmd_session_start)

    q = session.add_parser("isolate", parents=[session_arg])
    q.add_argument("--execute", action="store_true")
    q.set_defaults(func=cmd_session_isolate)

    # --id everywhere it can mean something. Every ambiguity message tells the
    # caller to pass it, and a subcommand that then rejects it makes the advice
    # a dead end.
    q = session.add_parser("status", parents=[session_arg])
    q.set_defaults(func=cmd_session_status)
    session.add_parser("list").set_defaults(func=cmd_session_list)

    q = session.add_parser("transition", parents=[session_arg])
    q.add_argument("state")
    q.add_argument("--reason")
    q.add_argument("--force", action="store_true")
    q.set_defaults(func=cmd_session_transition)

    q = session.add_parser("files", parents=[session_arg])
    # `remove` exists because `add` can record a path that cannot be opened,
    # and a declared set with no way back blocks the review boundary on an
    # entry nobody can delete.
    q.add_argument("action", choices=["add", "remove"])
    q.add_argument("paths", nargs="+")
    q.set_defaults(func=cmd_session_files)

    q = session.add_parser(
        "adopt", help="bind a host session id to a session", parents=[session_arg]
    )
    q.add_argument("host_session_id")
    q.add_argument("--force", action="store_true", help="rebind deliberately")
    q.set_defaults(func=cmd_session_adopt)

    q = session.add_parser(
        "resume", help="pick up a session a previous host session put down"
    )
    # Optional, because --id must be able to name the session on its own: every
    # ambiguity message in this library tells the caller to pass --id, and a
    # subcommand that required a name alongside it would make that advice a
    # dead end.
    q.add_argument("name", nargs="?", help="a name, a bare task slug, or an id")
    q.add_argument("--id", help="the session to resume, by id")
    q.add_argument(
        "--force",
        action="store_true",
        help="take over a live binding, or resume a session that already landed",
    )
    q.set_defaults(func=cmd_session_resume)

    q = session.add_parser(
        "handoff",
        help="deprecated: a successor goes on the queue with invariant queue add, "
        "and the finished session's hand-over (invariant session next) starts it. Hands "
        "the work to a fresh Claude Code session",
        description=(
            f"{HANDOFF_DEPRECATED} "
            "Privacy-scan and record --note on this session (any state, torn "
            "down included), then open a new macOS Terminal window in the main "
            "checkout running: claude --name <slug> --remote-control <slug> "
            "\"<note>\". The slug comes from the note's 'next:' item unless "
            "--name gives one. Once the launch succeeds, this Claude Code session "
            "(CLAUDE_PID) is sent SIGTERM after a short delay unless --keep-open. "
            "--dismiss instead retires the latest fresh note without acting on it."
        ),
        parents=[session_arg],
    )
    q.add_argument(
        "--note",
        help="one terse keyword line; its 'next:' item names the new session",
    )
    q.add_argument(
        "--dismiss",
        action="store_true",
        help="retire the latest fresh note here without acting on it; it is "
        "recorded as dismissed",
    )
    q.add_argument("--name", help="the new session's name, instead of deriving it")
    q.add_argument(
        "--dry-run",
        action="store_true",
        help="print the exact command and AppleScript; record and launch nothing",
    )
    q.add_argument(
        "--keep-open",
        action="store_true",
        help="launch the successor but leave this Claude Code session running; "
        "by default it is sent SIGTERM shortly after a successful launch",
    )
    q.set_defaults(func=cmd_session_handoff)

    q = session.add_parser(
        "report",
        help="record how this session stands: done, working, stuck, blocked or needs-user",
        description=(
            "Record an outcome on this session (any state, torn down included) "
            "for the oracle to read (ADR-027 D1, ADR-038 D9). done: my part is "
            "finished; working: the answer to the oracle's health check; stuck, "
            "blocked and needs-user raise the stuck status and notify the user. "
            "Nothing pauses the chain but the user. Starts nothing."
        ),
        parents=[session_arg],
    )
    q.add_argument("--outcome", required=True, choices=list(REPORT_OUTCOMES))
    q.add_argument("--note", default=None, help="one line saying why; privacy-scanned")
    q.set_defaults(func=cmd_session_report)

    q = session.add_parser(
        "next",
        help="hand this window over to the next session from the queue, or to this "
             "session's own continuation, and end it once that one runs (ADR-038)",
        description=(
            "Start the next session: this session's continuation while deliverables "
            "are open, else the queue's first runnable entry. It waits until that "
            "session is bound, launches once more if not, then ends this window "
            "(asking first when you typed in it). Detached by default."
        ),
        parents=[session_arg],
    )
    q.add_argument("--wait", action="store_true",
                   help="run the hand-over here instead of detached")
    q.add_argument("--keep-open", action="store_true",
                   help="launch the next session and keep this window")
    q.add_argument("--dry-run", action="store_true",
                   help="print what would be handed over, and why; change nothing")
    q.set_defaults(func=cmd_session_next)

    q = session.add_parser(
        "brief",
        help="say what of the queue entry's brief landed (ADR-031 D17)",
        description=(
            "Record this session's account of the brief of the queue entry that "
            "started it: met, or left \"<line>\" --carried-by <entry or item>... "
            "The merge waits for it (session.brief_accounted)."
        ),
        parents=[session_arg],
    )
    q.add_argument("state", choices=["met", "left"])
    q.add_argument("left", nargs="?", default=None,
                   help="with left: one line of what did not land; privacy-scanned")
    q.add_argument("--carried-by", nargs="+", default=None, metavar="ID",
                   help="with left: the open queue entries (Q<n>) or work items that "
                        "carry the rest")
    q.set_defaults(func=cmd_session_brief)

    # Nested subparsers rather than `files`' flat `action` + positional: `add`
    # takes one title, three actions take an integer, and `show` takes nothing.
    # A flat shape could only accept strings, so the integer check would move
    # out of the parser and into a refusal about the plan.
    plan = session.add_parser(
        "plan", help="the deliverable set this session owes"
    ).add_subparsers(dest="plan_action", required=True)

    q = plan.add_parser(
        "add", help="record a deliverable this session owes", parents=[session_arg]
    )
    # ONE positional, deliberately. `plan add wire the toolbar` unquoted is then
    # a usage error rather than a deliverable called "wire".
    q.add_argument("title")
    q.set_defaults(func=cmd_session_plan)

    for action, help_text in (
        ("done", "mark a deliverable finished"),
        ("reopen", "undo a done — the way back from ticking the wrong number"),
        ("remove", "drop a deliverable; its number is retired, never reissued"),
    ):
        q = plan.add_parser(action, help=help_text, parents=[session_arg])
        q.add_argument("n", type=int)
        q.set_defaults(func=cmd_session_plan)

    q = plan.add_parser(
        "show", help="the plan, and what is next on it", parents=[session_arg]
    )
    q.set_defaults(func=cmd_session_plan)

    # The decisions this session made (ADR-018 D9), shaped as `plan` is.
    decisions = session.add_parser(
        "decisions", help="the decisions this session made, as needs or drafts"
    ).add_subparsers(dest="decisions_action", required=True)
    q = decisions.add_parser(
        "add", help="declare a decision: its need's id, or --draft", parents=[session_arg]
    )
    q.add_argument("need_id", nargs="?", help="the decision need's id (DEC_...)")
    q.add_argument("--draft", help="a decision not yet a need, in one line")
    q.set_defaults(func=cmd_session_decisions)
    q = decisions.add_parser(
        "resolve", help="name the need a draft became", parents=[session_arg]
    )
    q.add_argument("n", type=int)
    q.add_argument("need_id")
    q.set_defaults(func=cmd_session_decisions)
    q = decisions.add_parser(
        "remove", help="drop a declared decision; its number is retired",
        parents=[session_arg],
    )
    q.add_argument("n", type=int)
    q.set_defaults(func=cmd_session_decisions)
    q = decisions.add_parser(
        "show", help="the declared decisions and their drafts", parents=[session_arg]
    )
    q.set_defaults(func=cmd_session_decisions)

    q = session.add_parser(
        "turn",
        help="take this project's turn to land, or a place in the line (ADR-046)",
        description=(
            "One session of a project lands at a time, from taking in the base branch "
            "to the merge. Exit 0: it is this session's turn. Exit 1: not yet, so run it "
            "again; a place in the line is kept. A session that lands after another task "
            "has no place until that task has landed."
        ),
        parents=[session_arg],
    )
    q.add_argument("--wait", type=float, default=None, metavar="MINUTES",
                   help="look again for this many minutes before it answers")
    way = q.add_mutually_exclusive_group()
    way.add_argument("--give-back", action="store_true",
                     help="return the turn, or leave the line")
    way.add_argument("--show", action="store_true",
                     help="who is landing and who waits; takes nothing")
    q.set_defaults(func=cmd_session_turn)

    q = session.add_parser(
        "parts",
        help="say which files this session's task changes, before it changes any (ADR-046)",
        description=(
            "Said once, before the worktree is made. Exit 0: keep, or by itself: go on. "
            "Exit 1: put back, so stop; or not yet, so run it again."
        ),
        parents=[session_arg],
    )
    q.add_argument("parts", nargs="*", metavar="PART",
                   help="a file, a folder with / at its end, a pattern, or thing:<name>")
    q.add_argument("--unknown", action="store_true", help="nobody can say which files")
    q.add_argument("--why", default=None, metavar="LINE", help="with --unknown: why")
    q.add_argument("--wait", type=float, default=None, metavar="MINUTES",
                   help="wait this long for the tasks above that still look (default 9)")
    q.set_defaults(func=cmd_session_parts)

    q = session.add_parser(
        "patch",
        help="a file two running tasks need: ask for it, send a change, take one (ADR-046)",
    )
    verbs = q.add_subparsers(dest="verb", required=True)
    for verb, said in (
        ("ask", "say that this session needs files another task holds"),
        ("offer", "send the change of this session to the task that holds the files"),
        ("apply", "take a change into this session's copy, whole or not at all"),
        ("decline", "leave a change to the task that sent it, which lands after this one"),
        ("withdraw", "this session does not need it any more"),
        ("list", "who asked for what, and how it stands"),
        ("show", "one of them whole, with the change as it was sent"),
    ):
        v = verbs.add_parser(verb, help=said, parents=[session_arg])
        if verb == "ask":
            v.add_argument("paths", nargs="+", metavar="PATH")
        elif verb == "offer":
            v.add_argument("patch", nargs="?", default=None, metavar="ID")
            v.add_argument("--tests", nargs="+", default=None, metavar="PATH",
                           help="the test files that come with it")
        elif verb != "list":
            v.add_argument("patch", metavar="ID")
        if verb in ("ask", "decline"):
            v.add_argument("--why", required=True, metavar="LINE", help="the reason, one line")
        if verb == "apply":
            v.add_argument("--adapted", action="store_true",
                           help="only note that this session made the change in its own words")
        v.set_defaults(func=cmd_session_patch)

    q = session.add_parser(
        "sync", help="rebase this session's branch onto its base and keep account of it",
        parents=[session_arg]
    )
    q.set_defaults(func=cmd_session_sync)

    q = session.add_parser(
        "reap", help="abandon sessions whose worktree and branch are both gone"
    )
    q.add_argument("--dry-run", action="store_true")
    q.set_defaults(func=cmd_session_reap)

    q = session.add_parser(
        "review", help="evaluate the review gates and advance", parents=[session_arg]
    )
    q.add_argument("--force", action="store_true")
    q.add_argument("--reason")
    q.set_defaults(func=cmd_session_review)

    q = session.add_parser("merge", parents=[session_arg])
    q.add_argument(
        "--force",
        action="store_true",
        help="merge despite a refusing gate; the override is recorded",
    )
    q.set_defaults(func=cmd_session_merge)

    q = session.add_parser("push", parents=[session_arg])
    q.add_argument("--remote", default="origin")
    q.add_argument("--force", action="store_true")
    q.set_defaults(func=cmd_session_push)

    q = session.add_parser("teardown", parents=[session_arg])
    q.add_argument("--keep-worktree", action="store_true")
    q.add_argument("--keep-branch", action="store_true")
    q.add_argument(
        "--keep-open",
        action="store_true",
        help="a final landing leaves this Claude window open (ADR-031 D2)",
    )
    q.add_argument(
        "--force",
        action="store_true",
        help="remove a worktree you are standing in, knowing the host has moved",
    )
    q.set_defaults(func=cmd_session_teardown)

    # pipeline
    pipeline = sub.add_parser("pipeline").add_subparsers(dest="sub", required=True)

    q = pipeline.add_parser(
        "ack", help="record a deliberate decision to proceed against an advisory gate",
        parents=[session_arg],
    )
    q.add_argument("rule")
    q.add_argument("--reason", required=True)
    q.set_defaults(func=cmd_pipeline_ack)

    q = pipeline.add_parser(
        "coverage", help="run the configured coverage command and record it",
        parents=[session_arg],
    )
    # Repeatable, as on `pipeline test`, and for the same reason (BUG_031).
    # Runs commands.coverage_one: a scoped figure, recorded as scoped (ADR-010).
    q.add_argument("--selector", action="append")
    q.add_argument(
        "--ecosystem", help="run this declared ecosystem's coverage alone; without it, every one's"
    )
    q.set_defaults(func=cmd_pipeline_coverage)

    q = pipeline.add_parser(
        "receipt",
        help="whether the coverage run on record still vouches for this tree",
        parents=[session_arg],
    )
    q.set_defaults(func=cmd_pipeline_receipt)

    q = pipeline.add_parser("start", parents=[session_arg])
    q.add_argument("--methodology")
    q.add_argument("--task")
    q.set_defaults(func=cmd_pipeline_start)

    pipeline.add_parser("status", parents=[session_arg]).set_defaults(
        func=cmd_pipeline_status
    )

    q = pipeline.add_parser("gates", parents=[session_arg])
    q.add_argument("--state")
    q.set_defaults(func=cmd_pipeline_gates)

    q = pipeline.add_parser("advance", parents=[session_arg])
    q.add_argument("state")
    q.add_argument("--force", action="store_true")
    q.add_argument("--reason")
    q.set_defaults(func=cmd_pipeline_advance)

    q = pipeline.add_parser(
        "test", help="run the configured suite and record it", parents=[session_arg]
    )
    q.add_argument("--phase")
    # Repeatable. Declared without `action="append"`, argparse's documented
    # behaviour for a repeated single-value option applied — the last
    # occurrence silently overwrote the earlier ones, and the run reported a
    # healthy green for a scope nobody asked for (BUG_031). `item new --field`
    # a few lines below has carried the idiom all along.
    q.add_argument("--selector", action="append")
    q.add_argument(
        "--ecosystem", help="run this declared ecosystem's suite alone; without it, every one's"
    )
    q.set_defaults(func=cmd_pipeline_test)

    q = pipeline.add_parser(
        "build", help="run each armed build and record it (ADR-041 D1)",
        parents=[session_arg],
    )
    q.add_argument(
        "--ecosystem", help="run this declared ecosystem's build alone; it must be armed"
    )
    q.set_defaults(func=cmd_pipeline_build)

    q = pipeline.add_parser(
        "lint", help="run each armed lint and record its findings (ADR-041 D5)",
        parents=[session_arg],
    )
    q.add_argument(
        "--ecosystem", help="run this declared ecosystem's lint alone; it must be armed"
    )
    q.set_defaults(func=cmd_pipeline_lint)

    q = pipeline.add_parser(
        "run", help="run a command once no other heavy run is going, and record nothing "
        "(ADR-046 D18)", parents=[session_arg],
    )
    q.add_argument("words", nargs="*", metavar="-- command",
                   help="the command, behind --; no shell reads it")
    q.set_defaults(func=cmd_pipeline_run)

    # the queue (ADR-027 D2)
    queue = sub.add_parser(
        "queue", help="the project's queue of work that runs next"
    ).add_subparsers(dest="sub", required=True)
    q = queue.add_parser(
        "add", help="put a work item id or a label on the queue", parents=[session_arg]
    )
    q.add_argument("ref", nargs="?", default=None,
                   help="a work item id (it must be open) or a free label; with --brief-file it "
                        "may be left out, and is then the first sentence of the words")
    q.add_argument("--brief", default=None,
                   help="the next session's first prompt; one line, privacy-scanned")
    q.add_argument("--brief-file", default=None, metavar="F",
                   help="the task in the user's own words, of several lines if need be, from a "
                        "file (- is stdin); they follow the project's own first prompt "
                        "(ADR-045 I26C)")
    q.add_argument("--next", action="store_true",
                   help="put it before the first queued entry")
    q.add_argument("--after", default=None, metavar="Q<n>",
                   help="put it right behind this queued or started entry, which it then waits on")
    q.add_argument("--at", type=int, default=None,
                   help="the position to put it at, counting from 1 (default: a session's "
                        "entry by rank, a user's at the end)")
    q.add_argument("--priority", default=None, choices=["high", "medium", "low"],
                   help="a session's follow-up ranks as an item of this priority; a free "
                        "label from a session must name it (ADR-031 ruling 9)")
    q.add_argument("--tier", type=int, default=None,
                   help="the tier a session's follow-up ranks in (default: its --serves "
                        "item's, else none: after every tiered item)")
    q.add_argument("--propose", action="store_true",
                   help="offer it only: the oracle never starts it on its own; "
                        "`oracle chain start` does")
    q.add_argument("--project", default=None,
                   help="queue it in another registered project, by its key, root or name")
    q.add_argument("--serves", default=None, metavar="ITEM",
                   help="the open work item this entry serves; the backlog mirror then "
                        "skips that item while the entry is queued or started")
    q.add_argument("--increment", default=None, metavar="REF",
                   help="the decision record's increment this entry carries, "
                        "<record id>#<increment> (ADR-031 D20)")
    parts_help = ("what the work changes: a file, a folder with / at its end, a pattern such as "
                  "src/app/report_*.py, or thing:<name> for something only one task can use")
    unknown_help = "nobody can say what the work changes, or it changes everything; with --why"
    q.add_argument("--parts", action="append", default=None, metavar="PART",
                   help=f"{parts_help}; repeatable, each comma-separated (ADR-046)")
    q.add_argument("--unknown", action="store_true", help=unknown_help)
    q.add_argument("--why", default=None, metavar="LINE",
                   help="with --unknown: the reason, one line")
    q.add_argument("--waits-on", action="append", default=None, metavar="REF",
                   help="an entry (Q<n>, or a range Q<a>-Q<b>) or work item this entry waits "
                        "on; repeatable, each comma-separated (ADR-027 ruling 22)")
    q.add_argument("--retry-of", default=None, metavar="Q<n>",
                   help="a retry of this failed entry of the same ref, with no other retry "
                        "queued or started (ADR-027 ruling 23)")
    q.add_argument("--model", default=None, metavar="MODEL",
                   help="the model the entry's window runs on, the host's own text; at or "
                        "above the user's minimum model it waits for the user's signature "
                        "(ADR-037 D23)")
    q.add_argument("--effort", default=None, metavar="LEVEL",
                   help="how long the agent of the entry's window thinks before it acts, one of "
                        "the host's own levels (default: the project's own)")
    q.add_argument("--methodology", default=None, metavar="LANE",
                   help="the route the entry's pipeline runs on (default: the project's own); one "
                        "with fewer checkpoints needs the user's yes, typed or with --sign "
                        "(ADR-045 I26C)")
    q.add_argument("--sign", action="store_true",
                   help="ask for the user's signature on the route, the model and the effort also "
                        "where the model line would not (ADR-045 I18B)")
    q.add_argument("--by", default=None, metavar="NAME",
                   help="who says yes: the registered signer who signs (default: the only one), "
                        "or at a terminal your name (default: your login's)")
    q.set_defaults(func=cmd_queue_add)
    q = queue.add_parser("wait-on", help="say what a queued entry waits on")
    q.add_argument("entry", help="the entry's id, Q<n>")
    q.add_argument("refs", nargs="*", default=[], metavar="REF",
                   help="entries (Q<n>, Q<a>-Q<b>) and work items; replaces what it waits on")
    q.add_argument("--clear", action="store_true", help="it waits on nothing")
    q.set_defaults(func=cmd_queue_wait_on)
    q = queue.add_parser("parts", help="say what a queued entry's work changes (ADR-046)")
    q.add_argument("entry", help="the entry's id, Q<n>")
    q.add_argument("parts", nargs="*", default=[], metavar="PART",
                   help=f"{parts_help}; replaces the whole list")
    q.add_argument("--unknown", action="store_true", help=unknown_help)
    q.add_argument("--why", default=None, metavar="LINE",
                   help="with --unknown: the reason, one line")
    q.add_argument("--clear", action="store_true", help="forget what it said")
    q.set_defaults(func=cmd_queue_parts)
    q = queue.add_parser(
        "join", help="entries that share most of what they change, as one session (ADR-046)")
    q.add_argument("entries", nargs="*", default=[], metavar="ID",
                   help="the entries to join, Q<n>; without one, those that could be are named")
    q.add_argument("--to", default=None, metavar="SIGNER",
                   help="who signs it on the oracle page, where nobody can be asked at a terminal")
    q.add_argument("--project", default=None, help="a registered project, by its key, root or name")
    q.set_defaults(func=cmd_queue_join)
    q = queue.add_parser("increment",
                         help="say which decision record's increment an entry carries")
    q.add_argument("entry", help="the entry's id, Q<n>")
    q.add_argument("ref", nargs="?", default=None,
                   help="<record id>#<increment>, e.g. DEC_ADR_035#2")
    q.add_argument("--clear", action="store_true", help="it carries no increment")
    q.set_defaults(func=cmd_queue_increment)
    q = queue.add_parser("link", help="say which work item an entry serves")
    q.add_argument("entry", help="the entry's id, Q<n>")
    q.add_argument("item", nargs="?", default=None, help="an open work item id")
    q.add_argument("--clear", action="store_true", help="it serves no work item")
    q.set_defaults(func=cmd_queue_link)
    q = queue.add_parser(
        "mirror", help="put every open backlog item on the queue now, by backlog rank")
    q.add_argument("--project", default=None,
                   help="another registered project's queue, by its key, root or name")
    q.set_defaults(func=cmd_queue_mirror)
    q = queue.add_parser(
        "render", help="render the plan page beside the queue now (ADR-032 D11)")
    q.add_argument("--project", default=None,
                   help="another registered project's plan page, by its key, root or name")
    q.set_defaults(func=cmd_queue_render)
    q = queue.add_parser("list", help="the queue, in order")
    q.add_argument("--project", default=None,
                   help="another registered project's queue, by its key, root or name")
    q.set_defaults(func=cmd_queue_list)
    guard = ("refuse, writing nothing, unless the entry is still queued at this position, "
             "counting from 1 (the phone's confirmed edit)")
    if "queue" not in without:
        from .commands import queue as queue_plugin

        queue_plugin.add_arguments(queue, cmd_queue_verb, retry=cmd_queue_retry,
                                   session=[session_arg])
    q = queue.add_parser(
        "accept", help="turn a queued proposal into an ordinary entry where it stands, so "
                       "the chain runs it in its turn (ADR-043 ruling 6)")
    q.add_argument("entry", help="the proposed entry's id, Q<n>")
    q.add_argument("--if-queued-at", type=int, default=None, metavar="N", help=guard)
    q.set_defaults(func=cmd_queue_accept)
    q = queue.add_parser(
        "done", help="close a queued or started entry as done by the user's ruling: no "
                     "failure, no triage, no retry (ADR-027 ruling 23)")
    q.add_argument("entry", help="the entry's id, Q<n>")
    q.add_argument("--reason", required=True, help="the user's ruling, one line")
    q.add_argument("--if-unchanged", default=None, metavar="DIGEST",
                   help="refuse, writing nothing, unless the queue is still the one this "
                        "digest names (the phone's confirmed edit)")
    q.add_argument("--project", default=None,
                   help="another registered project's queue, by its key, root or name")
    q.set_defaults(func=cmd_queue_done)
    q = queue.add_parser(
        "prune", help="remove the triage entries ADR-027 ruling 9 left, by the user's hand "
                      "(ADR-038 ruling 5)")
    q.add_argument("--triage", action="store_true",
                   help="every entry with triage_of set; one a queued entry waits on is kept")
    q.add_argument("--project", default=None,
                   help="another registered project's queue, by its key, root or name")
    q.set_defaults(func=cmd_queue_prune)
    q = queue.add_parser("move", help="put an entry at another position")
    q.add_argument("entry", help="the entry's id, Q<n>")
    q.add_argument("--to", type=int, required=True, help="its new position, counting from 1")
    q.add_argument("--if-queued-at", type=int, default=None, metavar="N", help=guard)
    q.set_defaults(func=cmd_queue_move)

    # items
    item = sub.add_parser("item").add_subparsers(dest="sub", required=True)

    q = item.add_parser("new")
    q.add_argument("type", choices=["idea", "bug"])
    q.add_argument("--title", required=True, dest="title")
    q.add_argument("--field", action="append")
    q.add_argument("--body")
    q.add_argument("--section", help="file at the end of the section with this title")
    q.add_argument("--after", metavar="ID", help="file directly after this entry")
    q.set_defaults(func=cmd_item_new)

    q = item.add_parser("list")
    q.add_argument("--type", choices=["idea", "bug"])
    q.add_argument("--status")
    q.add_argument("--open", action="store_true")
    q.set_defaults(func=cmd_item_list)

    q = item.add_parser("show")
    q.add_argument("id")
    q.set_defaults(func=cmd_item_show)

    q = item.add_parser("transition")
    q.add_argument("id")
    q.add_argument("status")
    q.add_argument("--reason")
    q.add_argument("--force", action="store_true")
    q.add_argument("--ruling", help="who ruled, and when; needs --evidence")
    q.add_argument(
        "--evidence",
        help="the commit the transition rests on, checked to resolve; "
        "with --ruling, the commit the ruling rests on",
    )
    q.set_defaults(func=cmd_item_transition)

    q = item.add_parser(
        "set",
        help="change an existing item's fields, each change recorded in its history "
        "(ADR-023)",
    )
    q.add_argument("id")
    q.add_argument("--field", action="append", metavar="K=V", help="set K to V")
    q.add_argument(
        "--add", action="append", metavar="K=V",
        help="add V to K's comma-separated list, creating K if absent",
    )
    q.add_argument(
        "--remove", action="append", metavar="K=V",
        help="remove V from K's list; K goes once empty",
    )
    q.add_argument("--unset", action="append", metavar="K", help="drop the field K")
    q.add_argument("--reason", help="why; required, recorded on each row")
    q.add_argument(
        "--evidence", help="the commit the change rests on, checked to resolve"
    )
    q.set_defaults(func=cmd_item_set)

    q = item.add_parser("residue")
    q.add_argument("id")
    q.add_argument("--add")
    q.add_argument("--clear")
    q.set_defaults(func=cmd_item_residue)

    q = item.add_parser(
        "migrate", parents=[session_arg],
        help="move every item, open and closed, into another backend (ADR-018 D14)",
    )
    q.add_argument("--to", required=True, choices=["markdown", "json", "sphinx_needs"])
    q.add_argument(
        "--path",
        help="the target store; for sphinx_needs a page (<name>.rst) or a folder of pages, "
        "default the docs project's folder backlog",
    )
    q.add_argument(
        "--closed-path",
        dest="closed_path",
        help="where items in a terminal state go; without it, every item goes to --path",
    )
    q.add_argument(
        "--from",
        dest="reader",
        default="gfm",
        help="pandoc's reader for Markdown bodies converted to rST (default gfm)",
    )
    q.add_argument("--dry-run", action="store_true", help="migrate and read back; write nothing")
    q.set_defaults(func=cmd_item_migrate)

    # memory
    memory = sub.add_parser("memory").add_subparsers(dest="sub", required=True)
    memory.add_parser("check").set_defaults(func=cmd_memory_check)
    memory.add_parser("index").set_defaults(func=cmd_memory_index)

    q = memory.add_parser("write")
    q.add_argument("name")
    q.add_argument("--type", required=True,
                   choices=["user", "feedback", "project", "reference"])
    q.add_argument("--description", required=True)
    q.add_argument("--body")
    q.add_argument("--body-file")
    q.set_defaults(func=cmd_memory_write)

    # stats
    stats = sub.add_parser(
        "stats", help="what sessions took and what they cost"
    ).add_subparsers(dest="sub", required=True)

    q = stats.add_parser(
        "refresh", help="rebuild the raw store from the host's transcripts"
    )
    q.add_argument(
        "--force",
        action="store_true",
        help="re-parse even where the source has not changed",
    )
    q.set_defaults(func=cmd_stats_refresh)

    q = stats.add_parser("report", help="render the report")
    q.add_argument(
        "--write",
        action="store_true",
        help="write it to the manifest's paths.reports instead of stdout",
    )
    q.set_defaults(func=cmd_stats_report)

    q = stats.add_parser("show", help="one session in full, with its breakdown")
    q.add_argument("session", help="an invariant session name or id")
    q.set_defaults(func=cmd_stats_show)

    q = stats.add_parser(
        "archive",
        help="promote a record to permanent, so it outlives the host's retention",
    )
    q.add_argument("session", help="an invariant session name or id")
    q.set_defaults(func=cmd_stats_archive)

    stats.add_parser(
        "check", help="staleness, unpriced models, and records that are the only copy"
    ).set_defaults(func=cmd_stats_check)

    # sweep (ADR-010)
    sweep = sub.add_parser(
        "sweep", help="the whole suite on a cadence, and what it files"
    ).add_subparsers(dest="sub", required=True)
    q = sweep.add_parser(
        "run",
        help="run the whole suite once from the main checkout, file what is new, "
        "and commit the record",
    )
    q.add_argument(
        "--dry-run",
        action="store_true",
        help="run and diff, but write no record, file nothing and commit nothing",
    )
    q.set_defaults(func=cmd_sweep_run)
    q = sweep.add_parser("status", help="the last sweep, its age and the cadence")
    q.add_argument("--branch", help="whose sweeps (default: the checked-out branch)")
    q.set_defaults(func=cmd_sweep_status)
    q = sweep.add_parser("show", help="one sweep record, the latest by default")
    q.add_argument("record", nargs="?", help="a seq, a record file name, or a head prefix")
    q.add_argument("--branch", help="whose sweeps (default: the checked-out branch)")
    q.set_defaults(func=cmd_sweep_show)

    # guidelines (ADR-012)
    guide = sub.add_parser(
        "guidelines", help="the project's coding guidelines ruleset"
    ).add_subparsers(dest="sub", required=True)
    q = guide.add_parser(
        "render",
        help="write the human checklist from the ruleset, in docs.format",
        parents=[session_arg],
    )
    q.add_argument(
        "--dry-run",
        action="store_true",
        help="render, scan and report what would be written, and write nothing",
    )
    q.add_argument(
        "--insert",
        action="append",
        metavar="BLOCK",
        help="append this managed block to each instruction file that lacks it "
        "(guidelines/index); render never inserts one unasked",
    )
    q.add_argument(
        "--overwrite-local",
        action="store_true",
        help="replace a managed block that was edited by hand, rather than skip it",
    )
    q.set_defaults(func=cmd_guidelines_render)
    q = guide.add_parser(
        "show", help="print the full checklist text from the ruleset, writing nothing",
        parents=[session_arg],
    )
    q.add_argument(
        "--phase",
        metavar="ROLE",
        help="print only the rules a state with this role sees: design, review, "
        "landing or abandon (ADR-012 D7)",
    )
    q.add_argument(
        "--files",
        action="extend",
        nargs="+",
        metavar="PATH",
        help="with --phase, only the rules these files bring into play (repeatable)",
    )
    q.add_argument(
        "--touched",
        action="store_true",
        help="with --phase, add the session's declared plus changed files to --files",
    )
    q.set_defaults(func=cmd_guidelines_show)
    q = guide.add_parser(
        "baseline",
        help="record or prune the ratchet baseline of pattern and boundary findings",
        parents=[session_arg],
    )
    mode = q.add_mutually_exclusive_group(required=True)
    mode.add_argument(
        "--record",
        action="store_true",
        help="scan every tracked file under each rule's applies_to and record its findings",
    )
    mode.add_argument(
        "--prune",
        action="store_true",
        help="recompute the touched files and drop what the change fixed; never adds",
    )
    q.add_argument(
        "--rule",
        action="append",
        metavar="ID",
        help="with --record, replace only this rule's entries (repeatable)",
    )
    q.add_argument(
        "--dry-run",
        action="store_true",
        help="plan, scan and report what would be written, and write nothing",
    )
    q.set_defaults(func=cmd_guidelines_baseline)
    if "guidelines" not in without:
        from .commands import guidelines as guidelines_plugin

        guidelines_plugin.add_arguments(guide, [session_arg], cmd_guidelines_ruling)
        q = guide.add_parser(
            "plugins",
            help="the user's rulings on the plugins map, each confirmed at a terminal (ADR-033)",
        )
        plugin_rulings = q.add_subparsers(dest="plugins_cmd", required=True)
        q = plugin_rulings.add_parser(
            "essential",
            help="mark a plug-in essential with the user's reason, confirmed at a terminal "
            "(ADR-033 D21); an agent proposes this line, the user runs it",
            parents=[session_arg],
        )
        q.add_argument("plugin", help="the plug-in's id in the plugins map")
        q.add_argument("--reason", required=True, help="why it is essential")
        q.add_argument("--by", help="at a terminal, your own name as the one giving the "
                       "ruling; refused on the signing route (ADR-040 D4)")
        q.add_argument("--to", dest="signer", metavar="SIGNER",
                       help="on the signing route, the registered signer asked to sign "
                       "(default: the only one); refused at a terminal (ADR-040 D4)")
        q.set_defaults(func=cmd_guidelines_plugins_essential)
        q = plugin_rulings.add_parser(
            "approve",
            help="approve an external plug-in's declared capabilities, confirmed at a "
            "terminal (ADR-033 D23)",
            parents=[session_arg],
        )
        q.add_argument("plugin", help="the external plug-in's id in the plugins map")
        q.add_argument("--by", help="at a terminal, your own name as the one giving the "
                       "ruling; refused on the signing route (ADR-040 D4)")
        q.add_argument("--to", dest="signer", metavar="SIGNER",
                       help="on the signing route, the registered signer asked to sign "
                       "(default: the only one); refused at a terminal (ADR-040 D4)")
        q.add_argument("--reason", required=True, help="why")
        q.set_defaults(func=cmd_guidelines_plugins_approve)
    q = guide.add_parser(
        "signer",
        help="the signers whose passkeys may sign a ruling on the oracle page (ADR-037)",
    )
    signers = q.add_subparsers(dest="signer_cmd", required=True)
    q = signers.add_parser(
        "add",
        help="add the signer a registration on the oracle page filed, confirmed at a "
        "terminal only (ADR-037 ruling 2)",
    )
    q.add_argument("pending", help="the pending registration's id, as the page shows it")
    q.set_defaults(func=cmd_guidelines_signer_add)
    q = signers.add_parser(
        "list", help="the registered signers, the revoked keys and the pending registrations",
    )
    q.set_defaults(func=cmd_guidelines_signer_list)
    q = signers.add_parser(
        "revoke",
        help="revoke a signer's key, confirmed at a terminal or signed with a key that "
        "stays; it verifies nothing after (ADR-037 ruling 7, ADR-045 I19)",
    )
    q.add_argument("key", help="the key's id, as guidelines signer list shows it")
    q.add_argument("--to", metavar="SIGNER",
                   help="ask this signer on the oracle page instead, with a key that stays "
                   "(ADR-045 I19)")
    q.set_defaults(func=cmd_guidelines_signer_revoke)
    q = guide.add_parser(
        "adopt",
        help="copy invariant's default guidelines into this project, confirmed at a "
        "terminal (ADR-032 D8)",
        parents=[session_arg],
    )
    q.add_argument(
        "--layer", action="append", metavar="ID=GLOB",
        help="fill a layer of the map it adds with a glob (repeatable)",
    )
    q.add_argument(
        "--update", action="append", metavar="ID",
        help="replace an updatable default rule with the shipped one (repeatable)",
    )
    q.add_argument(
        "--dry-run", action="store_true", help="print the plan and write nothing",
    )
    q.add_argument("--to", dest="signer", metavar="SIGNER",
                   help="on the signing route, the registered signer asked to sign "
                   "(default: the only one); refused at a terminal (ADR-040 D4)")
    q.set_defaults(func=cmd_guidelines_adopt)
    q = guide.add_parser(
        "verdict",
        help="submit one cited verdict on a judgement guideline (ADR-012 D5)",
        parents=[session_arg],
    )
    q.add_argument("rule", help="the judgement guideline's id")
    q.add_argument("--status", required=True, choices=("pass", "fail", "na"))
    q.add_argument(
        "--cite",
        action="append",
        nargs=3,
        metavar=("PATH", "FIRST", "LAST"),
        help="a cited line range in a file the change touched (repeatable)",
    )
    q.add_argument(
        "--test",
        action="append",
        metavar="SELECTOR",
        help="a test selector a recorded run in this pipeline named (repeatable)",
    )
    q.add_argument(
        "--na-condition",
        metavar="ID",
        help="with --status na, the id of the rule's claim condition",
    )
    q.add_argument("--note", help="an inert note, capped and privacy-scanned")
    q.set_defaults(func=cmd_guidelines_verdict)
    verdicts = guide.add_parser(
        "verdicts", help="verdicts on judgement guidelines, in bulk"
    ).add_subparsers(dest="verdicts_sub", required=True)
    q = verdicts.add_parser(
        "submit",
        help="submit a JSON list of verdicts; one invalid entry refuses the whole file",
        parents=[session_arg],
    )
    q.add_argument("file", help="a JSON file holding a list of verdict objects")
    q.set_defaults(func=cmd_guidelines_verdicts_submit)
    q = verdicts.add_parser(
        "overturn",
        help="the user's overturn of the latest verdict on a rule in a session: before its "
        "merge the user's fail, after its landing a follow-up queued at the head "
        "(ADR-040 D9)",
    )
    q.add_argument("session", help="the session's id, as the review card names it")
    q.add_argument("rule", help="the judgement guideline whose latest verdict is overturned")
    q.add_argument("--note", required=True,
                   help="why, for the session: one line of 1 to 280 characters, "
                   "privacy-scanned")
    q.set_defaults(func=cmd_guidelines_verdicts_overturn)
    q = verdicts.add_parser(
        "show",
        help="show how each judgement guideline the change owes a verdict stands, "
        "as guidelines.verdicts_complete sees it; writes nothing",
        parents=[session_arg],
    )
    q.set_defaults(func=cmd_guidelines_verdicts_show)

    # a project's own steps (ADR-021)
    q = sub.add_parser("step").add_subparsers(dest="sub", required=True)
    r = q.add_parser(
        "run", help="run one of the project's steps and record it", parents=[session_arg]
    )
    r.add_argument("name")
    r.set_defaults(func=cmd_step_run)
    q.add_parser(
        "list", help="each step, its point, its level, its last outcome and debts"
    ).set_defaults(func=cmd_step_list)

    # rules / checks
    q = sub.add_parser("rules").add_subparsers(dest="sub", required=True)
    q.add_parser("list").set_defaults(func=cmd_rules_list)
    r = q.add_parser(
        "loosen",
        help="lower a built-in rule and record the user's ruling for it, "
        "confirmed at a terminal (ADR-021 D7)",
    )
    r.add_argument("key", help="a rule id, 'profile', or 'machine.<name>'")
    r.add_argument("--to", help="the level, or for 'profile' the profile; none for a machine")
    r.add_argument("--by", required=True, help="who gives the ruling")
    r.add_argument("--reason", required=True, help="why the rule is loosened")
    r.set_defaults(func=cmd_rules_loosen)
    q.add_parser(
        "carry-over",
        help="record a ruling for each loosening the configuration already has, "
        "confirmed at a terminal (ADR-021 D8)",
    ).set_defaults(func=cmd_rules_carry_over)

    q = sub.add_parser("check", parents=[session_arg])
    q.add_argument("rules", nargs="*")
    q.set_defaults(func=cmd_check)

    q = sub.add_parser("privacy").add_subparsers(dest="sub", required=True)
    r = q.add_parser("scan")
    r.add_argument("paths", nargs="+")
    r.add_argument("--reveal", action="store_true",
                   help="print raw matches (for a terminal, never for a file)")
    r.set_defaults(func=cmd_privacy_scan)

    # state
    state = sub.add_parser("state").add_subparsers(dest="sub", required=True)
    q = state.add_parser("show")
    q.add_argument("--session")
    q.set_defaults(func=cmd_state_show)

    q = state.add_parser("repair")
    q.add_argument("--dry-run", action="store_true")
    q.set_defaults(func=cmd_state_repair)

    # oracle
    oracle = sub.add_parser(
        "oracle", help="the machine-wide view of every invariant project"
    ).add_subparsers(dest="sub", required=True)
    projects = oracle.add_parser(
        "projects", help="the user-level index of registered projects"
    ).add_subparsers(dest="action", required=True)
    projects.add_parser("list", help="every registered project").set_defaults(
        func=cmd_oracle_projects_list
    )
    q = projects.add_parser(
        "add", help="register a project by hand (init and session start do it too)"
    )
    q.add_argument("path", nargs="?", help="a directory inside the project (default: here)")
    q.set_defaults(func=cmd_oracle_projects_add)
    q = projects.add_parser(
        "remove",
        help="drop a project from the index; refused when nothing matches",
    )
    q.add_argument("key", help="its state-root key, its root, or its name")
    q.set_defaults(func=cmd_oracle_projects_remove)
    q = projects.add_parser(
        "prune", help="drop every project whose root no longer has a manifest"
    )
    q.add_argument("--dry-run", action="store_true")
    q.set_defaults(func=cmd_oracle_projects_prune)
    q = oracle.add_parser(
        "list", help="every live session in every project, and its next step"
    )
    q.add_argument("--project", help="one project, by its key, root or name")
    q.set_defaults(func=cmd_oracle_list)
    q = oracle.add_parser(
        "watch",
        help="scan every few seconds, write the snapshot, alert once per rising edge",
    )
    q.add_argument("--once", action="store_true", help="one tick, then exit")
    q.add_argument("--interval", type=float, default=5.0, help="seconds between ticks")
    q.add_argument(
        "--stuck-minutes", type=float, default=20.0,
        help="a running turn silent this long is stuck",
    )
    q.add_argument(
        "--no-notify", action="store_true",
        help="post nothing; new alerts stay owed to a watcher that does",
    )
    q.add_argument(
        "--no-chain", action="store_true",
        help="start nothing: leave every project's chain to another watcher (ADR-027)",
    )
    q.set_defaults(func=cmd_oracle_watch)
    q = oracle.add_parser(
        "tui", help="the live dashboard; every action is confirmed first, n starts a new "
                    "session (needs invariant[oracle])"
    )
    q.set_defaults(func=cmd_oracle_tui)
    q = oracle.add_parser(
        "close-host",
        help="end a leftover Claude window, then close its Terminal tab; checks every fact "
             "again first",
    )
    q.add_argument("host_id", nargs="?", default=None,
                   help="the Claude session id of the window")
    q.add_argument("--session", default=None, metavar="ID",
                   help="close the window of this live session instead; it stays, unfinished "
                        "(asked for by the user alone)")
    q.add_argument("--pid", type=int, default=None, help="its process id, as confirmed")
    q.add_argument("--start", default=None,
                   help="its process start token, as confirmed; a reused pid differs")
    q.add_argument("--tty", default=None,
                   help="the terminal it runs on, as confirmed (ttysNNN); omit for none")
    q.set_defaults(func=cmd_oracle_close_host)
    q = oracle.add_parser(
        "attach",
        help="open a Terminal window attached to a session invariant launched in tmux; "
             "closing it only detaches",
    )
    q.add_argument("target",
                   help="a live session, by its id or name, or a Claude window, by its host "
                        "session id")
    q.set_defaults(func=cmd_oracle_attach)
    q = oracle.add_parser(
        "start-session",
        help="open a new Claude window, Remote Control on, in a registered project",
    )
    q.add_argument("project", help="a registered project, by its key, root or name")
    q.add_argument("--prompt", default=None, help="the new session's first prompt")
    q.add_argument("--prompt-file", default=None, metavar="FILE",
                   help="read the first prompt from FILE instead, so that it is no argument of "
                        "this command; its line breaks are kept, and private text is refused")
    q.add_argument("--name", default=None,
                   help="the label after the project in the session name "
                        "(default: MMDD-HHMM)")
    q.add_argument("--if-named", default=None, metavar="NAME",
                   help="open it only if NAME is the name it gets, else refuse (exit 1)")
    q.add_argument("--model", default=None,
                   help="the model the window runs on (default: host.window_model, "
                        "else the host's own default); a forbidden one is refused")
    q.add_argument("--effort", default=None,
                   help="the effort level the window runs at (default: "
                        "host.window_effort, else the host's own default); one the "
                        "host does not know is refused")
    q.add_argument("--sign", action="store_true",
                   help="ask for your signature on the oracle page before it opens, whatever "
                        "the model")
    q.add_argument("--by", default=None, metavar="SIGNER",
                   help="with --sign, the registered signer who signs (default: the only one)")
    q.add_argument("--dry-run", action="store_true",
                   help="print the command and the facts; launch nothing")
    q.set_defaults(func=cmd_oracle_start_session)
    q = oracle.add_parser(
        "next",
        help="what the oracle would start next in a project, and why; starts nothing",
    )
    q.add_argument("project", help="a registered project, by its key, root or name")
    q.set_defaults(func=cmd_oracle_next)
    chain_cmd = oracle.add_parser(
        "chain", help="the oracle's chain of sessions: status, pause, resume, start (ADR-027)"
    ).add_subparsers(dest="action", required=True)
    q = chain_cmd.add_parser("status", help="each project's chain, the starts and the caps")
    q.add_argument("project", nargs="?", default=None,
                   help="one registered project, by its key, root or name")
    q.set_defaults(func=cmd_oracle_chain_status)
    q = chain_cmd.add_parser(
        "parallel", help="run a project's queued entries side by side for one batch (ADR-046)")
    q.add_argument("project", help="a registered project, by its key, root or name")
    q.add_argument("--entries", action="append", metavar="Q<n>,...", default=None,
                   help="the entries of the batch, ranges too (default: every one queued now)")
    q.add_argument("--limit", type=int, default=None, metavar="N",
                   help="how many run at once (default 4); with a batch on, its new limit")
    q.add_argument("--add", action="append", metavar="Q<n>", default=None,
                   help="take further entries into the batch that is on")
    q.add_argument("--off", action="store_true",
                   help="start nothing new; what runs goes on until it has landed")
    q.add_argument("--to", default=None, metavar="SIGNER",
                   help="who signs it on the oracle page, where nobody can be asked at a terminal")
    q.add_argument("--dry-run", action="store_true", help="show the plan; change nothing")
    q.set_defaults(func=cmd_oracle_chain_parallel)
    q = chain_cmd.add_parser("pause", help="start nothing more in a project until resume")
    q.add_argument("project", help="a registered project, by its key, root or name")
    q.add_argument("--reason", default=None, help="one line saying why")
    q.set_defaults(func=cmd_oracle_chain_pause)
    q = chain_cmd.add_parser("resume", help="lift a project's pause; nothing is retried")
    q.add_argument("project", help="a registered project, by its key, root or name")
    q.set_defaults(func=cmd_oracle_chain_resume)
    q = chain_cmd.add_parser(
        "start", help="start the project's next work now, as you: accepts a proposal")
    q.add_argument("project", help="a registered project, by its key, root or name")
    which = q.add_mutually_exclusive_group()
    which.add_argument("--entry", default=None, help="the queue entry to start, Q<n>")
    which.add_argument("--item", default=None,
                       help="a ready backlog item no queue entry names, by its id: a "
                            "backlog proposal")
    q.set_defaults(func=cmd_oracle_chain_start)
    q = chain_cmd.add_parser(
        "greenlight",
        help="let the chain go ahead while the plan's weekly usage cannot be read, until "
        "a fresh reading arrives (ADR-027 ruling 10)")
    q.set_defaults(func=cmd_oracle_chain_greenlight)
    q = chain_cmd.add_parser(
        "yield",
        help="put a chained start whose session did no work back on the queue, closing "
             "its window; no failure, no triage (ADR-027 ruling 23)")
    q.add_argument("project", help="a registered project, by its key, root or name")
    q.add_argument("--entry", default=None, metavar="Q<n>",
                   help="the start to put back, by its entry; needed when the chain "
                        "follows more than one")
    q.add_argument("--to", type=int, default=None, metavar="N",
                   help="the position to put it at, counting from 1 (default: where it "
                        "stands)")
    q.set_defaults(func=cmd_oracle_chain_yield)
    q = oracle.add_parser("notify-test", help="post one notification, to check delivery")
    q.set_defaults(func=cmd_oracle_notify_test)
    q = oracle.add_parser(
        "install", help="install the LaunchAgent that keeps `oracle watch` running"
    )
    q.add_argument("--dry-run", action="store_true",
                   help="print the plist and the launchctl calls; change nothing")
    q.add_argument("--interval", type=float, default=None,
                   help="seconds between ticks (default 5)")
    q.add_argument("--web", action="store_true",
                   help="install the web page's agent instead: `oracle web --wait`, always on")
    q.add_argument("--port", type=int, default=None,
                   help="with --web, the port the page serves on (default 7341)")
    q.set_defaults(func=cmd_oracle_install)
    q = oracle.add_parser("uninstall", help="unload the LaunchAgents and remove their plists")
    q.add_argument("--dry-run", action="store_true",
                   help="print the launchctl calls; change nothing")
    q.add_argument("--web", action="store_true",
                   help="remove the web page's agent only; the watcher stays")
    q.set_defaults(func=cmd_oracle_uninstall)
    q = oracle.add_parser(
        "status", help="is the agent loaded, and how old is the watcher's snapshot"
    )
    q.set_defaults(func=cmd_oracle_status)
    web = oracle.add_parser(
        "web",
        help="serve the dashboard to paired devices on this Mac's Tailscale address",
    )
    web.add_argument("--port", type=int, default=7341)
    web.add_argument(
        "--allow-loopback", action="store_true",
        help="with no Tailscale address, serve on 127.0.0.1 for a test on this Mac",
    )
    web.add_argument(
        "--wait", action="store_true",
        help="wait for a Tailscale address instead of refusing, and follow it (the agent's mode)",
    )
    web.set_defaults(func=cmd_oracle_web)
    web_actions = web.add_subparsers(dest="web_action")
    q = web_actions.add_parser("pair", help="a one-time code that pairs one device")
    q.add_argument("--name", default=None,
                   help="what to call the device (default: what its browser says it is)")
    q.add_argument("--ttl", type=float, default=300.0, help="seconds the code lives")
    q.add_argument("--port", type=int, default=None,
                   help="the port the link names (default: the one the page serves on)")
    q.add_argument("--allow-loopback", action="store_true",
                   help="with no Tailscale address, link 127.0.0.1")
    q.add_argument("--to", default=None, metavar="SIGNER",
                   help="ask this signer on the oracle page first; the code is made once it "
                        "is signed")
    q.set_defaults(func=cmd_oracle_web_pair)
    web_actions.add_parser("devices", help="the paired devices").set_defaults(
        func=cmd_oracle_web_devices
    )
    q = web_actions.add_parser("revoke", help="forget one paired device")
    q.add_argument("id", help="its id, from 'oracle web devices'")
    q.set_defaults(func=cmd_oracle_web_revoke)
    q = web_actions.add_parser(
        "rules", help="every 'always allow' given from a phone (ADR-029 increment 6)")
    q.set_defaults(func=cmd_oracle_web_rules)
    rule_actions = q.add_subparsers(dest="rules_action")
    q = rule_actions.add_parser(
        "remove", help="take one phone rule out of the Claude settings it is in")
    q.add_argument("id", help="its id, from 'oracle web rules'")
    q.set_defaults(func=cmd_oracle_web_rules_remove)

    speech = oracle.add_parser(
        "speech", help="what writes a spoken answer down on this Mac, an optional extra "
                       "(ADR-045 increment 11)"
    ).add_subparsers(dest="speech_action", required=True)
    q = speech.add_parser(
        "install", help="fetch the program and one model, after asking at a terminal")
    q.add_argument("--model", choices=("turbo", "small"), default=None,
                   help="the large model, or the small one, which is faster and hears a little "
                        "less well (default: what suits this Mac's chip)")
    q.set_defaults(func=cmd_oracle_speech_install)
    speech.add_parser("status", help="whether it is installed, and where").set_defaults(
        func=cmd_oracle_speech_status)
    speech.add_parser(
        "remove", help="delete what was installed, after asking at a terminal").set_defaults(
        func=cmd_oracle_speech_remove)

    notes = oracle.add_parser(
        "notes", help="what your user left on the documents, for the agent that sorts it "
                      "(ADR-045 increment 24)"
    ).add_subparsers(dest="notes_action", required=True)
    q = notes.add_parser("list",
                         help="every note that is not sorted yet; writes nothing")
    q.add_argument("--project", metavar="NAME", default=None,
                   help="a registered project, by its key, root or name (default: this one)")
    q.set_defaults(func=cmd_oracle_notes)
    q = notes.add_parser("sorted",
                         help="what came of one note; its item then gets its place on the line")
    q.add_argument("note", metavar="ID", help="the note's id, from 'oracle notes list'")
    came = q.add_mutually_exclusive_group(required=True)
    came.add_argument("--item", metavar="ITEM", default=None,
                      help="the item that was filed for it")
    came.add_argument("--covered-by", metavar="ITEM", default=None,
                      help="an item that was there already and covers it")
    came.add_argument("--nothing", metavar="WHY", default=None,
                      help="no item came of it: why, in one sentence your user reads")
    q.add_argument("--project", metavar="NAME", default=None,
                   help="a registered project, by its key, root or name (default: this one)")
    q.set_defaults(func=cmd_oracle_notes)

    p = sub.add_parser(
        "ask", help="ask your user a question, whole, and wait for the answer (ADR-045)")
    if "ask" not in without:
        from .commands import ask as ask_plugin

        ask_plugin.add_arguments(p, cmd_ask, [session_arg])

    hooks = sub.add_parser("hooks").add_subparsers(dest="sub", required=True)
    q = hooks.add_parser("install")
    q.set_defaults(func=cmd_hooks_install)
    q = hooks.add_parser(
        "statusline",
        help="set Claude Code's status line to record the plan's usage for the oracle; "
        "an existing status line is never replaced (ADR-027 ruling 10)",
    )
    q.set_defaults(func=cmd_hooks_statusline)

    # host bridge
    q = sub.add_parser("hook")
    q.add_argument("event")
    q.set_defaults(func=cmd_hook)

    q = sub.add_parser(
        "override",
        help="pass a rule that fires at a hook, or one guideline at the next "
        "advance, once, with the decision recorded",
        parents=[session_arg],
    )
    q.add_argument("rule", help="a rule id, or a guideline id from the ruleset")
    q.add_argument("--reason", help="required unless --clear")
    q.add_argument(
        "--by",
        help="who grants it; required, at a terminal, for a guideline marked "
        "owner: user (ADR-032 D7), and refused on the signing route (ADR-040 D4)",
    )
    q.add_argument("--to", dest="signer", metavar="SIGNER",
                   help="on the signing route, the registered signer asked to sign "
                   "(default: the only one); refused at a terminal (ADR-040 D4)")
    q.add_argument(
        "--calls", type=int, default=1,
        help="how many calls it covers; a guideline grant covers one",
    )
    q.add_argument("--clear", action="store_true", help="withdraw an unspent grant")
    q.set_defaults(func=cmd_override)

    q = sub.add_parser(
        "standdown",
        help="hold every gate for an interval, reversibly, with the hold recorded",
        parents=[session_arg],
    )
    q.add_argument("--reason", help="required unless --clear")
    q.add_argument(
        "--until",
        choices=("pipeline", "session"),
        default="pipeline",
        help="what lifts it; the default is the shortest scope that is useful",
    )
    q.add_argument(
        "--include",
        action="append",
        help="fold a held-out rule in; repeatable (privacy.clean is the only one)",
    )
    q.add_argument("--clear", action="store_true", help="lift it now")
    q.set_defaults(func=cmd_standdown)

    q = sub.add_parser("context", parents=[session_arg])
    q.set_defaults(func=cmd_context)

    if isinstance(sub, _LeftOut) and sub.unregistered():
        raise ValueError(
            f"no command group is registered as {', '.join(sub.unregistered())}, "
            f"so it cannot be left out"
        )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except InvariantError as exc:
        print(f"invariant: {exc}", file=sys.stderr)
        return exc.exit_code
    except KeyboardInterrupt:
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
