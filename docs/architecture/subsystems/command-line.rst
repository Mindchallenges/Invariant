The command line
================

.. sub:: The command line
   :id: SUB_COMMAND_LINE
   :part_of: SYS_INVARIANT
   :uses: SUB_ENGINE, SUB_USE_CASES, SUB_ADAPTERS, SUB_HOSTS, SUB_ORACLE

   ``src/invariant/cli/``: the entry point and the one place where the parts are
   put together. Hooks, agents and people all come in here.

What the command line calls, each arrow with what it carries. What it puts together for the oracle's app has a drawing
of its own below:

.. mermaid::

   graph TD
       subgraph cli["cli/ — entrypoint"]
           CLI[invariant CLI]
           CREPLAY["conformance replay"]
           CONBOARD["onboarding: init's docs offers, the home's store placed, the plan (ADR-016 D4, D5; ADR-020 D1); the launch host's program offered, ProgramProbe, ProgramInstall (ADR-042 D6, inc 7)"]
           CPROMPTS["prompts (ADR-016 D4)"]
           CCONFIG["configure: asks a questionnaire run (ADR-017 D2, D3)"]
           CPIPEPLUG["commands/pipeline: pipeline build's, lint's and run's handlers, the pipeline plug-in (ADR-041 D1, D5, D11; ADR-046 D18)"]
           CQUEUEPLUG["commands/queue: the handlers and words of queue parts and queue join, the queue plug-in (ADR-046 D2, D23)"]
           CORACLEPLUG["commands/oracle: oracle chain parallel, and chain status side by side, the oracle plug-in (ADR-046 D10, D21)"]
           CSESSPLUG["commands/session: the handlers of session turn, sync, patch and parts, the session plug-in (ADR-046 D14, D16, D17, D22)"]
           CMIGRATE["migrate: store migrate's sequence (ADR-014 D12, inc 7a, 7b)"]
           CSIGNEDE["signed_entries: CliEntryModels, an entry's model and effort signed (ADR-037 D23, D28)"]
       end
       CAGENTS["core: agents"]
       CBUILDS["core: builds"]
       CC["host: claude_code"]
       CCBREW["host: homebrew"]
       CCOMMON["core: commonfiles"]
       CHEAVYTURN["core: heavyturn"]
       CSHELL["core: shell"]
       HEAVYRUND["domains: heavyrun"]
       LANDINGD["domains: landing"]
       SHARINGD["domains: sharing"]
       TELLINGD["domains: telling"]
       CSHARE["core: sharing"]
       PATCHESD["domains: patches"]
       LOOKSD["domains: looks"]
       CCLAUNCH["host: claude_code_launch"]
       CCTABS["host: terminal_tabs"]
       CCTALK["host: claude_code_talk"]
       CCTEL["host: claude_code_telemetry"]
       CCTMUX["host: tmux"]
       CCUSAGE["host: claude_code_usage"]
       CHOME["core: home"]
       CIDENT["core: identity"]
       CMODELLINE["core: modelline"]
       CNEEDS["core: needs"]
       CONF["core: conformance"]
       CPYDEPS["core: pydeps"]
       CQUEST["core: questionnaire"]
       CQUEUE["core: queue"]
       CRULINGS["core: rulings"]
       CSCAN["core: storescan"]
       CSIGNING["core: signing"]
       CSIGNSTORE["core: signingstore"]
       CSTEPS["core: steps"]
       CSTOREMIG["core: storemigrate"]
       CSTORES["core: stores"]
       CSYNC["core: storesync"]
       DOCSD["domains: docs"]
       GDOM["domains: guidelines"]
       GIT["core: git"]
       ITEMS["core: items"]
       MANIFEST["core: manifest"]
       MEMDOMAIN["domains: memorystore"]
       OACT["oracle: actions"]
       OATTACH["oracle: attach"]
       OATTN["oracle: attention"]
       OCHAIN["oracle: chain"]
       OCHAINSTEP["oracle: chainstep"]
       OBATCHSWITCH["oracle: batchswitch"]
       OBATCHVIEW["oracle: batchview"]
       OCLOSE["oracle: closehost"]
       ODASH["oracle: dashboard"]
       ODEV["oracle: devices"]
       OGATES["oracle: gates"]
       OHOME["oracle: home"]
       OINDEX["oracle: index"]
       OLAUNCHD["oracle: launchd"]
       ONOTIFY["oracle: notify"]
       OPHONE["oracle: phonerules"]
       OPUSH["oracle: push"]
       OREAPER["oracle: reaper"]
       OREVIEWS["oracle: reviews"]
       OSCAN["oracle: scan"]
       OSIG["oracle: signals / recommend"]
       OSIGN["oracle: signing"]
       OTALK["oracle: talk"]
       OTDRIFT["oracle: talkdrift"]
       OTLS["oracle: tls"]
       OTUI["oracle: tui"]
       OUSAGE["oracle: usage"]
       OVERDOM["domains: overturn"]
       OWACT["oracle: webactions"]
       OWATCH["oracle: watcher"]
       OWEB["oracle: web"]
       OWSVC["oracle: webservice"]
       PIPELINE["domains: pipeline"]
       PLAN["core: plan"]
       QUEUED["domains: queue"]
       RULES["core: rules"]
       CBLOCKED["core: blocked"]
       CROUTES["core: routes"]
       SESSION["domains: session"]
       SIGNDOM["domains: signing"]
       SPHINX["adapters: sphinx"]
       STATSDOMAIN["domains: stats"]
       STEPSD["domains: steps"]
       SWEEPD["domains: sweep"]
       WORKITEM["domains: workitem"]
       adapters["None: adapters"]
       CLI -. "session isolate --execute renders local wiring into the worktree through" .-> CC
       CLI --> SESSION
       CLI --> PIPELINE
       CLI --> WORKITEM
       CLI --> MEMDOMAIN
       CLI --> STATSDOMAIN
       CLI -- "injects adapter_for, an ecosystem's adapter (ADR-041 inc 3), and the turn (ADR-046 D18)" --> SWEEPD
       CLI -- "the turn of heavy runs, handed to PIPELINE and SWEEPD; who has it and who waits (ADR-046 D18)" --> CHEAVYTURN
       CLI -- "heavy_turn_folder: where the turn is kept (ADR-046 D18)" --> CHOME
       CLI -- "pipeline run: program_lines, every program sweep.no_full_run is asked about (ADR-046 D18)" --> CSHELL
       CLI -- "common_files with the host's own files, injected into QUEUED (ADR-046 D3)" --> CCOMMON
       CLI --> CSESSPLUG
       CLI -- "the switches, the confirmation, the machine's reading injected into the plug-in (ADR-046 D10)" --> CORACLEPLUG
       CLI -- "view: oracle chain status, oracle next (ADR-046 D21)" --> OBATCHVIEW
       CLI -- "plan, switch_on, add, set_limit, switch_off (ADR-046 D10)" --> OBATCHSWITCH
       CLI -- "session turn, sync, merge, resume, status (ADR-046 D16, D17); the window's sign injected from the attention record" --> LANDINGD
       CLI -- "session start, status, turn; the hook's context (ADR-046 D13); the window's sign injected" --> SHARINGD
       CLI -- "RECORD: whether a batch is on, one look at a file (ADR-046 D13)" --> CSHARE
       CLI -- "session patch (ADR-046 D14)" --> PATCHESD
       CLI -- "standing: how a patch stands, injected into the plug-in's handler" --> TELLINGD
       CLI -- "session parts (ADR-046 D22)" --> LOOKSD
       CLI -. "injects the sharing domain of a project with a batch on into ChainHands (ADR-046 D13)" .-> OCHAINSTEP
       CLI -- "pipeline run: as_it_is, injected into the plug-in's handler (ADR-046 D18)" --> HEAVYRUND
       CLI --> RULES
       CLI -- "choices: check, for a rule named on its line; a full run on a change (ADR-044 I1, I2)" --> CBLOCKED
       CLI -- "lines: the block a refused step prints (ADR-044 I1)" --> CROUTES
       CLI --> MANIFEST
       CLI --> PLAN
       CLI -. injects .-> CCTEL
       CLI -. launches and watches the successor through .-> CCLAUNCH
       CLI --> OINDEX
       CLI --> OHOME
       CLI --> OATTN
       CLI --> OSCAN
       CLI --> OSIG
       CLI -. injects ClaudeCodeProbe .-> CCLAUNCH
       CLI --> OWATCH
       CLI --> ONOTIFY
       CLI -. injects applescript_string .-> CCLAUNCH
       CLI --> OGATES
       CLI --> OLAUNCHD
       CLI -. imports only inside oracle tui .-> OTUI
       CLI --> ODASH
       CLI --> OACT
       CLI -. injects without_host_markers and the handoff launcher .-> CCLAUNCH
       CLI --> OWEB
       CLI --> ODEV
       CLI --> OWSVC
       CLI --> OTLS
       CLI -- close-host and the handoff closer --> OCLOSE
       CLI -- "session next: successor, the hand-over's choice and limits (ADR-038 inc 1)" --> OCHAIN
       CLI -- "session next: the queue as its own start leaves it, read alone (ADR-038 D15); each step of the start under locks/chain.lock (ADR-038 inc 1)" --> OCHAINSTEP
       CLI -- "session next: typist, one line into the finished window (ADR-038 inc 1)" --> OTALK
       CLI -- "session next: add_continuation, begin, mark; queue prune --triage (ADR-038 inc 1)" --> QUEUED
       CLI -. injects the record reader, ps, SIGTERM and the Terminal tab closer from .-> CCLAUNCH
       CLI -. injects TerminalTabs into plan_launch, and the self-closing reader and tab close from .-> CCTABS
       CLI -. "injects TmuxLauncher by host.launch (LAUNCH_HOSTS), and TmuxTyper and TmuxReader in front of Terminal's (ADR-042 inc 4); TmuxProgram as the tmux entry's program (inc 7)" .-> CCTMUX
       CLI -. "LineTyper: the oracle's own lines (BUG_198)" .-> CCLINE["host: claude_code_line"]
       CLI -- "oracle attach: TmuxPanes.named, attach with Terminal's open_window handed in (ADR-042 inc 5)" --> CCTMUX
       CLI -- "open_window, handed to tmux.attach (ADR-042 inc 5)" --> CCTABS
       CLI -. "injects TmuxPanes as the WindowProbe of ScanCache (ADR-042 inc 5)" .-> OSCAN
       CLI -- "oracle attach: find, the window a session or host names (ADR-042 inc 5)" --> OATTACH
       CLI -. "injects Homebrew into TmuxProgram, LaunchHost.program, for doctor's tmux row and init's offer (ADR-042 inc 7)" .-> CCBREW
       CLI -- "queue add, list, remove, move" --> QUEUED
       CLI -- "commit_paths: the data store's queue committer, wrapped and injected (ADR-035 D3, D6, inc 2)" --> CSTORES
       CLI -. "injects RecordCommitter into: the store committer for a queue in a data store, else NoCommit (ADR-035 inc 2); and the QueueHome factory, asked under the lock (ADR-035 D7, inc 4)" .-> QUEUED
       CLI -. "injects into item writes: CheckoutCommitter (core/git.commit_changed) and the locks/items.lock guard where core/items.commits_on_write says so (ADR-036 D3, D4)" .-> WORKITEM
       CLI -- "commit_changed: CheckoutCommitter, a backlog write's commit in the main checkout (ADR-036 D4)" --> GIT
       CLI -- "commits_on_write: whether item writes are committed here (ADR-036 D3)" --> ITEMS
       CLI -- "oracle next: QUEUED, the count it prints" --> CQUEUE
       CLI -- "oracle next, chain start: decide, read_inputs, by_hand" --> OCHAIN
       CLI -. "injects TmuxSessions as ReapWindows, cli/host_close's ReapEnder as WindowEnder and AuditLog.record (ADR-042 inc 6)" .-> OREAPER
       CLI -- "_oracle_reaper: TmuxSessions (ADR-042 inc 6)" --> CCTMUX
       CLI -- "fans the notifier out to the Mac and push" --> OPUSH
       CLI -. "injects the POST (urllib_post) into" .-> OPUSH
       CLI -- "oracle chain status, pause, resume, start; watch --no-chain" --> OCHAINSTEP
       CLI -. "injects ChainHands: start-session's launch, domains/queue's begin, mark, fail; start and resume carry the entry's id, whose model and effort the CLI resolves (ADR-037 D26)" .-> OCHAINSTEP
       CLI -- "chain hands: begin, mark, fail, requeue, mirror, reproduced (inc 5); launch_model (ADR-037 D26)" --> QUEUED
       CLI -- "queue link, queue mirror (inc 5)" --> QUEUED
       CLI -- "queue parts, add --parts, --unknown: declare and the refusal injected into the plug-in (ADR-046 D2)" --> CQUEUEPLUG
       CLI -. "injects what is common: common_files with the host's files, agent_files and the instruction files (ADR-046 D3)" .-> QUEUED
       CLI -- "queue render; session merge's re-render of the plan page (ADR-032 inc 6)" --> QUEUED
       CLI -- "hook statusline: reading_from_statusline, statusline_text; hooks statusline: install_statusline" --> CCUSAGE
       CLI -- "hook statusline: record_usage; the read_usage seam; weekly_max" --> OUSAGE
       CLI -. "injects the usage reader, the Terminal typer (the waiting and health lines), close-host's close, the crash resume and the fresh look before it into ChainHands" .-> OCHAINSTEP
       CLI -- "oracle chain greenlight, yield (stall and ruling-21 verbs withdrawn, ADR-038 inc 2)" --> OCHAINSTEP
       CLI -. "injects TerminalTyper from" .-> CCLAUNCH
       CLI -. "injects ChainReader: the plan_usage reader and chain.weekly_usage_max" .-> OWACT
       CLI -- "oracle web rules, rules remove; revoke's listing (ADR-029 inc 6)" --> OPHONE
       CLI -- "wraps the SessionTalk in NotingTalk; TalkDrift's report to the loop (ADR-029 inc 7)" --> OTDRIFT
       CLI -. "injects SessionTalk (_oracle_talk: ClaudeCodeTalk) from" .-> CCTALK
       CLI -- "_confirmed: a ruling's request, push and wait; guidelines signer add (ADR-037 D1, D2)" --> SIGNDOM
       CLI -. "injects SigningHome, RulingLog, the notifier, the clock and the sleep into (ADR-037 D6)" .-> SIGNDOM
       CLI -- "Confirmation, Signer: the planned confirmation, the signers (ADR-037 D5)" --> CSIGNING
       CLI -- "SigningHome, RulingLog (ADR-037 D8)" --> CSIGNSTORE
       CLI -- "load_user_config's signing block; add_signer (ADR-037 D2); revoke_signer, revoked_of (ADR-037 D13)" --> CHOME
       CLI -- "doctor's signers and signing requests rows: open_requests, registrations (ADR-037 D14)" --> CSIGNSTORE
       CLI -- "oracle web hands the page its SigningPage, the signer writer (add_signer) and the audit (ADR-037 D9, D12)" --> OSIGN
       CLI -- "oracle web composes the ReviewReader and hands it the page (ADR-040 inc 3)" --> OREVIEWS
       CLI -. "injects the ReviewReader into RemoteActions (ADR-040 inc 4)" .-> OWACT
       CLI -- "guidelines verdicts overturn (ADR-040 inc 4)" --> OVERDOM
       CLI -. "injects BacklogFollowUp, a Facade over WORKITEM and QUEUED, and the privacy scan (ADR-040 inc 4)" .-> OVERDOM
       CLI -- "session merge: record_landed, the landed commit (ADR-040 inc 3)" --> PIPELINE
       CLI -- "queue add --model, queue model: _queue_of injects CliEntryModels (ADR-037 D23, D24, D28)" --> CSIGNEDE
       CLI -- "MODEL_LADDER, SIGNED_MINIMUM_MODEL: host_model_line, the host's defaults (ADR-037 D22)" --> CC
       CSIGNEDE -. "implements EntryModels, the port the queue domain owns (ADR-037 D28)" .-> QUEUED
       CSIGNEDE -- "RulingSigning: an entry's request filed, waited for, verified (ADR-037 D23)" --> SIGNDOM
       CSIGNEDE -- "ModelLine: the line from the signing block, else the host's (ADR-037 D22)" --> CMODELLINE
       CSIGNEDE -- "Confirmation, verify_record (ADR-037 D23, D26)" --> CSIGNING
       CSIGNEDE -- "signing_home (ADR-037 D8)" --> CSIGNSTORE
       CSIGNEDE -- "signers_of, wait_minutes, minimum_model_of, model_ladder_of (ADR-037 D22)" --> CHOME
       CSIGNEDE -- "repo_identity: the project an entry's plan names" --> CIDENT
       CSIGNEDE -- "main_root: the project's main checkout" --> CQUEUE
       CLI -- "pipeline build, pipeline lint: run_builds, run_lints and the unarmed reason injected into the plug-in's handlers (ADR-041 D11)" --> CPIPEPLUG
       CLI -- "doctor's commands.build and commands.lint rows: arming (ADR-041 inc 1, 2)" --> CBUILDS
       CLI -- "doctor and oracle status: probe an interpreter, check it against invariant's declared requirements (ADR-007 D20)" --> CPYDEPS
       CLI -- "store init, link, status; docs adopt's settings: write_repo_settings, write_store_settings; store clone: register_repos" --> CSTORES
       CLI -- "the store pulled at a session's start, cloned, and pushed after a landing, with the store host's attribution trailers" --> CSYNC
       CLI -- "a store cloned; doctor's data store row (ADR-035 D5); the environment of the git a session spawns (BUG_174)" --> GIT
       CLI -- "store hook: what is staged, said and pushed is scanned, with the store host's attribution trailers (ADR-024 D5); the hooks laid down, and doctor's two rows on them" --> CSCAN
       CLI -- "AgentSource, for agents show and its section list" --> CAGENTS
       CREPLAY -- drives in-process --> CLI
       CREPLAY --> CONF
       CREPLAY -- "REPOSITORY_ENV: a replay's git finds the scenario's repository by its directory (BUG_174)" --> GIT
       CLI --> GDOM
       CLI -. injects INSTRUCTION_FILES and agent_copies into the rule context, PIPELINE and OGATES from .-> CC
       CLI -. "injects ATTRIBUTION_TRAILERS into the rule context (ADR-024 D1), and into the store's screen for the host its own level names (D5), from" .-> CC
       CLI -. "hands SessionDomain.docs_write in as GDOM's admit (ADR-014 D5, inc 4c-2)" .-> GDOM
       CLI -- "docs assess, docs adopt, doctor's docs adoption row" --> DOCSD
       CLI -- "docs venv, docs build; doctor's docs mandate, docs venv and plantuml rows" --> DOCSD
       CLI -- "init: srcdir_of, resolve_srcdir: the docs project the adapters skip" --> CNEEDS
       CLI -- "init: plan_starter, write_starter, sync_venv, adoption_note" --> DOCSD
       CLI -- "docs decision new: new_decision" --> DOCSD
       CLI -- "docs migrate adr, prose: migrate_adr, migrate_prose" --> DOCSD
       CLI -- "for_payload: store_root_of, a path in another project's store (inc 4b)" --> CSTORES
       CLI -. "injects lease_host_alive, the oracle's reading of the attention sidecar" .-> SESSION
       CLI -- "init: detect, init_settings, each told docs_srcdir; doctor's coverage row" --> adapters
       CLI -- "init's offers, docs assess --plan; offer_program, install_offered with the launch host's program (ADR-042 inc 7)" --> CONBOARD
       CLI -- "_init_prompter, _program_install_prompter: a terminal, or nobody" --> CPROMPTS
       CONBOARD -- "say, choose, ask" --> CPROMPTS
       CONBOARD -- "plan_deliverables, setting_lines" --> DOCSD
       CONBOARD -- "place_store: init_store, link_repo, write_store_settings (ADR-020 D1)" --> CSTORES
       CLI -- "init: plan_home_store, read_store_manifest, StoreLink, find_store and read_pointer for doctor's two homes (ADR-020 D1, D5)" --> CSTORES
       CLI -- "init: STORE_HOME_RECORDS; init and doctor's docs folder: conf_readers, confs_above; doctor: marker_note (ADR-020 D1, D5, D8)" --> CSTOREMIG
       CONBOARD -- "start parked, plan_add" --> SESSION
       CONBOARD -- "start the docs pipeline" --> PIPELINE
       CONBOARD -- "exists_at: does the base carry the manifest" --> GIT
       CLI -- "store migrate: refuse_records, to_store, to_repo; session merge and resume: carrying (ADR-035 inc 4), finish" --> CMIGRATE
       CLI -- "read_marker: session merge and resume run in a main checkout mid-move (inc 7b)" --> CSTOREMIG
       CMIGRATE -- "each step of a move to the store and back (inc 7b), its marker, the queue carried (ADR-035 inc 4)" --> CSTOREMIG
       CMIGRATE -- "LOCK, queue_path: the carry holds locks/queue.lock (ADR-035 inc 4)" --> CQUEUE
       CMIGRATE -- "link_repo: the user level's link, at once; unlink_repo after a move back lands (inc 7b)" --> CSTORES
       CMIGRATE -- "a session parked and isolated for the move, and its record" --> SESSION
       CMIGRATE -- "start the chore pipeline" --> PIPELINE
       CMIGRATE -- "the host's wiring, taken out of the commit and laid down as local, and back (inc 7b)" --> CC
       CMIGRATE -- "HOMES, conf_excludes: a content folder, a conf.py reading the docs project (ADR-020 D8)" --> SPHINX
       CLI -- "init's configuration report, and the question where it lives (ADR-020 D4)" --> CQUEST
       CLI -- "init's questionnaire: Draft, plan, route; command_problems for doctor" --> CQUEST
       CLI -- "interactive init: the level, the core sections, the user level's writes" --> CCONFIG
       CLI -- "_questionnaire_prompter: a terminal, or nobody" --> CPROMPTS
       CCONFIG -- "say, choose, ask" --> CPROMPTS
       CCONFIG -- "resolve_entry, parse_answer, check, route, Draft; placed: the review's rows (ADR-017 D3.3)" --> CQUEST
       CCONFIG -- "write_user_defaults" --> CHOME
       CLI -- "step run, step list; session.before_handoff" --> STEPSD
       CLI -- "rules_for, open_debts, debts_line" --> CSTEPS
       CLI -- "rules loosen, rules carry-over, rules list, doctor's rulings row" --> CRULINGS

What it puts together for the oracle's app, and the command groups that came with it. A name that stands in both
drawings is one module:

.. mermaid::

   graph TD
       subgraph cli["cli/ — for the app"]
           CLI[invariant CLI]
           CMODELS["model_choices: a waiting task's models and efforts (ADR-045 I18)"]
           CASK["commands/ask: invariant ask (ADR-045 I8)"]
           CCFG["commands/config: config set, config show (ADR-045 I17)"]
           CQVERBS["commands/queue: unwait, retry, remove, model (ADR-045 I7, I18)"]
           CDESK["question_desk, dialog_desk: a question's steps, its dialog (ADR-045 I8)"]
           CALERTS["alerts_wiring: the devices' alerts put together (BUG_237)"]
           CSETWIRE["setting_wiring, setting_facts, setting_allowing (ADR-045 I17)"]
           CSIGNWIRE["signoff_wiring, signer_removal (ADR-045 I13)"]
           CTASKWIRE["task_wiring (ADR-045 I14)"]
           CSPEECH["speech_install: oracle speech (ADR-045 I11)"]
           CSIGNEDE["signed_entries: CliEntryModels, an entry's model and effort signed (ADR-037 D23, D28)"]
           CGUIDEPLUG["commands/guidelines: except, loosen, tighten, retire, amend, add (ADR-045 I19)"]
           CRULINGC["ruling_commit: a ruling written as one commit (ADR-045 I19)"]
           CRULEWIRE["rule_wiring: a project's house rules for the app (ADR-045 I19)"]
           CDEVWIRE["device_wiring: the trusted devices for the app (ADR-045 I19)"]
           CDEVPAIR["device_pairing: oracle web pair, --to (ADR-045 I19)"]
       end
       CC["host: claude_code"]
       CCBREW["host: homebrew"]
       CHOME["core: home"]
       CQUEUE["core: queue"]
       CSET["core: settings and its parts"]
       CQSTORE["core: questionstore"]
       CCWHISPER["host: whisper_cpp"]
       QUESTD["domains: questions"]
       SETDS["domains: settings, settingplaces, settingread, settingsigned, macsettings"]
       OAPP["oracle: the app's features, appfiles, reads, documents/builds"]
       OSET["oracle: settings with its parts, signoffs, signedruns, tasks"]
       OQSTEP["oracle: questionstep, typed"]
       OHIST["oracle: history"]
       GDOM["domains: guidelines"]
       ODEV["oracle: devices"]
       OPHONE["oracle: phonerules"]
       OPUSH["oracle: push"]
       OWACT["oracle: webactions"]
       RULES["core: rules"]
       SIGNDOM["domains: signing"]
       CGUIDE["core: guidelines"]
       CHECKWD["domains: checkoutwrite"]
       CLI -- "the book the notifier, the page and revoke are given; doctor's row (BUG_237)" --> CALERTS
       CALERTS -- "PushBook, each ending audited; how the devices stand" --> OPUSH
       CALERTS -- "who is paired" --> ODEV
       CALERTS -- "AuditLog: alerts-ended" --> OWACT
       CLI -- "_ORACLE_FEATURES: each feature's Contribution; the built files; the builds' thread (ADR-045 I4, I5)" --> OAPP
       CLI -- "the watcher's step for the questions, its lines noted first (ADR-045 I8)" --> OQSTEP
       CLI -. "injects History.note into the chain step (ADR-045 I5)" .-> OHIST
       CLI -. "injects WhisperCpp as the page's Transcriber (ADR-045 I11)" .-> CCWHISPER
       CLI -. "hands its ports to" .-> CASK
       CLI -. "hands its ports to" .-> CCFG
       CLI -. "hands its ports to" .-> CQVERBS
       CLI --> CDESK
       CLI --> CSETWIRE
       CLI --> CMODELS
       CSIGNWIRE -- "what a level is called" --> CMODELS
       CMODELS -- "the models, their words" --> CSETWIRE
       CMODELS -- "which is bigger" --> CSET
       CMODELS -- "the model line, the levels" --> CSIGNEDE
       CMODELS -- "the entry as it is" --> CQUEUE
       CMODELS -. "fills EntryDesk" .-> OSET
       CALERTS -. "fills AlertDesk" .-> OSET
       CLI --> CSPEECH
       CDESK -- "Questions, with the scan, the settings, the witnesses" --> QUESTD
       CDESK --> CQSTORE
       CDESK -. "handed its dialog" .-> CC
       CSETWIRE --> SETDS
       CSETWIRE --> CSET
       CSETWIRE -- "SettingsPage over the command's own pieces" --> OSET
       CLI --> CSIGNWIRE
       CSIGNWIRE -- "the feature over the page's own desk" --> OSET
       CSIGNWIRE --> SIGNDOM
       CSIGNWIRE --> CHOME
       CSETWIRE -- "the model ladder, forbidden models, effort levels" --> CC
       CSPEECH -- "whisper-cpp on Apple's chips, handed in" --> CCBREW
       CLI -. "hands its ports to" .-> CGUIDEPLUG
       CGUIDEPLUG -. "handed in: each ruling planned, written" .-> GDOM
       CLI -- "hands on: the lines, why not now, the commit" --> CRULINGC
       CRULINGC -- "the pages of the rules as they would be" --> RULES
       CRULINGC -- "can the checkout be written, one commit" --> CHECKWD
       CLI --> CRULEWIRE
       CLI --> CDEVWIRE
       CLI --> CDEVPAIR
       CRULEWIRE -- "the ruleset, why a ruling is refused" --> CGUIDE
       CRULEWIRE -- "the ruleset loaded, the lines that break a rule" --> RULES
       CRULEWIRE -- "the plans the commands make" --> GDOM
       CRULEWIRE -- "the lines, whether it can be written now" --> CRULINGC
       CRULEWIRE -. "fills RuleDesk" .-> OSET
       CDEVWIRE -- "who is trusted, how a code stands" --> ODEV
       CDEVWIRE -- "the permissions given from one" --> OPHONE
       CDEVWIRE -. "fills DeviceDesk" .-> OSET
       CDEVPAIR -- "the code, once it is signed" --> ODEV
       CDEVPAIR -- "the request, the signature" --> SIGNDOM

``cli/``
--------

The entry point: the CLI is the whole API (cli.rst). Hooks are shims that call it, and every
agent is told to call it.
