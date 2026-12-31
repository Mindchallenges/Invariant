.. _adr-007:

ADR-007 — A machine-wide, read-only oracle
==========================================

.. dec:: A machine-wide, read-only oracle
   :id: DEC_ADR_007
   :status: accepted
   :affects: COMP_ORACLE_SCAN, COMP_ORACLE_INDEX, COMP_ORACLE_WATCHER

   - **Status:** Accepted. The oracle shipped with increment 7 of IDEA_012, the
     last of its v1. D1–D4 are implemented by increment 1, D5–D10 by increment
     2, D11–D12 by increment 3, D13–D15 by increment 4, D16 by increment 5 (its
     read-only git amended by increment 6), D17 by increment 6, and D18–D19 by
     increment 7. Nothing is left to decide for v1; the follow-ons are their own
     ideas (IDEA_013 to IDEA_018, and IDEA_023, the web dashboard over
     Tailscale, whose listener and pairing ADR-008 records).
   - **Amended by:** ADR-008 (a network listener, and a second confirm surface)
     and ADR-009 (2026-10-23), which ends the oracle's read-only premise: the
     scan, watcher and gate cache stay read-only, and a confirmed action may now
     change or delete things, such as closing a host or removing a worktree.
   - **Amended 2026-11-26 for BUG_164** by :need:`DEC_ADR_007_B164`: a
     background agent's hand-back closes its ledger entry and is not the
     person's prompt, judged by the ledger the attention store holds.
   - **Amended 2026-11-26 for BUG_166** by :need:`DEC_ADR_007_B166`: a
     task the main turn stopped, and a completion absorbed into a running
     turn, close their ledger entries without starting a turn.
   - **Amended 2026-12-01** by :need:`DEC_ADR_007_D20`: ``oracle status``
     and ``doctor`` judge each agent's interpreter, and the one running
     ``doctor``, against the requirements the installed invariant declares.
   - **Amended 2026-12-04 for BUG_176** by :need:`DEC_ADR_007_B176`: a
     host whose pid sources disagree is not read as waiting on its attention
     record, and a permission notice does not replace an open question.
   - **Amended 2026-12-04 for BUG_174** by :need:`DEC_ADR_007_B174`: the
     directory a git call is given always decides its repository; the
     caller's repository-locating ``GIT_*`` variables are dropped.
   - **Amended 2026-12-09 for BUG_189** by :need:`DEC_ADR_042_D1`: the
     background ledger also holds the agent that carried a final teardown,
     so its hand-back closes that entry and is not the person's prompt.
   - **Amended 2026-12-31 for IDEA_120** by :need:`DEC_ADR_051_D1` (accepted,
     not built): after one yes of the user for each kind, Oracle deletes what
     ended tasks left and what can be made again with nothing asked each time.
     The scan, the watcher and the gate cache stay read-only.
   - **Date:** 2026-10-22
   - **Supersedes:** nothing. This record adds the first state this library keeps
     outside any project.

Context
-------

Several sessions run at once, across several projects, and are often driven
remotely. None of them can say that it is waiting on a permission prompt, is
blocked by a gate, is stuck, or has finished. All of that state is split across
per-project stores, and each store is keyed by its own repository's git common
directory (state_model.md, "Storage layout"). By construction, no project can
list another project's sessions. The user approved a plan on 2026-10-22 for a
machine-wide, read-only Session Oracle (IDEA_012). This record holds the
architectural decisions that plan implies.

Increment 1 already crosses a boundary this library had never crossed before:
it writes state that belongs to no project. That alone justifies opening the
record now, instead of waiting for the daemon or the optional dependency.

Decisions recorded
------------------

- :need:`D1 <DEC_ADR_007_D1>`: The oracle is a layer of its own, which the engine never imports
- :need:`D2 <DEC_ADR_007_D2>`: User-level state lives in one directory: $INVARIANT_HOME, else ~/.invariant
- :need:`D3 <DEC_ADR_007_D3>`: The project index is keyed by the state root and stores no clock time
- :need:`D4 <DEC_ADR_007_D4>`: A project registers itself, and registering can never break the command that does it
- :need:`D5 <DEC_ADR_007_D5>`: Each host session keeps an attention sidecar in its project's state root
- :need:`D6 <DEC_ADR_007_D6>`: The host translates; the CLI writes. No hosts → oracle arrow
- :need:`D7 <DEC_ADR_007_D7>`: The first stored pid: CLAUDE_PID, else a walk up the parent chain
- :need:`D8 <DEC_ADR_007_D8>`: "Gate blocked" is a recorded refusal, from one of two surfaces
- :need:`D9 <DEC_ADR_007_D9>`: Clock times in the sidecar are machine-local and never committed
- :need:`D10 <DEC_ADR_007_D10>`: A sidecar write can never change a verdict, and the probe writes none
- :need:`D11 <DEC_ADR_007_D11>`: Host facts reach the oracle through a probe the CLI injects
- :need:`D12 <DEC_ADR_007_D12>`: Where a session is in its life is derived from its machine, never named
- :need:`D13 <DEC_ADR_007_D13>`: The notifier is a seam, and its quoting is injected from the host
- :need:`D14 <DEC_ADR_007_D14>`: Clock times in the watcher's files: user-level, derived, uncommitted
- :need:`D15 <DEC_ADR_007_D15>`: One notification per rising edge, through a ledger that forgets
- :need:`D16 <DEC_ADR_007_D16>`: Gates are evaluated off the tick, for an idle session, and only ever as detail
- :need:`D17 <DEC_ADR_007_D17>`: The first daemon is a user LaunchAgent that runs the CLI
- :need:`D18 <DEC_ADR_007_D18>`: Every action is confirmed first, and runs as a subprocess or a new host
- :need:`D19 <DEC_ADR_007_D19>`: The first optional dependency: Textual, as invariant[oracle]
- :need:`B164 <DEC_ADR_007_B164>`: A background agent's hand-back closes its ledger entry and is not the person's prompt, when the ledger holds its sender
- :need:`B166 <DEC_ADR_007_B166>`: Background work the host learned ended outside a turn of its own closes its ledger entry: a stopped task, and a completion absorbed into a running turn
- :need:`B167 <DEC_ADR_007_B167>`: The hand-back reader reads the form the hook receives: the agent-message element first, with no rendered preamble
- :need:`B176 <DEC_ADR_007_B176>`: A wait two windows' records disagree on is not read, and a permission notice does not replace an open question
- :need:`D20 <DEC_ADR_007_D20>`: An interpreter is judged against the requirements invariant declares, read from the source pyproject.toml when the install is editable
- :need:`B174 <DEC_ADR_007_B174>`: The directory a git call is given always decides its repository: every invariant git spawn, and every git the suite spawns, drops the caller's repository-locating variables

.. toctree::
   :maxdepth: 1

   ADR-007/D1
   ADR-007/D18
