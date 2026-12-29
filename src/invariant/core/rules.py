"""The rule registry.

A rule is a function over a :class:`RuleContext` returning a :class:`Verdict`.
Rules do not know their own enforcement level: level is applied to the verdict
afterwards, from the manifest. That separation is what lets a project retune
policy without forking the library, and it is why the same rule can block in
one project and advise in another with no code change.

Rules read **recorded evidence** rather than re-deriving facts. "Did the test
suite run and fail before the fix" is answered from what the pipeline recorded
when the suite actually ran, not from a fresh guess. A gate that re-derives is
a gate that can be satisfied by accident.
"""

from __future__ import annotations

import codecs
import fnmatch
import functools
import hashlib
import os
import posixpath
import re
import shlex
import time
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, field, replace
from difflib import get_close_matches
from pathlib import Path, PurePosixPath
from typing import Any

import yaml

from ..adapters import Adapter, get_adapter
from ..adapters.base import Reference
from . import (
    accepted,
    doclock,
    git,
    pagecheck,
    routes,
    settings_edit,
    settings_landing,
    settings_lines,
    shell,
    signing,
    signingstore,
    storescan,
)
from . import builds as builds_reader
from . import dialogs as dialogs_reader
from . import findings as findings_reader
from . import guidelines as guidelines_reader
from . import heavycommands as heavy_reader
from . import home as home_reader
from . import kills as kills_reader
from . import levels as levels_reader
from . import lints as lints_reader
from . import pages as pages_reader
from . import plan as plan_reader
from . import questions as questions_reader
from . import queue as queue_reader
from . import rulings as rulings_reader
from . import sharing as sharing_reader
from . import steps as steps_reader
from . import suites as suites_reader
from . import sweep as sweep_reader
from . import verdicts as verdicts_reader
from .docformat import rst_directives, rst_increments
from .errors import InvariantError, ManifestError, StateError
from .items import backend_for
from .machines import (
    ABANDON_ROLE,
    DESIGN_ROLE,
    LANDING_ROLE,
    OVER_STATES,
    build_states,
    entered_build,
    load_item_machine,
    load_pipeline_machine,
    load_session_machine,
)
from .manifest import (
    MANIFEST_RELPATH,
    RECORD_PATH_KEYS,
    Level,
    Manifest,
    ManifestLocation,
    glob_matches,
    project_relative,
)
from .modelline import forbidden_entry
from .privacy import EXEMPTION_MARKER, AttributionTrailer, PrivacyScanner
from .questionstore import question_store
from .routes import Against, Place, Plugin, Refusal, Returns, Stopped
from .store import JsonStore

EDIT_TOOLS = {"Edit", "Write", "MultiEdit", "NotebookEdit"}

#: Tools whose invocation means "a subagent ran". The host records one as
#: pipeline evidence at PostToolUse, and ``agents.gated_dispatch_has_pipeline``
#: reads one at PreToolUse. Both hooks ask the same question, so it is answered
#: here, beside ``EDIT_TOOLS``, rather than once in each.
AGENT_TOOLS = frozenset({"Task", "Agent"})

#: The roles an ``agents.*_ran`` gate reads, and the gate that reads each one.
#: A role absent from here is ungated: an agent configured for it is evidence
#: for nothing, so dispatching one without a pipeline loses nothing.
GATED_ROLES = {
    "design": "agents.design_agent_ran",
    "review": "agents.review_agent_ran",
    # ADR-040 D6: where a judge records the verdicts, the review agent lands.
    "judge": "agents.judge_agent_ran",
}

#: The normalised hook-payload keys layers above ``hosts/`` are permitted to
#: read. This is the whole contract, and it lives here because ``hosts/``
#: implement the protocols ``core/`` defines.
#:
#: ``overview.md`` used to state a stronger rule — "Nothing above ``hosts/`` is
#: aware of hook schemas" — which the code had already departed from, and which
#: BUG_010's fix then came to DEPEND on departing from: attributing a hook's
#: evidence to the right project needs the path the call itself names, and that
#: is in the payload. A rule the codebase does not keep is worse than a weaker
#: one it does, because a reader enforcing it would "correct" the working fix
#: by reverting it (BUG_022).
#:
#: So the seam is drawn where the code actually holds it: hosts own the hook
#: PROTOCOL — wire format, response shape, settings wiring — and hand upward a
#: dict spelled in these keys. Nothing above reads anything else, and a host
#: adapter for a different agent host has an explicit normalisation obligation
#: rather than an implied one. Widening this tuple is a decision about the
#: layer contract, not a convenience.
#:
#: ``agent_type`` is the newest member and the one that widened the contract
#: deliberately. A dispatch is recorded from the PARENT's tool call, which
#: happens before a subagent that starts its own session and pipeline has
#: either — so the design agent that CREATED a pipeline could never be evidence
#: for that pipeline's design gate (BUG_028). Claude Code puts the acting
#: agent's type on every hook payload it sends, including the ones the subagent
#: itself makes, so the actor can be recorded where the dispatch cannot. A host
#: that cannot say who is acting simply omits the key and loses only that
#: route.
NORMALISED_PAYLOAD_KEYS = (
    "tool_name",
    "tool_input",
    "tool_input.file_path",
    "tool_input.notebook_path",
    "agent_type",
    "stop_hook_active",
    "tool_input.subagent_type",
    "tool_input.prompt",
    "tool_input.command",
)
#: ``tool_input.command`` is the third widening (ADR-010 D5). It was already
#: read above ``hosts/`` — ``privacy.clean`` finds a ``git commit`` in it —
#: and ``sweep.no_full_run`` reads it to find a full run of the configured
#: suite made through the shell. The list now says so.
#: ``session.no_machine_wide_kill`` (ADR-042 D13) and
#: ``session.heavy_run_in_turn`` (ADR-046 D18) read it too.
#: ``tool_input.subagent_type`` and ``tool_input.prompt`` joined together
#: (IDEA_020). The first is which agent a dispatch names. The host read it
#: already, but a warning before a gated dispatch is a rule so a project can
#: retune it, and a rule reads only this contract. The second was already
#: read above ``hosts/``: ``Context.resolution_for_payload`` finds the worktree
#: a dispatch's brief names, and this list did not say so.

#: The terminal state that means "gave up", as opposed to "finished".
#:
#: Every shipped machine spells it this way. It is named rather than derived
#: because a machine records only THAT a state is terminal, not whether
#: arriving there was the point — and a rule about unfinished work has to tell
#: those apart.
ABANDONED = "abandoned"


def _terminal_states(loader, manifest, machine_id: str | None = None) -> frozenset[str] | None:
    """A machine's terminal states, read from the machine itself.

    Copying the list into this module would let the two drift, and the copy
    would be the one nobody updates when a machine gains a state.

    ``None`` means the machine could not be loaded — a configuration error,
    not an empty answer. This used to return ``frozenset()``, which callers
    read as "no state is terminal": every state looked mid-flight, and the
    rules asking went silent exactly when the configuration was broken
    (AUD-08). A caller must fail on ``None``, not relax.

    ``machine_id`` pins the load to a specific machine where the caller has
    one recorded — a pipeline's persisted methodology (AUD-02/03).
    """
    try:
        machine = loader(manifest, machine_id) if machine_id else loader(manifest)
        return machine.terminal
    except InvariantError:
        return None


# -- result types ------------------------------------------------------


@dataclass(frozen=True)
class Verdict:
    ok: bool
    message: str = ""
    detail: str = ""
    fixes: tuple[str, ...] = ()
    #: True when the rule does not apply here at all. Distinct from a pass:
    #: "nothing to check" and "checked and clean" are different facts, and
    #: conflating them is how a gate comes to look green while inert.
    skipped: bool = False
    #: The records a rule computed, in ADR-012 D5's shape, for a rule that
    #: has them (``guidelines.mechanical_clean``). ``None`` for every other
    #: rule, so a payload carries the key only where it means something.
    #: Printed (DN-16), and kept only in a landing's guidelines record
    #: (A4.6, DN-7).
    findings: tuple[Mapping[str, Any], ...] | None = None
    #: Each guideline a live grant passed in this evaluation where it would
    #: otherwise have failed the gate, with what it would have failed on
    #: (ADR-012 ruling 4). Set by the two guideline family gates only, and
    #: read by the delivery surface that spends the grant.
    overridden: tuple[tuple[str, str], ...] = ()
    #: Each owed judgement rule's standing as plain data
    #: (``core/verdicts.Standing.record``), for ``guidelines.verdicts_complete``
    #: when it judged standings; ``None`` for every other rule and outcome.
    #: Kept in a landing's guidelines record (A4.6, DN-7).
    standings: tuple[Mapping[str, Any], ...] | None = None
    #: The ruleset digest a guideline family gate judged against, when it
    #: judged at all: the tree's for ``mechanical_clean``, the pin (or the
    #: tree's, with no pin) for ``verdicts_complete``.
    ruleset: str | None = None
    #: Every live grant a guideline family gate read, as (guideline, reason),
    #: in grant order, used or not; what :func:`grant_outcomes` reads for a
    #: grant that passed nothing.
    grants: tuple[tuple[str, str], ...] = ()
    #: The least level a failure is delivered at, whatever level the gate is
    #: configured at; ``None`` for the configured level alone. Set only where a
    #: user ruling makes a failure stop the work in every profile: work done
    #: on a forbidden model (DEC_ADR_030_D5). A gate the project turned off is
    #: still off, because then nothing is evaluated at all.
    floor: Level | None = None
    #: The rules this failure rests on, each with what stands against it and
    #: where (ADR-044 I1): what ``core/blocked`` shows the ways past a block
    #: from. Set by the guideline family gates alone.
    stopped: tuple[Stopped, ...] = ()

    @classmethod
    def clean(cls, message: str = "", detail: str = "") -> Verdict:
        return cls(ok=True, message=message, detail=detail)

    @classmethod
    def fail(
        cls, message: str, detail: str = "", fixes: Iterable[str] = ()
    ) -> Verdict:
        return cls(ok=False, message=message, detail=detail, fixes=tuple(fixes))

    @classmethod
    def na(cls, message: str = "not applicable here", detail: str = "") -> Verdict:
        return cls(ok=True, message=message, detail=detail, skipped=True)


@dataclass(frozen=True)
class RuleSpec:
    id: str
    summary: str
    #: What must hold, in plain words: how a surface names the rule (ADR-044 D3).
    title: str
    #: Whether what it lets through comes back.
    returns: Returns
    events: tuple[str, ...]
    fn: Callable[[RuleContext], Verdict]


#: How each level prints when it is the part that decides whether work stops.
#: `block` shouts because it ends the turn; `ask` does not, because the answer
#: is a question the reader is about to be asked rather than a refusal.
_MARKER = {
    Level.BLOCK: "BLOCK",
    Level.ASK: "ask",
    Level.WARN: "warn",
    Level.OFF: "off",
}


@dataclass(frozen=True)
class Evaluated:
    rule_id: str
    level: Level
    verdict: Verdict

    @property
    def blocks(self) -> bool:
        """Work stops here unless something deliberate intervenes.

        ``ask`` counts. It is a softer DELIVERY, not a softer verdict: at
        ``pre-tool-use`` the host routes the call to a human, and at every
        other surface there is no human in that loop, so the fail-closed
        answer is the only honest one. Callers that can actually ask somebody
        separate the two with :attr:`asks`; everyone else treats an
        unanswered ask as a stop (AUTH-01).
        """
        return (
            self.level in (Level.BLOCK, Level.ASK)
            and not self.verdict.ok
            and not self.verdict.skipped
        )

    @property
    def asks(self) -> bool:
        """This verdict stops the work, and a human may release it in band."""
        return (
            self.level is Level.ASK
            and not self.verdict.ok
            and not self.verdict.skipped
        )

    @property
    def warns(self) -> bool:
        return (
            self.level is Level.WARN
            and not self.verdict.ok
            and not self.verdict.skipped
        )

    @property
    def skipped_blocking(self) -> bool:
        """A gate the project chose to ENFORCE did not run.

        `Verdict.skipped` is a property of the rule's reasoning and carries no
        level, so on its own it cannot separate "an advisory gate did not
        apply" from "a gate this project blocks on did not apply". Only the
        second is worth a reader's attention on the default path, and the
        delivery layer is the one that owns that distinction. ``ask`` is an
        enforced level by the same test — a rule the project asks about going
        inert is news for the same reason.
        """
        return self.level in (Level.BLOCK, Level.ASK) and self.verdict.skipped

    def render(self) -> str:
        """One line per verdict, led by what HAPPENED.

        The marker used to be the rule's configured *level*, so a passing rule
        in a strict project rendered as ``[BLOCK] coverage.meets_floor: all 3
        file(s) at or above 90%`` — a pass that reads as a failure at a glance,
        and was misread as one. The level is a property of the rule; the
        verdict is what the reader came for. The level still leads on a
        failure, where it is the part that decides whether work stops.
        """
        if self.verdict.skipped:
            # The level rides along on a blocking skip for the same reason it
            # leads on a failure: it is the part that tells the reader whether
            # something they rely on just stopped applying.
            marker = f"skip:{_MARKER[self.level]}" if self.skipped_blocking else "skip"
        elif self.verdict.ok:
            marker = "ok"
        else:
            marker = _MARKER[self.level]
        lines = [f"[{marker}] {self.rule_id}: {self.verdict.message}"]
        if self.verdict.detail:
            lines.append(f"        {self.verdict.detail}")
        for fix in self.verdict.fixes:
            lines.append(f"        try: {fix}")
        return "\n".join(lines)


#: The evidence key holding the audit record (ADR-012 D1 item 2, the A7 ruling
#: 10). Which adapter saw which subagent, and what model it ran on. Written by a
#: host through ``PipelineDomain.record_audit`` and read by ``pipeline status``.
AUDIT_KEY = "audit"


def _without_audit(pipeline: dict | None) -> dict | None:
    """``pipeline`` with no audit record, leaving the caller's dict as it was.

    A record without one comes back as the same object, so this costs nothing
    on the common path and no caller holds a copy it did not expect.
    """
    if not pipeline:
        return pipeline
    evidence = pipeline.get("evidence")
    if not isinstance(evidence, dict) or AUDIT_KEY not in evidence:
        return pipeline
    return {
        **pipeline,
        "evidence": {key: value for key, value in evidence.items() if key != AUDIT_KEY},
    }


def _forbidden_runs(pipeline: dict | None, entries: Sequence[str]) -> dict[str, str]:
    """Each audited agent the configured list forbids, with the value that matched.

    The audit's one reader on the way into a rule (DEC_ADR_030_D4), called
    before ``_without_audit`` removes the record. An agent is judged on every
    model observed for it in this pipeline, else on the model it was asked to
    run on, else not at all: a host that reports no model is never refused.
    Any shape this does not expect reads as no fact, and an empty list
    forbids nothing.
    """
    if not entries or not pipeline:
        return {}
    evidence = pipeline.get("evidence")
    audit = evidence.get(AUDIT_KEY) if isinstance(evidence, dict) else None
    agents = audit.get("agents") if isinstance(audit, dict) else None
    if not isinstance(agents, dict):
        return {}
    found: dict[str, str] = {}
    for name, entry in agents.items():
        if not isinstance(name, str) or not isinstance(entry, dict):
            continue
        observed = entry.get("models")
        values = [m for m in observed if isinstance(m, str) and m] if isinstance(
            observed, list) else []
        for value in values or [entry.get("asked")]:
            if forbidden_entry(value, entries) is not None:
                found[name] = value
                break
    return found


def _asks_nothing(_given: Mapping[str, Any]) -> Sequence[dialogs_reader.Asked]:
    """A host that cannot say what a call of its question tool asks."""
    return ()


def _nowhere_else(_question: questions_reader.Question) -> bool:
    """Nobody knows of another conversation that asks it."""
    return False


def _stays_open() -> bool:
    """Nobody knows of a way to close a dialog of this window."""
    return False


@dataclass(frozen=True)
class QuestionTool:
    """The host's own way to put a question to its user, and whether there is a
    better one (DEC_ADR_045_I8, DEC_ADR_045_B236). A value object
    (``patterns.rst#domain.value-object``)."""

    #: The tool's name, as the payload of a call carries it.
    name: str
    #: Whether a filed question reaches the user another way: an alert reaches a
    #: paired device, which can open it whole. Asked only of a call of the tool,
    #: since it reads the page's devices, their alerts and what the app is built
    #: with. No, where that is not known.
    reaches: Callable[[], bool]
    #: The questions a call of the tool asks, as the host reads its input
    #: (DEC_ADR_045_B236B); none where the host cannot say.
    asks: Callable[[Mapping[str, Any]], Sequence[dialogs_reader.Asked]] = _asks_nothing
    #: Whether Oracle can close a dialog that opens in this window now.
    closes: Callable[[], bool] = _stays_open
    #: Whether a dialog of another window asks a question now.
    elsewhere: Callable[[questions_reader.Question], bool] = _nowhere_else


def question_tool_of(host: Any, reaches: Callable[[], bool],
                     closes: Callable[[], bool] = _stays_open,
                     elsewhere: Callable[[questions_reader.Question], bool] = _nowhere_else,
                     ) -> QuestionTool | None:
    """The fact ``questions.filed`` reads, for whoever builds a rule context.

    ``host`` is the host adapter, or ``None``: it says its tool's name as
    ``question_tool`` and reads its calls with ``question_dialog``, and one that
    says none has nothing to refuse. ``reaches`` is the page's answer and
    ``closes`` and ``elsewhere`` the window's. None can be asked for here: no rule imports a host
    or the oracle.
    """
    name, dialog = getattr(host, "question_tool", None), getattr(host, "question_dialog", None)
    if not name:
        return None
    asks = _asks_nothing if dialog is None else dialog.asks
    return QuestionTool(str(name), reaches, asks, closes, elsewhere)


@dataclass
class RuleContext:
    """Everything a rule may read. Rules never reach outside this."""

    manifest: Manifest
    cwd: Path
    session: dict | None = None
    pipeline: dict | None = None
    payload: dict = field(default_factory=dict)
    extra: dict = field(default_factory=dict)
    #: Live sessions registered here when the directory could not pick one.
    #: A rule that sees ``session is None`` must consult this before advising
    #: the caller to start a session: with candidates present, the answer is
    #: to name one of them, and telling the caller to start another makes the
    #: ambiguity permanently worse.
    ambiguous: list[dict] = field(default_factory=list)
    #: The host adapter's instruction files: the default of
    #: ``guidelines.instruction_files`` (ADR-012 D3). Which file a host reads
    #: as standing instructions is the host's answer, and nothing below the
    #: CLI imports a host, so the CLI supplies it. Empty means the host names
    #: none, and then only configured files carry a block.
    host_instruction_files: tuple[str, ...] = ()
    #: The host adapter's install plan for the library agents, as a callable
    #: answering one :class:`AgentCopy` per agent: what
    #: ``agents.rendered_current`` reads (ADR-012 D8, the A6 ruling 10). An
    #: install plan is a host's, and nothing below the CLI imports a host, so
    #: the CLI supplies it as it supplies ``host_instruction_files``. ``None``
    #: means ``host.kind`` names no adapter, and then the rule is N/A.
    host_agent_plan: Callable[[], Sequence[AgentCopy]] | None = None
    #: The commit trailers the host adapter asks agents to append, which
    #: ``privacy.clean`` lets through in a commit message's trailer block and
    #: nowhere else (DEC_ADR_024_D1). Which trailer a host writes is the host's
    #: answer, and nothing below the CLI imports a host, so the CLI supplies it
    #: as it supplies ``host_instruction_files``. Empty means the host declares
    #: none, and then every line of a message is read alike.
    host_attribution_trailers: tuple[AttributionTrailer, ...] = ()
    #: The forbidden-model list: ``host.forbidden_models``, or the host
    #: adapter's default where no level sets it (DEC_ADR_030_D2). The default
    #: is a host's, and nothing below the CLI imports a host, so the CLI
    #: supplies it as it supplies ``host_instruction_files``. Empty forbids
    #: nothing.
    forbidden_models: tuple[str, ...] = ()
    #: What a comparison of settings needs from the host and the user, of a
    #: configuration or the Mac's own for ``None`` (``core/settings.Facts``,
    #: ADR-045 I17). A callable, since gathering them reads files and most
    #: calls ask nothing of it. The CLI supplies it as it supplies
    #: ``forbidden_models``; ``None`` makes every model a bigger one.
    setting_facts: Callable[[Manifest | None], Any] | None = None
    #: What is looser in the user's own file than they accepted
    #: (``core/accepted.Unaccepted``), for ``config.changes_signed``: that file
    #: passes no landing (ADR-045 I17). ``None`` means nobody looked, which the
    #: verdict says.
    mac_settings: Callable[[], Sequence[Any]] | None = None
    #: The host's own question tool, from :func:`question_tool_of`: what
    #: ``questions.filed`` refuses. The CLI supplies it on the context a hook
    #: evaluates. ``None`` means there is none, and then the rule is N/A.
    question_tool: QuestionTool | None = None
    #: The session's earlier pipelines, oldest first, as recorded: what tells
    #: whether a verdict the user overturned in one of them still stands
    #: (:func:`user_overturn`, DEC_ADR_040_B203). Whoever hands ``pipeline``
    #: to a guidelines gate hands these with it.
    earlier_pipelines: Sequence[Any] = ()
    #: The agents of this pipeline whose model the list forbids, each with the
    #: value that matched. Derived here from the audit record before it is
    #: removed, and the only thing of it a rule may read (DEC_ADR_030_D4).
    forbidden_agents: Mapping[str, str] = field(init=False, default_factory=dict)

    def __post_init__(self) -> None:
        # Here rather than at each caller, so no rule can see the audit record
        # whoever builds the context, the oracle's gate cache included (the A7
        # ruling 10). A gate's verdict may not depend on which model ran (D1),
        # beyond whether the configured list forbids it (DEC_ADR_030_D4).
        self.forbidden_agents = _forbidden_runs(self.pipeline, self.forbidden_models)
        self.pipeline = _without_audit(self.pipeline)

    # -- convenience --------------------------------------------------

    @property
    def tool_name(self) -> str:
        return str(self.payload.get("tool_name", ""))

    @property
    def tool_input(self) -> Mapping[str, Any]:
        value = self.payload.get("tool_input")
        return value if isinstance(value, Mapping) else {}

    @property
    def is_edit(self) -> bool:
        return self.tool_name in EDIT_TOOLS

    @property
    def target_path(self) -> Path | None:
        raw = self.tool_input.get("file_path") or self.tool_input.get("notebook_path")
        return Path(str(raw)) if raw else None

    @property
    def dispatched_agent(self) -> str | None:
        return dispatched_agent(self.payload)

    def evidence(self, key: str, default: Any = None) -> Any:
        if not self.pipeline:
            return default
        return (self.pipeline.get("evidence") or {}).get(key, default)


def dispatched_agent(payload: Mapping[str, Any]) -> str | None:
    """The agent type a subagent dispatch names, or ``None`` if this is none.

    ``None`` for a call through any tool outside :data:`AGENT_TOOLS`, and for a
    dispatch that names no agent. Both hooks ask this, so a dispatch the
    PostToolUse recording would file is the same dispatch the PreToolUse
    warning screens.
    """
    if str(payload.get("tool_name", "")) not in AGENT_TOOLS:
        return None
    tool_input = payload.get("tool_input")
    if not isinstance(tool_input, Mapping):
        return None
    agent = tool_input.get("subagent_type")
    return str(agent) if agent else None


# -- registry ----------------------------------------------------------

_REGISTRY: dict[str, RuleSpec] = {}


def rule(rule_id: str, *, summary: str, title: str, returns: Returns,
         events: Iterable[str] = ()) -> Callable:
    """Register a rule. What must hold in plain words, and whether what it lets
    through comes back, have no default: a rule that says neither does not load
    (ADR-044 D3)."""
    def decorate(fn: Callable[[RuleContext], Verdict]) -> Callable:
        _REGISTRY[rule_id] = RuleSpec(
            id=rule_id, summary=summary, title=title, returns=returns,
            events=tuple(events), fn=fn,
        )
        return fn

    return decorate


def all_rules() -> list[RuleSpec]:
    return [_REGISTRY[k] for k in sorted(_REGISTRY)]


def get_rule(rule_id: str) -> RuleSpec | None:
    return _REGISTRY.get(rule_id)


def rules_for_event(event: str) -> list[RuleSpec]:
    return [spec for spec in all_rules() if event in spec.events]


def step_spec(manifest: Manifest, rule_id: str) -> RuleSpec | None:
    """The rule a declared step is, or ``None`` (ADR-021 D3).

    Resolved from the manifest at each lookup, never added to the registry:
    the registry is one per process, and a process may judge several
    projects (the oracle does), each with its own steps. A step's rule binds
    no host event, so the hooks never evaluate it; ``check`` and the gates do.
    """
    name = steps_reader.step_name(rule_id)
    if name is None:
        return None
    step = steps_reader.declared(manifest).get(name)
    if step is None:
        return None
    return RuleSpec(
        id=step.rule_id,
        summary=step.summary,
        title=step.summary.rstrip(".") or "The project's own step must pass",
        returns=Returns.CHANGE,
        events=(),
        fn=lambda ctx, step=step: _step_verdict(ctx, step),
    )


def rule_spec(manifest: Manifest, rule_id: str) -> RuleSpec | None:
    """A registered rule, or a step ``manifest`` declares."""
    return _REGISTRY.get(rule_id) or step_spec(manifest, rule_id)


def rules_for(manifest: Manifest) -> list[RuleSpec]:
    """Every registered rule, then ``manifest``'s steps by name: what ``rules
    list`` shows and ``check`` judges by default."""
    steps = [
        step_spec(manifest, step.rule_id)
        for _name, step in sorted(steps_reader.declared(manifest).items())
    ]
    return [*all_rules(), *(spec for spec in steps if spec is not None)]


def _step_verdict(ctx: RuleContext, step: steps_reader.Step) -> Verdict:
    """A step's rule: the latest run recorded over the tree it judges (D3).

    A ``pass`` passes, and so does an ``owed``, which recorded a debt (D4).
    A ``fail`` fails with the run's tail. No run over this tree, committed
    or not, fails too: the lifecycle command runs the step, and ``invariant
    step run`` runs it by hand. Nothing here runs the step's command.
    """
    if step.at == steps_reader.AFTER_MERGE:
        return _after_merge_verdict(ctx, step)
    fix = f"invariant step run {step.name}"
    tree = steps_reader.tree_of(step.at, ctx.session, ctx.cwd)
    if not Path(tree).is_dir():
        return Verdict.fail(
            f"{step.name} judges {tree}, which does not exist",
            fixes=(fix,),
        )
    signature = git.tree_signature(Path(tree))
    if signature is None:
        return Verdict.fail(
            f"git cannot say which tree {tree} holds, so no run of {step.name} "
            f"can be matched to it",
            fixes=(fix,),
        )
    commit = steps_reader.short(signature[0])
    found = steps_reader.matching_run(
        steps_reader.runs(JsonStore(ctx.manifest.state_root), step.name), signature
    )
    if found is None:
        return Verdict.fail(
            f"no run of {step.name} is recorded at {commit} over this tree; "
            f"{step.at} runs it, and a run from before the last edit does not count",
            fixes=(fix,),
        )
    outcome = found.get("outcome")
    if outcome == steps_reader.PASS:
        return Verdict.clean(f"{step.name} passed at {commit}")
    line = steps_reader.last_line(str(found.get("tail") or ""))
    if outcome == steps_reader.OWED:
        return Verdict.clean(
            f"{step.name} is owed at {commit}, recorded as a debt"
            + (f": {line}" if line else ""),
            detail=f"a later pass of {step.name} clears it ({fix})",
        )
    code = found.get("exit_code")
    how = f"exit {code}" if code is not None else "no exit"
    return Verdict.fail(
        f"{step.name} failed at {commit} ({how})" + (f": {line}" if line else ""),
        detail="\n        ".join(str(found.get("tail") or "").strip().splitlines()[-5:]),
        fixes=(fix,),
    )


def _after_merge_verdict(ctx: RuleContext, step: steps_reader.Step) -> Verdict:
    """An after-merge step's rule: the hold on a merged session (ruling 2, D5).

    The merge has happened, so this never refuses it: it is an entry gate of
    ``torn_down``, and ``session handoff`` asks it too. The merged commit is
    the session branch's tip, which a fast-forward merge makes the base's.
    The newest run at that commit or one containing it decides
    (``core/steps.holding_run``): a ``pass`` or ``owed`` releases, a
    ``fail`` holds, and no such run holds too (fail closed, ADR-001 D25), so
    a forced merge, a transition into ``merged`` and a merge from before the
    step was declared are each held until ``invariant step run`` runs it. A
    session that has not merged is not. One whose branch git cannot read
    (deleted by hand) is held too, fail closed (BUG_144, DEC_ADR_021_B144):
    its merged commit is the one of the step's oldest run tagged with the
    session (``core/steps.session_anchor``), and with none it is held until
    a run tagged with it is recorded.
    """
    session = ctx.session or {}
    if session.get("state") not in steps_reader.MERGED_STATES:
        return Verdict.clean(
            f"{step.name} runs after the merge, and this session has not merged; "
            f"nothing is held"
        )
    repo = git.main_checkout(Path(ctx.manifest.root)) or Path(ctx.manifest.root)
    recorded = steps_reader.runs(JsonStore(ctx.manifest.state_root), step.name)
    merged = git.resolve_commit(repo, str(session.get("branch") or ""))
    if merged is None:
        merged = steps_reader.session_anchor(recorded, session.get("id"))
    if merged is None:
        return Verdict.fail(
            f"{step.name}: git cannot read the branch this session merged, and "
            f"no run of {step.name} is recorded for it, so nothing says which "
            f"commit it merged; held until a run of the session passes or exits owed",
            fixes=(f"invariant step run {step.name} --id {session.get('id')}",),
        )
    commit = steps_reader.short(merged)
    found = steps_reader.holding_run(
        recorded,
        merged,
        lambda later: git.is_ancestor(repo, merged, later) is True,
    )
    fix = f"invariant step run {step.name}"
    if found is None:
        return Verdict.fail(
            f"no run of {step.name} is recorded at the merge at {commit} or after "
            f"it; a merge that ran none (forced, walked by a transition, or from "
            f"before the step was declared) is held until one passes or exits owed",
            fixes=(fix,),
        )
    outcome = found.get("outcome")
    line = steps_reader.last_line(str(found.get("tail") or ""))
    at = steps_reader.short(found.get("commit"))
    if outcome == steps_reader.PASS:
        return Verdict.clean(f"{step.name} passed at {at}, after the merge at {commit}")
    if outcome == steps_reader.OWED:
        return Verdict.clean(
            f"{step.name} is owed at {at}, after the merge at {commit}, recorded "
            f"as a debt" + (f": {line}" if line else "")
        )
    code = found.get("exit_code")
    how = f"exit {code}" if code is not None else "no exit"
    return Verdict.fail(
        f"{step.name} failed at {at}, after the merge at {commit} ({how})"
        + (f": {line}" if line else "")
        + "; the merge stands, and teardown and handoff wait until a run "
        "passes or exits owed",
        detail="\n        ".join(str(found.get("tail") or "").strip().splitlines()[-5:]),
        fixes=(fix,),
    )


#: Rules a blanket stand-down does NOT cover unless the operator names them.
#:
#: One entry, and it earns it: ``privacy.clean`` is the only gate whose failure
#: cannot be undone after the fact. Nothing un-writes an identifier out of a
#: published history. This library has already argued that case twice — the
#: `loose` profile keeps it blocking, and so does the README's opinions section
#: — so going past it stays a separate sentence the operator wrote, rather than
#: a side effect of a switch thrown for an unrelated reason.
HELD_OUT_OF_STANDDOWN = frozenset({"privacy.clean"})


def standdown_in_force(
    session: Mapping[str, Any] | None, pipeline: Mapping[str, Any] | None
) -> Mapping[str, Any] | None:
    """The stand-down governing this evaluation, if one still holds.

    Pure, and asked on every evaluation rather than stored as a flag somebody
    has to remember to clear. Expiry is DERIVED from the state the scope names:
    a stand-down scoped to a pipeline dies when that pipeline reaches a
    terminal state or is replaced, and one scoped to the session lives until
    the session ends or the operator lifts it.

    Deriving it is the point. A stand-down nobody remembers to lift is
    indistinguishable from having uninstalled the tool, and an expiry that
    depends on a later command running is an expiry that does not happen.

    Granting one with no pipeline running records ``pipeline_started`` as
    ``None`` — there is nothing yet to pin it to — and that used to be read as
    "ends the moment any pipeline exists", which ended it at `pipeline start`
    itself rather than at the finish the CLI's own message promises
    (`invariant standdown` prints "lifts when a pipeline starts and
    finishes"). A hold thrown for unrelated work almost always leads straight
    into starting the pipeline that work needed, so expiring on start rather
    than finish undid the grant before anything ran under it, silently: no
    denial pointed at the hold lapsing, because as far as the operator could
    tell nothing had lapsed yet. The fix treats "no pipeline yet" as WAITING,
    not as scoped-and-satisfied: once a pipeline does start, it becomes the one
    this hold rides, on the same terms as a hold granted while one was already
    running.
    """
    record = (session or {}).get("standdown")
    if not record:
        return None
    if str(record.get("until")) == "session":
        return record

    # Scoped to the pipeline that was current when it was granted — or, if
    # none was, to whichever pipeline starts next. A different pipeline than
    # the one it is bound to, or none where one is required, ends it.
    started = record.get("pipeline_started")
    if started is not None and (not pipeline or pipeline.get("started") != started):
        return None
    if started is None and pipeline is None:
        # Still nothing to ride. The hold waits rather than expiring, because
        # a stand-down granted for work outside any pipeline is granted
        # exactly so the pipeline that work leads into does not reopen the
        # gates it was meant to hold.
        return record

    # Either matched by timestamp, or granted with none running and one now
    # exists: `pipeline` is the one this hold rides, until IT reaches a
    # terminal state.
    if pipeline.get("finished") is not None:
        return None
    terminal = _terminal_states(
        load_pipeline_machine,
        None,
        str(pipeline.get("methodology") or "") or None,
    )
    if terminal and str(pipeline.get("state") or "") in terminal:
        return None
    return record


def evaluate(rule_ids: Iterable[str], ctx: RuleContext) -> list[Evaluated]:
    held = standdown_in_force(ctx.session, ctx.pipeline)
    included = set((held or {}).get("include") or ())
    results: list[Evaluated] = []
    for rule_id in rule_ids:
        spec = rule_spec(ctx.manifest, rule_id)
        level = ctx.manifest.rule_level(rule_id)
        if spec is None:
            results.append(
                Evaluated(
                    rule_id,
                    level,
                    Verdict.fail(
                        f"no rule registered with id {rule_id!r}",
                        detail="A gate naming a rule that does not exist would "
                        "otherwise pass silently forever.",
                    ),
                )
            )
            continue
        if level is Level.OFF:
            results.append(Evaluated(rule_id, level, Verdict.na("disabled")))
            continue
        if held and (rule_id not in HELD_OUT_OF_STANDDOWN or rule_id in included):
            # A skip and not a pass, deliberately: a block-level rule renders
            # this as `[skip:BLOCK]`, which is on the default verdict stream
            # rather than behind --verbose. Enforcement being held is news
            # about the project's own enforcement, which is exactly the class
            # of fact `skipped_blocking` exists to surface.
            results.append(
                Evaluated(
                    rule_id,
                    level,
                    Verdict.na(f"stood down — {held.get('reason', 'no reason given')}"),
                )
            )
            continue
        try:
            verdict = spec.fn(ctx)
        except Exception as exc:  # noqa: BLE001 - a broken rule must be loud, not absent
            verdict = Verdict.fail(
                f"rule {rule_id!r} raised {type(exc).__name__}: {exc}",
                detail="This is a bug in the rule, not a finding about your work.",
            )
        results.append(Evaluated(rule_id, _delivered_level(level, verdict), verdict))
    return results


#: The levels in the order they stop work, least first, for a verdict's floor.
_LEVEL_ORDER = (Level.OFF, Level.WARN, Level.ASK, Level.BLOCK)


def _delivered_level(level: Level, verdict: Verdict) -> Level:
    """The level a verdict is delivered at: the configured one, raised to the
    verdict's floor when it fails (DEC_ADR_030_D5).

    A pass and a skip keep the configured level, so a floor changes nothing
    but how a failure that carries one is delivered: it stops the work, and
    no acknowledgement passes it, whichever profile the project runs.
    """
    floor = verdict.floor
    if floor is None or verdict.ok or verdict.skipped:
        return level
    return max(level, floor, key=_LEVEL_ORDER.index)


def evaluate_event(event: str, ctx: RuleContext) -> list[Evaluated]:
    return apply_acknowledgements(ctx.pipeline, evaluate(
        [spec.id for spec in rules_for_event(event)], ctx
    ))


def apply_acknowledgements(
    pipeline: Mapping[str, Any] | None, verdicts: list[Evaluated]
) -> list[Evaluated]:
    """Turn an acknowledged advisory failure into a recorded skip.

    Not a silencer. The reason travels with the verdict and shows wherever the
    verdict shows, so "considered and declined" stops being indistinguishable
    from "never read" — which is the real defect a repeating warning has, more
    than the repetition is.

    It lives here rather than in ``domains/pipeline`` because it was written
    there and only ever ran there: hooks reach the registry through
    :func:`evaluate_event`, which never consulted the evidence, so a warn-level
    rule bound to a HOST EVENT could not be acknowledged into silence at all —
    it repeated on every tool call for the life of the run, with the
    acknowledgement recorded and inert (AUTH-01). One function, both routes.

    A ``block``-level verdict is never acknowledged, and neither is an ``ask``:
    both are levels the project chose in order to be stopped, and letting an
    acknowledgement past them would make every level the same one spelled
    differently (ADR-001 D20). Their appeal is ``invariant override``.
    """
    acknowledged = ((pipeline or {}).get("evidence") or {}).get("acknowledged") or {}
    if not acknowledged or not isinstance(acknowledged, Mapping):
        return verdicts

    out: list[Evaluated] = []
    for evaluated in verdicts:
        reason = acknowledged.get(evaluated.rule_id)
        if (
            reason
            and not evaluated.verdict.ok
            and evaluated.level not in (Level.BLOCK, Level.ASK)
        ):
            # A skip with the acknowledgement as its text, keeping what the
            # rule computed (findings, standings, digest, grants): a landing
            # records what the gate found as well as that it was acknowledged
            # (A4.6).
            out.append(
                Evaluated(
                    evaluated.rule_id,
                    evaluated.level,
                    replace(
                        evaluated.verdict, ok=True, skipped=True,
                        message=f"acknowledged — {reason}", detail="", fixes=(),
                    ),
                )
            )
        else:
            out.append(evaluated)
    return out


# -- session rules -----------------------------------------------------

#: What the three rules keyed on ``ctx.is_edit`` say when a call is not one.
#:
#: They used to say NOTHING — a bare ``Verdict.na()``, whose default text is
#: "not applicable here" — on every shell call, which reads exactly like a
#: pass and is how BUG_027's sibling blind spot stayed invisible: on a host
#: whose harness edits through the shell, these three rules are silent for a
#: whole session and never say why.
#:
#: Their ENFORCEMENT is deliberately unchanged. A shell-mediated write really
#: is outside what they screen; teaching them to recognise one is a behaviour
#: change that could refuse work in a live session, and it is its own scoped
#: decision rather than a rider on the privacy fix. What is fixed here is that
#: the silence now states its own limit, so a reader can tell an inapplicable
#: gate from a satisfied one (BUG_020).
_NOT_AN_EDIT = "not screened: this call is not an Edit or a Write"


@rule(
    "session.isolated_before_edit",
    summary="No file edits until the session has its own worktree.",
    title="A task must have its own copy before it changes a file",
    returns=Returns.STEP,
    events=("pre-tool-use",),
)
def _isolated_before_edit(ctx: RuleContext) -> Verdict:
    if not ctx.is_edit:
        return Verdict.na(_NOT_AN_EDIT)
    if _is_outside_project(ctx, ctx.target_path):
        return Verdict.na("path is outside this project")
    if _is_exempt(ctx, ctx.target_path):
        return Verdict.na("path is exempt from isolation")
    if ctx.session is None:
        if ctx.ambiguous:
            # Reaching here means the target is inside no session's worktree,
            # since a path that names its owner never gets this far. So the
            # actionable fix is about *where* the edit is aimed, not about
            # naming a session: an environment variable cannot be attached to
            # an edit anyway, which made the old advice unusable by the caller
            # it was shown to.
            worktrees = [s.get("worktree") for s in ctx.ambiguous if s.get("worktree")]
            return Verdict.fail(
                f"{len(ctx.ambiguous)} live sessions are registered here and "
                "this path is inside none of their worktrees",
                detail="An edit is attributed by where it lands. A path in the "
                "shared checkout belongs to no session, so no session can be "
                "held responsible for it.",
                fixes=tuple(
                    [f"aim the edit inside your worktree: {w}" for w in worktrees[:4]]
                    + [
                        (
                            "or, if this session has no worktree yet: "
                            "invariant session isolate --execute --id <id>"
                        )
                    ]
                ),
            )
        return Verdict.fail(
            "no session is registered, so this edit is not attributable",
            fixes=("invariant session start <task-name>",),
        )
    state = ctx.session.get("state")
    if state == "registered":
        return Verdict.fail(
            "session is registered but not isolated",
            detail="Editing before isolating puts work in a tree another "
            "session may also be writing to.",
            fixes=("invariant session isolate --execute",),
        )
    if state in {"torn_down", "abandoned"}:
        return Verdict.fail(
            f"session is {state}; it has no worktree to edit in",
            fixes=("invariant session start <task-name>",),
        )
    return Verdict.clean("session is isolated")


@rule(
    "session.no_edit_in_main_checkout",
    summary="Edits land in a linked worktree, never the shared main checkout.",
    title="The main copy must be left alone",
    returns=Returns.STEP,
    events=("pre-tool-use",),
)
def _no_edit_in_main_checkout(ctx: RuleContext) -> Verdict:
    if not ctx.is_edit:
        return Verdict.na(_NOT_AN_EDIT)
    target = ctx.target_path
    if target is None:
        return Verdict.na("no file path in this call")
    if _is_exempt(ctx, target):
        return Verdict.na("path is exempt")

    main = git.main_checkout(ctx.cwd)
    if main is None:
        return Verdict.na("not a git repository")

    resolved = target if target.is_absolute() else (ctx.cwd / target)
    try:
        resolved = resolved.resolve()
    except OSError:
        return Verdict.na("path is not resolvable")

    # The question is where the TARGET lives, not where the caller stands.
    # Asking about the working directory let an edit to a main-checkout file
    # pass whenever it was issued from inside a worktree — which is every edit
    # a session makes, so the rule was close to inert in exactly the setup it
    # was written for.
    for worktree in git.worktrees(ctx.cwd):
        if worktree.is_main:
            continue
        try:
            worktree_path = worktree.path.resolve()
        except OSError:
            continue
        if resolved == worktree_path or worktree_path in resolved.parents:
            return Verdict.clean(f"inside linked worktree {worktree_path.name}")

    if resolved == main or main in resolved.parents:
        return Verdict.fail(
            "this edit targets the shared main checkout",
            detail="The main checkout must only ever hold merged work. A "
            "concurrent session reading it would see a half-finished change, "
            "and there is no branch to abandon if this goes wrong.",
            fixes=("invariant session isolate --execute",),
        )
    return Verdict.clean("outside the main checkout")


@rule(
    "session.push_barrier",
    summary="One push per session, and only once the work is merged.",
    title="Work may be sent out once, after it has landed",
    returns=Returns.STEP,
    events=("pre-tool-use",),
)
def _push_barrier(ctx: RuleContext) -> Verdict:
    command = str(ctx.tool_input.get("command", "")) if ctx.tool_name == "Bash" else ""
    if not _GIT_PUSH.search(command) and not ctx.extra.get("pushing"):
        return Verdict.na()
    if not ctx.manifest.get("session.push", False):
        # Nothing to count. This barrier rations a session's *one* push; where
        # publishing is not a session step, there is no session push to be the
        # second of, and a rule that fired anyway would be gating a human's
        # decision under the name of a session policy.
        return Verdict.na(
            "publishing is not a session step here (session.push is off)"
        )
    if ctx.session is None:
        # Exempt paths — configuration and the knowledge store — commit
        # straight to the shared branch by design; that is what the exemption
        # in session.exempt_paths means. Such a commit can therefore never
        # acquire a session, so demanding one here does not enforce the
        # barrier, it makes those commits permanently unpushable. The barrier
        # counts *session* work, and a push carrying none has nothing to count.
        #
        # Deliberately narrow: one non-exempt path in the unpushed set and the
        # barrier applies in full, and an unanswerable question (no upstream,
        # detached head) is not treated as an answer.
        unpushed = git.unpushed_files(ctx.cwd)
        # git reports these repo-relative; anchor them to the repository before
        # asking, or they resolve against the process working directory and
        # match nothing — an exemption that silently stops applying.
        top = git.toplevel(ctx.cwd)
        if unpushed and top is not None:
            unpushed = [Path(top) / path for path in unpushed]
        if unpushed and all(_is_exempt(ctx, path) for path in unpushed):
            return Verdict.na(
                f"{len(unpushed)} unpushed path(s), all exempt from session "
                "isolation — this push carries no session work"
            )
        return Verdict.fail(
            "a push with no registered session cannot be counted against the "
            "one-push barrier",
            detail="Exempt paths are the exception, and every unpushed commit "
            "here touches something outside them.",
            fixes=("invariant session start <task-name>",),
        )
    already = int(ctx.session.get("push_count", 0))
    if already:
        return Verdict.fail(
            f"this session has already pushed {already} time(s)",
            detail="A push is a remote event that costs a CI run. Worktrees "
            "share one object database, so a peer sees local commits without "
            "one — a push is never needed for peer visibility.",
            fixes=("commit locally and let the teardown push carry it",),
        )
    state = ctx.session.get("state")
    if state not in {"merged", "reviewed"}:
        return Verdict.fail(
            f"session is {state}; the push barrier opens after the merge",
            fixes=("invariant session review", "invariant session merge"),
        )
    return Verdict.clean("first push, post-merge")


@rule(
    "session.no_machine_wide_kill",
    summary="No shell command signals processes picked by name or command line.",
    title="An agent may not end programs by their name",
    returns=Returns.STEP,
    events=("pre-tool-use",),
)
def _no_machine_wide_kill(ctx: RuleContext) -> Verdict:
    """A kill by name reaches every session on the machine (BUG_202, ADR-042 D13).

    Asked of any call carrying a shell command, with or without a session:
    the windows at risk are other sessions', in this project or another.
    ``core/kills`` reads the command's text and says what it would reach. What
    the text does not say, a script or a variable, is not seen, so a clean
    answer is about this command's words and claims nothing more.
    """
    command = ctx.tool_input.get("command")
    if not isinstance(command, str) or not command.strip():
        return Verdict.na("not screened: this call is not a shell command")
    found = kills_reader.machine_wide(command)
    if found is None:
        return Verdict.clean("no kill by name or command line in this command's text")
    return Verdict.fail(
        f"`{found.command}` would signal {found.reach}",
        detail=(f"{found.note}. " if found.note else "")
        + "Several sessions run on this machine, and other sessions' windows are among "
        "what a name or a command line matches: one such kill has ended them all. End "
        "only what you started, by its pid. Where only a name can reach it, the user is "
        "asked first.",
        fixes=(
            (
                "record the pid at the start, then end that one: "
                "<command> & echo $! > <file>; later: kill \"$(cat <file>)\""
            ),
            (
                "end what one of your processes started, options before any pattern: "
                "pkill -P <pid>"
            ),
            "see what a pattern matches, which signals nothing: pgrep -fl <pattern>",
        ),
    )


#: What records each kind of a project's own heavy run, and what it is called.
_HEAVY_KINDS = {
    "coverage": ("coverage", "invariant pipeline coverage --selector <test>"),
    "test": ("test", "invariant pipeline test --selector <test>"),
    "build": ("build", "invariant pipeline build"),
}


@rule(
    "session.heavy_run_in_turn",
    summary="No shell command starts the project's own tests, coverage or build outside "
    "the turn all heavy runs wait for.",
    title="A big run must wait for its turn",
    returns=Returns.STEP,
    events=("pre-tool-use",),
)
def _heavy_run_in_turn(ctx: RuleContext) -> Verdict:
    """A heavy run waits its turn, and a typed one cannot (ADR-046 D18).

    Asked of any call carrying a shell command, with or without a session: the
    machine is every project's. ``core/heavycommands`` reads the text and knows
    what counts; what the text does not say, a script or a make target, is not
    seen, so a clean answer is about this command's words.
    """
    command = ctx.tool_input.get("command")
    if not isinstance(command, str) or not command.strip():
        return Verdict.na("not screened: this call is not a shell command")
    found = heavy_reader.started(command, _own_heavy_commands(ctx.manifest))
    if found is None:
        return Verdict.clean("none of the project's own heavy runs in this command's text")
    called, recorded = _HEAVY_KINDS[found.kind]
    ways = [(
        f"invariant pipeline run -- {found.command}  # any other run: it waits its turn and "
        "records nothing; what stood in front of the command stays in front"
    )]
    if found.kind != "build" or found.ecosystem in builds_reader.armed(ctx.manifest, "build"):
        ways.insert(0, f"{recorded}  # a run that is evidence")
    return Verdict.fail(
        f"`{found.command}` starts this project's own {called} command without its turn",
        detail="Such a run uses every core, so one goes at a time on this machine, for all "
        "projects. Started past that, it slows the others down and makes tests fail that "
        "are right.",
        fixes=tuple(ways),
    )


def _own_heavy_commands(manifest: Manifest) -> list[heavy_reader.OwnCommand]:
    """The project's test, coverage and build commands, of each ecosystem whose
    runs use every core, the values of ``vars`` filled in."""
    known = {f"{{{name}}}": str(value) for name, value in (manifest.get("vars") or {}).items()}

    def template(name: str, ecosystem: str) -> str | None:
        text = manifest.command_template(name, ecosystem)
        for placeholder, value in known.items() if text else ():
            text = text.replace(placeholder, value)
        return text

    return [
        heavy_reader.OwnCommand(kind, eco, template(kind, eco), template(f"{kind}_one", eco))
        for eco in manifest.declared_ecosystems if get_adapter(eco).uses_every_core
        for kind in _HEAVY_KINDS
    ]


# -- tasks side by side (ADR-046 D13, D14, D22) ------------------------------------
#
# Three questions over one record, ``sharing.json``, which is there only while a batch is
# on. ``core/sharing`` judges it; here each question is asked at its own moment.

#: What a rule says of a session that shares nothing with anybody.
_NO_BATCH = "no tasks run side by side in this project now"


def _mended(rule_id: str) -> tuple[str, ...]:
    """What a rule says that could not read what it judges: the message names it."""
    return (f"mend what cannot be read, then: invariant check {rule_id}",)


def _shared(ctx: RuleContext) -> sharing_reader.Sharing | None:
    """What the running tasks share, settled as their sessions stand now; ``None`` with no
    batch on. One that cannot be read raises :class:`StateError`."""
    return sharing_reader.read_settled(JsonStore(ctx.manifest.state_root))


@rule(
    "session.shared_file_asked",
    summary="In a batch, a file another running task holds is asked for before it is changed.",
    title="A file another task is changing must be asked for",
    returns=Returns.STEP,
    events=("pre-tool-use",),
)
def _shared_file_asked(ctx: RuleContext) -> Verdict:
    """The guard (ADR-046 D13). The host has already noted a first change, in the write that
    asked who holds the file, so a file nobody held is the session's own by now. A record that
    cannot be read lets the edit through: the hook says so, and the landing refuses."""
    if not ctx.is_edit:
        return Verdict.na(_NOT_AN_EDIT)
    target, session = ctx.target_path, ctx.session or {}
    if target is None or not session.get("worktree"):
        return Verdict.na("this edit is in no session's worktree")
    try:
        shared = _shared(ctx)
    except StateError as exc:
        return Verdict.na(str(exc))
    if shared is None:
        return Verdict.na(_NO_BATCH)
    name = shared.name_in(str(session["worktree"]), target)
    if name is None:
        return Verdict.na("path is outside this session's worktree")
    task = shared.task_of(str(session.get("id")))
    found = shared.reach(task.key if task is not None else str(session.get("id")), name)
    if not found.refused or found.holder is None:
        return Verdict.clean(f"{name} is this session's to change")
    return Verdict.fail(
        f'{name} belongs to another running task, "{found.holder.name}"',
        detail="You can still change it, in your own copy. Say so first, then go on. When your "
        "change works, send it, and it lands together with theirs.",
        fixes=(
            f'invariant session patch ask {shlex.quote(name)} --why "<one line>"',
            "invariant session patch offer   # when your change works",
        ),
    )


@rule(
    "session.patches_settled",
    summary="In a batch, a session lands once every change sent to it is answered and the "
    "tasks before it have landed.",
    title="Changes sent between tasks must be answered first",
    returns=Returns.ONCE,
    events=(),
)
def _patches_settled(ctx: RuleContext) -> Verdict:
    """ADR-046 D14 and D15, asked at the review and at the merge.

    A session is held by a change it was sent and did not answer, by a task it lands after,
    by a file it changed past the hook without asking, and by a change it took and did not
    test. It is never held by somebody behind it."""
    session = ctx.session
    if session is None:
        return Verdict.na("no session")
    try:
        shared = _shared(ctx)
    except StateError as exc:
        return Verdict.fail(
            f"what the running tasks share cannot be read: {exc}",
            detail="Nobody can say whether this session changed a file another task holds.",
            fixes=_mended("session.patches_settled"),
        )
    if shared is None:
        return Verdict.na(_NO_BATCH)
    if session.get("branch") and base_holds_the_work(ctx):
        return Verdict.clean(f"{session.get('base')} already holds this session's work")
    task = shared.task_of(str(session.get("id")))
    key = task.key if task is not None else str(session.get("id"))
    held = [v for ask in (_unanswered, _still_ahead, _never_asked, _untested_patches)
            if (v := ask(ctx, shared, key)) is not None]
    if not held:
        return Verdict.clean("nothing of the tasks beside it holds this session")
    return Verdict.fail(
        "; ".join(v.message for v in held),
        detail=" ".join(v.detail for v in held if v.detail),
        fixes=tuple(fix for v in held for fix in v.fixes),
    )


def _unanswered(ctx: RuleContext, shared: sharing_reader.Sharing, key: str) -> Verdict | None:
    owed = shared.owed_by(key)
    if not owed:
        return None
    return Verdict.fail(
        ", ".join(f"{p.id}, a change of {p.asker_name}," for p in owed)
        + " waits for this session's answer",
        fixes=tuple(line for p in owed for line in (
            f"invariant session patch show {p.id}",
            f"invariant session patch apply {p.id}",
            f'invariant session patch decline {p.id} --why "<one line>"')),
    )


def _still_ahead(ctx: RuleContext, shared: sharing_reader.Sharing, key: str) -> Verdict | None:
    ahead = shared.waits_words(key)
    if not ahead:
        return None
    return Verdict.fail(
        f"this session lands after {' and '.join(ahead)}",
        detail="They share a file, and the one that had it first lands first.",
        fixes=("invariant session turn --wait 9   # it is told when it may land",),
    )


def _never_asked(ctx: RuleContext, shared: sharing_reader.Sharing, key: str) -> Verdict | None:
    """What was changed through the shell, which the hook does not see (D13)."""
    tree, base = change_tree(ctx), str((ctx.session or {}).get("base") or "")
    changed = git.changed_since(tree, base) if base else None
    if changed is None:
        return Verdict.fail("git cannot say which files this session changed",
                            fixes=("check the session's base branch is reachable",))
    found = shared.unasked(key, filter(None, map(shared.inside, sorted(changed))))
    if not found:
        return None
    names = " ".join(shlex.quote(name) for name, _holder in found)
    return Verdict.fail(
        ", ".join(f'{name}, which "{holder.name}" holds,' for name, holder in found)
        + " was changed without asking",
        fixes=(f'invariant session patch ask {names} --why "<one line>"',),
    )


def _untested_patches(
    ctx: RuleContext, shared: sharing_reader.Sharing, key: str
) -> Verdict | None:
    """A change of another task that came in, and no green run of this session's since."""
    runs = [r for p in (*ctx.earlier_pipelines, ctx.pipeline) for r in _runs_of(p)]
    for patch in shared.patches.values():
        if patch.holder != key or patch.state != sharing_reader.APPLIED:
            continue
        if not runs and not patch.tests:
            continue
        fresh = runs[patch.runs_before:]
        open_ones = [t for t in patch.tests if not _green_over(fresh, t)]
        if fresh and _run_green(fresh[-1]) and not open_ones:
            continue
        asked = open_ones or patch.tests or [
            s for r in runs[-1:] for s in r.get("selectors") or ()]
        line = " ".join(["invariant pipeline test",
                         *(f"--selector {shlex.quote(str(s))}" for s in asked)])
        what = f": {', '.join(open_ones)}" if open_ones else ""
        return Verdict.fail(
            f"{patch.id}, a change of {patch.asker_name}, has not been tested here since it "
            f"was taken{what}",
            fixes=(line if asked else f"{line} --selector <test>",),
        )
    return None


@rule(
    "session.parts_declared",
    summary="In a batch, a task that has not said which files it changes says it before it "
    "has a worktree.",
    title="A task on parallel tracks must say what it changes",
    returns=Returns.ONCE,
    events=(),
)
def _parts_declared(ctx: RuleContext) -> Verdict:
    """The look (ADR-046 D22), asked before ``session isolate`` makes the worktree."""
    if ctx.session is None:
        return Verdict.na("no session")
    try:
        shared = _shared(ctx)
    except StateError as exc:
        return Verdict.fail(f"what the running tasks share cannot be read: {exc}",
                            fixes=_mended("session.parts_declared"))
    task = shared.task_of(str(ctx.session.get("id"))) if shared is not None else None
    if shared is None or task is None:
        return Verdict.na(_NO_BATCH if shared is None else "this session runs no task of the batch")
    if task.put_back:
        return Verdict.fail(
            f"{task.name} was put back on the queue, since its files are taken",
            detail="It starts again when they are free. Nothing is to be done here.",
            fixes=("stop here",),
        )
    if not task.looking:
        return Verdict.clean(f"{task.name} has said which files it changes")
    return Verdict.fail(
        f"{task.name} has not said yet which files it changes",
        detail="Read the item, the pages and the code it concerns, then say it once.",
        fixes=(
            "invariant session parts <file or folder>...",
            'invariant session parts --unknown --why "<one line>"   # where nobody can say it',
        ),
    )


@rule(
    "session.no_window_close",
    summary="No agent closes the window of a session that is still open.",
    title="An agent may not break off another task",
    returns=Returns.STEP,
    events=("pre-tool-use",),
)
def _no_window_close(ctx: RuleContext) -> Verdict:
    """``oracle close-host --session`` is asked for by the user alone (ADR-045 I7).

    The command cannot tell who runs it, but this event can: it is an agent's
    tool call, never the page's step and never a person's own terminal. As with
    a kill by name, only the command's text is read (``core/kills``): a script
    that holds it is not seen, and a clean answer claims nothing more.
    """
    command = ctx.tool_input.get("command")
    if not isinstance(command, str) or not command.strip():
        return Verdict.na("not screened: this call is not a shell command")
    found = kills_reader.closes_a_session(command)
    if found is None:
        return Verdict.clean("no session's window is closed in this command's text")
    return Verdict.fail(
        f"`{found}` would close the window of a session that is still open",
        detail="Whose work is given up is the user's to say. They close it from the page, "
        "or at a terminal of their own.",
        fixes=("leave the window open, and tell the user what you would close and why",),
    )


#: Why a dialog that asks a filed question may not open, and what to say of it, by the
#: state the question is in or by what stands in the way (DEC_ADR_045_B236B).
_NO_DIALOG_NOW: dict[str, tuple[str, str]] = {
    questions_reader.ANSWERED: (
        "this question is answered already", "The answer came while you were about to ask."),
    questions_reader.PUT_OFF: (
        "your user put this question off",
        "It stays open. Do everything the answer cannot change, then wait for it."),
    dialogs_reader.ASKED_BACK: (
        "your user asks back about this question", "Read what they asked and reply to it first."),
    questions_reader.ORACLE: (
        "this project asks its user in Oracle alone",
        "The question is filed and stands there. Do the rest, then wait for it."),
    dialogs_reader.ELSEWHERE: (
        "another conversation of this task asks this question now",
        "Its dialog stands there, and in Oracle. The answer given to it is yours to read, too."),
    dialogs_reader.UNCLOSED: (
        "Oracle could not close this dialog",
        ("This conversation began without the hook for that, so an answer given in Oracle would "
         "leave you standing here. The question is filed and stands in Oracle: show your user "
         "its text, do the rest, then wait for it. A conversation opened after the project's "
         "hooks were installed anew can open dialogs.")),
}


@rule(
    "questions.filed",
    summary="A question to the user is filed before the host's own tool asks it.",
    title="A question must reach you where you can see it",
    returns=Returns.STEP,
    events=("pre-tool-use",),
)
def _questions_filed(ctx: RuleContext) -> Verdict:
    """DEC_ADR_045_B236B: a dialog asks what was filed, so that it stands in Oracle too.

    A bare one is seen by nobody away from its window and is gone with it. It is
    refused only where the user is reached another way, by an alert on a paired
    device that can show the question whole (DEC_ADR_045_B236), and where there is
    a task to file it for: elsewhere the host's tool is the only one there is, and
    works as it always did. The same holds where the questions cannot be read.
    """
    tool = ctx.question_tool
    if tool is None:
        return Verdict.na("this host has no question tool of its own")
    if ctx.tool_name != tool.name:
        return Verdict.na("this call asks the user nothing")
    if ctx.session is None and not ctx.ambiguous:
        return Verdict.na("no task is here to file a question for, so the window asks it")
    try:
        mine = filed_here(ctx, question_store().shelf().questions)
    except (InvariantError, OSError) as exc:
        return Verdict.na(f"this machine's questions could not be read, so the window asks: {exc}")
    asked = dialogs_reader.filed(tool.asks(ctx.tool_input), mine)
    if not asked:
        return _bare_dialog(tool, mine)
    why = dialogs_reader.standing(asked)
    if why is None and any(tool.elsewhere(one) for one in asked):
        why = dialogs_reader.ELSEWHERE
    if why is None:
        said = ctx.manifest.get("oracle.questions") or {}
        why = dialogs_reader.barred(str(said.get("where")), reaches=tool.reaches,
                                    closes=tool.closes)
    if why is None:
        return Verdict.clean("it asks what was filed, so it stands in Oracle too")
    message, detail = _NO_DIALOG_NOW[why]
    return Verdict.fail(message, detail=detail, fixes=(
        f"invariant ask wait {' '.join(one.id for one in asked)}",))


def filed_here(ctx: RuleContext, questions: Iterable[questions_reader.Question],
               ) -> list[questions_reader.Question]:
    """Those of ``questions``, every one on this Mac, that the task of this call filed;
    any of them where the directory could not pick one. The project's key is looked
    up once: it is a call of git, and a hook has only so long."""
    ids = [ctx.session.get("id")] if ctx.session else [one.get("id") for one in ctx.ambiguous]
    project = str(ctx.manifest.state_root)
    return [one for one in questions if one.project == project and one.session in ids]


def _bare_dialog(tool: QuestionTool, mine: Sequence[questions_reader.Question]) -> Verdict:
    """What a dialog is told that asks something nobody filed."""
    if not tool.reaches():
        return Verdict.na("no alert is known to reach a device that can show a question, so the "
                          "window asks it")
    waiting = [one.id for one in mine if one.state in questions_reader.WAITING]
    return Verdict.fail(
        "a question put with the window's own dialog alone is seen only at this window",
        detail="It is lost with the window, too. File it first: then it stands in this dialog "
        "and in Oracle, and the first answer closes the other.",
        fixes=(
            "invariant ask file <questions.yaml>  # it prints the dialog to open",
            *(f"invariant ask show {one}  # filed already: open exactly the dialog it prints"
              for one in waiting),
        ),
    )


@rule(
    "questions.settled",
    summary="A session lands with every question it asked answered and read.",
    title="Your answers must be read before the work lands",
    returns=Returns.ONCE,
    events=(),
)
def _questions_settled(ctx: RuleContext) -> Verdict:
    """DEC_ADR_045_D21: no agent passes by a question it asked.

    Settled is ``core/questions``' word: the last answer is read, or the
    question was taken back, and one taken back is told with its reason. A
    store that cannot be read fails, since nothing then says there is none. A
    single record that cannot be read is named and holds nobody: whose it is
    cannot be told, and one spoiled file may not stop every session.
    """
    if ctx.session is None:
        return Verdict.na("no session")
    try:
        shelf = question_store().shelf()
    except (InvariantError, OSError) as exc:
        return Verdict.fail(
            f"this machine's questions could not be read: {exc}",
            detail="Whether this session still waits for an answer is not known.",
            fixes=_mended("questions.settled"),
        )
    asker = (str(ctx.manifest.state_root), str(ctx.session.get("id") or ""))
    mine = [one for one in shelf.questions if (one.project, one.session) == asker]
    unread = (
        f"{len(shelf.unreadable)} question(s) on this machine could not be read, so whose "
        f"they are is not known: {_named_paths(shelf.unreadable)}."
        if shelf.unreadable else ""
    )
    owed = [one for one in mine if not questions_reader.settled(one)]
    if owed:
        lines = ". ".join(questions_reader.standing(owed))
        return Verdict.fail(
            f"{len(owed)} question(s) of this session wait for an answer or to be read",
            detail=f"{lines}. {unread}".strip(),
            fixes=(
                *(f"invariant ask wait {one.id}" for one in owed),
                "invariant ask withdraw <id> --reason '<why it is not needed any more>'",
            ),
        )
    if not mine:
        return Verdict.na("this session asked its user nothing", detail=unread)
    back = "; ".join(
        f"“{one.question}” ({one.reason or 'no reason given'})"
        for one in mine if one.state == questions_reader.TAKEN_BACK
    )
    return Verdict.clean(
        f"every question of this session is settled ({len(mine)})",
        detail=" ".join(part for part in (f"Taken back: {back}." if back else "", unread) if part),
    )


@rule(
    "session.push_enabled",
    summary="A session only publishes where the project asks it to.",
    title="Work may be sent out only where the project allows it",
    returns=Returns.STEP,
    events=(),
)
def _push_enabled(ctx: RuleContext) -> Verdict:
    """Guards entry to the ``pushed`` state.

    Held as a gate rather than by removing the edge, so that enabling
    publishing is one manifest line and never a fork of the state machine.
    """
    if ctx.manifest.get("session.push", False):
        return Verdict.clean("publishing is part of this project's sessions")
    return Verdict.fail(
        "publishing is not part of this project's session lifecycle",
        detail="A session ends at the merge: its work is on the base branch "
        "and every worktree already sees it, because they share one object "
        "database. Publishing costs a CI run and is a decision about the "
        "project, so it is left to whoever is making that decision.",
        fixes=(
            "invariant session teardown  # the normal end of a session",
            "invariant config set session.push true --to <signer>  # to make it a session step",
        ),
    )


def _unanswerable_worktree_question(ctx: RuleContext) -> Verdict:
    """Git could not say whether this is a linked worktree. Do not relax.

    This gate guards the self-merge whose failure mode is "both commands exit
    zero", so answering "could not ask git" as "running from the main
    checkout" — which is what the old ``False`` default did — was a clean pass
    on an unreadable repository (AUD-07).
    """
    return Verdict.fail(
        "cannot tell whether this directory is a linked worktree",
        detail=f"git could not answer from {ctx.cwd}. The merge this gate "
        "guards fails silently — merging a branch from inside its own "
        "worktree merges it into itself and both commands exit zero — so an "
        "unanswered question here is not a pass.",
        fixes=("run it from the main checkout of the repository",),
    )


@rule(
    "session.ff_merge_target",
    summary="A fast-forward merge must be run from the main checkout.",
    title="Work must land from the main copy",
    returns=Returns.STEP,
    events=("pre-tool-use",),
)
def _ff_merge_target(ctx: RuleContext) -> Verdict:
    # The session-merge command: landing this branch on the base, which must
    # happen from the main checkout. Unchanged.
    if ctx.extra.get("merging"):
        linked = git.in_linked_worktree(ctx.cwd)
        if linked is None:
            return _unanswerable_worktree_question(ctx)
        if not linked:
            return Verdict.clean("running from the main checkout")
        return Verdict.fail(
            "this merge is being run from inside a linked worktree",
            detail="Merging a branch while standing in that branch's own "
            "worktree merges it into itself, and the follow-up push then "
            "pushes an unchanged target. Both commands exit zero, so nothing "
            "reports the failure. Verify with 'git branch -r --contains'.",
            fixes=("run it from the main checkout",),
        )

    command = str(ctx.tool_input.get("command", "")) if ctx.tool_name == "Bash" else ""
    target = _merge_target(command)
    if target is None:
        return Verdict.na()
    linked = git.in_linked_worktree(ctx.cwd)
    if linked is None:
        return _unanswerable_worktree_question(ctx)
    if not linked:
        return Verdict.clean("running from the main checkout")

    # The trap is merging a branch INTO ITSELF, which is what happens when the
    # argument names the branch you are standing on. `git merge master` from a
    # feature branch is the opposite operation — integrating the mainline so
    # conflicts surface here, with tests around them, instead of at the final
    # merge. Blocking that pushed conflict resolution to a worse place and gave
    # a correct-sounding reason for it.
    current = git.current_branch(ctx.cwd)
    if not current or _short_ref(target) != _short_ref(current):
        return Verdict.na(
            f"merging {target!r} into {current or 'HEAD'} — not a self-merge"
        )

    return Verdict.fail(
        f"merging {target!r} into itself from its own worktree",
        detail="This merges the branch into itself and a follow-up push then "
        "pushes an unchanged target. Both commands exit zero, so nothing "
        "reports the failure. Verify with 'git branch -r --contains'.",
        fixes=("invariant session merge",),
    )


@rule(
    "session.own_file_set_only",
    summary="Commits touch only the files this session declared.",
    title="A task may land only the files it named",
    returns=Returns.STEP,
    events=("pre-tool-use",),
)
def _own_file_set_only(ctx: RuleContext) -> Verdict:
    command = str(ctx.tool_input.get("command", "")) if ctx.tool_name == "Bash" else ""
    if "git commit" not in command and not ctx.extra.get("committing"):
        return Verdict.na()
    if ctx.session is None:
        return Verdict.na("no session to compare against")
    declared = {str(p) for p in ctx.session.get("files", [])}
    if not declared:
        return Verdict.na("this session has declared no file set")
    listed = git.staged_files(ctx.cwd)
    if listed is None:
        # "Could not ask git" is not "nothing is staged". The old `[]` default
        # reported exactly that — "0 staged file(s), all declared" — on an
        # unreadable repository (AUD-07).
        return Verdict.fail(
            "cannot read the staged set for this commit",
            detail=f"git could not answer from {ctx.cwd}, so whether this "
            "commit stays inside the session's declared file set is unknown — "
            "and an unanswered question is not a pass.",
            fixes=("run the commit from inside the session's worktree",),
        )
    staged = {str(p) for p in listed}
    stray = sorted(staged - declared)
    if not stray:
        return Verdict.clean(f"{len(staged)} staged file(s), all declared")
    return Verdict.fail(
        f"{len(stray)} staged file(s) are not in this session's declared set",
        detail="In a shared tree a staged path you did not touch rides into "
        "your commit and out of a peer's. Stray: " + ", ".join(stray[:8]),
        fixes=("invariant session files add <path>", "git restore --staged <path>"),
    )


@rule(
    "session.named_after_isolating",
    summary="An isolated session carries a task-derived name.",
    title="The task must have a name first",
    returns=Returns.ONCE,
    events=(),
)
def _named_after_isolating(ctx: RuleContext) -> Verdict:
    # No abstain on `registered`, deliberately. This is the entry gate of
    # `isolated`, and an entry gate runs while the record still reads the
    # PREVIOUS state — so abstaining on `registered` made the gate unable to
    # fire on the only edge it guards, a second layer of deadness on top of
    # AUD-05's "no code path evaluates it" (AUD-14). A registered session
    # already carries its name, so the question is answerable there.
    if ctx.session is None:
        return Verdict.na("no session")
    name = str(ctx.session.get("name") or "")
    if name and not name.startswith("session/"):
        return Verdict.clean(f"named {name!r}")
    return Verdict.fail(
        "session has no task-derived name",
        detail="Several sessions on one machine are indistinguishable in a "
        "list when they are all named after their identifier.",
        fixes=("invariant session start <task-name>",),
    )


def _machine_unloadable_failure(which: str) -> Verdict:
    """A gate whose machine cannot be loaded fails; it does not step aside.

    A configuration error is exactly when a gate's answer matters most, and a
    skip on a gate a project holds at ``block`` reads as a pass (AUD-08).
    """
    return Verdict.fail(
        f"the {which} machine could not be loaded, so this gate cannot answer",
        detail="An unanswerable question is not a negative answer. Until the "
        "configuration loads, nothing is verifying this invariant.",
        fixes=(
            "invariant doctor",
            "check methodology.pipeline and methodology.extra_machines in the manifest",
        ),
    )


def _as_float(value: object, default: float = 0.0) -> float:
    """A stored number, or the default when the document holds rubbish.

    Same tolerance as ``core.plan``, for the same stated reason: the session
    files are promised to be hand-inspectable and hand-fixable, which is the
    same sentence as "a hand can get one wrong". A rule that raised on a
    mistyped timestamp would take a blocking gate down with it.
    """
    try:
        return float(value)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return default


def _plan_cold_days(ctx: RuleContext) -> float | None:
    """How long an open plan has sat still, or ``None`` if it counts as alive.

    Returns the number rather than a bare boolean so the refusal can NAME the
    days it judged on. A ``_plan_is_cold`` answering ``True`` would have made
    the rule read the clock a second time to print it, and this repository
    already states why one mutation takes exactly one reading of a clock.

    The reading is ``max(plan_touched, heartbeat)``. A session moving through
    its lifecycle is alive whether or not anyone edited the checklist on the
    way, and the plan's own clock alone would call a session that transitioned
    twice today cold.

    **Why ``plan_touched`` is a separate field from ``heartbeat`` at all.** The
    cold branch below BLOCKS, so it must be clearable by the commands its own
    fixes name — and ``plan_done``, ``plan_remove`` and ``plan_reopen`` each
    stamp ``plan_touched``. Had the plan reused ``heartbeat``, the only way to
    clear this gate would have been to stamp the anchor of the per-transition
    ``elapsed`` telemetry: a gate satisfiable only by corrupting a measurement.

    **Both clocks zero reads as FRESH.** Every record written before
    ``plan_touched`` existed carries ``0.0``. Failing on missing data would
    fire a blocking gate on every one of those records simultaneously, at
    ``stop`` — the surface with the least room to be wrong. The two mistakes do
    not cost the same: a false "cold" ends a turn, a false "parked" costs one
    turn's reminder.
    """
    session = ctx.session or {}
    last = max(
        _as_float(session.get("plan_touched")), _as_float(session.get("heartbeat"))
    )
    if last <= 0:
        return None
    days = max(0.0, (time.time() - last) / 86400.0)
    # From the manifest, never a constant here: the distinction being drawn is
    # "paused over a weekend" against "abandoned", and where that line sits is
    # a property of how a project works.
    threshold = _as_float(ctx.manifest.get("session.plan_stale_days"), 7.0)
    return days if days >= threshold else None


@rule(
    "session.work_would_be_stranded",
    summary="A turn does not end with finished work stranded on an unmerged branch, unless an open plan says it is parked.",
    title="Finished work may not be left behind",
    returns=Returns.STEP,
    events=("stop",),
)
def _work_would_be_stranded(ctx: RuleContext) -> Verdict:
    """The last moment at which the Definition of Done can still be demanded.

    Everything else in this file fires while work is happening — before a tool
    call, on entering a state. The closeout is the one obligation that comes
    due when work *stops*, and nothing fired there at all: the pipeline's
    terminal state is ``committed``, which hands off to the session machine,
    and the session machine was never asked again. ``SessionEnd`` is the hook
    that carries the right name and it is the one hook whose output is
    discarded, so a demand made there reaches nobody.

    The trigger is deliberately narrow — a pipeline that declared itself done
    AND a branch holding commits the base does not have. Both halves matter. A
    session mid-work is ahead of its base constantly and blocking on that alone
    would fire on every turn until it learned to be ignored, which is how a
    blocking gate becomes an obstacle instead of a control. And a pipeline that
    reached ``committed`` with nothing ahead of the base has already merged;
    what it owes then is tidiness, not rescue, and that is a different rule.
    """
    # Asked once already this turn and the caller is acting on it. Asking again
    # would be a loop, and a gate that cannot be satisfied gets forced.
    if ctx.payload.get("stop_hook_active"):
        return Verdict.na("already raised this turn")
    if ctx.session is None:
        return Verdict.na("no session")

    state = str(ctx.session.get("state") or "")
    session_terminal = _terminal_states(load_session_machine, ctx.manifest)
    if session_terminal is None:
        return _machine_unloadable_failure("session")
    if state in session_terminal:
        return Verdict.na(f"session is {state}")

    # "The work is done" is a claim the pipeline makes, not one inferred from
    # the diff. Inferring it would guess, and would guess wrong on the session
    # that is mid-refactor with three commits down. The machine judging that
    # claim is the one recorded ON the pipeline at start, not whatever the
    # manifest names today (AUD-02/03).
    pipeline_state = str((ctx.pipeline or {}).get("state") or "")
    if pipeline_state == ABANDONED:
        return Verdict.na("pipeline abandoned — nothing is being claimed as done")
    pipeline_terminal = _terminal_states(
        load_pipeline_machine,
        ctx.manifest,
        str((ctx.pipeline or {}).get("methodology") or "") or None,
    )
    if pipeline_terminal is None:
        # A skip here was the old behavior — "work is still in flight" on a
        # machine that could not even be loaded — which switched the closeout
        # gate off on a mistyped manifest (AUD-08).
        return _machine_unloadable_failure("pipeline")
    if pipeline_state not in pipeline_terminal:
        return Verdict.na(
            f"pipeline is {pipeline_state or 'not started'} — work is still in flight"
        )

    branch = str(ctx.session.get("branch") or "")
    if not branch:
        return Verdict.na("session owns no branch")
    # The `"master"` fallback here and the `""` in `_changed_set` read the
    # same field of the same record and answer differently, which looks like
    # drift and is not. The two questions have opposite failure polarities.
    # Here, a guessed base that is wrong costs a comparison against the wrong
    # ref, and the verdict NAMES the base it used, so a wrong guess is on
    # screen; guessing nothing would silently stop asking whether the work is
    # stranded, which is the whole point of the rule. In `_changed_set` a
    # guessed base would manufacture a touched set out of an unrelated
    # branch's history and hand it to a gate as fact, where answering `None`
    # leaves the declared set carrying the answer and, failing that, an
    # explicit refusal. `Session.base` also defaults to `"master"` in the
    # domain, so a record reaching either reader without one is a record
    # about which nothing is known — the case for refusing, not for guessing.
    base = str(ctx.session.get("base") or "master")

    ahead = git.commits_ahead(_repo_root(ctx), branch, base)
    if ahead is None:
        return Verdict.na(f"could not compare {branch} against {base}")
    if ahead == 0:
        return Verdict.clean(f"{branch} holds nothing {base} does not")

    # Asked here and nowhere earlier, deliberately: the unstranded path above is
    # untouched, so a merged branch answers exactly as it always did whatever
    # its checklist says.
    #
    # Under the model where a session outlives its host, "terminal pipeline AND
    # commits ahead" is the RESTING state at the end of every increment — a
    # plan spanning four host sessions parks with work on its branch three
    # times before it merges once. Refusing on that alone would fire on every
    # one of those turns until it was ignored, which is the failure this rule's
    # own narrowing to a terminal pipeline exists to avoid, one model change
    # later. What still separates parked from abandoned is whether the plan is
    # being WORKED, so that is the question. A session with no plan, or with a
    # finished one, falls through to the original answer byte for byte: an
    # empty checklist says nothing about where the commits live, and a complete
    # one says the opposite of parked.
    progress = plan_reader.progress(ctx.session.get("plan"))
    if progress.remaining:
        cold_days = _plan_cold_days(ctx)
        if cold_days is None:
            # `clean`, not `na`. The question was asked and answered: this work
            # is parked against a promise somebody recorded. `na` would claim
            # the rule had nothing to say about a session it just examined.
            return Verdict.clean(
                f"parked against an open plan — {progress.describe()}, "
                f"{ahead} commit(s) on {branch}",
                detail=f"Next up: {progress.remaining[0]['title']!r}. The plan "
                "moved recently, so these commits are where the next host "
                "session picks them up rather than where they get lost.",
            )
        return Verdict.fail(
            f"{ahead} commit(s) on {branch}, against a plan nobody has moved "
            f"in {int(cold_days)} day(s)",
            detail=f"{progress.describe()}, and the open entries have sat "
            "still long enough that 'parked' no longer explains them. Either "
            "the plan is out of date or the session is. Both are fixed by "
            "saying so; neither is fixed by the branch sitting there.",
            fixes=(
                "invariant session plan show",
                "invariant session plan done <n>     # it is finished",
                "invariant session plan remove <n>   # it is not going to happen",
                "invariant session review",
                "invariant session transition abandoned --reason '<why>'",
            ),
        )

    return Verdict.fail(
        f"{ahead} commit(s) on {branch} are not on {base}",
        detail="The pipeline says this work is finished and the turn is "
        "ending, but the commits live only on the session branch. Nobody "
        "outside this session is looking at that branch, so stopping here "
        "leaves the work where the next person to need it will not find it. "
        "Merging is the step that makes it real; teardown is the step that "
        "makes the session over.",
        fixes=(
            "invariant session review",
            "invariant session merge      # from the main checkout",
            "invariant session teardown   # removes the worktree AND the branch",
            "invariant session transition abandoned --reason '<why>'  # if dropped",
        ),
    )


@rule(
    "session.deliverables_complete",
    summary="A session lands only once the deliverables it recorded are done.",
    title="The plan of the task must be finished first",
    returns=Returns.ONCE,
    events=(),
)
def _deliverables_complete(ctx: RuleContext) -> Verdict:
    """The other half of "a session accumulates work across hosts and merges once".

    The model gained the first half — a plan the session carries between host
    sessions — and nothing enforced the second. The merge was reachable from
    any ``reviewed`` record, so what decided whether the work was finished was
    whichever host session happened to be looking at the time. This gate reads
    the list the operator wrote about their own work and asks whether they
    finished it.

    A machine gate, ``events=()``. Landing is a transition, and attaching this
    to ``stop`` as well would ask, on every turn of a session nowhere near
    merging, a question whose only honest answer then is "not yet".
    """
    if ctx.session is None:
        return Verdict.na("no session")

    state = str(ctx.session.get("state") or "")
    # Through the machine, exactly as `session.work_would_be_stranded` does it.
    # A skip on a gate a project holds at `block` reads as a pass, so a machine
    # that cannot be loaded FAILS here rather than stepping aside (AUD-08).
    session_terminal = _terminal_states(load_session_machine, ctx.manifest)
    if session_terminal is None:
        return _machine_unloadable_failure("session")
    if state in session_terminal:
        return Verdict.na(f"session is {state}")

    progress = plan_reader.progress(ctx.session.get("plan"))
    if not progress.total:
        # `na`, and neither of the two obvious alternatives. `clean` is the
        # vacuous green: an empty plan is not "the plan is finished", it is "no
        # plan was made", and this gate guards the merge. `fail` would make a
        # checklist mandatory for every session including a one-line chore, and
        # a gate that legitimate work must override routinely is what teaches
        # people to reach for `--force`.
        #
        # The message names the command that would ARM the gate rather than
        # saying "not applicable here", which tells a reader a gate went inert
        # and nothing about how to make it mean something (BUG_027).
        return Verdict.na(
            "this session recorded no deliverables, so there is nothing to "
            'finish — invariant session plan add "<what is owed>" arms this gate'
        )

    if progress.remaining:
        return Verdict.fail(
            f"{len(progress.remaining)} of {progress.total} deliverables are "
            "still open",
            detail="This session said what it was for and has not finished "
            "saying it. Open: "
            + ", ".join(f"{e['n']} {e['title']!r}" for e in progress.remaining[:5]),
            # `plan done` leads: this gate fires most often because work is
            # genuinely finished but unticked. `plan remove` retires the entry and
            # its number for good, so the checklist itself carries the decision.
            fixes=(
                "invariant session plan done <n>     # it is finished",
                "invariant session plan remove <n>   # it is not going to happen",
            ),
        )

    return Verdict.clean(f"{progress.done}/{progress.total} deliverables done")


# -- tested as it lands (ADR-046 D17) -----------------------------------
#
# The main branch comes in at the end, after the change was tested. Git says what
# came in: each recorded run names the commit it was made on, and that commit says
# where the branch then left its base. So a rebase by hand is seen as a
# `session sync` is.

#: How many files a held landing names.
_CAME_NAMED = 6


@dataclass(frozen=True)
class _Landing:
    """The work a session lands and the ground it lands on, as git has them."""

    tree: Path
    base: str
    tip: str
    #: The commit of the base branch the work stands on now.
    point: str
    #: The commits of the base branch the work stood on when its tests began and
    #: before its first sync; ``None`` for one git cannot find any more.
    before: tuple[str | None, ...]


def base_holds_the_work(ctx: RuleContext) -> bool:
    """Whether the base branch already holds the session's branch, so that
    nothing is left to land: after the fast-forward, or before a first commit."""
    session = ctx.session or {}
    branch, base = str(session.get("branch") or ""), str(session.get("base") or "")
    return bool(branch and base) and git.is_ancestor(ctx.cwd, branch, base) is True


@rule(
    "session.tested_as_landed",
    summary="What came in from the base branch is tested, and documents built, over the "
    "tree that lands.",
    title="What lands must be tested as it lands",
    returns=Returns.ONCE,
    events=(),
)
def _tested_as_landed(ctx: RuleContext) -> Verdict:
    """ADR-046 D17, asked at the merge.

    Where something came in from the base branch since the session's tests began
    and more than records did, the tests the session ran last are green over the
    very content that lands. Where documents came in and the session changed some
    too, the strict build is. A project where nothing came in is asked nothing.
    """
    session = ctx.session
    if session is None:
        return Verdict.na("no session")
    branch, base = str(session.get("branch") or ""), str(session.get("base") or "")
    if not branch or not base:
        return Verdict.na("this session has no branch to land")
    if base_holds_the_work(ctx):
        return Verdict.clean(f"{base} already holds this session's work")
    tree = change_tree(ctx)
    tip, point = git.resolve_commit(tree, branch), git.merge_base(tree, base, branch)
    if tip is None or point is None:
        return Verdict.fail(
            f"git cannot say what came in from {base}",
            detail=f"The commit where {branch} left {base} could not be read, so whether "
            "the tests ran over what lands is unknown.",
            fixes=("check the session's base branch is reachable",),
        )
    runs = [r for p in (*ctx.earlier_pipelines, ctx.pipeline) for r in _runs_of(p)]
    landing = _Landing(tree, base, tip, point, _stood_on(ctx, tree, base, runs))
    owed = [v for v in (_untested(ctx, landing, runs), _unbuilt(ctx, landing)) if v is not None]
    if not owed:
        return Verdict.clean("everything that came in was tested as it lands")
    return Verdict.fail(
        "; ".join(v.message for v in owed),
        detail=" ".join(v.detail for v in owed if v.detail),
        fixes=tuple(fix for v in owed for fix in v.fixes),
    )


def _runs_of(pipeline: Any) -> list[Mapping[str, Any]]:
    evidence = pipeline.get("evidence") if isinstance(pipeline, Mapping) else None
    runs = evidence.get("test_runs") if isinstance(evidence, Mapping) else None
    return [r for r in runs if isinstance(r, Mapping)] if isinstance(runs, list) else []


def _signed(run: Mapping[str, Any]) -> Mapping[str, Any]:
    tree = run.get("tree")
    return tree if isinstance(tree, Mapping) else {}


def _stood_on(
    ctx: RuleContext, tree: Path, base: str, runs: Sequence[Mapping[str, Any]]
) -> tuple[str | None, ...]:
    """The first commit of the base branch the session's runs stood on, and the
    first its syncs moved it from."""
    first = next((str(s["commit"]) for s in map(_signed, runs) if s.get("commit")), None)
    return (
        *([git.merge_base(tree, base, first)] if first else []),
        *_synced_from(ctx, "from")[:1],
    )


def _came_in(landing: _Landing) -> list[str] | None:
    """Every file the base branch brought since the earliest place the work is
    known to have stood; ``None`` when git cannot read one of them."""
    came: set[str] = set()
    for origin in landing.before:
        if origin == landing.point:
            continue
        found = git.changed_blobs(landing.tree, origin, landing.point) if origin else None
        if found is None:
            return None
        came.update(found)
    return sorted(came)


def _more_than_records(ctx: RuleContext, names: Iterable[str]) -> list[str]:
    """``names`` without the backlog, the documents, the memory, the queue with its
    plan page, the reports and the sweeps. What the project is judged by is never
    only a record, wherever it lies."""
    manifest = ctx.manifest
    places = _in_the_tree(ctx, [
        manifest.get(key) for record in ("docs", "backlog", "memory", "reports", "sweeps", "queue")
        for key in RECORD_PATH_KEYS[record]
    ] + [_docs_source(ctx)])
    judged = manifest.policy_files()
    return [n for n in names if _inside_any(n, judged) or not _inside_any(n, places)]


def _docs_source(ctx: RuleContext) -> str | None:
    """The documents project's folder in the tree in hand, or ``None``: none, or
    one that is kept in a store."""
    from . import needs  # local: one reader of the docs project's needs

    if _docs_in_store(ctx.manifest):
        return None
    tree = change_tree(ctx)
    source = needs.srcdir_of(ctx.manifest, tree)
    return _tree_relative(ctx, tree, source) if source is not None else None


def _in_the_tree(ctx: RuleContext, places: Iterable[Any]) -> list[str]:
    in_tree = _tree_speller(ctx, change_tree(ctx))
    found = (in_tree(str(place)) for place in places if place)
    return [place for place in found if place is not None]


def _inside_any(name: str, places: Iterable[str]) -> bool:
    return any(name == place or name.startswith(f"{place}/") for place in places)


def _run_green(run: Mapping[str, Any]) -> bool:
    """A green run ``test.all_pass`` would believe."""
    return bool(run.get("passed")) and run.get("executed") != 0 and not run.get("hazards")


#: What ``git.tree_signature`` answers for a tree with nothing uncommitted: the
#: digest of nothing. A run recorded before its files were named is read by it.
_NOTHING_UNCOMMITTED = hashlib.sha256().hexdigest()


def _ran_over(ctx: RuleContext, landing: _Landing, run: Mapping[str, Any]) -> bool:
    """Whether ``run`` tested what lands: every file that is more than a record
    had the content it has in the work's last commit, committed by then or not."""
    signed = _signed(run)
    commit = str(signed.get("commit") or "")
    loose, moved = signed.get("dirty"), signed.get("moved") or ()
    if not isinstance(loose, Mapping):
        if signed.get("before") != _NOTHING_UNCOMMITTED:
            return False
        loose = {}
    if not commit or signed.get("commit_after") != commit:
        return False
    changed = git.changed_blobs(landing.tree, commit, landing.tip)
    if changed is None:
        return False
    for name in _more_than_records(ctx, sorted({*changed, *loose, *moved})):
        if name in changed:
            was, lands = changed[name]
            if name in moved or loose.get(name, was) != lands:
                return False
        elif git.exists_at(landing.tree, commit, name) is not False:
            # Tested with content no commit has. A file no commit has either way,
            # such as a scratch file, lands nowhere.
            return False
    return True


def _untested(
    ctx: RuleContext, landing: _Landing, runs: Sequence[Mapping[str, Any]]
) -> Verdict | None:
    """What the session's tests still owe, or ``None``."""
    if not runs:
        return None  # it ran no tests, so there are none to run again
    came = _came_in(landing)
    more = _more_than_records(ctx, came) if came is not None else None
    if more == []:
        return None
    over = 0
    while over < len(runs) and _ran_over(ctx, landing, runs[-1 - over]):
        over += 1
    fresh, earlier = list(runs[len(runs) - over:]), runs[:len(runs) - over]
    wanted = [
        s for s in (earlier[-1].get("selectors") or () if earlier else ())
        if isinstance(s, str) and not _taken_away(landing, s, came or ())
    ]
    open_ones = [s for s in wanted if not _green_over(fresh, s)]
    if fresh and _run_green(fresh[-1]) and not open_ones:
        return None
    if fresh and not _run_green(fresh[-1]):
        said = "the last test run over the tree that lands is not green"
    elif fresh:
        said = "a part of the tests this session ran last has not run over the tree that lands"
    else:
        said = "the tests this session ran last have not run over the tree that lands"
    what = (f"{len(more)} file(s) came in from {landing.base}" if more is not None
            else f"what came in from {landing.base} cannot be read")
    shown = ", ".join((more or [])[:_CAME_NAMED])
    left = len(more or []) - _CAME_NAMED
    return Verdict.fail(
        f"{what}, and {said}",
        detail=(f"Came in: {shown}" + (f", and {left} more." if left > 0 else ".")) if shown else "",
        fixes=(_test_line(ctx, landing, open_ones or wanted, more or []),),
    )


def _taken_away(landing: _Landing, selector: str, came: Sequence[str]) -> bool:
    """Whether the base branch removed the file ``selector`` names."""
    name = selector.partition("::")[0]
    return name in came and not (landing.tree / name).exists()


def _green_over(fresh: Sequence[Mapping[str, Any]], selector: str) -> bool:
    """Whether the latest of ``fresh`` that ran ``selector`` is green."""
    for run in reversed(fresh):
        if _run_scope(run) == "full" or selector in (run.get("selectors") or ()):
            return _run_green(run)
    return False


def _test_line(
    ctx: RuleContext, landing: _Landing, wanted: Sequence[str], came: Sequence[str]
) -> str:
    """The run that is owed, its selection filled in; never the whole suite.

    Where the last run named nothing, the session's own test files stand in, else
    those that came in, else what to choose tests for is said.
    """
    selected = list(wanted)
    if not selected:
        adapters = _ecosystem_adapters(ctx)
        own = git.changed_blobs(landing.tree, landing.point, landing.tip) or {}
        for names in (own, came):
            selected = [n for n in sorted(names)
                        if _is_test_file(adapters, Path(n)) and (landing.tree / n).is_file()]
            if selected:
                break
    line = "invariant pipeline test"
    if selected:
        return " ".join([line, *(f"--selector {shlex.quote(s)}" for s in selected)])
    return f"{line} --selector <test>   # tests of: {', '.join(came[:_CAME_NAMED])}"


def _unbuilt(ctx: RuleContext, landing: _Landing) -> Verdict | None:
    """What the strict build of the documents still owes, or ``None``: asked where
    documents came in, the session changed some too, and the project's own
    ``docs.builds_strict`` blocks."""
    if ctx.manifest.rule_level("docs.builds_strict") is not Level.BLOCK:
        return None
    came = _documents(ctx, _came_in(landing) or ())
    if not came or not _documents(
            ctx, git.changed_blobs(landing.tree, landing.point, landing.tip) or ()):
        return None
    build = _docs_builds_strict(replace(ctx, cwd=landing.tree))
    if build.ok or build.skipped:
        return None
    return replace(
        build, message=f"documents came in from {landing.base}, and {build.message}")


def _documents(ctx: RuleContext, names: Iterable[str]) -> list[str]:
    """Those of ``names`` that are pages of the documents project: no backlog
    entry, not the queue's plan page."""
    source = _docs_source(ctx)
    if source is None:
        return []
    others = _in_the_tree(ctx, [
        ctx.manifest.get("items.path"), ctx.manifest.get("items.closed_path"),
        posixpath.join(source, queue_reader.PLAN_PAGE)])
    return [n for n in names if _inside_any(n, (source,)) and not _inside_any(n, others)]


@rule(
    "session.branch_is_current",
    summary="A session branch has not fallen behind the base it will merge into.",
    title="A task must keep up with what has landed",
    returns=Returns.STEP,
    events=("stop",),
)
def _branch_is_current(ctx: RuleContext) -> Verdict:
    """"Rebase onto the local base after every commit" was prose until now.

    The model has always said it; nothing owned it, so nothing checked it, and
    a branch discovers it is behind at the moment of the fast-forward merge —
    the one step where the fix costs a rebase of work already declared done.

    ``warn`` in every profile, deliberately. A stale branch costs a rebase and
    never data, and a ``block`` here would fire whenever a peer landed
    anything: a gate whose trigger is somebody else's commit is a gate the
    person holding it cannot prevent, and one they will learn to ignore.
    """
    if ctx.session is None:
        return Verdict.na("no session")

    state = str(ctx.session.get("state") or "")
    session_terminal = _terminal_states(load_session_machine, ctx.manifest)
    if session_terminal is None:
        return _machine_unloadable_failure("session")
    if state in session_terminal:
        return Verdict.na(f"session is {state}")

    branch = str(ctx.session.get("branch") or "")
    if not branch:
        return Verdict.na("session owns no branch")
    base = str(ctx.session.get("base") or "master")

    # Argument order is the whole rule. `commits_ahead(cwd, X, Y)` counts what
    # X holds that Y does not, so "behind" is the base measured against the
    # branch — the opposite order to `session.work_would_be_stranded`, which
    # asks the same helper the other question a line away. Getting these the
    # wrong way round reports every session with work on it as stale.
    behind = git.commits_ahead(_repo_root(ctx), base, branch)
    if behind is None:
        # `na`, matching the sibling closeout rule: an unmakeable comparison
        # names the refs it could not compare, and this rule advises rather
        # than blocks, so there is nothing here for a silent skip to relax.
        return Verdict.na(f"could not compare {branch} against {base}")
    if behind == 0:
        return Verdict.clean(f"{branch} carries everything on {base}")

    return Verdict.fail(
        f"{branch} is {behind} commit(s) behind {base}",
        detail="Rebasing now resolves any conflict here, with this session's "
        "tests around it. Rebasing at the merge resolves it against work "
        "already declared reviewed, which is the same conflict at the worst "
        "moment to meet it.",
        fixes=("invariant session sync",),
    )


@rule(
    "session.teardown_complete",
    summary="A finished session's worktree is removed.",
    title="The copy of a finished task must be removed",
    returns=Returns.STEP,
    events=("stop",),
)
def _teardown_complete(ctx: RuleContext) -> Verdict:
    # Both ends of the lifecycle, because publishing is optional: a session
    # that merged and stopped there is just as finished as one that published,
    # and checking only the published state would exempt the common case.
    if ctx.session is None or ctx.session.get("state") not in {"merged", "pushed"}:
        return Verdict.na()
    state = ctx.session.get("state")
    worktree = ctx.session.get("worktree")
    if worktree and Path(worktree).exists():
        return Verdict.fail(
            f"the session {state} but its worktree still exists",
            detail="A worktree left behind keeps a branch alive and costs "
            "disk; the next session then works around it rather than in it.",
            fixes=("invariant session teardown",),
        )
    return Verdict.clean("worktree removed")


# -- pipeline rules ----------------------------------------------------


@rule(
    "pipeline.started_before_edit",
    summary="Editing happens inside a started pipeline.",
    title="Work must begin with the first step of its route",
    returns=Returns.STEP,
    events=("pre-tool-use",),
)
def _pipeline_started_before_edit(ctx: RuleContext) -> Verdict:
    if not ctx.is_edit:
        return Verdict.na(_NOT_AN_EDIT)
    if _is_outside_project(ctx, ctx.target_path):
        return Verdict.na("path is outside this project")
    if _is_exempt(ctx, ctx.target_path):
        return Verdict.na("path is exempt")
    if ctx.pipeline and ctx.pipeline.get("state"):
        return Verdict.clean(f"pipeline is in {ctx.pipeline['state']!r}")
    return Verdict.fail(
        "no pipeline is running, so this change has no recorded methodology",
        fixes=("invariant pipeline start --task '<what you are doing>'",),
    )


# -- the store's docs lock (ADR-014 D5, increment 4b) -------------------

#: The tool calls the docs lock governs: a read and every edit.
LOCKED_TOOLS = frozenset({"Read"}) | frozenset(EDIT_TOOLS)


@rule(
    "store.docs_lock_held",
    summary="A store's policy docs are read and written only under the session's docs lock.",
    title="Shared docs may be changed by one task at a time",
    returns=Returns.STEP,
    events=("pre-tool-use",),
)
def _store_docs_lock_held(ctx: RuleContext) -> Verdict:
    """A Read or an edit of a store policy path needs the path's unit held.

    The host has already granted a free unit on the spot (the session
    domain's ``docs_access``) before this runs, so a refusal here means the
    unit is busy, or taking it would break the global order. Memory and the
    other data records are outside the lock (ruling 20), and a call that
    resolves to no session is ungoverned, as every pre-tool-use rule treats
    one. A session resolved by a guess is still checked against the holder:
    holding the lock never turns a guess into a proof, and a guess that does
    not hold the unit is refused like any other (D5, "Attribution").
    """
    if ctx.tool_name not in LOCKED_TOOLS:
        return Verdict.na("not a Read, Edit or Write")
    target = ctx.target_path
    if target is None:
        return Verdict.na("no file path in this call")
    if getattr(ctx.manifest, "store", None) is None:
        return Verdict.na("this project keeps its records in its repository; no docs lock")
    if not target.is_absolute():
        target = ctx.cwd / target
    # Classified before the lock is built: a hook runs this on every tool
    # call, and only a governed path pays for opening the lease record.
    try:
        config = doclock.read_config(doclock.store_of(ctx.manifest))
        kind, unit = doclock.classify(ctx.manifest, config, target)
    except ManifestError as exc:
        return Verdict.fail(str(exc), fixes=("narrow one of the store's docs_lock areas",))
    if kind == doclock.DATA:
        return Verdict.na("a data record kept in the store: outside the docs lock (ADR-014 ruling 20)")
    if unit is None:
        return Verdict.na("not a store policy path")
    if ctx.session is None:
        return Verdict.na("this call resolves to no session, so it is ungoverned (ADR-014 D5)")
    sid = str(ctx.session.get("id"))
    try:
        standing = doclock.DocsLock(ctx.manifest, config=config).standing(sid, unit)
    except StateError as exc:
        return Verdict.fail(
            f"the store's docs lock cannot be read: {exc}",
            fixes=("invariant store status",),
        )
    if standing["held"]:
        return Verdict.clean(f"session {sid} holds {unit}")
    if standing["position"] is not None:
        why = (
            f"session {sid} is queued for {unit} at position {standing['position']}, "
            f"behind session {standing['holder']}"
        )
        fixes = (f"invariant docs lock --wait --id {sid}",)
    elif standing["holder"]:
        why = f"{unit} is held by session {standing['holder']}"
        fixes = (f"invariant docs lock {unit} --id {sid}",)
        if standing["stale"]:
            why += f", whose lease is stale ({standing['stale']})"
            fixes += (f"invariant docs lock --take-over {unit} --reason '<why>' --id {sid}",)
    else:
        why = (
            f"session {sid} does not hold {unit}, which was not taken for it here: "
            "a read takes a free unit only for a session the call proves, and never "
            "ahead of a unit the session waits for"
        )
        fixes = (f"invariant docs lock {unit} --id {sid}",)
    return Verdict.fail(
        why,
        detail="A store's docs are read, designed against and written under one "
        "exclusive lock per area, so no session designs on docs another is about "
        "to change (ADR-014 rulings 13 and 16).",
        fixes=fixes,
    )


@rule(
    "store.docs_lock_released",
    summary="A store's docs lock is released before the change leaves design.",
    title="The docs must be given back first",
    returns=Returns.STEP,
    events=(),
)
def _store_docs_lock_released(ctx: RuleContext) -> Verdict:
    """The exit gate on a design state in a store project (ADR-014 D5).

    The docs are read, designed against and written in one cycle under one
    lock, and the code work runs in parallel only after the units are
    released, so a session may not leave design while it holds a unit or
    waits for one. ``docs unlock`` refuses a unit with uncommitted changes,
    so passing here also means the doc update is on the store's main line.
    Injected only in a store project (``core/machines``); N/A in-repo.
    """
    if getattr(ctx.manifest, "store", None) is None:
        return Verdict.na("this project keeps its records in its repository; no docs lock")
    if ctx.session is None:
        return Verdict.na("no session, so no lease to release")
    sid = str(ctx.session.get("id"))
    try:
        out = doclock.DocsLock(ctx.manifest).outcome(sid)
    except (StateError, ManifestError) as exc:
        return Verdict.fail(
            f"the store's docs lock cannot be read: {exc}",
            fixes=("invariant store status",),
        )
    if not out.held and not out.waiting and not out.pending:
        return Verdict.clean(f"session {sid} holds and waits for no unit of the store's docs lock")
    parts = []
    if out.held:
        parts.append(f"holds {', '.join(out.held)}")
    if out.waiting:
        parts.append(
            f"is queued for {out.waiting['unit']} at position {out.waiting['position']}"
        )
    elif out.pending:
        parts.append(f"waits for {', '.join(out.pending)}")
    return Verdict.fail(
        f"session {sid} {' and '.join(parts)} of the store's docs lock",
        detail="The doc update is written and committed at the end of design, and "
        "the units released before implementation, so the next session reads the "
        "latest docs while this one's code work runs (ADR-014 D5).",
        fixes=(
            f"invariant docs unlock --id {sid}",
            (
                "commit the doc update in the store first: docs unlock refuses a "
                "unit with uncommitted changes"
            ),
        ),
    )


@rule(
    "pipeline.complete",
    summary="The methodology ran to its end before the work lands.",
    title="Every step of the route must be taken first",
    returns=Returns.ONCE,
    events=(),
)
def _pipeline_complete(ctx: RuleContext) -> Verdict:
    """The gate that makes every other pipeline gate mandatory.

    ``pipeline.started_before_edit`` proved a pipeline exists. Nothing proved
    it ever moved. Starting one in ``designing`` satisfied that rule for the
    rest of the session, and two sessions merged and tore down with their
    pipeline still in its initial state — which silently skipped every gate the
    methodology owns, because all of them are EXIT gates on states nobody was
    required to pass through: the red state's failing test, the green state's
    green suite, the review state's coverage, privacy, docs and agent checks.

    One gate closes all of it. The machine's ``next`` lists already forbid
    skipping a state, so requiring the pipeline to be TERMINAL before the work
    lands transitively requires every exit gate along the way. Nothing here
    re-derives what those gates decided; it requires that they were asked.
    """
    if ctx.pipeline is None or not ctx.pipeline.get("state"):
        return Verdict.fail(
            "no pipeline ran for this work",
            detail="The methodology is what makes the review gates apply. "
            "Without one, nothing recorded how this change was arrived at.",
            fixes=("invariant pipeline start --task '<what you are doing>'",),
        )

    state = str(ctx.pipeline.get("state"))
    if state == ABANDONED:
        return Verdict.fail(
            "the pipeline was abandoned",
            detail="Abandoning is how work is dropped, not how it lands. A "
            "session carrying an abandoned pipeline is asking to merge work "
            "whose methodology was called off.",
            fixes=(
                "invariant pipeline start --task '<what you are doing>'",
                "invariant session transition abandoned --reason '<why>'  # if dropped",
            ),
        )

    try:
        # The machine recorded on the pipeline at start, falling back to the
        # manifest for records that predate the pin (AUD-02/03).
        machine = load_pipeline_machine(
            ctx.manifest, str(ctx.pipeline.get("methodology") or "") or None
        )
    except InvariantError as exc:
        # This used to skip, non-blocking — the gate whose own docstring calls
        # it "the gate that makes every other pipeline gate mandatory" stepped
        # aside on a mistyped `methodology.pipeline` (AUD-08).
        return Verdict.fail(
            f"the pipeline machine could not be loaded: {exc}",
            detail="Whether this methodology ran to its end cannot be judged "
            "without its machine, and an unanswerable question is not a pass.",
            fixes=(
                "invariant doctor",
                "check methodology.pipeline and methodology.extra_machines in the manifest",
            ),
        )

    if state in machine.terminal:
        return Verdict.clean(f"pipeline reached {state!r}")

    remaining = ", ".join(machine.next_states(state)) or "(none)"
    return Verdict.fail(
        f"the pipeline is still in {state!r}",
        detail="Every gate this methodology owns is an exit gate on a state "
        "further along, so landing from here skips all of them rather than "
        "passing them. Walk it forward, or abandon it deliberately.",
        fixes=(
            f"invariant pipeline gates      # what {state!r} owes",
            f"invariant pipeline advance <{remaining}>",
        ),
    )


# -- agent rules -------------------------------------------------------
#
# Installing an agent and using one are different events, and only the second
# is worth anything. These gates read the invocations the host recorded, in the
# same spirit as the docs-first gate: what happened, not what was intended.


def _role_members(manifest: Manifest, role: str) -> list[str]:
    """The agents ``agents.roles.<role>`` names. The one reading of the mapping."""
    return [str(a) for a in (manifest.get(f"agents.roles.{role}") or [])]


def judge_configured(manifest: Manifest) -> bool:
    """Whether ``agents.roles.judge`` names an agent (ADR-040 D6): the one
    reading the judge gate and the oversight paragraph share. The engine's
    default names none, so a project that has not rolled out is unchanged."""
    return bool(_role_members(manifest, "judge"))


def gated_roles_of(manifest: Manifest, agent: str) -> list[str]:
    """The gated roles ``agent`` is configured for, whose gate is not off.

    Read from the same mapping, through the same helper, that the
    ``agents.*_ran`` gates read, so the warning and the gate cannot disagree
    about which agents count. A role whose gate is ``off`` asks for no
    evidence, so it is left out.
    """
    return [
        role
        for role, gate in GATED_ROLES.items()
        if manifest.rule_level(gate) is not Level.OFF
        and agent in _role_members(manifest, role)
    ]


def _begun_again(ctx: RuleContext) -> tuple[str, str]:
    """The lines that end this run and start it anew on the same branch: what
    mends a check of how the work was done, which later work cannot."""
    pipeline = ctx.pipeline or {}
    methodology = str(pipeline.get("methodology") or "")
    try:
        machine = load_pipeline_machine(ctx.manifest, methodology or None)
        ended = next(iter(machine.states_with_role(ABANDON_ROLE)), "abandoned")
    except InvariantError:
        ended = "abandoned"
    return (f"invariant pipeline advance {ended}",
            f"invariant pipeline start --methodology {methodology} --task '<what you are doing>'"
            if methodology else "invariant pipeline start --task '<what you are doing>'")


def _forbidden_model_verdict(
    ctx: RuleContext, agents: Sequence[str], message: str, rule_id: str
) -> Verdict:
    """The failure for work done on a model ``host.forbidden_models`` forbids.

    DEC_ADR_030_D4, D5: the agents' work is in this pipeline whatever ran
    after it, so another run does not clear it. It blocks whatever level the
    gate is configured at (ruling 4, the floor). Its fix is another pipeline.
    """
    named = "; ".join(f"{agent} on {ctx.forbidden_agents[agent]}" for agent in agents)
    failed = Verdict.fail(
        message,
        detail=(
            f"The audit observed {named}, which the forbidden-model list "
            f"({', '.join(ctx.forbidden_models)}) forbids. Work done on a forbidden "
            f"model does not satisfy {rule_id}, in any profile, and a later run "
            f"does not undo it."
        ),
        fixes=(
            *_begun_again(ctx),
            "do the work again there on an allowed model; the list is host.forbidden_models",
        ),
    )
    return replace(failed, floor=Level.BLOCK)


def _agent_role_gate(ctx: RuleContext, role: str, purpose: str) -> Verdict:
    configured = _role_members(ctx.manifest, role)
    if not configured:
        return Verdict.na(f"no agent is configured for the {role!r} role")

    ran = [str(a) for a in (ctx.evidence("agents_run", []) or [])]
    matched = [a for a in ran if a in configured]
    counted = [a for a in matched if a not in ctx.forbidden_agents]
    if counted:
        return Verdict.clean(f"{', '.join(counted)} ran in this pipeline")
    if matched:
        return _forbidden_model_verdict(
            ctx, sorted(set(matched)), f"no {role} agent ran on an allowed model in this pipeline",
            GATED_ROLES[role],
        )

    detail = (
        f"{purpose} A subagent carries the project's own procedure; doing the "
        f"work inline reaches the same files by a route nothing checked."
    )
    if ran:
        detail += f" Agents that did run here: {', '.join(ran)}."
    return Verdict.fail(
        f"no {role} agent ran in this pipeline",
        detail=detail,
        fixes=(
            f"dispatch one of: {', '.join(configured)}",
            f"or retune agents.roles.{role} if this project does not use one",
        ),
    )


@rule(
    "agents.design_agent_ran",
    summary="A design agent was dispatched before the design state was left.",
    title="The design agent must run",
    returns=Returns.ONCE,
    events=(),
)
def _agents_design_ran(ctx: RuleContext) -> Verdict:
    return _agent_role_gate(
        ctx,
        "design",
        "The design agent is what reads the architecture docs before planning "
        "against them.",
    )


@rule(
    "agents.review_agent_ran",
    summary="A review agent was dispatched before the review state was left.",
    title="The inspection agent must run",
    returns=Returns.ONCE,
    events=(),
)
def _agents_review_ran(ctx: RuleContext) -> Verdict:
    return _agent_role_gate(
        ctx,
        "review",
        "The review agent is what checks the change against the project's "
        "compliance checklist before it is committed.",
    )


@rule(
    "agents.judge_agent_ran",
    summary="A guideline judge was dispatched before the change landed.",
    title="The judge agent must run",
    returns=Returns.ONCE,
    events=(),
)
def _agents_judge_ran(ctx: RuleContext) -> Verdict:
    """ADR-040 D6, ruling 3: where a judge role is configured, the judge records
    the verdicts and the review agent lands, so the landing asks that a judge
    ran. Never who recorded a verdict (ADR-012 D1 item 2). With no ruleset no
    verdict is owed, so there is nothing for a judge to do."""
    if judge_configured(ctx.manifest) and not ctx.manifest.get("guidelines.ruleset"):
        return Verdict.na(
            "no guidelines ruleset is configured, so no verdict is owed and no judge is needed"
        )
    return _agent_role_gate(
        ctx,
        "judge",
        "The judge is what records the guideline verdicts, so that the agent "
        "that lands the change is not the one that judged it.",
    )


@rule(
    "agents.gated_dispatch_has_pipeline",
    summary="A design or review agent is dispatched into a running pipeline.",
    title="Design and inspection must belong to a task",
    returns=Returns.STEP,
    events=("pre-tool-use",),
)
def _agents_gated_dispatch_has_pipeline(ctx: RuleContext) -> Verdict:
    """Say, before the dispatch, that it will not count as evidence (IDEA_020).

    The PostToolUse notice says the same thing after the agent has done its
    work, when the only remedy left is to start a pipeline and dispatch again.
    This is the point where starting the pipeline first is still cheap.

    A rule rather than a branch in the host, so a project can retune it like
    any other advisory. Every shipped profile grades it ``warn``: the dispatch
    is legitimate and is never refused, and evidence recorded against the
    session is deliberately NOT carried into a later pipeline.

    Speaks under the same conditions as the PostToolUse notice. No session
    bound to the call means nobody is working under the gates, so it is silent.
    "No pipeline" means the same as ``record_agent_run``'s ``NO_PIPELINE``: no
    current pipeline record at all.
    """
    agent = ctx.dispatched_agent
    if agent is None:
        return Verdict.na("not screened: this call is not an agent dispatch")
    roles = gated_roles_of(ctx.manifest, agent)
    if not roles:
        return Verdict.na(f"{agent} holds no gated role")
    if ctx.session is None:
        return Verdict.na("no session is bound to this dispatch, so no gate waits for it")
    if ctx.pipeline is not None:
        return Verdict.clean(f"pipeline is in {ctx.pipeline.get('state')!r}")

    named = " and ".join(roles)
    methodology = ctx.manifest.get("methodology.pipeline") or "<methodology>"
    return Verdict.fail(
        f"{agent} ({named} role) is being dispatched with no pipeline running, "
        f"so its run will NOT count as evidence for a pipeline started later",
        detail=f"Session {ctx.session.get('id')} has no pipeline. "
        f"{', '.join(GATED_ROLES[r] for r in roles)} will not find this dispatch, "
        "and repeating it is the only way to satisfy them. The dispatch still "
        "goes ahead. If the agent starts the pipeline itself, its own calls "
        "after that are recorded and this does not apply.",
        fixes=(
            (
                f"invariant pipeline start --methodology {methodology} "
                "--task \"<what you are doing>\" first, then dispatch"
            ),
        ),
    )


# -- agents.rendered_current ----------------------------------------------
#
# Whether each library agent's installed copy is what the host would render
# now (ADR-012 D8, the A6 ruling 10). The answer is the host's install plan,
# the one `agents install --dry-run` prints, so "current" means one thing
# everywhere. `core/` may not import a host, so the plan reaches the rule as a
# callable on the rule context. The host's own `doctor` row is the same
# function over the same plan (`agents_currency`), so the row and the rule
# cannot disagree.

#: The command an agent copy is brought current with.
AGENTS_REPAIR = "invariant agents install"

#: The fix for an edited agent copy (ADR-012 D8): an overlay survives every
#: upgrade, and an edit to an installed copy does not.
AGENT_OVERLAY_FIX = (
    "move the edit into an overlay (agents.overlays) so it survives upgrades, "
    "or a model line into agents.tiers and host.tier_map"
)


@dataclass(frozen=True)
class AgentCopy:
    """One library agent's installed copy, as the host's install plan reads it."""

    name: str
    #: The host's word for how the copy stands against the render: current,
    #: absent, edited locally, installed from an older version, unreadable.
    state: str
    #: The host's answer, and all a rule reads of how a copy stands. A difference
    #: only in a capability hint is current (the A7 ruling 6), so no rule can
    #: tell a hint from anything else.
    current: bool
    #: Changed after an install wrote it: the one copy an install skips.
    edited: bool = False
    #: For a stale copy, which input moved: the library, the overlay, both,
    #: or the renderer.
    why: str | None = None


def agents_currency(plan: Callable[[], Sequence[AgentCopy]]) -> Verdict:
    """How the library agents' installed copies stand against the render now.

    The one judgement: ``agents.rendered_current`` and the host's ``library
    agents current`` row both ask it, of the same plan. A plan the host
    refuses (an overlay that does not apply, a shipped source that does not
    parse, an ``agents.library`` name the library does not ship) fails it,
    naming the refusal, rather than raising: the install the fix points at
    refuses the same thing.
    """
    try:
        copies = list(plan())
    except InvariantError as exc:
        return Verdict.fail(
            f"the library agents cannot be checked: {exc}",
            detail=f"This is what `{AGENTS_REPAIR}` refuses, so installing could "
            "not bring them current until it is fixed.",
            fixes=(f"fix what is named, then: {AGENTS_REPAIR}",),
        )
    if not copies:
        return Verdict.na("agents.library names no library agent")
    stale = [copy for copy in copies if not copy.current]
    if not stale:
        return Verdict.clean(f"{len(copies)} library agent(s) current against the render")
    named = "; ".join(
        f"{copy.name} ({copy.state})" + (f" — {copy.why}" if copy.why else "")
        for copy in stale
    )
    edited = any(copy.edited for copy in stale)
    fixes = []
    if any(not copy.edited for copy in stale):
        fixes.append(AGENTS_REPAIR)
    if edited:
        fixes.append(f"{AGENT_OVERLAY_FIX}, then: {AGENTS_REPAIR} --overwrite-local")
    return Verdict.fail(
        f"{len(stale)} of {len(copies)} library agent(s) not current against the "
        f"render: {named}",
        detail=" ".join([
            *(
                ["your edits are kept: an install skips an edited copy and names it."]
                if edited
                else []
            ),
            (
                "Each copy is judged against the host's render of its neutral source "
                "and overlay (ADR-012 D8). This rule reports; it never installs."
            ),
        ]),
        fixes=tuple(fixes),
    )


@rule(
    "agents.rendered_current",
    summary="Every library agent's installed copy is what the host would render now.",
    title="The installed agents must be up to date",
    returns=Returns.CHANGE,
    events=(),
)
def _agents_rendered_current(ctx: RuleContext) -> Verdict:
    """ADR-012 D8 and the A6 ruling 10. It reports and never installs.

    The plan is the host adapter's, handed in by the CLI; with no adapter for
    ``host.kind`` there is nothing rendered to compare, and the rule is N/A.
    """
    if ctx.host_agent_plan is None:
        return Verdict.na(
            f"host.kind {ctx.manifest.get('host.kind')!r} has no host adapter, "
            f"so no library agent is rendered"
        )
    return agents_currency(ctx.host_agent_plan)


# -- docs rules --------------------------------------------------------


#: Rules no machine names and nothing injects, reached instead through a
#: `doctor` row whose level the rule's own decides: `warn` warns, `block`
#: fails the row, `off` removes it (ADR-016 D3). The fourth route a graded
#: rule may be reached by. ``docs.plan_current`` (ADR-032 increment 6) is the
#: second: the plan page is the project's, not a change's.
DOCTOR_ROW_RULES = frozenset({"docs.assessment", "docs.plan_current"})


@rule(
    "docs.assessment",
    summary="The architecture docs have every required section, name every "
    "source area, and link only to files that exist.",
    title="The architecture docs must be complete",
    returns=Returns.CHANGE,
    events=(),
)
def _docs_assessment(ctx: RuleContext) -> Verdict:
    """ADR-016 D3: the assessment's gaps, for `doctor`'s `docs assessment` row.

    Never injected into a pipeline: `doctor` asks it directly, as it asks the
    guidelines rules, and `invariant check` can. The assessment is the docs
    domain's, read here at call time as the memory rules read theirs.
    """
    from ..domains.docs import assess  # local: avoids a cycle

    assessment = assess(ctx.manifest)
    if not assessment.checks:
        return Verdict.na("every check is off (docs.assess.checks: [])")
    if not assessment.gaps:
        return Verdict.clean(
            f"no gaps in {assessment.location} ({', '.join(assessment.checks)})"
        )
    return Verdict.fail(
        assessment.summary(),
        detail=assessment.row_detail(),
        fixes=("close each gap it names: invariant docs assess",),
    )


@rule(
    "docs.read_architecture",
    summary="The architecture docs were read before designing the change.",
    title="The architecture docs must be read first",
    returns=Returns.ONCE,
    events=(),
)
def _docs_read_architecture(ctx: RuleContext) -> Verdict:
    docs_root = _docs_root(ctx)
    if not docs_root.exists():
        return Verdict.fail(
            f"no architecture docs at {_rel(docs_root, _repo_root(ctx))}",
            detail="Dependency knowledge derived from file search is guesswork "
            "that goes stale silently. This library treats a maintained "
            "architecture doc as a precondition rather than a nicety.",
            fixes=(f"create {_rel(docs_root, _repo_root(ctx))} and describe the layers",),
        )
    rows = ctx.evidence("docs_read", []) or []
    if _docs_in_store(ctx.manifest):
        return _docs_read_under_lease(ctx, rows, docs_root)
    read = [Path(p) for p in (_read_path(r) for r in rows) if p]
    # Every tree of this repository, not only the one the CLI is standing in.
    # A session has two copies of each document and the recording step can
    # only ever write the WORKTREE spelling while sessions are live — a
    # main-checkout path resolves by guess and is dropped by the `proven`
    # guard, which is BUG_028's rule and is not the thing to change. Testing
    # against the caller's own tree therefore made the two accepted sets
    # disjoint whenever the gate was run from the main checkout: no read the
    # agent could perform satisfied it, and the remedy line advised the read
    # that had just been discarded (BUG_046).
    roots = docs_roots(ctx.manifest, ctx.cwd)
    inside = [p for p in read if _reads_a_doc(ctx, p, roots)]
    if inside:
        return Verdict.clean(f"{len(inside)} architecture doc(s) read")
    return Verdict.fail(
        "no architecture doc has been read in this pipeline",
        detail="The diagrams are the authoritative dependency map; reading "
        "them is what makes the plan trustworthy.",
        fixes=(f"read the relevant doc under {_rel(docs_root, _repo_root(ctx))}",),
    )


def _docs_read_under_lease(ctx: RuleContext, rows: list, docs_root: Path) -> Verdict:
    """``docs.read_architecture`` for docs kept in a store (ADR-014 D5, 4b).

    A read counts only when it was made under a lease the session holds or
    held: its row names a lease one of the session's spans ran under. A read
    of the store's docs without the lock is exactly the stale design ruling
    13 forbids, so it is not evidence, and the failure says how many such
    reads were set aside.
    """
    roots = docs_roots(ctx.manifest, ctx.cwd)
    leases = _session_leases(ctx.session)
    under, without = 0, 0
    for row in rows:
        path = _read_path(row)
        if path is None or not _reads_a_doc(ctx, Path(path), roots):
            continue
        lease = row.get("lease") if isinstance(row, Mapping) else None
        if lease and str(lease) in leases:
            under += 1
        else:
            without += 1
    if under:
        return Verdict.clean(f"{under} architecture doc(s) read under the docs lock")
    where = _rel(docs_root, _repo_root(ctx))
    if without:
        return Verdict.fail(
            f"{without} architecture doc read(s) in the store were made without "
            "the docs lock, so none counts",
            detail="A read of the store's docs counts only under a lease this "
            "session holds or held (ADR-014 D5): the read, the design and the "
            "doc update are one cycle under one lock.",
            fixes=(f"invariant docs lock <area or path under {where}>, then read it again",),
        )
    return Verdict.fail(
        "no architecture doc has been read in this pipeline",
        detail="The diagrams are the authoritative dependency map; reading "
        "them is what makes the plan trustworthy. The docs are in the store, "
        "so the read is made under its docs lock.",
        fixes=(f"read the relevant doc under {where}; the read takes its unit when it is free",),
    )


@dataclass(frozen=True)
class _Structural:
    """``docs.updated``'s answer to "is this change structural" (BUG_064,
    BUG_102), as :func:`_structural_change` gives it.

    ``source`` is the structural source, project-relative; ``outside_docs``
    every changed path outside the architecture docs; ``held`` names each
    path held out by the project's ``non_source`` or as test code.
    """

    source: frozenset[str]
    outside_docs: frozenset[str]
    held: tuple[str, ...]

    def clean_verdict(self) -> Verdict:
        """The clean verdict for a change with no structural source."""
        if self.outside_docs:
            return Verdict.clean(
                f"no structural change ({len(self.outside_docs)} non-source file(s))",
                detail="; ".join(self.held) or None,
            )
        return Verdict.clean("docs-only change")


def _structural_change(ctx: RuleContext, changed: Iterable[Path]) -> _Structural:
    """The one reading of a structural change: what ``docs.updated``,
    ``docs.area_documented``, ``docs.ahead_of_code`` and the design snapshot
    all ask (ADR-032 D6: the same function, not a second copy).

    Outside the architecture docs is not the same as structural: a backlog
    record, a release plan or a LICENSE read as "source changed" and blocked
    the chore and docs lanes on a doc nobody could honestly write (BUG_064).
    The answer is NARROWER than the coverage gate's on purpose. That one asks
    whether a run could measure the path; this one asks whether a diagram
    could now be wrong, and a machine YAML or an API contract changes
    structure with no code beside it. Prose and repository metadata, then the
    project's own ``non_source`` assertion, named, as it is there.

    Test code is the one kind of code held out, and only on an adapter's
    positive claim. The documented architecture is the product's: its
    components, seams and flows. A change confined to the suite that
    measures them moves none of those, so the doc it demanded was one no
    change could honestly write, and a bugfix whose defect lived in a test
    harness had ``--force`` as its only landing (BUG_102). ADR-006 D2 already
    held a repro-only commit to the same reading. Named in the verdict, as
    ``non_source`` is: a harness some project does document is still visible
    to the reviewer, and a code path beside the tests keeps the block.
    """
    root = _repo_root(ctx)
    docs_root = _docs_root(ctx)
    outside_docs = {
        _relative_to_any(p, _coverage_roots(ctx))
        for p in changed
        if not _is_within(root / p, docs_root)
    }
    source, declared_non_source = _excluded_as_declared_non_source(
        ctx, {p for p in outside_docs if not _is_prose(p)}
    )
    source, held_as_tests = _excluded_as_test_code(ctx, source)
    return _Structural(
        source=frozenset(source),
        outside_docs=frozenset(outside_docs),
        held=(*declared_non_source, *held_as_tests),
    )


@rule(
    "docs.updated",
    summary="A structural change updates the architecture docs.",
    title="The architecture docs must follow the change",
    returns=Returns.ONCE,
    events=(),
)
def _docs_updated(ctx: RuleContext) -> Verdict:
    docs_root = _docs_root(ctx)
    # This is an EXIT gate on the review state, so it runs when the work is
    # already committed and `git diff` reports nothing. Reading the working
    # tree alone made the one gate a methodology cannot opt out of return
    # "nothing changed" on every real end-of-phase evaluation (BUG_012).
    touched = _changed_set(ctx)
    changed = touched.paths
    if not changed:
        if not touched.answerable:
            return _unestablished_changed_set(touched)
        return Verdict.na("nothing changed")

    root = _repo_root(ctx)
    tree = _session_tree(ctx)
    docs_changed = [
        p for p in changed if _is_within(root / p, docs_root) and not _is_signpost(tree / p)
    ]
    structural = _structural_change(ctx, changed)
    if not structural.source:
        return structural.clean_verdict()
    if _docs_in_store(ctx.manifest):
        return _docs_updated_in_store(ctx, docs_root)
    if docs_changed:
        return Verdict.clean(f"{len(docs_changed)} doc file(s) updated alongside")
    return Verdict.fail(
        "source changed but no architecture doc did",
        detail="If this change adds a component, a dependency, or a data flow, "
        "the diagram is now wrong. Where it changes no structure, only the user "
        "can say so.",
        fixes=(f"update the relevant doc under {_rel(docs_root, root)}",),
    )


def _store_docs_counted(
    ctx: RuleContext, leg: _StoreLeg, wanted: Callable[[_StoreChange], bool]
) -> tuple[list[_StoreChange], list[str]]:
    """The store docs ``docs.updated`` counts as an update, and why each other
    one ``wanted`` keeps is set aside (ADR-014 D5, D9).

    A store doc counts when it was COMMITTED under a span of its unit which
    also holds a recorded read in that unit (the read and the write under one
    lease), or when the file did not exist when the unit was taken. The
    design snapshot asks the same (ADR-032 increment 3), so the two cannot
    count a store doc differently. ``leg`` is answerable; each counted change
    is listed once, by its store-relative path.
    """
    reads = {
        (str(row.get("lease")), str(row.get("unit")))
        for row in ctx.evidence("docs_read", []) or []
        if isinstance(row, Mapping) and row.get("lease") and row.get("unit")
    }
    counted: dict[str, _StoreChange] = {}
    set_aside: list[str] = []
    for change in leg.changes:
        if not wanted(change):
            continue
        if not change.committed:
            set_aside.append(f"{change.rel}: uncommitted in the store")
        elif (change.lease, change.unit) in reads:
            counted.setdefault(change.rel, change)
        elif git.exists_at(leg.root, change.start, change.rel) is False:
            # New in the span: there was nothing to read.
            counted.setdefault(change.rel, change)
        else:
            set_aside.append(
                f"{change.rel}: committed under {change.unit}, whose span holds no read of it"
            )
    return [counted[rel] for rel in sorted(counted)], sorted(set(set_aside))


def _unreadable_store_leg(leg: _StoreLeg, consequence: str) -> Verdict:
    """The verdict for a store leg git could not read (ADR-014 D9): a
    failure naming why, never the empty leg's N/A."""
    return Verdict.fail(
        f"the store leg's changes could not be read, so {consequence}",
        detail=f"{leg.problem}. An unanswered question is not a negative answer, "
        "and admitting the change on it would be.",
        fixes=("invariant store status", "invariant session status"),
    )


def _docs_updated_in_store(ctx: RuleContext, docs_root: Path) -> Verdict:
    """``docs.updated``'s "docs changed" half, read from the store leg (D9).

    The source changed on the repository leg. A store doc counts as its
    update only when it was COMMITTED under a span of its unit which also
    holds a recorded read in that unit (the read and the write under one
    lease, D5), or when the file did not exist when the unit was taken. An
    uncommitted doc, or one whose span holds no read, is named and does not
    count, so the gate blocks until the store carries the update.
    """
    leg = _store_leg(ctx)
    if not leg.answerable:
        return _unreadable_store_leg(leg, "the doc update cannot be found")
    counted_changes, aside = _store_docs_counted(
        ctx, leg, lambda change: _describes(change.path, docs_root)
    )
    counted = {change.rel for change in counted_changes}
    if counted:
        return Verdict.clean(
            f"{len(counted)} store doc file(s) committed under the docs lock with their read",
            detail="; ".join(aside) or None,
        )
    sid = str((ctx.session or {}).get("id") or "<id>")
    where = _rel(docs_root, _repo_root(ctx))
    return Verdict.fail(
        "source changed but no architecture doc in the store was committed under "
        "the docs lock with its read",
        detail=("; ".join(aside) + ". " if aside else "")
        + "The store's docs are read, designed against and written under one "
        "lease (ADR-014 D5): a doc counts when it is committed on the store's "
        "main line under a span of its unit that also holds a read in it.",
        fixes=(
            f"invariant docs lock <area or path under {where}> --id {sid}",
            "then read the doc, update it and commit it in the store under that lock",
        ),
    )


# -- docs ahead of the code (ADR-032 D6, increment 3) ---------------------------

#: The pipeline evidence key the design snapshots are kept under: one entry
#: for the advance the build began on (``core/machines.begins_build``),
#: appended by ``domains/pipeline``.
DESIGN_SNAPSHOTS = "design_snapshots"

#: How many paths a notice or a verdict names before it counts the rest.
_NAMED_PATHS = 5

#: The verdict a structural change gets when no design document led it.
NOT_AHEAD = "the design documents were not changed before the build began"


def _named(paths: Sequence[str]) -> str:
    """``paths`` joined, the first :data:`_NAMED_PATHS` named and the rest counted."""
    shown = ", ".join(paths[:_NAMED_PATHS])
    rest = len(paths) - _NAMED_PATHS
    return f"{shown}, and {rest} more" if rest > 0 else shown


@dataclass(frozen=True)
class _Differing:
    """What differs from the merge base on the repository leg, or why that
    cannot be said (``problem``)."""

    paths: tuple[Path, ...] = ()
    problem: str | None = None


def _work_tip(ctx: RuleContext) -> str:
    """The tip that carries the session's work, as ``_repo_changed_set``
    names it: the session's branch when the caller is not standing on it."""
    branch = str((ctx.session or {}).get("branch") or "")
    return branch if branch and git.current_branch(ctx.cwd) != branch else "HEAD"


def _differing_from_base(ctx: RuleContext) -> _Differing:
    """Every path that differs from the merge base: the session tree's working
    changes, untracked files included (a doc written in design is often new),
    and the branch's commits since the merge base.

    Not the session's declared file set, which ``_changed_set`` also reads:
    a declared path is one the session means to touch, not one that differs,
    and the snapshot says what differs. An unreadable range or status is a
    problem, never an empty answer.
    """
    base = str((ctx.session or {}).get("base") or "")
    if not base:
        return _Differing(problem="the session records no base branch to compare with")
    committed = git.branch_files(ctx.cwd, base, _work_tip(ctx))
    if committed is None:
        return _Differing(
            problem=f"the branch's commits could not be read against base {base!r}"
        )
    dirty = git.dirty_paths(_session_tree(ctx))
    if dirty is None:
        return _Differing(problem="the working tree's changes could not be read")
    seen = {str(path): Path(path) for path in [*committed, *map(Path, dirty)]}
    return _Differing(paths=tuple(sorted(seen.values(), key=str)))


def _content_digest(path: Path) -> str | None:
    """The first twelve hex of the SHA-256 of the file's bytes, ``None`` for
    a file that is not there (a deleted doc)."""
    try:
        return hashlib.sha256(path.read_bytes()).hexdigest()[:12]
    except OSError:
        return None


def _holds_decision(ctx: RuleContext, path: Path) -> bool:
    """Whether the ``.rst`` page at ``path`` holds a need of the decision
    role: one of its directives (``core/docformat``) is a directive the
    project's types map to that role (``core/needs``)."""
    from . import needs  # local: one reader of the docs project's types

    if path.suffix != ".rst":
        return False
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return False
    wanted = needs.directives_of(needs.types_of(ctx.manifest), ("decision",))
    return any(directive.name in wanted for directive in rst_directives(text))


def _repo_design_docs(ctx: RuleContext, paths: Iterable[Path]) -> list[dict[str, Any]]:
    """Each differing path that is a design document: under ``paths.docs`` in
    the session's tree, or a page there holding a decision need."""
    tree = _session_tree(ctx)
    relative = _docs_relative(ctx.manifest, ctx.cwd)
    docs_root = tree / relative if relative is not None else ctx.manifest.path_for("docs")
    found: list[dict[str, Any]] = []
    for rel in paths:
        path = tree / rel
        if _describes(path, docs_root) or _holds_decision(ctx, path):
            found.append({"path": Path(rel).as_posix(), "digest": _content_digest(path)})
    return found


def _store_design_docs(ctx: RuleContext) -> dict[str, Any]:
    """The snapshot's documents in a store project: the store leg's docs, as
    ``docs.updated`` counts them (``_store_docs_counted``)."""
    leg = _store_leg(ctx)
    if not leg.answerable:
        return {"leg": STORE_LEG, "answerable": False, "problem": leg.problem, "docs": []}
    docs_root = _docs_root(ctx)
    counted, _ = _store_docs_counted(
        ctx,
        leg,
        lambda change: _describes(change.path, docs_root) or _holds_decision(ctx, change.path),
    )
    docs = [{"path": change.rel, "digest": _content_digest(change.path)} for change in counted]
    return {"leg": STORE_LEG, "docs": docs}


def design_snapshot(ctx: RuleContext) -> dict[str, Any]:
    """The design documents differing from the merge base, and whether any
    structural source does (ADR-032 D6, :need:`DEC_ADR_032_I3`).

    What ``domains/pipeline`` records on the edge a pipeline's build begins
    on, and what ``docs.ahead_of_code`` reads live while the build has not
    begun (:need:`DEC_ADR_032_B169`). Read from the tree, so every host gets the same
    answer. ``docs`` holds ``{path, digest}`` for each design document;
    ``answerable`` false names its ``problem`` and holds no documents.
    """
    differing = _differing_from_base(ctx)
    snapshot: dict[str, Any] = {
        "leg": REPO_LEG,
        "answerable": differing.problem is None,
        "problem": differing.problem,
        "docs": [],
        "source_changed": False,
    }
    if differing.problem is not None:
        return snapshot
    snapshot["source_changed"] = bool(_structural_change(ctx, differing.paths).source)
    if _docs_in_store(ctx.manifest):
        snapshot.update(_store_design_docs(ctx))
    else:
        snapshot["docs"] = _repo_design_docs(ctx, differing.paths)
    return snapshot


def design_snapshot_notice(snapshot: Mapping[str, Any]) -> list[str]:
    """The lines the advance that begins the build prints for the snapshot it took."""
    if not snapshot.get("answerable"):
        return [
            f"design snapshot  could not be read: {snapshot.get('problem')}",
            "  docs.ahead_of_code fails at review on a structural change until it can be",
        ]
    docs = [str(doc.get("path")) for doc in snapshot.get("docs") or []]
    if docs:
        return [f"design snapshot  {len(docs)} design document(s) changed: {_named(docs)}"]
    return [
        "design snapshot  no design document differs from the merge base",
        "  a structural change will fail docs.ahead_of_code at review: write the doc now",
    ]


@rule(
    "docs.ahead_of_code",
    summary="A structural change's design documents changed before the build began.",
    title="The design must be written before the code",
    returns=Returns.ONCE,
    events=(),
)
def _docs_ahead_of_code(ctx: RuleContext) -> Verdict:
    """ADR-032 D6: a structural change is judged against the snapshot its
    pipeline took where its build began (:need:`DEC_ADR_032_I3`,
    :need:`DEC_ADR_032_B169`).

    Rides the review state's entry. "Structural" is ``docs.updated``'s
    reading, through the one function both call. Source edited before the
    build began is not judged here; ``docs.design-before-code``, the
    reviewer's judgement rule, covers it.
    """
    pipeline = ctx.pipeline
    if not pipeline:
        return Verdict.na("no pipeline is running, so no design state was left")
    methodology = str(pipeline.get("methodology") or "")
    try:
        machine = load_pipeline_machine(ctx.manifest, methodology or None)
    except InvariantError as exc:
        return Verdict.fail(
            f"the pipeline's methodology {methodology!r} does not load, so its "
            "design state cannot be told",
            detail=str(exc),
            fixes=_mended("docs.ahead_of_code"),
        )
    design = set(machine.states_with_role(DESIGN_ROLE))
    if not design:
        return Verdict.na(
            f"the {machine.id} methodology has no design state, so no design "
            "snapshot is taken"
        )
    build = build_states(machine)
    recorded = ctx.evidence(DESIGN_SNAPSHOTS, []) or []
    if not isinstance(recorded, list):
        recorded = []  # a malformed record holds no snapshot to judge
    # Only a snapshot taken on an edge into the build: one an older build
    # took on leaving design says nothing of where the build began.
    snapshots = [
        s for s in recorded if isinstance(s, Mapping) and str(s.get("to") or "") in build
    ]
    state = str(pipeline.get("state") or "")
    history = pipeline.get("history") or []
    began = entered_build(build, history)
    if state in design or not (began or state in build):
        # No build ran yet: the edge judged begins it, or goes from before
        # it straight to review, and the snapshot it takes is the tree now.
        snapshots.append(design_snapshot(ctx))
    if not snapshots:
        if began:
            return Verdict.na(
                "this pipeline began its build before design snapshots were recorded "
                "where it begins"
            )
        return Verdict.na(
            "the pipeline has not left its design state for its build, so no design "
            "snapshot is recorded"
        )

    # docs.updated's changed set, with the untracked files the snapshot
    # reads: at the review entry a new module may not be added to git yet,
    # and it is structural all the same.
    touched = _changed_set(ctx)
    differing = _differing_from_base(ctx)
    changed = {str(path): path for path in [*touched.paths, *differing.paths]}
    if not changed:
        if not touched.answerable and differing.problem is not None:
            return _unestablished_changed_set(touched)
        return Verdict.na("nothing changed")
    structural = _structural_change(ctx, changed.values())
    if not structural.source:
        return structural.clean_verdict()
    return _judge_snapshots(ctx, snapshots, structural)


def _judge_snapshots(
    ctx: RuleContext, snapshots: Sequence[Mapping[str, Any]], structural: _Structural
) -> Verdict:
    """The snapshots in order: the first naming a design document passes,
    unless an earlier one found source differing with none."""
    where = _rel(_docs_root(ctx), _repo_root(ctx))
    # Nothing written now changes what stood there when the build began: only a
    # run that begins with the documents as they are mends it (ADR-044 D6).
    fixes = (
        f"write the design under {where} as it now stands, then start the run again:",
        *_begun_again(ctx),
    )
    source_first: str | None = None
    for snapshot in snapshots:
        edge = f"{snapshot.get('from') or '?'} -> {snapshot.get('to') or '?'}"
        if not snapshot.get("answerable"):
            return Verdict.fail(
                f"the design snapshot taken at {edge} could not be read, so whether "
                "the design led the build is not known",
                detail=f"{snapshot.get('problem')}. An unanswered question is not a "
                "negative answer.",
                fixes=("mend what git cannot read, then start the run again:", *fixes[1:]),
            )
        docs = [
            str(doc.get("path"))
            for doc in snapshot.get("docs") or []
            if isinstance(doc, Mapping)
        ]
        if docs and source_first is None:
            return Verdict.clean(
                f"{len(docs)} design document(s) changed before the build began: "
                + _named(docs)
            )
        if docs:
            return Verdict.fail(
                NOT_AHEAD,
                detail=f"At {source_first} source already differed from the merge "
                "base and no design document did; the documents named at "
                f"{edge} ({_named(docs)}) came after the build began.",
                fixes=fixes,
            )
        if snapshot.get("source_changed") and source_first is None:
            source_first = edge
    edges = ", ".join(
        f"{s.get('from') or '?'} -> {s.get('to') or '?'}" for s in snapshots
    )
    return Verdict.fail(
        NOT_AHEAD,
        detail=f"No design document under {where}, and no page holding a decision "
        f"need, differed from the merge base when the build began "
        f"({edges}), and the change is structural: {_named(sorted(structural.source))}.",
        fixes=fixes,
    )


@rule(
    "docs.area_documented",
    summary="Each source area the change touches is named in an architecture doc.",
    title="Each touched part must be named in the docs",
    returns=Returns.CHANGE,
    events=(),
)
def _docs_area_documented(ctx: RuleContext) -> Verdict:
    """ADR-016 D6: the incremental path's landing obligation.

    Armed only by ``docs.onboarding: incremental``. Each source file of the
    changed set is mapped to its source area, and the live assessment of the
    session's tree says whether that area is named. An unnamed, touched area
    is owed; an area already named is never asked. No gap list is recorded:
    the assessment is deterministic, so it is the record, and it cannot go
    stale when a doc is written outside a session.

    "Source" is ``docs.updated``'s reading: outside the docs, not prose, not
    declared ``non_source``, not test code an adapter claims. With
    ``records.docs: store`` the store's docs are read, as the assessment
    reads them; per-leg reading is ADR-014 increment 4.
    """
    from ..domains.docs import assess, owning_area  # local: avoids a cycle

    mode = ctx.manifest.get("docs.onboarding")
    if mode != "incremental":
        return Verdict.na(
            f"docs.onboarding is {mode}; only incremental arms this rule"
        )
    if (ctx.pipeline or {}).get("methodology") == "docs":
        return Verdict.na("documentation pipeline — it changes no source")
    if "areas" not in (ctx.manifest.get("docs.assess.checks") or []):
        return Verdict.na(
            "the areas check is off (docs.assess.checks), so no area can be asked about"
        )

    touched = _changed_set(ctx)
    if not touched.paths:
        if not touched.answerable:
            return _unestablished_changed_set(touched)
        return Verdict.na("nothing changed")
    source = set(_structural_change(ctx, touched.paths).source)
    if not source:
        return Verdict.na("no source changed, so no area is touched")

    # The SESSION's tree: a doc written in this change names its area here,
    # while the main checkout has not seen it yet. A store's docs resolve to
    # the store whatever the root, since their path is absolute by then.
    tree = _session_tree(ctx)
    manifest = ctx.manifest
    if tree.resolve() != manifest.root.resolve():
        manifest = replace(manifest, root=tree.resolve())
    assessment = assess(manifest)

    owners = {path: owning_area(assessment.areas, path) for path in sorted(source)}
    unmapped = [path for path, area in owners.items() if area is None]
    underivable = assessment.underivable()
    if underivable and unmapped:
        return Verdict.fail(
            "the source areas cannot be derived, so the touched files cannot "
            "be placed",
            detail="; ".join(gap.render() for gap in underivable)
            + f". Not placed: {', '.join(unmapped)}.",
            fixes=(
                "set docs.assess.areas.from to globs or declared",
                "invariant docs assess",
            ),
        )
    touched_areas = {area.path: area for area in owners.values() if area is not None}
    if not touched_areas:
        return Verdict.clean(
            f"no touched source file lies in a source area ({len(source)} file(s))"
        )
    unnamed = assessment.unnamed()
    owed = [touched_areas[path] for path in sorted(touched_areas) if path in unnamed]
    if not owed:
        return Verdict.clean(
            f"{len(touched_areas)} touched source area(s), each named: "
            + ", ".join(sorted(touched_areas))
        )
    return Verdict.fail(
        f"{len(owed)} touched source area(s) named in no architecture doc: "
        + ", ".join(area.path for area in owed),
        detail="; ".join(
            f"{area.path}: {area.name} is named in no doc under "
            f"{assessment.location}; write {assessment.doc_for(area)}"
            for area in owed
        )
        + ". docs.onboarding: incremental says each area is documented the "
        "first time a change touches it.",
        fixes=(
            *(
                f"document {area.name} in {assessment.doc_for(area)}, or name it "
                f"in an existing doc under {assessment.location}"
                for area in owed
            ),
            "invariant docs assess",
        ),
    )


# -- how long a page is, and where a new one lies (ADR-047 D2) ------------------


@dataclass(frozen=True)
class _DocsLeg:
    """The change on the leg the docs are on (ADR-014 D9), as the page rules
    read it.

    ``tree`` is the checkout the docs land from: the session's, or the store's
    main checkout under ``records.docs: store``. ``homes`` says which page is
    what there. ``changed`` holds each path the change touched, spelled from
    ``tree``, with the commits it is compared with: the merge base, or where
    each docs-lock span that changed it began. No commit means git could not
    say. ``settled`` is the verdict where there is no change to judge: N/A
    where nothing changed, a failure where nobody can say.
    """

    tree: Path
    homes: pagecheck.DocsHomes
    changed: Mapping[str, tuple[str, ...]] = field(default_factory=dict)
    settled: Verdict | None = None

    def pages(self, folder: Path) -> list[tuple[str, Path]]:
        """Each changed page under ``folder`` the tree still holds, by its
        spelling from the tree."""
        from . import needs  # local: one reader of the docs project's tree

        found = ((rel, self.tree / rel) for rel in sorted(self.changed))
        return [
            (rel, page) for rel, page in found
            if pagecheck.is_page(page) and needs.in_tree(folder, page) and page.is_file()
        ]


def _docs_leg(ctx: RuleContext) -> _DocsLeg:
    return _store_docs_leg(ctx) if _docs_in_store(ctx.manifest) else _repo_docs_leg(ctx)


def _repo_docs_leg(ctx: RuleContext) -> _DocsLeg:
    tree = _session_tree(ctx).resolve()
    relative = _docs_relative(ctx.manifest, ctx.cwd)
    docs = ctx.manifest.path_for("docs") if relative is None else tree / relative
    homes = pagecheck.homes_of(ctx.manifest, docs, tree)
    touched = _changed_set(ctx)
    if not touched.paths:
        return _DocsLeg(tree, homes, settled=(
            Verdict.na("nothing changed") if touched.answerable
            else _unestablished_changed_set(touched)
        ))
    point = git.merge_base(tree, touched.base, _work_tip(ctx)) if touched.base else None
    began = () if point is None else (point,)
    spelled = (project_relative(path.as_posix(), [tree]) for path in touched.paths)
    return _DocsLeg(tree, homes, {rel: began for rel in spelled if rel is not None})


def _store_docs_leg(ctx: RuleContext) -> _DocsLeg:
    tree = Path(ctx.manifest.store.root).resolve()
    homes = pagecheck.homes_of(ctx.manifest, ctx.manifest.path_for("docs"))
    leg = _store_leg(ctx)
    if not leg.changes:
        return _DocsLeg(tree, homes, settled=(
            Verdict.na("nothing changed on the store leg") if leg.answerable
            else _unreadable_store_leg(leg, "which pages changed cannot be told")
        ))
    began: dict[str, dict[str, None]] = {}
    for change in leg.changes:
        began.setdefault(change.rel, {})[change.start] = None
    return _DocsLeg(tree, homes, {rel: tuple(starts) for rel, starts in began.items()})


def _waits_for_levels(ctx: RuleContext, leg: _DocsLeg) -> str | None:
    """What both page rules still wait for in this project, or ``None`` once
    they have started (ADR-047 ruling 9).

    A project is stopped only after its own split: once each required level
    holds a page in the tree the change lands from
    (``core/pagecheck.levels_owed``). Asked before the change itself, so a
    change nobody can establish stops nobody either until then.
    """
    owed = pagecheck.levels_owed(leg.homes, levels_reader.levels_of(ctx.manifest))
    if not owed:
        return None
    where = f"{_rel(leg.homes.docs, leg.tree)}/ has no page"
    if not all(level.required for level in owed):
        return f"{where} on any level yet"
    return f"{where} in {', '.join(level.folder for level in owed)} yet"


def _lines_before(leg: _DocsLeg, rel: str) -> int | None | Verdict:
    """How long a changed page was where the change began, ``None`` for a page
    that was not there, or the failure where git cannot say.

    A store page may have changed under several docs-lock spans. It is held to
    the shortest it was when one of them began: taking the lock again forgets
    no line this session added, and what another session cut in between stays
    cut.
    """
    lengths = []
    for point in leg.changed[rel]:
        if git.exists_at(leg.tree, point, rel) is False:
            return None
        data = git.blob_at(leg.tree, point, rel)
        if data is None:
            return _base_unread(rel)
        lengths.append(pages_reader.length(data.decode("utf-8", errors="replace")))
    return min(lengths) if lengths else _base_unread(rel)


def _base_unread(rel: str) -> Verdict:
    return Verdict.fail(
        f"whether {rel} was there before this change, and how long it was, cannot be told",
        detail="Git could not read the commit the change is measured from. An "
        "unanswered question is not a negative answer, and admitting the page on "
        "it would be.",
        fixes=("check the session's base branch is reachable",),
    )


@dataclass(frozen=True)
class _LongPage:
    """A page over the limit that nothing excuses, with its length where the
    change began (``None``: it was not there)."""

    rel: str
    path: Path
    lines: int
    before: int | None

    @property
    def grew(self) -> bool:
        return self.before is None or self.lines > self.before

    def render(self) -> str:
        was = "new" if self.before is None else f"{self.before} before"
        return f"{self.rel} ({self.lines} lines, {was})"


def _over_the_limit(
    touched: Iterable[tuple[str, Path]], limit: int, alone: frozenset[str]
) -> tuple[list[tuple[str, Path, int]], list[str]]:
    """The touched pages over the limit, each with its length, and those that
    may have any length, each with why (``core/pagecheck.any_length``)."""
    over: list[tuple[str, Path, int]] = []
    excused: list[str] = []
    for rel, page in touched:
        text = pagecheck.read_page(page)
        lines = pages_reader.length(text)
        if lines <= limit:
            continue
        why = pagecheck.any_length(text, page.suffix, alone)
        if why is None:
            over.append((rel, page, lines))
        else:
            excused.append(f"{rel} ({why})")
    return over, excused


@rule(
    "docs.page_size",
    summary="A page of the docs keeps to the length limit, or gets no longer than it was.",
    title="A page of the docs may not outgrow its length",
    returns=Returns.MAIN,
    events=(),
)
def _docs_page_size(ctx: RuleContext) -> Verdict:
    """ADR-047 D2, rulings 3, 4 and 9: each page of the docs project the change
    touches (the architecture pages where there is no docs project).

    A page passes with at most ``docs.pages.max_lines`` lines, no longer than
    it was at the base of the change, or of any length where it holds one
    decision or item alone or invariant writes it (``core/pagecheck``). The
    base's own copy says how long a page was, so no list of long pages is
    kept. A page at a new address has no base there and is a new page. Until
    the project has its level pages nobody is stopped: the reason counts the
    long pages, and the assessment names them.
    """
    limit = pages_reader.limit_of(ctx.manifest)
    if limit is None:
        return Verdict.na("docs.pages.max_lines is null, so a page may have any length")
    leg = _docs_leg(ctx)
    touched = leg.pages(leg.homes.root)
    over, excused = _over_the_limit(touched, limit, pagecheck.alone_directives(ctx.manifest))
    waits = _waits_for_levels(ctx, leg)
    if waits is not None:
        return Verdict.na(
            f"{len(over)} touched page(s) over the limit of {limit} lines. The stop starts "
            f"once the project has its level pages: {waits}. 'invariant docs assess' names "
            "every long page"
        )
    if leg.settled is not None:
        return leg.settled
    if not touched:
        return Verdict.na(f"the change touches no page under {_rel(leg.homes.root, leg.tree)}/")
    long: list[_LongPage] = []
    for rel, page, lines in over:
        before = _lines_before(leg, rel)
        if isinstance(before, Verdict):
            return before
        long.append(_LongPage(rel, page, lines, before))
    grown = [page for page in long if page.grew]
    if grown:
        return _too_long(grown, limit, leg.homes)
    message = f"{len(touched)} page(s) read against the limit of {limit} lines"
    if long:
        message += (
            f"; {len(long)} passed only because {'it' if len(long) == 1 else 'they'} did "
            f"not grow: {_named([page.render() for page in long])}"
        )
    return Verdict.clean(
        message, detail=f"of any length: {_named(excused)}" if excused else ""
    )


#: What cuts a page that is too long, by what the page is (ADR-047 D4, D6, D7):
#: ``{page}`` is the page, ``{record}`` the decision record it belongs to.
_CUT_BY: dict[str, tuple[str, ...]] = {
    pagecheck.ARCHITECTURE: (
        'invariant docs page new <level> "<title>"  # new text: on a page of its own',
        "invariant docs move <plan.yaml>  # what stands on {page}: on several pages",
    ),
    pagecheck.RECORD: ("invariant docs decision split {record}",),
    pagecheck.BACKLOG: ("invariant item migrate --to sphinx_needs --path <folder>",),
    pagecheck.ITEMS: (
        'invariant item set <id> --field <key>=<value> --reason "<why>"  # of {page}: writes cut it',
    ),
    pagecheck.OTHER: ("cut {page} by hand: put a part of it on a page of its own",),
}


def _too_long(
    grown: Sequence[_LongPage], limit: int, homes: pagecheck.DocsHomes
) -> Verdict:
    """The failure for pages over the limit that grew, each with what cuts it.
    No command cuts a Markdown page."""
    fixes: dict[str, None] = {}
    for page in grown:
        kind = homes.kind(page.path) if page.path.suffix == ".rst" else pagecheck.OTHER
        for fix in _CUT_BY[kind]:
            fixes[fix.format(page=page.rel, record=homes.record(page.path))] = None
    names = [page.render() for page in grown]
    more = "; ".join(names[_NAMED_PATHS:])
    return Verdict.fail(
        f"{len(grown)} page(s) of the docs too long to land, the limit is {limit} lines: "
        + _named(names),
        detail=(f"Also {more}. " if more else "")
        + "A page that was over the limit before may get shorter, never longer, "
        "until it is cut (docs.pages.max_lines, ADR-047 rulings 3 and 4).",
        fixes=fixes,
    )


@rule(
    "docs.page_level",
    summary="A new architecture page lies on one of the project's levels.",
    title="A new page of the docs must lie on a level",
    returns=Returns.MAIN,
    events=(),
)
def _docs_page_level(ctx: RuleContext) -> Verdict:
    """ADR-047 D2: each architecture page the change adds lies in a level's
    folder, once the project has its level pages (ruling 9).

    A page that was there before is left alone, and so are the architecture's
    index, a signpost and a page invariant writes (``core/pagecheck``).
    """
    leg = _docs_leg(ctx)
    waits = _waits_for_levels(ctx, leg)
    if waits is not None:
        return Verdict.na(f"{waits}, so the documentation template is not in use")
    if leg.settled is not None:
        return leg.settled
    homes, levels = leg.homes, levels_reader.levels_of(ctx.manifest)
    touched = [
        (rel, page) for rel, page in leg.pages(homes.docs)
        if homes.kind(page) == pagecheck.ARCHITECTURE
    ]
    if not touched:
        return Verdict.na("the change touches no architecture page")
    astray: list[str] = []
    for rel, page in touched:
        if not pagecheck.off_level(homes, levels, page):
            continue
        before = _lines_before(leg, rel)
        if isinstance(before, Verdict):
            return before
        if before is None:
            astray.append(rel)
    if not astray:
        return Verdict.clean(
            f"{len(touched)} architecture page(s) touched, each new one on a level"
        )
    return Verdict.fail(
        f"{len(astray)} new architecture page(s) on no level: {_named(astray)}",
        detail=f"The levels are folders under {_rel(homes.docs, leg.tree)}/: "
        + ", ".join(level.folder for level in levels)
        + ". Each answers one question (docs.levels, ADR-047 D1).",
        fixes=(
            'invariant docs page new <level> "<title>"',
            "or move the page into the folder of its level",
        ),
    )


#: What marks a diagram of each format, in Markdown and in rST (ADR-018 D1):
#: a fenced block or a directive at the start of a line.
DIAGRAM_MARKERS: dict[str, tuple[re.Pattern[str], ...]] = {
    "mermaid": (re.compile(r"```mermaid"), re.compile(r"(?m)^\s*\.\. mermaid::")),
    "plantuml": (re.compile(r"@startuml"), re.compile(r"(?m)^\s*\.\. uml::")),
}


@rule(
    "docs.diagrams_current",
    summary="A doc whose structure changed has its diagram updated too.",
    title="The drawings of the docs must follow the change",
    returns=Returns.ONCE,
    events=(),
)
def _docs_diagrams_current(ctx: RuleContext) -> Verdict:
    if not ctx.manifest.get("docs.require_diagram_update", True):
        return Verdict.na("diagram updates not required")
    formats = ctx.manifest.diagram_formats()
    if not formats:
        return Verdict.na("no diagram format configured")
    fmt = ", ".join(formats)

    # A methodology that declares itself documentation is declaring there is no
    # structural change, and this gate fires on structural change. Read from
    # the pipeline's DECLARED kind rather than inferred from file extensions:
    # a caller stating what kind of work this is has made a claim that can be
    # wrong and reviewed, where a rule reading the diff would be guessing —
    # and would guess wrong on the change that adds a doc and a schema at once.
    if (ctx.pipeline or {}).get("methodology") == "docs":
        return Verdict.na(
            "documentation pipeline — no structural change is being claimed"
        )

    docs_root = _docs_root(ctx)
    root = _repo_root(ctx)
    # Same three sources as `docs.updated`, for the same reason: a doc change
    # committed in this phase is invisible to the working tree by the time
    # this gate is asked about it.
    touched = _changed_set(ctx)
    if _docs_in_store(ctx.manifest):
        # The doc leg (ADR-014 D9): a store's docs change on the store leg.
        touched = _changed_set(ctx, STORE_LEG)
    docs_changed = [p for p in touched.paths if _is_within(root / p, docs_root)]
    if not docs_changed:
        # "No doc changed" is a real answer; "nobody could tell what changed"
        # is not, and only the second may not be reported as a skip.
        if not touched.answerable:
            return _unestablished_changed_set(touched)
        return Verdict.na("no doc changed")

    markers = [m for name in formats for m in DIAGRAM_MARKERS.get(name, ())]
    with_diagrams = []
    for rel in docs_changed:
        try:
            text = (root / rel).read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        if any(marker.search(text) for marker in markers):
            with_diagrams.append(rel)
    if with_diagrams:
        return Verdict.clean(f"{len(with_diagrams)} changed doc(s) carry a diagram")
    return Verdict.fail(
        "the changed docs contain no diagram in the configured format",
        detail=f"Configured format is {fmt}. A structural doc without a diagram "
        "describes the map in prose, which is the thing diagrams exist to "
        "replace.",
        fixes=(f"add a {fmt} diagram to the changed doc",),
    )


# -- the docs project's strict build (ADR-018 D5, D6, D10) -------------------


#: How many build failures or needs a verdict names before counting the rest.
_DOCS_NAMED = 20


@dataclass(frozen=True)
class _DocsBuild:
    """What both docs-project gates read: the record for the tree in hand."""

    srcdir: str
    digest: str
    record: Any  # core.needs.BuildRecord | None


def _docs_build(ctx: RuleContext) -> _DocsBuild | Verdict:
    """The docs project's recorded build for the tree its docs live in, or the
    verdict that settles the gate before any record is read.

    N/A on a migrating project whose docs are not yet sphinx (D10), and when
    the change touches neither the source directory nor ``docs.needs``. The
    change is read on the doc leg, as ``docs.diagrams_current`` reads it
    (ADR-014 D9): under ``records.docs: store`` that is the store leg, the
    source directory is the one in the store's main checkout, and only a
    store leg that cannot be read is "not established" (BUG_123). The record
    is read from the project's state root, where ``invariant docs build``
    writes it, whichever tree was built (DEC_ADR_014_B123). Runs nothing:
    the digest is read from the files, and the record from the state root.
    """
    from . import needs  # local: one reader of the docs project's needs

    manifest = ctx.manifest
    state = manifest.get("docs.needs.state")
    fmt = manifest.get("docs.format")
    if state != "enforced" and fmt != "sphinx":
        return Verdict.na(
            f"docs.needs.state is {state} on docs.format {fmt}: the strict build "
            f"applies once the docs are sphinx (ADR-018 D10)"
        )
    in_store = _docs_in_store(manifest)
    if in_store:
        touched = _changed_set(ctx, STORE_LEG)
        tree = Path(manifest.store.root)
    else:
        touched = _changed_set(ctx)
        tree = _session_tree(ctx)
    if not touched.paths:
        if not touched.answerable:
            if in_store:
                return _unreadable_store_leg(
                    _store_leg(ctx), "whether the docs project changed cannot be told"
                )
            return _unestablished_changed_set(touched)
        return Verdict.na(
            "nothing changed on the store leg" if in_store else "nothing changed"
        )
    srcdir = needs.srcdir_of(manifest, tree)
    if srcdir is None:
        if state == "enforced":
            return Verdict.fail(
                "no docs project: no conf.py at or above paths.docs",
                fixes=("set docs.needs.srcdir to the docs project's source directory",),
            )
        return Verdict.na("no docs project: no conf.py at or above paths.docs")
    spelled = _rel(srcdir, tree.resolve())
    inside = [
        p for p in touched.paths if _is_within((tree / p).resolve(), srcdir)
    ]
    if not inside and not _docs_needs_changed(ctx, touched, tree):
        where = f"the store's {spelled}/" if in_store else f"{spelled}/"
        return Verdict.na(f"the change touches neither {where} nor docs.needs")
    digest = needs.tree_digest(srcdir)
    return _DocsBuild(spelled, digest, needs.read_record(manifest.state_root, digest))


def _docs_needs_changed(ctx: RuleContext, touched: _ChangedSet, tree: Path) -> bool:
    """Did the change move ``docs.needs`` in the repository's manifest?

    Compared as parsed YAML, so a reformatted manifest is no change. A base
    that cannot be read counts as a change: the gate then applies, the side
    an unanswerable question falls on.
    """
    location = _location_of(ctx.manifest)
    if location.kind != "repo":
        # A store's manifest is in no leg of the change, and a pointer may
        # not set docs.needs (ADR-014 D3).
        return False
    rel = Path(location.relpath)
    if rel not in touched.paths:
        return False
    try:
        now = yaml.safe_load((tree / rel).read_text(encoding="utf-8")) or {}
    except (OSError, yaml.YAMLError):
        return True
    before_text = git.file_at(tree, touched.base, rel) if touched.base else None
    if before_text is None:
        return True
    try:
        before = yaml.safe_load(before_text) or {}
    except yaml.YAMLError:
        return True

    def needs_block(doc: Any) -> Any:
        docs = doc.get("docs") if isinstance(doc, Mapping) else None
        return docs.get("needs") if isinstance(docs, Mapping) else None

    return needs_block(now) != needs_block(before)


def _no_build_recorded(build: _DocsBuild) -> Verdict:
    return Verdict.fail(
        f"no docs build recorded for {build.srcdir}/ at its digest "
        f"{build.digest[:12]}",
        detail="A gate runs no command: the strict build is run and recorded "
        "by 'invariant docs build', and a record for an older tree does not "
        "count.",
        fixes=("invariant docs build",),
    )


@rule(
    "docs.builds_strict",
    summary="A change touching the docs project builds strictly.",
    title="The docs must build cleanly",
    returns=Returns.CHANGE,
    events=(),
)
def _docs_builds_strict(ctx: RuleContext) -> Verdict:
    """ADR-018 D5: the green record of `invariant docs build` for the tree."""
    build = _docs_build(ctx)
    if isinstance(build, Verdict):
        return build
    record = build.record
    if record is None:
        return _no_build_recorded(build)
    if record.passed:
        documents = f", {record.documents} document(s)" if record.documents else ""
        return Verdict.clean(
            f"strict build green for {build.srcdir}/ at {build.digest[:12]}{documents}"
        )
    shown = list(record.diagnostics[:_DOCS_NAMED])
    more = len(record.diagnostics) - len(shown)
    return Verdict.fail(
        f"the strict build of {build.srcdir}/ failed: "
        f"{len(record.diagnostics)} warning(s) or error(s), exit {record.exit_code}",
        detail="; ".join(shown) + (f"; and {more} more" if more > 0 else "")
        or f"sphinx-build exited {record.exit_code} with nothing parsed",
        fixes=(
            "fix each named file and line, then: invariant docs build",
        ),
    )


@rule(
    "docs.needs_traceable",
    summary="Every need is of a declared type and meets the required-link rules.",
    title="The entries of the docs must link cleanly",
    returns=Returns.CHANGE,
    events=(),
)
def _docs_needs_traceable(ctx: RuleContext) -> Verdict:
    """ADR-018 D6: the green build's needs.json against `docs.needs`."""
    from . import needs  # local: one reader of the docs project's needs

    build = _docs_build(ctx)
    if isinstance(build, Verdict):
        return build
    record = build.record
    if record is None:
        return _no_build_recorded(build)
    if not record.passed:
        return Verdict.fail(
            f"no green build of {build.srcdir}/ at {build.digest[:12]} to read: "
            f"docs.builds_strict names its failures",
            fixes=("fix the build, then: invariant docs build",),
        )
    if not record.needs_json:
        return Verdict.fail(
            f"the green build of {build.srcdir}/ recorded no needs.json",
            detail="Is sphinx_needs in the docs project's extensions?",
            fixes=("invariant docs build --force",),
        )
    try:
        read = needs.load_needs_json(Path(record.needs_json))
    except needs.NeedsJsonError as exc:
        return Verdict.fail(str(exc), fixes=("invariant docs build --force",))
    manifest = ctx.manifest
    types = needs.types_of(manifest)
    rules = needs.parse_link_rules(manifest.get("docs.needs.require_links") or ())
    statuses = manifest.get("docs.needs.decision_statuses") or ()
    problems = needs.check(read, types, rules, statuses, prefix=f"{build.srcdir}/")
    if not problems:
        return Verdict.clean(
            f"{len(read.needs)} need(s), each declared and linked as docs.needs requires"
        )
    # Each kind is named with the setting that settles it, and the ones shown
    # are taken in turn from each kind, so the largest never hides the rest
    # (BUG_128, DEC_ADR_018_B128).
    shown = [p.render() for p in needs.sample(problems, _DOCS_NAMED)]
    more = len(problems) - len(shown)
    counts = ", ".join(f"{n} by {setting}" for setting, n in needs.by_setting(problems).items())
    return Verdict.fail(
        f"{len(problems)} need problem(s), settled {counts}",
        detail="; ".join(shown) + (f"; and {more} more" if more > 0 else ""),
        fixes=(
            *needs.advise(problems, read, types, rules, statuses),
            "after any change: invariant docs build",
        ),
    )


# -- the refused homes, the cited ids and the switch (ADR-018 D8, D9, D10) ----


#: The suffixes a Markdown file carries, for the refused homes (D8).
_MARKDOWN = (".md", ".markdown")


def generated_files(ctx: RuleContext) -> set[str]:
    """The generated files invariant declares, project-relative: never refused
    as a home, since only their command writes them (D8). The rules and the
    patterns page, and each part of a page cut to the limit (ADR-047 D8), are
    named where render wrote them."""
    # A page kept in the store is no file of the repository's.
    found = set() if guidelines_in_store(ctx.manifest) else _generated_pages(ctx)
    named = ctx.manifest.get("guidelines.instruction_files")
    for entry in ctx.host_instruction_files if named is None else named:
        rel = guidelines_relpath(ctx, entry)
        if rel:
            found.add(rel)
    return found


def _generated_pages(ctx: RuleContext) -> set[str]:
    """The pages ``guidelines render`` writes in the tree in hand: the
    checklist's path, there or not, and on disk every managed page at the
    rules' and the patterns' address and every part of the three."""
    tree = guidelines_tree(ctx)
    pages: list[tuple[str, str]] = []
    found: set[str] = set()
    try:
        configured = ctx.manifest.get("guidelines.ruleset")
        checklist = _checklist_relpath(ctx, policy_relpath(ctx, configured) if configured else None)
        if checklist:
            found.add(checklist)
            pages.append((checklist, _checklist_format(ctx.manifest)))
        srcdir = _docs_project_relpath(ctx, tree)
        if srcdir is not None:
            for name in (guidelines_reader.RULES_PAGE, guidelines_reader.PATTERNS_PAGE):
                pages.append((posixpath.join(srcdir, name), "sphinx"))
        for rel, fmt in pages:
            if (tree / rel).is_file():
                text = (tree / rel).read_text(encoding="utf-8", errors="replace")
                if guidelines_reader.split_managed(text, fmt)[0] is not None:
                    found.add(rel)
            found.update(part for part, _text in _part_files(tree, rel, fmt))
    except (InvariantError, OSError, ValueError):
        pass  # what could be named is; a refusal here is the render's to give
    return found


def _srcdir_relative(ctx: RuleContext, tree: Path) -> str | None:
    """The docs project's source directory, project-relative, or ``None``."""
    from . import needs  # local: one reader of the docs project's needs

    srcdir = needs.srcdir_of(ctx.manifest, tree)
    if srcdir is None:
        return None
    try:
        return srcdir.resolve().relative_to(tree.resolve()).as_posix()
    except ValueError:
        return None


def _refused_home(ctx: RuleContext, forms: Sequence[str], tree: Path) -> str | None:
    """Why ``forms`` (one path's project-relative spellings) is a refused home
    for design (D8), or ``None`` when it is not one."""
    from . import needs  # local: one reader of the docs project's needs

    configured = ctx.manifest.get("docs.needs.refused_paths")
    globs = needs.DEFAULT_REFUSED_PATHS if configured is None else tuple(configured)
    docs = _docs_relative(ctx.manifest, ctx.cwd)
    srcdir = _srcdir_relative(ctx, tree)
    homes = [h for h in (docs.as_posix() if docs else None,
                         f"{srcdir}/decisions" if srcdir else None) if h]
    for rel in forms:
        for glob in globs:
            if glob_matches(rel, project_relative(glob)):
                return f"it matches docs.needs.refused_paths {glob!r}"
        if PurePosixPath(rel).suffix.lower() in _MARKDOWN:
            for home in homes:
                if rel.startswith(home.rstrip("/") + "/"):
                    return f"it is Markdown under {home}/, where design is written as needs"
    return None


@rule(
    "docs.design_home",
    summary="Design is written as needs in the docs project, never in a refused home.",
    title="Design must be written in its one place",
    returns=Returns.STEP,
    events=("pre-tool-use",),
)
def _docs_design_home(ctx: RuleContext) -> Verdict:
    """ADR-018 D8: a write to a refused home is refused, naming the fix.

    Warns while the project migrates (ruling 4) and blocks when enforced, by
    level alone; the verdict is the same in both states.
    """
    if not ctx.is_edit:
        return Verdict.na(_NOT_AN_EDIT)
    target = ctx.target_path
    if target is None:
        return Verdict.na("no file path in this call")
    if _is_outside_project(ctx, target):
        return Verdict.na("path is outside this project")
    forms = _project_relative_forms(ctx, target)
    tree = _session_tree(ctx)
    why = _refused_home(ctx, forms, tree)
    if why is None:
        return Verdict.clean("not a refused home for design")
    # Asked only of a refused path, and once: resolving the generated files
    # costs git calls this hook would otherwise pay on every edit.
    generated = generated_files(ctx)
    if any(rel in generated for rel in forms):
        return Verdict.na("a generated file invariant declares; its command writes it")
    srcdir = _srcdir_relative(ctx, tree)
    page = f"{srcdir}/" if srcdir else "the docs project"
    return Verdict.fail(
        f"{forms[0]} is not a home for design: {why} (ADR-018 D8)",
        detail="Architecture and design live only as needs in the docs project, "
        "each decision a need with an id. A user guide, a report under "
        "paths.reports and memory are written freely.",
        fixes=(
            'a decision: invariant docs decision new "<title>"',
            f"other design: write it as a need on the page it belongs on under {page}",
        ),
    )


def _held(ctx: RuleContext, tree: Path, *, green_for_tree: bool) -> tuple[set[str] | None, str]:
    """The need ids a recorded build holds, and what was read, or ``None`` and
    why none could be.

    ``green_for_tree`` asks for the green record of the tree as it stands (the
    landing, D9); otherwise that record, else the last one recorded (a write,
    D8: the tree it lands in has not been built yet).
    """
    from . import needs  # local: one reader of the docs project's needs

    srcdir = needs.srcdir_of(ctx.manifest, tree)
    if srcdir is None:
        return None, "there is no docs project (no conf.py at or above paths.docs)"
    digest = needs.tree_digest(srcdir)
    record = needs.read_record(ctx.manifest.state_root, digest)
    if green_for_tree:
        if record is None or not record.passed:
            return None, f"no green docs build is recorded at {digest[:12]}"
    elif record is None or not record.needs_json:
        record = needs.latest_record(ctx.manifest.state_root)
        if record is None:
            return None, "no docs build is recorded"
    if not record.needs_json:
        return None, f"the build at {record.digest[:12]} kept no needs.json"
    try:
        read = needs.load_needs_json(Path(record.needs_json))
    except needs.NeedsJsonError as exc:
        return None, str(exc)
    return {n.id for n in read.needs}, f"the build at {record.digest[:12]}"


def _design_prefixes(ctx: RuleContext, roles: Iterable[str]) -> tuple[str, ...]:
    from . import needs  # local: one reader of the docs project's needs

    return needs.prefixes_of(needs.types_of(ctx.manifest), roles)


def _unheld_verdict(
    ids: Sequence[str], held: set[str] | None, why: str, *, what: str
) -> Verdict:
    """The verdict over ``ids`` cited in ``what``: each must be a held need."""
    missing = list(ids) if held is None else [i for i in ids if i not in held]
    if not missing:
        return Verdict.clean(f"{len(ids)} cited id(s), each a need {why}")
    shown = ", ".join(missing[:_DOCS_NAMED]) + (
        f" and {len(missing) - _DOCS_NAMED} more" if len(missing) > _DOCS_NAMED else ""
    )
    return Verdict.fail(
        (
            f"{what} names {shown}, and {why}"
            if held is None
            else f"{what} names {shown}, which {why} does not hold"
        ),
        detail="An item keeps the problem, the evidence and the status; a ruling "
        "is a decision need, linked by an id the build holds (ADR-018 D8).",
        fixes=(
            'invariant docs decision new "<title>"',
            "invariant docs build",
        ),
    )


def _edit_texts(ctx: RuleContext) -> list[str]:
    """The text an edit tool call writes: what it would add, nothing it keeps."""
    tool_input = ctx.tool_input
    texts = [tool_input.get(key) for key in ("content", "new_string", "new_source")]
    for edit in tool_input.get("edits") or ():
        if isinstance(edit, Mapping):
            texts.append(edit.get("new_string"))
    return [str(t) for t in texts if t]


def _items_stores(ctx: RuleContext) -> list[str]:
    stores = []
    for key in ("items.path", "items.closed_path"):
        value = ctx.manifest.get(key)
        if value:
            rel = project_relative(str(value))
            if rel:
                stores.append(rel)
    return stores


def _in_store(rel: str, stores: Sequence[str]) -> bool:
    return any(rel == s or rel.startswith(s.rstrip("/") + "/") for s in stores)


@rule(
    "items.decisions_linked",
    summary="An item names only decisions, requirements, screens and rules that exist as needs.",
    title="A backlog item may name only decisions that exist",
    returns=Returns.MAIN,
    events=("pre-tool-use",),
)
def _items_decisions_linked(ctx: RuleContext) -> Verdict:
    """ADR-018 D8, ruling 12: every design id an item names is a held need.

    Three callers: an edit tool writing an items store (the hook), an
    ``invariant item`` write (``extra["item_text"]``, from
    ``domains/workitem``), and the landing, over the lines the session added
    to the items stores.
    """
    prefixes = _design_prefixes(ctx, ("decision", "requirement", "ui", "rule"))
    if "item_text" in ctx.extra:
        ids = _cited(str(ctx.extra["item_text"]), prefixes)
        if not ids:
            return Verdict.na("the item names no decision, requirement, ui or rule id")
        held, why = _held(ctx, _session_tree(ctx), green_for_tree=False)
        return _unheld_verdict(ids, held, why, what=f"the item {ctx.extra.get('item_id', '')}".rstrip())
    stores = _items_stores(ctx)
    if ctx.payload:
        if not ctx.is_edit:
            return Verdict.na(_NOT_AN_EDIT)
        target = ctx.target_path
        if target is None or _is_outside_project(ctx, target):
            return Verdict.na("not a write to this project's items")
        forms = _project_relative_forms(ctx, target)
        if not any(_in_store(rel, stores) for rel in forms):
            return Verdict.na("not a write to the items store")
        ids = _cited("\n".join(_edit_texts(ctx)), prefixes)
        if not ids:
            return Verdict.na("the write names no decision, requirement, ui or rule id")
        held, why = _held(ctx, _session_tree(ctx), green_for_tree=False)
        return _unheld_verdict(ids, held, why, what=f"this write to {forms[0]}")
    # The landing: the lines the session added to the items stores. The tree
    # is resolved here and in the branches above only once it is needed: it
    # costs git calls the hook would otherwise pay on every edit.
    tree = _session_tree(ctx)
    touched = _changed_set(ctx)
    changed = [p.as_posix() for p in touched.paths if _in_store(p.as_posix(), stores)]
    if not changed:
        if not touched.paths and not touched.answerable:
            return _unestablished_changed_set(touched)
        return Verdict.na("the change touches no item")
    added = git.changed_lines(tree, touched.base) if touched.base else None
    texts = []
    for rel in changed:
        if added is not None:
            lines = added.get(rel)
            if lines is None:
                continue
            try:
                body = (tree / rel).read_text(encoding="utf-8").splitlines()
            except (OSError, UnicodeDecodeError):
                continue
            if lines.whole:
                texts += body
            else:
                texts += [body[n - 1] for n in sorted(lines.lines) if 0 < n <= len(body)]
        else:
            try:
                texts += (tree / rel).read_text(encoding="utf-8").splitlines()
            except (OSError, UnicodeDecodeError):
                continue
    ids = _cited("\n".join(texts), prefixes)
    if not ids:
        return Verdict.na("the changed items name no decision, requirement, ui or rule id")
    held, why = _held(ctx, tree, green_for_tree=False)
    if held is None or not held.issuperset(ids):
        # What a cut moved to another page is added there and was written
        # before this change. Read only where an id is missing: it costs a git
        # call for each page.
        before = _item_lines_before(tree, touched, stores)
        ids = _cited("\n".join(line for line in texts if line not in before), prefixes)
        if not ids:
            return Verdict.clean(
                "the items this change touched name no design id they did not name before"
            )
    return _unheld_verdict(ids, held, why, what="the items this change touched")


def _item_lines_before(tree: Path, touched: _ChangedSet, stores: Sequence[str]) -> set[str]:
    """Every line the items stores held where this change began, on the pages it
    touched: in a store as it is configured now, or on a page the items have
    left since, which is a signpost or gone (ADR-047 D7)."""
    point = git.merge_base(tree, touched.base) if touched.base else None
    if point is None:
        return set()
    found: set[str] = set()
    for path in touched.paths:
        page = tree / path
        if path.suffix == ".rst" and (
            _in_store(path.as_posix(), stores) or not page.is_file() or _is_signpost(page)
        ):
            found.update((git.file_at(tree, point, path.as_posix()) or "").splitlines())
    return found


@rule(
    "config.rulings_by_user",
    summary="What loosens a locked setting, and the word that allows it, is the user's, never "
    "written by an agent.",
    title="Only you may loosen what is locked",
    returns=Returns.STEP,
    events=("pre-tool-use",),
)
def _rulings_by_user(ctx: RuleContext) -> Verdict:
    """ADR-021 D7, ruling 3: an agent's edit adding or changing a ruling is
    refused, naming the command the user records one with.

    Any file a config level is read from (``core/rulings.is_config_file``):
    an in-repo manifest in any checkout, the project's store
    ``invariant.yaml`` and the user level. The edit is applied to the file as
    it stands and both read as YAML; a ruling the result adds or changes is
    the agent ruling for the user. One removed is not, since that tightens.

    Since ADR-037 increment 2 (DEC_ADR_037_I2) the signers are guarded too:
    any change to the user config's ``signing`` block, and every edit of the
    signed-ruling log beside the ruleset, whatever it writes.

    Since ADR-045 (D7, I17) an edit that loosens a locked setting is refused
    too (``core/settings_edit``), as the landing would refuse it, and so is
    one of the list of what the user accepted in their own file. An edit that
    writes a word is refused for that alone: it is one change.
    """
    if not ctx.is_edit:
        return Verdict.na(_NOT_AN_EDIT)
    target = ctx.target_path
    if target is None:
        return Verdict.na("no file path in this call")
    if _is_ruling_log(ctx, Path(target)):
        return _log_refused(Path(target))
    config = rulings_reader.is_config_file(ctx.manifest, target)
    if not config and not _is_guidelines_policy(ctx, Path(target)):
        return Verdict.na(
            "not a file a config level is read from, nor the guidelines ruleset or "
            "its catalogue"
        )
    try:
        before = Path(target).read_text(encoding="utf-8")
    except FileNotFoundError:
        before = ""
    except (OSError, UnicodeDecodeError) as exc:
        return Verdict.fail(f"{target} cannot be read to judge the edit: {exc}",
                            fixes=("mend the file, then make the edit again",))
    after = _edited(ctx, before)
    if after is None:
        return Verdict.na("the edit does not apply to the file as it stands")
    if not config:
        return _ruled_by_user(Path(target), before, after)
    if rulings_reader.is_user_config(Path(target)):
        refused = _signers_by_user(ctx, Path(target), before, after)
        if refused is not None:
            return refused
    changed = rulings_reader.changed_rulings(before, after)
    if changed is None:
        changed = [] if "rulings" not in "\n".join(_edit_texts(ctx)) else ["(the edit does not read as YAML, and names rulings)"]
    if not changed:
        loosened = settings_edit.refused(
            Path(target), before, after, manifest=ctx.manifest, facts_of=ctx.setting_facts)
        return _answered(loosened) if loosened is not None else Verdict.clean(
            "the edit adds or changes no ruling, and loosens nothing that is locked")
    return Verdict.fail(
        f"this edit writes the ruling(s) {', '.join(changed)} in {Path(target).name}, "
        f"and only the user records a ruling (ADR-021 ruling 3, D7)",
        detail="A ruling lowers a rule for every session after it, so the agent "
        "cannot give it. The command that changes the setting asks the user and "
        "writes the ruling with it.",
        fixes=("leave the ruling out of the edit",
               *(_lines_for_rulings(changed) or [_SETTING_ASKED])),
    )


#: How a locked setting is changed: the command asks the user, and writes what records it.
_SETTING_ASKED = "invariant config set <key> <value> --to <signer>"


def _lines_for_rulings(keys: Sequence[str]) -> list[str]:
    """The line that asks the user for what each ruling would allow, with the
    ruling written by it (ADR-045 D7)."""
    whole = {rulings_reader.PROFILE_KEY: "enforcement.profile"}
    lines = []
    for key in keys:
        if key.startswith("("):
            continue  # what could not be read names no key
        if key.startswith(rulings_reader.SETTING_PREFIX):
            named = key.removeprefix(rulings_reader.SETTING_PREFIX)
        elif key.startswith(rulings_reader.MACHINE_PREFIX):
            named = "methodology.extra_machines"
        else:
            named = whole.get(key, f"enforcement.rules.{key}")
        lines.append(f"invariant config set {named} <value> --to <signer>")
    return list(dict.fromkeys(lines))


def _is_guidelines_policy(ctx: RuleContext, target: Path) -> bool:
    """Is ``target`` the configured guidelines ruleset, or the catalogue it
    names, in any checkout (ADR-032 D7, increment 2)?

    Compared project-relative, as the policy tree spells them: the store's
    main checkout under ``records.guidelines: store``, else every checkout
    of the repository. The catalogue is named by the ruleset as the policy
    tree holds it; a ruleset that cannot be read names none.
    """
    configured = ctx.manifest.get("guidelines.ruleset")
    rel = policy_relpath(ctx, configured)
    if rel is None:
        return False
    wanted = {rel}
    try:
        raw = yaml.safe_load((guidelines_tree(ctx) / rel).read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, yaml.YAMLError):
        raw = None
    named = raw.get("catalogue") if isinstance(raw, Mapping) else None
    if isinstance(named, str) and named.strip():
        wanted.add(posixpath.join(posixpath.dirname(rel), named))
    return any(form in wanted for form in _policy_forms(ctx, target))


def _policy_forms(ctx: RuleContext, target: Path) -> list[str]:
    """``target`` spelled as the policy tree spells its paths: store-relative
    under ``records.guidelines: store`` (none outside the store), else every
    project-relative form across the repository's checkouts."""
    if guidelines_in_store(ctx.manifest):
        store = Path(ctx.manifest.store.root)
        if not _is_within(target, store):
            return []
        return [target.resolve().relative_to(store.resolve()).as_posix()]
    return _project_relative_forms(ctx, target)


def _ruling_log_relpath(ctx: RuleContext) -> str | None:
    """The signed-ruling log's path in the policy tree, beside the configured
    ruleset (ADR-037 D4), or ``None`` with no ruleset configured."""
    rel = policy_relpath(ctx, ctx.manifest.get("guidelines.ruleset"))
    if rel is None:
        return None
    return posixpath.join(posixpath.dirname(rel), signingstore.LOG_NAME)


def _is_ruling_log(ctx: RuleContext, target: Path) -> bool:
    """Is ``target`` what the user's word is kept in: the signed-ruling log
    beside the configured ruleset, in any checkout or the store's
    (DEC_ADR_037_I2), the one beside the settings of a project with no ruleset,
    or in the user's home their own log and the list of what they accepted
    there (ADR-045 I17)?"""
    if target.name not in (signingstore.LOG_NAME, accepted.FILE):
        return False
    if target.resolve().parent == home_reader.invariant_home().resolve():
        return True
    if target.name == accepted.FILE:
        return False
    rel = _ruling_log_relpath(ctx)
    if rel is not None:
        return rel in _policy_forms(ctx, target)
    location = _location_of(ctx.manifest)
    beside = posixpath.join(posixpath.dirname(location.relpath), signingstore.LOG_NAME)
    if location.kind == "store":
        return target.resolve() == (Path(location.tree) / beside).resolve()
    return beside in _project_relative_forms(ctx, target)


def _log_refused(target: Path) -> Verdict:
    """Every agent's edit of the signed-ruling log is refused (DEC_ADR_037_I2),
    and of the list of what the user accepted (ADR-045 I17)."""
    if target.name == accepted.FILE:
        return Verdict.fail(
            f"this edit writes {target.name}, the list of what the user accepted in their own "
            f"settings, which only the command that sets one writes, once they said yes",
            detail=settings_lines.LOCKED,
            fixes=(_SETTING_ASKED,),
        )
    return Verdict.fail(
        f"this edit writes {target.name}, the log of signed rulings, which only a ruling "
        f"command appends once the user's signature verified (ADR-037 D4)",
        detail="A record in the log is the proof that the user, not an agent, gave a "
        "ruling; guidelines.user_rules_ruled verifies each one a change adds. Nothing "
        "but the signed command writes it, an append included.",
        fixes=(
            (
                "leave the log as it is: the command that gives a ruling appends its record "
                "once the user has signed it on the oracle page"
            ),
            "undo any change to the log: git checkout -- <the log>",
        ),
    )


def _signers_by_user(ctx: RuleContext, target: Path, before: str, after: str) -> Verdict | None:
    """The user config's ``signing`` block changed by an agent's edit, refused
    (DEC_ADR_037_I2); ``None`` when the edit leaves it as it was."""
    changed = rulings_reader.changed_signing(before, after)
    if changed is None:
        changed = "signing" in "\n".join(_edit_texts(ctx))
    if not changed:
        return None
    return Verdict.fail(
        f"this edit changes the signing block of {target.name}, the user config, and only "
        f"the user adds or revokes a signer (ADR-037 D2, D12, D13)",
        detail="The signers' keys are what a signed ruling is verified with, so an agent "
        "that could change them, or the keys revoked, could sign for the user. The user "
        "adds or revokes a signer at a terminal of their own, or approves a further key "
        "on the oracle page.",
        fixes=(
            "ask the user to run: invariant guidelines signer add <pending-id>",
            "ask the user to run: invariant guidelines signer revoke <key-id>",
            "ask the user to tap Approve… on the oracle page, on a device that already signs",
            "undo the edit of the signing block",
        ),
    )


def _ruled_by_user(target: Path, before: str, after: str) -> Verdict:
    """``config.rulings_by_user`` over the guidelines ruleset or catalogue:
    an edit adding or changing a ``ruled`` entry is the agent ruling for the
    user (ADR-032 D7)."""
    changed = rulings_reader.changed_ruled(before, after)
    if changed is None:
        if "ruled" not in after:
            return Verdict.clean("the edit writes no ruled entry")
        changed = ["(the edit does not read as YAML, and names ruled)"]
    if not changed:
        return Verdict.clean("the edit adds or changes no ruled entry")
    return Verdict.fail(
        f"this edit writes the ruled entr{'y' if len(changed) == 1 else 'ies'} "
        f"{', '.join(changed)} in {target.name}, and only the user rules on a "
        f"guideline (ADR-032 D7)",
        detail="A ruled exception or change passes a finding for every session "
        "after it, so the agent cannot give it. It proposes the exception in its "
        "report, and the user records it with a command that asks for confirmation "
        "at a terminal of their own.",
        fixes=(
            (
                "leave the entry out of the edit: the command that gives the ruling asks the "
                "user and writes it, and invariant check <the gate that stopped the work> "
                "names that command"
            ),
        ),
    )


def _edited(ctx: RuleContext, before: str) -> str | None:
    """The file an edit tool call would leave, or ``None`` when it does not apply."""
    tool_input = ctx.tool_input
    if ctx.tool_name == "Write":
        return str(tool_input.get("content") or "")
    edits = (
        [e for e in tool_input.get("edits") or () if isinstance(e, Mapping)]
        if ctx.tool_name == "MultiEdit"
        else [tool_input]
    )
    text = before
    for edit in edits:
        old = str(edit.get("old_string") or "")
        new = str(edit.get("new_string") or "")
        if not old:
            if text:
                return None
            text = new
            continue
        if old not in text:
            return None
        text = text.replace(old, new) if edit.get("replace_all") else text.replace(old, new, 1)
    return text


# -- a loosened locked setting has the user's word (ADR-045 D7, I17) -------------------


@rule(
    "config.changes_signed",
    summary="A locked setting gets looser only with the user's word: their passkey, or their "
    "typed yes at the Mac.",
    title="Nothing locked may get looser without your yes",
    returns=Returns.MAIN,
    events=(),
)
def _config_changes_signed(ctx: RuleContext) -> Verdict:
    """ADR-045 D7, I17: no loosened locked setting lands that nobody allowed.
    ``core/settings_landing`` proves it, of the commits named here."""
    return _answered(settings_landing.judged(lambda: _landing(ctx), ctx.mac_settings))


def _landing(ctx: RuleContext) -> settings_landing.Landing | None:
    """What lands and what it is compared with, ``None`` with no session.
    :class:`StateError` where that cannot be said."""
    if ctx.session is None:
        return None
    tree = _session_tree(ctx)
    base = str(ctx.session.get("base") or "")
    point = git.merge_base(tree, base) if base else None
    if point is None:
        raise StateError(
            f"git cannot say where this change left its base branch {base!r}" if base
            else "the session records no base branch to compare with")
    bases = _base_trees(ctx, tree, point)
    if isinstance(bases, Verdict):
        raise StateError(bases.message)
    return settings_landing.Landing(
        manifest=ctx.manifest, tree=tree, own=bases.manifest, policy=bases.policy,
        location=bases.location, read=_file_at, facts_of=ctx.setting_facts,
        move=ctx.session.get("migrate"))


def _file_at(at: git.Commit, rel: str) -> bytes | None:
    data = _at_base(at.tree, at.point, rel, "file", at.named)
    if isinstance(data, Verdict):
        raise StateError(data.message)
    return data


def _answered(answer: settings_lines.Answer) -> Verdict:
    return Verdict(answer.ok, answer.message, answer.detail, answer.fixes,
                   skipped=not answer.applies)


def _cited(text: str, prefixes: Sequence[str]) -> list[str]:
    from . import needs  # local: one reader of the docs project's needs

    return needs.cited_ids(text, prefixes)


def _session_commit_messages(ctx: RuleContext, tree: Path) -> str:
    """The messages of the session's own commits, from its base."""
    base = str((ctx.session or {}).get("base") or "")
    if not base:
        return ""
    return git.commit_messages(tree, base) or ""


@rule(
    "docs.decisions_recorded",
    summary="Every decision a session made is a need before it lands.",
    title="Every decision must be written down",
    returns=Returns.ONCE,
    events=(),
)
def _docs_decisions_recorded(ctx: RuleContext) -> Verdict:
    """ADR-018 D9: the session's declared decisions are needs at the landing.

    Each entry of ``session decisions`` is a draft (blocks, naming the
    command that makes it a need) or an id the green build of the tree in
    hand must hold; so is each decision id the session's plan and commits
    cite.
    """
    if ctx.session is None:
        return Verdict.na("no session: nothing declared")
    entries = [e for e in (ctx.session.get("decisions") or []) if isinstance(e, Mapping)]
    tree = _session_tree(ctx)
    prefixes = _design_prefixes(ctx, ("decision",))
    cited_by = "\n".join(
        [e["title"] for e in plan_reader.entries(ctx.session.get("plan") or [])]
        + [_session_commit_messages(ctx, tree)]
    )
    declared = [str(e["id"]) for e in entries if e.get("id")]
    ids = list(dict.fromkeys(declared + _cited(cited_by, prefixes)))
    drafts = [e for e in entries if not e.get("id")]
    if not ids and not drafts:
        return Verdict.na("the session declared no decision and cites none")
    problems = [
        f"draft {e.get('n')}: {e.get('draft') or '(no text)'}" for e in drafts
    ]
    held, why = _held(ctx, tree, green_for_tree=True) if ids else (set(), "")
    missing = [i for i in ids if held is None or i not in held]
    problems += [f"{i}: not a need in the green build" for i in missing]
    if not problems:
        return Verdict.clean(f"{len(ids)} decision(s), each a need {why}")
    fixes = []
    if drafts:
        # `<n>` is the draft's number as the detail names it ("draft 1: ...").
        fixes += [
            'invariant docs decision new "<title>"',
            "invariant session decisions resolve <n> <DEC_id>",
        ]
    # A draft resolved names a need too, and only a build says that it is one.
    fixes.append("invariant docs build")
    return Verdict.fail(
        f"{len(drafts)} draft decision(s) and {len(missing)} id(s) not held"
        + (f" ({why})" if held is None and missing else ""),
        detail="; ".join(problems[:_DOCS_NAMED])
        + (f"; and {len(problems) - _DOCS_NAMED} more" if len(problems) > _DOCS_NAMED else ""),
        fixes=tuple(fixes),
    )


_RECORD_OF = re.compile(r"^(.*?ADR_\d+)")


def _open_item_ids(ctx: RuleContext) -> set[str]:
    """The ids of the backlog's items in a state their machine does not end."""
    items = backend_for(ctx.manifest).load_all()
    machines: dict[str, Any] = {}
    found: set[str] = set()
    for item in items:
        if item.type not in machines:
            try:
                machines[item.type] = load_item_machine(item.type, ctx.manifest)
            except (InvariantError, OSError):
                machines[item.type] = None
        machine = machines[item.type]
        if machine is None or item.status not in machine.terminal:
            found.add(item.id)
    return found


def _open_item_increments(ctx: RuleContext) -> dict[str, str]:
    """Each increment an open backlog item names in its ``increment`` field,
    to the item that names it (ADR-031 D20)."""
    named: dict[str, str] = {}
    open_ids = _open_item_ids(ctx)
    for item in backend_for(ctx.manifest).load_all():
        if item.id not in open_ids:
            continue
        value = (item.fields or {}).get("increment")
        values = value if isinstance(value, list) else str(value or "").split(",")
        for value in values:
            for ref in queue_reader.increments_of(str(value).strip()):
                named.setdefault(ref, item.id)
    return named


@rule(
    "session.brief_accounted",
    summary="A session a started queue entry names has said what of its brief landed.",
    title="The task must say what it did of its order",
    returns=Returns.ONCE,
    events=(),
)
def _session_brief_accounted(ctx: RuleContext) -> Verdict:
    """ADR-031 D17: the account ``session brief`` records, before the merge.

    N/A for a session no started queue entry names. Otherwise its ``brief``
    must be ``met``, or ``left`` naming carriers that still hold: an open
    entry other than its own, or an open backlog item.
    """
    if ctx.session is None:
        return Verdict.na("no session")
    sid = str(ctx.session.get("id") or "")
    try:
        queue = queue_reader.read_queue(queue_reader.queue_path(ctx.manifest))
    except queue_reader.QueueUnavailable as exc:
        return Verdict.na(str(exc))
    except (InvariantError, OSError) as exc:
        return Verdict.fail(f"the queue could not be read: {exc}",
                            fixes=_mended("session.brief_accounted"))
    entry = queue_reader.serving_session(queue, sid)
    if entry is None:
        return Verdict.na("no started queue entry names this session")
    fixes = ("invariant session brief met",
             'invariant session brief left "<what did not land>" --carried-by <ENTRY_OR_ITEM>')
    brief = ctx.session.get("brief")
    if not isinstance(brief, Mapping) or brief.get("state") not in ("met", "left"):
        return Verdict.fail(
            f"{entry.id} ({entry.ref}) started this session, and it has not said what of "
            f"the brief landed",
            detail=f"brief: {entry.brief or '(the default prompt)'}",
            fixes=fixes,
        )
    if brief.get("state") == "met":
        return Verdict.clean(f"{entry.id}'s brief: met")
    carriers = [str(c) for c in brief.get("carried_by") or []]
    wanted = [c for c in carriers if c not in {e.id for e in queue.entries}]
    try:
        open_items = _open_item_ids(ctx) if wanted else set()
    except (InvariantError, OSError) as exc:
        return Verdict.fail(f"the backlog could not be read: {exc}",
                            fixes=_mended("session.brief_accounted"))
    problems = queue_reader.carrier_problems(queue, open_items, carriers, entry.id)
    if problems:
        return Verdict.fail(
            f"{entry.id}'s brief was left to work that no longer carries it",
            detail="; ".join(problems), fixes=fixes,
        )
    return Verdict.clean(f"{entry.id}'s brief: the rest is carried by {', '.join(carriers)}")


def _uncarried_note(increment) -> str:
    """Why an increment carried by nothing was not set aside by its own row."""
    if increment.dropped:
        return " (marked dropped, citing no ruling)"
    if not increment.id[:1].isdigit():
        return " (not an increment number, citing no ruling)"
    return ""


@rule(
    "docs.increments_carried",
    summary="An accepted decision record lands only when each of its increments is carried.",
    title="Every planned increment must have a place",
    returns=Returns.CHANGE,
    events=(),
)
def _docs_increments_carried(ctx: RuleContext) -> Verdict:
    """ADR-031 D20: each increment of an accepted record the session declares
    or changes is on the queue, on the backlog, built or dropped by a ruling.

    The record's increments are the rows of its ``Increments`` table
    (``core/docformat.rst_increments``). Carried: a queue entry in
    ``queued``, ``started`` or ``done`` naming ``<record id>#<increment>`` in
    its ``increment``, or an open backlog item naming it in its
    ``increment`` field; a row marked built; a row marked dropped that cites
    a ruling. A row ruled out of scope (DEC_ADR_031_B177: not an increment
    number, citing a ruling) is not an increment and is owed to nothing. No
    commit message is read.
    """
    from . import needs  # local: one reader of the docs project's types

    if ctx.session is None:
        return Verdict.na("no session")
    tree = _session_tree(ctx)
    srcdir = needs.srcdir_of(ctx.manifest, tree)
    if srcdir is None:
        return Verdict.na("no docs project")
    directives = needs.directives_of(needs.types_of(ctx.manifest), ("decision",))
    declared = {_RECORD_OF.match(str(e.get("id"))).group(1)
                for e in ctx.session.get("decisions") or []
                if isinstance(e, Mapping) and e.get("id")
                and _RECORD_OF.match(str(e.get("id")))}
    differing = _differing_from_base(ctx)
    changed = {(tree / p).resolve() for p in differing.paths}
    home = srcdir / "decisions"
    pages = sorted((home if home.is_dir() else srcdir).rglob("*.rst"))
    records: list[tuple[str, str, list]] = []
    for page in pages:
        try:
            text = page.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        record = next((d for d in rst_directives(text) if d.name in directives
                       and _RECORD_OF.fullmatch(d.options.get("id", "").strip() or "-")), None)
        if record is None:
            continue
        need = record.options["id"].strip()
        if need not in declared and page.resolve() not in changed:
            continue
        if record.options.get("status", "").strip() != "accepted":
            continue
        increments = rst_increments(text)
        if increments:
            records.append((need, page.name, increments))
    if not records:
        return Verdict.na("no accepted decision record the session declares or changes "
                          "lists increments")
    try:
        queue = queue_reader.read_queue(queue_reader.queue_path(ctx.manifest))
    except queue_reader.QueueUnavailable as exc:
        return Verdict.na(str(exc))
    except (InvariantError, OSError) as exc:
        return Verdict.fail(f"the queue could not be read: {exc}",
                            fixes=_mended("docs.increments_carried"))
    on_queue = {ref: e.id for e in queue.entries
                if e.state in (queue_reader.QUEUED, queue_reader.STARTED, queue_reader.DONE)
                for ref in queue_reader.increments_of(e.increment)}
    on_backlog: dict[str, str] | None = None
    missing: list[str] = []
    counted = ruled_out = 0
    for need, _name, increments in records:
        for increment in increments:
            if increment.ruled_out:
                ruled_out += 1
                continue
            counted += 1
            ref = f"{need}#{increment.id}"
            if increment.built or ref in on_queue:
                continue
            if increment.dropped and increment.ruling:
                continue
            if on_backlog is None:
                try:
                    on_backlog = _open_item_increments(ctx)
                except (InvariantError, OSError):
                    on_backlog = {}
            if ref in on_backlog:
                continue
            missing.append(ref + _uncarried_note(increment))
    if not missing:
        aside = f"; {ruled_out} row(s) ruled out by a ruling" if ruled_out else ""
        return Verdict.clean(f"{counted} increment(s) of {len(records)} accepted record(s), "
                             f"each built, queued, on the backlog or dropped by a ruling"
                             + aside)
    return Verdict.fail(
        f"{len(missing)} increment(s) of an accepted decision record carried by nothing: "
        f"neither on the queue nor on the backlog, nor marked built (an increment is "
        f"named <record id>#<increment>)",
        detail="; ".join(missing[:_DOCS_NAMED])
        + (f"; and {len(missing) - _DOCS_NAMED} more" if len(missing) > _DOCS_NAMED else ""),
        fixes=('invariant queue add "<LABEL>" --increment <INCREMENT_REF> --priority medium',
               'invariant item set <ITEM> --add increment=<INCREMENT_REF> --reason "<why>"',
               "mark the row **Built.**, or **Dropped** citing the user's ruling",
               "a row a ruling put out of scope: an id such as Later, citing the ruling"),
    )


@rule(
    "docs.mandate_kept",
    summary="A change does not move docs.needs.state back from enforced.",
    title="The docs must stay held strictly",
    returns=Returns.MAIN,
    events=(),
)
def _docs_mandate_kept(ctx: RuleContext) -> Verdict:
    """ADR-018 D10: an enforced project stays enforced, but by a reasoned route.

    Compares the project's own level's ``docs.needs.state`` at the base with
    the tree in hand, where that level lives (``Manifest.location``): the
    repository's manifest at the session's base, or the store's at the
    store's base (ADR-014 D9, increment 4c-2). Blocks in every profile and
    state; passes only with ``pipeline advance --force --reason``.
    """
    location = _location_of(ctx.manifest)
    tree = _session_tree(ctx)
    if location.kind == "store":
        at = _store_base(ctx)
        if isinstance(at, Verdict):
            return Verdict.fail(
                at.message,
                detail="The store's level is compared at the store's base (ADR-014 "
                "D9); an unreadable base is not an unchanged mandate.",
                fixes=at.fixes,
            )
        read_in, base, now_in = at.tree, at.point, location.tree
        named = at.named
    else:
        base = str((ctx.session or {}).get("base") or "")
        if not base:
            return Verdict.na("no base to compare the manifest with")
        read_in, now_in, named = tree, tree, base
    before_text = git.file_at(read_in, base, location.relpath)
    if before_text is None:
        return Verdict.na(f"no manifest at {named} to compare with")

    def state_of(text: str | None) -> str:
        try:
            doc = yaml.safe_load(text or "") or {}
        except yaml.YAMLError:
            return "unreadable"
        if isinstance(doc, Mapping):
            doc = location.level(doc)
        docs = doc.get("docs") if isinstance(doc, Mapping) else None
        block = docs.get("needs") if isinstance(docs, Mapping) else None
        state = block.get("state") if isinstance(block, Mapping) else None
        return str(state or "migrating")

    # Checked, and nothing moved back: a pass rather than a skip, since the
    # rule blocks in every profile and a block-level skip on every landing of
    # every migrating project would be news that is not news.
    if state_of(before_text) != "enforced":
        return Verdict.clean(f"docs.needs.state at {named} is not enforced; nothing to keep")
    try:
        now_text = (now_in / location.relpath).read_text(encoding="utf-8")
    except OSError:
        now_text = None
    now = state_of(now_text) if now_text is not None else "absent"
    if now == "enforced":
        return Verdict.clean("docs.needs.state stays enforced")
    return Verdict.fail(
        f"this change moves docs.needs.state from enforced to {now}",
        detail="The mandate is not optional (ADR-018 ruling 1). A project leaves "
        "it only by a recorded, reasoned route (D10).",
        fixes=(f"set docs.needs.state back to enforced in {location.relpath}",),
    )


# -- guidelines rules --------------------------------------------------


class RenderRefused(InvariantError):
    """A render that would write somewhere it may not, or text it may not.

    Raised while the render is planned, before anything is written, so the
    command and ``guidelines.generated_current`` refuse the same things.
    """

    exit_code = 1

    def __init__(self, message: str, fix: str) -> None:
        super().__init__(f"{message}\n  {fix}")
        self.reason = message
        self.fix = fix


@rule(
    "guidelines.ruleset_valid",
    summary="The project's guidelines ruleset loads and validates.",
    title="The house rules must load",
    returns=Returns.CHANGE,
    events=(),
)
def _guidelines_ruleset_valid(ctx: RuleContext) -> Verdict:
    ruleset, failure = load_ruleset(ctx)
    if failure is not None:
        return failure
    if ruleset is None:
        return Verdict.na("no guidelines ruleset configured")
    # A note never fails the ruleset: a new project's empty layer map is the
    # starter's state, told to map its folders (ADR-032 D2).
    return Verdict.clean(
        f"{len(ruleset.rules)} guideline(s) in {len(ruleset.sections)} section(s), "
        f"ruleset {ruleset.digest}",
        detail="; ".join(ruleset.notes),
    )


def load_ruleset(
    ctx: RuleContext, load: Callable[..., guidelines_reader.Ruleset] = guidelines_reader.load,
) -> tuple[guidelines_reader.Ruleset | None, Verdict | None]:
    """The project's ruleset, the failure that stands in for it, or neither.

    ``(None, None)`` means no ruleset is configured, and every ``guidelines.*``
    rule is then N/A (ADR-012 D3). Anything short of a ruleset that validates
    is ``(None, verdict)``, and the caller FAILS on it: a gate that needs the
    ruleset fails rather than skips when it does not load, as a pinned machine
    that cannot load already does. A configured path naming nothing inside the
    project fails for the same reason; dropping it would read as "no ruleset",
    which is a gate switched off by a typo.

    The ruleset is read from the tree in hand: the session's worktree when it
    has one, else the checkout the rule runs in. There is no fallback to
    another checkout's copy, so a ruleset broken in the session cannot pass on
    the main checkout's.

    ``load`` stands in for the reading itself, for a reader that asks again and again
    (``oracle/keptrules``). No gate hands one.
    """
    configured = ctx.manifest.get("guidelines.ruleset")
    if not configured:
        return None, None
    rel = policy_relpath(ctx, configured)
    if rel is None:
        return None, Verdict.fail(
            f"guidelines.ruleset {configured!r} names nothing inside the project",
            detail="The ruleset is project content, reviewed like a doc; a path "
            "outside every checkout of this repository is not this project's.",
            fixes=(
                (
                    "set guidelines.ruleset to a project-relative path, such as "
                    + guidelines_example(ctx)
                ),
            ),
        )
    tree = guidelines_tree(ctx)
    path = tree / rel
    if not path.is_file():
        return None, Verdict.fail(
            f"the configured guidelines ruleset {rel} does not exist",
            detail="An absent file is not an empty ruleset: it cannot be told apart "
            "from one that was never wired, so the gates that need it fail. The "
            "manifest key and the file belong in the same change.",
            fixes=(f"create {rel}", "or clear guidelines.ruleset"),
        )
    try:
        return load(path, **_ruleset_reads(ctx, tree)), None
    except guidelines_reader.RulesetError as exc:
        return None, Verdict.fail(
            f"the guidelines ruleset {rel} does not validate "
            f"({len(exc.problems)} problem(s))",
            detail="; ".join(exc.problems),
            fixes=(f"fix {rel}, then: invariant check guidelines.ruleset_valid",),
        )


def _ruleset_reads(ctx: RuleContext, tree: Path) -> dict[str, Any]:
    """What a ruleset is validated against, from the tree in hand. The registries a
    cochange rule names are read from the same tree (ADR-012 DN-A9), so a registry broken
    in the session cannot pass on another checkout's copy either."""
    adapters = _ecosystem_adapters(ctx)
    return {
        "registered": [spec.id for spec in all_rules()], "root": tree,
        "engines": _offered_engines(adapters), "sources": _source_globs(adapters),
        "files": lambda: _tree_files(ctx, tree)}


def ruleset_as(ctx: RuleContext, text: str) -> guidelines_reader.Ruleset:
    """The ruleset ``text`` would make in the place of the configured file, which stays as
    it is (DEC_ADR_045_I19B). One that does not validate is :class:`RulesetError`."""
    return guidelines_reader.parse(
        text, location=policy_relpath(ctx, ctx.manifest.get("guidelines.ruleset")),
        **_ruleset_reads(ctx, guidelines_tree(ctx)))


def ruleset_pin(ctx: RuleContext) -> dict[str, str | None] | None:
    """What a pipeline pins at ``start``: the ruleset's path and digest, or why not.

    ``None`` with no ruleset configured, so nothing is pinned (ADR-012 D3).
    Otherwise ``{"path", "digest", "error"}``. The ruleset is read through
    :func:`load_ruleset`, from the tree in hand and with its registries, so
    the pin is exactly what ``guidelines.ruleset_valid`` reads. The digest is
    the ruleset's own, the hash every verdict records, and a registry is not
    part of it: a registry is read as it stands after the change.

    A ruleset that does not load is RECORDED, with ``digest`` null and the
    failure as ``error`` (ruling DN-D). The pipeline still starts, and the
    landing refuses it through ``guidelines.ruleset_valid``.
    """
    configured = ctx.manifest.get("guidelines.ruleset")
    if not configured:
        return None
    path = policy_relpath(ctx, configured) or str(configured)
    ruleset, failure = load_ruleset(ctx)
    if failure is not None:
        detail = f": {failure.detail}" if failure.detail else ""
        return {"path": path, "digest": None, "error": f"{failure.message}{detail}"}
    return {"path": path, "digest": ruleset.digest, "error": None}


def guidelines_tree(ctx: RuleContext) -> Path:
    """The policy tree: where the guidelines records are read and rendered.

    The store's main checkout when ``records.guidelines`` is ``store``
    (ADR-014 D9, increment 4c-2), else the tree in hand: the session's
    worktree when it has one, else the checkout the call runs in. One answer
    for the ruleset gate and for `guidelines render`, so the command never
    writes a checklist into a different tree from the one whose ruleset it
    read. The files a guideline is evaluated over are the change tree's
    (:func:`change_tree`), which is the same tree only for an in-repo record.
    """
    if guidelines_in_store(ctx.manifest):
        return Path(ctx.manifest.store.root)
    return _session_tree(ctx)


def change_tree(ctx: RuleContext) -> Path:
    """The change tree: the tree in hand, whose files the guidelines are
    evaluated over (ADR-014 D9, increment 4c-2).

    The session's worktree when it has one, else the checkout the call runs
    in, wherever the guidelines records live: the change is the repository's.
    """
    return _session_tree(ctx)


def guidelines_in_store(manifest: Manifest) -> bool:
    """Are the guidelines records kept in the project's store (ADR-014 D1)?"""
    records = manifest.get("records") or {}
    return getattr(manifest, "store", None) is not None and records.get("guidelines") == "store"


def policy_relpath(ctx: RuleContext, configured: Any) -> str | None:
    """A guidelines record's path, spelled in the policy tree.

    Store-relative under ``records.guidelines: store``, where the loaded
    value is joined onto the store root and a base's raw value is already
    store-relative; else :func:`guidelines_relpath`. ``None`` when it names
    nothing inside that tree.
    """
    if configured is None:
        return None
    if guidelines_in_store(ctx.manifest):
        rel = project_relative(configured, [Path(ctx.manifest.store.root)])
        return None if rel in (None, ".") else rel
    return guidelines_relpath(ctx, configured)


def _policy_exempt(ctx: RuleContext, tree: Path, path: Path) -> bool:
    """Would a generated file at ``path`` escape review?

    In the repository, as ``is_exempt_path`` says. In the project's store a
    policy path is never exempt, since the docs lock governs it (ADR-014 D5,
    D10); only a path under a data record kept there (memory, the backlog,
    reports, sweeps), which is written at any time, counts as exempt.
    """
    store = getattr(ctx.manifest, "store", None)
    if store is not None and _is_within(Path(path), Path(store.root)):
        root = Path(store.root).resolve()
        rel = Path(path).resolve().relative_to(root).as_posix()
        return any(
            rel == base.rstrip("/") or rel.startswith(base.rstrip("/") + "/")
            for _record, base in doclock.data_paths(ctx.manifest)
        )
    return is_exempt_path(ctx.manifest, tree, path)


def _session_tree(ctx: RuleContext) -> Path:
    """The session's worktree when it has one, else the checkout in hand.

    What a rule reading the change's own files reads: from the main checkout
    (``session merge``) the work lives in the session's worktree.
    """
    return _session_worktree(ctx) or _repo_root(ctx)


def guidelines_example(ctx: RuleContext, name: str = guidelines_reader.RULESET_NAME) -> str:
    """The path a fix offers for a guidelines file: inside the project's docs
    project, where a new project's ruleset lives (ADR-020 D10), so the fix
    names ``invariant-docs/guidelines/...`` there and ``docs/guidelines/...``
    where the docs project is ``docs/``."""
    from . import needs  # local: one reader of the docs project's folder

    return guidelines_reader.ruleset_location(needs.docs_folder(ctx.manifest), name)


def guidelines_relpath(ctx: RuleContext, configured: str) -> str | None:
    """The project-relative spelling of a declared guidelines path.

    ``None`` when it names nothing inside the project: outside every checkout
    of this repository, or the project root itself.
    """
    rel = project_relative(
        configured, [ctx.manifest.root, git.toplevel(ctx.cwd), git.main_checkout(ctx.cwd)]
    )
    return None if rel in (None, ".") else rel


def touched_paths(ctx: RuleContext) -> tuple[str, ...]:
    """The session's declared plus changed files, project-relative and sorted.

    The file scope guideline selection reads (ADR-012 D7, the A5 ruling D3):
    ``_changed_set``'s union, so the working tree, the branch's commits and
    the declared set each count. A path not yet, or no longer, a file in the
    tree is kept: a declared file the session is about to create is the one
    whose rules it most needs. In a store project the store paths changed
    since the session started join it, store-relative (DEC_ADR_014_B142).
    Empty when nothing could be established, which the selection reads as no
    file filter, the direction that hides no rule.
    """
    files, _unknown = _selection_scope(ctx, _changed_set(ctx))
    return files


def _selection_scope(ctx: RuleContext, changed: _ChangedSet) -> tuple[tuple[str, ...], bool]:
    """The file scope guideline selection reads, and whether it is unknown.

    The repository leg's touched files and the store's since the session
    started. Either leg unreadable, the repository's with nothing to show,
    gives the empty scope, no file filter, and says so.
    """
    files = _touched(ctx, changed)
    if not files and not changed.answerable:
        return (), True
    store = _store_since_start(ctx)
    if not store.answerable:
        return (), True
    return tuple(sorted({*files, *store.paths})), False


def _touched(ctx: RuleContext, changed: _ChangedSet) -> tuple[str, ...]:
    files, gone = _changed_in_tree(ctx, changed, change_tree(ctx))
    return tuple(sorted({*files, *gone}))


# -- the turn index (ADR-012 ruling 8, D7, the A5 rulings D1 to D3, D10, D12) ---------


def turn_guidelines(
    manifest: Manifest, context: Callable[[], RuleContext]
) -> guidelines_reader.TurnIndex | None:
    """What the turn projection says about the guidelines, as plain data.

    ``None`` is silence: no ruleset (decided from the manifest alone, so no
    file is read, no git is asked and ``context`` is never called), and a
    pipeline in a landing or abandon state, where no agent works. With no
    pipeline the index is the always rules alone. Otherwise the state's
    roles are read from the machine the pipeline was started under, the
    file scope is :func:`touched_paths`'s union (the A5 ruling D3), and
    ``core/guidelines.select`` chooses over it. The always rules are listed
    whatever the phase and the scope (D12). The ruleset is read from the
    tree in hand. A pinned digest that differs from the tree's is carried
    as ``pin`` (DN-6); a null pin, or none, compares against the tree's.

    A ruleset that does not load, and any exception inside, is one
    ``problem`` line, so a hook that asks this can never fail on it.
    """
    if not manifest.get("guidelines.ruleset"):
        return None
    try:
        return _turn_guidelines(context())
    except Exception as exc:  # noqa: BLE001 - a projection may never fail its hook
        return guidelines_reader.TurnIndex(
            problem=(
                f"the turn index could not be computed ({type(exc).__name__}); "
                f"the ruleset is printed by: invariant guidelines show"
            )
        )


def _turn_guidelines(ctx: RuleContext) -> guidelines_reader.TurnIndex | None:
    pipeline = ctx.pipeline
    roles: tuple[str, ...] = ()
    if pipeline:
        roles = _state_roles(pipeline, ctx.manifest)
        phases = guidelines_reader.phases_for(roles)
        if not phases:
            return None
        show = f"invariant guidelines show --phase {_show_phase(roles)} --touched"
    else:
        phases = ("always",)
        show = "invariant guidelines show"
    ruleset, failure = load_ruleset(ctx)
    if failure is not None:
        return guidelines_reader.TurnIndex(
            problem=f"{failure.message}; see invariant check guidelines.ruleset_valid"
        )
    always = tuple(rule for rule in ruleset.rules if "always" in rule.phases)
    files: tuple[str, ...] = ()
    unknown = False
    chosen = always
    changed: _ChangedSet | None = None
    if pipeline:
        changed = _changed_set(ctx)
        files, unknown = _selection_scope(ctx, changed)
        chosen += tuple(
            rule for rule in guidelines_reader.select(ruleset, roles, files)
            if "always" not in rule.phases
        )
    pinned = (pipeline or {}).get("ruleset")
    pin = pinned.get("digest") if isinstance(pinned, Mapping) else None
    moved = bool(pin) and pin != ruleset.digest
    refused, problem = (
        _pin_refusals(ctx, ruleset, pinned, changed.base if changed is not None else "")
        if moved and isinstance(pinned, Mapping) else ((), None)
    )
    return guidelines_reader.TurnIndex(
        source=policy_relpath(ctx, ctx.manifest.get("guidelines.ruleset")) or "",
        digest=ruleset.digest,
        total=len(ruleset.rules),
        phases=phases,
        rules=chosen,
        files=files,
        scope_unknown=unknown,
        show=show,
        pin=pin if moved else None,
        pin_refused=refused,
        pin_problem=problem,
    )


def _pin_refusals(
    ctx: RuleContext, ruleset: guidelines_reader.Ruleset, pinned: Mapping[str, Any],
    base: str,
) -> tuple[tuple[str, ...] | None, str | None]:
    """The rules a verdict is refused on while the tree is off the pin, read
    exactly as ``plan_verdicts`` reads the pinned rules, and asked of the one
    judgement P1 asks (ADR-037 ruling 11, DEC_ADR_037_D16)."""
    rules, problem = _pinned_rules(ctx, change_tree(ctx), base, pinned)
    refused = verdicts_reader.refused_on_pin(
        ruleset.rules, pin=pinned.get("digest"), tree_digest=ruleset.digest,
        pinned_rules=rules)
    return refused, problem


def _state_roles(pipeline: Mapping[str, Any], manifest: Manifest) -> tuple[str, ...]:
    """The roles of the pipeline's current state, read from the machine it was
    started under, so a later change to the configured methodology does not
    move a running pipeline (the A5 ruling D1: the machine alone, no history)."""
    machine = load_pipeline_machine(manifest, pipeline.get("methodology") or None)
    return tuple(machine.state(str(pipeline.get("state") or "")).roles)


def _show_phase(roles: Iterable[str]) -> str:
    """The ``--phase`` that reproduces what a state with ``roles`` is shown:
    its first role that selects anything, or ``design`` for a build state,
    which sees what a design state sees."""
    return next(
        (role for role in roles if guidelines_reader.ROLE_PHASES.get(role)), "design"
    )


# -- what `guidelines render` would write --------------------------------------
#
# The render plan: every generated output of the guidelines domain decided,
# checked and privacy-scanned, with nothing written. `domains/guidelines`
# writes what it plans; `guidelines.generated_current` reads its statuses. It
# lives here rather than in the domain because a rule asks it, and `core/`
# may not import a domain (overview.md, dependency rule). One plan is why the
# drift gate and `render --dry-run` cannot disagree about "current".


@dataclass(frozen=True)
class BlockRendered:
    """What one render did, or would do, to one managed block in one file."""

    relpath: str
    name: str
    #: ``new`` (inserted), ``current``, ``stale``, ``edited`` (written only
    #: with ``overwrite_local``), or ``absent`` (no block, and none inserted).
    status: str
    written: bool


@dataclass(frozen=True)
class BlockPlan:
    """A block decided and checked, not yet written."""

    result: BlockRendered
    path: Path
    #: The whole file as it will be written, or ``None`` when it is not.
    text: str | None


@dataclass(frozen=True)
class PagePlan:
    """One generated page, decided and checked, not yet written."""

    #: ``new``, ``current``, ``stale`` or ``edited``.
    status: str
    path: Path
    relpath: str
    text: str


@dataclass(frozen=True)
class LeftPage:
    """A part an earlier render wrote and this one does not: its section is
    gone or shorter, or its page fits on one again (ADR-047 D8). Render
    removes it, unless it was ``edited`` by hand: that edit is nowhere else,
    so the page is kept and named."""

    path: Path
    relpath: str
    edited: bool


@dataclass(frozen=True)
class PagesPlan:
    """One kind of generated page (ADR-047 D8): the page at its own address
    first, then, where that is an index, its parts."""

    #: What a finding calls it: ``the checklist``, ``the rules page``.
    what: str
    pages: tuple[PagePlan, ...]
    left: tuple[LeftPage, ...] = ()

    @property
    def main(self) -> PagePlan:
        """The page at the kind's own address, whole or an index."""
        return self.pages[0]


@dataclass(frozen=True)
class RenderPlan:
    """Everything one render would write, decided before the first write."""

    #: The ruleset digest the text is rendered from.
    ruleset: str
    checklist: PagesPlan
    #: The rules as needs, ``<srcdir>/rules.rst`` (ADR-018 D12); ``None`` where
    #: the docs are not a docs project in this tree.
    rules: PagesPlan | None = None
    #: The pattern catalogue, ``<srcdir>/patterns.rst`` (ADR-032 D5); ``None``
    #: with no catalogue or no docs project in this tree.
    patterns: PagesPlan | None = None
    blocks: tuple[BlockPlan, ...] = ()
    #: The ids of the ruleset's ``always`` rules, which the block carries in
    #: full: what the always-layer note counts (A5 ruling D12).
    always: tuple[str, ...] = ()

    @property
    def kinds(self) -> tuple[PagesPlan, ...]:
        """Every kind of page there is to write, the checklist first."""
        kinds = (self.checklist, self.rules, self.patterns)
        return tuple(kind for kind in kinds if kind is not None)


def plan_render(
    ctx: RuleContext, *, insert: tuple[str, ...] = (), overwrite_local: bool = False,
    ruleset: guidelines_reader.Ruleset | None = None,
) -> RenderPlan | None:
    """What ``guidelines render`` would write, with nothing written: of the ruleset in
    the file, or of ``ruleset``, one that is not in it yet (:func:`ruleset_as`).

    ``None`` with no ruleset configured. Every refusal is a
    :class:`RenderRefused` raised before anything could be written: a ruleset
    that does not load, a target that may not take generated text (outside
    the project, the ruleset itself, a suffix ``docs.format`` disagrees with,
    exempt from isolation, a file render did not write), a malformed block
    pair, and a privacy finding in text that is about to be written. The
    tree is the tree in hand, the one the ruleset is read from.
    """
    unknown = [name for name in insert if name not in guidelines_reader.BLOCKS]
    if unknown:
        raise RenderRefused(
            f"no managed block is named {', '.join(unknown)}",
            f"--insert takes {', '.join(guidelines_reader.BLOCKS)}",
        )
    ruleset = ruleset or ruleset_or_refuse(ctx)
    if ruleset is None:
        return None

    manifest = ctx.manifest
    source = policy_relpath(ctx, manifest.get("guidelines.ruleset"))
    fmt = _checklist_format(manifest)
    tree = guidelines_tree(ctx)
    change = change_tree(ctx)
    rel = _checklist_target(ctx, source, fmt, tree)
    scanner = PrivacyScanner.from_manifest(manifest)
    checklist = _plan_checklist(ctx, ruleset, source, rel, fmt, tree, scanner)
    rules = _plan_rules_page(ctx, ruleset, source, tree, scanner)
    patterns = _plan_patterns_page(ctx, ruleset, tree, scanner)

    body = guidelines_reader.render_index_block(
        ruleset, source=source, max_lines=manifest.get("guidelines.injection.max_lines"),
        oversight=oversight_lines(manifest),
    )
    # The instruction files are the repository's, whatever tree the policy
    # records live in (ADR-014 D9, increment 4c-2).
    blocks = [
        _plan_block(change, target, body, insert, overwrite_local)
        for target in _instruction_files(
            ctx, source, rel, change, same_tree=_same_tree(tree, change)
        )
    ]
    writing = [block for block in blocks if block.text is not None]
    name = guidelines_reader.INDEX_BLOCK
    rendered = guidelines_reader.block_text(name, body)
    # Scanned once per file it is written into: a path-scoped allow entry
    # reaches the block in the file it names and in no other.
    found = [
        f"{block.result.relpath} ({name} block, line {f.line}) {f.pattern} {f.redacted}"
        for block in writing
        for f in scanner.scan_text(rendered, path=Path(block.result.relpath))
    ]
    if found:
        named = ", ".join(found)
        raise RenderRefused(
            f"the rendered block fails the privacy scan ({named}); nothing was written",
            f"remove it from {source}, then render again",
        )
    return RenderPlan(
        ruleset=ruleset.digest, checklist=checklist, rules=rules, patterns=patterns,
        blocks=tuple(blocks),
        always=tuple(r.id for r in ruleset.rules if "always" in r.phases),
    )


def oversight_lines(manifest: Manifest) -> tuple[str, ...]:
    """The oversight paragraph's lines where ``guidelines.injection.oversight``
    is on, else none (ADR-040 D2). Its verdicts line says that the agent that
    records verdicts does not land the change only where a judge role is
    configured, the one place it is true (ADR-040 D6)."""
    if manifest.get("guidelines.injection.oversight") is False:
        return ()
    return guidelines_reader.oversight(judged=judge_configured(manifest))


def oversight_on_submit(manifest: Manifest) -> str | None:
    """What a verdict submission prints after its records (ADR-040 D2): the
    paragraph's verdicts line, or ``None`` with the switch off."""
    lines = oversight_lines(manifest)
    return lines[1] if lines else None


def _docs_project_relpath(ctx: RuleContext, tree: Path) -> str | None:
    """The docs project's source directory, spelled against ``tree``, where
    the docs are a sphinx-needs project there (ADR-018 D3); else ``None``.

    ``docs.format: sphinx`` is the test, as for the docs project's gates
    (D10): a Markdown project's ``conf.py`` is no docs project. A source
    directory outside the tree (a store's) is not this command's to write.
    """
    from . import needs  # local: one reader of the docs project's source directory

    if ctx.manifest.get("docs.format") != "sphinx":
        return None
    srcdir = needs.srcdir_of(ctx.manifest, tree)
    if srcdir is None or not srcdir.is_dir():
        return None
    try:
        rel = srcdir.resolve().relative_to(Path(tree).resolve()).as_posix()
    except ValueError:
        return None
    return None if rel == "." else rel


def _plan_checklist(
    ctx: RuleContext,
    ruleset: guidelines_reader.Ruleset,
    source: str | None,
    rel: str,
    fmt: str,
    tree: Path,
    scanner: PrivacyScanner,
) -> PagesPlan:
    """The human checklist at ``rel`` in ``fmt`` (ADR-012 D3)."""
    kind = _PageKind(
        "checklist", rel, fmt, source,
        outside="set guidelines.checklist to a path outside session.exempt_paths and the "
        "declared stores",
        address="guidelines.checklist",
    )
    pages = guidelines_reader.checklist_pages(
        ruleset, fmt, source=source, limit=pages_reader.limit_of(ctx.manifest),
        page=posixpath.basename(rel),
    )
    return _plan_pages(ctx, tree, kind, pages, scanner)


#: The fix where a page of the docs project would escape review.
_DOCS_PROJECT_OUTSIDE = (
    "keep the docs project's source directory outside session.exempt_paths "
    "and the declared stores"
)


def _plan_rules_page(
    ctx: RuleContext,
    ruleset: guidelines_reader.Ruleset,
    source: str | None,
    tree: Path,
    scanner: PrivacyScanner,
) -> PagesPlan | None:
    """``<srcdir>/rules.rst``, the rules as needs (ADR-018 D12), checked as the
    checklist is, or ``None`` where there is no docs project in ``tree``."""
    from . import needs  # local: one reader of the docs project's types

    srcdir = _docs_project_relpath(ctx, tree)
    if srcdir is None:
        return None
    of_rules = needs.type_of_role(needs.types_of(ctx.manifest), "rule")
    kind = _PageKind(
        "rules page", posixpath.join(srcdir, guidelines_reader.RULES_PAGE), "sphinx", source,
        outside=_DOCS_PROJECT_OUTSIDE, address="the docs project's rules page",
    )
    pages = guidelines_reader.rule_pages(
        ruleset, source=source, limit=pages_reader.limit_of(ctx.manifest),
        directive=of_rules.directive, prefix=of_rules.prefix,
    )
    return _plan_pages(ctx, tree, kind, pages, scanner)


def _plan_patterns_page(
    ctx: RuleContext,
    ruleset: guidelines_reader.Ruleset,
    tree: Path,
    scanner: PrivacyScanner,
) -> PagesPlan | None:
    """``<srcdir>/patterns.rst``, the catalogue (ADR-032 D5), checked as the
    rules page is, or ``None`` with no catalogue or no docs project in ``tree``."""
    catalogue = ruleset.catalogue
    srcdir = _docs_project_relpath(ctx, tree) if catalogue is not None else None
    if catalogue is None or srcdir is None:
        return None
    kind = _PageKind(
        "patterns page", posixpath.join(srcdir, guidelines_reader.PATTERNS_PAGE), "sphinx",
        catalogue.path,
        outside=_DOCS_PROJECT_OUTSIDE, address="the docs project's patterns page",
    )
    pages = guidelines_reader.pattern_pages(
        catalogue, source=catalogue.path, limit=pages_reader.limit_of(ctx.manifest)
    )
    return _plan_pages(ctx, tree, kind, pages, scanner)


@dataclass(frozen=True)
class _PageKind:
    """What a refusal says of one kind of generated page, and where it lies."""

    #: ``checklist``, ``rules page`` or ``patterns page``.
    name: str
    #: The page at its own address, project-relative, and its format.
    rel: str
    fmt: str
    #: The file it is rendered from.
    source: str | None
    #: The fix where isolation exempts one of its pages.
    outside: str
    #: What names its address, as :func:`_generated_status` says it.
    address: str


def _plan_pages(
    ctx: RuleContext,
    tree: Path,
    kind: _PageKind,
    pages: Sequence[guidelines_reader.GeneratedPage],
    scanner: PrivacyScanner,
) -> PagesPlan:
    """``pages`` of one kind, each checked before any is written: clean under
    the privacy scan, over no file render did not write, and outside what
    isolation exempts. With them, what an earlier render left in their folder."""
    folder = posixpath.dirname(kind.rel)
    planned: list[PagePlan] = []
    for page in pages:
        rel = posixpath.join(folder, page.path)
        path = tree / rel
        findings = scanner.scan_text(page.text, path=Path(rel))
        if findings:
            named = ", ".join(f"{rel}:{f.line} {f.pattern} {f.redacted}" for f in findings)
            raise RenderRefused(
                f"the rendered {kind.name} fails the privacy scan ({named}); "
                f"nothing was written",
                f"remove it from {kind.source}, then render again",
            )
        status = _generated_status(path, rel, kind.fmt, page.text, kind.address)
        # Asking costs git calls, so a part is asked about only where render
        # would change it: an exempt file that stays as it is escapes no review.
        if (rel == kind.rel or status != "current") and _policy_exempt(ctx, tree, path):
            raise RenderRefused(
                f"the {kind.name} {rel} is exempt from session isolation, and a "
                f"generated file never is (ADR-012 ruling 13)",
                kind.outside,
            )
        planned.append(PagePlan(status=status, path=path, relpath=rel, text=page.text))
    now = {page.relpath for page in planned}
    left = tuple(
        LeftPage(
            path=tree / rel, relpath=rel,
            edited=guidelines_reader.managed_state(text, "", kind.fmt) == "edited",
        )
        for rel, text in _part_files(tree, kind.rel, kind.fmt) if rel not in now
    )
    return PagesPlan(what=f"the {kind.name}", pages=tuple(planned), left=left)


def _part_files(tree: Path, rel: str, fmt: str) -> list[tuple[str, str]]:
    """``(path, text)`` of each part render wrote for the generated page
    ``rel`` that is on disk (ADR-047 D8): a managed file in the folder of its
    name that says whose part it is. Any other file there is the project's."""
    folder, suffix = posixpath.splitext(rel)
    says = guidelines_reader.part_of(posixpath.basename(folder))
    found = []
    for path in sorted((tree / folder).glob(f"*{suffix}")):
        text = path.read_text(encoding="utf-8", errors="replace") if path.is_file() else ""
        if says in text and guidelines_reader.split_managed(text, fmt)[0] is not None:
            found.append((posixpath.join(folder, path.name), text))
    return found


@rule(
    "docs.plan_current",
    summary="The plan page's queue part matches the queue record it renders.",
    title="The plan page must match the line",
    returns=Returns.CHANGE,
    events=(),
)
def _docs_plan_current(ctx: RuleContext) -> Verdict:
    """ADR-032 D11 and increment 6: the generated plan page is current.

    It judges the queue part only: the page names the queue digest it was
    rendered from, and the record's digest now must be that. The session
    plans are a dated snapshot of engine state and never make it stale. It
    reports and never renders; it rides no pipeline edge, since the page
    lives in the main checkout beside the queue and moves with queue edits a
    session's change does not make: ``doctor``'s ``plan page`` row and
    ``invariant check`` ask it.
    """
    page, why = queue_reader.plan_page(ctx.manifest)
    if page is None:
        return Verdict.na(why or "no plan page")
    path = queue_reader.queue_path(ctx.manifest)
    try:
        queue = queue_reader.read_queue(path)
    except StateError as exc:
        return Verdict.fail(
            f"the plan page cannot be judged: {exc}",
            fixes=("repair the queue file, then: invariant queue render",),
        )
    text = page.read_text(encoding="utf-8") if page.is_file() else None
    standing = queue_reader.page_standing(text, queue)
    name = page.name
    if standing == queue_reader.ABSENT and not path.is_file():
        return Verdict.na("no queue record and no plan page")
    if standing == queue_reader.CURRENT:
        return Verdict.clean(
            f"{name} is current against queue {queue_reader.queue_digest(queue)}"
        )
    said = {
        queue_reader.ABSENT: f"{name} is missing: the plan page was never rendered",
        queue_reader.UNMANAGED: (
            f"{name} carries no invariant-managed marker: it is not the generated page"
        ),
        queue_reader.EDITED: f"{name} was edited by hand",
        queue_reader.STALE: (
            f"{name} is stale: it names queue {queue_reader.page_digest(text or '')}, "
            f"and the queue is {queue_reader.queue_digest(queue)}"
        ),
    }
    fix = (
        "move the hand-written page, then: invariant queue render"
        if standing == queue_reader.UNMANAGED
        else "invariant queue render"
    )
    return Verdict.fail(
        said[standing],
        detail="The queue record is the plan page's source (ADR-032 D11); the page is "
        "rendered again by every queue edit. This rule reports; it never renders.",
        fixes=(fix,),
    )


def ruleset_or_refuse(
    ctx: RuleContext, load: Callable[..., guidelines_reader.Ruleset] = guidelines_reader.load,
) -> guidelines_reader.Ruleset | None:
    """The ruleset a guidelines command works from, ``None`` with none configured.

    A ruleset that does not load is :class:`RenderRefused`, carrying the
    failure ``guidelines.ruleset_valid`` reports, so every command refuses
    exactly what the gate fails. ``load`` is as :func:`load_ruleset` takes it.
    """
    ruleset, failure = load_ruleset(ctx, load)
    if failure is not None:
        fixes = "; ".join(failure.fixes) or "fix the ruleset"
        detail = f": {failure.detail}" if failure.detail else ""
        raise RenderRefused(f"{failure.message}{detail}", fixes)
    return ruleset


def _checklist_format(manifest: Manifest) -> str:
    fmt = manifest.get("docs.format")
    if fmt not in guidelines_reader.CHECKLIST_SUFFIXES:
        raise RenderRefused(
            f"docs.format {fmt!r} has no checklist renderer",
            f"set docs.format to one of {', '.join(guidelines_reader.CHECKLIST_SUFFIXES)}",
        )
    return fmt


def _checklist_target(ctx: RuleContext, source: str, fmt: str, tree: Path) -> str:
    suffix = guidelines_reader.CHECKLIST_SUFFIXES[fmt]
    configured = ctx.manifest.get("guidelines.checklist")
    if configured is None:
        return _default_checklist(ctx, source, suffix, tree)
    rel = policy_relpath(ctx, configured)
    if rel is None:
        raise RenderRefused(
            f"guidelines.checklist {configured!r} names nothing inside the project",
            "set it to a project-relative path, or null for one beside the ruleset",
        )
    if rel == source:
        raise RenderRefused(
            f"guidelines.checklist {rel} is the ruleset; rendering would "
            f"overwrite the source with its own rendering",
            "point guidelines.checklist somewhere else, or set it to null",
        )
    if PurePosixPath(rel).suffix != suffix:
        raise RenderRefused(
            f"guidelines.checklist {rel} does not end in {suffix}, and "
            f"docs.format is {fmt}",
            f"name a {suffix} file, or set guidelines.checklist to null",
        )
    return rel


def _same_tree(one: Path, other: Path) -> bool:
    try:
        return Path(one).resolve() == Path(other).resolve()
    except OSError:  # pragma: no cover - a resolve that cannot answer
        return False


def _instruction_files(
    ctx: RuleContext, source: str, checklist: str, tree: Path, *, same_tree: bool = True
) -> list[str]:
    """The instruction files' project-relative paths, each checked, once each.

    ``guidelines.instruction_files``, or with that key null the host
    adapter's default the context carries. ``tree`` is the change tree; the
    ruleset and the checklist can be the same file as one only when they
    are read in that tree too (``same_tree``).
    """
    configured = ctx.manifest.get("guidelines.instruction_files")
    named = ctx.host_instruction_files if configured is None else configured
    found: list[str] = []
    for entry in named:
        rel = guidelines_relpath(ctx, entry)
        if rel is None:
            raise RenderRefused(
                f"the instruction file {entry!r} names nothing inside the project",
                "set guidelines.instruction_files to project-relative paths",
            )
        if PurePosixPath(rel).suffix != ".md":
            raise RenderRefused(
                f"the instruction file {rel} is not a markdown file, and the "
                f"block markers are markdown comments",
                "name .md files in guidelines.instruction_files",
            )
        if same_tree and rel in (source, checklist):
            what = "ruleset" if rel == source else "checklist"
            raise RenderRefused(
                f"the instruction file {rel} is also the guidelines {what}",
                "name a different file in guidelines.instruction_files",
            )
        if is_exempt_path(ctx.manifest, tree, tree / rel):
            outside = "name a file outside session.exempt_paths and the declared stores"
            raise RenderRefused(
                f"the instruction file {rel} is exempt from session isolation, "
                f"and a generated file never is (ADR-012 ruling 13)",
                outside
                if configured is not None
                # The host's default, not a file the project named: "none"
                # is the setting that lets the checklist render alone.
                else f"set guidelines.instruction_files: [] for no instruction "
                f"file, or {outside}",
            )
        if rel not in found:
            found.append(rel)
    return found


def _plan_block(
    tree: Path, rel: str, body: str, insert: tuple[str, ...], overwrite_local: bool
) -> BlockPlan:
    name = guidelines_reader.INDEX_BLOCK
    path = tree / rel
    existing = path.read_text(encoding="utf-8") if path.is_file() else ""
    try:
        block = guidelines_reader.find_blocks(existing).get(name)
    except guidelines_reader.BlockError as exc:
        raise RenderRefused(
            f"{rel} {exc}; nothing was written",
            "repair the pair by hand (a begin and an end line per block, "
            "never nested), then render again",
        ) from exc
    if block is None:
        if name not in insert:
            return BlockPlan(BlockRendered(rel, name, "absent", False), path, None)
        text = guidelines_reader.append_block(existing, name, body)
        return BlockPlan(BlockRendered(rel, name, "new", True), path, text)
    state = guidelines_reader.block_state(block, body)
    if state == "edited" and not overwrite_local:
        return BlockPlan(BlockRendered(rel, name, state, False), path, None)
    text = guidelines_reader.replace_block(existing, block, body)
    return BlockPlan(BlockRendered(rel, name, state, True), path, text)


def _default_checklist(ctx: RuleContext, source: str, suffix: str, tree: Path) -> str:
    """Where a null ``guidelines.checklist`` puts the checklist: beside the
    ruleset, or under the mandate in the docs project's source directory,
    beside ``rules.rst``, where the starter's toctree names both (ADR-018
    D12)."""
    if ctx.manifest.get("docs.needs.state") == "enforced":
        srcdir = _docs_project_relpath(ctx, tree)
        if srcdir is not None:
            return posixpath.join(srcdir, f"checklist{suffix}")
    return posixpath.join(posixpath.dirname(source), f"checklist{suffix}")


def _generated_status(path: Path, rel: str, fmt: str, text: str, setting: str) -> str:
    existing = path.read_text(encoding="utf-8") if path.exists() else None
    state = guidelines_reader.managed_state(existing, text, fmt)
    if state == "unmanaged":
        raise RenderRefused(
            f"{rel} exists and has no invariant-managed marker, so render "
            f"did not write it and will not overwrite it",
            f"move that file, or point {setting} at another path"
            if setting.startswith("guidelines.")
            else f"move that file: render writes {setting} there",
        )
    return state


def _always_layer_gap(plan: RenderPlan, manifest: Manifest) -> tuple[str, str] | None:
    """``(message, fix)`` when always rules exist and no block carries them.

    The A5 ruling D12. The managed block is where a host reads the always
    rules as standing instructions, so a ruleset with always rules and no
    instruction file carrying the block has lost that layer, though the turn
    index still lists them (A5.2). The files are the plan's, so the manifest's
    ``guidelines.instruction_files`` or the host default the context carries;
    nothing here names a host's file. A block that is present counts whatever
    its state: a stale or hand-edited one is drift, the gate's own finding.
    ``None`` with no always rules or with a block present, and with no file
    to carry one under ``records.agents: local``: nothing of invariant's is
    committed there, so no block is written, and the hook context carries the
    always rules by design (ADR-014 D11). Likewise with
    ``guidelines.instruction_files`` an explicit empty list: the project chose
    no block (BUG_161).
    """
    if not plan.always or any(b.result.status != "absent" for b in plan.blocks):
        return None
    if not plan.blocks and (
        manifest.get("records.agents") == "local"
        # An explicit empty list chose no block (BUG_161).
        or manifest.get("guidelines.instruction_files") == []
    ):
        return None
    name = guidelines_reader.INDEX_BLOCK
    count = len(plan.always)
    rules = f"{count} always rule{'' if count == 1 else 's'}"
    command = f"invariant guidelines render --insert {name}"
    if not plan.blocks:
        return (
            (
                f"{rules} but no instruction file is configured to carry the {name} "
                f"block; the turn index still lists them on every turn"
            ),
            (
                f"set guidelines.instruction_files to the project's instruction file, "
                f"then: {command}"
            ),
        )
    files = ", ".join(b.result.relpath for b in plan.blocks)
    return (
        (
            f"{rules} but no instruction file carries the {name} block ({files}); "
            f"the turn index still lists them on every turn"
        ),
        command,
    )


def always_layer_summary(ctx: RuleContext) -> str | None:
    """``doctor``'s ``guidelines always layer`` row, ``None`` for no row.

    A warning, never a failure (the A5 ruling D12). No row with no ruleset,
    with no always rules, with a block present, or when the render plan is
    refused: that refusal is the ``guidelines generated`` row's warning, and
    a ruleset that does not load is the ``guidelines ruleset`` row's failure.
    """
    try:
        plan = plan_render(ctx)
    except RenderRefused:
        return None
    gap = None if plan is None else _always_layer_gap(plan, ctx.manifest)
    if gap is None:
        return None
    message, fix = gap
    return f"{message}; try: {fix}"


#: How many parts of one page the drift gate names for each thing it says.
_PARTS_NAMED = 3


def _page_findings(kind: PagesPlan) -> list[tuple[int, str]]:
    """What the drift gate says of one kind of page, each with how many pages
    it speaks of. A page edited by hand is always named, since somebody has to
    look at it; of the parts that are missing, stale or left over the first
    few are and the rest are counted, since one render puts them all right."""
    main, *parts = kind.pages
    found: list[tuple[int, str]] = []
    if main.status == "new":
        found.append((1, f"{main.relpath} is missing: {kind.what} was never rendered"))
    elif main.status == "stale":
        found.append((1, f"{main.relpath} is stale: rendered from an older ruleset"))
    for pages, said in (
        ([p for p in parts if p.status == "new"], f"missing from {kind.what}"),
        ([p for p in parts if p.status == "stale"], "stale: rendered from an older ruleset"),
        ([p for p in kind.left if not p.edited], "left over from an earlier render"),
    ):
        if pages:
            more = len(pages) - _PARTS_NAMED
            shown = ", ".join(page.relpath for page in pages[:_PARTS_NAMED])
            rest = f" and {more} more" if more > 0 else ""
            verb = "is" if len(pages) == 1 else "are"
            found.append((len(pages), f"{shown}{rest} {verb} {said}"))
    found += [
        (1, f"{page.relpath} was edited by hand") for page in kind.pages if page.status == "edited"
    ]
    found += [
        (1, f"{page.relpath} is left over and was edited by hand")
        for page in kind.left if page.edited
    ]
    return found


@rule(
    "guidelines.generated_current",
    summary="Every generated guidelines output matches what render would write now.",
    title="Copies of the house rules must be fresh",
    returns=Returns.CHANGE,
    events=(),
)
def _guidelines_generated_current(ctx: RuleContext) -> Verdict:
    """ADR-012 D3, "Drift is a rule". It reports and never renders.

    Every generated page, with each part of one cut to the limit (ADR-047 D8),
    and each ``guidelines/index`` block are compared with the render plan, so
    "current" is what ``guidelines render --dry-run`` says. A part an earlier
    render left behind is a finding too. A block nobody inserted is none:
    render never inserts one unasked. A refusal fails the rule as well,
    because drift render refuses to fix cannot be fixed by the command this
    rule points at. Always rules that no instruction file's block carries are
    noted in the detail and never fail it (the A5 ruling D12).
    """
    try:
        plan = plan_render(ctx)
    except RenderRefused as exc:
        return Verdict.fail(
            f"the generated guidelines outputs cannot be checked: {exc.reason}",
            detail="This is what `invariant guidelines render` refuses, so drift "
            "here could not be fixed by rendering.",
            fixes=(exc.fix,),
        )
    if plan is None:
        return Verdict.na("no guidelines ruleset configured")

    #: What is said, each with how many outputs it speaks of.
    findings = [found for kind in plan.kinds for found in _page_findings(kind)]
    edited_block = False
    absent: list[str] = []
    for block in plan.blocks:
        result = block.result
        where = f"{result.relpath} ({result.name} block)"
        if result.status == "stale":
            findings.append((1, f"{where} is stale: rendered from an older ruleset"))
        elif result.status == "edited":
            findings.append((1, f"{where} was edited by hand"))
            edited_block = True
        elif result.status == "absent":
            absent.append(f"no {result.name} block in {result.relpath} (none inserted)")
    gap = _always_layer_gap(plan, ctx.manifest)
    note = [f"{gap[0]}; try: {gap[1]}"] if gap else []

    if not findings:
        current = sum(len(kind.pages) for kind in plan.kinds) + len(plan.blocks) - len(absent)
        return Verdict.clean(
            f"{current} generated output(s) current against ruleset {plan.ruleset}",
            detail="; ".join(absent + note) or None,
        )
    drifted = sum(count for count, _said in findings)
    kept = [page.relpath for kind in plan.kinds for page in kind.left if page.edited]
    fixes = []
    if drifted > len(kept):  # the rest is what a render puts right
        hand_edited = edited_block or any(
            page.status == "edited" for kind in plan.kinds for page in kind.pages
        )
        fixes.append(
            "move the edit into the ruleset, then: invariant guidelines render"
            if hand_edited
            else "invariant guidelines render"
        )
    if edited_block:
        fixes.append(
            "invariant guidelines render --overwrite-local  # takes the rendered "
            "block back over the hand edit"
        )
    fixes += [f"move the edit into the ruleset, then delete {rel}" for rel in kept]
    return Verdict.fail(
        f"{drifted} generated guidelines output(s) not current against ruleset "
        f"{plan.ruleset}: " + "; ".join(said for _count, said in findings),
        detail=" ".join([
            (
                "The ruleset is the source of every generated output (ADR-012 D3). "
                "This rule reports; it never renders."
            ),
            *(f"Also: {line}" for line in note),
        ]),
        fixes=tuple(fixes),
    )


@rule(
    "guidelines.mechanical_clean",
    summary=(
        "No new or unanswerable blocker finding of a pattern, boundary, cochange, "
        "exists or listed guideline."
    ),
    title="No change may break a house rule",
    returns=Returns.CHANGE,
    events=(),
)
def _guidelines_mechanical_clean(ctx: RuleContext) -> Verdict:
    """ADR-012 D4, D5 and D12, and the A3 rulings DN-2 to DN-4, DN-13, DN-16.

    The ``pattern``, ``boundary`` and ``cochange`` guidelines evaluated over
    the changed files only (D4), read from the tree in hand, and the tree
    kinds ``exists`` and ``listed`` asked once each when the change touches a
    file they cover (DEC_ADR_033_I3). ``core/findings``
    evaluates and this rule does every read: the bytes, the mask through the
    declared adapters, the references through them, the changed set, and
    what git knows about the change (the merge base, the lines it added, a
    file's bytes there). A new or unanswerable finding of a blocker rule, or
    of a registry class mapped to blocker, fails it. A warn finding is
    reported inside a pass. Every finding is printed in D5's record shape and
    kept nowhere.

    The baseline (D6, A3 increment 5) is read first, in full or not at all,
    and a baseline that does not read fails the rule. A pattern or boundary
    finding it records is baselined and never counted, whether or not its
    file is touched (ruling 5); a cochange finding never has an entry to be
    in (DN-4). A recorded entry of a touched file that no finding holds is
    stale, and is reported in the detail only: failing it is
    ``guidelines.baseline_only_shrinks``' (DN-5).

    A live grant naming a guideline (A3.7, ruling 4) passes that guideline's
    new blocker findings in this evaluation, as ``overridden``, and the
    verdict names the grant; an unused grant is named too. Every other
    finding stands, an unanswerable one of that guideline included. The
    grant is read here and never spent: the CLI spends it at the advance it
    lets through.
    """
    ruleset, failure = load_ruleset(ctx)
    if failure is not None:
        return _judged_nothing(Verdict.fail(
            f"no guideline can be evaluated: {failure.message}",
            detail=failure.detail,
            fixes=failure.fixes,
        ), Against.RULES_UNREAD)
    if ruleset is None:
        return Verdict.na("no guidelines ruleset configured")
    baseline, broken = load_baseline(ctx, ruleset)
    if broken is not None:
        return _judged_nothing(Verdict.fail(
            f"no guideline can be evaluated: {broken.message}",
            detail=broken.detail,
            fixes=broken.fixes,
        ), Against.LIST_UNREAD)
    changed = _changed_set(ctx)
    if not changed.answerable:
        # Stricter than `docs.updated`, which reads a partial set when the
        # working tree is dirty: a finding in a committed file nobody can
        # list would pass unseen.
        return _judged_nothing(_unestablished_changed_set(changed), Against.CHANGE_UNREAD)

    tree = change_tree(ctx)
    adapters = _ecosystem_adapters(ctx)
    files, gone = _changed_in_tree(ctx, changed, tree)
    evaluation = findings_reader.evaluate(
        ruleset.rules,
        files,
        **_finding_reads(ctx, tree, adapters),
        gone=gone,
        history=_change_history(ctx, tree, changed.base, adapters),
        registries=ruleset.registries,
        fitness=_fitness_reads(ctx, tree),
        sdk_base=_sdk_base_reads(ctx, tree, changed.base),
        set_aside=_marker_set_aside(ctx, adapters),
    )
    ratcheted = findings_reader.ratchet(
        evaluation.findings, _active_entries(ruleset, baseline or ()),
        touched=set(files) | set(gone),
    )
    grants = guideline_grants(ctx, ruleset)
    found = findings_reader.overridden(ratcheted.findings, grants)
    records = tuple(f.record(ruleset.digest) for f in found)
    blocking = [f for f in found if f.blocks]
    warned = [f for f in found if f.counts and not f.blocks]
    baselined = [f for f in found if f.status == "baselined"]
    excepted = [f for f in found if f.status == "excepted"]
    passed = [f for f in found if f.status == "overridden"]
    detail = _mechanical_detail(
        evaluation, warned, excepted, baselined, ratcheted.stale,
        overridden=passed, grants=grants,
    )
    counted = [f"{len(baselined)} baselined"] if baselined else []
    if passed:
        counted.append(f"{len(passed)} passed by override")
    overridden = _passed_findings(passed)
    if blocking:
        held = f" ({', '.join(counted)})" if counted else ""
        return Verdict(
            ok=False,
            message=f"{len(blocking)} new or unanswerable blocker finding(s){held}: "
            + "; ".join(f.describe() for f in blocking),
            detail=detail,
            fixes=_mechanical_fixes(blocking),
            stopped=_mechanical_stopped(ruleset, files, blocking),
            findings=records,
            overridden=overridden,
            ruleset=ruleset.digest,
            grants=tuple(grants.items()),
        )
    return Verdict(
        ok=True,
        message=f"no new blocker finding in {evaluation.scanned} changed file(s) "
        f"under {evaluation.rules} mechanical guideline(s), "
        f"ruleset {ruleset.digest}" + "".join(f"; {part}" for part in counted),
        detail=detail,
        findings=records,
        overridden=overridden,
        ruleset=ruleset.digest,
        grants=tuple(grants.items()),
    )


def _judged_nothing(failure: Verdict, why: Against) -> Verdict:
    """``failure`` of a guideline gate that could judge no rule at all, saying
    what it could not read (ADR-044 I1)."""
    return replace(failure, stopped=(Stopped((why,), fixes=failure.fixes),))


#: What each status a blocking finding can have is to ``core/routes``.
_FINDING_AGAINST = {"new": Against.NEW, "unanswerable": Against.UNREADABLE}


def _mechanical_stopped(
    ruleset: guidelines_reader.Ruleset, files: Sequence[str],
    blocking: Iterable[findings_reader.Finding],
) -> tuple[Stopped, ...]:
    """The blocking findings by rule, in the order found (ADR-044 I1)."""
    by_rule: dict[str, list[findings_reader.Finding]] = {}
    for finding in blocking:
        by_rule.setdefault(finding.rule, []).append(finding)
    return tuple(
        Stopped(
            against=tuple(dict.fromkeys(_FINDING_AGAINST[f.status] for f in found)),
            rule=rule.id,
            places=tuple(dict.fromkeys(Place(f.path, f.line, f.fingerprint) for f in found)),
            files=findings_reader.clearing_files(rule, files, found),
            fixes=_mechanical_fixes(found),
        )
        for rule, found in (
            (ruleset.by_id(rule_id), found) for rule_id, found in by_rule.items())
        if rule is not None
    )


def _passed_findings(
    passed: Iterable[findings_reader.Finding],
) -> tuple[tuple[str, str], ...]:
    """Each guideline whose new blocker findings a grant passed, with where
    they are: what the gate would have blocked on without the grant."""
    places: dict[str, list[str]] = {}
    for f in passed:
        where = f.path if f.line is None else f"{f.path}:{f.line}"
        places.setdefault(f.rule, []).append(where)
    return tuple((rule_id, ", ".join(found)) for rule_id, found in places.items())


#: The gates a grant naming a guideline passes, one per kind of answer
#: (ADR-012 ruling 4, D12): the findings of a pattern, boundary or cochange
#: guideline, and the verdict of a judgement guideline (A4 increment 5).
MECHANICAL_GATE = "guidelines.mechanical_clean"
VERDICTS_GATE = "guidelines.verdicts_complete"
#: The gates a ruling on a house rule or a plug-in settles: what is judged for the
#: ways a signing request carries (ADR-044 I4).
RULING_GATES = (MECHANICAL_GATE, VERDICTS_GATE, "guidelines.blocking_verdicts",
                "plugins.removal_proven")


def guideline_family_gate(guideline: guidelines_reader.Guideline) -> str | None:
    """The gate a grant naming ``guideline`` passes, or ``None`` for one no
    grant passes (an ``engine`` guideline, answered by its own rule)."""
    if guideline.check.kind == "judgement":
        return VERDICTS_GATE
    if guideline.check.kind in findings_reader.EVALUATED_KINDS:
        return MECHANICAL_GATE
    return None


def guideline_gate_of(ctx: RuleContext, guideline_id: str) -> str | None:
    """The family gate a grant naming ``guideline_id`` passes, read from the
    ruleset of the tree in hand; ``None`` when no ruleset loads there or it
    names no such guideline, so a caller says "its family gate"."""
    ruleset, failure = load_ruleset(ctx)
    if failure is not None or ruleset is None:
        return None
    guideline = ruleset.by_id(guideline_id)
    return None if guideline is None else guideline_family_gate(guideline)


def guideline_grants(
    ctx: RuleContext,
    ruleset: guidelines_reader.Ruleset | None = None,
    *,
    judgement: bool = False,
) -> dict[str, str]:
    """The live grants naming a guideline, each with the reason it gives.

    ADR-012 D12, ruling 4. A grant is held in ``session.pending_overrides``
    beside the grants that name a rule, in the same shape; one naming no
    registered rule names a guideline, since no guideline id may be a rule
    id (DN-15). This only READS the grant: spending it is the delivery
    surface's, the CLI's at a pipeline advance, and asking a rule must not
    change the world.

    With ``ruleset``, the grants are split by family gate, so each gate
    names only its own (A4.5): ``judgement=True`` keeps the grants naming a
    judgement guideline, for ``guidelines.verdicts_complete``, and
    ``judgement=False`` every other, for ``guidelines.mechanical_clean``,
    which keeps naming a grant whose guideline left the ruleset (A3.7).
    """
    grants: dict[str, str] = {}
    for held in (ctx.session or {}).get("pending_overrides") or ():
        if not isinstance(held, Mapping):
            continue
        rule_id = held.get("rule")
        if not isinstance(rule_id, str) or rule_id in _REGISTRY:
            continue
        if ruleset is not None:
            guideline = ruleset.by_id(rule_id)
            judged = guideline is not None and guideline.check.kind == "judgement"
            if judged != judgement:
                continue
        grants[rule_id] = str(held.get("reason") or "no reason given")
    return grants


#: The evidence key each landing's guidelines record is appended to by
#: ``domains/pipeline`` (ADR-012 DN-7, A4.6). A pipeline carrying it reached
#: its landing.
LANDINGS_KEY = "guidelines_landings"


def session_change(ctx: RuleContext) -> str | None:
    """The digest of the session's change now (``git.change_digest``), read in
    its worktree; ``None`` when git cannot say, or that worktree is gone."""
    session = ctx.session or {}
    if session.get("worktree") and _session_worktree(ctx) is None:
        return None
    return git.change_digest(change_tree(ctx), str(session.get("base") or ""))


def user_overturn(
    ctx: RuleContext, guideline_id: str, change: Callable[[], str | None] | None = None
) -> verdicts_reader.Overturn | None:
    """The user's overturn standing on ``guideline_id``, or ``None``: the
    reading :func:`verdicts.overturn_in_force` makes, over the session's
    pipelines in order and the change now (DEC_ADR_040_B203).

    A record's place is named by its pipeline's start and its position in the
    append-only list. An earlier pipeline that reached its landing settled
    what was overturned in it, so the reading starts afresh after it.
    ``change`` is the change now when the caller reads it already.
    """
    placed: list[tuple[str, Any]] = []
    for run in (*ctx.earlier_pipelines, ctx.pipeline):
        evidence = run.get("evidence") if isinstance(run, Mapping) else None
        if not isinstance(evidence, Mapping):
            continue
        rows = evidence.get("verdicts")
        rows = rows if isinstance(rows, list) else []
        placed += [(f"{run.get('started')}#{n}", row) for n, row in enumerate(rows)]
        if run is not ctx.pipeline and evidence.get(LANDINGS_KEY):
            placed = []
    return verdicts_reader.overturn_in_force(
        placed, guideline_id, change or (lambda: session_change(ctx)))


def grants_over_overturn(ctx: RuleContext) -> frozenset[str]:
    """The guidelines whose held grant the user gave over the very overturn
    that stands on them (its ``over``), the only grants that pass one
    (DEC_ADR_040_B203). Read only, as :func:`guideline_grants` is."""
    over: set[str] = set()
    for held in (ctx.session or {}).get("pending_overrides") or ():
        if not isinstance(held, Mapping) or not held.get("over"):
            continue
        overturn = user_overturn(ctx, str(held.get("rule")))
        if overturn is not None and overturn.name == held["over"]:
            over.add(str(held.get("rule")))
    return frozenset(over)


@dataclass(frozen=True)
class GrantOutcome:
    """What one advance did with one grant a guideline family gate read."""

    guideline: str
    gate: str
    #: The grant's reason, as the gate read it; ``None`` for a passed
    #: guideline the verdict names without the grant behind it.
    reason: str | None
    #: The advance relied on it, so it is spent; otherwise it is held.
    spent: bool
    #: What the gate would have failed on without it; ``None`` when it
    #: passed nothing that would have failed the gate.
    passed: str | None
    #: Why it is held; empty when it is spent.
    why: str

    def record(self) -> dict[str, Any]:
        return {
            "guideline": self.guideline, "gate": self.gate, "reason": self.reason,
            "outcome": "spent" if self.spent else "held",
            "passed": self.passed, "why": self.why,
        }


def grant_outcomes(evaluated: Evaluated) -> tuple[GrantOutcome, ...]:
    """Each grant ``evaluated`` read or relied on, and whether an advance
    that succeeded with this verdict spends it (ADR-012 ruling 4, A3.7).

    The one decision: ``cli/main`` spends what it answers spent, and a
    landing records it (A4.6). A grant is spent only where it decided the
    advance: the gate blocks or asks here, passed, and the grant passed a
    guideline that would otherwise have failed it. At ``warn`` nothing was
    stopped, a gate still failing on another guideline was forced past, and
    a grant that passed nothing decided nothing; each is held, with why.
    Grants come in the order the gate read them, then any passed guideline
    the verdict names without one.
    """
    verdict = evaluated.verdict
    gate = evaluated.rule_id
    stopping = evaluated.level in (Level.BLOCK, Level.ASK)
    decided = stopping and verdict.ok and not verdict.skipped
    reasons = dict(verdict.grants)
    passed = dict(verdict.overridden)
    out: list[GrantOutcome] = []
    for guideline in [*reasons, *(g for g in passed if g not in reasons)]:
        stopped_on = passed.get(guideline)
        if stopped_on is None:
            why = f"it passed nothing that would have failed {gate}"
        elif decided:
            why = ""
        elif stopping:
            why = f"{gate} still failed on another guideline, so the grant passed nothing"
        else:
            why = f"{gate} is {evaluated.level.value} here, so nothing was stopped"
        out.append(GrantOutcome(
            guideline=guideline, gate=gate, reason=reasons.get(guideline),
            spent=stopped_on is not None and decided, passed=stopped_on, why=why,
        ))
    return tuple(out)


#: What keeps the user's own word: a pass over it would be an agent giving it.
_KEEPS_YOUR_WORD = frozenset({"config.rulings_by_user"})


def check_override_refusal(rule_id: str) -> Refusal | None:
    """Why no one-time pass goes over the registered rule ``rule_id``, or
    ``None`` (ADR-044 I2). ``invariant override`` and the list of ways ask it."""
    if rule_id not in _KEEPS_YOUR_WORD:
        return None
    return Refusal(
        "This checkpoint keeps your own word, so only you can give it.",
        f"{rule_id} keeps an agent from writing what only the user allows, so no override "
        f"passes it (ADR-021 ruling 3). Ask for it instead: {_SETTING_ASKED}",
        _SETTING_ASKED,
    )


def guideline_override_refusal(
    ctx: RuleContext, guideline_id: str, ruleset: guidelines_reader.Ruleset | None = None
) -> Refusal | None:
    """Why ``invariant override <guideline_id>`` may not be granted, or ``None``.

    The one place that says so, for two readers (ADR-044 D4): the command
    prints the refusal's ``text``, and every list of the ways past a block
    shows its ``plain`` sentence. ``ruleset`` is the tree's when the caller has
    read it already.

    ADR-012 ruling 4 and D12. The id must name a guideline in the ruleset of
    the tree in hand, read as the guideline gates read it, and the guideline
    must be one its family gate can be stopped by: a pattern, boundary or
    cochange guideline at blocker (``guidelines.mechanical_clean``), or a
    judgement guideline whose phases owe a verdict, at either severity
    (``guidelines.verdicts_complete``, A4.5). A grant nothing could ever
    spend is refused rather than held: a control handed back that silently
    does nothing is worse than one never offered (ADR-001 D25).

    A judgement the user overturned is refused on a guideline the project
    owns while the overturn stands: it reopens the work, and a session does
    not pass the user's word itself (DEC_ADR_040_B203). On one the user owns
    the grant is the user's own, so it is not refused here.
    """
    ruleset, failure = (ruleset, None) if ruleset is not None else load_ruleset(ctx)
    if failure is not None:
        detail = f" ({failure.detail})" if failure.detail else ""
        return Refusal(
            "The house rules cannot be read.",
            f"no rule {guideline_id!r}, and no guideline can be named: "
            f"{failure.message}{detail}",
        )
    if ruleset is None:
        return Refusal(
            "This project has no house rules.",
            f"no rule {guideline_id!r}, and no guidelines ruleset is configured, so "
            f"it names no guideline either; 'invariant rules list' shows the rules",
        )
    guideline = ruleset.by_id(guideline_id)
    if guideline is None:
        ids = [r.id for r in ruleset.rules]
        near = get_close_matches(guideline_id, ids, n=1, cutoff=0.6)
        hint = f"; did you mean {near[0]!r}?" if near else ""
        return Refusal(
            "The house rules have no such rule.",
            f"no rule or guideline {guideline_id!r}{hint} 'invariant rules list' "
            f"shows the rules, and 'invariant guidelines show' the guidelines",
        )
    gate = guideline_family_gate(guideline)
    if gate is None:
        return Refusal(
            "A checkpoint answers this rule, so a pass has to name that one.",
            f"guideline {guideline_id!r} is enforced by the rule "
            f"{guideline.check.rule}, so override that: "
            f"{routes.override_line(str(guideline.check.rule))}",
        )
    if gate == VERDICTS_GATE:
        # A4.5, DN-9: a judgement guideline's missing or stale verdict fails
        # the gate at any severity, so a warn one can be stopped too. One
        # whose phases owe no verdict is never asked about at all.
        if not set(guideline.phases) & verdicts_reader.OWED_PHASES:
            return Refusal(
                "This rule is never inspected when work lands, so there is nothing to pass.",
                f"guideline {guideline_id!r} is never owed a verdict: its phases "
                f"({', '.join(guideline.phases)}) name neither review, landing "
                f"nor always, so {VERDICTS_GATE} never asks about it and a grant "
                f"for it could never be spent",
            )
        overturn = user_overturn(ctx, guideline_id)
        if overturn is not None and guideline.owner != "user":
            return Refusal(
                "You sent this finding back, so the work is done again first.",
                f"the user overturned the verdict on {guideline_id!r}, and an "
                f"overturn reopens the work, so no override of it is granted until the "
                f"change differs from what was overturned and the rule passes again: "
                f"{overturn.fix(guideline_id)}",
            )
        return None
    if guideline.severity != "blocker":
        # A registry class's outcome never exceeds its rule's severity, so a
        # warn guideline's findings never block, whatever its kind.
        return Refusal(
            "This rule only warns, so there is nothing to pass.",
            f"guideline {guideline_id!r} is a warn guideline whose findings never "
            f"block, so there is nothing for a grant to pass",
        )
    return None


#: Why the known list does not take what an older rule finds.
_OLDER_THAN_THE_CHANGE = Refusal(
    "The list of known findings can only shrink, and this rule is older than the change.",
    "the baseline only shrinks, and the rule is not new or redefined in this change (DN-6)",
)


@dataclass
class KnownList:
    """The list of known findings, for a decision about what a rule finds now
    (ADR-044 I1): its entries as the change leaves them, and why it may not
    take more. What the main branch holds is read once, when first asked,
    however many rules are asked about."""

    ctx: RuleContext
    ruleset: guidelines_reader.Ruleset

    @functools.cached_property
    def entries(self) -> tuple[guidelines_reader.BaselineEntry, ...]:
        """What it holds; nothing where there is no list to read."""
        entries, _broken = load_baseline(self.ctx, self.ruleset)
        return entries or ()

    @functools.cached_property
    def _before(self) -> Mapping[str, guidelines_reader.Guideline] | Verdict | None:
        """The main branch's rules, ``None`` where it keeps no list and so
        admits every entry (DN-6), or what kept either from being read."""
        changed = _changed_set(self.ctx)
        if not changed.answerable:
            return _unestablished_changed_set(changed)
        tree = change_tree(self.ctx)
        base = _base_point(tree, changed.base)
        if isinstance(base, Verdict):
            return base
        bases = _base_trees(self.ctx, tree, base[0])
        if isinstance(bases, Verdict):
            return bases
        copy = _base_baseline(self.ctx, bases)
        if isinstance(copy, Verdict):
            return copy
        return None if copy.path is None else _base_rules(self.ctx, bases.policy, copy.ruleset)

    def refusal(
        self, rule: guidelines_reader.Guideline, places: Iterable[Place]
    ) -> Refusal | None:
        """Why recording what ``rule`` finds today would not clear ``places``,
        or ``None``. Asked of what decides it: which rules a baseline holds,
        the admission ``guidelines.baseline_only_shrinks`` reads (DN-6), and
        the record ``guidelines baseline`` would write, itself. What cannot be
        read refuses it."""
        if not guidelines_reader.baselined(rule):
            return Refusal("The list of known findings cannot hold what this rule finds.",
                           f"no baseline holds a finding of {rule.id}")
        if not self.ctx.manifest.get("guidelines.baseline"):
            return Refusal("This project keeps no list of known findings.",
                           "guidelines.baseline is not set")
        before = self._before
        if isinstance(before, Verdict):
            return Refusal(
                "The change cannot be compared with the main branch, so nothing can be added "
                "to the list of known findings.", before.message)
        if before is not None and _admitted(before.get(rule.id), rule) is None:
            return _OLDER_THAN_THE_CHANGE
        try:
            plan = plan_baseline(self.ctx, mode="record", rules=(rule.id,))
        except BaselineRefused as exc:
            return Refusal("What this rule finds today cannot all be read, so it cannot be "
                           "written down.", exc.reason, exc.fix)
        held = {(e.path, e.fingerprint) for e in (plan.entries if plan is not None else ())
                if e.rule == rule.id}
        if any((place.path, place.fingerprint) not in held for place in places):
            return Refusal(
                "It stands in a new file that the list of known findings cannot hold yet.",
                "a record reads the files git tracks, and the finding is in none of them",
                "stage the file first: git add <path>")
        return None


def _fitness_reads(ctx: RuleContext, tree: Path) -> findings_reader.Fitness:
    """A fitness rule's answer: its test's latest recorded run over ``tree``.

    The runs are the pipeline's ``test_runs`` (none outside a pipeline), and
    the tree's signature is taken once, and only when a fitness rule is asked
    (ADR-032 D3, DEC_ADR_032_I5).
    """
    runs = ctx.evidence("test_runs") or []
    runs = runs if isinstance(runs, list) else []
    signed: list[tuple[str, str] | None] = []

    def answer(selector: str) -> findings_reader.FitnessAnswer:
        if not signed:
            signed.append(git.tree_signature(tree))
        return findings_reader.fitness_answer(runs, selector, signed[0])

    return answer


def _sdk_base_reads(ctx: RuleContext, tree: Path, base: str) -> findings_reader.SdkBase:
    """The base branch's host SDK version, read once and only when asked: when
    ``plugins.sdk-semver``'s compat run is red (ADR-033 D22, DEC_ADR_033_I5).
    The base's ruleset is read where ``guidelines.user_rules_ruled`` reads
    it; one that cannot be read says why."""
    read: list[findings_reader.BaseVersion] = []

    def answer() -> findings_reader.BaseVersion:
        if not read:
            block = _base_plugin_map(ctx, tree, base)
            if isinstance(block, Verdict):
                read.append(findings_reader.BaseVersion(None, block.message))
            else:
                read.append(findings_reader.BaseVersion(
                    None if block is None else block.host.sdk_version
                ))
        return read[0]

    return answer


def _finding_reads(ctx: RuleContext, tree: Path, adapters: list[Adapter]) -> dict[str, Any]:
    """The reads ``core/findings`` is handed, from the tree in hand: one
    answer for the gate, ``--record`` and ``--prune``, so a record holds
    exactly what the gate then finds. ``tree_files`` is the tree's file list an
    ``exists`` rule reads, the one the ruleset's load is handed
    (DEC_ADR_033_I3)."""
    return {
        "read": lambda rel: _read_bytes(tree / rel),
        "mask": lambda rel, text, keep: _lexical_mask(adapters, Path(rel), text, keep),
        "references": lambda rel: _references(adapters, tree / rel, Path(rel), tree),
        "tree_files": lambda: _tree_files(ctx, tree),
        "markers": lambda rel, text: _markers(adapters, Path(rel), text),
    }


def _marker_set_aside(ctx: RuleContext, adapters: list[Adapter]) -> findings_reader.SetAside:
    """Why a markers rule sets a file aside, or ``None`` (ADR-041 D7, ruling
    11): under ``coverage_exclude`` or ``non_source``, named by the glob as the
    project wrote it, or written by an ecosystem's generator, by the first
    adapter whose header convention says so (``is_generated``)."""
    excluded = [
        (key, _declared_in_project(ctx, ctx.manifest.get(f"methodology.gates.{key}") or []))
        for key in ("coverage_exclude", "non_source")
    ]

    def why(rel: str, text: str) -> str | None:
        for key, patterns in excluded:
            matched = _first_matching_glob(rel, patterns)
            if matched is not None:
                return f"{key} {matched!r}"
        if any(adapter.is_generated(Path(rel), text) for adapter in adapters):
            return "generated: its header says it is not written by hand"
        return None

    return why


def _changed_in_tree(
    ctx: RuleContext, changed: _ChangedSet, tree: Path
) -> tuple[list[str], list[str]]:
    """The changed paths, project-relative: those that are files in the tree,
    and those that are not.

    A deleted file has nothing to match and imports nothing, so only a
    cochange reads the second list: removing a file is a change. The
    spelling is the one every declared glob is compared in, and a declared
    absolute path is spelled against the project's checkouts.
    """
    files: set[str] = set()
    gone: set[str] = set()
    in_tree = _tree_speller(ctx, tree)
    for path in changed.paths:
        rel = in_tree(path)
        if rel is None:
            continue
        (files if (tree / rel).is_file() else gone).add(rel)
    return sorted(files), sorted(gone)


def _tree_speller(ctx: RuleContext, tree: Path) -> Callable[[Path | str], str | None]:
    """How a path is spelled in ``tree``, for as many paths as there are: the
    checkouts it is spelled against are asked of git once, here."""
    bases = [tree, ctx.manifest.root, git.toplevel(ctx.cwd), git.main_checkout(ctx.cwd)]

    def spelled(path: Path | str) -> str | None:
        rel = project_relative(Path(path).as_posix(), bases)
        return None if rel in (None, ".") else rel

    return spelled


def _tree_relative(ctx: RuleContext, tree: Path, path: Path | str) -> str | None:
    """One path's spelling (:func:`_tree_speller`)."""
    return _tree_speller(ctx, tree)(path)


def _change_history(
    ctx: RuleContext, tree: Path, base: str, adapters: list[Adapter]
) -> findings_reader.History:
    """What git knows about the change, read from the tree in hand.

    Measured from where the branch left its base, as ``_changed_set``'s
    commit leg is. With no base recorded every answer is ``None``, so a
    cochange rule that needs one is unanswerable rather than passed. The
    merge base is asked once, and the added lines once, and only when a rule
    needs them.
    """
    asked: dict[str, Any] = {}

    def merge_base() -> str | None:
        if "base" not in asked:
            asked["base"] = git.merge_base(tree, base) if base else None
        return asked["base"]

    def existed(rel: str) -> bool | None:
        point = merge_base()
        return None if point is None else git.exists_at(tree, point, rel)

    def before(rel: str) -> bytes | None:
        point = merge_base()
        return None if point is None else git.blob_at(tree, point, rel)

    def lines() -> dict[str, Any] | None:
        answer = git.changed_lines(tree, base) if base else None
        if answer is None:
            return None
        spelled: dict[str, Any] = {}
        in_tree = _tree_speller(ctx, tree)
        for path, added in answer.items():
            rel = in_tree(path)
            if rel is not None:
                spelled[rel] = added
        return spelled

    return findings_reader.History(
        existed=existed,
        before=before,
        lines=lines,
        executable=lambda rel, text: _executable_text(adapters, Path(rel), text),
    )


def _read_bytes(path: Path) -> bytes | None:
    try:
        return path.read_bytes()
    except OSError:
        return None


def _mechanical_detail(
    evaluation: findings_reader.Evaluation,
    warned: list[findings_reader.Finding],
    excepted: list[findings_reader.Finding],
    baselined: Iterable[findings_reader.Finding] = (),
    stale: Iterable[findings_reader.Stale] = (),
    *,
    overridden: Iterable[findings_reader.Finding] = (),
    grants: Mapping[str, str] | None = None,
) -> str:
    parts: list[str] = []
    overridden = list(overridden)
    grants = dict(grants or {})
    for guideline, reason in grants.items():
        mine = [f for f in overridden if f.rule == guideline]
        if mine:
            parts.append(
                f"{len(mine)} passed by override: "
                + "; ".join(f.describe() for f in mine)
                + f", granted with `{routes.ONCE} {guideline}` (reason: {reason}); "
                "the pipeline advance this lets through spends the grant"
            )
        else:
            parts.append(
                f"override held for {guideline} (reason: {reason}), unused here: "
                f"{guideline} has no new blocker finding in this change, so "
                f"nothing spends it; withdraw it with "
                f"{routes.withdraw_line(guideline)}"
            )
    baselined = list(baselined)
    if baselined:
        parts.append(
            f"{len(baselined)} baselined: " + "; ".join(f.describe() for f in baselined)
        )
    stale = list(stale)
    if stale:
        noun = "entry" if len(stale) == 1 else "entries"
        parts.append(
            f"{len(stale)} stale baseline {noun}, which no finding holds any more: "
            + "; ".join(s.describe() for s in stale)
            + "; prune them in this change: invariant guidelines baseline --prune"
        )
    if warned:
        parts.append(
            f"{len(warned)} warn finding(s): " + "; ".join(f.describe() for f in warned)
        )
    if excepted:
        parts.append(
            f"{len(excepted)} excepted: "
            + "; ".join(f"{f.describe()} ({f.note})" for f in excepted)
        )
    if evaluation.not_text:
        parts.append(
            "not UTF-8 text, so no pattern applies: " + ", ".join(evaluation.not_text)
        )
    if evaluation.set_aside:
        parts.append(
            "set aside from the marker rules (ruling 11): "
            + ", ".join(f"{rel} ({why})" for rel, why in evaluation.set_aside)
        )
    return ". ".join(parts)


def _mechanical_fixes(blocking: list[findings_reader.Finding]) -> tuple[str, ...]:
    """How the cause of ``blocking`` is fixed. A way past a finding is no fix
    line: ``core/routes`` offers those (ADR-044 D6)."""
    fixes = []
    if any(f.status == "new" and not f.fix for f in blocking):
        fixes.append("change the code so the guideline holds")
    if any(f.status == "unanswerable" and not f.fix for f in blocking):
        fixes.append(
            "make the file answerable: declare the ecosystem whose adapter reads it, "
            "or fix what stops it being read; an unanswered file never passes"
        )
    for finding in blocking:
        if finding.fix and finding.fix not in fixes:
            fixes.append(finding.fix)
    return tuple(fixes)


# -- the edit-time advisory (ADR-012 ruling 9, D7, DN-8) -----------------------

#: The kinds advised at an edit: a finding about one file's lines. A cochange
#: describes the whole change, so it is judged only at the landing.
ADVISED_KINDS = ("pattern", "boundary")


def _advised_at_edit(rule: guidelines_reader.Guideline) -> bool:
    """Is ``rule`` advised at an edit: a kind of :data:`ADVISED_KINDS` whose
    engine says one edit alone can be judged by it (``Engine.advised_at_edit``,
    DEC_ADR_041_I6); a ``markers`` pattern cannot, since, like a cochange, it
    describes the change against its base (ADR-041 D7)."""
    return (
        rule.check.kind in ADVISED_KINDS
        and guidelines_reader.engine_of(rule.check.kind, rule.check.engine).advised_at_edit
    )

#: How much of a matched line an advised finding quotes.
ADVISED_LINE_CHARS = 160


def edit_advisory(
    manifest: Manifest, target: Path, context: Callable[[], RuleContext]
) -> guidelines_reader.EditAdvisory | None:
    """What the edit that just landed on ``target`` adds at the landing gate.

    ADR-012 ruling 9, D7 and DN-8. A projection of ``guidelines.mechanical_clean``
    over one file: its ``pattern`` and ``boundary`` guidelines, with the
    baseline ratchet applied, so only a finding the landing would count as new
    is named. Never a deny, a rule event or a verdict, so no level applies.
    ``cochange`` is never evaluated here: it describes the whole change, and
    its second file may come later.

    ``None`` is silence: no ruleset (decided from the manifest alone, so no
    file is read, no git is asked and ``context`` is never called), an edit
    outside the tree the gate reads, a file no advised guideline covers, or
    no new finding. An unanswerable file, and a ruleset or baseline that does
    not load, is one short ``problem`` line. Any exception inside is caught
    and becomes that line too, so a hook that asks this can never fail on it.
    """
    if not manifest.get("guidelines.ruleset"):
        return None
    try:
        return _edit_advisory(context(), target)
    except Exception as exc:  # noqa: BLE001 - an advisory may never fail its hook
        return guidelines_reader.EditAdvisory(
            path=target.name,
            problem=(
                f"the guidelines advisory could not be computed for this edit "
                f"({type(exc).__name__}); guidelines.mechanical_clean still "
                f"evaluates it at landing"
            ),
        )


def _edit_advisory(ctx: RuleContext, target: Path) -> guidelines_reader.EditAdvisory | None:
    tree = change_tree(ctx)
    rel = _inside_tree(tree, target if target.is_absolute() else ctx.cwd / target)
    if rel is None:
        return None
    ruleset, failure = load_ruleset(ctx)
    if failure is not None:
        return guidelines_reader.EditAdvisory(path=rel, problem=_unloaded_at_edit(rel, failure))
    advised = [
        rule for rule in ruleset.rules
        if _advised_at_edit(rule) and guidelines_reader.covers(rule, rel)
    ]
    if not advised or not (tree / rel).is_file():
        return None
    baseline, broken = load_baseline(ctx, ruleset)
    if broken is not None:
        return guidelines_reader.EditAdvisory(
            path=rel,
            problem=f"the guidelines baseline does not load, so {rel} was not checked: "
            f"{broken.message}",
        )
    raw = _read_bytes(tree / rel)
    reads = _finding_reads(ctx, tree, _ecosystem_adapters(ctx))
    reads["read"] = lambda _rel: raw
    evaluation = findings_reader.evaluate(advised, [rel], **reads)
    ratcheted = findings_reader.ratchet(
        evaluation.findings, _active_entries(ruleset, baseline or ()), touched={rel}
    )
    lines = (raw or b"").decode("utf-8", errors="replace").split("\n")
    new = tuple(
        _advised(f, lines) for f in ratcheted.findings if f.status == "new"
    )
    unanswerable = [f for f in ratcheted.findings if f.status == "unanswerable"]
    problem = None
    if unanswerable:
        ids = ", ".join(dict.fromkeys(f.rule for f in unanswerable))
        notes = "; ".join(dict.fromkeys(f.note for f in unanswerable))
        problem = f"{rel} could not be checked against {ids}: {notes}"
    if not new and problem is None:
        return None
    return guidelines_reader.EditAdvisory(path=rel, findings=new, problem=problem)


def _inside_tree(tree: Path, target: Path) -> str | None:
    """``target`` relative to ``tree`` in POSIX spelling, or ``None`` outside it.

    Resolved on both sides, so a symlinked prefix does not move a file out of
    the tree. The spelling is taken as git and the gate's changed set give
    it, without trimming, so a name with whitespace at an end is read as the
    file it is.
    """
    try:
        relative = target.resolve().relative_to(tree.resolve())
    except (OSError, ValueError):
        return None
    rel = relative.as_posix()
    return None if rel in ("", ".") else rel


def _advised(
    finding: findings_reader.Finding, lines: list[str]
) -> guidelines_reader.AdvisedFinding:
    line = finding.line or 0
    text = findings_reader.collapse(lines[line - 1]) if 0 < line <= len(lines) else ""
    if len(text) > ADVISED_LINE_CHARS:
        text = text[: ADVISED_LINE_CHARS - 3] + "..."
    where = f"path {finding.path}, fingerprint {finding.fingerprint}"
    if finding.target is not None:
        fix = (
            f"remove the reference to {finding.target}, or give it a reasoned "
            f"exception in the ruleset ({where})"
        )
    else:
        fix = (
            f"change line {line} so {finding.rule} holds, or give it a reasoned "
            f"exception in the ruleset ({where})"
        )
    return guidelines_reader.AdvisedFinding(
        rule=finding.rule, severity=finding.severity, path=finding.path,
        line=finding.line, text=text, target=finding.target, fix=fix,
    )


def _unloaded_at_edit(rel: str, failure: Verdict) -> str:
    """The one line an edit carries when the ruleset does not load.

    Both halves of what an edit carries say it in these words, so the
    renderer says it once.
    """
    return (
        f"the guidelines ruleset does not load, so {rel} was not checked: "
        f"{failure.message}; see invariant check guidelines.ruleset_valid"
    )


# -- the edit layer (ADR-012 ruling 8, D7, the A5 rulings D4 to D9) -------------------


def edit_guidelines(
    manifest: Manifest, target: Path, context: Callable[[], RuleContext]
) -> guidelines_reader.EditGuidelines | None:
    """The judgement rules whose statements the edit on ``target`` carries.

    The A5 rulings D4 and D5: only judgement rules, and every matching edit
    carries them, since nothing here remembers an earlier one. A rule is
    carried when ``core/guidelines.select`` picks it for the current state's
    roles over the one edited file: its phases meet the state's (D1, D2), its
    ``applies_to`` covers the file and no path exception sets the file aside.
    With no pipeline only the always rules are carried, as the turn index
    lists them alone.

    ``None`` is silence: no ruleset or ``guidelines.injection.on_edit`` false
    (both decided from the manifest alone, so no file is read, no git is
    asked and ``context`` is never called), an edit outside the tree the
    gates read, a path that is no file, a landing or abandon state, and no
    judgement rule for the file. A ruleset that does not load is one
    ``problem`` line, worded as :func:`edit_advisory` words it. Any exception
    inside is one line too, so a hook that asks this can never fail on it.
    """
    if not manifest.get("guidelines.ruleset"):
        return None
    if manifest.get("guidelines.injection.on_edit") is False:
        return None
    try:
        return _edit_guidelines(context(), target)
    except Exception as exc:  # noqa: BLE001 - a projection may never fail its hook
        return guidelines_reader.EditGuidelines(
            path=target.name,
            problem=(
                f"the guideline statements could not be computed for this edit "
                f"({type(exc).__name__}); the ruleset is printed by: invariant guidelines show"
            ),
        )


def _edit_guidelines(
    ctx: RuleContext, target: Path
) -> guidelines_reader.EditGuidelines | None:
    tree = change_tree(ctx)
    rel = _inside_tree(tree, target if target.is_absolute() else ctx.cwd / target)
    if rel is None or not (tree / rel).is_file():
        return None
    pipeline = ctx.pipeline
    roles = _state_roles(pipeline, ctx.manifest) if pipeline else ()
    phases = guidelines_reader.phases_for(roles) if pipeline else ("always",)
    if not phases:
        return None
    ruleset, failure = load_ruleset(ctx)
    if failure is not None:
        return guidelines_reader.EditGuidelines(path=rel, problem=_unloaded_at_edit(rel, failure))
    carried = tuple(
        rule for rule in guidelines_reader.select(ruleset, roles, (rel,))
        if rule.check.kind == "judgement" and set(phases).intersection(rule.phases)
    )
    if not carried:
        return None
    return guidelines_reader.EditGuidelines(
        path=rel,
        phases=phases,
        rules=carried,
        show=f"invariant guidelines show --phase {_show_phase(roles)} --files {shlex.quote(rel)}",
    )


# -- the baseline (ADR-012 D6) ------------------------------------------------
#
# The ratchet's record of pre-existing pattern and boundary findings, named by
# `guidelines.baseline` (D13). Read in full or not at all by every gate that
# reads it (`load_baseline`), and written only by `guidelines baseline`, the
# generated-file write class (ruling 13): `plan_baseline` decides, checks and
# scans everything before `domains/guidelines` writes, the shape of
# `plan_render`. The engine never writes it at the landing; gates only ask.


class BaselineRefused(RenderRefused):
    """A ``guidelines baseline`` that would write somewhere it may not, write
    text it may not, or write a record it could not compute in full.

    Raised while the write is planned, before anything is written. A
    :class:`RenderRefused`, because the baseline is a file of the same write
    class as the checklist, and it refuses what render refuses.
    """


def load_baseline(
    ctx: RuleContext, ruleset: guidelines_reader.Ruleset
) -> tuple[tuple[guidelines_reader.BaselineEntry, ...] | None, Verdict | None]:
    """The recorded baseline, the failure that stands in for it, or neither.

    ``(None, None)`` with ``guidelines.baseline`` null: no baseline, and every
    pattern or boundary finding is new (DN-1). Anything short of a baseline
    that reads in full against ``ruleset`` is ``(None, verdict)``, and the
    caller FAILS on it: a path naming nothing inside the project, a path
    isolation exempts (a generated file never is, ruling 13), a configured
    file that does not exist, and a file with any line that does not parse or
    names a rule it may not. Never a smaller record. It is read from the tree
    in hand, as the ruleset is.
    """
    configured = ctx.manifest.get("guidelines.baseline")
    if not configured:
        return None, None
    rel = policy_relpath(ctx, configured)
    if rel is None:
        return None, Verdict.fail(
            f"guidelines.baseline {configured!r} names nothing inside the project",
            detail="The baseline is reviewed with the change like the ruleset is; a "
            "path outside every checkout of this repository is not this project's.",
            fixes=(
                (
                    "set guidelines.baseline to a project-relative path, such as "
                    + guidelines_example(ctx, "baseline.txt")
                ),
            ),
        )
    tree = guidelines_tree(ctx)
    path = tree / rel
    if _policy_exempt(ctx, tree, path):
        return None, Verdict.fail(
            f"the guidelines baseline {rel} is exempt from session isolation, and a "
            f"generated file never is (ADR-012 ruling 13)",
            detail="An exempt baseline could gain entries on the base branch with no "
            "review, which is a relaxation of every pattern and boundary rule.",
            fixes=(
                (
                    "move it outside session.exempt_paths and the declared stores, and "
                    "point guidelines.baseline at it"
                ),
            ),
        )
    if not path.is_file():
        return None, Verdict.fail(
            f"the configured guidelines baseline {rel} does not exist",
            detail="An absent file is not an empty baseline: it cannot be told apart "
            "from one that was never recorded, so the gates that read it fail (DN-1).",
            fixes=("invariant guidelines baseline --record", "or clear guidelines.baseline"),
        )
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        return None, Verdict.fail(
            f"the guidelines baseline {rel} could not be read",
            detail=f"{rel}: {exc}.",
            fixes=(f"check {rel} is readable UTF-8 text",),
        )
    try:
        entries = guidelines_reader.parse_baseline(text)
        problems = guidelines_reader.baseline_rule_problems(entries, ruleset)
    except guidelines_reader.BaselineError as exc:
        problems = list(exc.problems)
    if problems:
        return None, Verdict.fail(
            f"the guidelines baseline {rel} does not parse ({len(problems)} problem(s))",
            detail="; ".join(problems) + ". The gate will not answer from a record it "
            "read only part of: a dropped entry would stop being honoured, and with "
            "nothing in any verdict to say so.",
            fixes=(f"fix {rel}, or prune it: invariant guidelines baseline --prune",
                   "or record it again: invariant guidelines baseline --record"),
        )
    return entries, None


def baseline_summary(ctx: RuleContext) -> tuple[bool, str]:
    """``doctor``'s ``guidelines baseline`` row: ``(ok, message)``.

    ``ok`` false is a WARNING, never a failed diagnosis: an unreadable or
    malformed baseline is the gates' failure at the landing, and a ruleset
    that does not load is the ``guidelines ruleset`` row's.
    """
    ruleset, failure = load_ruleset(ctx)
    if failure is not None:
        return False, f"cannot be checked: {failure.message}"
    if ruleset is None:
        return True, "no guidelines ruleset configured"
    configured = ctx.manifest.get("guidelines.baseline")
    if not configured:
        return True, "no baseline configured: every pattern or boundary finding is new"
    entries, broken = load_baseline(ctx, ruleset)
    if broken is not None:
        detail = f": {broken.detail}" if broken.detail else ""
        return False, broken.message + detail + "".join(
            f"; try: {fix}" for fix in broken.fixes
        )
    noun = "entry" if len(entries) == 1 else "entries"
    total = sum(entry.count for entry in entries)
    return True, (
        f"{len(entries)} {noun} holding {total} finding(s) in "
        f"{len({e.path for e in entries})} file(s) under "
        f"{len({e.rule for e in entries})} guideline(s), "
        f"{policy_relpath(ctx, configured)}"
    )


@dataclass(frozen=True)
class BaselineChange:
    """An entry ``guidelines baseline`` lowered, dropped or moved, and why."""

    rule: str
    path: str
    fingerprint: str
    before: int
    #: 0 when the entry is dropped.
    after: int
    reason: str
    #: The path the entry moved to, when the change renamed its file (DN-7).
    moved_to: str | None = None

    def describe(self) -> str:
        if self.moved_to is not None:
            return (
                f"moved {self.rule} {self.path} {self.fingerprint} to {self.moved_to}: "
                f"{self.reason}"
            )
        what = "dropped" if self.after == 0 else f"lowered {self.before} -> {self.after}"
        return f"{what} {self.rule} {self.path} {self.fingerprint}: {self.reason}"


@dataclass(frozen=True)
class BaselinePlan:
    """Everything one ``guidelines baseline`` would write, decided first."""

    #: ``record`` or ``prune``.
    mode: str
    #: ``new`` (no file yet), ``current`` (the text is unchanged) or ``changed``.
    status: str
    path: Path
    relpath: str
    #: The ruleset digest the findings were evaluated under.
    ruleset: str
    text: str
    entries: tuple[guidelines_reader.BaselineEntry, ...] = ()
    changes: tuple[BaselineChange, ...] = ()


BASELINE_MODES = ("record", "prune")


def plan_baseline(
    ctx: RuleContext, *, mode: str, rules: tuple[str, ...] = ()
) -> BaselinePlan | None:
    """What ``guidelines baseline`` would write, with nothing written.

    ``None`` with no ruleset configured. ``record`` scans every tracked file
    under each pattern and boundary rule's ``applies_to`` with the evaluator
    ``guidelines.mechanical_clean`` uses, and records what it finds; with
    ``rules`` it replaces only those rules' entries. ``prune`` recomputes the
    files the change touched: it lowers a count to what the file still holds,
    and drops an entry whose count reaches zero, whose file is deleted, whose
    rule is gone, or whose rule no longer applies to its file. It never adds
    an entry, and never raises a count.

    Every refusal is a :class:`BaselineRefused` raised before anything could
    be written: no ``guidelines.baseline`` (DN-1); a target outside the
    project, exempt from isolation, or another guidelines file; a rule that
    cannot be baselined; a record or a prune resting on a file nothing could
    answer for; an existing file a ``--rule`` record or a prune cannot read in
    full; and a privacy finding in the text.
    """
    if mode not in BASELINE_MODES:
        raise ValueError(f"mode must be one of {BASELINE_MODES}, got {mode!r}")
    if rules and mode != "record":
        raise BaselineRefused(
            "--rule names the rules a --record replaces; --prune takes none",
            f"drop --rule, or record: {routes.record_line('<id>')}",
        )
    ruleset = ruleset_or_refuse(ctx)
    if ruleset is None:
        return None
    tree = guidelines_tree(ctx)
    change = change_tree(ctx)
    rel = _baseline_target(ctx, ruleset, tree)
    path = tree / rel
    try:
        existing = path.read_text(encoding="utf-8") if path.is_file() else None
    except (OSError, UnicodeDecodeError) as exc:
        raise BaselineRefused(
            f"the guidelines baseline {rel} could not be read ({exc})",
            f"check {rel} is readable UTF-8 text",
        ) from exc
    # The entries name the change tree's files; the file is the policy tree's.
    if mode == "record":
        entries, changes = _record_baseline(ctx, change, ruleset, rules, existing, rel)
    else:
        entries, changes = _prune_baseline(ctx, change, ruleset, existing, rel)
    try:
        text = guidelines_reader.render_baseline(entries)
    except guidelines_reader.BaselineError as exc:
        raise BaselineRefused(
            f"{'; '.join(exc.problems)}; nothing was written",
            "rename the file so its path has no line break and no space at either end",
        ) from exc
    found = PrivacyScanner.from_manifest(ctx.manifest).scan_text(text, path=Path(rel))
    if found:
        named = ", ".join(f"{rel}:{f.line} {f.pattern} {f.redacted}" for f in found)
        raise BaselineRefused(
            f"the baseline text fails the privacy scan ({named}); nothing was written",
            "rename the file the finding names, or record without its rule",
        )
    status = "new" if existing is None else ("current" if existing == text else "changed")
    return BaselinePlan(
        mode=mode, status=status, path=path, relpath=rel, ruleset=ruleset.digest,
        text=text, entries=tuple(entries), changes=tuple(changes),
    )


def breaks_in_file(
    ctx: RuleContext, ruleset: guidelines_reader.Ruleset, rule_id: str, rel: str
) -> tuple[findings_reader.Finding, ...] | None:
    """Where the file ``rel`` breaks the rule ``rule_id`` now, in the order of its
    lines, for a pass on one of them (DEC_ADR_045_I19B), or ``None`` where nobody can
    tell.

    Asked of the evaluator a baseline is recorded with, so each has the
    fingerprint such a pass names. None that has a pass already is here, one the
    baseline knows is, and so is what a rule that is switched off would find.
    Nobody can tell of a rule no such evaluator answers (a judgement, a fitness
    test, a marker), of a file that cannot be read, is no text or is of a kind no
    adapter reads, and of a finding that names no line.
    """
    rule = ruleset.any_rule(rule_id)
    if rule is None or not guidelines_reader.baselined(rule):
        return None
    evaluation = findings_reader.evaluate(
        [rule], [rel], **_finding_reads(ctx, change_tree(ctx), _ecosystem_adapters(ctx)))
    here = [found for found in evaluation.findings if found.path == rel and found.counts]
    if rel in evaluation.not_text or any(
            found.line is None or found.fingerprint is None for found in here):
        return None
    return tuple(sorted(here, key=lambda found: found.line))


def _baseline_target(
    ctx: RuleContext, ruleset: guidelines_reader.Ruleset, tree: Path
) -> str:
    """Where the baseline is written, checked; a refusal otherwise.

    Never another file of the guidelines family: the ruleset, the checklist,
    an instruction file or a registry the ruleset names. Never exempt from
    isolation (ruling 13).
    """
    configured = ctx.manifest.get("guidelines.baseline")
    if not configured:
        raise BaselineRefused(
            "guidelines.baseline is not set, so there is no baseline to record or "
            "prune; with it null every pattern or boundary finding is new (DN-1)",
            "set guidelines.baseline to a project-relative path, such as "
            f"{guidelines_example(ctx, 'baseline.txt')}, then: invariant guidelines "
            "baseline --record",
        )
    rel = policy_relpath(ctx, configured)
    if rel is None:
        raise BaselineRefused(
            f"guidelines.baseline {configured!r} names nothing inside the project",
            "set guidelines.baseline to a project-relative path",
        )
    source = policy_relpath(ctx, ctx.manifest.get("guidelines.ruleset"))
    others = {source: "the guidelines ruleset"}
    checklist = _checklist_relpath(ctx, source)
    if checklist is not None:
        others.setdefault(checklist, "the guidelines checklist")
    named = ctx.manifest.get("guidelines.instruction_files")
    # The instruction files are the repository's: one can be the baseline
    # only when the baseline is kept there too.
    for entry in () if guidelines_in_store(ctx.manifest) else (
        ctx.host_instruction_files if named is None else named
    ):
        spelled = guidelines_relpath(ctx, entry)
        if spelled is not None:
            others.setdefault(spelled, "a guidelines instruction file")
    for registry in ruleset.registries:
        others.setdefault(registry.path, "a registry the ruleset names")
    if rel in others:
        raise BaselineRefused(
            f"guidelines.baseline {rel} is {others[rel]}; recording would overwrite it",
            "point guidelines.baseline at a file of its own",
        )
    if _policy_exempt(ctx, tree, tree / rel):
        raise BaselineRefused(
            f"the baseline {rel} is exempt from session isolation, and a generated "
            f"file never is (ADR-012 ruling 13)",
            "set guidelines.baseline to a path outside session.exempt_paths and the "
            "declared stores",
        )
    return rel


def _checklist_relpath(ctx: RuleContext, source: str | None) -> str | None:
    """The checklist's path as render would write it, or ``None`` when render
    could not say (a ``docs.format`` with no renderer, or no ruleset path)."""
    configured = ctx.manifest.get("guidelines.checklist")
    if configured is not None:
        return policy_relpath(ctx, configured)
    suffix = guidelines_reader.CHECKLIST_SUFFIXES.get(ctx.manifest.get("docs.format"))
    if suffix is None or source is None:
        return None
    return _default_checklist(ctx, source, suffix, guidelines_tree(ctx))


def _baselined_rules(
    ruleset: guidelines_reader.Ruleset, names: tuple[str, ...]
) -> list[guidelines_reader.Guideline]:
    """The rules a record scans: every rule ``baselined`` holds, or those
    named, each refused with its engine's reason where none can (a
    ``fitness`` boundary, ADR-032 D3; a ``markers`` pattern, ADR-041 D7)."""
    if not names:
        return [r for r in ruleset.rules if guidelines_reader.baselined(r)]
    chosen: list[guidelines_reader.Guideline] = []
    for name in dict.fromkeys(names):
        rule = ruleset.by_id(name)
        if rule is None:
            raise BaselineRefused(
                f"the ruleset has no guideline {name!r}",
                "name a pattern or boundary rule of the ruleset in --rule",
            )
        if rule.check.kind not in guidelines_reader.BASELINE_KINDS:
            reason = (
                "a cochange finding has no fingerprint, so no baseline can hold it (DN-4)"
                if rule.check.kind == "cochange"
                else f"a {rule.check.kind} rule has no finding of its own to record"
            )
            raise BaselineRefused(
                f"{name} is a {rule.check.kind} rule, and only "
                f"{', '.join(guidelines_reader.BASELINE_KINDS)} rules are baselined: "
                f"{reason}",
                "name a pattern, boundary, exists or listed rule in --rule",
            )
        reason = guidelines_reader.unbaselined(rule)
        if reason is not None:
            raise BaselineRefused(
                f"{name} is a {reason}",
                "name a regex pattern or imports boundary rule in --rule",
            )
        chosen.append(rule)
    return chosen


def _parsed_or_refuse(
    text: str, rel: str
) -> tuple[guidelines_reader.BaselineEntry, ...]:
    try:
        return guidelines_reader.parse_baseline(text)
    except guidelines_reader.BaselineError as exc:
        raise BaselineRefused(
            f"the guidelines baseline {rel} does not parse ({len(exc.problems)} "
            f"problem(s)): {'; '.join(exc.problems)}; nothing was written",
            f"fix {rel} by hand, or record every rule again: "
            "invariant guidelines baseline --record",
        ) from exc


def _active_entries(
    ruleset: guidelines_reader.Ruleset, entries: Iterable[guidelines_reader.BaselineEntry]
) -> list[guidelines_reader.BaselineEntry]:
    """The baseline entries of rules a gate evaluates: a paused rule's
    (``severity: off``, ADR-032 ruling 13) are kept, never stale, until it is
    raised again."""
    return [
        entry for entry in entries
        if ruleset.by_id(entry.rule) is not None or ruleset.any_rule(entry.rule) is None
    ]


def _gone(
    entry: guidelines_reader.BaselineEntry, rule: guidelines_reader.Guideline | None
) -> BaselineChange | None:
    """The drop of an entry whose rule can no longer hold it, else ``None``."""
    if rule is None:
        reason = "its rule is gone from the ruleset"
    elif rule.check.kind not in guidelines_reader.BASELINE_KINDS:
        reason = f"its rule is now a {rule.check.kind} rule, which is never baselined"
    else:
        return None
    return BaselineChange(entry.rule, entry.path, entry.fingerprint, entry.count, 0, reason)


def _refuse_unanswerable(found: Iterable[findings_reader.Finding], what: str) -> None:
    unanswerable = [f for f in found if f.status == "unanswerable"]
    if unanswerable:
        raise BaselineRefused(
            f"{len(unanswerable)} unanswerable finding(s), so {what}: "
            + "; ".join(f.describe() for f in unanswerable),
            "make each file answerable (declare the ecosystem whose adapter reads it, "
            "or fix what stops it being read), then run it again",
        )


def _record_baseline(
    ctx: RuleContext,
    tree: Path,
    ruleset: guidelines_reader.Ruleset,
    names: tuple[str, ...],
    existing: str | None,
    rel: str,
) -> tuple[list[guidelines_reader.BaselineEntry], list[BaselineChange]]:
    """Every tracked file scanned under the chosen rules; the entries to write.

    With ``names``, every other rule's entries are kept as they are, so the
    existing file must read in full; an entry whose rule can no longer hold
    it is dropped and named, because the file would not load with it.
    Without, the existing file is replaced whatever it holds.
    """
    selected = _baselined_rules(ruleset, names)
    kept: list[guidelines_reader.BaselineEntry] = []
    changes: list[BaselineChange] = []
    if names and existing is not None:
        replaced = {rule.id for rule in selected}
        for entry in _parsed_or_refuse(existing, rel):
            if entry.rule in replaced:
                continue
            gone = _gone(entry, ruleset.any_rule(entry.rule))
            if gone is not None:
                changes.append(gone)
            else:
                kept.append(entry)
    tracked = git.tracked_files(tree)
    if tracked is None:
        raise BaselineRefused(
            "git could not list the tracked files, so nothing can be recorded",
            "run it inside the project's repository",
        )
    top = git.toplevel(tree) or tree
    in_tree = _tree_speller(ctx, tree)
    files = sorted({
        spelled
        for name in tracked
        if (spelled := in_tree(top / name)) is not None
        and (tree / spelled).is_file()
    })
    adapters = _ecosystem_adapters(ctx)
    evaluation = findings_reader.evaluate(
        selected, files, **_finding_reads(ctx, tree, adapters)
    )
    _refuse_unanswerable(evaluation.findings, "a record of part of the tree is no record")
    counts = findings_reader.counted(evaluation.findings)
    kept.extend(
        guidelines_reader.BaselineEntry(rule, path, stamp, count)
        for (rule, path, stamp), count in counts.items()
    )
    return kept, changes


def _prune_baseline(
    ctx: RuleContext,
    tree: Path,
    ruleset: guidelines_reader.Ruleset,
    existing: str | None,
    rel: str,
) -> tuple[list[guidelines_reader.BaselineEntry], list[BaselineChange]]:
    """The baseline shrunk to what the touched files still hold. Never grown.

    An entry whose file the change renamed moves to the new path first
    (DN-7), and is then lowered or dropped there like any other.
    """
    if existing is None:
        raise BaselineRefused(
            f"the configured guidelines baseline {rel} does not exist; --prune only "
            f"shrinks a baseline that exists (DN-1)",
            "invariant guidelines baseline --record",
        )
    entries = _parsed_or_refuse(existing, rel)
    changed = _changed_set(ctx)
    if not changed.answerable:
        raise BaselineRefused(
            "the changed set could not be established, so prune cannot tell which "
            "files the change touched",
            "declare the session's files or record its base, then prune again",
        )
    files, gone = _changed_in_tree(ctx, changed, tree)
    touched = set(files) | set(gone)
    entries, changes = _follow_renames(ctx, tree, changed.base, entries)
    rules = [r for r in ruleset.rules if guidelines_reader.baselined(r)]
    evaluation = findings_reader.evaluate(
        rules, files, **_finding_reads(ctx, tree, _ecosystem_adapters(ctx))
    )
    recorded = {(e.rule, e.path) for e in entries if findings_reader.touches(e.path, touched)}
    _refuse_unanswerable(
        [f for f in evaluation.findings if (f.rule, f.path) in recorded],
        "prune cannot tell what those files still hold",
    )
    counts = findings_reader.counted(evaluation.findings)
    kept: list[guidelines_reader.BaselineEntry] = []
    for entry in entries:
        if ruleset.by_id(entry.rule) is None and ruleset.any_rule(entry.rule) is not None:
            kept.append(entry)  # a paused rule's entries wait for it (ruling 13)
            continue
        rule = ruleset.by_id(entry.rule)
        drop = _gone(entry, rule)
        # An exists finding sits at a folder, which holds its entry as a
        # file does (DEC_ADR_033_I3).
        if drop is None and not (tree / entry.path).exists():
            drop = BaselineChange(entry.rule, entry.path, entry.fingerprint, entry.count, 0,
                                  "its file was deleted")
        if drop is None and not guidelines_reader.anchored(rule, entry.path):
            drop = BaselineChange(entry.rule, entry.path, entry.fingerprint, entry.count, 0,
                                  "its rule no longer applies to the file")
        if drop is None and findings_reader.touches(entry.path, touched):
            still = counts.get(entry.key, 0)
            if still == 0:
                drop = BaselineChange(entry.rule, entry.path, entry.fingerprint,
                                      entry.count, 0, "the change fixed every finding it held")
            elif still < entry.count:
                changes.append(BaselineChange(
                    entry.rule, entry.path, entry.fingerprint, entry.count, still,
                    "the change fixed some of the findings it held",
                ))
                entry = guidelines_reader.BaselineEntry(
                    entry.rule, entry.path, entry.fingerprint, still
                )
        if drop is not None:
            changes.append(drop)
        else:
            kept.append(entry)
    return kept, changes


def _spelled_renames(
    ctx: RuleContext, tree: Path, answer: Mapping[str, str]
) -> dict[str, str]:
    """``git.renamed_files``' answer in the spelling every declared path is
    compared in, as ``_changed_in_tree`` spells the changed paths."""
    in_tree = _tree_speller(ctx, tree)
    return {
        old: new
        for raw_old, raw_new in answer.items()
        if (old := in_tree(raw_old)) is not None and (new := in_tree(raw_new)) is not None
    }


def _follow_renames(
    ctx: RuleContext,
    tree: Path,
    base: str,
    entries: Iterable[guidelines_reader.BaselineEntry],
) -> tuple[list[guidelines_reader.BaselineEntry], list[BaselineChange]]:
    """Each entry whose file the change renamed, moved to the new path (DN-7).

    Git is asked only when an entry's file is gone from the tree and a base
    is recorded; with no base there is nothing to measure a rename from, and
    a gone file is a deleted one, as before. An answer git cannot give
    refuses the prune rather than dropping a moved entry as deleted. A moved
    entry that meets one already recorded at the new path is merged with it,
    since one (rule, path, fingerprint) is one entry.
    """
    entries = list(entries)
    if not base or all((tree / e.path).is_file() for e in entries):
        return entries, []
    answer = git.renamed_files(tree, base)
    if answer is None:
        raise BaselineRefused(
            "git could not say which files this change renamed, so prune cannot tell a "
            "moved file from a deleted one",
            "check the session's base branch is reachable, then prune again",
        )
    renames = _spelled_renames(ctx, tree, answer)
    merged: dict[tuple[str, str, str], guidelines_reader.BaselineEntry] = {}
    changes: list[BaselineChange] = []
    for entry in entries:
        moved_to = renames.get(entry.path)
        if moved_to is not None and not (tree / entry.path).is_file():
            changes.append(BaselineChange(
                entry.rule, entry.path, entry.fingerprint, entry.count, entry.count,
                f"its file was renamed to {moved_to}", moved_to=moved_to,
            ))
            entry = guidelines_reader.BaselineEntry(
                entry.rule, moved_to, entry.fingerprint, entry.count
            )
        held = merged.get(entry.key)
        merged[entry.key] = entry if held is None else guidelines_reader.BaselineEntry(
            entry.rule, entry.path, entry.fingerprint, held.count + entry.count
        )
    return list(merged.values()), changes


@rule(
    "guidelines.baseline_only_shrinks",
    summary="The guidelines baseline only shrinks against the base branch's copy, "
    "and no stale entry is left in a touched file.",
    title="The list of known findings may only shrink",
    returns=Returns.MAIN,
    events=(),
)
def _guidelines_baseline_only_shrinks(ctx: RuleContext) -> Verdict:
    """ADR-012 D6 ("Only shrinks"), ruling 7, and the A3 rulings DN-5 to DN-7.

    The baseline in the change is compared with the base branch's committed
    copy, read through git at the merge base, at the path the BASE's own
    manifest names, so pointing ``guidelines.baseline`` at a new file is no
    amnesty. An added entry or a raised count fails, unless DN-6 admits it:
    the base configured no baseline, or the entry's rule is absent from the
    base's ruleset, or has a different ``applies_to``, ``check`` or
    ``exceptions`` there (``definition_of``, compared structurally). An entry
    follows a rename git detects (DN-7), so a move is accepted while rule,
    fingerprint and count do not grow. Deleting entries is shrinking.

    A stale entry fails it too (DN-5): the ratchet's arithmetic over the
    touched files, as ``guidelines.mechanical_clean`` reports it in its
    detail, with ``invariant guidelines baseline --prune`` as the fix. A file
    the change renamed away counts as touched, so an entry left at the old
    path is stale whatever ``diff.renames`` says.

    N/A with no ruleset or no baseline. A ruleset or baseline that does not
    load, a changed set that cannot be established, no base, a merge base, a
    rename listing or a base copy git cannot give, and a base copy that does
    not parse each FAIL it: none of them is an answer, and admitting
    everything would be.
    """
    ruleset, failure = load_ruleset(ctx)
    if failure is not None:
        return _cannot_compare(failure)
    if ruleset is None:
        return Verdict.na("no guidelines ruleset configured")
    if not ctx.manifest.get("guidelines.baseline"):
        return Verdict.na("no baseline configured: every pattern or boundary finding is new")
    entries, broken = load_baseline(ctx, ruleset)
    if broken is not None:
        return _cannot_compare(broken)
    changed = _changed_set(ctx)
    if not changed.answerable:
        return _unestablished_changed_set(changed)
    tree = change_tree(ctx)
    base = _base_point(tree, changed.base)
    if isinstance(base, Verdict):
        return base
    # The renames are the repository's: an entry names a code path (DN-7).
    point, renames = base[0], _spelled_renames(ctx, tree, base[1])
    bases = _base_trees(ctx, tree, point)
    if isinstance(bases, Verdict):
        return bases
    copy = _base_baseline(ctx, bases)
    if isinstance(copy, Verdict):
        return copy

    grown = findings_reader.growth(copy.entries, entries, renames)
    admitted: list[str] = []
    refused: list[findings_reader.Growth] = []
    if grown and copy.path is None:
        admitted = [g.describe() for g in grown]
    elif grown:
        base_rules = _base_rules(ctx, bases.policy, copy.ruleset)
        if isinstance(base_rules, Verdict):
            return base_rules
        for item in grown:
            why = _admitted(base_rules.get(item.rule), ruleset.by_id(item.rule))
            if why is None:
                refused.append(item)
            else:
                admitted.append(f"{item.describe()}: {why}")

    files, gone = _changed_in_tree(ctx, changed, tree)
    rules = [r for r in ruleset.rules if guidelines_reader.baselined(r)]
    evaluation = findings_reader.evaluate(
        rules, files, **_finding_reads(ctx, tree, _ecosystem_adapters(ctx))
    )
    stale = findings_reader.ratchet(
        evaluation.findings, _active_entries(ruleset, entries),
        touched=set(files) | set(gone) | set(renames),
    ).stale

    detail = _shrink_detail(copy, admitted, renames)
    if refused or stale:
        parts, fixes = [], []
        if refused:
            parts.append(
                f"{len(refused)} baseline {_entries_noun(len(refused))} grew against the base "
                f"branch's copy: " + "; ".join(g.describe() for g in refused)
            )
            fixes.append(
                "the baseline only shrinks: remove the added entries and lower the raised "
                "counts, and fix the findings they would hold; a rule the change introduces "
                "or redefines records its entries in the same change (DN-6)"
            )
        if stale:
            parts.append(
                f"{len(stale)} stale baseline {_entries_noun(len(stale))}, which no finding "
                f"holds any more; prune each in this change: "
                + "; ".join(s.describe() for s in stale)
            )
            fixes.append(PRUNE_FIX)
        # An entry added is never asked about again once it is on the main branch; one that
        # holds nothing is, by the next change to its file (ADR-044 D3).
        return replace(
            Verdict.fail(". ".join(parts), detail=detail, fixes=tuple(fixes)),
            stopped=(Stopped((Against.UNMET,), fixes=tuple(fixes),
                             returns=Returns.MAIN if refused else Returns.FILE),))
    return Verdict.clean(
        f"the baseline only shrank: {len(entries)} {_entries_noun(len(entries))} against "
        f"{len(copy.entries)} on the base branch, none stale",
        detail=detail,
    )


#: The fix every stale entry names (DN-5).
PRUNE_FIX = "invariant guidelines baseline --prune"


@dataclass(frozen=True)
class _BaseCopy:
    """The base branch's baseline as the merge base holds it.

    ``path`` is ``None`` when the base configured no baseline, and every
    entry of the change is then admitted (DN-6).
    """

    path: str | None
    entries: tuple[guidelines_reader.BaselineEntry, ...] = ()
    #: The base's own ``guidelines.ruleset``, as its manifest spells it.
    ruleset: str | None = None
    #: Where the copy was read, as the verdict names it.
    where: str = "the merge base"


@dataclass(frozen=True)
class _BaseTrees:
    """Where each half of the base copy is read (ADR-014 D9, increment 4c-2).

    ``manifest`` is where the project's own level lives at the base, read
    at ``location.relpath``; ``policy`` is where the guidelines records live
    at the base. In the repository both are the merge base. In the store
    both are the commit where the session's first docs-lock span began, or
    the store's HEAD when it held none.
    """

    manifest: git.Commit
    policy: git.Commit
    location: ManifestLocation


def _entries_noun(count: int) -> str:
    return "entry" if count == 1 else "entries"


def _cannot_compare(failure: Verdict) -> Verdict:
    return Verdict.fail(
        f"the baseline cannot be compared: {failure.message}",
        detail=failure.detail,
        fixes=failure.fixes,
    )


def _base_fail(message: str, detail: str, *fixes: str) -> Verdict:
    return Verdict.fail(
        message,
        detail=detail + " The rule will not answer without the base branch's copy: "
        "admitting every entry would let the baseline grow unseen.",
        fixes=fixes or ("check the session's base branch is reachable",),
    )


def _base_point(tree: Path, base: str) -> tuple[str, dict[str, str]] | Verdict:
    """The merge base the base copy is read at, and the change's renames."""
    if not base:
        return _base_fail(
            "no base recorded, so the base branch's baseline cannot be read",
            "The baseline is compared with the base branch's committed copy, read at "
            "the merge base.",
            "start the session with its base branch named: "
            "invariant session start <name> --base <branch>",
        )
    point = git.merge_base(tree, base)
    if point is None:
        return _base_fail(
            f"git could not find the merge base of {base!r} and this change",
            f"The base branch's copy is read where the branch left {base!r}.",
        )
    renames = git.renamed_files(tree, base)
    if renames is None:
        return _base_fail(
            "git could not list this change's renames, so a moved entry cannot be "
            "told from an added one",
            "An entry follows a rename git detects from the merge base (DN-7).",
        )
    return point, renames


def _at_base(
    tree: Path, point: str, rel: str, what: str, where: str = "the merge base"
) -> bytes | None | Verdict:
    """``rel``'s bytes at ``point``, ``None`` when it was no file there,
    or the failure when git could not say."""
    exists = git.exists_at(tree, point, rel)
    if exists is None:
        return _base_fail(f"git could not read the base branch's {what} {rel} at {where}", "")
    if not exists:
        return None
    data = git.blob_at(tree, point, rel)
    if data is None:
        return _base_fail(f"git could not read the base branch's {what} {rel} at {where}", "")
    return data


def _location_of(manifest: Any) -> ManifestLocation:
    """The manifest's location, or the in-repo one for a manifest that has
    none to give (a stand-in a caller built by hand)."""
    location = getattr(manifest, "location", None)
    if isinstance(location, ManifestLocation):
        return location
    return ManifestLocation(Path(manifest.root), MANIFEST_RELPATH.as_posix(), "repo")


def _store_base(ctx: RuleContext) -> git.Commit | Verdict:
    """Where a store's base copy is read (ADR-014 D9, increment 4c-2).

    The commit where the session's first docs-lock span began: the store as
    the session found it when it first held a unit, so nothing it committed
    under the lock is its own base. A session that held no span compares
    against the store's HEAD (DEC_ADR_014_I4C1): the lock gates every write
    it could have made, so the store's line is still the base it found.
    """
    root = Path(ctx.manifest.store.root)
    spans = _store_spans(ctx.session)
    if spans:
        first = min(
            enumerate(spans), key=lambda pair: (float(pair[1].get("acquired_at") or 0), pair[0])
        )[1]
        sha = str(first.get("acquired_at_sha") or "")
        if not sha:
            return _base_fail(
                f"the session's first docs-lock span, of {first.get('unit')}, names no "
                f"store commit, so the store's base copy cannot be read",
                "The store's base copy is read where the session's first span began "
                "(ADR-014 D9).",
            )
        return git.Commit(
            root, sha, f"the store at {sha[:12]}, where the session's first docs-lock "
            f"span began"
        )
    head = git.resolve_commit(root, "HEAD")
    if head is None:
        return _base_fail(
            "git could not read the store's HEAD, so the store's base copy cannot be read",
            "A session that held no docs-lock span compares against the store's HEAD "
            "(ADR-014 D9).",
            "invariant store status",
        )
    return git.Commit(
        root, head, f"the store's HEAD {head[:12]}, since the session held no "
        f"docs-lock span"
    )


def _base_trees(ctx: RuleContext, tree: Path, point: str) -> _BaseTrees | Verdict:
    """Where the base's manifest and its guidelines records are read.

    The repository's merge base for what the repository holds; the store's
    base (:func:`_store_base`) for a store's manifest and for guidelines
    records kept in the store.
    """
    location = _location_of(ctx.manifest)
    repo = git.Commit(tree, point, "the merge base")
    in_store = guidelines_in_store(ctx.manifest)
    store: git.Commit | Verdict | None = None
    if location.kind == "store" or in_store:
        store = _store_base(ctx)
        if isinstance(store, Verdict):
            return store
    return _BaseTrees(
        manifest=store if location.kind == "store" else repo,
        policy=store if in_store else repo,
        location=location,
    )


def _base_baseline(ctx: RuleContext, bases: _BaseTrees) -> _BaseCopy | Verdict:
    """The base branch's baseline, at the path the base's own manifest names.

    The base's manifest is read where the project's own level lives
    (``Manifest.location``), for its two ``guidelines`` paths and nothing
    else: in a store, the store's top level overlaid by this repository's
    block. Beneath it lies the user level as it stands now, which no base
    holds (:func:`_user_guidelines`, DEC_ADR_014_B141), so the base resolves
    the two paths in the working configuration's order. A repository with no
    manifest at the base, or one with no
    ``guidelines.baseline``, is a base with no baseline configured; a store
    project's manifest missing at the base is a failure, never that (ADR-014
    D9). Anything else short of a baseline that parses in full is a failure,
    never a smaller copy: a missing file, one git cannot read, one that is
    not UTF-8 and one with a line that does not parse. The base copy is not
    checked against any ruleset; the entries are only counted.
    """
    at = bases.manifest
    paths = _base_guidelines_paths(ctx, bases)
    if isinstance(paths, Verdict):
        return paths
    if paths is None or paths["baseline"] is None:
        return _BaseCopy(None, where=at.named)
    fail = functools.partial(_base_manifest_fail, bases.location.relpath)
    rel = policy_relpath(ctx, paths["baseline"])
    if rel is None:
        return fail(
            f"names guidelines.baseline {paths['baseline']!r}, which is nothing inside "
            f"the project"
        )
    policy = bases.policy
    data = _at_base(policy.tree, policy.point, rel, "baseline", policy.named)
    if isinstance(data, Verdict):
        return data
    if data is None:
        return _base_fail(
            f"the base branch's baseline {rel} does not exist at {policy.named}",
            "The base branch's manifest names a baseline its tree does not hold, and a "
            "configured file that does not exist is an error, never an empty baseline.",
            f"restore {rel} on the base branch",
        )
    try:
        entries = guidelines_reader.parse_baseline(data.decode("utf-8"))
    except UnicodeDecodeError as exc:
        return _base_fail(f"the base branch's baseline {rel} is not UTF-8 text", f"{exc}.")
    except guidelines_reader.BaselineError as exc:
        return _base_fail(
            f"the base branch's baseline {rel} does not parse "
            f"({len(exc.problems)} problem(s))",
            "; ".join(exc.problems) + ".",
            f"repair {rel} on the base branch",
        )
    return _BaseCopy(rel, entries, paths["ruleset"], policy.named)


def _base_guidelines_paths(
    ctx: RuleContext, bases: _BaseTrees
) -> dict[str, str | None] | Verdict | None:
    """The base's own manifest's ``guidelines.baseline`` and
    ``guidelines.ruleset``, read where the project's own level lives
    (``Manifest.location``), the user level beneath it as it stands now
    (:func:`_user_guidelines`); ``None`` where a repository had no manifest
    at the base. A store project's manifest missing there, and one that does
    not parse or gives a path as anything but a string, fail. One read for
    the shrink gate and ``guidelines.user_rules_ruled`` (ADR-032 inc 2).
    """
    location, at = bases.location, bases.manifest
    data = _at_base(at.tree, at.point, location.relpath, "manifest", at.named)
    if isinstance(data, Verdict):
        return data
    if data is None:
        if location.kind == "store":
            return _base_fail(
                f"the store's manifest {location.relpath} does not exist at {at.named}",
                "In a store project the base's own manifest is the store's, and it says "
                "where the guidelines records are: none there is not a base with none "
                "configured (ADR-014 D9).",
                f"restore {location.relpath} on the store's main line",
            )
        return None
    fail = functools.partial(_base_manifest_fail, location.relpath)
    try:
        raw = yaml.safe_load(data.decode("utf-8")) or {}
    except (UnicodeDecodeError, yaml.YAMLError) as exc:
        return fail(f"does not parse ({exc})")
    if not isinstance(raw, Mapping):
        return fail("is not a mapping")
    section = location.level(raw).get("guidelines") or {}
    if not isinstance(section, Mapping):
        return fail("gives guidelines as something other than a mapping")
    section = {**_user_guidelines(ctx.manifest), **section}
    paths: dict[str, str | None] = {}
    for key in ("baseline", "ruleset"):
        value = section.get(key)
        if value is not None and not (isinstance(value, str) and value.strip()):
            return fail(f"gives guidelines.{key} {value!r}, which is not a path")
        paths[key] = value
    return paths


def _user_guidelines(manifest: Any) -> dict[str, Any]:
    """The user level's ``guidelines`` defaults, as the working configuration
    layers them (ADR-014 D3, 5a; DEC_ADR_014_B141).

    No base tree holds the user level, so a base reader takes it as it stands
    now, beneath the level it reads at the base: a ``guidelines.baseline`` or
    ``guidelines.ruleset`` set only there is still the one the project
    resolves. Empty when no level is labelled ``user:``.
    """
    merged: dict[str, Any] = {}
    for label, level in getattr(manifest, "levels", ()) or ():
        if not str(label).startswith("user:"):
            continue
        section = level.get("guidelines") if isinstance(level, Mapping) else None
        if isinstance(section, Mapping):
            merged.update(section)
    return merged


def _base_manifest_fail(relpath: str, why: str) -> Verdict:
    return _base_fail(
        f"the base branch's manifest {relpath} {why}",
        "The base's own manifest says where its baseline is.",
        "repair the manifest on the base branch",
    )


def _base_rules(
    ctx: RuleContext, at: git.Commit, configured: str | None, *, digest: str | None = None
) -> dict[str, guidelines_reader.Guideline] | Verdict:
    """The base branch's rules by id (:func:`_base_ruleset`); no ruleset
    configured there is no rule there."""
    parsed = _base_ruleset(ctx, at, configured, digest=digest)
    if isinstance(parsed, Verdict):
        return parsed
    return {} if parsed is None else {rule.id: rule for rule in parsed.rules}


def _base_ruleset(
    ctx: RuleContext, at: git.Commit, configured: str | None, *, digest: str | None = None
) -> guidelines_reader.Ruleset | Verdict | None:
    """The base branch's ruleset, read at the base; ``None`` where none is
    configured there. The ruleset is parsed as the
    base held it, its registries read at the same commit too, for the schema
    question alone: the engines a base's adapters offered do not change what
    a rule is. ``at`` is where the guidelines records live at the base: the
    merge base, or the store's base (ADR-014 D9). With ``digest``, the base's
    bytes must have it, or the copy is not the one asked for and it fails
    (the pinned ruleset, DEC_ADR_012_B115).
    """
    if configured is None:
        return None
    rel = policy_relpath(ctx, configured)
    if rel is None:
        return _base_fail(
            f"the base branch's ruleset {configured!r} names nothing inside the project", ""
        )
    tree, point = at.tree, at.point
    data = _at_base(tree, point, rel, "ruleset", at.named)
    if isinstance(data, Verdict):
        return data
    if data is None:
        return _base_fail(f"the base branch's ruleset {rel} does not exist at {at.named}", "")
    if digest is not None and guidelines_reader.digest_of(data) != digest:
        return _base_fail(
            f"the base branch's ruleset {rel} at {at.named} is "
            f"{guidelines_reader.digest_of(data)}, not the pinned {digest}", "",
        )
    try:
        parsed = guidelines_reader.parse(
            data.decode("utf-8"),
            registered=[spec.id for spec in all_rules()],
            read=lambda name: git.blob_at(tree, point, name),
            location=rel,
            sources=_source_globs(_ecosystem_adapters(ctx)),
        )
    except UnicodeDecodeError as exc:
        return _base_fail(f"the base branch's ruleset {rel} is not UTF-8 text", f"{exc}.")
    except guidelines_reader.RulesetError as exc:
        return _base_fail(
            f"the base branch's ruleset {rel} does not parse, so it cannot be compared "
            f"({len(exc.problems)} problem(s))",
            "; ".join(exc.problems) + ".",
        )
    return parsed


def _admitted(
    before: guidelines_reader.Guideline | None, now: guidelines_reader.Guideline | None
) -> str | None:
    """Why DN-6 admits growth of this rule's entries, or ``None`` when it does not."""
    if before is None:
        return "its rule is absent from the base branch's ruleset"
    if now is not None and guidelines_reader.definition_of(
        before
    ) != guidelines_reader.definition_of(now):
        return "its rule has a different applies_to, check or exceptions on the base branch"
    return None


def _shrink_detail(copy: _BaseCopy, admitted: list[str], renames: Mapping[str, str]) -> str:
    parts = [
        f"compared with the base branch's {copy.path}, read at {copy.where}"
        if copy.path is not None
        else "the base branch has no baseline configured, so every entry is admitted (DN-6)"
    ]
    if admitted:
        parts.append(f"{len(admitted)} admitted (DN-6): " + "; ".join(admitted))
    if renames:
        parts.append(
            "renames followed (DN-7): "
            + ", ".join(f"{old} -> {new}" for old, new in sorted(renames.items()))
        )
    return ". ".join(parts)


# -- verdicts (ADR-012 D5, A4 increment 1) ---------------------------------------


#
# The verdict plan: a submission parsed and every D5 predicate checked, with
# nothing recorded. `domains/guidelines` records what the plan accepted, and
# the `guidelines.verdicts_complete` gate (A4.3) asks the same plan, so a
# verdict the command accepts is one the gate reads as valid. It lives here,
# beside `plan_render` and `plan_baseline`, because a rule will ask it and
# `core/` may not import a domain. `core/verdicts` checks; this does every
# read: the ruleset and its pin, the machine's roles for the state, the
# changed set, the cited files' bytes, the lines git says the change added,
# the pipeline's test runs, the privacy scan, and what the mechanical N/A
# conditions read (the masks and the change's history, A4.2).


class VerdictRefused(InvariantError):
    """A verdict submission refused before anything was recorded (exit 1).

    Each line names the entry, the predicate that failed and its fix (DN-11).
    ``refusals`` carries the same lines with those names apart, which the
    CLI prints under ``--json`` (A4 increment 7); ``problems`` is the lines.
    """

    exit_code = 1

    def __init__(self, refusals: Iterable[verdicts_reader.Refusal]) -> None:
        self.refusals = tuple(refusals)
        self.problems = tuple(r.line for r in self.refusals)
        super().__init__(
            "the verdict submission is refused; nothing was recorded:\n  "
            + "\n  ".join(self.problems)
        )

    @classmethod
    def precondition(cls, line: str) -> VerdictRefused:
        """A refusal of the whole: nothing to check a verdict against (no
        session, no pipeline, a pipeline that moved)."""
        return cls([verdicts_reader.Refusal(verdicts_reader.PRECONDITION, line)])

    @classmethod
    def unreadable(cls, line: str) -> VerdictRefused:
        """A refusal of the whole: the submitted file cannot be read, or is
        not JSON."""
        return cls([verdicts_reader.Refusal(verdicts_reader.SUBMISSION, line)])


@dataclass(frozen=True)
class VerdictPlan:
    """A submission checked: each entry's answer, or why it cannot be had."""

    checked: tuple[verdicts_reader.Checked, ...] = ()
    #: Problems of the whole: no pipeline, no ruleset, a shape the
    #: submission as a whole does not have. Each entry's are on ``checked``.
    whole: tuple[verdicts_reader.Refusal, ...] = ()
    #: The digest the accepted verdicts record, and the state they were
    #: submitted in; ``None`` when the plan could not get that far.
    ruleset: str | None = None
    state: str | None = None
    #: The digest of the ruleset in the tree the plan read.
    tree: str | None = None

    @property
    def pin_judgements(self) -> tuple[dict[str, Any], ...]:
        """Each accepted verdict judged against the pin while the tree's
        ruleset is another, as ``evidence["pin_judgements"]`` logs it
        (ADR-037 ruling 11, DEC_ADR_037_D16)."""
        return tuple(
            {"rule": r.rule, "pin": r.ruleset, "tree": self.tree, "state": r.state}
            for r in self.records if self.tree is not None and r.ruleset != self.tree
        )

    @property
    def refusals(self) -> tuple[verdicts_reader.Refusal, ...]:
        """Every problem named, the whole's first, then each entry's in order."""
        return self.whole + tuple(
            refusal for checked in self.checked for refusal in checked.refusals()
        )

    @property
    def problems(self) -> tuple[str, ...]:
        """Each refusal's line, in the same order."""
        return tuple(r.line for r in self.refusals)

    @property
    def ok(self) -> bool:
        """Accepted only whole: one invalid entry refuses every entry (DN-11)."""
        return bool(self.checked) and not self.problems

    @property
    def records(self) -> tuple[verdicts_reader.VerdictRecord, ...]:
        if not self.ok:
            return ()
        return tuple(c.record for c in self.checked if c.record is not None)

    def refusal(self) -> VerdictRefused:
        return VerdictRefused(self.refusals)


#: The predicate a refusal of the whole submission is named by.
_PRECONDITION = verdicts_reader.PRECONDITION


def _whole(line: str) -> verdicts_reader.Refusal:
    return verdicts_reader.Refusal(_PRECONDITION, f"{_PRECONDITION}: {line}")


def plan_verdicts(ctx: RuleContext, submission: Any) -> VerdictPlan:
    """Check a verdict submission against D5, recording nothing (A4.1, DN-1).

    ``submission`` is the decoded JSON: a list of D5 objects. The ruleset is
    read from the tree in hand, as every guidelines gate reads it, and the
    pipeline is ``ctx.pipeline``. Every refusal is named, per entry; a plan
    with any problem accepts nothing (DN-11).
    """
    pipeline = ctx.pipeline
    if not pipeline:
        return VerdictPlan(whole=(_whole(
            "no pipeline is running for this session, so a verdict "
            "has no evidence to enter; fix: invariant pipeline start --task "
            "\"<what you are doing>\""
        ),))
    ruleset, failure = load_ruleset(ctx)
    if failure is not None:
        detail = f" ({failure.detail})" if failure.detail else ""
        fixes = "; ".join(failure.fixes) or "fix the ruleset"
        return VerdictPlan(whole=(_whole(
            f"no guideline can receive a verdict: {failure.message}{detail}; fix: {fixes}"
        ),))
    if ruleset is None:
        return VerdictPlan(whole=(_whole(
            "no guidelines ruleset is configured, so no guideline "
            "can receive a verdict; fix: set guidelines.ruleset"
        ),))
    parsed = verdicts_reader.parse_submission(submission)
    whole = tuple(
        verdicts_reader.Refusal(p.predicate, f"{verdicts_reader.SUBMISSION}: {p.describe()}")
        for p in parsed.problems
    )
    facts = _verdict_facts(ctx, ruleset, pipeline)
    checked = verdicts_reader.check_all(parsed, ruleset, facts)
    return VerdictPlan(
        checked=checked, whole=whole,
        ruleset=facts.pin or facts.tree_digest, state=facts.state, tree=facts.tree_digest,
    )


def _verdict_facts(
    ctx: RuleContext,
    ruleset: guidelines_reader.Ruleset,
    pipeline: Mapping[str, Any],
    changed: _ChangedSet | None = None,
) -> verdicts_reader.Facts:
    """Every read the checks need, from the tree in hand (DN-1).

    The submission and ``guidelines.verdicts_complete`` both ask this, so a
    verdict is checked at the gate against exactly what submission read.
    ``changed`` is the changed set when the caller has read it already.
    """
    pinned = pipeline.get("ruleset")
    pin = pinned.get("digest") if isinstance(pinned, Mapping) else None
    state = str(pipeline.get("state") or "")
    roles: tuple[str, ...] = ()
    roles_problem = None
    try:
        machine = load_pipeline_machine(ctx.manifest, pipeline.get("methodology") or None)
        roles = tuple(machine.state(state).roles)
    except InvariantError as exc:
        roles_problem = str(exc)

    tree = change_tree(ctx)
    if changed is None:
        changed = _changed_set(ctx)
    touched: tuple[str, ...] | None = None
    if changed.answerable:
        # A changed path gone from the tree is no file to meet applies_to
        # through, nor one to cite (DN-3, DN-4).
        files, _gone = _changed_in_tree(ctx, changed, tree)
        touched = tuple(files)
    base = changed.base
    asked: dict[str, Any] = {}

    def added() -> Mapping[str, Any] | None:
        if "lines" not in asked:
            asked["lines"] = _added_lines(ctx, tree, base)
        return asked["lines"]

    # The mechanical N/A conditions read the tree, the masks and the change's
    # history exactly as guidelines.mechanical_clean does (A4.2).
    adapters = _ecosystem_adapters(ctx)
    reads = _finding_reads(ctx, tree, adapters)
    history = _change_history(ctx, tree, base, adapters)

    def na(rule, condition, files):
        return findings_reader.na_answer(
            rule, condition, files, read=reads["read"], mask=reads["mask"], history=history
        )

    # A landed pipeline is judged again until its session has merged: the base
    # branch may have come in since (ADR-046 D17).
    session = ctx.session or {}
    reopened = LANDING_ROLE in roles and str(session.get("state") or "") not in OVER_STATES
    synced = _synced_from(ctx, "onto")

    # Read only when the tree has moved off the pin (DEC_ADR_012_B115).
    pinned_rules, pinned_problem = (
        _pinned_rules(ctx, tree, base, pinned)
        if pin and pin != ruleset.digest and isinstance(pinned, Mapping)
        else (None, None)
    )
    runs = (ctx.evidence("test_runs") or ()) if ctx.pipeline else ()
    change = functools.cache(lambda: session_change(ctx))
    scanner = PrivacyScanner.from_manifest(ctx.manifest)
    return verdicts_reader.Facts(
        tree_digest=ruleset.digest,
        pin=pin,
        state=state,
        roles=roles,
        touched=touched,
        read=lambda rel: _read_bytes(tree / rel),
        added=added,
        test_runs=tuple(runs) if isinstance(runs, list) else (),
        note_max_chars=int(ctx.manifest.get("guidelines.verdicts.note_max_chars")),
        scan=lambda note: _note_findings(scanner, note),
        roles_problem=roles_problem,
        na=na,
        pinned_rules=pinned_rules,
        pinned_problem=pinned_problem,
        change=change,
        overturn=lambda rule_id: user_overturn(ctx, rule_id, change),
        point=functools.cache(lambda: git.merge_base(tree, base) if base else None),
        reopened=reopened,
        after_sync=synced[-1] if reopened and synced else None,
    )


def _synced_from(ctx: RuleContext, side: str) -> list[str]:
    """The commits of the base branch the session's syncs moved it ``from``, or
    ``onto``, oldest first."""
    syncs = (ctx.session or {}).get("syncs")
    rows = syncs if isinstance(syncs, list) else []
    return [str(row[side]) for row in rows if isinstance(row, Mapping) and row.get(side)]


def _pinned_rules(
    ctx: RuleContext, tree: Path, base: str, pinned: Mapping[str, Any]
) -> tuple[dict[str, guidelines_reader.Guideline] | None, str | None]:
    """The rules of the ruleset the pipeline pinned, or why they cannot be read.

    DN-6 as amended for BUG_115 (DEC_ADR_012_B115). The pin records a digest,
    not the rules, so they are read where the pinned bytes are: the pin's path
    at the base the baseline is read at (the merge base, or the store's base,
    :func:`_base_trees`), accepted only when those bytes have the pinned
    digest. A changed ruleset that came in with a sync lies at the merge base
    now, so the places the branch stood at before its syncs are tried too, the
    latest first (ADR-046 I6). Anything short of that is ``(None, why)``, and
    every rule is then judged by the digest alone, as DN-6 first ruled.
    """
    path = pinned.get("path")
    if not isinstance(path, str) or not path:
        return None, "the pin records no ruleset path"
    if not base:
        return None, "no base recorded, so the pinned ruleset cannot be read at the base"
    point = git.merge_base(tree, base)
    if point is None:
        return None, f"git could not find the merge base of {base!r} and this change"
    problem = None
    for stood in (point, *reversed(_synced_from(ctx, "from"))):
        bases = _base_trees(ctx, tree, stood)
        rules = bases if isinstance(bases, Verdict) else _base_rules(
            ctx, bases.policy, path, digest=pinned.get("digest"))
        if not isinstance(rules, Verdict):
            return rules, None
        problem = problem or rules.message
    return None, problem


def _added_lines(ctx: RuleContext, tree: Path, base: str) -> dict[str, Any] | None:
    """The lines the change added, per file, spelled as the touched set is.

    ``None`` with no base recorded, or when git cannot answer from the merge
    base: a ``scope: diff`` verdict is then unanswerable, never accepted.
    """
    if not base or git.merge_base(tree, base) is None:
        return None
    answer = git.changed_lines(tree, base)
    if answer is None:
        return None
    spelled: dict[str, Any] = {}
    in_tree = _tree_speller(ctx, tree)
    for path, lines in answer.items():
        rel = in_tree(path)
        if rel is not None:
            spelled[rel] = lines
    return spelled


def _note_findings(scanner: PrivacyScanner, note: str) -> list[str]:
    """The privacy findings in a note, scanned whatever ``privacy.scope`` says.

    The note is about to be written into evidence, so it is scanned as render
    scans what it writes. The exemption marker is a finding here: a note
    cannot exempt itself, since nothing it says is read by any gate.
    """
    found = [
        f"line {f.line} {f.pattern} {f.redacted}" for f in scanner.scan_text(note)
    ]
    if EXEMPTION_MARKER in note:
        found.append(f"the privacy exemption marker {EXEMPTION_MARKER!r}")
    return found


@rule(
    "guidelines.verdicts_complete",
    summary="Every judgement guideline the change owes a verdict has one that still holds.",
    title="Every house rule must have its finding",
    returns=Returns.CHANGE,
    events=(),
)
def _guidelines_verdicts_complete(ctx: RuleContext) -> Verdict:
    """ADR-012 D5 ("The gate", "Staleness") and the A4 rulings (A4.3).

    Which judgement guidelines the change owes a verdict is
    ``core/verdicts.owed``: phases naming review, landing or always (DN-2),
    met by a changed file present in the tree outside the path exceptions
    (DN-3). A mechanical N/A condition the engine finds true answers a rule
    itself and no verdict is owed (D5 item 5); a pass or fail recorded on it
    is set aside, since the gate is over applicable rules, and named. Every
    other owed rule is answered by its latest recorded verdict, checked again
    through the reads ``plan_verdicts`` makes and the checks submission ran,
    the review-role predicate aside: a cited file whose blob changed, a
    recorded ruleset that is not the one the rule is judged against now, or a
    rule the change edited since the pin (DN-6, DEC_ADR_012_B115), a test
    whose latest run is not green (DN-8) or a mechanical N/A no longer true
    makes it stale, and stale is missing. It fails on a missing or stale verdict, and on a current
    ``fail`` at blocker severity; a ``fail`` at warn is reported inside a
    pass. It never reads which agent submitted a verdict (D1 item 2, DN-12).

    A live grant naming a judgement guideline (A4.5, ruling 4, DN-9) passes
    every failure of that guideline in this evaluation, a warn one's
    included: no verdict, a stale one, a current fail. The verdict names it
    with the grant's reason, counts it as passed by override, and carries it
    in ``Verdict.overridden`` when it passed a failing rule, which is what
    the CLI spends at the advance it lets through. A grant passing nothing
    (a current pass, the engine's N/A, a rule not owed) is named as unused, and
    so is one on a verdict the user overturned, unless the user gave it over
    that overturn (DEC_ADR_040_B203). Every other guideline stays in force.
    The grant is read here, never spent.

    The reads are :func:`read_standings`', and the verdict is
    :func:`standings_verdict` over them: ``guidelines verdicts show`` prints
    that same read (A4 increment 4), so the command and the gate cannot
    disagree.
    """
    return standings_verdict(read_standings(ctx))


class StandingsRefused(InvariantError):
    """``guidelines verdicts show`` cannot say how the verdicts stand (exit 1).

    Raised where the gate fails without standings to show (a ruleset that
    does not load, a changed set that cannot be established), carrying the
    gate's own message, detail and fixes, and with no session to read.
    """

    exit_code = 1

    def __init__(self, message: str, detail: str = "", fixes: Iterable[str] = ()) -> None:
        self.message = message
        self.detail = detail
        self.fixes = tuple(fixes)
        lines = [f"no verdict standing can be shown: {message}"]
        if detail:
            lines.append(f"  {detail}")
        lines.extend(f"  try: {fix}" for fix in self.fixes)
        super().__init__("\n".join(lines))


@dataclass(frozen=True)
class StandingsRead:
    """What ``guidelines.verdicts_complete`` sees, read once (A4 increment 4).

    The gate's verdict is :func:`standings_verdict` over this read, and
    ``guidelines verdicts show`` prints the same read, so the two cannot
    disagree about how a verdict stands.
    """

    #: ``standings``; ``no-ruleset`` or ``no-pipeline`` (the gate is N/A);
    #: or ``unanswerable`` (the gate fails, and ``failure`` says why).
    status: str
    #: Each owed judgement rule's standing, in ruleset order.
    standings: tuple[verdicts_reader.Standing, ...] = ()
    #: Recorded verdicts on rules the change does not owe one.
    unowed: tuple[verdicts_reader.Unowed, ...] = ()
    #: The digest verdicts are judged against: the pin, or the tree's.
    ruleset: str | None = None
    state: str | None = None
    failure: Verdict | None = None
    #: The live grants naming a judgement guideline, each with its reason
    #: (A4.5), and those of them that pass nothing in this read.
    grants: Mapping[str, str] = field(default_factory=dict)
    unused: tuple[verdicts_reader.Unused, ...] = ()


def read_standings(ctx: RuleContext) -> StandingsRead:
    """Every read the gate makes, and ``core/verdicts``' answers over them.

    The ruleset through ``load_ruleset``, the changed set through
    ``_changed_set``, every other fact through ``_verdict_facts`` (the reads
    ``plan_verdicts`` makes), ``evidence["verdicts"]``, and the live grants
    naming a judgement guideline (A4.5). Nothing recorded, nothing spent.
    """
    ruleset, failure = load_ruleset(ctx)
    if failure is not None:
        return StandingsRead(status="unanswerable", failure=_judged_nothing(Verdict.fail(
            f"no verdict can be judged: {failure.message}",
            detail=failure.detail,
            fixes=failure.fixes,
        ), Against.RULES_UNREAD))
    if ruleset is None:
        return StandingsRead(status="no-ruleset")
    pipeline = ctx.pipeline
    if not pipeline:
        return StandingsRead(status="no-pipeline", ruleset=ruleset.digest)
    changed = _changed_set(ctx)
    if not changed.answerable:
        return StandingsRead(
            status="unanswerable",
            failure=_judged_nothing(_unestablished_changed_set(changed), Against.CHANGE_UNREAD),
            ruleset=ruleset.digest, state=str(pipeline.get("state") or ""),
        )
    facts = _verdict_facts(ctx, ruleset, pipeline, changed)
    recorded = ctx.evidence("verdicts") or ()
    records = tuple(recorded) if isinstance(recorded, list) else ()
    grants = guideline_grants(ctx, ruleset, judgement=True)
    found = verdicts_reader.standings(
        ruleset, records, facts, grants, over=grants_over_overturn(ctx))
    return StandingsRead(
        status="standings",
        standings=found,
        unowed=verdicts_reader.unowed(ruleset, records, facts),
        ruleset=facts.pin or facts.tree_digest,
        state=facts.state,
        grants=grants,
        unused=verdicts_reader.unused_grants(found, grants),
    )


def standings_verdict(read: StandingsRead) -> Verdict:
    """``guidelines.verdicts_complete``'s verdict over one read of the standings."""
    if read.failure is not None:
        return read.failure
    if read.status == "no-ruleset":
        return Verdict.na("no guidelines ruleset configured")
    if read.status == "no-pipeline":
        return Verdict.na("no pipeline is running, so no verdict is owed")
    found = read.standings
    digest = read.ruleset
    unused = "; ".join(u.describe() for u in read.unused)
    # What a landing keeps of this verdict (A4.6, DN-7): the standings it was
    # decided on, the digest, and every grant read, whatever the outcome.
    kept = {
        "standings": tuple(s.record() for s in found),
        "ruleset": digest,
        "grants": tuple(read.grants.items()),
    }
    if not found:
        return Verdict(
            ok=True,
            message=f"no judgement guideline is owed a verdict by this change, "
            f"ruleset {digest}",
            detail=unused,
            **kept,
        )
    blocking = [s for s in found if s.blocks]
    passed = [s for s in found if s.overridden]
    parts = [_passed_detail(s) for s in passed]
    parts += [
        s.describe() for s in found if not s.blocks and not s.overridden
        and (s.warns or s.standing == verdicts_reader.ENGINE)
    ]
    if unused:
        parts.append(unused)
    detail = "; ".join(parts)
    tally = f"{len(passed)} passed by override" if passed else ""
    # Only a grant that passed a failing rule decided anything, so only it is
    # one the advance spends: a warn fail never blocked (A3.7's property).
    overridden = tuple((s.rule, s.unpassed()) for s in passed if s.failing)
    if blocking:
        return Verdict(
            ok=False,
            message=f"{len(blocking)} of {len(found)} owed judgement guideline(s) lack "
            f"a verdict that holds, or fail at blocker" + (f" ({tally})" if tally else "")
            + ": "
            + "; ".join(s.describe() for s in blocking),
            detail=detail,
            fixes=tuple(_verdict_fix(s) for s in blocking),
            # A rule at warn is owed a verdict as well, so only a fail is
            # what lowering it would clear.
            stopped=tuple(
                s.stopped(fix=_verdict_fix(s), holds_at_warn=replace(s, severity="warn").blocks)
                for s in blocking),
            overridden=overridden,
            **kept,
        )
    return Verdict(
        ok=True,
        message=f"every one of {len(found)} judgement guideline(s) owed a verdict has one "
        f"that holds, ruleset {digest}" + (f"; {tally}" if tally else ""),
        detail=detail,
        overridden=overridden,
        **kept,
    )


@rule(
    "guidelines.blocking_verdicts",
    summary="Every judgement guideline at blocker the change owes has a verdict that "
    "holds and does not fail.",
    title="The strictest house rules must hold",
    returns=Returns.CHANGE,
    events=(),
)
def _guidelines_blocking_verdicts(ctx: RuleContext) -> Verdict:
    """ADR-032 D7 ("A blocker judgement finding blocks"), DEC_ADR_032_I2.

    ``guidelines.verdicts_complete`` stays ``warn`` in ``standard``, so a
    blocker's ``fail`` would only warn there. This reads the same standings
    (:func:`read_standings`), so the two cannot disagree on what is owed, and
    judges the rules at ``blocker`` alone: a missing verdict, a stale one and
    a current ``fail`` each fail it, unless a live grant passes the rule. A
    path the user excepted is set aside by DN-3's one reading, so a rule only
    excepted files meet is not owed. Block in ``standard`` and ``strict``,
    warn in ``loose``. A rule the user overturned fails it at any severity
    (ADR-040 D9, increment 4), until a pass or na over a changed change
    answers the user's fail (ruling 13), and no grant passes it but one the
    user gave over that overturn (DEC_ADR_040_B203).

    Asked again where the session lands, at its review and its merge (ADR-046
    D17), since the base branch may have come in after the pipeline landed.
    There it is N/A for a lane that takes no verdict and once the base holds
    the work, and what the pipeline's own landing was passed on is not held up
    a second time (:func:`passed_at_landing`).
    """
    if not ctx.extra.get("landing"):
        return blocking_verdict(read_standings(ctx))
    ctx = _as_it_lands(ctx)
    return _nothing_to_judge(ctx) or blocking_verdict(
        read_standings(ctx), passed=passed_at_landing(ctx))


def _as_it_lands(ctx: RuleContext) -> RuleContext:
    """``ctx`` with the configuration that lands, for a session that moves the
    project's records to another home (``store migrate``): until its merge the main
    checkout still names the old one, where the ruleset no longer is."""
    worktree = _session_worktree(ctx)
    if worktree is None or not (ctx.session or {}).get("migrate"):
        return ctx
    try:
        return replace(ctx, manifest=Manifest.locate(worktree))
    except ManifestError:
        return ctx


def _nothing_to_judge(ctx: RuleContext) -> Verdict | None:
    """Why a session that lands is asked for no verdict, or ``None``."""
    if not ctx.pipeline:
        return Verdict.na("no pipeline is running, so no verdict is owed")
    state = str(ctx.pipeline.get("state") or "")
    try:
        machine = load_pipeline_machine(ctx.manifest, ctx.pipeline.get("methodology") or None)
        ended = state in machine.terminal and LANDING_ROLE not in machine.state(state).roles
    except InvariantError:
        ended = False  # the gate's own reads say what does not load
    if ended:
        return Verdict.na(f"a pipeline that ends in {state!r} is asked for no verdict")
    if base_holds_the_work(ctx):
        return Verdict.clean(f"{ctx.session.get('base')} already holds this session's work")
    return None


def passed_at_landing(ctx: RuleContext) -> dict[str, str]:
    """The guidelines the pipeline's own landing was passed on, each with why.

    Read from the last landing it recorded: a grant spent on the rule there, or
    a landing forced past a rule that blocked. The decision was given for this
    work and is on record, so the session's landing does not ask for it again
    (ADR-046 I6).
    """
    landings = ctx.evidence(LANDINGS_KEY) if ctx.pipeline else None
    last = landings[-1] if isinstance(landings, list) and landings else None
    if not isinstance(last, Mapping):
        return {}
    passed = {
        str(grant.get("guideline")): str(grant.get("reason") or "no reason given")
        for grant in last.get("grants") or () if isinstance(grant, Mapping)
        and grant.get("outcome") == "spent"
    }
    if last.get("forced"):
        for gate in last.get("gates") or ():
            for standing in (gate.get("standings") or ()) if isinstance(gate, Mapping) else ():
                if isinstance(standing, Mapping) and standing.get("blocks"):
                    passed.setdefault(str(standing.get("rule")), "the landing was forced past it")
    return passed


def blocking_verdict(read: StandingsRead, passed: Mapping[str, str] | None = None) -> Verdict:
    """``guidelines.blocking_verdicts``' verdict over one read of the standings.
    ``passed`` names the rules that do not hold it here, each with why."""
    if read.failure is not None:
        return read.failure
    if read.status == "no-ruleset":
        return Verdict.na("no guidelines ruleset configured")
    if read.status == "no-pipeline":
        return Verdict.na("no pipeline is running, so no verdict is owed")
    passed = passed or {}
    found = [s for s in read.standings if s.severity == "blocker" or s.holds_any_severity]
    blocking = [s for s in found if s.blocks and s.rule not in passed]
    granted = [s for s in found if s.overridden and s.failing]
    held = {s.rule for s in found}
    kept = {
        "ruleset": read.ruleset,
        "grants": tuple((rule, why) for rule, why in read.grants.items() if rule in held),
        "overridden": tuple((s.rule, s.unpassed()) for s in granted),
    }
    detail = "; ".join([
        *(_passed_detail(s) for s in granted),
        *(f"{s.rule}: passed when the pipeline landed ({passed[s.rule]})"
          for s in found if s.blocks and s.rule in passed)])
    if blocking:
        return Verdict(
            ok=False,
            message=f"{len(blocking)} judgement guideline(s) hold the landing, lacking a "
            f"verdict that holds or failing: " + "; ".join(s.describe() for s in blocking),
            detail=detail,
            fixes=tuple(_verdict_fix(s) for s in blocking),
            # Asked of blockers alone, so a rule that warns is let through here.
            stopped=tuple(s.stopped(fix=_verdict_fix(s), holds_at_warn=s.holds_any_severity)
                          for s in blocking),
            **kept,
        )
    return Verdict(
        ok=True,
        message=f"no judgement guideline at blocker fails or lacks a verdict, of "
        f"{len(found)} owed, ruleset {read.ruleset}",
        detail=detail,
        **kept,
    )


@rule(
    "guidelines.user_rules_ruled",
    summary="A guideline only the user changes is changed with a new ruling, "
    "against the base branch's copy.",
    title="A rule of yours may change only by your ruling",
    returns=Returns.MAIN,
    events=(),
)
def _guidelines_user_rules_ruled(ctx: RuleContext) -> Verdict:
    """ADR-032 D7 ("A silent change"), DEC_ADR_032_I2.

    The ruleset in the change is compared with the base branch's copy, read
    where ``guidelines.baseline_only_shrinks`` reads the baseline's: at the
    path the base's own manifest names, at the merge base or the store's
    base. Each ``owner: user`` rule, and an ``owner: user`` layer map,
    removed, lowered, made the project's, narrowed or reworded without a new
    ``ruled``, and each exception added to one without its own new
    ``ruled``, fails it (``core/guidelines.unruled_changes``). Adding or
    widening needs nothing. N/A with no ruleset; a ruleset or a base copy
    that cannot be read fails it, as for the shrink gate.

    Each ruling carrying ``signed`` the change adds is re-verified against
    its record in the log (ADR-037 D11, DEC_ADR_037_I2,
    :func:`_unverified_signed`).
    """
    ruleset, failure = load_ruleset(ctx)
    if failure is not None:
        return Verdict.fail(
            f"the ruleset cannot be compared: {failure.message}",
            detail=failure.detail, fixes=failure.fixes,
        )
    if ruleset is None:
        return Verdict.na("no guidelines ruleset configured")
    changed = _changed_set(ctx)
    if not changed.answerable:
        return _unestablished_changed_set(changed)
    tree = change_tree(ctx)
    base = _base_point(tree, changed.base)
    if isinstance(base, Verdict):
        return base
    bases = _base_trees(ctx, tree, base[0])
    if isinstance(bases, Verdict):
        return bases
    paths = _base_guidelines_paths(ctx, bases)
    if isinstance(paths, Verdict):
        return paths
    before = None if paths is None else _base_ruleset(ctx, bases.policy, paths["ruleset"])
    if isinstance(before, Verdict):
        return before
    found = guidelines_reader.unruled_changes(before, ruleset)
    unverified = _unverified_signed(ctx, before, ruleset)
    where = bases.policy.named
    if unverified and not found:
        return Verdict.fail(
            f"{len(unverified)} signed ruling(s) the change adds do not verify: "
            + "; ".join(unverified),
            detail="A ruling carrying signed counts as the user's only while its record "
            "in the log verifies with the signer's key from the user config and its plan "
            "is this ruling's (ADR-037 D4, D11). An unverified signature is no ruling.",
            fixes=_UNVERIFIED_FIXES,
        )
    if found:
        return Verdict.fail(
            f"{len(found)} change(s) to a guideline only the user changes carry no new "
            f"ruling: " + "; ".join(found)
            + (f"; and {len(unverified)} signed ruling(s) do not verify: "
               + "; ".join(unverified) if unverified else ""),
            detail=f"compared with the base branch's ruleset, read at {where}. Only the "
            "user excepts, lowers, narrows or rewords such a rule, recorded as ruled: "
            "{by, date, reason} (ADR-032 D7).",
            fixes=(
                (
                    "take the change out of the ruleset: the command that makes such a change "
                    "asks the user, and writes the ruling with it"
                ),
                *(_UNVERIFIED_FIXES if unverified else ()),
            ),
        )
    if before is None:
        return Verdict.clean("the base branch configured no ruleset, so every rule is new")
    return Verdict.clean(
        f"every change to a guideline only the user changes carries a new ruling, "
        f"compared with the base's ruleset at {where}"
    )


_UNVERIFIED_FIXES = (
    (
        "undo the ruling, or ask the user to run the ruling command again and sign "
        "it on the oracle page, so its record is appended to the log"
    ),
    (
        "a signer missing from this machine: land the change on the machine whose "
        "user config holds the signer (invariant guidelines signer list)"
    ),
)


def _unverified_signed(
    ctx: RuleContext,
    before: guidelines_reader.Ruleset | None,
    after: guidelines_reader.Ruleset,
) -> list[str]:
    """Each signed ruling ``after`` adds over ``before`` that does not verify,
    one line each naming where it sits and why (DEC_ADR_037_I2).

    New is a ruling, compared whole, the base's ruleset holds nowhere; with
    no base every one is. Its record must be in the log beside the ruleset
    exactly once, read as a record, verify with its signer's key from the
    user config (``core/signing.verify_record``), and be this ruling's: its
    ``who`` the ruling's ``by``, its plan's entry holding the ruling
    (``core/guidelines.plan_holds_ruling``). The log and the user config are
    read only when a signed ruling is new, and either failing to read fails
    every such ruling: unverified is not ruled.
    """
    held = set() if before is None else {r for _w, r in guidelines_reader.rulings_in(before)}
    new: dict[guidelines_reader.Ruling, str] = {}
    for where, ruling in guidelines_reader.rulings_in(after):
        if ruling.signed and ruling not in held and ruling not in new:
            new[ruling] = where
    if not new:
        return []
    rel = _ruling_log_relpath(ctx) or signingstore.LOG_NAME
    try:
        log = signingstore.RulingLog(guidelines_tree(ctx) / rel).records()
        signers = home_reader.signers_of(home_reader.load_user_config())
    except InvariantError as exc:
        return [f"{where} ({ruling.signed}): {exc}" for ruling, where in new.items()]
    found: list[str] = []
    for ruling, where in new.items():
        why = _signed_ruling_fault(ruling, log, signers, rel)
        if why is not None:
            found.append(f"{where} ({ruling.signed}): {why}")
    return found


def _signed_ruling_fault(
    ruling: guidelines_reader.Ruling,
    log: signingstore.LogRecords,
    signers: Sequence[signing.Signer],
    rel: str,
) -> str | None:
    """Why one signed ruling does not verify, or ``None`` when it does."""
    lines = log.by_id.get(str(ruling.signed), ())
    if not lines:
        unread = f" ({log.unreadable} line(s) of it did not read)" if log.unreadable else ""
        return f"its record is not in {rel}{unread}"
    if len(lines) > 1:
        return f"{rel} holds its record more than once"
    try:
        record = signing.read_record(lines[0])
        signing.verify_record(record, signers)
    except signing.SigningRefused as exc:
        return str(exc)
    if record.who != ruling.by:
        return f"it is signed by {record.who!r}, not by {ruling.by!r} whom the ruling names"
    if not guidelines_reader.plan_holds_ruling(record.plan, ruling):
        return (
            "its signed plan does not hold this ruling's by, date and reason, so the "
            "record is not this ruling's"
        )
    return None


# -- the build gate (ADR-041 D1; DEC_ADR_041_I1) -------------------------------------


@rule(
    "build.passes",
    summary="Each ecosystem whose commands.build the project's configuration sets has a "
    "passing build recorded over the tree in hand.",
    title="The build must pass",
    returns=Returns.CHANGE,
    events=(),
)
def _build_passes(ctx: RuleContext) -> Verdict:
    """ADR-041 D1, DEC_ADR_041_I1.

    Armed per declared ecosystem only where a configuration level sets its
    build (``core/builds.arming``): with none armed it is N/A, naming each
    ecosystem's command and its source. Owed by any change touching the
    project's code, so N/A, by name, only when every touched path lies under
    a path a record key of the manifest holds or in the docs project. Each
    armed ecosystem is then answered from its latest build over the tree in
    hand (``core/builds.build_answer``): a red, timed-out or hazarded one
    fails, and none fails as missing with ``invariant pipeline build``.
    Block in ``standard`` and ``strict``, warn in ``loose``.

    Scheduled on a sweep cadence (ADR-041 D2, :need:`DEC_ADR_041_I3`), the
    sweep's target matrix holds the build, so a change owes none and is N/A
    naming the cadence and the last sweep, unless it touches
    ``schedule.held_paths``: such a change is judged as above.
    """
    owed = _code_change(ctx, "build")
    if isinstance(owed, Verdict):
        return owed
    if _scheduled(ctx, "build.passes"):
        # `_code_change` has already refused a changed set it could not read.
        held, _unanswerable = _held_paths_touched(ctx)
        if not held:
            return Verdict.na(
                f"the build is on the sweep cadence ({_cadence_phrase(ctx)}), "
                f"{_last_swept(ctx)}: the targets matrix builds on every sweep, and the "
                f"change touches no path under {_HELD_PATHS_KEY}"
            )
    armed, tree, _touched = owed
    runs = ctx.evidence(builds_reader.BUILD_RUNS) or []
    runs = runs if isinstance(runs, list) else []
    signature = git.tree_signature(tree)
    answers = [(eco, builds_reader.build_answer(runs, eco, signature)) for eco in armed]
    bad = [(eco, answer) for eco, answer in answers if answer.outcome != "pass"]
    if not bad:
        return Verdict.clean(
            "every armed build passed over the tree in hand: "
            + "; ".join(answer.note for _eco, answer in answers)
        )
    fixes = (
        (builds_reader.BUILD_FIX,) if len(armed) == 1
        else tuple(f"{builds_reader.BUILD_FIX} --ecosystem {eco}" for eco, _a in bad)
    )
    return Verdict.fail(
        f"{len(bad)} of {len(armed)} armed build(s) are red or not recorded over the "
        f"tree in hand: "
        + "; ".join(
            f"{eco} {'red' if answer.outcome == 'fail' else 'missing'} ({answer.note})"
            for eco, answer in bad
        ),
        fixes=fixes,
    )


def _last_swept(ctx: RuleContext) -> str:
    """The last sweep on the base branch, as a scheduled gate names it."""
    last = _last_sweep(ctx)
    if last.record is not None:
        return f"last swept {last.record.ran_on} (sweep {last.record.seq})"
    if not last.readable:
        return "and no sweep can be read"
    return f"no sweep recorded yet on {last.branch}"


@rule(
    "lint.clean",
    summary="Each ecosystem whose commands.lint the project's configuration sets has a "
    "lint run over the tree in hand with no finding in a file the change touches.",
    title="The changed files must pass the style check",
    returns=Returns.FILE,
    events=(),
)
def _lint_clean(ctx: RuleContext) -> Verdict:
    """ADR-041 D5, DEC_ADR_041_I2.

    Armed as a build is (``core/builds.arming(manifest, "lint")``) and N/A by
    the same code (:func:`_code_change`). Each armed ecosystem is answered
    from its latest lint run over the tree in hand (``core/lints.
    lint_answer``): a finding in a touched file fails, named by path, line
    and code; every other finding is reported in the detail, never failed;
    where no finding could be read the exit status decides; none fails as
    missing with ``invariant pipeline lint``. Block in ``standard`` and
    ``strict``, warn in ``loose``.
    """
    owed = _code_change(ctx, "lint")
    if isinstance(owed, Verdict):
        return owed
    armed, tree, touched = owed
    runs = ctx.evidence(lints_reader.LINT_RUNS) or []
    runs = runs if isinstance(runs, list) else []
    signature = git.tree_signature(tree)
    answers = [
        (eco, lints_reader.lint_answer(runs, eco, signature, set(touched))) for eco in armed
    ]
    reported = [finding for _eco, answer in answers for finding in answer.reported]
    detail = _reported_detail(reported)
    bad = [(eco, answer) for eco, answer in answers if answer.outcome != "pass"]
    if not bad:
        return Verdict.clean(
            "every armed lint is clean in the files the change touches: "
            + "; ".join(answer.note for _eco, answer in answers),
            detail=detail,
        )
    fixes = (
        (lints_reader.LINT_FIX,) if len(armed) == 1
        else tuple(f"{lints_reader.LINT_FIX} --ecosystem {eco}" for eco, _a in bad)
    )
    return Verdict.fail(
        f"{len(bad)} of {len(armed)} armed lint(s) are red or not recorded over the "
        f"tree in hand: "
        + "; ".join(
            f"{eco} {'red' if answer.outcome == 'fail' else 'missing'} ({answer.note})"
            for eco, answer in bad
        ),
        detail=detail,
        fixes=fixes,
    )


#: How many reported findings the lint gate's detail names before counting.
_REPORTED_SHOWN = 20


def _reported_detail(reported: list[Mapping[str, Any]]) -> str:
    """The findings outside the change, named and never failed (ADR-041 D5)."""
    if not reported:
        return ""
    shown = ", ".join(lints_reader.finding_text(f) for f in reported[:_REPORTED_SHOWN])
    more = len(reported) - _REPORTED_SHOWN
    return (
        f"reported, not failed ({len(reported)} in files the change does not touch): "
        + shown + (f" and {more} more" if more > 0 else "")
    )


def _code_change(ctx: RuleContext, name: str) -> Verdict | tuple[list[str], Path, list[str]]:
    """Whether a change owes the ``name`` command's run (ADR-041 D1, D5):
    the N/A that ``build.passes`` and ``lint.clean`` share, else the armed
    ecosystems, the change's tree and the paths it touches.

    N/A, naming why, when no ecosystem's ``commands.<name>`` is armed
    (``core/builds.arming``), when the change touches nothing, and when every
    touched path lies outside the project's code (:func:`_outside_code`). An
    unestablished changed set fails, as for ``docs.updated``.
    """
    rows = builds_reader.arming(ctx.manifest, name)
    armed = [row.ecosystem for row in rows if row.armed]
    if not armed:
        return Verdict.na(builds_reader.unarmed_reason(rows, name))
    changed = _changed_set(ctx)
    if not changed.answerable:
        return _unestablished_changed_set(changed)
    tree = change_tree(ctx)
    files, gone = _changed_in_tree(ctx, changed, tree)
    touched = [*files, *gone]
    if not touched:
        return Verdict.na(f"the change touches nothing, so no {name} is owed")
    outside = _outside_code(ctx, tree)
    if all(outside(rel) for rel in touched):
        shown = ", ".join(touched[:6]) + (" ..." if len(touched) > 6 else "")
        return Verdict.na(
            "every touched file lies outside the project's code (the docs project, "
            f"the declared stores and the records), so no {name} is owed",
            detail=shown,
        )
    return armed, tree, touched


def _outside_code(ctx: RuleContext, tree: Path) -> Callable[[str], bool]:
    """Whether a project-relative path lies outside the project's code
    (ADR-041 D1): under a path a record key of the manifest holds (the docs,
    the backlog, the guidelines records, memory, reports, sweeps, the queue)
    or in the docs project's source directory. Everything else is code."""
    declared: list[Any] = []
    for keys in RECORD_PATH_KEYS.values():
        for key in keys:
            value = ctx.manifest.get(key)
            if isinstance(value, Mapping):
                declared.extend(value.values())
            elif isinstance(value, list):
                declared.extend(value)
            else:
                declared.append(value)
    roots = [canonical for _written, canonical in _declared_in_project(ctx, declared)]
    srcdir = _docs_project_relpath(ctx, tree)
    if srcdir is not None:
        roots.append(srcdir)

    def outside(rel: str) -> bool:
        return any(rel == root or rel.startswith(root.rstrip("/") + "/") for root in roots)

    return outside


# -- the plug-in removal proof (ADR-033 D3, D16, D19; DEC_ADR_033_I4) -----------------


@rule(
    "plugins.removal_proven",
    summary="Every removal run the change owes has a recorded run of its filled "
    "selector over the final tree that passed.",
    title="The build must work without each touched plug-in",
    returns=Returns.CHANGE,
    events=(),
)
def _plugins_removal_proven(ctx: RuleContext) -> Verdict:
    """ADR-033 D3 and D16, DEC_ADR_033_I4.

    The runs the change owes are ``core/guidelines.removal_owed``'s over the
    changed set, present and gone: the touched plug-ins and their transitive
    dependants, ``absent`` and ``locked``; ``empty`` for touched host source,
    SDK surface or composition root; each build profile the change adds or
    edits against the base branch's ruleset. Each is answered as a fitness
    test is (``core/findings.fitness_answer``, ADR-032 D3): the latest run of
    its filled selector over the final tree. A red one fails, and so does none,
    with the ``invariant pipeline test --selector`` line that records it. A
    run no selector fills is not owed here; ``plugins.<id>.removal-test`` holds
    that finding. N/A with no ruleset, no plugins map naming a plug-in, or the
    block paused. Block in ``standard`` and ``strict``, warn in ``loose``.
    """
    ruleset, failure = load_ruleset(ctx)
    if failure is not None:
        return Verdict.fail(
            f"the removal proof cannot be judged: {failure.message}",
            detail=failure.detail, fixes=failure.fixes,
        )
    if ruleset is None:
        return Verdict.na("no guidelines ruleset configured")
    block = ruleset.plugins
    if block is None or not block.plugins:
        return Verdict.na("the ruleset's plugins map names no plug-in, so no removal run is owed")
    if block.severity == "off":
        return Verdict.na("the plugins block is paused (severity: off)")
    changed = _changed_set(ctx)
    if not changed.answerable:
        return _unestablished_changed_set(changed)
    tree = change_tree(ctx)
    files, gone = _changed_in_tree(ctx, changed, tree)
    touched = [*files, *gone]
    edited, note = _edited_profiles(ctx, block, touched, tree, changed.base)
    owed = guidelines_reader.removal_owed(
        block, touched, sources=_source_globs(_ecosystem_adapters(ctx)),
        edited_profiles=edited,
    )
    return removal_verdict(owed, _fitness_reads(ctx, tree), note=note, block=block)


def removal_verdict(
    owed: guidelines_reader.RemovalOwed,
    answer: findings_reader.Fitness,
    *,
    note: str | None = None,
    block: guidelines_reader.PluginMap | None = None,
) -> Verdict:
    """``plugins.removal_proven``'s verdict over the owed runs, each asked of
    ``answer`` by its filled selector (DEC_ADR_033_I4)."""
    if not owed.runs:
        return Verdict.clean(
            "the change owes no removal run: it touches no plug-in, no host code and "
            "no build profile",
            detail=note or "",
        )
    why = _owed_why(owed)
    unfilled = [
        f"{run.key}: not owed, no selector fills it ("
        + (f"plugins.{run.plugin}.removal-test" if run.plugin
           else "plugins.removal_test.selector") + ")"
        for run in owed.runs if run.selector is None
    ]
    answered = [(run, answer(run.selector)) for run in owed.runs if run.selector is not None]
    detail = "; ".join(part for part in (why, *unfilled, note or "") if part)
    bad = [(run, a) for run, a in answered if a.outcome != "pass"]
    if bad:
        quoted = {run.key: shlex.quote(run.selector or "") for run, _a in bad}
        fixes = tuple(
            (f"make {run.key} pass, then record it: " if a.outcome == "fail" else "")
            + f"invariant pipeline test --selector {quoted[run.key]}"
            for run, a in bad
        )
        failed = Verdict.fail(
            f"{len(bad)} of {len(answered)} owed removal run(s) are red or not recorded "
            f"over the final tree: "
            + "; ".join(
                f"{run.key} {'red' if a.outcome == 'fail' else 'missing'} ({a.note})"
                for run, a in bad
            ),
            detail=detail,
            fixes=fixes,
        )
        only = kept_by_ruling([run for run, _a in bad], block)
        return failed if only is None else replace(failed, stopped=(
            Stopped((Against.UNMET,), fixes=fixes, plugin=Plugin(only, essential=True)),))
    if not answered:
        return Verdict.clean(
            "no owed removal run can be filled, so none is owed here", detail=detail,
        )
    return Verdict.clean(
        f"every one of {len(answered)} owed removal run(s) passed over the final tree: "
        + ", ".join(run.key for run, _a in answered),
        detail=detail,
    )


def kept_by_ruling(
    runs: Sequence[guidelines_reader.RemovalRun], block: guidelines_reader.PluginMap | None
) -> str | None:
    """The plug-in that owes all of ``runs`` only while a build may lock it, or
    ``None``: a ruling that keeps it in every build answers them all (ADR-044 D4)."""
    owing = {run.plugin for run in runs}
    plugin = block.by_id(owing.pop()) if block is not None and len(owing) == 1 else None
    if plugin is None or plugin.entitlements or plugin.essential is not None:
        return None
    locked = {guidelines_reader.LOCKED, guidelines_reader.RESOLVED}
    left_out = any(profile.plugins is not None and plugin.id not in profile.plugins
                   for profile in block.build_profiles)
    return None if left_out or not all(run.mode in locked for run in runs) else plugin.id


def _owed_why(owed: guidelines_reader.RemovalOwed) -> str:
    """What owes the runs: the touched plug-ins, their dependants, the host
    paths and the edited profiles."""
    parts = []
    if owed.touched:
        parts.append(f"touched plug-in(s) {', '.join(owed.touched)}")
    if owed.dependants:
        parts.append(f"their dependant(s) {', '.join(owed.dependants)}")
    if owed.host:
        shown = ", ".join(owed.host[:6]) + (" ..." if len(owed.host) > 6 else "")
        parts.append(f"host path(s) {shown}")
    if owed.profiles:
        parts.append(f"edited build profile(s) {', '.join(owed.profiles)}")
    return "owed for " + "; ".join(parts) if parts else ""


def _edited_profiles(
    ctx: RuleContext,
    block: guidelines_reader.PluginMap,
    touched: Iterable[str],
    tree: Path,
    base: str,
) -> tuple[tuple[str, ...], str | None]:
    """The build profiles the change adds or edits (ADR-033 D19), against the
    base branch's ruleset read where ``guidelines.user_rules_ruled`` reads it,
    asked only when the change touches the ruleset (always in a store
    project). A base copy that cannot be read makes every declared profile
    edited, said in the note: none is skipped on a read that failed."""
    if not block.build_profiles:
        return (), None
    rel = policy_relpath(ctx, ctx.manifest.get("guidelines.ruleset"))
    if not guidelines_in_store(ctx.manifest) and rel not in set(touched):
        return (), None
    before = _base_plugin_map(ctx, tree, base)
    if isinstance(before, Verdict):
        every = tuple(profile.id for profile in block.build_profiles)
        return every, (
            f"every build profile is owed, since the base branch's ruleset cannot be "
            f"read: {before.message}"
        )
    return guidelines_reader.edited_profiles(before, block), None


def _base_plugin_map(
    ctx: RuleContext, tree: Path, base: str
) -> guidelines_reader.PluginMap | Verdict | None:
    """The base branch's plugins block, ``None`` where it had none."""
    point = _base_point(tree, base)
    if isinstance(point, Verdict):
        return point
    bases = _base_trees(ctx, tree, point[0])
    if isinstance(bases, Verdict):
        return bases
    paths = _base_guidelines_paths(ctx, bases)
    if isinstance(paths, Verdict):
        return paths
    if paths is None:
        return None
    parsed = _base_ruleset(ctx, bases.policy, paths["ruleset"])
    if isinstance(parsed, Verdict):
        return parsed
    return None if parsed is None else parsed.plugins


def removal_matrix(
    manifest: Any,
) -> tuple[tuple[guidelines_reader.RemovalRun, ...] | None, str | None]:
    """The removal matrix the sweep runs (ADR-033 D16, D19; DEC_ADR_033_I4):
    every run the plugins map of the checkout in hand names, and a note.

    ``(None, None)`` where no ruleset is configured or its map names no
    plug-in; ``(None, note)`` where the ruleset does not load or the block is
    paused, the note saying why the matrix was not run.
    """
    ctx = RuleContext(manifest=manifest, cwd=Path(manifest.root))
    ruleset, failure = load_ruleset(ctx)
    if failure is not None:
        return None, f"the removal matrix was not run: {failure.message}"
    block = None if ruleset is None else ruleset.plugins
    if block is None or not block.plugins:
        return None, None
    if block.severity == "off":
        return None, "the plugins block is paused (severity: off), so the removal matrix was not run"
    return guidelines_reader.removal_matrix(block), None


#: What a stale-matrix warning adds (DEC_ADR_033_I4).
_MATRIX_ADVISORY = (
    "The removal matrix runs in the sweep where the plugins map names a plug-in "
    "(ADR-033 D16); a sweep without it holds the suite fresh, not the matrix."
)


def _stale_matrix(ctx: RuleContext, record: Any) -> str | None:
    """Why the last sweep does not hold the removal matrix fresh, or ``None``
    (DEC_ADR_033_I4): the ruleset's map names a plug-in and some removal
    selector is set, and the record carries no matrix. A ruleset that does not
    load is ``guidelines.ruleset_valid``'s to report, not this one's."""
    ruleset, failure = load_ruleset(ctx)
    block = None if failure is not None or ruleset is None else ruleset.plugins
    if block is None or not block.plugins or block.severity == "off":
        return None
    if not any(block.removal_selector_for(plugin) for plugin in block.plugins):
        return None
    if getattr(record, "removal", None) is not None:
        return None
    return (
        f"the last sweep recorded no removal matrix, though the plugins map names "
        f"{len(block.plugins)} plug-in(s)"
    )


#: What a stale target matrix adds (ADR-041 D3, D4).
_TARGETS_ADVISORY = (
    "The targets matrix runs in every sweep where the manifest declares targets "
    "(ADR-041 D3); an owed leg files nothing, so only its age says it is not built."
)

#: The fix an aged owed leg names: its runner, never invariant, decides owed.
_OWED_FIX = (
    "make the target's runner able to start the leg (it exits its owed_exit when it "
    "cannot), then sweep again"
)


def _stale_targets(ctx: RuleContext, record: Any) -> str | None:
    """Why the last sweep does not hold the target matrix, or ``None`` (ADR-041
    D3): the manifest declares targets and the record carries no ``builds``."""
    targets = ctx.manifest.targets
    if not targets or getattr(record, "builds", None) is not None:
        return None
    return (
        f"the last sweep recorded no target matrix, though the manifest declares "
        f"{len(targets)} target(s)"
    )


def _aged_legs(ctx: RuleContext, branch: str | None, cadence: int, grace: int) -> list[str]:
    """Each declared matrix's leg owed for longer than the cadence plus grace
    (ADR-041 D4), read back through the records committed on ``branch``
    (``core/sweep.owed_legs``)."""
    if not ctx.manifest.targets or not branch:
        return []
    # Read once more for every record: the last sweep was just read on this
    # branch, so git can read it, and an unreadable read holds no owed leg.
    records, _unreadable = sweep_reader.read_records(
        Path(ctx.manifest.root), branch, sweep_reader.directory_of(ctx.manifest)
    ) or ([], [])
    limit = cadence + grace
    reasons = []
    for owed in sweep_reader.owed_legs(records, branch, _today(ctx)):
        if owed.days is not None and owed.days <= limit:
            continue
        age = "an unreadable date" if owed.days is None else f"{owed.days} day(s)"
        passed = f"last passed {owed.last_pass}" if owed.last_pass else "never passed"
        reasons.append(
            f"target {owed.target}'s {owed.leg} leg has been owed since {owed.since} "
            f"({age}, past the {cadence}-day cadence plus {grace} day(s) grace); {passed}"
        )
    return reasons


def user_owned_guideline(ctx: RuleContext, guideline_id: str) -> bool:
    """Is ``guideline_id`` a guideline marked ``owner: user`` in the ruleset
    of the tree in hand (ADR-032 D7)? ``invariant override`` then asks for a
    terminal and ``--by``. ``False`` where no ruleset loads or none names it."""
    ruleset, failure = load_ruleset(ctx)
    if failure is not None or ruleset is None:
        return False
    guideline = ruleset.by_id(guideline_id)
    return guideline is not None and guideline.owner == "user"


def _passed_detail(s: verdicts_reader.Standing) -> str:
    """A rule a grant passes, named with the grant, and whether it decided."""
    told = s.describe()
    if s.failing:
        return told + "; the pipeline advance this lets through spends the grant"
    return told + "; a fail at warn never blocks, so nothing spends the grant"


def _verdict_fix(s: verdicts_reader.Standing) -> str:
    """How a blocking rule is answered: the standing's own line, a fresh
    verdict, or the code its fail cites."""
    if s.fix:
        return s.fix
    passes = (f"invariant guidelines verdict {s.rule} --status pass --note '<why>' "
              f"--cite <path> <first> <last>")
    if s.standing == verdicts_reader.CURRENT:
        return f"fix what the fail on {s.rule} cites, then answer it again: {passes}"
    return (
        f"{passes}  # or fail, or na; with the evidence the rule declares: --cite <path> "
        f"<first> <last>, --test <selector>, or --na-condition <id>"
    )


# -- test rules --------------------------------------------------------


# ``test.suite_runs`` was registered here and graded by all three profiles,
# and no machine named it and no event reached it — an enforcement level
# reported for a rule that never ran once. Both questions it asked are asked
# by ``test.all_pass`` below, which fails on no recorded run and fails on a
# clean exit that executed nothing. Retired rather than wired, because there
# is no state where "a run happened, green or not" is the useful demand: the
# red state already needs a *failing* run (``test.new_test_fails``) and every
# other state needs a passing one.


def _red_phase(ctx: RuleContext) -> tuple[str | None, str]:
    """Which state this pipeline's machine calls its proof-of-red state.

    Returns ``(phase, error)``; ``error`` non-empty means the machine could
    not be loaded and the question is unanswerable.

    The name used to be the constant ``"red"``, which is a state ``tdd`` has
    and ``bugfix`` does not — and ``bugfix`` declares this gate (BUG_030).
    A pipeline with no record at all keeps the old default: there is no
    machine to ask, and the gate is about to fail on the absent evidence
    anyway.
    """
    if not ctx.pipeline:
        return "red", ""
    try:
        machine = load_pipeline_machine(
            ctx.manifest, str(ctx.pipeline.get("methodology") or "") or None
        )
    except InvariantError as exc:
        return None, str(exc)
    return machine.red_phase or "red", ""


def _why_not_proof(run: Mapping[str, Any]) -> str:
    """Why this failing run does not prove a TEST failed, or "" if it does.

    ``passed`` is derived from the exit status, and a compile error, a signing
    failure, a missing simulator and a host crash all exit non-zero. The
    gate's name is a claim about a test, so the predicate is a parsed,
    non-zero failure count — the same distinction ``test.all_pass`` already
    draws one rule below, where a clean exit that executed nothing is refused
    (BUG_029).

    Hazards are deliberately NOT a rejection here, and the asymmetry with
    ``test.all_pass`` is the point. A hazard casts doubt on a green because
    the doubt is "tests may not have run"; against a counted, non-zero
    failure there is positive evidence that one ran and failed. Rejecting on
    a hazard would make the gate unsatisfiable in the ecosystem it was written
    for, which is the failure mode this tracker files most often.
    """
    executed = run.get("executed")
    failed = run.get("failed")
    # `executed is None` is not zero: it means this adapter does not count
    # tests, which is the generic adapter's permanent state. Holding a missing
    # adapter feature against a real run is the mistake TestResult.trustworthy
    # already documents not making.
    if executed == 0:
        return "it executed no tests"
    if failed is None:
        return "no failure count could be parsed from its output"
    if failed == 0:
        return "it exited non-zero with no test failures counted"
    return ""


@rule(
    "test.new_test_fails",
    summary="A new test failed before the fix existed.",
    title="A new test must fail first",
    returns=Returns.ONCE,
    events=(),
)
def _test_new_test_fails(ctx: RuleContext) -> Verdict:
    phase, error = _red_phase(ctx)
    if phase is None:
        return Verdict.fail(
            f"the pipeline machine could not be loaded: {error}",
            detail="Which state this methodology records its failing run in is "
            "the machine's answer to give, and an unanswerable question is not "
            "a pass.",
            fixes=("fix methodology.pipeline, or the machine file it names",),
        )
    runs = ctx.evidence("test_runs", []) or []
    red = [r for r in runs if r.get("phase") == phase]
    if not red:
        return Verdict.fail(
            "no failing run was recorded before the implementation",
            detail="A test written after the fix proves the fix compiles, not "
            "that it addresses anything. A green repro has several readings and "
            "only one of them is 'fixed'.",
            # `advance` evaluates gates; it does not run anything. Naming it
            # here sent people to the command that reads the evidence in
            # search of the command that writes it. The phase named is this
            # machine's own, so the advice stopped being a workaround that
            # teaches a session to label a run with a state it was never in.
            fixes=(
                f"invariant pipeline test --phase {phase}  # records the failing run",
            ),
        )
    failing = [r for r in red if not r.get("passed", True)]
    if not failing:
        detail = (
            "A test that passes before the change cannot be evidence for it. "
            "Either it does not reach the defect, or the defect is not there."
        )
        # A run that exited clean with expected failures on it carries the
        # recorder's reason for not reading them as red (BUG_066). Without it
        # this verdict tells a reproducer its failing test passed.
        why = [
            str(r.get("note"))
            for r in red
            if r.get("expected_failures") and r.get("note")
        ]
        if why:
            detail += " The recorder's reading: " + "; ".join(why)
        return Verdict.fail(
            f"the run recorded in the {phase} phase passed",
            detail=detail,
            fixes=("make the test fail on the reported symptom first",),
        )
    rejected = []
    for run in failing:
        reason = _why_not_proof(run)
        if not reason:
            if ctx.forbidden_agents:
                # The red proof is the work of whichever agent wrote it, the
                # bug-reproducer's in a repro session (DEC_ADR_030_D5).
                return _forbidden_model_verdict(
                    ctx, sorted(ctx.forbidden_agents),
                    "a red run is on record, but an agent of this pipeline ran on a "
                    "forbidden model",
                    "test.new_test_fails",
                )
            return Verdict.clean("a red run is on record")
        rejected.append((run, reason))
    # "Not yet proven", not "cannot be proven". A `Verdict.fail` here says the
    # gate has not passed, and a genuine red still satisfies it — so this does
    # not join the family of gates in this tracker that no correct work can
    # clear. `Verdict.na` was the other candidate and is wrong for BUG_020's
    # reason: a skip a reader cannot tell from a pass is worse than a refusal.
    return Verdict.fail(
        f"the failing run in the {phase} phase does not show a test failing",
        detail="; ".join(
            # Naming the run is the whole difference between "go find the
            # compile error" and "go hunt a second red".
            "{}: {} (exit {})".format(
                run.get("command") or "the recorded run", reason, run.get("exit_code")
            )
            for run, reason in rejected
        ),
        fixes=(
            (
                "read the run's output — a build or launch failure exits "
                "non-zero having tested nothing"
            ),
            (
                "then record a run in which a test fails: "
                f"invariant pipeline test --phase {phase}"
            ),
        ),
    )


@rule(
    "test.all_pass",
    summary="The suite is green.",
    title="The tests must pass",
    returns=Returns.CHANGE,
    events=(),
)
def _test_all_pass(ctx: RuleContext) -> Verdict:
    # On a sweep cadence (ADR-010 D1) the logic below is unchanged and only
    # the claim narrows: a red scoped run is a real red, not an under-reading,
    # so it still fails here. What moves to the sweep is "the WHOLE suite is
    # green", and a change touching a held path still owes that claim.
    #
    # Each ecosystem's last run is judged by itself (DEC_ADR_045_I3): one that
    # ran, or that owns a source or test file the change touches. So a red run
    # stands until that ecosystem's own next one, whatever ran after it.
    scheduled = _scheduled(ctx, "test.all_pass")
    declared = ctx.manifest.declared_ecosystems
    runs = suites_reader.last_tests((ctx.pipeline or {}).get("evidence") or {}, declared)
    if not runs:
        return Verdict.fail(
            "no test run recorded",
            detail="Running the suite outside the pipeline leaves no record, "
            "and this gate can only answer from the record."
            + (
                " The whole suite is on the sweep cadence, so record the "
                "suites this change affects."
                if scheduled
                else ""
            ),
            fixes=(_NEXT_RUN[scheduled],),
        )
    touched = touched_sources(ctx, tests=True) if len(declared) > 1 else {}
    failures = [
        (eco, failure)
        for eco in suites_reader.asked(declared, runs, touched)
        if (failure := (
            _untrusted_run(runs[eco], scheduled) if eco in runs
            else _suite_never_ran(eco, touched[eco], scheduled)
        )) is not None
    ]
    if failures:
        return _for_each_ecosystem(declared, failures)
    if scheduled:
        return _scheduled_suite_verdict(ctx, runs)
    return Verdict.clean("suite is green and the pass is trustworthy")


#: What records the next run of the tests: a few of them where the whole suite is on
#: the sweep's cadence, else all.
_NEXT_RUN = {True: "invariant pipeline test --selector <test>", False: "invariant pipeline test"}


def _untrusted_run(last: Mapping[str, Any], scheduled: bool) -> Verdict | None:
    """Why an ecosystem's last run is no proof that its suite is green."""
    if not last.get("passed"):
        failed = last.get("failed")
        # A failure count of None means the run failed and the count could not
        # be parsed. Rendering that as "0 failing" would read as green prose
        # attached to a red verdict.
        count = "an unknown number of" if failed is None else failed
        return Verdict.fail(
            f"the last test run failed ({count} failing)",
            detail=str(last.get("note") or "") or "",
            fixes=(f"fix the failures, then: {_NEXT_RUN[scheduled]}",),
        )
    if last.get("executed") == 0:
        return Verdict.fail(
            "the last run exited clean having executed zero tests",
            detail="A filter that matches nothing exits zero. 'The suite is "
            "green' and 'the suite did not run' are the same exit status, and "
            "only the executed count separates them.",
            fixes=("name a test that is there: invariant pipeline test --selector <test>",),
        )
    hazards = last.get("hazards") or []
    if hazards:
        return Verdict.fail(
            "the last run passed but carries a hazard that makes the pass "
            "untrustworthy",
            detail="; ".join(str(h) for h in hazards),
            fixes=(f"end the hazard it names, then: {_NEXT_RUN[scheduled]}",),
        )
    return None


def _suite_never_ran(ecosystem: str, files: list[str], scheduled: bool) -> Verdict:
    """A change to an ecosystem's files with none of its tests run: another
    ecosystem's green run says nothing about them."""
    return Verdict.fail(
        f"no test run recorded, and the change touches {len(files)} of its file(s)",
        detail=_named_paths(files),
        fixes=(
            "invariant pipeline test --selector <test>"
            if scheduled
            else f"invariant pipeline test --ecosystem {ecosystem}",
        ),
    )


def _for_each_ecosystem(
    declared: Sequence[str], verdicts: Sequence[tuple[str, Verdict]]
) -> Verdict:
    """Several ecosystems' failures as one, each naming whose it is; with one
    ecosystem declared, its own as it stands."""
    if len(declared) == 1:
        return verdicts[0][1]
    return Verdict.fail(
        "; ".join(f"{eco}: {verdict.message}" for eco, verdict in verdicts),
        detail="  ".join(f"{eco}: {verdict.detail}" for eco, verdict in verdicts if verdict.detail),
        fixes=tuple(dict.fromkeys(fix for _eco, verdict in verdicts for fix in verdict.fixes)),
    )


def _named_paths(paths: Sequence[str]) -> str:
    """The first few of ``paths``, as a verdict names them."""
    return ", ".join(paths[:6]) + (" ..." if len(paths) > 6 else "")


def _by_owner(ctx: RuleContext, paths: Iterable[str]) -> dict[str, list[str]]:
    """Project-relative ``paths`` by the declared ecosystem that owns each
    (``Adapter.owns_path``, DEC_ADR_045_I3)."""
    declared = ctx.manifest.declared_ecosystems
    adapters = {eco: get_adapter(eco) for eco in declared}
    return suites_reader.by_owner(
        paths, declared, lambda eco, path: adapters[eco].owns_path(path)
    )


def touched_sources(ctx: RuleContext, *, tests: bool = False) -> dict[str, list[str]]:
    """The source files the change touches, by the ecosystem that owns each;
    with ``tests``, its test files too.

    Positive evidence only: a file whose suffix its owner knows, and never one
    the project declares is no source. Where git cannot say what changed there
    is nothing here, and a caller judges what ran.
    """
    roots = _coverage_roots(ctx)
    changed = sorted({_relative_to_any(path, roots) for path in _changed_set(ctx).paths})
    sources, _aside = _excluded_as_declared_non_source(ctx, set(changed))
    found: dict[str, list[str]] = {}
    for eco, paths in _by_owner(ctx, changed).items():
        adapter = get_adapter(eco)
        mine = [
            rel for rel in paths
            if (tests if adapter.is_test_file(Path(rel)) is True
                else rel in sources and Path(rel).suffix in adapter.source_suffixes)
        ]
        if mine:
            found[eco] = mine
    return found


def _scheduled_suite_verdict(
    ctx: RuleContext, runs: Mapping[str, Mapping[str, Any]]
) -> Verdict:
    """Green last runs, judged as a scheduled `test.all_pass` judges them.

    Full runs say what they always said. A scoped one passes, naming the
    cadence that now holds the whole suite — unless the change touches a
    `held_paths` glob, which owes the whole suite of the ecosystem that owns it
    before merge (ADR-010 D8).
    """
    declared = ctx.manifest.declared_ecosystems
    held, unanswerable = _held_paths_touched(ctx)
    if unanswerable is not None:
        return unanswerable
    owed = [
        (eco, Verdict.fail(
            f"{len(paths)} touched path(s) under {_HELD_PATHS_KEY} owe a "
            "whole-suite run, and the last run was not one",
            detail=", ".join(paths[:6])
            + ". The project holds these paths back from the sweep cadence: a "
            "change touching one is merged only on a full run.",
            fixes=(
                _run_of("invariant pipeline test", declared, eco)
                + "  # the whole suite, which held_paths owes",
            ),
        ))
        for eco, paths in _by_owner(ctx, held).items()
        if _run_scope(runs.get(eco) or {}) != "full"
    ]
    if owed:
        return _for_each_ecosystem(declared, owed)
    if all(_run_scope(run) == "full" for run in runs.values()):
        return Verdict.clean("suite is green and the pass is trustworthy")
    return Verdict.clean(
        "the affected suites are green; the whole suite is on the sweep cadence "
        f"({_cadence_phrase(ctx)})"
    )


def _run_of(command: str, declared: Sequence[str], ecosystem: str) -> str:
    """The fix that runs ``command`` for one ecosystem's suite alone: as it
    stands where the project declares only one."""
    return f"{command} --ecosystem {ecosystem}" if len(declared) > 1 else command


@rule(
    "coverage.meets_floor",
    summary="Touched files meet the configured coverage floor.",
    title="Tests must cover the changed files",
    returns=Returns.FILE,
    events=(),
)
def _coverage_meets_floor(ctx: RuleContext) -> Verdict:
    # The floor's verdict is reached for the HELD files alone; advisory files
    # are split off on the way in and reported on the way out, so not one
    # branch of the floor below needed to learn that they exist. Every return
    # in it — the no-row block, the trust checks, the ratchet — therefore
    # applies to held files exactly as it did before the key existed.
    advisory: list[tuple[str, str]] = []
    held = _held_files_floor(ctx, advisory)
    return _with_advisory_report(ctx, held, advisory)


def _measured_again(ctx: RuleContext) -> str:
    """The line that records the next coverage run a change makes."""
    line = "invariant pipeline coverage"
    return f"{line} --selector <test>" if _scheduled(ctx, "coverage.meets_floor") else line


def _held_files_floor(ctx: RuleContext, advisory: list[tuple[str, str]]) -> Verdict:
    """The floor over every file not under `coverage_advisory_paths`.

    ``advisory`` is filled with ``(path, pattern)`` for each file split off,
    for :func:`_with_advisory_report` to name. When the split leaves nothing
    held, this returns a skip, which that function turns into the pass the
    exception grants — saying so.
    """
    floor = float(ctx.manifest.get("methodology.gates.coverage_min", 0) or 0)
    if floor <= 0:
        return Verdict.na("no coverage floor configured")
    # Each file's figure, and all that is said of the run behind it, is its
    # owner's (DEC_ADR_045_I3): a row another ecosystem's run happens to have
    # for the file is never read.
    declared = ctx.manifest.declared_ecosystems
    kept = _coverage_kept(ctx)

    # Reporters emit absolute paths; changed files are repo-relative. Comparing
    # the two spellings directly yields an empty intersection, and an empty
    # intersection would report "all files at or above the floor" — a gate
    # passing vacuously, which is worse than the blocking it replaced.
    roots = _coverage_roots(ctx)

    scope = str(ctx.manifest.get("methodology.gates.coverage_scope", "touched"))
    excluded: list[str] = []
    source_changed: set[str] = set()
    owned: dict[str, list[str]] = {}
    unmeasured: list[str] = []
    if scope == "touched":
        # The union of the three sources that can know what changed. This
        # gate is where that union was first worked out; it now lives in
        # `_changed_set`, which the two docs-first gates read too, because
        # keeping a second copy here is exactly how they came to be wrong
        # while this one was right (BUG_012).
        touched_set = _changed_set(ctx)
        changed = {_relative_to_any(path, roots) for path in touched_set.paths}
        source_changed = {p for p in changed if not _looks_like_docs(p)}
        source_changed, declared_non_source = _excluded_as_declared_non_source(
            ctx, source_changed
        )
        excluded += declared_non_source

        # A declared adapter whose coverage is not applicable (ADR-015 D1)
        # answers for the files it claims, its documents included, so a
        # change made only of them is N/A naming the adapter and its reason
        # rather than "no source file was touched". Stacked with an
        # ecosystem that has coverage, the rest is held as before.
        not_applicable = _coverage_not_applicable(ctx, changed, roots)
        if not_applicable:
            claimed = {rel for rel, _adapter in not_applicable}
            excluded += [
                f"{rel} (coverage not applicable: {adapter.id})"
                for rel, adapter in not_applicable
                if rel in source_changed
            ]
            source_changed -= claimed
            if not source_changed:
                return _not_applicable_verdict(not_applicable)

        # A POLICY about where the floor binds, asked after the claims about
        # what a path IS (above) and before any question about what was
        # measured, because an advisory file is owed no measurement at all.
        # An advisory-only change therefore never reaches the recording guard.
        source_changed, split_off = _split_advisory(ctx, source_changed)
        advisory.extend(split_off)
        if split_off and not source_changed:
            return Verdict.na("nothing held to the floor was touched")
        # On a sweep cadence a change with nothing held owes no coverage run
        # at all, source or not: the per-change floor demands nothing the
        # sweep does not hold (ADR-010 D1). The one exception is a held-path
        # list over a change nobody could establish, which keeps the
        # refusal below rather than reading "unknown" as "none touched".
        if (
            not source_changed
            and _scheduled(ctx, "coverage.meets_floor")
            and (touched_set.paths or touched_set.answerable or not _held_path_globs(ctx))
        ):
            return Verdict.na(
                "no touched source file is held to the floor; coverage.meets_floor "
                "is on the sweep cadence"
            )

        # Whether anything here is MEASURABLE is a different question from
        # whether anything was measured, and only the first is answerable
        # without a run. It is asked HERE, ahead of the recording guard,
        # because that guard used to fire first and made the N/A written for
        # this case unreachable. Everything else still queues behind the
        # guard: when nothing was recorded AND the scope cannot be
        # established, "run coverage" is the more actionable of the two
        # refusals, and it often makes the scope answerable as a side effect.
        if source_changed:
            owned = _by_owner(ctx, sorted(source_changed))
            unmeasured, _unmeasurable = _owing_a_first_run(
                ctx, {eco: files for eco, files in owned.items() if not kept[eco]["files"]}, roots
            )
            if not unmeasured and not any(kept[eco]["files"] for eco in owned):
                return _unmeasurable

    if not owned and not any(entry["files"] for entry in kept.values()):
        unmeasured = declared
    if unmeasured:
        named = f" for {', '.join(unmeasured)}" if owned and len(declared) > 1 else ""
        return Verdict.fail(
            f"no coverage was recorded{named}",
            detail="The gate reads what a coverage run measured; nothing has "
            f"measured anything{named} in this pipeline.",
            fixes=tuple(
                _run_of("invariant pipeline coverage", declared, eco) for eco in unmeasured
            ) if named else ("invariant pipeline coverage",),
        )

    # Under a sweep cadence the only files still held are under `held_paths`,
    # and they owe a FULL run: a scoped figure is the lower bound the cadence
    # exists to stop holding to the floor (ADR-010 D8).
    if scope == "touched" and source_changed and _scheduled(ctx, "coverage.meets_floor"):
        short = [
            eco for eco in owned
            if kept[eco]["files"] and _run_scope(kept[eco]["run"]) != "full"
        ]
        if short:
            held = sorted(rel for eco in short for rel in owned[eco])
            return Verdict.fail(
                f"{len(held)} touched path(s) under {_HELD_PATHS_KEY} owe a full "
                "coverage run, and the coverage on record is not one",
                detail=", ".join(held[:6])
                + ". A scoped run measures a lower bound, which is why a "
                "scheduled floor is advisory; these paths are held back from the "
                "cadence, so their figure must come from a whole-scheme run.",
                fixes=tuple(
                    _run_of("invariant pipeline coverage", declared, eco)
                    + "  # the full run held_paths owes"
                    for eco in short
                ),
            )

    rows = _owned_rows(ctx, kept, roots)
    coverage = {rel: pct for eco in owned or rows for rel, pct in rows[eco].items()}

    if scope == "touched":
        # An empty touched set used to fall through to the full measured set,
        # silently converting a touched-scope floor into a project-wide one.
        # Every legacy file below the floor then blocks a change that never
        # went near it, and the verdict names those files — so it reads as a
        # coverage failure rather than as the scoping failure it is, and the
        # author goes looking in the wrong place. "Nothing was touched" and
        # "everything was touched" are opposite answers; defaulting to the
        # second because the first could not be established is the widest
        # possible reading of the narrowest possible evidence.
        if not source_changed:
            if not touched_set.answerable:
                return Verdict.fail(
                    "the touched set could not be established",
                    detail=(
                        "Scope is 'touched', but the working tree is clean, no "
                        "file set was declared, and the branch's commits could "
                        f"not be read{f' against base {touched_set.base!r}' if touched_set.base else ' — no base recorded'}. "
                        "The gate will not answer a question it could not "
                        "scope: holding the whole project to the floor would "
                        "block on files nobody edited, and skipping the floor "
                        "would pass work it never measured."
                    ),
                    fixes=(
                        "invariant session files add <path>",
                        "or check the session's base branch is reachable",
                    ),
                )
            return Verdict.na(
                "no source file was touched; a touched-scope floor has nothing "
                "to answer for"
            )

        touched: dict[str, float] = {}
        unmatched: list[str] = []
        for eco, files in owned.items():
            for wanted in files:
                hits = {f: pct for f, pct in rows[eco].items() if _same_file(wanted, f)}
                if hits:
                    touched.update(hits)
                else:
                    unmatched.append(wanted)

        # An absent row has two causes and they are not the same fact. A file
        # the run never measured is exactly what this gate exists to catch. A
        # file with nothing to measure — a bare protocol, an enum of cases, a
        # file this change DELETED — can never earn a row, so demanding one is
        # a gate no test can clear, and a gate no test can clear is one people
        # route around. Only the second is set aside, only on positive
        # evidence, and every file set aside is NAMED below.
        # Extended, not rebound. This used to assign over `excluded`, which
        # was harmless only because nothing had been added to it yet — and
        # stopped being harmless the moment a declared non-source path was
        # (see above). A set-aside that vanishes from the verdict is the
        # vacuous green this rule spends most of its length preventing.
        newly_excluded, unmatched = _explain_absent_rows(ctx, unmatched, roots)
        excluded.extend(newly_excluded)
        set_aside = _excluded_detail(excluded)

        if not touched and unmatched:
            return Verdict.fail(
                "coverage was measured, but none of it covers the changed files",
                detail=(
                    f"{len(coverage)} file(s) measured, "
                    f"{len(source_changed)} changed, no overlap. Usually a "
                    f"path-spelling mismatch between the coverage reporter "
                    f"and git. Reporting this as a pass would be the gate "
                    f"approving a measurement of something else."
                    + (f"  {set_aside}" if set_aside else "")
                ),
                fixes=("check the coverage command covers the changed target",),
            )

        # A partial intersection is the dangerous middle. Left unreported,
        # the gate answers for the files it happened to match and stays
        # silent about the ones it could not — which reads as a pass for
        # all of them. Not knowing is a different answer from knowing it
        # is fine, and this is where that distinction has teeth.
        if unmatched:
            return Verdict.fail(
                f"{len(unmatched)} changed source file(s) have no coverage row",
                detail=(
                    ", ".join(unmatched[:6])
                    + ". Either they are outside the measured target, or the "
                    "path spellings still disagree. The gate cannot answer "
                    "for a file it did not find, and answering anyway for "
                    "the rest would report a pass it has not established."
                    + (f"  {set_aside}" if set_aside else "")
                ),
                fixes=(
                    "check these files are in the coverage target",
                    "or check the reporter and git spell the path the same way",
                    "or teach the ecosystem adapter to answer for this file type",
                ),
            )

        # Held out of the FLOOR, never out of the MEASUREMENT, and only after
        # the no-row check above has already run. Both orderings matter. A
        # file set aside here still had to produce a row, so suppressing a
        # path from the reporter cannot buy a pass through this door — the
        # guard that catches a path-spelling mismatch stays exactly as sharp.
        # And the number is kept and reported alongside the exclusion, so a
        # suite that quietly stops executing is still legible in the verdict
        # rather than disappearing from it.
        #
        # Two kinds of exclusion, and they are different claims. A glob is a
        # POLICY the manifest states out loud ("test targets are not held to
        # the production floor"). A comment-only diff is a FACT about this
        # change: it altered no executable line in that file, so the file's
        # coverage is not something this change can be asked to answer for.
        # Neither one forgives a file that got worse — a diff that touches
        # code is judged on the number, whatever its path.
        touched, policy_aside = _excluded_by_manifest_globs(ctx, touched)
        touched, comment_aside = _excluded_as_comment_only(ctx, touched, roots)
        excluded.extend(policy_aside)
        excluded.extend(comment_aside)
        set_aside = _excluded_detail(excluded)

        if not touched:
            return Verdict.na(
                "every touched source file has nothing a coverage run could "
                "measure",
                detail=set_aside,
            )
        coverage = touched
    else:
        # The wider scopes hold every measured row, so the split is over
        # rows: an advisory row is reported, never held.
        coverage, split_off = _split_advisory(ctx, coverage)
        advisory.extend(split_off)
        if split_off and not coverage:
            return Verdict.na("no measured file is held to the floor")

    # How the measurement was obtained, carried into the verdict. A clean pass
    # measured on a run with a live hazard is not the same claim as one
    # measured on a clean run, and a reader cannot tell them apart afterwards
    # unless the verdict says so.
    runs = [(eco, kept[eco]["run"]) for eco in _by_owner(ctx, coverage)]

    # A measurement that can only read LOW may be annotated: it blocks work
    # that was fine, which is visible and self-correcting, because being
    # blocked is what sends someone to look. A measurement that can read HIGH
    # must block: it passes work that was never covered, silently, and nobody
    # goes to look. Same evidence, opposite handling, because the two failures
    # are not symmetrical.
    overstating = _hazards_of(runs, "overstating_hazards")
    if overstating:
        return Verdict.fail(
            "the coverage measurement cannot be trusted upward",
            detail=(
                "Live on the measuring run: "
                + ", ".join(overstating)
                + ". These can make coverage read HIGHER than reality, so a "
                "pass here would be the gate approving work it has no evidence "
                "about. A hazard that can only understate is annotated instead."
            ),
            fixes=(f"end the hazard it names, then: {_measured_again(ctx)}",),
        )

    caveats = []
    if hazards := _hazards_of(runs, "hazards"):
        caveats.append("hazards on the measuring run: " + ", ".join(hazards))
    caveats += [
        (f"{eco} was " if len(declared) > 1 else "")
        + f"measured on a run where {run.get('failed', '?')} test(s) failed"
        for eco, run in runs
        if run.get("suite_passed") is False
    ]
    suffix = ("  (" + "; ".join(caveats) + ")") if caveats else ""

    below = {f: pct for f, pct in coverage.items() if float(pct) < floor}

    # The ratchet, asked LAST and only of what the floor already rejected.
    # Position is the whole of its safety. Everything above still applies in
    # full: a file with no coverage row never reaches here, so a recorded
    # baseline cannot buy a pass for a path the reporter stopped emitting, and
    # a file at or above the floor is never measured against a record at all.
    #
    # The floor is right for new code and wrong for old, and a single gate
    # cannot be both without being told which is which. A file months below
    # the floor blocks a two-line, fully covered, net-negative edit — so the
    # gate refuses exactly the change that improves it, and the only ways past
    # are to close a gap that was never this change's or to route around the
    # gate. A recorded number is the project saying out loud which shortfalls
    # it has already accounted for; nothing else relaxes, and the record may
    # only ever be met or beaten.
    baseline, unreadable = _coverage_baseline(ctx)
    if unreadable is not None:
        return unreadable
    below, ratcheted, regressed = _ratcheted_against_baseline(below, baseline, floor)

    # Whatever the floor decides, the gate reports what it declined to hold to
    # the floor. A pass that quietly narrowed its own scope is the vacuous
    # green this gate exists to prevent, and the narrowing is only reviewable
    # if it is written down where the verdict is read.
    aside = _excluded_detail(excluded)
    ratchet_aside = _ratchet_detail(ratcheted)
    if ratchet_aside:
        aside = f"{aside}  {ratchet_aside}" if aside else ratchet_aside

    if regressed:
        return Verdict.fail(
            f"{len(regressed)} file(s) fell below a recorded coverage baseline",
            detail=", ".join(regressed[:6])
            + ". This is the ratchet, not the floor: the shortfall itself is "
            "already accounted for, but a recorded number may only be met or "
            "beaten. Restore what the change removed — or, if the number is "
            "honestly lower because a repaired test stopped overstating it, "
            "lower the recorded baseline in the same commit, where the reason "
            "is reviewable."
            + (f"  {aside}" if aside else ""),
            fixes=(f"add tests until it covers what it did, then: {_measured_again(ctx)}",),
        )

    if not below:
        held = len(coverage) - len(ratcheted)
        # Never "all N at or above the floor" when some of them are not. A
        # ratcheted file is a pass this gate GRANTED, not a number it read.
        return Verdict.clean(
            f"all {held} file(s) at or above {floor:g}%{suffix}"
            if not ratcheted
            else (
                f"{held} file(s) at or above {floor:g}%, {len(ratcheted)} below "
                f"it and at or above a recorded baseline{suffix}"
            ),
            detail=aside,
        )
    listed = ", ".join(f"{f} {pct:g}%" for f, pct in sorted(below.items())[:6])
    return Verdict.fail(
        f"{len(below)} file(s) below the {floor:g}% floor",
        detail=listed
        + ". Coverage is a floor, not proof — repairing an inert test can lower "
        "it while making the suite more honest, so read a drop before acting "
        "on it."
        + (f"  {aside}" if aside else ""),
        fixes=(f"add tests for the uncovered branches, then: {_measured_again(ctx)}",),
    )


# -- the sweep cadence -------------------------------------------------


@rule(
    "sweep.no_full_run",
    summary="Under a sweep cadence, a change does not run the whole suite or "
    "whole-scheme coverage.",
    title="One change may not start the full test run",
    returns=Returns.STEP,
    events=("pre-tool-use",),
)
def _sweep_no_full_run(ctx: RuleContext) -> Verdict:
    """A full run on a change, where the project moved full runs to a sweep.

    Two surfaces, one rule (ADR-010 D5). The CLI names its own run in
    ``ctx.extra["full_run"]`` — ``pipeline test`` or ``pipeline coverage``
    with no ``--selector`` is the configured whole-suite or whole-scheme
    command by construction, so that surface is exact for every host and for
    none. The hook reads a shell call, and fires only where the project's own
    template leads the call and the ecosystem adapter answers ``"full"`` for
    what follows; any doubt is no verdict, because a false "full" refuses a
    legitimate scoped run and a missed one only costs time.
    """
    scheduled = ctx.manifest.scheduled_gates()
    if not scheduled:
        return Verdict.na("no sweep cadence is configured")
    kind = ctx.extra.get("full_run")
    if kind is None:
        command = ctx.tool_input.get("command")
        if not isinstance(command, str) or not command.strip():
            return Verdict.na("not screened: this call is not a shell command")
        kind = full_run_in(ctx, command)
        if kind is None:
            return Verdict.na(
                "not a full run of the configured suite, or not one this "
                "ecosystem's adapter can tell is full"
            )
    # A whole-scheme coverage run runs the whole suite too, so it is caught
    # when either gate is on the cadence.
    if kind == "test" and "test.all_pass" not in scheduled:
        return Verdict.na("test.all_pass is not on the sweep cadence")

    held, _unanswerable = _held_paths_touched(ctx) if ctx.session else ([], None)
    if held:
        return Verdict.clean(
            f"a full run is owed: this change touches {len(held)} path(s) under "
            f"{_HELD_PATHS_KEY}",
            detail=", ".join(held[:6]),
        )
    what = "whole-scheme coverage" if kind == "coverage" else "whole-suite"
    scoped = (
        "invariant pipeline coverage --selector <test>"
        if kind == "coverage"
        else "invariant pipeline test --selector <test>"
    )
    return Verdict.fail(
        f"a {what} run on a change: {', '.join(sorted(scheduled))} "
        f"{'is' if len(scheduled) == 1 else 'are'} on the sweep cadence "
        f"({_cadence_phrase(ctx)})",
        detail="This project moved whole-suite and whole-scheme evidence to a "
        "scheduled sweep; a change records the suites it affects, and the "
        "sweep runs everything and files what broke.",
        fixes=(scoped,),
    )


@rule(
    "sweep.fresh",
    summary="Under a sweep cadence, the last committed sweep is no older than "
    "the cadence plus its grace.",
    title="The last full test run must be recent",
    returns=Returns.CHANGE,
    events=(),
)
def _sweep_fresh(ctx: RuleContext) -> Verdict:
    """How old the evidence holding the scheduled gates is (ADR-010 D6).

    Injected beside every scheduled gate (``core/machines``) and evaluated in
    ``invariant check``. It warns, and only warns: the manifest refuses a
    level that would stop work (D3 item 5), because a sweep that ran late
    leaves a change exactly as safe as one that ran on time, and a machine off
    over a weekend must not block every session. The record is read from the
    base branch's commits, never the working tree, so the answer is the same
    in every worktree and on every clone that holds the branch (D9).
    """
    cadence, grace = sweep_reader.cadence_of(ctx.manifest)
    if cadence is None:
        return Verdict.na("no sweep cadence is configured")
    last = _last_sweep(ctx)
    limit = f"the {cadence}-day cadence plus {grace} day(s) grace"
    fixes = (
        (
            f"invariant sweep run  # from the main checkout, on "
            f"{last.branch or 'the base branch'}; or schedule it (cron, a LaunchAgent, CI)"
        ),
    )
    advisory = (
        "sweep.fresh only warns. The scheduled gates are held by the sweep, so "
        "until one runs nothing has checked the whole suite since the last."
    )
    detail = _unreadable_records(last)
    if not last.readable:
        where = repr(last.branch) if last.branch else "a detached HEAD with no session base"
        return Verdict.fail(
            f"no sweep can be read: git could not read {where}",
            detail=" ".join(p for p in (advisory, detail) if p),
            fixes=fixes,
        )
    record = last.record
    if record is None:
        return Verdict.fail(
            f"no sweep recorded on {last.branch}",
            detail=" ".join(p for p in (advisory, detail) if p),
            fixes=fixes,
        )
    age = sweep_reader.age_days(record.ran_on, _today(ctx))
    which = f"sweep {record.seq} at {record.head[:12]}, {record.ran_on}"
    if age is None:
        return Verdict.fail(
            f"the last sweep on {last.branch} has a date that cannot be read "
            f"({record.ran_on!r}; {which}), so it is not fresh",
            detail=" ".join(p for p in (advisory, detail) if p),
            fixes=fixes,
        )
    if sweep_reader.overdue(age, cadence_days=cadence, grace_days=grace):
        return Verdict.fail(
            f"the last sweep on {last.branch} is {age} day(s) old ({which}), "
            f"past {limit}",
            detail=" ".join(p for p in (advisory, detail) if p),
            fixes=fixes,
        )
    stale = _stale_matrix(ctx, record)
    untargeted = _stale_targets(ctx, record)
    aged = _aged_legs(ctx, last.branch, cadence, grace)
    unswept = _unswept_suites(ctx, record)
    reasons = [r for r in (stale, untargeted, *aged, *unswept) if r]
    if reasons:
        advisories = (
            _MATRIX_ADVISORY if stale else "",
            _TARGETS_ADVISORY if untargeted or aged else "",
            _UNSWEPT_ADVISORY if unswept else "",
            detail,
        )
        return Verdict.fail(
            "; ".join(reasons) + f" ({which})",
            detail=" ".join(p for p in advisories if p),
            fixes=fixes + (_OWED_FIX,) if aged else fixes,
        )
    return Verdict.clean(
        f"the last sweep on {last.branch} is {age} day(s) old ({which}), within {limit}",
        detail=detail,
    )


_UNSWEPT_ADVISORY = (
    "The sweep runs every declared ecosystem's suite; one it could not start "
    "files nothing, so only this says that nothing checks it."
)


def _unswept_suites(ctx: RuleContext, record: sweep_reader.SweepRecord) -> list[str]:
    """Each declared ecosystem whose suite the last sweep did not run, with the
    reason (DEC_ADR_045_I3). With one declared there is none: a sweep that
    could not run its suite left no record."""
    declared = ctx.manifest.declared_ecosystems
    if len(declared) == 1:
        return []
    return [
        f"the last sweep did not run {eco}'s suite: {why}"
        for eco, why in sweep_reader.without_a_run(record, declared).items()
    ]


def _today(ctx: RuleContext):
    """The date ages are read against: ``extra["today"]`` when a caller pins it."""
    return ctx.extra.get("today") or sweep_reader.utc_today()


def _sweep_branch(ctx: RuleContext) -> str | None:
    """The branch whose sweeps hold this change: the session's base, else HEAD's.

    A session is judged against its BASE, where the sweep commits its records,
    not its own branch, which no sweep ever runs on. With no session (a
    scheduler, ``invariant check`` in the main checkout) the checked-out
    branch is the answer.
    """
    base = str((ctx.session or {}).get("base") or "")
    return base or git.current_branch(Path(ctx.manifest.root))


def _last_sweep(ctx: RuleContext) -> sweep_reader.LastSweep:
    return sweep_reader.last_on(
        Path(ctx.manifest.root), _sweep_branch(ctx), sweep_reader.directory_of(ctx.manifest),
        primary=ctx.manifest.primary_ecosystem,
    )


def _unreadable_records(last: sweep_reader.LastSweep) -> str:
    if not last.unreadable:
        return ""
    return (
        f"{len(last.unreadable)} committed record(s) could not be read and were "
        f"skipped: {', '.join(last.unreadable[:6])}."
    )


def sweep_cadence_summary(ctx: RuleContext) -> str:
    """``doctor``'s informational row: the cadence, its gates, and the last sweep.

    One wording for the reader that asks, in the spirit of
    :func:`coverage_advisory_exception`. Informational, never failing: a
    missing or stale sweep is ``sweep.fresh``'s warning, and a ``doctor`` red
    for it would be red on every project the week it adopts a cadence.
    """
    cadence, grace = sweep_reader.cadence_of(ctx.manifest)
    if cadence is None:
        return "none configured"
    gates = ", ".join(sorted(ctx.manifest.scheduled_gates()))
    held = _held_path_globs(ctx)
    parts = [f"every {cadence} day(s) + {grace} grace; scheduled: {gates}"]
    if held:
        parts.append(f"held_paths: {', '.join(held)}")
    verdict = _sweep_fresh(ctx)
    parts.append(("" if verdict.ok else "STALE: ") + verdict.message)
    return "; ".join(parts)


#: A leading ``NAME=value`` on a shell command: an environment assignment for
#: the command after it, never the command itself.
_ENV_ASSIGNMENT = re.compile(r"[A-Za-z_][A-Za-z0-9_]*=")


def full_run_in(ctx: RuleContext, command: str) -> str | None:
    """``"coverage"`` or ``"test"`` when the shell command runs that template in full.

    Public because ``pipeline run`` asks it about the command it is given.
    Each segment between shell separators is tried, leading ``VAR=value``
    assignments dropped. A template is matched as a token prefix, a template
    token carrying a ``{placeholder}`` matching any one token; the coverage
    template is tried first because the test template is usually a prefix of
    it. What follows the template is the adapter's to judge — the adapter of
    the ecosystem whose template it is, each declared ecosystem being asked
    about its own (ADR-013 D5).
    """
    tokens = _shell_words(command)
    if not tokens:
        return None
    ecosystems = [(eco, get_adapter(eco)) for eco in ctx.manifest.declared_ecosystems]
    segment: list[str] = []
    for token in [*tokens, ";"]:
        if token not in _SHELL_SEPARATORS:
            segment.append(token)
            continue
        while segment and _ENV_ASSIGNMENT.match(segment[0]):
            segment = segment[1:]
        for eco, adapter in ecosystems:
            for key in ("coverage", "test"):
                template = _shell_words(ctx.manifest.command_template(key, eco) or "")
                extra = _after_template(template, segment)
                if extra is not None and adapter.test_scope_of(extra) == "full":
                    return key
        segment = []
    return None


def _shell_words(command: str) -> list[str]:
    """A shell command as words, with ``;``, ``|`` and ``&&`` split off.

    `_shell_tokens` keeps ``start;`` as one word, which is right for the
    commit readers and wrong here, where the separators are what divide one
    command from the next. Nothing when the command cannot be read as words.
    """
    lexer = shlex.shlex(command, posix=True, punctuation_chars=True)
    lexer.whitespace_split = True
    try:
        return list(lexer)
    except ValueError:  # unbalanced quotes: nothing here is reliable
        return []


def _after_template(template: list[str], tokens: list[str]) -> list[str] | None:
    """What follows ``template`` in ``tokens``, or ``None`` if it does not lead them."""
    if not template or len(tokens) < len(template):
        return None
    for want, got in zip(template, tokens):
        if "{" in want and "}" in want:
            continue
        if want != got:
            return None
    return tokens[len(template):]


# -- privacy rule ------------------------------------------------------


@rule(
    "privacy.clean",
    summary="No personal or operational data in what is being written down.",
    title="No personal data may be written down",
    returns=Returns.HISTORY,
    events=("pre-tool-use",),
)
def _privacy_clean(ctx: RuleContext) -> Verdict:
    if not ctx.manifest.get("privacy.enabled", True):
        return Verdict.na("privacy scanning disabled")
    scanner = PrivacyScanner.from_manifest(ctx.manifest)
    scope = set(ctx.manifest.get("privacy.scope") or [])

    findings = []
    # Tracked separately from the findings: "nothing was in scope" and
    # "everything in scope was clean" are different facts, and reporting the
    # first as the second is how a gate comes to look green while inert.
    scanned: list[str] = []
    # Something the gate deliberately did NOT read, on a call where it read
    # something else. Carried onto the verdict rather than dropped, because a
    # PASS that names one route and stays silent about the route it abstained
    # on is the shape of defect this rule keeps producing (BUG_001, BUG_020).
    notes: list[str] = []

    if ctx.is_edit:
        target = ctx.target_path
        content = _edit_content(ctx.tool_input)
        # A store path is spelled against the store and read with the
        # store's own privacy block (ADR-014 D8): the repository's scope names
        # no path there, so an edit into a store doc used to pass unread.
        edit_store = _store_root_for(ctx, target) if target is not None and content else None
        if edit_store is not None:
            screen, refusal = _store_screen(edit_store, storescan.screen_now)
            if refusal is not None:
                return refusal
            rel = _rel(_absolute(ctx, target), edit_store)
            if screen is None:
                notes.append(_STORE_RELAXED_NOTE)
            elif screen.covers(rel):
                scanned.append(str(target))
                findings.extend(screen.scan(rel, content))
        elif target is not None and content and _in_privacy_scope(ctx, target, scope):
            scanned.append(str(target))
            findings.extend(scanner.scan_text(content, path=target))

    command = str(ctx.tool_input.get("command", "")) if ctx.tool_name == "Bash" else ""
    committing = _is_git_commit(command)

    # WHICH repository the commit is being made in. `-C` and its relatives
    # move it, and until BUG_048 nothing downstream of `_is_git_commit` asked
    # — so the gate read `ctx.cwd`'s index and vouched for a commit landing
    # somewhere else. Resolved before either half runs, because both halves
    # spell a path against it: the index the staged blobs come from, and the
    # directory a relative `-F` message file is read from.
    commit_cwd, redirection = (
        _git_command_cwd(command, ctx.cwd) if committing else (ctx.cwd, None)
    )
    if redirection:
        return Verdict.fail(
            "the repository this commit is made in could not be resolved",
            detail=redirection
            + " A verdict naming the option it will not follow is the honest "
            "floor here; a clean scan of the wrong tree is not.",
            fixes=("commit from that repository's own directory",),
        )
    # A tree this project does not own. Privacy scope is spelled
    # project-relative (`_in_privacy_scope`), so it describes no path in
    # there: scanning would report a scan of nothing. This abstains rather
    # than refusing for the reason `_is_outside_project` exists at all — a
    # rule that blocks work in an unrelated checkout is one a project turns
    # off, and turning it off turns it off for the project it was meant to
    # govern. The abstention is stated on the verdict, so it is not a silent
    # pass either.
    # A commit made in a store (`git -C <store> commit`, or one typed in the
    # store) is screened with the store's own privacy block, its paths spelled
    # against the store (ADR-014 D8): it is not foreign, whichever project's
    # store it is.
    commit_store = _store_root_for(ctx, commit_cwd) if committing else None
    store_tree = (git.toplevel(commit_cwd) or commit_store) if commit_store else None
    store_screen = None
    if store_tree is not None:
        store_screen, refusal = _store_screen(store_tree, storescan.screen_staged)
        if refusal is not None:
            return refusal
        if store_screen is None:
            notes.append(_STORE_RELAXED_NOTE)
    foreign = committing and commit_store is None and _is_outside_project(ctx, commit_cwd)

    # A transition hands this rule an EMPTY payload: no tool name, no edit, no
    # command to be a commit. `privacy.clean` is named as an exit gate by six
    # machines and every one of its routes needed a payload it does not have
    # there, so as a review-boundary gate it screened nothing at all
    # (BUG_047). What the boundary is actually about is the work this session
    # would put into its base branch.
    if not ctx.payload:
        reviewable, refusal = _review_boundary_content_in_scope(ctx, scope)
        if refusal is not None:
            return refusal
        for path, text in reviewable:
            scanned.append(path)
            findings.extend(scanner.scan_text(text, path=Path(path)))
        if getattr(ctx.manifest, "store", None) is not None:
            landed, screen, refusal = _store_leg_content_in_scope(ctx)
            if refusal is not None:
                return refusal
            if screen is None:
                notes.append(_STORE_RELAXED_NOTE)
            for path, rel, text in landed:
                scanned.append(path)
                findings.extend(screen.scan(rel, text))

    # A store commit's message is read with the store's block whatever the
    # repository's scope says, and not at all while its relaxation holds.
    if ("commit_messages" in scope) if store_tree is None else store_screen is not None:
        carried = _CommitMessage(text=ctx.extra.get("commit_message") or "")
        if not carried.text and ctx.tool_name == "Bash":
            carried = _extract_commit_message(command, cwd=commit_cwd, shell_cwd=ctx.cwd)
        if carried.problem:
            # Fail closed, per the do-not-relax convention every other
            # unanswerable question here follows (AUD-07/08): a message this
            # gate is configured to scan and cannot read is not a clean one.
            return Verdict.fail(
                "the commit message could not be scanned",
                detail=carried.problem,
                fixes=carried.fixes,
            )
        if carried.text or carried.others or carried.trailers:
            scanned.append("commit message")
        # The host's declared trailer is let through in the trailer block on
        # the store route as on the repository's (ADR-024 D5).
        reader = store_screen if store_screen is not None else scanner
        for text in (carried.text, *carried.others):
            if text:
                findings.extend(reader.scan_message(text, ctx.host_attribution_trailers))
        for trailer in carried.trailers:
            # A --trailer value is a line git adds to the trailer block. It is
            # read as any line is, and never admitted as the host's trailer.
            findings.extend(reader.scan_message(trailer))

    if store_tree is not None:
        if store_screen is not None:
            staged = storescan.scan_staged(store_tree, store_screen)
            if staged.problem:
                return Verdict.fail(
                    "the staged content could not be scanned",
                    detail=staged.problem,
                    fixes=(
                        "run `invariant privacy scan <path>` over what is staged, then commit",
                    ),
                )
            scanned.extend(staged.scanned)
            findings.extend(found for _where, found in staged.findings)
    elif foreign:
        notes.append(
            f"The staged content was not screened: this commit is made in "
            f"{commit_cwd}, a repository outside this project, and privacy "
            f"scope names paths of this one."
        )
    elif committing or ctx.extra.get("committing"):
        staged, problem = _staged_content_in_scope(ctx, scope, commit_cwd)
        if problem:
            return Verdict.fail(
                "the staged content could not be scanned",
                detail=problem,
                fixes=(
                    (
                        "run `invariant privacy scan <path>` over what is "
                        "staged, then commit"
                    ),
                ),
            )
        for path, text in staged:
            scanned.append(path)
            findings.extend(scanner.scan_text(text, path=Path(path)))

    aside = " ".join(notes)
    if not scanned:
        return Verdict.na(
            _privacy_screened_nothing(ctx, committing=committing, foreign=foreign),
            detail=aside,
        )
    if not findings:
        return Verdict.clean(
            f"scanned {', '.join(scanned)}: no matches", detail=aside
        )

    shown = "; ".join(f.describe() for f in findings[:6])
    fixes = (
        "describe by characteristics rather than identity",
        "resolve operational identifiers at runtime instead of writing them down",
    )
    failed = Verdict.fail(
        f"{len(findings)} personal-data match(es) in content being written down",
        detail=shown
        + ". Matches are shown redacted on purpose: a report that quotes what "
        "it found is a second copy of it."
        + (f" {aside}" if aside else ""),
        fixes=fixes,
    )
    # A note beside the text settles it only where there is a file to hold one:
    # in a commit's message there is none.
    return replace(failed, stopped=(Stopped(
        (Against.NEW,), fixes=fixes, markable=all(f.path is not None for f in findings),
        places=tuple(dict.fromkeys(
            Place(str(f.path), f.line) for f in findings if f.path is not None))),))


# -- memory rules ------------------------------------------------------
#
# All four hang off ``stop`` and nothing else. They were bound to no event and
# named by no machine gate, so no code path reached them: instrumenting the
# whole suite found them only ever skipping, which made them the four
# counterexamples to the README's promise that a gate is a function with a
# fixture proving it fails on a known-positive input (AUD-14).
#
# ``stop`` is where they belong rather than a pipeline gate. Memory hygiene is
# a property of a knowledge store that every session shares, not of the change
# under review — holding a merge hostage to a stale index in a file the branch
# never touched would be a gate answering about someone else's work. Turn end
# is when drift is worth naming and cheap to fix.


@rule(
    "memory.schema_valid",
    summary="Every memory file parses.",
    title="Every note must be readable",
    returns=Returns.STEP,
    events=("stop",),
)
def _memory_schema_valid(ctx: RuleContext) -> Verdict:
    return _memory_check(ctx, "schema")


@rule(
    "memory.index_current",
    summary="The memory index matches the directory.",
    title="The list of notes must be complete",
    returns=Returns.STEP,
    events=("stop",),
)
def _memory_index_current(ctx: RuleContext) -> Verdict:
    return _memory_check(ctx, "index")


@rule(
    "memory.no_dead_links",
    summary="Every memory link resolves.",
    title="Every link in a note must lead somewhere",
    returns=Returns.STEP,
    events=("stop",),
)
def _memory_no_dead_links(ctx: RuleContext) -> Verdict:
    return _memory_check(ctx, "links")


@rule(
    "memory.no_duplicates",
    summary="No two memories cover the same fact.",
    title="No note may stand twice",
    returns=Returns.STEP,
    events=("stop",),
)
def _memory_no_duplicates(ctx: RuleContext) -> Verdict:
    return _memory_check(ctx, "duplicates")


def _memory_check(ctx: RuleContext, aspect: str) -> Verdict:
    if ctx.payload.get("stop_hook_active"):
        return Verdict.na("already raised this turn")
    if not ctx.manifest.get("memory.managed", True):
        return Verdict.na("memory is not managed by this library")
    from ..domains.memorystore import MemoryStore  # local: avoids a cycle

    store = MemoryStore.from_manifest(ctx.manifest)
    if not store.root.exists():
        return Verdict.na("no memory directory")
    report = store.check()
    problems = getattr(report, aspect)
    if not problems:
        return Verdict.clean(f"{aspect}: clean ({report.count} memories)")
    return Verdict.fail(
        f"{aspect}: {len(problems)} problem(s)",
        detail="; ".join(problems[:6]),
        fixes=(("invariant memory index",) if aspect == "index"
               else ("mend each note it names, then: invariant memory check",)),
    )


# -- work-item rules ---------------------------------------------------


@rule(
    "item.bug_reproduced_before_fix",
    summary="A bug is proven real before it is fixed.",
    title="A bug must be proven before it is fixed",
    returns=Returns.ONCE,
    events=(),
)
def _bug_reproduced_before_fix(ctx: RuleContext) -> Verdict:
    item = ctx.extra.get("item")
    if not item or item.get("type") != "bug":
        return Verdict.na("not a bug transition")
    target = ctx.extra.get("target_status")
    if target != "fixed":
        return Verdict.na()
    history = [h.get("to") for h in item.get("history", [])]
    if "reproduced" in history or item.get("status") == "reproduced":
        return Verdict.clean("a reproduction is on record")
    return Verdict.fail(
        "this bug has never been reproduced",
        detail="A fix for an unreproduced defect proves nothing: a red test "
        "proves your mechanism is real, never that it is the one that was "
        "reported. Without one, neither claim is available.",
        fixes=("invariant item transition <id> reproduced",),
    )


@rule(
    "item.residue_matches_status",
    summary="A 'done' item does not still owe work.",
    title="A finished item may owe nothing",
    returns=Returns.ONCE,
    events=(),
)
def _residue_matches_status(ctx: RuleContext) -> Verdict:
    item = ctx.extra.get("item")
    if not item:
        return Verdict.na()
    target = ctx.extra.get("target_status") or item.get("status")
    residue = [r for r in (item.get("residue") or []) if r]
    if target in {"closed", "done"} and residue:
        return Verdict.fail(
            f"status {target!r} but {len(residue)} item(s) still owed",
            detail="; ".join(residue[:4])
            + ". Prose and status must agree on what was proven; a close that "
            "hides an owed leg claims more than was demonstrated.",
            fixes=(
                "invariant item residue <id> --clear <text>",
                "transition to 'verified' instead and keep the residue visible",
            ),
        )
    return Verdict.clean("status and residue agree")


@rule(
    "item.history_matches_status",
    summary="An item's status is explained by its own recorded history.",
    title="How an item stands must follow from its history",
    returns=Returns.STEP,
    events=("stop",),
)
def _history_matches_status(ctx: RuleContext) -> Verdict:
    """Drift detection over a store no gate can sit in front of.

    The item store is data, and data is exempt from session isolation — a
    deliberate decision, and the right one: every session touches the backlog,
    and routing it through a branch produces conflicts with no review value.
    But the exemption has a cost the FSM cannot pay for. ``filed -> fixed`` is
    an edge the bug machine does not have, and ``item.bug_reproduced_before_fix``
    blocks it; both are enforced only for callers who go through the CLI.
    Seven bugs in this library's own backlog reached ``fixed`` with
    ``history: []``, by writing the file (AUD-10). The machine was never asked,
    so it never refused, and nothing was recorded as having been skipped.

    A gate cannot close that — there is no transition to attach it to. What can
    is re-deriving the status from the history and reporting the ones that
    disagree, which is the same shape as the memory domain's index check: not
    "you may not do this" but "this store no longer says what it means".

    A ``forced`` entry is not drift. An override went through the machine, was
    refused, and recorded a written reason; flagging it would report the audit
    trail working as if it were the failure.

    A field row (``item set``, DEC_ADR_023_D2) names no ``to`` and is not
    walked: it records a field, never a status.
    """
    if ctx.payload.get("stop_hook_active"):
        return Verdict.na("already raised this turn")

    try:
        items = backend_for(ctx.manifest).load_all()
    except (InvariantError, OSError) as exc:
        return Verdict.na(f"the item store could not be read: {exc}")
    if not items:
        return Verdict.na("no work items")

    machines: dict[str, Any] = {}
    problems: list[str] = []
    checked = 0
    for item in items:
        if item.type not in machines:
            # A project may keep other kinds of entry in the same store. This
            # rule can only speak for the types it has a machine for, and a
            # missing machine is that answer rather than a finding.
            try:
                machines[item.type] = load_item_machine(item.type, ctx.manifest)
            except (InvariantError, OSError):
                machines[item.type] = None
        machine = machines[item.type]
        if machine is None:
            continue
        checked += 1
        problems.extend(_history_problems(item, machine))

    if not checked:
        return Verdict.na("no items of a type this library has a machine for")
    if not problems:
        return Verdict.clean(f"{checked} item(s): every status is explained")
    return Verdict.fail(
        f"{len(problems)} item(s) hold a status their history does not explain",
        detail="; ".join(problems[:6]),
        fixes=(
            "invariant item show <id>   # read what the record actually says",
            "record the missing transitions, or correct the status to what was proven",
        ),
    )


def _history_problems(item, machine) -> list[str]:
    """Walk the recorded history and report where it stops explaining status."""
    at = machine.initial
    for entry in item.history or []:
        target = str(entry.get("to") or "")
        if not target:
            continue
        source = str(entry.get("from") or at)
        if entry.get("forced"):
            at = target
            continue
        if source != at:
            return [f"{item.id}: history resumes at {source!r} after {at!r}"]
        if not machine.can(source, target):
            unknown = (
                f"{item.id}: history records the edge {source} -> {target}, "
                f"which the {machine.id} machine does not have"
            )
            return [unknown]
        at = target
    if at != item.status:
        if not item.history:
            unrecorded = (
                f"{item.id}: status {item.status!r} with no recorded history "
                f"(the machine starts at {machine.initial!r})"
            )
            return [unrecorded]
        if not any(entry.get("to") for entry in item.history):
            # Field rows only (`item set`, DEC_ADR_023_D2): they name no `to`,
            # so no status was ever recorded, which is what to say.
            unrecorded = (
                f"{item.id}: status {item.status!r} with no recorded transition "
                f"(its history holds field changes only; the machine starts at "
                f"{machine.initial!r})"
            )
            return [unrecorded]
        return [f"{item.id}: status {item.status!r} but its history ends at {at!r}"]
    return []


# -- helpers -----------------------------------------------------------


@dataclass(frozen=True)
class _ChangedSet:
    """What this change touched, and whether that could be established at all.

    ``answerable`` is the part that cannot be inferred from ``paths``. An
    empty set means "nothing was touched" only when something was in a
    position to say so; otherwise it means "nobody could tell", and the two
    demand opposite handling. A caller reading the second as the first turns
    an unanswerable query into an open gate — see ``git.branch_files``.
    """

    paths: tuple[Path, ...]
    answerable: bool
    base: str


#: The legs a session's changed set is read from (ADR-014 D5, D9). The
#: repository leg is the record's own worktree, branch and base; the store
#: leg is the commits inside the session's docs-lock spans.
REPO_LEG = "repo"
STORE_LEG = "store"


def _changed_set(ctx: RuleContext, leg: str = REPO_LEG) -> _ChangedSet:
    """Every path this change touched on one leg (ADR-014 D9).

    The repository leg is the default and every gate's reading before
    stores existed; the store leg is :func:`_store_leg`'s, its paths
    absolute in the store's main checkout. Which gate reads which leg is D9:
    the docs gates read the doc leg, privacy reads every leg, and coverage,
    tests and guideline selection read the repository leg.
    """
    if leg == STORE_LEG:
        store = _store_leg(ctx)
        paths = {change.path for change in store.changes}
        return _ChangedSet(
            paths=tuple(sorted(paths, key=str)), answerable=store.answerable, base=""
        )
    if leg != REPO_LEG:
        raise ValueError(f"no leg named {leg!r}; the legs are {REPO_LEG} and {STORE_LEG}")
    return _repo_changed_set(ctx)


@dataclass(frozen=True)
class _StoreChange:
    """One store path a span of the session's docs lock covers (ADR-014 D9).

    ``committed`` is whether it changed in the store's commits across the
    span; an uncommitted change is a held unit's dirty path. ``start`` is the
    span's ``acquired_at_sha``, against which a file new in the span is told.
    """

    path: Path
    rel: str
    unit: str
    lease: str
    start: str
    committed: bool


@dataclass(frozen=True)
class _StoreLeg:
    """The session's store leg: what its docs-lock spans changed, or why that
    cannot be said."""

    root: Path | None
    changes: tuple[_StoreChange, ...] = ()
    answerable: bool = True
    problem: str | None = None


def _store_spans(session: Mapping | None) -> list[Mapping]:
    """Every docs-lock span on the session's store leg, open or closed."""
    spans: list[Mapping] = []
    for leg in (session or {}).get("legs") or []:
        if isinstance(leg, Mapping) and leg.get("kind") == STORE_LEG:
            spans.extend(s for s in leg.get("lock_spans") or [] if isinstance(s, Mapping))
    return spans


def _store_leg(ctx: RuleContext) -> _StoreLeg:
    """The commits inside the session's lock spans, and what a held unit carries.

    D9: for each span, the store's diff from its ``acquired_at_sha`` to its
    ``released_at_sha`` (the store's HEAD while it is still open), kept to the
    span's unit; plus, for a unit still held, its uncommitted paths. Units
    never overlap and only the holder writes one, so the commits a span
    covers are the session's (DEC_ADR_014_I4A). An in-repo project,
    and a session with no span, has an empty leg, which is an answer. A span
    git cannot read makes the leg unanswerable, never empty.
    """
    store = getattr(ctx.manifest, "store", None)
    if store is None:
        return _StoreLeg(None)
    root = Path(store.root)
    spans = _store_spans(ctx.session)
    if not spans:
        return _StoreLeg(root)
    try:
        config = doclock.read_config(root)
    except ManifestError as exc:
        return _StoreLeg(root, answerable=False, problem=str(exc))
    head = git.resolve_commit(root, "HEAD")
    dirty: list[str] | None = None
    changes: list[_StoreChange] = []
    for span in spans:
        unit, lease = str(span.get("unit") or ""), str(span.get("lease") or "")
        start = str(span.get("acquired_at_sha") or "")
        held = not span.get("released_at")
        end = head if held else str(span.get("released_at_sha") or "")
        if not start or not end:
            return _StoreLeg(
                root, answerable=False,
                problem=f"the span of {unit} names no store commit to read from",
            )
        names = [] if start == end else git.diff_names(root, start, end)
        if names is None:
            return _StoreLeg(
                root, answerable=False,
                problem=f"the store's commits across the span of {unit} "
                f"({start[:12]}..{end[:12]}) cannot be read",
            )
        for rel in names:
            if doclock.in_unit(rel, unit, config):
                changes.append(_StoreChange(root / rel, rel, unit, lease, start, True))
        if held:
            if dirty is None:
                dirty = git.dirty_paths(root)
                if dirty is None:
                    return _StoreLeg(
                        root, answerable=False,
                        problem="the store's uncommitted changes cannot be read",
                    )
            for rel in dirty:
                if doclock.in_unit(rel, unit, config):
                    changes.append(_StoreChange(root / rel, rel, unit, lease, start, False))
    return _StoreLeg(root, tuple(changes))


@dataclass(frozen=True)
class _StoreSinceStart:
    """The store paths changed since the session started, store-relative, or
    that git could not say (DEC_ADR_014_B142)."""

    paths: tuple[str, ...] = ()
    answerable: bool = True


def _store_started_at(session: Mapping | None) -> str:
    """The store's HEAD when the session started, or ``""`` when not recorded."""
    for leg in (session or {}).get("legs") or []:
        if isinstance(leg, Mapping) and leg.get("kind") == STORE_LEG:
            return str(leg.get("started_at_sha") or "")
    return ""


def _store_since_start(ctx: RuleContext) -> _StoreSinceStart:
    """Every store path the session's change touched, as guideline selection
    reads it (DEC_ADR_014_B142, user ruling 2026-11-21).

    The store's commits from the store leg's ``started_at_sha`` to its HEAD,
    plus the store's uncommitted changes, spelled store-relative: the spelling
    the store's configuration and its ruleset use for a record kept there. A
    session with no ``started_at_sha`` (started before it was recorded) reads
    what is still the session's: its docs-lock spans' paths and the
    uncommitted changes. Empty for an in-repo project; unanswerable when git
    cannot read the store.
    """
    store = getattr(ctx.manifest, "store", None)
    if store is None:
        return _StoreSinceStart()
    root = Path(store.root)
    start = _store_started_at(ctx.session)
    if start:
        head = git.resolve_commit(root, "HEAD")
        committed = [] if head == start else git.diff_names(root, start, head or "")
    else:
        leg = _store_leg(ctx)
        committed = [change.rel for change in leg.changes] if leg.answerable else None
    dirty = git.dirty_paths(root)
    if committed is None or dirty is None:
        return _StoreSinceStart(answerable=False)
    return _StoreSinceStart(paths=tuple(sorted({*committed, *dirty})))


def _repo_changed_set(ctx: RuleContext) -> _ChangedSet:
    """Every path this change touched, from the three sources that can know.

    Three, because each one alone goes empty in a state the others survive:

    - the working tree and the index answer for work in progress, and a
      commit empties both — so at an END-OF-PHASE gate, where the work is
      committed by construction, this source alone always says "nothing";
    - the branch's own commits answer for exactly that state, and answer
      ``None`` when there is no base, an unknown ref, or an unreadable
      repository;
    - the session's DECLARED file set answers only for sessions that declare
      one, which is a habit a project acquires rather than has — and is the
      only carrier left when ``branch_files`` returns ``None``.

    This union lived only inside ``coverage.meets_floor`` while
    ``docs.updated`` and ``docs.diagrams_current`` read the working tree
    alone, so the two docs-first gates went inert on every committed tree —
    BUG_012. The insight was not missing, it was unpropagated; sharing one
    implementation is what stops a fourth rule asking the question a fourth
    way.

    The base is read WITHOUT the ``or "master"`` fallback that
    ``session.work_would_be_stranded`` applies to the same field, and that
    difference is deliberate rather than an oversight — see the comment at
    that rule.
    """
    declared = [Path(p) for p in (ctx.session or {}).get("files") or []]
    base = str((ctx.session or {}).get("base") or "")
    # Which tip carries the work is not always HEAD. `session merge` runs from
    # the MAIN checkout, where HEAD is the base itself, so `base...HEAD` is
    # empty and — being a list rather than None — reads as the answer "nothing
    # changed" rather than as a question that could not be asked. Every gate
    # sharing this union then screens nothing at exactly the boundary that
    # publishes the work. Name the branch when we are not standing on it.
    committed = git.branch_files(ctx.cwd, base, _work_tip(ctx))
    seen: dict[str, Path] = {}
    for path in [*git.changed_files(ctx.cwd), *(committed or []), *declared]:
        seen[str(path)] = Path(path)
    return _ChangedSet(
        paths=tuple(sorted(seen.values(), key=str)),
        # An empty union is a real answer only if some source was able to
        # give one. Both legs that can fail have failed when the commits are
        # unreadable AND nothing was declared; the working tree cannot be
        # told apart from a clean one, so it never counts as an answer here.
        answerable=committed is not None or bool(declared),
        base=base,
    )


def _unestablished_changed_set(changed: _ChangedSet) -> Verdict:
    """The verdict for "the question could not be asked".

    Never a skip. A gate that reports an unanswerable query as "nothing to
    check" is the defect BUG_012 records, reintroduced somewhere new.
    """
    return Verdict.fail(
        "the changed set could not be established",
        detail=(
            "The working tree is clean, no file set was declared, and the "
            "branch's commits could not be read"
            + (
                f" against base {changed.base!r}"
                if changed.base
                else " — no base recorded"
            )
            + ". An unanswered question is not a negative answer, and reading "
            "it as one is how this gate comes to look green while inert."
        ),
        fixes=(
            "invariant session files add <path>",
            "or check the session's base branch is reachable",
        ),
    )


def _repo_root(ctx: RuleContext) -> Path:
    """The working tree the rule is actually running against.

    Not the same thing as ``manifest.root``: a session works in a linked
    worktree, and a rule that resolves changed paths against the checkout the
    manifest was found in reads a different copy of the file than the one that
    changed. Multi-worktree is the normal case for this library, so the git
    top-level wins whenever the two disagree.
    """
    return git.toplevel(ctx.cwd) or ctx.manifest.root


def _docs_root(ctx: RuleContext) -> Path:
    """The docs directory inside the working tree the rule is running against.

    The one this run's messages name, and the one `docs.updated` resolves its
    changed paths against — both are questions about the tree in hand. Asking
    whether a RECORDED path is a doc is a different question, because that
    path was spelled by whichever tree the reader was in; use
    :func:`docs_roots` for it.
    """
    configured = ctx.manifest.path_for("docs")
    relative = _docs_relative(ctx.manifest, ctx.cwd)
    if relative is None:
        return configured  # an absolute path outside the project: use as given
    return (_repo_root(ctx) / relative).resolve()


def _docs_relative(manifest: Manifest, cwd: Path) -> Path | None:
    """``paths.docs`` spelled project-relative, or ``None`` outside the project.

    Through the shared normaliser (`core.manifest.project_relative`) rather
    than by relativising the resolved path against the manifest root alone. An
    absolute value naming the main checkout is a spelling of the same
    directory, but from inside a linked worktree the manifest root is the
    worktree, so the old test answered "outside the project" and the gate
    accepted reads of the main checkout's copy only (BUG_071, the BUG_046
    shape).
    """
    raw = manifest.get("paths.docs")
    bases: list[Path | None] = [manifest.root]
    if PurePosixPath(str(raw).strip()).is_absolute():
        bases += [git.toplevel(cwd), git.main_checkout(cwd)]
    relative = project_relative(raw, bases)
    return None if relative is None else Path(relative)


def docs_roots(manifest: Manifest, cwd: Path) -> list[Path]:
    """The docs directory in every working tree of this repository.

    One document, as many absolute spellings as the repository has trees. Which
    spelling gets RECORDED is decided by the attribution route — a read inside
    a worktree names that worktree — and which one gets ACCEPTED used to be
    decided by where the CLI happened to be standing. Those two answers are
    disjoint in the ordinary isolated-session case, which is how
    `docs.read_architecture` became a blocking gate with no legal move
    (BUG_046). Reducing both ends to the same set is the fix; widening what
    counts as evidence is not, so the set is the trees of THIS repository and
    stops there. A neighbouring checkout's `docs/architecture` is not this
    project's, however alike the two paths look.

    Takes the manifest and a directory rather than a :class:`RuleContext`, so
    the recording side in ``hosts/`` can ask the same question the reading side
    asks. Two definitions of "is this an architecture doc" is exactly the
    disjointness this fixes.
    """
    configured = manifest.path_for("docs")
    if _docs_in_store(manifest):
        # The store's main checkout holds the one copy: a store has no
        # worktree per session (ADR-014 D5), so a session reads it there.
        return [configured]
    relative = _docs_relative(manifest, cwd)
    if relative is None:
        # An absolute path outside the project: there is one copy by
        # construction, so there is nothing to spell two ways.
        return [configured]

    bases: list[Path | None] = [git.toplevel(cwd), manifest.root]
    bases += [w.path for w in git.worktrees(cwd)]
    roots: list[Path] = []
    for base in bases:
        if base is None:
            continue
        try:
            root = (Path(base) / relative).resolve()
        except OSError:  # pragma: no cover - a resolve that cannot answer
            continue
        if root not in roots:
            roots.append(root)
    return roots


def _docs_in_store(manifest: Manifest) -> bool:
    """Are the architecture docs kept in the project's store (ADR-014 D1)?"""
    records = manifest.get("records") or {}
    return getattr(manifest, "store", None) is not None and records.get("docs") == "store"


def _is_signpost(page: Path) -> bool:
    """Whether the page only says where its text is now (ADR-047 D6). It
    describes nothing, so to read or change one is neither to read nor to
    update the architecture."""
    try:
        return page.suffix == ".rst" and pages_reader.is_signpost(pagecheck.read_page(page))
    except OSError:
        return False


def _describes(page: Path, docs_root: Path) -> bool:
    """Whether ``page`` is one that says something of the architecture: under
    ``docs_root``, and no signpost."""
    return _is_within(page, docs_root) and not _is_signpost(page)


def _reads_a_doc(ctx: RuleContext, page: Path, roots: Iterable[Path]) -> bool:
    """Whether a recorded read of ``page`` was one of an architecture doc.

    A row says which page was read, never what stood on it. So a page this
    change made a signpost counts: its text was there to be read until then.
    """
    if not any(_is_within(page, root) for root in roots):
        return False
    return not _is_signpost(page) or _made_a_signpost(ctx, page)


def _made_a_signpost(ctx: RuleContext, page: Path) -> bool:
    """Whether the page at a signpost's address was none where the change began."""
    leg = _docs_leg(ctx)
    rel = project_relative(page.resolve().as_posix(), [leg.tree])
    before = (git.blob_at(leg.tree, point, rel) for point in leg.changed.get(rel, ()))
    return any(
        data is not None and not pages_reader.is_signpost(data.decode("utf-8", errors="replace"))
        for data in before
    )


def _read_path(row: Any) -> str | None:
    """The path a ``docs_read`` row names: the row itself, or its ``path``."""
    if isinstance(row, str):
        return row
    if isinstance(row, Mapping) and isinstance(row.get("path"), str):
        return row["path"]
    return None


def _session_leases(session: Mapping | None) -> set[str]:
    """Every docs-lock lease the session held a unit under: its spans' leases."""
    leases: set[str] = set()
    for leg in (session or {}).get("legs") or []:
        if not isinstance(leg, Mapping) or leg.get("kind") != "store":
            continue
        for span in leg.get("lock_spans") or []:
            if isinstance(span, Mapping) and span.get("lease"):
                leases.add(str(span["lease"]))
    return leases


def is_architecture_doc(manifest: Manifest, cwd: Path, target: Path | str) -> bool:
    """Would a read of ``target`` be evidence for ``docs.read_architecture``?

    The recording side's copy of the reading side's question, asked through the
    same helper so the two cannot drift apart.
    """
    return any(_describes(Path(target), root) for root in docs_roots(manifest, cwd))


def _is_outside_project(ctx: RuleContext, target: Path | None) -> bool:
    """True when the path belongs to a different repository entirely.

    A host runs one project's hooks for every edit in the session, including
    edits to a sibling checkout. Session and pipeline rules answer from state
    alone, so without this they refuse work in an unrelated repository and the
    only escape is to disable them — which disables them for the project they
    were meant to govern too.

    Errs toward governing: unless the path is provably in another repository,
    it is treated as in scope.
    """
    if target is None:
        return False
    try:
        absolute = Path(target).resolve()
    except OSError:
        return False

    for base in (ctx.manifest.root, git.toplevel(ctx.cwd), git.main_checkout(ctx.cwd)):
        if base is None:
            continue
        try:
            base = Path(base).resolve()
        except OSError:
            continue
        if absolute == base or base in absolute.parents:
            return False

    for worktree in git.worktrees(ctx.cwd):
        try:
            path = worktree.path.resolve()
        except OSError:
            continue
        if absolute == path or path in absolute.parents:
            return False

    return True


def is_exempt_path(manifest: Manifest, cwd: Path, target: Path | str) -> bool:
    """Is ``target`` a path the project declared exempt from session isolation?

    The isolation rules' own question, asked through the same helper by a
    caller outside a rule: `domains/session` will not count a write to the
    work-item store or to `session.exempt_paths` as a session's first edit,
    because the exemption exists precisely because such a write is not work on
    the branch (BUG_062). Two definitions of "exempt" would drift.
    """
    return _is_exempt(RuleContext(manifest=manifest, cwd=Path(cwd)), Path(target))


def _is_exempt(ctx: RuleContext, target: Path | None) -> bool:
    """Paths a project has declared exempt from session isolation.

    Configuration and knowledge files are the motivating case: they are data
    rather than code, they are edited by every session, and routing them
    through a branch produces conflicts with no review value.
    """
    if target is None:
        return False
    patterns = [
        canonical
        for _written, canonical in _declared_in_project(
            ctx, ctx.manifest.get("session.exempt_paths") or []
        )
    ]

    # The work-item store is exempt for the same stated reason as config and
    # memory: it is data every session touches, and routing it through a branch
    # produces conflicts with no review value. It is not in the default list
    # because its path is configurable — the library knows where it put it, so
    # it adds it here rather than asking every project to repeat it.
    #
    # A project that wants backlog edits reviewed can say so with
    # items.exempt: false.
    if ctx.manifest.get("items.exempt", True):
        patterns.extend(_store_patterns(ctx, ctx.manifest.get("items.path")))

    # The report store, for the same reason and by the same mechanism (ADR-002
    # D4). The write scope is "the state root and the stores the manifest
    # declares", so a declared store is writable by construction rather than by
    # being added to a list of exceptions — the alternative turns a crisp
    # guarantee into an enumeration that grows on every feature.
    #
    # The report is a GENERATED artifact besides: a session that regenerates it
    # is running a command, not authoring code, and blocking that would make
    # the isolation rule refuse the one edit it has no review value over.
    patterns.extend(_store_patterns(ctx, ctx.manifest.get("paths.reports")))

    # The sweep records (ADR-010 D9): a declared store the engine commits to
    # from the main checkout, by the same mechanism and for the same reason.
    patterns.extend(_store_patterns(ctx, ctx.manifest.get("paths.sweeps")))

    if not patterns:
        return False

    for rel in _project_relative_forms(ctx, target):
        if any(fnmatch.fnmatch(rel, pattern) for pattern in patterns):
            return True
    return False


def _store_patterns(ctx: RuleContext, declared: Any) -> list[str]:
    """The exempt patterns a declared store contributes: itself and its tree."""
    return [
        pattern
        for _written, canonical in _declared_in_project(ctx, [declared])
        for pattern in (canonical, f"{canonical}/**")
    ]


def _declared_in_project(
    ctx: RuleContext, values: Iterable[Any]
) -> list[tuple[str, str]]:
    """``(as written, canonical)`` for every declared path inside the project.

    The one place a rule turns a manifest path into something it can compare
    with a target's project-relative spelling, through the one normaliser,
    `core.manifest.project_relative`. A declaration compared as written
    matched nothing whenever it was spelled ``./x``, ``x//y`` or with a
    climbing ``..`` — the exemption it declared was simply off (BUG_071).

    The written form rides along so a verdict can name the pattern the way
    the project wrote it. Entries naming nothing inside the project — an
    absolute path under no checkout, a ``..`` that climbs out, the root itself
    — are dropped: they cannot exempt or scope a path outside the project, and
    the root would otherwise widen to every file in it. The checkouts an
    absolute value is spelled against are the bases `_project_relative_forms`
    spells targets against, asked only when an absolute value is present.
    """
    bases: list[Path | None] | None = None
    declared: list[tuple[str, str]] = []
    for value in values:
        if value is None:
            continue
        written = str(value)
        if bases is None and PurePosixPath(written.strip()).is_absolute():
            bases = [ctx.manifest.root, git.toplevel(ctx.cwd), git.main_checkout(ctx.cwd)]
        canonical = project_relative(written, bases or ())
        if canonical is None or canonical == ".":
            continue
        declared.append((written, canonical))
    return declared


def _coverage_roots(ctx: RuleContext) -> list[Path]:
    """Every root a measured path could be relative to, best first.

    An isolated session has TWO. State lives in the main checkout, because
    worktrees share one ``.git``, while compilation happens in the session's
    worktree — so the absolute paths a coverage tool emits carry the WORKTREE
    prefix, and the rule evaluating them may well be running from the main
    checkout, because that is where hooks run from. Stripping only the root the
    rule happens to see removes nothing, the relative form never appears, and
    the intersection is empty for a reason that has nothing to do with
    coverage. The session record names its own worktree, which is the one fact
    here that does not depend on who is asking.
    """
    roots: list[Path] = []
    worktree = (ctx.session or {}).get("worktree")
    if worktree:
        roots.append(Path(worktree))
    roots.append(_repo_root(ctx))
    roots.append(ctx.manifest.root)
    return roots


def _coverage_kept(ctx: RuleContext) -> dict[str, dict[str, Any]]:
    """Every declared ecosystem's coverage as ``{files, run}``, both empty for
    one that has none on record (``core/suites``)."""
    declared = ctx.manifest.declared_ecosystems
    kept = suites_reader.coverage_by_ecosystem(
        (ctx.pipeline or {}).get("evidence") or {}, declared
    )
    return {eco: kept.get(eco) or suites_reader.coverage_entry({}, {}) for eco in declared}


def _owned_rows(
    ctx: RuleContext, kept: Mapping[str, Mapping[str, Any]], roots: list[Path]
) -> dict[str, dict[str, float]]:
    """Each ecosystem's measured rows of the files it owns, spelled from the
    project's root."""
    rows: dict[str, dict[str, float]] = {}
    for eco, entry in kept.items():
        measured = {_relative_to_any(path, roots): pct for path, pct in entry["files"].items()}
        mine = _by_owner(ctx, measured).get(eco, ())
        rows[eco] = {rel: measured[rel] for rel in mine}
    return rows


def _hazards_of(runs: Iterable[tuple[str, Mapping[str, Any]]], key: str) -> list[str]:
    """The hazards ``key`` names on any of ``runs``, each once."""
    return list(dict.fromkeys(str(h) for _eco, run in runs for h in run.get(key) or ()))


def _owing_a_first_run(
    ctx: RuleContext, unrecorded: Mapping[str, list[str]], roots: list[Path]
) -> tuple[list[str], Verdict]:
    """The ecosystems with nothing on record and a touched file a run could
    measure, and the N/A for a change where no touched file could ever carry a
    coverage row. ``unrecorded`` is each such ecosystem's touched files.

    Answers the one question about an unmeasured change that does not need a
    measurement. ``coverage.meets_floor`` already declines to hold a file to
    the floor when something positively says the file cannot produce a row —
    deleted by this change, outside the reporter's configured scope, a test
    file, free of executable lines, or not text at all. That verdict simply
    sat behind the
    "no coverage was recorded" guard, so a change touching only such files
    could never reach it.

    The demand that created was not merely redundant, it was destructive.
    ``invariant pipeline coverage`` takes no selector, so the only way to
    satisfy the guard is a whole-scheme run; a coverage run is recorded as a
    TEST run; and on a project whose suite is not green that banks a failing
    entry and flips ``test.all_pass`` from green to red — all to produce
    numbers the rule then discards, having excluded every one of those files
    from the floor anyway. A gate whose only remedy destroys a passing gate is
    not strict, it is a gate people route around.

    An ecosystem owes a run the moment ONE file could have had a row, so the
    ordinary "you forgot to run coverage" refusal is untouched. Only positive
    evidence unlocks the skip; every "cannot tell" keeps blocking, exactly as
    :func:`_explain_absent_rows` already decides for the measured path.
    """
    owing: list[str] = []
    set_aside: list[str] = []
    for eco, files in unrecorded.items():
        explained, still_owed = _explain_absent_rows(ctx, sorted(files), roots)
        set_aside += explained
        if still_owed:
            owing.append(eco)
    return owing, Verdict.na(
        "no touched source file is one a coverage run could measure",
        detail=_excluded_detail(set_aside),
    )


def _coverage_not_applicable(
    ctx: RuleContext, changed: set[str], roots: list[Path]
) -> list[tuple[str, Adapter]]:
    """Each changed path a declared adapter without coverage claims, with it.

    Sorted by path. A path is claimed when the adapter claims it in any root
    the change can be read in: a claim is positive evidence, and the roots
    are where the change's tree is.
    """
    adapters = [a for a in _ecosystem_adapters(ctx) if not a.coverage_applicable]
    if not adapters:
        return []
    bases = [Path(root) for root in roots]
    found: list[tuple[str, Adapter]] = []
    for rel in sorted(changed):
        for adapter in adapters:
            if any(adapter.claims(Path(rel), base) for base in bases):
                found.append((rel, adapter))
                break
    return found


def _not_applicable_verdict(not_applicable: list[tuple[str, Adapter]]) -> Verdict:
    """N/A naming each adapter that declared coverage not applicable, its
    reason, and the files."""
    adapters = list(dict.fromkeys(adapter for _rel, adapter in not_applicable))
    reasons = "; ".join(
        f"the {adapter.id} adapter declares coverage not applicable, because "
        f"{adapter.coverage_reason}"
        for adapter in adapters
    )
    return Verdict.na(reasons, detail=", ".join(rel for rel, _adapter in not_applicable))


def _explain_absent_rows(
    ctx: RuleContext, missing: list[str], roots: list[Path]
) -> tuple[list[str], list[str]]:
    """Split "no row could exist" from "no row was produced".

    Returns ``(excluded, unexplained)``. Only the first is set aside, and only
    where something positively says so: git reporting the path deleted, an
    adapter reporting the file carries no executable lines, or the file's own
    bytes proving it is not text at all. Everything else —
    including every "cannot tell" — stays in the second list and keeps
    blocking, because the two mistakes are not symmetrical. Calling a live
    file inert passes unmeasured code silently; calling an inert file live
    costs a spurious block, which is visible and sends someone to look.
    """
    if not missing:
        return [], []

    # Deletions are read from the SESSION's worktree when it records one, for
    # the same reason `_coverage_roots` prefers it: the commits that removed
    # the file are on the session's branch, and the rule itself may well be
    # running from the main checkout, where that branch is not checked out.
    base = str((ctx.session or {}).get("base") or "")
    deleted = git.deleted_files(_session_worktree(ctx) or ctx.cwd, base) or []
    deleted_forms = [_relative_to_any(path, roots) for path in deleted]
    adapters = _ecosystem_adapters(ctx)

    # Absence has to be judged in the tree the CHANGE produced, and that is not
    # any of `roots`. The MAIN checkout still carries a file the session branch
    # deleted right up until the merge lands, so `_first_existing` below finds
    # that stale copy, `located` is not None, and the deletion branch is never
    # reached — a change whose whole point is REMOVING a file could not clear
    # this gate, which is exactly the "gate no test can clear" the caller's own
    # comment warns about. Judging absence in the session worktree fixes it
    # while keeping the soundness `git.deleted_files` asks of every caller: its
    # commit leg also reports a path deleted and later RESTORED, and such a path
    # is present here, so it stays unexplained rather than being set aside.
    change_root = _session_worktree(ctx)

    excluded: list[str] = []
    unexplained: list[str] = []
    for rel in missing:
        # Asked FIRST, because the question it settles is not "where is this
        # file" but "did this change remove it", and only the second can be
        # answered once another root still holds a copy.
        if (
            change_root is not None
            and not (change_root / rel).exists()
            and any(_same_file(rel, form) for form in deleted_forms)
        ):
            excluded.append(f"{rel} (deleted by this change)")
            continue
        # A DIRECTORY is positive evidence, not an absence. `session files add`
        # accepts a path ending in `/`, so a declared bundle reaches the
        # changed set as a bare directory path — and `_first_existing` asks
        # `is_file()`, which made it indistinguishable from a misspelt file:
        # absent, undeletable, unexplainable, blocking forever. No coverage
        # reporter names a directory in a row, and the files inside one reach
        # this gate on their own through git, so setting it aside loses no
        # coverage of anything.
        directory = _first_existing_dir(rel, roots)
        if directory is not None:
            excluded.append(f"{rel} (a directory; a coverage row names a file)")
            continue
        located = _first_existing(rel, roots)
        if located is None:
            # Absence alone proves nothing — a misspelt path is absent too.
            # Git has to say the change removed it.
            if any(_same_file(rel, form) for form in deleted_forms):
                excluded.append(f"{rel} (deleted by this change)")
            else:
                unexplained.append(rel)
            continue
        root, found = located
        # Asked before the per-file question because it answers a different
        # one: not "has this file anything to measure" but "was the reporter
        # ever pointed at it". A test file answers YES to the first and NO to
        # the second, which is why the first alone could not settle BUG_019 —
        # and why overriding `carries_executable_code` to say a test file has
        # no code would have been a lie told to relax a gate.
        if _outside_measured_scope(adapters, root, found):
            excluded.append(f"{rel} (outside the coverage reporter's configured scope)")
        # The conventional half of the same question, for a project whose
        # coverage configuration the adapter could not read: a test file is
        # what measures, not what is measured, and the usual configuration is
        # defined never to produce a row for one. Asked on the repo-relative
        # spelling, not on `found`: the directory convention is what carries
        # the answer, and an absolute path can pick up a stray `tests`
        # component from somewhere above the project root.
        elif _is_test_file(adapters, Path(rel)) is True:
            excluded.append(f"{rel} (a test file; not what a coverage floor measures)")
        # Both spellings, because the question has two halves that need
        # different ones: the Swift reader OPENS `found`, while the
        # directory convention is a statement about the project's own
        # layout and must be read from `rel`. Handing over only the
        # absolute path let an ancestor above the repository root decide
        # (BUG_042) — the same hazard the comment above guards
        # `_is_test_file` against, one question over.
        elif _carries_executable_code(adapters, found, Path(rel)) is False:
            excluded.append(f"{rel} (no executable lines to measure)")
        # Asked last, so an adapter that HAS an opinion about the file always
        # answers first. This one is the fact no adapter is positioned to
        # state: both hooks above are keyed on a language suffix and return
        # `None` for anything that is not source, so a committed asset — a
        # golden PNG from a snapshot suite is the case that surfaced it — was
        # unanswerable by every branch and blocked forever, with no test
        # anybody could write to clear it. Bytes that are not text carry no
        # executable lines in any ecosystem, which is the same shape of
        # positive evidence the branches above demand rather than a relaxation
        # of what they demand.
        elif _is_binary_file(found):
            excluded.append(f"{rel} (a binary file; no executable lines to measure)")
        else:
            unexplained.append(rel)
    return excluded, unexplained


def _excluded_as_test_code(
    ctx: RuleContext, source_changed: set[str]
) -> tuple[set[str], list[str]]:
    """Hold out the paths a declared ecosystem's adapter claims as test code.

    Asked of the project-relative spelling, for the reason the coverage gate
    gives: the directory convention is a fact about the project's layout, and
    an absolute path can pick up a stray ``tests`` component from above the
    root. Only ``True`` holds a path out — an adapter with no opinion leaves
    it source, so a project declaring no ecosystem loses nothing.
    """
    adapters = _ecosystem_adapters(ctx)
    if not adapters:
        return source_changed, []
    kept: set[str] = set()
    excluded: list[str] = []
    for rel in sorted(source_changed):
        if _is_test_file(adapters, Path(rel)) is True:
            excluded.append(
                f"{rel} (a test file; the suite, not the architecture it measures)"
            )
        else:
            kept.add(rel)
    return kept, excluded


def _excluded_as_declared_non_source(
    ctx: RuleContext, source_changed: set[str]
) -> tuple[set[str], list[str]]:
    """Hold out paths the project has declared are not source code at all.

    A different question from `coverage_exclude`, and the two are not
    interchangeable — which is the whole reason this key exists.
    `coverage_exclude` means "measured, but not held to the floor", and it is
    applied AFTER the missing-row check deliberately, so that suppressing a
    path from the reporter cannot buy a pass through that door. Nothing in the
    manifest could say the earlier thing: "this path is not code, and no run
    in this project could ever produce a row for it". A consuming project
    versioning design bundles beside the code they specify had a blocking gate
    with no local fix and no work that could clear it, which is the family this
    library treats as an engine defect rather than as a configuration problem.

    Held out HERE, where the built-in documentation suffixes are held out, and
    not among the exclusions further down. The distinction is the same one
    `_explain_absent_rows` draws: this is a claim about what the path IS, which
    belongs before the gate starts asking what was measured about it.

    Every held-out path is NAMED in the verdict, with the pattern that spent
    it. An exclusion nobody can see is indistinguishable from a gate that did
    not run, and this one is a project's own policy rather than a fact the
    engine established — so the reader is owed both halves.
    """
    patterns = _declared_in_project(
        ctx, ctx.manifest.get("methodology.gates.non_source") or []
    )
    if not patterns:
        return source_changed, []

    kept: set[str] = set()
    excluded: list[str] = []
    for rel in sorted(source_changed):
        matched = _first_matching_glob(rel, patterns)
        if matched is None:
            kept.add(rel)
        else:
            excluded.append(f"{rel} (non_source {matched!r})")
    return kept, excluded


def _excluded_by_manifest_globs(
    ctx: RuleContext, touched: dict[str, float]
) -> tuple[dict[str, float], list[str]]:
    """Hold the manifest's `coverage_exclude` paths out of the floor.

    A POLICY, not a measurement, and the split is the point: the manifest says
    out loud which paths this project has decided not to hold to a production
    floor, and the verdict repeats it back with the number still attached. The
    alternative this replaces is a rule that quietly knows about test
    directories, which is the same decision taken by nobody and reviewable
    nowhere.

    The number rides along in the exclusion text on purpose. A path dropped
    from a floor is still measured, and a suite that stops executing shows up
    as a collapsing percentage next to its own exemption instead of vanishing
    from the verdict entirely.
    """
    patterns = _declared_in_project(
        ctx, ctx.manifest.get("methodology.gates.coverage_exclude") or []
    )
    if not patterns:
        return touched, []

    kept: dict[str, float] = {}
    excluded: list[str] = []
    for rel, pct in touched.items():
        matched = _first_matching_glob(rel, patterns)
        if matched is None:
            kept[rel] = pct
        else:
            excluded.append(f"{rel} {float(pct):g}% (coverage_exclude {matched!r})")
    return kept, excluded


_ADVISORY_KEY = "methodology.gates.coverage_advisory_paths"
_SCHEDULE_KEY = "methodology.gates.schedule"
_HELD_PATHS_KEY = "methodology.gates.schedule.held_paths"

#: The reason an advisory entry carries when a sweep cadence, not a glob,
#: made it advisory.
_SCHEDULED = "scheduled"


def _split_advisory(ctx: RuleContext, paths):
    """Split ``paths`` into the ones held to the floor and the advisory ones.

    The ONE place a touched file is classed HELD or ADVISORY, armed two ways
    (ADR-010 D2). A sweep cadence scheduling the floor makes every file
    advisory except those under ``schedule.held_paths``; with no cadence,
    ``coverage_advisory_paths`` makes the files under its globs advisory. The
    manifest refuses both at once, so a file never has two reasons.

    ``paths`` is a set of project-relative paths or a ``{path: pct}`` mapping;
    the held part comes back in the same shape, the advisory part as
    ``(path, reason)`` — the pattern as written, or :data:`_SCHEDULED`.
    Matched by the same normaliser and glob reader as `coverage_exclude` and
    `non_source`, so the lists cannot come to disagree about what a pattern
    names.
    """
    scheduled = _scheduled(ctx, "coverage.meets_floor")
    if scheduled:
        patterns = _declared_in_project(ctx, _held_path_globs(ctx))
    else:
        patterns = _declared_in_project(ctx, ctx.manifest.get(_ADVISORY_KEY) or [])
        if not patterns:
            return paths, []
    split_off: list[tuple[str, str]] = []
    kept = {} if isinstance(paths, dict) else set()
    for rel in sorted(paths):
        matched = _first_matching_glob(rel, patterns)
        advisory = matched is None if scheduled else matched is not None
        if advisory:
            split_off.append((rel, _SCHEDULED if scheduled else str(matched)))
        elif isinstance(kept, dict):
            kept[rel] = paths[rel]
        else:
            kept.add(rel)
    return kept, split_off


def _scheduled(ctx: RuleContext, gate: str) -> bool:
    """Has a sweep cadence moved this gate off the per-change path?"""
    return gate in ctx.manifest.scheduled_gates()


def _held_path_globs(ctx: RuleContext) -> list[str]:
    return [str(g) for g in ctx.manifest.get(_HELD_PATHS_KEY) or ()]


def _cadence_phrase(ctx: RuleContext) -> str:
    days = ctx.manifest.get(f"{_SCHEDULE_KEY}.cadence_days")
    return f"every {days} day(s), {_SCHEDULE_KEY}"


def _run_scope(run: Mapping[str, Any]) -> str | None:
    """``"full"``, ``"scoped"``, or ``None`` for a record that does not say.

    A record written before runs carried a scope says nothing, and nothing is
    not proof of a full run: the held-path checks read ``None`` as "not
    full", the do-not-relax direction.
    """
    scope = run.get("scope")
    if scope in ("full", "scoped"):
        return str(scope)
    return "scoped" if run.get("selectors") else None


def _held_paths_touched(ctx: RuleContext) -> tuple[list[str], Verdict | None]:
    """The touched paths under ``schedule.held_paths``, or the refusal to say.

    Asked only where held paths are configured, so a project without them
    never pays for a changed-set read. An unestablished changed set is
    refused rather than read as "no held path touched" — the BUG_012 reading
    of an unanswered question — and the second element carries that verdict.
    """
    globs = _held_path_globs(ctx)
    if not globs:
        return [], None
    changed = _changed_set(ctx)
    if not changed.paths and not changed.answerable:
        return [], _unestablished_changed_set(changed)
    patterns = _declared_in_project(ctx, globs)
    roots = _coverage_roots(ctx)
    held = sorted(
        {
            rel
            for rel in (_relative_to_any(path, roots) for path in changed.paths)
            if _first_matching_glob(rel, patterns) is not None
        }
    )
    return held, None


def _with_advisory_report(
    ctx: RuleContext, held: Verdict, advisory: list[tuple[str, str]]
) -> Verdict:
    """The held files' verdict, with every advisory file named in it.

    An advisory file never fails the gate, and is never silent in it either:
    its figure when a run measured one, flagged when it is under the floor,
    and "not measured" when nothing did — never an invented number. When the
    held set came to nothing, the pass is GRANTED by the exception and the
    message says so in full, because a pass that hides the reason it passed
    is the silent green this gate exists to prevent.
    """
    if not advisory:
        return held
    floor = float(ctx.manifest.get("methodology.gates.coverage_min", 0) or 0)
    report = _advisory_detail(ctx, advisory, floor)
    scheduled = all(reason == _SCHEDULED for _rel, reason in advisory)

    if held.skipped:
        if scheduled:
            message = (
                f"{len(advisory)} touched source file(s) advisory: "
                f"coverage.meets_floor is on the sweep cadence "
                f"({_cadence_phrase(ctx)}), so the sweep holds the {floor:g}% "
                "floor and nothing held to it needs a coverage run"
            )
        else:
            message = (
                f"{len(advisory)} touched source file(s) under {_ADVISORY_KEY}, "
                f"where the {floor:g}% floor is advisory, and nothing held to the "
                "floor needs a coverage run; a coverage run is still owed before "
                "that list is removed"
            )
        reason = f"Held files: {held.message}." if held.message else ""
        detail = " ".join(part for part in (report, reason, held.detail) if part)
        return Verdict.clean(message, detail=detail)

    detail = f"{held.detail}  {report}" if held.detail else report
    if held.ok:
        where = "on the sweep cadence" if scheduled else "under coverage_advisory_paths"
        return Verdict.clean(
            f"{held.message}; {len(advisory)} more advisory {where}, not held",
            detail=detail,
        )
    return Verdict.fail(held.message, detail=detail, fixes=held.fixes)


def _advisory_detail(
    ctx: RuleContext, advisory: list[tuple[str, str]], floor: float
) -> str:
    kept = _coverage_kept(ctx)
    rows = _owned_rows(ctx, kept, _coverage_roots(ctx))
    owners = _by_owner(ctx, [rel for rel, _reason in advisory])
    owner = {rel: eco for eco, files in owners.items() for rel in files}
    scheduled = all(reason == _SCHEDULED for _rel, reason in advisory)
    # Under a cadence the floor is held by the sweep, so the figure that
    # stands behind each advisory file is the one the last sweep measured.
    last = _last_sweep(ctx) if scheduled else None
    sweep_figure = _last_sweep_figure(last, owner)
    entries: list[str] = []
    for rel, reason in advisory:
        # A glob is named as the project wrote it; the cadence is named once,
        # in the header, since it is the reason for every entry at once.
        tag = "" if reason == _SCHEDULED else f" ({reason!r})"
        tag += sweep_figure(rel)
        if not kept[owner[rel]]["files"]:
            entries.append(f"{rel} not measured, no coverage recorded{tag}")
            continue
        hits = [pct for f, pct in rows[owner[rel]].items() if _same_file(rel, f)]
        if not hits:
            entries.append(f"{rel} not measured, no coverage row{tag}")
            continue
        pct = float(hits[0])
        below = f", below the {floor:g}% floor" if pct < floor else ""
        entries.append(f"{rel} {pct:g}%{below}{tag}")
    if scheduled:
        header = (
            f"Advisory on the sweep cadence ({_SCHEDULE_KEY}), so never held to "
            "the floor per change; a scoped figure is a lower bound"
        )
    else:
        header = f"Advisory under {_ADVISORY_KEY}, so never held to the floor"
    text = f"{header}: " + "; ".join(entries) + "."
    if last is not None:
        text += _last_sweep_note(last, owners, ctx.manifest.declared_ecosystems)
    overstating = _hazards_of(
        [(eco, kept[eco]["run"]) for eco in owners if kept[eco]["files"]], "overstating_hazards"
    )
    if overstating:
        text += (
            " These figures may read HIGH; live on the measuring run: "
            + ", ".join(overstating)
            + "."
        )
    return text


def _last_sweep_figure(
    last: sweep_reader.LastSweep | None, owner: Mapping[str, str]
) -> Callable[[str], str]:
    """Per advisory file, what the last sweep measured for it, and at which commit.

    Read from the part of the ecosystem that owns the file (``owner``). Empty
    where that has no figures to quote; :func:`_last_sweep_note` says why once
    rather than once per file.
    """
    record = last.record if last is not None else None
    if record is None:
        return lambda _rel: ""
    head = record.head[:12]

    def figure(rel: str) -> str:
        suite = record.suite(owner[rel])
        if suite is None or not suite.measured:
            return ""
        hits = [pct for f, pct in suite.files.items() if _same_file(rel, f)]
        if not hits:
            return f" (not in the last sweep at {head})"
        return f" (last sweep {float(hits[0]):g}% at {head})"

    return figure


def _last_sweep_note(
    last: sweep_reader.LastSweep, owners: Iterable[str], declared: Sequence[str]
) -> str:
    """Which sweep stands behind the figures, or why none does, for each of the
    ``owners`` of the files named."""
    record = last.record
    if record is None:
        where = last.branch or "the base branch"
        return f" No sweep is recorded on {where} yet, so no whole-scheme figure stands behind these."
    which = f"{record.head[:12]}, {record.ran_on}"
    unrun = sweep_reader.without_a_run(record, list(owners))
    notes: list[str] = []
    for eco in owners:
        whose = f" for {eco}" if len(declared) > 1 else ""
        suite = record.suite(eco)
        if eco in unrun:
            notes.append(f" The last sweep ({which}) ran no suite{whose}: {unrun[eco]}.")
        elif not suite.measured:
            notes.append(
                f" The last sweep ({which}) ran "
                f"commands.{suite.command} and measured no coverage{whose}."
            )
        else:
            notes.append(f" Last sweep: {record.seq} at {which}.")
    return "".join(dict.fromkeys(notes))


def coverage_advisory_exception(manifest: Any) -> str | None:
    """The standing exception `coverage_advisory_paths` grants, as one line.

    ``None`` when the list is empty. A configured list is a phase state the
    project chose deliberately, so the line is informational rather than a
    failure, and it is shown where an operator looks when they suspect a
    forgotten setting: the list is easy to leave behind once the phase that
    needed it is over.
    """
    globs = [str(g) for g in (manifest.get(_ADVISORY_KEY) or [])]
    if not globs:
        return None
    return (
        f"ACTIVE EXCEPTION: the coverage floor is advisory for "
        f"{', '.join(globs)} ({_ADVISORY_KEY}); a coverage run over those "
        "paths is owed before the list is removed"
    )


def _first_matching_glob(rel: str, patterns: list[tuple[str, str]]) -> str | None:
    """The first declared glob ``rel`` falls under, named as it was written.

    A glob matches the path itself or anything beneath it; the
    comparison is against the canonical spelling (`_declared_in_project`).
    """
    return next(
        (written for written, canonical in patterns if glob_matches(rel, canonical)),
        None,
    )


def _excluded_as_comment_only(
    ctx: RuleContext, touched: dict[str, float], roots: list[Path]
) -> tuple[dict[str, float], list[str]]:
    """Hold out files this change edited without touching a single code line.

    A FACT about the change, not a policy about the path. Coverage is a
    property of executable lines; a diff that rewrote only comments moved no
    number and can move none, so the floor has nothing about it to adjudicate
    and the work it demands cannot affect the thing demanded. That is the
    shape of a gate people force past — and it arrives constantly on exactly
    the changes that deserve the least friction, because a change that DELETES
    a symbol must rewrite every comment that cited it.

    Positive evidence only, and it takes all four of: a base revision to
    compare against, both revisions readable, an adapter that can reduce this
    language to its executable text, and the two reductions equal. Any
    "cannot tell" leaves the file in the floor, per the asymmetry every one of
    these answers carries: a spurious block sends someone to look, a wrongly
    excused file passes unmeasured code in silence.
    """
    base = str((ctx.session or {}).get("base") or "")
    if not base or not touched:
        return touched, []

    cwd = _session_worktree(ctx) or ctx.cwd
    adapters = _ecosystem_adapters(ctx)
    if not adapters:
        return touched, []

    kept: dict[str, float] = {}
    excluded: list[str] = []
    for rel, pct in touched.items():
        located = _first_existing(rel, roots)
        before = git.file_at(cwd, base, rel)
        if located is None or before is None:
            kept[rel] = pct
            continue
        try:
            after = located[1].read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError, ValueError):
            kept[rel] = pct
            continue
        reduced_before = _executable_text(adapters, Path(rel), before)
        reduced_after = _executable_text(adapters, Path(rel), after)
        if (
            reduced_before is not None
            and reduced_after is not None
            and reduced_before == reduced_after
        ):
            excluded.append(f"{rel} {float(pct):g}% (this change altered no code in it)")
        else:
            kept[rel] = pct
    return kept, excluded


#: How far under a recorded baseline still counts as "at" it. Half of the last
#: decimal place a baseline is written with, because a reporter that emits
#: 70.98999 for the number recorded as 70.99 is stating the same measurement,
#: and a ratchet that fired on that would report a regression of zero points.
#: Deliberately smaller than any drop a real change produces.
_BASELINE_TOLERANCE = 0.005


def _coverage_baseline(
    ctx: RuleContext,
) -> tuple[dict[str, float] | None, Verdict | None]:
    """The recorded per-file shortfall the floor may be ratcheted against.

    Returns ``(baseline, None)`` when the manifest names one and it reads, or
    ``(None, None)`` when it names none — the default, under which this whole
    mechanism is absent and the floor behaves exactly as it did before.
    Anything else returns ``(None, verdict)`` and the caller fails the gate on
    it, which is the entire discipline of the format.

    A baseline is EVIDENCE that a shortfall predates the change being judged.
    Evidence read only in part is worse than none: a line the parser cannot
    make sense of would drop an entry, and a dropped entry is invisible in
    both directions — the debt it recorded silently stops being enforced, and
    the file it named silently stops being forgiven. That is the grandfathered
    baseline that hides a live defect, so a line that will not parse, an entry
    recorded twice, and a file the manifest names but no root holds are all
    errors rather than a smaller record.

    Liberal about the shape of a line, because ragged whitespace and a
    trailing note are how a human maintains a file like this: any run of
    whitespace separates the two fields, ``#`` starts a comment anywhere, and
    blank lines are nothing.
    """
    configured = ctx.manifest.get("methodology.gates.coverage_baseline")
    if not configured:
        return None, None

    roots = _coverage_roots(ctx)
    located = _first_existing(str(configured), roots)
    if located is None:
        return None, Verdict.fail(
            "the recorded coverage baseline is missing",
            detail=(
                f"methodology.gates.coverage_baseline names {configured!r}, "
                "which no candidate root holds. An absent file is not an empty "
                "record — it cannot be told apart from a ratchet that was "
                "never wired, so the gate will not read either a relaxation or "
                "its absence out of a file it could not find. The manifest key "
                "and the file it names belong in the same commit."
            ),
            fixes=(
                f"create {configured}",
                "or clear methodology.gates.coverage_baseline",
            ),
        )

    try:
        text = located[1].read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        return None, Verdict.fail(
            "the recorded coverage baseline could not be read",
            detail=f"{configured}: {exc}.",
            fixes=(f"check {configured} is readable UTF-8 text",),
        )

    def unreadable(number: int, line: str, why: str) -> Verdict:
        return Verdict.fail(
            "the recorded coverage baseline could not be read",
            detail=(
                f"{configured} line {number}: {line.strip()!r} — {why}. "
                "Each entry is '<repo-relative-path> <pct>'. The gate will not "
                "answer from a record it read only part of: the entry it "
                "dropped would stop being enforced AND stop being honoured, "
                "with nothing in any verdict to say so."
            ),
            fixes=(f"fix or delete {configured} line {number}",),
        )

    baseline: dict[str, float] = {}
    seen: dict[str, int] = {}
    for number, raw in enumerate(text.splitlines(), start=1):
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        fields = line.split()
        if len(fields) != 2:
            return None, unreadable(number, raw, "expected exactly two fields")
        written, recorded = fields
        # Keyed by the canonical spelling, so `src/a.py` and `./src/a.py` are
        # one file recorded twice and refused as such. Keyed as written, both
        # were accepted and the lookup's `_same_file` took whichever came
        # first — a silent pick of one record over the other, which is what
        # the duplicate refusal exists to prevent (BUG_071).
        rel = project_relative(written, roots) or written
        try:
            pct = float(recorded)
        except ValueError:
            return None, unreadable(number, raw, f"{recorded!r} is not a number")
        if not 0.0 <= pct <= 100.0:
            return None, unreadable(number, raw, f"{pct:g} is not a percentage")
        if rel in seen:
            return None, unreadable(
                number, raw, f"already recorded on line {seen[rel]}"
            )
        seen[rel] = number
        baseline[rel] = pct
    return baseline, None


def _ratcheted_against_baseline(
    below: dict[str, float], baseline: dict[str, float] | None, floor: float
) -> tuple[dict[str, float], list[str], list[str]]:
    """Split a below-floor set by what the recorded baseline says about it.

    Returns ``(still_below, ratcheted, regressed)``. Asked ONLY of files the
    floor has already rejected, and that restriction is the mechanism: a file
    at or above the floor is never measured against a record, or a stale entry
    would quietly become a second and higher floor nobody agreed to.

    Three answers, and they are three different claims. At or above the record
    is a PRE-EXISTING shortfall this change did not create and, at 70.99
    against a recorded 69.17, has just reduced — held out of the floor with
    both numbers attached, exactly as :func:`_excluded_by_manifest_globs`
    holds out a policy path. Below the record is a REGRESSION and gets its own
    sentence, because "you are below the floor" sends an author to write
    several hundred lines of test for a gap that predates them while "you lost
    four points against a number this project recorded" sends them to the
    lines they just deleted. No record at all keeps the original refusal
    untouched: an absent entry is the ordinary case for every file in the
    project, so reading it as permission would turn a ratchet into an amnesty.
    """
    if not baseline:
        return below, [], []

    still: dict[str, float] = {}
    ratcheted: list[str] = []
    regressed: list[str] = []
    for rel, measured in sorted(below.items()):
        pct = float(measured)
        recorded = next(
            (v for k, v in baseline.items() if _same_file(k, rel)), None
        )
        if recorded is None:
            still[rel] = measured
        elif pct + _BASELINE_TOLERANCE >= recorded:
            ratcheted.append(
                f"{rel} {pct:g}% — below the {floor:g}% floor but at or above "
                f"its recorded baseline {recorded:g}% (pre-existing shortfall, "
                f"ratcheted)"
            )
        else:
            regressed.append(
                f"{rel} {pct:g}%, recorded baseline {recorded:g}% "
                f"(down {recorded - pct:g} point(s))"
            )
    return still, ratcheted, regressed


def sweep_below_floor(
    manifest: Any, files: Mapping[str, float]
) -> tuple[dict[str, float] | None, str | None]:
    """The HELD files a sweep's coverage leaves under the floor (ADR-010 D4).

    The floor's own policy, read through the floor's own helpers, so a sweep
    and a change cannot disagree about which path a glob names or what a
    baseline entry forgives: ``non_source`` and ``coverage_exclude`` paths are
    never held, and a file at or above its ``coverage_baseline`` entry is a
    pre-existing shortfall, not a finding. A file BELOW its entry is a
    regression and stays. Returns ``(below, None)``, or ``(None, why)`` when
    the baseline cannot be read: a record read in part would turn dropped
    entries into findings, or hide real ones.
    """
    ctx = RuleContext(manifest=manifest, cwd=Path(manifest.root))
    baseline, problem = _coverage_baseline(ctx)
    if problem is not None:
        return None, f"{problem.message}: {problem.detail}".rstrip(": ")
    floor = float(manifest.get("methodology.gates.coverage_min", 0) or 0)
    never_held = _declared_in_project(
        ctx,
        [
            *(manifest.get("methodology.gates.non_source") or []),
            *(manifest.get("methodology.gates.coverage_exclude") or []),
        ],
    )
    below = {
        rel: float(pct)
        for rel, pct in files.items()
        if float(pct) < floor and _first_matching_glob(rel, never_held) is None
    }
    _still, ratcheted, _regressed = _ratcheted_against_baseline(below, baseline, floor)
    forgiven = {rel for rel in below for entry in ratcheted if entry.startswith(f"{rel} ")}
    return {rel: pct for rel, pct in below.items() if rel not in forgiven}, None


def _ratchet_detail(ratcheted: list[str]) -> str:
    if not ratcheted:
        return ""
    return (
        "Not held to the floor, because a recorded baseline says the shortfall "
        "predates this change: " + "; ".join(ratcheted) + "."
    )


def _executable_text(
    adapters: list[Adapter], relative: Path, source: str
) -> str | None:
    """The first adapter with an opinion wins; no opinion answers ``None``.

    The path is what makes the first opinion the right one: an adapter
    answers only for its own ecosystem's files, so a file reaches the adapter
    whose language it is written in or relaxes nothing (BUG_103).
    """
    for adapter in adapters:
        reduced = adapter.executable_text(relative, source)
        if reduced is not None:
            return reduced
    return None


def _markers(
    adapters: list[Adapter], relative: Path, text: str
) -> list[findings_reader.MarkerLike] | None:
    """The stacking rule for the ``markers`` engine (ADR-041 D7): the first
    adapter with an answer reads the file's markers; ``None`` when none can,
    which leaves a markers rule unanswerable for it rather than passed."""
    for adapter in adapters:
        found = adapter.markers(relative, text)
        if found is not None:
            return found
    return None


def _lexical_mask(
    adapters: list[Adapter], relative: Path, text: str, keep: str
) -> str | None:
    """The stacking rule again: the first adapter with a mask answers.

    An adapter masks only a file of its own ecosystem, so the first answer is
    the owning adapter's. ``None`` when no declared adapter owns the file,
    which leaves a rule needing a mask unanswerable for it rather than
    matching its raw text (ADR-012 D4).
    """
    for adapter in adapters:
        mask = adapter.lexical_mask(relative, text, keep)
        if mask is not None:
            return mask
    return None


def _references(
    adapters: list[Adapter], path: Path, relative: Path, root: Path
) -> list[Reference] | None:
    """The stacking rule for the ``imports`` engine: the first answer wins.

    An adapter answers only for its own ecosystem's files, so the first
    answer is the owning adapter's. When none answers, a file whose kind
    cannot import has no references, an empty list (BUG_188,
    DEC_ADR_012_B188). Any other is ``None``, which leaves a boundary rule
    unanswerable for the file rather than passing it (ADR-012 D4). One
    adapter that says the kind can import settles it, so a source file its
    owner could not read is never excused.
    """
    for adapter in adapters:
        answer = adapter.references(path, relative, root)
        if answer is not None:
            return answer
    kinds = {adapter.can_import(relative) for adapter in adapters}
    return [] if False in kinds and True not in kinds else None


def _offered_engines(adapters: list[Adapter]) -> frozenset[str]:
    """Every guideline engine some declared adapter offers (ADR-012 D4)."""
    return frozenset().union(*(adapter.guideline_engines for adapter in adapters))


def _source_globs(adapters: list[Adapter]) -> frozenset[str]:
    """Every declared adapter's source globs: the project's source files, which
    the plugins map's host rule applies to (ADR-033 D9, DEC_ADR_033_I2)."""
    return frozenset().union(*(adapter.source_globs() for adapter in adapters))


def _tree_files(ctx: RuleContext, tree: Path) -> list[str] | None:
    """Every file of ``tree`` git tracks or would track (untracked and not
    ignored), project-relative; ``None`` when git cannot list them. What the
    plugins map's globbed composition root is compared over (DEC_ADR_033_I2)."""
    top = git.toplevel(tree) or tree
    tracked = git.files_under(top, ["."])
    untracked = git.files_under(top, ["."], kind="untracked")
    if tracked is None or untracked is None:
        return None
    in_tree = _tree_speller(ctx, tree)
    return sorted({
        spelled
        for name in (*tracked, *untracked)
        if (spelled := in_tree(top / name)) is not None
        and (tree / spelled).is_file()
    })


def _outside_measured_scope(adapters: list[Adapter], root: Path, path: Path) -> bool:
    """Is this file one the project's coverage reporter is never pointed at?

    Only ``True`` on a positive answer from an adapter that could resolve the
    whole scope. Every "cannot tell" — no adapter with an opinion, an
    unresolvable config — returns ``False`` and leaves the demand standing,
    because this answer is used to SHRINK what the gate asks for.

    The scope is asked of the root the file was actually found under. Roots
    come from `_coverage_roots`, which may list a session worktree and the main
    checkout, and a file is only outside a scope that was computed where the
    file lives.
    """
    for adapter in adapters:
        scope = adapter.measured_scope(root)
        if scope is None:
            continue
        return not any(_is_within(path, directory) for directory in scope)
    return False


#: How much of a file settles whether it is text. Bounded because the
#: alternative is reading an arbitrarily large asset to answer a question its
#: first kilobytes already answer, and 8 KiB is the prefix `git diff` itself
#: inspects for the same decision.
_TEXT_SNIFF_BYTES = 8192


def _is_binary_file(path: Path) -> bool:
    """Whether the file's own bytes prove it is not text.

    ``True`` only on a successful read whose content cannot be text. Every
    other outcome — a read that failed, an empty file, anything that decodes —
    returns ``False`` and leaves the demand standing, because this answer is
    used to SHRINK what the coverage floor asks for and the asymmetry
    :func:`_explain_absent_rows` documents applies here unchanged: calling a
    live file inert passes unmeasured code silently, while calling an inert
    file live costs a visible block.

    Two tells, and the second is the definition rather than the shortcut. A
    NUL byte cannot occur in UTF-8 text and settles the common formats
    immediately; a prefix that will not decode settles the rest, including the
    formats that happen to carry no NUL early on. The decode is INCREMENTAL on
    purpose — a bounded read can cut a multi-byte character in half, and a
    decoder that reported that truncation as an error would call a live UTF-8
    source file binary, which is precisely the direction that must stay shut.
    """
    try:
        with path.open("rb") as handle:
            prefix = handle.read(_TEXT_SNIFF_BYTES)
    except (OSError, ValueError):
        return False  # cannot tell, so nothing is set aside
    if not prefix:
        return False  # an empty file proves nothing about what belongs in it
    if b"\x00" in prefix:
        return True
    try:
        codecs.getincrementaldecoder("utf-8")().decode(prefix, final=False)
    except UnicodeDecodeError:
        return True
    return False


def _excluded_detail(excluded: list[str]) -> str:
    if not excluded:
        return ""
    return (
        "Not held to the floor, because no coverage run could produce a row "
        "for them: " + "; ".join(excluded) + "."
    )


def _session_worktree(ctx: RuleContext) -> Path | None:
    recorded = (ctx.session or {}).get("worktree")
    if not recorded:
        return None
    path = Path(recorded)
    return path if path.exists() else None


def _first_existing(rel: str, roots: Iterable[Path]) -> tuple[Path, Path] | None:
    """The file named by a project-relative path, and the root that has it.

    The root is returned alongside because a caller asking an adapter about the
    file may need to ask it about the file's PROJECT too, and the roots are
    not interchangeable: a session worktree and the main checkout can hold
    different configurations of the same repository.
    """
    for root in roots:
        candidate = Path(root) / rel
        if candidate.is_file():
            return Path(root), candidate
    return None


def _first_existing_dir(rel: str, roots: list[Path]) -> Path | None:
    """The first root under which ``rel`` names a directory, if any."""
    for root in roots:
        candidate = Path(root) / rel
        try:
            if candidate.is_dir():
                return candidate
        except OSError:  # pragma: no cover - an unreadable mount
            continue
    return None


def _ecosystem_adapters(ctx: RuleContext) -> list[Adapter]:
    return [get_adapter(eco) for eco in ctx.manifest.ecosystems]


def _carries_executable_code(
    adapters: list[Adapter], path: Path, relative: Path | None = None
) -> bool | None:
    """The first adapter with an opinion answers; ``None`` if none has one.

    Adapters stack, and one that does not know a language returns ``None`` for
    it rather than a wrong answer — so asking them in the manifest's order and
    taking the first real answer is what makes a mixed-ecosystem project work.
    """
    for adapter in adapters:
        answer = adapter.carries_executable_code(path, relative)
        if answer is not None:
            return answer
    return None


def _is_test_file(adapters: list[Adapter], path: Path) -> bool | None:
    """Same stacking rule as :func:`_carries_executable_code`, same reason.

    Kept a separate question rather than folded into that one: a test file is
    full of executable lines, so answering ``False`` there to get this
    relaxation would assert the thing the base docstring names as the
    dangerous direction. What a coverage floor asks about a test file is not
    "can it be measured" but "is it what we are measuring" (BUG_019).
    """
    for adapter in adapters:
        answer = adapter.is_test_file(path)
        if answer is not None:
            return answer
    return None


#: A real `git push`, not the words "git push" occurring in a command. The
#: substring form refused a heredoc that merely WROTE those words into a test
#: file — a gate blocking work that was not the thing it guards teaches people
#: to route around it, which is the one outcome it cannot afford.
_GIT_PUSH = re.compile(r"\bgit\b[^|;&]*?\bpush\b(?![-\w])")


#: A real `git merge` invocation. `\bmerge\b` alone also matches `merge-base`,
#: `--no-merges`, and any prose containing the word — the same substring
#: over-match that made the push barrier refuse a heredoc that merely WROTE
#: "git push".
_GIT_MERGE = re.compile(r"\bgit\b[^|;&]*?\bmerge\b(?![-\w])")


def _merge_target(command: str) -> str | None:
    """The ref a ``git merge`` names, or ``None`` if this is not one."""
    match = _GIT_MERGE.search(command or "")
    if match is None:
        return None
    rest = command[match.end() :]
    for token in rest.split():
        if token.startswith("-"):
            continue
        if token in {"|", "&&", ";", "||"}:
            break
        return token.strip("'\"")
    return ""  # `git merge` with no ref merges the upstream, never itself


def _short_ref(ref: str) -> str:
    """`origin/session/x` and `session/x` name the same branch here."""
    cleaned = (ref or "").strip().removeprefix("refs/heads/").removeprefix("refs/remotes/")
    for remote_prefix in ("origin/", "upstream/"):
        cleaned = cleaned.removeprefix(remote_prefix)
    return cleaned


def _relative_to_root(path, root: Path) -> str:
    """One spelling for a path, so two sources can be compared at all."""
    return _relative_to_any(path, [root])


def _relative_to_any(path, roots: Iterable[Path]) -> str:
    """The shortest project-relative spelling under any candidate root."""
    candidate = Path(str(path))
    if not candidate.is_absolute():
        return str(candidate)
    try:
        resolved = candidate.resolve()
    except OSError:
        return str(candidate)
    for root in roots:
        try:
            return str(resolved.relative_to(Path(root).resolve()))
        except (ValueError, OSError):
            continue
    return str(resolved)


def _same_file(declared: str, measured: str) -> bool:
    """Whether two spellings name the same file.

    Suffix matching is the belt to the braces above: it survives a root this
    code did not think of. It is deliberately paired with "no overlap is a
    failure" — a loose matcher's bug produces PARTIAL intersections rather than
    empty ones, and a partial intersection that passed silently would be the
    same vacuous green one layer down.
    """
    if declared == measured:
        return True
    return measured.endswith("/" + declared) or declared.endswith("/" + measured)


#: Paths whose coverage nobody measures. Counting them as "changed source"
#: would make the no-overlap check fire on a docs-only edit.
#:
#: Ecosystem-independent by construction, and that is the admission price. Each
#: entry is a kind no coverage reporter produces a row for in ANY ecosystem —
#: prose, configuration, markup, stylesheets, vector art. A kind that is real
#: source somewhere does not belong here however clearly it is an asset in the
#: project in front of you: `.jsx` is production code with real rows under a
#: Node reporter, and listing it would silently exempt it there. That case is
#: the project's to declare, through `methodology.gates.non_source`.
#:
#: `.html`, `.css` and `.svg` were added for a Swift project that versions
#: design bundles next to the code they specify. The report proposed putting
#: them in the Xcode adapter's resource allowlist instead; they are here
#: because that allowlist is about kinds an Xcode *resource build step*
#: consumes, and the adapter already declines to hold documentation suffixes
#: for the reason that applies unchanged — the same judgement written down in
#: two layers is the duplication that drifts.
_UNMEASURED_SUFFIXES = (
    ".md",
    ".rst",
    ".txt",
    ".yaml",
    ".yml",
    ".json",
    ".toml",
    ".html",
    ".htm",
    ".css",
    ".svg",
)


#: Repository metadata that carries no suffix for `_UNMEASURED_SUFFIXES` to
#: see, matched on the whole file name. The same admission price applies: no
#: reporter in any ecosystem has a row for one. All but `CODEOWNERS` are prose;
#: that one is configuration, ownership rather than structure. `LICENSE-MIT`
#: and its kin are the Rust convention for a dual licence, which is why the
#: licence names also match as a prefix.
_UNMEASURED_NAMES = frozenset(
    {"LICENSE", "LICENCE", "COPYING", "NOTICE", "AUTHORS", "CONTRIBUTORS", "CODEOWNERS"}
)
_UNMEASURED_NAME_PREFIXES = ("LICENSE-", "LICENCE-", "COPYING-")

#: The subset of `_UNMEASURED_SUFFIXES` no diagram can depend on — what
#: `docs.updated` holds out. Configuration, markup and stylesheets are absent
#: deliberately: unmeasurable is not the same as unstructural (BUG_064).
_PROSE_SUFFIXES = (".md", ".rst", ".txt")


def _is_metadata_name(path: str) -> bool:
    name = Path(str(path)).name.upper()
    return name in _UNMEASURED_NAMES or name.startswith(_UNMEASURED_NAME_PREFIXES)


def _is_prose(path: str) -> bool:
    return str(path).lower().endswith(_PROSE_SUFFIXES) or _is_metadata_name(path)


def _looks_like_docs(path: str) -> bool:
    return str(path).lower().endswith(_UNMEASURED_SUFFIXES) or _is_metadata_name(path)


def _project_relative_forms(ctx: RuleContext, target: Path) -> list[str]:
    """Every plausible project-relative spelling of ``target``.

    Exempt patterns are written project-relative (``.claude/**``), but the
    target may sit in any worktree of the repository — the main checkout, this
    session's worktree, or a peer's. Resolving against a single base produces an
    absolute path whenever the two disagree, and an absolute path matches no
    project-relative pattern, so the exemption silently stops applying exactly
    when several worktrees exist. That is the situation this library is for, so
    every known base is tried.

    A file inside a linked worktree is the exception: it is spelled against that
    worktree and nothing else. Otherwise the worktree's own location joins every
    path underneath it, and a worktree sitting under an exempt directory —
    which ``session.worktree_dir`` makes an ordinary configuration, since some
    hosts trust only a location inside the repository — would exempt every
    source file it holds. Since the caller matches with ``any()`` and the
    isolation rule consults the exemption FIRST, that reads as "nothing to
    enforce" rather than as an error: the guarantee would be off, silently, in
    exactly the multi-worktree setup it exists for.
    """
    try:
        absolute = Path(target).resolve()
    except OSError:
        return [str(target)]

    # Most specific first: worktrees may nest, and the innermost one owns the
    # file. The main checkout is skipped because it contains every other.
    owning = sorted(
        (w for w in git.worktrees(ctx.cwd) if not w.is_main),
        key=lambda w: len(str(w.path)),
        reverse=True,
    )
    for worktree in owning:
        try:
            path = worktree.path.resolve()
        except OSError:
            continue
        if absolute == path or path in absolute.parents:
            try:
                return [str(absolute.relative_to(path))]
            except ValueError:  # pragma: no cover - implied by the check above
                continue

    bases = [ctx.manifest.root, git.toplevel(ctx.cwd), git.main_checkout(ctx.cwd)]
    forms: list[str] = []
    for base in bases:
        if base is None:
            continue
        try:
            forms.append(str(absolute.relative_to(Path(base).resolve())))
        except (ValueError, OSError):
            continue

    # A path in a peer's worktree matches none of the bases above, and used to
    # be recovered by a second pass over the worktree list here. The pass above
    # subsumes it: a peer's worktree is a linked worktree, so such a path has
    # already returned its worktree-relative form and never reaches this point.
    return forms or [str(absolute)]


def _edit_content(tool_input: Mapping[str, Any]) -> str:
    """Everything an edit tool is about to write, whatever its payload shape.

    Each of the four ``EDIT_TOOLS`` spells its outgoing text differently:
    ``Write`` uses ``content``, ``Edit`` uses ``new_string``, ``NotebookEdit``
    uses ``new_source``, and ``MultiEdit`` carries a LIST of edits each with
    its own ``new_string``. Only the first two were read, so the same personal
    data that blocked a ``Write`` passed through a ``MultiEdit`` untouched —
    while the isolation rules fired on all four, which made the gap invisible
    (AUD-06).
    """
    pieces = [
        tool_input.get("content"),
        tool_input.get("new_string"),
        tool_input.get("new_source"),
    ]
    edits = tool_input.get("edits")
    if isinstance(edits, list):
        pieces.extend(
            e.get("new_string") for e in edits if isinstance(e, Mapping)
        )
    return "\n".join(str(p) for p in pieces if p)


#: Scope entries with a meaning of their own; everything else in
#: ``privacy.scope`` is a project-relative path prefix (AUD-15).
_PRIVACY_SCOPE_KEYWORDS = {"all", "docs", "memory", "reports", "commit_messages"}

#: What each keyword resolves through. ``memory`` carries the generated index
#: too: the index is a concentrate of exactly the text the memory scope
#: protects, and it was the unscanned second copy (AUD-15).
_PRIVACY_SCOPE_PATHS = {
    "docs": ("paths.docs",),
    "memory": ("paths.memory", "paths.memory_index"),
    "reports": ("paths.reports",),
}


def _in_privacy_scope(ctx: RuleContext, target: Path, scope: set[str]) -> bool:
    """Whether this path is one the privacy gate is configured to scan.

    Compared in PROJECT-RELATIVE space rather than absolute space. Comparing
    absolute paths made scope depend on which worktree the caller happened to
    be in: a memory file in the main checkout fell outside a scope computed
    from a session worktree, and the gate reported nothing to check on exactly
    the files it exists to protect.
    """
    if "all" in scope:
        return True

    declared: list[Any] = []
    for key in scope:
        for manifest_key in _PRIVACY_SCOPE_PATHS.get(key, ()):
            declared.append(ctx.manifest.get(manifest_key) or None)
        if key not in _PRIVACY_SCOPE_KEYWORDS:
            # A literal project-relative prefix. This is how a project widens
            # scope beyond what paths.* names — e.g. all of ``docs/`` when
            # paths.docs points at one subtree of it (AUD-15).
            declared.append(key)
    # Through the shared normaliser, like every other declared path a rule
    # compares: `Path()` alone left a climbing `..` and an absolute in-project
    # path spelled so that no target could ever fall under them (BUG_071).
    scoped_prefixes = [canonical for _written, canonical in _declared_in_project(ctx, declared)]

    if not scoped_prefixes:
        return False

    for rel in _project_relative_forms(ctx, target):
        rel_path = Path(rel)
        if rel_path.is_absolute():
            continue
        for prefix in scoped_prefixes:
            if rel == prefix or rel.startswith(prefix.rstrip("/") + "/"):
                return True
    return False


def _staged_content_in_scope(
    ctx: RuleContext, scope: set[str], repo: Path | None = None
) -> tuple[list[tuple[str, str]], str | None]:
    """What this commit would put into history, for the paths scope covers.

    ``repo`` is the repository the commit is being made IN, which is not
    always the one the call is standing in: `git -C <other> commit` names a
    different index, and asking `ctx.cwd` for it screened one tree while
    vouching for a commit into another (BUG_048). The caller resolves it,
    because deciding it needs the whole command, not just the paths.

    Screening at the COMMIT is what makes the gate independent of the route
    that wrote the file. ``_edit_content`` can only read a payload an edit
    tool announced itself with, so a heredoc, a ``sed -i``, a ``cp`` or a
    generator emitting a document all landed unscreened — and the rule
    reported "nothing in privacy scope was written here" about every one of
    them (BUG_027). Nothing in a staged blob records which tool produced it,
    which is exactly why nothing here has to enumerate them: the next route
    will not be a tool name either.

    The WHOLE staged blob, not the added lines of a diff. An exemption marker
    reaches a block (BUG_045), so a marker sitting on an unchanged line above
    an added one is invisible to a scan of the addition alone — and the gate
    would then block on a finding the project had already exempted, in a spot
    the author cannot see from the diff.

    Returns ``(pairs, problem)``. ``problem`` is set when the commit's content
    exists and could not be read, and the caller fails closed on it: this is
    the one gate here whose subject cannot be recovered afterwards, because
    nothing un-writes an identifier out of a published history.
    """
    repo = Path(repo) if repo is not None else ctx.cwd
    listed = git.staged_files(repo, exclude_deleted=True)
    if listed is None:
        return [], (
            f"git could not list what is staged in {repo}, so the content "
            "this commit would put into history could not be read."
        )

    root = git.toplevel(repo) or ctx.manifest.root
    found: list[tuple[str, str]] = []
    for rel in listed:
        # Staged paths are spelled against the repository toplevel, so they
        # are resolved against it and not against ``ctx.cwd`` — a commit typed
        # in a subdirectory names the same blobs.
        if not _in_privacy_scope(ctx, Path(root) / rel, scope):
            continue
        blob = git.staged_blob(repo, str(rel))
        if blob is None:
            return [], (
                f"{rel} is staged and inside privacy scope, and its staged "
                "content could not be read."
            )
        try:
            found.append((str(rel), blob.decode("utf-8")))
        except UnicodeDecodeError:
            # Bytes that do not decode carry nothing that can leak in TEXT
            # form — the same answer ``PrivacyScanner.scan_file`` gives a
            # binary file, and the same one ``invariant privacy scan`` gives.
            # Counted as looked at rather than dropped, so a commit of a
            # diagram is not a gate no test can clear.
            found.append((str(rel), ""))
    return found, None


def _review_boundary_content_in_scope(
    ctx: RuleContext, scope: set[str]
) -> tuple[list[tuple[str, str]], Verdict | None]:
    """What this session would put into its base branch, for the scoped paths.

    The review boundary asks a different question from the commit boundary,
    and that is why it needs its own reader. A commit is one act with one
    index; a review is a claim about a whole branch, and by the time it is
    made the work is committed by construction — so the index, the one thing
    ``_staged_content_in_scope`` can see, is normally empty there. That is how
    this gate came to be named by six machines and screen nothing in any of
    them (BUG_047).

    The subject is therefore the union three other end-of-phase gates already
    read: the branch's own commits against its base, plus the index and the
    working tree for what is not committed yet, plus whatever the session
    declared. That union is ``_changed_set``, and reading it through the same
    helper is the point — BUG_012 was one insight implemented in one rule and
    not propagated to the three beside it, and a fifth spelling of the same
    query is how that recurs.

    Content is read from whichever tree the merge would actually publish, and
    those are two different trees at two different boundaries. Inside the
    session's own worktree — the review proper — that is the working tree,
    which is why uncommitted work is screened here at all. But `session merge`
    must run from the MAIN checkout (merging inside the branch's own worktree
    merges it into itself and exits zero), and there the working tree still
    holds the PRE-merge text. Reading it would re-read the copy the merge is
    about to REPLACE.

    For most sessions the two agree. It bites exactly the session that REMOVES
    a violation from a tracked file: the gate finds the very text the branch
    fixes and refuses, so the remediation this gate exists to encourage is the
    one thing it could never pass. When the checkout is not on the session's
    branch, the branch tip is therefore the subject.

    A path the branch ADDED and later REMOVED still sits in the branch's
    history and is not read here; it was screened at the commit that added it,
    which is the boundary that could still refuse it.

    Returns ``(pairs, refusal)``. ``refusal`` is a verdict rather than a
    string because the two ways this question goes unanswered are different
    facts with different fixes, and flattening them would cost the reader the
    one thing that tells them what to do.
    """
    changed = _changed_set(ctx)
    if not changed.answerable:
        # Never a skip: a gate reporting an unanswerable query as "nothing to
        # check" is BUG_012 reintroduced, and here it would be reintroduced on
        # the one gate whose subject cannot be recovered afterwards.
        return [], _unestablished_changed_set(changed)

    root = _repo_root(ctx)
    # The branch tip is the subject only when this checkout is NOT on it —
    # i.e. the merge case. In the session's own worktree the working tree is
    # what the merge publishes, uncommitted work included, and reading the tip
    # there would stop screening exactly what the review boundary is for.
    branch = str((ctx.session or {}).get("branch") or "")
    publishes = branch if branch and git.current_branch(ctx.cwd) != branch else ""
    found: list[tuple[str, str]] = []
    for path in changed.paths:
        absolute = path if Path(path).is_absolute() else Path(root) / path
        if not _in_privacy_scope(ctx, absolute, scope):
            continue
        if publishes:
            text = git.file_at(ctx.cwd, publishes, _rel(absolute, Path(root)))
            # `None` is "not readable at that revision", which for a path in
            # the changed set means the branch does not carry it — deleted, or
            # never there. Nothing of it lands in the merged tree, so it is
            # skipped for the same reason a missing file is below.
            if text is not None:
                found.append((_rel(absolute, Path(root)), text))
            continue
        try:
            found.append((_rel(absolute, Path(root)), absolute.read_text("utf-8")))
        except (FileNotFoundError, IsADirectoryError):
            # Removed by this change, so nothing of it lands in the merged
            # tree. Failing closed here would refuse every review that deleted
            # a document — the same reason `staged_files` grows an
            # `exclude_deleted`. A DIRECTORY joins it: a declared file set may
            # name one, and a directory holds no text of its own to leak.
            continue
        except UnicodeDecodeError:
            # Bytes that do not decode carry nothing that can leak in TEXT
            # form, the answer `PrivacyScanner.scan_file` already gives a
            # binary file. Counted as looked at, so committing a diagram is
            # not a gate no review can clear.
            found.append((_rel(absolute, Path(root)), ""))
        except OSError as exc:
            return [], Verdict.fail(
                "content this session would merge could not be scanned",
                detail=(
                    f"{_rel(absolute, Path(root))} is inside privacy scope and "
                    f"could not be read ({exc.strerror or exc}). An unanswered "
                    "question is not a pass, and nothing un-writes an "
                    "identifier out of a published history."
                ),
                fixes=("make it readable, then: invariant check privacy.clean",),
            )
    return found, None


#: Said where a store path went unread because the store relaxed its screen.
_STORE_RELAXED_NOTE = (
    "A store path was not screened: the store sets privacy.store.scan: false, "
    "honoured while it has no remote (ADR-014 D8, ruling 10)."
)


def _absolute(ctx: RuleContext, path: Path) -> Path:
    """``path`` made absolute against the call's directory, links resolved."""
    path = Path(path) if Path(path).is_absolute() else Path(ctx.cwd) / path
    try:
        return path.resolve()
    except OSError:  # pragma: no cover - a resolve that cannot answer
        return path


def _store_root_for(ctx: RuleContext, path: Path | None) -> Path | None:
    """The store ``path`` lies in: the project's own, else any store the path
    is in (``store_root_of``); ``None`` for a path in no store."""
    if path is None:
        return None
    absolute = _absolute(ctx, path)
    store = getattr(ctx.manifest, "store", None)
    if store is not None and _is_within(absolute, Path(store.root)):
        return Path(store.root).resolve()
    from .stores import store_root_of

    return store_root_of(absolute)


def _store_screen(
    root: Path, read: Callable[[Path], storescan.StoreScreen]
) -> tuple[storescan.StoreScreen | None, Verdict | None]:
    """The store's privacy screen as ``read`` finds it, ``None`` while its
    relaxation is honoured, or the refusal when its block cannot be read."""
    if storescan.relaxation(root).honoured:
        return None, None
    try:
        return read(root), None
    except ManifestError as exc:
        return None, Verdict.fail(
            "the store's privacy block could not be read, so a store path could not be screened",
            detail=str(exc),
            fixes=(f"fix the privacy block in {Path(root) / 'invariant.yaml'}",),
        )


def _store_leg_content_in_scope(
    ctx: RuleContext,
) -> tuple[list[tuple[str, str, str]], storescan.StoreScreen | None, Verdict | None]:
    """The store leg's part of the review boundary (ADR-014 D9: privacy reads
    every leg), as ``(path, store-relative path, text)``, with the screen to
    read it with.

    The store's docs land on its main line at release, before the review, so
    the content is read from the store's main checkout, where it already is.
    Scope and allow are the store's own privacy block (D8): ``all`` unless the
    store narrows it. The screen is ``None`` while the store's relaxation is
    honoured, and nothing is read.
    """
    leg = _store_leg(ctx)
    if not leg.answerable:
        return [], None, Verdict.fail(
            "the store leg this session would land could not be scanned",
            detail=f"{leg.problem}. An unanswered question is not a pass.",
            fixes=("invariant store status", "invariant session status"),
        )
    screen, refusal = _store_screen(leg.root, storescan.screen_now)
    if refusal is not None or screen is None:
        return [], None, refusal
    found: list[tuple[str, str, str]] = []
    for rel in sorted({change.rel for change in leg.changes}):
        if not screen.covers(rel):
            continue
        path = leg.root / rel
        try:
            found.append((str(path), rel, path.read_text("utf-8")))
        except (FileNotFoundError, IsADirectoryError):
            continue  # removed in the span: nothing of it is on the main line
        except UnicodeDecodeError:
            found.append((str(path), rel, ""))
        except OSError as exc:
            return [], None, Verdict.fail(
                "content this session landed in its store could not be scanned",
                detail=f"{path} is inside privacy scope and could not be read "
                f"({exc.strerror or exc}).",
                fixes=("invariant privacy scan <path>",),
            )
    return found, screen, None


def _privacy_screened_nothing(
    ctx: RuleContext, *, committing: bool, foreign: bool = False
) -> str:
    """Why this call was not screened, in a sentence that is true OF IT.

    One sentence — "nothing in privacy scope was written here" — used to be
    returned on every route that reached the end, including the
    shell-mediated write where it was affirmatively false. That is what let
    BUG_027 survive a long session in which every edit went through a heredoc:
    the gate answered, the answer read like a pass, and nobody re-checked. A
    skip and a pass are different facts (BUG_020), and a skip that misstates
    its own reason is the harder of the two to notice.
    """
    if ctx.is_edit:
        return "nothing in privacy scope was written here"
    if foreign:
        return "not screened: this commit is made in a repository outside the project"
    if committing:
        return "no staged path in this commit is inside privacy scope"
    if not ctx.payload:
        base = str((ctx.session or {}).get("base") or "the base branch")
        return (
            f"no path this session would put into {base} is inside privacy scope"
        )
    if ctx.tool_name == "Bash":
        return (
            "not screened: a shell command is not read as it runs — what it "
            "writes is screened when it is committed"
        )
    if ctx.tool_name:
        return f"not screened: {ctx.tool_name} is not an Edit, a Write or a commit"
    return "not screened: this turn made no Edit, Write or commit"


def _is_within(path: Path, root: Path) -> bool:
    try:
        resolved = Path(path).resolve()
        root = Path(root).resolve()
    except OSError:
        return False
    return resolved == root or root in resolved.parents


def _rel(path: Path, root: Path) -> str:
    try:
        return str(Path(path).relative_to(root))
    except ValueError:
        return str(path)


def _shell_tokens(command: str) -> list[str]:
    """A shell command as words, or nothing when it cannot be read as words."""
    try:
        return shlex.split(command)
    except ValueError:  # unbalanced quotes: nothing here is reliable
        return []


def _is_git_commit(command: str) -> bool:
    """Whether this shell command runs ``git commit``.

    Token-aware rather than a substring test, in both directions: ``git config
    commit.gpgsign false`` is not a commit, and ``git add -A && git commit -m
    …`` — the chained spelling agents actually emit — is. A path-qualified
    ``/usr/bin/git`` counts, and a ``git commit`` inside a quoted string is one
    word and so does not.

    Both halves of ``privacy.clean`` ask through here. A rule whose message
    half and content half disagreed about what a commit is would screen one
    and not the other on the very same call, which is the shape of the defect
    this function was added for (BUG_027).
    """
    saw_git = False
    # The shell's operators split off (BUG_132): `(git commit` and
    # `true;git commit` run git as surely as `git commit` does.
    for token, _ in shell.lex(command):
        if saw_git and token == "commit":
            return True
        if PurePosixPath(token).name == "git":
            saw_git = True
    return False


def _git_command_cwd(command: str, cwd: Path) -> tuple[Path, str | None]:
    """The directory the ``git commit`` in this command actually runs in.

    Returns ``(directory, problem)``. ``problem`` is set when the commit
    redirects git somewhere this will not follow, and the caller fails closed
    on it.

    Read per INVOCATION rather than per command, because the command is
    routinely more than one: ``git add -A && git -C <other> commit -m …`` is
    the chained spelling agents actually emit, and a reader that stopped at
    the first subcommand would resolve the ``add``'s directory and hand it to
    the commit. Only the invocation that commits decides, which is also what
    keeps ``--git-dir`` on a neighbouring ``rev-parse`` from failing a commit
    it has nothing to do with.

    git's own options, ``-C`` cumulative and the subcommand where they stop,
    are read by :func:`shell.git_options`, which the host's placement of a
    shell call reads too (BUG_125).
    """
    tokens = [word for word, _ in shell.lex(command)]
    index = 0
    while index < len(tokens):
        if PurePosixPath(tokens[index]).name != "git":
            index += 1
            continue
        options = shell.git_options(tokens, index + 1, cwd)
        index = options.end
        if index >= len(tokens) or tokens[index] != "commit":
            continue  # some other invocation in the chain; keep looking
        resolved = options.directory
        if options.layout:
            # Held until now: it only matters if this invocation is the commit.
            return resolved, (
                f"{options.layout} points git at a repository this scan does "
                "not follow, so the content this commit would put into history "
                "could not be read."
            )
        if not resolved.is_dir():
            return resolved, (
                f"-C names {str(resolved)!r}, which is not a directory at scan "
                "time, so the content this commit would put into history could "
                "not be read."
            )
        return resolved, None
    return Path(cwd), None


_INLINE_MESSAGE_FIX = "write the message inline with -m '<message>'"

#: The remedy when the ``-F`` file is written by the very command that commits.
#: A retry of the same call cannot help: a denied call never ran, so the file
#: is still missing the next time the hook looks (BUG_067).
_SEPARATE_CALL_FIXES = (
    "write the file in a separate call first, then commit with -F",
    "or " + _INLINE_MESSAGE_FIX,
)

#: Shell words that end one command of a chain, so a ``tee`` stops reading
#: its file arguments there.
_SHELL_SEPARATORS = frozenset({"|", "||", "&&", ";", "&"})

#: An output redirection: ``>``, ``>>`` or ``>|``, with or without its target
#: attached to the operator in the same word.
_OUTPUT_REDIRECT = re.compile(r"(>>|>\|?)(.*)", re.DOTALL)


def _shell_write_targets(tokens: list[str]) -> list[str]:
    """The files a shell command writes, as spelled in its words.

    Deliberately narrow: an output redirection (``>``, ``>>``, ``>|`` — which
    is also how a heredoc-fed ``cat > f <<EOF`` writes) and a ``tee [-a]``
    file argument. Anything else is not recognised, and the caller keeps its
    generic wording for it: a cause named wrongly is worse than one left
    general.
    """
    targets: list[str] = []
    index = 0
    while index < len(tokens):
        token = tokens[index]
        redirect = _OUTPUT_REDIRECT.fullmatch(token)
        if redirect:
            attached = redirect.group(2)
            if attached:
                targets.append(attached)
            elif index + 1 < len(tokens):
                targets.append(tokens[index + 1])
                index += 1
        elif PurePosixPath(token).name == "tee":
            index += 1
            while index < len(tokens) and tokens[index] not in _SHELL_SEPARATORS:
                word = tokens[index]
                if word.startswith((">", "<")):
                    break  # a redirection of tee itself: read it as one
                if not word.startswith("-"):
                    targets.append(word)
                index += 1
            continue
        index += 1
    return targets


def _joined(name: str, base: Path | None) -> Path:
    """``name`` as the shell or git would spell it from ``base``."""
    path = Path(name)
    if not path.is_absolute():
        path = Path(base or Path.cwd()) / path
    return path


#: ``git commit``'s short options that take a value: the rest of the word
#: when there is one, else the next word. git reads a cluster letter by letter
#: and the first of these ends it, which is why ``-am <msg>`` is ``-a -m
#: <msg>`` and ``-mfix`` is ``-m fix`` (AUD-09, BUG_132).
_COMMIT_SHORT_VALUES = {
    "m": "message",
    "F": "file",
    "C": "reuse-message",
    "c": "reedit-message",
    "t": "template",
}

#: Short options whose value is optional and only ever attached (``-u<mode>``,
#: ``-S<keyid>``): the rest of the cluster is theirs, and the next word is not.
_COMMIT_SHORT_OPTIONAL = frozenset("uS")

#: ``git commit``'s long options as git 2.50 lists them
#: (``--git-completion-helper-all``), each with the ``no-`` spellings it
#: accepts. Every spelling is listed so an abbreviation resolves as git's
#: parser resolves it: a unique prefix of one spelling names that option, and
#: ``--mess=<v>`` is ``--message=<v>``.
_COMMIT_LONG_SPELLINGS: dict[str, tuple[str, bool]] = {
    **{
        name: (name, False)
        for name in (
            "quiet", "verbose", "file", "author", "date", "message",
            "reedit-message", "reuse-message", "fixup", "squash", "reset-author",
            "trailer", "signoff", "template", "edit", "cleanup", "status",
            "gpg-sign", "all", "include", "interactive", "patch", "only",
            "no-verify", "dry-run", "short", "branch", "ahead-behind",
            "porcelain", "long", "null", "amend", "no-post-rewrite",
            "untracked-files", "pathspec-from-file", "pathspec-file-nul",
            "allow-empty", "allow-empty-message",
        )
    },
    **{
        "no-" + name: (name, True)
        for name in (
            "quiet", "verbose", "file", "author", "date", "message",
            "reedit-message", "reuse-message", "fixup", "squash", "reset-author",
            "signoff", "template", "edit", "cleanup", "status", "gpg-sign",
            "all", "include", "interactive", "patch", "only", "dry-run",
            "short", "branch", "ahead-behind", "porcelain", "long", "null",
            "amend", "untracked-files", "pathspec-from-file",
            "pathspec-file-nul", "allow-empty", "allow-empty-message",
        )
    },
    "verify": ("no-verify", True),
    "post-rewrite": ("no-post-rewrite", True),
}

#: Long options that take a value, attached with ``=`` or as the next word.
_COMMIT_LONG_VALUES = frozenset(
    {
        "file", "author", "date", "message", "reedit-message", "reuse-message",
        "fixup", "squash", "trailer", "template", "cleanup", "pathspec-from-file",
    }
)

#: Options after which git makes no commit at all: a status run, or help.
_COMMIT_NO_COMMIT = frozenset({"dry-run", "short", "porcelain", "long", "help"})

#: The remedy when git would open an editor on a message it copies.
_KEEP_MESSAGE_FIX = "or add --no-edit to keep the message git copies as it is"


def _commit_long_option(name: str) -> tuple[str, bool] | None:
    """The long option ``name`` spells, as ``(option, negated)``, or None.

    An exact spelling, else a prefix of exactly one spelling, which is git's
    rule. An unknown or ambiguous one is None: git refuses it and commits
    nothing, so nothing it carries reaches history.
    """
    if name in _COMMIT_LONG_SPELLINGS:
        return _COMMIT_LONG_SPELLINGS[name]
    if name == "help":
        return ("help", False)
    found = {_COMMIT_LONG_SPELLINGS[s] for s in _COMMIT_LONG_SPELLINGS if s.startswith(name)}
    return found.pop() if name and len(found) == 1 else None


def _commit_words(command: str) -> tuple[list[str], bool]:
    """The words of the ``git commit`` this command runs, after ``commit``,
    and whether ``commit`` is surely git's subcommand there.

    The words run to the first operator that ends a command (``;``, ``&&``,
    ``||``, ``|``, ``&``, a parenthesis). A redirection and its target are not
    the commit's words. Where the end cannot be told (a newline between
    commands) the words run on: more is read, never less.

    ``commit`` is sure when it is the first word after a ``git`` and git's own
    options, read as :func:`_git_command_cwd` reads them. Otherwise the words
    after the first ``commit`` :func:`_is_git_commit` would see are still
    read, for their messages; but nothing is demanded of them, because
    ``git log --grep commit`` makes no commit at all.
    """
    lexed = shell.lex(command)
    words = [word for word, _ in lexed]
    found: int | None = None
    sure = False
    for index, word in enumerate(words):
        if PurePosixPath(word).name != "git":
            continue
        at = index + 1
        while at < len(words) and words[at].startswith("-"):
            head = words[at].split("=", 1)[0]
            takes_next = head in shell.GIT_LAYOUT_OPTIONS and "=" not in words[at]
            at += 2 if words[at] == "-C" or words[at] in shell.GIT_VALUE_OPTIONS or takes_next else 1
        if at < len(words) and words[at] == "commit":
            found, sure = at, True
            break
    if found is None:
        saw_git = False
        for index, word in enumerate(words):
            if saw_git and word == "commit":
                found = index
                break
            saw_git = saw_git or PurePosixPath(word).name == "git"
    if found is None:
        return [], False
    out: list[str] = []
    rest = iter(lexed[found + 1 :])
    for word, operator in rest:
        if operator and not set(word) & set("<>"):
            break  # ; & && | || ( ): the command ends
        if operator:
            next(rest, None)  # the redirection's target, or a heredoc's tag
            continue
        out.append(word)
    return out, sure


def _changes_directory_before_commit(command: str) -> str | None:
    """The ``cd`` or ``pushd`` this command runs before its ``git commit``.

    A relative ``-F`` path is read against the directory the commit runs in,
    and a directory change earlier in the same command is not followed: the
    shell has not made it yet when the hook runs.
    """
    lexed = shell.lex(command)
    for index, (word, operator) in enumerate(lexed):
        if operator:
            continue
        if word == "commit" and any(
            PurePosixPath(w).name == "git" for w, _ in lexed[:index]
        ):
            return None
        if word in ("cd", "pushd"):
            return word
    return None


@dataclass
class _CommitSources:
    """Where ``git commit`` takes the message from, as its words say.

    The fields hold what git acts on: every ``-m`` since the last
    ``--no-message``, and the last of each other source unless a ``--no-``
    spelling cleared it. ``dropped`` and ``files`` keep what was named besides.
    """

    messages: list[str] = field(default_factory=list)
    #: The ``-m`` values a ``--no-message`` dropped: git does not write them,
    #: and they are read all the same, on the noisy side (DEC_ADR_024_D4).
    dropped: list[str] = field(default_factory=list)
    file: str | None = None
    #: Every ``-F`` the command names, in order, the one git reads included.
    files: list[str] = field(default_factory=list)
    reuse: str | None = None
    reedit: str | None = None
    template: str | None = None
    fixup: str | None = None
    squash: str | None = None
    trailers: list[str] = field(default_factory=list)
    edit: bool | None = None
    amend: bool = False
    #: The options in force after which git makes no commit (``--dry-run``,
    #: ``--short``, …); a ``--no-`` spelling takes its own back.
    status_only: set[str] = field(default_factory=set)

    def set(self, option: str, negated: bool, value: str | None) -> None:
        if option == "message":
            if negated:
                self.dropped.extend(self.messages)  # git writes none of them
                self.messages.clear()
            else:
                self.messages.append(value or "")
        elif option == "trailer":
            self.trailers.append(value or "")
        elif option == "edit":
            self.edit = not negated
        elif option == "amend":
            self.amend = not negated
        elif option in _COMMIT_NO_COMMIT:
            if negated:
                self.status_only.discard(option)
            else:
                self.status_only.add(option)
        else:
            attribute = {
                "file": "file",
                "reuse-message": "reuse",
                "reedit-message": "reedit",
                "template": "template",
                "fixup": "fixup",
                "squash": "squash",
            }.get(option)
            if attribute:
                setattr(self, attribute, None if negated else value)
            if option == "file" and not negated:
                self.files.append(value or "")


def _commit_sources(words: list[str]) -> _CommitSources | None:
    """The message sources ``words`` name, or None when git refuses them.

    Every occurrence counts, in order: ``-m`` is repeatable, ``-F``, ``-C``,
    ``-c``, ``-t``, ``--fixup`` and ``--squash`` keep the last, each
    ``--no-<option>`` clears it, and ``--`` ends the options. A value-taking
    option with no value left is git's refusal: None.
    """
    sources = _CommitSources()
    index = 0
    while index < len(words):
        word = words[index]
        index += 1
        if word == "--":
            break
        if word.startswith("--"):
            name, eq, value = word[2:].partition("=")
            spelled = _commit_long_option(name)
            if spelled is None:
                continue
            option, negated = spelled
            if option in _COMMIT_LONG_VALUES and not negated and not eq:
                if index >= len(words):
                    return None
                value = words[index]
                index += 1
            sources.set(option, negated, value if eq or option in _COMMIT_LONG_VALUES else None)
            continue
        if not word.startswith("-") or word == "-":
            continue  # a pathspec
        for at, letter in enumerate(word[1:], start=2):
            if letter in _COMMIT_SHORT_VALUES:
                value = word[at:]
                if not value:
                    if index >= len(words):
                        return None
                    value = words[index]
                    index += 1
                sources.set(_COMMIT_SHORT_VALUES[letter], False, value)
                break
            if letter in _COMMIT_SHORT_OPTIONAL:
                break
            if letter == "e":
                sources.edit = True
            elif letter == "h":
                sources.status_only.add("help")
    return sources


def _commit_refusal(sources: _CommitSources) -> tuple[str, tuple[str, ...]] | None:
    """Why git, or this scan, will not let these sources through, with the
    remedy; None when the message is the text the command carries.

    git's own refusals first, as git 2.50 makes them: then no commit is made,
    and the refusal says so rather than scanning half of what was given. Then
    every way the message is written where a hook cannot see it: in an editor,
    or from a ``-t`` template (DEC_ADR_024_D4).
    """
    rewords = (sources.fixup or "").startswith(("amend:", "reword:"))
    for group in (
        (("-C", sources.reuse), ("-c", sources.reedit), ("-F", sources.file),
         ("--fixup", sources.fixup)),
        (("-m", sources.messages), ("-c", sources.reedit), ("-C", sources.reuse),
         ("-F", sources.file)),
        (("--squash", sources.squash), ("--fixup", sources.fixup)),
        (
            ("-m", sources.messages if rewords else None),
            (f"--fixup={(sources.fixup or '').split(':', 1)[0]}:", sources.fixup),
        ),
    ):
        given = [name for name, value in group if value is not None and value != []]
        if len(given) > 1:
            return (
                f"git refuses {given[0]} together with {given[1]}, so this "
                "command makes no commit, and which message was meant cannot "
                "be told from it."
            ), ("give the message one way: -m '<message>', or -F <file>",)
    if sources.status_only:
        return None
    carried = bool(sources.messages) or sources.file is not None or sources.reuse is not None
    editor = not carried and not (sources.fixup is not None and not rewords)
    if sources.edit is not None:
        editor = sources.edit
    if editor:
        fixes = (_INLINE_MESSAGE_FIX,)
        copied = sources.amend or sources.reedit is not None or sources.squash is not None
        if not carried and (copied or rewords):
            fixes += (_KEEP_MESSAGE_FIX,)
        return (
            "git opens an editor for this message, and what is written there "
            "is out of a hook's sight. The message would land in history "
            "unscanned."
        ), fixes
    if sources.template is not None and not carried and sources.reedit is None:
        return (
            f"-t names {sources.template!r} as the message's template, and "
            "with no -m or -F git writes it unread by this scan. The message "
            "would land in history unscanned."
        ), (_INLINE_MESSAGE_FIX,)
    return None


def _git_joined(messages: list[str]) -> str:
    """The ``-m`` values as git joins them: each one a paragraph, ended by a
    newline, and a blank line between two. So the last ``-m`` is the last
    paragraph, which is where a trailer block is read (DEC_ADR_024_D2)."""
    joined = ""
    for value in messages:
        if joined:
            joined += "\n"
        joined += value
        if joined and not joined.endswith("\n"):
            joined += "\n"
    return joined


@dataclass(frozen=True)
class _CommitMessage:
    """What a ``git commit`` writes into its message, as far as it is read.

    ``text`` is the message the command carries: every ``-m`` joined as git
    joins them, or the ``-F`` file git reads. ``others`` is text the command
    names that git does not write (a ``-m`` value a ``--no-message`` dropped,
    any other ``-F`` file), each read as a message of its own: reading more
    than git writes is the noisy side. ``trailers`` are the ``--trailer``
    values, each scanned as a line of its own and never admitted as the
    host's trailer. ``problem`` is set when the message cannot be read, and
    the caller fails closed on it; ``fixes`` is its remedy.
    """

    text: str = ""
    others: tuple[str, ...] = ()
    trailers: tuple[str, ...] = ()
    problem: str | None = None
    fixes: tuple[str, ...] = (_INLINE_MESSAGE_FIX,)


def _extract_commit_message(
    command: str, cwd: Path | None = None, shell_cwd: Path | None = None
) -> _CommitMessage:
    """The message a ``git commit`` invocation carries, or why it is unreadable.

    Every source git writes a message from is read or refused
    (DEC_ADR_024_D4): every ``-m`` and ``--message`` in any spelling, the
    ``-F`` file, each ``--trailer``. A message written in an editor or from a
    ``-t`` template, a ``-F`` file absent at hook time or ``-F -`` (stdin,
    which a hook never sees), and any combination git itself refuses set
    ``problem``. The caller fails closed on it: the scan's subject exists and
    could not be looked at, and an unanswered question is not a pass (AUD-09).

    Text git copies from a commit the repository already holds (``-C``,
    ``--amend --no-edit``, the subject ``--fixup`` and ``--squash`` name) is
    not read: it puts nothing into history that is not there already.

    ``cwd`` is where git reads a relative ``-F`` path (``-C`` applied);
    ``shell_cwd`` is where the shell resolves a relative redirection target.
    """
    if not _is_git_commit(command):
        return _CommitMessage()
    words, sure = _commit_words(command)
    sources = _commit_sources(words)
    if sources is None:
        return _CommitMessage()
    if not sure:
        sources.status_only.add("unsure")
    refusal = _commit_refusal(sources)
    if refusal is not None:
        return _CommitMessage(problem=refusal[0], fixes=refusal[1])
    moved = _changes_directory_before_commit(command)
    for name in sources.files:
        if moved and name not in ("", "-") and not Path(name).is_absolute():
            return _CommitMessage(
                problem=(
                    f"-F names {name!r}, a relative path, after this same "
                    f"command changes directory with {moved}. Which file git "
                    "reads cannot be told before the command runs, and the "
                    "message would land in history unscanned."
                ),
                fixes=("give -F an absolute path", "or " + _INLINE_MESSAGE_FIX),
            )
    others = list(sources.dropped)
    text = _git_joined(sources.messages)
    for index, name in enumerate(sources.files):
        message, problem = _read_commit_message_file(name, cwd)
        if problem and name not in ("", "-") and _written_by(
            _shell_tokens(command), _joined(name, cwd), shell_cwd or cwd
        ):
            return _CommitMessage(
                problem=(
                    f"-F names {name!r}, which this same command writes. A hook "
                    "runs before the command, so the file cannot exist at scan "
                    "time, and the message would land in history unscanned."
                ),
                fixes=_SEPARATE_CALL_FIXES,
            )
        if problem:
            return _CommitMessage(problem=problem)
        if sources.file is not None and index == len(sources.files) - 1:
            text = message  # the last -F, which git reads
        else:
            others.append(message)
    return _CommitMessage(text=text, others=tuple(others), trailers=tuple(sources.trailers))


def _written_by(tokens: list[str], path: Path, shell_cwd: Path | None) -> bool:
    """Whether one of the command's own writes lands on ``path``."""
    wanted = os.path.realpath(path)
    return any(
        os.path.realpath(_joined(target, shell_cwd)) == wanted
        for target in _shell_write_targets(tokens)
    )


def _read_commit_message_file(name: str, cwd: Path | None) -> tuple[str, str | None]:
    """A ``git commit -F`` message, read the way git itself would."""
    if not name:
        return "", "-F names no file"
    if name == "-":
        return "", (
            "-F - reads the message from stdin, which a hook cannot see. "
            "The message would land in history unscanned."
        )
    try:
        # Bytes, not read_text: universal newlines would turn a lone carriage
        # return into a line break git never makes, and privacy.clean's
        # trailer reading must see the lines git will write (DEC_ADR_024_D2).
        return _joined(name, cwd).read_bytes().decode("utf-8"), None
    except (OSError, UnicodeDecodeError):
        return "", (
            f"-F names {name!r}, which could not be read at scan time. The "
            "message would land in history unscanned."
        )
