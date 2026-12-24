.. _adr-001:

ADR-001 — Scripted state over prose rules
=========================================

.. dec:: Scripted state over prose rules
   :id: DEC_ADR_001
   :status: accepted
   :affects: COMP_CORE_RULES, COMP_CORE_FSM, COMP_CORE_MANIFEST, COMP_CLI_MAIN

   - **Status:** Accepted
   - **Date:** 2026-08-08
   - **Supersedes:** nothing (foundational)
   - **Amended 2026-12-25 for BUG_138** by :need:`DEC_ADR_001_B138`: force
     passes a gate or a missing edge, never the list of states a machine declares

Context
-------

An agent setup that has accumulated real operational discipline ends up
encoding that discipline as **prose**: a ``CLAUDE.md`` full of MUST rules, a
``UserPromptSubmit`` hook that re-injects a pipeline reminder on every turn, and
a memory store of hard-won lessons that the model is expected to read, retain,
and apply.

Prose-as-control-flow has three failure modes, all of them observed in the
project this library was extracted from:

1. **Non-compliance is silent.** A rule that says "invoke the architect agent
   at the start of every coding task" is followed or not, and nothing records
   which. There is no artifact to inspect afterwards.
2. **Context pressure erodes it.** The rules compete for attention with the
   task. As a session grows, the earliest-injected instructions are the most
   likely to be summarized away — precisely the setup rules.
3. **It cannot be verified.** "Did the review gate run?" is unanswerable from
   the transcript alone, because the gate was never a thing that *ran* — it
   was a sentence that was *read*.

The accumulated evidence for (3) is the sharpest: the source project's memory
store records six vacuous green checks in a single session, a promised gate
that was never actually written, and a filed fix that turned out to be a
no-op. Every one of those is a case where a *described* control did not exist
as an *executed* control.

Decision
--------

Replace prose-as-control-flow with **scripted state**.

The library persists an explicit state machine on disk. Work advances by
calling a CLI that validates and records each transition. Host hooks enforce a
configurable subset of those transitions and inject the *current state* into
context instead of a static rulebook.

The inversion, stated plainly:

   Instead of reminding the model of all the rules on every turn, tell it what
   state it is in, which transitions are legal from here, and which gate is
   currently pending.

This makes three things true that were not true before:

- **Compliance is an artifact.** The state file records what happened. A skipped
  gate is a visible fact, not an absence.
- **Context is bounded and relevant.** The injected text is derived from state,
  so it is short and about *now*, rather than long and about everything.
- **Controls are executable.** A gate is a function with a fixture proving it
  fails on a known-positive input. "Does the gate exist" becomes a test.

Scope: four state domains
-------------------------

+---------------+--------------------------+--------------------------+
| Domain        | What it governs          | Shape                    |
+===============+==========================+==========================+
| **Session**   | Isolation                | FSM                      |
|               | (worktree/branch),       |                          |
|               | naming, the push         |                          |
|               | barrier, teardown        |                          |
+---------------+--------------------------+--------------------------+
| **Pipeline**  | The methodology for one  | FSM, pluggable           |
|               | task: design → test →    |                          |
|               | implement → review →     |                          |
|               | commit                   |                          |
+---------------+--------------------------+--------------------------+
| **Work item** | Ideas, bugs, release     | FSM per item type        |
|               | rows and their statuses  |                          |
+---------------+--------------------------+--------------------------+
| **Memory**    | The knowledge store:     | Managed store +          |
|               | schema, dedup, generated | invariants               |
|               | index                    |                          |
+---------------+--------------------------+--------------------------+

The first three are genuine finite state machines. Memory is not — it is a
store with invariants over it — but it belongs in the same library because it
has the same failure mode: a hand-maintained index over hundreds of files
drifts, and drift is undetectable without a script that checks it.

Decisions recorded
------------------

Each row is a decision taken deliberately, with the alternative that was
rejected and why.

- :need:`D1 <DEC_ADR_001_D1>`: Standalone repo, consumable as a git submodule and a published package
- :need:`D2 <DEC_ADR_001_D2>`: PyPI, installed with pipx
- :need:`D3 <DEC_ADR_001_D3>`: The name is invariant
- :need:`D4 <DEC_ADR_001_D4>`: Bash shims, Python core
- :need:`D5 <DEC_ADR_001_D5>`: Methodologies are declarative state-machine files
- :need:`D6 <DEC_ADR_001_D6>`: Project specifics come from a manifest plus adapters
- :need:`D7 <DEC_ADR_001_D7>`: Host-agnostic core, Claude Code as the first adapter
- :need:`D8 <DEC_ADR_001_D8>`: Installed artifacts are thin shims that call the CLI
- :need:`D9 <DEC_ADR_001_D9>`: Runtime state is local JSON, gitignored
- :need:`D10 <DEC_ADR_001_D10>`: Enforcement is profiles plus per-rule overrides
- :need:`D11 <DEC_ADR_001_D11>`: Enforcement is hybrid: block a critical few, advise the rest
- :need:`D12 <DEC_ADR_001_D12>`: Docs-first is core and always on
- :need:`D13 <DEC_ADR_001_D13>`: The privacy gate ships enabled with configurable patterns
- :need:`D14 <DEC_ADR_001_D14>`: Four agents move into the library; host-specific agents stay local
- :need:`D15 <DEC_ADR_001_D15>`: Library agents are ported near-verbatim, with paths parameterized
- :need:`D16 <DEC_ADR_001_D16>`: Agent provenance is a comment inside the frontmatter, and loadability is checked separately from currency
- :need:`D17 <DEC_ADR_001_D17>`: Agent-role gates are advisory in every profile, strict included
- :need:`D18 <DEC_ADR_001_D18>`: Publishing is optional and off by default; a session ends at the merge, with its worktree and branch removed
- :need:`D19 <DEC_ADR_001_D19>`: A host session and an invariant session are bound 1:1, automatically
- :need:`D20 <DEC_ADR_001_D20>`: An advisory gate can be acknowledged with a stated reason, once per pipeline; a blocking one cannot
- :need:`D21 <DEC_ADR_001_D21>`: The coverage path is wired end to end, and a scope mismatch fails rather than passes
- :need:`D22 <DEC_ADR_001_D22>`: A hazard declares whether it can bend a measurement upward; unclassified means it can
- :need:`D23 <DEC_ADR_001_D23>`: Coverage paths resolve against the session's worktree first, with suffix matching behind it, and an …
- :need:`D24 <DEC_ADR_001_D24>`: The privacy exemption marker is block-scoped when it owns its line, and line-scoped when it does not
- :need:`D25 <DEC_ADR_001_D25>`: The operator is the final authority, and may override any rule temporarily or permanently. Every gate …
- :need:`B138 <DEC_ADR_001_B138>`: BUG_138: force passes a gate or a missing edge, never the machine's vocabulary, and it is the way back from an undeclared state

.. toctree::
   :maxdepth: 1

   ADR-001/D1
   ADR-001/B138

Consequences
------------

**Good.** Compliance becomes inspectable. Context injection shrinks and stays
relevant. Gates become testable units with fixtures. A second project gets the
whole discipline by writing one manifest. The host project's setup stops being
a bespoke pile of scripts and becomes a configuration of a versioned library.

**Costs.** There is now a dependency between the host project and this library,
and a version skew hazard with it. Two languages are maintained instead of one.
The state store is a new thing that can wedge, so it needs recovery commands
(``invariant state show``, ``invariant state repair``) as first-class surface, not
afterthoughts.

**Accepted risk.** A state machine can be *wrong* — it can insist on a
transition that does not fit a real situation. The mitigation is D10, D11 and
D25 together: any rule can be dropped to ``warn`` or ``off`` in the manifest
without forking the library, passed once at the surface it fires on, or held
for an interval. A rule that a project keeps overriding is a bug report against
the default, and the override — recorded, always — is the evidence.

D25 is the one to check a new feature against, and it is written down because
it was not. The failure it names is not "a gate was too strict"; it is a gate
shipped with **no route past it at all**, on a surface nobody thought of as a
surface. The question to ask of anything that can refuse work is: what does the
operator type to proceed anyway, and where does that decision get written down?
A feature with no answer to the second half is as much a defect as one with no
answer to the first — a silent hole and a locked door are the two ways to take
authority away, and this library must ship neither.

Notes
-----

The library is expected to dogfood every rule it ships: its own repository
carries a manifest, runs its own pipeline, and its own architecture docs are
subject to the docs-first gate it enforces on others. A control the library
will not run against itself is a control it should not ship.
