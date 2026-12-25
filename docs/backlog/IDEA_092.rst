Ideas from IDEA_092
===================

.. idea:: Host allow rules for unattended invariant steps, a last resort after ADR-040's live auto-mode check
   :id: IDEA_092
   :status: proposed

   Left over from the init-host-permissions brief (Q277). ADR-040 ruling 1: no allow rule is designed unless a live auto-mode run still refuses once increment 1 is built; the user then decides, informed. Carries the brief's remainder: narrow one-subcommand allow rules installed through the host adapter by init and configure, doctor drift check, uninstall removing only what init wrote.

.. idea:: Sessions land on a delivery branch that carries a multi-session item to a pull or merge request
   :id: IDEA_093
   :status: proposed
   :priority: medium
   :effort: L
   :tier: 3

   Today a session lands only on the base branch recorded at session start (the main checkout's branch, overridable per session), and merge and teardown deliver straight there. That fits a solo flow but not the normal team workflow, where work is reviewed in a pull request (GitHub) or merge request (GitLab) from a feature or development branch, and the shared base branch is never written directly. The want: invariant can land session work on a delivery branch that it creates and keeps, so the branch can be handed to a pull or merge request, and one delivery branch can collect every increment of a multi-session piece of work (the queue's serves linkage already ties the increments of one item together). Host-neutral: nothing here is specific to one forge.

   **Acceptance:**

   * A session can be started so that its merge and teardown land on a named delivery branch instead of the project's base branch, and the base branch is not touched.
   * If the delivery branch does not exist yet, invariant creates it from the base branch; if it exists, the session lands on top of it.
   * Every increment of one multi-session item can land on the same delivery branch, so the finished branch carries the whole item and is ready for a single pull or merge request.
   * The delivery branch is left for the user to publish and open for review, consistent with publishing being off by default; nothing is pushed unless publishing is enabled.
   * Projects that do not opt in keep today's behaviour: sessions land on the base branch.
   * The chained successor session started after a teardown lands on the same delivery branch as its predecessor without the user repeating the choice.

   **Risks / open questions:**

   * Where the delivery branch is chosen and recorded: per session, per queue entry, per item, or in the manifest as a project default.
   * How the delivery branch is named and who owns its lifecycle (created, kept in step with the base branch, retired once its pull or merge request is merged).
   * How backlog writes behave, given ADR-036 commits them on the base branch in the main checkout: do they follow the delivery branch or stay on the base.
   * Behaviour when the base branch moves while a delivery branch is open (rebase, merge, or report only).
   * Whether invariant ever opens the pull or merge request itself, or only delivers the branch.
   * How the review, docs and pipeline gates read the base for a session whose base is a delivery branch.

   **Related:** ADR-036 (backlog writes in the main checkout), ADR-038 (a finished session launches its successor), IDEA_057 (queue chaining). No existing item covers delivery branches; no duplicate found.

   **Why now / why this tier:** The user set priority medium on 2026-12-08. Tier 3: it changes where sessions land across session, merge, teardown and queue. Effort L: cross-layer, with open design questions.

.. idea:: Revisit the init and configure onboarding as an interactive arrow-key terminal flow
   :id: IDEA_094
   :status: proposed
   :priority: high
   :effort: L
   :tier: 1
   :area: cli/main, cli/configure

   **Asked by the user, 2026-12-09:** "Add a design task with high priority to the backlog to revisit the onboarding on invariant init and invariant configure and improve its UX and make it an interactive onboarding that user can choose options and mark them using arrow keys in the terminal."

   **What:** a design task first, not a build. Revisit the onboarding that ``invariant init`` and ``invariant configure`` give today and improve its UX. The wanted result is an interactive terminal onboarding in which the user moves between options with the arrow keys, chooses one, and marks several where a question allows more than one. The work starts with an ADR through the design interview; no code is written before it is accepted.

   **Behaviours wanted:**

   * In a terminal, init and configure present each choice as a list the user moves through with the arrow keys and selects or marks.
   * A question that takes several answers lets the user mark and unmark entries before confirming.
   * The same onboarding serves both commands, so a choice made at init can be changed later in configure in the same way.
   * Without a terminal (or with the existing non-interactive flags) init and configure behave as they do today.

   **Related:**

   * IDEA_044 (init onboarding questionnaire that shows every default, ADR-017): the existing design and the increments built from it. This item revisits that onboarding's UX and adds the arrow-key interaction; whether it amends or supersedes ADR-017 is for the design interview.
   * IDEA_043 (init docs assessment and offers): its offers are steps the onboarding hosts.
   * IDEA_075 (move init into its plug-in together with cli/configure.py): the same code moves; the two should be sequenced.
   * BUG_189: adds a tmux check to init and doctor that asks before installing tmux with Homebrew; the new onboarding would host that prompt.
   * IDEA_054 (init records the loose profile's ruling): another init step.

   **Open questions for the design interview:** which questions are asked by default and which sit behind an advanced step; how the choice list behaves in terminals that cannot do arrow-key input; how this relates to the oracle's existing text UI (host-neutral rendering).

   **Why now / why this tier:** Tier 1, high: the user asked for it as high priority. Effort L: a revisit of two commands plus a new terminal interaction layer, designed through an ADR first.

.. idea:: Redesign the oracle flow with Claude Design: revisit guidelines, no unactionable rows
   :id: IDEA_095
   :status: accepted
   :priority: high
   :effort: L
   :tier: T2

   **Need:** On 2026-12-09 the user signed a passkey request on the oracle page (an override of plugins.features-are-plugins for one session) and then said: there are many items for commits not recorded with some verdict on the oracle that they cannot sign and do not understand; they look like spam and nothing can be done with them. They asked to revisit the guidelines for the oracle's design, redesign the whole oracle flow properly with Claude Design on the Fable model, and make it the next action on invariant's queue.

   **Shape:** A design-led revisit in three parts, with the user approving the result before any build:

   1. Revisit the guidelines that govern how the oracle page is designed and what it may put in front of the user: which items belong on the page, which the user can act on, and which are only information.
   2. Redesign the whole oracle flow (what needs the user, what only reports, what can be signed, declined or dismissed) with Claude Design, run on the Fable model.
   3. Plan the increments from the approved design as a new ADR; this entry carries no design.

   **What the user most likely sees (to confirm in the first step, not assumed):** the page's Recent reviews feed of recorded landings and their verdicts (ADR-040 increment 3, docs/architecture/oracle-panel.rst and docs/architecture/oracle.rst, "reviews"), landings with no recorded verdict, and the signing requests of ADR-037 (docs/architecture/oracle.rst, "Declining a ruling"). Whether the unsignable rows are review landings, stale signing requests, or both is the first thing the revisit settles.

   **Related:** IDEA_027 (mobile control panel, design of record in docs/architecture/oracle-panel.rst, ADR-009), IDEA_030 (start-session, done), IDEA_066 (queue proposal flow), IDEA_084 (Decline on the page, done), IDEA_089 (queue rows show model and signer), BUG_160 and BUG_171 (Needs-you proposal cards with no action), ADR-037 (signed rulings), ADR-040 (oversight after the fact; its increment 3 review feed).

   **Acceptance:**

   * Every row the oracle page shows the user either offers an action the user can take or says in plain words why it is information only.
   * No row appears that the user can neither act on nor understand; the former "unrecorded verdict" rows are explained, actionable, or gone.
   * The guidelines governing the oracle's design are revisited, with the user's rulings recorded.
   * The redesigned flow is approved by the user as a mockup before any build.

   **Risks / open questions:**

   * The cause of the unsignable rows is unconfirmed; it may be a defect (see BUG_160, BUG_171) rather than a design gap.
   * A whole-flow redesign overlaps IDEA_027's unbuilt increment 7 and IDEA_066; the design must absorb or supersede them.

   **Why now / why this tier:** The user ranks it highest value and wants it next; the page is the user's only surface for signing and oversight, and it is now noise.

   .. invariant-history:
      - from: proposed
        to: accepted
        reason: ADR-043 accepted by the user on 2026-12-09 (DEC_ADR_043, ruling 10); its six increments are queued; stays accepted until they land
        forced: false

.. idea:: A blocked decision shows the user every route to clear it, with what each does, records and costs
   :id: IDEA_096
   :status: accepted
   :priority: high
   :effort: M
   :tier: T2
   :decided_by: DEC_ADR_044

   **Need:** When a gate or a guideline verdict blocks, the user is offered several ways to clear it, and nothing tells them which is the right call. The routes are: refuse and fix the cause; a path or line exception; a one-advance override; a forced advance; a loosened or retired rule. They differ in scope (one change, one advance, a path, the whole project), in what is skipped, in where the decision is recorded (the ruleset with the user's ruling, or only the session record), and in whether it can be undone. They also interact with the rule: a rule counted against the merge base turns an override into a permanent pass in effect. The user (2026-12-22) was shown a table of the routes with their record, pros and cons, found it useful, and wants invariant to present that analysis itself whenever a decision is put to them, so they choose with open eyes.

   **Shape:** One declared description of each route, held with the engine and not copied into each surface: what it clears, how far it reaches, what it skips, where it is recorded, who may run it (user only, signed, or agent), how it is undone, and the pros and cons in plain words. Each rule or gate may add the consequence specific to it, for example that its count is taken against the merge base, or that it refuses an override outright, and the routes it does not allow are left out with the reason. The same description is rendered wherever a decision is put to the user: the CLI line that names the fix when a gate blocks, the signing request, and the cards on the oracle page, per gate and per rule. The wording follows the oracle page guidelines: plain words, each screen says what is asked, no unactionable rows.

   **Acceptance:**

   * A blocked gate or verdict names the routes open for that rule, each with its reach, what it skips, where it is recorded and its main cost, and names none the rule refuses.
   * A signing request and the oracle page's card for the same decision show the same analysis as the CLI.
   * A rule that declares a specific consequence (merge-base counting, a refused override) shows it on every route it affects.
   * Adding a route or changing a rule's allowed routes changes the shown analysis without editing any surface.
   * The text is plain words and names no route by internal jargon alone.

   **Risks / open questions:**

   * Where per-rule consequences live: in the rule's declaration in the ruleset, or derived from the rule's check kind.
   * Keeping the analysis short enough for a phone card without hiding the permanent routes' cost.
   * Which route, if any, is marked as the recommended one, and by what test.

   **Related:** ADR-012 ruling 4 (override), ADR-032 D7 (except, loosen, retire), ADR-037 (signed rulings), ADR-043 (oracle page guidelines), ADR-041 ruling 21 (marker rules refuse the override), IDEA_086.

   **Why now / why this tier:** The user asked for it directly and wants it built; it makes every blocking decision understandable, so high value at medium effort.

   .. invariant-history:
      - from: proposed
        to: accepted
        reason: 'user, 2026-12-22: ADR-044 accepted, all six increments queued, IDEA_086 folded into increment 6'
        forced: false
      - field: decided_by
        was: null
        now: DEC_ADR_044
        reason: 'user, 2026-12-22: ADR-044 accepted, all six increments queued, IDEA_086 folded into increment 6'
        date: '2026-12-22'

.. idea:: Oracle becomes a Next.js app: queue lines, all settings, all docs
   :id: IDEA_097
   :status: accepted
   :priority: high
   :effort: XL
   :tier: T3
   :area: oracle
   :decided_by: DEC_ADR_045
   :residue: User's ruling, 2026-12-25, asked by dialog: "Yes, add both": src/invariant/oracle/talk.py and src/invariant/oracle/talkreads.py join the one SDK surface list for all features (34 entries become 36\; ADR-045 ruling 40 asks for each). Owed, for Q377: write it into ADR-045 as the next ruling, add both to the surface in docs/guidelines/ruleset.yaml, move the conversation's routes from the host into the feature oracle-sessions, and correct DEC_ADR_045_I14B and I15B, which say they are not on the surface.

   **Need:** The oracle page does not show the work well and cannot configure invariant. In the user's words (2026-12-22): "I need another Claude window to work on invariants, Oracle, visual redesign. It's not informative and cannot represent the data properly, and it does not show and able to configure invariant properly. Oracle should be more useful." Later the same day: "we need to consider to include Sphinx document styles adapting to the new design ... I also want to have access to Sphinx document as a web app in Oracle, so I can easily read documents of each application and use Crypto.js for improving diagrams. all of this must be implemented as an Next.js application. Following all the guidelines and principles from invariant." The user then chose, from a question, the reading of "Crypto.js" as Cytoscape.js.

   **Measured 2026-12-22 on the live page, five registered projects:**

   * The page draws no picture, progress or timeline, and on a desktop it is a stretched phone layout.
   * It shows and changes none of a project's configuration (manifest, check levels, chain settings, agents and models, ruleset).
   * It calls a chain running from the ledger without checking that a window exists.
   * The engine knows of queued tasks that can never start and of projects held up by forgotten open windows (``invariant oracle next``), and the page says neither.
   * Queue entries' model and signer, the plan's progress and the plan usage are not shown.
   * It has no route to read a project's documents.
   * Time and token records exist only for invariant, and they stop on 2026-11-22.

   **Shape (the user's rulings, 2026-12-22; the design goes to ADR-045):**

   * Style "line map": each project is a line and each task a stop, scrolled back to finished work.
   * Every setting is changeable from the page.
   * A setting that gets looser requires a passkey signature, kept with the change.
   * Each project's Sphinx documents are readable in the oracle in its style: read as a book, search all projects, go from a task to its design, see what changed.
   * A note on a document section becomes a backlog item or goes to the running session.
   * Documents show landed text by default, with drafts one tap away.
   * Light and dark follow the device.
   * Structure diagrams are drawn with Cytoscape.js from the documents' own data first; sequence and state drawings are only recoloured.
   * A Next.js app draws every screen; the Python engine stays the only part that reads and changes projects.
   * The app lives in invariant's own repository.
   * Agents' questions are filed to the oracle with everything needed to decide; an incomplete question is refused.
   * A question is answered by tapping, in the user's own words, by asking back, with a photo or drawing, later, or by speaking.
   * An agent never decides such a question on its own.
   * Build order: queues, then settings, then documents.
   * The current page keeps running until the new one can do all it does.
   * Two signed oracle page guidelines get one exception, for the lines only; the user signs the wording.

   The user approved the mockup on 2026-12-22.

   **Acceptance:**

   * Each registered project's queue is drawn as a line with its current, coming and finished tasks, and scrolls back to the finished ones.
   * A task that can never start, a project held up by an open window, and a chain with no window are each said as such on the page.
   * Every setting of a project can be read and changed from the page; a change that loosens one does not apply until the passkey signature verifies.
   * The documents of each project can be read, searched across projects, reached from a task, and compared for what changed.
   * A note left on a section reaches a backlog item or the running session.
   * A question an agent files without everything needed to decide is refused.
   * A filed question can be answered by tapping, own words, asking back, photo or drawing, later, or speaking, and the agent goes on only with the user's answer.
   * Every action the current page offers works in the new one before the current page stops.

   **Risks / open questions:**

   * The exception to the two signed page guidelines is not in force until the user signs its wording; until then the lines break those rules.
   * Reading documents and changing settings from the phone widens what a stolen paired device can see and do.
   * A second language and toolchain enters invariant's repository and must meet its gates.
   * Time and token records are incomplete, so no screen can rely on them yet.
   * ADR-044's fourth and fifth increments touch the same signing and stuck screens; their order against this redesign needs settling.

   **Amended 2026-12-23:** the user's ruling adds agents' questions to the oracle to this entry's shape and acceptance, and records that ADR-045 is accepted and follows the parallel mode.

   **Accepted design and order:** ADR-045 was accepted by the user on 2026-12-23 with all 27 increments to be queued, after the parallel mode of :need:`IDEA_098 <IDEA_098>`.

   **Related (none is dropped or folded in by this entry):**

   * :need:`IDEA_098 <IDEA_098>` (the parallel mode, built first) and :need:`IDEA_099 <IDEA_099>` (the ringing call, after the question and speaking screens).
   * :need:`IDEA_095 <IDEA_095>` (ADR-043, the last redesign, which this amends) and :need:`IDEA_027 <IDEA_027>` (ADR-009, the phone control panel).
   * :need:`IDEA_096 <IDEA_096>` (ADR-044, the routes on the signing and stuck screens) and :need:`IDEA_060 <IDEA_060>` (ADR-029, talking to sessions).
   * :need:`IDEA_089 <IDEA_089>` (model and signer on queue rows) and :need:`IDEA_083 <IDEA_083>` (yield and Done from the phone) overlap the new queue screens and stay open.
   * :need:`IDEA_015 <IDEA_015>` (hosted website) and :need:`IDEA_016 <IDEA_016>` (Claude artifact dashboard) are other ways to show the oracle and stay open.
   * :need:`IDEA_058 <IDEA_058>` and :need:`IDEA_094 <IDEA_094>` touch how configuration is shown and set outside the page.
   * ADR-018 (Sphinx documents), ADR-033 (features are plug-ins), ADR-037 (signed rulings).
   * BUG_201 as filed on another session's branch (a lost window).
   * No older entry asks for reading documents in the oracle or for changing configuration from the page.

   **Why now / why this tier:**

   The user asked for it directly and approved the mockup; the page is their daily view of every project and their only surface for signing from the phone. Value highest, effort XL (a new web application, settings changes with signatures, a documents reader), so tier 3 at high priority.

   .. invariant-history:
      - from: proposed
        to: accepted
        reason: 'user, 2026-12-22: mockup approved; the design record ADR-045 is being written next'
        forced: false
      - field: decided_by
        was: null
        now: DEC_ADR_045
        reason: 'the design record is written: ADR-045, proposed'
        date: '2026-12-22'

.. idea:: A project's queue can run tasks in parallel for a batch, when safe
   :id: IDEA_098
   :status: done
   :priority: high
   :effort: L
   :tier: T1
   :area: oracle
   :decided_by: DEC_ADR_046

   **Need:** invariant runs one task at a time in each project and has no way to run more when the user wants to go faster. It does not exist today: "one at a time" is a fixed hold per project (ADR-027 D5, ADR-038), and any live window or session holds the project. In the user's words (2026-12-23): "I want orchestrator to be able to understand if tasks can be run in parallel and manage the queue to be run in parallel whenever I need. So basically the normal way is stay as one task at a time, but sometimes ... I want to do something faster. I don't care about the usage or costs, so I unleash the parallelism and tasks run in parallel without making a mess. This feature, if it's not there, has to be implemented as soon as possible. Even before your redesign work starts, because it can speed up everything."

   **Decided:** the user's rulings of 2026-12-23 are in :need:`DEC_ADR_046`, with the design that carries them out. The user accepted it on 2026-12-23. None of its 8 increments is built; the eighth finishes this item.

   **Observed:**

   * Three hand-started sessions of a registered project on 2026-12-22 gave two pairs of bugs the same numbers.
   * On a 16-core, 32 GB Mac the load average stood between 81 and 223 that night.

   **Acceptance:**

   * With nothing switched on, a project runs one task at a time, as today.
   * A project switched to parallel for a batch runs entries together only when their declared parts do not overlap and none waits for another; no entry changes a file beside a working one before it is known what it changes, and saying nothing costs an entry no place.
   * When the batch is done the project is back at one at a time without the user doing anything.
   * A change the orchestrator makes to the order or priority of queued entries is visible to the user with its reason.
   * The number running never passes the user's upper limit, and heavy test runs do not overlap.
   * Entries running together produce no duplicate item numbers and lose no writes to shared files or records.
   * While one entry is stuck or asks the user something, the others continue and what depends on it waits.

   **Answered by the design:** what switching it on asks for (:need:`DEC_ADR_046_D10`), only the user pausing and one Claude session per task (:need:`DEC_ADR_046_D6`, :need:`DEC_ADR_046_D7`), shared records and the docs lock (:need:`DEC_ADR_046_D12`), the order of landing (:need:`DEC_ADR_046_D16`), the parts of entries already queued (:need:`DEC_ADR_046_D2`), and entries that say nothing or came from the backlog (:need:`DEC_ADR_046_D22`).

   **Related:** :need:`IDEA_057 <IDEA_057>` (ADR-027, the oracle starts the next session), ADR-038 (a finished session launches its successor), ADR-042 (detached sessions), ADR-014 (the docs lock), :need:`IDEA_097 <IDEA_097>` (waits for this), :need:`BUG_108 <BUG_108>` (parallel writers lose session record writes), :need:`BUG_156 <BUG_156>`, :need:`BUG_107 <BUG_107>` (fixed), BUG_201 as filed on another session's branch.

   **Why now / why this tier:** The user asked for it at the highest priority, to be built before the work of :need:`IDEA_097 <IDEA_097>` starts, because it can speed up everything after it.

   .. invariant-history:
      - from: proposed
        to: accepted
        reason: 'user, 2026-12-23: highest priority, to be built before IDEA_097''s work starts'
        forced: false
      - field: decided_by
        was: null
        now: DEC_ADR_046
        reason: the user's rulings of 2026-12-23 are recorded there
        date: '2026-12-23'
      - from: accepted
        to: in_progress
        reason: Increments 1 to 8 of DEC_ADR_046 are built
        forced: false
      - from: in_progress
        to: done
        reason: 'All eight increments of DEC_ADR_046 have landed; each line of the acceptance is held by a test, the whole by tests/test_adr_046_rehearsal.py. Not proven by it: a batch with real Claude windows, which the user''s first one shows'
        forced: false
        evidence: 34ee8e6d8270488a90421e0c72d6aeabe64a5f3e

.. idea:: Agents' questions can reach the user as a ringing phone call
   :id: IDEA_099
   :status: proposed
   :priority: medium
   :effort: M
   :tier: T5
   :area: oracle
   :decided_by: DEC_ADR_045_D23

   **Need:** An agent's question waits until the user looks. A ringing phone call to the user would be a further channel for answering agents' questions, through a German internet-phone provider.

   **Decided:** when it comes and what it keeps is in :need:`DEC_ADR_045_D23` (ADR-045 ruling 25).

   **Acceptance:**

   * With the channel off, no call is made.
   * With it on, an agent's question can reach the user as a ringing call and be answered by speaking.
   * The answer is read back and counts only after the user says yes.
   * Nothing that needs a signature is settled by a call.

   **Risks / open questions:**

   * Privacy: the provider hears the question, so project content leaves the user's own network.
   * Which provider, and at what price.

   **Related:** :need:`IDEA_097 <IDEA_097>` (questions and speaking), ADR-037 (signed rulings).

   **Why now / why this tier:** Later: it builds on screens that do not exist yet.

   .. invariant-history:
      - field: decided_by
        was: null
        now: DEC_ADR_045_D23
        reason: the user's rulings of 2026-12-23 are recorded there
        date: '2026-12-23'

.. idea:: An agent calls other people for the user, each call approved first
   :id: IDEA_100
   :status: proposed
   :priority: low
   :effort: L
   :tier: T3
   :area: oracle
   :decided_by: DEC_ADR_045_D25

   **Need:** The user wants an agent to be able to call other people for them. This is separate from calling the user (the ringing call as an answer channel).

   **Decided:** who approves a call and who decides is in :need:`DEC_ADR_045_D25` (ADR-045 ruling 25).

   **Legal limits the feature has to keep:**

   * It says at the start that it is an AI (EU AI Act article 50, applies since 2026-08-02).
   * No recording without permission (section 201 of the German criminal code).
   * Only a number the user has the right to use may be shown (section 120 TKG).

   **Acceptance:**

   * No call to another person starts without the user's approval of that call.
   * Every call says at its start that the caller is an AI.
   * No call is recorded without permission.
   * The number shown is one the user has the right to use.
   * What the called person says does not decide what the agent does.

   **Risks / open questions:**

   * What kinds of calls it is for, and what comes back to the user afterwards.
   * The called person's words and data reach the provider.

   **Related:** the ringing call to the user as an answer channel, filed beside this entry; :need:`IDEA_097 <IDEA_097>`.

   **Why now / why this tier:** Later, an idea of its own; a new outward-facing reach with legal duties.

   .. invariant-history:
      - field: decided_by
        was: null
        now: DEC_ADR_045_D25
        reason: the user's rulings of 2026-12-23 are recorded there
        date: '2026-12-23'

.. idea:: Architecture documentation is organized by level, with no giant pages
   :id: IDEA_101
   :status: done
   :priority: high
   :effort: L
   :tier: 1
   :area: docs
   :affects: COMP_DOMAINS_DOCS,COMP_CORE_NEEDS,COMP_CORE_RULES,COMP_CORE_AGENTS
   :decided_by: DEC_ADR_047

   **Asked by the user, 2026-12-23:** "High prio, start now. Invariant generate architecture documentation that is not well organized, you must break docs to functions domains system subsystem component interfaces hardware, etc. And you must avoid creating giant files. You also must apply this to old docs you already created."

   **Problem:** the architecture documentation invariant has projects write is not organized by level, and its pages grow without bound. A reader cannot go from the system down to a part of it, and has to search pages of thousands of lines. Measured on main at 92b63fe: ``docs/architecture`` holds six pages and no index page of its own (``overview.rst`` 7635 lines, ``oracle.rst`` 6508, ``cli.rst`` 5772, ``oracle-panel.rst`` 5702, ``state_model.rst`` 5255, ``manifest.rst`` 4093); ``docs/backlog.rst`` is one file of 19522 lines; the longest decision record, ADR-012, has 5770. A new project starts in the same shape, since the Sphinx starter ships a single ``architecture/overview.rst``. No rule in invariant's ruleset limits a page's size or asks for a structure by level.

   **Want:**

   * The architecture documentation is organized by level (system, subsystem, domain, component, function, interface, hardware and the like), each on pages of its own, with an index that leads from one level to the next. A level that does not apply to a project is left out.
   * A page has a size limit, and something checks it, so pages cannot grow back.
   * It applies to what invariant generates (the starter, the agent templates that write documents, the rules) and to the documents that already exist, which are split and moved without losing content, ids or working links.

   **Acceptance:**

   * A project initialised with the defaults gets architecture documentation laid out by level, with an index that reaches every level it has, and no page for a level it does not have.
   * A page over the size limit is reported by a check, without a reader having to notice it.
   * Documents written by the agents land on the page of their level and stay within the limit.
   * The existing documents in scope are within the limit, and no content is lost.
   * Every need id and page anchor that resolved before still resolves, and the strict Sphinx build stays green.
   * The gates and commands that read these documents (docs-first, needs traceability, the item backend) behave as before on the new layout.

   **Constraints:**

   * The engine reads some of these paths (the docs-first gates, needs traceability, the item backend's backlog path), so moving pages changes code or configuration too.
   * Each step is a session of its own.
   * Likely ADR-worthy.

   **Open questions** (its session interviews the user):

   * The exact levels, and which are optional.
   * The size limit, and whether it blocks or warns.
   * Whether the backlog and the long decision records are split too, or only the architecture pages.
   * Whether "old docs" means this repository or every registered project.
   * The order against the increments of :need:`IDEA_098 <IDEA_098>` (ADR-046), which all edit the architecture pages.

   **Related:**

   * :need:`IDEA_045 <IDEA_045>` (:need:`DEC_ADR_018`): made the architecture a strict-building Sphinx-needs project; this sets its layout.
   * :need:`IDEA_043 <IDEA_043>`: the docs assessment (sections, areas, links) and the offers to reuse, move or write docs; it has no check of level or size.
   * :need:`IDEA_065 <IDEA_065>`: the default guidelines, including docs-first, that every managed project gets.
   * :need:`IDEA_097 <IDEA_097>`: the oracle's app shows these documents, so their layout is what its reader walks.
   * :need:`IDEA_061 <IDEA_061>`: requirements documented and linked, in the same documents.
   * :need:`BUG_208 <BUG_208>` (drawings that do not parse) and :need:`BUG_120 <BUG_120>` (a page listed twice in the toctrees): both touch pages this would move.

   **Why now / why this tier:**

   The user asked for it at high priority, and it affects the documentation of every managed project.

   .. invariant-history:
      - from: proposed
        to: accepted
        reason: 'accepted by the user, 2026-12-23: ADR-047 ruling 10'
        forced: false
      - from: accepted
        to: in_progress
        reason: built at once in one session, ADR-047 ruling 8
        forced: false
      - field: decided_by
        was: null
        now: DEC_ADR_047
        reason: the record that decides it, accepted by the user on 2026-12-23 (ADR-047 ruling 10)
        date: '2026-12-23'
      - from: in_progress
        to: done
        reason: built and landed in one session (ADR-047); each other registered project takes the template by an entry in its own line (DEC_ADR_047_D9)
        forced: false
        evidence: 39f04045b0ba7959b3c82853ac767fd2a9211902

.. idea:: The default rules speak of an architecture overview that a new project no longer has
   :id: IDEA_102
   :status: proposed
   :priority: low
   :effort: S
   :tier: 3
   :area: guidelines
   :affects: COMP_DATA_SCAFFOLD

   **Problem:** Five rules of the default set (the ``solid.*`` rules) say "the architecture overview" where they name the place of the component responsibilities. Since ADR-047 a new project has no such page: what a part owns is on its component page. A reader finds the right page all the same, through the index.

   **Want:** The rules name the component pages, in the default set and in this project.

   **Note:** The five rules belong to the user (``owner: user``), so their new wording needs a ruling.

   **Found:** 2026-12-23, while landing IDEA_101.

.. idea:: Take joined queue entries apart again by a command
   :id: IDEA_103
   :status: proposed
   :priority: low
   :effort: S
   :tier: 5
   :area: queue
   :affects: COMP_CLI_QUEUE_JOIN, COMP_CORE_JOINING

   **Problem:** Entries joined with ``invariant queue join`` cannot be taken apart again by a command. A user who changes their mind queues them anew by hand.

   **Want:** A command that undoes a join and gives the entries back to the queue.

   **Acceptance:**

   * After the command, each joined entry is on the queue on its own again.
   * No entry is lost or queued twice.

   **Found:** 2026-12-24, in session 1b193e93 while building ADR-046 increment 8 (commit 34ee8e6).
