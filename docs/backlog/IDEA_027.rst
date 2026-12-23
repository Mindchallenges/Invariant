Ideas from IDEA_027
===================

.. idea:: Session Oracle web page becomes a mobile-first control panel
   :id: IDEA_027
   :status: proposed
   :priority: high
   :effort: XL
   :tier: 3
   :area: oracle, cli/main

   **The want.** The Session Oracle web page (IDEA_023, over HTTPS by IDEA_026)
   should be a clear, mobile-first control panel for the phone. Today it is a
   terminal listing rendered as HTML. On 2026-10-23 the user said, after using
   it on an iPhone: "the UI is really not mobile friendly and unclear. It has
   to be a nice mobile friendly control panel." What they saw on the phone:

   - Internal jargon on the surface: "(isolated)", "early · bugfix:fixing",
     "pid unknown", full host UUIDs, and the confirm's environment note ("on
     top of this environment, with Claude Code's host markers and
     INVARIANT_SESSION_ID removed").
   - Raw absolute paths and argv are the main content, and they wrap mid-word.
   - The header's "2 need you" does not take you to them. There is no
     attention-first order and no summary.
   - The only control is one small "run..." per card. There is no session
     detail view and no other action.
   - A failed action dumps raw shell output (in one case a whole destination
     discovery script) instead of a plain reason.
   - There is no home-screen app (manifest, icon), no safe-area insets, and
     the button casing is inconsistent ("Run it" / "close").

   The proposed shape is a redesign of the page's view and markup
   (``oracle/web``, ``oracle/webpage``, ``oracle/webactions``; see
   :doc:`oracle.md </architecture/oracle>`, "Shipped: the web page"). It also
   takes in the scope of IDEA_017 (clean-up and unstick actions) and IDEA_025
   (orphan host classes and close host), so that the panel has real controls.
   Both entries are dropped as folded into this one, and their bodies stay the
   spec of record for those actions.

   **Settled with the user (2026-10-23):**

   - **Process.** Plan first, then design: a mobile mockup the user approves
     before any build. Then implement in increments. Everything is documented
     in a new ADR, in oracle.md and in the guide,
     :doc:`The oracle on your phone </guide/oracle-web>`.
   - **First screen.** A summary strip, e.g. "2 need you · 3 working · 1
     stale", where each count jumps to its group. Cards follow in the order
     needs-you, then stuck or orphaned, then working, then idle. Each card
     shows the project name, a short session label, the state in plain words
     ("Waiting for your answer · 12 min") and one primary button. Paths, argv,
     pids and host ids appear only in the detail view.
   - **Controls.** All four are in scope: (a) a session detail view, (b)
     IDEA_017's actions, (c) IDEA_025's close a leftover host, and (d) copy a
     command to the clipboard. (b) and (c) are folded in here.
   - **Home-screen app.** In scope: a web manifest, an icon, standalone
     display and safe-area insets.
   - **Push alerts.** Out of scope. They stay in IDEA_013 as a follow-on.
     This item's home-screen app is the precondition for iOS web push, one of
     IDEA_013's provider options.
   - **A failed action.** One plain line of reason, plus a "show full output"
     toggle.

   **Constraints that stay:** Tailscale only, paired device token, and every
   action confirmed first (ADR-007 D18, ADR-008 D8 to D13). The oracle never
   answers or approves a permission prompt, and never runs a step on a row
   waiting on one. Auto-refresh stays, with "updated N s ago" and a stale flag
   (ADR-008 D6, D18). Assets stay inline under the nonce CSP, with no CDN and
   no other origin.

   **Scope v1, in increments (order to be confirmed by the plan):**

   1. **Plan.** The increments and the decisions the ADR must record, above
      all that the oracle gains destructive powers (signal a host, kill a
      process, tear down a worktree), which amends ADR-007's read-only premise.
   2. **Design.** A static mobile mockup of the first screen, a card, the
      detail view, the confirm sheet and a failed action, drawn from the
      project's existing look. The user approves it before step 3.
   3. **Plain-language panel.** The summary strip, attention-first ordering,
      plain-word states and labels, the detail view, copy command, consistent
      button wording, and no mid-word wrapping.
   4. **Home-screen app.** Manifest, icon, standalone display, safe-area
      insets, all served under the existing CSP and token rules.
   5. **Failure reasons.** A failed action leads with a one-line reason; the
      full output sits behind a toggle.
   6. **Orphan hosts and close host** (IDEA_025's scope v1, unchanged): the
      four orphan classes, one summary line per project, and close host with
      its confirm-time pid, process-name and session-id check.
   7. **Clean-up and unstick actions** (IDEA_017's list): close or abandon a
      stranded session, kill a leaked background process, tear down an
      orphaned worktree, nudge or re-dispatch a stuck agent. Each is
      confirm-first and each re-checks its precondition at confirm time.

   Out of scope: push notifications (IDEA_013), a hosted copy (IDEA_015), and
   any change to transport, pairing or the tailnet-only rule.

   **Acceptance:**

   - On a phone-width screen, the first view shows the summary strip and the
     needs-you cards without horizontal scrolling, and tapping a count scrolls
     to that group.
   - No card or confirm in the default view shows an absolute path, an argv, a
     pid, a host UUID or an engine state name. Each is reachable from the
     session's detail view, where long values wrap at path separators rather
     than mid-word.
   - Every action IDEA_017 and IDEA_025 list can be started from the panel. It
     shows what it will run and destroy, does nothing unless confirmed, and a
     destructive one refuses at confirm time if its precondition no longer
     holds.
   - A failed action shows one plain sentence of reason. The full output
     appears only after tapping "show full output".
   - Added to the home screen, the page opens standalone with its own icon and
     respects the safe areas. It still refuses an unpaired device and still
     loads nothing from another origin.
   - The page still refreshes itself, says "updated N s ago", and flags stale
     rows. No path lets it answer a permission prompt.

   **Architecture sketch:**

   - ``oracle/web`` (the view model): plain-language labels, attention order and
     the summary counts, built server-side so the page renders rather than
     interprets.
   - ``oracle/webpage``: new markup and CSS for cards, the detail view and the
     confirm sheet, the manifest and icon routes, and the copy action, all
     under the nonce CSP.
   - ``oracle/webactions`` and ``oracle/actions``: new action kinds or ``invariant``
     subcommands for close host and the IDEA_017 actions, plus a failure-reason
     summariser beside the job output.
   - ``oracle/scan`` and ``oracle/signals``: the orphan classes (IDEA_025).
   - A new ADR (ADR-009) for the panel and the oracle's destructive powers.
     oracle.md and the oracle-web guide are updated per increment.

   **Depends on:** IDEA_024 (every live host's pid, so "pid unknown" goes and
   close host has a target), BUG_078 (real last activity, so "waiting 12 min"
   and "idle" are true), BUG_040 (a misattributed cross-root host must never be
   offered a destructive action).

   **Related:** IDEA_023 and IDEA_026 (the baseline, done), IDEA_017 and
   IDEA_025 (folded in here), IDEA_013 (push, the follow-on), IDEA_015
   (hosted alternative, unaffected). Related note, not filed: on 2026-10-23 a
   "re-run the suite" from the page failed because the target iOS project's
   own destination discovery could not choose among several booted simulators
   with no destination id set. That is a target-project gap, not the oracle's.
   Here it is only the motivating case for plain failure reasons.

   **Risks / open questions:**

   - Destructive actions from a phone raise the cost of a misclassified row.
     The confirm-time checks from IDEA_025 and IDEA_017 must ship with the
     actions, never after them.
   - Plain-language labels must not hide a fact the user needs to decide on a
     confirm. The detail view stays one tap away from every confirm.
   - Summarising a failure in one line risks naming the wrong cause. The
     summariser should say "failed, exit N" plus the last meaningful line when
     it cannot do better, and never guess.
   - iOS standalone mode keeps its own cookie store, so a home-screen install
     may need its own pairing. The plan should check this and the guide should
     say so.

   **Why now / why this tier:**

   The user drives sessions from their phone daily and asked for this
   directly. It also folds in the two queued oracle action ideas. High value,
   XL effort (a redesign, a home-screen app, a new ADR and seven increments),
   so tier 3 at high priority.

.. idea:: The coverage floor can be advisory for declared subtrees during a phase
   :id: IDEA_028
   :status: done
   :priority: high
   :effort: S
   :area: core/rules, core/manifest, cli doctor

   **The want.** A project can declare, in a reviewable manifest diff, subtrees where the coverage floor is ADVISORY: methodology.gates.coverage_advisory_paths, a list of globs matched exactly as coverage_exclude and non_source are. A touched file under one is reported with its figure, or as not measured, and never fails coverage.meets_floor; every other file keeps the blocking floor unchanged.

   **Why.** A consuming project ruled that one development phase lands new, flag-off code under two subtrees on scoped test suites, with one full regression plus coverage pass owed at the phase gate. Its coverage.meets_floor is block and its only coverage lane is a full-suite run, so a milestone touching only the new code could not land without that run or a force. Dropping the gate from the methodology cannot tell shared code from new code.

   **Acceptance:**

   - A change touching only advisory paths passes with no coverage run, and the message names the count, the key, and that a coverage run is still owed before the list is removed.
   - A mixed change still blocks on the held files exactly as before: no-record, no-row, trust, floor and ratchet.
   - An advisory file below the floor is reported and flagged, never failed; no figure is invented.
   - invariant doctor names a configured list as an ACTIVE EXCEPTION.
   - The key is accepted by validation and listed by config show --provenance; a bare string for any of the three glob lists is refused at load.

   **Shipped with:** the session that adds the key (docs: architecture/overview.md coverage levers, architecture/manifest.md schema, guide/configuration.md).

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

.. idea:: Oracle panel shows a session's last message and hands it off
   :id: IDEA_029
   :status: proposed
   :priority: high
   :effort: M
   :tier: 2
   :area: oracle/panel, oracle/scan, oracle/actions, hosts/claude_code_telemetry

   **The want.** The oracle's control panel shows what each session last said,
   and lets the user act on it from the phone. On 2026-10-25 the user said the
   panel works but "I cannot close the orphan sessions, and I also like to see
   their last messages in the Oracle. For example, if they are asking me to do
   some things or they claim something, it is open. So I can decide to just
   close them or to ask you to take a follow-up action or create a bug or an
   idea in the backlog." Today a card and its detail view
   (:doc:`oracle-panel.md </architecture/oracle-panel>`, screens 1, 2 and 6)
   say what state a session is in, never what its Claude window last asked or
   claimed, so the user has to walk to the Mac to read it before deciding
   anything.

   The proposed shape has two parts.

   1. **Read.** For every session row and every orphan host row, the panel
      shows the last assistant text from the host's transcript. A card shows a
      short excerpt, a few lines at most. The detail view shows the full text,
      with a "Show all" toggle for a long message. The user's last prompt is
      shown above it as context when it comes from the same read at no extra
      cost.
   2. **Hand off.** The detail view offers three actions on that message: "Ask
      Claude to follow up", "File a bug" and "File an idea". On confirm, the
      panel opens a new Claude window on the Mac, rooted in that session's
      project. The window starts with a prepared prompt that quotes the
      message and names the session id, the project and the action (follow
      up; file a bug through backlog-curator; file an idea through
      backlog-curator). Nothing is ever typed into the existing session. The
      launch reuses the existing seam: ``oracle/actions``' launch line and the
      CLI's ``_handoff_launcher`` (:doc:`oracle.md </architecture/oracle>`, the
      ``terminal`` action kind).

   Close stays where it is, in IDEA_027 increment 6 (IDEA_025's scope v1).
   This entry adds only the reading and the hand-off, so that per row the user
   picks close or a hand-off. It is filed as its own entry, linked to IDEA_027
   as its umbrella, because it is new scope the IDEA_027 increment plan does
   not list (call it increment 6b in that plan when it is scheduled).

   **Constraints that stay:** the oracle never answers or approves a
   permission prompt. Every action is confirmed first, and the confirm sheet
   shows the exact command and the full prepared prompt before anything runs
   (ADR-009 D1, D6). Tailscale only, paired devices only (ADR-008). Scans stay
   read-only. The oracle imports nothing from ``hosts/``: the transcript read
   goes through the ``HostProbe`` seam (ADR-007 D11), not into ``oracle/``.

   **New exposure, so ADR-009 needs an amendment (a new D17).** Transcript
   text on a phone is content the oracle has never served. The decision must
   settle that:

   - the text is served only to a paired device, on the same token rules as
     the rest of the page;
   - nothing is persisted beyond the snapshot: no transcript text in any
     oracle file, log or record other than the in-memory or snapshot read;
   - there is a length cap on what is read and served;
   - the text is HTML-escaped and rendered as plain text, never as markup
     (no markdown rendering, no links made live). The CSP is unchanged.

   **Acceptance:**

   - A session row and an orphan host row whose transcript has an assistant
     entry show an excerpt of its last assistant text on the card, a few lines
     at most; a row with none shows no excerpt and no placeholder text.
   - The detail view shows the full last assistant text up to the cap; a long
     message is collapsed behind "Show all". Where available, the user's last
     prompt is shown above it, labelled as the prompt.
   - Text containing markup or script (for example ``<script>`` or a markdown
     link) displays literally as characters and executes nothing; the page
     still loads nothing from another origin.
   - Choosing "Ask Claude to follow up", "File a bug" or "File an idea" shows
     a confirm sheet with the exact launch command and the full prepared
     prompt; nothing happens unless confirmed. On confirm, a new Claude window
     opens on the Mac in that session's project with that prompt, and the
     existing session receives no input.
   - An unpaired device gets no transcript text from any route, and no
     transcript text is written to disk by the oracle.
   - A row whose project attribution is not known to be right (BUG_040, a
     host rooted in another repository) offers no hand-off.

   **Architecture sketch:**

   - ``hosts/claude_code_telemetry`` / ``hosts/claude_code_launch``: the probe
     gains a capped tail read returning the last assistant text and the last
     user prompt. This is the same reader BUG_078's fix adds for the last
     timestamped user/assistant entry.
   - ``oracle/scan``: carries the text into the snapshot through ``HostProbe``.
   - ``oracle/panel``: the excerpt and the full text as plain strings, plus the
     three hand-off rows in the detail's "More actions".
   - ``oracle/webpage``: escaped plain-text rendering and the "Show all" toggle,
     under the nonce CSP.
   - ``oracle/actions`` / ``oracle/webactions``: three new hand-off kinds on the
     ``terminal`` launch path, each building its prepared prompt.
   - ADR-009 D17; oracle.md, oracle-panel.md and the oracle-web guide updated.

   **Depends on:** IDEA_030 (the shared "open a new Claude window" launcher;
   the hand-off reuses it and fills in only the prompt, added 2026-10-26).
   BUG_078 lands first or together, since its fix is the same
   transcript tail read. IDEA_024 (every live host's pid) and BUG_040 (a
   misattributed cross-root host) gate the hand-off: a row whose project is
   wrong must never be offered a hand-off under that project.

   **Related:** IDEA_027 (umbrella; close host is its increment 6), IDEA_025
   (dropped, folded into IDEA_027; the orphan classes this reads for),
   IDEA_013 (push, which could later carry the same excerpt).

   **Risks / open questions:**

   - Transcript text may hold secrets or personal data the user typed. Paired
     devices and the cap limit exposure; whether to redact anything (for
     example through the privacy patterns) is for D17 to settle.
   - The transcript JSONL format is Claude Code internals. The read must
     tolerate an unknown or partial last line and fall back to no excerpt,
     never to a wrong one.
   - A last assistant entry may be tool use with no text. Whether to walk back
     to the newest entry that has text, and how far, is for the plan.
   - A prepared prompt that quotes the message passes transcript text into a
     new session; it must be passed as data, never through a shell string.

   **Why now / why this tier:**

   The user drives sessions from the phone daily and named this as the
   missing half of deciding what to do with an open or orphaned session. High
   value; M effort (one probe read, one ADR decision, view and three action
   kinds on an existing launch seam), so tier 2 at high priority.

   **Scope narrowed 2026-11-19:** on the user's ruling, the Read half (part 1,
   the last-message excerpt and the D17 transcript decision) moves into
   :need:`IDEA_060 <IDEA_060>` as its first increment. This entry keeps only
   the Hand-off half (part 2). IDEA_060 also reverses "nothing is ever typed
   into the existing session" for its own sends; the hand-offs here still
   open a new window.

.. idea:: Oracle starts a new Remote Control session in any registered project
   :id: IDEA_030
   :status: done
   :priority: high
   :effort: M
   :tier: 2
   :area: oracle/actions, oracle/panel, oracle/index, hosts/claude_code_launch, cli/main

   **The want.** From the phone, start a new Claude window on the Mac, with
   Remote Control on, in any project the oracle knows. On 2026-10-26 the user
   asked that the "Oracle can start a new session with a remote control enabled
   on any of the projects that I want". Today the panel
   (:doc:`oracle-panel.md </architecture/oracle-panel>`) can only act on a
   session that already runs; starting work in another project means walking
   to the Mac, opening Terminal and typing the ``claude`` line by hand.

   The proposed shape is one launcher, a CLI command at its core, that the
   page and the TUI both run:

   ::

      invariant oracle start-session <project> [--prompt TEXT] [--name LABEL]

   It opens a new Terminal window on the Mac that runs
   ``claude --name <name> --remote-control <name>`` in the project's main
   checkout, with the first prompt if one was given. Claude then starts the
   invariant session itself, as it does today; the oracle pre-creates no
   invariant session.

   **Settled with the user (2026-10-26):**

   - **Which projects.** Registered invariant projects only, the oracle's
     project index (``oracle/index``,
     :doc:`oracle.md </architecture/oracle>`, "Shipped: home and project
     index"). A name outside that list is refused; no free path is accepted.
   - **The name.** The Remote Control name is the project plus an editable
     label, by default the project and the time. Once the new window appears
     in a scan, the panel shows it under Working by that name, with a link to
     it.
   - **Entry points on the phone.** A "New session" button in the overview's
     top bar opens a sheet with a project picker and an optional first-prompt
     field; a per-project shortcut opens the same sheet with that project
     preselected.
   - **Permission mode.** Claude's default only. There is no mode picker and
     never a bypass flag. Every permission prompt reaches the user through
     Remote Control; the oracle never answers one.
   - **Surfaces.** The CLI command (the testable core), the phone page, and a
     key in the Textual TUI (:doc:`oracle.md </architecture/oracle>`, "Shipped:
     the dashboard") that opens the same confirm.
   - **Guards that inform, not block.** The confirm sheet shows how many Claude
     windows are already open in that project and whether its main checkout
     has uncommitted changes. Neither stops the start.
   - **The shared launcher.** This is built first as the one "open a new Claude
     window" path: project, optional prompt, Remote Control, confirm-first.
     IDEA_029's hand-off (follow up, file a bug, file an idea) then reuses it
     and only fills in the prompt.

   **Constraints that stay:** every action is confirmed first, and the confirm
   shows the exact command and the full first prompt before anything runs
   (ADR-009 D1, D6). Tailscale only, paired devices only (ADR-008). Tests never
   run osascript, launchctl, a real kill or tailscale, and never touch the real
   ``~/.claude``. The prompt is passed as data, never through a shell string.

   **New power, so ADR-009 needs a new decision, D16.** The oracle starting a
   new process on the Mac at a phone's request is new: until now its confirmed
   actions run steps in a session that exists, or close one. D16 must record
   that the start is confirm-first, limited to registered projects, always in
   the main checkout, always with Remote Control on and Claude's default
   permission mode, and reachable only over Tailscale from a paired device
   (ADR-008). IDEA_029 had pencilled its transcript decision as the next
   number; it moves to D17.

   **Acceptance:**

   - ``invariant oracle start-session <project>`` for a registered project opens
     one new Terminal window in that project's main checkout running
     ``claude --name <name> --remote-control <name>``, the name being the project
     plus the label (default: project and time); with ``--prompt``, Claude starts
     with that prompt. A project not in the index is refused with a plain
     reason and nothing is launched.
   - On the phone, "New session" in the top bar and the per-project shortcut
     both open a sheet with the project picker (preselected from the shortcut),
     the editable label and an optional prompt. Nothing launches until the user
     confirms the sheet, which shows the exact command, the full prompt, the
     number of Claude windows already open in that project and whether its
     main checkout has uncommitted changes.
   - After a confirmed start, the new window appears on the overview under
     Working by its Remote Control name, with a link to it, once a scan sees
     it.
   - No path offers a permission-mode choice or passes a bypass flag, and the
     oracle answers no permission prompt in the new window.
   - A key in the TUI opens the same confirm and runs the same command.
   - An unpaired device cannot start a session from any route.

   **Architecture sketch:**

   - ``hosts/claude_code_launch``: reuse ``require_remote_control``, the
     ``--name``/``--remote-control`` pairing, the Terminal window launch and the
     CLI's ``_handoff_launcher`` seam; the new command is a second caller, not a
     second launcher.
   - ``oracle/index``: resolve a project name to its main checkout; the only
     source of launchable projects.
   - ``cli/main``: ``invariant oracle start-session``.
   - ``oracle/webactions`` and ``oracle/panel``: a new confirm-first action kind
     carrying project, label and prompt; the confirm's open-window count and
     dirty-checkout facts.
   - ``oracle/webpage``: the "New session" button, the per-project shortcut and
     the sheet, under the nonce CSP.
   - The TUI dashboard: one key binding to the same confirm.
   - ADR-009 D16; oracle.md, oracle-panel.md and the oracle-web guide updated.

   **Related:** IDEA_029 depends on this item (its hand-off reuses this
   launcher and fills in only the prompt). IDEA_027 is the panel's umbrella
   (increment 7 still open); this entry is new scope alongside it. ADR-005 is
   where the handoff launcher it reuses was decided.

   **Risks / open questions:**

   - Remote Control name collisions: two starts in the same minute with the
     default label. The plan should decide whether the label gets a suffix or
     the confirm refuses a name already in use.
   - Matching the new window to its row relies on the scan seeing the host and
     its name; until it does, the page needs a plain "starting" state rather
     than nothing, and a start that never appears needs a reason.
   - A dirty main checkout is shown, not blocked; the new session isolates
     before editing, but the user should still see it on the confirm.
   - Starting a process on the Mac from the phone widens what a stolen paired
     token can do. D16 should state that this is bounded by the registered
     list, the confirm, and Claude's own permission prompts.

   **Why now / why this tier:**

   The user drives sessions from the phone daily and asked for this directly,
   and it is the shared launcher IDEA_029 waits on. High value; M effort (one
   CLI command and one action kind on an existing launch seam, a sheet, a TUI
   key and one ADR decision), so tier 2 at high priority.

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
