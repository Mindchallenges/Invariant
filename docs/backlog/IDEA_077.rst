Ideas from IDEA_077
===================

.. idea:: Move oracle into its plug-in, together with oracle/tui.py
   :id: IDEA_077
   :status: accepted
   :priority: medium
   :effort: L
   :tier: 3
   :area: guidelines/plugins

   **Problem:** the oracle command group (about 1640 lines) and the module oracle/tui.py still live outside a plug-in.

   **Want:** oracle becomes its own plug-in and takes oracle/tui.py with it.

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

.. idea:: The oracle queue never pauses on its own: only the user pauses it
   :id: IDEA_078
   :status: proposed
   :priority: high
   :effort: M
   :tier: 1
   :area: oracle/chain

   **Problem:** the oracle chain pauses itself on a single bad event, and a paused queue stays stopped until the user types a resume. Today (read from oracle/chainstep.py and oracle/chain.py) the chain pauses automatically in three cases: a session reports blocked or needs-user (the pause outlives the session until oracle chain resume), a triage session fails (ADR-027 ruling 9: nobody is left to judge), and an unreadable chain ledger reads as a pause. A manual pause already exists (chainstep.pause, by the user). The user's ruling (2026-11-26): the queue goes on pause with any single issue; that must stop. The queue is paused only by an explicit order from the user. A blocked or open Claude window may hold the queue, but that is a wait, not a pause: the moment the window is unblocked or closed, the queue proceeds without a resume.

   **Want:** the chain never pauses on its own. Its only pause is the user's command. Anything that stops the next start today by pausing becomes a wait that clears by itself when its cause clears: a live window that reported blocked or needs-user holds the one-at-a-time limit (as an open window holds the chain today) and the next start follows the moment that window is unblocked or ends. The shape is for an ADR amending ADR-027 (ruling 9 and the needs-user and blocked pause) and ADR-031; this item carries none of the design.

   **Acceptance:**

   * A blocked or needs-user report, a failed session, a failed triage and an unreadable ledger leave the chain unpaused: no automatic pause is recorded and chain status never shows paused unless the user ordered it.
   * While a window that reported blocked or needs-user is live, no further session of that project starts and chain status says the chain is waiting on that window, not paused.
   * The moment that window is unblocked or closes, the next queue entry starts with no resume command.
   * A pause ordered by the user holds the chain until the user lifts it, and survives the session that was running.
   * No path in the oracle or the queue code sets a pause other than the user's command.

   **Open questions (for the ADR interview):**

   * What replaces the pause for a failed triage, and for a failed session in general: does the chain go on to the next entry, or wait, and how is the failure shown to the user?
   * What happens to triage and retry entries (ruling 9): are they still queued at the head, and does a failed retry still stop at one retry?
   * How is a needs-user or blocked window surfaced so the user notices it holds the queue (panel, phone notice, chain status)?
   * An unreadable ledger cannot be trusted to hold caps or counts: is a wait with a stated reason the right replacement for the safety stop?
   * How a blocked window is told apart from an idle one, so a wait ends the moment it is unblocked.
   * Whether oracle chain resume stays (to lift a user pause) and what happens to resume markers recorded for old reports.

   **Related:** ADR-027 (rulings 9 and 21, the needs-user and blocked pause), ADR-031, IDEA_057 (the oracle chains sessions), IDEA_064 (seamless chain, which already makes a typed-into window stop holding the chain), BUG_162 (an abandon counts as a failure and queues triage and retry; shares the failure handling this item changes), BUG_160 (the chain follows a start whose host ended), IDEA_066 (queue proposal flow).

   **Why now / why this tier:** the user asked for it, and a queue that stops on any single issue defeats the continuous chain; T1, high priority.

.. idea:: invariant keeps its own files in a project-level .invariant folder
   :id: IDEA_079
   :status: accepted
   :priority: high
   :effort: L
   :tier: 2
   :area: core/manifest, session worktrees, init

   **Problem:** invariant keeps its own files in the project's host folder, .claude, which belongs to the host. Session git worktrees are created under it (session.worktree_dir, today .claude/worktrees), and agents running there hit location-access problems because the host guards its own folder. Invariant's records and state are also mixed with the host's own configuration, which makes the folder neither invariant's nor the host's to reason about, and ties a host-neutral engine to one host's directory name.

   **Want:** invariant keeps what is its own in a project-level .invariant folder instead of .claude. Above all, session worktrees are created under .invariant, so agents never hit location-access problems there. The folder is git-ignored by default, or the ignore is an onboarding choice the user makes in the init questionnaire. The behaviour is generic and host-neutral. Which files move, and which stay where a host must read them, is for the ADR.

   **Currently under .claude:** the manifest (invariant.yaml), agents, hooks, settings.json, worktrees, runtime state (invariant/state), and memory (paths.memory).

   **Acceptance:**

   * A new session's worktree is created under .invariant, and an agent working in it needs no access grant for its location.
   * After init, .invariant is git-ignored, or the user was asked and the answer is honoured.
   * Nothing invariant owns is created in .claude except what a host must read from there.
   * An existing project, with live worktrees and existing files, moves onto the new layout without losing a session or a record.
   * The layout works the same for any host, with no host name in the engine's choice of folder.

   **Risks / open questions (the ADR settles these, after an interview with the user):**

   * Which files move and which stay where a host loads them (agent definitions, hooks, settings.json).
   * Ignored by default versus asked at init.
   * Migrating existing worktrees and managed projects.
   * How the other managed projects receive the change.
   * Overlap with the store's per-type locations (ADR-020, IDEA_040) and with the plug-in layout (ADR-033).

   **Why now / why this tier:** every session runs in a worktree, so the location problem recurs on every task; the user queued it as Q179 on 2026-11-24, ahead of further plug-in moves. Strategic (T2): cross-layer, with a migration across managed projects.

   .. invariant-history:
      - from: proposed
        to: accepted
        reason: null
        forced: false
        ruling: user, 2026-11-27
        evidence: 1214633988ea3d761b194b330ddc97a22950ba40

.. idea:: Move the oracle queue from a data store back into the repository
   :id: IDEA_080
   :status: proposed
   :priority: low
   :effort: M
   :tier: 6
   :area: core/storemigrate

   **Problem:** The oracle queue can be moved from the repository into a data store (ADR-035), but not back: the reverse move, ``store migrate --to repo --records queue``, is refused. A project that moved its queue into a store has no route to return it to the repository.

   **Want:** ``store migrate --to repo --records queue`` moves the queue from the data store back into the repository, keeping its history. How the move runs is a design decision for ``feature-architect``; this item carries none.

   **Acceptance:**

   - In a project whose queue lives in a data store, ``store migrate --to repo --records queue`` leaves the queue in the repository and nothing of it in the store.
   - The queue's entries and their order are the same before and after the move.
   - The queue's history is kept across the move.

   **Risks / open questions:**

   - ADR-035 builds only the move into the store; whether the reverse needs a ruling of its own is for the design.

   **Why now / why this tier:** User ruling 2026-11-27: "Not now, but keep it in the backlog". Low priority, tier 6: nobody needs the way back yet.

   **Related:** :need:`IDEA_053 <IDEA_053>` (single-record moves within a store project), :need:`IDEA_040 <IDEA_040>` (the store umbrella).

.. idea:: Backlog writes no longer leave the main checkout dirty
   :id: IDEA_081
   :status: accepted
   :priority: medium
   :effort: M
   :tier: 3
   :area: domains/workitem
   :decided_by: DEC_ADR_036_D1
   :affects: COMP_DOMAINS_WORKITEM
   :increment: DEC_ADR_036#2

   **Problem:** ADR-035 lets a project keep its oracle queue in a data store, and stays queue-only as ruled. Between landings the main checkout also holds working changes to the backlog file, and the whole-suite sweep refuses any tracked change, so main is still not clean for the sweep even once the queue has moved.

   **Want:** Working changes to backlog entries no longer dirty the repository's main checkout, so the whole-suite sweep can run there. User ruling 2026-11-29: the backlog stays in the repository and each backlog write made in the main checkout is committed on the base branch as it is made. How that works is a design decision for ``feature-architect``; this item carries none.

   **Acceptance:**

   - In a project that turns this on, editing a backlog entry in the main checkout leaves the repository's main checkout clean.
   - With the queue in the data store and backlog writes committed as they are made, the whole-suite sweep runs on main with no tracked change refused.
   - Every backlog entry, its status and its history read the same before and after the change.
   - A project that does not turn it on behaves as before.

   **Risks / open questions:**

   - ADR-035 is queue-only by ruling; the backlog's own route needed its own decision (ruled 2026-11-29).
   - Other tracked files the sweep refuses may remain; the design should name them.

   **Why now / why this tier:** User ruling 2026-11-27 on ADR-035: file a follow-up idea. Medium priority, effort M: the sweep stays blocked on main until backlog writes stop dirtying it too.

   **Related:** :need:`IDEA_053 <IDEA_053>` (single-record moves within a store project), :need:`IDEA_040 <IDEA_040>` (the store umbrella).

   .. invariant-history:
      - field: area
        was: core/storemigrate
        now: domains/workitem
        reason: 'user ruling 2026-11-29: route C, ADR-036'
        date: '2026-11-29'
      - field: decided_by
        was: null
        now: DEC_ADR_036_D1
        reason: 'user ruling 2026-11-29: route C, ADR-036'
        date: '2026-11-29'
      - field: affects
        was: null
        now: COMP_DOMAINS_WORKITEM
        reason: 'user ruling 2026-11-29: route C, ADR-036'
        date: '2026-11-29'
      - from: proposed
        to: accepted
        reason: 'user ruling 2026-11-29: route C (ADR-036 ruling 1)'
        forced: false
      - field: increment
        was: null
        now: DEC_ADR_036#2
        reason: ADR-036 increment 2 (invariant's switch and proof) is carried by this item
        date: '2026-11-29'

.. idea:: A queue entry can name the entries it waits on, and the chain honours it
   :id: IDEA_082
   :status: done
   :priority: high
   :effort: M
   :tier: 1
   :area: oracle/chain

   **Problem:** a queue entry cannot say what it waits on. The order of the queue is the only dependency the oracle honours, and a brief's prose precondition is invisible to the chain. Q150 (the nightly sweep LaunchAgent) said to start only after the queue had moved into the store; the oracle started it once the entry before it was marked done, although the move had not happened (that session landed only the design). Anyone who later moves, re-adds or reorders an entry (queue move, queue add --at, the backlog mirror, a triage's retry) also silently breaks a dependency that exists only as order.

   **Want:** a queue entry can name the queue entries or work items it waits on, and the oracle does not start it while any of them is unfinished. How the dependency is declared and checked is a design decision for ``feature-architect``; this item carries none.

   **Acceptance:**

   * A queue entry can name one or more queue entries or work items it waits on, and the declaration survives moving, re-adding or reordering entries.
   * While any named entry or item is unfinished, the chain does not start the waiting entry, even if it is first in queue order and everything before it is done.
   * ``oracle chain status`` and the oracle panel show the entry as waiting and name what it waits on.
   * When the last named dependency finishes, the entry starts with no manual step.
   * The real case is covered: the re-added sweep entry (Q220) waits on Q215-Q219 (ADR-035 increments 1-5) and Q211 (IDEA_081) and does not start before they are done.

   **Open questions (for the interview):**

   * What counts as finished for a dependency: done only, or also dropped or failed, and what happens to a waiting entry whose dependency is dropped or can never finish?
   * Does a dependency on a work item mean its status (done, fixed) or the queue entry that builds it?
   * Does the oracle refuse a dependency cycle or a dependency on an unknown entry when the entry is added?

   **Related:** ADR-027 (chain, queue), ADR-031 (follow-ups placed by rank), IDEA_078 (the queue never pauses on its own; a dependency wait is a wait, not a pause), IDEA_066 (queue proposal flow), IDEA_081.

   **Why now / why this tier:** the user asked for it after the sweep started before its precondition held; T1, high priority, accepted for building.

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

.. idea:: Yield and Done for a chained entry from the phone
   :id: IDEA_083
   :status: proposed
   :priority: medium
   :area: oracle/panel
   :affects: COMP_ORACLE_CHAINVIEW

   **Need:** the phone's Chain screen offers no way to yield a work-free chained start back to the queue, or to close a queued or started entry as done by the user's ruling. Both exist only as CLI verbs since BUG_162 (invariant oracle chain yield, invariant queue done; ADR-027 ruling 23, DEC_ADR_027_D74, DEC_ADR_027_D76), so the user needs the Mac for them.

   **Related:** BUG_162, BUG_171, ADR-027 ruling 14 (every chain action from the phone is confirmed).

.. idea:: A Decline on the oracle page ends a waiting signing request
   :id: IDEA_084
   :status: done
   :priority: medium
   :effort: M
   :area: oracle/signed-rulings

   **Need:** a chained session's agent that needs the user's ruling runs the ruling command and waits, rerunning until the user signs (ADR-037 inc 4, DEC_ADR_037_I4, ruling 10). The page's Signatures section offers only Sign, so the user can decline only by interrupting the session in its window.

   **User rulings (2026-12-06):** the seven interview answers, each the recommended option, are recorded as ADR-037 rulings 25 to 31: every ruling-kind request gets Decline (verdict cards and pending registrations do not); no passkey, any paired device, audited; an optional note of 0 to 280 characters; exit 1 with refused "declined"; no re-filing for the request's 24 hours; the agents act on the note or hand back NEEDS-USER; a declined costly model writes nothing on it, and a declined continuation runs on the default model.

   **Decisions:** :need:`DEC_ADR_037_D29` to :need:`DEC_ADR_037_D34`.

   **Related:** ADR-037, docs/guide/signed-rulings.md.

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

.. idea:: Agents record guideline verdicts without waiting for a signature
   :id: IDEA_085
   :status: done
   :priority: high
   :effort: M
   :area: oracle/signed-rulings

   **Need:** The user ruled on 2026-12-04: the signature mechanism for guideline verdicts is unnecessary, because they cannot check every decision the agents make. Agents must judge their guideline verdicts themselves, record them, and proceed. They ask the user for a signature only where an agent cannot run the command itself: a permission refusal, a terminal-only or user-run ruling, or a forced advance. There the oracle page signature is the user's way to authorise it without typing at the iMac terminal. The user's words: "Do not force me to sign any single verdict. You only ask me for a signature if you cannot run the command yourself, and for some permission issue it doesn't allow you."

   **Trigger:** During BUG_144 (session e4146b45) the compliance-reviewer judged 9 guideline verdicts, all pass. It followed its template (Phase 2 step 4 proposes and waits for the owner's signature; never runs verdicts submit on its own review), filed signing request 75b911bf2551, and blocked the landing for about 25 minutes.

   **Acceptance:**

   * A compliance-reviewer that judges guideline verdicts records them itself and the landing proceeds with no signing request filed.
   * A signing request is filed only when the agent's own command is refused for permission, or the ruling is terminal-only or user-run, or the advance is forced.
   * The oracle page still lets the user sign those requests.
   * The rendered compliance-reviewer agent and its source template carry the new behaviour in every managed project.

   **Related:** ADR-037 (needs an amendment before code), its inc 5 signed verdicts, core/verdicts.py, the compliance-reviewer agent template and its source template, IDEA_084.

   **Why now / why this tier:** user-asked; it blocks every landing that carries judged verdicts.

   .. invariant-history:
      - from: proposed
        to: accepted
        reason: null
        forced: false
      - from: accepted
        to: in_progress
        reason: null
        forced: false
        ruling: user, 2026-12-04
        intermediate: true
      - from: in_progress
        to: done
        reason: null
        forced: false
        ruling: user, 2026-12-04

.. idea:: A forced pipeline advance has a signed route, so a blocked run waits for the user's signature
   :id: IDEA_086
   :status: accepted
   :priority: medium
   :effort: M
   :tier: T2
   :affects: COMP_CLI_SIGNED_VERDICTS,COMP_DATA_AGENTS
   :decided_by: DEC_ADR_037_D21, DEC_ADR_044_D10

   **Need:** pipeline advance --force is the user's alone (an agent never forces a gate), and no command offers it a signed route, so a run that cannot land without a forced advance always ends in a hand-back with a line for the user to type at the Mac (ADR-037 D21: "a signed route for it would be the request's next use"). The user's intent for signing (2026-12-05) is that such a run files a signing request, the user signs on the oracle page or phone, and the run then goes on.

   **Shape:** a forced advance, with its reason and the gate it passes, is a ruling the signing request can carry, through the same confirm-and-wait route as except or loosen (_confirmed in src/invariant/cli/main.py); the agent templates that may meet a blocked advance name it with the others as a signable blocking ruling. The same question is open for the other user-only commands a session can be blocked on.

   **Acceptance:**

   * Where a signer is registered, a forced advance run with --json files a signing request, waits, and is applied once the user signs; unsigned it changes nothing.
   * A decline or no signer registered leaves the existing refusal, and an agent still never forces a gate without a signature.
   * The signed force is recorded on the session with the signer and the request id.

   **Related:** BUG_182, IDEA_084, IDEA_085, ADR-037 (D21, DEC_ADR_037_D21), ADR-032 D7.

   .. invariant-history:
      - from: proposed
        to: accepted
        reason: 'user, 2026-12-22: ADR-044 accepted, all six increments queued, IDEA_086 folded into increment 6'
        forced: false
      - field: decided_by
        was: DEC_ADR_037_D21
        now: DEC_ADR_037_D21, DEC_ADR_044_D10
        reason: 'user, 2026-12-22: ADR-044 accepted, all six increments queued, IDEA_086 folded into increment 6'
        date: '2026-12-22'

.. idea:: A queue entry on a model at or above the minimum model is added only once the user signs it
   :id: IDEA_087
   :status: proposed
   :priority: high
   :effort: M
   :tier: T1
   :affects: COMP_CLI_SIGNED_VERDICTS

   **Need:** The user wants to run design tasks on Fable, the costliest model tier, and wants that to happen only on their say-so. Today an entry carries a tier hint but no model of its own; the window's model comes from host.window_model and host.tier_map (ADR-039, ADR-030). The queuing session (today on Opus) should judge, per entry, which model the entry runs on. An entry on a model at or above a configured minimum model (Fable today) needs the user's signature before queue add accepts it; once signed and added it is an ordinary auto entry that the chain runs by itself with no further step.

   **User rulings (2026-12-05):**

   1. Who picks the model: the queuing session judges per entry which model it runs on. Nothing is pinned by default; the stated purpose is to run design tasks on Fable.
   2. What gets signed: only an entry whose model is at or above the minimum model (Fable today). Every other entry is added with no signature. Each such entry is signed on its own; there is no standing ruling for a class of entries.
   3. The line is a minimum required model for the signature: a signature is required for any entry whose model is at or above a configured minimum model, a threshold in model capability or cost order, not a list. The setting's value is Fable for now (user: "a minimum required model for the signature, which we set it to Fable for now").
   4. Flow: the session's judgement that an entry needs a model at or above the minimum files a signing request; the user signs; the entry is then added as an ordinary auto entry and the chain runs it automatically on that model with no further signature.
   5. Switching an existing entry to a model at or above the minimum is the same judgement and needs the same signature (user: "if you want to switch to Fable, you need to ask for signature").

   **Design note (not a ruling):** how models are ordered for the comparison is left to the design, which must keep the engine model-agnostic. How an entry records its model (a field on the entry, a role or tier mapped in config, or a launch-time model) is also the design's to settle.

   **Shape:** queue add of an entry on a model at or above the minimum model files a signing request where a signer is registered (ADR-037, the confirm-and-wait route used by except and loosen, _confirmed in src/invariant/cli/main.py); on signature the add is applied and the entry runs as any auto entry. Never queue add --propose (user ruling 2026-12-02).

   **Acceptance:**

   * Adding an entry on a model at or above the minimum model (Fable today), with no signature, changes nothing and files a signing request where a signer is registered.
   * After the user signs, the same add is applied and the entry is an auto entry the chain runs on that model without a further signature or a hand-back.
   * An entry on a model below the minimum needs no signature and is unchanged; raising or lowering the setting moves the line without a code change.
   * Each entry at or above the minimum needs its own signature; one signature never covers a second entry.
   * Switching an existing entry to a model at or above the minimum, unsigned, changes nothing and files a signing request; once signed the switch is applied.
   * The signed add is recorded on the entry with the signer and the request id.
   * With no signer registered the add is refused with a reason; an agent never adds such an entry unsigned.

   **Risks / open questions:**

   * Whether an agent's own judgement can be checked: the engine can only see the model an entry names, not that the work needed it, so the gate must key on the recorded model.
   * Overlaps in mechanism, not in scope, with BUG_182 and IDEA_086 (signed route for user-only commands): same _confirmed route, so the three should share one design.

   **Why now / why this tier:** The user marked it high priority; high value as cost and authority control, effort M because it reuses the ADR-037 signing route and the ADR-039 model configuration.

.. idea:: Only a signed entry's window may dispatch an agent on a model at or above the minimum model
   :id: IDEA_088
   :status: proposed
   :priority: medium
   :effort: M
   :tier: T3
   :affects: COMP_CLI_SIGNED_VERDICTS

   **Need:** A window that is not running for a signed entry can still dispatch a subagent by hand on a model at or above signing.minimum_model (Fable by default; DEC_ADR_037_D22). The dispatch hook refuses only forbidden models (ADR-030 D7). IDEA_087 ruling 24 (DEC_ADR_037_D27) covers only the signed entry design agent, so a hand dispatch bypasses the signature the user asked for.

   **Shape:** Gate an agent dispatch at or above the line against the window entry: only a window running a signed entry may dispatch on such a model; any other dispatch at or above the line is refused with a reason. The comparison reuses the configured minimum model and keeps the engine model-agnostic.

   **Acceptance:**

   * A dispatch on a model at or above the minimum model from a window with no signed entry is refused with a reason naming the line.
   * The same dispatch from a window running a signed entry is allowed.
   * A dispatch below the minimum model is unchanged.
   * Moving signing.minimum_model moves the line with no code change.

   **Risks / open questions:**

   * How the hook learns the window entry and whether it is signed.
   * Whether the signed entry model or any model at or above the line is the allowance.

   **Why now / why this tier:** Closes the hand-dispatch gap left by IDEA_087; effort S-M, value medium, scope expansion of the signing line. Related: IDEA_087, ADR-037 D22-D27, ADR-030 D7.

.. idea:: The oracle phone page queue rows show an entry's model and its signer
   :id: IDEA_089
   :status: proposed
   :priority: low
   :effort: S
   :tier: T6
   :affects: COMP_CMD_QUEUE

   **Need:** The oracle phone page queue view (chainview and panel) does not show an entry model or its signer, though invariant queue list and the plan page do (IDEA_087, DEC_ADR_037_I7). The user cannot see from the phone which entries run on a gated model or who signed them.

   **Shape:** Show "model M, signed by NAME" on each queue row of the page, only where the entry carries them.

   **Acceptance:**

   * A queue row for an entry with a model shows that model.
   * A row for a signed entry also shows the signer name.
   * A row with neither is unchanged.
   * The row follows the page auto-refresh.

   **Risks / open questions:**

   * Row width on a phone screen.

   **Why now / why this tier:** Parity with the CLI and plan page after IDEA_087; effort S, value low-medium.

.. idea:: Let a project declare its version scheme for plugins.sdk-semver (which number is the breaking one)
   :id: IDEA_090
   :status: proposed

   A consuming project (owner ruling 2026-12-06) versions its plug-in SDK as GEN.MAJOR.MINOR[+PATCH]: the second number is the breaking one, and a patch goes after '+' because pub reads '-' as a pre-release that sorts before its version. plugins.sdk-semver's statement says 'raises host.sdk.version's major number', read as the first number, so a 0.2.0 -> 0.3.0 breaking step was blocked until the owner ruled. A host.sdk key naming the scheme (semver, the index of the breaking component, or the pre-1.0 caret convention) would let the derived rule check it mechanically. Fits the user-configurable pipeline goal.

.. idea:: Dart and Flutter adapters carry the build, test, hazard and style gates for a five-platform app
   :id: IDEA_091
   :status: accepted
   :priority: high
   :effort: L
   :tier: 2
   :area: adapters/dart,adapters/flutter,domains/pipeline,domains/sweep

   **Context:** A consuming Flutter project targeting five platforms (iOS, Android, macOS, Windows, Linux) needs the Dart and Flutter adapters (ADR-019) to carry the same gates every other ecosystem gets: a build gate, scoped tests, the coverage floor, the hazards of its toolchain, and a gate rejecting literal style values in view code. Today the adapters read test counts and lcov coverage and know one hazard (dart_test.no_tests_ran); the imports engine for .dart exists (ADR-032 inc 5) and so does Reference's external package form (ADR-033 inc 2). The gaps: invariant has no build gate for any ecosystem (commands.build is declared in the manifest but no gate or pipeline leg runs it), and the dart adapter has no lexical mask, so a guideline pattern rule with in: code cannot be answered on .dart.

   **Proposal:** a build gate for every ecosystem, and for dart and flutter the test, coverage, hazard and style-value gates below. This item folds in IDEA_046 (failing-test names and a dart test run's scope; the nightly matrix needs the sweep reading) and IDEA_047 (the Dart lexical mask, references and workspace source areas; the style gate needs the mask, and a shared-core app is likely a pub workspace). Both are closed into this item.

   **Rulings (user, 2026-12-06):**

   1. Build cadence: each change builds ONE fast target the project configures; the full five-target build matrix runs on the sweep cadence (nightly; ADR-010, DEC_ADR_010_D10 spirit).
   2. Windows and Linux builds run locally on the same Mac through virtualization: Linux in a Docker container, Windows in a VirtualBox VM (the Windows 11 evaluation image, rebuilt when it expires). Invariant stays generic: a build target is a command, and a container or VM runner is just the project's configured command. Provisioning the container and the VM is the consuming project's own work item, not this one; until it lands, the Windows and Linux legs of the proof are owed.
   3. Tests: per change, the host-VM test run (flutter test / dart test, unit and widget) is the test and coverage gate; integration tests run per target on the sweep cadence, alongside the build matrix.
   4. Hazards beyond "No tests ran" (all four): (a) a run with --update-goldens, which passes by rewriting its own expected images; (b) a change that adds analyzer suppressions (// ignore:, // ignore_for_file:); (c) a change that adds coverage ignores (// coverage:ignore-file, coverage:ignore-start/end); (d) an integration or build run with no explicit device or target, so Flutter picks whatever device is attached.
   5. Literal style values: BOTH a Dart lexical mask in the adapter, so a guideline pattern rule with in: code works on .dart (the project writes its own patterns and view globs; zero from day one; the per-file baseline only shrinks), AND an AST lint owned by the consuming app as an analyzer plugin run by flutter analyze, reaching invariant through the existing lint command (built by the consumer later; this item proves only the wiring on a sample).
   6. IDEA_046 and IDEA_047 fold wholly into this item.
   7. Proof: on a throwaway app made by flutter create for all five platforms, outside the repository, as ADR-019 was proved (Flutter 3.47.9 on this Mac; iOS, Android and macOS toolchains present).

   **Acceptance:**

   * A change is gated on a build of the one fast target the project configures, for any ecosystem that declares commands.build; a failing build blocks the change, and a project that declares no build command is unaffected.
   * The sweep runs the full build matrix (one configured command per target) and the per-target integration tests, and files each red per target.
   * A flutter test / dart test run on the host is the test and coverage gate for a change; scoped runs and failing-test names read as IDEA_046 asks.
   * Each of the four hazards is reported when it fires: a run with --update-goldens, an added // ignore: or // ignore_for_file:, an added coverage ignore marker, and an integration or build run with no explicit device or target.
   * A guideline pattern rule with in: code, comments or strings is answered on a .dart file, and a comment-only .dart edit is set aside by the coverage floor, as IDEA_047 asks.
   * A literal style value in a sample view file is rejected through the pattern rule, and a sample analyzer-plugin lint reaches the gate through the project's lint command.
   * The proof on a throwaway five-platform flutter create app, outside the repository, shows each gate firing on the macOS, iOS and Android legs; the Windows and Linux legs are recorded as owed until the consuming project provisions its container and VM.

   **Risks / open questions:**

   * The Windows and Linux legs of the proof depend on the consuming project's provisioning, which this item does not own; the item may need to close with those legs owed.
   * The Windows 11 evaluation image expires and is rebuilt; a nightly matrix leg that cannot start must read as owed or red, not as a pass.
   * A build gate for every ecosystem is a cross-cutting change; how a project that declares no build command, or a slow build, is treated is for the ADR.
   * Lexing Dart strings with ${} nesting (carried from IDEA_047): the reader must answer None rather than guess.
   * Detecting an added suppression or coverage ignore means reading the change, not the file; what counts as added is for the ADR.
   * Test names with quotes or regex characters must survive the shell (carried from IDEA_046).

   **Why now / why this tier:** High value for the consumer: it is one of the spikes its go/no-go waits on. Effort L: a new gate across ecosystems plus new adapter seams. Goes ADR first, then increments.

   **Related:** ADR-019, ADR-010, ADR-012, ADR-013, ADR-032, ADR-033, IDEA_036, IDEA_038, BUG_018; folds IDEA_046 and IDEA_047.

   .. invariant-history:
      - from: proposed
        to: accepted
        reason: null
        forced: false
        ruling: user, 2026-12-08
        evidence: d30459f1852577555d6e14e47bc3322fe9b862d8
