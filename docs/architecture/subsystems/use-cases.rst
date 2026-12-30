The use cases
=============

.. sub:: The use cases
   :id: SUB_USE_CASES
   :part_of: SYS_INVARIANT
   :uses: SUB_ENGINE, SUB_ADAPTERS, SUB_SHIPPED_DATA

   ``src/invariant/domains/``: one module per lifecycle or set of effects (a
   session, a pipeline, the queue, the backlog, the documents). It never prints,
   never parses a command line and never talks to an agent host.

What the use cases call, each arrow with what it carries:

.. mermaid::

   graph TD
       subgraph domains["domains/ — the use cases"]
           SESSION[session]
           PIPELINE[pipeline]
           WORKITEM[workitem]
           MEMDOMAIN[memorystore]
           STATSDOMAIN[stats]
           SWEEPD["sweep (ADR-010)"]
           GDOM["guidelines (ADR-012 D12)"]
           DOCSD["docs (ADR-016 D1, D2; ADR-018 D4, D5)"]
           STEPSD["steps (ADR-021 D3, D4): run, record, debts"]
           QUEUED["queue (ADR-027 D2, D10): what may go on it"]
           RECCOMMIT["recordcommit: RecordCommitter, NoCommit (ADR-035 D3; ADR-036 D2)"]
           SIGNDOM["signing (ADR-037 D1, D2, D12, D13): RulingSigning, SignerEnrolment, SignerApproval, revocable"]
           OVERDOM["overturn (ADR-040 D9, inc 4): OverturnDomain, the FollowUp port"]
           DOCPAGESD["docpages (ADR-047 D4, D6, D7): a page added, text moved, a record cut"]
           DOCTHEMED["doctheme (ADR-047 D5): the look, as files a project may change"]
           LEFTPAGED["leftpage (ADR-047 D7): the page the items left"]
           PARTSD["parts (ADR-046 D2): parts as declared, vetted and looked up"]
           HEAVYRUND["heavyrun (ADR-046 D18): the program that has the turn, and its watcher"]
           LANDINGD["landing (ADR-046 D16, D17): the turn, the sync, what is owed again"]
           SHARINGD["sharing (ADR-046 D13, D15): the record, the guard, when each side is told"]
           TELLINGD["telling (ADR-046 D14): what each side is told, and in which words"]
           PATCHESD["patches (ADR-046 D14): ask, offer, apply, decline, withdraw"]
           LOOKSD["looks (ADR-046 D22): a task says its files"]
           QUESTD["questions (ADR-045 I8): the steps, Witness, AnswerChannel"]
           SETD["settings (ADR-045 I17): plan, apply, the Approval port"]
           SETPLACED["settingplaces: ProjectPlace, MacPlace"]
           CHECKWD["checkoutwrite (ADR-045 I19): files written and committed in a main checkout"]
           SETSIGNED["settingsigned: BySignature"]
           SETREADD["settingread: Standing"]
           MACSETD["macsettings: accepted.json"]
       end
       CBUILDS["core: builds"]
       CBLOCKED["core: blocked"]
       CROUTES["core: routes"]
       CDOCFMT["core: docformat"]
       CDOCLOCK["core: doclock"]
       CGUIDE["core: guidelines"]
       CLEVELS["core: levels"]
       CLINTS["core: lints"]
       CLTURN["core: landingturn"]
       CSHARE["core: sharing"]
       CMDCONV["core: mdconvert"]
       CMODELLINE["core: modelline"]
       CMOVEPROOF["core: moveproof"]
       CSUITES["core: suites"]
       CSET["core: settings and its parts"]
       CACCEPTED["core: accepted"]
       CINPLACE["core: inplace, textfile"]
       CRULINGS["core: rulings"]
       CSIGNSTORE["core: signingstore"]
       CHOME["core: home"]
       CQUESTION["core: questions, questiondraft"]
       CPICT["core: pictures"]
       CNEEDS["core: needs"]
       CNUMBERS["core: numbers"]
       CPARTS["core: parts"]
       CCOMMON["core: commonfiles"]
       CJOIN["core: joining"]
       CSUGGEST["core: suggestions"]
       CHEAVYTURN["core: heavyturn"]
       CPAGECHECK["core: pagecheck"]
       CPAGEMOVES["core: pagemoves"]
       CPAGES["core: pages"]
       CQUEUE["core: queue"]
       CRECORDCUT["core: recordcut"]
       CSIGNING["core: signing"]
       CSTEPS["core: steps"]
       CSTOREMIG["core: storemigrate"]
       CSWEEP["core: sweep"]
       CVERD["core: verdicts"]
       FSM["core: fsm"]
       GIT["core: git"]
       ITEMS["core: items"]
       MANIFEST["core: manifest"]
       MEMORY["core: memory"]
       PLAN["core: plan"]
       PRIVACY["core: privacy"]
       RULES["core: rules"]
       SCAFFOLD["data: scaffold/sphinx"]
       SPHINX["adapters: sphinx"]
       STATS["core: stats"]
       STORE["core: store"]
       adapters["None: adapters"]
       QUEUED -- "read_queue, editing: the record under its lock; rank_key, ranks_after: a session's entry by rank (ADR-031 inc 3)" --> CQUEUE
       QUEUED -- "get, machine: a work-item ref names an open item" --> WORKITEM
       QUEUED -- "vet_line: the ref and the brief, as a handoff note" --> SESSION
       QUEUED -- "RecordCommitter, NoCommit (ADR-036 D2)" --> RECCOMMIT
       WORKITEM -- "RecordCommitter, NoCommit: a write's commit (ADR-036 D2)" --> RECCOMMIT
       QUEUED -- "mirror, and a session's add by rank: every item, the mirror states, read in the main checkout (inc 5; ADR-031 inc 3)" --> WORKITEM
       QUEUED -- "mirror: live sessions naming an item, through an inert store (inc 5)" --> SESSION
       QUEUED -- "render_page, plan_page, PageRefused: the plan page, written under the queue's lock (ADR-032 inc 6)" --> CQUEUE
       QUEUED -- "rst_directives: the need ids the docs project declares (ADR-032 inc 6)" --> CDOCFMT
       QUEUED -- "types_of: the need directives (ADR-032 inc 6)" --> CNEEDS
       QUEUED -- "PrivacyScanner: the page's text (ADR-032 inc 6)" --> PRIVACY
       QUEUED -- "serving_session, carrier_problems, INCREMENT_RE (ADR-031 inc 7)" --> CQUEUE
       DOCSD -- "render_page, PLAN_PAGE: the starter's plan page (ADR-032 inc 6)" --> CQUEUE
       SIGNDOM -- "challenge, verify_assertion, SignedRecord (ADR-037 D5); Registration, the approval's challenge (ADR-037 D12)" --> CSIGNING
       OVERDOM -- "get: the session's state, history and landing" --> SESSION
       OVERDOM -- "current, history, machine_for, record_verdicts: the user's fail" --> PIPELINE
       OVERDOM -- "overturnable, overturn_record, follow-up title, body and brief" --> CVERD
       GDOM -- "the ruled entry's signed key (ADR-037 D4)" --> CGUIDE
       QUEUED -- "ModelLine: whether an entry's model needs the user's signature; forbidden_entry: one on the forbidden list refused (ADR-037 D22)" --> CMODELLINE
       QUEUED -- "Confirmation, RECORD_PREFIX: an entry's signed plan (ADR-037 D23)" --> CSIGNING
       QUEUED -- "declared, vet_reason: what an entry changes, or why nobody can say (ADR-046 D2)" --> PARTSD
       QUEUED -- "common_files, unless the CLI injects another (ADR-046 D3)" --> CCOMMON
       QUEUED -- "Common: the common files, as its caller gives them (ADR-046 D3)" --> CPARTS
       QUEUED -- "offers, join (ADR-046 D23)" --> CJOIN
       QUEUED -- "dismiss (BUG_287)" --> CSUGGEST
       PARTSD -- "check, overlap, Common (ADR-046 D1)" --> CPARTS
       PARTSD -- "vet_line: each part, as a brief" --> SESSION
       PIPELINE -- "Turn, Run, NoTurn: the turn a test, a coverage run and a build wait for (ADR-046 D18)" --> CHEAVYTURN
       SWEEPD -- "Turn, Run, NoTurn: one turn for each run (ADR-046 D18)" --> CHEAVYTURN
       PIPELINE -- "captured: a run that has the turn (ADR-046 D18)" --> HEAVYRUND
       HEAVYRUND -- "Holding: the mark and the open lock file" --> CHEAVYTURN
       LANDINGD -- "LandingTurn, Sign: take, look, give back, the merge's mark (ADR-046 D16)" --> CLTURN
       LANDINGD -- "get, by_worktree_containing, record_sync: what a session is, the account (ADR-046 D17)" --> SESSION
       LANDINGD -- "current, history, carry_verdicts (ADR-046 D17)" --> PIPELINE
       LANDINGD -- "replay (a WRITE), own_change, line_moves, changed_blobs, merge_base" --> GIT
       LANDINGD -- "Ground, cited_files" --> CVERD
       LANDINGD -- "digest_of: the content of a cited file" --> CGUIDE
       LANDINGD -- "common_file, same_name: where both changed the same lines (ADR-046 D16)" --> CPARTS
       LANDINGD -- "WAITING_REPORTS: the reports with which a session waits" --> CSHARE
       LANDINGD -- "evaluate: session.tested_as_landed" --> RULES
       SHARINGD -- "Sharing: every judgement over the record (ADR-046 D13)" --> CSHARE
       SHARINGD -- "read_queue, entry_named, taken_up: the entry a session took up, its parts and its place (ADR-046 D22)" --> CQUEUE
       SHARINGD -- "get, live: whether a session has landed, ended or waits" --> SESSION
       SHARINGD -- "changed_since: what a session by hand has changed (ADR-046 D9)" --> GIT
       SHARINGD -- "Common: the common files, as its caller gives them" --> CPARTS
       SHARINGD -- "lock, write, delete: sharing.json" --> STORE
       SHARINGD -- "Window: what a host can say of a window" --> LANDINGD
       SHARINGD -- "matters, unheard, to_type, line_of, own_words; heard, typed: what was told" --> TELLINGD
       TELLINGD -- "Sharing, Patch and its states, Task: what it reads, and notes as told" --> CSHARE
       PATCHESD -- "changing, look: the record under its lock (ADR-046 D14)" --> SHARINGD
       PATCHESD -- "the moves, who may make them" --> CSHARE
       PATCHESD -- "get, require, add_files; vet_line: the reason" --> SESSION
       PATCHESD -- "back_to_build, landing, last_run, runs_made: the pipelines of both sides (ADR-046 D14)" --> PIPELINE
       PATCHESD -- "patch_of, patch_touches, apply_patch (a WRITE), lines_added" --> GIT
       PATCHESD -- "PrivacyScanner: the lines a patch adds, on both sides" --> PRIVACY
       PATCHESD -- "check, names_a_place, same_name: the name of a file" --> CPARTS
       LOOKSD -- "say_started: the entry's parts, written under the queue's lock (ADR-046 D22)" --> QUEUED
       LOOKSD -- "changing: the holding, under its lock inside the queue's" --> SHARINGD
       LOOKSD -- "Answer and its kinds: what a look comes to" --> CSHARE
       LOOKSD -- "taken_up: the entry the session runs" --> CQUEUE
       LOOKSD -- "set_aside: the session of a task put back" --> SESSION
       PIPELINE -- "carried_over: under the record's lock (ADR-046 D17)" --> CVERD
       SESSION --> FSM
       PIPELINE -- "choices: ways_past, and the refusal of acknowledge (ADR-044 I1)" --> CBLOCKED
       PIPELINE -- "Step, the line that pushes through it (ADR-044 I1)" --> CROUTES
       SESSION -- "choices: ways_past (ADR-044 I2)" --> CBLOCKED
       SESSION -- "Step: a merge, a push, a move (ADR-044 I2)" --> CROUTES
       WORKITEM -- "choices: ways_past (ADR-044 I2)" --> CBLOCKED
       WORKITEM -- "Step: an item's move (ADR-044 I2)" --> CROUTES
       GDOM -- "Refusal: why a pass is refused (ADR-044 I1)" --> CROUTES
       PIPELINE --> FSM
       WORKITEM --> FSM
       SESSION -- "one lock per session record, across load and save (BUG_108)" --> STORE
       PIPELINE --> STORE
       SESSION --> RULES
       PIPELINE -- "evaluate, grant_outcomes, the family gate records kept at the landing; design_snapshot at the advance that begins the build (ADR-032 inc 3, BUG_169)" --> RULES
       PIPELINE -- "run_builds: arming, build_record (ADR-041 inc 1)" --> CBUILDS
       PIPELINE -- "run_lints: lint_record (ADR-041 inc 2)" --> CLINTS
       PIPELINE -- "run_lints: arming (ADR-041 inc 2)" --> CBUILDS
       PIPELINE -- "coverage_entry, last_tests, by_owner: a run kept and read by its ecosystem (ADR-045 I3)" --> CSUITES
       QUESTD -- "MOVES, taken; lacking, build: the rules it steps by" --> CQUESTION
       QUESTD -- "look: a photo sent" --> CPICT
       SETD -- "find, compare, locked, warning; COMMAND" --> CSET
       SETD -- "edited: the text with the change" --> CINPLACE
       SETD -- "SETTING_PREFIX, PROFILE_KEY: the rulings a change needs" --> CRULINGS
       SETD -- "Confirmation, Part, SignedRecord" --> CSIGNING
       SETD -- "RulingLog: the record first" --> CSIGNSTORE
       SETD --> SETPLACED
       SETPLACED -- "with_level: the configuration a text would make" --> MANIFEST
       SETPLACED -- "parse_user_config" --> CHOME
       SETPLACED -- "own_level, setting_log; the user's word beside a value" --> CRULINGS
       SETPLACED -- "Unaccepted: what stands unasked" --> CACCEPTED
       SETPLACED -- "whether it can be written, the commit" --> CHECKWD
       CHECKWD -- "under_way, dirty paths" --> GIT
       CHECKWD -- "the commit in the main checkout" --> RECCOMMIT
       SETSIGNED -- "Approval, by the passkey" --> SETD
       SETSIGNED -- "RulingSigning, Held" --> SIGNDOM
       SETREADD -- "in_words, value_of, signed_for, confirmed_for" --> CSET
       SETREADD --> CACCEPTED
       MACSETD --> CACCEPTED
       MACSETD --> SETPLACED
       WORKITEM --> ITEMS
       WORKITEM -- "take: a new item's number (ADR-046 D11)" --> CNUMBERS
       DOCSD -- "Kind, take, following: a new decision record's number (ADR-046 D11)" --> CNUMBERS
       WORKITEM -- "leave, widen, owed: the page the items leave (ADR-047 D7)" --> LEFTPAGED
       LEFTPAGED -- "widen_rule: a rule that watched it watches the new place too" --> CGUIDE
       LEFTPAGED -- "sections, need_blocks, render_signpost" --> CPAGES
       LEFTPAGED -- "load_ruleset, policy_relpath: the ruleset it widens" --> RULES
       LEFTPAGED -- "RstReader: the links of the page they left" --> CDOCFMT
       LEFTPAGED -- "INDEX_PAGE: the folder's own page" --> ITEMS
       LEFTPAGED -- "ITEM_ROLES: which needs are items" --> CNEEDS
       LEFTPAGED -- project_relative --> MANIFEST
       DOCPAGESD -- "plan_problems, parse_plan, expand, cut, compose, moved" --> CPAGEMOVES
       DOCPAGESD -- "split_record" --> CRECORDCUT
       DOCPAGESD -- "proof, before anything is written" --> CMOVEPROOF
       DOCPAGESD -- "limit_of, length, render_signpost, section_text" --> CPAGES
       DOCPAGESD -- "is_generated, alone_directives, RECORDS_DIR" --> CPAGECHECK
       DOCPAGESD -- "level_of, levels_of" --> CLEVELS
       DOCPAGESD -- "types_of, tree_files, prefixes_of" --> CNEEDS
       DOCPAGESD -- "widen_rule" --> CGUIDE
       DOCPAGESD -- "rst_directives, rst_increments: the needs and rows of a page" --> CDOCFMT
       DOCPAGESD -- "glob_matches, project_relative" --> MANIFEST
       DOCPAGESD -- "level_pattern, way_in_page, with_level_rows: the starter's own patterns" --> DOCSD
       DOCSD -- "write_theme, theme_paths, need_look: a new project's look" --> DOCTHEMED
       DOCSD -- "homes_of, any_length, levels_held, off_level: the assessment (ADR-047 D3)" --> CPAGECHECK
       DOCSD -- "levels_of: a page per level a starter has (ADR-047 D4)" --> CLEVELS
       DOCSD -- "limit_of, length" --> CPAGES
       DOCSD -- "slug: the name of a page for an area" --> CPAGEMOVES
       DOCTHEMED -- "DEFAULT_LEVELS: the colour that says the level" --> CLEVELS
       DOCTHEMED -- "srcdir_of" --> CNEEDS
       DOCTHEMED -- "DATA_DIR: where the look is shipped" --> MANIFEST
       DOCTHEMED -- "_theme/invariant" --> SCAFFOLD
       MEMDOMAIN --> MEMORY
       STATSDOMAIN --> STATS
       STATSDOMAIN --> STORE
       STATSDOMAIN --> SESSION
       STATSDOMAIN --> PIPELINE
       SESSION --> STATS
       SESSION --> PLAN
       SESSION --> PRIVACY
       PIPELINE --> STATS
       SWEEPD -- the run-and-read seam --> PIPELINE
       SWEEPD -- list and new --> WORKITEM
       SWEEPD --> CSWEEP
       SWEEPD --> STORE
       SWEEPD --> GIT
       SWEEPD --> PRIVACY
       SWEEPD -- "sweep_below_floor, removal_matrix (ADR-033 inc 4)" --> RULES
       SWEEPD --> adapters
       SESSION -- "repository_env: worktree add, worktree remove, branch -d, the branch listing (BUG_174); resolve_commit: the store's HEAD a session starts at, started_at_sha (BUG_142)" --> GIT
       SESSION -- "manifest_tracking: isolate copies a local manifest (ADR-020 D11)" --> MANIFEST
       WORKITEM --> GIT
       PIPELINE --> adapters
       DOCSD -- "plan_starter: the docs starter's templates (ADR-018 D11)" --> SCAFFOLD
       GDOM -- "render_checklist, split_managed, for show; ROLE_PHASES, phases_for, select, render_selected, for show by phase" --> CGUIDE
       GDOM -- plan_render, plan_baseline, ruleset_or_refuse, touched_paths, policy_relpath --> RULES
       GDOM -- plan_verdicts, read_standings --> RULES
       GDOM -- record_verdicts --> PIPELINE
       GDOM -- "add_exception, set_severity, replace_default, fill_defaults, default_standings: except, loosen, tighten and adopt (ADR-032 inc 2, ADR-045 I19)" --> CGUIDE
       DOCSD -- "fresh_defaults: the starter's ruleset and catalogue, the adopt writer's (ADR-032 D1, inc 2)" --> GDOM
       DOCSD -- "srcdir_of, docs_store_root, tree_digest, BuildRecord, read_record: the record it writes" --> CNEEDS
       DOCSD -- "diagnostics: one reading of a Sphinx run; conf_facts: a conf.py's extensions and needs_types directives" --> SPHINX
       PIPELINE -- "srcdir_of: the docs project a run's adapter skips" --> CNEEDS
       PIPELINE -- "tree_signature: the tree a coverage run measured, the gate receipt (ADR-026); the tree every test run ran over (ADR-032 inc 5)" --> GIT
       SWEEPD -- "srcdir_of: the docs project the sweep's adapter skips" --> CNEEDS
       DOCSD -- "headings, links: the reader for docs.format; detect_format; rst_directives, the element needs" --> CDOCFMT
       DOCSD -- "render_rule_needs, render_checklist: the starter's two generated pages; ruleset_location: where the starter's ruleset goes" --> CGUIDE
       DOCSD -- "convert_adr, convert_prose: pandoc's tree rewritten, pandoc handed in" --> CMDCONV
       WORKITEM -- "item migrate: srcdir_of, ITEMS_PAGE" --> CNEEDS
       WORKITEM -- "item migrate's bodies: item_body_converter, unconverted_in (ruling 20)" --> DOCSD
       SESSION -- "decisions_add: types_of, prefixes_of" --> CNEEDS
       SESSION -- "docs_lock, docs_unlock, docs_take_over, release_docs_lock: DocsLock, resolve_unit; docs_access, docs_read_lease, docs_heartbeat, docs_notice: read_config, classify, then grant_free, touch (inc 4b)" --> CDOCLOCK
       WORKITEM -- "items.decisions_linked before an item write" --> RULES
       DOCSD -- "docs.assess, docs.adopt, ADOPT_MODES, path_for, project_relative, glob_matches" --> MANIFEST
       DOCSD -- source_areas --> adapters
       DOCSD -- tracked_files --> GIT
       SESSION -- "write_marker, clear_marker" --> CSTOREMIG
       STEPSD -- "declared, due, the record's shape" --> CSTEPS
       STEPSD -- "run_command: the step's timeout and environment" --> PIPELINE
       STEPSD --> STORE
       STEPSD -- tree_signature --> GIT
       SESSION -- "run_due: session.before_merge, session.before_teardown; run_after_merge" --> STEPSD
       PIPELINE -. "run_due: pipeline.enter.&lt;state&gt;, imported at call time" .-> STEPSD

Two arrows are still missing from this diagram and are **not** drawn here
because drawing them would assert something this document has not decided:
``claude_code`` imports ``ambiguity_message`` from ``domains/session`` and
``NO_PIPELINE`` / ``VIA_ACTOR`` from ``domains/pipeline``. Both are downward, and
both sit against the sentence "``hosts/`` … reach the engine only through the
CLI". Whether that sentence means "no ``domains/`` import at all" or "no driving
of the engine" is a question for whoever answers it, not for a diagram edit
made in passing.

``domains/``
------------

Each domain binds a state machine to a store and exposes the operations that
advance it. They are the only place where "what a session is" is encoded.
