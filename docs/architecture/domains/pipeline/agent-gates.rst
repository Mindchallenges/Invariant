Agent-role gates
================

A second pair rides the same injection, and **both hang on the landing
state's entry** — ``agents.review_agent_ran`` and, despite its name,
``agents.design_agent_ran``. Neither guards the state it is named after, and
that is two decisions rather than one: where the design gate can be satisfied
at all (ADR-003 D2), and which EDGES a gate ought to fire on (BUG_037). The
second bullet below argues both, including the history — these were the review
state's exit gates until BUG_037 moved them, and the sentence you are reading
said so for longer than it was true. They read the subagent invocations the
host recorded as pipeline evidence, keyed by ``agents.roles.<role>`` in the
manifest.

They exist because installing an agent and using one are different events, and
only the second changes any outcome. A project can carry four correctly
installed agents and never dispatch one.

A third rides the same entry where the project arms it:
``agents.judge_agent_ran`` (ADR-040 D6, :need:`DEC_ADR_040_I2`), keyed by
``agents.roles.judge``. Where a judge role is configured the judge records the
guideline verdicts and the review agent lands, so the gate asks that a judge
ran, never who recorded a verdict. It is injected on every machine with a
``review``-role state, the states a verdict is accepted in (DN-2 widened to
``review`` or ``judge``), and is N/A where no judge is configured, which is
the engine's default, and where no guidelines ruleset is. Unlike the other
two it blocks in ``standard`` and ``strict``: a project that arms the judge
has said it always runs.

The loop it closes (ADR-040 D7). The parent dispatches; no subagent dispatches
another. A fail's kind of fix is the rule's ``fix``, ``design`` or ``local``,
which ``invariant guidelines show`` prints.

.. mermaid::

   flowchart TD
       B["feature-architect builds, advances to reviewing"] --> J["guideline-judge records the verdicts"]
       J --> L["compliance-reviewer reads them"]
       L -->|"all pass"| C["lands: committed"]
       L -->|"local fails"| LF["fixes them, hands back REJUDGE"]
       LF --> J
       L -->|"design fails"| DF["advances reviewing to refactor (red where behaviour changes), hands back DESIGN-FIX"]
       DF --> A["feature-architect: design documents first, then code and tests, back to reviewing"]
       A --> J
       L -->|"ADR-worthy, or an owner: user rule"| U["the user"]

Six properties, each deliberate:

- **The design gate applies only where a design state exists.** Both gates
  hang on landing, but a machine receives ``agents.design_agent_ran`` only if it
  declares a ``design``-role state; ``agents.review_agent_ran`` needs only the
  landing state it rides. ``chore`` declares no design state, so it carries the
  review-agent gate (and the judge gate) alone — the same boundary the read gate has always had.
  When the design gate lived on the design state that boundary held by
  construction; moving it to landing silently widened it to every machine, and
  a ``LICENSE``-only chore needed ``--force`` to land (BUG_064, ADR-003 D2
  amendment). The decision is made at injection, not by the rule answering
  "not applicable", so ``invariant pipeline gates`` does not list the gate on a
  machine that cannot owe it. Shipped result: ``tdd``, ``bugfix``, ``spec-first``,
  ``docs`` and ``docs-project`` carry both; ``chore`` carries the review-agent gate; ``none`` carries
  neither. The judge gate rides every one of them with a ``review``-role state,
  ``chore`` included.

- **Two events, not one: the dispatch and the actor.** A dispatch is observed
  from the *parent's* tool call. An agent that starts its own session and
  pipeline has neither at that moment, so the dispatch has no destination and
  no better lookup invents one — the agent that *created* a pipeline could not
  be evidence for it (BUG_028). The actor can be observed instead: Claude Code
  stamps the acting agent's type onto every hook payload, including the ones
  the subagent's own tool calls raise, so a ``feature-architect`` that runs
  ``pipeline start`` and then writes an ADR records itself in the pipeline it
  made. Both land in ``agents_run``; ``agents_run_how`` keeps them apart, because
  ``dispatch`` proves somebody asked for the agent and ``actor`` proves the agent
  worked here, and only the second answers "did the design happen in this
  pipeline". A host that cannot name the actor omits the key and loses that
  route only.

- **The design gate does not guard the design state.** It cannot: the host
  records a dispatch when the subagent *returns*, so a design agent driving its
  own pipeline can never have its own dispatch on record before it advances out
  of designing. Placed there the gate was unsatisfiable for the one actor it
  names, and ``--force`` was the only route past it. The landing edge is the
  earliest boundary a *different* actor drives, which is what makes the
  evidence available. The cost — the gate guards landing rather than leaving
  design — is accepted in ADR-003 D2. Contrast ``docs.read_architecture``, which
  stays on the design state's exit because a read is recorded the moment it
  happens, while the agent is still running.

  The actor route weakens this premise and is recorded as doing so, rather
  than quietly acted on: an actor reading IS available while the agent is still
  running, exactly like a docs read, so the reason the gate sits at the review
  boundary no longer holds for a design agent that drives its own pipeline. It
  still holds for one dispatched into a pipeline it does not act in. Moving the
  gate is an ADR-003 D2 decision and has not been made here; what has changed
  is that it is now a choice rather than a constraint.

  Where these gates HANG has since changed, and it is not that decision. They
  were the review state's exit gates and are now the landing state's entry
  gates. On ``reviewing → committed`` — the edge ADR-003 D2 is about — the moment
  and the obligation are identical; what stopped is their firing on
  ``reviewing → red`` and ``reviewing → refactor``, which are not landing anything
  (BUG_037). D2's own sentence is "the gate guards landing rather than leaving
  design"; this is that sentence made true of the machine as well as of the
  prose.

- **Advisory in every shipped profile, including ``strict``** (the design
  and review gates; the judge gate is the exception above). The engine can
  prove an agent *ran*; it cannot prove one was *needed*. A one-line fix made
  inline is a legitimate exception, and a gate that legitimate work has to
  override routinely is what teaches people to reach for ``--force`` on the gates
  that do matter.

- **An unconfigured role skips rather than passes.** A project with no review
  agent should see the gate report "not applicable", not report green. Those
  are different facts and ``Verdict.skipped`` keeps them apart.

- **A wrong agent does not satisfy a role.** The failure names what did run, so
  "I dispatched the curator" reads as the miss it is rather than as silence.

Warned before the dispatch, not only after it
---------------------------------------------

A dispatch made while the session has no pipeline is recorded nowhere, because
there is no pipeline for it to be evidence in. The PostToolUse notice ("was
NOT recorded as evidence: session … has no pipeline running") says so, but
only after the agent has done its work. For a gated role the cost is a full
re-dispatch: a pipeline started later finds its ``agents.*_ran`` gate unmet.
``agents.gated_dispatch_has_pipeline`` says it at PreToolUse instead, when
starting the pipeline first is still cheap (IDEA_020).

.. mermaid::

   sequenceDiagram
       participant H as Claude Code
       participant R as rules
       participant P as pipeline
       H->>R: PreToolUse (Agent/Task, subagent_type)
       R->>R: gated_roles_of(agent) over agents.roles
       alt gated role, session bound, no pipeline
           R-->>H: [warn] … will NOT count as evidence — try: pipeline start --methodology <m>
       else otherwise
           R-->>H: silent
       end
       Note over H: the dispatch runs either way
       H->>P: PostToolUse: record_agent_run (unchanged)

- **A rule, not a branch in the host.** Bound to ``pre-tool-use`` at ``warn`` in
  every shipped profile, so ``_pre_tool_use`` delivers it through the same
  ``v.warns`` path as any other advisory, and a project can retune it in its
  manifest. A hard-coded host branch would have been one fewer contract key,
  but nobody could turn it down, it could not be acknowledged or stood down,
  and it would sit beside the gates it describes instead of in the same
  registry. Never blocking is a decision, not a default: the dispatch is
  legitimate, and the engine cannot tell that the agent will not start the
  pipeline itself.
- **One reading of the role mapping.** The rule asks ``gated_roles_of``, which
  reads ``agents.roles.<role>`` through the helper the role gates read, and
  ``GATED_ROLES`` names which role each gate reads: ``design``, ``review``
  and ``judge``. An agent in an ungated role
  (the backlog curator) gets nothing. A role whose gate is ``off`` gets nothing
  either, because that gate asks for no evidence.
- **One answer to "which agent is this dispatch".** ``AGENT_TOOLS`` and
  ``dispatched_agent`` live in ``core/rules``, and the PostToolUse recording uses
  the same two. Reading ``tool_input.subagent_type`` from a rule widened the
  normalised payload contract (see ``overview.md``, ``hosts/``).
- **Same conditions as the PostToolUse notice.** No session bound to the call
  means no warning: nobody is working under the gates. "No pipeline" is what
  ``record_agent_run`` calls ``NO_PIPELINE``: no current pipeline record. A
  dispatch whose brief names another live session's worktree is judged
  against that session, because the rule context resolves through
  ``resolution_for_payload``. A dispatch from a host rooted in another
  repository is judged in the project its brief names, when the brief places
  it there (ADR-011). The hook re-roots the whole call before this rule runs,
  so the rule needed no change. An unplaced dispatch stays in the host's
  project and resolves as it always did.
- **Quiet under a stand-down, like any other rule.** The open question was
  whether an advisory should still speak. It does not. A stand-down that holds
  now also holds over the pipeline started next, so the gate the warning is
  about would be stood down too.
- **Session-recorded runs are not carried over.** Evidence is per-pipeline on
  purpose. The warning makes the loss visible early; it does not change it.
