Ideas from IDEA_104
===================

.. idea:: The Oracle app says which joined entries a task also does
   :id: IDEA_104
   :status: proposed
   :priority: low
   :effort: XS
   :tier: 6
   :area: oracle app, queue lines
   :affects: COMP_ORACLE_LINES

   **Problem:** A task does the work of the entries joined into it, and the Oracle app does not say so. The user cannot see there where a joined entry's work went.

   **Want:** The app names, with the task, the entries whose work it also does.

   **Acceptance:**

   * A task with joined entries shows them in the app.
   * A task with none shows nothing extra.

   **Found:** 2026-12-24, in session 1b193e93 while building ADR-046 increment 8.

.. idea:: A project declares named parts, each with its own folder and checks
   :id: IDEA_105
   :status: proposed
   :priority: high
   :effort: XL
   :tier: 3
   :area: core/manifest,adapters,core/rules,domains/pipeline,domains/sweep
   :decided_by: DEC_ADR_048_D1,DEC_ADR_048_D2

   **Context:** A consuming project holds several parts in one tree, each with tools of its own: a Rust library under a Flutter app, and a trial app beside the real one, both of which need checks at the same time. Today a project lists each ecosystem once (:need:`DEC_ADR_013`): the first is the primary and owns the flat commands, each further one has one command block, and a file or a test selector is given to an ecosystem by its type and test-file convention (:need:`DEC_ADR_045_I3`). Two parts in the same language cannot each have their own commands, and a change is judged only by the part that owns the touched file, so a changed library does not check the app that uses it.

   **Proposal:** a project declares named parts, each with its own folder, language and checks, and may declare that one part depends on another.

   **Decided:** the user's rulings of 2026-12-25 are in :need:`DEC_ADR_048_D1` and :need:`DEC_ADR_048_D2`, on a proposed record (:need:`DEC_ADR_048`) that has no design yet.

   **Assumptions (not rulings; shown to the user in short and not corrected):**

   * Priority high, as :need:`IDEA_091 <IDEA_091>`.
   * The design record (ADR) comes first, then increments.

   **Acceptance:**

   * A project declares two parts of the same language in two folders, each with its own commands; a change in one runs and records that part's checks and does not count the other's run as its evidence.
   * Where a part is declared to depend on another, a change to the depended-on part cannot land without the dependent part's build and tests; a change to the dependent part alone does not ask for the depended-on part's tests.
   * Each part's test, coverage, build, lint and sweep evidence is told apart from every other part's.

   **Open questions (for the ADR):**

   * How existing manifests with a single ecosystem list keep working.
   * What becomes of the primary ecosystem and the flat commands of :need:`DEC_ADR_013`, which this item amends.
   * Whose a file is when it lies in no part's folder, or in a folder nested inside another part's folder.
   * Whether a dependency carries through a chain of parts.
   * What a dependency asks of lint, the coverage floor and the sweep's targets, beyond build and tests.

   **Why now / why this tier:** The consuming project needs two apps and a library checked in one tree. It changes how a project declares its ecosystems and reaches every adapter, so it is architectural (tier 3, XL) and goes ADR first.

   **Related:** :need:`IDEA_106 <IDEA_106>` (the Rust adapter, which relies on this item for its cross-part and two-app cases), IDEA_091, IDEA_036, :need:`DEC_ADR_013`, :need:`DEC_ADR_019`, :need:`DEC_ADR_041`, :need:`DEC_ADR_045_I3`, :need:`DEC_ADR_045_D15`.

   .. invariant-history:
      - field: decided_by
        was: null
        now: DEC_ADR_048_D1,DEC_ADR_048_D2
        reason: the user's rulings of 2026-12-25 are recorded there
        date: '2026-12-25'

.. idea:: A Rust adapter gives a Rust crate the gates every ecosystem gets
   :id: IDEA_106
   :status: proposed
   :priority: high
   :effort: L
   :tier: 2
   :area: adapters/rust,domains/pipeline,core/rules
   :decided_by: DEC_ADR_049_D1,DEC_ADR_049_D2

   **Context:** A consuming project is rebuilding its app with a Rust library under a Flutter app. invariant has adapters for other ecosystems (Dart and Flutter among them, :need:`DEC_ADR_019`) and none for Rust, so the library cannot be gated. Its tests run on the development machine, with no simulator.

   **Proposal:** a Rust adapter that gives a Rust crate the gates every other ecosystem gets.

   **Decided:** the user's rulings of 2026-12-25 are in :need:`DEC_ADR_049_D1` and :need:`DEC_ADR_049_D2`, on a proposed record (:need:`DEC_ADR_049`) that has no design yet.

   **Assumptions (not rulings; shown to the user in short and not corrected):**

   * Priority high and effort large, as IDEA_091.
   * The design record (ADR) comes first, then increments.

   **Acceptance:**

   * A change to a Rust crate is gated on its build and its tests, on the coverage floor and on a clean linter; a failure of any blocks the change.
   * A run that executed no tests is not accepted as a pass, and a change that adds a test skip marker or silences a warning is reported.
   * A guideline pattern rule is answered on a Rust file.
   * A test run on the development machine serves as the test and coverage proof of a change with no simulator or device present.
   * Every recorded run of a Rust crate says whether it ran on the host, a simulator or a device, and a host run is never read as proof for a device.
   * Tests written inside a source file and tests in a separate test folder are both run, recorded and counted.

   **Open questions (for the ADR):**

   * How a test written inside a source file is recognised, named and re-run alone, since neither its file nor its name is a test path.
   * How test code inside a source file counts towards the coverage floor.
   * Where the crate sits below the project root, how the commands reach it.
   * The order of the steps, build and tests first.
   * Whether the runs of every other ecosystem say where they ran too, or Rust's alone.

   **Dependency:** a single crate beside the Dart and Flutter part can be gated under today's one-entry-per-ecosystem manifest (:need:`DEC_ADR_013`), so this item does not wait for :need:`IDEA_105 <IDEA_105>`. The consuming project's whole case does: two apps with their own checks, and a library change also checking the app that uses it, are IDEA_105's.

   **Why now / why this tier:** High value: the consuming project's core is this library. A new adapter with its gates is large (L), after the shape of :need:`IDEA_091 <IDEA_091>` (tier 2).

   **Related:** :need:`IDEA_105 <IDEA_105>`, IDEA_091, IDEA_036, :need:`DEC_ADR_013`, :need:`DEC_ADR_019`, :need:`DEC_ADR_041`, :need:`DEC_ADR_045_D15`.

   .. invariant-history:
      - field: decided_by
        was: null
        now: DEC_ADR_049_D1,DEC_ADR_049_D2
        reason: the user's rulings of 2026-12-25 are recorded there
        date: '2026-12-25'

.. idea:: Operator tooling lands on its own recorded check, not as prose
   :id: IDEA_107
   :status: proposed
   :priority: medium
   :effort: L
   :tier: 5
   :area: core/manifest,core/rules,domains/pipeline

   **Context:** A consuming project keeps operator tooling (shell, PowerShell and Dockerfiles) under ``scripts/``, listed as ``non_source`` in its manifest. It landed that tooling through the ``docs`` lane, because ``tdd`` and ``chore`` both ask for a recorded test run at ``committed``, and the project's only test commands (xcodebuild and Jest) say nothing about such scripts. The real evidence was a live proof run, recorded only in prose.

   So tooling is routed through a lane that declares its work to be prose with no implementation to test, and nothing the engine records says the scripts were checked. ``methodology.gates.non_source`` holds paths out of the coverage floor and ``docs.updated``; with several ecosystems declared it can narrow whose run ``test.all_pass`` asks for, but a landing with no recorded test run is still refused.

   What exists today falls short:

   * A project step (:need:`DEC_ADR_021_D1`, :need:`DEC_ADR_021_D2`, :need:`DEC_ADR_021_D3`) records a command's runs at a lifecycle point, but has no path glob, runs for every pipeline that reaches the point, and does not stand in for ``test.all_pass``.
   * The lint gate (:need:`DEC_ADR_041_D5`) takes one command per declared ecosystem, and these files belong to none the project declares.
   * ``methodology.extra_machines`` allows a project's own lane, but nothing supplies per-path evidence for it to ask for.

   **Proposal:** a project names a check command for a set of paths (for example ``bash -n``, a PowerShell parse or a container smoke run). For ``non_source`` paths with such a check, its recorded pass answers where a test run is asked for today.

   **Assumptions (not rulings):**

   * Priority medium, effort L, tier 5.
   * A design record comes first.

   **Acceptance:**

   * A change that touches only paths with a configured check lands on that check's recorded pass, with no unrelated test suite run and no force.
   * A check that failed, never ran, or ran before the tree last changed refuses the landing, and the refusal names the paths and the command.
   * A change that also touches source files still owes the test run for those files.
   * A ``non_source`` path with no configured check gains no new way past the test gate, and a project that configures no check behaves as today.
   * The record of each check keeps the command, its exit status and the paths it covered.

   **Open questions (for the design):**

   * A lane of its own, or a gate in the existing lanes.
   * How a live or container smoke run that cannot run on this machine is treated: failed, or owed.
   * What happens to a touched path matched by several globs, or by none.
   * What stops a command that always passes from hollowing out the gate.
   * Whether the ``docs`` lane refuses or flags a change that is not prose.
   * Whether :need:`IDEA_105 <IDEA_105>` absorbs this, with a scripts folder as a part that has only a syntax check.

   **Why now / why this tier:** Medium value: it affects projects that ship operator tooling, and today their landings carry no recorded check of it. It needs a new declaration, new evidence and a gate that reads it, so effort is large, and it serves a narrow group (tier 5).

   **Related:** :need:`IDEA_105 <IDEA_105>` (the closest sibling: parts with their own checks), :need:`IDEA_036 <IDEA_036>` (test evidence per ecosystem), :need:`BUG_224 <BUG_224>` (``test.all_pass`` accepts a run older than the last edit), :need:`BUG_002 <BUG_002>` (why the ``docs`` lane declares its work to be prose).

.. idea:: A pass can be taken out of a house rule by a command
   :id: IDEA_108
   :status: proposed
   :priority: medium
   :effort: S
   :tier: 5
   :area: core/rulings,cli/guidelines
   :affects: COMP_CORE_RULINGS,COMP_CLI_GUIDELINES,COMP_ORACLE_RULEBOOK

   **Problem:** A pass of a house rule can be given, but no command takes one out. The app says of each pass that it holds "until somebody takes the pass out", so the only way is to edit the rules by hand, without a record of who did it or why. No approved drawing of the app has this either.

   **Want:** The user can take a pass out by a command, with their ruling recorded. Where the app offers it too, it gets a drawing first.

   **Acceptance:**

   * A pass that was given can be taken out without editing the rules by hand.
   * Who took it out, when and why is recorded.
   * The rule asks again at that place.

   **Found:** while session 2 of ADR-045 was built and judged (:need:`IDEA_097 <IDEA_097>`, :need:`DEC_ADR_045`); checked in the code on 2026-12-27.

.. idea:: The record of a test run keeps which tests failed
   :id: IDEA_109
   :status: proposed
   :priority: medium
   :effort: S
   :tier: 5
   :area: domains/pipeline
   :affects: COMP_DOMAINS_PIPELINE

   **Problem:** A pipeline's record of a test run keeps how many tests failed, not which. After a red run, nobody can tell from the record what failed or compare two runs: the names are gone with the output.

   **Want:** The record names the failing tests where the runner's output gives them.

   **Acceptance:**

   * After a red run, the record names the tests that failed.
   * Where the output gives no names, the record says so.

   **Related:** :need:`BUG_231 <BUG_231>` notes the same of the sweep's record, which keeps names and no messages.

   **Found:** while session 2 of ADR-045 was built and judged (:need:`IDEA_097 <IDEA_097>`, :need:`DEC_ADR_045`); checked in the code on 2026-12-27.

.. idea:: The app's lock sign and folding list are parts of its SDK
   :id: IDEA_110
   :status: proposed
   :priority: low
   :effort: S
   :tier: 6
   :area: oracle app
   :affects: COMP_APP_SDK,COMP_APP_QUEUES,COMP_APP_SETTINGS,COMP_APP_REVIEWS,COMP_APP_SESSIONS

   **Problem:** The drawing of the lock is written three times, in the settings, in the queues and in the sessions. The list that shows the first few and opens the rest is written again in the reviews and in the sessions. What stands in the main button's place of a sheet, ``pressOf``, is written twice, in the queues and in the sessions. A change of one leaves the others behind.

   **Want:** Each is one part that every feature of the app uses.

   **Acceptance:**

   * The lock is drawn in one place.
   * What stands in the main button's place is decided in one place for both sheets.
   * A list that folds is written in one place, and looks and works the same on every screen that has one.

   **Found:** while session 2 of ADR-045 was built and judged (:need:`IDEA_097 <IDEA_097>`, :need:`DEC_ADR_045`); checked in the code on 2026-12-27.

.. idea:: Eight oracle and command components name what they use
   :id: IDEA_111
   :status: proposed
   :priority: low
   :effort: XS
   :tier: 6
   :area: docs
   :affects: COMP_ORACLE_REVIEWS,COMP_ORACLE_REVIEWACTIONS,COMP_ORACLE_WEBACTIONS,COMP_ORACLE_CHAINVIEW,COMP_ORACLE_CLOSEHOST,COMP_CLI_MAIN,COMP_DOMAINS_QUEUE,COMP_CLI_SIGNED_ENTRIES

   **Problem:** The pages of ``oracle/reviews``, ``oracle/reviewactions``, ``oracle/webactions``, ``oracle/chainview``, ``oracle/closehost``, ``cli/main``, ``domains/queue`` and ``cli/signed_entries`` have no ``:uses:``, so the drawn structure shows none of what they lean on.

   **Want:** Each of the eight names the components its code uses.

   **Acceptance:**

   * Each of the eight pages has ``:uses:`` lines that match the code's imports.
   * The documents still build, within their size limits.

   **Related:** :need:`BUG_250 <BUG_250>` (a drawing of the command line's subsystem is at its size limit).

   **Found:** while session 2 of ADR-045 was built and judged (:need:`IDEA_097 <IDEA_097>`, :need:`DEC_ADR_045`); checked in the code on 2026-12-27.

.. idea:: Tidy what the judge saw in the oracle's notes and documents modules
   :id: IDEA_112
   :status: proposed
   :priority: low
   :effort: S
   :tier: 6
   :area: oracle/documents
   :affects: COMP_ORACLE_DOCUMENTS

   **Problem:** None breaks a house rule, but each makes a later change easier to get wrong: (1) which notes are stopped is decided once in the table of states and once more where the cards are made; (2) the half of ``NotePages`` that sends to an agent shares nothing with the half that keeps notes, and no page says who owns the sending; (3) ``TaskPages`` is handed the commit and finds the project's root by itself; (4) ``_Refusal`` in the documents' routes and ``_NotKept`` in the notes are the same; (5) several oracle modules, ten at this check, take ``HomeStore`` through ``oracle/index`` and not from ``oracle/home``.

   **Want:** Each thing is decided, owned and imported in one place.

   **Acceptance:**

   * A new state of a note is added in the table alone and the cards follow.
   * The documents have one kind of refusal.
   * ``HomeStore`` is imported from its own module.

   **Source:** the judge's points 7, 9, 10 and 11 of increment 24, and the last line of the session's list.

   **Found:** while session 2 of ADR-045 was built and judged (:need:`IDEA_097 <IDEA_097>`, :need:`DEC_ADR_045`); checked in the code on 2026-12-27.

.. idea:: The contract says how a note stands, so the app need not guess
   :id: IDEA_113
   :status: proposed
   :priority: low
   :effort: S
   :tier: 6
   :area: oracle/contract,oracle app
   :affects: COMP_ORACLE_DOCUMENTS,COMP_APP_DOCUMENTS

   **Problem:** The app infers whether a note is stuck, was looked at or is on its way from which actions it offers, its tone and whether it opens something. It is right for every state there is; a new one could be read wrongly and nothing would fail.

   **Want:** The Mac says how the note stands, and the app reads it.

   **Acceptance:**

   * The app takes how a note stands from one field.
   * A state the app does not know fails a test or is shown as unknown.

   **Source:** the judge's point 8 of increment 24.

   **Found:** while session 2 of ADR-045 was built and judged (:need:`IDEA_097 <IDEA_097>`, :need:`DEC_ADR_045`); checked in the code on 2026-12-27.

.. idea:: Delete the old Oracle page
   :id: IDEA_114
   :status: proposed
   :area: oracle
   :priority: low
   :effort: M
   :tier: T4

   **Need:** The old page stands whole at ``/old``, behind a button of the app (ruling 49 of :need:`DEC_ADR_045`, the user, 2026-12-28: "Do the swap, but do not delete the old page"). Two pages have to be kept true for as long as both are there.

   **Waits for:** a new word of the user, after the app's buttons are proven on their phone. Nothing starts before it.

   **Scope:** ``oracle/panel``, ``oracle/webpage``, their routes and tests, the button, and the eight small things ruling 48 lets go. The seven page rules' lists of files change with it, which the user signs. :need:`BUG_170` and :need:`BUG_199` speak of the old page and are looked at then.

.. idea:: Alerts speak the words of the Oracle app
   :id: IDEA_115
   :status: proposed
   :area: oracle
   :priority: medium
   :effort: S
   :tier: T3

   **Need:** Ruling 37 of :need:`DEC_ADR_045` gives Oracle its own words (line, task, conversation, sign-off). The app has them; the alerts on the phone and the Mac still say session, chain and window. They are written in ``oracle/watcher`` and ``oracle/chainstep``.

   **Done when:** every text of an alert uses the app's words, held by the same test that holds the app's.
