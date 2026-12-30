The engine
==========

.. sub:: The engine
   :id: SUB_ENGINE
   :part_of: SYS_INVARIANT
   :uses: SUB_ADAPTERS, SUB_SHIPPED_DATA

   ``src/invariant/core/``: the models, the settings, the rules and the pure
   functions they rest on. It knows no agent host, no command line and no oracle.
   What it asks of an ecosystem it asks of an adapter; those calls are recorded
   in the guidelines baseline and only shrink.

What the engine's modules call, each arrow with what it carries. There are three drawings, by who
calls: each arrow stands in one of them, and a module in every one it has an arrow in.

The rules, the house rules and the ways past a block
----------------------------------------------------

What a rule asks, how the house rules are judged, and who is asked which ways past a block are open.

.. mermaid::

   graph TD
       subgraph core["core/ — host-agnostic engine"]
           MANIFEST[manifest]
           RULES[rules]
           PRIVACY[privacy]
           GIT[git]
           CSHELL["shell (ADR-025 D2): lex, git_options, working_directories, commands, program_of, program_lines"]
           CKILLS["kills (ADR-042 D13): machine_wide, WideKill"]
           CSWEEP["sweep (ADR-010)"]
           CONF["conformance (ADR-012 D11)"]
           CGUIDE["guidelines (ADR-012 D3)"]
           CFIND["findings (ADR-012 D4, A3.3)"]
           CVERD["verdicts (ADR-012 D5, A4.1 to A4.7)"]
           CHOME["home (ADR-014 D3)"]
           CSTORES["stores (ADR-014 D2)"]
           CDOCLOCK["doclock (ADR-014 D5, inc 4a, 4b)"]
           CSCAN["storescan (ADR-014 D8, inc 6)"]
           CDOCFMT["docformat (ADR-016 D1): markdown, rst"]
           CNEEDS["needs (ADR-018 D2, D3, D5, D6)"]
           CSTEPS["steps (ADR-021 D1 to D4): declarations, the record"]
           CRULINGS["rulings (ADR-021 D6 to D8): loosenings, the in-place write"]
           CQUEUE["queue (ADR-027 D2, D10): the record, its edits"]
           CSIGNING["signing (ADR-037 D5): Confirmation, the digest, the challenge, the CBOR and WebAuthn checks"]
           CSIGNSTORE["signingstore (ADR-037 D8): SigningHome, RulingLog"]
           CMODELLINE["modelline (ADR-037 D22): ModelLine, the model ladder and the minimum"]
           CBUILDS["builds (ADR-041 D1): Arming, the build record, BuildAnswer"]
           CLINTS["lints (ADR-041 D5): the lint record, LintAnswer"]
           CLEVELS["levels (ADR-047 D1): Level, the eight, what a setting may say"]
           CPAGES["pages (ADR-047 D2, D7): length, sections, packing, signposts"]
           CPAGECHECK["pagecheck (ADR-047 D2, D3): DocsHomes, which pages the limit and the levels look at"]
           CHEAVYCMD["heavycommands (ADR-046 D18): whether a call starts the project's own"]
           CSHARE["sharing (ADR-046 D13, D15): who holds a file, who lands after whom, the moves of a patch"]
           CSUITES["suites (ADR-045 I3): whose a file and a run are"]
           CSETPROOF["settings_landing, settings_edit, settings_lines (ADR-045 I17)"]
           CACCEPTED["accepted: the Mac's own file, last accepted (ADR-045 I17)"]
           CQUESTION["questions: the record, its states (ADR-045 I8)"]
           CDIALOGS["dialogs: a question in a host's own dialog (BUG_236)"]
           CQSTORE["questionstore: where questions are kept (ADR-045 I8)"]
           CROUTES["routes (ADR-044 D1): the ways past a block, Returns, Case, Choices"]
           CBLOCKED["blocked (ADR-044 D12): what stopped, as cases"]
           CYAMLREAD["yamlread: what a YAML text says, by the fast parser where it is certain (ADR-050 D8)"]
           CKEPT["kept: by the text, by the stamp (ADR-050 D7)"]
           CONELOOK["onelook: a question once in a look (ADR-050 D9)"]
       end
       CONFDATA["data: conformance/*/"]
       DOCSD["domains: docs"]
       PROF["data: profiles/*.yaml"]
       adapters["None: adapters"]
       CBLOCKED -- "Case, choices" --> CROUTES
       CBLOCKED -- "Evaluated, Verdict.stopped, a rule's title and returns; guideline_override_refusal, check_override_refusal, KnownList, load_ruleset" --> RULES
       CBLOCKED -- "check_lowering_refusal (ADR-044 I2)" --> CRULINGS
       CBLOCKED -- "returns_of; exception_refusal, lowering_refusal, removal_refusal" --> CGUIDE
       CBLOCKED -- "load_user_config, signers_of: who can sign" --> CHOME
       RULES -- "Stopped, Against, Place, Refusal: what stopped, and why a pass is refused (ADR-044 I1)" --> CROUTES
       CGUIDE -- "Returns, Refusal (ADR-044 D3, D4)" --> CROUTES
       CVERD -- "Stopped, Against; the spelling of a way's command (ADR-044 I1)" --> CROUTES
       CFIND -- "the spelling of a way's command" --> CROUTES
       RULES -- "session.shared_file_asked, session.patches_settled, session.parts_declared: read_settled (ADR-046 D13, D14, D22)" --> CSHARE
       RULES -- "changed_since: what a session really changed (ADR-046 D13)" --> GIT
       RULES -- "docs.plan_current: plan_page, read_queue, page_standing (ADR-032 inc 6)" --> CQUEUE
       RULES -- "session.brief_accounted, docs.increments_carried: serving_session, carrier_problems, read_queue (ADR-031 inc 7)" --> CQUEUE
       RULES -- "guidelines.user_rules_ruled: read_record, verify_record, each signed ruling the change adds (ADR-037 inc 2)" --> CSIGNING
       RULES -- "forbidden_entry: ADR-030 D3's one match of a model with configured text" --> CMODELLINE
       RULES -- "guidelines.user_rules_ruled: LOG_NAME, RulingLog.records; config.rulings_by_user: LOG_NAME, the log refused (ADR-037 inc 2)" --> CSIGNSTORE
       RULES -- "guidelines.user_rules_ruled: load_user_config, signers_of, only when a signed ruling is new (ADR-037 inc 2)" --> CHOME
       RULES -- "build.passes: arming, build_answer (ADR-041 inc 1)" --> CBUILDS
       RULES -- "lint.clean: lint_answer (ADR-041 inc 2)" --> CLINTS
       RULES -- "lint.clean: arming, unarmed_reason (ADR-041 inc 2)" --> CBUILDS
       RULES -- "docs.page_size, docs.page_level: homes_of, any_length, levels_owed, off_level (ADR-047 D2)" --> CPAGECHECK
       RULES -- "limit_of, length; is_signpost: a signpost describes nothing (ADR-047 D2, D6)" --> CPAGES
       RULES -- "levels_of: the project's levels (ADR-047 D1)" --> CLEVELS
       CGUIDE -- "pack, length: the generated pages by section (ADR-047 D8)" --> CPAGES
       RULES -- "the last sweep and its age; owed_legs (ADR-041 inc 3)" --> CSWEEP
       RULES --> PROF
       RULES --> PRIVACY
       RULES --> MANIFEST
       RULES --> adapters
       RULES --> GIT
       RULES -- "lex, git_options: the commit route of privacy.clean" --> CSHELL
       RULES -- "session.no_machine_wide_kill: machine_wide (ADR-042 D13)" --> CKILLS
       RULES -- "session.heavy_run_in_turn: OwnCommand, started (ADR-046 D18)" --> CHEAVYCMD
       RULES -- "privacy.clean: a store path's screen, screen_now, screen_staged, scan_staged, relaxation; a store commit's message, with the rule context's attribution trailers" --> CSCAN
       RULES -. "store_root_of: the store a path lies in, imported at call time" .-> CSTORES
       CONF -- get_rule --> RULES
       CONF -- PREDICATES and the standing names --> CVERD
       CONF --> CONFDATA
       RULES -- load, the render plan, the ruleset and drift gates, parse_baseline, definition_of; phases_for, select, and the TurnIndex, EditAdvisory and EditGuidelines it answers; ruleset_location, for the paths its fixes offer --> CGUIDE
       CGUIDE -- project_relative, glob_matches --> MANIFEST
       RULES -- evaluate, with the bytes, masks, references, the change's history and the fitness runs as callables; ratchet, growth; na_answer, for the verdict plan; fitness_answer over test_runs (ADR-032 inc 5) --> CFIND
       CFIND -- Guideline and NaCondition, the ruleset model it evaluates; BaselineEntry; matches, meets, path_exception --> CGUIDE
       CFIND -- project_relative --> MANIFEST
       RULES -- "guidelines.user_rules_ruled: unruled_changes against the base's copy (ADR-032 inc 2); rulings_in, plan_holds_ruling (ADR-037 inc 2)" --> CGUIDE
       RULES -- plan_verdicts asks parse_submission and check_all, read_standings asks standings and unowed, every read handed in as Facts; overturn_in_force, for an override's refusal and its grants (BUG_203) --> CVERD
       CVERD -- NaAnswer --> CFIND
       CVERD -- Guideline, Ruleset, digest_of, meets --> CGUIDE
       CVERD -- project_relative --> MANIFEST
       RULES -- "docs.builds_strict, docs.needs_traceable: srcdir_of, tree_digest, read_record, load_needs_json, check, by_setting, sample, advise" --> CNEEDS
       RULES -. "docs.assessment, docs.area_documented, imported at call time" .-> DOCSD
       RULES -- "docs.design_home, items.decisions_linked, docs.decisions_recorded: prefixes_of, cited_ids, latest_record" --> CNEEDS
       RULES -- "design_snapshot, docs.ahead_of_code: types_of, directives_of, the decision role's directives (ADR-032 inc 3)" --> CNEEDS
       RULES -- "design_snapshot: rst_directives, whether a page holds a decision need (ADR-032 inc 3)" --> CDOCFMT
       RULES -- "docs.increments_carried: rst_increments, an accepted record's Increments rows (ADR-031 inc 7)" --> CDOCFMT
       RULES -. "docs_folder: the guidelines gates' fixes name the docs project's guidelines folder, imported at call time" .-> CNEEDS
       RULES -- "store.docs_lock_held: read_config, classify; DocsLock.standing on a governed path only (ADR-014 D5, inc 4b); the store leg: read_config, in_unit; store.docs_lock_released: DocsLock.outcome (D9, inc 4c-1); data_paths, a store path never exempt but under a data record (inc 4c-2)" --> CDOCLOCK
       CGUIDE -- "id_stem, is_need_id: rule need ids and decided_by" --> CNEEDS
       RULES -- "step.&lt;name&gt;: declared, runs, matching_run, tree_of" --> CSTEPS
       RULES -- "coverage_by_ecosystem, last_tests, by_owner, asked: whose evidence judges a file (ADR-045 I3)" --> CSUITES
       RULES -- "questions.settled: settled, standing (ADR-045 I8)" --> CQUESTION
       RULES -- "questions.settled: question_store (ADR-045 I8)" --> CQSTORE
       RULES -- "questions.filed: filed, standing (BUG_236)" --> CDIALOGS
       CDIALOGS -- "Question, its states" --> CQUESTION
       RULES -- "config.rulings_by_user: is_config_file, changed_rulings; changed_ruled over the ruleset and catalogue (ADR-032 inc 2); is_user_config, changed_signing (ADR-037 inc 2)" --> CRULINGS
       RULES -- "config.changes_signed, config.rulings_by_user: Landing, judged; refused (ADR-045 I17)" --> CSETPROOF
       RULES -- "FILE: the list no edit writes" --> CACCEPTED

The configuration, the stores and what is signed
------------------------------------------------

Where a project's settings and records come from, who may change them, and what holds a signature.

.. mermaid::

   graph TD
       subgraph core["core/ — host-agnostic engine"]
           STORE[store]
           MANIFEST[manifest]
           PRIVACY[privacy]
           GIT[git]
           CAGENTS["agents (ADR-012 D8, D9, A6.2, A6.3, A7.1)"]
           CHOME["home (ADR-014 D3)"]
           CIDENT["identity (ADR-014 D4)"]
           CSTORES["stores (ADR-014 D2)"]
           CDOCLOCK["doclock (ADR-014 D5, inc 4a, 4b)"]
           CSYNC["storesync (ADR-014 D7, inc 5a; the push, D8)"]
           CSCAN["storescan (ADR-014 D8, inc 6)"]
           CSTOREMIG["storemigrate (ADR-014 D12, inc 7a, 7b): plans, history, marker"]
           CNEEDS["needs (ADR-018 D2, D3, D5, D6)"]
           CQUEST["questionnaire (ADR-017 D1, D2)"]
           CSTEPS["steps (ADR-021 D1 to D4): declarations, the record"]
           CRULINGS["rulings (ADR-021 D6 to D8): loosenings, the in-place write"]
           CQUEUE["queue (ADR-027 D2, D10): the record, its edits"]
           CSIGNING["signing (ADR-037 D5): Confirmation, the digest, the challenge, the CBOR and WebAuthn checks"]
           CSIGNSTORE["signingstore (ADR-037 D8): SigningHome, RulingLog"]
           CMODELLINE["modelline (ADR-037 D22): ModelLine, the model ladder and the minimum"]
           CBUILDS["builds (ADR-041 D1): Arming, the build record, BuildAnswer"]
           CLINTS["lints (ADR-041 D5): the lint record, LintAnswer"]
           CLEVELS["levels (ADR-047 D1): Level, the eight, what a setting may say"]
           CPAGES["pages (ADR-047 D2, D7): length, sections, packing, signposts"]
           CPARTS["parts (ADR-046 D1): a part, and whether two lists meet"]
           CSET["settings: find, compare, locked, warning, in_words (ADR-045 I16)"]
           CSETPARTS["settings_catalogue, _orders, _words, _values (ADR-045 I16, I17)"]
           CSETWALK["settings_walk, settings_signed (ADR-045 I17)"]
           CSETPROOF["settings_landing, settings_edit, settings_lines (ADR-045 I17)"]
           CACCEPTED["accepted: the Mac's own file, last accepted (ADR-045 I17)"]
           CINPLACE["inplace, textfile: one key of a text (ADR-045 I17)"]
           CROUTES["routes (ADR-044 D1): the ways past a block, Returns, Case, Choices"]
       end
       AGENTS["data: agents/*.md"]
       SCAT["data: settings/catalogue.yaml"]
       QCAT["data: questionnaire/catalogue.yaml"]
       adapters["None: adapters"]
       MANIFEST -- "the spelling of a way's command" --> CROUTES
       CRULINGS -- "the spelling of a way's command" --> CROUTES
       CSTORES -- "commit_changed: commit_paths, a WRITE in a store's main checkout (ADR-035 D6, inc 2; ADR-036 D2)" --> GIT
       MANIFEST -- "check, covers: oracle.chain.common_files at load (ADR-046 D3)" --> CPARTS
       CDOCLOCK -. "plan_page: the queue's data paths, imported at call time (ADR-032 inc 6)" .-> CQUEUE
       CSIGNSTORE -- "Confirmation, SignedRecord: what a request and a record hold" --> CSIGNING
       CSIGNSTORE -- "JsonStore: owner-only files under locks/signing.lock" --> STORE
       CSIGNSTORE -- "invariant_home: <home>/signing/" --> CHOME
       CBUILDS -- "set_by_configuration, command_key, declared_ecosystems" --> MANIFEST
       CLINTS -- "over_tree: a run over the tree in hand" --> CBUILDS
       MANIFEST -. "a scheduled build.passes: arming, at call time (ADR-041 inc 3)" .-> CBUILDS
       MANIFEST -- "level_problems: docs.levels at load (ADR-047 D1)" --> CLEVELS
       MANIFEST -- "DEFAULT_LIMIT: docs.pages.max_lines (ADR-047 D2)" --> CPAGES
       MANIFEST --> GIT
       MANIFEST -- "safe_load: what a settings file says (ADR-050 D8)" --> CYAMLREAD["yamlread (ADR-050 D8)"]
       CYAMLREAD -- "Kept: a text read before" --> CKEPT["kept (ADR-050 D7)"]
       CKEPT -- "InertStore: KeptStore's contract" --> STORE
       GIT -- "once: where a folder belongs" --> CONELOOK["onelook (ADR-050 D9)"]
       MANIFEST -- "load_user_config: the user level, 5a" --> CHOME
       CIDENT -- "set_local_config: writes invariant.id" --> GIT
       MANIFEST -- "locate: read_pointer, find_store, store_levels; an in-repo data store (ADR-035 D5): find_store by identity, store_levels, StoreAbsent" --> CSTORES
       MANIFEST -- "repo_identity" --> CIDENT
       CSTORES -- "the user level, repos:; the home's stores/" --> CHOME
       CSTORES -- "repo_identity, ensure the local ID" --> CIDENT
       CSTORES -- "init_repository: a new store" --> GIT
       CSYNC -- "fetch, fast_forward, rebase, push (WRITES); ahead_behind, diff_names, diff_text, dirty_paths, merge_base" --> GIT
       CSYNC -- "push: outgoing, scan_commits with the trailers handed in, relaxation" --> CSCAN
       CSYNC -- "AttributionTrailer, the type of what push is handed (ADR-024 D5)" --> PRIVACY
       CSCAN -- "PrivacyScanner, scan_message with the trailers handed in, parse_allow; AttributionTrailer" --> PRIVACY
       CSCAN -- "commits_to_publish, commit_paths, commit_message, exists_at, blob_at, staged_files, staged_blob, remotes, common_dir, local_config_value; set_local_config (a WRITE)" --> GIT
       CSCAN -- "STORE_MANIFEST" --> CSTORES
       MANIFEST -. "check_store_key: privacy.store at load, imported at call time" .-> CSCAN
       CSYNC -- "read_store_manifest: what a clone declares" --> CSTORES
       CSYNC -- "normalise_origin: the url form of a clone's name" --> CIDENT
       MANIFEST -. "SYNC_DEFAULTS, validate: a store project's sync block, imported at call time" .-> CSYNC
       MANIFEST -- DEFAULT_PATTERNS, parse_allow --> PRIVACY
       PRIVACY -. project_relative, glob_matches, imported at call time .-> MANIFEST
       MANIFEST --> adapters
       CAGENTS -- the neutral format it parses --> AGENTS
       MANIFEST -- "TIERS: the vocabulary agents.tiers, host.tier_map and host.tier_effort are checked against" --> CAGENTS
       MANIFEST -. "type_problems, link_rule_problems, resolve_srcdir: the docs.needs load check, imported at call time" .-> CNEEDS
       CDOCLOCK -- "JsonStore.locked: the lease record in the store's git dir" --> STORE
       CDOCLOCK -- "common_dir (only when the disk read cannot answer), resolve_commit, diff_names, dirty_paths" --> GIT
       CDOCLOCK -- "common_dir_of: the store's git dir read from disk, no subprocess (inc 4b)" --> CIDENT
       CSTORES -- "parse_docs_lock: store.docs_lock refused at load" --> CDOCLOCK
       CDOCLOCK -. "glob_matches, RECORD_PATH_KEYS, imported at call time" .-> MANIFEST
       CSTOREMIG -- "fast_export, fast_import, fast_forward, delete_ref, commit_only (force for the wiring), init_repository, reset_soft, restore_paths (WRITES); files_under, changed_under, exists_at, is_ignored, is_ancestor, current_branch" --> GIT
       CSTOREMIG -- "plan_store_path, lists, read_store_manifest, repo_name, StoreLink, holds_comments; commit_paths: the carry's commit (ADR-035 inc 4)" --> CSTORES
       CSTOREMIG -. "parse, queue_digest, PLAN_PAGE: the carry's check, imported at call time (ADR-035 inc 4)" .-> CQUEUE
       CSTOREMIG -- "standing: fetch and compare, moving nothing; settings" --> CSYNC
       CSTOREMIG -- "the lease record, read for a held unit" --> CDOCLOCK
       CSTOREMIG -- "repo_identity, new_local_id, write_local_id" --> CIDENT
       CSTOREMIG -- "load_user_config: the link already written" --> CHOME
       CSTOREMIG -. "RECORD_PATH_KEYS, manifest_tracking, from_raw, _overlaid; srcdir_of, imported at call time" .-> MANIFEST
       MANIFEST -. "marker_note: a store that does not list the repo mid-move, imported at call time" .-> CSTOREMIG
       MANIFEST -. "validate: overridden, the questionnaire block at load (ADR-017 D11), imported at call time" .-> CQUEST
       CHOME -. "StoreWrite, holds_comments: at call time" .-> CSTORES
       CQUEST --> QCAT
       CQUEST -- "levels, get, source_of, profile_names, DEFAULTS, RECORD_LOCATIONS" --> MANIFEST
       CQUEST -- "PROJECT_SPECIFIC: what the user level refuses" --> CHOME
       CQUEST -- "POINTER_KEYS: what a pointer holds; without: a key removed" --> CSTORES
       CQUEST -- "PATTERNS: privacy_patterns choices" --> PRIVACY
       CQUEST -- "available: ecosystems choices" --> adapters
       MANIFEST -. "validate, rule_level: the steps section, imported at call time" .-> CSTEPS
       CSTEPS -- "tree_signature, main_checkout, toplevel" --> GIT
       MANIFEST -. "validate: judge, imported at call time" .-> CRULINGS
       CRULINGS -- "Level, _load_profile, profile_names, location, configured" --> MANIFEST
       CRULINGS -- "user_config_path" --> CHOME
       CRULINGS -- "STORE_MANIFEST" --> CSTORES
       CRULINGS -- "edited, Put; read_exact, write_exact: a ruling written in place (ADR-045 I17)" --> CINPLACE
       CRULINGS -. "LOG_NAME: setting_log, imported at call time (ADR-045 I17)" .-> CSIGNSTORE
       CSET --> CSETPARTS
       CSETPARTS -- "the entries" --> SCAT
       CSETPARTS -- "weaker, profile_weaker: how strong a level is" --> CRULINGS
       CSETPARTS -- "ModelLine: the model ladder; forbidden_entry" --> CMODELLINE
       CSETPARTS -- "DATA_DIR, DEFAULTS, profile_names" --> MANIFEST
       CSETPARTS -- "TIERS" --> CAGENTS
       CSETWALK -- "compare, locked" --> CSET
       CSETWALK -- "SignedRecord, own_part, verify_record" --> CSIGNING
       CACCEPTED -- "compare, warning" --> CSET
       CSETPROOF -- "locked, signed_for, confirmed_for" --> CSETWALK
       CSETPROOF -- "find, in_words" --> CSET
       CSETPROOF -- "typed: a value as the command takes it" --> CSETPARTS
       CSETPROOF -- "own_level, own_raw, setting_log, loosenings" --> CRULINGS
       CSETPROOF -- "over, from_raw: both sides resolved" --> MANIFEST
       CSETPROOF -- "signers_of, parse_user_config" --> CHOME
       CSETPROOF -- "Commit, main_checkout, file_at" --> GIT

The work, its pages and its questions
-------------------------------------

The queue, tasks beside each other, the items, the pages of the documents, a question to the user, and what reads a shell command.

.. mermaid::

   graph TD
       subgraph core["core/ — host-agnostic engine"]
           FSM[fsm]
           STORE[store]
           MANIFEST[manifest]
           RULES[rules]
           ITEMS[items]
           MEMORY[memory]
           STATS[stats]
           GIT[git]
           CSHELL["shell (ADR-025 D2): lex, git_options, working_directories, commands, program_of, program_lines"]
           CKILLS["kills (ADR-042 D13): machine_wide, WideKill"]
           PLAN[plan]
           CSWEEP["sweep (ADR-010)"]
           CGUIDE["guidelines (ADR-012 D3)"]
           CHOME["home (ADR-014 D3)"]
           CDOCLOCK["doclock (ADR-014 D5, inc 4a, 4b)"]
           CDOCFMT["docformat (ADR-016 D1): markdown, rst"]
           CNEEDS["needs (ADR-018 D2, D3, D5, D6)"]
           CMDCONV["mdconvert (ADR-018 D14)"]
           CQUEUE["queue (ADR-027 D2, D10): the record, its edits"]
           CSIGNING["signing (ADR-037 D5): Confirmation, the digest, the challenge, the CBOR and WebAuthn checks"]
           CSIGNSTORE["signingstore (ADR-037 D8): SigningHome, RulingLog"]
           CPYDEPS["pydeps (ADR-007 D20): the probe, the requirement reader, DependencyCheck"]
           CLEVELS["levels (ADR-047 D1): Level, the eight, what a setting may say"]
           CPAGES["pages (ADR-047 D2, D7): length, sections, packing, signposts"]
           CPAGECHECK["pagecheck (ADR-047 D2, D3): DocsHomes, which pages the limit and the levels look at"]
           CPAGEMOVES["pagemoves (ADR-047 D6): the plan, the cut, the new pages"]
           CRECORDCUT["recordcut (ADR-047 D7): the plan of a long record"]
           CMOVEPROOF["moveproof (ADR-047 D6): nothing was lost"]
           CNUMBERS["numbers (ADR-046 D11): the last number given of each kind"]
           CPARTS["parts (ADR-046 D1): a part, and whether two lists meet"]
           CJOIN["joining (ADR-046 D23): which entries could be one session"]
           CSUGGEST["suggestions (BUG_287): until when one is put off, who waits for it, the dismissal"]
           CCOMMON["commonfiles (ADR-046 D3): what two tasks may both change"]
           CHEAVYTURN["heavyturn (ADR-046 D18): one heavy run on this machine, Turn, HeavyTurn, NoTurn"]
           CHEAVYCMD["heavycommands (ADR-046 D18): whether a call starts the project's own"]
           CLTURN["landingturn (ADR-046 D16): whose turn it is to land, and the line"]
           CSHARE["sharing (ADR-046 D13, D15): who holds a file, who lands after whom, the moves of a patch"]
           CROOM["room (ADR-046 D19): a reading of this machine, busy or not"]
           CQUESTION["questions: the record, its states (ADR-045 I8)"]
           CQDRAFT["questiondraft: when a question is whole (ADR-045 I8)"]
           CQSTORE["questionstore: where questions are kept (ADR-045 I8)"]
           CPLAIN["plainwords (ADR-045 I8)"]
           CPICT["pictures (ADR-045 I10)"]
           CSPOKEN["spoken (ADR-045 I11)"]
           CVIEWS["needviews (ADR-045 I23)"]
       end
       METH["data: methodologies/*.yaml"]
       CQUEUE -- "lock, write: the state root's lock, an atomic replace" --> STORE
       CQUEUE -- "main_checkout, toplevel: one queue per project" --> GIT
       ITEMS -- "in_linked_worktree: commits_on_write, the main checkout only (ADR-036 D3)" --> GIT
       ITEMS -- "Kind: what an item's number is counted by (ADR-046 D11)" --> CNUMBERS
       CNUMBERS -- "lock, read, write: numbers.json" --> STORE
       CLTURN -- "lock, read, write: landing.json" --> STORE
       CSHARE -- "overlap; covers_file, common_file, same_name: whether a file lies in a part (ADR-046 D13)" --> CPARTS
       CSHARE -- "read: sharing.json and the sessions it names, for a rule" --> STORE
       CNUMBERS -- "toplevel, worktrees: the copies of a record" --> GIT
       CNUMBERS -- "store_state: a store's own folder (ADR-046 D11)" --> CDOCLOCK
       CJOIN -- "overlap: how much two entries share" --> CPARTS
       CSUGGEST -- "Entry, Queue, carriers_of, newest_retry: what a wait follows" --> CQUEUE
       CJOIN -- "mark, carried_reason, loop_through: the edit of a queue in memory" --> CQUEUE
       CCOMMON -- "Common: the common files and the ones that never are (ADR-046 D3)" --> CPARTS
       CCOMMON -- "policy_files, oracle.chain.common_files, project_relative" --> MANIFEST
       CCOMMON -- "generated_files: the pages render writes, the instruction files" --> RULES
       CCOMMON -- "srcdir_of: the decision records, the plan page" --> CNEEDS
       CCOMMON -- "RECORDS_DIR: the decision records' folder" --> CPAGECHECK
       CCOMMON -- "PLAN_PAGE: the plan page" --> CQUEUE
       CCOMMON -- "LOG_NAME: the log of signed rulings" --> CSIGNSTORE
       CQUEUE -- "digest_of, managed_text, managed_state: the rules page's marker (ADR-032 inc 6)" --> CGUIDE
       CQUEUE -- "srcdir_of: the docs project in the main checkout (ADR-032 inc 6)" --> CNEEDS
       CQUEUE -- "render_lines: each open session's plan (ADR-032 inc 6)" --> PLAN
       CQUEUE -- "SignedRecord, SigningRefused: signature_problem, an entry's record at the launch (ADR-037 D26)" --> CSIGNING
       CPAGECHECK -- "holds_one, is_signpost" --> CPAGES
       CPAGECHECK -- "level_of: the level a page lies on" --> CLEVELS
       CPAGECHECK -- "srcdir_of, tree_files, types_of" --> CNEEDS
       CPAGECHECK -- "split_managed: a page invariant writes" --> CGUIDE
       CPAGECHECK -- project_relative --> MANIFEST
       CPAGES -- "RstReader, rst_directives: headings and needs" --> CDOCFMT
       CPAGEMOVES -- "sections, need_blocks, labels of an old page" --> CPAGES
       CPAGEMOVES -- "the prose a link stands in" --> CDOCFMT
       CRECORDCUT -- "OldPage, cut, compose: a plan tried until the page fits" --> CPAGEMOVES
       CRECORDCUT -- "pack, length" --> CPAGES
       CRECORDCUT -- "INCREMENTS_HEADING, normalise_heading: the table that stays" --> CDOCFMT
       CMOVEPROOF -- "Page, Piece, Composed: what a plan and a new page are" --> CPAGEMOVES
       CMOVEPROOF -- "sections, need_blocks, labels, length: the new page read back" --> CPAGES
       CMOVEPROOF -- "RstReader: every link of both pages" --> CDOCFMT
       ITEMS -- "pack, sections, limit_of: a folder of item pages (ADR-047 D7)" --> CPAGES
       CSWEEP --> GIT
       CSWEEP -- project_relative --> MANIFEST
       FSM --> METH
       CKILLS -- "commands, program_of, scripts_of: what a script runs in the end (ADR-042 D13, ADR-046 D18)" --> CSHELL
       CHEAVYCMD -- "program_lines: every script of a text, as the programs it runs" --> CSHELL
       CNEEDS -. "project_relative, DEFAULTS, imported at call time" .-> MANIFEST
       CQDRAFT -- "the record it builds" --> CQUESTION
       CQDRAFT -- "technical: what is not plain words" --> CPLAIN
       CQDRAFT -- "look: what a picture is" --> CPICT
       CQSTORE -- "Question" --> CQUESTION
       CQSTORE -- "invariant_home" --> CHOME
       CQSTORE -- "JsonStore: one lock a question" --> STORE
       CVIEWS -- "NeedType: a role, never a type's name" --> CNEEDS

``core/``
---------

**Accepted, not yet built (:need:`ADR-018 <DEC_ADR_018>`).** ``domains/docs`` gains the
starter, ``docs decision new`` and
the migration commands; ``domains/workitem`` gains ``item migrate`` and the
decision-id check on an item write; ``core/rules`` gains the five new
rules, which read recorded builds and run nothing; ``core/manifest`` gains
``docs.needs``, its state and the block floor;
``domains/guidelines`` writes ``rules.rst`` from a pure renderer in
``core/guidelines``; ``domains/session`` records declared decisions. The layering
is unchanged: ``core/machines`` names the new gates and never imports
``core/rules``. **Built (increment 5):** ``domains/docs``' ``new_decision``
(``docs decision new``) and the starter's ruleset; in ``core/rules``
``docs.design_home``, ``items.decisions_linked``, ``docs.decisions_recorded`` and
``docs.mandate_kept``, read from ``core/needs``' ``prefixes_of``, ``cited_ids`` and
``latest_record`` and the recorded builds; ``domains/session``'s declared
decisions; ``domains/workitem`` asking ``items.decisions_linked`` before an item
write; and ``core/manifest``'s ``docs.needs.refused_paths`` and the block floor. **Built (increment 1):** ``core/items``' ``SphinxNeedsBackend``
persists history, as an ``.. invariant-history:`` comment in the directive body
(BUG_073; manifest.md, "The ``sphinx_needs`` round trip"). **Built (increment
2):** ``core/docformat``'s rST reader (the row above), and ADR-015 D1's
``sphinx`` adapter (``adapters/``, below), both pulled forward. **Built
(increment 3):** ``core/needs`` (the row above), ``domains/docs``' ``docs venv``,
``docs build`` and its record and ``doctor``'s three docs-project rows,
``core/manifest``'s ``docs.needs`` block and its load refusals, and in
``core/rules`` ``docs.builds_strict`` and ``docs.needs_traceable``, which read the
record and run nothing (the paragraph after the diagram's docs arrows).
**Built (increment 4):** ``domains/docs``' starter, the assessment's
element-need areas and adoption's Markdown limits; ``domains/guidelines``
writing ``rules.rst`` from ``core/guidelines``' pure ``render_rule_needs``, and
the ruleset load refusing two rule ids that give one need id.
**Built (increment 6):** ``core/mdconvert`` (the row above); ``domains/docs``'
``migrate_adr`` and ``migrate_prose`` (``docs migrate adr``, ``docs migrate prose``), with the docs environment's pandoc; ``domains/workitem``'s
``migrate`` (``item migrate``) over ``core/items``' ``STORES`` and ``differences``;
and the ``sphinx_needs`` residue's escape, which makes it lossless.
**Built (ruling 20):** ``core/items``' ``body_format``, ``core/mdconvert``'s
nested conversion, ``domains/docs``' ``item_body_converter`` and
``unconverted_in``, and ``domains/workitem`` converting bodies through them
(``WORKITEM --> DOCSD``).
