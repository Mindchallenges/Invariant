Ideas from IDEA_042
===================

.. idea:: Every session-scoped command takes the session as an argument
   :id: IDEA_042
   :status: done
   :priority: high
   :effort: M
   :tier: 1
   :area: cli/main, domains/session, oracle/recommend, hosts/claude_code

   **Context:** reported by the user on 2026-11-06. When a pipeline or an agent has to name its session to an ``invariant`` command, it writes ``INVARIANT_SESSION_ID=<id> invariant <command>``. A Claude Code permission rule matches a command by its prefix, so a line that starts with an environment assignment is not covered by ``Bash(invariant:*)``, and every such call raises a permission prompt. The user wants to grant ``Bash(invariant:*)`` once and stop being asked.

   The prefix form is not an agent habit; the engine recommends it, because several session-scoped commands cannot name their session any other way. Measured from ``--help`` at 5900105:

   - No ``--id``: ``pipeline start``, ``pipeline test``, ``pipeline gates``, ``pipeline advance``, ``pipeline status``, ``check``, and the session-resolving ``guidelines`` subcommands (``verdict``, ``verdicts``, ``baseline``).
   - Has ``--id``: ``pipeline coverage``, ``session plan show``, ``session files add``, ``session status``, ``session isolate``, ``session merge``, ``session teardown``, ``session transition``, ``session sync``, ``session handoff``, ``context``, ``standdown``, ``override``.

   Three places print the prefix form as advice:

   - ``domains/session.py``, the ambiguity message (near line 2165), lists ``INVARIANT_SESSION_ID=<id> invariant <command>`` next to ``invariant <command> --id <id>``.
   - ``oracle/recommend.py``, module docstring (near line 23): where a command cannot take ``--id`` (``pipeline gates``, ``pipeline test``), the recommendation carries ``INVARIANT_SESSION_ID`` in ``env``.
   - ``hosts/claude_code.py``, the ``_UNPROVEN_DISPATCH`` hint (near line 2067), ends "or set INVARIANT_SESSION_ID".

   **Proposal:** every command that resolves a session takes the session as an argument, with one spelling, and the engine recommends only that form.

   - One flag on every session-resolving command. ``--id`` is already the spelling on 13 commands and the one ``cli.md`` documents, so it is the default choice unless the design settles on a global option.
   - The argument outranks the environment variable, and the variable outranks working-directory and host-binding resolution, as today. If both are given and they disagree, the command refuses and names both, rather than picking one silently.
   - ``INVARIANT_SESSION_ID`` stays a working fallback, so existing scripts and pipelines keep their behaviour. No hint, refusal, recommendation or shipped agent instruction prints it as a command line to copy.
   - The ambiguity message, the oracle's recommendations and the dispatch hint name the argument form. The oracle's ``env`` route for ``pipeline gates`` and ``pipeline test`` goes away once both take ``--id``.
   - A test walks the CLI parser and fails when a command that resolves a session lacks the flag, so a new command cannot reopen the gap.

   **Acceptance:**

   - Every command that resolves a session accepts ``--id <id>`` and acts on that session from a directory that would otherwise resolve to another session or to none.
   - No message, oracle recommendation or installed agent text contains a line beginning ``INVARIANT_SESSION_ID=``. A grep of the shipped sources and assets for that string finds only the fallback's own resolution code and its documentation.
   - A command run with ``INVARIANT_SESSION_ID`` exported and no ``--id`` behaves exactly as it does today.
   - ``--id A`` with ``INVARIANT_SESSION_ID=B`` exported is refused with a message naming both, and records nothing.
   - With only ``Bash(invariant:*)`` allowed in Claude Code, a full session (start, isolate, pipeline start, test, gates, advance, merge, teardown) driven by the shipped agents raises no permission prompt for an ``invariant`` call.

   **Architecture sketch:**

   - ``cli/main`` parser: the flag on the missing subcommands, or one shared parent parser or global option that every session-resolving subcommand inherits. A shared parent is what makes the parser-walk test possible.
   - ``domains/session`` resolution already takes an explicit id. The change is passing it through, adding the conflict refusal, and rewriting the ambiguity message.
   - ``oracle/recommend``: steps carry ``--id`` in the argv instead of ``env``. ``oracle-panel.md`` and ``oracle.md`` describe what a step carries.
   - ``hosts/claude_code``: rewrite ``_UNPROVEN_DISPATCH``.
   - ``docs/architecture/cli.md`` (Conventions): state the rule once, that every session-resolving command takes ``--id`` and the variable is a fallback.

   **Risks / open questions:**

   - Flag shape: per-subcommand ``--id``, or a global ``invariant --id <id> <command>``. The global form also matches ``Bash(invariant:*)``, but argparse places globals before the subcommand, and existing ``--id`` flags would then exist in two places.
   - Which commands count as session-resolving. ``check`` and the ``guidelines`` subcommands resolve from the working directory; the audit has to list each one rather than infer from the name.
   - ``_UNPROVEN_DISPATCH`` is about a hook, which per BUG_003 never sees a variable put in front of a tool call. "Set INVARIANT_SESSION_ID" there may already be advice nobody can follow, so the fix may be to drop it rather than translate it into ``--id``.
   - Whether the recommended form should be configurable, given the preference for configurable behaviour with safe defaults. Proposed default: recommend ``--id``, keep honouring the variable, and add no setting unless a host is found that needs the prefix form.
   - ``--id`` is also a work-item and rule id in some commands (``--rule ID``, ``item`` ids). The flag's help text should say "session id" so the two are not confused.

   **Why now / why this tier:** every pipeline step that has to name its session costs the user a permission prompt today, in every session and every project, and the fix is mostly mechanical in one layer (CLI flags, three message sites, one doc section). High value, effort M, so Tier 1. It also removes the hazard BUG_035 had to defend against (an exported variable inherited by a child suite), because an argument is not inherited.

   **Related:** BUG_003 (the variable does not reach a hook; the ambiguity message was reworded to name ``--id`` first), df464a8 (the earlier ``--id`` dead-end fix BUG_003 cites), BUG_035 (an exported ``INVARIANT_SESSION_ID`` leaked into the spawned suite), BUG_028 (dispatch attribution; source of the ``_UNPROVEN_DISPATCH`` hint), BUG_023 (another session-identity route issue, unrelated mechanism), BUG_093 (oracle re-run steps carry discovery values in ``env``; those are not session ids and stay), cli.md ("Conventions", "Session", "Pipeline"), oracle.md.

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

.. idea:: init assesses the architecture docs and offers to reuse, relocate or write them
   :id: IDEA_043
   :status: proposed
   :priority: high
   :effort: L
   :tier: 2
   :area: cli/main, core/rules, domains, core/manifest

   **Context:** reported by the user on 2026-11-06. They initialised invariant on a project whose ``paths.docs`` directory already existed. As designed (cli.md, ``init``), init leaves an existing directory alone and writes the starter ``overview.md`` only when the directory is absent. So nothing happened. Nothing tells the user whether the docs that are there are enough for the docs-first gate (``docs.read_architecture``) and the design agents to work from. Nothing offers to put invariant's docs somewhere else, and nothing offers to write the missing docs. The user expected init to notice the existing directory and offer a choice, and in general to check that the architecture docs are comprehensive enough, and offer to create them if not.

   Scope is invariant's architecture docs, the ones ``paths.docs`` names and the docs-first gate reads. It is not the project's own README or docs site, except where the user points invariant at existing documentation to adopt (below).

   **Proposal (interview of 2026-11-06):**

   - **A deterministic docs assessment the engine owns.** No model judgement in the check itself, so it is model-agnostic and gives the same verdict on every run. It checks, per area: the docs exist under the resolved docs location, carry the sections the starter defines (layers, component responsibilities, compliance checklist), and name each top-level source area the ecosystem adapter reports. Links between docs also resolve. The result is a list of gaps by area, not a single pass or fail.
   - **It runs in three places:** at init, as a ``doctor`` row, and as its own command (for example ``invariant docs assess``). The doctor row is informational by default, so an undocumented project does not turn doctor red. Its level is configurable like any other rule.
   - **An existing directory gets a choice at init.** When ``paths.docs`` already exists, init offers to reuse it as invariant's docs, or to configure another location for invariant's docs, including an ADR-014 store (``records.docs``). Init only offers and never moves anything on its own.
   - **Gaps get an offer, never a forced write.** Documenting a whole project at the start can be costly, so the user chooses:

     - **All at once:** a docs session, run through the normal pipeline, that writes every missing area.
     - **Incremental:** the gaps are recorded, and each area is documented when a session first touches it. The assessment then shrinks over time.
     - **Not now:** nothing is written. The gap list stays visible in doctor and in the assess command.

   - **Adopting existing documentation.** The user can point invariant at documentation that already exists. Configuration then decides between two modes:

     - **In place:** invariant reads and updates that documentation where it lives.
     - **Copy:** invariant copies it into its own docs location, the repo path or the store, and edits the copy from then on.

   - **Where created docs go:** wherever ``paths.docs`` / ``records.docs`` resolves. That is the repo by default, and the store when ADR-014 configures one. No separate setting.
   - **Safe defaults keep today's behaviour.** A non-interactive init (``--dry-run``, ``--json``, or no terminal) does exactly what it does now, and reports the assessment as text. Every offer is skipped there.

   **Acceptance:**

   - ``init`` on a project whose ``paths.docs`` exists and holds unrelated content asks whether to reuse it or to configure another location. Choosing a store results in ``records.docs`` pointing at it, and nothing in the existing directory changes.
   - ``init`` on a project with no docs and with docs that cover half its source areas reports the gaps by area. In each case it offers all-at-once, incremental and not-now, and writes nothing unless one of the first two is chosen.
   - ``invariant docs assess`` and the doctor row give the same gap list on two runs over an unchanged tree, and the list shrinks when a missing area's doc is added.
   - With the incremental path chosen, a session touching an undocumented area is asked to document that area. An area already documented is not asked again.
   - Pointing invariant at existing documentation in copy mode leaves the original untouched and makes the copy the one the docs-first gate reads. In in-place mode, the gate reads and the agents update the original.
   - A non-interactive ``init`` on any of the above writes the same files as today and prompts for nothing.

   **Architecture sketch:**

   - A docs assessment in ``domains/`` (or the docs rules in ``core/rules``) reading the resolved docs location and the adapter's source areas. It returns per-area gaps, and ``doctor``, ``init`` and the new command all render the same result.
   - ``init``: the reuse-or-relocate offer when ``paths.docs`` exists, and the all-at-once / incremental / not-now offer. It writes ``records.docs``, the adoption mode and the chosen path into the manifest.
   - New settings, with names to settle in design: the adoption mode (in place or copy) with the source path, the onboarding path (all at once, incremental or off), and the assessment row's level. Defaults: off and informational, matching today.
   - Incremental path: the recorded gap list, joined to ``docs.read_architecture`` / ``docs.updated``, so a session touching a listed area owes that area's doc.
   - ``docs/architecture/cli.md`` (``init``, ``doctor``, a new docs command) and ``manifest.md`` (the new keys, ``records.docs``).

   **Risks / open questions:**

   - What counts as "comprehensive" has to stay mechanical: required sections, every source area named, and links resolve. Anything beyond that is a judgement, and the user chose deterministic checks. The required sections and how areas are derived need to be configurable, because the starter's shape is not every project's.
   - Incremental onboarding adds a new obligation to sessions. It must not make a session that touches an undocumented area unmergeable by default. The open question is whether it is a warn or a block, and who decides.
   - In-place adoption of a project's own documentation can mean editing Sphinx or another non-markdown format (IDEA_041's adopters). ``docs.format`` and the docs lock (ADR-014 D5) have to cover that path.
   - Copy mode forks the documentation. Whether invariant ever reports drift between the original and its copy is undecided.
   - The all-at-once path is a large docs session. Its cost and its review lane (docs lane, chore lane) need placing in the methodology.
   - Depends on ADR-014 / IDEA_040 for the store option. The reuse-or-relocate offer can ship before the store does, with only repo locations.

   **Why now / why this tier:** every new adopter meets this on day one, and today the first experience is either silence (directory exists) or a starter template with no sense of what is missing. It also feeds the store adoption IDEA_040 and IDEA_041 are building. High value. Effort L: interactive init offers, a new assessment shared by three entry points, two adoption modes, and an incremental obligation wired into the docs gates. Tier 2 rather than 1 because of the size, and because it leans on ADR-014's store.

   **Related:** :need:`ADR-016 <DEC_ADR_016>` (the design, Proposed), IDEA_040 (home store; ``records.docs``), IDEA_041 (docs repositories; in-place docs may be Sphinx), ADR-014 (records in a store, D5 docs lock), IDEA_004 (uninstall, the other end of adoption), BUG_002 and BUG_064 (gates inapplicable to docs-only changes), cli.md ("Setup": ``init``, ``doctor``), manifest.md, overview.md ("Where things live at rest").

   **Design rulings (user, 2026-11-07, interview rounds 1 and 2 before the ADR):**

   1. **Incremental path.** A session touching a source area with no architecture doc owes that area's doc through a new rule. It warns under ``standard``, and config or the ``strict`` profile can raise it to block. A session is never unmergeable by default.
   2. **Comprehensive, deterministically.** Three checks: required sections, every source area named, links resolve. Each check, the section list, and how areas are derived (the adapter's source roots, globs, or a declared list) are settings. The defaults are the starter ``overview.md``'s shape.
   3. **Copy drift.** At copy time, record the original's hashes. ``doctor`` and ``docs assess`` report originals changed since then, naming the files. Never re-sync unless the user re-runs the adoption.
   4. **All at once.** ``init`` records a deliverable plan with one line per undocumented area. Each area is written and reviewed through the ``docs`` lane, so the cost stays visible and the work is resumable.
   5. **Formats.** Section and link reading go through a per-format reader: markdown now, and rST (Sphinx) alongside ADR-015's sphinx adapter. Any other format is refused for in-place mode with a reason; copy mode still works for it.
   6. **Config levels.** Every new key resolves at the user, store and repo levels, with provenance (ADR-014 D3).
   7. **Increments.**

      1. The assessment, ``invariant docs assess`` and the doctor row, all read-only.
      2. ``init``'s reuse-or-relocate and onboarding offers, with repo and store locations (the store through ADR-014's ``store init`` / ``link``).
      3. The incremental rule.
      4. In-place and copy adoption, with drift reporting.

   8. **Next step.** Draft the ADR from these rulings. Usage was nearly exhausted on 2026-11-07, so it was not drafted then.

.. idea:: invariant init runs an onboarding questionnaire that shows every default and lets the user configure it
   :id: IDEA_044
   :status: proposed
   :priority: high
   :effort: L
   :tier: 2
   :area: cli/main, core/manifest, hosts

   **Asked by the user, 2026-11-07:** "design an onboarding for invariant init. So we take user to a questionnaire, show the defaults, and user can give inputs and configure everything."

   **What:** an interactive onboarding for ``invariant init``. It walks the user through the configuration as a questionnaire: ecosystem and commands, profile, lane, coverage floor, agents, guidelines ruleset or checklist, docs location and onboarding (IDEA_043), records locations and store (ADR-014), and privacy scope. Each question shows the resolved default and its provenance, and the user accepts it or enters a value. The answers are written at the level the user picks (user, store or repo; ADR-014 D3).

   **Safe default:** a non-interactive ``init`` (``--dry-run``, ``--json``, ``--yes``, or no terminal) behaves exactly as today. The questionnaire is skipped, and the defaults it would have shown are printed.

   **Open questions for the design interview:** which questions are asked by default and which are behind an advanced step; whether the questionnaire can be re-run later (for example ``invariant configure``) to change answers; host-neutral rendering (terminal prompts first); and validation, where every answer goes through the same manifest validation as a hand-written value, refused at entry with the reason.

   **Related:** :need:`ADR-017 <DEC_ADR_017>` (the design, Accepted 2026-11-08; the rulings of the interview and of acceptance are recorded there), IDEA_043 (its docs offers become one step of this questionnaire), IDEA_040 / ADR-014 (levels, ``store init``), IDEA_041 / ADR-015 (commands derived from CI could pre-fill answers), IDEA_042.

.. idea:: Architecture and design live only in a strict-building Sphinx-needs project, in every managed project
   :id: IDEA_045
   :status: done
   :priority: high
   :effort: XL
   :tier: 1
   :area: domains/docs, adapters (the ADR-015 sphinx adapter), core/items, cli/main, core/rules

   **Asked by the user, 2026-11-08:** "I want the architecture of the projects with the documentation first rule that we are enforcing in the projects managed by invariant to be done on Sphinx needs. And this is a must. Also, the documentation must stay buildable. And invariant does not create or let Claude create design related documents in anywhere else out of the Sphinx needs documentation. For any projects, the reason behind is I want to leverage from the ID structure of Sphinx needs and having the more traceable documentation that we can remember our decisions in future." Also: "This has been already enforced on the heap project and worked really well." And: "all other invariants development or sessions must finish their jobs and wait for this decision to be implemented. This is very important here."

   **Problem:** today the docs-first rule only says that architecture docs exist and are updated. Where design lives, and in what shape, is left open. Decisions are scattered across Markdown ADR files, backlog item bodies, plans and agent reports. Nothing gives a decision a stable ID, nothing links it to the element it shapes, and nothing checks that the docs still build. A decision made months ago can only be found by searching. The Heap project already keeps its architecture as sphinx-needs (rST, typed element needs, typed links, items as needs) and it has worked well. The user wants that to be the rule for every project invariant manages.

   **What:** every invariant-managed project keeps its architecture and design as a buildable Sphinx project with sphinx-needs, and invariant refuses design content anywhere else. This is a rule, not an option. It amends ADR-016 (the Markdown starter, and docs offers that are "offered, never forced") for the docs format, and builds on ADR-015's sphinx adapter and the existing sphinx_needs items backend.

   **Rulings (user interview, three rounds, 2026-11-08; decided):**

   1.  Scope: every invariant-managed project, invariant itself included. A must, not a configurable option.
   2.  Source format: reStructuredText.
   3.  Buildable is a gate: a strict sphinx-build (``-W``, plus sphinx-needs ``needs_warnings``) runs on every change that touches the docs.
   4.  Existing projects without sphinx-needs docs (invariant, dang, and Heap's gaps) are owed a migration session. Until it lands, design content written elsewhere warns. After it lands, it blocks.
   5.  Need types in v1: decisions (each ADR and each of its D-rulings), architecture elements, requirements/specs, bugs, ideas, guideline rules.
   6.  "Design" means architectural and software design plus UI decisions (screens, flows, design-system choices), all as needs. Visuals and mockups may live in design tools, but only linked from a need, never as the record of a decision.
   7.  Refused homes for design content: standalone ADR files outside the Sphinx project (for example ``docs/adr/*.md``); plans and agent reports (drafts are allowed, but the session cannot merge until its decisions are written as needs); design text in backlog items (items keep problem and status, and rulings move to decision needs linked by ID). Memory files and external docs are not refused homes.
   8.  Need-type schema: an engine baseline (decision, requirement, element types, bug, idea, rule) with fixed prefixes the gates rely on, plus per-project extension types in configuration (like Heap's view/service/model types).
   9.  Traceability gate: the strict build plus configured required-link rules (for example, every decision links to an element it shapes, and every bug links to the element it affects).
   10. Diagrams: PlantUML and Mermaid are both allowed, chosen case by case.

   **Acceptance:**

   - ``invariant init`` on a new project writes a Sphinx + sphinx-needs rST docs project with the baseline need types, and a strict build of it passes. No Markdown architecture starter is offered.
   - A change that breaks the strict docs build (a Sphinx warning, a sphinx-needs warning, a dangling need link) cannot land.
   - A decision need with no link to an element it shapes, or a bug need with no link to the element it affects, fails the traceability gate with the rule named.
   - A session that writes design content to a refused home (a ``docs/adr/*.md`` file, a design ruling in a backlog item body, an undrafted plan or report decision) warns before its project's migration lands and blocks after it. A session holding draft decisions in a plan or report cannot merge until they exist as decision needs.
   - invariant itself is migrated: its ADR-001..ADR-017 and their D-rulings, its architecture docs, its ideas, bugs and guideline rules are needs in a strict-building Sphinx project. Its config reads ``docs.format: sphinx`` and ``items.backend: sphinx_needs``.
   - A project can declare extension need types in configuration (for example view/service/model) and the gates accept them next to the baseline.

   **Architecture sketch:**

   - A new ADR, amending ADR-016 (docs format becomes Sphinx/rST, mandatory) and building on ADR-015 (sphinx adapter) and ADR-012 (guideline rules become needs).
   - Docs domain: the baseline need-type schema with fixed prefixes, configured extension types, required-link rules, and the refused-homes check.
   - The sphinx adapter (ADR-015, not built yet): a strict build command as a gate on docs-touching changes.
   - The sphinx_needs items backend becomes load-bearing for every project: BUG_073 (history never persisted) and any BUG_006 residue must be closed first or as part of it.
   - init and the ADR-017 questionnaire: the docs-format question goes away (it is fixed), and the starter becomes a Sphinx project.
   - Migration: a per-project migration session (invariant, dang, and Heap's gaps: no decision/requirement/rule types, and a Makefile build without ``-W``), with the warn-then-block switch.

   **Reference implementation:** Heap's ``docs/conf.py`` (sphinx_needs + plantuml, rST, element types COMP\_/VIEW\_/SVC\_/MOD\_/UTIL\_/IF\_/DF\_, IDEA\_/BUG\_ as needs, typed links uses/contains/presents/persists_to, ADRs as rST pages under ``docs/architecture/adr``; ``items.backend: sphinx_needs``, ``docs.format: sphinx``).

   **Risks / open questions:**

   - Fixed prefixes for the baseline types versus projects that already use other prefixes (Heap uses COMP\_ and others; is the element baseline one type or several?). For the ADR design interview.
   - How the refused-homes check tells design text in a backlog item body apart from a problem statement. A mechanical check versus a judgement guideline.
   - Migrating invariant's 17 ADRs, Markdown architecture docs and about 160 Markdown items to rST needs is large. A converter may be needed, and BUG_073 must be fixed before items move.
   - The sphinx-build toolchain becomes a dependency of every managed project, including non-Python ones (dang is Flutter).
   - The interaction with ADR-014 stores (records outside the repository) and IDEA_043's reuse/relocate offers.

   **FREEZE — this item blocks all other open invariant work.** User ruling, 2026-11-08: every other invariant development item and session finishes its current job and waits until this is implemented. The live session 4b3af513 (ADR-017 increment 2) may finish its increment. Nothing new starts until this item is done. Blocks: all open IDEA\_ and BUG\_ items in this backlog, including IDEA_041, IDEA_043, IDEA_044 and IDEA_040.

   **Related:** :need:`ADR-018 <DEC_ADR_018>` (the design, accepted 2026-11-09; rulings 1 to 10 of 2026-11-08 and 11 to 19 of 2026-11-09 are recorded there, with the increment plan), IDEA_041 / :need:`ADR-015 <DEC_ADR_015>` (the sphinx adapter this builds on), IDEA_043 / :need:`ADR-016 <DEC_ADR_016>` (amended: Markdown starter and "offers never forced" for the docs format), IDEA_044 / :need:`ADR-017 <DEC_ADR_017>` (the docs-format question becomes fixed), IDEA_040 / :need:`ADR-014 <DEC_ADR_014>` (where the docs project and its needs live), :need:`ADR-012 <DEC_ADR_012>` (guideline rules become needs), BUG_006 and BUG_073 (sphinx_needs backend defects that become load-bearing).

   **Why now / why this tier:** the user ruled it a must for every project and froze all other invariant work until it lands. Highest value: every decision in every managed project gets a stable, linked, buildable home. The rubric alone would put an XL architectural item in Tier 3. It is Tier 1 on the user's explicit ruling.

   .. invariant-history:
      - from: proposed
        to: accepted
        reason: ADR-018 accepted 2026-11-09 (738a20a) records the design and its increment plan
        forced: false
      - from: accepted
        to: in_progress
        reason: ADR-018 increments 1 to 6 landed (46b27eb to 48a1eb3)
        forced: false
      - from: in_progress
        to: done
        reason: 'ADR-018 increment 7: invariant''s own docs are an enforced, strict-building sphinx-needs project; every acceptance bullet met; the freeze lifts (ruling 15). Increment 8 (documentation repositories, stores, Heap and dang) is scheduled in ADR-018''s increment table'
        forced: false

.. idea:: The dart adapter names failing tests and reads a dart test run's scope
   :id: IDEA_046
   :status: dropped
   :priority: low
   :effort: S
   :area: adapters/dart

   **Context:** ADR-019 D7 left three adapter questions at the base answer for ``dart`` and ``flutter``: ``failing_test_ids`` (the sweep files one ``suite:red`` for a red run instead of one key per test), ``test_scope_of`` (only the bare template is a full run; any extra token is "cannot tell" for ``sweep.no_full_run``), and ``expected_failures_are_strict`` (cannot tell).

   **Proposal:** read the reporter's "Failing tests:" list (``<file>: <test name>``) into selectors ``commands.test_one`` takes back, for example ``<file> --plain-name "<name>"``, and only when the template is known to accept that shape. Read ``dart test`` / ``flutter test`` narrowing arguments (a positional path, ``--name``/``-n``, ``--plain-name``/``-N``, ``--tags``/``-t``, ``--exclude-tags``/``-x``) as scoped, and known non-narrowing ones (``--reporter``, ``--coverage-path``, ``--coverage``, ``-j``) as leaving the run full.

   **Acceptance:**

   - A sweep over a red dart run files one key per failing test, each re-runnable alone through ``commands.test_one``.
   - ``sweep.no_full_run`` treats ``dart test --coverage-path=x`` as full and ``dart test test/a_test.dart`` as scoped; anything unread stays "cannot tell".

   **Risks / open questions:**

   - A test name holding quotes or regex characters must survive the shell and ``--plain-name`` exactly.
   - A project whose ``test_one`` runs a script taking package directories (not test files) cannot take a per-test selector; the answer must then be ``None``.

   **Why now / why this tier:** Low: only matters once a Dart project runs a sweep cadence. Filed so ADR-019 D7 is on record.

   **Related:** ADR-019, ADR-010 D5, IDEA_036.

   .. invariant-history:
      - from: proposed
        to: dropped
        reason: Folded wholly into IDEA_091 (duplicate-of), user ruling 2026-12-06
        forced: false

.. idea:: The dart adapter reads Dart for guideline checks, comment-only edits and workspace source areas
   :id: IDEA_047
   :status: dropped
   :priority: low
   :effort: M
   :area: adapters/dart

   **Context:** ADR-019 D7 built no lexical knowledge into the ``dart`` and ``flutter`` adapters beyond the declaration reader ``carries_executable_code`` uses. So on a ``.dart`` file a guideline ``pattern`` rule reading ``code``, ``comments`` or ``strings`` and a ``boundary`` rule cannot be answered, a comment-only ``.dart`` edit is still held to the coverage floor (no ``executable_text``), and ``source_areas`` is the base answer (top-level directories holding ``.dart``), which names ``test`` and ``tool`` as areas in a pub workspace.

   **Proposal:** a Dart region reader (line, doc and nestable block comments; single, double, triple and raw strings; ``${}`` interpolation as code) shared by ``lexical_mask`` and ``executable_text``; ``references`` from ``import``/``export``/``part`` URIs, resolving relative paths and ``package:<own package>/`` to ``lib/``; ``source_areas`` as the ``lib/src/*`` directories of the root package and of each workspace member.

   **Acceptance:**

   - A pattern rule with ``in: comments`` matches inside ``//`` and nested ``/* */`` comments in a ``.dart`` file and not the same text inside a string.
   - A comment-only ``.dart`` edit is set aside by ``coverage.meets_floor`` as comment-only.
   - A boundary rule forbidding ``lib/src/ui`` from importing ``lib/src/data`` reports a ``package:`` or relative import that crosses it.
   - ``source_areas`` of a pub workspace names each member's ``lib/src`` subdirectories and never ``test``.

   **Risks / open questions:**

   - ``${}`` nesting inside strings is the lexing trap; the reader must answer ``None`` rather than guess.
   - Conditional imports (``if (dart.library.io)``) name two targets; whether both count as references.

   **Why now / why this tier:** Low: matters once a Dart project writes guideline rules or hits a comment-only coverage block. Filed so ADR-019 D7 is on record.

   **Related:** ADR-019, ADR-012 D4, IDEA_038 (the same gap for node), BUG_114.

   .. invariant-history:
      - from: proposed
        to: dropped
        reason: Folded wholly into IDEA_091 (duplicate-of), user ruling 2026-12-06
        forced: false

.. idea:: An in-repo project can keep .claude/ machine-local and out of git
   :id: IDEA_048
   :status: dropped
   :priority: medium
   :effort: L
   :tier: 5
   :area: core/manifest, domains/session, cli (init, doctor), hosts/claude_code

   **Dropped 2026-11-10:** merged into :need:`IDEA_040 <IDEA_040>` by the user's direction. The store, now ``init``'s default home, keeps a project's configuration out of git, so no git-ignored ``.claude/`` mode is built (:need:`DEC_ADR_020_D6`). The body below is kept as filed.

   **Context:** An in-repo project must commit ``.claude/invariant.yaml``, and in practice the rest of ``.claude/`` with it. Some users want that directory kept local, out of git entirely, and invariant does not allow it. Every session runs in its own git worktree (``session isolate``), and a worktree holds only committed files. An untracked or git-ignored manifest is therefore absent there, and ``Manifest.locate`` finds no project. Some commands also refuse outright until the manifest is committed: ``docs assess --plan`` is refused "until the base carries the manifest: in an in-repo project, ``.claude/invariant.yaml`` committed at HEAD" (:need:`COMP_CMD_SETUP`).

   **Proposal:** a machine-local mode for ``.claude/``. It stays in the repository's main checkout, but git ignores it, and invariant treats the main checkout's copy as the project's config.

   - ``invariant init`` offers the mode and, when chosen, writes ``.claude/`` to ``.gitignore``. The default stays committed.
   - ``session isolate`` puts the main checkout's manifest and host assets (hook settings and scripts, rendered agents, memory) into each worktree, as a copy or a link (decided in design), so ``Manifest.locate`` and the host find them there.
   - Every check and reader that requires the manifest at HEAD, or reads it from the base branch, accepts the local manifest in this mode, and says that it did.
   - ``doctor`` reports the mode, and whether the worktrees' copies match the main checkout's.

   This is the light option beside :need:`IDEA_040 <IDEA_040>` and :need:`DEC_ADR_014`. ADR-014 takes a project's records out of the repository into a home store, found through the user-level ``repos:`` map (:need:`DEC_ADR_014_D2`, :need:`DEC_ADR_014_D3`), with the host wired from user level (:need:`DEC_ADR_014_D11`). Here there is no store: the files stay where they are today, and only git stops tracking them.

   **Acceptance:**

   - In a project initialised in local mode, ``git status`` in the main checkout shows nothing under ``.claude/``, and a session runs from start through isolate, gates, review and merge with nothing of ``.claude/`` committed on its branch or on the base.
   - Inside that session's worktree, ``invariant config show`` resolves the same values as in the main checkout, and the hooks fire there.
   - ``docs assess --plan`` and every other command that today requires the manifest committed at HEAD runs in local mode instead of refusing.
   - A gate that compares the manifest against the base branch (the baseline gate's base-copy reader, ``session merge``'s ``privacy.allow``) reads the local manifest in local mode, and its output says so.
   - ``doctor`` names the mode. After the main checkout's manifest is edited, it reports any live worktree whose copy no longer matches.
   - A project with a committed ``.claude/`` behaves exactly as today.

   **Architecture sketch:**

   - ``core/manifest`` (:need:`COMP_CORE_MANIFEST`, :need:`COMP_MANIFEST_FILE`): how the mode is declared, given that the manifest is the file being made local. Probably a ``.gitignore`` check, or a key that is legal only when the file is untracked.
   - ``domains/session`` (:need:`COMP_DOMAINS_SESSION`, :need:`COMP_CMD_SESSION`): ``isolate`` places the local files in the worktree.
   - ``core/rules`` (:need:`COMP_CORE_RULES`): the readers that take the manifest from the base branch.
   - ``cli`` setup (:need:`COMP_CMD_SETUP`): init's offer and ``.gitignore`` line, and doctor's row.
   - ``hosts/claude_code`` (:need:`COMP_HOSTS_CLAUDE_CODE`, :need:`COMP_HOSTS_ASSETS`): which host assets the worktree needs.

   **Risks / open questions:**

   - Copy or link. A symlink keeps one source of truth, but edits made in the worktree land in the main checkout before the merge, and a link to a path outside the worktree may meet the worktree-edit guards. A copy diverges silently. Doctor's drift row covers a copy, not a link.
   - Config changes lose review. A policy edit (a floor, an enforcement level, a ``privacy.allow`` entry) is never in a diff, so the review boundary and ``session merge`` have no base version to compare against. Decide whether local mode treats the main checkout's current copy as the base, and say in the merge output that it did.
   - No sharing: teammates and other machines each keep their own copy, so two clones of one repo can run under different policy. Record this as the accepted trade-off of the mode, and decide whether doctor warns on a repo with a remote.
   - Scope: all of ``.claude/``, or the manifest alone. Memory (``paths.memory``) and other declared stores may be wanted local or shared independently (:need:`BUG_072 <BUG_072>`, :need:`BUG_032 <BUG_032>`).
   - Whether this is a third record location in ADR-014 D1 (``repo`` / ``store`` / ``local``) or a separate decision. The design session settles it before code.

   **Why now / why this tier:** Medium value. It removes a hard adoption blocker for users who will not commit tool config, and it is far smaller than the home store. Effort L, because it crosses init, isolate, the base-branch readers, doctor and the host assets. Tier 5: distinctive but not on the frozen critical path, and IDEA_040 remains the route for repositories that must carry nothing at all.

   **Related:** :need:`IDEA_040 <IDEA_040>` and ADR-014 (the heavier route: records in a home store, nothing in the repo). :need:`BUG_116 <BUG_116>` (init's ``.gitignore`` line names the wrong state root; this idea writes another ``.gitignore`` line in the same code, so it should build on the fix). :need:`BUG_063 <BUG_063>` (``session merge`` reads ``privacy.allow`` from the manifest the merge replaces; same reader). :need:`BUG_032 <BUG_032>` and :need:`BUG_072 <BUG_072>` (exempt stores under isolation).

   .. invariant-history:
      - from: proposed
        to: dropped
        reason: 'Merged into IDEA_040 (2026-11-10, user''s direction): the store, init''s default home under ADR-020, keeps the configuration out of git (DEC_ADR_020_D6)'
        forced: false

.. idea:: INVARIANT_DISABLE and INVARIANT_PROFILE=loose loosen built-in rules with no record
   :id: IDEA_049
   :status: proposed
   :priority: low
   :effort: S
   :tier: 6
   :area: core/manifest, core/rules
   :affects: COMP_CORE_MANIFEST, COMP_CORE_RULES
   :decided_by: DEC_ADR_021, DEC_ADR_021_D6, DEC_ADR_001_D25

   **Context:** :need:`ADR-021 D6 <DEC_ADR_021_D6>` requires a recorded ruling under ``enforcement.rulings`` for any configured loosening of a built-in rule. The per-invocation environment routes, ``INVARIANT_DISABLE`` and ``INVARIANT_PROFILE=loose``, are judged outside it: ``validate()`` judges the configured levels without them, so either route still loosens a built-in with no ruling and no record. D6 left both as they are and filed ``INVARIANT_DISABLE`` as an idea; this is that idea.

   **Want:** a loosening that arrives through ``INVARIANT_DISABLE`` or ``INVARIANT_PROFILE=loose`` is recorded too, consistent with :need:`ADR-001 D25 <DEC_ADR_001_D25>` (every route past a gate is recorded) and :need:`ADR-021 D6 <DEC_ADR_021_D6>`. The design (what is recorded, when, and whether a missing ruling refuses or warns) is a decision for ``feature-architect``; this item carries none.

   **Acceptance:**

   - A run in which ``INVARIANT_DISABLE`` names a built-in rule leaves a record of that loosening that a later reader can find.
   - A run under ``INVARIANT_PROFILE=loose`` leaves a record of that loosening that a later reader can find.
   - The escape hatch keeps working when reached in a hurry: setting either variable does not make invariant refuse to load (the manifest's "Validation" contract, cited in D6).

   **Risks / open questions:**

   - D6 rejected judging the variables at load because an escape hatch would then be refused where it is needed most; the recording must not reintroduce that.
   - Whether a standing ruling in the manifest may cover a recurring environment loosening, or each use is its own record.

   **Why now / why this tier:** Low, tier 6: a consistency gap ADR-021 recorded on purpose; no one has asked for it yet. Filed so D6's carve-out is on record.

   **Related:** :need:`DEC_ADR_021` (D6), :need:`DEC_ADR_001_D25`, :need:`IDEA_003 <IDEA_003>` (stand-down, a recorded temporary route), :need:`BUG_050 <BUG_050>` (an override naming an unknown rule).

.. idea:: A project can guard its own steps against being re-levelled from the user level
   :id: IDEA_050
   :status: proposed
   :priority: low
   :effort: M
   :tier: 6
   :area: core/manifest, domains/steps
   :affects: COMP_CORE_MANIFEST, COMP_CORE_RULES
   :decided_by: DEC_ADR_021, DEC_ADR_021_D1

   **Context:** Under :need:`ADR-021 D1 <DEC_ADR_021_D1>` a project's ``steps`` resolve through the manifest's levels by name, the same as every other section. So a lower-priority level, such as the user-level (machine-wide) configuration, can set a step the project declared to ``warn`` or ``off``, and D1 makes re-levelling a step need no ruling. ADR-021's Consequences record this as a limit ("A lower level can re-level a step that a higher level declared") and say guarding against it is not asked for, and is filed; this is that item.

   **Want:** a project can guard its own declared steps against being loosened from a lower-priority level, so a step the project means stays at the project's level on every machine unless the project itself changes it. The design (how a guard is declared, and what a guarded step does when a lower level tries to loosen it) is a decision for ``feature-architect``; this item carries none.

   **Acceptance:**

   - A project declares a step and guards it; a user-level configuration that sets that step to ``warn`` or ``off`` does not lower it, and the user is told why.
   - An unguarded step keeps today's behaviour: the user level can still re-level it.
   - The project itself can still re-level its own guarded step.

   **Risks / open questions:**

   - How a guard sits with :need:`ADR-001 D25 <DEC_ADR_001_D25>` (the operator is the final authority): the user level is the operator's, so a guard may need its own recorded route past it rather than being absolute.
   - Whether the same guard should later extend to built-in rule levels a project raises, or stays steps-only.

   **Why now / why this tier:** Low, tier 6: a limit ADR-021 accepted knowingly; no project has hit it, and no one has asked for it yet.

   **Related:** :need:`DEC_ADR_021` (D1, Consequences), :need:`DEC_ADR_021_D6` (rulings for loosening built-ins, which does not cover steps).

.. idea:: item can change an existing entry's fields, recorded in its history
   :id: IDEA_051
   :status: done
   :priority: high
   :effort: M
   :tier: 1
   :area: domains/workitem, cli items, items backends
   :affects: COMP_DOMAINS_WORKITEM, COMP_CMD_ITEMS, COMP_ITEMS_SPHINX_NEEDS, COMP_ITEMS_MARKDOWN, COMP_ITEMS_JSON
   :decided_by: DEC_ADR_023

   **Problem:** ``invariant item`` has no way to change a field of an entry that already exists. Its subcommands are ``new``, ``list``, ``show``, ``transition``, ``residue`` and ``migrate``; status moves through ``transition`` and owed work through ``residue``, but ``affects``, ``severity``, ``priority``, ``batch``, ``tier``, ``effort``, ``area`` and ``decided_by`` are fixed at filing. A consuming project (Dang, 2026-11-15) needed to add a newly declared rule need to the ``affects`` of two open bugs. The only route was a hand edit of the backlog ``.rst``, and that project's own instructions allow backlog writes only through ``invariant item``, so the edit was blocked. The same gap hits this repository whenever a bug is re-batched, re-prioritised on a user ruling, or linked to a decision that did not exist when it was filed.

   **Want:** an ``invariant item`` command that sets, adds to and removes from an existing entry's fields, on every items backend, and records each change in the entry's history the way a transition is recorded. The requester's sketch was ``invariant item set <id> --field affects+=X`` / ``--field key=value``; the command's shape is a design decision for ``feature-architect``, and this item carries none.

   **Acceptance:**

   - On a ``sphinx_needs`` backlog, adding one value to an entry's ``affects`` leaves every other option, the body and the surrounding entries byte-identical, and the build still passes strictly.
   - Setting ``severity`` or ``priority`` on an entry changes that field only, and ``item show`` lists the change in the entry's history with the date and the reason given.
   - A field the backend or the item type does not allow, or a value that would fail the gates ``item new`` applies (for example an ``affects`` or ``decided_by`` naming no need), is refused and nothing is written.
   - ``id`` and ``status`` cannot be changed this way; the refusal names ``transition`` for status.
   - The same command works on the ``markdown`` and ``json`` backends.

   **Risks / open questions:**

   - History rows today record transitions; a field-change row is a new kind, and ``item.history_matches_status`` and the sphinx_needs history marker must read it without counting it as a status move.
   - Session isolation: the command writes the work-item store, so it must honour ``items.exempt`` the way ``new`` and ``transition`` do (see BUG_032).
   - Whether changing fields on a closed item is allowed.

   **Why now / why this tier:** Tier 1, high: every managed project that forbids hand edits of its backlog is stuck the first time a field must change, and the workaround breaks that project's own rule. Effort M: one domain method, one CLI subcommand, and a field writer in each of three backends.

   **Related:** BUG_065 (transition rewriting a multi-line entry, the same in-place write hazard), BUG_074 (``item new`` on a sectioned sphinx_needs backlog).

   .. invariant-history:
      - field: decided_by
        was: null
        now: DEC_ADR_023
        reason: the command's shape and the closed-item ruling are ADR-023
        date: '2026-11-16'
      - from: proposed
        to: accepted
        reason: built in session 02875571 (ADR-023)
        forced: false
      - from: accepted
        to: in_progress
        reason: built in session 02875571 (ADR-023)
        forced: false
      - from: in_progress
        to: done
        reason: item set built (ADR-023), compliance-reviewer to land
        forced: false
