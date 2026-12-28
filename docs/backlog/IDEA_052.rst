Ideas from IDEA_052
===================

.. idea:: A plain transition can carry the commit it rests on, without a ruling
   :id: IDEA_052
   :status: done
   :priority: high
   :effort: XS
   :tier: 1
   :area: domains/workitem (transition provenance), cli items
   :affects: COMP_DOMAINS_WORKITEM, COMP_CMD_ITEMS, COMP_MACHINE_BUG

   **Problem:** ``invariant item transition <id> fixed --evidence <commit>`` is refused on the ordinary ``reproduced -> fixed`` edge with "--evidence needs --ruling". ``--ruling`` and ``--evidence`` were built as one pair for IDEA_019's maintainer-ruled closure of an already-fixed ``filed`` bug, and ``cli.rst`` and the transition help document them that way. So the commit that fixed a bug cannot be attached to its ``fixed`` transition without inventing a ruling nobody made, and the fix commit lives only in prose (the curator's ``**Fixed <date>** (commit <hash>)`` line) where nothing checks it resolves. Reported from Dang, 2026-11-15.

   **Want:** a transition can name the commit it rests on without a ruling, recorded on its history row and checked to resolve, as a ruled closure's commit already is. The ruled route (a missing edge walked on a maintainer's ruling) keeps requiring the ruling. How the option is spelled is a decision for ``feature-architect``.

   **Acceptance:**

   - ``reproduced -> fixed`` given a commit and no ruling succeeds, and ``item show`` lists the resolved commit on that history row.
   - A commit that does not resolve is refused and nothing is written.
   - ``filed -> fixed`` given a commit and no ruling is still refused, naming the ruled route; with a ruling it behaves as today.
   - The same works on every items backend and survives a round trip through the sphinx_needs history marker.

   **Risks / open questions:**

   - Whether a ``fixed`` transition should then require a commit; out of scope for this item.
   - ``bug-reproducer.md``'s routing table and ``backlog-curator``'s ``MARK ... FIXED`` step would start passing the commit; they need updating with it.

   **Why now / why this tier:** Tier 1, high: every bug closure in every managed project gains a checked fix commit, and the change is one guard in ``_provenance``. Effort XS.

   **Related:** IDEA_019 (done: the ruled closure this pairing came from), BUG_073 (sphinx_needs history persistence).

   .. invariant-history:
      - from: proposed
        to: accepted
        reason: built in session e3537ff3
        forced: false
      - from: accepted
        to: in_progress
        reason: built in session e3537ff3
        forced: false
      - from: in_progress
        to: done
        reason: built in session e3537ff3
        forced: false

.. idea:: store migrate moves a single record type within a store project with --records
   :id: IDEA_053
   :status: proposed
   :priority: low
   :effort: M
   :tier: 6
   :area: core/storemigrate, cli setup
   :affects: COMP_CORE_STOREMIGRATE, COMP_CMD_SETUP
   :decided_by: DEC_ADR_020_D3, DEC_ADR_014_D12

   **Problem:** :need:`ADR-020 D3 <DEC_ADR_020_D3>` keeps ``store migrate --records`` "for moving single records within a store project": a subset of a project's records moves between the repository and the store while the configuration stays where it is. Today ``--records`` is refused in both directions (``--to repo`` and ``--to store``), and no increment of ADR-014 or ADR-020 owns building it, so the decided route does not exist and nothing tracks it.

   **Want:** ``store migrate`` accepts a ``--records`` subset in the directions D3 allows, so a store project can move single records without moving everything. The command's behaviour beyond D3 is a design decision for ``feature-architect``; this item carries none.

   **Acceptance:**

   - In a store project, ``store migrate --to repo --records <one record type>`` moves only that record type into the repository, with its git history, and the configuration stays in the store.
   - The reverse move with ``--to store --records`` behaves as D3 states for that direction.
   - A subset D3 does not allow is refused with a message naming why, and nothing moves.
   - The move runs as its own session lane and lands like any change, as D3 requires for a full move.

   **Risks / open questions:**

   - D3 says ``--to store`` always moves the configuration; how that sits with a ``--records`` subset in that direction is for the design.

   **Why now / why this tier:** Low, tier 6: a decided route with no owner. No user has asked to move a single record yet; filed so the gap has an owner.

   **Related:** :need:`IDEA_040 <IDEA_040>` (the store umbrella), :need:`DEC_ADR_014_D12`.

.. idea:: End the rulings warning period, and init records the loose profile's ruling
   :id: IDEA_054
   :status: proposed
   :priority: medium
   :effort: S
   :tier: 5
   :area: core/rulings, cli rules, cli setup (init)
   :affects: COMP_CORE_RULINGS, COMP_CMD_RULES, COMP_CMD_SETUP
   :decided_by: DEC_ADR_021_D8, DEC_ADR_021_D6

   **Problem:** :need:`ADR-021 D8 <DEC_ADR_021_D8>` lets ``validate()`` warn, rather than refuse, a loosening with no ruling for one release, so an upgrade does not break a project mid-session. That warning period has to end, and three places carry the temporary warn branch: ``rulings.judge``, the ``doctor`` warning and the ``rules list`` warning. Separately, ``invariant init`` can choose the ``loose`` profile, which loosens built-in rules, without recording the profile ruling; once the warn branch is gone, a project ``init`` just set up as loose would be refused at its first load.

   **Want:** when the one-release period ends, the warn branch is removed so an unruled loosening is refused as D6 intends, and in the same change ``init`` choosing the ``loose`` profile records the ruling that profile needs. How the ruling is recorded at ``init`` is a design decision for ``feature-architect``; this item carries none.

   **Acceptance:**

   - After the change, a configuration that loosens a built-in rule with no ruling is refused at load, and ``doctor`` and ``rules list`` report it as a refusal, not a warning.
   - A project initialised with the ``loose`` profile loads without refusal, and its configuration carries a ruling for the loosening, with a reason and date a reader can find.
   - A project that ran ``rules carry-over`` during the warning period is unaffected.

   **Risks / open questions:**

   - When "one release" ends: the release that starts the clock and the one that removes the branch are the user's call.
   - Projects that never ran ``rules carry-over`` will be refused after the upgrade; the release notes need to say so.

   **Why now / why this tier:** Medium, tier 5: not urgent until the warning period runs out, but the two halves must land together, or ``init --profile loose`` produces a project that refuses to load. Effort S: removing three warn branches and one recording step in ``init``.

   **Related:** :need:`DEC_ADR_021_D6`, :need:`DEC_ADR_021_D7`, :need:`IDEA_049 <IDEA_049>` (environment loosenings with no record).

.. idea:: rulings.judge costs a small fraction of the manifest load, not half of it
   :id: IDEA_055
   :status: proposed
   :priority: low
   :effort: S
   :tier: 6
   :area: core/rulings, core/manifest
   :affects: COMP_CORE_RULINGS, COMP_CORE_MANIFEST

   **Problem:** ``rulings.judge`` takes about 10 ms of a 20 ms manifest load, half of it. The manifest is loaded on every hook call, so this cost is paid on every tool call in every session. Measured by the reviewer: ``_load_profile`` reads the profile YAML twice per call, and ``shipped_ids`` globs the shipped rule files on every call.

   **Want:** judging rulings during a manifest load costs a small fraction of the load, so the manifest load time drops by about half. How the work is avoided is a design decision for ``feature-architect``; this item carries none.

   **Acceptance:**

   - A manifest load on this repository's configuration spends well under its current share in ``rulings.judge`` (from about 10 ms of 20 ms), measured the same way the reviewer measured it.
   - A change to a profile file or to the shipped rule set is still seen by the next invocation, so no stale verdict on a ruling.
   - ``rulings.judge``'s verdicts are unchanged on the existing tests.

   **Risks / open questions:**

   - Anything cached across calls in a long-lived process (the oracle) must not outlive an upgrade or an edit to a profile.

   **Why now / why this tier:** Low, tier 6: polish; 10 ms per hook is not felt in one call, but it is paid on every call. Effort S: one module.

   **Related:** :need:`DEC_ADR_021_D6`.

.. idea:: An unforced docs-lane switch test runs where a Sphinx build is available
   :id: IDEA_056
   :status: proposed
   :priority: low
   :effort: S
   :tier: 6
   :area: tests (ADR-020 switch)
   :affects: COMP_CMD_SETUP, COMP_CORE_STOREMIGRATE
   :decided_by: DEC_ADR_020_I3

   **Problem:** The test for the docs-lane switch in ADR-020 increment 3 (1a15eee) forces its transitions, so it proves the switch with its gates bypassed and nothing proves that the switch lands without ``--force`` when a real Sphinx build is available.

   **Want:** a test that runs the docs-lane switch end to end without forcing any transition, skipped unless ``INVARIANT_TEST_SPHINX_BUILD`` is set, so the switch is proven through its real gates on a machine that can build the docs. The test's shape is for the session that writes it; this item carries none.

   **Acceptance:**

   - With ``INVARIANT_TEST_SPHINX_BUILD`` set, the test drives the switch through every transition with no ``--force`` and passes.
   - Without it, the test is reported as skipped with the reason, not as passed.
   - The forced test from 1a15eee keeps running where the new one is skipped.

   **Risks / open questions:**

   - An unforced run may surface a gate the switch cannot pass without force; that is a bug to file, not something for the test to work around.

   **Why now / why this tier:** Low, tier 6: a proof gap, not a defect anyone has hit. Effort S: one test.

   **Related:** :need:`DEC_ADR_020_I3`, :need:`IDEA_040 <IDEA_040>`.

.. idea:: The oracle picks and starts the next session when one reports done
   :id: IDEA_057
   :status: done
   :priority: high
   :effort: L
   :tier: 1
   :area: oracle/actions, oracle/startsession, oracle/recommend, hosts/claude_code_launch, cli/main
   :affects: COMP_ORACLE_STARTSESSION, COMP_ORACLE_ACTIONS, COMP_ORACLE_RECOMMEND, COMP_HOSTS_CLAUDE_CODE_LAUNCH, COMP_CMD_ORACLE

   **Problem:** Today a session decides what runs after it. When its work is done, an agent session starts the next one itself, through ``invariant oracle start-session`` (:need:`IDEA_030 <IDEA_030>`, :need:`ADR-009 D16 <DEC_ADR_009_D16>`) or a session handoff (:need:`ADR-005 <DEC_ADR_005>`), usually because its brief carries a "then:" step or a handoff note names what is next. So the order of work lives in each session's brief and note, not in one place, and the machine-wide oracle (:need:`ADR-007 <DEC_ADR_007>`, :doc:`oracle </architecture/oracle>`), which already sees every session, takes no part in it. On 2026-11-18 the user asked to "give the control of firing the next session to the Oracle. So basically Oracle will act as a true Oracle which controls everything. So when a session finishes, it will inform Oracle that work is finished, and Oracle will decide what to run next according to the project's plan and priorities, and starts the next session."

   **Want:** the decision of what runs next moves from the finishing session to the oracle. A session reports to the oracle that its work is finished; the oracle picks the next work from the project's plan and priorities and starts the next session. How this is done is a design decision for an ADR, settled with the user in an interview; this item carries none.

   **Acceptance:**

   - A session whose work is finished can tell the oracle so, and the oracle shows that report for the session.
   - After such a report, the next session in that project is started by the oracle, not by the finishing session, and the work it is given is the work the project's plan and priorities name as next.
   - The oracle's choice of next work can be seen and explained: the panel or the dashboard shows what it picked and why.
   - When there is no next work, or the oracle may not start it on its own, nothing is started and the oracle says so where the user looks.
   - A session's brief no longer needs a "then:" step for the next session to start.

   **Risks / open questions:**

   - How a session reports "finished", and what counts as finished (merged, handed back, ended by the user).
   - What "the project's plan and priorities" means concretely: the plan file of :need:`IDEA_021 <IDEA_021>`, the backlog's priority and tier, an approved wave order, or a mix; and per project or across projects.
   - What the oracle may start without asking the user, and what stays confirm-first under :need:`ADR-009 D16 <DEC_ADR_009_D16>` and the read-only stance of :need:`ADR-007 <DEC_ADR_007>`.
   - Limits: how many sessions run at once, per project and per machine, and when the oracle stops.
   - Failure handling: a launch that fails or lands in the wrong place (:need:`BUG_129 <BUG_129>`), a session that never reports, a report from a session that is not really finished.
   - How this relates to the session handoff of :need:`ADR-005 <DEC_ADR_005>`: replaced, kept as a fallback, or the oracle's way to start the next session.

   **Why now / why this tier:** High, tier 1: the user wants it built starting now. It turns the oracle from a monitor into the one place that runs the work. Effort L: it spans the oracle, the host launch, the session lifecycle and a plan reader; it rises toward XL if the plan reading of :need:`IDEA_021 <IDEA_021>` is built inside it.

   **Related:** :need:`IDEA_030 <IDEA_030>` (oracle start-session, built), :need:`IDEA_021 <IDEA_021>` (the plan as the source of session state, plan next), :need:`IDEA_029 <IDEA_029>` (the panel shows a session's last message and hands it off), :need:`IDEA_012 <IDEA_012>` (Session Oracle v1), :need:`BUG_129 <BUG_129>` (handoff successor placement, fixed), :need:`DEC_ADR_005`, :need:`DEC_ADR_007`, :need:`DEC_ADR_009`, :need:`DEC_ADR_009_D16`.

   .. invariant-history:
      - from: proposed
        to: accepted
        reason: ADR-027 accepted 2026-11-18
        forced: false
      - from: accepted
        to: in_progress
        reason: ADR-027 increments 1 and 2 landed; 2b, 3, 4 open
        forced: false
      - from: in_progress
        to: done
        reason: 'ADR-027 increment 4 landed (2026-11-21 squash): the last increment; every acceptance point is built'
        forced: false
        evidence: 2026-11-21 squash

.. idea:: After an update, invariant tells the user what is new: features and configuration keys
   :id: IDEA_058
   :status: proposed
   :priority: high
   :effort: M
   :tier: 2
   :area: cli/main, core/manifest
   :affects: COMP_CMD_SETUP, COMP_CORE_MANIFEST, COMP_CLI_MAIN
   :requires: IDEA_116

   **Problem:** invariant changes quickly: most landings add a command, a gate, a doctor row or a manifest key (the onboarding questionnaire of :need:`ADR-017 <DEC_ADR_017>`, the store of :need:`ADR-014 <DEC_ADR_014>` and :need:`ADR-020 <DEC_ADR_020>`, the sweep cadence, the rulings). After an update nothing tells the user what arrived. A new feature goes unused and a new configuration key keeps its default until the user happens to read the docs, so a project falls behind the tool it runs. On 2026-11-18 the user asked: "I also want the invariant to inform user after an invariant update to tell about the new features are available and new configurations that can be configured, so user will never fall behind."

   **Want:** after invariant is updated, the user is told once what is new since the version they last ran: the new features, and the new configuration keys they can now set, each with what it does and its default. How the notice is produced, where it appears and how it is acknowledged is a design decision for an ADR, settled with the user in an interview; this item carries none.

   **Acceptance:**

   - After an update, the first invariant use in a project shows what is new since the version that project last saw: the new features and the new configuration keys, each with a one-line description and its default.
   - The notice is shown once per update; after the user has seen or acknowledged it, it does not repeat until the next update.
   - A configuration key that is new in the update and not yet set in the project is named as such, with how to set it (for example through ``invariant configure``).
   - A user who skipped several versions sees everything new across all of them, not only the last release.
   - With no update since the last use, nothing is shown, and a non-interactive or machine-readable run (``--json``, a hook, a CI run) is never interrupted by the notice.

   **Risks / open questions:**

   - Where the "what is new" content comes from: a hand-written release note per version, a changelog, the decision records, or derived from the manifest's own key catalogue; and who keeps it current.
   - What version the user "last saw" means, per machine or per project, and where it is recorded; an editable install (this repository's own) has no release boundary, so the trigger for it is open.
   - Where the notice reaches the user: the CLI, ``doctor``, the host's session start, the oracle panel; and how it stays host-neutral.
   - It assumes invariant has versions that move: ``pyproject.toml`` still says 0.1.0 and no release is tagged. Shared precondition with :need:`IDEA_059 <IDEA_059>`.

   **Why now / why this tier:** High, tier 2: every user meets it at every update, and it is how new configuration actually gets adopted. Effort M: a source of release content, a last-seen version record and one notice surface; it rises if the content is derived from the manifest rather than written by hand.

   **Related:** :need:`IDEA_059 <IDEA_059>` (tells the user a newer version exists and offers the update; this item tells them what it brought), :need:`IDEA_044 <IDEA_044>` (the onboarding questionnaire shows every default; a new key could be offered through the same questions), :need:`DEC_ADR_017`, :need:`BUG_089 <BUG_089>` (the oracle detects that the installed tree changed under it, fixed), :need:`BUG_106 <BUG_106>` (an upgrade overwrote an operator's agent edit, fixed).

   .. invariant-history:
      - field: area
        was: cli/main, core/manifest, cli/setup
        now: cli/main, core/manifest
        reason: drop an area name no other entry uses; the setup commands live in cli/main
        date: '2026-11-18'
      - field: requires
        was: null
        now: IDEA_116
        reason: what is new since a version needs versions that move; filed as its own item 2026-12-28
        date: '2026-12-28'

.. idea:: invariant tells the user a newer release exists and offers to update
   :id: IDEA_059
   :status: proposed
   :priority: high
   :effort: M
   :tier: 2
   :area: cli/main, oracle/build
   :affects: COMP_CMD_SETUP, COMP_CLI_MAIN, COMP_ORACLE_BUILD
   :requires: IDEA_116
   :residue: user 2026-12-28, asked again with high priority: invariant checks on each run whether an update is available and tells the user to update. Open for design: where the newer version is looked up (a git checkout install, no known package index)\; what happens offline\; a run of any command or hook must not be slowed\; --json and hook output stay clean\; it can be switched off\; nothing about the user or their project is sent in the lookup.

   **Problem:** nothing tells a user that a newer invariant exists. An installed copy stays at whatever it was installed at until the user thinks to reinstall, so fixes and gates that have landed never reach them, and they cannot tell whether a defect they hit is already fixed. On 2026-11-18 the user asked: "I want invariant to check its own Git repo and according to its semantic versioning to inform user that there is a newer version of invariant and if they want to update to."

   **Want:** invariant checks its own Git repository for a newer release, compares versions by semantic versioning, tells the user when a newer one exists, and asks whether they want to update to it. How and when it checks, how it updates per install method, and how the question is asked are design decisions for an ADR, settled with the user in an interview; this item carries none.

   **Acceptance:**

   - When a newer release than the installed one exists in invariant's repository, the user is told so, with the installed and the newer version.
   - Versions are compared by semantic versioning: a pre-release or an older tag is never offered as newer, and a major-version step is marked as one.
   - The user is asked whether to update; on yes the installed invariant becomes the newer version, on no they are not asked again about that version.
   - The check never blocks or slows a command noticeably, never fails one when the repository cannot be reached, and stays silent in non-interactive and machine-readable runs.
   - The user can turn the check off, and it says when it last checked.

   **Risks / open questions:**

   - Releases do not exist yet: ``pyproject.toml`` says 0.1.0 and no tag carries a version. A release convention (tags, who cuts them, what bumps major/minor/patch) is a precondition, shared with :need:`IDEA_058 <IDEA_058>`.
   - Install methods differ: a tool install from the repository, a pipx install, and this repository's own editable install (which follows its checkout and has no update to offer). What "update" runs for each.
   - How often it checks and from where (CLI, ``doctor``, the oracle watcher), and whether it may reach the network at all on a given machine.
   - Updating a running system: the oracle watcher and web page already re-exec on a changed installed tree (:need:`BUG_089 <BUG_089>`); installed agents and hooks need ``assets install`` or ``agents install`` after an update.
   - The consumer install shape is already an open ruling in :need:`BUG_001 <BUG_001>` (consumers get a version-pinned install); this item depends on it.

   **Why now / why this tier:** High, tier 2: without it every other improvement reaches users only by chance. Effort M: a version check against the repository, a semver compare and an update offer per install method; it rises with the release convention it needs.

   **Related:** :need:`IDEA_058 <IDEA_058>` (what is new after the update), :need:`BUG_001 <BUG_001>`, :need:`BUG_089 <BUG_089>`, :need:`IDEA_013 <IDEA_013>` (oracle push notifications, a possible channel), :need:`IDEA_004 <IDEA_004>` (uninstall, the other end of the install lifecycle).

   .. invariant-history:
      - field: area
        was: cli/main, cli/setup, oracle/build
        now: cli/main, oracle/build
        reason: drop an area name no other entry uses; the setup commands live in cli/main
        date: '2026-11-18'
      - field: requires
        was: null
        now: IDEA_116
        reason: the update check needs a version to compare; the versioning is its own item, filed 2026-12-28
        date: '2026-12-28'

.. idea:: The oracle page talks to running sessions: read, send, interrupt and answer prompts
   :id: IDEA_060
   :status: done
   :priority: high
   :effort: L
   :tier: 1
   :area: oracle/panel, oracle/webpage, oracle/webactions, oracle/scan, hosts/claude_code_launch, hosts/claude_code_telemetry
   :affects: COMP_ORACLE_PANEL, COMP_ORACLE_WEBPAGE, COMP_ORACLE_WEBACTIONS, COMP_ORACLE_SCAN, COMP_HOSTS_CLAUDE_CODE_LAUNCH, COMP_HOSTS_CLAUDE_CODE_TELEMETRY

   **Problem:** the user drives Claude sessions remotely through Claude Code Remote Control, which depends on a claude.ai login on the device. Without that login (signed out, another account, a device without the Claude app) there is no way to read or answer a running session from the phone. The oracle panel (:doc:`oracle-panel.md </architecture/oracle-panel>`) shows a session's state, never its conversation, and it deliberately has no route into a session: it never answers prompts (:need:`DEC_ADR_009_D8`, :need:`DEC_ADR_007_D18`). The only text the oracle ever types into a running session is the chain's one "continue" nudge (:need:`DEC_ADR_027_D28`). On 2026-11-19 the user asked: "I want another feature in Oracle so I can use Oracle to communicate with the running sessions, basically similar to what I can do with Claude Code remote control, but just over the web. When I don't have the login in my account, I want to be able to send messages, respond to my sessions using the Oracle, and would be nice to be able to respond to the interactive questions as well."

   **Want:** the oracle's phone page becomes the user's main way to drive running sessions remotely, with no dependence on claude.ai. It shows a session's conversation live, sends it messages, interrupts it, and answers what it waits on: interactive questions and permission prompts. How delivery, queueing and answering work is a design decision for an ADR; this item carries none.

   **Settled with the user (2026-11-19):**

   - **Why.** No dependence on claude.ai at all. The oracle page is the main remote route, so it must cover what Remote Control is used for (the scope below), not just stand in when Remote Control is unavailable.
   - **Reading.** Opening a session shows a live conversation view: the recent turns (the user's messages and Claude's text replies), tool calls as one-line summaries, newest at the bottom, refreshing on its own. Cards show only a last-message excerpt. This takes in :need:`IDEA_029 <IDEA_029>`'s Read half (the last-message excerpt and its transcript-exposure decision) as this item's first increment. IDEA_029 keeps only its Hand-off half.
   - **Sending.** To any live Claude window the oracle sees: invariant sessions and orphan windows alike. When Claude waits for input, the message is delivered at once. Mid-turn, the oracle queues it and delivers it when the turn ends. A tab where only a shell runs is always refused.
   - **Also in v1:** interrupting Claude mid-turn (the Esc key), and slash commands sent as messages (for example ``/compact``). Out of v1: expanding a tool call's input and output, launching new sessions without Remote Control, and attachments.
   - **Answering.** Both interactive questions (multiple choice, including the free-text "Other") and permission prompts, with every choice the prompt offers, "allow always" included. This reverses "This panel never answers prompts".
   - **Confirmation.** Free messages and question answers send on one tap, with a few seconds of Undo before delivery. A permission answer always goes through a confirm sheet that names the exact choice and the session.
   - **Privacy and record.** The conversation is shown as it is, to paired devices only, as plain text. The oracle stores none of it beyond the live read. The audit log records each send's device, session, time, length and hash, never the text.
   - **Priority.** Tier 1, high: built right after :need:`IDEA_057 <IDEA_057>`'s running increment 4.

   **Before any build:** its own ADR, amending :need:`DEC_ADR_007_D18` and :need:`DEC_ADR_009_D8` (the oracle never answers prompts) and :need:`DEC_ADR_009_D2` (every action is confirmed first), and settling IDEA_029's pending transcript decision (ADR-009 D17). The ADR keeps the design host-neutral, with every Claude Code specific in the host layer.

   **Acceptance:**

   - Opening a live session on the phone shows its recent turns, newest at the bottom, with tool calls as one-line summaries. A new turn appears without a reload. Text containing markup or script displays literally and runs nothing.
   - A message sent while the session waits for input arrives in it as the user's next prompt. A message sent mid-turn shows as queued, can be cancelled, and arrives when the turn ends. Each lands exactly once.
   - A message to a tab where only a shell runs, or to a window that is gone, is refused with one plain reason, and nothing is typed anywhere.
   - A session waiting on an interactive question shows the question and its choices. Choosing one, or typing an "Other" answer, answers it in the session. An answer to a question the session is no longer waiting on is refused.
   - A session waiting on a permission prompt shows what it asks and every choice it offers. Any choice goes through a confirm sheet before it reaches the session.
   - Interrupt stops a running turn. A slash command sent as a message runs in the session as if typed there.
   - One-tap sends can be undone for a few seconds, and nothing reaches the session in that time. Every send, answer and interrupt is in the audit log with device, session, time, length and hash, never its text. An unpaired device gets no conversation text and can send nothing.

   **Risks / open questions:**

   - Typing into a terminal is fragile: the wrong tab, a prompt that changed between read and answer, or input that collides with the user typing on the Mac. The ADR must make a misdelivered keystroke impossible or detectable, not just unlikely.
   - Reading questions, prompts and the conversation leans on Claude Code's transcript and UI internals, which can change without notice. A read the oracle cannot interpret must show nothing rather than something wrong.
   - Answering permission prompts, "allow always" included, from a phone widens what a lost paired device can do. Device revocation (:doc:`The oracle on your phone </guide/oracle-web>`) becomes the main control, and the ADR should say whether anything more is needed.
   - The conversation can hold secrets the user typed. The user chose no masking; the exposure stays limited to paired devices and the live read.

   **Why now / why this tier:** Tier 1, high, on the user's ruling: this is their daily remote route, and without it a session that is waiting cannot be moved from the phone. Effort L: a new ADR amending three decisions, the conversation view, a host-neutral send, queue and answer path, and prompt and question rendering.

   **Related:** :need:`IDEA_029 <IDEA_029>` (its Read half folded in here as increment 1), :need:`IDEA_027 <IDEA_027>` (the mobile control panel umbrella), :need:`IDEA_030 <IDEA_030>` (start-session, done), :need:`IDEA_057 <IDEA_057>` (the chain's nudge, the only typing today), :need:`IDEA_013 <IDEA_013>` and :need:`IDEA_018 <IDEA_018>` (alerts that could lead into this view), :need:`DEC_ADR_008`, :need:`DEC_ADR_009`, :need:`DEC_ADR_027_D28`.

   .. invariant-history:
      - from: proposed
        to: accepted
        reason: null
        forced: false
      - from: accepted
        to: in_progress
        reason: null
        forced: false
      - from: in_progress
        to: done
        reason: null
        forced: false
        ruling: 'user, 2026-11-21: IDEA_060 is complete once ADR-029 increment 7 lands'
        evidence: 2026-11-21 squash
      - from: done
        to: in_progress
        reason: 'Haiku cleanup, user ruling 2026-11-21: ADR-029 increments 5-7 were built on Haiku and are reverted to the fee9a90 tree; they are rebuilt as Opus sessions, so IDEA_060 is not done'
        forced: true
      - from: in_progress
        to: done
        reason: null
        forced: false

.. idea:: Every managed project documents its requirements and links them to what satisfies them
   :id: IDEA_061
   :status: proposed
   :priority: high
   :effort: XL
   :tier: 2
   :area: docs/needs
   :affects: COMP_CORE_NEEDS,COMP_DOMAINS_DOCS

   **Problem:** a managed project's requirements are mostly not in its documentation, so nothing shows which part of the architecture satisfies which requirement, and nothing catches a requirement that nothing satisfies. :need:`DEC_ADR_018` makes sphinx-needs the architecture's form for every managed project, and its schema already has a requirement role (:need:`DEC_ADR_018_D2`, ``req``, ``REQ_``), but :need:`DEC_ADR_018_D6` deliberately treats a role with no needs as no failure. As of 2026-11-20 invariant and Heap document no requirement needs at all, dang documents about twenty, only some of them linked to what satisfies them, and Darvag's architecture docs are still Markdown with no needs. On 2026-11-20 the user asked: "This idea is about keeping tracks of all the requirements of the project in the documentation. It should make sure that we have all the requirements of every project documented properly and link them to the architectural elements, designs, diagrams, or ADRs that are implementing or satisfying those requirements. Also, link the dependent requirements together on the Sphinx documents. This is a T2. But when we deliver it, it has to fill the gap of requirements on every project that invariant is running."

   **Want:** every managed project keeps its requirements as needs in its Sphinx docs. Each requirement links to the architecture elements, designs, diagrams or decisions that implement or satisfy it, and requirements that depend on each other are linked to each other. invariant makes sure this stays true, so a missing or unlinked requirement shows up rather than going unnoticed. Delivering it includes backfilling the requirements of every project invariant manages today. How the check, the links and the backfill work is for an ADR; this item carries none of that.

   **Settled with the user (2026-11-20):**

   - **Tier.** Tier 2.
   - **Backfill is in scope.** Delivery is not done until every project invariant manages (invariant itself, Heap, dang, Darvag and any other registered project) has its requirements documented and linked.

   **Acceptance:**

   - In each registered managed project, the Sphinx docs build strictly and hold the project's requirements as requirement needs, each with a statement of what is required.
   - Every requirement need links to at least one architecture element, design, diagram or decision that implements or satisfies it, and the built docs show those links in both directions.
   - A requirement that depends on another links to it, and the built docs show the dependency from both sides.
   - A requirement with nothing satisfying it, or a link to a need that does not exist, is reported by invariant, naming the requirement.
   - After delivery, invariant, Heap, dang and Darvag each pass that check with their backfilled requirements.

   **Risks / open questions:**

   - Where the backfilled requirements come from: drafted from each project's existing architecture docs, decisions and items, and how much the user reviews before they land. A requirement invented to fill a gap is worse than a missing one.
   - Whether the check reports or blocks, and whether it also asks the other way round (an architecture element that satisfies no requirement).
   - A project that keeps its docs in a separate docs repository or a store (:need:`DEC_ADR_014`, :need:`DEC_ADR_020`) must get the same coverage, not just projects whose docs sit in the repository.
   - Darvag's docs are not yet a sphinx-needs project, so its backfill waits on, or includes, that migration.
   - dang's existing requirements already carry links of their own; the backfill must keep them and their ids.

   **Why now / why this tier:** Tier 2 on the user's ruling: it completes the requirement leg of the sphinx-needs mandate across every managed project. Effort XL: a cross-project backfill of four projects' requirements on top of the engine change.

   **Related:** :need:`IDEA_045 <IDEA_045>` (the sphinx-needs mandate, done), :need:`IDEA_041 <IDEA_041>` (docs repositories get gates), :need:`IDEA_040 <IDEA_040>` (records in a home store), :need:`DEC_ADR_018_D2`, :need:`DEC_ADR_018_D6`.

.. idea:: The oracle closes a finished chained session's window once the session consents
   :id: IDEA_062
   :status: done
   :priority: high
   :effort: M
   :tier: 1
   :area: oracle/chain, oracle/chainstep, oracle/closehost, oracle/push, cli/main
   :affects: COMP_ORACLE_CHAIN, COMP_ORACLE_CHAINSTEP, COMP_ORACLE_CLOSEHOST, COMP_ORACLE_PUSH, COMP_CMD_ORACLE

   **Problem:** a chained session that has finished its work keeps its Claude window open, and an open window holds its project under the chain's one-at-a-time limit (:need:`DEC_ADR_027_D5`, kept by :need:`DEC_ADR_027_D30`). ADR-027 Ruling 13 releases a chained start only when it failed, was closed by the user after a stall, or was retried, so a session that ended well still blocks the queue. The oracle cannot start the next queued session until someone closes the finished window by hand, which defeats the chain when the user is away. On 2026-11-20 the user chose that the oracle closes the window itself, but only once the session confirms it has nothing more to do: "Oracle can send a message and ask the session if the session is finished and confirms that Oracle can close it, like exactly what I'm doing with the sessions."

   **Want:** when a chained session has finished and its window has gone quiet, the oracle asks the session whether it is done and may be closed. On the session's recorded yes, the oracle closes the window and the chain moves on to the next queued work. The precise mechanism is for an ADR amending ADR-027 Ruling 13, D5 and D30; this item carries none of it.

   **Settled with the user (2026-11-20):**

   - **Asking.** The oracle types one question into the session's own tab, the same route as the chain's one "continue" (:need:`DEC_ADR_027_D28`).
   - **Answering.** The session answers by recording consent, or "not yet" with a note, in the chain ledger as an engine record. The oracle never reads consent from transcript text.
   - **On consent** the oracle closes the window through the existing close-host path (:need:`IDEA_027 <IDEA_027>`) and the chain starts the next work. **On "not yet"** it asks again later. **On no answer** it notifies the user on the phone with Close and Leave open, and never closes silently.
   - **The user's window.** A window where the user has typed a turn since the teardown is the user's: it is never asked and never closed, and the user gets one notice that it holds the project.
   - **Priority.** High, queued right after ADR-027 increment 5.

   **Acceptance:**

   - A finished chained session's window is closed only after that session has recorded its consent; without it, the window stays open.
   - A window where the user typed a turn after the teardown is never asked and never closed, and the user gets exactly one notice that it holds the project.
   - A session that answers "not yet" is asked again later and its note is kept; a session that never answers leads to a phone notice offering Close and Leave open, never a silent close.
   - Once the finished window is closed, the next queued session starts without anyone touching the Mac.
   - Every ask, answer and close is in the chain ledger.

   **Risks / open questions:**

   - Typing into a terminal tab can land in the wrong place or collide with the user typing; the ADR must make a misdirected question impossible or detectable, as for the "continue".
   - "Gone quiet" and "the user typed a turn" both lean on host signals that can be late or wrong; a wrong read must err toward asking the user, never toward closing.
   - How long to wait before asking again or notifying, and how many asks before giving up, is for the ADR.

   **Why now / why this tier:** Tier 1, high: every finished chained session stalls the queue until a human closes its window, so the chain cannot run unattended without this. Effort M: a narrow ADR amendment, one engine record, and reuse of the existing nudge, close-host and push paths.

   **Related:** :need:`IDEA_057 <IDEA_057>` (done; the chain, ADR-027), :need:`IDEA_060 <IDEA_060>` (the oracle page talks to running sessions; this is a narrow, fixed case of it), :need:`IDEA_027 <IDEA_027>` (close-host), :need:`DEC_ADR_027`, :need:`DEC_ADR_027_D5`, :need:`DEC_ADR_027_D28`, :need:`DEC_ADR_027_D30`.

   .. invariant-history:
      - from: proposed
        to: accepted
        reason: null
        forced: false
        evidence: 2026-11-21 squash
      - from: accepted
        to: in_progress
        reason: null
        forced: false
        evidence: 2026-11-21 squash
      - from: in_progress
        to: done
        reason: null
        forced: false
        evidence: 2026-11-21 squash

.. idea:: Lift cli/main.py and claude_code_talk.py to the coverage floor
   :id: IDEA_063
   :status: dropped
   :priority: medium
   :effort: M
   :tier: T5
   :area: cli, hosts/claude_code_talk
   :affects: COMP_CLI_MAIN,COMP_HOSTS_CLAUDE_CODE_TALK

   **Dropped 2026-11-22:** the whole-suite sweep (docs/sweeps/2026-11-21-a1fb5f8b4886.json) has cli/main.py at 96% and hosts/claude_code_talk.py at 98% against the floor of 85, so no gap exists (user ruling 2026-11-22).

   **The want.** A scoped coverage run was reported to show src/invariant/cli/main.py at 53% and src/invariant/hosts/claude_code_talk.py at 58%, both below the 85 floor. Establish whether either file is really below the floor and, where it is, bring it to the floor or record an exception for it.

   **Why.** The figures were noted while landing ADR-029 increment 7 and were said to predate it. They are not reproduced by the one whole-suite sweep on record (docs/sweeps/2026-11-21-a1fb5f8b4886.json, floor 85), which has cli/main.py at 96% and hosts/claude_code_talk.py at 98%. A scoped run exercises only the tests it selects, so per-file figures from it read low for files the selected tests barely touch. Whether any real gap exists is unestablished; the first step is a whole-suite coverage figure for the two files. If it shows both at or above the floor, the entry should be dropped (the user's call).

   **Acceptance:**

   * A whole-suite coverage run reports cli/main.py at or above 85%, or an exception is recorded for it with a reason.
   * A whole-suite coverage run reports hosts/claude_code_talk.py at or above 85%, or an exception is recorded for it with a reason.
   * No other touched file drops below the floor.

   **Risks / open questions:**

   * Whether the gap exists at all (the sweep says it does not); and, if it does, whether an exception is the right call for either file, which is the user's decision. The floor is not changed here.

   **Why now / why this tier:** Coverage hygiene on two files, with the gap itself unconfirmed by the whole-suite sweep; medium value, effort M, so T5.

   .. invariant-history:
      - from: proposed
        to: dropped
        reason: 'Dropped 2026-11-22: the whole-suite sweep (docs/sweeps/2026-11-21-a1fb5f8b4886.json) shows cli/main.py at 96% and hosts/claude_code_talk.py at 98% against the floor of 85; no gap exists. User ruling 2026-11-22.'
        forced: false
