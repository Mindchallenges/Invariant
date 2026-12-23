Ideas from IDEA_016
===================

.. idea:: Session Oracle dashboard as a Claude artifact
   :id: IDEA_016
   :status: proposed
   :priority: medium
   :effort: M
   :tier: 3
   :area: oracle

   **The want.** You can see the Session Oracle (IDEA_012) state as a Claude
   artifact dashboard: a live document in the Claude web app that renders the
   oracle's rows and alerts. You can read it alongside a chat, and from any
   device signed into the account. This is an alternative to the hosted website
   (IDEA_015), not a replacement for it.

   **Acceptance:**

   - An opt-in command publishes or refreshes the artifact from the watcher's
     snapshot. The artifact shows every session's project, state, alert and
     recommended command.
   - The artifact refreshes on a change in the snapshot, not on every tick.
   - The published content follows the same redaction rules as the hosted
     dashboard. No transcript or prompt text, and no paths that embed a
     username.
   - The artifact is read-only. Acting from it is out of scope.

   **Risks / open questions:**

   - What API or tool surface exists for updating an artifact from a background
     process, rather than from inside a chat turn. This may need a spike first.
   - Data leaves the machine. It shares the trust-boundary ADR with the hosted
     dashboard (IDEA_015).

   **Why now / why this tier:**

   Follow-on to IDEA_012. Medium value. M effort, with unknowns in the publish
   surface. T3 (scope expansion: a new external system).

.. idea:: Session Oracle can clean up and unstick sessions, each on confirm
   :id: IDEA_017
   :status: dropped
   :priority: medium
   :effort: M
   :tier: 5
   :area: oracle, cli/main

   **Dropped 2026-10-23:** folded into IDEA_027 (the mobile-first control panel), which builds this action list as its clean-up and unstick controls. The body below stays the spec of record for those actions.

   **The want.** The Session Oracle (IDEA_012) can clean up and unstick
   sessions, not just run their recommended next command. v1's actions run the
   recommended command after a confirm. This idea adds:

   - closing or abandoning a stranded session
   - killing a leaked background process left behind after a hand-back
   - tearing down an orphaned worktree
   - nudging or re-dispatching a stuck agent

   They are offered from the dashboard and from ``invariant oracle`` subcommands.

   **Fixed by the interview (2026-10-22):** every action needs confirmation
   first. It is one key, then a confirm modal that shows the exact command and
   its cwd. The oracle never answers or approves a permission prompt for the
   user, and nothing in this idea changes that.

   **Acceptance:**

   - Each action shows the exact command and what it will destroy, if anything,
     before it runs, and does nothing unless you confirm.
   - A destructive action (a worktree teardown, a process kill) re-checks its
     precondition at confirm time, and refuses if the session became live in
     the meantime.
   - Every action runs through the same CLI path a user would type, so the
     engine's gates still apply. The oracle gets no bypass.
   - There is no path by which the oracle answers or approves a host permission
     prompt.

   **Note 2026-10-22:** IDEA_025 carves out the first action from this list: closing a leftover orphan host on confirm, with a confirm-time check of pid, process name and Claude session id. The rest of this list stays here, and IDEA_025's check is the pattern a process kill here should reuse. IDEA_025 also records three leftover sessions and worktrees in the other registered project for this list's clean-up.

   **Risks / open questions:**

   - A process kill or teardown on a misclassified session destroys work. The
     liveness check (pid plus process-name guard) must be trustworthy before
     any destructive action ships.
   - BUG_040's mis-attributed cross-root hosts must never be offered a
     destructive action.

   **Why now / why this tier:**

   Follow-on to IDEA_012. Medium value. M effort, mostly safety checks. T5.

   .. invariant-history:
      - from: proposed
        to: dropped
        reason: 'Folded into IDEA_027 (2026-10-23): its action list is built there as the panel''s clean-up and unstick controls'
        forced: false

.. idea:: Session Oracle can alert on an idle your-turn session
   :id: IDEA_018
   :status: proposed
   :priority: low
   :effort: XS
   :tier: 6
   :area: oracle

   **The want.** The Session Oracle (IDEA_012) can ALERT when a session has gone
   idle on "your turn": the host finished its turn and is waiting for your next
   prompt. In v1 that condition is shown on the dashboard but never alerts,
   because it fires after every turn and would drown out the real signals. This
   idea makes it a separate, opt-in alert with its own delay.

   **Acceptance:**

   - With the alert enabled, a session idle on "your turn" for longer than a
     configured delay raises one notification. With it disabled (the default),
     the v1 behaviour is unchanged.
   - The alert does not fire for a session already alerting under a stronger
     condition (waiting, blocked, finished, error).
   - The alert re-arms only after a new turn starts.

   **Risks / open questions:**

   - Noise. The right default delay is unknown, and it may need a per-project
     override.

   **Why now / why this tier:**

   Follow-on to IDEA_012. Low value: polish on an existing signal. XS effort, one
   classifier branch and a threshold. T6.

.. idea:: A maintainer-ruled closure edge for an already-fixed bug, carrying its provenance
   :id: IDEA_019
   :status: done
   :priority: high
   :effort: M
   :tier: 2
   :area: data/machines/bug.yaml, core/items

   **The want.** A bug can close as "already fixed" through the engine, with a
   record of who ruled it and on what evidence. Today
   ``data/machines/bug.yaml`` (the bug machine, see
   :doc:`state_model.md </architecture/state_model>`, "Domain: work item") allows only ``filed -> reproduced | not_reproducible | wont_fix``, and ``fixed`` is reachable only from
   ``reproduced``. Sometimes ``bug-reproducer`` returns ALREADY-FIXED: the test
   passes on main, goes red with the fix reverted, and the fixing commit is
   named. The only engine route from ``filed`` is then ``not_reproducible``, which
   records the wrong meaning ("we tried and it did not fire", not "it was real
   and is fixed"). A consuming project hand-edited ``:status:`` instead, which
   left no record of the ruling at all.

   **Proposed shape.**

   - An explicit edge that carries provenance. Either ``invariant item transition <id> fixed --ruling "<who/date>" --evidence <commit>``, legal from ``filed``
     only when both are given, or a dedicated ``already_fixed`` edge or state. The
     ruling and evidence go into the history row.
   - Optional retirement in the same transition: when the backend declares a
     closed store, a closing transition moves the entry there verbatim, in one
     write.
   - A stated guarantee, enforced by tests on every backend, that a transition
     never drops or rewrites body text.

   **Acceptance:**

   - A ``filed`` bug with a named fixing commit and a ruling can reach a closed
     "fixed" meaning in one engine command, and its history shows the ruling, the
     evidence commit and that it skipped ``reproduced``.
   - The same command without a ruling or without evidence is refused, and the
     message names what is missing. ``filed -> fixed`` stays illegal otherwise.
   - ``not_reproducible`` is never the only route for an already-fixed verdict.
     The item list and ``item show`` tell the two apart.
   - On a backend with a declared closed store, a closing transition with
     retirement leaves the entry in exactly one store, its body byte-identical.
   - A transition round-trip test on each backend proves body text survives
     unchanged.

   **Architecture sketch:**

   - ``data/machines/bug.yaml``: the new edge or state, and its entry gate
     (ruling and evidence present).
   - ``core/items``: history-row fields for ruling and evidence; a backend-declared
     closed store and an atomic move. This is the same declaration BUG_074 (c)
     needs, so agree the key once.
   - ``domains/workitem`` and ``cli`` ``item transition`` (see
     :doc:`cli.md </architecture/cli>`, "Work items"): the flags.

   **Risks / open questions:**

   - A red test with the fix reverted arguably IS a reproduction. An alternative
     is to record ``reproduced`` (evidence: revert-red) and then ``fixed``
     (evidence: the commit) in one ruled command. That needs no new edge, but it
     writes a reproduction no-one ran on the shipped tree. The builder picks one
     and says why.
   - Does the ruling need a human, or is a ``bug-reproducer`` verdict enough?
     Today only ``bug-reproducer`` may record ``reproduced``.
   - Is retirement a backend capability or a manifest key? It must not make the
     markdown backend (one file per item, no archive) grow an archive it does
     not want.
   - Body-text survival was probed and held. The only rewriting seen was
     BUG_065's (a wrapped option reflowed, a blank line lost), now fixed.

   **Related:** :need:`BUG_065 <BUG_065>` (prerequisite: the transition must not
   rewrite the entry before it can be trusted to move one);
   :need:`BUG_073 <BUG_073>` (sphinx_needs drops history, where the ruling would
   live); :need:`BUG_074 <BUG_074>` (the closed-store declaration);
   :need:`BUG_066 <BUG_066>` (an earlier lifecycle gap for repro-only sessions).

   **Why now / why this tier:**

   The reporting project's curator is hand-editing status today, which defeats
   the lifecycle's audit trail. M effort: one machine edge, two history fields,
   and a backend capability. Tier 2: medium value with a strong unlock (an
   honest record for every ALREADY-FIXED verdict).

   .. invariant-history:
      - from: proposed
        to: accepted
        reason: null
        forced: false
      - from: accepted
        to: in_progress
        reason: work started in session c12456c7
        forced: false
      - from: in_progress
        to: done
        reason: shipped in cf9f356
        forced: false

.. idea:: Warn before a gated-role agent is dispatched in a session with no pipeline running
   :id: IDEA_020
   :status: done
   :priority: medium
   :effort: S
   :tier: 5
   :area: hosts/claude_code, core/rules

   **The want.** An agent in a gated role (``agents.roles`` design or review) is
   sometimes dispatched in a session with no pipeline running. Today the only
   notice arrives at PostToolUse ("was NOT recorded as evidence: session has no
   pipeline running"), after the agent has already done its work. A pipeline
   started later then finds its ``agents.*_ran`` gate unmet, and the whole dispatch
   has to be repeated. The want is a warning at PreToolUse, before the dispatch,
   so the operator can start the pipeline first or dispatch knowingly. See
   :doc:`state_model.md </architecture/state_model>`, "Agent-role gates".

   **Decided (2026-10-20):** a warning only, never a block. Agent runs recorded
   against the session are NOT carried over to a later pipeline: evidence is
   per-pipeline on purpose, and this idea does not reopen that.

   **Acceptance:**

   - Dispatching an agent whose role is design or review, in a session with no
     running pipeline, prints a warning before the agent runs. The warning names
     the agent, its role, and that its run will not count as evidence for a
     later pipeline.
   - The dispatch still proceeds. The warning does not block, ask, or need an
     override.
   - An agent in a non-gated role (e.g. the backlog curator) gets no warning.
   - With a pipeline running, a gated-role dispatch gets no warning. The
     existing PostToolUse recording is unchanged.
   - The PostToolUse "NOT recorded as evidence" notice still fires as today.

   **Risks / open questions:**

   - The role lookup at PreToolUse must read the same ``agents.roles`` mapping the
     gates use, or the warning and the gate can disagree.
   - Under a stand-down, should the warning stay quiet like other enforcement,
     or still speak because it is advisory?

   **Related:** :need:`BUG_040 <BUG_040>` (a dispatch from a host session rooted in
   another repository is recorded nowhere: a different reason a run fails to
   count).

   **Why now / why this tier:**

   Medium value: it saves a wasted full design or review dispatch, which is the
   most expensive step in a pipeline. S effort: one PreToolUse branch in
   ``hosts/claude_code.py`` ``_pre_tool_use``, reusing the role lookup in
   ``core/rules``. Tier 5.

   .. invariant-history:
      - from: proposed
        to: accepted
        reason: user approved the ordered fix queue (BUG_075, IDEA_019, BUG_074, IDEA_020)
        forced: false
      - from: accepted
        to: in_progress
        reason: work started in session 7be8db18
        forced: false
      - from: in_progress
        to: done
        reason: shipped in b5612ce
        forced: false

.. idea:: The project plan is the default source of session state: plan next, and plan-derived handoff notes
   :id: IDEA_021
   :status: proposed
   :priority: high
   :effort: L
   :tier: 3
   :area: cli/main, core/manifest, hosts/claude_code

   **The want.** The project's plan becomes the default source of session state,
   so a handoff note no longer has to carry "what is next". Today the note is the
   only place that state lives, which makes notes long (see
   :need:`BUG_075 <BUG_075>`) and lets them drift from the plan they restate. There
   is no ``plan`` command today. Maintainer direction, 2026-10-20.

   **Proposed shape.**

   1. A plan-derived next item, e.g. ``invariant plan next``. A manifest setting
      names the plan file and how to read item status, so the rule is not
      specific to one project. The reporting project's rule: the next item is
      the first non-DONE item in the lowest phase.
   2. Session start and hook context show the derived next item by default.
   3. ``session handoff`` without ``--note`` derives the note from the plan: the
      next item plus the live worktrees.
   4. Optional: a handoff check that flags note items that are tracked in
      neither the backlog nor the plan.

   **Acceptance:**

   - With a plan declared in the manifest, ``invariant plan next`` prints the
     first not-done item of the lowest phase. With every item done it says so.
     With no plan declared it exits with a message naming the manifest key.
   - The SessionStart greeting (and ``invariant context``) shows that next item
     when a plan is declared, and nothing new when none is.
   - ``session handoff`` with no ``--note`` records a note naming the plan's next
     item and each live worktree. An explicit ``--note`` still wins.
   - A plan whose status cannot be read (unknown status word, missing file) is
     reported as unreadable, never as "nothing next".
   - (Optional) The handoff check names any note line that matches no backlog
     item and no plan item.

   **Architecture sketch:**

   - ``core/manifest``: a plan key (file path, status-reading rule).
   - A plan reader behind a small protocol, so the status rule is configuration,
     not code per project.
   - ``cli`` (a new ``plan`` group; see :doc:`cli.md </architecture/cli>`) and
     ``session handoff``; ``hosts/claude_code`` greeting context.

   **Risks / open questions:**

   - How general can "how to read item status" be? A regex over lines, a
     sphinx_needs-style directive option, a markdown checkbox? Start with one
     shape and say which.
   - Is "lowest phase" a general concept, or should the ordering rule itself be
     configured?
   - The derived note must pass the same privacy screening as a typed one.
   - A derived note keeps the typed line short only once BUG_075's temp-file fix
     lands. The two compose and neither blocks the other.

   **Related:** :need:`BUG_075 <BUG_075>` (long handoff notes fail to launch; this
   idea shortens them, BUG_075 makes any length safe);
   :need:`IDEA_008 <IDEA_008>` (handoff note lifecycle).

   **Why now / why this tier:**

   Maintainer direction, and it removes the class of long, drifting notes behind
   BUG_075. L effort: a new command group, a manifest key, greeting and handoff
   integration. Tier 3: a new concept (the plan as state) across cli, manifest
   and the host.

.. idea:: Retire a closed item into items.closed_path on its closing transition
   :id: IDEA_022
   :status: proposed
   :priority: medium
   :effort: L
   :tier: 5
   :area: core/items, domains/workitem, cli/main

   **The want.** When an item reaches a closing status, ``invariant item transition`` moves the entry out of the open store and into the closed store
   that ``items.closed_path`` declares, in the same transition. This is the
   deferred half of :need:`IDEA_019 <IDEA_019>` (done, cf9f356).
   :need:`BUG_074 <BUG_074>` (fixed, 07ee5c7) made the key real, but only as
   something to read: id minting and ``item new``'s explicit-id check count the ids
   retired there, and nothing writes it. Today a project with a closed store has
   to retire an entry by hand, outside the FSM. The record of the move then sits
   in the one store the gates cannot see (state_model.md, "The store the gates
   cannot sit in front of"). The read side has the same gap: ``item list``,
   ``item show`` and ``item transition`` read only the open store, even when
   ``closed_path`` is set, so a retired entry cannot be listed, shown or looked up
   through the CLI.

   **Proposed shape.** A closing transition on a backend with ``closed_path`` set
   writes the entry, with its whole body, history and residue unchanged, into the
   closed store and removes it from the open store. The entry ends up in exactly
   one of the two stores. With ``closed_path`` unset, behaviour is unchanged: the
   markdown backend grows no archive. The read verbs consult both stores.

   **Acceptance:**

   - With ``closed_path`` set, transitioning an item to a closing status leaves it
     in the closed store and not in the open store. Its body, history and residue
     are byte-identical to what the open store held, plus the new history row.
   - A write that lands in one file and not the other is either impossible or
     detected and recoverable: no run leaves an entry in both stores, or in
     neither, without a command that names the state and the way out.
   - ``item list`` (with closed statuses), ``item show <id>`` and ``item transition``
     find an entry that lives in the closed store.
   - With ``closed_path`` unset, every existing test and every markdown backlog
     behaves exactly as before.

   **Architecture sketch:**

   - ``core/items``: a backend-level retire (write to closed, remove from open)
     and a read path that covers both stores.
   - ``domains/workitem``: ``WorkItemDomain.transition`` calls retire on entering a
     closing status, after the gates pass.
   - ``core/manifest``: ``items.closed_path`` already exists (manifest.md, "The ids a
     store has spent, and the closed store"). No new key is expected.

   **Risks / open questions:** Recorded by feature-architect in
   :doc:`state_model.md </architecture/state_model>` under "Retirement is
   deferred".

   - (a) **Atomicity.** The move touches two files. It needs to be one atomic
     outcome, or it needs a recovery path for a write that lands in one file and
     not the other, e.g. write closed first, then remove open, with a check that
     detects an id present in both stores.
   - (b) **Placement in the closed file.** The closed store has its own layout,
     so where an entry goes in it is unresolved. The ``--section`` / ``--after``
     placement BUG_074 (b) added for the open store may be reusable here.
   - (c) **Prerequisite: :need:`BUG_073 <BUG_073>`.** The only backend that wants a
     closed store today is sphinx_needs, and it does not persist item history.
     Until BUG_073 is fixed, retiring an entry there would carry its ruling and
     history into the archive as nothing.

   **Why now / why this tier:**

   It closes the gap IDEA_019 and BUG_074 left open, but only sectioned backends
   with a closed store need it, and it waits on BUG_073. That makes it a Tier 5
   item at medium priority, not Tier 2.
