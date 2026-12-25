The agent hosts
===============

.. sub:: The agent hosts
   :id: SUB_HOSTS
   :part_of: SYS_INVARIANT
   :uses: SUB_ENGINE, SUB_SHIPPED_DATA

   ``src/invariant/hosts/``: everything that knows Claude Code, its windows, tmux
   and Terminal. Another host would be another set of modules here. It holds no
   rule of its own.

A host adapter translates between an agent host's extension points and the
CLI. For Claude Code that means hook payload parsing, the hook JSON response
shape (``permissionDecision``, ``additionalContext``), agent and command file
installation, and ``settings.json`` wiring.

``hosts/`` own hook *transport* — payload parsing, response shape, settings
wiring. A normalised payload dict travels upward, and ``cli/`` and ``core/rules``
read documented keys from it; no layer above ``hosts/`` knows the hook
*protocol*. The keys are the contract, and they are listed in exactly one
place — ``core.rules.NORMALISED_PAYLOAD_KEYS`` — so that this document and the
host adapters cannot drift apart about what a host owes the engine.

This rule replaces a stronger one, "Nothing above ``hosts/`` is aware of hook
schemas", which the code had already departed from. ``Context.session_for_payload``
reads ``tool_input.file_path`` and ``RuleContext`` reads ``tool_name``, ``tool_input``
and ``target_path``; all are above ``hosts/``. The departure was deliberate and a
shipped fix depends on it — BUG_010's fix (faa4de0) attributes a hook's
evidence to the right project *by the path the call itself names*, which is
only available from the payload. ADR-011 extends the same reading across
projects: a call whose path lies in another project's live session worktree
is handled in that project. The CLI decides that (``Context.for_payload``)
before the host adapter sees the call. The adapter learns only that a call
was ``unplaced``, which it says out loud and records nowhere. It never resolves
a second manifest itself. Leaving the old sentence standing meant the
authoritative map stated a rule a reader enforcing it would have used to
"correct" a working fix by reverting it (BUG_022). What a host adapter owes is
now an explicit normalisation obligation rather than an implied one, which is
what a second agent host would need in order to be written at all. The
restatement is recorded as ADR-003 D4.

The arrow runs the other way too, and one case makes it load-bearing. When a
host adapter DECIDES something a rule will later re-decide, the question has to
be asked through the rule's own helper rather than reimplemented next to it.
``_post_tool_use`` needs to know whether a ``Read`` it is about to discard would
have been evidence for ``docs.read_architecture``, so it calls
``core.rules.is_architecture_doc`` — the same function the gate matches with.
Two local answers to "is this an architecture doc" is exactly the disjointness
BUG_046 was: two steps preferring opposite spellings of one file, with a
``block`` gate closed against every read the track could perform in between.

The same direction carries the guidelines at an edit (ADR-012 ruling 9, D7,
A3 increment 8 and A5 increment 3). After an edit tool's call lands,
``_post_tool_use`` asks the engine two things about the edited file:
``core.rules.edit_advisory``, what it adds at the landing gate
``guidelines.mechanical_clean`` (its new pattern and boundary findings, with
the baseline ratchet applied, never a cochange), and
``core.rules.edit_guidelines``, the judgement rules whose statements it
carries (the A5 rulings D4 and D5: the current state's phases, the file
under ``applies_to`` and not set aside by a path exception, on every matching
edit, off when ``guidelines.injection.on_edit`` is false).
``core.guidelines.render_edit`` writes both as one response, findings first:
one line per finding (rule id, severity, ``path:line``, the matched line, the
fix), then one line per statement, under one cap,
``guidelines.injection.max_lines``, with one last line counting what was left
out and naming ``invariant check guidelines.mechanical_clean``, ``invariant guidelines show --phase R --files <path>``, or both (D6). The adapter only
wraps the lines as ``additionalContext``. It is never a ``permissionDecision``.
The rule context is passed as a builder, built at most once, that the engine
calls only when a ruleset is configured, so a project without one pays
nothing. An edit outside the session's tree, a file no guideline covers and a
clean file with no judgement rule are silent; a file nobody could answer for,
a ruleset or baseline that does not load (one line, whichever half finds it),
and an exception inside either projection are one short line; an exception in
the adapter's own step is silence. None of it can fail the call, which has
already happened. A subagent's edits reach the same hook, so this is the
layer subagents get until A6 renders the agents (the A5 ruling D9).

So do the ways past what a hook refuses (:need:`DEC_ADR_044_I2`): the adapter hands the verdicts that
stop a tool call or the end of a turn to ``core.blocked.choices``, names the step ``AN_ACTION``, and puts
the lines of ``core.routes.denied`` behind them. It words no way itself.

The turn index travels the same direction (ADR-012 D7, A5 increment 2).
``build_context`` asks ``core.rules.turn_guidelines`` and has
``core.guidelines.render_turn_index`` write the answer, so the adapter only
indents it; the rule context is built from the session and pipeline the
projection already holds, and only once a ruleset is configured. See
"Injecting state instead of rules" below.

The contract has been widened once since, deliberately and for the same class
of reason. ``agent_type`` — the acting agent, which Claude Code stamps on every
hook payload including a subagent's own — was added because a subagent that
creates its own session and pipeline dispatches *before* either exists, so the
design agent that created a pipeline could never be evidence for it (BUG_028).
No layering rule could recover that; only a fact the host already knows and
now hands upward. A host that cannot say who is acting omits the key.

The same key now names who submitted a judgement verdict (ADR-012 DN-12, A4
increment 8), with no further widening. The verdict is recorded by the CLI
child of a shell call, which sees no payload. Each accepted submission
therefore puts one random token on its records and prints it.
``_stamp_verdict_agent`` runs in ``PostToolUse`` for a verdict command whose
payload carries ``agent_type``. It reads the token out of ``tool_response``
inside ``hosts/`` (``_response_text``, shared with the session claim) and places
the session with ``_actor_session``. It then passes the agent to
``PipelineDomain.stamp_verdict_agent`` as an opaque string, through the CLI's
``Context`` as ``record_agent_run`` is reached. The stamp is set once and never
overwrites. Audit only: no rule reads it.

It was widened a third time by one key that was already read: ``tool_input.command``.
``privacy.clean`` had always found a ``git commit`` in it, and ``sweep.no_full_run``
reads it to find a full run of the configured suite made through the shell
rather than through ``pipeline test`` (ADR-010 D5);
``session.no_machine_wide_kill`` and ``session.heavy_run_in_turn`` read it too
(:need:`DEC_ADR_042_D13`, :need:`DEC_ADR_046_D18`).
``sweep.no_full_run`` never parses the command more confidently than the ecosystem adapter can: only a definite
``"full"`` from ``test_scope_of`` fires it.

It was widened a second time by two keys (IDEA_020). ``tool_input.subagent_type``
is which agent a dispatch names: ``agents.gated_dispatch_has_pipeline`` warns at
PreToolUse before a design or review agent is dispatched with no pipeline
running. It is a rule so a project can retune it, so it reads the payload
through the contract. ``tool_input.prompt`` was already read above ``hosts/``
(``Context.resolution_for_payload`` finds the worktree a dispatch's brief names)
and the list had not said so. The same change moved ``AGENT_TOOLS`` and the
``dispatched_agent`` reader into ``core/rules``, beside ``EDIT_TOOLS``, by the rule
in the previous paragraph: the PostToolUse recording and the PreToolUse
warning ask one question, so the host imports the rule's answer.

Installed assets have one format and one judgement. ``hosts/assets`` owns the
managed file: its frontmatter as the host reads it, the provenance marker,
the digest, loadability per kind, and ``classify``, the only answer to how an
installed copy diverges from what is shipped (current, edited locally,
installed from an older version, absent, unreadable, and for an agent tier hint
moved; the marker is the body's own witness, BUG_106). ``ClaudeCodeHost.plan_assets`` is the one plan
over it, per target: ``doctor``'s currency rows, ``assets install``, ``agents install``, ``init``, ``uninstall --remove-assets`` and, through ``agent_copies``,
``agents.rendered_current`` all read it, and only an edited copy is withheld
from a write. The asset commands reach the host
through the manifest's ``host.kind``, and a kind with no adapter is refused by
name (ADR-012, "As built: A6 increment 1"; cli.md, "A managed file the
operator has edited").

A library agent is not shipped in this host's format. Its source is
host-neutral (``core/agents``), and ``render_agent`` is this host's rendering of
it: ``CAPABILITY_TOOLS`` maps each capability to tools, ``TOOL_ORDER`` fixes the
``tools:`` line, the anchors are dropped, and a ``host.tier_map`` value becomes a
``model`` line (ADR-012, "As built: A7 increment 2"). ``HOST_VOCABULARY``, the tool names
plus the question tool, is what a test lints the neutral sources for, so this
host's words stay out of them (ADR-012, "As built: A6 increment 2").

A project amends a library agent with an overlay rather than an edited copy
(ADR-012, "As built: A6 increment 3"). The plan installs what
``agents.library`` lists and never touches ``agents.local``. For each agent it
reads the overlay ``agents.overlays`` names, refusing a path outside the
project, exempt from isolation or naming no file, has ``core/agents.merge``
apply it, scans the merged text, and renders that. Every refusal is raised
while the plan is built, so nothing is written. The marker records three
digests: the source's, the overlay's and the body's own, the witness the
classifier reads. A stale copy's install names which input moved, the
library, the overlay or the renderer (``assets.changed_input``), and an edited
copy is skipped with the fix to move the edit into an overlay.
