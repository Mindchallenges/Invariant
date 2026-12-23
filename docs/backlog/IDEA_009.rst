Ideas from IDEA_009
===================

.. idea:: session handoff ends the old Claude Code session once the successor has launched
   :id: IDEA_009
   :status: done
   :area: hosts/claude_code_launch,cli/main
   :priority: high
   :effort: S

   **The want.** After ``invariant session handoff`` has successfully launched the
   successor host session, the old Claude Code session ends itself. Once the
   successor is running the old session is not needed any more, but today it
   stays open indefinitely: on 2026-10-20 two such sessions had been sitting idle
   for about 10h after their handoffs. The launch path is
   :doc:`claude_code_launch </architecture/overview>` (ADR-005, D3 and D6), driven
   by the CLI's ``session handoff`` command (:doc:`cli.md </architecture/cli>`).

   **Why it matters.** Every handoff leaves one orphaned host session behind. It
   holds a terminal window, a host process and its bindings, and it invites the
   user to type into a session whose work has moved on, which can lead to the
   same work being started twice.

   **Acceptance:**

   - After a successful launch, the handoff output is printed in full, and a few
     seconds later the launching Claude Code process receives SIGTERM and exits.
     The terminal window stays open at a shell prompt.
   - ``--dry-run``, a refused handoff, and a failed launch never end the old
     session, so the user is never left with no session.
   - ``invariant session handoff --keep-open`` launches the successor and leaves
     the old session running.
   - If ``CLAUDE_PID`` is unset, or does not name a claude process, the handoff
     still succeeds, says that it is leaving the session open and why, and sends
     no signal.
   - No long-lived background process is left behind: the delay is a short,
     bounded, detached sleep-then-kill (or an equivalent bounded mechanism) that
     is gone within seconds of the handoff.
   - Ending the session works in any terminal and over Remote Control, because it
     signals the process rather than closing the window.

   **Decisions (user, 2026-10-20):**

   1. **Only after a successful launch.** Never on ``--dry-run``, a refusal, or a
      failed launch.
   2. **Mechanism:** after a short delay, so that the handoff output reaches the
      user first, send SIGTERM to the launching Claude Code process. Claude Code
      exposes ``CLAUDE_PID`` to its tool processes. If it is absent or not a
      claude process, say so and leave the session open.
   3. **Opt-out:** ``--keep-open``.
   4. **Bounded delay:** no long-lived background process. Use a short detached
      sleep-then-kill or an equivalent.

   **Risks / open questions:**

   - Identifying "a claude process" from a PID has to be portable (macOS and
     Linux) and must not signal an unrelated process after PID reuse. The check
     runs immediately before the signal is sent.
   - SIGTERM to the host may race the PostToolUse hook that records the handoff
     command. The delay has to cover the hook's write, or the record has to land
     before the kill is scheduled.

   **Sequencing:** after BUG_068, which touches the same module
   (``claude_code_launch``, the environment the successor is launched with).

   **Why now:** every handoff leaks a session today, and it is a small change
   (S) inside one module plus one CLI flag.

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
        reason: done in 317e1e8
        forced: false

.. idea:: A dispatched agent can ask, before doing its work, whether its session can write the work-item store
   :id: IDEA_010
   :status: proposed
   :priority: medium
   :effort: M
   :area: cli/main, data/agents

   **The want.** An agent whose job ends in a write to the work-item store
   (``backlog-curator``, ``bug-reproducer``) can ask, as its FIRST step, whether its
   session is able to make that write, and bail in seconds if not. Today a refusal
   surfaces only at the first write, after the agent has read the backlog,
   interviewed, scored and drafted, so each occurrence costs a whole agent run
   (BUG_032). The shape is a cheap pre-flight on the CLI
   (:doc:`cli.md </architecture/cli>`), e.g. ``invariant context --can-write items``
   or a ``doctor`` row, which the agent definitions under ``agents/``
   (:doc:`overview </architecture/overview>`) call before Phase 1.

   **Why it is not just invariant's own rules.** BUG_032's 2600-call matrix showed
   invariant itself allows these writes, so the refusal reported there most likely
   came from the HOST's own permission layer. A pre-flight that consults only
   invariant's rules would answer "yes" in exactly the case that motivated it. The
   answer must cover both layers, or say plainly which one it could not see.

   **Acceptance:**

   - An agent that cannot write the work-item store learns so from one command
     that returns in seconds, before it reads the backlog or asks the user
     anything.
   - The answer distinguishes "invariant refuses (rule named)", "host refuses",
     "both allow" and "invariant allows; host unknown" — it never reports "allowed"
     for a layer it did not actually probe.
   - The probe leaves no trace: no item file, no history row, no session state
     change, no residue in the store after it runs (the BUG_059 lesson).
   - ``backlog-curator`` and ``bug-reproducer`` run the pre-flight first and, on a
     refusal, bail with a report naming the refusing layer instead of starting
     their interview or repro.
   - In a session where the write is allowed, the pre-flight adds no visible
     noise to the agent's normal run.

   **Design question for the builder.** How to probe the host layer honestly
   without performing a real write. Candidates: an inert probe write inside the
   store (created and removed, reusing the ``InertStore`` mechanism from BUG_059
   where it fits); a dry-run hook payload; or, when neither can tell, reporting
   "invariant allows; host unknown" rather than guessing.

   **Risks / open questions:**

   - A probe write the host permits may itself prompt the user for permission —
     which is a refusal-in-waiting the pre-flight should surface, but must not
     turn into an extra prompt on every healthy run.
   - The host's permission decision can differ by tool (Edit vs Bash-driven CLI
     write); the probe must exercise the same path the agent's real write uses,
     or it answers a different question.
   - "Host unknown" must not decay into a silent pass; agents need a defined
     behaviour for it (proceed with a warning, most likely).

   **Related:** BUG_032 (origin — its entry asks for exactly this pre-flight);
   BUG_059 (``InertStore``, a reusable no-trace probe mechanism).

   **Why now:** each occurrence loses a full agent run, and it retires the
   folklore "dispatch filing agents from a non-isolated session".

.. idea:: A file can declare its coverage ceiling, distinct from a ratcheted shortfall
   :id: IDEA_011
   :status: proposed
   :priority: medium
   :effort: M
   :area: core/rules, core/manifest

   **The want.** A project can declare, per path and in a reviewable diff, that a
   file's coverage CEILING sits below the project floor, for a reason that is a
   property of the ecosystem rather than of any change: e.g. SwiftUI view bodies
   and ``Button`` action closures, which no test runner in that ecosystem executes.
   The shape is an explicit key in ``methodology.gates`` (see
   :doc:`manifest.md </architecture/manifest>`), beside ``non_source``,
   ``coverage_exclude`` and ``coverage_baseline``, and a ``coverage.meets_floor``
   verdict that names a held file as "held to its declared ceiling", distinct
   from a ratcheted shortfall.

   **Why not ``coverage_baseline``.** The 2026-10-21 repro of BUG_054 showed
   ``coverage_baseline`` can already hold such a file: at a global floor of 90, a
   file pinned to 14 passes at 14.83%, blocks at 10%, and its neighbours still
   bind at 90. So this is about meaning and reviewability, not capability.
   ``coverage_baseline`` is documented and worded as "pre-existing shortfall,
   ratcheted", i.e. debt to pay down. The consuming project's baseline-file header
   forbids seeding it with a permanent ceiling, and the verdict cannot tell a
   measured ceiling from an ordinary gap. A ceiling is a standing claim about
   the file, not debt, and a reviewer should see it as one.

   **Evidence.** BUG_054's symptom table: four view files in the consuming project
   at 0-15% under a floor of 90, so a copy-only change that authored only 100%
   covered lines could not land. The same project's ratchet record shows a
   complete extraction refactor of a sibling view topping out near 89.

   **Acceptance:**

   - A project can name one exact path and a ceiling number for it. That file
     passes at or above its ceiling and blocks below it, while every other
     touched file is still held to the global floor.
   - The verdict for a file held by a ceiling says so, in wording distinct from a
     ``coverage_baseline`` hold. A reader can tell "declared ceiling" from
     "ratcheted shortfall" without opening the manifest.
   - A ceiling never widens to a directory: a glob or a directory path is refused
     at manifest load with a message naming the key.
   - A ceiling entry with no stated reason is refused (if the builder settles on
     a required reason; see below).
   - A file with no ceiling entry behaves exactly as today. Neither
     ``coverage_baseline`` nor ``coverage_exclude`` changes meaning.

   **Design questions for the builder:**

   - Does a ceiling ratchet, so that it may only go up once the file measures
     higher, the way ``coverage_baseline`` tightens?
   - How does it order with ``non_source``, ``coverage_exclude`` and
     ``coverage_baseline`` in ``core/rules.py::_coverage_meets_floor``? BUG_054's fix
     sketch says ordering is the whole of the safety: it is asked LAST, and only of
     what the floor already rejected.
   - Must each entry carry a reason (the ecosystem property that caps it)?
   - Should a path that is in both ``coverage_baseline`` and the ceiling key be
     refused as a double statement?
   - Path spelling goes through BUG_071's ``project_relative`` normaliser, so ``x``
     and ``./x`` are one entry.

   **Related:** BUG_054 (origin; closed not_reproducible 2026-10-21, the engine
   already holds a per-path number); BUG_026 (the coverage levers); BUG_071 (path
   normaliser).

   **Why now / why this tier:**

   Medium value: it unblocks view-heavy consuming projects honestly, without
   abusing a debt ledger. M effort: one manifest key, one rule branch whose
   ordering must be proven, and verdict wording.

.. idea:: Session Oracle v1 — a machine-wide monitor of every running session
   :id: IDEA_012
   :status: proposed
   :priority: high
   :effort: L
   :tier: 2
   :area: oracle (new), hosts/claude_code, cli/main

   **The want.** One place, for the whole machine, that knows every running
   session in every invariant project and tells you when one needs you. Today
   several sessions run at once across projects, often driven remotely, and
   nothing says that one is waiting on a permission prompt, blocked by a gate,
   stuck, finished, or failing. That state is split across per-project stores
   (see :doc:`state_model.md </architecture/state_model>`), and no hook sees a
   permission prompt. The shape is a machine-wide, read-only **Session Oracle**:
   an always-on background watcher (launchd), a user-level project index, and a
   live terminal dashboard. It lists every session, shows its state, recommends
   the exact next command for each, and raises a macOS notification when a
   session needs you.

   **Settled in the interview (2026-10-22):**

   - **Scope.** Every invariant project on the machine. A project registers
     itself on ``init`` and on its first session start, and can be removed.
   - **Rows.** Invariant sessions with their Claude Code host sessions nested
     under them, plus host sessions that have no invariant session. Live, parked
     and stranded sessions are all shown.
   - **"Oracle"** means it recommends the exact next command (argv and cwd) for
     each session, not just its state.
   - **Alerts in v1:** waiting on you (a permission prompt or a question); a gate
     is blocked; stuck (no activity for 20 minutes while a turn is running);
     finished and awaiting merge; an error or a failed test run.
   - **Shown but no alert:** stranded sessions, leaked worktrees and processes,
     parked sessions, and an idle "your turn".
   - **Powers.** Every action needs confirmation first: one key, then a confirm
     modal that shows the exact command. It never answers or approves a
     permission prompt for you.
   - **Primary surface.** The live dashboard: a Textual TUI that ships as an
     optional extra (``invariant[oracle]``), with macOS notifications as the v1
     alert channel.

   **Acceptance:**

   - With 3 projects and 5 sessions open, the dashboard shows all of them within
     5 seconds.
   - A session waiting on a permission prompt turns red and you get a macOS
     notification within 30 seconds. Answering the prompt clears the row and
     re-arms the alert.
   - A project added with ``invariant init``, or by starting its first session,
     shows up with no manual step. ``oracle projects remove`` takes it out.
   - The same rising edge never alerts twice. ``invariant oracle list --json``
     matches the dashboard.
   - No scan writes to any project's state root. One broken project shows as an
     error row and does not hide the others.
   - An action runs only after you confirm the exact command it will run.

   **Architecture sketch** (from the approved plan, 2026-10-22; summarised):

   - A new ``oracle/`` package that nothing in ``core/`` or ``domains/`` imports.
     Modules: home (user-level state dir, ``$INVARIANT_HOME`` override); a project
     index keyed by state root; a per-project attention sidecar under each state
     root (one writer, atomic replace); a read-only scan over the inert store;
     pure ``classify`` and ``recommend`` functions with an injected clock; a gate
     cache that evaluates only on a fingerprint change while the session is
     idle; a 5-second watcher tick with a snapshot and a rising-edge de-dup
     ledger; a notifier seam (osascript); a launchd installer seam; and the TUI.
   - Hook changes in the Claude Code host adapter (see
     :doc:`overview.md </architecture/overview>`, ``hosts/``): a seventh hook,
     ``Notification``, plus sidecar writes on PreToolUse(AskUserQuestion),
     PostToolUse, UserPromptSubmit, Stop and SessionEnd. These writes are
     guarded and can never change a hook verdict.
   - CLI (see :doc:`cli.md </architecture/cli>`): ``invariant oracle list | watch | tui | projects list|add|remove|prune | install | uninstall | notify-test``.
   - Docs: a new ADR ("a machine-wide, read-only oracle": user-level state, the
     attention sidecar, the first stored pid, gate alert = a recorded refusal,
     confirmed subprocess actions, the first daemon, the first optional
     dependency); a new architecture page for the oracle; updates to
     overview, state_model and cli.
   - Build order, one landable TDD increment each: (1) home + project index +
     auto-registration; (2) attention sidecar + Notification hook; (3) scan,
     signals, recommend, ``oracle list``; (4) watcher, de-dup ledger, notifier,
     ``watch --once``, ``notify-test``; (5) gate cache; (6) launchd
     install/uninstall; (7) TUI behind the ``[oracle]`` extra.

   **Related:**

   - BUG_040 is a **known gap**, documented and not fixed here. A host session
     rooted in another repository is mis-attributed, so it shows as an orphan
     host row.
   - IDEA_007 is a sibling. The host-binding history decides how a resumed
     session's earlier hosts nest.
   - IDEA_010 is a sibling. A host-layer write refusal is one more "blocked"
     cause.
   - Follow-ons, each filed as its own idea: IDEA_013 (phone push), IDEA_014
     (status line and prompt-line injection), IDEA_015 (a hosted web
     dashboard), IDEA_016 (a Claude artifact dashboard), IDEA_017 (extended
     oracle actions), IDEA_018 (alerting on an idle "your turn").

   **Risks / open questions:**

   - A host that crashed without SessionEnd could stay "waiting" forever. The
     plan answers this with a pid liveness check and a process-name guard, plus
     a fallback to amber after 6 hours.
   - launchd runs with a minimal environment, and an editable install can move.
     The plist uses an absolute interpreter and an explicit PATH, and ``doctor``
     checks that the interpreter still exists.
   - The ``notification_type`` field may drift between Claude Code versions. The
     plan falls back to matching the message text.
   - Whether the host pid is present in the hook environment is unconfirmed.
     Increment 2 checks it against a real hook first, and falls back to walking
     the parent pid if it is missing.

   **Why now / why this tier:**

   High value: it touches every session, every day, and it is the only thing
   that would catch a session silently waiting on you. L effort: it is the first
   daemon, the first user-level state and the first optional dependency, plus a
   new hook. That makes it T2 (strategic), not T1.

.. idea:: Session Oracle alerts reach your phone as a push notification
   :id: IDEA_013
   :status: done
   :priority: medium
   :effort: S
   :tier: 5
   :area: oracle

   **The want.** When the Session Oracle (IDEA_012) raises an alert, you also
   get it on your phone, so that a session waiting on you while you are away
   from the Mac does not sit idle for hours. Sessions are often driven remotely,
   and that is exactly when a macOS notification goes unseen. The shape is a
   second implementation behind v1's notifier seam, fed by the same rising-edge
   de-dup ledger, so v1's alert rules and de-dup carry over unchanged.

   **Acceptance:**

   - An alert that would raise a macOS notification also reaches the phone
     within 30 seconds, and only once per rising edge.
   - Push is opt-in and off by default. ``invariant oracle notify-test`` exercises
     it.
   - The pushed text carries the project, the session and the condition. It
     carries no transcript content, no paths and no prompt text.
   - A failing push provider is reported in ``oracle watch`` output and does not
     delay the other notifiers.

   **Risks / open questions:**

   - Which provider to use (a self-hosted relay, a push service, or the host's
     own mobile notifications). Every option sends data off the machine, so the
     payload must stay minimal and the credential must stay out of the
     manifest.

   **Why now / why this tier:**

   Follow-on to IDEA_012. Medium value: it matters most for remote driving. S
   effort behind an existing seam. T5.

   .. invariant-history:
      - from: proposed
        to: accepted
        reason: folded into ADR-027 by ruling 8; built as increment 4 (ruling 17)
        forced: false
        evidence: 2026-11-21 squash
      - from: accepted
        to: in_progress
        reason: built in ADR-027 increment 4
        forced: false
        evidence: 2026-11-21 squash
      - from: in_progress
        to: done
        reason: 'ADR-027 increment 4 landed (2026-11-21 squash): web push alongside the Mac banner, opt-in per device, notify-test exercises it'
        forced: false
        evidence: 2026-11-21 squash

.. idea:: Status line and prompt line show which other sessions need you
   :id: IDEA_014
   :status: proposed
   :priority: medium
   :effort: M
   :tier: 5
   :area: oracle, hosts/claude_code

   **The want.** Inside any one Claude Code session, you can see at a glance
   that ANOTHER session needs you, without switching to the Session Oracle
   dashboard (IDEA_012). The shape has two parts. (1) A status-line command
   that prints a compact count read from the watcher's snapshot, e.g. "2
   waiting, 1 blocked". (2) Prompt-line injection: the existing host hooks add
   a one-line note to the context when other sessions are waiting, the same way
   invariant already injects state (see
   :doc:`overview.md </architecture/overview>`, "Injecting state instead of
   rules").

   **Acceptance:**

   - The status line shows the count of alerting sessions across all projects,
     with no more than one watcher tick of lag, and shows nothing when none are
     alerting.
   - The status line never scans the projects itself. It reads only the
     snapshot, and degrades to a blank or "watcher off" display when no
     snapshot exists.
   - The injected note names which sessions need you and the recommended
     command for each. It is never injected into the session it describes.
   - Both parts are opt-in.

   **Risks / open questions:**

   - Injection costs context tokens on every turn. It may need rate limiting, or
     a rule that it fires only on a change.

   **Why now / why this tier:**

   Follow-on to IDEA_012. Medium value. S–M effort that reuses the snapshot and
   the existing hooks. T5.

.. idea:: Session Oracle dashboard as a hosted website
   :id: IDEA_015
   :status: proposed
   :priority: medium
   :effort: L
   :tier: 3
   :area: oracle

   **The want.** You can see the Session Oracle (IDEA_012) dashboard from any
   browser, including on a phone, as a hosted website (e.g. on Vercel). Its sibling is IDEA_016. The v1
   dashboard is a local TUI. The shape is an opt-in publisher that pushes a
   redacted snapshot to a hosted endpoint, plus a read-only web page that
   renders the same rows, states and recommended commands.

   **Acceptance:**

   - With publishing on, the hosted page shows the same sessions and states as
     ``invariant oracle list --json``, within one watcher tick plus the publish
     latency.
   - The page is not readable without authentication.
   - The published snapshot holds no paths that embed a username, no transcript
     or prompt text, and no host identifiers beyond opaque session ids. A
     privacy check runs on every publish.
   - Publishing is off by default. Turning it off stops all outbound traffic.
   - The web page is read-only in this idea. Acting from the web is out of scope.

   **Route chosen for now (2026-10-22):** for remote access the user chose the
   local plus Tailscale route, IDEA_023: a page served from the Mac over the
   private tailnet, so session data never leaves their devices, with the TUI's
   confirm-first actions. This idea is not dropped. It stays open as the
   hosted alternative.

   **Risks / open questions:**

   - This is the first time invariant sends state off the machine. It needs its
     own ADR covering the trust boundary, authentication, retention, and what
     is redacted.
   - Hosting choice and cost.

   **Why now / why this tier:**

   Follow-on to IDEA_012. Medium value: remote visibility. L effort because of
   the trust boundary, not the rendering. T3 (scope expansion: a new external
   system).
