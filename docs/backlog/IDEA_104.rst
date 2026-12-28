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

.. idea:: invariant releases carry a proper semantic version
   :id: IDEA_116
   :status: proposed
   :priority: high
   :effort: M
   :tier: 2
   :area: cli/main,oracle/build
   :affects: COMP_CLI_MAIN,COMP_ORACLE_BUILD

   **Problem:** invariant has no version that moves. ``pyproject.toml`` and ``invariant.__version__`` both say 0.1.0, each written by hand, the repository has no release tag and no changelog, and the command line has no way to ask which version is installed. Two installs with different code report the same number, so a user cannot say what they run, whether a fix has reached them, or whether an update breaks what they rely on. On 2026-12-28 the user asked for an update check and said: "For this we need a proper semantic versioning for invariant."

   **Want:** every release of invariant carries one semantic version that says what kind of change it brings, so that installed and newer versions can be told apart and compared.

   **Acceptance:**

   - The installed invariant states its version when asked, and every place that reports it gives the same number.
   - Each release can be found in the repository by its version, and two releases with different code never carry the same one.
   - It is written down what raises the major, minor and patch number, in terms of what a user relies on, and what applies while the major number is 0.
   - A change that breaks what a user relies on cannot be released under a version that says it does not.
   - A user can read, per release, what changed.

   **Risks / open questions (for the user):**

   - What a user relies on, and so what counts as breaking: commands and their ``--json`` output, configuration keys, stored records, hooks and installed agents, the oracle's API.
   - When a release is made and by whom: every landing, a batch, or only on the user's word. No push happens without that word.
   - Whether 0.1.0 is the starting point, and when 1.0.0 is declared.
   - What an editable install of a checkout reports between two releases.
   - The plug-in SDK has its own semantic version (``host.sdk.version`` and the rule ``plugins.sdk-semver``, :need:`DEC_ADR_033_D22`). That covers a project's SDK surface, not invariant's releases; whether invariant's own number follows the same convention is open. :need:`IDEA_090 <IDEA_090>` is about a project's version scheme for that rule.

   **Why now / why this tier:** High by the user's word: the update check cannot be built without it. Effort M: a release convention, one source for the number and a release step; it rises if a breaking change is to be detected mechanically.

   **Related:** :need:`IDEA_059 <IDEA_059>` (the update check, needs this), :need:`IDEA_058 <IDEA_058>` (what is new after an update, needs this), :need:`BUG_001 <BUG_001>` (consumers get a version-pinned install).

.. idea:: The sweep audits a project's code for security, safety and performance
   :id: IDEA_117
   :status: proposed
   :priority: high
   :effort: L
   :tier: 2
   :area: domains/sweep,adapters,core/manifest
   :affects: COMP_DOMAINS_SWEEP,COMP_CORE_SWEEP,COMP_ADAPTERS_BASE

   **Problem:** the code of a project managed by invariant is written by agents, and the user does not read all of it. What the user relies on is the tests and the behaviour they can try. The tests are written by the same kind of agent as the code, so a weakness, an unsafe behaviour or a slowdown that no test thought of reaches the user unseen. On 2026-12-28 the user asked for best practices and for tools that audit the code for safety, security and performance: any static or runtime analyzer that helps find vulnerabilities or unwanted behaviour beforehand, run by the nightly or weekly sweep together with the whole test suite.

   **Want:** a capability of invariant for every managed project, with invariant's own repository as its first user (our reading of the request). Each ecosystem brings its analyzers, the sweep runs them on a cadence beside the whole suite, and what they find reaches the user in plain words. The best practices the request names are part of the same want: what a project's code is expected to keep for safety, security and performance is written down where agents and the user can read it.

   **Acceptance:**

   - A project can declare which audits it runs, for each of its ecosystems, and on what cadence. A project that declares none is unaffected.
   - A sweep runs the declared audits along with the whole test suite, and its record says for each one whether it ran, what it found, or why it did not run. An audit that could not run never reads as a clean one.
   - A weakness planted on purpose in a sample project (one that a declared audit is able to detect) is reported by the next sweep.
   - A finding already reported is not reported as new again, and one the user has accepted as a false positive stays accepted, with a record of who accepted it and why.
   - The user can read, without reading code, what was found, how serious it is and what is done about it.
   - No audit sends anything about the user or the project off the machine without the user's word.
   - invariant's own repository runs its declared audits in its sweep, and the best practices they stand for are written down.

   **Open questions (for the design interview; none is answered here):**

   - Which kinds of analysis are in the first version: static security analysis, known vulnerabilities in dependencies, secrets, memory and thread checkers at run time, fuzzing, performance budgets against a baseline, and any other.
   - Which run nightly and which weekly, given what each costs. A project's sweep schedule holds one cadence today.
   - What a finding does (report only, file a bug, block landings), how false positives are accepted, and by whose signature.
   - Whether invariant installs the tools or only runs those already there.
   - Which tools need the network and what they would send.
   - How the user reads the result in plain words.
   - Whether the best practices are house rules in the guidelines ruleset, documents, or both.

   **Dependencies and risks:**

   - :need:`BUG_234 <BUG_234>` (open): a sweep files bugs with no ``affects``, which can block every landing. Findings filed as bugs would meet the same defect, in larger numbers.
   - A first audit of an existing code base can report a great many findings at once. :need:`IDEA_034 <IDEA_034>` faces the same for a sweep's first reds.
   - Audits lengthen the sweep and take memory from a machine that runs sessions; :need:`BUG_232 <BUG_232>` matters more the longer a sweep runs.
   - :need:`IDEA_036 <IDEA_036>` asks for sweep evidence from every declared ecosystem; audits per ecosystem rest on the same ground.

   **What is there today:** the sweep (ADR-010, :need:`DEC_ADR_010_D10`, :need:`DEC_ADR_010_D11`) runs the whole suite of each declared ecosystem, the plug-in removal runs and the declared build targets; it runs no analyzer. ADR-041 gates a change's build and lint and reports the hazards of a toolchain (:need:`IDEA_091 <IDEA_091>`), and :need:`IDEA_106 <IDEA_106>` asks the same of Rust. Those judge the change in hand; none of them audits the whole code base for security or performance.

   **Why now / why this tier:** High value: with code and tests both written by agents, an independent audit is the only check the user does not have to take on trust, and invariant's own Oracle takes requests from paired phones that start work on the Mac. Effort L at least: it crosses the manifest, the adapters and the sweep, and goes design record first, then increments (tier 2).

   **Related:** ADR-010, ADR-041, ADR-049, :need:`IDEA_034 <IDEA_034>`, :need:`IDEA_036 <IDEA_036>`, :need:`IDEA_091 <IDEA_091>`, :need:`IDEA_105 <IDEA_105>`, :need:`IDEA_106 <IDEA_106>`, :need:`BUG_232 <BUG_232>`, :need:`BUG_234 <BUG_234>`.

.. idea:: The engine ends a session; no pipeline step rests on an agent's choice
   :id: IDEA_118
   :status: proposed
   :priority: high
   :effort: L
   :tier: 1
   :area: cli/session,core/steps,hosts,data/agents
   :affects: COMP_CMD_SESSION,COMP_DOMAINS_SESSION,COMP_CORE_STEPS,COMP_CLI_HOST_CLOSE,COMP_CLI_SESSION_NEXT,COMP_ORACLE_SIGNALS

   **Problem:** after a merge with every deliverable done, nothing in the engine closes the session. ``oracle/signals.py`` raises only an info note, "merged: teardown pending"; the teardown, its flags and its moment are the agent's. In a managed project the merged session d3a106d9 stood not torn down for most of 2026-12-28 (some 13 hours by its record), part of that waiting for the user's answer to a question. An agent can also vary the outcome with options such as ``--keep-open``, ``--keep-worktree``, ``--keep-branch`` and ``--force``.

   **Ruling (user, 2026-12-29, verbatim; read "roll" as "rule"):** "in general when we roll, that the sessions must be closed then it must be in the command line set, and you should just use that command. If invariant does not work like that, also file it there. Invariant must not leave the pipeline behavior on LLM's choice or decision. This is against the deterministic behavior."

   **Want:** what the user has ruled or configured is what one command does, the same every time, and agents just run that command. The end of a session (after-merge steps, teardown, hand-over, window closed) is one engine command with nothing to choose, or the engine does it itself once its recorded conditions hold.

   **Acceptance (draft):**

   - One documented command ends a landed session by the project's configuration, and the rendered agent instructions name only that.
   - An option that departs from the configuration needs the user, not an agent, and is recorded with its reason.
   - A merged session with a complete plan and nothing owed does not stay open because an agent forgot or chose so; what still holds it open (an unanswered question, a running after-merge step) is named to the user.
   - An audit lists every CLI option and every instruction sentence by which an agent can change pipeline behaviour; each one is removed, put under configuration, or reserved to the user.

   **Open questions (for its ADR):**

   - How work an agent still has after the merge (a device install, questions to the user) is declared so that the engine waits for it. The ``session.after_merge`` and ``session.before_teardown`` steps (``core/steps.py``) exist and may be the place.
   - How the agent's last message is sure to reach the user before the window ends (the closer already waits 60 seconds for that).

   **First part:** :need:`BUG_273 <BUG_273>` (an agent can overrule the end-of-window setting with ``--keep-open``) is the first, small part of this and can land before it.

   **Why now / why this tier:** high value and asked for by the user: a pipeline whose end depends on an agent's choice is not deterministic, and every managed project is affected on every session. Effort L: it crosses the session commands, the steps, the closer and the agent texts, and amends accepted rulings (design record first, then increments).

   **Related:** :need:`IDEA_064 <IDEA_064>` (accepted; finished sessions end their own window, which this widens to the whole end of a session), :need:`IDEA_062 <IDEA_062>`, :need:`IDEA_068 <IDEA_068>`, :need:`BUG_189 <BUG_189>`, :need:`BUG_187 <BUG_187>`, :need:`BUG_227 <BUG_227>`, :need:`BUG_204 <BUG_204>`, :need:`BUG_182 <BUG_182>` (the last two: other places where an agent departs from a rule with no reason or signature). Decisions: :need:`DEC_ADR_031_D1`, :need:`DEC_ADR_031_D3`, :need:`DEC_ADR_031_D15`, :need:`DEC_ADR_038_D1`, :need:`DEC_ADR_038_D6`, :need:`DEC_ADR_042_D1`, :need:`DEC_ADR_042_D13` (a command an agent is refused outright, a pattern to weigh).

.. idea:: A checkpoint's answer says when it was made
   :id: IDEA_119
   :status: proposed

   **Want:** The sheet that shows what a checkpoint answered says when it was asked, for instance "looked at 12 minutes ago".

   **Why:** The answer is marked as an earlier one only where the task itself has moved since. Where something else changed that the checkpoint looks at, a file that was made meanwhile for instance, the answer can be older than the screen's age and does not say so.

   **Found:** 2026-12-29, in the judging of ADR-050 increment 2; older than that change.
