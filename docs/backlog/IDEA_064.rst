Ideas from IDEA_064
===================

.. idea:: Finished sessions end their own window and the chain starts the next
   :id: IDEA_064
   :status: accepted
   :priority: high
   :effort: M
   :tier: 1
   :area: oracle/chain

   **Problem:** a managed project rolls from one session to the next on its own: each finished session ends and closes its own Claude Code window, and the next one opens. Invariant's own chain stalls instead. After a session lands, the oracle starts the next queue entry only once the landed window is gone, and the window is closed only through ADR-027 ruling 21 (IDEA_062): a quiet period (oracle.chain.close_ask_after, 5 min), a typed consent ask, and a window the user typed into after the teardown is never asked or closed and holds the one-at-a-time limit. Observed 2026-11-22: a landed window shows "landed: users" in oracle chain status and the chain waits, so three queued entries cannot start. The other project moves on because each finished session runs session handoff with a note, which opens the next window and ends its own; that is the path ADR-027 ruling 7 retired for agents (briefs queue a successor and end; the oracle starts it). Sessions started by handoff also bypass the oracle chain's caps, queue order and start count: chain status shows 0 starts in that project although several sessions ran the same day. The user's ask: the invariant pipelines should execute sessions and Claude Code windows seamlessly, built in.

   **Want:** one built-in mechanism, for every managed project, in which a finished session ends its own window and the oracle starts the next queue entry. The mechanism is for an ADR amending ADR-027 rulings 7 and 21 (decisions D28, D29 and D30 as found relevant); this item carries none of it.

   **Settled with the user (2026-11-22):**

   * **Final landing ends the window.** After a final landing the session exits on its own: its consent to close is recorded at the landing and its Claude window ends, the way handoff ends a window. The oracle sees the window gone and starts the next queue entry within seconds. The oracle still decides what runs next; ruling 7 stays.
   * **A user-typed window stays open but stops holding the chain.** A landed window the user has typed into after the landing stays open for the user, but no longer counts against the one-at-a-time limit, so the chain goes on and the next session starts alongside it. This amends ruling 21 and the "an open window holds the chain" behaviour.
   * **One mechanism for every managed project.** Once this lands, a project still chaining through session handoff moves onto queue-and-end, and its instructions that tell sessions to hand off are retired. That migration happens in the project's own session, not in invariant's repo.

   **Acceptance:**

   * After a final landing, the session's window ends without anyone touching the Mac, and the next queue entry starts within seconds, under the chain's caps, queue order and start count.
   * A landed window the user typed into after the landing is left open, is not closed, and does not block the next queued session from starting.
   * The consent to close is an engine record made at the landing, never read from transcript text.
   * Chain status counts every started session in a project, so a project that moved off handoff shows its true starts.
   * After migration, no managed project's instructions tell a session to hand off, and each rolls on through queue-and-end.

   **Risks / open questions:**

   * A session ending its own window must not end a window the user is working in; the ADR must say how a typed-into window is told apart at the landing.
   * Starting the next session alongside an open user window relaxes the one-at-a-time limit; the ADR must state the bounds (per project, a cap on windows left open).
   * What happens to the ruling 21 quiet period, typed ask and phone notice: kept as a fallback for windows that did not end themselves, or retired.
   * Interaction with ADR-005 (handoff), which stays for user-driven handoffs.

   **Why now / why this tier:** Tier 1, high: the user wants it soon, and until it lands every finished chained session can stall the queue (three entries waiting now) while other projects bypass the chain's controls. Effort M: an ADR amending two rulings, one engine record at landing, a window-end step reusing the handoff and close-host paths, and a change to the one-at-a-time count.

   **Related:** IDEA_062 (done), IDEA_057 (done; the chain, ADR-027), ADR-027 rulings 7 and 21, ADR-005 (handoff).

   .. invariant-history:
      - from: proposed
        to: accepted
        reason: 'user ruling 2026-11-25 (Approve and queue): ADR-031 accepted, ruling 13; increments 1-5 queued'
        forced: false

.. idea:: Every managed project's default guidelines require 4-layer clean architecture, SOLID, a pattern catalogue and docs-first
   :id: IDEA_065
   :status: done
   :priority: high
   :effort: L
   :tier: 1
   :area: guidelines/defaults

   **Problem:** the default guidelines every managed project receives do not name the architecture the user wants all projects to follow. invariant's starter ruleset (src/invariant/data/scaffold/guidelines/ruleset.yaml) carries two docs judgement rules and nothing else. invariant's own ruleset carries five rules: two import bans, one conduct rule and two docs rules. Nothing in either names layers, SOLID or a catalogue of design patterns. The docs gates check only that the architecture docs were read (docs.read_architecture) and changed in the same change (docs.updated); they do not check that the design documents lead the code. The queue and plan are JSON, not Sphinx documentation. Only the Python adapter has an imports engine, so layer rules cannot be checked in other ecosystems. Heap and Darvag have no ruleset, only hand-written checklists, and Darvag's docs are Markdown rather than Sphinx. The user's ask (2026-11-22): every project invariant controls follows 4-layer clean architecture, SOLID and a 32-pattern design catalogue; keeps its architecture, design decisions, backlog and plan as Sphinx documentation inside the repo; and works docs-first (read the documentation, update the design documents, then implement, so the design documents stay level with or ahead of the source). At least the architect and the compliance reviewer must follow these rules. invariant adjusts itself first, then the other managed projects (Heap, Darvag and the rest).

   **Interview:** the user was interviewed in two rounds on 2026-11-22. The ADR will record the rulings as decision needs; this item carries none of them and no design.

   **Acceptance:**

   * A project created or initialised with the defaults carries guidelines that name the 4-layer clean architecture, SOLID, the pattern catalogue and docs-first.
   * The architect and the compliance reviewer are held to those guidelines in every managed project.
   * A change that implements before its design documents are updated is caught by a docs-first check, not only by a same-change check.
   * invariant's own ruleset conforms first; then Heap, Darvag and the other managed projects each carry the defaults and Sphinx documentation for architecture, decisions, backlog and plan inside their repo.

   **Risks / open questions:**

   * Layer rules are only machine-checkable where an adapter has an imports engine; other ecosystems depend on IDEA_038 and IDEA_047 or fall back to judgement rules.
   * Migrating Darvag's Markdown docs and moving the plan out of JSON are sizeable on their own.
   * Overlaps IDEA_061 (requirements traceability), ADR-012 (guidelines ruleset), ADR-018 (sphinx-needs mandate) and ADR-020 D10 (ruleset location).

   **Why now / why this tier:**

   The user named a real gap in the defaults every project inherits; it shapes all later work in all projects, so it is T1.

   .. invariant-history:
      - from: proposed
        to: accepted
        reason: ADR-032 accepted, user 2026-11-22
        forced: false
      - from: accepted
        to: in_progress
        reason: 'ADR-032 complete: increments 0-6 landed in invariant; increment 7 rollouts landed in Heap, Darvag and Dang 2026-11-23. Heap''s red strict docs build is unrelated to ADR-032 and has its own follow-up.'
        forced: false
        ruling: user, 2026-11-23
        intermediate: true
      - from: in_progress
        to: done
        reason: 'ADR-032 complete: increments 0-6 landed in invariant; increment 7 rollouts landed in Heap, Darvag and Dang 2026-11-23. Heap''s red strict docs build is unrelated to ADR-032 and has its own follow-up.'
        forced: false
        ruling: user, 2026-11-23

.. idea:: The oracle queue has a proposal flow: accept, defer or send to backlog bottom
   :id: IDEA_066
   :status: dropped
   :priority: high
   :effort: M
   :tier: 1
   :area: oracle/queue

   **Problem:** The user's rule for the oracle queue (stated 2026-11-23): when the user asks for an item to be added to the queue, it is added to the queue, with no further step. When an agent decides on its own that an item belongs in the queue, it adds it as a proposed item, and the user decides: accept it (it enters the queue at the position the proposal named), defer it (the agent proposes a new position), or send it to the bottom of the backlog. Today (ADR-027) a propose-mode queue entry offers only Start (run now) and Remove. There is no way to accept a proposal into the queue at its proposed position, no way to defer it and receive a new proposed position, and no way to send it to the backlog bottom. A proposal also carries no proposed position at all. A second defect in the same flow: when an abandoned chained session is retried, the oracle copies the old entry's propose mode onto the retry (seen: Q135 abandoned, its retry Q147 came back proposed), so work the user already ruled on returns as a proposal and waits for a decision again.

   **Want:** a proposal flow on the queue: a user request enters the queue directly; an agent-initiated entry is a proposal that carries a proposed position; the user can accept it, defer it, or send it to the backlog bottom; a retry of user-ruled work is not a proposal. The shape is for an ADR amending ADR-027; this item carries none of the design.

   **Acceptance:**

   * An entry the user asks to have queued appears in the queue at once, not as a proposal.
   * An entry an agent adds on its own is a proposal showing the position it would take, and it does not run until the user accepts it.
   * Accepting a proposal puts it in the queue at its proposed position.
   * Deferring a proposal returns it with a new proposed position and leaves it a proposal.
   * Sending a proposal to the backlog bottom removes it from the queue and files it at the bottom of the backlog.
   * The retry of an abandoned or failed chained session whose entry the user had ruled on is a queue entry, not a proposal.

   **Risks / open questions:**

   * Who proposes the new position on a defer (the agent, or the oracle by rule), and how the proposal is shown on the panel and the web page, phone included.
   * What "bottom of the backlog" means for a queue entry that is not a backlog item.
   * How a proposal made while the chain has no current start is shown (see BUG_160, action-less proposal cards).

   **Why now / why this tier:** Tier 1, high: the user stated the rule 2026-11-23, and today proposals cannot be resolved except by running or removing them. Effort M: an ADR amending ADR-027, a position field on a proposal, three actions on the panel, the web page and the queue command, and a fix to how a retry inherits its mode.

   **Related:** ADR-027 (queue and chain), ADR-031 and IDEA_064 (seamless chain, proposed), IDEA_027 (oracle control panel), BUG_160 (proposal cards with no action).

   .. invariant-history:
      - from: proposed
        to: dropped
        reason: 'Superseded by DEC_ADR_043_D9: the user chose Add to queue, Start now and Dismiss over accept, defer and send to backlog (ADR-043 ruling 6, 2026-12-09)'
        forced: false

.. idea:: Default guideline: features are plug-ins that can be added or removed as a unit
   :id: IDEA_067
   :status: accepted
   :priority: high
   :effort: L
   :tier: 2
   :area: guidelines/defaults

   **Problem:** the default guidelines every managed project receives say nothing about modularity. A feature (a screen, a tool, a command, an in-screen feature) or a cross-cutting domain style can be woven through a project so that it cannot be added or removed as a unit, and nothing in invariant's shipped ruleset (src/invariant/data/scaffold/guidelines/ruleset.yaml) asks for otherwise. The user's ruling (2026-11-23): features are plug-ins. A plug-in brings its screens, settings, words, tier entry and tests. Added, it appears everywhere it belongs; removed, it disappears and the project still builds and its tests pass. Whether a plug-in is in the app (presence) and who may use it (tier) are two separate switches; tier is build-time configuration, and licences or purchases may switch plug-ins on after the build. This applies to every project, and for command-line tools every command counts as a feature plug-in.

   **Want:** a default guideline rule in the shipped ruleset, carrying a judgement rule plus a configurable plug-in map that, once a project fills it in, yields mechanical checks. The user was interviewed on 2026-11-24 and the interview is complete. The ADR that opens delivery records the rulings as decision needs; this item carries none of them and no design. The rulings cover the map's shape, the removal proof, severity, scope, the presence and tier registries, the kit, plug-in dependencies, invariant's own adoption with a baseline of today's violations, and the rollout to managed projects. The user's source request is held in the queue entry for this item.

   **Acceptance:**

   * A project created or initialised with the defaults carries the plug-in rule in its guidelines, with an empty plug-in map.
   * A project that fills in the map is checked mechanically: the host importing a plug-in's internals, an undeclared import between plug-ins, a plug-in missing a part of its kit, a plug-in absent from a presence or tier registry, and a registry entry naming no plug-in are each reported as findings.
   * A mapped plug-in with no removal test is reported as a finding; a plug-in whose removal leaves the project unable to build or pass its tests is caught by that test.
   * invariant's own ruleset carries the rule with a baseline of today's violations, and new code complies at once.
   * Each managed project carries the rule and an empty map after its rollout; filling in each project's map is filed as that project's own work.
   * No project-specific content appears in invariant's rule, map or defaults.

   **Risks / open questions:**

   * Mechanical checks need an imports engine, which only some adapters have; elsewhere the rule falls back to judgement (see IDEA_038, IDEA_047).
   * invariant's own commands are numerous, so the baseline of violations may be large and its migration spans many later increments.
   * Overlaps ADR-032 / IDEA_065 (layer map and baseline), ADR-012 (guidelines ruleset) and ADR-021 (rulings and exceptions).

   **Why now / why this tier:**

   The user ruled it a default for every project, and it shapes how all later features are built; value high, effort L, so tier 2.

   **Related:** IDEA_065 (default guidelines), ADR-012, ADR-021, ADR-032.

   .. invariant-history:
      - from: proposed
        to: accepted
        reason: null
        forced: false

.. idea:: A final landing ends its window the way session handoff does, with only the person's-prompt guard
   :id: IDEA_068
   :status: done
   :priority: high
   :effort: M
   :tier: 1
   :area: cli/host_close
   :affects: COMP_CLI_HOST_CLOSE,COMP_ORACLE_ATTENTION

   **Problem:** chained sessions keep failing to end their own window after a final landing, which stalls the oracle queue. The landing closer (ClaudeCodeLandingCloser and watch_landing in src/invariant/cli/host_close.py, ADR-031 D5) waits on the window's attention record: the landing's own carrier (the reviewer) must have left the background ledger through its hand-back, no other ledger entry may be open, the turn must be idle, and the prompt count must not have moved. BUG_167 (a hand-back in the hook's form is not recognised) and BUG_168 (stale ledger entries never lapse) keep that wait from passing, so the outcome stays ongoing and the window stays open. By contrast, invariant session handoff's close ends its window reliably: once its launch succeeds it sends SIGTERM to the Claude process CLAUDE_PID names after CLOSE_DELAY_SECONDS, with no ledger check (src/invariant/cli/main.py around lines 5058-5170, and end_handed_off_host in host_close.py).

   **Want:** after the final teardown, the window is ended after a short delay the way invariant session handoff's close does it, unless the person typed in the window since the landing. The prompt-count guard stays; it is the only guard. The background ledger is no longer consulted for this decision, so BUG_167 and BUG_168 can no longer hold the window open. The oracle still starts the next session; the closing step launches no successor. The existing same-process checks (same claude pid, start and tty) still run before the signal. This amends ADR-031 D5, so the ADR and architecture docs change first (docs-first). With this in place BUG_168's landing symptom may become moot; whoever builds it judges that.

   **User ruling (2026-11-26, interview answer):** "Handoff-style, keep one guard."

   **Part 2 (user ask, 2026-11-26):** "After Claude window is closed, Oracle should close the terminal window, which is useless, or kill it." Later the same day: "Or if you have a better way to kill it, do it that way. It should not be Exactly, on Oracle."

   **Part 2 problem:** the launch (src/invariant/hosts/claude_code_launch.py) already types `exec env ... /bin/sh <launch file>`, and that file runs claude, so the tab's process chain ends when Claude ends. The tab survives only because Terminal's Basic profile keeps a window whose process exited (the "[Process completed]" kind). end_then_close_tab in src/invariant/oracle/closehost.py (used by oracle close-host, the handoff closer and the landing closer) closes a tab only at the moment it ends Claude, only with a tty, under Terminal.app, and where nothing but the login shell is left; otherwise it leaves the window open (reasons in _WHY_LEFT: busy, tab_not_closable, and others). Live state on 2026-11-26 shows leftovers: a tab with only the login process and an idle shell after its Claude ended, and a dead tab with its tty reused.

   **Part 2 want:** a window invariant launched closes itself when its Claude exits by any route (the landing closer's SIGTERM, a handoff, the person quitting Claude, a crash). It leaves no "[Process completed]" tab and no idle shell, and the oracle does not do it. Candidate mechanisms, for the builder to choose: launch the tab with a settings set whose shell-exit action is close, or have the launch file close its own tab by tty after claude returns.

   **Part 2 scope:** end_then_close_tab's tab close stays only as the fallback for windows invariant did not launch. An oracle tick sweep is dropped; the builder may keep it as an optional fallback only if the self-close proves insufficient, and may reject it.

   **Part 2 design shape:** host-neutral. The terminal app sits behind a port (open a tab with the self-closing behaviour, close a tab by tty), and Terminal.app is the first adapter.

   **Acceptance:**

   * After a final landing with no typing since, the session's window ends after the short delay, even when a background ledger entry is stale, open or in a form the host does not report.
   * A window the person typed into after the landing is left open and not signalled.
   * The closing step launches no successor session; the oracle starts the next queue entry as before.
   * The signal is sent only when claude pid, start time and tty match the window being closed.
   * Part 2: a tab invariant launched is gone after its Claude exits by any route (landing closer, handoff, the person quitting, a crash), with no "[Process completed]" tab and no idle shell left, and without the oracle acting.
   * Part 2: a tab invariant did not launch is never touched by the self-close; the fallback close still applies only under its existing conditions.

   **Risks / open questions:**

   * A background task still running at the landing would be cut off with its window; ADR-031 D5's amendment must say why that is acceptable after a final teardown.
   * What to do with the now-unread ledger wait code (retire or keep for the oracle's own attention reading) is a design call for the ADR.
   * Part 2: changing the person's own Terminal profile is out of bounds, so use a separate settings set or the launch-file route.
   * Part 2: the launch-file route closes a tab by tty, so a reused tty must not close a tab that belongs to something else; the close must be tied to the tab the launch opened.

   **Why now / why this tier:** every chained landing currently stalls the queue; the change is small to medium and removes a class of failures. Related: IDEA_064, BUG_164, BUG_166, BUG_167, BUG_168.

   .. invariant-history:
      - from: proposed
        to: accepted
        reason: built as ADR-031 increment 6
        forced: false
      - from: accepted
        to: in_progress
        reason: null
        forced: false
        ruling: 'user, 2026-11-26: Handoff-style, keep one guard'
        intermediate: true
      - from: in_progress
        to: done
        reason: null
        forced: false
        ruling: 'user, 2026-11-26: Handoff-style, keep one guard'

.. idea:: Plug-in seam: the SDK surface and the registration contract, piloted on six groups
   :id: IDEA_069
   :status: accepted
   :priority: high
   :effort: L
   :tier: 2
   :area: guidelines/plugins

   **Problem:** invariant's command groups all sit in cli/main.py. There is no named plug-in SDK surface (host.sdk.surface) and no registration contract between a command group and cli/main.py, so no group can move into its own plug-in.

   **Want:** name the SDK surface and the registration contract, and pilot them by moving the groups context, check, config, state, memory and privacy (about 90 lines out of main.py) into plug-ins. The SDK surface is the user's ruling to give (ADR-033 D8, D10): the item's session proposes it and asks.

   **Order:** this item must land before items 2 to 9 of this migration.

   **Acceptance:**

   * Each group's handlers, its own helpers and its parser registration live in src/invariant/cli/commands/<id>/, with __init__.py as the entry.
   * cli/main.py imports only those entry modules for the group.
   * The group's tests sit where the kit's tests part finds them, or the user has ruled a different kit part.
   * Its baseline entries (plugins.<id>.entry, plugins.<id>.kit-tests, the composition-root imports) are pruned with `invariant guidelines baseline --prune`, and no new plugins.<id>.imports-declared finding is added.
   * The removal proof runs absent:<id>, locked:<id> and empty, and all pass.
   * guidelines.mechanical_clean passes and the baseline only shrinks.

   **Design:** ADR-033 D8 (DEC_ADR_033_D8) and DEC_ADR_033_I7, with rulings 7 and 25. This item carries no design. ADR-033 D8 says its record does not schedule these items, so none is queued.

   **Related:** IDEA_067, ADR-033.

   .. invariant-history:
      - from: proposed
        to: accepted
        reason: null
        forced: false

.. idea:: Move override, standdown, rules, step, stats, sweep and hooks into their plug-ins
   :id: IDEA_070
   :status: accepted
   :priority: medium
   :effort: M
   :tier: 3
   :area: guidelines/plugins

   **Problem:** the command groups override, standdown, rules, step, stats, sweep and hooks (about 510 lines) still live in cli/main.py instead of their own plug-ins.

   **Want:** each group becomes its own plug-in.

   **Order:** item 1 (the plug-in seam) must land before this one.

   **Acceptance:**

   * Each group's handlers, its own helpers and its parser registration live in src/invariant/cli/commands/<id>/, with __init__.py as the entry.
   * cli/main.py imports only those entry modules for the group.
   * The group's tests sit where the kit's tests part finds them, or the user has ruled a different kit part.
   * Its baseline entries (plugins.<id>.entry, plugins.<id>.kit-tests, the composition-root imports) are pruned with `invariant guidelines baseline --prune`, and no new plugins.<id>.imports-declared finding is added.
   * The removal proof runs absent:<id>, locked:<id> and empty, and all pass.
   * guidelines.mechanical_clean passes and the baseline only shrinks.

   **Design:** ADR-033 D8 (DEC_ADR_033_D8) and DEC_ADR_033_I7, with rulings 7 and 25. This item carries no design. ADR-033 D8 says its record does not schedule these items, so none is queued.

   **Related:** IDEA_067, ADR-033.

   .. invariant-history:
      - from: proposed
        to: accepted
        reason: null
        forced: false

.. idea:: Move assets, agents, uninstall and hook into their plug-ins
   :id: IDEA_071
   :status: accepted
   :priority: medium
   :effort: M
   :tier: 3
   :area: guidelines/plugins

   **Problem:** the command groups assets, agents, uninstall and hook (about 580 lines) still live in cli/main.py instead of their own plug-ins.

   **Want:** each group becomes its own plug-in.

   **Order:** item 1 (the plug-in seam) must land before this one.

   **Acceptance:**

   * Each group's handlers, its own helpers and its parser registration live in src/invariant/cli/commands/<id>/, with __init__.py as the entry.
   * cli/main.py imports only those entry modules for the group.
   * The group's tests sit where the kit's tests part finds them, or the user has ruled a different kit part.
   * Its baseline entries (plugins.<id>.entry, plugins.<id>.kit-tests, the composition-root imports) are pruned with `invariant guidelines baseline --prune`, and no new plugins.<id>.imports-declared finding is added.
   * The removal proof runs absent:<id>, locked:<id> and empty, and all pass.
   * guidelines.mechanical_clean passes and the baseline only shrinks.

   **Design:** ADR-033 D8 (DEC_ADR_033_D8) and DEC_ADR_033_I7, with rulings 7 and 25. This item carries no design. ADR-033 D8 says its record does not schedule these items, so none is queued.

   **Related:** IDEA_067, ADR-033.

   .. invariant-history:
      - from: proposed
        to: accepted
        reason: null
        forced: false

.. idea:: Move queue, item and pipeline into their plug-ins
   :id: IDEA_072
   :status: accepted
   :priority: medium
   :effort: M
   :tier: 3
   :area: guidelines/plugins

   **Problem:** the command groups queue, item and pipeline (about 690 lines) still live in cli/main.py instead of their own plug-ins.

   **Want:** each group becomes its own plug-in.

   **Order:** item 1 (the plug-in seam) must land before this one.

   **Acceptance:**

   * Each group's handlers, its own helpers and its parser registration live in src/invariant/cli/commands/<id>/, with __init__.py as the entry.
   * cli/main.py imports only those entry modules for the group.
   * The group's tests sit where the kit's tests part finds them, or the user has ruled a different kit part.
   * Its baseline entries (plugins.<id>.entry, plugins.<id>.kit-tests, the composition-root imports) are pruned with `invariant guidelines baseline --prune`, and no new plugins.<id>.imports-declared finding is added.
   * The removal proof runs absent:<id>, locked:<id> and empty, and all pass.
   * guidelines.mechanical_clean passes and the baseline only shrinks.

   **Design:** ADR-033 D8 (DEC_ADR_033_D8) and DEC_ADR_033_I7, with rulings 7 and 25. This item carries no design. ADR-033 D8 says its record does not schedule these items, so none is queued.

   **Related:** IDEA_067, ADR-033.

   .. invariant-history:
      - from: proposed
        to: accepted
        reason: null
        forced: false

.. idea:: Move docs, store and guidelines into their plug-ins
   :id: IDEA_073
   :status: accepted
   :priority: medium
   :effort: L
   :tier: 3
   :area: guidelines/plugins

   **Problem:** the command groups docs, store and guidelines (about 1070 lines) still live in cli/main.py instead of their own plug-ins.

   **Want:** each group becomes its own plug-in.

   **Order:** item 1 (the plug-in seam) must land before this one.

   **Acceptance:**

   * Each group's handlers, its own helpers and its parser registration live in src/invariant/cli/commands/<id>/, with __init__.py as the entry.
   * cli/main.py imports only those entry modules for the group.
   * The group's tests sit where the kit's tests part finds them, or the user has ruled a different kit part.
   * Its baseline entries (plugins.<id>.entry, plugins.<id>.kit-tests, the composition-root imports) are pruned with `invariant guidelines baseline --prune`, and no new plugins.<id>.imports-declared finding is added.
   * The removal proof runs absent:<id>, locked:<id> and empty, and all pass.
   * guidelines.mechanical_clean passes and the baseline only shrinks.

   **Design:** ADR-033 D8 (DEC_ADR_033_D8) and DEC_ADR_033_I7, with rulings 7 and 25. This item carries no design. ADR-033 D8 says its record does not schedule these items, so none is queued.

   **Related:** IDEA_067, ADR-033.

   .. invariant-history:
      - from: proposed
        to: accepted
        reason: null
        forced: false

.. idea:: Move doctor into its plug-in
   :id: IDEA_074
   :status: accepted
   :priority: medium
   :effort: M
   :tier: 3
   :area: guidelines/plugins

   **Problem:** the doctor command group (about 810 lines) still lives in cli/main.py instead of its own plug-in.

   **Want:** doctor becomes its own plug-in.

   **Order:** item 1 (the plug-in seam) must land before this one.

   **Acceptance:**

   * Each group's handlers, its own helpers and its parser registration live in src/invariant/cli/commands/<id>/, with __init__.py as the entry.
   * cli/main.py imports only those entry modules for the group.
   * The group's tests sit where the kit's tests part finds them, or the user has ruled a different kit part.
   * Its baseline entries (plugins.<id>.entry, plugins.<id>.kit-tests, the composition-root imports) are pruned with `invariant guidelines baseline --prune`, and no new plugins.<id>.imports-declared finding is added.
   * The removal proof runs absent:<id>, locked:<id> and empty, and all pass.
   * guidelines.mechanical_clean passes and the baseline only shrinks.

   **Design:** ADR-033 D8 (DEC_ADR_033_D8) and DEC_ADR_033_I7, with rulings 7 and 25. This item carries no design. ADR-033 D8 says its record does not schedule these items, so none is queued.

   **Related:** IDEA_067, ADR-033.

   .. invariant-history:
      - from: proposed
        to: accepted
        reason: null
        forced: false

.. idea:: Move init into its plug-in, together with cli/configure.py
   :id: IDEA_075
   :status: accepted
   :priority: medium
   :effort: L
   :tier: 3
   :area: guidelines/plugins

   **Problem:** the init command group (about 1160 lines) and the module cli/configure.py still live outside a plug-in.

   **Want:** init becomes its own plug-in and takes cli/configure.py with it.

   **Order:** item 1 (the plug-in seam) must land before this one.

   **Acceptance:**

   * Each group's handlers, its own helpers and its parser registration live in src/invariant/cli/commands/<id>/, with __init__.py as the entry.
   * cli/main.py imports only those entry modules for the group.
   * The group's tests sit where the kit's tests part finds them, or the user has ruled a different kit part.
   * Its baseline entries (plugins.<id>.entry, plugins.<id>.kit-tests, the composition-root imports) are pruned with `invariant guidelines baseline --prune`, and no new plugins.<id>.imports-declared finding is added.
   * The removal proof runs absent:<id>, locked:<id> and empty, and all pass.
   * guidelines.mechanical_clean passes and the baseline only shrinks.

   **Design:** ADR-033 D8 (DEC_ADR_033_D8) and DEC_ADR_033_I7, with rulings 7 and 25. This item carries no design. ADR-033 D8 says its record does not schedule these items, so none is queued.

   **Related:** IDEA_067, ADR-033.

   .. invariant-history:
      - from: proposed
        to: accepted
        reason: null
        forced: false

.. idea:: Move session into its plug-in
   :id: IDEA_076
   :status: accepted
   :priority: medium
   :effort: L
   :tier: 3
   :area: guidelines/plugins

   **Problem:** the session command group (about 1690 lines) still lives in cli/main.py instead of its own plug-in.

   **Want:** session becomes its own plug-in.

   **Order:** item 1 (the plug-in seam) must land before this one.

   **Acceptance:**

   * Each group's handlers, its own helpers and its parser registration live in src/invariant/cli/commands/<id>/, with __init__.py as the entry.
   * cli/main.py imports only those entry modules for the group.
   * The group's tests sit where the kit's tests part finds them, or the user has ruled a different kit part.
   * Its baseline entries (plugins.<id>.entry, plugins.<id>.kit-tests, the composition-root imports) are pruned with `invariant guidelines baseline --prune`, and no new plugins.<id>.imports-declared finding is added.
   * The removal proof runs absent:<id>, locked:<id> and empty, and all pass.
   * guidelines.mechanical_clean passes and the baseline only shrinks.

   **Design:** ADR-033 D8 (DEC_ADR_033_D8) and DEC_ADR_033_I7, with rulings 7 and 25. This item carries no design. ADR-033 D8 says its record does not schedule these items, so none is queued.

   **Related:** IDEA_067, ADR-033.

   .. invariant-history:
      - from: proposed
        to: accepted
        reason: null
        forced: false
