.. _adr-039:

ADR-039 — Effort is chosen per role and per kind of work, configured beside the model, and checked as evidence
==============================================================================================================

.. dec:: Effort is chosen per role and per kind of work, configured beside the model, and checked as evidence
   :id: DEC_ADR_039
   :status: accepted
   :amends: DEC_ADR_012_D1, DEC_ADR_012_D9, DEC_ADR_030_D4, DEC_ADR_030_D6
   :affects: COMP_HOSTS_CLAUDE_CODE, COMP_HOSTS_CLAUDE_CODE_LAUNCH, COMP_HOSTS_CLAUDE_CODE_TELEMETRY, COMP_CORE_MANIFEST, COMP_CORE_RULES, COMP_CORE_STATS, COMP_DOMAINS_PIPELINE, COMP_CORE_QUEUE, COMP_DOMAINS_QUEUE, COMP_DATA_AGENTS, COMP_ORACLE_STARTSESSION, COMP_CLI_MAIN

   - **Status:** Accepted (2026-12-05, :ref:`ruling 8 <adr-039-ruling-8>`).
     The rulings below are the user's, from an interview on 2026-12-04 and
     2026-12-05, in the session that writes this record (977e768a).
     Increment 1 is built (:need:`DEC_ADR_039_I1`); increments 2 to 4
     are queued.
   - **Date:** 2026-12-04
   - **Backlog:** none; the user's ask in a hand-started session.
   - **Amends:** :ref:`ADR-030 <adr-030>` D6 (every window runs on
     ``--model``): every window now carries ``--effort`` beside it.
     ADR-030 D4 (the audit's one reader on the way into a rule): a second
     fact is derived from the audit record the same way (D6 below).
     :ref:`ADR-012 <adr-012>` D1 items 1 and 2 and D9 (a verdict is no
     function of the tier or the recorded model; a tier is a hint no gate
     reads): the tier still names no model in the engine, but it now selects
     an effort level, and D6 below is a gate whose outcome that level and the
     recorded effort move. The amendment notes on those decisions are
     written when increment 4 is built, as ADR-030 D4's were.

Context
-------

The user suspected (2026-12-04) that "every session and subagent runs on
Opus at medium effort, never high, though complex design decisions need
deeper thinking". The audit in session 977e768a confirmed it.

**What ran.** This project's host transcripts of the last 30 days record an
effort on every response. About 4,800 top-level responses: all ``medium``.
About 21,000 subagent responses (Opus, Sonnet, Fable): all ``medium`` but two
Sonnet responses at ``high``, both in runs the user stopped. No response ran
at ``high`` in a window, and none at ``xhigh`` or ``max`` anywhere. The last
Haiku response is dated 2026-11-21, the episode ADR-030 answered.

**Why.** invariant chooses a model and never an effort:

- Every window, whoever opens it (``oracle start-session``, ``session
  next``, the oracle's crash resume, ``session handoff``, the dashboard's
  terminal step), is built by ``plan_launch`` with ``--model`` from
  ``host.window_model`` and no ``--effort``.
- ``HOST_MARKERS`` unsets ``CLAUDE_EFFORT`` (BUG_069) so a successor does not
  inherit its launcher's level. Right, but it leaves the successor on the
  host's own default, which is ``medium``.
- The user's ``~/.claude/settings.json`` says ``effortLevel: high`` since
  2026-11-21, yet a fresh headless ``claude -p`` probe reported
  ``CLAUDE_EFFORT=medium``; the same probe with ``--effort high`` reported
  ``high``. A level set only in the host's own settings is not one invariant
  can rely on.
- A neutral agent source states a ``tier`` (feature-architect and
  bug-reproducer ``deep``, compliance-reviewer and backlog-curator
  ``standard``). ``render_agent`` writes only the ``host.tier_map`` model
  line, and the source refuses ``model`` by name, so an agent file carries
  no effort and every subagent inherits its parent's ``medium``.
- Queue entries, work items and configuration have no effort field. Pipeline
  audits and stats record each run's model, never its effort, so no gate can
  tell how deeply a design decision was thought through.

invariant is model-agnostic by design: depth comes from the role and the
work, never from pinning a model.

Rulings
-------

.. _adr-039-ruling-1:

**Ruling 1 — the role defaults.** Asked what the default effort per role
should be, the user chose: "Deep high, rest medium". Windows (main sessions)
run at ``high``; the ``deep`` tier (feature-architect, bug-reproducer) at
``high``; the ``standard`` tier (compliance-reviewer, backlog-curator) at
``medium``.

.. _adr-039-ruling-2:

**Ruling 2 — who raises it.** The user chose: "Work kind + session".
Configured per kind of work (ADR, design, bugfix, chore) on the item or queue
entry, and a session may also raise it when it meets a design decision.
Never lowered below the role default.

.. _adr-039-ruling-3:

**Ruling 3 — where it lives.** The user chose: "Tier → effort, layered
config": a tier-to-effort map and a window effort in the layered
configuration (user, store, project) beside ``host.tier_map``; templates keep
stating only a neutral tier.

.. _adr-039-ruling-4:

**Ruling 4 — evidence.** The user chose: "Record and gate". Audits and stats
record each run's effort; a gate refuses a design or ADR verdict produced
below the configured level, the way the forbidden-model list works.

.. _adr-039-ruling-5:

**Ruling 5 — the raised levels.** Offered "ADR max, design xhigh", the user
answered: "I accept your recommendation, but this has to configure about
losing the variant yaml file". Read as: the levels are the recommended
defaults (ADR work at ``max``, design increments and non-trivial bugfix
designs at ``xhigh``), and they must be configurable in invariant's yaml
configuration rather than fixed in code.

.. _adr-039-ruling-6:

**Ruling 6 — the model map stays.** The user chose: "Keep it, effort beside
it". ``host.tier_map`` remains an optional operator setting; effort is the
policy's lever; no new model pins are added.

.. _adr-039-ruling-7:

**Ruling 7 — the gate's force.** The user chose: "Refuse, user may waive".
A run below its required level is refused, as a forbidden model is; the user
can waive it with a recorded ruling.

.. _adr-039-ruling-8:

**Ruling 8 — acceptance.** Shown the written record with its green docs
build, the user chose: "Accept + queue incs 1-4 auto". The record is
accepted and its four increments go on invariant's queue as auto entries.

Decisions
---------

.. dec:: Effort is a role setting in the layered configuration, beside the model
   :id: DEC_ADR_039_D1
   :status: accepted
   :part_of: DEC_ADR_039
   :affects: COMP_HOSTS_CLAUDE_CODE, COMP_CORE_MANIFEST, COMP_CLI_MAIN

   - ``host.window_effort`` (default ``high``) and ``host.tier_effort``
     (default ``deep: high``, ``standard: medium``, ``light: medium``) sit
     beside ``host.window_model`` and ``host.tier_map``, and resolve the same
     way: the repository's level, then the store's, then the user's
     ``defaults:``, then the adapter's default. Both are ``null`` in the
     engine's defaults, which means the host adapter's, as
     ``host.window_model`` is (:need:`DEC_ADR_030_D2`); the defaults live in
     the host adapter beside ``WINDOW_MODEL``, and the engine names no level
     of its own (rulings 1, 3). A ``tier_effort`` entry for a tier the map
     leaves out takes the adapter's entry for that tier.
   - **Where they are documented and refused.** ``core/manifest`` adds the
     two keys to the ``host`` keys it reads (any other host key is still
     refused by name) and refuses a wrong shape at load, naming the key:
     ``window_effort`` is null or one line of text, ``tier_effort`` a mapping
     whose keys are tiers (``TIERS``) and whose values are each one line of
     text, as ``tier_map`` is. :doc:`/architecture/manifest` documents them
     beside the window model and the forbidden list.
   - **The levels are the host's.** The adapter supplies their names and
     their order (for Claude Code ``low < medium < high < xhigh < max``, the
     values ``claude --effort`` takes), as an ordered sequence. Core holds no
     level name, so the manifest never judges what a value says; a name the
     host does not know is refused, naming the host's levels, wherever the
     CLI resolves a level for the host (a launch, an agent render, the gate's
     inputs), and ``doctor`` reports it. Comparing two levels is their
     positions in that sequence, which the CLI hands to whoever compares (D2,
     D6); the engine never orders levels itself.
   - The neutral agent source is unchanged: it states a ``tier``, never an
     effort or a model, and ``core/agents`` refuses an ``effort`` key as it
     refuses ``model`` (ADR-012 D1 item 3, D8).

.. dec:: A kind of work raises the level, configurably, and never lowers it
   :id: DEC_ADR_039_D2
   :status: accepted
   :part_of: DEC_ADR_039
   :affects: COMP_CORE_MANIFEST, COMP_CORE_QUEUE, COMP_DOMAINS_QUEUE, COMP_CMD_QUEUE, COMP_CMD_SESSION, COMP_CMD_PIPELINE, COMP_DOMAINS_PIPELINE, COMP_HOSTS_CLAUDE_CODE

   - ``effort.kinds`` in the layered configuration maps a kind of work to a
     level: defaults ``adr: max``, ``design: xhigh`` (non-trivial bugfix
     designs included), nothing else (ruling 5). Like the D1 keys it is
     ``null`` in the engine's defaults, meaning the host adapter's map, so
     the shipped levels live in the adapter; a user may change or extend the
     map in invariant's yaml at any level, and a level given replaces the
     whole map, as any mapping does. Its values are the host's level names,
     resolved and refused as D1 says.
   - **How a kind is named** (*design reading*). A kind is a word. A queue entry carries it as
     an optional ``kind`` (``invariant queue add --kind <kind>``); an older
     reader keeps it as an unknown key (BUG_061). A work item carries it as
     a free field, set with ``invariant item set <id> --field kind=<kind>``
     (:need:`DEC_ADR_023`), so items need no new machinery. An entry naming
     no kind takes its item's. A kind the map does not name raises nothing
     and is said in the command's notes, not refused, so ``bugfix`` and
     ``chore`` are kinds with no raise until a user maps them.
   - **How a pipeline knows its kind** (*design reading*, open to the
     user's overruling). ``invariant pipeline start`` records
     the kind on the pipeline (``--kind``, else the kind of the queue entry
     the session was launched for, else none), and ``pipeline status`` shows
     it; the gate of D6 reads the recorded kind, never the queue.
   - **The raise.** A window launched for the entry (``session next``, the
     crash resume) runs at the higher of ``host.window_effort`` and the
     kind's level, and the deep-tier agents of its pipeline at the higher of
     their tier's level and the kind's. A kind never lowers a role default
     (ruling 2). A rendered agent file holds its tier's level (D4), so the
     raise reaches a subagent through its dispatch: Claude Code's agent
     dispatch takes an ``effort`` parameter, which the parent sets as the
     templates instruct (D3).

.. dec:: A session may raise the level when it meets a design decision
   :id: DEC_ADR_039_D3
   :status: accepted
   :part_of: DEC_ADR_039
   :affects: COMP_DATA_AGENTS, COMP_HOSTS_CLAUDE_CODE

   - A session that meets an ADR-worthy or design decision mid-task
     launches its design agent at that kind's level, and may queue its
     successor with the kind named. The agent templates' parent instructions
     say when and how, naming the configuration keys, never a level; the
     session never lowers a level (ruling 2).
   - A session cannot change its own window's level once running; its raise
     acts through the agents it launches and the successor it queues.

.. dec:: Every launch names its level; nothing is left to the host's default
   :id: DEC_ADR_039_D4
   :status: accepted
   :part_of: DEC_ADR_039
   :amends: DEC_ADR_030_D6
   :affects: COMP_HOSTS_CLAUDE_CODE_LAUNCH, COMP_HOSTS_CLAUDE_CODE, COMP_ORACLE_STARTSESSION, COMP_CLI_MAIN

   - ``plan_launch`` takes ``effort`` beside ``model``, and every window
     carries ``--effort <level>``; every preview shows it. The CLI resolves
     the level at the window's root as it resolves the model
     (``_window_model``): the person's choice, else the entry's raise (D2),
     else ``host.window_effort``. ``CLAUDE_EFFORT`` stays in
     ``HOST_MARKERS`` and unset (BUG_069), now harmlessly, since the flag
     sets the level.
   - ``render_agent`` writes an ``effort:`` frontmatter line from
     ``host.tier_effort`` beside the ``model:`` line, so an agent no longer
     inherits its parent's level. The installed-copy check treats it as a
     rendered hint, as it treats the model line (``tier hint moved``, not
     drift).
   - ``oracle start-session`` takes ``--effort``, as it takes ``--model``;
     the ``Starter`` carries the person's text and the prepared answer's
     level and names no level itself, as :need:`DEC_ADR_030_D6` says of the
     model. The host's own settings file is never relied on (Context).

.. dec:: Each run's effort is recorded beside its model
   :id: DEC_ADR_039_D5
   :status: accepted
   :part_of: DEC_ADR_039
   :affects: COMP_HOSTS_CLAUDE_CODE_TELEMETRY, COMP_HOSTS_CLAUDE_CODE, COMP_DOMAINS_PIPELINE, COMP_CORE_STATS, COMP_DOMAINS_STATS

   - The Claude Code telemetry reads the effort the host records on each
     response, a window's and a subagent's. The pipeline's audit record
     (``evidence["audit"]``) keeps each agent's observed levels beside its
     observed models, and the host's verdict stamp
     (``stamp_verdict_agent``) adds the level beside ``model``; both are
     additive keys a record without them loads without. ``invariant stats``
     shows launches per agent by model and effort (ruling 4).

.. dec:: A design or ADR verdict produced below its required level is refused, and the user may waive it
   :id: DEC_ADR_039_D6
   :status: accepted
   :part_of: DEC_ADR_039
   :amends: DEC_ADR_012_D1, DEC_ADR_012_D9, DEC_ADR_030_D4
   :affects: COMP_CORE_RULES, COMP_DOMAINS_PIPELINE, COMP_ORACLE_GATES, COMP_CLI_MAIN

   - **What is judged** (*design reading*, open to the user's overruling).
     The design-role gate, ``agents.design_agent_ran``,
     in a pipeline: a design agent's run is what a design or ADR verdict is
     (rulings 4, 7). Its required level is the higher of its tier's level
     (D1) and the level of the pipeline's recorded kind (D2). The review and
     repro agents and the window are recorded (D5) and not gated.
   - **How, the way the forbidden-model check does** (:need:`DEC_ADR_030_D4`,
     :need:`DEC_ADR_030_D5`). The CLI hands ``RuleContext`` the host's
     ordered levels and each design agent's required level, as it hands the
     forbidden list. In ``__post_init__``, beside ``_forbidden_runs`` and
     before ``_without_audit`` removes the record, one more fact is derived:
     each audited agent whose lowest observed level sits below its required
     one, with both levels. The gate fails naming them, and the failure
     carries the ``block`` floor (``Verdict.floor``), so it stops the
     advance in every profile; a role member that ran at its level still
     counts. A gate the project turned off stays off.
   - A run with no recorded effort, or one the host's order does not hold,
     is not refused on that ground; it is reported by ``pipeline status``,
     as a run with no known model is (``unchecked_agents``).
   - **The waiver.** The user waives a refusal with the recorded route the
     forbidden-model failure names: a forced advance with its reason
     (``invariant pipeline advance <state> --force --reason``), which is the
     user's alone (:need:`DEC_ADR_037_D21`); a session never forces its
     own.
   - **ADR-012 D1 and D9, as amended.** A verdict still depends on no
     model, host or tier except through the derived facts: whether the
     forbidden list holds a recorded model, and whether a recorded level is
     below the required one. The D1 test's ``ALLOWED_READS`` names the new
     derivation, and its replays show the level alone moving an outcome.

.. dec:: The model map stays an optional operator setting
   :id: DEC_ADR_039_D7
   :status: accepted
   :part_of: DEC_ADR_039
   :affects: COMP_HOSTS_CLAUDE_CODE

   - ``host.tier_map`` keeps mapping tiers to models where an operator sets
     it; this record adds no model pin, and depth is asked for through
     effort (ruling 6).

Increments
----------

.. list-table::
   :header-rows: 1

   * - Increment
     - Builds
   * - 1
     - Configuration and launch: ``host.window_effort``, ``host.tier_effort``,
       the host's level vocabulary, ``--effort`` on every window and
       ``oracle start-session``, ``effort:`` in rendered agents (D1, D4, D7).
       **Built** (:need:`DEC_ADR_039_I1`).
   * - 2
     - Kinds of work: ``effort.kinds``, the kind on queue entries and items,
       the kind recorded on a pipeline, the raise at launch and at dispatch,
       the templates' raise instructions (D2, D3).
   * - 3
     - Evidence: effort in telemetry, pipeline audits and stats (D5).
   * - 4
     - The gate and its waiver, and the amendment notes on ADR-012 D1 and D9
       and ADR-030 D4 (D6).

.. dec:: ADR-039 increment 1 as built: the level settings, the host's levels, --effort on every window, effort in rendered agents
   :id: DEC_ADR_039_I1
   :status: accepted
   :part_of: DEC_ADR_039
   :affects: COMP_CORE_MANIFEST, COMP_CORE_AGENTS, COMP_HOSTS_CLAUDE_CODE, COMP_HOSTS_CLAUDE_CODE_LAUNCH, COMP_HOSTS_ASSETS, COMP_ORACLE_STARTSESSION, COMP_ORACLE_TUI, COMP_ORACLE_WEBACTIONS, COMP_CLI_MAIN

   The build settles what :need:`DEC_ADR_039_D1`, :need:`DEC_ADR_039_D4`
   and :need:`DEC_ADR_039_D7` left to it. Every item below is a *design
   reading*; none changes a ruling.

   - **Where the levels live.** ``hosts/claude_code_launch`` owns
     ``EFFORT_LEVELS`` (``low``, ``medium``, ``high``, ``xhigh``, ``max``,
     lowest first), because they are the values ``claude --effort`` takes,
     and ``require_known_effort``, which refuses any other text naming
     them. ``hosts/claude_code`` re-exports the sequence and holds the
     defaults beside ``WINDOW_MODEL``: ``WINDOW_EFFORT`` (``high``) and
     ``TIER_EFFORT`` (``deep: high``, ``standard: medium``, ``light:
     medium``), with ``window_effort(manifest)`` and ``tier_effort(manifest,
     tier)`` resolving the configured value over them. No engine module
     names a level, and no code compares two of them in this increment.
   - **The window.** ``plan_launch`` takes ``effort`` and writes ``--effort
     <level>`` right after ``--model <model>``, before the first prompt; it
     refuses a level the host does not know before any plan is built, so a
     window is checked whoever builds its plan. ``None`` writes no flag (a
     plan built outside the CLI's windows). The CLI resolves the level with
     ``_window_effort(root, chosen)``, kept apart from ``_window_model`` so
     that function's answer is unchanged: the person's choice, else
     ``host.window_effort`` at ``root`` over the user level, else the
     adapter's. A configured level the host does not know refuses the
     window; a root whose configuration does not load takes the adapter's
     level, as it takes the adapter's model.
   - **The start.** ``oracle start-session --effort <level>`` is the
     person's choice, and the answer carries ``effort`` beside ``model``.
     ``Starter.prepare`` takes the level as its sixth argument, and
     ``prepare_in`` and ``again`` carry it; the TUI's Start and the page's
     confirm bind the level the confirm showed, the page's nonce through
     its bound command, as they bind the model. Neither surface gains an
     effort field: the command line shown carries ``--effort``.
   - **The agent.** ``TierHint`` carries ``effort``: a tiered agent's
     ``host.tier_effort`` entry, else the adapter's entry for that tier, so
     every tiered library agent renders an ``effort:`` line, after the
     ``model:`` line where there is one, else after ``tools:``. An agent
     with no tier renders none. A level the host does not know refuses the
     render, naming the key and the host's levels, so ``agents install``,
     ``agents show`` and ``doctor``'s ``library agents current`` row refuse
     it alike.
   - **The installed copy.** ``hosts/assets`` reads the ``model`` and
     ``effort`` lines as the rendered hints: an untouched copy differing
     from today's render only in them reads ``tier hint moved``. A copy
     installed before this increment therefore reads ``tier hint moved``,
     current to ``agents.rendered_current``, until ``invariant agents
     install`` runs; this repository's copies are re-rendered in the main
     checkout after the merge, as :need:`DEC_ADR_030_D8` did for the model.
   - **Doctor.** ``ClaudeCodeHost.verify`` adds an ``effort levels`` row:
     it passes naming the window's level and each tier's, and fails naming
     each key whose level the host does not know, with the host's levels.
   - **The neutral source.** ``core/agents`` refuses ``effort`` in a source,
     beside ``model``, and in an overlay, beside ``tier``.

