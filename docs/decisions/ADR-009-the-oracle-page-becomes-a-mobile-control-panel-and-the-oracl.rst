.. _adr-009:

ADR-009 — The oracle page becomes a mobile control panel, and the oracle gains destructive powers
=================================================================================================

.. dec:: The oracle page becomes a mobile control panel, and the oracle gains destructive powers
   :id: DEC_ADR_009
   :status: accepted
   :amends: DEC_ADR_007
   :affects: COMP_ORACLE_PANEL, COMP_ORACLE_WEBPAGE, COMP_ORACLE_WEBACTIONS

   - **Status:** Accepted, partly implemented. The user approved the mobile
     mockup on 2026-10-23. IDEA_027 builds it in increments (D14): D2–D6, D8,
     D11 and D12 shipped with increment 3, D10 with increment 4 (its two iOS
     checks were verified on 2026-10-25), and D9 with increment 5. Increment 6
     shipped D1's first destructive action, close host, with D7's guards and
     D15. Increment 7's clean-up actions remain; the two facts they waited for,
     BUG_078 and IDEA_024, have shipped. D16, the oracle starting a new Claude
     window (IDEA_030), was added on 2026-10-26; its CLI core and shared
     launcher shipped with IDEA_030 increment 1, the panel's sheet with
     increment 2, and the TUI key with increment 3. D17, the transcript
     decision IDEA_029 reserved here, was written on 2026-11-20 with ADR-029
     (IDEA_060, which took in IDEA_029's Read half), accepted with it on
     2026-11-20 (ruling: user), and built with ADR-029 increment 1, the
     last-message excerpt; the page's drop after 60 seconds in the background
     comes with ADR-029 increment 2. ADR-029, accepted, now amends D1, D2, D3,
     D6, D8 and D16, each for its own talk path as built increment by
     increment.
     ADR-051, accepted on 2026-12-31 and not built, amends D1 and D7: six
     named kinds of leftovers and caches are deleted without a confirm each
     time (:need:`DEC_ADR_051_D1`).
     The design of record (screens, components, tokens, wording) is
     :doc:`oracle-panel.md </architecture/oracle-panel>`.
   - **Date:** 2026-10-23
   - **Supersedes:** nothing. It amends ADR-007 in one place: the oracle is no
     longer read-only as a whole. Its scan, watcher and gate cache stay
     read-only (ADR-007 D11, D16), and a confirmed action may now change or
     delete things (D1). ADR-008's transport, pairing and tailnet-only rules
     are unchanged.

Context
-------

IDEA_023 put the oracle's dashboard on the phone (ADR-008) and IDEA_026 served
it over HTTPS. On 2026-10-23, after using it on an iPhone, the user said: "the
UI is really not mobile friendly and unclear. It has to be a nice mobile
friendly control panel." The page was the terminal table rendered as HTML.
Engine words ("isolated", "early · bugfix:fixing", "pid unknown") and full
host UUIDs were on its surface. Absolute paths and argv were its main content
and wrapped mid-word. The header's "2 need you" led nowhere, the only control
was one small "run..." per card, and a failed action dumped raw shell output.

The user settled the scope with IDEA_027 the same day: attention-first order
with a summary strip, plain words, a session detail view, copy command, a
home-screen app and plain failure reasons. IDEA_027 also folds in IDEA_017
(clean up and unstick: abandon a stranded session, kill a leaked process,
tear down an orphaned worktree, nudge a stuck agent) and IDEA_025 (sort
orphan hosts, close a leftover host). Those bodies stay the spec of record
for their actions. Their actions signal processes and delete worktrees and
branches, which ADR-007's read-only premise does not allow. This record holds
that change and the panel's design decisions.

The user then approved a static mockup of six screens: overview, session
detail, a safe confirm, a destructive confirm, a failed result, and
leftovers. The mockup is a private claude.ai artifact, linked below. It was
drawn from scratch files that do not outlive the session that made them, so
its exact values are copied into
:doc:`oracle-panel.md </architecture/oracle-panel>`, which is the design of
record.

.. invariant: allow-privacy

Visual reference: https://claude.ai/artifact/M8PBU7JKuUxbYmV6MLViKK.

Decisions recorded
------------------

- :need:`D1 <DEC_ADR_009_D1>`: The oracle may change things, but only through a confirmed action
- :need:`D2 <DEC_ADR_009_D2>`: Attention-ordered groups, with a summary strip that jumps to them
- :need:`D3 <DEC_ADR_009_D3>`: Plain words from one table; engine names only under "Technical details"
- :need:`D4 <DEC_ADR_009_D4>`: A session has a detail view
- :need:`D5 <DEC_ADR_009_D5>`: Copy a command
- :need:`D6 <DEC_ADR_009_D6>`: The confirm is a bottom sheet that leads with what it does
- :need:`D7 <DEC_ADR_009_D7>`: A destructive action says what it deletes and checks again when you press it
- :need:`D8 <DEC_ADR_009_D8>`: A row waiting on a permission prompt has no run button
- :need:`D9 <DEC_ADR_009_D9>`: A failed action says one plain reason, and never guesses
- :need:`D10 <DEC_ADR_009_D10>`: The page installs as a home-screen app, under the same CSP and token
- :need:`D11 <DEC_ADR_009_D11>`: Dark first, from system colours and system fonts, with no external assets
- :need:`D12 <DEC_ADR_009_D12>`: Touch targets of 44 px; long values wrap at separators or scroll
- :need:`D13 <DEC_ADR_009_D13>`: Push stays out
- :need:`D14 <DEC_ADR_009_D14>`: The panel ships in increments, and the destructive ones wait for true facts
- :need:`D15 <DEC_ADR_009_D15>`: Close host ends Claude and then closes its Terminal tab (increment 6)
- :need:`D16 <DEC_ADR_009_D16>`: The oracle may start a new Claude window, confirmed, in a registered project (IDEA_030)
- :need:`D17 <DEC_ADR_009_D17>`: A session's own text reaches paired devices only, capped, as plain text, and is stored nowhere

.. toctree::
   :maxdepth: 1

   ADR-009/D1
   ADR-009/D15

Alternatives rejected
---------------------

- **Interpret the state document in the page script.** It would put the
  vocabulary and the grouping in JavaScript that the suite tests only
  through a JS engine, and let the page and the TUI word one row two ways.
  The view model owns it (D2, D3).
- **Show engine names with a glossary.** A phone has no hover, and the user
  asked for plain words, not explained jargon.
- **Keep the per-project layout.** It answers "what exists" first. The user
  asked to see what needs them first (D2).
- **A centred dialog for the confirm.** On a phone it puts the buttons out
  of thumb reach and hides the screen it came from. A bottom sheet keeps
  both (D6).
- **Summarise every failure by pattern-matching its output.** The motivating
  failure, a target project's destination discovery that could not choose
  among booted simulators, was the target's gap, and a pattern written for
  it would guess on the next one. D9 names a cause only when invariant wrote
  it.
- **Destructive actions before IDEA_024 and BUG_078.** See D14.
- **Run destructive steps with ``--force`` so they do not stall.** It would
  give the oracle a bypass that the person at a terminal has to ask for
  themselves. D7 keeps the engine's refusals.
- **A native app, or a hosted copy.** IDEA_015 and an App Store app are out
  of scope. A home-screen web app needs no new transport (D10).
